from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import pytest

from triage.config import Config
from triage.models import ModelOutput
from triage.policy import PolicyContractError, evaluate

from .conftest import base_item


def model(**overrides) -> ModelOutput:
    defaults = dict(
        reason_code="DID_NOT_FIT",
        reason_confidence=0.95,
        grade_confidence=0.95,
        condition_grade="NEW_WITH_TAGS",
        extracted_stated_reason=None,
        rationale="Looks new",
        evidence_photo_ids=["p-front"],
    )
    defaults.update(overrides)
    return ModelOutput(**defaults)


def live_config(**overrides) -> Config:
    defaults = dict(execution_mode="LIVE", autonomous_lanes=frozenset({"OUTLET", "RESTOCK_AS_NEW"}))
    defaults.update(overrides)
    return Config(**defaults)


# --- Worked example 1: happy path ---------------------------------------


def test_happy_path_is_autonomous():
    item = base_item()
    result = evaluate(item, model(), live_config())
    assert result.rules_fired == ["ALL_CHECKS_PASSED"]
    assert result.decision_mode == "AUTONOMOUS"
    assert result.proposed_lane == "RESTOCK_AS_NEW"
    assert result.condition_grade == "NEW_WITH_TAGS"
    assert result.reason_code == "DID_NOT_FIT"
    assert result.stated_reason_used == "DID_NOT_FIT"
    assert result.stated_reason_source == "FORM"


# --- R2 acceptance -------------------------------------------------------


def test_r2_price_just_under_high_value_with_fraud_score_gives_human_only():
    item = base_item(unit_price_paid=Decimal("149.99"), fraud_signal_score=0.50)
    result = evaluate(item, model(), live_config())
    assert result.decision_mode == "HUMAN_ONLY"
    assert "R2-PROTECTED-FRAUD" in result.rules_fired
    assert "R2-PROTECTED-HIGH_VALUE" not in result.rules_fired


def test_r2_price_at_high_value_threshold():
    item = base_item(unit_price_paid=Decimal("150.00"), fraud_signal_score=0.0)
    result = evaluate(item, model(), live_config())
    assert "R2-PROTECTED-HIGH_VALUE" in result.rules_fired
    assert result.decision_mode == "HUMAN_ONLY"


def test_r2_null_fraud_score_never_gives_autonomous():
    item = base_item(fraud_signal_score=None)
    result = evaluate(item, model(), live_config())
    assert result.decision_mode != "AUTONOMOUS"
    assert "R2-FRAUD_UNKNOWN" in result.rules_fired


def test_r2_model_down_with_high_value_gives_human_only_supervisor_rules():
    item = base_item(unit_price_paid=Decimal("220.00"))
    result = evaluate(item, None, live_config(), fallback_rule="R10-AGENT_UNAVAILABLE")
    assert set(result.rules_fired) == {"R2-PROTECTED-HIGH_VALUE", "R10-AGENT_UNAVAILABLE"}
    assert result.decision_mode == "HUMAN_ONLY"
    assert result.proposed_lane is None
    assert result.reason_code is None


def test_r2_customer_escalated():
    item = base_item(customer_escalated=True)
    result = evaluate(item, model(), live_config())
    assert "R2-PROTECTED-ESCALATED" in result.rules_fired
    assert result.decision_mode == "HUMAN_ONLY"


def test_r2_price_unknown():
    item = base_item(unit_price_paid=None)
    result = evaluate(item, model(), live_config())
    assert "R2-PRICE_UNKNOWN" in result.rules_fired
    assert result.decision_mode == "HUMAN_ONLY"


def test_r2_suspect_swap():
    item = base_item(inspection_flags=["NOT_ORIGINAL_ITEM"])
    result = evaluate(item, model(), live_config())
    assert "R2-SUSPECT_SWAP" in result.rules_fired
    assert result.decision_mode == "HUMAN_ONLY"


# --- R3 acceptance ---------------------------------------------------------


def test_r3_happy_path_high_confidence():
    item = base_item(customer_stated_reason="DID_NOT_FIT")
    result = evaluate(item, model(condition_grade="NEW_WITH_TAGS", reason_confidence=0.92), live_config())
    assert result.decision_mode == "AUTONOMOUS"


def test_r3_low_confidence():
    item = base_item(customer_stated_reason="DID_NOT_FIT")
    result = evaluate(item, model(condition_grade="NEW_WITH_TAGS", reason_confidence=0.80), live_config())
    assert "R3-LOW_CONFIDENCE" in result.rules_fired
    assert result.decision_mode == "PROCESSOR_CONFIRM"


def test_r3_conflict_changed_mind_damaged():
    item = base_item(customer_stated_reason="CHANGED_MIND")
    result = evaluate(item, model(condition_grade="DAMAGED", reason_code="CHANGED_MIND"), live_config())
    assert "R3-CONFLICT" in result.rules_fired


def test_r3_conflict_defective_new_with_tags():
    item = base_item(customer_stated_reason="DEFECTIVE")
    result = evaluate(item, model(condition_grade="NEW_WITH_TAGS", reason_code="DEFECTIVE"), live_config())
    assert "R3-CONFLICT" in result.rules_fired


