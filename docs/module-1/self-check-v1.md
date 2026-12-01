# Self-check v1: Module 1 artefacts (Scenario 3)

Checked against: buildable-spec-anatomy (5-point check), production-spec-checklist (8 sections plus final pass/fail), the self-assessment prompt criteria, and consistency across Artefacts 1 to 5. The reviewer is the author, so treat this as a floor; the real test is a cold run of the self-assessment prompt and the Claude Code build.

## Verdict

**Not yet buildable.** The delegation logic is strong and well defended. But the spec has four internal contradictions and two missing definitions where Claude Code would have to guess, plus no economics and thin integration contracts. Author's estimate on the self-assessment scale: **about 60/100 as drafted**, about 80 after the fixes below.

## Checklist scorecard

| Section | Result | Main reason |
|---|---|---|
| Buildability | Partial | Most rules have thresholds and acceptance tests; S1, S2, S5 and S6 leave guesses |
| Entity precision | **Fail** | Status on an immutable record (S3); FeedbackRecord, AuditRecord and the flags field are undefined; `OTHER` enum value |
| Delegation boundaries | Pass, with gaps | Every decision levelled; escalations lack a timeout and an alert channel |
| Integration contracts | **Fail** | No request/response shapes, rate limits, auth source or error codes; model provider not listed |
| Validation design | Pass | 3 happy, 8 edge, 5 failure, 5 boundary; one conflict with the spec (S8) |
| Assumptions register | Pass, with gaps | 13 assumptions; no owner per question; 3 missing (A14 to A16 below) |
| Economics alignment | **Fail** | No model-cost estimate and no time-cost model; the payback story rests on M3, which contradicts D1 (S4) |
| Governance | **Fail** | No retention, PII handling, `resolved_by` (non-repudiation) or applicable regulations |

## Critical findings (a builder would guess, or the artefacts contradict each other)

| Id | Where | Problem | Proposed fix |
|---|---|---|---|
| S1 | Spec R2 to R5 | It never says **which parts the model decides and which are deterministic code**. "The agent sets mode" lets a builder put the gate inside the LLM prompt, which also makes R3 (untrusted text) and R11 hard to guarantee. | State that the model returns only reason, grade, confidences and rationale. A deterministic policy step applies R1, R2, R3 conflict, R4, R5 and the mode combination. Thresholds never enter the prompt. |
| S2 | Spec R3 | The conflict rule says "customer **states** `DID_NOT_FIT`", but there is no field holding the customer's stated reason as a code, only free text. Example 3 relies on it. | Add `customer_stated_reason` (enum, nullable, from the intake form) and define the conflict on it. **Decision needed.** |
| S3 | Spec §2 | TriageDecision is "immutable once written" but carries a `status` that transitions, and R7 "sets mode `PROCESSOR_CONFIRM`" after a write failure. That is a direct contradiction. | Split it into a mutable `TriageCase` (one per return item, owns the status) and immutable `TriageDecision` records (a new record per decision). |
| S4 | Artefact 1 M3 versus Artefact 2 D1 | M3 counts items "finished with **no human touch**", but D1 makes a human inspect and photograph **every** item. So M3 can never exceed 0% as defined, and the time saving is only the decision step, not the handling. | Redefine M3 as "items with **no human decision**". Model the saving as decision time only, and add photo-capture time as a cost (A15). |
| S5 | Spec R5 and §3 | The lane is a deterministic table lookup, yet there is a `lane_confidence` and a `LANE_CONF_MIN`. Nothing says where lane confidence comes from. | Either remove both, or define lane confidence as min(reason confidence, grade confidence). **Decision needed.** |
| S6 | Spec §2 | `rule_fired` is a single string "e.g." with no list of values, but several rules can fire on one item. | Make it a list and enumerate every id (R1-MISSING_EVIDENCE, R2-PROTECTED-HIGH_VALUE, ..., R10-AGENT_UNAVAILABLE). |
| S7 | Spec R10 versus I1 | When the returns system (I1) is down, R10 says "create a bench task", but bench tasks live in I1. The fallback is circular. | When I1 is down, stop intake to the agent, raise an operations alert, and the bench runs the current manual process. |
| S8 | Artefact 4 F4 versus spec R10 | Corrupted photos give `AWAITING_EVIDENCE` in F4, but R10 says "unreadable evidence" gives `PROCESSOR_CONFIRM` and `AGENT_UNAVAILABLE`. | Define "unreadable" as an image decode failure or below 1024 px, mapped to R1 (`AWAITING_EVIDENCE`). R10 covers model failure only. |

