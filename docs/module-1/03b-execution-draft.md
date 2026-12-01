# C1b Triage Execution: working draft (not a buildable spec yet)

Scenario 3: Retail Returns Disposition. **Status:** carried over unchanged from the C1 spec v3.4 when the scope was cut in v3.5. It holds the workflow parts: events, case state, writes to the returns system, tasks, feedback and audit records, spend accounting and recovery. It has not been re-reviewed on its own. Where it says "the orchestrator", read "C1b"; where it refers to R2 to R5, R13 or the policy engine, see the C1 spec (`03-agent-specification.md`). Requirement numbers are those of C1 v3.4.

**Before this becomes a spec**, it must:
1. Call C1 exactly as the C1 spec §11 table says, and keep the six invariants listed there.
2. Resolve the open items from the C1 v3.4 self-assessment: durable routing intent before any task change (`human.escalate`); a persisted pending human write with reconciliation against I1 before each attempt; a fresh `authorise_execution` before every autonomous write, including recovery; the evidence timer's start and reset; a shadow audit sampling plan for G3; failure-injection tests at every commit point.
3. Get its own self-assessment and build loop.

---

## Concurrency

**Concurrency.** Events are processed through a queue partitioned by `return_item_id`, so at most one worker handles a case at a time. Every status change is also a compare-and-set on `(case_id, expected_status)` as a second guard. Every external effect is idempotent (disposition key, task key), so repeating a step after a crash has no extra effect. Order inside R7: persist the decision, then write the disposition, then change the status.

## Case state

**TriageCase** (mutable; one per `return_item_id`)

| Field | Type |
|---|---|
| `case_id` | UUID, primary key |
| `return_item_id` | unique, foreign key; on delete: restrict |
| `status` | `CASE_STATUS` |
| `current_decision_id` | latest TriageDecision, or null |
| `open_task_id` | the task currently open in I1, or null |
| `disposition_id` | from I1 once a lane is written, or null |
| `resolved_by`, `resolver_role`, `resolved_at` | set when a human decision is recorded |
| `created_at`, `updated_at`, `closed_at` | ISO 8601 UTC |

**State machine (TriageCase.status).** No other transitions are allowed.

| From | To | Trigger |
|---|---|---|
| `RECEIVED` | `AWAITING_EVIDENCE` | R1 fails |
| `RECEIVED` or `AWAITING_EVIDENCE` | `EVIDENCE_COMPLETE` | R1 passes |
| `EVIDENCE_COMPLETE` | `AWAITING_EVIDENCE` | processing restarted (R7 version check) and R1 now fails |
| `AWAITING_EVIDENCE` | `AWAITING_PROCESSOR` or `ESCALATED` | `EVIDENCE_TIMEOUT_H` elapsed; target by final mode (R1) |
| `EVIDENCE_COMPLETE` | `AUTO_EXECUTED` | mode `AUTONOMOUS` and lane write confirmed (R7) |
| `EVIDENCE_COMPLETE` | `AWAITING_PROCESSOR` | final mode `PROCESSOR_CONFIRM`; or, under `SHADOW`, no R2 rule requiring `HUMAN_ONLY` fired (R6) |
| `EVIDENCE_COMPLETE` | `ESCALATED` | final mode `HUMAN_ONLY`, except under `SHADOW` where only R2 rules can escalate (R6) |
| `AWAITING_PROCESSOR` | `ESCALATED` | processor escalates; an update raises the mode to `HUMAN_ONLY`; or a resolver chooses `DESTROY` without authority (R8) |
| `AUTO_EXECUTED` | `ESCALATED` or `AWAITING_PROCESSOR` | a protection signal raises the mode (update handling), or an edit chooses a lane outside the editor's authority (R8) |
| `AWAITING_PROCESSOR` or `ESCALATED` | `HUMAN_RESOLVED` | valid human decision recorded (R8) |
| `HUMAN_RESOLVED` | `ESCALATED` | before a non-supervisor's lane write is confirmed, a protection signal makes R6 require the `SUPERVISOR` queue (update handling) |
| `AUTO_EXECUTED` | `HUMAN_RESOLVED` | processor edits within `EDIT_WINDOW_D` (R8) |
| `AUTO_EXECUTED` | `CLOSED` | `EDIT_WINDOW_D` elapsed with no edit or signal |
| `HUMAN_RESOLVED` | `CLOSED` | I1 confirms the human's lane write |

