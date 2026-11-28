"""Fixtures and spec-level invariants shared by the acceptance tests.

Defaults follow validation design §4 ("Defaults unless a test says otherwise").
Values are compared after normalising str-Enum members to their plain string
value, because the brief allows str-subclass Enums (brief §3).
"""
from __future__ import annotations

import dataclasses
import io
from decimal import Decimal
from enum import Enum
from functools import lru_cache

from PIL import Image

from triage.config import Config
from triage.models import ModelOutput, Photo, ReturnItem
from triage.policy import evaluate

AUTONOMOUS = "AUTONOMOUS"
PROCESSOR_CONFIRM = "PROCESSOR_CONFIRM"
HUMAN_ONLY = "HUMAN_ONLY"
MODE_RANK = {AUTONOMOUS: 0, PROCESSOR_CONFIRM: 1, HUMAN_ONLY: 2}

# Spec §3 RULE_ID table: the mode each rule requires.
RULE_MODE = {"ALL_CHECKS_PASSED": AUTONOMOUS}
RULE_MODE.update(
    dict.fromkeys(
        [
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
        ],
        PROCESSOR_CONFIRM,
    )
)
RULE_MODE.update(
    dict.fromkeys(
        [
            "R2-PROTECTED-HIGH_VALUE",
            "R2-PROTECTED-ESCALATED",
            "R2-PROTECTED-FRAUD",
            "R2-PRICE_UNKNOWN",
            "R2-SUSPECT_SWAP",
            "R5-DESTROY",
        ],
        HUMAN_ONLY,
    )
)


def v(x):
    return x.value if isinstance(x, Enum) else x


def rules(result) -> set:
    return {v(r) for r in result.rules_fired}


# --- photos -----------------------------------------------------------------

@lru_cache(maxsize=None)
def jpeg(width: int, height: int) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), (120, 120, 120)).save(buf, "JPEG")
    return buf.getvalue()


@lru_cache(maxsize=None)
def png(width: int, height: int) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), (120, 120, 120)).save(buf, "PNG")
    return buf.getvalue()


def default_photos() -> list:
    return [
        Photo(photo_id="p-front", view="FRONT", width_px=1600, height_px=1200),
        Photo(photo_id="p-back", view="BACK", width_px=1600, height_px=1200),
        Photo(photo_id="p-label", view="LABEL", width_px=1600, height_px=1200),
    ]


def jpeg_bytes_for(photos) -> dict:
    """Real JPEG bytes whose pixel size matches each photo's metadata."""
    return {p.photo_id: jpeg(p.width_px, p.height_px) for p in photos}


# --- entities ---------------------------------------------------------------

def make_item(**overrides) -> ReturnItem:
    fields = dict(
        return_item_id="RI-1",
        item_version=1,
        return_id="RMA-1",
        order_id="O-1",
        sku="SKU-1",
        category="BOTTOMS",
        unit_price_paid=Decimal("45.00"),
        order_line_description="Chino trousers",
        customer_stated_reason=None,
        customer_reason_text=None,
        customer_escalated=False,
        tag_status="ATTACHED",
        inspection_result="NO_ISSUE_FOUND",
        inspection_flags=[],
        repairable=None,
        donation_eligible=None,
        photos=default_photos(),
        fraud_signal_score=0.05,
        received_at="2026-11-28T00:00:00Z",
    )
    fields.update(overrides)
    return ReturnItem(**fields)


def make_h1_item(**overrides) -> ReturnItem:
    """H1 / worked example 1: form DID_NOT_FIT, otherwise defaults."""
    overrides.setdefault("customer_stated_reason", "DID_NOT_FIT")
    return make_item(**overrides)


def make_model(**overrides) -> ModelOutput:
    fields = dict(
        reason_code="DID_NOT_FIT",
        reason_confidence=0.93,
        grade_confidence=0.93,
        condition_grade="NEW_WITH_TAGS",
        extracted_stated_reason=None,
        rationale="Fixture rationale.",
        evidence_photo_ids=["p-front"],
    )
    fields.update(overrides)
    return ModelOutput(**fields)


def live_config(lanes=("OUTLET", "RESTOCK_AS_NEW")) -> Config:
    return dataclasses.replace(
        Config(), execution_mode="LIVE", autonomous_lanes=frozenset(lanes)
    )


def shadow_config() -> Config:
    return dataclasses.replace(
        Config(),
        execution_mode="SHADOW",
        autonomous_lanes=frozenset({"OUTLET", "RESTOCK_AS_NEW"}),
    )


# --- invariants (spec §2 invariants, §3 RULE_ID table, R5 mode combination) ---

def check_invariants(item: ReturnItem, result, config: Config) -> None:
    fired = [v(r) for r in result.rules_fired]
    mode = v(result.decision_mode)

    assert fired, "§3 TriageDecision: rules_fired is a non-empty list"
    unknown = set(fired) - set(RULE_MODE)
    assert not unknown, f"§3 RULE_ID: unknown rule ids {unknown}"

    if "ALL_CHECKS_PASSED" in fired:
        assert set(fired) == {"ALL_CHECKS_PASSED"}, (
            "§3: ALL_CHECKS_PASSED only as the sole entry"
        )

    expected_mode = max((RULE_MODE[r] for r in fired), key=MODE_RANK.__getitem__)
    assert mode == expected_mode, (
        "R5 mode combination: decision_mode is the most restrictive mode "
        f"required by any rule; rules={fired} mode={mode}"
    )

    assert v(result.reason_code) != "SUSPECTED_FRAUD", "§3: C1 never outputs SUSPECTED_FRAUD"

    if v(result.condition_grade) == "NEW_WITH_TAGS":
        assert item.tag_status == "ATTACHED", (
            "§2 invariant: no NEW_WITH_TAGS without tag_status = ATTACHED"
        )

    if item.inspection_flags:
        assert mode != AUTONOMOUS, "§2 invariant: no autonomy with an inspection flag"

    price = item.unit_price_paid
    score = item.fraud_signal_score
    protected = (
        price is None
        or price >= config.high_value_usd
        or item.customer_escalated
        or (score is not None and score >= config.fraud_flag_score)
        or "NOT_ORIGINAL_ITEM" in item.inspection_flags
    )
    if protected:
        assert mode == HUMAN_ONLY, "§2/R2: no protected unit is ever AUTONOMOUS (HUMAN_ONLY)"
    if score is None:
        assert mode != AUTONOMOUS, "R2: a null score never gives AUTONOMOUS"


def run(item: ReturnItem, model_output, config: Config, fallback_rule=None):
    result = evaluate(item, model_output, config, fallback_rule=fallback_rule)
    check_invariants(item, result, config)
    return result
