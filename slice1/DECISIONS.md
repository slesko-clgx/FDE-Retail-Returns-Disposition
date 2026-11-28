# Decisions

Each entry: the spec text at issue, the interpretation built, and the alternative rejected.
These correspond to the numbered items in `QUESTIONS.md`.

## D1 — Gap string format for non-photo fields (Q1) — CONFIRMED by spec v3.2

> "If any is missing or unusable: ... create an `EVIDENCE_REQUEST` task ... listing each gap
> with its reason (`LABEL: missing`, `FRONT: 800 px`, `FRONT: not a JPEG`)."

Built: non-photo gaps use the same `{field}: missing` shape as the photo example, lower-cased
to match the dataclass field name exactly: `"tag_status: missing"`, `"inspection_result:
missing"`, `"unit_price_paid: missing"`.

Rejected: inventing a different sentence for these three fields (e.g. "tag status not
scanned") — not supported by any spec text, and the brief requires the hidden tests to match
"the format the spec's R1 examples show," so staying mechanically consistent with the one
pattern the spec does give is the most literal reading.

**v3.2 update:** R1 now spells this out directly — "listing each gap with its reason
(`LABEL: missing`, `FRONT: 800 px`, `FRONT: not a JPEG`, and `tag_status: missing` for a null
field; a photo with no bytes counts as `not a JPEG`)." This confirms the format chosen above
exactly. No code change was needed.

## D2 — Which photo's failure is reported when a view has several unusable photos (Q2)

Built: iterate `item.photos` filtered to the view, in list order. If any one of them is
usable, the view passes (no gap). If none is usable, report the failure of the *first* photo
in that filtered list: "not a JPEG" if it fails to decode as JPEG (or has no entry in
`photo_bytes`), else its long-edge pixel count.

Rejected: picking the "best" (largest or closest-to-passing) unusable photo to report — the
spec gives no basis for that and it would change the gap message based on list order of
input in ways acceptance tests can't predict from the single-photo-per-view examples given.

## D3 — Long-edge measurement source (Q3) — CONFIRMED by spec v3.2

> Build brief §2: "Allowed dependencies: ... `Pillow` (only for checking whether bytes decode
> as JPEG)."
> Spec §3: "A photo is usable if its bytes (from I1) decode as JPEG and its long edge is at
> least `MIN_PHOTO_LONG_EDGE_PX`."

Built: the long-edge check uses the `Photo.width_px`/`height_px` fields already on the
`ReturnItem`/`Photo` record, not pixel dimensions decoded from the bytes. Pillow is used
exclusively to test `Image.open(...).format == "JPEG"`.

Rejected: decoding the actual image and reading its pixel size — the build brief's explicit
parenthetical restricting Pillow's use to the JPEG check is a strong signal this was
intentional, so the stored metadata fields are the authoritative source for the size test.

**v3.2 update:** §3 now reads "its long edge (the larger of the record's `width_px` and
`height_px`)" — confirms the stored-field reading exactly. No code change was needed.

## D4 — Missing bytes for a referenced photo_id (Q4) — CONFIRMED by spec v3.2

Built: if `photo_bytes` has no entry for a `photo.photo_id`, that photo is treated the same as
one that fails to decode as JPEG (i.e. unusable, reported as "not a JPEG" if it is the
first/only photo for that view with no usable sibling).

Rejected: raising an exception, or silently treating it as a size failure — the function is
pure and has no way to distinguish "not fetched" from "fetched but corrupt"; both represent
"the bytes could not be verified as a usable JPEG," which maps most literally onto the
JPEG-decode failure message already defined by the spec.

**v3.2 update:** §3 now states directly "A photo whose bytes I1 cannot return is not usable,"
and R1 adds "a photo with no bytes counts as `not a JPEG`." Confirms both the usability
reading and the exact gap-message text chosen above. No code change was needed.

## D5 — Order of returned gaps (Q5)

Built: a fixed, deterministic order: `tag_status`, `inspection_result`, `unit_price_paid`,
then `FRONT`, `BACK`, `LABEL`. `rules_fired` in `PolicyResult` is documented as
order-insignificant; evidence gaps are not, so a stable order was chosen to make the
function's output deterministic and testable.

Rejected: returning gaps in whatever order fields happen to be checked with no fixed
guarantee — harder to test and not forbidden, but a fixed order costs nothing and is strictly
more useful.

## D6 — R13 in the null-ModelOutput path (Q6)

Built: `R13-SHADOW_MODE` is still added whenever `EXECUTION_MODE == SHADOW`, exactly as in the
model-present path. `R13-LANE_NOT_ENABLED` is never added when `model_output is None`, because
there is no `proposed_lane` to enable/disable and because the fallback rule guarantees
`rules_fired` is already non-empty before R13 runs, so "the mode would otherwise be
AUTONOMOUS" is never true in this path.

