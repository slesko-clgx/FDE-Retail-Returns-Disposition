# Artefact 5: Assumptions, Unknowns and Client Questions (DRAFT v1.4)

Scenario 3: Retail Returns Disposition. Each item lists the assumption, the hypothesis it depends on, how to test it, what breaks if it is false, priority, and confidence. IDs link to Artefacts 1 to 4. Confidence is Low / Medium / High and reflects evidence we hold today, which is almost none: the author has no retail domain experience, so every domain figure is Low unless the scenario states it.

## 1. Facts given by the scenario (not assumptions)

4,500 returns a week; 12 processors; 22% reason-code error; margin lost to misrouting; fraud losses exist; processors are overloaded. Everything else below is assumed.

## 2. Assumptions and unknowns

| Id | Assumption | Hypothesis | Validation method | Impact if false | Priority | Confidence |
|---|---|---|---|---|---|---|
| A1 | Wrong routing is the main margin leak (not fraud, freight, or slow processing) | Misrouting costs more than the other three combined | Finance extract: 4 weeks of returns with recovery value by lane, tagged to a final outcome; compute loss vs ideal lane | Wrong first slice; value case collapses (A1 drives M2 and the ROI) | High | Low |
| A2 | Photos taken at the bench are good enough for a model to grade condition | At least 90% of items have all three required photos usable | Pull 200 historical returns with photos; two seniors rate usability; run model on them | Grading accuracy capped; F4 becomes the common case; need capture-station change before any build | High | Low |
| A3 | Historical returns data holds trustworthy labels | Final lane and grade in the returns system match what a senior would assign for at least 85% of items | Re-label 300 items (golden set) and compare to recorded outcome | No ground truth to measure M1, M2 or train a baseline; shadow mode must also build labels | High | Low |
| A4 | $150 unit price is the right protected cut-off | Fewer than 10% of items by count, but a large share of value, sit above $150 | Price distribution of 4 weeks of returns; value share above threshold | Too low: autonomy rate misses M3. Too high: unacceptable loss on a wrong decision | Medium | Low |
| A5 | About half of items can be decided with no human decision | After gating, at least 50% of items clear confidence thresholds at 0.85 / 0.90 | Run the model in shadow mode on the golden set and plot share clearing thresholds | Autonomy target (M3) unachievable; saving smaller than the case claims | High | Low |
| A6 | Fraud score from C2 exists and is meaningful at 0.50 | A fraud service or rules engine already exists, scoring in under 5 s | Ask client; get sample scores for known fraud cases | Every item gets `R2-FRAUD_UNKNOWN`, so none can be autonomous: autonomy (M3) and most of the saving are zero until C2 exists | High | Low |
| A7 | Processors will review proposals rather than rubber-stamp | Accept rate stays below 98%, median decision time above 5 s | Shadow mode measurement, MON-5 | Human oversight becomes theatre; autonomous-level errors enter via the confirm lane | Medium | Low |
| A8 | Customers' reason text is usable | At least 70% of returns carry free text or a reason selection | Check intake form fields and fill rate | R3 accuracy rests on photos alone; M1 harder to meet | Medium | Low |
| A9 | Returns system and WMS accept writes via API with an idempotency key | An API exists with write access for a service account | Technical discovery with the system owner | I1 not buildable as specified; integration becomes file drop or screen automation | High | Low |
| A10 | Restock-as-new is safe at 1% error | A mis-restocked item costs less than the processing saving, and customers rarely notice | Cost of a restock error (re-return, complaint, brand) from finance and customer service | Restock autonomy should stay confirm-only | High | Low |
| A11 | Donation and destroy rules are driven only by the item's condition and eligibility | No legal or tax constraints (brand protection, hazardous goods, local law) | Ask legal and compliance for rules by category | D-rules wrong; legal exposure | Medium | Low |
| A12 | Processors keep their jobs and roles; this is capacity relief | Union, HR or policy constraints don't block automation of decisions | Client sponsor confirmation | Rollout blocked or redesigned | Medium | Low |
| A13 | One threshold set works across categories | Tops, outerwear, footwear and accessories grade alike at the same thresholds | Compare per-category accuracy in shadow mode | Need per-category thresholds (known gap) | Medium | Low |
| A14 | Model-reported confidence is calibrated enough to gate on | At a stated 0.90, observed accuracy is at least 0.88 | Reliability curve on the golden set (validation G2) | Confidence gates (R3, R4) are meaningless; autonomy must stay off until a calibration step exists | High | Low |
| A15 | Standard photo capture adds at most 30 s per item | Capture of 3 photos and a tag scan fits into current handling | Time study of 50 items at the bench | At 30 s, capture adds about 37.5 hours a week; with audits, each autonomous decision must save about 82 to 89 s to break even (spec §7). If capture takes longer, the payback story fails | High | Low |
| A16 | The return form records a customer-selected reason code | Online and store forms have a reason dropdown stored with the return | Inspect both forms and 100 return records | The R3 conflict check relies on the model extracting the reason from text (`stated_reason_source = MODEL`), which is weaker | Medium | Medium |
| A17 | The spec's grade and reason definitions (spec §3) match how the client grades today, and people can apply them consistently | Two senior processors labelling the same units with the §3 definitions agree on at least 85% of grades and reasons | Ask for the client's grading guide or SOP; run a 50-unit labelling trial with two seniors before building the golden set | Model, labellers and auditors judge by different standards; accuracy (M1, M2) cannot be measured and audits can't be trusted | High | Low |

