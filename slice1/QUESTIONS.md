# Questions for the spec author

Scope note: only questions touching R1, §2 order, R2–R5, R13, §3 enums/RULE_ID, and the §4
values used by those rules are listed. Questions about out-of-scope requirements (R6–R12,
state machine, etc.) are omitted even where the spec is ambiguous there.

## R1 Evidence check

1. **[ANSWERED in v3.2]** §5 R1 gives three example gap strings: `LABEL: missing`, `FRONT:
   800 px`, `FRONT: not a JPEG`. There is no example for the other three required-not-null
   fields (`tag_status`, `inspection_result`, `unit_price_paid`). What exact string format
   should those gaps use? ("`tag_status: missing`"? Something else?)
   — v3.2 R1 now says explicitly: "`tag_status: missing` for a null field" — confirms the
   `{field}: missing` format guessed in D1. No code change needed; see DECISIONS.md D1.

2. "At least one usable photo of each of `FRONT`, `BACK`, `LABEL`." If a view has *multiple*
   photos and none is usable, which one's problem gets reported, and in what order should
   JPEG-ness vs. size be checked if more than one photo for the view has a different failure
   each? The spec gives one example per failure type but never a tie-break rule.

3. **[ANSWERED in v3.2]** §3 says "A photo is usable if its bytes (from I1) decode as JPEG and
   its long edge is at least `MIN_PHOTO_LONG_EDGE_PX`." The `Photo` entity already carries
   `width_px`/`height_px` as metadata fields. Is the long-edge check meant to use those stored
   fields, or the actual decoded pixel dimensions of the bytes?
   — v3.2 §3 now reads: "its long edge (the larger of the record's `width_px` and `height_px`)
   ..." — confirms the stored-metadata reading used in D3. No code change needed.

4. **[ANSWERED in v3.2]** What should `check_evidence` do if `photo_bytes` simply has no entry
   for a `photo_id` that appears in `item.photos`?
   — v3.2 §3 now adds: "A photo whose bytes I1 cannot return is not usable." v3.2 R1 adds: "a
   photo with no bytes counts as `not a JPEG`." Confirms the D4 reading exactly (missing bytes
   are reported with the same gap text as a failed JPEG decode). No code change needed.

5. Is the order of the returned gap strings significant? R3 of the policy engine explicitly
   says `rules_fired` order is not significant, but R1 says nothing either way for evidence
   gaps.

## §2 Policy evaluation order / null ModelOutput

6. "When ModelOutput is null, only R2, R13 and the fallback rule ... apply." Does "R13"
   really apply in full here, i.e. should `R13-LANE_NOT_ENABLED` be considered even though
   there is no `proposed_lane` to check against `AUTONOMOUS_LANES`? In practice this can never
   fire (since the fallback rule guarantees `rules_fired` is non-empty, so the mode can never
   be "otherwise AUTONOMOUS"), but it would help to know if that reasoning is intended or if
   R13 in the null path means "only check `EXECUTION_MODE == SHADOW`."

## R3 Reason code

7. "Using the grade **after** R4, add ... R3-CONFLICT if the stated reason is ... or the
   stated reason is `DEFECTIVE` and the grade is `NEW_WITH_TAGS`." If `stated_reason_source`
   is `NONE` (no form value and no extracted value), the brief text says "conflict check
   skipped" — confirming no `R3-CONFLICT` is possible in that case. But should `R3-LOW_CONFIDENCE`
   and `R3-WRONG_ITEM` still be evaluated when there is no stated reason at all? (I have assumed
   yes — those two depend only on `ModelOutput.reason_confidence` / `reason_code`, not on the
   stated reason.)

## R4 Condition grade

8. "Add `R4-INSPECTION_ISSUE` if `inspection_flags` contains any flag other than
   `NOT_ORIGINAL_ITEM`." Does this mean "contains at least one flag that is not
   `NOT_ORIGINAL_ITEM`" (so `[NOT_ORIGINAL_ITEM, ODOUR]` still fires it), or "the flag list,
   once `NOT_ORIGINAL_ITEM` is excluded, is the *only* content" (some other narrower reading)?
   I have taken the former, literal reading.

## R5 Lane routing

9. For the `DAMAGED` row: "`REFURBISH` unless `repairable = false`." `repairable` is typed as
   `bool | None` in §3. Does `None` (not yet captured) behave like "not known to be false", i.e.
   route to `REFURBISH`? The spec only contrasts `repairable = false` against the implicit
   default; it never states the `None` case explicitly. I have assumed `None` behaves the same
   as `true` (defaults to `REFURBISH`) since the rule is phrased as a one-sided exception.

10. Similarly, `donation_eligible` is `bool | None`. For `UNSELLABLE`/non-repairable `DAMAGED`,
    "`DONATE` if `donation_eligible = true`, else `DESTROY`" — does `None` count as the "else"
    branch (→ `DESTROY`)? I have assumed yes: only an explicit `true` routes to `DONATE`,
    anything else (`false` or `None`) routes to `DESTROY`.

## R13 Rollout controls

11. "If `LIVE` and the mode would otherwise be `AUTONOMOUS` but `proposed_lane` is not in
    `AUTONOMOUS_LANES`, add `R13-LANE_NOT_ENABLED`." Is "the mode would otherwise be
    `AUTONOMOUS`" evaluated strictly before R13 runs (i.e. `rules_fired` is empty after
    R2/R4/R3/R5), or does it also need to account for the (impossible, since model is present)
    fallback-rule path? I have assumed the former — this check only matters in the
    non-null-ModelOutput branch, and equals "no rule fired so far."

## §2 Policy evaluation order (added in v3.2)

13. v3.2 adds: "The policy engine raises an error and returns no decision if ModelOutput is
    null without exactly one of these three fallback rules, or if a fallback rule is given
    with a ModelOutput." The spec doesn't name an error type or message, since it's describing
    behaviour, not a Python interface. I have implemented this as a dedicated `ValueError`
    subclass (`PolicyContractError`) raised before any rule evaluation begins — see
    DECISIONS.md D13.

## General

12. The brief's required `PolicyResult.reason_code` is presumably `ModelOutput.reason_code`
    untouched (R3 never rewrites `reason_code`, it only derives `stated_reason_used`/
    `stated_reason_source` and adds rules). Please confirm this reading is correct — the spec
    never says R3 corrects `reason_code` the way R4 corrects `condition_grade`.
