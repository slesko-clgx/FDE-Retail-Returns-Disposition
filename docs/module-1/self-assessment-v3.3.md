# Self-assessment: spec v3.3 (Dec 1)

The program's standardised self-assessment prompt, run verbatim against `03-agent-specification.md` v3.3. An independent cold reader with no prior context ran it, using the other four artefacts as context. **Score: 74/100.**

---

## 1. DELEGATION

**Strength (non-blocking).** The model/policy split is well justified, as are the inspection that stays human, human-only fraud decisions, final-lane authority and independent audits. Leaving C2 (fraud signals) out of scope is honest: C1 does not claim the fraud-recall improvement.

**Blocking: late updates can get around the boundary.** §2 promises "no autonomy with an inspection flag". But §3 treats a newly added `ODOUR` flag on an `AUTO_EXECUTED` case as an "other change" ("Log only"), so the autonomous restock stands. Separately, `HUMAN_RESOLVED` ignores protection signals even while R8 is still retrying an unwritten lane, so a processor's pending decision can execute after the item has become supervisor-only.
*Fix:* extend update handling to cover inspection flags, and recheck protection and resolver authority before any outstanding lane write.

## 2. AMBIGUITY

- **Blocking: recovery scope.** R10 says "On recovery, process queued events and skip any unit whose `GET` disposition returns a lane." Does that skip only duplicate intake, or also queued edits and protection signals? Skipping the latter contradicts R8 and §3. *Fix:* skip only duplicate initial triage; replay updates, human edits and incomplete writes.
- **Non-blocking: missing fallback input.** §2 declares the pure function as `(ReturnItem, ModelOutput or null, Config) -> decision fields`, yet needs a fallback rule chosen by the caller, which has no declared input. *Fix:* add a typed `fallback_rule` parameter.
- **Non-blocking: photo selection.** R12 says "at most 4 images", but a ReturnItem can hold more. *Fix:* a fixed selection order (usable `FRONT`, `BACK` and `LABEL` first), and returned evidence ids must be among the images sent.

## 3. BUILDABILITY

Questions a builder would still ask:

1. **Blocking: where does the model get the ordered SKU?** §3 defines `WRONG_ITEM_SHIPPED` by comparing the label with `sku`, but neither the §2 model input nor the §6 I5 request includes `sku`.
2. **Blocking: how is a human replacement write confirmed when the response is lost?** If R8's `PUT` succeeds but the response is lost, a retry with the old `supersedes_disposition_id` gets a 409, and the case can stay stuck in `HUMAN_RESOLVED`. *Fix:* deduplicate on `feedback_id`, or read and reconcile.
3. **Blocking: what happens when an inspection issue arrives after autonomous execution, or protection arrives during a pending human write?** See §1 above.
4. **Blocking: which queued events does outage recovery discard?** See §2 above.
5. **Non-blocking: what exactly are the fallback-input and photo-selection contracts?**

## 4. ECONOMICS

**Non-blocking: honest estimates, but the savings are unproven.** §7 correctly treats model spend as secondary and includes audit labour. 30 seconds of added capture on 4,500 items is **37.5 hours a week**, and audits add about **14 to 18 hours**. At 2,250 autonomous decisions a week, each would need to save about **82 to 89 seconds** to offset that, before build cost. *Fix:* have the time study produce one net-hours and payback figure that includes supervisor and donation work. Treat the fraud-score dependency (A6) as an economic prerequisite, because missing scores remove all autonomy.

## 5. VALIDATION

- **Blocking: evidence-request recovery is missing.** R6 relies on the sweeper to re-create failed tasks, but R10 does not cover `AWAITING_EVIDENCE`. *Fix:* add that branch and a test (F12).
- **Blocking: the golden-set lane oracle is underspecified.** Validation §3 says labellers use "only the spec §3 classification definitions", but those define reason and grade, not lane. Lane comes from R5 and needs `repairable` and `donation_eligible`, which the golden set does not list. *Fix:* point to R5 and include its inputs.
- **Non-blocking: shadow mode is not fully blind.** The model's `evidence_photo_ids` still decide which photos the processor sees. *Fix:* in shadow mode, show a fixed evidence bundle chosen without the model.
- **Strength.** Protected-class failure tests, conditional-write races, pinned autonomous audits and the restock-specific sample gate.

## 6. SCORE

**74/100.** Unusually disciplined about delegation, explicit assumptions and deterministic safeguards. But a missing classification input, contradictory update handling and incomplete recovery semantics still force material builder decisions and allow boundary failures. It does not yet meet the no-clarifying-questions standard.
