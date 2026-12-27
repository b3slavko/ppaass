"""Immutable, versioned prototype rule-set registry and deterministic evaluator."""
from app.quality.models import Rule, RuleOutcome

RULE_SET_ID = "PPAASS-MVP-BASELINE"
RULE_SET_VERSION = "1.0.0"

RULES = (
    Rule("PROC-001", "A process trigger is identified.", "trigger"),
    Rule("PROC-002", "A process outcome is identified.", "outcome"),
    Rule("PROC-003", "At least one responsible role is identified.", "roles"),
    Rule("PROC-004", "The process boundary is described.", "scope"),
)


_FACT_LABELS = {
    "trigger": "Zdarzenie uruchamiające",
    "outcome": "Rezultat procesu",
    "roles": "Role odpowiedzialne",
    "scope": "Granice procesu",
}


class RuleSetRegistry:
    def resolve(
        self,
        rule_set_id: str = RULE_SET_ID,
        version: str = RULE_SET_VERSION,
    ) -> tuple[Rule, ...]:
        if (rule_set_id, version) != (RULE_SET_ID, RULE_SET_VERSION):
            raise ValueError("Unknown immutable rule-set version.")
        return RULES


class DeterministicRuleEvaluator:
    def evaluate(
        self, facts: dict, rules: tuple[Rule, ...] = RULES
    ) -> tuple[RuleOutcome, ...]:
        outcomes = []
        for rule in rules:
            value = facts.get(rule.required_fact)
            label = _FACT_LABELS.get(rule.required_fact, rule.required_fact)
            if value is None or value == "" or value == []:
                status = "INSUFFICIENT_EVIDENCE"
                rationale = f"Brak potwierdzonej wartości pola „{label}”."
            elif value is False:
                status = "FAIL"
                rationale = f"Potwierdzone dane nie spełniają reguły dla pola „{label}”."
            elif isinstance(value, str) and value.strip().lower() in {
                "unknown", "not known", "unsupported",
            }:
                status = "INSUFFICIENT_EVIDENCE"
                rationale = f"Wartość pola „{label}” oznaczono jako nieznaną."
            elif isinstance(value, str) and value.strip().lower() in {
                "not applicable", "n/a",
            }:
                status = "NOT_APPLICABLE"
                rationale = f"Analityk oznaczył pole „{label}” jako niedotyczące procesu."
            else:
                status = "PASS"
                rationale = f"Pole „{label}” ma potwierdzoną wartość."
            outcomes.append(RuleOutcome(rule.rule_id, status, rationale))
        return tuple(outcomes)
