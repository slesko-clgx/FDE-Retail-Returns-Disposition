# Build brief: slice 1, Policy engine and evidence check

You are building one slice of capability C1 "Return Triage". The specification is `03-agent-specification.md` (v3.1), in this folder. **The spec is the source of truth for behaviour. This brief adds only the code interface and the build rules.** If the brief and the spec seem to conflict on behaviour, follow the spec and record the conflict in `QUESTIONS.md`.

## 1. Scope

**In scope (pure functions, no I/O, no network, no clock):**
- R1: the evidence check (which required evidence is missing or unusable, and why), as a function that returns the gaps.
- §2: the policy evaluation order, including the null-ModelOutput fallback behaviour.
- R2, R3, R4, R5 (lane table and mode combination) and R13.
- §3 enums and the `RULE_ID` table, and the §4 config values used by these rules.

**Out of scope:** the orchestrator, events, tasks, queues, SLAs, the state machine, I1 and I5 calls, R6 to R12, persistence, logging, timeouts and the evidence timer. Do not build them and do not add behaviour from them.

## 2. Environment

- Python 3.9 (use `from __future__ import annotations` for modern type hints).
- Allowed dependencies: the standard library, `Pillow` (only for checking whether bytes decode as JPEG), and `pytest` for your own tests. Nothing else.
- Write your code in package `triage/` and your own tests in `tests/`.

## 3. Required interface

Hidden acceptance tests will import exactly these names. Names and field names must match.

**`triage/models.py`**
- Enum values are plain strings exactly as written in the spec (`"AUTONOMOUS"`, `"R2-PROTECTED-HIGH_VALUE"`, ...). You may use `str`-subclass Enums, but `value == "AUTONOMOUS"` must be `True`.
- `Photo`: dataclass with `photo_id: str`, `view: str`, `width_px: int`, `height_px: int`.
- `ReturnItem`: dataclass with every ReturnItem field in spec §3, same names. Money (`unit_price_paid`) is `decimal.Decimal` or `None`. `fraud_signal_score` is `float` or `None`. `photos` is `list[Photo]`; `inspection_flags` is `list[str]`. `received_at` is `str`.
- `ModelOutput`: dataclass with every ModelOutput field in spec §3, same names. Confidences are `float`.

**`triage/config.py`**
- `Config`: dataclass with one field per spec §4 name, in lower snake case (`HIGH_VALUE_USD` becomes `high_value_usd`). `Config()` with no arguments must give the §4 values. Money fields are `Decimal`; rates and confidences are `float`; `autonomous_lanes` is a `frozenset[str]`.

**`triage/evidence.py`**
- `check_evidence(item: ReturnItem, photo_bytes: dict[str, bytes], config: Config) -> list[str]`
  - `photo_bytes` maps `photo_id` to the raw bytes of that photo.
  - Returns one string per gap, in the format the spec's R1 examples show. Returns an empty list if R1 passes.

**`triage/policy.py`**
- `evaluate(item: ReturnItem, model_output: ModelOutput | None, config: Config, fallback_rule: str | None = None) -> PolicyResult`
  - `fallback_rule` is one of `"R1-EVIDENCE_TIMEOUT"`, `"R10-AGENT_UNAVAILABLE"`, `"R12-SPEND_CAP"`, or `None`. It is given if and only if `model_output` is `None`.
- `PolicyResult`: dataclass with these fields:
  - `reason_code`, `condition_grade` (the grade **after** R4), `proposed_lane`: `str` or `None`
  - `reason_confidence`, `grade_confidence`: `float` or `None`
  - `stated_reason_used`: `str` or `None`; `stated_reason_source`: `"FORM"`, `"MODEL"` or `"NONE"`
  - `decision_mode`: `str`
  - `rules_fired`: `list[str]` (the order is not significant)

## 4. How to work (required)

1. **Before writing any code**, read the spec and write `QUESTIONS.md`: every clarifying question you would ask the spec author if you could, each quoting the spec text it concerns. Do not stop to ask; nobody will answer during the build.
2. Build the slice. Wherever the spec could be read more than one way, choose the most literal reading and record it in `DECISIONS.md` (spec quote, your interpretation, the alternative you rejected).
3. Do not add behaviour the spec does not require. If you think something is missing, record it in `QUESTIONS.md` instead of building it.
4. Write your own tests in `tests/` and make them pass.
5. Finish with a short `BUILD_NOTES.md`: what you built, the requirements covered, and anything you are unsure about.
