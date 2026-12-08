# 📚 Additional Resources

Curated engineering guides, reusable starter code, and reference materials to complement the hands-on labs.

## 📑 Contents

| Resource | Type | Description |
| :--- | :---: | :--- |
| [`guides/control_plane_practical_guide.md`](./guides/control_plane_practical_guide.md) | 📘 Practical Guide | **Standard 7-Step Operating Procedure (SOP)** for designing deterministic agent Control Planes (*Harness & Context Engineering*): `StateSchema`, `current_step()`, `STEP_TOOLS`, `TASK_KNOW_HOW`, `build_turn_context()`, and the **6 mandatory lifecycle callbacks**. |
| [`guides/composite_voice_optimizer_guide.md`](./guides/composite_voice_optimizer_guide.md) | 🎙️ Voice Guide | **Complete `cxas-composite-voice-agent-optimizer` Reference:** all 7 automated codes (`A007–T014`) + 23-item checklist, verbatim `SKILL.md`, side-by-side `ElfDesk` vs. `OrcDesk` live audit artifacts, and critical `gemini-composite-v2` production warnings. |
| [`guides/cxas_lint_rules_reference.md`](./guides/cxas_lint_rules_reference.md) | 🔎 Linter Reference | **Complete `cxas lint` Rules Catalog (`cxas-scrapi 1.11.0`):** all **94 unique deterministic rules** (`61 ERROR`, `28 WARNING`, `5 INFO`) across Config, Callbacks, Instructions, Tools, Structure, Schema, Variables, and Evals, plus CLI cheat sheet and `cxaslint.yaml` customization. |
| [`guides/local_audio_simulations_guide.md`](./guides/local_audio_simulations_guide.md) | 🎧 Audio Evals Guide | **Step-by-Step Local Audio Simulations Guide (`cxas evals report --modality audio`):** local vs. GCP architecture, YAML authoring, `--dry-run`, 13 acoustic noise presets, multimodal `naturalness` & `audio-analysis`, reading `combined_report.html`, and troubleshooting. |
| [`starter_template/control_plane.py`](./starter_template/control_plane.py) | 🧩 Python Template | Drop-in, framework-agnostic Control Plane skeleton (`Pydantic v2` + pure FSM + Tool Masking + Prefix-Cache-safe `turn_context`). |
| [`starter_template/test_control_plane.py`](./starter_template/test_control_plane.py) | ✅ Unit Test Suite | Ready-to-run `pytest` suite verifying DAG transitions, explicit/implicit circuit breakers, SIP boolean coercion, and terminal state enforcement. |

## 🧪 Verify the Starter Template Locally

```bash
pytest -q additional_resources/starter_template/
```
