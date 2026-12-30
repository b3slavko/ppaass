"""Local operator interface for the guarded, synthetic-only V4 experiment."""
import argparse
import json
import os
import sqlite3
import sys
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

from app.agent.errors import WorkflowPolicyError
from app.ai.gateway import AIError
from app.ai.v4_live_bundle import read_bundle
from app.ai.v4_live_export import private_bytes, reconcile
from app.ai.v4_live_guard import _exclusive_json, denied, identifier, unique_pairs
from app.ai.v4_live_preflight import clean_commit, isolated_root, preflight
from app.ai.v4_live_runner import IsolatedEvidenceRun
from app.config import settings

TASK_ORDER = ("AS_IS_DRAFT", "FINDINGS_DRAFT", "RECOMMENDATIONS_DRAFT")


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("preflight", "run", "export"):
        sub = commands.add_parser(command)
        sub.add_argument("--root", type=Path, required=True, help="Approved private journal root.")
        sub.add_argument("--approved-sha256", required=True, help="Owner-approved manifest digest.")
        if command == "export":
            sub.add_argument("--run-id", required=True)
            sub.add_argument("--output", required=True, help="New JSON filename in the root.")
        else:
            sub.add_argument("--manifest", type=Path, required=True)
            sub.add_argument("--bundle", type=Path, required=True)
    return parser.parse_args(argv)


def validate_plan(consent):
    slots = {}
    for op in consent.public()["operations"]:
        slots.setdefault((op["case"], op["repeat"]), []).append(op)
    for operations in slots.values():
        operations.sort(key=lambda op: TASK_ORDER.index(op["task"]))
        if tuple(op["task"] for op in operations) != TASK_ORDER[:len(operations)]:
            raise denied()
    return slots


def selection():
    text = input('Import selection as {"keys":[...],"orders":{...}} or Enter to stop: ')
    if not text:
        return None
    body = json.loads(text, object_pairs_hook=unique_pairs)
    if (not isinstance(body, dict) or set(body) != {"keys", "orders"}
            or not isinstance(body["keys"], list) or not isinstance(body["orders"], dict)):
        raise denied()
    return body


def show(value):
    # Escape control characters, including those in untrusted model text.
    text = json.dumps(value, ensure_ascii=False, indent=2)
    print("".join(
        f"\\u{ord(char):04x}" if char != "\n" and unicodedata.category(char) in {"Cc", "Cf"}
        else char for char in text
    ))


def review_operation(run, op):
    op_id = op["id"]
    result = run.synthesize(op_id)
    show({"operation": op_id, "pack": run.operation_pack(op_id), "result": result})
    if result["status"] == "EXTRACTED":
        return True
    if result["status"] != "DRAFT":
        return False

    chosen = selection()
    if chosen is None:
        return False
    snapshot = run.import_items(op_id, chosen["keys"], chosen["orders"])
    if op["task"] != "FINDINGS_DRAFT":
        return True

    findings = snapshot["business_findings"]
    show({"findings_for_review": findings})
    approval = input("After review, type CONFIRM <finding-id> to confirm it, or Enter to stop: ")
    for item in findings:
        if approval == "CONFIRM " + item["id"]:
            revision = item["revision"]
            token = run.review_token(op_id, item["id"], revision)
            run.confirm_finding(op_id, item["id"], revision, token)
            return True
    return False


def execute(root, consent, bundle, api_key, slots):
    if os.environ.get("GITHUB_ACTIONS") == "true" or not sys.stdin.isatty():
        raise denied()
    start = f"RUN {consent.run_id}"
    if input(f"Type {start} to create a one-shot journal: ") != start:
        return 2
    previous = settings.knowledge_policy_version
    settings.knowledge_policy_version = "v4"
    try:
        with IsolatedEvidenceRun.create(root, consent, bundle, api_key) as run:
            for (case, repeat), operations in slots.items():
                run.prepare(case, repeat)
                for op in operations:
                    label = f'DISPATCH {op["id"]}'
                    cost = ("up to three attempts (extract, review, flow)"
                            if consent.public()["schema_version"] == 3 else "one attempt")
                    answer = input(
                        f'{case}/{repeat} {op["task"]}: type {label} for {cost}, '
                        'or Enter to stop: '
                    )
                    if answer != label or not review_operation(run, op):
                        show({"status": "STOPPED", "budget": run.budget_snapshot()})
                        return 2
        show({"status": "COMPLETED", "budget": run.budget_snapshot()})
        return 0
    finally:
        settings.knowledge_policy_version = previous


def main(repository, argv=None):
    args = arguments(argv)
    try:
        isolated_root(args.root, repository)
        if args.command == "export":
            if not args.output.endswith(".json") or not identifier(args.output[:-5]):
                raise denied()
            report = reconcile(args.root, repository, clean_commit(repository), args.run_id,
                               args.approved_sha256)
            _exclusive_json(args.root / args.output, report)
            show({"run_id": args.run_id, "reserved_attempts": report["reserved_attempts"],
                  "export": args.output})
            return 0

        raw = private_bytes(args.manifest, 32_000)
        bundle = private_bytes(args.bundle, 2_000_000)
        api_key = os.environ.get("PPAASS_OPENAI_API_KEY")
        if not api_key or api_key != settings.openai_api_key:
            raise denied()
        consent, report = preflight(raw, args.approved_sha256, bundle, repository,
                                    args.root, settings, now=datetime.now(UTC))
        if (consent.public().get("journal_root") != str(args.root)
                or api_key.encode() in bundle or api_key.encode() in raw):
            raise denied()
        read_bundle(bundle, consent)
        slots = validate_plan(consent)
        if args.command == "preflight":
            show({**report, "status": "READY", "network_attempts": 0,
                  "bundle_sha256": consent.public()["bundle_sha256"]})
            return 0
        return execute(args.root, consent, bundle, api_key, slots)
    except AIError as exc:
        print(exc.code, file=sys.stderr)
    except (OSError, sqlite3.Error, WorkflowPolicyError, ValueError, EOFError, KeyboardInterrupt):
        print("V4_EXPERIMENT_STOPPED", file=sys.stderr)
    return 2