## 3. What we deliberately do not know yet

- Recovery value per lane, per category (needed for margin: A1, A10).
- Seasonal swing in volume and return rate (4,500 may be an average).
- Whether processors can be interrupted to scan tags (spec relies on it for `tag_status`).
- Current fraud loss in dollars (M5 has no baseline).

## 4. Client questions (ranked, each with an owner)

Status of every assumption above: **[Flagged for validation]**. None is [Known] yet.

| # | Question | Assumptions | Owner at the client |
|---|---|---|---|
| 1 | Can we get 4 weeks of return records with final lane, recovery value and photos? | A1, A2, A3 | Returns operations manager, plus the BI team |
| 2 | What is the actual margin lost by lane today, and who owns that number? | A1 | Finance (CFO's office) |
| 3 | Is there an existing fraud signal, and how does it score? | A6 | Loss prevention lead |
| 4 | Which APIs does the returns system expose, and who approves service-account access? | A9 | IT systems owner for returns and WMS |
| 5 | What does a restock error cost, and what error rate will the business accept? | A10 | VP of Operations, with customer service |
| 6 | Are there legal or tax rules for donate and destroy by category? | A11 | Legal and compliance |
| 7 | What does a processor do in a typical day, and which tasks may change? | A7, A12, A15 | Returns operations manager, plus HR |
| 8 | Who approves threshold changes, and how fast? | R11, D14 | VP of Operations |
| 9 | Do the online and store return forms record a reason code? | A16 | E-commerce product owner |
| 10 | Is there a written grading guide, and who owns it? Can two seniors join a 50-unit labelling trial? | A17 | Returns operations manager |

## 5. Assumptions that drive the design most (read first)

A1, A2, A3, A6, A9, A14, A15 and A17. If two or more fail, the first slice must change before building. The order of discovery is: data pull (Q1), then API check (Q4), then fraud signal (Q3), then the bench time study (Q7).

## 6. Self-diagnosis

Where this work is weakest:
- All domain numbers are assumed; thresholds were chosen by reasoning, not data.
- Reason-code accuracy (M1) is not lane accuracy (M2); the second is what costs money, and I have no baseline for it.
- The spec bundles three capabilities but specifies only C1 in full.
- The validation design asserts targets (95% lane, 1% restock error) without a client-grounded cost of error.
- Self-check v1 found that spec v1 left a builder to guess in eight places, including whether the model or code sets the decision mode, and a status field on a record declared immutable. The lesson: a spec that reads well can still contradict itself across sections, so check entity and state definitions against every requirement that touches them.
- **Calibration gap:** I estimated about 80 for spec v2; a cold reader scored it 58. Cold reads then scored v3 at 62, v3.1 at 82 (a narrower verification pass) v3.3 at 74 and v3.4 at 68 (full self-assessments). My blind spot was behaviour between states (late updates, crashes, partial writes) and failure paths that drop protection, for example a $220 item reaching the normal bench when the model is down.
- **Adding content without re-tracing the data flow.** The v3.3 definitions made `WRONG_ITEM_SHIPPED` depend on the ordered SKU, which the spec never sent to the model. The v3.3 self-assessment caught it (fixed in v3.4). Every new rule needs the question "where does each input come from?"
- **More detail made the spec worse, not better.** Each fix for v3.3 added state and retries, and the v3.4 reader found the next layer of crash and write edge cases (68). In v3.5 I cut scope instead: C1 is the decision and the delegation boundary; the workflow plumbing is a separate capability (C1b) with its own spec to come. Buildable does not mean long.
- **The economics were stated in parts, never summed.** Capture plus audit time means each autonomous decision must save about 82 to 89 seconds before payback starts. That number belongs in front of the client, not in a footnote.
- **The judgement core was missing until v3.3.** The spec defined every rule around the model's classification but not the classification itself: nothing said what separates `LIKE_NEW` from `MINOR_DEFECT`. The definitions now exist (spec §3) but are mine, not the client's, and untested for agreement (A17).
- **Build loop:** Claude Code built the policy slice from spec v3.1 and passed 159 of 159 hidden checks first time. The one defect an added check exposed was a fail-open at a component boundary (null model output with no fallback gave `AUTONOMOUS`), a Design Gap. The lesson: specify what each component does with invalid input, not only valid input.
- Autonomy was first defined as "no human touch", which the delegation analysis made impossible (every item is photographed by a person). The value case now counts decisions removed, which is smaller and depends on A15.
