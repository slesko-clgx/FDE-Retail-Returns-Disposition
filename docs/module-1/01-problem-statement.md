# Artefact 1: Problem Statement & Success Metrics (DRAFT v1.1)

Scenario 3: Retail Returns Disposition. Status: first draft. Every figure marked **[G]** is given in the scenario, **[D]** is derived from given figures, **[A]** is an assumption to validate.

## 1. Context (given facts)

- Apparel retailer, 60 stores plus online, about $280M annual revenue [G].
- About 4,500 returns a week through one central facility [G].
- Each item gets a reason code (defective, didn't fit, changed mind, wrong item shipped, suspected fraud), a condition inspection, and a disposition lane: restock as new, discount to outlet, refurbish, donate, destroy [G].
- 12 processors do this visually and from memory [G].
- Reason-code accuracy about 78% [G]. Fraud detection catches about 40% of suspected fraud at the facility; the other 60% surfaces weeks later in chargeback reports [G].
- The VP of Operations wants agentic handling of easy cases, with humans kept for suspected fraud, high-value items and customer-escalated items [G]. The CFO has set a margin-improvement mandate, so the VP needs a credible payback [G].

## 2. Problem from the processor's perspective (user)

1. **Inconsistent calls.** Roughly 22% of reason codes are wrong [D: 100% minus 78%], about 990 items a week [D: 4,500 x 22%].
2. **No time to think.** 12 processors on about 4,500 items is about 375 items each a week, about 75 a day on a 5-day week [A: 5 days]. At 40 paid hours that leaves about 6.4 minutes per item, including walking, scanning and breaks [A: 40 hours].
3. **No fraud feedback.** Missed fraud is learned only weeks later via chargebacks, so processors cannot improve their fraud judgement [G, inferred].
4. **Nothing is recorded.** Decisions are made by memory, so there is no decision record to audit or learn from [A].

## 3. Problem from the business perspective

1. **Margin leakage from wrong lanes.** An item sent to the wrong lane loses value: sellable stock goes to outlet or donation, or damaged stock is restocked as new and returns again [D from scenario structure].
2. **Fraud loss from late detection.** About 60% of suspected fraud is found only through chargebacks, after the refund and often after the item has re-entered stock [G].
3. **Labour-bound capacity.** Throughput scales only by hiring [A].
4. **No payback story.** The CFO needs numbers, not "maybe someday" [G].

## 4. Proposed solution shape (one sentence)

An AI agent classifies each returned item (reason code, condition grade, lane) from the inputs available at the returns bench, and either acts on its own when the item is low-risk and the agent is confident, or sends it to a processor with its recommendation and reasoning. Suspected fraud, high-value and customer-escalated items are never handled without a human. Processor decisions are captured as feedback so the share handled without a human can grow, but only through approved threshold changes (see M8).

## 5. Why an agent (not software, not RPA, not a process change)

- **Not rules or traditional software alone:** condition and reason judgement relies on unstructured input (item photos, free-text notes, customer reason text), and reason and condition combine in ways fixed rules do not cover [A].
- **Not a trained classifier (computer vision plus rules):** a supervised model needs labelled history, and there is none. Decisions are made from memory and not recorded (problem 4, assumption A3). A vision LLM can apply a written grading policy from day one, read the customer's free text, and explain its proposal to the processor. Its decisions then build the labelled data set. A trained classifier may become cheaper later, once that data exists.
- **Not RPA:** RPA moves data between systems but cannot judge condition or classify intent.
- **Not a process change alone:** training and checklists would not remove the 22% inconsistency, and they add handling time.
- **Agent fit:** a bounded decision with a confidence level, explicit escalation and a learning loop from human overrides.

## 6. Success metrics

Each target is **proposed, to agree after baseline re-measurement**. Baselines marked [A] must be measured at the client first.

| ID | Metric | Baseline | Proposed target | How measured |
|---|---|---|---|---|
| M1 | Reason-code accuracy, all items | 78% [G] | at least 90% | Weekly blind all-items audit sample of 300 re-inspected by a senior processor (spec R9b) |
| M2 | Lane (disposition) accuracy on agent-handled items | unknown [A] | at least 95% | Blind audit of autonomous decisions (spec R9a), scored against the lane a senior would choose |
| M3 | Autonomy rate: items with **no human decision**. A processor still handles and photographs every item (D1); only the decision is removed | 0% | about 50% after rollout gate G4 [per your choice] | Agent log |
| M4 | Wrongly autonomous high-impact items (restock-as-new of damaged goods, or any suspected-fraud, high-value or escalated item handled without a human) | n/a | 0 for the protected classes; at most 1% for restock-as-new errors | Audit sample plus complaint and re-return tracking |
| M5 | Fraud caught at the facility | 40% [G] | at least 55%. **Not delivered by the first slice:** it needs C2 (fraud signals), which is interface-only | Suspected-fraud cases confirmed later, matched to chargeback reports |
| M6 | Margin recovered per week | unknown [A] | see model below | Finance model, monthly |
| M7 | Processor minutes per item, split into handling and capture (all items) and decision (human-decided items only) | about 6.4 in total [D, A]; split unknown | Decision time at most 1 minute on confirm items; capture adds at most 30 s (A15) | Time study before and during shadow mode |
| M8 | Autonomy growth | 0 | Rises only through approved threshold changes (see section 8) | Monthly review log |
| M9 | Payback period | n/a | 12 months or less [A: CFO threshold] | Finance model |

## 7. Margin model (explicit inputs)

Weekly margin recovered = sum, over items the agent routes better than the current process, of (value in the correct lane minus value in the lane the human chose), minus agent run cost.

| Input | Status |
|---|---|
| 4,500 returns a week | Given |
| Share misrouted today | **Unknown, must measure**. Reason-code error (22%) is not lane error |
| Average item value, recovery % per lane, refurbish cost, destroy and donate cost | **Unknown** |
| Agent build and run cost (model calls, hosting, integration) | Model calls estimated at about $6k a year (spec §7) [A]; hosting and integration **unknown** and likely dominant |
| Processor time saved | (autonomous items x decision minutes) + (confirm items x (decision minutes minus confirm minutes)) minus (all items x added capture minutes). Every input **unknown** (M7, A15) |

Illustration only, every input an assumption: 20% misrouted (900 a week) at an average loss of $15 per misroute is about $13.5k a week, about $700k a year; the agent fixes half, about $350k a year, before costs. These numbers are not claims. The first client task is to replace them with real data.

## 8. Learning loop (your addition)

- **What learns:** each human decision (accept, override, reclassify) is logged with the item evidence (spec R8). A separate monthly review (C3) uses that data to recalibrate confidence and propose threshold changes. The running agent never changes its own behaviour.
- **What cannot learn without a human:** the protected classes (suspected fraud, high-value, customer-escalated) stay human-led regardless of data. Raising autonomy for any lane needs an explicit approval (a monthly review of agreement rate and error audit), so the agent cannot widen its own scope.
- **Risk to watch:** if processors rubber-stamp recommendations, "agreement" overstates accuracy (automation bias). Mitigation: audit samples scored by a senior processor, not by agreement alone [A].

## 9. Discovery questions for the client (feed Artefact 5)

1. What is the current rate of wrong-lane routing, and what did it cost last quarter?
2. What are the lane recovery values and costs per product category?
3. What does the high-value threshold mean in dollars?
4. What counts as "suspected fraud", and who decides today?
5. What data is available at the bench (photos, tags, order history, customer reason text)?
6. Which systems hold returns, inventory and chargebacks, and are they accessible by API?
7. What approval and audit does a protected-class decision need?
