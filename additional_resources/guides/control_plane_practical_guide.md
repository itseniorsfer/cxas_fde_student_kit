# Practical Engineering Guide: Designing a Deterministic Agent Control Plane (*Harness & Context Engineering*)

> **Purpose:** A repeatable **7-step Standard Operating Procedure (SOP)** for designing `StateSchema`, `current_step()`, `STEP_TOOLS`, `TASK_KNOW_HOW`, `build_turn_context()`, and the **6 mandatory lifecycle callbacks** *before* writing your system prompt.  
> **Portability:** Applies directly to **Google Cloud CX Agent Studio (CXAS)**, **Google ADK**, **LangGraph**, and custom Python agent runtimes.  
> **Guiding Principle:** *"The Model Talks. Code Decides."* — Let the LLM handle unstructured human language; keep state transitions, tool permissions, security invariants, and context budgets in deterministic Python.

---

## 🧭 Why Every Production Agent Needs a Control Plane (*Harness*)

Relying purely on an LLM to track workflow progress, remember extracted fields, and self-enforce policies over multi-turn conversations triggers three predictable production failure modes:

1. ***Context Rot / Context Poisoning*:** Bloated raw JSON tool responses and error traces crowd the attention window, causing the model to drop rules or hallucinate values.
2. ***Choice Entropy*:** Exposing 15–30 tools at once degrades tool-selection accuracy and increases out-of-order invocations.
3. ***State Divergence*:** Without an explicit state machine and operational circuit breakers, the agent loops indefinitely or fabricates data during backend outages.

Modern production engineering (**Harness Engineering + Context Engineering**) wraps the probabilistic LLM inside a deterministic Python scaffold built in **7 ordered steps**.

---

## 🛠️ Standard 7-Step Procedure (Execute BEFORE Writing `instruction.txt`)

```mermaid
flowchart LR
    P1["1. StateSchema\n(Pydantic v2\n3 Buckets)"] --> P2["2. State Registry\n+ current_step()\n(Pure DSM)"]
    P2 --> P3["3. STEP_TOOLS\nTool Masking +\nAllowlist"]
    P3 --> P4["4. TASK_KNOW_HOW\n+ build_turn_context()\n(< 350 tokens)"]
    P4 --> P5["5. 6 Mandatory\nLifecycle Callbacks\n(Control Tower)"]
    P5 --> P6["6. Data Facade\n+ Idempotency\n+ Async > 5s"]
    P6 --> P7["7. pytest Suite\n100% Deterministic\n(0 LLM Tokens)"]
```

---

### Step 1 — Design the `StateSchema` in Pydantic v2 *(Before the Prompt)*

Organize all session state into **3 clean buckets** rather than dozens of untyped flat variables:

| Bucket | Storage Type | What Belongs Here | Production Rule |
| :--- | :--- | :--- | :--- |
| **1. Turn Control** | Scalars (`STRING`, `BOOLEAN`, `INTEGER`) | `turn_context`, `is_verified`, `llm_steps`, `tool_in_flight` | Written exclusively by Python; mark **`NEVER override in evals`**. |
| **2. Flat Analytics & Routing** | Flat `STRING` scalars | `outcome_resolution`, `escalation_reason`, `verified_account_id` | Directly queryable in SQL (BigQuery) and readable by telephony **SIP UUI / Screen-Pop** headers. |
| **3. Domain State Container** | **1 `STRING` JSON** hydrated via **Pydantic v2** | User profile, captured slots (`Optional[Literal[...]]`), `switch_to`, and control flags (`greeted`, `auth_attempts`, `last_tool_ok`) | Prevents Protobuf variable bloat and protects sensitive types (e.g., preserving leading zeros in ZIP `"02139"`). |

**Step 1 Checklist:**
- [ ] All user-provided capture fields are `Optional[...]` so callers can supply information in any order.
- [ ] Use `@model_validator(mode="after")` to normalize or clear incompatible fields automatically.
- [ ] Include `switch_to: Optional[Literal[...]]` if users can pivot topics mid-journey.
- [ ] Explicitly mask PII before exposing values to the LLM (`ending in 0042`).
- [ ] In `exec()` sandboxes (such as CES), call `Model.model_rebuild(_types_namespace=...)`.

