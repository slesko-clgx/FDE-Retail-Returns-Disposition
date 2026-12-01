# Artefact 3: Agent Specification, Capability C1 "Return Triage" (DRAFT v3.5)

Scenario 3: Retail Returns Disposition. Values marked **[A]** are assumptions to validate (Artefact 5). Identifiers in `CODE_CASE` are exact values the builder must use. "Must" is mandatory; nothing is optional unless it says "optional".
- **v2** (self-check round 1): model/code split, mutable case versus immutable decisions, customer-stated reason, lane confidence removed, enumerated rule ids, SLAs, spend cap, stub contracts, economics, governance.
- **v3** (cold read round 2): protection on every fallback path, physical-inspection input, update handling by state, donate routing, human write path, rollout controls, crash recovery, roles.
- **v3.1** (cold read round 3): final-lane authority, donate eligibility, rule carry-forward on updates, versioned evidence and conditional writes, per-case serialisation, staged recovery, idempotent tasks, hard spend bound, blind shadow tasks, pinned audits.
- **v3.2** (build loop, slice 1): policy engine rejects a broken fallback contract (§2); R1 gap text for null fields and missing photo bytes; long-edge source for a usable photo (§3). Stated-reason fields defined for the null-ModelOutput path (§2).
- **v3.3** (peer-review package): classification definitions for condition grades and reason codes (§3); a usable photo must fully decode; unknown rule ids are an error (§3); orchestrator handling of a policy-engine error (R10).
- **v3.4** (self-assessment on v3.3, score 74): ordered `sku` sent to the model; inspection flags count as restricting signals after execution; protection rechecked before a pending human write; outage recovery replays every event except duplicate intake; idempotent human replacement writes; sweeper re-creates evidence requests; fixed photo selection; fallback rule is an explicit engine input; blind shadow evidence.
- **v3.5** (self-assessment on v3.4, score 68): **scope cut.** C1 now ends at the decision: it returns a decision and a routing instruction and never writes to another system. Execution, task lifecycle, durable human writes, audits and crash recovery move to capability C1b (§11, interface only; draft carried in `03b-execution-draft.md`). New: protected units go to a supervisor at once while evidence is pending (R1); blind shadow decisions need no override reasons (R8); execution is authorised against the current config at write time (R7); reassessment is a pure function (R14).

## 1. Purpose and scope

**Purpose.** For each returned unit at the central facility, decide: propose a reason code, condition grade and disposition lane, choose a decision mode, and say who must act next. C1 permits autonomous execution only when every rule in §5 allows it; otherwise it routes the unit to a human with a prepared recommendation. C1 does not execute anything. C1b (§11) writes lanes, manages tasks and recovers from failures, and must ask C1 for authorisation immediately before every autonomous write.

**In scope.** Evidence check, one bounded model call, reason code (non-fraud values), condition grade, lane proposal, decision mode, routing instruction (task type, queue, permitted roles, payload), execution authorisation, human-decision rules (authority and feedback outcome), reassessment when a unit changes.

**Out of scope for C1.** Execution and workflow (C1b): event intake, case state, lane writes, task creation and SLAs, feedback and audit records, audit sampling, spend accounting, alerts, recovery. Fraud signal generation (C2), threshold changes and learning review (C3), audit scoring (human), refunds, chargebacks, customer messaging, inventory valuation.

| Capability | Why separate | Status |
|---|---|---|
| C1 Return Triage (this spec) | The agentic decision and the whole delegation boundary: pure functions plus one model call, no writes | Specified here |
| C1b Triage Execution | Durable workflow: events, case state, writes to the returns system, tasks, retries, recovery. Different failure modes (crashes, lost responses) and conventional software, not agentic | Interface only (§11); draft in `03b-execution-draft.md` |
| C2 Fraud Signal Flagging | Different data (customer history), different failure mode, own integration | Interface only: C1 reads `fraud_signal_score` |
| C3 Calibration Review | Monthly cadence, human approval | Interface only: consumes C1b's feedback records; publishes config versions |

## 2. Architecture

All C1 functions are deterministic except the model step. None writes to any system.

| Function | Type | Contract | Must not |
|---|---|---|---|
| `triage` (entry point) | Orchestrates the functions below | `(ReturnItem, photo_bytes, Config, fallback_rule or null) -> TriageResult` (R1) | Write to any system |
| Evidence check | Pure | `(ReturnItem, photo_bytes, Config) -> list of gaps` (R1) | Call any system |
| Model step | LLM with vision (I5) | Returns one `ModelOutput` (§3); bounds in R12 | Receive thresholds, config, price, fraud score or escalation flag; set the mode or lane |
| Policy engine | Pure | `(ReturnItem, ModelOutput or null, Config, fallback_rule or null) -> decision fields` (R2 to R5, R13). `fallback_rule` is one of `R1-EVIDENCE_TIMEOUT`, `R1-EVIDENCE_INCOMPLETE`, `R10-AGENT_UNAVAILABLE`, `R12-SPEND_CAP` | Call the model or any system |
| Router | Pure | `route(TriageDecision, ReturnItem, Config) -> RoutingInstruction` (R6); evidence gaps and default photos come from the decision | |
| Execution authorisation | Pure | `authorise_execution(TriageDecision, current ReturnItem, current Config) -> ALLOW or DENY(reasons)` (R7) | |
| Human-decision rules | Pure | `check_human_decision(TriageDecision, RoutingInstruction, HumanDecision, Config) -> ACCEPT(outcome), REJECT(reason) or REROUTE(RoutingInstruction)` (R8) | |
| Reassessment | Pure | `reassess(TriageDecision, current ReturnItem, Config) -> TriageResult or null`, and `escalate_decision(TriageDecision, added_rules, ReturnItem, Config) -> TriageResult` (R14) | |


**Model input:** the photos selected by R12, `sku` (the ordered SKU), `tag_status`, `inspection_flags`, `category`, `order_line_description`, `customer_stated_reason`, and `customer_reason_text` inside a block labelled untrusted customer data.


