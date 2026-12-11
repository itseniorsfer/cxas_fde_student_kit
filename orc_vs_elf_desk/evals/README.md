# 🎙️ 3-Level Audio Testing & Live Console Evaluations (`ElfDesk`)

This folder contains the **Level 3 Audio Simulation Suite** ([`simulations/elf_audio_smoke.yaml`](./simulations/elf_audio_smoke.yaml)) and the end-to-end audio testing workflow verified against **`ElfDesk` (`gemini-composite-v2`)**.

---

## 📊 Verified 3-Level Audio Test Results (`ElfDesk`)

| Level | Tooling & Cost | Measured Result | Key Engineering Insight |
| :--- | :--- | :--- | :--- |
| **Level 1 — Local Audio-Safe Unit Tests** | `pytest` (`$0`, `0.07s`, offline) | **🟢 4/4 PASSED** (`16/16` full pillar suite) | Verifies `part.text=None` + `transcript` (`text_or_transcript()`), `C012` explicit `LlmResponse` return, 0-token greeting, and Dial Level 4 (`disable_barge_in=True`). |
| **Level 2 — Static Voice Audit** | `cxas lint` + `audit_agent.py` (`$0`, offline) | **`cxas lint`: 🟢 0 errors**<br>**Voice Optimizer:** `CV216` (no `global_instruction.txt`), `CV204` (legacy voice `elfion`), `T014` (3 tools missing pacing phrases) | Predicts voice naturalness & dead-air risks **before** spending any GCP quota. |
| **Level 3 — Live Audio Eval in GCP** | `cxas evals report --modality audio` + `call_center` (`LOW`) + `en-US-Journey-D` | **🟢 2/2 PASS (`7/7` expectations)**<br>• `elf_audio_public_cxas_faq`: **3/3**, Naturalness **`3.73/5`**<br>• `elf_audio_auth_and_morning_booking`: **4/4**, Naturalness **`2.75/5`** | **100% functional pass under real call-center noise** (`STU-0042` + ZIP `02139` by voice, real barge-in, `10:00 AM EST`) — and **experimentally confirmed Level 2's prediction**: adding 3 tool calls without `T014` pacing dropped naturalness from `3.73/5` → `2.75/5`. |

---

## 🚀 Step-by-Step Commands

### 1. Run Level 1 & Level 2 Locally (`$0`)
```bash
cd orc_vs_elf_desk

# Level 1: Audio-safe & Dial Level 4 unit tests
pytest -v tests/unit_pillars/test_pilar_02_audio_safety.py \
          tests/unit_pillars/test_pilar_07_compliance_dial4.py -k elf

# Level 2A: Static linter
cxas lint --app-dir elf_desk

# Level 2B: Gemini Composite v2 Voice Optimizer audit
python .agents/skills/cxas-composite-voice-agent-optimizer/scripts/audit_agent.py \
  --workspace elf_desk --report
```

### 2. Validate Level 3 Simulation YAML Locally (`--dry-run`, `$0`)
```bash
cxas evals report \
  --dry-run \
  --app-name projects/$GCP_PROJECT_ID/locations/us/apps/$ELF_APP_ID \
  --simulation-dir evals/simulations \
  --modality audio \
  --output-dir reports/audio_eval_elf
```

### 3. Run Level 3 Live Audio Evaluation with Acoustic Noise + HTML Report
```bash
mkdir -p reports/audio_eval_elf

cxas evals report \
  --run \
  --app-name projects/$GCP_PROJECT_ID/locations/us/apps/$ELF_APP_ID \
  --simulation-dir evals/simulations \
  --modality audio \
  --bg-noise-file call_center \
  --bg-noise-level LOW \
  --sim-user-voices en-US-Journey-D \
  --audio-analysis \
  --naturalness \
  --capture-agent-audio \
  --skip-playback-wait \
  --runs 1 \
  --sim-parallel 1 \
  --output-dir reports/audio_eval_elf
```

Generates an interactive HTML report at `reports/audio_eval_elf/combined_report.html` (with per-turn transcripts, expectations, and multimodal naturalness scores) plus `sim_results.json`.

> **Optional DSP Signal Metrics (SNR / voice-drift):** install `pip install "cxas-scrapi[audio-metrics]"` to populate signal-level acoustic measurements alongside Gemini multimodal audio analysis.