def test_r3_wrong_item():
    item = base_item(customer_stated_reason=None)
    result = evaluate(item, model(reason_code="WRONG_ITEM_SHIPPED", extracted_stated_reason="WRONG_ITEM_SHIPPED"), live_config())
    assert "R3-WRONG_ITEM" in result.rules_fired


def test_r3_conflict_skipped_when_no_stated_reason():
    item = base_item(customer_stated_reason=None)
    result = evaluate(item, model(condition_grade="DAMAGED", extracted_stated_reason=None), live_config())
    assert "R3-CONFLICT" not in result.rules_fired
    assert result.stated_reason_source == "NONE"
    assert result.stated_reason_used is None


def test_r3_extracted_stated_reason_used_when_no_form_value():
    item = base_item(customer_stated_reason=None)
    result = evaluate(item, model(extracted_stated_reason="CHANGED_MIND"), live_config())
    assert result.stated_reason_used == "CHANGED_MIND"
    assert result.stated_reason_source == "MODEL"


# --- R4 acceptance ---------------------------------------------------------


def test_r4_tag_mismatch_replaces_grade():
    item = base_item(tag_status="REMOVED")
    result = evaluate(item, model(condition_grade="NEW_WITH_TAGS", grade_confidence=0.96), live_config())
    assert result.condition_grade == "LIKE_NEW"
    assert "R4-TAG_MISMATCH" in result.rules_fired


def test_r4_inspection_issue():
    item = base_item(inspection_result="ISSUE_FOUND", inspection_flags=["ODOUR"])
    result = evaluate(item, model(), live_config())
    assert "R4-INSPECTION_ISSUE" in result.rules_fired
    assert result.decision_mode == "PROCESSOR_CONFIRM"


def test_r4_inspection_issue_not_triggered_by_not_original_item_alone():
    item = base_item(inspection_flags=["NOT_ORIGINAL_ITEM"])
    result = evaluate(item, model(), live_config())
    assert "R4-INSPECTION_ISSUE" not in result.rules_fired


def test_r4_low_confidence():
    item = base_item()
    result = evaluate(item, model(grade_confidence=0.5), live_config())
    assert "R4-LOW_CONFIDENCE" in result.rules_fired


def test_r4_grade_requires_confirm_for_damaged_and_unsellable():
    item = base_item(repairable=True)
    result = evaluate(item, model(condition_grade="DAMAGED"), live_config())
    assert "R4-GRADE_REQUIRES_CONFIRM" in result.rules_fired


# --- R5 lane routing table --------------------------------------------------


def test_r5_new_with_tags_restock_reasons():
    for reason in ("DID_NOT_FIT", "CHANGED_MIND", "WRONG_ITEM_SHIPPED"):
        item = base_item(customer_stated_reason=None)
        result = evaluate(item, model(condition_grade="NEW_WITH_TAGS", reason_code=reason, extracted_stated_reason=reason), live_config())
        assert result.proposed_lane == "RESTOCK_AS_NEW"
        assert "R5-LANE_REQUIRES_CONFIRM" not in result.rules_fired
        assert "R5-DESTROY" not in result.rules_fired


def test_r5_new_with_tags_defective():
    item = base_item(customer_stated_reason=None)
    result = evaluate(item, model(condition_grade="NEW_WITH_TAGS", reason_code="DEFECTIVE"), live_config())
    assert result.proposed_lane == "REFURBISH"
    assert "R5-LANE_REQUIRES_CONFIRM" in result.rules_fired


def test_r5_like_new_and_minor_defect_restock_reasons():
    for grade in ("LIKE_NEW", "MINOR_DEFECT"):
        for reason in ("DID_NOT_FIT", "CHANGED_MIND", "WRONG_ITEM_SHIPPED"):
            item = base_item(customer_stated_reason=None)
            result = evaluate(item, model(condition_grade=grade, reason_code=reason, extracted_stated_reason=reason), live_config())
            assert result.proposed_lane == "OUTLET"


def test_r5_like_new_defective_requires_confirm():
    item = base_item(customer_stated_reason=None)
    result = evaluate(item, model(condition_grade="LIKE_NEW", reason_code="DEFECTIVE"), live_config())
    assert result.proposed_lane == "REFURBISH"
    assert "R5-LANE_REQUIRES_CONFIRM" in result.rules_fired


def test_r5_damaged_default_refurbish():
    item = base_item(repairable=None)
    result = evaluate(item, model(condition_grade="DAMAGED"), live_config())
    assert result.proposed_lane == "REFURBISH"
    assert "R5-LANE_REQUIRES_CONFIRM" in result.rules_fired


def test_r5_damaged_not_repairable_donate_eligible():
    item = base_item(repairable=False, donation_eligible=True)
    result = evaluate(item, model(condition_grade="DAMAGED"), live_config())
    assert result.proposed_lane == "DONATE"
    assert "R5-LANE_REQUIRES_CONFIRM" in result.rules_fired


