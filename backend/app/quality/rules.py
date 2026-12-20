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
            if value is None or value == "" or value == []:
                status = "INSUFFICIENT_EVIDENCE"
                rationale = f"No validated evidence supplied for '{rule.required_fact}'."
            elif value is False:
                status = "FAIL"
                rationale = f"Validated process facts explicitly fail '{rule.required_fact}'."
            elif isinstance(value, str) and value.strip().lower() in {
                "unknown", "not known", "unsupported",
            }:
                status = "INSUFFICIENT_EVIDENCE"
                rationale = f"The '{rule.required_fact}' fact is explicitly unknown."
            elif isinstance(value, str) and value.strip().lower() in {
                "not applicable", "n/a",
            }:
                status = "NOT_APPLICABLE"
                rationale = "The analyst marked this fact not applicable."
            else:
                status = "PASS"
                rationale = f"Validated process input contains '{rule.required_fact}'."
            outcomes.append(RuleOutcome(rule.rule_id, status, rationale))
        return tuple(outcomes)
