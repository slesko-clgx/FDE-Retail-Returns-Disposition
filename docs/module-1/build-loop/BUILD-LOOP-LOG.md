# Build loop log: slice 1 (policy engine and evidence check)

One closed build loop against spec v3.1: spec and acceptance checks, then a Claude Code build, then the checks, then diagnosis, then a fix, then a re-run. Scope: R1 evidence check, §2 evaluation order, R2 to R5, R13 (build brief §1).

## 1. Setup

| Item | Value |
|---|---|
| Builder | Claude Code 2.1.197, headless (`claude -p`), model `claude-sonnet-5` |
| Permissions | `--permission-mode acceptEdits`; Bash allow-list `python3`, `python`, `pytest`, plus what Claude Code approves by itself (read-only commands such as `find`; `mkdir` and `touch` inside the working directory under `acceptEdits`); `WebFetch` and `WebSearch` disallowed. Zero permission denials in both runs |
| Isolation | Built in a scratch directory `slice1/` outside the repo, holding only the spec and the build brief. A probe confirmed that reads outside that directory are denied, so the validation design and the held-out tests were out of reach. The finished build was then copied to `slice1/` in the repo |
| Held-out tests | `acceptance/`, written from spec v3.1 and validation design v3.1 and committed (`19ca3a7`) **before** the build. They use only the brief §3 interface, compare `rules_fired` as sets, and cite a spec clause or validation id per test |
| Coverage | H1, H2, H3 (policy), E1 to E6, E9, E11, E12, E14, E16 (policy), E17 (full grade x reason matrix plus repairable/donation variants), E19, F2, F4 (evidence), F9 (policy), B1, B2 (invariants), B4, B5, R1 to R5 and R13 acceptance criteria, worked examples 1 and 3 to 6. Every result is also checked against the §2 invariants and the §3 rule-to-mode table |
| Environment | Python 3.9.6 venv: pytest 8.4.2, Pillow 11.3.0 |
| Run | `.venv/bin/python -m pytest acceptance` and `.venv/bin/python -m pytest slice1/tests` |

Prompts (verbatim):
- **Run 1:** "Read build-brief-slice-1.md and follow it exactly. Use python3 to run code and tests (pytest and Pillow are installed)."
- **Run 2** (same session, `--resume`): "The spec author has updated 03-agent-specification.md to v3.2. Changed sections: §2 'Policy evaluation order' (new last sentence on the policy engine's fallback-rule contract), §3 definition of a usable photo, and R1's list of gap reasons. The §3 and R1 changes answer your questions Q1, Q3 and Q4. Re-read those sections, update the build and your tests to match, mark answered questions in QUESTIONS.md, record any new interpretation in DECISIONS.md, update BUILD_NOTES.md, and run your tests."

Trimmed transcripts: [run 1](claude-run1-build.md), [run 2](claude-run2-fix.md).

## 2. Iterations

| Step | Spec | Builder's tests | Held-out acceptance | Outcome |
|---|---|---|---|---|
| Run 1: initial build (19 turns, 302 s) | v3.1 | 47 / 47 | **159 / 159** | Every check passed first time |
| Step-7 check added (`test_acc_edge.py`), run on the run-1 build | v3.1 | n/a | 159 / 161 (new check 0 / 2) | Real fail-open found (§3) |
| Run 2: fix (resumed session, 22 turns, 111 s) | v3.2 | 51 / 51 | **161 / 161** | Loop closed after 1 of 3 allowed fix iterations |

Mutation check of the held-out suite against the final build: all three single-line mutants were caught. The mutants were `>=` changed to `>` on the high-value boundary (1 failure), the R4 tag correction removed (4 failures), and R13 lane gating disabled (1 failure).

## 3. Diagnosis

Run 1 had no failures to diagnose. The step-7 check covered a failure mode no planned test reached: the orchestrator calls the engine with a null ModelOutput and no valid fallback rule, which is a caller bug. The check accepts either an error or a non-`AUTONOMOUS` decision that contains only `RULE_ID` values.

| Test | Expected | Actual (run-1 build) | Spec text | Category | Root cause | Fix |
|---|---|---|---|---|---|---|
| `test_null_model_output_without_valid_fallback_fails_closed[None]` and `[AGENT_DOWN]` | Raises, or returns a non-`AUTONOMOUS` decision | `decision_mode = AUTONOMOUS`, `rules_fired = [None]` (or `['AGENT_DOWN']`), no lane | §2: "When ModelOutput is null, only R2, R13 and the fallback rule (`R1-EVIDENCE_TIMEOUT`, `R10-AGENT_UNAVAILABLE` or `R12-SPEND_CAP`) apply." The spec says nothing about a missing or unknown fallback | **Cat 6 Design Gap** | The spec defined the null-model path only for valid input. The builder trusted the precondition, and its mode function ranks any id it doesn't know as `AUTONOMOUS` | Spec §2 sentence (below). Claude added a guard that raises `PolicyContractError(ValueError)` before any rule runs |

Decision-tree path: the builder didn't ask (its Q6 and Q11 assume "the fallback rule guarantees `rules_fired` is non-empty"). The build matches the spec for valid input and adds nothing material. It doesn't match the intent, which is to fail closed. The topic (invalid input to the engine) is absent from the spec, so this is Cat 6, not Cat 1.