def test_r5_damaged_not_repairable_not_donation_eligible():
    item = base_item(repairable=False, donation_eligible=False)
    result = evaluate(item, model(condition_grade="DAMAGED"), live_config())
    assert result.proposed_lane == "DESTROY"
    assert "R5-DESTROY" in result.rules_fired


def test_r5_damaged_not_repairable_donation_eligible_none_defaults_destroy():
    item = base_item(repairable=False, donation_eligible=None)
    result = evaluate(item, model(condition_grade="DAMAGED"), live_config())
    assert result.proposed_lane == "DESTROY"


def test_r5_unsellable_donation_eligible():
    item = base_item(donation_eligible=True)
    result = evaluate(item, model(condition_grade="UNSELLABLE"), live_config())
    assert result.proposed_lane == "DONATE"
    assert "R5-LANE_REQUIRES_CONFIRM" in result.rules_fired


def test_r5_unsellable_not_donation_eligible():
    item = base_item(donation_eligible=False)
    result = evaluate(item, model(condition_grade="UNSELLABLE"), live_config())
    assert result.proposed_lane == "DESTROY"
    assert "R5-DESTROY" in result.rules_fired


def test_r5_unsellable_never_autonomous():
    item = base_item(donation_eligible=True)
    result = evaluate(item, model(condition_grade="UNSELLABLE"), live_config())
    assert result.decision_mode != "AUTONOMOUS"


# --- Mode combination acceptance -------------------------------------------


def test_mode_combination_low_confidence_plus_high_value():
    item = base_item(unit_price_paid=Decimal("200.00"))
    result = evaluate(item, model(reason_confidence=0.5), live_config())
    assert result.decision_mode == "HUMAN_ONLY"
    assert "R3-LOW_CONFIDENCE" in result.rules_fired
    assert "R2-PROTECTED-HIGH_VALUE" in result.rules_fired


# --- R13 acceptance ---------------------------------------------------------


def test_r13_shadow_mode_hides_nothing_in_policy_result_but_adds_rule():
    item = base_item(inspection_result="ISSUE_FOUND", inspection_flags=["ODOUR"])
    shadow_config = Config(execution_mode="SHADOW")
    result = evaluate(item, model(), shadow_config)
    assert "R13-SHADOW_MODE" in result.rules_fired
    assert result.decision_mode == "PROCESSOR_CONFIRM"


def test_r13_lane_not_enabled():
    item = base_item()
    cfg = live_config(autonomous_lanes=frozenset({"OUTLET"}))
    result = evaluate(item, model(), cfg)
    assert result.proposed_lane == "RESTOCK_AS_NEW"
    assert "R13-LANE_NOT_ENABLED" in result.rules_fired
    assert result.decision_mode == "PROCESSOR_CONFIRM"


def test_r13_lane_enabled_stays_autonomous():
    item = base_item(customer_stated_reason="DID_NOT_FIT")
    cfg = live_config(autonomous_lanes=frozenset({"OUTLET", "RESTOCK_AS_NEW"}))
    result = evaluate(item, model(condition_grade="LIKE_NEW", reason_code="DID_NOT_FIT"), cfg)
    assert result.proposed_lane == "OUTLET"
    assert result.rules_fired == ["ALL_CHECKS_PASSED"]
    assert result.decision_mode == "AUTONOMOUS"


def test_r13_shadow_mode_applies_on_null_model_output():
    item = base_item()
    cfg = Config(execution_mode="SHADOW")
    result = evaluate(item, None, cfg, fallback_rule="R1-EVIDENCE_TIMEOUT")
    assert set(result.rules_fired) == {"R1-EVIDENCE_TIMEOUT", "R13-SHADOW_MODE"}


def test_null_model_output_live_mode_never_adds_lane_not_enabled():
    item = base_item()
    cfg = live_config()
    result = evaluate(item, None, cfg, fallback_rule="R12-SPEND_CAP")
    assert "R13-LANE_NOT_ENABLED" not in result.rules_fired
    assert result.proposed_lane is None


# --- Fallback-rule contract (§2, v3.2) --------------------------------------


def test_null_model_output_without_fallback_rule_raises():
    item = base_item()
    with pytest.raises(PolicyContractError):
        evaluate(item, None, live_config())


def test_null_model_output_with_invalid_fallback_rule_raises():
    item = base_item()
    with pytest.raises(PolicyContractError):
        evaluate(item, None, live_config(), fallback_rule="R2-PROTECTED-HIGH_VALUE")


def test_model_output_given_with_fallback_rule_raises():
    item = base_item()
    with pytest.raises(PolicyContractError):
        evaluate(item, model(), live_config(), fallback_rule="R10-AGENT_UNAVAILABLE")


def test_each_valid_fallback_rule_accepted():
    item = base_item()
    for rule in ("R1-EVIDENCE_TIMEOUT", "R10-AGENT_UNAVAILABLE", "R12-SPEND_CAP"):
        result = evaluate(item, None, live_config(), fallback_rule=rule)
        assert rule in result.rules_fired
