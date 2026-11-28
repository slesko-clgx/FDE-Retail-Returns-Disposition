# Module 1 Practice Scenario 3: Retail Returns Disposition

Source: "Week 1 Practice Scenario Pool" (Module 1). Scenario 3 of 7; the chosen practice scenario for this project.

## Scenario (verbatim)

> A mid-sized apparel retailer (60 stores, online channel, ~$280M annual revenue) processes ~4,500 returns per week through a central returns facility. Each item is classified by reason code (defective, didn't fit, changed mind, wrong item shipped, suspected fraud), inspected for condition, and routed to a disposition lane: restock as new, discount to outlet, refurbish, donate, or destroy. Twelve returns processors currently do all of this visually and by memory.
>
> Current reason-code accuracy is ~78%. Fraud detection catches ~40% of suspected-fraud cases — the other 60% only surface in chargeback reports weeks later. The VP of Operations wants agentic handling for the easy cases and human judgment preserved for suspected fraud, high-value items, and anything a customer has escalated. She is also under a margin-improvement mandate from the CFO and needs a credible payback story, not a "maybe someday" pitch.
>
> Design the agentic solution.

## Pool context relevant to this scenario

- Every scenario has an incumbent human team under pressure, concrete operational figures, a non-obvious delegation boundary with at least one hard constraint, and at least one real-world system or compliance constraint (not greenfield).
- There is no single right answer. Missing client facts (baselines etc.) are deliberate discovery material: identify them rather than invent them.
- Use the figures the scenario gives; identify any baseline still needed.
- Interpretation may be discussed with peers and AI; artefacts are individual work.

## Selection and submission rules

- Pick one scenario by end of day 3 of week 1; one switch allowed until the end of week 1 (hard cutoff, locked after). Per the orientation, changes allowed until Nov 30.
- The critique-pool submission (about 24h before the week-2 critique session) and the peer-review submission must use the same scenario.
- Own scenarios only with coach-approved exception recorded before the day-1 cutoff.
- Scenario number only is submitted in Learn (e.g. "Scenario 3"); no artefacts attached there.

## Referenced materials (not yet provided)

- Module 1 guide (Part 5: rhythm, deliverables, submissions, gate format)
- Thinking-Discipline Primer
- Module 1 peer-review checklist (Gate 1)

## How to work with your chosen scenario (verbatim)

Once you've committed to a scenario, you will produce (over week 1 and the start of week 2) the artefacts you will need for the week-2 critique session and the week-2 peer review:

1. **A problem statement and success metrics** tied to the numbers given in your scenario (not generic business-speak)
2. **A delegation analysis** that names which parts of the work become fully agentic, agent-led with human oversight, or stay human-led — and **why**. The "why" is the skill being tested.
3. **A first-draft capability specification** for the agentic part: purpose, scope, inputs/outputs, decision logic, escalation triggers, integration points. Target 6–10 requirements minimum. Precise enough that an AI coding agent could start building from it.
4. **A first-draft validation design** with at least 3 scenarios spanning happy path, edge case, and failure mode — including at least one failure scenario that tests the delegation boundary itself.
5. **An honest assumptions & unknowns section** — at least 5 genuine unknowns, not filler. What are you assuming about the client's data, systems, and organisation? What must be validated before building?

Before the week-2 peer-review submission you must also complete at least one full **closed build loop** against your scenario: draft a spec with its acceptance checks → hand it to Claude Code → run the checks on what got built → diagnose and fix the root cause of any failure → re-run → verify; if every check passes, add one meaningful edge-case or failure-mode check and record the outcome rather than inventing a defect. This is the move that turns "I wrote something that looks buildable" into "I saw what my spec actually produces."

### A note on what Module 1 is NOT testing

Gate 1 uses a **previously unseen scenario** (released at the start of your booked exercise slot in week 2). It is **not** one of the 7 scenarios in this pool. The pool is for practice, not for the gate. Your practice work on a pool scenario does not transfer directly into a gate submission — you cannot reuse your peer-reviewed artefact as your Gate 1 answer. The pool is how you **rehearse the move**; the gate is where you **prove you can do it on a fresh problem**.
