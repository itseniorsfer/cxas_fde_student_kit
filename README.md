# 🚀 CX Agent Studio (L400) — Student Companion Kit

Welcome to the official student companion repository for building **production-grade, deterministic voice and chat AI agents** on **Google Cloud CX Agent Studio (CXAS)**, **Google ADK**, and modern **Harness & Context Engineering** architectures.

Everything in this repository is **100% open, runnable locally with `pytest` (zero GCP quota required for local verification)**, and ready to deploy to your own Google Cloud project.

---

## 📂 Repository Map

| Directory | What's Inside | Start Here |
| :--- | :--- | :--- |
| **`orc_vs_elf_desk/`** | ⚔️ **Showdown Lab (`OrcDesk` vs. `ElfDesk`)** — Side-by-side comparison of an anti-pattern multi-agent app (`4` noisy agents, `75` flat Protobuf variables, regex `C005`, secret leaks, hallucinated `0 credits`) vs. an **L400 production app** (`1` surgical agent, `5` variables + Pydantic v2 JSON container, `config.hide_tool()`, Dial Level 4 disclosure, Anti-IDOR Data Facade, Fail-Closed Tri-State). | [`orc_vs_elf_desk/README.md`](./orc_vs_elf_desk/README.md)<br>[`TALE_OF_TWO_DESKS.md`](./orc_vs_elf_desk/TALE_OF_TWO_DESKS.md) |
| **`additional_resources/`** | 📚 **Additional Resources** — Practical English engineering guides (**Control Plane 7-Step SOP**, **Composite v2 Voice Optimizer `1.11.0` (`CV201–CV218`)**, **Audio & Runtime Supervisors & Guardrails (`NON_BLOCKING` vs. `BLOCKING`)**, **94 `cxas lint` Rules**, **Local Audio Simulations**) plus reusable `control_plane.py` + `pytest` starter template. | [`additional_resources/README.md`](./additional_resources/README.md) |

---

## ⚡ 60-Second Local Quickstart (No GCP Project Required)

```bash
# 1. Install dependencies (Python 3.10+)
pip install pydantic pytest

# 2. Run the OrcDesk vs. ElfDesk deterministic showdown tests (9/9 tests, < 0.1s)
pytest -q orc_vs_elf_desk/

# 3. Run the Control Plane starter template tests
pytest -q additional_resources/starter_template/

# 4. Run the full local Battle Scorecard (static audit + 5,000x Pydantic v2 benchmark + pytest)
python3 orc_vs_elf_desk/scripts/run_showdown.py
```

---

## ☁️ Optional: Deploying to Your Own Google Cloud Project

If you have the `cxas` CLI (`cxas-scrapi`) installed and authenticated (`gcloud auth application-default login`):

```bash
export GCP_PROJECT_ID="YOUR_GCP_PROJECT_ID"

cd orc_vs_elf_desk
cxas lint --app-dir elf_desk
cxas push --app-dir elf_desk --project-id "$GCP_PROJECT_ID" --location us --display-name "ElfDesk - Silverwood L400"
cxas push --app-dir orc_desk --project-id "$GCP_PROJECT_ID" --location us --display-name "OrcDesk - Ashlands Chaos"
```

---

## 🧭 Core Engineering Principles Demonstrated Here

1. **"The Model Talks. Code Decides."** — Use the LLM for unstructured human language; keep state machines (`current_step()`), retry counters, Anti-IDOR checks, and circuit breakers in deterministic Python.
2. **Harness & Context Engineering** — Treat the context window as a finite budget (`< 350 tokens` in `<turn_context>`, `< 800 tokens` in `instruction.txt`, `> 95%` payload reduction via *Data Facade*).
3. **Fail-Closed by Construction** — Unwrap platform envelopes (`result`), validate `ok is True`, and short-circuit escalations in `before_model_callback` (`0 LLM tokens`, `< 0.9 s`) before the model can hallucinate.