---

### Step 2 — Define the State Registry + Pure `current_step()` *(Deterministic State Machine)*

1. Declare a closed enum/literal of legal states: `Step = Literal["verify", "precheck", "disclosure", "action", "complete", "escalate"]`.
2. Implement **`current_step(state, llm_steps) -> Step`** as a **100% pure Python function** (no network, no I/O, no LLM) evaluated in **strict priority order**:

   1. **Circuit Breakers — Priority #1:**
      - **Explicit escalation:** `state.user_requested_human` (set by a typed tool or DTMF `0` — **never brittle regex on raw user text**).
      - **Implicit escalation:** `state.auth_attempts >= 2`, `state.last_tool_ok == "false"`, `llm_steps >= 5` (guards against platform pass caps), `state.consec_stt_fails >= 2`.
   2. **In-flight operations & pivots:** `state.tool_in_flight` (for `Async Agent Tools > 5s`), `state.switch_to`.
   3. **Business prerequisites in DAG order:** `not is_verified` $\rightarrow$ `not precheck_done` $\rightarrow$ `not disclosure_delivered` $\rightarrow$ `not action_done` $\rightarrow$ `complete`.

> **Terminal State Enforcement:** Once the agent enters `escalate` or `complete`, the LLM cannot reopen or rewind the workflow on its own.

---

### Step 3 — Define `STEP_TOOLS` (*Tool Masking* + *Action Allowlist*)

Map every state to the **smallest legal set of tools** (1–3 tools per step), always keeping safe exits (`request_human`, `end_session`):

- **Layer 1 — Tool Masking in `before_model_callback`:** Hide out-of-step tools (`llm_request.config.hide_tool(name)` or filter `tools=[...]`). Eliminates *Choice Entropy* and slashes out-of-order tool calls.
- **Layer 2 — Action Allowlist Gateway in `before_tool_callback`:** Even if the model tries to imitate an earlier tool call visible in conversation history, Python blocks execution before touching any backend.

---

### Step 4 — Compile `TASK_KNOW_HOW` & `build_turn_context()` *(Progressive Disclosure)*

Instead of stuffing all workflow branches into `instruction.txt`, inject only the **minimal high-signal token set** for the active step:

- **`TASK_KNOW_HOW: dict[Step, str]`**: 1–2 concise sentences (**`< 80 tokens`**) per step.
- **`build_turn_context(state, step, allowed) -> str`**: Generates a compact **`< 350 tokens`** card containing **4 exact sections**:
  1. active `step`,
  2. verified facts (with PII masked),
  3. currently exposed `allowed_tools`,
  4. active `know_how` (+ transient flags such as `tool_in_flight=True`).

**Prefix Caching Rules:**
- **Always overwrite (`=`)** `turn_context` on every pass — **never append (`+=`)**.
- Place `<turn_context>{turn_context}</turn_context>` **at the very bottom of `instruction.txt`** so the static prefix above (`<role>`, `<persona>`, `<constraints>`, `<reply_protocol>`) stays pinned in the GPU KV-Cache (`CACHE HIT`).

---

### Step 5 — Implement the 6 Mandatory Lifecycle Callbacks

In CXAS/ADK, returning **`None`** continues normal execution; returning an **object** short-circuits (*preempts*) the step deterministically.

| # | Callback / Hook | Cadence | Mandatory Responsibilities | Return $\neq$ `None` Effect |
| :-: | :--- | :--- | :--- | :--- |
| **1** | `before_agent_callback` | 1× per turn | Idempotent `_initialized` guard (0-pass ANI/profile hydration), type sanitization (`as_bool`, `as_int`), default JSON initialization, reset `llm_steps = 0`. | Short-circuits the entire turn. |
| **2** | `before_model_callback` | **Every pass**<br>*(Control Tower)* | Increment `llm_steps`, hydrate Pydantic, compute `step = current_step()`, enforce *Tool Masking* (`hide_tool`), execute **0-token preempts** (Turn-1 greeting, verbatim legal disclosures with `disable_barge_in=True`, atomic escalation `[Part.from_text, Part.from_end_session]`), overwrite `turn_context`. | **Bypasses the LLM** (`0 tokens`, `< 0.9 s`, `0` hallucinations). |
| **3** | `before_tool_callback` | Before each tool | **Action Allowlist** against `STEP_TOOLS`, **Anti-IDOR** (reject foreign account IDs), argument validation, and **idempotency / `tool_in_flight`** guard. | Blocks execution and returns a safe error dict. |
| **4** | `after_tool_callback` | After each tool | **Envelope unwrap** (`tool_response.get("result", tool_response)`), strict **Fail-Closed** check (`payload.get("ok") is True`), **Tri-State** update (`"none" \| "true" \| "false"`), capture `escalation_reason`, and prune oversized payloads. | Replaces the tool output sent to the LLM. |
| **5** | `after_model_callback` | After LLM reply | Output safety net: block silent `end_session` without spoken farewell, filter accidental PII or internal prompt leaks. | Patches the response before TTS/delivery. |
| **6** | `after_agent_callback` | 1× at end of turn | Durable state checkpointing, structured telemetry, and auditable transition logging. | *(Observability & persistence).* |

