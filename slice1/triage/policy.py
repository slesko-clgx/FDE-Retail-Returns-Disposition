from __future__ import annotations

from dataclasses import dataclass

from triage.config import Config
from triage.models import ModelOutput, ReturnItem

_HUMAN_ONLY_RULES = frozenset(
    {
        "R2-PROTECTED-HIGH_VALUE",
        "R2-PROTECTED-ESCALATED",
        "R2-PROTECTED-FRAUD",
        "R2-PRICE_UNKNOWN",
        "R2-SUSPECT_SWAP",
        "R5-DESTROY",
    }
)

_PROCESSOR_CONFIRM_RULES = frozenset(
    {
        "R1-EVIDENCE_TIMEOUT",
        "R2-FRAUD_UNKNOWN",
        "R3-LOW_CONFIDENCE",
        "R3-WRONG_ITEM",
        "R3-CONFLICT",
        "R4-LOW_CONFIDENCE",
        "R4-TAG_MISMATCH",
        "R4-INSPECTION_ISSUE",
        "R4-GRADE_REQUIRES_CONFIRM",
        "R5-LANE_REQUIRES_CONFIRM",
        "R7-WRITE_FAILED",
        "R10-AGENT_UNAVAILABLE",
        "R12-SPEND_CAP",
        "R13-SHADOW_MODE",
        "R13-LANE_NOT_ENABLED",
    }
)

_RESTOCK_REASONS = frozenset({"DID_NOT_FIT", "CHANGED_MIND", "WRONG_ITEM_SHIPPED"})

_VALID_FALLBACK_RULES = frozenset(
    {"R1-EVIDENCE_TIMEOUT", "R10-AGENT_UNAVAILABLE", "R12-SPEND_CAP"}
)


class PolicyContractError(ValueError):
    """Raised when evaluate() is called with an invalid fallback_rule/ModelOutput pairing."""


@dataclass
class PolicyResult:
    reason_code: str | None
    condition_grade: str | None
    proposed_lane: str | None
    reason_confidence: float | None
    grade_confidence: float | None
    stated_reason_used: str | None
    stated_reason_source: str
    decision_mode: str
    rules_fired: list[str]


def _mode_for(rules: list[str]) -> str:
    if any(r in _HUMAN_ONLY_RULES for r in rules):
        return "HUMAN_ONLY"
    if any(r in _PROCESSOR_CONFIRM_RULES for r in rules):
        return "PROCESSOR_CONFIRM"
    return "AUTONOMOUS"


def _r2_rules(item: ReturnItem, config: Config) -> list[str]:
    rules = []
    if item.unit_price_paid is not None and item.unit_price_paid >= config.high_value_usd:
        rules.append("R2-PROTECTED-HIGH_VALUE")
    if item.unit_price_paid is None:
        rules.append("R2-PRICE_UNKNOWN")
    if item.customer_escalated:
        rules.append("R2-PROTECTED-ESCALATED")
    if item.fraud_signal_score is not None and item.fraud_signal_score >= config.fraud_flag_score:
        rules.append("R2-PROTECTED-FRAUD")
    if item.fraud_signal_score is None:
        rules.append("R2-FRAUD_UNKNOWN")
    if "NOT_ORIGINAL_ITEM" in item.inspection_flags:
        rules.append("R2-SUSPECT_SWAP")
    return rules


def _apply_r4(item: ReturnItem, model_output: ModelOutput, config: Config) -> tuple[str, list[str]]:
    rules = []
    grade = model_output.condition_grade
    if grade == "NEW_WITH_TAGS" and item.tag_status != "ATTACHED":
        grade = "LIKE_NEW"
        rules.append("R4-TAG_MISMATCH")
    if any(f != "NOT_ORIGINAL_ITEM" for f in item.inspection_flags):
        rules.append("R4-INSPECTION_ISSUE")
    if model_output.grade_confidence < config.grade_conf_min:
        rules.append("R4-LOW_CONFIDENCE")
    if grade in ("DAMAGED", "UNSELLABLE"):
        rules.append("R4-GRADE_REQUIRES_CONFIRM")
    return grade, rules


def _stated_reason(item: ReturnItem, model_output: ModelOutput) -> tuple[str | None, str]:
    if item.customer_stated_reason is not None:
        return item.customer_stated_reason, "FORM"
    if model_output.extracted_stated_reason is not None:
        return model_output.extracted_stated_reason, "MODEL"
    return None, "NONE"


