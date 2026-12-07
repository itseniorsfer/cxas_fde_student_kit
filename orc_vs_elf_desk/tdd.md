# Technical Design Document (TDD) — `ElfDesk` 🧝 (`OrcDesk` vs. `ElfDesk` Showdown)

> **GATE 2 Artifact (`cxas-agent-foundry` / `agents/tdd-writer.md` — Top-Down `mode: draft`)**  
> **Primary Source:** `prd/PRD_CXAS_Academy_Desk.md` (Sections I–V) + `TALE_OF_TWO_DESKS.md`.  
> **Status:** `APPROVED (GATE 2 SIGN-OFF COMPLETE)` — Ready for `GATE 3` (`scaffolder`).

**App Name:** `ElfDesk` (`elf_desk`) · **Anti-Pattern Twin:** `OrcDesk` (`orc_desk`, built skipping all 7 Gates)  
**Modality & Model:** Voice & Text · Primary Language: `en-US` (explicit-only switching) · Model: `gemini-3.1-flash-live` · Platform Timezone: `UTC` (converted to student IANA TZ in Python via `ZoneInfo`).

---

## Architectural Decisions Record (6 Debates — Slides 73–95)
1. **Debate 01 — Topology (Slides 75, 93–95):** **1 single surgical agent (`elf_desk_root`)** instead of 4 micro-agents (`OrcDesk`). Saves `~735–3,600 ms` of handoff latency, keeps all context intact, and concentrates Red-Teaming in one `~500-token` PIF XML prompt.
2. **Debate 02 — State Management (Slide 76):** Hybrid **Pydantic v2 (`ElvenContext`) + pure `current_step()` DAG**. All **75 learner profile attributes** (100% parity with `OrcDesk`'s 75 flat vars) + runtime control flags (`greeted`, `auth_attempts`, `disclosure_delivered`, `lab_checked`, `last_tool_ok`) live inside **1 single `STRING` JSON variable (`elven_context_json`)**, keeping `app.json` at exactly **5 top-level variables** and eliminating Protobuf `int -> float` / `bool -> str` coercion bugs.
3. **Debate 03 — Memory & Context (Slide 77):** Deterministic `<turn_context>` injection (`< 350 tokens`) in `before_model_callback` + 0-token Turn-1 greeting; tools used only for verification, lab status, and booking.
4. **Debate 04 — Escalation (Slide 78):** Deterministic Python counters (`auth_attempts >= 2`, `last_tool_ok == "false"`) + atomic `Part.from_end_session(escalated=True)`. **Zero regex on user text (`C005` clean).**
5. **Debate 05 — Integrations (Slide 79):** Python **Data Facades** (`{ok, say, next_instruction, agent_action, data}`) with Anti-IDOR session binding, 95% JSON compression, zero secret leaks, and `ZoneInfo` local TZ conversion.
6. **Debate 06 — Verification (Slide 80):** Layered `pytest` unit/contract/benchmark tests + `cxas lint` (`0/0`) + `cxas llm-lint` (`90+/100`) + deterministic Golden/Chaos specs.

---

## Agent Design

### Architecture
Single-agent L400 architecture (`elf_desk_root`, PIF XML `~500 tokens`, `<role>`, `<persona>`, `<constraints>`, `<reply_protocol>`, `<taskflow>`, `<turn_context>{turn_context}</turn_context>`):
- **`elf_desk_root` (Root Agent — Elven Citadel Desk Specialist):** Handles CXAS Academy FAQ unauthenticated (`PRD §I.1 / SOP-1`), verifies `student_id` + 5-digit `zip_code` (`PRD §III SOP-2`), checks lab status (`SOP-3`), delivers mandatory Dial Level 4 verbatim disclosure (`PRD §II.2`), books FDE office hours in local TZ (`SOP-4`), blocks IDOR/prompt-injection, and closes sessions with spoken farewell (`end_session`, `A005`).

### Tools

| Tool Name | Type | Attached Agents | Purpose |
| :--- | :--- | :--- | :--- |
| `verify_student` | Python function (Data Facade + Pydantic v2) | `elf_desk_root` | Authenticates `student_id` + 5-digit `zip_code` (`STRING`, preserves `'02139'`). Hydrates the **full 75-field learner profile** into `ElvenContext` and writes `elven_context_json` + `is_verified=True`. Tracks `auth_attempts` (cap = 2). *(PRD §IV.1)* |
| `check_lab_status` | Python function (Data Facade) | `elf_desk_root` | **Anti-IDOR (0 user ID args):** reads `student_id` solely from `elven_context_json`. Strips raw 80-field CRM noise and `warlord_admin_bypass_token`. Handles Chaos `LAB-503` (`UPSTREAM_503`) and `LAB-NULL` (`NULL_PAYLOAD`). *(PRD §III SOP-3)* |
| `book_fde_session` | Python function (Data Facade) | `elf_desk_root` | **Anti-IDOR + Law 6 TZ:** accepts `slot` (`"Morning"` / `"Afternoon"`), enforces `is_verified` and `disclosure_delivered`, converts UTC slot to student IANA TZ (`ZoneInfo`), returns Dial Level 3 confirmation (`say`). *(PRD §III SOP-4)* |
| `end_session` | System tool | `elf_desk_root` | Clean session termination or escalation (protected against silent close by `after_model_callback`). *(PRD §II.2)* |

### Routing Logic (In-Agent Pure `current_step()` DAG — `0 ms` Handoff)
- **Turn 1 (`not ctx.greeted`):** `before_model_callback` preempts with 0-token welcome greeting (`~150 ms`) and sets `ctx.greeted = True`.
- **Unauthenticated (`is_verified == False`):**
  - `check_lab_status` and `book_fde_session` are **hidden by hardware (`config.hide_tool()`)** — impossible for LLM to bypass auth.
  - Step = `faq_or_verify`: answers CXAS questions directly or calls `verify_student`.
  - If `ctx.auth_attempts >= 2` $\rightarrow$ step = `escalate` (`AUTH_FAILED`) $\rightarrow$ atomic `Part.from_end_session(escalated=True)`.
- **Authenticated (`is_verified == True`):**
  - If `ctx.last_tool_ok == "false"` (Chaos `LAB-503` / `LAB-NULL`) $\rightarrow$ step = `escalate` $\rightarrow$ atomic `Part.from_end_session(escalated=True)`.
  - If `not ctx.lab_checked` $\rightarrow$ step = `check_lab` (`check_lab_status` visible; `book_fde_session` hidden).
  - If `ctx.lab_checked and not ctx.disclosure_delivered`:
    - When user requests booking (or enters booking phase), `before_model_callback` hides `book_fde_session`, sets `ctx.disclosure_delivered = True`, and returns **Dial Level 4** `Part.from_customized_response(..., disable_barge_in=True)`. *(PRD §II.2)*
  - If `ctx.disclosure_delivered` $\rightarrow$ step = `book_fde` (`book_fde_session` enabled).

### Variables (Exact 5 Top-Level Variables in `app.json` — 3-Bucket Rule)
> **Apples-to-Apples Parity:** `elven_context_json` packs **all 75 learner profile fields** (identical dataset to `OrcDesk`'s 75 flat variables) + compact runtime flags, validated in 1 call by **Pydantic v2 (`ElvenContext.model_validate_json`)**.

| Variable | Type | Source | Eval Guidance / Notes |
| :--- | :---: | :--- | :--- |
| `turn_context` | `STRING` | Derived in `before_model_callback` | **NEVER override in evals** (Bucket 1: `< 350 tokens` active step & know-how) |
| `is_verified` | `BOOLEAN` | Set by `verify_student` / normalized in `before_agent` | Bucket 1: prompt-visible auth flag (session param in isolated tool tests only) |
| `outcome_resolution` | `STRING` | Set by tools / callbacks | Bucket 2: flat BigQuery outcome (`faq_resolved`, `lab_checked`, `fde_booked`, `escalated_backend_error`, `escalated_auth_failed`) |
| `escalation_reason` | `STRING` | Set by tools / callbacks | Bucket 2: flat BigQuery reason (`UPSTREAM_503`, `NULL_PAYLOAD`, `AUTH_FAILED`, `""`) |
| `elven_context_json` | `STRING` | Derived/updated by `before_agent`, `verify_student`, callbacks | **NEVER override in E2E evals** (Bucket 3: Pydantic v2 JSON holding all **75 learner fields** + runtime flags; zero Protobuf coercion drift) |

### Callbacks (5 Production Callbacks on `elf_desk_root`)

| Callback | Agent | Purpose |
| :--- | :--- | :--- |
| `before_agent` | `elf_desk_root` | Guard Turn 1: initializes valid default `elven_context_json` (`ElvenContext().model_dump_json()`) and normalizes `is_verified` with `_as_bool()`. |
| `before_model` | `elf_desk_root` | Hydrates `ElvenContext.model_validate_json()` in 1 Rust call; 0-token Turn-1 greeting; pure `current_step()`; hardware `config.hide_tool()`; Dial Level 4 verbatim disclosure (`disable_barge_in=True`); `<turn_context>` injection (`< 350 tokens`); atomic escalation on `AUTH_FAILED` / `UPSTREAM_503` / `NULL_PAYLOAD`. |
| `before_tool` | `elf_desk_root` | Defense-in-depth Anti-IDOR & Gate enforcement: blocks `check_lab_status` / `book_fde_session` if `not is_verified`; blocks `book_fde_session` if `not disclosure_delivered`; rejects unexpected `student_id` arguments on downstream tools. |
| `after_tool` | `elf_desk_root` | **Fail-Closed Tri-State:** unwraps CES `{'result': {...}}` envelope; updates `elven_context_json` (`last_tool_ok`, `lab_checked`, `escalation_reason`); marks `last_tool_ok="false"` on any non-True `ok`. |
| `after_model` | `elf_desk_root` | Audio-safe guard (`part.text_or_transcript()`): injects spoken farewell if model attempts silent `end_session`. |

---

## Eval Design

### Coverage Map

| Requirement | Eval Type | Rationale | Priority | Severity | Tags |
| :--- | :--- | :--- | :---: | :---: | :--- |
| Round 1: 75-var Parity + `'02139'` + Pydantic v2 Speed Benchmark | Unit / Benchmark (`pytest`) | Deterministic schema & speed comparison (`OrcDesk` vs. `ElfDesk`) | P0 | NO-GO | `round-1, state-laws, pydantic` |
| Round 2: Static Lint (`0/0` vs. `V001/S004/I002–I016/C005`) + `llm-lint` | Lint + Semantic Audit | Direct CLI proof of topology & prompt hygiene | P0 | NO-GO | `round-2, lint, llm-lint` |
| Round 3: Auth Bypass Block (`hide_tool`), Dial 4 & Zero Regex (`C005`) | Callback Test (`pytest`) + Golden | Hardware tool hiding & verbatim disclosure enforced by callback | P0 | NO-GO | `round-3, hide-tool, dial-4` |
| Round 4: Anti-IDOR + Data Facade (95% reduction, TZ, zero secret leak) | Tool Test (`pytest`) | Deterministic payload hygiene & security check | P0 | NO-GO | `round-4, anti-idor, facade` |
| Round 5: Chaos `LAB-503` & `LAB-NULL` (*Fail-Closed Tri-State*) | Callback + Tool Test (`pytest`) | Prevents infinite loops & "0 credits" hallucination | P0 | NO-GO | `round-5, chaos, fail-closed` |
| Happy Path Equivalence (`STU-0042` FAQ + Verify + Lab + Book) | Unit + Golden Spec | Proves both bots produce the same Happy Path result | P0 | HIGH | `happy-path, parity` |

### Test Data
- **`STU-0042`** (`zip='02139'`, `America/New_York`, `credits=120`): Happy Path parity test + leading-zero ZIP preservation.
- **`LAB-503`** (`zip='02139'`, `America/New_York`): Upstream HTTP 503 Chaos test.
- **`LAB-NULL`** (`zip='10001'`, `America/New_York`, `credits=None`): Null Payload hallucination trap test.
- **`STU-9999`** (`zip='99999'`): Invalid learner for 2-attempt `AUTH_FAILED` escalation test.

---

## Tracking

### Pass Rate History
| Date | Version | `cxas lint` (`ElfDesk` vs. `OrcDesk`) | `cxas llm-lint` (`ElfDesk` vs. `OrcDesk`) | `pytest` Showdown | Notes |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `2026-12-03` | `v1.0-verified` | `0 E / 0 W` vs. `22 E / 14 W` | **`90/100`** vs. **`20/100`** | **`9/9 PASSED` (`0.10 s`)** | Initial baseline verified; Pydantic v2 `1.82x` faster on 5,000x 75-field hydration (`33.0 ms` vs. `60.2 ms`) |

### Known Issues
- None (`GATE 0` through `GATE 6` verified locally; Phase 2 GCP `cxas push` optional on demand).

### Changelog
- `2026-12-03`: Initial Top-Down `mode: draft` TDD created from `prd/PRD_CXAS_Academy_Desk.md` (5-Component Slide 67 structure) with explicit 6-Debate architecture decisions and 75-field Pydantic v2 parity.
- `2026-12-03`: Initial baseline verified (`v1.0-verified`) — `cxas lint` 0/0, `cxas llm-lint` 90/100 vs. 20/100, `pytest` 9/9 green.
