**Build loop: Scenario 3 (Retail Returns Disposition)**

**What I specified.** The policy slice of my return-triage agent: an evidence check, protected-class gates (price at or above $150, customer-escalated, fraud signal), reason and grade confidence rules, a fixed lane table, and rollout controls. These are pure functions, and they are where the delegation boundary lives. I wrote 159 acceptance checks from the spec and validation design and committed them before the build. Claude Code never saw them.

**What got built.** Claude Code (headless) built from the spec and a one-page interface brief. It passed 159 of 159 hidden checks and 47 of its own on the first run. It logged 13 questions: 4 were real gaps, 7 were already answered in the spec, and 2 were immaterial.

**What I diagnosed and fixed.** Everything passed, so I added a failure-mode check: the engine called with no model output and no fallback rule. It returned `AUTONOMOUS`, failing open. Diagnosis: a Design Gap. The spec defined the null-model path only for valid input. Fix: one spec sentence saying the engine raises an error instead of deciding. Two more sentences answered the builder's real questions.

**What the re-run showed.** After a resumed Claude Code session on spec v3.2: 161 of 161 hidden checks and 51 of 51 builder tests pass. That took one fix iteration with no hand edits. Three seeded mutants were all caught.

**Lesson.** The rules were tight enough to build cold. The gaps were at the slice's edges: invalid input, where data comes from, and the wording people read.
