# FDE Retail Returns Disposition: Module 1 practice project

A training project for the FDE program's **Module 1: AI-Native Specification**, run as a real engagement. The goal is to turn an ambiguous business problem into a spec an AI coding agent (Claude Code) can build from, then prove it by building from it.

**Problem (Scenario 3).** An apparel retailer receives about 4,500 returns a week. Twelve processors classify each one by eye: reason code, condition, then a lane (restock, outlet, refurbish, donate, destroy). Reason-code accuracy is about 78%, fraud detection about 40%, and wrong lanes leak margin. Suspected fraud, high-value items and customer escalations must stay with humans.

**Solution.** Agent C1 "Return Triage" proposes a reason, grade and lane for every unit. The model only classifies; deterministic code applies every gate. It acts alone only on low-risk units bound for `OUTLET` or `RESTOCK_AS_NEW`, and hands everything else to a person with a recommendation. Rollout runs from shadow mode, to outlet-only, to restock, gated by blind audits.

## Repo layout (branch `module-1`)

| Path | Contents |
|---|---|
| `docs/module-1/01`…`05-*.md` | Five artefacts: problem and metrics, delegation analysis, spec (v3.5, C1 decision: R1 to R14), validation design, assumptions (A1 to A17) |
| `docs/module-1/self-check-v1.md`, `self-assessment-v3.*.md` | Spec review rounds and self-assessment outputs |
| `docs/module-1/03b-execution-draft.md` | C1b execution draft (workflow, writes, recovery), split out in v3.5 |
| `docs/module-1/build-loop/` | Build-loop log and Claude Code transcripts |
| `docs/module-1/critique-pool/`, `peer-review/` | Critique-pool draft, peer-review package, squad note |
| `slice1/` | What Claude Code built (policy engine and evidence check) and its own tests |
| `acceptance/` | Held-out tests, committed before the build and never shown to Claude Code |

## How the spec was tested

| Activity | Count | Result |
|---|---|---|
| **Closed build loops** | **1** (slice 1: R1 to R5, R13) | 2 Claude Code runs: the build, then 1 fix iteration |
| Hidden acceptance checks | 159, then 161 | 159/159 first time. An added check found a fail-open (a spec Design Gap). 161/161 after the spec fix |
| Claude Code questions | 13 | 4 real spec gaps, 7 already answered by the spec, 2 immaterial |
| Spec review rounds | 6 | 58, 62, 82 (narrow pass), 74 (v3.3), 68 (v3.4). v3.5 cut scope: execution moved to C1b |

Run the checks: `python3 -m venv .venv && .venv/bin/pip install pytest Pillow && .venv/bin/python -m pytest acceptance slice1/tests`

## Status

**Done:** five artefacts, critique-pool draft, one closed build loop, peer-review package. **Open:** the grade and reason definitions are a draft pending the client's standard (A17). Rules added since v3.2 are not rebuilt; execution (C1b) is a draft, `03b-execution-draft.md`. **Dates:** critique-pool upload about Dec 2; critique Dec 3; Gate 1 Dec 10 to 11.