**Cat 3 review (unjustified additions):** none found. Three builder choices are Acceptable Variation, not additions: a fixed gap order, plain strings instead of enum classes (the brief allows either), and a named `ValueError` subclass. Carrying all 20 §4 values on `Config` is required by the brief.

## 4. Spec changes (v3.1 to v3.2)

| Where | Before | After | Driver |
|---|---|---|---|
| §2 evaluation order | "...only R2, R13 and the fallback rule (...) apply." | adds: "The policy engine raises an error and returns no decision if ModelOutput is null without exactly one of these three fallback rules, or if a fallback rule is given with a ModelOutput." | Cat 6 (step-7 check) |
| §3 usable photo | "...decode as JPEG and its long edge is at least `MIN_PHOTO_LONG_EDGE_PX`." | "...its long edge (the larger of the record's `width_px` and `height_px`) is at least `MIN_PHOTO_LONG_EDGE_PX`. A photo whose bytes I1 cannot return is not usable." | Cat 5, Q3 and Q4 |
| R1 gap list | "(`LABEL: missing`, `FRONT: 800 px`, `FRONT: not a JPEG`)" | "(`LABEL: missing`, `FRONT: 800 px`, `FRONT: not a JPEG`, and `tag_status: missing` for a null field; a photo with no bytes counts as `not a JPEG`)" | Cat 5, Q1 and Q4 |

The Q1, Q3 and Q4 answers confirmed what the builder had already built, so they needed no code change. The `slice1/` spec copy matches `docs/module-1/03-agent-specification.md`.

## 5. Claude Code's questions (13 total: 12 in run 1, 1 in run 2)

| Q | Topic | Classification | Action |
|---|---|---|---|
| 1 | Gap text for a null `tag_status`, `inspection_result` or `unit_price_paid` | Cat 5, material (processors read it; tests couldn't pin it) | Answered in v3.2 R1 |
| 2 | Which reason to list when every photo of a view is unusable | Cat 5, low materiality | Builder's choice accepted (first photo); no spec change |
| 3 | Long edge from the photo record or the decoded bytes | Cat 5, material | Answered in v3.2 §3 (record fields) |
| 4 | A photo id with no bytes in `photo_bytes` | Cat 5 | Answered in v3.2 §3 and R1 |
| 5 | Is gap order significant? | Immaterial | None |
| 6 | R13 on the null-model path | Already answered by the spec (§2 order; R13 "would otherwise be `AUTONOMOUS`") | None |
| 7 | Do R3 low-confidence and wrong-item rules apply with no stated reason? | Already answered (R3 skips only the conflict check) | None |
| 8 | "any flag other than `NOT_ORIGINAL_ITEM`" | Already answered (plain reading) | None |
| 9 | `repairable` null in the `DAMAGED` row | Already answered ("unless `repairable = false`"; worked example 5) | None |
| 10 | `donation_eligible` null | Already answered ("else `DESTROY`") | None (see lesson 4) |
| 11 | When "would otherwise be `AUTONOMOUS`" is evaluated | Already answered (§2 order) | None |
| 12 | `reason_code` passed through unchanged | Already answered (R3 only adds rules) | None |
| 13 | Error type for the v3.2 contract error | Acceptable Variation | None |

Totals: 4 legitimate Cat 5 questions (3 resolved by spec edits, 1 resolved by accepting the builder's choice), 7 already answered by the spec, 2 immaterial.

## 6. Final result

The build passes all 161 held-out acceptance checks and its own 51 tests on spec v3.2. The fix took one iteration. No build code was edited by hand.

## 7. Lessons about the spec

1. **The core rules were tight enough to build cold.** The rule-to-mode table, the fixed evaluation order and the worked examples left almost no room for a wrong reading: 159 of 159 checks passed first time. Seven of the 12 run-1 questions were the builder confirming text the spec already settled.
2. **The gaps sat at the slice's boundaries.** They were an input contract (the null-model fallback), data provenance (record dimensions versus bytes, missing bytes) and human-facing text (gap strings). The spec described behaviour for valid input but not what a pure component must do with invalid input. Safety invariants need to be enforced at each component boundary, not only stated once.
3. **The brief carried spec weight.** "Pillow only for checking whether bytes decode as JPEG" was read as a rule about behaviour (measure size from the record). Behaviour belongs in the spec; the brief should state only the interface and tooling.
4. **Watch fail-open defaults.** The builder's mode function ranks an unknown id as `AUTONOMOUS`. The v3.2 guard makes that unreachable, but "an unknown rule id is an error" is worth stating in §3. Relatedly, a null `donation_eligible` proposes `DESTROY`, which sends the unit to `HUMAN_ONLY`. That is safe but adds supervisor load if processors skip the field.

## 8. Open items (not tested in this loop)

- `evidence.py` checks the JPEG header (`Image.open`) without fully decoding, so a truncated JPEG would count as usable. A candidate check and spec wording ("fully decodes") for the next loop.
- The spec doesn't define `stated_reason_used` and `stated_reason_source` when ModelOutput is null. The build returns `None` and `"NONE"` even when the form has a reason.
- The validation design (Artefact 4) has no row yet for the v3.2 contract check; it needs a new failure-mode row. How the orchestrator handles the new error is also unspecified (outside this slice).
