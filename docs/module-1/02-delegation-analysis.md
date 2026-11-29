# Artefact 2: Delegation Analysis (DRAFT v1.1)

Scenario 3: Retail Returns Disposition. Levels: **A** = fully agentic, **L** = agent-led with human oversight, **H** = human-led (agent may assist, never decides). Thresholds are placeholders to agree with the client **[A]**.

## 1. Boundary tests (applied to every decision)

| Test | Question | Pushes toward |
|---|---|---|
| T1 Reversibility | Can a wrong call be undone cheaply and quickly? | Irreversible leans H |
| T2 Consequence | What is the worst realistic cost: money, customer harm, brand, legal? | High leans H |
| T3 Evidence | Is everything needed observable in structured data or photos the agent receives? | Missing evidence leans H or L |
| T4 Accountability | Who is answerable if this is wrong, and can a machine be? | A person-accountable call leans H |
| T5 Tacit knowledge | Does the call rely on context not written anywhere (customer history, local practice)? | Leans L or H |
| T6 Volume | Is the call frequent enough that human attention is the bottleneck? | High volume allows A |

**Standing rule:** the agent may only move an item *toward* more human involvement, never away. Escalation up is always allowed; the agent cannot clear a protected item.

## 2. Decision-by-decision boundary

| # | Decision | Level | Why (tests) |
|---|---|---|---|
| D1 | **Physical inspection and photo capture** (touching, smelling, checking tags, trying zips) | **H** | T3: the agent cannot touch the item. Its grade is only as good as the evidence. The processor still inspects and captures a fixed set of photos and tag scans; the agent never pretends to inspect. Because this step stays human for every item, autonomy (M3) counts decisions removed, not items untouched. |
| D2 | **Reason code**, non-fraud values (defective, didn't fit, changed mind, wrong item shipped) | **A** when confidence is at least the threshold and the item is outside protected classes; otherwise **L** | T1: reversible, recode is cheap. T3: customer reason text, order data and photos are available. T6: high volume. A 5% audit sample guards drift. "Wrong item shipped" is **L**, not A, because it triggers upstream claims against fulfilment. |
| D3 | **Condition grade** (new with tags, like new, minor defect, damaged, unsellable) | **L** | T3: depends on photo quality. T2: grade drives the lane, and over-grading creates restock errors. Grades that lead only to the autonomous lanes (new with tags, like new, minor defect) are A at high confidence; damaged and unsellable grades lead to refurbish, donate or destroy, so they need a processor's one-click confirmation. |
| D4 | **Lane: restock as new** | **A** only if grade = new with tags intact, item value is below the high-value threshold, and no fraud or escalation signal exists; otherwise **L** | T2: a damaged item restocked as new causes a re-return and customer harm. The strict conjunction of conditions is the guard. |
| D5 | **Lane: discount to outlet** | **A** under the same preconditions (grade is like new or minor defect) | T1: reversible (can re-grade and re-route later). T6: volume. |
| D6 | **Lane: refurbish** | **L** | T2: it commits cost. T5: whether repair is worth it depends on local repair capacity and cost [A]. |
| D7 | **Lane: donate** | **L**, with batch approval: proposals join a daily batch that a named donation approver signs off line by line (spec R5) | T1: irreversible once shipped, plus tax and brand considerations [A]. |
| D8 | **Lane: destroy** | **H** | T1: irreversible. T2: brand and legal exposure (destroying sellable goods, regulation varies by region [A]). The agent may recommend; a person decides. |
| D9 | **Fraud flag** | Agent **detects and flags** (A for surfacing signals); the **decision is H** | T2: false accusation harms a customer and exposes the retailer legally. T4: a person must own the accusation. T5: customer history context. The agent can never clear an item and can never block a refund. |
| D10 | **High-value items** (above threshold [A]) | **H** | T2: single-item loss is large. The agent pre-fills reason, grade and a recommendation to cut handling time. |
| D11 | **Customer-escalated items** | **H** | T4 and T5: a promise has been made to a person. The agent routes immediately, summarises the case and never overrides. |
| D12 | **Escalation routing** (queue choice, priority, payload assembly) | **A** | T6: pure workflow. Every escalation carries the evidence, recommendation, confidence and the rule that triggered it. |
| D13 | **Audit sampling** | Agent selects the sample (**A**); humans score it (**H**) | Independent scoring is the only protection against rubber-stamping. |
| D14 | **Raising or lowering autonomy thresholds** (the learning loop) | **H** | T4: someone must own the risk. The agent proposes changes with evidence; an approver signs off in a monthly review. |

Out of scope: refund and chargeback processing, customer communication, inventory valuation and carrier claims. The agent hands off to those systems and people.

## 3. The delegation boundary, in one picture

Item arrives, a processor inspects and captures photos (**H**). The agent proposes reason, grade and lane. If any protected signal exists (fraud, high-value, escalated), the item goes to a human with a prepared case. Otherwise, if confidence is at or above the threshold and the lane is restock-as-new or outlet, the agent acts. In all other cases the processor confirms with one click. Destroy always needs a human.

## 4. Contestable judgments (where a coach will push)

1. **Why inspection stays human.** The agent has no access to the physical item. A photo-only grade can miss odours, stains and construction faults.
2. **Why restock-as-new is allowed to be autonomous.** It is the riskiest autonomous lane. The defence is the strict conjunction of conditions and a tight audit error budget (at most 1%, metric M4). If the client rejects that, it becomes L and autonomy drops.
3. **Why destroy is human even for unsellable items.** The item cannot be recovered, and the agent's cost of waiting is low (a human decision in a batch).
4. **Why fraud detection is split.** Surfacing signals scales and has low cost, while the decision carries human consequences. Two defensible alternatives exist: agent-only flagging with no blocking power (chosen here), or agent-assisted human triage queue only.
5. **Autonomy-rate consequence.** Autonomy only applies to D2, D4 and D5 on clean items. The 50% target (M3) depends on how many returns are clean, changed-mind and didn't-fit items. That share is an unknown and may reduce the target.

## 5. Open questions for the client (feed Artefact 5)

- Dollar threshold for "high value" and who defines it.
- Whether customer-escalated items are flagged in a system the agent can read.
- Whether donation and destruction have regulatory or tax requirements.
- Whether the facility can capture standard photos at the bench without slowing throughput.
