"""Cross-stage regressions for the three technical development cases."""
import json

import pytest
from app.agent.errors import WorkflowPolicyError
from app.agent.evidence_first import Fragment, build_pack
from app.agent.evidence_live_inline import indexed_context
from app.agent.evidence_synthesis import validate_stage_output


@pytest.fixture
def case():
    rows = [
        ("ACTION", "Pracownik przyjmuje sprzęt."),
        ("END", "Po zgodnym zwrocie pracownik zamyka sprawę."),
        ("ACTION", "Przy braku części pracownik otwiera wyjątek."),
        ("RULE", "Termin to 15 dni od wysyłki."),
        ("RULE", "Szablon wymaga 10 dni od odbioru."),
        ("HISTORY", "Dawniej stosowano 7 dni."),
        ("GAP", "Nie wiadomo, kto przejmuje sprawę."),
        ("PROPOSAL", "Zaproponowano pauzę KPI."),
        ("APPROVAL", "Opłatę mogą zatwierdzić tylko rozliczenia."),
    ]
    snippets = [Fragment("project", "analysis", "ANALYST_TURN", str(i), "1", 1, "message", t)
                for i, (_, t) in enumerate(rows)]
    pack = build_pack("project", "analysis", 1, "AS_IS_DRAFT", "", snippets, [])
    ctx, _ = indexed_context(pack)
    by_text = {v: k for e in ctx["excerpts"] for k, v in e["spans"].items()}
    ids = [by_text[t] for _, t in rows]
    wire = {
        "task": "AS_IS_DRAFT",
        "extraction": [{"source": by_text[t], "status": kind, "statement": t,
                        "actor": "Pracownik" if kind in ("ACTION", "END") else None}
                       for kind, t in rows],
        "review": {
            "conflicts": [{"left": ids[3], "right": ids[4], "question": "Który termin?"}],
            "gaps": [{"source": ids[6], "question": "Kto przejmuje?"}],
            "decisions": [{"source": ids[8], "question": "Czy rozliczenia zatwierdzą opłatę?"}],
        },
        "flow": [{"source": ids[0], "next_actions": ids[1:3]},
                 {"source": ids[1], "next_actions": []},
                 {"source": ids[2], "next_actions": []}],
    }
    return {"pack": pack, "live": {"config_version": "v4-experiment-wire-v8"}}, wire, ids


def test_branch_and_review(case):
    stage, wire, _ = case
    draft = validate_stage_output(stage, json.dumps(wire))
    start, end, exception = draft["items"]
    assert start["next_keys"] == ["S2", "S3"]
    assert end["field_status"]["next_keys"] == "SOURCE_LINKED"
    assert exception["field_status"]["next_keys"] == "UNCERTAIN"
    assert [e["kind"] for e in draft["exceptions"][:3]] == [
        "CONFLICT", "DECISION_REQUIRED", "MISSING"]
    assert len(draft["exceptions"][0]["excerpt_ids"]) == 2
    assert start["role"] == "Pracownik" and not draft["semantic_verified"]


@pytest.mark.parametrize("i", [3, 5, 6, 7, 8])
def test_conflict_requires_two_distinct_current_accounts(case, i):
    stage, wire, ids = case
    wire["review"]["conflicts"][0]["right"] = ids[i]
    with pytest.raises(WorkflowPolicyError):
        validate_stage_output(stage, json.dumps(wire))


@pytest.mark.parametrize("error", ["historic", "proposal", "gap", "duplicate", "absent",
                                   "missing-side", "extra-side", "after-end", "false-decision"])
def test_invalid_cross_stage_reference(case, error):
    stage, wire, ids = case
    if error in ("historic", "proposal", "gap"):
        wire["flow"][2]["source"] = ids[{"historic": 5, "proposal": 7, "gap": 6}[error]]
    elif error == "duplicate":
        wire["extraction"].append(wire["extraction"][0])
    elif error == "absent":
        wire["extraction"][5]["source"] = "R96"
    elif error == "missing-side":
        del wire["review"]["conflicts"][0]["right"]
    elif error == "extra-side":
        wire["review"]["conflicts"][0]["extra"] = ids[5:]
    elif error == "after-end":
        wire["flow"][1]["next_actions"] = [ids[2]]
    else:
        wire["review"]["decisions"][0]["source"] = ids[7]
    with pytest.raises(WorkflowPolicyError):
        validate_stage_output(stage, json.dumps(wire))


def test_unselected_activity_is_visible_and_unlinked(case):
    stage, wire, ids = case
    wire["flow"].pop()
    wire["flow"][0]["next_actions"].pop()
    draft = validate_stage_output(stage, json.dumps(wire))
    assert any(e["kind"] == "COVERAGE" and ids[2] in e["question"] for e in draft["exceptions"])
    assert draft["items"][0]["field_status"]["next_keys"] == "UNCERTAIN"
    wire["flow"][0]["next_actions"].append(ids[2])
    with pytest.raises(WorkflowPolicyError):
        validate_stage_output(stage, json.dumps(wire))


def test_v7_indexed_history_contract():
    from app.agent.evidence_first import digest
    from app.agent.evidence_live_inline import WIRE_V7
    from app.ai.v4_live_preflight import wire_contract

    _, _, output, system = wire_contract("AS_IS_DRAFT", config_version=WIRE_V7)
    assert digest(system) == "70acf0b1389dc733cb16c18274cafbf0ed2f7cb34a9cc22c145c235e7e9e4f89"
    assert digest(output) == "f8a22f43b21c8a9869c1f2e7fb1bc7d6b683af31facf0ed54e10513bcc7f989c"
