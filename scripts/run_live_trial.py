"""Run the fixed synthetic complaint scenario through the local PAC API."""
import argparse
import json
from pathlib import Path
from urllib.error import URLError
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


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", required=True,
                        help="Run up to six paid provider requests, using synthetic data.")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--max-calls", type=int)
    args = parser.parse_args()
    base = BASE.replace(":8000", f":{args.port}").format(project="project-local")
    headers = {"X-Analyst-ID": "analyst-local", "X-Project-ID": "project-local",
               "Content-Type": "application/json"}

    def request(url, payload=None, method=None):
        data = json.dumps(payload).encode() if payload is not None else None
        with urlopen(Request(url, data=data, headers=headers, method=method), timeout=160) as response:
            return json.load(response)

    if request(base + "/trial/mode") != {"mode": "live", "configuration": "ready"}:
        raise SystemExit("Local backend must report LIVE ready.")

    if args.max_calls is not None:
        require(request(base + "/trial/budget") == {
            "automated": True, "budget": {"limit": args.max_calls, "used": 0, "stopped": False},
        }, "Dedicated backend budget mismatch.")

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
            return state["snapshot"]["turns"][-1]

        def resolve(card, action):
            post("/proposals/" + card["id"], action=action)

        try:
            first = send(INTRO)["proposals"]
            expect = {("ANALYSIS", "NEED"), ("ANALYSIS", "CONSTRAINT"),
                      ("PROCESS", "FACT"), ("PROCESS", "PROBLEM")}
            require(len(first) == 4 and {(p["area"], p["category"]) for p in first} == expect,
                    "Expected four independent opening proposals.")
            require(all(not p["target_id"] for p in first), "Unexpected opening targets.")
            for card in first:
                resolve(card, "APPROVE")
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
                    and changes[0]["conflict"], "Expected extractor to identify the existing rule.")
            resolve(changes[0], "REJECT")
            summary = send("Podsumuj stan")
            require(summary["provider"] == "register" and summary["invocation"] is None
                    and not summary["proposals"], "Expected local read from the register.")
            require("Aktywne ustalenia (5)" in summary["reply"] and "2 dni" in summary["reply"]
                    and "5 dni" not in summary["reply"], "Register summary differs from expected.")
            def command(path, method="POST", **fields):
                nonlocal state
                state = request(workflow + path, {
                    **fields, "expected_version": state["state_version"],
                    "operation_id": str(uuid4()),
                }, method)

            for field, value in {
                "purpose": "Analiza reklamacji technicznych",
                "trigger": "Zgłoszenie błędu",
                "outcome": "Potwierdzona korekta",
                "boundary": "Od zgłoszenia do odpowiedzi",
                "roles": "Zgłaszający i opiekun procesu",
            }.items():
                command("/scope", "PUT", field=field, text=value, expected_revision=0)
                command("/artifacts/SCOPE/" + field + "/decision",
                        expected_revision=1, decision="CONFIRM")
            command("/artifacts", kind="AS_IS", data={
                "label": "Przyjęcie reklamacji mailowej", "order": 1,
                "role": "Opiekun procesu",
            })
            activity = state["snapshot"]["as_is"][-1]
            command("/artifacts/AS_IS/" + activity["id"] + "/decision",
                    expected_revision=activity["revision"], decision="CONFIRM")
            doc = request(base.rsplit("/", 1)[0] + "/documents/ingest",
                          {"filename": "approved.pdf"})
            evidence = doc["evidence_refs"][0]
            page = request(base.rsplit("/", 1)[0] + "/documents/" +
                           evidence["document_id"] + "/versions/" +
                           evidence["version_id"] + "/pages/" + str(evidence["page_number"]))
            require(page["checksum_sha256"] == evidence["checksum_sha256"],
                    "Exact PDF evidence checksum mismatch.")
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
            command("/quality/review")
            assessment = state["snapshot"].get("quality_assessment")
            require(assessment and not state["snapshot"].get("quality_error"),
                    "No current successful quality assessment returned.")
            for candidate in assessment["findings"]:
                if candidate["severity"] == "BLOCKER" and not candidate.get("disposition"):
                    command("/quality/findings/" + candidate["finding_id"] + "/decision",
                            assessment_id=assessment["assessment_id"], decision="CONFIRM",
                            reason="Synthetic test: verify explicit blocker enforcement.")
                    require(not state["snapshot"]["quality_gate"]["allowed"],
                            "Confirmed blocker did not block completion.")
                    raise ValueError("Confirmed blocker requires analyst resolution; inspect trace.")
            require(state["snapshot"]["quality_gate"]["allowed"],
                    "Mandatory quality gate not satisfied; inspect trace.")
            command("/complete")
            require(state["status"] == "COMPLETED", "Analysis not completed.")
            print("PASS — functional scenario; inspect trace for coverage and provenance")
        except (URLError, ValueError, KeyError) as exc:
            raise SystemExit(f"FAIL — {exc}") from None
        finally:
            json.dump({"conversation": request(thread), "workflow": request(workflow),
                       "budget": request(base + "/trial/budget") if args.max_calls is not None else None},
                      output, ensure_ascii=False, indent=2)
            print(f"Trace: {args.output}")


if __name__ == "__main__":
    main()