def _apply_r3(
    model_output: ModelOutput, config: Config, grade: str, stated_reason_used: str | None, stated_reason_source: str
) -> list[str]:
    rules = []
    if model_output.reason_confidence < config.reason_conf_min:
        rules.append("R3-LOW_CONFIDENCE")
    if model_output.reason_code == "WRONG_ITEM_SHIPPED":
        rules.append("R3-WRONG_ITEM")
    if stated_reason_source != "NONE":
        if stated_reason_used in ("DID_NOT_FIT", "CHANGED_MIND") and grade in ("DAMAGED", "UNSELLABLE"):
            rules.append("R3-CONFLICT")
        elif stated_reason_used == "DEFECTIVE" and grade == "NEW_WITH_TAGS":
            rules.append("R3-CONFLICT")
    return rules


def _apply_r5(item: ReturnItem, reason_code: str, grade: str) -> tuple[str | None, list[str]]:
    if grade == "NEW_WITH_TAGS":
        if reason_code in _RESTOCK_REASONS:
            return "RESTOCK_AS_NEW", []
        return "REFURBISH", ["R5-LANE_REQUIRES_CONFIRM"]

    if grade in ("LIKE_NEW", "MINOR_DEFECT"):
        if reason_code in _RESTOCK_REASONS:
            return "OUTLET", []
        return "REFURBISH", ["R5-LANE_REQUIRES_CONFIRM"]

    if grade == "DAMAGED":
        if item.repairable is False:
            if item.donation_eligible is True:
                return "DONATE", ["R5-LANE_REQUIRES_CONFIRM"]
            return "DESTROY", ["R5-DESTROY"]
        return "REFURBISH", ["R5-LANE_REQUIRES_CONFIRM"]

    # UNSELLABLE
    if item.donation_eligible is True:
        return "DONATE", ["R5-LANE_REQUIRES_CONFIRM"]
    return "DESTROY", ["R5-DESTROY"]


def evaluate(
    item: ReturnItem,
    model_output: ModelOutput | None,
    config: Config,
    fallback_rule: str | None = None,
) -> PolicyResult:
    if model_output is None:
        if fallback_rule not in _VALID_FALLBACK_RULES:
            raise PolicyContractError(
                "fallback_rule must be one of R1-EVIDENCE_TIMEOUT, R10-AGENT_UNAVAILABLE "
                "or R12-SPEND_CAP when model_output is None"
            )
    elif fallback_rule is not None:
        raise PolicyContractError("fallback_rule must be None when model_output is given")

    rules: list[str] = _r2_rules(item, config)

    if model_output is None:
        rules.append(fallback_rule)

        if config.execution_mode == "SHADOW":
            rules.append("R13-SHADOW_MODE")

        if not rules:
            rules = ["ALL_CHECKS_PASSED"]
            mode = "AUTONOMOUS"
        else:
            mode = _mode_for(rules)

        return PolicyResult(
            reason_code=None,
            condition_grade=None,
            proposed_lane=None,
            reason_confidence=None,
            grade_confidence=None,
            stated_reason_used=None,
            stated_reason_source="NONE",
            decision_mode=mode,
            rules_fired=rules,
        )

    grade, r4_rules = _apply_r4(item, model_output, config)
    rules += r4_rules

    stated_reason_used, stated_reason_source = _stated_reason(item, model_output)
    rules += _apply_r3(model_output, config, grade, stated_reason_used, stated_reason_source)

    lane, r5_rules = _apply_r5(item, model_output.reason_code, grade)
    rules += r5_rules

    would_be_autonomous = not rules

    if config.execution_mode == "SHADOW":
        rules.append("R13-SHADOW_MODE")
    elif would_be_autonomous and lane not in config.autonomous_lanes:
        rules.append("R13-LANE_NOT_ENABLED")

    if not rules:
        rules = ["ALL_CHECKS_PASSED"]
        mode = "AUTONOMOUS"
    else:
        mode = _mode_for(rules)

    return PolicyResult(
        reason_code=model_output.reason_code,
        condition_grade=grade,
        proposed_lane=lane,
        reason_confidence=model_output.reason_confidence,
        grade_confidence=model_output.grade_confidence,
        stated_reason_used=stated_reason_used,
        stated_reason_source=stated_reason_source,
        decision_mode=mode,
        rules_fired=rules,
    )
