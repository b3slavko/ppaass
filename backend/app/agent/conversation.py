"""One trial thread per workflow. Only project data contains conversational text."""

import json
from dataclasses import asdict
from time import monotonic
from uuid import uuid4

from app.agent.artifacts import ArtifactSnapshot, now
from app.agent.context import FINDING_REQUEST_SOURCE, MAX_CONTEXT_CHARS
from app.agent.errors import WorkflowConflict, WorkflowPolicyError
from app.agent.evidence_first_service import save_source_turn
from app.agent.knowledge_capture_intake import conversation_capture
from app.agent.knowledge_integration import admit_turn, routine_spans
from app.agent.knowledge_policy import Context, Evidence
from app.agent.knowledge_reasoning import SEGMENT, observation_context
from app.agent.knowledge_review import (
    confirm_entries,
    confirmation_source_current,
    defer_proposals,
    parse_confirmation,
    parse_deferral,
)
from app.agent.knowledge_v2 import source_spans
from app.agent.ports import CandidateSuggestions
from app.agent.trial_coach import PROMPT, SCHEMA
from app.agent.trial_findings import activity_context, save_trial_finding
from app.agent.trial_memory import (
    decision_context,
    expanded_context,
    history_segments,
    project_context,
)
from app.agent.trial_proposals import Proposal, prepare, resolve, restore, save_entry
from app.agent.trial_register import (
    coach_history,
    register_summary,
    rejection_notice,
    summary_request,
)
from app.agent.trial_scope import SCOPE_SOURCE_ID, save_scope_proposal, scope_summary
from app.ai.gateway import AIError
from app.config import settings


def mock_reply(message, history, activities=()):
    """Scripted prompts for exercising the workspace without provider dispatch."""
    query = message.casefold()
    # Deterministic two-field fixture for exercising the same review path offline.
    if query.startswith(("ustalam:", "problem:")):
        problem = query.startswith("problem:")
        topic, _, text = message[8:].partition("=")
        topic, text = topic.strip(), text.strip()
        if (topic.isprintable() and 0 < len(topic) <= 80 and 0 < len(text) <= 500):
            activity = activities[0] if problem and len(activities) == 1 else None
            proposal = Proposal(
                category="PROBLEM" if problem else "DECISION",
                area="PROCESS" if problem else "ANALYSIS",
                status="OPEN" if problem else "DECISION",
                activity=activity, topic=topic, text=text, quote=message,
                conflict=False, target_id=0, recommendation="",
                impact="Sprawdź zależne materiały przed zmianą.",
            )
            return CandidateSuggestions(
                ("Propozycja czeka na decyzję analityka.",), model="trial-script-v1",
                prompt_version="mock-trial-v2", schema_version="trial-reply-v3",
                proposals=(proposal,),
            )
    if settings.knowledge_policy_version in ("v2", "v3") and (typed_spans := source_spans(message)):
        return CandidateSuggestions(
            ("Przechodzimy do kolejnego elementu procesu.",), model="trial-script-v1",
            prompt_version="mock-trial-v2", schema_version="trial-reply-v3",
            proposals=tuple(Proposal(
                category=span.assertion.category,
                area="ANALYSIS" if span.assertion.category == "DECISION" else "PROCESS",
                status="OPEN" if span.assertion.modality == "UNKNOWN" else span.assertion.modality,
                topic=span.assertion.topic, text=span.text, quote=message,
                conflict=False, target_id=0, recommendation="", impact="Opis procesu.",
            ) for span in typed_spans[:4]),
            warnings=("PROPOSAL_LIMIT_EXCEEDED",) if len(typed_spans) > 4 else (),
        )
    if spans := routine_spans(message):
        return CandidateSuggestions(
            ("Przechodzimy do kolejnego elementu procesu.",), model="trial-script-v1",
            prompt_version="mock-trial-v2", schema_version="trial-reply-v3",
            proposals=tuple(Proposal(
                category="FACT", area="PROCESS", status="DECLARED",
                topic=topic, text=value, quote=message,
                conflict=False, target_id=0, recommendation="", impact="Opis procesu.",
            ) for _, value, topic in spans),
        )
    prompts = [
        "Najpierw ustalimy cel i źródła, potem interesariuszy i plan, a kartę analizy "
        "przedstawimy sponsorowi. Jakie materiały masz już do dyspozycji?",
        "Kto zna codzienny przebieg procesu i kto może zatwierdzić jego zakres?",
        "Zaplanujmy weryfikację z uczestnikiem procesu. Jaki przykład zadania możemy "
        "wspólnie prześledzić od początku do końca?",
        "Przed spotkaniem ze sponsorem ustalmy miernik i termin. Jaką decyzję mają "
        "umożliwić wyniki analizy?",
    ]
    if "mail" in query:
        answer = (
            "Temat: Weryfikacja przebiegu procesu\n\nDzień dobry,\n"
            "czy możemy prześledzić jeden zanonimizowany przypadek i omówić wyjątki? "
            "Proszę też o definicję miernika i przykładowy raport.\nDziękuję."
        )
    elif "agenda" in query:
        answer = (
            "Spotkanie ze sponsorem · 30 min\n5 min — cel i decyzja biznesowa\n"
            "10 min — zakres, materiały i mierniki\n10 min — zespół i harmonogram\n"
            "5 min — akceptacja karty analizy lub lista poprawek."
        )
    elif "podsum" in query:
        accepted = [t["reply"] for t in history if t["reviews"]
                    and t["reviews"][-1]["decision"] == "ACCEPT"]
        answer = (f"Liczba wymian: {len(history)}. Zaakceptowane wskazówki: "
                  f"{len(accepted)}. Sprawdź z właścicielem procesu zakres i mierniki.")
    else:
        answer = prompts[min(len(history), len(prompts) - 1)]
    return CandidateSuggestions((answer,), model="trial-script-v1", prompt_version="mock-trial-v1")


