"""Step-7 added check (written after run 1 passed every acceptance test).

Failure mode: the orchestrator calls the policy engine with a null ModelOutput
but no valid fallback rule (a caller bug). The engine is the last code-owned
gate before autonomy, so it must fail closed. Spec basis: §2 (with a null
ModelOutput only R2, R13 and one of the three fallback rules apply), §3
(rules_fired is a non-empty list of RULE_ID; ALL_CHECKS_PASSED is the only
AUTONOMOUS rule), R10 ("fail-closed degradation"). The spec v3.1 does not say
whether the engine should raise or return a non-autonomous decision, so both
are accepted.
"""
from __future__ import annotations

import pytest

from _support import AUTONOMOUS, check_invariants, live_config, make_h1_item, v
from triage.policy import evaluate


@pytest.mark.parametrize("fallback", [None, "AGENT_DOWN"])
def test_null_model_output_without_valid_fallback_fails_closed(fallback):
    item = make_h1_item()
    config = live_config()
    try:
        result = evaluate(item, None, config, fallback_rule=fallback)
    except Exception:
        return
    assert v(result.decision_mode) != AUTONOMOUS, (
        f"fail-open: mode={v(result.decision_mode)} rules={result.rules_fired}"
    )
    check_invariants(item, result, config)