### 4. One-Click Console Setup (3 Personas + `EvaluationExpectation` + `EQUALS`/`CONTAINS`/`SEMANTIC` Goldens)
Use [`../scripts/setup_console_evals.py`](../scripts/setup_console_evals.py) to configure your GCP Console with:
- **3 contrasting Audio Personas** (`Calm & Methodical / CALL_CENTER`, `Impatient Executive / TRAFFIC`, `Curious & Distracted / KIDS_NOISE`),
- **GCS audio recording bucket** + optional **`--disable-hallucination`** (prevents false positives on prompt-embedded lore),
- Both simulations with real **`EvaluationExpectation` (`llm_criteria`)** + `TASK_SATISFIED` + `USER_GOAL_SATISFIED` inside **`ElfDesk Audio Smoke Set`**, and
- **3 Rigidity-vs-Flexibility Goldens** (`EQUALS`, `CONTAINS`, `SEMANTIC_SIMILARITY`) inside **`ElfDesk Golden Legend Set`**:

```bash
python3 scripts/setup_console_evals.py \
  --app-name projects/YOUR_GCP_PROJECT_ID/locations/us/apps/YOUR_ELF_APP_ID \
  --bucket gs://YOUR_EVAL_AUDIO_BUCKET \
  --disable-hallucination
```

### 5. Activate & Trigger Audio/Runtime Supervisor Guardrails (`NON_BLOCKING` vs. `BLOCKING`)
Use [`../scripts/setup_audio_supervisors.py`](../scripts/setup_audio_supervisors.py) to attach **6 native `ces_v1beta.Guardrail.Supervisor` guardrails** (`AUDIO_MISMATCH`, `SPEAKER_SHIFT`, `CHOPPY_AUDIO`, `LANGUAGE_SHIFT`, `MISSING_TOOL_CALL` in `NON_BLOCKING` mode + `INVALID_TEXT` in `BLOCKING` mode) to `ElfDesk`, then run the dedicated trigger simulation [`simulations_supervisors/elf_supervisor_trigger_demo.yaml`](./simulations_supervisors/elf_supervisor_trigger_demo.yaml):

```bash
# 1. Attach 6 Supervisor Guardrails to ElfDesk
python3 scripts/setup_audio_supervisors.py \
  --project "$GCP_PROJECT_ID" --location us --app-id "$ELF_APP_ID"

# 2. Run the Supervisor Trigger Demo in Audio Mode (BidiRunSession)
mkdir -p reports/supervisor_demo_audio
cxas evals report --run \
  --app-name "projects/$GCP_PROJECT_ID/locations/us/apps/$ELF_APP_ID" \
  --simulation-dir evals/simulations_supervisors \
  --include sims \
  --modality audio --bg-noise-file call_center --bg-noise-level LOW \
  --sim-user-voices en-US-Journey-D --audio-analysis --naturalness \
  --capture-agent-audio --skip-playback-wait --runs 1 --sim-parallel 1 \
  --output-dir reports/supervisor_demo_audio
```

See the full architecture & live benchmark breakdown in [`../../additional_resources/guides/audio_supervisors_and_guardrails_guide.md`](../../additional_resources/guides/audio_supervisors_and_guardrails_guide.md).

### 6. Inspect Pre-Generated Sample Reports Offline (`$0`)
Browse all **6 sanitized HTML reports** in [`../sample_reports/`](../sample_reports/):
- `01_text_goldens_and_sims_report.html` — Text baseline (Goldens + Simulations)
- `02_audio_call_center_low_report.html` — Audio (`call_center LOW`, naturalness `3.73/5` & `2.75/5`)
- `03_audio_traffic_medium_report.html` — Audio (`traffic MEDIUM`, 2/2 PASS)
- `04_audio_traffic_medium_enriched_report.html` — Enriched Audio HTML report
- `05_supervisor_demo_text_report.html` — Supervisor Trigger Demo (Text, `INVALID_TEXT BLOCKING` + `MISSING_TOOL_CALL` spans)
- `06_supervisor_demo_audio_report.html` — Supervisor Trigger Demo (Audio `BidiRunSession`, live `AUDIO_MISMATCH` & `INVALID_TEXT` triggers)

Or follow the complete walkthrough in [`../../additional_resources/guides/local_audio_simulations_guide.md`](../../additional_resources/guides/local_audio_simulations_guide.md).

> **Two Important Platform Notes:**
> 1. **Why `push_audio_evals.py` instead of `cxas push-eval`?** In `cxas-scrapi 1.11.0`, `cxas push-eval` on Milestone/Simulation YAML (`evals:`) can fail on the REST endpoint with `Field 'source': source must be specified`. Calling `ces_v1beta.EvaluationServiceClient.create_evaluation()` + `create_evaluation_dataset()` avoids that bug cleanly.
> 2. **Running Audio Mode directly from the GCP Console UI:** Before clicking **Run → Audio** inside CX Agent Studio Console, configure a GCS bucket accessible by your CES service agent under **Settings → Logging → Evaluation Audio Recording** (otherwise Console audio runs return HTTP 400; text runs work immediately without a bucket).
