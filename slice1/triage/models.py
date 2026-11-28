from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass
class Photo:
    photo_id: str
    view: str
    width_px: int
    height_px: int


@dataclass
class ReturnItem:
    return_item_id: str
    item_version: int
    return_id: str
    order_id: str
    sku: str
    category: str
    unit_price_paid: Decimal | None
    order_line_description: str | None
    customer_stated_reason: str | None
    customer_reason_text: str | None
    customer_escalated: bool
    tag_status: str | None
    inspection_result: str | None
    inspection_flags: list[str]
    repairable: bool | None
    donation_eligible: bool | None
    photos: list[Photo]
    fraud_signal_score: float | None
    received_at: str


@dataclass
class ModelOutput:
    reason_code: str
    reason_confidence: float
    grade_confidence: float
    condition_grade: str
    extracted_stated_reason: str | None
    rationale: str
    evidence_photo_ids: list[str]
