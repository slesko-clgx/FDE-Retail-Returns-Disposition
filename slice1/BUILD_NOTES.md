# Build notes — Slice 1: Policy engine and evidence check

## What was built

Four pure Python modules, no I/O, no network, no clock, matching the interface in
`build-brief-slice-1.md` §3:

- `triage/models.py` — `Photo`, `ReturnItem`, `ModelOutput` dataclasses (spec §3 fields,
  plain-string types).
- `triage/config.py` — `Config` dataclass with all §4 values, defaults matching §4 exactly
  (snake_case names, `Decimal` for money, `float` for rates/confidences, `frozenset[str]`
  for `autonomous_lanes`).
- `triage/evidence.py` — `check_evidence(item, photo_bytes, config) -> list[str]`: R1's
  evidence check. Checks `tag_status`, `inspection_result`, `unit_price_paid` not null, and
  at least one usable `FRONT`/`BACK`/`LABEL` photo (usable = bytes decode as JPEG via Pillow,
  and the recorded `width_px`/`height_px` long edge is at least `MIN_PHOTO_LONG_EDGE_PX`).
  Returns gap strings in the spec's format, in a fixed field order.
- `triage/policy.py` — `evaluate(item, model_output, config, fallback_rule=None) ->
  PolicyResult`. Implements the fixed evaluation order from §2 (R2 always → R4 → R3 using the
  post-R4 grade → R5 → R13 → mode combination), the null-`ModelOutput` fallback path (only R2,
  the fallback rule, and R13's shadow-mode rule apply), R2's six protected-class checks, R3's
  stated-reason resolution and reason-code rules, R4's grade correction and rules, R5's full
  lane table (including the `DAMAGED`/`UNSELLABLE` donate/destroy split), R13's shadow and
  lane-gating rules, and (new in spec v3.2) the fallback-rule contract: `evaluate()` raises
  `PolicyContractError` and returns no `PolicyResult` if `model_output is None` without
  exactly one of the three fallback rule ids, or if a fallback rule is given alongside a
  non-null `model_output`.

## Requirements covered

R1 (evidence check only, no timer/task/model-call behaviour — those are orchestrator, out of
scope), §2 evaluation order including the v3.2 fallback-rule contract, R2, R3, R4, R5, R13, the
§3 enums/`RULE_ID` table (encoded as plain string constants, not Enum classes — see below), and
every §4 config value (only the subset actually used by R1–R5/R13 is read by the code; the
rest exist on `Config` only to satisfy the "`Config()` gives every §4 value" requirement).

## Spec v3.2 update (this revision)

The spec author published v3.2, changing §2 (fallback-rule contract), §3 (usable-photo
definition) and R1 (gap-reason list). This answered three previously open questions:

- **Q1/D1** (gap format for `tag_status`/`inspection_result`/`unit_price_paid`): confirmed —
  v3.2 R1 now gives `tag_status: missing` as the literal example. No code change; the original
  guess in `triage/evidence.py` already matched.
- **Q3/D3** (long-edge measurement source): confirmed — v3.2 §3 now says the long edge is "the
  larger of the record's `width_px` and `height_px`," i.e. the stored metadata fields, not
  pixels decoded from the bytes. No code change; `triage/evidence.py` already used
  `Photo.width_px`/`height_px`.
- **Q4/D4** (missing bytes for a referenced photo_id): confirmed — v3.2 §3/R1 state directly
  that bytes I1 cannot return make a photo unusable and count as "not a JPEG." No code change;
  `triage/evidence.py` already treated a missing `photo_bytes` entry this way.

Since all three answers matched the original implementation exactly, `triage/evidence.py`
required **no code changes** — only `QUESTIONS.md` (marked answered) and `DECISIONS.md`
(annotated as spec-confirmed) were updated for those three.

The one genuinely new requirement was the §2 fallback-rule contract (not previously asked
about, since it didn't exist before v3.2): `evaluate()` must raise an error and return no
decision if `model_output is None` without exactly one of the three fallback rule ids, or if a
fallback rule is given together with a non-null `model_output`. This **did** require a code
change: `triage/policy.py` now defines `PolicyContractError(ValueError)` and validates the
`model_output`/`fallback_rule` pairing before evaluating any rule. See `DECISIONS.md` D13.

## Deliberate omissions (by brief's scope section)

No orchestrator, events, tasks, queues, SLAs, state machine, I1/I5 calls, R6–R12, persistence,
logging, timeouts, or the evidence timer. `check_evidence` reports gaps; it does not create an
`EVIDENCE_REQUEST` task or decide how long `AWAITING_EVIDENCE` has been active — that is R1's
orchestrator half, explicitly out of scope.

## Design choices worth flagging

- Enum classes were deliberately **not** created for `REASON_CODE`, `CONDITION_GRADE`, `LANE`,
  etc. The brief's required interface types every relevant field as plain `str` (e.g.
  `Photo.view: str`), and the brief's note about Enums ("you may use `str`-subclass Enums, but
  `value == "AUTONOMOUS"` must be `True`") reads as permission, not a requirement. Using plain
  strings throughout is the more literal reading of the given interface and avoids guessing at
  Enum class names the hidden tests never specify.
- `Config` carries all 20 §4 values even though only `high_value_usd`, `fraud_flag_score`,
  `reason_conf_min`, `grade_conf_min`, and `min_photo_long_edge_px` are read by in-scope logic.
  This matches the brief's explicit requirement that `Config()` alone (no arguments) produce
  every §4 default.
- Every non-obvious reading of the spec (gap-string format for non-photo fields, photo
  long-edge source, `repairable`/`donation_eligible` being `None`, R13 in the null-model path,
  etc.) is recorded with its rejected alternative in `DECISIONS.md`; the corresponding open
  question is in `QUESTIONS.md`.

## Tests

51 `pytest` tests in `tests/`, covering: every R1 gap scenario (missing field, missing photo,
undersized photo, non-JPEG photo, missing bytes, multiple simultaneous gaps, gap ordering);
every §5 R2–R5 acceptance example quoted in the spec; the full R5 lane table (all grade/reason
combinations, including the `DAMAGED`/`UNSELLABLE` repairable/donation-eligible branches and
their `None` edge cases); R13's shadow-mode and lane-gating behaviour in both the normal and
null-`ModelOutput` paths; the mode-combination acceptance example (`R3-LOW_CONFIDENCE` combined
with `R2-PROTECTED-HIGH_VALUE` gives `HUMAN_ONLY` with both rules listed); and (new) the v3.2
fallback-rule contract — null `ModelOutput` with no/invalid `fallback_rule` raises, a non-null
`ModelOutput` with a `fallback_rule` raises, and each of the three valid fallback rules is
accepted.

All tests pass: `python3 -m pytest -q` → `51 passed`.

## What I am unsure about

Everything flagged as an open question in `QUESTIONS.md`. The three questions resolved by
spec v3.2 (gap format, long-edge source, missing-bytes handling) are no longer open. Remaining:
- Whether `repairable = None` and `donation_eligible = None` should default toward the
  "known-false" branch or the "known-true" branch of R5's `DAMAGED`/`UNSELLABLE` rows (I
  treated the spec's `if/else` phrasing as exhaustive and literal: only the exact stated value
  triggers the named branch).
- Whether R13's `R13-LANE_NOT_ENABLED` is meant to be reachable at all in the null-`ModelOutput`
  path (I concluded it cannot be, since the fallback rule guarantees `rules_fired` is already
  non-empty before R13 runs — see D6/D11).
- The exact exception type/message for the new v3.2 fallback-rule contract error, since the
  spec describes behaviour ("raises an error") without naming a Python exception class — I
  defined `PolicyContractError(ValueError)` (D13).