`CLOSED` is terminal. Every transition is logged (§8).

**Update handling.** I1 emits `item.updated` when ReturnItem fields change. A **protection signal** is a change that adds a rule not already in the current decision's `rules_fired`, where the rule can be computed without the model: any R2 rule, or `R4-INSPECTION_ISSUE` (a new inspection flag). On a protection signal, append a TriageDecision with the same proposal and `rules_fired` = the current rules, minus `ALL_CHECKS_PASSED`, plus the new rules; recompute the mode by the normal combination. An update never removes a rule, so the mode can only stay the same or become more restrictive.

| Case status | Change | Action |
|---|---|---|
| `RECEIVED`, `AWAITING_EVIDENCE` | any | Re-run R1; close the open `EVIDENCE_REQUEST` task when R1 passes |
| `EVIDENCE_COMPLETE` | any | No action now; R7's version check catches it before any write |
| `AWAITING_PROCESSOR`, `ESCALATED` | protection signal | Append the decision (above). Under `SHADOW`, choose the task and status by R6's R2-only shadow rule. Otherwise: if the mode is now `HUMAN_ONLY` and the open task is not `ESCALATION`, cancel it, create an `ESCALATION` task and set `ESCALATED`. In every other case keep the task and refresh its payload |
| `AUTO_EXECUTED` (exists only within `EDIT_WINDOW_D`) | protection signal | Append the decision. If the mode is no longer `AUTONOMOUS`: create the R6 task, set `ESCALATED` or `AWAITING_PROCESSOR`, raise an alert; the written lane stays until a human decides |
| `AWAITING_PROCESSOR`, `ESCALATED` | other change | Refresh the open task's evidence; no re-triage |
| `AUTO_EXECUTED` | other change | Log only |
| `HUMAN_RESOLVED` (a human lane write is still pending, R8) | protection signal | Stop the pending write; append the decision. Work out which queue R6 would now require (under `SHADOW`, by R6's R2-only rule). If that is `SUPERVISOR` and `resolver_role` is not `SUPERVISOR`: discard the pending write (the FeedbackRecord stays as a record), create an `ESCALATION` task and set `ESCALATED`. Otherwise resume the write |
| `HUMAN_RESOLVED` | other change | Log only |
| `CLOSED` | any | Log only |

## Records

**FeedbackRecord** (immutable; written by R8)

| Field | Type |
|---|---|
| `feedback_id` | UUID |
| `case_id`, `decision_id` | foreign keys; the decision being judged |
| `resolved_by`, `resolver_role`, `resolved_at` | required |
| `outcome` | `FEEDBACK_OUTCOME` (C1 spec §3), as returned by C1's R8 |
| `final_reason_code` | `REASON_CODE` (`SUSPECTED_FRAUD` allowed, humans only) |
| `final_condition_grade`, `final_lane` | required |
| `override_reasons` | list of `OVERRIDE_REASON`; at least one when `OVERRIDDEN`, empty in shadow mode (C1 R8) |
| `note` | string, max 500; required when `POLICY_EXCEPTION` is listed |

**AuditRecord** (immutable; written by a human; never read by C1): `audit_id`, `case_id`, `audited_decision_id`, `sample_type` (`AUTONOMOUS_SAMPLE` or `ALL_ITEMS_SAMPLE`), `selected_at`, `auditor_id`, `audited_at`, `audit_reason_code`, `audit_condition_grade`, `audit_lane`, and `reason_correct`, `grade_correct`, `lane_correct` (computed by code). **What is judged:** for `AUTONOMOUS_SAMPLE`, the executed `AUTONOMOUS` decision, even if a human edited it later, so that edits cannot hide autonomous errors; for `ALL_ITEMS_SAMPLE`, the final outcome (the FeedbackRecord's final values if one exists, otherwise the executed decision).

## Requirement text carried from C1 v3.4

**R1 Evidence check (orchestrator).** Required: `tag_status`, `inspection_result` and `unit_price_paid` not null; at least one usable photo of each of `FRONT`, `BACK`, `LABEL`. If any is missing or unusable: status `AWAITING_EVIDENCE`; create an `EVIDENCE_REQUEST` task in `BENCH` listing each gap with its reason (`LABEL: missing`, `FRONT: 800 px`, `FRONT: not a JPEG`, and `tag_status: missing` for a null field; a photo with no bytes counts as `not a JPEG`); no model call; no TriageDecision. Re-run on `item.updated` per the update table. After `EVIDENCE_TIMEOUT_H` with gaps remaining, write a TriageDecision with no proposal and rules `[R1-EVIDENCE_TIMEOUT]` plus any R2 rules. Route it by final mode (R6).
*Acceptance:* no `LABEL` photo gives `AWAITING_EVIDENCE`, a task listing `LABEL: missing`, zero model calls and zero decisions. A unit with no inspection result after 4 hours and price $40 goes to `AWAITING_PROCESSOR`; with price null it goes to `ESCALATED` with `[R1-EVIDENCE_TIMEOUT, R2-PRICE_UNKNOWN]`.

**R6 Tasks, routing and roles (orchestrator).**

| Final mode and lane | Task type and queue | Who may resolve |
|---|---|---|
| `HUMAN_ONLY`, any lane | `ESCALATION` in `SUPERVISOR` | `SUPERVISOR` |
| `PROCESSOR_CONFIRM`, lane `DONATE` | `DONATE_BATCH_LINE` in `BENCH` (grouped into one daily batch) | `DONATION_APPROVER` |
| `PROCESSOR_CONFIRM`, other lanes or no proposal | `CONFIRM` in `BENCH` | `PROCESSOR` or `SUPERVISOR` |

Payload: `return_item_id`, `sku`, `unit_price_paid`, `inspection_flags`, the proposed reason, grade and lane with confidences, `rules_fired`, `evidence_photo_ids` (with no proposal: the first usable `FRONT`, `BACK` and `LABEL`), `customer_stated_reason`, `customer_reason_text`, and `rationale` (with no proposal: "No agent proposal: " plus the rule id). **When `rules_fired` contains `R13-SHADOW_MODE`, the task and status are chosen from R2 rules only:** an `ESCALATION` task in `SUPERVISOR` and status `ESCALATED` if an R2 rule requiring `HUMAN_ONLY` fired; otherwise a `CONFIRM` task in `BENCH` and status `AWAITING_PROCESSOR`. Final-lane authority (R8) still sends any human choice of `DESTROY` or `DONATE` to the right role. In shadow mode, the payload also omits the proposed reason, grade, lane, confidences, rationale and every non-R2 rule id, and `evidence_photo_ids` is always the first usable `FRONT`, `BACK` and `LABEL`, so the task reveals nothing the model decided. `POST /tasks` carries an idempotency key: `{decision_id}:{type}` for `CONFIRM`, `ESCALATION` and `DONATE_BATCH_LINE`; `{case_id}:EVIDENCE_REQUEST:{item_version}` for evidence requests; `{case_id}:AUDIT:{sample_type}` for audits. An open `EVIDENCE_REQUEST` task is set to `DONE` when R1 passes or the evidence timeout fires. No lane is written until a human acts. A task must be visible within 60 seconds of the status change. If task creation fails, the sweeper (R10) re-creates it. If a `CONFIRM` or `DONATE_BATCH_LINE` task is older than `BENCH_SLA_H`, set its priority to `HIGH` and alert the shift lead. If an `ESCALATION` task is older than `SUPERVISOR_SLA_H`, alert the operations manager. SLA breaches trigger no automatic decision.
*Acceptance:* a `HUMAN_ONLY` unit whose proposed lane is `DONATE` gets an `ESCALATION` task, not a batch line. A `CONFIRM` task aged 8 hours and 1 minute is `HIGH` with one alert.

**R7 Autonomous execution (orchestrator).** Steps, in order:
1. Persist the TriageDecision (with its `item_version`).
2. Re-read the ReturnItem. If `item_version` differs from the decision's, restart the case from R1 (new evidence check, model call and policy). This happens at most twice per case; the third time, treat it as a write failure (step 5).
3. Write the lane with `POST` disposition, headers `Idempotency-Key: {return_item_id}` and `If-Match: {item_version}`. On 412 (item changed after the re-read), restart as in step 2.
4. On 201, store `disposition_id` and compare-and-set to `AUTO_EXECUTED`. A 409 with the same lane counts as success.
5. On timeout or 5xx, retry once after 5 seconds. On any other 4xx, a 409 with a different lane, or a second failure: append a decision with the same proposal, `R7-WRITE_FAILED` added and the mode recomputed; route it by R6; raise an operations alert.

A second `item.received` for a case past `RECEIVED` is ignored.
*Acceptance:* two identical events produce one model call and one disposition. Two forced 5xx responses produce a `CONFIRM` task, a decision with `R7-WRITE_FAILED`, and no disposition. A fraud score changing to 0.70 at any point before the disposition write results in no disposition and status `ESCALATED`.

**R8 Human decisions and feedback (orchestrator).** I1 sends `human.decision` and `human.escalate` events. Who may act: the R6 table for an open task. For an `AUTO_EXECUTED` case with no open task, `PROCESSOR` or `SUPERVISOR` may edit within `EDIT_WINDOW_D`. Any `PROCESSOR` holding a `CONFIRM` task may send `human.escalate`; C1 then cancels the task, creates an `ESCALATION` task and sets `ESCALATED` (no new decision; the escalation is logged). C1 rejects and logs any event that breaks these rules.

**Final-lane authority.** A final lane of `DESTROY` requires `SUPERVISOR`. A final lane of `DONATE` requires `DONATION_APPROVER` or `SUPERVISOR`. If an otherwise valid resolver chooses a lane outside their authority, C1 writes nothing and records no FeedbackRecord. It cancels the task, logs the hand-off, and creates the required task (`ESCALATION` for `DESTROY`, `DONATE_BATCH_LINE` for `DONATE`) with the resolver's choice shown as the proposal. For `DESTROY` the status becomes `ESCALATED`.

For a valid `human.decision` within authority:
1. Write a FeedbackRecord. `outcome` is `NO_PROPOSAL` if the current decision has no proposal, `ACCEPTED` if the final reason, grade and lane equal the proposal, otherwise `OVERRIDDEN`. In shadow mode the comparison uses the hidden proposal.
2. Set status `HUMAN_RESOLVED` with `resolved_by`, `resolver_role` and `resolved_at`.
3. Write the lane: `POST` disposition if none exists, otherwise `PUT` replace with `supersedes_disposition_id`. Both carry `Idempotency-Key: {feedback_id}`, so a retry after a lost response returns the original result instead of a 409. **Before every attempt**, including the first, re-read the ReturnItem. If it now produces a protection signal, handle it by the `HUMAN_RESOLVED` row of the update table, which may stop the write. Otherwise send `If-Match: {item_version}` with the version just read; on 412, repeat the re-read.
4. On a confirmed write, set `CLOSED`. On failure, retry once after 5 seconds; then keep `HUMAN_RESOLVED`, alert, and retry every `HUMAN_WRITE_RETRY_MIN` until confirmed. Each retry first checks that the case is still `HUMAN_RESOLVED`; if not, it stops (update handling may have escalated it).

A rejected donate batch line is an `OVERRIDDEN` decision: the approver must supply a final lane. C1 never reads FeedbackRecords at runtime; C3 consumes them.
*Acceptance:* a processor resolving an `ESCALATION` task is rejected. A processor choosing `DESTROY` on a `CONFIRM` task gets no lane written, and an `ESCALATION` task appears. A day-6 lane edit on an `AUTO_EXECUTED` case produces `OVERRIDDEN`, a `PUT` replace, and final status `CLOSED`. A failed human lane write leaves the case `HUMAN_RESOLVED` with an alert, and it closes after a later successful retry. A `PUT` whose response is lost is retried with the same key and returns the same `disposition_id`.

**R9 Audit sampling (orchestrator; random selection in code).** (a) Each `AUTO_EXECUTED` case is selected with probability `AUDIT_RATE_DEFAULT`, or `AUDIT_RATE_RESTOCK` for `RESTOCK_AS_NEW`, using a seeded generator whose seed is logged. (b) Each ISO week, draw `ALL_ITEMS_AUDIT_WEEKLY` cases uniformly from all cases closed that week (measures M1). Selected cases become `AUDIT` tasks within 24 hours. The audit payload shows the evidence but **not** any agent or human decision. The auditor must hold `SENIOR_AUDITOR` and must not be the case's `resolved_by`.
*Acceptance:* over 1,000 simulated autonomous cases, the selected share is within 1.5 points of the rate. A week with 4,000 closed cases yields exactly 300 all-items tasks. No audit payload contains `proposed_lane`, `final_lane` or `decision_mode`.

**R10 Fail-closed degradation and recovery (orchestrator).**
- **Model (I5):** if the call exceeds `MODEL_TIMEOUT_S`, errors, or fails the ModelOutput schema, write a decision with no proposal, `R10-AGENT_UNAVAILABLE` plus any R2 rules, and route it by R6. No retry. Alert if more than `UNAVAILABLE_ALERT_RATE` of units in any 15-minute window take this path.
- **Policy engine error:** if the engine raises (a contract violation or an unknown rule id), call it again with ModelOutput null and fallback `R10-AGENT_UNAVAILABLE`, route the result by R6, and raise an operations alert. An engine error is a defect, not an outage, so every occurrence alerts.
- **Returns system (I1):** if unavailable, stop consuming events, raise an operations alert, and the bench works today's manual process. On recovery, process queued events in order. Skip only an `item.received` whose unit already has a lane (`GET` disposition returns one): it was handled manually during the outage, so log it and make no decision. Always process `item.updated`, `human.decision` and `human.escalate`; the sweeper resumes incomplete writes.
- **Order system (I2, upstream of I1):** price null; R1 holds the unit, then R2 adds `R2-PRICE_UNKNOWN` on timeout.
- **Fraud service (I4):** score null; R2 adds `R2-FRAUD_UNKNOWN`.
- **Sweeper (every `SWEEPER_INTERVAL_S`), staged recovery.** Every action it takes is idempotent:
  - `EVIDENCE_COMPLETE`, no decision, older than `MODEL_TIMEOUT_S` plus 30 s: restart from R1.
  - `EVIDENCE_COMPLETE` with an `AUTONOMOUS` decision but no stored disposition: resume R7 at step 2.
  - `EVIDENCE_COMPLETE` with an `AUTONOMOUS` decision and a stored disposition: compare-and-set to `AUTO_EXECUTED`.
  - `EVIDENCE_COMPLETE` with a non-autonomous decision: create the R6 task and set the status.
  - `AWAITING_EVIDENCE` without an open `EVIDENCE_REQUEST` task: re-create it (same idempotency key, R6).
  - `AWAITING_PROCESSOR` or `ESCALATED` without an open task: re-create the task.
  - `HUMAN_RESOLVED` without a confirmed write: retry the write (R8).

*Acceptance:* with the model disabled, 100% of non-protected units reach `BENCH` and 100% of protected units reach `SUPERVISOR`; none is `AUTONOMOUS`. A worker killed after the model call but before writing a decision, or after writing an `AUTONOMOUS` decision but before the disposition, leads within 2 minutes to exactly one decision and at most one disposition for the case.

**R12 Spend cap (orchestrator).** Every model call is bounded: at most 4 images, chosen in this order: the first usable `FRONT`, `BACK` and `LABEL`, then the first usable `DETAIL` if any; each resized to a long edge of 1024 px before sending, and `max_output_tokens = 400`. `MODEL_CALL_RESERVE_USD` is set to the maximum billable cost of a bounded call at the contracted price [A], so reservations can never be overspent. Before each call, atomically reserve `MODEL_CALL_RESERVE_USD`. If today's spent plus reserved amount would exceed `DAILY_MODEL_SPEND_CAP_USD`, make no call: write a decision with no proposal, `R12-SPEND_CAP` plus any R2 rules, route it by R6, and alert once per day. After the call, replace the reservation with the actual cost; a call that returns no usage keeps its reservation as spent. An actual cost above the reserve raises an alert (the bound is wrong).
*Acceptance:* with a $1.00 cap, a $0.03 reserve and a stub cost of $0.02, 40 concurrent calls followed by 20 more produce no more than $1.00 of spend, and the first refused unit has `R12-SPEND_CAP`. A stub cost of $0.04 raises the bound alert.

## Returns-system contract (I1)

**I1 events:** `item.received {return_item_id}`; `item.updated {return_item_id, changed_fields: [..]}`; `human.decision {task_id or null, return_item_id, resolved_by, resolver_role, final_reason_code, final_condition_grade, final_lane, override_reasons, note}`; `human.escalate {task_id, return_item_id, by, role}`.

**I1 operations**

| Operation | Request | Responses |
|---|---|---|
| `GET /return-items/{id}` | none | 200 ReturnItem JSON; 404 |
| `GET /photos/{photo_id}` | none | 200 `image/jpeg` bytes; 404 |
| `GET /return-items/{id}/disposition` | none | 200 `{disposition_id, lane}`; 404 |
| `POST /return-items/{id}/disposition` | headers `Idempotency-Key: {id}` (agent) or `{feedback_id}` (human), `If-Match: {item_version}`; `{lane, decision_id}` | 201 `{disposition_id}`; 409 `{disposition_id, lane}`; 412 if `item_version` is not current; 5xx |
| `PUT /return-items/{id}/disposition` (human decisions only) | headers `Idempotency-Key: {feedback_id}`, `If-Match: {item_version}`; `{lane, feedback_id, supersedes_disposition_id}` | 200 `{disposition_id}` (also on a repeated key); 409 if the superseded id is not current and the key is new; 412 if `item_version` is not current; 5xx |
| `POST /tasks` | header `Idempotency-Key` (keys in R6); `{queue, type, return_item_id, priority, payload}` | 201 `{task_id}`; 200 with the existing `task_id` on a repeated key; 5xx |
| `PATCH /tasks/{task_id}` | `{status: "CANCELLED"}`, `{status: "DONE"}`, `{priority}` or `{payload}` | 200; 404 |

## Config used by C1b

| Name | Value |
|---|---|
| `AUDIT_RATE_DEFAULT` / `AUDIT_RATE_RESTOCK` | 0.05 / 0.10 of `AUTO_EXECUTED` cases |
| `ALL_ITEMS_AUDIT_WEEKLY` | 300 cases per ISO week |
| `EVIDENCE_TIMEOUT_H` | 4 |
| `BENCH_SLA_H` / `SUPERVISOR_SLA_H` | 8 / 24 |
| `EDIT_WINDOW_D` | 7 |
| `UNAVAILABLE_ALERT_RATE` | 0.20 of units in any 15-minute window |
| `DAILY_MODEL_SPEND_CAP_USD` / `MODEL_CALL_RESERVE_USD` | 100.00 per UTC day / 0.03 per call |
| `SWEEPER_INTERVAL_S` / `HUMAN_WRITE_RETRY_MIN` | 60 / 15 |

## Governance carried from C1 v3.4

- Every TriageCase transition is logged with `case_id`, from-status, to-status, timestamp, actor (`C1` or a user id with role) and `rules_fired`. TriageDecision, FeedbackRecord and AuditRecord are append-only.
- Physical access to restocked units for audit within 24 hours is assumed [A].
