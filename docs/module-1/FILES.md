# Module 1: file map

Every file on branch `module-1`, the step it came from, and what it is for. ⭐ marks a file you upload or post.

**Steps:** ① Kickoff → ② Writing the five artefacts → ③ Spec review rounds → ④ Closed build loop → ⑤ Critique-pool draft → ⑥ Peer-review package → ⑦ Wrap-up

## The five artefacts (the core work)

| File | Step | What it is about |
|---|---|---|
| `docs/module-1/01-problem-statement.md` | ② | **Artefact 1.** The business problem from the user and business sides, why an agent fits, 9 success metrics (M1 to M9), and the margin model |
| `docs/module-1/02-delegation-analysis.md` | ② | **Artefact 2.** What is agentic, agent-led with oversight, or human-led, and why: 14 decisions (D1 to D14) tested against 6 boundary tests |
| `docs/module-1/03-agent-specification.md` | ② then ③ ④ ⑥ | **Artefact 3, the spec (v3.5).** Capability C1 "Return Triage", the agentic decision: model/code split, entities, 14 requirements (R1 to R14), rule ids, grade and reason definitions, routing, execution authorisation, economics, governance, and the interface to C1b |
| `docs/module-1/04-validation-design.md` | ② then ③ ④ ⑥ | **Artefact 4 (v3.5).** Test scenarios (happy path, edge cases, failure modes, delegation-boundary tests), rollout gates G1 to G5, production monitors |
| `docs/module-1/05-assumptions-and-unknowns.md` | ② then ③ ⑥ | **Artefact 5.** 17 assumptions (A1 to A17) with test, impact and confidence; 10 client questions with owners; the self-diagnosis |

## Inputs and review

| File | Step | What it is about |
|---|---|---|
| `docs/module-1/scenario-3-retail-returns-disposition.md` | ① | The scenario text and its rules, copied from the course material |
| `docs/module-1/self-check-v1.md` | ③ | Log of the four spec review rounds and the self-assessments (scores 58, 62, 82, 74, 68) and what each round found |
| `docs/module-1/self-assessment-v3.3.md`, `-v3.4.md` | ③ | Self-assessment prompt output on spec v3.3 (74/100, fixed in v3.4) and v3.4 (68/100, led to the v3.5 scope cut) |
| `docs/module-1/03b-execution-draft.md` | ③ | Capability C1b Triage Execution: the workflow, write and recovery text split out of the spec in v3.5. A draft, not yet a spec |
| `docs/module-1/archive/03-agent-specification-v1.md`, `-v2.md`, `-v3.3.md`, `-v3.4.md` | ③ | Earlier spec versions, kept for history |
| `docs/module-1/archive/04-validation-design-v1.md`, `-v2.md`, `-v3.3.md`, `-v3.4.md` | ③ | Earlier validation-design versions, kept for history |

## Closed build loop

| File | Step | What it is about |
|---|---|---|
| `acceptance/test_acc_policy.py`, `test_acc_evidence.py` | ④ | **Hidden tests**, written before the build and never shown to Claude Code: 159 checks of the policy engine and evidence check |
| `acceptance/test_acc_edge.py` | ④ | The extra failure-mode check added after everything passed. It found the fail-open defect |
| `acceptance/_support.py`, `conftest.py` | ④ | Test helpers (fixtures, import setup) |
| `slice1/build-brief-slice-1.md` | ④ | The one-page brief given to Claude Code: scope, interface, how to work |
| `slice1/03-agent-specification.md` | ④ | The spec copy Claude Code built from (v3.2) |
| `slice1/triage/models.py`, `config.py`, `evidence.py`, `policy.py`, `__init__.py` | ④ | **Built by Claude Code:** data types, config values, the evidence check (R1) and the policy engine (R2 to R5, R13) |
| `slice1/tests/test_policy.py`, `test_evidence.py`, `conftest.py`, `__init__.py` | ④ | Claude Code's own tests (51) |
| `slice1/QUESTIONS.md` | ④ | The 13 questions Claude Code would have asked the spec author |
| `slice1/DECISIONS.md` | ④ | How Claude Code read the ambiguous spec wording |
| `slice1/BUILD_NOTES.md` | ④ | Claude Code's summary of what it built |
| `docs/module-1/build-loop/BUILD-LOOP-LOG.md` | ④ | **The loop's full record:** setup, results per run, diagnosis, spec changes, classification of the questions, lessons |
| `docs/module-1/build-loop/claude-run1-build.md`, `claude-run2-fix.md` | ④ | Trimmed transcripts of the two Claude Code runs |

## Submissions

| File | Step | What it is about |
|---|---|---|
| ⭐ `docs/module-1/critique-pool/scenario-3-critique-pool-draft.pdf` | ⑤ | **Upload by Dec 2:** problem statement, spec, validation design and self-diagnosis in one PDF (v3.5) |
| `docs/module-1/critique-pool/scenario-3-critique-pool-draft.md` | ⑤ | Markdown source of the PDF |
| ⭐ `docs/module-1/peer-review/scenario-3-peer-review-package.pdf` | ⑥ | **Send to your peer-review pair:** all five artefacts plus the build-loop evidence in one PDF |
| `docs/module-1/peer-review/scenario-3-peer-review-package.md` | ⑥ | Markdown source of the PDF |
| ⭐ `docs/module-1/peer-review/build-loop-squad-note.md` | ⑥ | **Post at the "Share your work" link:** a short note on what you specified, built, fixed and re-ran |

## Repo housekeeping

| File | Step | What it is about |
|---|---|---|
| `README.md` | ⑦ | One-page project overview |
| `.gitignore` | ④ | Keeps the Python virtual environment out of git |
