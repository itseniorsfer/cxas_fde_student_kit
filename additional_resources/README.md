# 📚 Additional Resources

Curated engineering guides, reusable starter code, and reference materials to complement the hands-on labs.

## 📑 Contents

| Resource | Type | Description |
| :--- | :---: | :--- |
| [`guides/control_plane_practical_guide.md`](./guides/control_plane_practical_guide.md) | 📘 Practical Guide | **Standard 7-Step Operating Procedure (SOP)** for designing deterministic agent Control Planes (*Harness & Context Engineering*): `StateSchema`, `current_step()`, `STEP_TOOLS`, `TASK_KNOW_HOW`, `build_turn_context()`, and the **6 mandatory lifecycle callbacks**. |
| [`starter_template/control_plane.py`](./starter_template/control_plane.py) | 🧩 Python Template | Drop-in, framework-agnostic Control Plane skeleton (`Pydantic v2` + pure FSM + Tool Masking + Prefix-Cache-safe `turn_context`). |
| [`starter_template/test_control_plane.py`](./starter_template/test_control_plane.py) | ✅ Unit Test Suite | Ready-to-run `pytest` suite verifying DAG transitions, explicit/implicit circuit breakers, SIP boolean coercion, and terminal state enforcement. |

## 🧪 Verify the Starter Template Locally

```bash
pytest -q additional_resources/starter_template/
```
