"""Run the fixed synthetic complaint scenario through the local PAC API."""
import argparse
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

BASE = "http://127.0.0.1:8000/api/v1/projects/{project}/analyses"
INTRO = (
    "Właściciel procesu ewidencji sieci zgłosił potrzebę wprowadzenia obsługi reklamacji "
    "błędnie wykonanych prac technicznych. Obecnie reklamacje są zgłaszane mailowo, a czas "
    "oczekiwania na korektę negatywnie wpływa na KPI terminowości ewidencji. "
    "Sponsor oczekuje zakończenia analizy w ciągu 6 tygodni."
)
RULE = "Maksymalny czas udzielenia odpowiedzi na reklamację wynosi 2 dni robocze."
CHANGE = "Dopuszczalny termin udzielenia odpowiedzi na zgłoszoną reklamację wynosi 5 dni roboczych."
DENSE = (
    "Na potrzeby analizy nie mamy dostępu do podwykonawcy. "
    "Podczas obsługi reklamacji naliczanie KPI zostaje wstrzymane. "
    "Po potwierdzeniu korekty naliczanie KPI jest wznawiane. "
    "Potwierdzenia korekt są archiwizowane w rejestrze."
)
PDF_TEXT = "Synthetic complaint: received by email; correction delay affects timeliness KPI."


# This oracle applies only to the fixed, synthetic INTRO fixture. It deliberately
# accepts a small, reviewed set of equivalent statements, not arbitrary keywords.
# Unknown paraphrases require human review rather than automated approval.
OPENING_FACTS = {
    "business_need": ("ANALYSIS", "NEED", {
        "Właściciel procesu ewidencji sieci zgłosił potrzebę wprowadzenia obsługi "
        "reklamacji błędnie wykonanych prac technicznych",
        "Potrzeba wprowadzenia obsługi reklamacji błędnie wykonanych prac technicznych",
    }),
    "channel": ("PROCESS", "FACT", {
        "Obecnie reklamacje są zgłaszane mailowo",
        "Reklamacje są obecnie zgłaszane mailowo",
        "Reklamacje są zgłaszane mailowo",
    }),
    "kpi_problem": ("PROCESS", "PROBLEM", {
        "Czas oczekiwania na korektę negatywnie wpływa na KPI terminowości ewidencji",
        "Czas oczekiwania na korektę reklamacji negatywnie wpływa na KPI terminowości ewidencji",
        "Czas oczekiwania na korektę reklamacji negatywnie wpływa na KPI terminowości ewidencji sieci",
    }),
    "deadline": ("ANALYSIS", "CONSTRAINT", {
        "Sponsor oczekuje zakończenia analizy w ciągu 6 tygodni",
        "Sponsor oczekuje zakończenia analizy dotyczącej obsługi reklamacji w ciągu 6 tygodni",
        "Termin zakończenia analizy wynosi 6 tygodni",
    }),
}


def normalized_statement(text):
    return " ".join(text.strip().rstrip(".").casefold().split())