## Major findings (checklist gaps)

| Id | Gap | Proposed fix |
|---|---|---|
| G1 | No economics: no tokens or cost per item, no circuit breaker, no HITL cost | Add an economics section. One vision call per item with 3 to 4 photos is roughly $0.01 to $0.03 [A], about $3k to $7k a year at 4,500 a week, so model cost is negligible. Integration and processor time dominate. Add a daily spend cap that turns autonomy off when exceeded. |
| G2 | Integration contracts are a one-line summary each; the model provider and image store are missing | For the build loop, define JSON shapes for model input and output and for I1 read/write, and run against stubs. Keep the other fields as [A] with A9 owning them. **Decision needed on depth.** |
| G3 | Undefined entities: FeedbackRecord (R8), AuditRecord (R9), `inputs_hash`, flags | Add them to §2 with types. |
| G4 | No escalation timeouts: `ESCALATED`, `AWAITING_PROCESSOR` and `AWAITING_EVIDENCE` wait forever; "operations alert" has no channel | Add SLAs [A] (evidence 4 hours, bench 1 business day, supervisor 1 business day), what happens on breach, and an alert channel. |
| G5 | Status machine has no rule for when `AUTO_EXECUTED` becomes `CLOSED`, so R8's "edit within 7 days" has nowhere to land | Close 7 days after execution; allow `AUTO_EXECUTED` to `HUMAN_RESOLVED` on an edit. |
| G6 | One `return_id` may hold several units; the spec assumes one item | Key on `return_item_id` (one physical unit). |
| G7 | Governance: retention, PII (reason text and labels), who resolved, regulations | Add `resolved_by` and `resolved_at`, retention [A] (7 years for decisions, photos 90 days), PII handling of the reason text, and a regulation list for client discovery (destroy and donate rules, consumer law). |
| G8 | M1 is "accuracy on all items", but R9 samples only autonomous decisions, so nothing measures M1 | Add a second weekly sample of 300 across all items, split by mode. |
| G9 | `override_reason` includes `OTHER`, which the checklist forbids | Replace with `NOT_LISTED` plus a required free-text note, or enumerate further. |

## Minor findings

- "Most restrictive" needs an explicit order: `HUMAN_ONLY` > `PROCESSOR_CONFIRM` > `AUTONOMOUS`.
- "Batch approval" for donate (D7, R5) is undefined: who approves, how often, and what the batch shows.
- R6 "up to three evidence photo ids" does not say which three.
- Artefact 4 monitor ids `M-1`… collide with metric ids `M1`…; rename them to `MON-1`….
- Artefact 1 §5 does not say why this is not a **trained classifier** (computer vision plus rules). The answer is strong: there are no labelled data (decisions are made from memory, A3), so a supervised model cannot be trained on day one. Add it.
- Artefact 5 has no owner per client question (the checklist wants a stakeholder assigned).
- M5 (fraud catch) is a headline metric, but the first slice does not deliver it (C2 is interface-only). Say so.

## New assumptions for Artefact 5

| Id | Assumption | Test |
|---|---|---|
| A14 | Model-reported confidence is calibrated enough to gate on | Reliability curve on the golden set: at 0.90 stated, at least 0.88 observed |
| A15 | Standard photo capture adds at most 30 s per item | Time study of 50 items at the bench |
| A16 | The intake form records a customer-selected reason code | Check online and store return forms |

## Questions Claude Code would ask today (criterion 3 of the self-assessment)

1. Does the LLM decide `decision_mode`, or does code? (S1)
2. Where does "customer states" come from? (S2)
3. How do I update `status` on an immutable record? (S3)
4. How is `lane_confidence` computed? (S5)
5. Which value goes in `rule_fired` when two rules fire? (S6)
6. What are the request and response shapes for the returns system and the model? (G2)
7. When does a case close, and what happens when nobody acts on a task? (G4, G5)
8. Is `return_id` one unit or one parcel? (G6)

## Fix plan