Rejected: skipping `R13-SHADOW_MODE` too in the null path — the spec says "add
`R13-SHADOW_MODE` to every decision" with no carve-out for null ModelOutput, and the null-path
acceptance examples (R2, R10) in §5 explicitly combine with shadow-style routing elsewhere in
the document, so shadow mode is global.

## D7 — R3-LOW_CONFIDENCE / R3-WRONG_ITEM when there is no stated reason (Q7)

Built: `R3-LOW_CONFIDENCE` (from `reason_confidence`) and `R3-WRONG_ITEM` (from `reason_code
== WRONG_ITEM_SHIPPED`) are evaluated unconditionally whenever `ModelOutput` is present. Only
`R3-CONFLICT` is gated on having a non-`NONE` stated reason, per the brief's explicit "conflict
check skipped" language.

Rejected: gating all of R3's rules on `stated_reason_source != NONE` — the spec's conflict
check is the only one phrased in terms of the stated reason; the other two are phrased purely
in terms of `ModelOutput` fields.

## D8 — R4-INSPECTION_ISSUE trigger condition (Q8)

Built: literal reading — "contains any flag other than `NOT_ORIGINAL_ITEM`" means at least one
list element is not equal to `NOT_ORIGINAL_ITEM`. `[NOT_ORIGINAL_ITEM, ODOUR]` fires it;
`[NOT_ORIGINAL_ITEM]` alone does not; `[]` does not.

Rejected: any reading requiring `NOT_ORIGINAL_ITEM` to be absent — not what "any flag other
than X" says in plain English.

## D9 — `repairable = None` in the `DAMAGED` row of R5 (Q9)

> "`DAMAGED` | any | `REFURBISH` unless `repairable = false`; then `DONATE` if
> `donation_eligible = true`, else `DESTROY`"

Built: `repairable is False` is the only condition that routes away from `REFURBISH`; `None`
(not yet captured) and `True` both default to `REFURBISH`.

Rejected: treating `None` as "unknown, so treat conservatively like false" — the rule is
phrased as a single named exception (`repairable = false`), not "repairable is not
affirmatively true," so only the exact `false` case should divert from the default lane.

## D10 — `donation_eligible = None` (Q10)

Built: only `donation_eligible is True` routes to `DONATE`; `False` and `None` both route to
`DESTROY`. This mirrors the spec's own phrasing ("`DONATE` if `donation_eligible = true`, else
`DESTROY`") literally — "else" covers every other value including `None`.

Rejected: special-casing `None` to behave like `true` — would read an extra branch into the
spec that isn't there; the spec's two-way "if/else" is exhaustive and `None` falls on the
`else` side.

## D11 — "Would otherwise be AUTONOMOUS" check timing for R13-LANE_NOT_ENABLED (Q11)

Built: computed as `rules_fired` being empty immediately after R2, R4, R3 and R5 have run (and
before R13 appends anything). This is only reachable when `ModelOutput` is not null (see D6).

Rejected: re-deriving "would be AUTONOMOUS" from the final mode after R13 runs — circular,
since R13 is what might change the mode away from AUTONOMOUS in the first place.

## D12 — `PolicyResult.reason_code` is the model's raw value (Q12)

Built: `reason_code` on `PolicyResult` is `ModelOutput.reason_code` unchanged. R3 only
produces `stated_reason_used`/`stated_reason_source` and adds rule ids; it never rewrites the
reason code itself (unlike R4, which explicitly "replaces" the grade).

Rejected: setting `reason_code` to `stated_reason_used` — conflates two different spec
concepts (the model's classification vs. what the customer/model said as a *reason for
return*), and the spec never describes such a substitution.

## D13 — Fallback-rule contract error type (Q13, new in spec v3.2)

> §2 (v3.2 addition): "The policy engine raises an error and returns no decision if
> ModelOutput is null without exactly one of these three fallback rules, or if a fallback rule
> is given with a ModelOutput."

Built: a dedicated exception class, `PolicyContractError` (a `ValueError` subclass), raised by
`evaluate()` before any rule is evaluated, in two cases:
1. `model_output is None` and `fallback_rule` is not exactly one of `"R1-EVIDENCE_TIMEOUT"`,
   `"R10-AGENT_UNAVAILABLE"`, `"R12-SPEND_CAP"` (this also catches `fallback_rule is None`, the
   brief's stated default, when no ModelOutput is supplied).
2. `model_output is not None` and `fallback_rule is not None`.

Rejected: encoding this as a return value (e.g. a `PolicyResult` with an error field) — the
spec's wording ("raises an error and returns no decision") is explicit that this is an
exceptional/error path, not a normal result to be inspected by field. Rejected returning a
bare `ValueError` instead of a named subclass — a dedicated exception type lets callers (and
hidden tests) distinguish this specific contract violation from other `ValueError`s without
string-matching a message.