def opening_evaluation(cards):
    """Separate evidence/coverage from taxonomy. Never approve unknown content."""
    matches = {}
    for key, (area, category, variants) in OPENING_FACTS.items():
        allowed = {normalized_statement(text) for text in variants}
        matches[key] = [card["id"] for card in cards
                        if normalized_statement(card["text"]) in allowed]
    ids = [ids[0] for ids in matches.values() if len(ids) == 1]
    complete = len(cards) == len(ids) == len(set(ids)) == len(OPENING_FACTS)
    safe = all(
        card.get("quote") == INTRO and card.get("target_id") == 0
        and card.get("model_target_id") == 0 and card.get("match") == "NONE"
        and card.get("base_version") == 0 and card.get("previous") is None
        and card.get("resolution") is None and card.get("conflict") is False
        and card.get("model_conflict") is False and card.get("activity_id") is None
        and card.get("activity") is None and card.get("status") in {"OPEN", "DECLARED"}
        for card in cards
    )
    distinct_topics = len({card["topic"].casefold() for card in cards}) == len(cards)
    mismatches = []
    if complete:
        by_id = {card["id"]: card for card in cards}
        for key, (area, category, _) in OPENING_FACTS.items():
            card = by_id[matches[key][0]]
            if (card["area"], card["category"]) != (area, category):
                mismatches.append({
                    "fact": key, "proposal_id": card["id"],
                    "actual": {"area": card["area"], "category": card["category"]},
                    "expected": {"area": area, "category": category},
                    "correctable": key == "business_need" and
                    (card["area"], card["category"]) == ("PROCESS", "NEED"),
                })
    return {
        "coverage": {"expected": len(OPENING_FACTS), "matched": len(ids),
                     "matches": matches, "complete": complete},
        "evidence_and_state_safe": safe and distinct_topics,
        "classification": {
            "expected": len(OPENING_FACTS),
            "correct": len(OPENING_FACTS) - len(mismatches) if complete else None,
            "mismatches": mismatches,
            "complete": complete,
        },
    }


def dense_coverage(cards):
    """Measure four independent facts within the extractor's four-card contract."""
    specs = {
        "supplier_access": (("dostęp", "dostep", "kontakt", "spotkan"),
                            ("podwykonawc", "dostawc"), ("brak", "nie", "niedost")),
        "kpi_pause": (("kpi",), ("wstrzym", "zawiesz", "wyłącz", "wyłacz", "zatrzym")),
        "kpi_resume": (("kpi",), ("wznow", "wznaw", "przywr", "ponown")),
        "archive": (("archiw", "przechow", "zachow"), ("potwierd",)),
    }
    matches = {}
    for key, groups in specs.items():
        matches[key] = [
            card["id"] for card in cards
            if all(any(word in card["text"].casefold() for word in group) for group in groups)
        ]
    ids = [ids[0] for ids in matches.values() if len(ids) == 1]
    return {"expected": len(specs), "matched": len(ids), "matches": matches,
            "complete": len(ids) == len(specs) == len(set(ids))}