- **Mechanical (author applies):** S3, S4, S6, S7, S8, G3 to G9, all minor findings, and A14 to A16.
- **Decisions needed:** S1 (model versus code split), S2 (source of the customer's stated reason), S5 (lane confidence), G2 (integration depth for the build loop).

---

# Round 2: cold read of spec v2 (independent reviewer, self-assessment prompt run verbatim)

**Score: 58/100, fail.** The author estimated about 80. The roughly 22-point gap is the calibration finding: v2 fixed the guesses I could see, but a cold reader found failure-path and update-path holes the author did not look for.

## Blocking findings

| Id | Finding | Planned fix |
|---|---|---|
| K1 | Fallback paths (R1 timeout, R10, R12) route a known $220 or escalated unit to the bench, not the supervisor. Protection is lost exactly when things fail. | Evaluate R2 on every decision, including no-proposal ones; unknown price is treated as protected. |
| K2 | Physical inspection is human (D1), but nothing carries its findings (odour, broken zip). Photos can authorise a restock that the processor knows is wrong. | Required `inspection_result` and `inspection_flags` at capture; any flag blocks autonomy. |
| K3 | "Re-run R1 whenever the ReturnItem is updated" is undefined outside the first two states, including late evidence and newly arriving protection signals. | An update-handling table by state; protection signals can only escalate. |
| K4 | Donate batch versus R6 routing for protected units, and what a rejected line does. | The batch applies only when the final mode is `PROCESSOR_CONFIRM`; a rejection is an override with a final lane. |
| K5 | R8 closes the case without a confirmed write; I1 has no way to replace a disposition (returns 409). | Close only after confirmed write; add a replace-disposition operation for human edits. |
| K6 | Shadow mode and outlet-only rollout (validation G3, G4) have no configuration controls. | `EXECUTION_MODE` (`SHADOW`, `LIVE`) and `AUTONOMOUS_LANES` in versioned config. |
| K7 | The stubbed build is underdetermined: photo bytes, `order_line_description`, human-decision events, locking and crash recovery, roles. | Add the I1 photo and event shapes, a field on ReturnItem, compare-and-set transitions, a sweeper job, and roles per queue. |

## Other findings

- R3 does not say whether the conflict check uses the raw or the corrected grade. Fix: a fixed evaluation order.
- R12 is ambiguous under concurrent calls. Fix: reserve cost before each call, then reconcile.
- "Customer text cannot move the delegation boundary" overclaims: text can change the reason code. Fix: claim only the invariants, and make test B2 assert invariants.
- Test errors: E9 misses `R4-GRADE_REQUIRES_CONFIRM`; E10 asserts an intermediate state; F8's fixture does not cross a monitor threshold.
- 300 mixed golden-set cases cannot prove a 1% restock error ceiling. Fix: a restock-specific sample with an upper confidence bound.
- Economics omits the human audit load: about 410 to 530 audit tasks a week at 50% autonomy.

---

# Rounds 3 and 4: cold read of v3, then a verification pass on v3.1

| Round | Version reviewed | Score | What the reviewer found |
|---|---|---|---|
| 1 | v1 (author's own check) | about 60 (author's estimate) | 8 places a builder would guess; economics, governance and integration failing |
| 2 | v2 (cold read) | 58 | Protection lost on failure paths; no physical-inspection input; update and write paths undefined |
| 3 | v3 (cold read) | 62 | Final-lane authority bypass; ordering of side effects; staged recovery; spend reservation not a hard cap; shadow mode not blind; incomplete test fixtures |
| 4 | v3.1 (verification pass) | 82 | 4 remaining blockers (shadow routing on updates, E14 fixture, audit task keys, recovery after disposition), all fixed in v3.1 |
| 5 | v3.3 (full self-assessment, Dec 1) | 74 | 7 blockers: model never received the ordered SKU (introduced by v3.3); late inspection flags and pending human writes could get around the boundary; outage-recovery scope; lost-response human writes; evidence-request recovery; golden-set lane oracle. All fixed in v3.4. Full output: `self-assessment-v3.3.md` |
| 6 | v3.4 (full self-assessment, Dec 1 pm) | 68 | 7 blockers, all in crash recovery, uncertain writes, rollback and shadow-mode feedback. The classification and delegation core is rated strong. Full output: `self-assessment-v3.4.md` | Response: v3.5 cut scope (execution moved to C1b) instead of adding more text; fixed D11 early escalation and blind shadow feedback in C1.

**Calibration lesson.** The author estimated about 80 for v2; a cold reader gave it 58. Each round fixed what was visible and exposed the next layer: first the logic, then the failure paths, then concurrency and recovery. The jump to 82 came only after the spec defined behaviour **between** states (updates, crashes, partial writes), not just within them.

**Stopping rule.** Review loops now have diminishing returns. A "near-pass is a fail" reviewer will always find something more. The next real test is the closed build loop: every question Claude Code asks, and every test that fails, is evidence a reviewer cannot give.
