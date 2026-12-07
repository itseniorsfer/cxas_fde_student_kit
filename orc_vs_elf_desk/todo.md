# Build Checklist — `OrcDesk` 🧌 vs. `ElfDesk` 🧝 (`cxas-agent-foundry` Top-Down Lifecycle)

> **GATE 0 (Phase 0, Blocking):** Initialized verbatim from `.agents/skills/cxas-agent-foundry/references/build.md` (*Full Build — Gates 0–6*) before authoring any PRD, TDD, or code.  
> **Rule:** Check a box `[x]` **only** after its verifiable exit criterion is satisfied.

## Build Steps (`ElfDesk` — Official 7-Gate Top-Down `mode: draft`)

1. [x] Gather requirements — 5-Component PRD (`prd/PRD_CXAS_Academy_Desk.md`) + `TALE_OF_TWO_DESKS.md` (**gate 1**)
2. [x] TDD (`tdd.md` in `mode: draft`) + explicit user approval (**gate 2**)
3. [x] Scaffold `elf_desk/` from approved `tdd.md` + build anti-pattern twin `orc_desk/` (**gate 3**)
4. [x] Lint clean: `cxas lint` (`elf_desk` = 0 errors/0 warnings; `orc_desk` triggers expected anti-pattern rules) + `cxas llm-lint` (**gate 4**)
5. [x] Generate evals, `tests/test_showdown.py` (including 75-field Pydantic v2 vs. flat-var benchmark) & `scripts/run_showdown.py` (**gate 5**)
6. [x] Verify locally (`run_showdown.py --llm-lint` + `pytest` 100% green) & backup to Git (optional GCP `cxas push` in Phase 2) (**gate 6**)

## Gate Evidence Log
- **GATE 0:** `todo.md` created on `2026-12-03` before any requirements or code work.
- **GATE 1:** `TALE_OF_TWO_DESKS.md` + 5-Component `prd/PRD_CXAS_Academy_Desk.md` completed.
- **GATE 2:** `tdd.md` drafted (`mode: draft`) and explicitly approved by user.
- **GATE 3:** `elf_desk/` (5 vars, 1 agent, 3 tools, 5 callbacks) + `orc_desk/` (75 vars, 4 agents, 3 tools, 1 C005 callback) scaffolded.
- **GATE 4:** `cxas lint` = `0 E / 0 W` on `elf_desk` vs. `22 E / 14 W` on `orc_desk`; `cxas llm-lint` = `90/100` vs. `20/100`.
- **GATE 5 & 6:** `pytest` = `9 passed in 0.10s`; 5,000x 75-field hydration benchmark = `33.0 ms` (Pydantic v2) vs. `60.2 ms` (`1.82x` faster).
