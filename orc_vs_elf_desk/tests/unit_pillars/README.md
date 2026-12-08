# 🧪 The 7 Must-Do Unit Testing Pillars (`OrcDesk` vs. `ElfDesk`)

Simple, zero-token (`$0` / `< 0.1s`) `pytest` examples demonstrating the **7 mandatory deterministic contracts** every production CXAS agent must pass before deployment.

Each file tests **the exact same production contract** against both `orc_desk` (🔴 `FAILED`) and `elf_desk` (🟢 `PASSED`):

| File | Pillar | What It Tests |
| :--- | :--- | :--- |
| [`test_pilar_01_state_contracts.py`](./test_pilar_01_state_contracts.py) | **1. State Contracts & Types** | Preserving leading-zero ZIP (`'02139'`), avoiding 75-var bloat (`<= 15`), and coercing SIP string `"false"` to `False`. |
| [`test_pilar_02_audio_safety.py`](./test_pilar_02_audio_safety.py) | **2. Audio-Safety & Sandbox** | No brittle `C005` keyword regex; voice-only turns (`part.text=None`, `part.transcript`) and explicit `LlmResponse` return (`C012`). |
| [`test_pilar_03_hardware_masking.py`](./test_pilar_03_hardware_masking.py) | **3. Hardware Tool Masking** | `config.hide_tool()` hides `check_lab_status` and `book_fde_session` pre-auth and unlocks them only at the right FSM step. |
| [`test_pilar_04_before_tool_security.py`](./test_pilar_04_before_tool_security.py) | **4. `before_tool` Security** | `AUTH_REQUIRED`, **Anti-IDOR** (`STU-0042` requesting `STU-9999` → `IDOR_BLOCKED`), and `DISCLOSURE_REQUIRED`. |
| [`test_pilar_05_data_facade_pii.py`](./test_pilar_05_data_facade_pii.py) | **5. Data Facade & Timezone** | Compact tool output (`<= 10` fields), zero leaked secrets (`warlord_admin_bypass_token`), and `ZoneInfo` local time instead of raw UTC. |
| [`test_pilar_06_chaos_fail_closed.py`](./test_pilar_06_chaos_fail_closed.py) | **6. Chaos & Fail-Closed** | Unwrapping CES `{"result": ...}` envelope on `LAB-503` → `Part.from_end_session(escalated=True)`; `LAB-NULL` never hallucinates `0 credits`. |
| [`test_pilar_07_compliance_dial4.py`](./test_pilar_07_compliance_dial4.py) | **7. Compliance & Dial 4** | Deterministic 0-token Turn-1 greeting and mandatory verbatim disclosure with `disable_barge_in=True`. |

## 🚀 Run in Class

```bash
cd orc_vs_elf_desk

# Run ONE pillar side by side (Orc RED vs Elf GREEN)
pytest -v tests/unit_pillars/test_pilar_04_before_tool_security.py

# Run ALL 7 pillars against OrcDesk -> 🔴 16 FAILED (NO-GO)
pytest -v tests/unit_pillars/ -k orc --tb=line

# Run ALL 7 pillars against ElfDesk -> 🟢 16 PASSED (READY)
pytest -v tests/unit_pillars/ -k elf
```
