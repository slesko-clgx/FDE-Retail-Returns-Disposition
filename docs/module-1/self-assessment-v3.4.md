# Self-assessment: spec v3.4 (Dec 1, afternoon)

The program's standardised self-assessment prompt, run verbatim against `03-agent-specification.md` v3.4. A fresh cold reader ran it, with no access to earlier reviews, using the other four artefacts as context. **Score: 68/100.** The earlier run on v3.3 scored 74 (`self-assessment-v3.3.md`).

## Findings

| # | Criterion | Severity | Finding | Suggested fix |
|---|---|---|---|---|
| 1 | Delegation | Blocking | `human.escalate` (R8) cancels the `CONFIRM` task, creates an `ESCALATION` task, then sets the status, without a new decision. A crash in between leaves only the old `PROCESSOR_CONFIRM` decision, so recovery rebuilds the wrong task | Persist the routing intent before any side effect; recovery replays that intent |
| 2 | Delegation | Non-blocking | D11 says escalated items are routed "immediately", but R1 can hold an escalated unit in `BENCH` evidence collection for 4 hours | Escalate protected units at once, in parallel with evidence collection, or revise D11 |
| 3 | Ambiguity | Blocking | R13: "Rollback means publishing the previous config version." It doesn't say whether a recovered autonomous write checks the current config, so a write can execute after a switch to `SHADOW` | Check the current config before every autonomous write, including recovery |
| 4 | Ambiguity | Blocking | R8.3: "`POST` disposition if none exists". Exists in I1, or recorded in C1? After lost R7 responses they differ, and the `POST` hits endless 409s | Reconcile with I1 (`GET` disposition) before every human write |
| 5 | Ambiguity | Non-blocking | R1: "After `EVIDENCE_TIMEOUT_H`": counted from when? | Name the timer's start and reset rule |
| 6 | Buildability | Blocking | Recovery must retry a pending human write, but TriageCase doesn't store its final values or `feedback_id`, and C1 "never reads FeedbackRecords at runtime" | Add a durable pending-write record, created atomically with feedback and status |
| 7 | Buildability | Blocking | In shadow mode a processor can't see the proposal, yet must give `override_reasons` when the decision counts as `OVERRIDDEN`. A blind user can't satisfy a rule that depends on what they can't see | Separate shadow decisions from overrides: no reasons required in shadow; the comparison is done in code |
| 8 | Buildability | Blocking | Which config authorises a recovered autonomous write? | See 3 |
| 9 | Buildability | Blocking | How are committed but unacknowledged dispositions found before later human writes? | See 4 |
| 10 | Economics | Non-blocking | No gate requires a net-time or payback result before live autonomy; model-call volume ignores re-triage | Add a payback check to G4; count re-triage calls |
| 11 | Validation | Blocking | No tests at the risky commit points: crash after FeedbackRecord, failed escalation hand-off, rollback while an autonomous write is pending, a committed but unacknowledged write followed by a different human lane | Add those tests |
| 12 | Validation | Non-blocking | G2's lane metric measures adherence to policy (R5), but M2 means "the lane a senior would choose" | Report both, and set a threshold for policy disagreement |
| 13 | Validation | Non-blocking | G3 needs 600 audited restock proposals, but R9 selects none in shadow mode | Define a shadow audit sampling plan, including its labour |

**Strengths noted:** human physical inspection; deterministic protection gates; destroy and donate authority; fraud signalling kept separate from fraud judgement; coherent token arithmetic and break-even; honest assumptions; layered tests; pinned autonomous audits; a restock-specific statistical bound.

**Reviewer's verdict:** "The classification and delegation core is strong, and the assumptions are unusually transparent. However, blind feedback requirements conflict, while durable human workflows, uncertain write outcomes, and rollback authorization still require the builder to invent consequential behavior."