def known_outcome_blocker(candidate, revision):
    """Only resolve the intentionally introduced, narrowly identified omission."""
    text = (candidate["description"] + " " + candidate["rationale"]).casefold()
    return (candidate.get("artifact_ref") == {
        "kind": "SCOPE", "id": "outcome", "revision": revision,
    } and candidate["category"] in {"OMISSION", "AMBIGUITY"}
            and any(word in text for word in ("outcome", "wynik", "rezultat"))
            and any(word in text for word in ("missing", "unknown", "undefined", "brak", "nieznan")))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True,
                        help="Run a synthetic LIVE regression only on an isolated bounded backend.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--max-calls", type=int, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--project", default="project-local")
    parser.add_argument("--analyst", default="analyst-local")
    args = parser.parse_args()
    require(args.max_calls > 0, "Positive request budget required.")
    base = BASE.replace(":8000", f":{args.port}").format(project=args.project)
    headers = {"X-Analyst-ID": args.analyst, "X-Project-ID": args.project,
               "Content-Type": "application/json"}

    def request(url, payload=None, method=None):
        data = json.dumps(payload).encode() if payload is not None else None
        with urlopen(Request(url, data=data, headers=headers, method=method), timeout=160) as response:
            return json.load(response)

    if request(base + "/trial/mode") != {"mode": "live", "configuration": "ready"}:
        raise SystemExit("Local backend must report LIVE ready.")

    preflight = request(base + "/trial/budget")
    require(preflight["automated"] and preflight["run_id"] == args.run_id
            and preflight["budget"] == {"limit": args.max_calls, "used": 0, "stopped": False},
            "Dedicated backend identity or budget mismatch.")
    require(set(preflight["models"]) == {"COACH", "EXTRACTOR", "QUALITY_REVIEW"},
            "Task model configuration missing.")
    report = {"run_id": args.run_id, "preflight": preflight, "checks": {},
              "result": "FAIL", "readiness": "ITERATE", "turn_checks": [],
              "quality_checks": [],
              "technical": {"preflight": "PASS", "execution": "NOT_COMPLETED",
                            "reconciliation": "NOT_CHECKED"},
              "semantic": {"opening": "NOT_CHECKED", "classification": "NOT_CHECKED",
                           "corrections": []}, "deviations": []}

    def provenance(invocation, task):
        require(invocation and invocation.get("request_id")
                and invocation.get("outcome") == "success"
                and invocation.get("configured_model") == preflight["models"][task]
                and invocation.get("returned_model"), f"{task} provenance missing or inconsistent.")

    with args.output.open("x", encoding="utf-8") as output:
        state = request(base, {"analysis_id": str(uuid4())})
        workflow = base + "/" + state["workflow_id"]
        thread = workflow + "/conversation"

        def post(path, **fields):
            nonlocal state
            state = request(thread + path, {**fields, "expected_version": state["state_version"],
                                            "operation_id": str(uuid4())})

        def send(message):
            post("", message=message)
            turn = state["snapshot"]["turns"][-1]
            extraction = turn.get("extraction")
            local = message == "Podsumuj stan"
            report["turn_checks"].append({
                "turn_id": turn["id"], "provider": turn["provider"],
                "coach_outcome": (turn.get("invocation") or {}).get("outcome"),
                "extraction_outcome": extraction["outcome"] if extraction else "not_run",
                "routing": extraction.get("routing") if extraction else None,
                "coach_extract_knowledge": (
                    extraction.get("coach_extract_knowledge") if extraction else None
                ),
                "proposal_count": len(turn["proposals"]), "warnings": turn["warnings"],
            })
            if local:
                require(turn["provider"] == "register" and turn["invocation"] is None
                        and extraction is None, "Local summary dispatched or extracted.")
            else:
                require(turn["provider"] == "openai", "Coach silently fell back.")
                provenance(turn["invocation"], "COACH")
                require(extraction is not None, "Extractor not dispatched.")
                require(extraction["outcome"] == "success",
                        "Extractor outcome: " + extraction["outcome"])
                require(extraction.get("routing") == "independent",
                        "Independent extraction routing missing.")
                provenance(extraction["invocation"], "EXTRACTOR")
                require(turn["outcome"] == "success", "Trial turn was not successful.")
            return turn

        def resolve(card, action, **decision):
            post("/proposals/" + card["id"], action=action, **decision)

        try:
            doc = request(base.rsplit("/", 1)[0] + "/documents/ingest",
                          {"filename": "dr-live-12.pdf"})
            evidence = doc["evidence_refs"][0]
            page = request(base.rsplit("/", 1)[0] + "/documents/" +
                           evidence["document_id"] + "/versions/" +
                           evidence["version_id"] + "/pages/" + str(evidence["page_number"]))
            require(page["checksum_sha256"] == evidence["checksum_sha256"]
                    and page["page_number"] == 1 and PDF_TEXT in page["text"],
                    "Exact synthetic PDF evidence mismatch.")
            report["checks"]["pdf_preflight"] = True
            first = send(INTRO)["proposals"]
            opening = opening_evaluation(first)
            report["checks"]["opening"] = opening
            semantic = report["semantic"]
            semantic["opening"] = (
                "PASS" if opening["coverage"]["complete"] else "FAIL"
            )
            require(opening["coverage"]["complete"],
                    "Opening content missing, duplicated or not recognized; review required.")
            require(opening["evidence_and_state_safe"],
                    "Opening evidence, status or proposal state unsafe.")
            mismatches = opening["classification"]["mismatches"]
            semantic["classification"] = "FAIL" if mismatches else "PASS"
            require(all(item["correctable"] for item in mismatches) and len(mismatches) <= 1,
                    "Unexpected opening classification; review required.")
            corrections = {item["proposal_id"]: item for item in mismatches}
            # All four cards are checked before any write. Only the owner-approved
            # synthetic classification correction uses the explicit destination API.
            for card in first:
                if card["id"] not in corrections:
                    resolve(card, "APPROVE")
                    continue
                correction = corrections[card["id"]]
                resolve(card, "APPROVE", target_id=0, target_version=0,
                        area="ANALYSIS", topic=card["topic"], category="NEED")
                saved = state["snapshot"]["memory_events"][-1]
                persisted = next(p for p in state["snapshot"]["turns"][-1]["proposals"]
                                 if p["id"] == card["id"])
                require(saved["area"] == "ANALYSIS" and saved["category"] == "NEED"
                        and saved["text"] == card["text"] and saved["status"] == card["status"]
                        and saved["proposal_id"] == card["id"]
                        and persisted["area"] == "PROCESS"
                        and persisted["resolution"]["action"] == "APPROVE",
                        "Classification correction failed to preserve evidence or audit.")
                semantic["corrections"].append({
                    **correction, "entry_id": saved["entry_id"],
                    "operation_id": saved["operation_id"],
                    "policy": "SYNTHETIC_OPENING_NEED_AREA_V1",
                })
                report["deviations"].append("OPENING_NEED_AREA_CORRECTED")
                semantic["classification"] = "CORRECTED"
            rules = send(RULE)["proposals"]
            require(len(rules) == 1, "Expected one response rule.")
            card = rules[0]
            require(card["area"] == "PROCESS" and card["category"] == "RULE"
                    and not card["target_id"] and "2 dni" in card["text"],
                    "Unexpected response rule.")
            resolve(card, "APPROVE")
            rule = state["snapshot"]["memory_events"][-1]
            changes = send(CHANGE)["proposals"]
            require(len(changes) == 1 and changes[0]["model_target_id"] == rule["entry_id"]
                    and changes[0]["target_id"] == rule["entry_id"]
                    and changes[0]["area"] == "PROCESS" and changes[0]["category"] == "RULE"
                    and changes[0]["quote"] == CHANGE and "5 dni" in changes[0]["text"]
                    and changes[0]["conflict"], "Expected extractor to identify the existing rule.")
            resolve(changes[0], "REJECT")
            summary = send("Podsumuj stan")
            require(summary["provider"] == "register" and summary["invocation"] is None
                    and not summary["proposals"], "Expected local read from the register.")
            require("Aktywne ustalenia (5)" in summary["reply"] and "2 dni" in summary["reply"]
                    and "5 dni" not in summary["reply"], "Register summary differs from expected.")
            report["checks"]["conversation_regression"] = True
            dense = send(DENSE)["proposals"]
            report["checks"]["dense_coverage"] = dense_coverage(dense)
            require(report["checks"]["dense_coverage"]["complete"] and len(dense) == 4
                    and all(not card["target_id"] and not card["conflict"] for card in dense),
                    "Dense note coverage incomplete or ambiguous.")
            for card in dense:
                resolve(card, "APPROVE")
            summary = send("Podsumuj stan")
            require(summary["provider"] == "register" and summary["invocation"] is None
                    and "Aktywne ustalenia (9)" in summary["reply"], "Dense entries not retained.")

            def command(path, method="POST", **fields):
                nonlocal state
                state = request(workflow + path, {
                    **fields, "expected_version": state["state_version"],
                    "operation_id": str(uuid4()),
                }, method)

            for field, value in {
                "purpose": "Analiza reklamacji technicznych",
                "trigger": "Zgłoszenie błędu",
                "outcome": "unknown",
                "boundary": "Od zgłoszenia do odpowiedzi",
                "roles": "Zgłaszający i opiekun procesu",
            }.items():
                command("/scope", "PUT", field=field, text=value, expected_revision=0)
                if field != "outcome":
                    command("/artifacts/SCOPE/" + field + "/decision",
                            expected_revision=1, decision="CONFIRM")
            command("/artifacts", kind="AS_IS", data={
                "label": "Przyjęcie reklamacji mailowej", "order": 1,
                "role": "Opiekun procesu",
            })
            activity = state["snapshot"]["as_is"][-1]
            command("/artifacts/AS_IS/" + activity["id"] + "/decision",
                    expected_revision=activity["revision"], decision="CONFIRM")
            command("/artifacts", kind="BUSINESS_FINDING", data={
                "problem": "Opóźnienia obsługi reklamacji",
                "activity_ids": [activity["id"]],
            })
            finding = state["snapshot"]["business_findings"][-1]
            command("/artifacts/BUSINESS_FINDING/" + finding["id"], "PATCH",
                    expected_revision=finding["revision"], data={
                        "problem": "Ryzyko opóźnień obsługi reklamacji",
                        "activity_ids": [activity["id"]],
                    })
            finding = state["snapshot"]["business_findings"][-1]
            command("/artifacts/BUSINESS_FINDING/" + finding["id"] + "/sources",
                    expected_revision=finding["revision"],
                    **{k: evidence[k] for k in ("document_id", "version_id", "page_number")})
            finding = state["snapshot"]["business_findings"][-1]
            command("/artifacts/BUSINESS_FINDING/" + finding["id"] + "/decision",
                    expected_revision=finding["revision"], decision="CONFIRM",
                    reviewed_link_ids=[link["link_id"] for link in finding["source_refs"]])
            recommendation = {"change": "Rejestrować reklamacje",
                              "finding_ids": [finding["id"]]}
            command("/artifacts", kind="RECOMMENDATION", data=recommendation)
            item = state["snapshot"]["recommendations"][-1]
            recommendation.update(expected_benefit="Widoczność terminów",
                                  tradeoff="Dodatkowa praca rejestracyjna")
            command("/artifacts/RECOMMENDATION/" + item["id"], "PATCH",
                    expected_revision=item["revision"], data=recommendation)
            item = state["snapshot"]["recommendations"][-1]
            command("/artifacts/RECOMMENDATION/" + item["id"] + "/decision",
                    expected_revision=item["revision"], decision="CONFIRM")
            command("/to-be/disposition", decision="DEFER",
                    reason="Syntetyczna próba ograniczona do analizy AS-IS.")
            finding = state["snapshot"]["business_findings"][-1]
            item = state["snapshot"]["recommendations"][-1]
            require(finding["revision"] == 3 and finding["support_status"] == "REVIEWED"
                    and finding["status"] == "CONFIRMED"
                    and finding["source_refs"][0]["checksum_sha256"] == page["checksum_sha256"]
                    and item["revision"] == 2 and item["status"] == "CONFIRMED",
                    "Artifact revision or evidence review mismatch.")
            report["checks"]["artifact_revisions"] = True

            def review():
                command("/quality/review")
                current = state["snapshot"].get("quality_assessment")
                failure = state["snapshot"].get("quality_error")
                if failure:
                    report["quality_checks"].append({"outcome": "failed", **failure})
                    raise RuntimeError("Quality review failed: " + failure["code"]
                                       + " / " + str(failure.get("diagnostic")))
                require(current and current["provider"] == "openai",
                        "Quality review failed or fell back.")
                report["quality_checks"].append({
                    "outcome": "success", "assessment_id": current["assessment_id"],
                    "prompt_version": current["prompt_version"],
                    "schema_version": current["schema_version"],
                    "invocation": current["invocation"],
                })
                require(current["prompt_version"] == "quality-artifact-v4"
                        and current["schema_version"] == "quality-findings-v3",
                        "Quality response contract version mismatch.")
                provenance(current["invocation"], "QUALITY_REVIEW")
                require(current["context_coverage"]["omitted_artifacts"] == 0,
                        "Quality context coverage incomplete.")
                return current

            def blocked_completion(reason):
                version = state["state_version"]
                try:
                    command("/complete")
                except HTTPError as exc:
                    require(exc.code == 422 and json.load(exc)["error"]["message"] == reason,
                            "Unexpected completion rejection.")
                else:
                    raise ValueError("Completion incorrectly succeeded.")
                require(request(workflow)["state_version"] == version,
                        "Rejected completion changed state.")

            assessment = review()
            require(state["snapshot"]["quality_gate"]["blocking_rule_ids"] == ["PROC-002"],
                    "Expected the deliberately missing outcome to block completion.")
            blocked_completion("INSUFFICIENT_EVIDENCE")
            report["checks"]["formal_blocker"] = True
            candidates = [candidate for candidate in assessment["findings"]
                          if candidate["severity"] == "BLOCKER"]
            require(all(known_outcome_blocker(candidate, 1) for candidate in candidates)
                    and len(candidates) <= 1, "Unexpected AI blocker requires analyst review.")
            blocker = candidates[0] if candidates else None
            if blocker:
                command("/quality/findings/" + blocker["finding_id"] + "/decision",
                        assessment_id=assessment["assessment_id"], decision="CONFIRM",
                        reason="Synthetic analyst confirms the intentionally unknown outcome.")
                require(blocker["finding_id"] in
                        state["snapshot"]["quality_gate"]["blocking_finding_ids"],
                        "Confirmed blocker not retained.")
            command("/scope", "PUT", field="outcome", text="Potwierdzona korekta",
                    expected_revision=1)
            command("/artifacts/SCOPE/outcome/decision", expected_revision=2, decision="CONFIRM")
            blocked_completion("CURRENT_ASSESSMENT_REQUIRED")
            assessment = review()
            require(not any(f["severity"] == "BLOCKER" for f in assessment["findings"]),
                    "Fresh quality review requires analyst attention.")
            if blocker:
                blocked_completion("ANALYST_CONFIRMED_BLOCKER")
                command("/quality/findings/" + blocker["finding_id"] + "/decision",
                        assessment_id=assessment["assessment_id"], decision="RESOLVE",
                        reason="Synthetic analyst confirmed the corrected process outcome at revision 2.")
            report["checks"]["analyst_blocker_resolution"] = bool(blocker)
            require(state["snapshot"]["quality_gate"]["allowed"],
                    "Mandatory quality gate not satisfied; inspect trace.")
            command("/complete")
            require(state["status"] == "COMPLETED", "Analysis not completed.")
            report["checks"]["completion"] = True
            report["technical"]["execution"] = "PASS"
            if not blocker:
                report["deviations"].append("AI_BLOCKER_NOT_OBSERVED")
            report["result"] = "PASS_WITH_DEVIATION" if report["deviations"] else "PASS"
            report["readiness"] = "ITERATE" if report["deviations"] else "REVIEW"
        except (URLError, ValueError, KeyError, TypeError) as exc:
            report["error"] = str(exc)
            raise SystemExit(f"FAIL — {exc}") from None
        finally:
            # Read-only reconciliation after failure; never redispatch a provider request.
            for key, url in (("conversation", thread), ("workflow", workflow),
                             ("budget", base + "/trial/budget")):
                try:
                    report[key] = request(url)
                except (OSError, ValueError) as exc:
                    report.setdefault("reconciliation_errors", {})[key] = type(exc).__name__
            report.setdefault("workflow", state)
            budget = (report.get("budget") or {}).get("budget")
            budget_record = report.get("budget") or {}
            reconciled = (
                budget and budget_record.get("run_id") == args.run_id
                and budget_record.get("automated") is True
                and budget["limit"] == args.max_calls and not budget["stopped"]
                and 0 <= budget["used"] <= args.max_calls
                and not report.get("reconciliation_errors")
                and (report["result"] == "FAIL" or budget["used"] == 10)
            )
            report["technical"]["reconciliation"] = "PASS" if reconciled else "FAIL"
            if not reconciled:
                report["result"] = "FAIL"
                report["readiness"] = "ITERATE"
                report.setdefault("error", "Budget or read-only reconciliation failed.")
            json.dump(report, output, ensure_ascii=False, indent=2)
            print(f"Trace: {args.output}")
            print(report["result"])
            if report["result"] == "FAIL":
                raise SystemExit("FAIL — see reconciled trace.")


if __name__ == "__main__":
    main()