def apply_turn(service, context, workflow_id, version, operation_id, data, turn_id=None):
    if not settings.knowledge_mode_compatible:
        raise WorkflowPolicyError("Incompatible knowledge policy and AI mode.")
    if settings.knowledge_policy_version == "v4" and turn_id is None and "message" in data:
        return save_source_turn(service, context, workflow_id, version, operation_id, data)
    repo = service.repository
    record = service.get(workflow_id, context)
    if "evidence_first" in record.snapshot or settings.knowledge_policy_version == "v4":
        raise WorkflowPolicyError("Use V4 evidence tasks and explicit artifact commands.")
    memory_edit = any(
        key in data for key in ("topic", "proposal_id", "restore_version", "activity_label")
    )
    payload = {"command": "trial_memory" if memory_edit else "conversation",
               "expected_version": version,
               "turn_id": turn_id, "data": data}
    replay = repo.replay_record(record, operation_id, payload)
    if replay is not None:
        if turn_id is None and not memory_edit:
            code = replay.snapshot["turns"][-1].get("error_code")
            if code:
                raise AIError(code, "Trial attempt failed. Check saved state.")
        return replay
    if record.state_version != version:
        raise WorkflowConflict()
    if record.status == "COMPLETED":
        raise WorkflowPolicyError("Completed analyses are read-only.")
    if record.state_version > 1 and "turns" not in record.snapshot:
        raise WorkflowPolicyError("Start a separate trial to preserve the existing analysis.")
    domain = ArtifactSnapshot(record.snapshot, context.analyst_id)
    snapshot = domain.snapshot
    turns = snapshot.setdefault("turns", [])
    failure = None
    diagnostic = None
    if memory_edit:
        stamp = {"at": now(), "state_version": version + 1, "operation_id": operation_id,
                 "author": context.analyst_id}
        events = snapshot.setdefault("memory_events", [])
        prior_events = list(events)
        if "activity_label" in data:
            order = max((a["order"] for a in snapshot["as_is"]), default=0) + 1
            domain.create("AS_IS", {"label": data["activity_label"].strip(), "order": order})
        elif "finding" in data:
            save_trial_finding(service, context.project_id, domain, turns, data, stamp)
        elif "restore_version" in data:
            restore(events, data["restore_version"], stamp, entry_id=data.get("entry_id"))
        elif "scope" in data and "proposal_id" in data:
            save_scope_proposal(domain, turns, data, stamp)
        elif "proposal_id" in data:
            resolve(turns, events, data, stamp)
        else:
            save_entry(events, data, stamp)
        if events != prior_events and any(e.get("knowledge_policy") for e in prior_events):
            domain.invalidate_quality()
    elif turn_id is not None:
        target = next((t for t in turns if t["id"] == turn_id), None)
        if target is None or target.get("error_code"):
            raise WorkflowPolicyError("Unknown turn.")
        target["reviews"].append({
            **data, "at": now(), "state_version": version + 1, "operation_id": operation_id,
        })
    else:
        message = data["message"]
        if not message.strip():
            raise WorkflowPolicyError("Message cannot be blank.")
        events = snapshot.get("memory_events", [])
        finding_requested = data.get("request_finding", False)
        confirmation = parse_confirmation(message)
        deferral = parse_deferral(message)
        if confirmation is not None or deferral is not None:
            if finding_requested:
                raise WorkflowPolicyError("Review knowledge separately from a finding request.")
            if any(turn["mode"] != settings.ai_mode for turn in turns):
                raise WorkflowConflict("Start a new trial after changing AI mode.")
            confirmation_id = str(uuid4())
            stamp = {"at": now(), "state_version": version + 1, "operation_id": operation_id,
                     "author": context.analyst_id}
            if confirmation is not None:
                count = confirm_entries(
                    snapshot, confirmation, stamp, confirmation_id,
                    project_id=record.project_id, analysis_id=record.analysis_id,
                    source_current=lambda entry: confirmation_source_current(
                        repo, snapshot, record.project_id, entry, workflow_id=record.id,
                    ),
                )
                domain.invalidate_quality()
                reply = f"Potwierdzono ustalenia: {count}. Zapisano decyzję analityka."
                action, refs = "CONFIRM", confirmation
            else:
                count = defer_proposals(snapshot, deferral, stamp, confirmation_id)
                reply = f"Odłożono propozycje: {count}. Pozostają do rozstrzygnięcia."
                action, refs = "DEFER", deferral
            turns.append({
                "id": confirmation_id, "operation_id": operation_id,
                "state_version": version + 1, "started_at": stamp["at"], "finished_at": now(),
                "duration_ms": 0, "mode": settings.ai_mode, "message": message,
                "knowledge_policy_version": settings.knowledge_policy_version,
                "reply": reply,
                "error_code": None, "outcome": "success", "warnings": [], "provider": "register",
                "model": "local", "prompt_version": "knowledge-confirm-v1",
                "schema_version": "register-text-v1", "invocation": None,
                "reviews": [], "proposals": [], "context": [],
                "knowledge_review": {"action": action, "actor_type": "HUMAN",
                                     "entries": [list(ref) for ref in refs]},
            })
            record.snapshot = snapshot
            record.step = "CONVERSATION"
            return repo.save(record, version, operation_id, payload, {"next_version": version + 1})
        local = not finding_requested and summary_request(message)
        history = [] if local else list(coach_history(turns, events))
        coverage = None
        if not local and expanded_context(events):
            memory, coverage = project_context(events, message, version)
        else:
            memory = "" if local and expanded_context(events) else decision_context(events)
        activities = activity_context(snapshot)
        coverage_text = json.dumps(coverage, ensure_ascii=False) if coverage else ""
        budget = (MAX_CONTEXT_CHARS - len(message) - len(memory) - len(activities)
                  - len(coverage_text))
        scope = snapshot.get("scope", {})
        scope_context = scope_summary(scope, min(budget, 2000))
        budget -= len(scope_context)
        observation_wire, observation_coverage = "", None
        if settings.knowledge_policy_version == "v3" and not local:
            observation_wire, observation_coverage = observation_context(
                snapshot, record.project_id, record.analysis_id, message, max(0, budget),
            )
            budget -= len(observation_wire)
        segments = [
            {"project_id": context.project_id, "source_id": source,
             "source_version": str(version), "content": content}
            for source, content in history_segments(history, budget)
        ]
        if activities:
            segments.append({
                "project_id": context.project_id, "source_id": "trial-activities-v1",
                "source_version": str(version), "content": activities,
            })
        if scope_context:
            segments.append({
                "project_id": context.project_id, "source_id": SCOPE_SOURCE_ID,
                "source_version": str(version), "content": scope_context,
            })
        if coverage_text:
            segments.append({
                "project_id": context.project_id, "source_id": "trial-knowledge-coverage-v1",
                "source_version": str(version), "content": coverage_text,
            })
        if observation_wire:
            segments.append({"project_id": context.project_id, "source_id": SEGMENT,
                             "source_version": str(version), "content": observation_wire})
        if memory:
            segments.append({
                "project_id": context.project_id, "source_id": "trial-decisions-v3",
                "source_version": str(version), "content": memory,
            })
        segments.append({
            "project_id": context.project_id,
            "source_id": FINDING_REQUEST_SOURCE if finding_requested else "analyst",
            "source_version": str(version), "content": message,
        })
        task = service.context_builder.build(context, "TRIAL", segments)
        mode = settings.ai_mode
        if any(turn["mode"] != mode for turn in turns):
            raise WorkflowConflict("Start a new trial after changing AI mode.")
        started = now()
        clock = monotonic()
        repo.session.rollback()
        try:
            if local:
                result = CandidateSuggestions(
                    (register_summary(events, scope),), provider="register", model="local",
                    prompt_version="register-v2", schema_version="register-text-v1",
                )
            elif mode == "mock":
                result = mock_reply(message, turns, json.loads(activities) if activities else ())
            else:
                result = service.agent.suggest_next_questions(task)
        except AIError as exc:
            # Persist the attempted turn for reconciliation, never raw exception text.
            failure = exc.code
            diagnostic = exc.diagnostic
            result = CandidateSuggestions(
                (), provider="openai", model=settings.ai_coach_model or settings.ai_model,
                prompt_version=PROMPT, schema_version=SCHEMA, invocation=exc.invocation,
            )
        elapsed = round((monotonic() - clock) * 1000)
        record = service.get(workflow_id, context)
        if record.state_version != version:
            raise WorkflowConflict()
        reply = None if failure else (
            rejection_notice(turns, events, result.references) + result.suggestions[0]
        )
        capture_v3 = settings.knowledge_policy_version == "v3"
        suppressed = [] if capture_v3 else None
        turn = {
            "proposals": prepare(snapshot.get("memory_events", []), result.proposals,
                                 suppressed=suppressed),
            "id": str(uuid4()), "operation_id": operation_id, "state_version": version + 1,
            "started_at": started, "finished_at": now(), "duration_ms": elapsed,
            "mode": mode, "message": message, "reply": reply,
            "knowledge_policy_version": settings.knowledge_policy_version,
            "finding_requested": finding_requested,
            "error_code": failure, "diagnostic": diagnostic, "warnings": list(result.warnings),
            "outcome": "failed" if failure else ("partial" if result.warnings else "success"),
            "provider": result.provider, "model": result.model,
            "prompt_version": result.prompt_version, "schema_version": result.schema_version,
            "references": result.references,
            "invocation": result.invocation, "extraction": result.extraction, "reviews": [],
            "context": [asdict(segment) for segment in task.segments],
            **({"knowledge_context": coverage} if coverage else {}),
            **({"observation_context": observation_coverage}
               if observation_coverage is not None else {}),
        }
        if suppressed:
            turn["capture_only_candidates"] = suppressed
        turns.append(turn)
        typed_v2 = settings.knowledge_policy_version in ("v2", "v3")
        partial_limit_only = (typed_v2 and set(result.warnings) == {"PROPOSAL_LIMIT_EXCEEDED"})
        if (not failure and (not result.warnings or partial_limit_only)
                and not finding_requested and not local):
            policy_context = Context(record.project_id, record.analysis_id, record.state_version,
                                     version, True, record.status == "COMPLETED")
            typed_spans = source_spans(message) if typed_v2 else []
            spans = ([(span.offset, span.text, span.assertion.topic) for span in typed_spans]
                     if typed_v2 else routine_spans(message))
            evidence_by_text = {
                value: Evidence(record.project_id, record.analysis_id, turn["id"],
                                str(version + 1), "message" if len(spans) == 1
                                else f"message:{offset}:{len(value)}", value, "ANALYST", True)
                for offset, value, _ in spans
            }
            stamp = {"at": now(), "state_version": version + 1, "operation_id": operation_id,
                     "author": context.analyst_id}
            count = 0
            # A complete routine message must have a card for every source span.
            extracted = {item.text for item in result.proposals}
            complete_coverage = (len(result.proposals) == len(evidence_by_text)
                                 and extracted == set(evidence_by_text))
            missing = [span for span in typed_spans if span.text not in extracted]
            partial_safe = (
                partial_limit_only and bool(typed_spans) and len(result.proposals) == 4
                and len(extracted) == 4 and extracted < set(evidence_by_text)
                and all(span.assertion.modality in ("DECLARED", "UNKNOWN", "HYPOTHESIS")
                        and span.assertion.category in ("FACT", "QUESTION", "PROBLEM", "CONSTRAINT")
                        for span in typed_spans)
            )
            if typed_v2 and typed_spans:
                turn["knowledge_source_coverage"] = {
                    "total": len(typed_spans),
                    "matched": len(extracted & set(evidence_by_text)),
                    "missing": [{"offset": span.offset, "length": len(span.text)}
                                for span in missing],
                    "status": "REVIEWED" if complete_coverage else "PARTIAL",
                }
            if complete_coverage or partial_safe:
                count = admit_turn(snapshot, turn, policy_context,
                                   lambda card: evidence_by_text.get(card["text"]), stamp)
            if evidence_by_text and not complete_coverage:
                turn["warnings"].append("KNOWLEDGE_SOURCE_COVERAGE_REVIEW")
                turn["outcome"] = "partial"
            if count:
                domain.invalidate_quality()
                turn["reply"] += (
                    f"\n\n**Automatyczne operacje wiedzy: {count}.** "
                    "Informacje robocze, niepotwierdzone."
                )
        if capture_v3 and not local:
            conversation_capture(domain, turn, record, context.analyst_id, {
                "state_version": version+1, "operation_id": operation_id, "at": now(),
            })
    record.snapshot = snapshot
    record.step = "CONVERSATION"
    saved = repo.save(record, version, operation_id, payload, {"next_version": version + 1})
    if failure:
        raise AIError(failure, "Trial attempt failed. Check saved state.")
    return saved
