from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class Config:
    execution_mode: str = "SHADOW"
    autonomous_lanes: frozenset[str] = field(default_factory=frozenset)
    high_value_usd: Decimal = Decimal("150.00")
    fraud_flag_score: float = 0.50
    reason_conf_min: float = 0.85
    grade_conf_min: float = 0.90
    audit_rate_default: float = 0.05
    audit_rate_restock: float = 0.10
    all_items_audit_weekly: int = 300
    model_timeout_s: int = 20
    min_photo_long_edge_px: int = 1024
    evidence_timeout_h: int = 4
    bench_sla_h: int = 8
    supervisor_sla_h: int = 24
    edit_window_d: int = 7
    unavailable_alert_rate: float = 0.20
    daily_model_spend_cap_usd: Decimal = Decimal("100.00")
    model_call_reserve_usd: Decimal = Decimal("0.03")
    sweeper_interval_s: int = 60
    human_write_retry_min: int = 15