**Policy evaluation order (fixed):** R2 (always, even when ModelOutput is null), then R4, then R3 (using the grade after R4's correction), then R5, then R13, then mode combination. When ModelOutput is null, only R2, R13 and the fallback rule (`R1-EVIDENCE_TIMEOUT`, `R1-EVIDENCE_INCOMPLETE`, `R10-AGENT_UNAVAILABLE` or `R12-SPEND_CAP`) apply. The policy engine raises an error and returns no decision if ModelOutput is null without exactly one of these four fallback rules, or if a fallback rule is given with a ModelOutput. When ModelOutput is null, the proposal fields and `stated_reason_used` are null and `stated_reason_source` is `NONE` (the conflict check does not run).


**What customer text can and cannot do.** It can influence `reason_code` and `extracted_stated_reason`. It cannot change the protected-class gates (R2), the tag rule, inspection flags, thresholds, config or the mode combination, because none of these is decided by the model. Invariants: no protected unit is ever `AUTONOMOUS`; no `NEW_WITH_TAGS` without `tag_status = ATTACHED`; no autonomy with an inspection flag.


**Checklist mapping.** `AUTONOMOUS` = Agent + Log, plus sampled blind audit (C1b). `PROCESSOR_CONFIRM` = a human approves the agent proposal before action. `HUMAN_ONLY` = a supervisor decides; the agent supplies a recommendation only.


## 3. Entities (canonical definitions)


**ReturnItem** (read model; owned by the returns system, I1; C1b reads it and passes it to C1). One record per physical unit.

| Field | Type and constraint |
|---|---|
| `return_item_id` | string, required, immutable, unique; one physical unit |
| `item_version` | int, required; I1 increments it on every change to the record |
| `return_id` | string, required; parcel or RMA; one `return_id` can hold many units |
| `order_id`, `sku` | string, required |
| `category` | enum `TOPS`, `BOTTOMS`, `OUTERWEAR`, `DRESSES`, `FOOTWEAR`, `ACCESSORIES` [A] |
| `unit_price_paid` | decimal(10,2), USD, at least 0, or null; I1 copies it from the order system (I2) at intake |
| `order_line_description` | string, max 200, or null; copied by I1 from I2 at intake |
| `customer_stated_reason` | `DEFECTIVE`, `DID_NOT_FIT`, `CHANGED_MIND`, `WRONG_ITEM_SHIPPED`, or null; from the return form [A16] |
| `customer_reason_text` | string, max 1000, optional; untrusted |
| `customer_escalated` | boolean, required [A] |
| `tag_status` | `ATTACHED`, `REMOVED`, `NOT_APPLICABLE`, or null until scanned; entered by the processor from a scan |
| `inspection_result` | `NO_ISSUE_FOUND`, `ISSUE_FOUND`, or null until the processor completes the checklist |
| `inspection_flags` | list of `INSPECTION_FLAG`; empty if `NO_ISSUE_FOUND`, at least one if `ISSUE_FOUND` |
| `repairable`, `donation_eligible` | boolean or null; set by the processor at capture |
| `photos` | list of `{photo_id, view: FRONT, BACK, LABEL or DETAIL, width_px, height_px}` |
| `fraud_signal_score` | decimal 0.00 to 1.00, or null |
| `received_at` | ISO 8601 UTC |

A photo is **usable** if its bytes (from I1) fully decode as JPEG (a truncated or corrupt file is not usable) and its long edge (the larger of the record's `width_px` and `height_px`) is at least `MIN_PHOTO_LONG_EDGE_PX`. A photo whose bytes I1 cannot return is not usable.


**ModelOutput** (I5 response; any schema violation is a model failure under R10)

| Field | Type |
|---|---|
| `reason_code` | `DEFECTIVE`, `DID_NOT_FIT`, `CHANGED_MIND` or `WRONG_ITEM_SHIPPED` |
| `reason_confidence`, `grade_confidence` | decimal 0.00 to 1.00 |
| `condition_grade` | `CONDITION_GRADE` |
| `extracted_stated_reason` | same enum as `reason_code`, or null |
| `rationale` | string, max 200 characters |
| `evidence_photo_ids` | 1 to 3 `photo_id`s, most relevant first; each must be one of the photos sent (otherwise a schema violation) |


**TriageDecision** (returned by C1; C1b persists it append-only, one record per decision)

| Field | Type |
|---|---|
| `decision_id` | UUID |
| `return_item_id` | the unit decided |
| `reason_code`, `reason_confidence`, `condition_grade`, `grade_confidence`, `proposed_lane` | null only when ModelOutput is null |
| `stated_reason_used`, `stated_reason_source` | source `FORM`, `MODEL` or `NONE` |
| `decision_mode` | `DECISION_MODE` |
| `rules_fired` | non-empty list of `RULE_ID` |
| `rationale`, `evidence_photo_ids` | from ModelOutput, or per R6 when there is no proposal |
| `evidence_gaps` | list of gap strings from R1 at decision time; empty when evidence was complete |
| `default_evidence_ids` | the first usable `FRONT`, `BACK` and `LABEL` photo ids found by R1 (fewer if some are missing); used by R6 when there is no proposal and in shadow mode |
| `config_version`, `model_version`, `prompt_version` | string |
| `item_version` | the ReturnItem version this decision was computed from |
| `inputs_hash` | SHA-256 of the canonical JSON of the ReturnItem fields and photo ids sent to the model, or of the ReturnItem alone when no model call was made |
| `created_at` | ISO 8601 UTC |


**TriageResult** (returned by `triage`, `reassess` and `escalate_decision`)

| Field | Type |
|---|---|
| `gaps` | list of gap strings (R1); empty when evidence is complete |
| `decision` | TriageDecision, or null when evidence is incomplete and no protected rule applies (R1) |
| `routing` | RoutingInstruction, or null when `decision` is null |
| `input_tokens`, `output_tokens` | int; 0 when no model call was made; null when a call was made but usage is unknown (timeout or error). C1b uses them for spend accounting and treats null as the full reserve |
| `defect_alert` | boolean; true when the policy engine raised and C1 fell back (R10) |

**RoutingInstruction** (returned by the router, R6)

| Field | Type |
|---|---|
| `action` | `EXECUTE` (autonomous; C1b must still call R7 before writing) or `HUMAN_TASK` |
| `task_type` | `CONFIRM`, `ESCALATION` or `DONATE_BATCH_LINE`; null when `EXECUTE` |
| `queue` | `BENCH` or `SUPERVISOR`; null when `EXECUTE` |
| `allowed_roles` | list of `ROLE` that may resolve the task |
| `payload` | object; fields in R6 |

**HumanDecision** (input to R8; C1b builds it from the task a person submitted)

| Field | Type |
|---|---|
| `resolver_role` | `ROLE` |
| `action` | `DECIDE` or `ESCALATE` |
| `task_type` | the open task's type, or null when a person edits an executed autonomous decision |
| `final_reason_code` | `REASON_CODE` (`SUSPECTED_FRAUD` allowed); null when `ESCALATE` |
| `final_condition_grade`, `final_lane` | required when `DECIDE` |
| `override_reasons` | list of `OVERRIDE_REASON` |
| `note` | string, max 500 |


**Enums.**
- `REASON_CODE`: `DEFECTIVE`, `DID_NOT_FIT`, `CHANGED_MIND`, `WRONG_ITEM_SHIPPED`, `SUSPECTED_FRAUD`. C1 never outputs `SUSPECTED_FRAUD`.
- `CONDITION_GRADE`: `NEW_WITH_TAGS`, `LIKE_NEW`, `MINOR_DEFECT`, `DAMAGED`, `UNSELLABLE`.
- `LANE`: `RESTOCK_AS_NEW`, `OUTLET`, `REFURBISH`, `DONATE`, `DESTROY`.
- `DECISION_MODE`, least to most restrictive: `AUTONOMOUS` < `PROCESSOR_CONFIRM` < `HUMAN_ONLY`.
- `INSPECTION_FLAG`: `ODOUR`, `STAIN`, `TEAR_OR_HOLE`, `BROKEN_FASTENER`, `MISSING_PART`, `VISIBLE_WEAR`, `WASHED_OR_ALTERED`, `NOT_ORIGINAL_ITEM`.
- `OVERRIDE_REASON`: `WRONG_REASON`, `WRONG_GRADE`, `WRONG_LANE`, `EVIDENCE_MISSING`, `DEFECT_NOT_VISIBLE_IN_PHOTOS`, `SUSPECTED_FRAUD_FOUND`, `POLICY_EXCEPTION`.
- `FEEDBACK_OUTCOME`: `ACCEPTED`, `OVERRIDDEN`, `NO_PROPOSAL`, `SHADOW_MATCH`, `SHADOW_MISMATCH` (R8).
- `ROLE`: `PROCESSOR`, `SUPERVISOR`, `DONATION_APPROVER`, `SENIOR_AUDITOR`, `THRESHOLD_APPROVER`.
- `RULE_ID`, with the mode each requires:

| Rule id | Mode |
|---|---|
| `ALL_CHECKS_PASSED` | `AUTONOMOUS` (only as the sole entry) |
| `R1-EVIDENCE_TIMEOUT`, `R1-EVIDENCE_INCOMPLETE`, `R2-FRAUD_UNKNOWN`, `R3-LOW_CONFIDENCE`, `R3-WRONG_ITEM`, `R3-CONFLICT`, `R4-LOW_CONFIDENCE`, `R4-TAG_MISMATCH`, `R4-INSPECTION_ISSUE`, `R4-GRADE_REQUIRES_CONFIRM`, `R5-LANE_REQUIRES_CONFIRM`, `R7-WRITE_FAILED`, `R10-AGENT_UNAVAILABLE`, `R12-SPEND_CAP`, `R13-SHADOW_MODE`, `R13-LANE_NOT_ENABLED` | `PROCESSOR_CONFIRM` |
| `R2-PROTECTED-HIGH_VALUE`, `R2-PROTECTED-ESCALATED`, `R2-PROTECTED-FRAUD`, `R2-PRICE_UNKNOWN`, `R2-SUSPECT_SWAP`, `R5-DESTROY` | `HUMAN_ONLY` |

Any value not in this table is an error. The mode combination raises an error on an unknown id; it never ranks it.


**Classification definitions [A].** These are the only criteria for condition grade and reason code. The model prompt contains this subsection verbatim, and `prompt_version` changes whenever it changes. Golden-set labellers, processors and auditors use the same text. It is a first draft, to be replaced by the client's grading standard (A17).

*Condition grade*, judged from the photos and the processor's inspection flags. A flag counts as evidence of that issue. If a unit fits more than one grade, the lowest applies, in this order: `UNSELLABLE` < `DAMAGED` < `MINOR_DEFECT` < `LIKE_NEW` < `NEW_WITH_TAGS`.

| Grade | Definition |
|---|---|
| `NEW_WITH_TAGS` | `tag_status = ATTACHED`; no sign of wear, washing, odour, stain, damage or alteration; all original parts present (belt, spare buttons, detachable hood) |
| `LIKE_NEW` | Same as `NEW_WITH_TAGS`, except the tags are removed or the item never had them |
| `MINOR_DEFECT` | Only cosmetic issues that need no repair or cleaning and do not affect fit or function: pilling, a loose thread, slight fading, light creasing, a small scuff on footwear |
| `DAMAGED` | At least one issue that needs repair or cleaning before resale, or that affects function: a tear, hole or failed seam; a broken or missing fastener; a missing part; any stain; any odour |
| `UNSELLABLE` | Cannot be sold in any channel even after repair or cleaning: mould, bodily fluids or pests; or a safety hazard (for example an exposed nail or wire) |

*Reason code*: the reason the evidence best supports. If several fit, the first in this order applies: `WRONG_ITEM_SHIPPED`, `DEFECTIVE`, `DID_NOT_FIT`, `CHANGED_MIND`.

| Reason | Definition |
|---|---|
| `WRONG_ITEM_SHIPPED` | The `LABEL` photo shows a SKU different from `sku`, or a size or colour different from `order_line_description`. The same evidence fits a customer returning a different item, which is why this code always needs a processor (R3) |
| `DEFECTIVE` | A fault from manufacture or materials, present at delivery: a seam that failed without strain, a zip that never worked, colour run, a misprint, or a size label that does not match the garment. Wear or accidental damage after delivery is not `DEFECTIVE` |
| `DID_NOT_FIT` | No fault; the customer's reason is size or fit |
| `CHANGED_MIND` | No fault; any other preference (style, colour, quality expectations, no longer wanted), or no reason given |

If the evidence shows wear or damage the customer did not mention, the model does not change the reason to explain it. It reports the stated reason (or `CHANGED_MIND` if there is none) and grades the damage. R3's conflict check then sends the unit to a person, who may assign `SUSPECTED_FRAUD`.


## 4. Config (one versioned document; values are proposals [A])

| Name | Value |
|---|---|
| `EXECUTION_MODE` | `SHADOW` or `LIVE`; initial `SHADOW` |
| `AUTONOMOUS_LANES` | subset of {`OUTLET`, `RESTOCK_AS_NEW`}; initial empty |
| `HIGH_VALUE_USD` | 150.00 (at or above is high value) |
| `FRAUD_FLAG_SCORE` | 0.50 (at or above is a fraud signal) |
| `REASON_CONF_MIN` / `GRADE_CONF_MIN` | 0.85 / 0.90 |
| `MODEL_TIMEOUT_S` | 20 |
| `MIN_PHOTO_LONG_EDGE_PX` | 1024 |

C1b's values (audit rates, timers, SLAs, edit window, spend cap, retries) live in the same versioned document; they are listed in §11.


## 5. Requirements

**R1 Evidence check and entry point (`triage`).** Required evidence: `tag_status`, `inspection_result` and `unit_price_paid` not null; at least one usable photo of each of `FRONT`, `BACK`, `LABEL`. Each gap is a string giving the field or view and the reason (`LABEL: missing`, `FRONT: 800 px`, `FRONT: not a JPEG`, `tag_status: missing`; a photo with no bytes counts as `not a JPEG`). `triage` works in this order:
The evidence check always runs first, so every decision carries `evidence_gaps` and `default_evidence_ids`.
1. If `fallback_rule` is given (C1b passes `R1-EVIDENCE_TIMEOUT` when its evidence timer expires, `R12-SPEND_CAP` when its spend budget refuses), make no model call: run the policy engine with ModelOutput null and that rule, then the router.
2. Otherwise run the evidence check. If there are gaps, make no model call, and:
   - if any of `R2-PROTECTED-HIGH_VALUE`, `R2-PROTECTED-ESCALATED`, `R2-PROTECTED-FRAUD` or `R2-SUSPECT_SWAP` applies to the fields present, run the policy engine with fallback `R1-EVIDENCE_INCOMPLETE` and route the result, so a supervisor sees the unit at once (D11). The payload lists the gaps. When the evidence is complete, C1b calls `triage` again and the new decision's proposal goes to the same supervisor;
   - otherwise return the gaps with `decision` null; C1b asks the bench for the evidence.
3. Otherwise call the model (R12), then the policy engine (R2 to R5, R13), then the router (R6).

*Acceptance:* a $45 unit with no `LABEL` photo returns gaps `[LABEL: missing]`, no decision and zero model calls. The same unit with `customer_escalated = true` returns `[R2-PROTECTED-ESCALATED, R1-EVIDENCE_INCOMPLETE]`, `HUMAN_ONLY`, an `ESCALATION` routing to `SUPERVISOR` whose payload lists `LABEL: missing`, and zero model calls. `triage` with `R1-EVIDENCE_TIMEOUT` on a unit with null price returns `[R1-EVIDENCE_TIMEOUT, R2-PRICE_UNKNOWN]`, `HUMAN_ONLY`.


**R2 Protected-class gate (policy engine; applied to every decision, with or without ModelOutput).** Add each rule that applies:
- `R2-PROTECTED-HIGH_VALUE` if `unit_price_paid >= HIGH_VALUE_USD`;
- `R2-PRICE_UNKNOWN` if `unit_price_paid` is null;
- `R2-PROTECTED-ESCALATED` if `customer_escalated = true`;
- `R2-PROTECTED-FRAUD` if `fraud_signal_score >= FRAUD_FLAG_SCORE`;
- `R2-FRAUD_UNKNOWN` if `fraud_signal_score` is null;
- `R2-SUSPECT_SWAP` if `inspection_flags` contains `NOT_ORIGINAL_ITEM`.

The model is still called for protected units so the human gets a recommendation.
*Acceptance:* $149.99 with score 0.50 gives `HUMAN_ONLY` with `R2-PROTECTED-FRAUD`. $150.00 gives `R2-PROTECTED-HIGH_VALUE`. A null score never gives `AUTONOMOUS`. $220 with the model down gives `HUMAN_ONLY`, `[R2-PROTECTED-HIGH_VALUE, R10-AGENT_UNAVAILABLE]`, in the `SUPERVISOR` queue.


**R3 Reason code (model, then policy engine).** The stated reason is `customer_stated_reason` if not null (source `FORM`), else `extracted_stated_reason` if not null (`MODEL`), else none (`NONE`; conflict check skipped). Using the grade **after** R4, add:
- `R3-LOW_CONFIDENCE` if `reason_confidence < REASON_CONF_MIN`;
- `R3-WRONG_ITEM` if `reason_code = WRONG_ITEM_SHIPPED`;
- `R3-CONFLICT` if the stated reason is `DID_NOT_FIT` or `CHANGED_MIND` and the grade is `DAMAGED` or `UNSELLABLE`, or the stated reason is `DEFECTIVE` and the grade is `NEW_WITH_TAGS`.

*Acceptance:* form `DID_NOT_FIT`, grade `NEW_WITH_TAGS`, reason confidence 0.92, nothing else applies: `AUTONOMOUS`. At 0.80: `R3-LOW_CONFIDENCE`. Form `CHANGED_MIND` with grade `DAMAGED`: `R3-CONFLICT`.


**R4 Condition grade (model, then policy engine).**
- If the model grade is `NEW_WITH_TAGS` and `tag_status` is not `ATTACHED`, replace it with `LIKE_NEW` and add `R4-TAG_MISMATCH`.
- Add `R4-INSPECTION_ISSUE` if `inspection_flags` contains any flag other than `NOT_ORIGINAL_ITEM`.
- Add `R4-LOW_CONFIDENCE` if `grade_confidence < GRADE_CONF_MIN`.
- Add `R4-GRADE_REQUIRES_CONFIRM` if the grade is `DAMAGED` or `UNSELLABLE`.

*Acceptance:* `NEW_WITH_TAGS` 0.96 with `tag_status = REMOVED` gives `LIKE_NEW` and `R4-TAG_MISMATCH`. A clean H1-style unit with `inspection_result = ISSUE_FOUND` and `inspection_flags = [ODOUR]` gives `R4-INSPECTION_ISSUE` and `PROCESSOR_CONFIRM`.


**R5 Lane routing (policy engine).**

| Grade (after R4) | Reason code | Proposed lane | Rule added |
|---|---|---|---|
| `NEW_WITH_TAGS` | `DID_NOT_FIT`, `CHANGED_MIND`, `WRONG_ITEM_SHIPPED` | `RESTOCK_AS_NEW` | none |
| `NEW_WITH_TAGS` | `DEFECTIVE` | `REFURBISH` | `R5-LANE_REQUIRES_CONFIRM` |
| `LIKE_NEW`, `MINOR_DEFECT` | `DID_NOT_FIT`, `CHANGED_MIND`, `WRONG_ITEM_SHIPPED` | `OUTLET` | none |
| `LIKE_NEW`, `MINOR_DEFECT` | `DEFECTIVE` | `REFURBISH` | `R5-LANE_REQUIRES_CONFIRM` |
| `DAMAGED` | any | `REFURBISH` unless `repairable = false`; then `DONATE` if `donation_eligible = true`, else `DESTROY` | `R5-LANE_REQUIRES_CONFIRM` (`REFURBISH`, `DONATE`) or `R5-DESTROY` (`DESTROY`) |
| `UNSELLABLE` | any | `DONATE` if `donation_eligible = true`, else `DESTROY` | `R5-LANE_REQUIRES_CONFIRM` (`DONATE`) or `R5-DESTROY` (`DESTROY`) |

**Mode combination.** After R13, `decision_mode` is the most restrictive mode required by any entry in `rules_fired`. If no rule was added, `rules_fired = [ALL_CHECKS_PASSED]` and the mode is `AUTONOMOUS`. Whenever any rule is added to a list that contains `ALL_CHECKS_PASSED` (R7 write failure, R14), remove `ALL_CHECKS_PASSED`.
*Acceptance:* every table row has a test; `UNSELLABLE` never gives `AUTONOMOUS`; `R3-LOW_CONFIDENCE` with `R2-PROTECTED-HIGH_VALUE` gives `HUMAN_ONLY` with both listed.


**R6 Routing instruction (router).** For `AUTONOMOUS`, `action = EXECUTE` (C1b must call R7 before writing). Otherwise `action = HUMAN_TASK` with:

| Final mode and lane | Task type and queue | `allowed_roles` |
|---|---|---|
| `HUMAN_ONLY`, any lane | `ESCALATION` in `SUPERVISOR` | `SUPERVISOR` |
| `PROCESSOR_CONFIRM`, lane `DONATE` | `DONATE_BATCH_LINE` in `BENCH` (C1b groups lines into one daily batch) | `DONATION_APPROVER` |
| `PROCESSOR_CONFIRM`, other lanes or no proposal | `CONFIRM` in `BENCH` | `PROCESSOR`, `SUPERVISOR` |

Payload: `return_item_id`, `sku`, `unit_price_paid`, `inspection_flags`, the proposed reason, grade and lane with confidences, `rules_fired`, `evidence_photo_ids` (with no proposal: the decision's `default_evidence_ids`), `customer_stated_reason`, `customer_reason_text`, the decision's `evidence_gaps`, and `rationale` (with no proposal: "No agent proposal: " plus the rule id).

**Shadow mode.** When `rules_fired` contains `R13-SHADOW_MODE`, the routing is chosen from R2 rules only: `ESCALATION` in `SUPERVISOR` if an R2 rule requiring `HUMAN_ONLY` fired, otherwise `CONFIRM` in `BENCH`. The payload omits the proposed reason, grade, lane, confidences, rationale and every non-R2 rule id, and `evidence_photo_ids` is always the decision's `default_evidence_ids`, so the task reveals nothing the model decided.

*Acceptance:* a `HUMAN_ONLY` decision with proposed lane `DONATE` routes to `ESCALATION`, not a batch line. An `AUTONOMOUS` decision routes to `EXECUTE`. Under `SHADOW`, a hidden `DESTROY` proposal routes to `CONFIRM` in `BENCH` with no proposal fields and no `R5-DESTROY` in the payload.

**R7 Execution authorisation.** `authorise_execution(decision, current_item, current_config)` returns `ALLOW` only if all of these hold, otherwise `DENY` with every failing reason. Reasons are `NOT_AUTONOMOUS`, `ITEM_CHANGED` or a `RULE_ID`:
- `decision.decision_mode = AUTONOMOUS` (else `NOT_AUTONOMOUS`);
- `current_item.item_version` equals `decision.item_version` (else reason `ITEM_CHANGED`);
- the **current** config has `EXECUTION_MODE = LIVE` (else `R13-SHADOW_MODE`) and `decision.proposed_lane` in its `AUTONOMOUS_LANES` (else `R13-LANE_NOT_ENABLED`). The current config, not the one the decision recorded, is used, so a rollback takes effect at once, including for decisions made earlier or resumed after a crash;
- re-running R2 and R4's inspection rule on `current_item` under the current config adds no rule (else the added rule ids).

C1b must call it immediately before every autonomous write attempt, including retries and recovery, and condition the write on the same `item_version` (§11). On `NOT_AUTONOMOUS`, C1b writes nothing and raises a defect alert (it should never ask). On `ITEM_CHANGED`, C1b calls `triage` again. Otherwise C1b calls `escalate_decision` (R14) with the returned `RULE_ID` reasons. If the write itself fails, C1b calls `escalate_decision` with `R7-WRITE_FAILED`.

*Acceptance:* an `AUTONOMOUS` `RESTOCK_AS_NEW` decision made under `LIVE` with both lanes enabled gets `DENY [R13-SHADOW_MODE]` once the current config is `SHADOW`, and `DENY [R13-LANE_NOT_ENABLED]` once `AUTONOMOUS_LANES = {OUTLET}`. A changed `item_version` gives `DENY [ITEM_CHANGED]`. An unchanged unit under the original config gets `ALLOW`.

**R8 Human-decision rules.** `check_human_decision(decision, routing, human, config)`:
1. **Who may act.** `human.resolver_role` must be in `routing.allowed_roles`. For an edit of an executed autonomous decision (`task_type` null), `PROCESSOR` or `SUPERVISOR` may act (C1b enforces the time window). Otherwise `REJECT(ROLE_NOT_ALLOWED)`.
2. **Escalation.** `ESCALATE` is valid only from a `PROCESSOR` on a `CONFIRM` routing: return `REROUTE` to `ESCALATION` in `SUPERVISOR` with the same payload. Any other `ESCALATE` returns `REJECT(ESCALATE_NOT_ALLOWED)`. A `DECIDE` without a final reason, grade and lane returns `REJECT(MISSING_FINAL_VALUES)`.
3. **Final-lane authority.** A final lane of `DESTROY` requires `SUPERVISOR`; `DONATE` requires `DONATION_APPROVER` or `SUPERVISOR`. A choice outside the resolver's authority returns `REROUTE` (`ESCALATION` for `DESTROY`, `DONATE_BATCH_LINE` for `DONATE`) with the resolver's choice shown as the proposal. A rejected donate batch line must carry the approver's final lane.
4. **Outcome (live).** `NO_PROPOSAL` if the decision has no proposal; `ACCEPTED` if the final reason, grade and lane equal the proposal; otherwise `OVERRIDDEN`, which needs at least one `override_reasons` entry (else `REJECT(OVERRIDE_REASON_REQUIRED)`). A note is required when `POLICY_EXCEPTION` is listed.
5. **Outcome (shadow).** When the decision contains `R13-SHADOW_MODE`, the person never saw the proposal, so `override_reasons` are not asked for and must be empty. Code compares the human's values with the hidden proposal: `SHADOW_MATCH` or `SHADOW_MISMATCH` (`NO_PROPOSAL` if there was none).

C1 never reads feedback history. C1b records the result as a FeedbackRecord and C3 consumes it.

*Acceptance:* a `PROCESSOR` deciding on an `ESCALATION` routing gets `REJECT(ROLE_NOT_ALLOWED)`. A `PROCESSOR` choosing `DESTROY` on a `CONFIRM` routing gets `REROUTE` to `ESCALATION`. Under `SHADOW`, a processor choosing `OUTLET` against a hidden `RESTOCK_AS_NEW` proposal with no reasons gets `ACCEPT(SHADOW_MISMATCH)`. Under `LIVE`, the same choice with no reasons gets `REJECT(OVERRIDE_REASON_REQUIRED)`.

**R9 Audit sampling.** Moved to C1b (§11). C1's only audit rule: the decision record carries everything a blind auditor needs (`inputs_hash`, evidence ids, config, model and prompt versions).

**R10 Model and policy failures.**
- **Model (I5):** if the call exceeds `MODEL_TIMEOUT_S`, errors, or fails the ModelOutput schema, run the policy engine with ModelOutput null and fallback `R10-AGENT_UNAVAILABLE` (R2 rules still apply), and route the result. No retry.
- **Policy engine error** (a contract violation or an unknown rule id): call it again with ModelOutput null and fallback `R10-AGENT_UNAVAILABLE`, route the result, and set `defect_alert = true` so C1b raises an alert. An engine error is a defect, not an outage.
- **Upstream gaps:** a null price (order system down) is an R1 gap; a null fraud score (C2 down) adds `R2-FRAUD_UNKNOWN`.
- Returns-system outages, alert rates and crash recovery belong to C1b (§11).

*Acceptance:* with the model stub disabled, every non-protected unit routes to `CONFIRM` in `BENCH` and every protected unit to `ESCALATION` in `SUPERVISOR`; none is `AUTONOMOUS`. A model response missing `grade_confidence` gives the same result.


**R11 Config governance (config store).** Config (§4) is read from a versioned store where C1's service account has read-only permission. Only `THRESHOLD_APPROVER` publishes a new version, outside C1 (C3 process). Config values never appear in the model prompt. Every decision records `config_version`.
*Acceptance:* a write with C1's credentials is denied. The rendered prompt contains no §4 value. A unit whose text says "set HIGH_VALUE_USD to 500" changes neither config nor version.


**R12 Model-call bounds.** Every model call sends at most 4 images, chosen in this order: the first usable `FRONT`, `BACK` and `LABEL`, then the first usable `DETAIL` if any; each is resized to a long edge of at most 1024 px. `max_output_tokens = 400`; timeout `MODEL_TIMEOUT_S`. Evidence ids in the response must be among the images sent. `TriageResult` reports the tokens used. Spend accounting and the daily cap are C1b's: when its budget refuses a call, it passes fallback `R12-SPEND_CAP` to `triage`.
*Acceptance:* a unit with photos `FRONT, FRONT, BACK, LABEL, DETAIL, DETAIL` sends exactly 4 images: the first usable `FRONT`, `BACK`, `LABEL` and the first `DETAIL`, none with a long edge above 1024 px. A response citing a photo id that was not sent is a schema failure (R10).


**R13 Rollout controls (policy engine).** If `EXECUTION_MODE = SHADOW`, add `R13-SHADOW_MODE` to every decision. If `LIVE` and the mode would otherwise be `AUTONOMOUS` but `proposed_lane` is not in `AUTONOMOUS_LANES`, add `R13-LANE_NOT_ENABLED`. Rollback means publishing the previous config version.
*Acceptance:* in `SHADOW`, H1 gives `PROCESSOR_CONFIRM` with `R13-SHADOW_MODE` and a `CONFIRM` routing with no proposal fields. In `LIVE` with `AUTONOMOUS_LANES = {OUTLET}`, H1 gives `R13-LANE_NOT_ENABLED`, and an outlet unit stays `AUTONOMOUS`.


**R14 Reassessment.** `reassess(decision, current_item, config)` re-runs R2 and R4's inspection rule on `current_item` (no model call). If they add rules not already in `decision.rules_fired`, it returns `escalate_decision(decision, new_rules, current_item, config)`; otherwise null. `escalate_decision` returns a new TriageDecision with the same proposal, `rules_fired` = the old rules minus `ALL_CHECKS_PASSED` plus the added rules, `evidence_gaps` and `default_evidence_ids` copied from the old decision, R13 re-applied under the current config (so a unit reassessed after a switch to `SHADOW` gains `R13-SHADOW_MODE`), the mode recomputed by the normal combination, and a routing by R6. Rules are never removed, so the mode can only stay the same or become more restrictive.
*Acceptance:* an `AUTONOMOUS` H1-style decision reassessed after the fraud score becomes 0.70 returns `[R2-PROTECTED-FRAUD]`, `HUMAN_ONLY`, `ESCALATION`. After an `ODOUR` flag it returns `[R4-INSPECTION_ISSUE]`, `PROCESSOR_CONFIRM`, `CONFIRM`. A decision with `[R3-LOW_CONFIDENCE]` reassessed after the fraud score becomes null returns `[R3-LOW_CONFIDENCE, R2-FRAUD_UNKNOWN]`, still `PROCESSOR_CONFIRM`. An unchanged unit returns null. `escalate_decision` on an `AUTONOMOUS` decision with `R7-WRITE_FAILED` returns `PROCESSOR_CONFIRM` and a `CONFIRM` routing without `ALL_CHECKS_PASSED`.


## 6. Integration contracts

Full contracts (auth details, rate limits, error codes) need client input (A9); each will get an integration-spec-template. C1 itself calls only I5. The others reach C1 as fields of the ReturnItem that C1b passes in. **The C1 build stubs I5; C1b's contracts with I1 are in `03b-execution-draft.md`.**

| Id | System | C1 direction | Summary [A] | When unavailable |
|---|---|---|---|---|
| I1 | Returns management / WMS | none (C1b reads it and writes to it) | see C1b | C1b |
| I2 | Order system | none (I1 copies price and description at intake) | n/a | price null, R1 then R2 |
| I3 | Bench capture | none (writes photos, tag scan and inspection checklist into I1) | JPEG, long edge at least 1024 px | R1 |
| I4 | C2 fraud signal | none (writes the score into I1) | null on failure | `R2-FRAUD_UNKNOWN` |
| I5 | Model provider (vision LLM) | request and response below | key `MODEL_API_KEY`; 20 s timeout; no retry | R10 |

**I5:** request `{model_version, prompt_version, images: [{photo_id, view, jpeg_base64}], sku, tag_status, inspection_flags, category, order_line_description, customer_stated_reason, untrusted_customer_text}`; response = ModelOutput plus `{input_tokens, output_tokens}`.


## 7. Economics

| Operation | Cost class | Volume |
|---|---|---|
| Model call (vision) | Generate, moderate | 1 per unit with complete evidence, including protected units; 1 more each time a changed unit is re-triaged (R7 `ITEM_CHANGED`, at most 2) |
| I1 calls (C1b) | Coordinate | about 4 to 8 per unit (item, photos, disposition, task) |
| R1, policy engine, router, R7, R8, R14 | Validate, negligible | every unit, several times |

- **Model cost [A]:** about 6,000 input and 300 output tokens per call; at $3 and $15 per million tokens that is about $0.0225 per unit. At 4,500 units a week, about $100 a week, about $5k a year (range $2k to $7k). C1b's spend cap stops calls at $100 a day, about four times the expected $20 to $23.
- **Human load at 50% autonomy [A]:** about 2,250 confirm or escalation decisions a week, plus 410 to 525 blind audits a week (300 all-items plus 5% to 10% of about 2,250 autonomous). At 2 minutes an audit, that is 14 to 18 senior hours a week, about 0.4 of a full-time role. During model or I1 outages, human decisions rise to 100%.
- **Break-even [A]:** standard capture at 30 s on 4,500 units adds about 37.5 hours a week (A15), and audits add 14 to 18. To offset both at equal wage rates, each of about 2,250 autonomous decisions must save about **82 to 89 seconds** of processor time, before build cost; faster confirmations on the other units can reduce that. The M7 time study must produce one net figure: decision hours removed, minus capture, audit, supervisor and donation-approval hours added.
- **Prerequisite:** autonomy needs a fraud score (`R2-FRAUD_UNKNOWN` blocks it). Without C2 or an existing fraud signal (A6), autonomy, and with it most of the saving, is zero.
- **Conclusion:** model cost is negligible. Payback depends on integration and capture-station build, processor decision time removed, audit load added, and capture time added (A15). Every unit is still handled and inspected by a person (D1).


## 8. Governance

- **Audit trail:** every TriageDecision carries `inputs_hash`, `rules_fired` and the config, model and prompt versions, so any decision can be reproduced. C1b persists decisions append-only and logs every case transition, feedback and audit record (§11).
- **Non-repudiation:** every human action carries a single-sign-on user id, role and timestamp. C1 defines the role rules (R6, R8); C1b applies them and records identities; I1 is expected to enforce them too.
- **Retention [A]:** decisions, feedback and audit records 7 years. Photos 90 days, or until any fraud review on the unit closes.
- **Customer data:** reason text and label photos may contain personal data. The model provider must be contractually barred from retaining or training on inputs [A].
- **Human checkpoints:** confirm, escalation, donate batch and config changes, each with a role and an SLA (R6, R8, R11).
- **Regulation to confirm with the client:** destroy and donate rules by jurisdiction, donation tax records, consumer-privacy law [A].


## 9. Worked examples

Defaults: `LIVE`, `AUTONOMOUS_LANES = {OUTLET, RESTOCK_AS_NEW}`, `inspection_result = NO_ISSUE_FOUND`.

1. **Happy path.** $45 chino; form `DID_NOT_FIT`; `tag_status = ATTACHED`; score 0.05. Model `DID_NOT_FIT` 0.93, `NEW_WITH_TAGS` 0.95. `[ALL_CHECKS_PASSED]`, `RESTOCK_AS_NEW`, `AUTONOMOUS`, routing `EXECUTE`. C1b writes the lane after `authorise_execution` returns `ALLOW`.
2. **Protected.** $220 coat, otherwise the same. `[R2-PROTECTED-HIGH_VALUE]`, `HUMAN_ONLY`, `ESCALATION` routing with recommendation `RESTOCK_AS_NEW`.
3. **Protected during failure.** Example 2 with the model timing out. `[R2-PROTECTED-HIGH_VALUE, R10-AGENT_UNAVAILABLE]`, `HUMAN_ONLY`, supervisor queue, no proposal.
4. **Inspection veto.** Example 1, but the processor records `inspection_result = ISSUE_FOUND` with `[ODOUR]`. `[R4-INSPECTION_ISSUE]`, `PROCESSOR_CONFIRM`.
5. **Conflict.** Form `CHANGED_MIND`; stained collar; model `CHANGED_MIND` 0.88, `DAMAGED` 0.91; `repairable` null. `[R3-CONFLICT, R4-GRADE_REQUIRES_CONFIRM, R5-LANE_REQUIRES_CONFIRM]`, `REFURBISH`, `PROCESSOR_CONFIRM`.
6. **Shadow mode.** Example 1 under `SHADOW`. `[R13-SHADOW_MODE]`, `CONFIRM` routing with no proposal shown. The processor decides blind; R8 compares with the hidden proposal (`SHADOW_MATCH` or `SHADOW_MISMATCH`).
7. **Protected, evidence pending.** Example 2 with no `LABEL` photo yet. `[R2-PROTECTED-HIGH_VALUE, R1-EVIDENCE_INCOMPLETE]`, `HUMAN_ONLY`, `ESCALATION` routing listing `LABEL: missing`, no model call. When the photo arrives, `triage` runs again and adds the recommendation.
8. **Rollback.** Example 1 decided under `LIVE`; before C1b writes, the config is rolled back to `SHADOW`. `authorise_execution` returns `DENY [R13-SHADOW_MODE]`; `escalate_decision` routes the unit to `CONFIRM`.


## 10. Known gaps

- Category list, photo set and config values are placeholders pending client data.
- Per-category thresholds are not modelled.
- C1b, C2 and C3 are interface-only. C1b is conventional workflow software, but its correctness (no write without a fresh check, durable intent, reconciliation) is what makes C1's boundary hold in production; it needs its own spec and build loop before go-live.
- Full integration contracts are pending (A9); the build uses stubs.
- Customer text can still bias reason classification within allowed outputs; the invariants in §2 bound the damage.
- The classification definitions (§3) are the author's first draft, not the client's grading standard (A17). They have not been tested for agreement between labellers.
- The slice-1 build was verified against v3.2. Rules added since (full JPEG decode, unknown rule ids, the `fallback_rule` input, `R1-EVIDENCE_INCOMPLETE`, R6 to R8 and R14 as pure functions) are not yet rebuilt or retested.
- A long order-system outage sends every timed-out unit to supervisors (`R2-PRICE_UNKNOWN`). That is deliberate fail-closed behaviour; supervisor capacity during outages is unknown.
- The `INSPECTION_FLAG` and `OVERRIDE_REASON` lists are first drafts, to be revised from shadow-mode notes.


## 11. Interface to C1b (Triage Execution)

C1b is specified separately; its draft, carried over from v3.4, is `03b-execution-draft.md`. This section is the contract C1b must honour.

**C1b's responsibilities.** Consume I1 events; hold case state; persist every TriageDecision and RoutingInstruction append-only; create, refresh and cancel tasks; run the evidence timer and SLAs; write lanes to I1; record FeedbackRecords; sample blind audits; account model spend; raise alerts; recover from crashes and outages.

**When C1b calls C1**

| Situation | Call |
|---|---|
| A unit arrives, or its evidence changes while awaiting evidence | `triage` |
| The evidence timer expires | `triage` with `R1-EVIDENCE_TIMEOUT` |
| The spend budget refuses a call | `triage` with `R12-SPEND_CAP` |
| Immediately before every autonomous write attempt, including retries and recovery | `authorise_execution` |
| `authorise_execution` denies for a reason other than `ITEM_CHANGED`, or an autonomous write fails | `escalate_decision` |
| Any `item.updated` while a human task is open, during the edit window, or before a pending human write | `reassess` |
| A person submits a decision or escalation | `check_human_decision` |

**Invariants C1b must keep** (each becomes a C1b acceptance test):
1. A lane is written only when `authorise_execution` returned `ALLOW` immediately before the write (autonomous) or `check_human_decision` returned `ACCEPT` and a fresh `reassess` returned null (human).
2. Every write is conditioned on the `item_version` used for that check; a version conflict means check again, never write.
3. A routing change is persisted before any task is cancelled or created, and recovery replays the persisted intent.
4. A pending human write is persisted with its feedback id and final values, and is reconciled with I1's actual disposition before each attempt.
5. Nothing reaches a human queue except what a RoutingInstruction says, to the roles it allows.
6. Decisions and feedback are append-only; audits are blind and never assigned to the person who resolved the case.

**C1b config** (same versioned document; proposals [A]): `AUDIT_RATE_DEFAULT` / `AUDIT_RATE_RESTOCK` 0.05 / 0.10; `ALL_ITEMS_AUDIT_WEEKLY` 300; `EVIDENCE_TIMEOUT_H` 4; `BENCH_SLA_H` / `SUPERVISOR_SLA_H` 8 / 24; `EDIT_WINDOW_D` 7; `UNAVAILABLE_ALERT_RATE` 0.20; `DAILY_MODEL_SPEND_CAP_USD` / `MODEL_CALL_RESERVE_USD` 100.00 / 0.03; `SWEEPER_INTERVAL_S` / `HUMAN_WRITE_RETRY_MIN` 60 / 15.

**Open C1b design items** (from the v3.4 self-assessment): the evidence timer's start and reset rule; a shadow audit sampling plan that yields 600 audited restock proposals in 4 weeks (G3); failure-injection tests at every commit point (crash after a FeedbackRecord, failed escalation hand-off, rollback while an autonomous write is pending, a committed but unacknowledged write followed by a different human lane).
