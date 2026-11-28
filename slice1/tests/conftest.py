from __future__ import annotations

import io
from decimal import Decimal

import pytest
from PIL import Image

from triage.config import Config
from triage.models import Photo, ReturnItem


def make_jpeg_bytes(width: int = 1200, height: int = 1200) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color="white").save(buf, format="JPEG")
    return buf.getvalue()


def make_png_bytes(width: int = 1200, height: int = 1200) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color="white").save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def config() -> Config:
    return Config()


def base_item(**overrides) -> ReturnItem:
    defaults = dict(
        return_item_id="RI-1",
        item_version=1,
        return_id="RET-1",
        order_id="ORD-1",
        sku="SKU-1",
        category="TOPS",
        unit_price_paid=Decimal("45.00"),
        order_line_description="A chino",
        customer_stated_reason="DID_NOT_FIT",
        customer_reason_text=None,
        customer_escalated=False,
        tag_status="ATTACHED",
        inspection_result="NO_ISSUE_FOUND",
        inspection_flags=[],
        repairable=None,
        donation_eligible=None,
        photos=[
            Photo("p-front", "FRONT", 1200, 1200),
            Photo("p-back", "BACK", 1200, 1200),
            Photo("p-label", "LABEL", 1200, 1200),
        ],
        fraud_signal_score=0.05,
        received_at="2026-01-01T00:00:00Z",
    )
    defaults.update(overrides)
    return ReturnItem(**defaults)