---

### Step 6 — Standardize Every Tool (*Data Facade*, Idempotency, & Async `> 5s`)

1. **Uniform *Data Facade* envelope:** Strip `> 95%` of raw backend fields before returning to conversation history:
   ```python
   {
       "ok": True,                       # Strict boolean (Fail-Closed)
       "say": "Verified summary...",     # Safe facts ready for speech
       "next_instruction": "...",        # Recommended next action
       "agent_action": "offer_booking",  # Machine-readable trace code
       "data": {"credits": 120},         # 2–4 clean fields (zero secrets)
   }
   ```
2. **Native Anti-IDOR:** Business tools **never accept free-form `account_id` / `student_id` from the LLM**; they read the verified identity directly from Python session state.
3. **Idempotency:** Side-effecting tools (payments, bookings, refunds) derive an idempotency key (`session_id + step`) to prevent duplicates on retries or barge-in.
4. **Slow backends (`> 5 s`):** Offload to an **`Async Agent Tool`** (`executionType: ASYNCHRONOUS`) with `tool_in_flight = True` and conversational comfort fillers.

---

### Step 7 — Unit-Test 100% of the Control Plane with `pytest` *(0 LLM Tokens)*

Run a fast local suite (`< 0.1 s`) before spending a single LLM eval token:

- [ ] Every legal DAG transition in `current_step()` and terminal state enforcement.
- [ ] All circuit breakers (`user_requested_human`, `auth_attempts >= 2`, `last_tool_ok == "false"`, `llm_steps >= 5`).
- [ ] Tool Masking & Anti-IDOR enforcement.
- [ ] Type edge cases (leading-zero ZIP `"02139"`, telephony SIP `"false"` / `"0"` booleans, Protobuf `float` coercion).
- [ ] Prompt budget assertions (`instruction.txt <= 800 tokens`, `turn_context < 350 tokens`).

---

## 📦 Reusable Starter Code

See the runnable, unit-tested implementation right next to this guide:
- [`../starter_template/control_plane.py`](../starter_template/control_plane.py)
- [`../starter_template/test_control_plane.py`](../starter_template/test_control_plane.py)

---

## ❌ Common Anti-Patterns vs. ✅ L400 Production Standard

| ❌ Common Anti-Pattern | ✅ L400 Standard (This Guide) |
| :--- | :--- |
| Counting retries or writing `IF/ELSE` trees in prompt prose. | Pure `current_step()` in Python + `pytest`. |
| Detecting escalation via `re.search(r"human\|agent", text)`. | Typed `request_human(reason=...)` tool + DTMF `0`. |
| Appending dynamic context (`+=`) or placing dynamic vars on Line 1. | Overwrite (`=`) `<turn_context>` (`< 350 tok`) at the **bottom** of `instruction.txt`. |
| Exposing every tool and politely asking the LLM not to call them. | `STEP_TOOLS` + `config.hide_tool()` + `before_tool_callback` allowlist. |
| Dumping 80-field raw API JSON into chat history. | *Data Facade* (`{ok, say, next_instruction, agent_action, data}` with 2–4 fields). |
| Checking `if response.get("ok"):` without unwrapping `result`. | Unwrap `tool_response.get("result", tool_response)` + `payload.get("ok") is True` (*Fail-Closed*). |
