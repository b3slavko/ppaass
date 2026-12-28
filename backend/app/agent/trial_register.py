"""Read-only trial register and checks against the current workflow snapshot."""
import re
from collections import Counter

from app.agent.trial_memory import area_of, register
from app.agent.trial_scope import scope_summary

AREAS = {"ANALYSIS": "Organizacja analizy", "PROCESS": "Analizowany proces"}
STATUSES = {
    "OPEN": "Wymaga potwierdzenia", "DECLARED": "Informacja deklarowana",
    "CONFIRMED": "Fakt potwierdzony", "DECISION": "Decyzja zatwierdzona",
    "HYPOTHESIS": "Hipoteza",
}
TOPICS = {
    "deadline": "Termin i harmonogram", "scope": "Zakres", "metrics": "Mierniki",
    "meetings": "Spotkania", "team": "Zespół", "risks": "Ryzyka", "preference": "Styl pracy",
}


def summary_request(message: str) -> bool:
    # Full match only. A compound request for new work must reach the coach.
    text = " ".join(message.lower().split()).rstrip(".?!")
    return bool(re.fullmatch(
        r"(?:podsumuj|pokaż|wyświetl) (?:stan(?: wiedzy)?|rejestr(?: wiedzy)?|"
        r"(?:wszystkie )?(?:aktualne )?ustalenia)"
        r"(?:,? (?:z podziałem na (?:obszary|analizę i proces)|"
        r"oddzielając ustalenia dotyczące organizacji analizy od reguł i informacji "
        r"dotyczących analizowanego procesu))?"
        r"(?: ze statusami|[.,]? uwzględnij status(?: potwierdzenia)? każdej informacji)?",
        text,
    ))


def register_summary(events: list[dict], scope: dict | None = None) -> str:
    current = [e for e in register(events).values() if e["status"] != "WITHDRAWN"]
    counts = Counter(e["status"] for e in current if e["area"] in AREAS)
    lines = [f"Aktywne ustalenia ({counts.total()})"]
    for area, label in AREAS.items():
        rows = [e for e in current if e["area"] == area]
        lines.extend(["", f"{label} ({len(rows)})"])
        for row in rows:
            topic = TOPICS.get(row["topic"], row["topic"])
            label = STATUSES[row["status"]]
            if row.get("knowledge_policy"):
                label = {"OPEN": "Niewiadoma — nierozstrzygnięta",
                         "HYPOTHESIS": "Hipoteza robocza — niezweryfikowana"}.get(
                    row["status"], "Robocze — zapis automatyczny",
                )
            elif row.get("human_confirmation"):
                label = "Potwierdzone przez analityka — deklaracja"
            lines.append(f'• {topic} · {label}\n  {row["text"]}')
    lines.extend(["", "Statusy"])
    lines.extend(f"{label} ({counts[key]})" for key, label in STATUSES.items())
    pending = len(current) - counts.total()
    if pending:
        lines.append(f"Poza bilansem · do klasyfikacji ({pending})")
    if scope:
        lines.extend(["", "Zakres procesu", scope_summary(scope)])
    return "\n".join(lines)


def coach_history(turns, events):
    active = register(events)
    for turn in turns:
        if (turn.get("error_code") or turn.get("source_review")
                or turn.get("provider") == "register"):
            continue
        rejected = []
        for card in turn.get("proposals", []):
            if (card.get("resolution") or {}).get("action") != "REJECT":
                continue
            area = area_of(card)
            current = active.get((area, card["topic"].casefold()))
            if current and current["status"] == "WITHDRAWN":
                current = None
            rejected.append({"area": area, "topic": card["topic"], "action": "REJECT",
                             "rejected_text": card["text"],
                             "current_entry_id": current["entry_id"] if current else None,
                             "current_text": current["text"] if current else None})
        yield {"message": turn["message"], "reply": turn["reply"],
               "rejected": rejected, "review": turn["reviews"][-1] if turn["reviews"] else None}


def valid_references(refs, memory):
    active = {e["entry_id"]: e for area, group in memory.items() if area in AREAS
              for e in group.values()}
    if not isinstance(refs, list):
        return False
    for ref in refs:
        if not isinstance(ref, dict) or type(ref.get("entry_id")) is not int:
            return False
        entry = active.get(ref["entry_id"])
        if not entry or ref != {key: entry[key] for key in ("entry_id", "text", "status")}:
            return False
    return True


def rejection_notice(turns, events, references):
    """Show an unresolved entry's rejection using recorded decisions."""
    cited = {ref["entry_id"] for ref in references or ()}
    if not cited:
        return ""
    active = {e["entry_id"]: e for e in register(events).values()
              if e["status"] != "WITHDRAWN" and e["entry_id"] in cited}
    for turn in reversed(turns):
        for card in turn.get("proposals", []):
            decision = card.get("resolution") or {}
            entry = active.get(card.get("target_id"))
            if (decision.get("action") == "REJECT" and entry
                    and entry["state_version"] == card["base_version"]):
                return ("**Decyzja w rejestrze.** Analityk odrzucił proponowaną zmianę "
                        "przywołanego ustalenia. Odrzucona wartość nie wchodzi do wymagań. "
                        "Aktualny wpis zachowuje wartość i status z rejestru.\n\n")
    return ""
