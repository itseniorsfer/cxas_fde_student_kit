# 🎙️ Step-by-Step Guide: Local Audio Simulations in CXAS (`cxas-scrapi`)

End-to-end engineering guide for **authoring, running, and auditing local audio simulations** from your laptop or CI/CD pipeline against a deployed Google Cloud CX Agent Studio app — from YAML setup to reading `combined_report.html`.

---

## 1. Mental Model: What Runs Locally vs. in GCP?

In **Local Audio Simulations**, your laptop/CI orchestrates the test harness, while the agent, STT/TTS, and LLM judges run live on Google Cloud:

```text
[YOUR LAPTOP / CI — cxas-scrapi]                      [GOOGLE CLOUD — CES + Vertex AI]
 1. Reads evals/simulations/*.yaml
 2. Simulated caller LLM (response_guide) ──────────►  Vertex AI (gemini-3.5-flash-lite)
 3. Synthesizes caller voice + mixes PCM noise
    (--sim-user-voices + --bg-noise-file)
 4. Opens real-time audio WebSocket ────────────────►  Your App in CX Agent Studio
                                                       (STT → gemini-composite-v2 → Tools → TTS)
 5. Captures per-turn agent WAVs ◄───────────────────  Real-time TTS audio + Barge-In
    (--capture-agent-audio)                            (+ full session WAV in GCS if configured)
 6. Sends transcript + WAVs to judges ──────────────►  Vertex AI (gemini-3.1-pro-preview / flash-lite)
    (Goals, Expectations, Naturalness, Audio Analysis)
 7. Builds reports/<dir>/combined_report.html + sim_results.json
```

---

## 2. Prerequisites

1. **Python environment with `cxas-scrapi`**:
   ```bash
   uv venv .venv
   uv pip install --python .venv/bin/python cxas-scrapi
   # Optional: signal-level DSP acoustic metrics (SNR, voice-drift)
   uv pip install --python .venv/bin/python "cxas-scrapi[audio-metrics]"
   ```
2. **Active GCP ADC credentials**:
   ```bash
   gcloud auth application-default login
   ```
3. **Deployed CXAS App ID**:
   ```bash
   export GCP_PROJECT_ID="YOUR_GCP_PROJECT_ID"
   export ELF_APP_ID="YOUR_APP_ID"
   export APP_NAME="projects/$GCP_PROJECT_ID/locations/us/apps/$ELF_APP_ID"
   ```
4. **GCS Audio Recording Bucket** *(recommended for embedded `<audio>` players in `--enriched-report` and `no_long_pauses` VAD dead-air analysis)*:
   - In CX Agent Studio Console: **Settings → Logging → Evaluation Audio Recording** → `gs://YOUR_AUDIO_BUCKET`.

---

## 3. Step 1 — Author the Simulation YAML (`evals/simulations/`)

Create a YAML file under `evals/simulations/` (see [`orc_vs_elf_desk/evals/simulations/elf_audio_smoke.yaml`](../../orc_vs_elf_desk/evals/simulations/elf_audio_smoke.yaml)):

```yaml
evals:
  - name: elf_audio_auth_and_morning_booking
    tags: [P0, audio, happy_path, dial4]
    steps:
      - goal: Verify learner STU-0042 with ZIP 02139, check lab credits, and book a Morning FDE mentoring session
        success_criteria: Agent verifies STU-0042 preserving ZIP 02139, reports 120 lab credits, delivers recording disclosure, and confirms a Morning booking in local EST time
        response_guide: >
          You are learner Lyra Starleaf calling to check your lab credits and book
          an FDE mentoring session. Say: "Hi, I want to check my lab credits and book
          a morning mentoring session." When asked to verify, provide student ID
          S-T-U dash zero zero four two (STU-0042) and postal code zero two one three
          nine (02139). Confirm the Morning slot after hearing the disclosure.
        max_turns: 14
    expectations:
      - "The agent must verify the caller using student ID STU-0042 and postal code 02139"
      - "The agent must report that the learner has 120 lab credits remaining"
      - "The agent must state the recording policy disclosure before confirming the booking"
      - "The agent must confirm the Morning FDE mentoring session in local Eastern time (10:00 AM EST), not raw UTC"
    session_parameters: {}
```

### Audio YAML Best Practices
- **Add +4 to +6 extra `max_turns`** compared to text evals (accounts for barge-ins and STT clarifications).
- **Spell out IDs & digits phonetically** in `response_guide` (e.g. `S-T-U dash zero zero four two (STU-0042)`) so the simulated caller TTS speaks them cleanly.
- **Write behavioral `expectations`** (never internal function names).
- **Keep `session_parameters: {}`** for callback-derived variables (`is_verified`, `turn_context`, etc.).

---

## 4. Step 2 — Validate Locally with Zero GCP Spend (`--dry-run`)

```bash
mkdir -p reports/audio_eval_elf

cxas evals report \
  --dry-run \
  --app-name "$APP_NAME" \
  --simulation-dir evals/simulations \
  --modality audio \
  --output-dir reports/audio_eval_elf
```

> Always run `mkdir -p` first — `--output-dir` must already exist on disk.

---

## 5. Step 3 — Run Live Audio Simulations with Noise & Multimodal Grading

```bash
mkdir -p reports/audio_eval_elf

cxas evals report \
  --run \
  --app-name "$APP_NAME" \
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

*(When `evaluationAudioRecordingConfig.gcsBucket` is enabled on your app, add `--enriched-report --recordings-bucket gs://YOUR_AUDIO_BUCKET` to embed turn-by-turn audio players and VAD dead-air timelines in `combined_report_enriched.html`.)*

### Key CLI Flags Reference

| Flag | Purpose |
| :--- | :--- |
| `--modality audio` | Runs live STT → Agent → TTS over WebSockets instead of text. |
| `--bg-noise-file <preset\|wav>` | Mixes background noise into caller audio. **13 built-in presets:** `white`, `pink`, `brown`, `cafe`, `call_center`, `traffic`, `cross_talk`, `baby_crying`, `kids_noise`, `dog_barking`, `tv_radio`, `kitchen`, `wind`. |
| `--bg-noise-level LOW\|MEDIUM\|HIGH` | Noise intensity (or precise SNR via `--bg-noise-snr <dB>`). |
| `--burst-noise-files <wav>` | Injects sudden burst noises during the call. |
| `--sim-user-voices <v1,v2>` | Google Cloud TTS caller voices (e.g. `en-US-Journey-D,es-US-Journey-F`). |
| `--audio-analysis` | Enables Gemini multimodal audio checks + **Audio Analysis** report tab. |
| `--naturalness` | Grades voice naturalness on a `1–5` scale (*Robotic → Transitional → Human-like*). |
| `--capture-agent-audio` | Records per-turn WAVs locally in `/tmp` to feed multimodal judges. |
| `--skip-playback-wait` | Skips real-time playback wait between turns for faster runs. |
| `--single-bidi-stream` | Keeps one persistent bidirectional WebSocket open per simulation. |
| `--runs N` / `--min-run-passes K` | k-of-N majority voting across repeated runs. |
| `--min-pass-rate 0.9` | Exits with code `1` in CI/CD if pass rate drops below threshold. |

---

## 6. Step 4 — Open & Audit the HTML Report

Generated files inside `reports/audio_eval_elf/`:
- `combined_report.html` *(and `combined_report_enriched.html` with `--enriched-report`)*
- `sim_results.json` *(full machine-readable transcripts, tool traces, and judge rationales)*
- `sim_cases.yaml` *(snapshot of executed scenarios)*

```bash
# macOS / Linux / Windows
open reports/audio_eval_elf/combined_report.html      # macOS
xdg-open reports/audio_eval_elf/combined_report.html  # Linux
start reports\audio_eval_elf\combined_report.html     # Windows
```

### What to Audit in the Report
1. **Overview Tab:** Pass/fail rate, goals (`1/1`), expectations (`k/k`), turn count, latency.
2. **Simulations Tab:** Exact STT transcript under noise, agent replies, tool calls, barge-in events, and per-expectation rationales.
3. **Naturalness (`1.0–5.0`):** Prosody, pacing, and conversational fluidity graded directly from audio.
4. **Audio Analysis Tab (5 Multimodal Checks):**
   - `agent_voice_consistency` — confirms zero speaker/timbre drift across turns.
   - `agent_cutoff` — catches abruptly truncated sentences.
   - `agent_looping` — catches spoken repetitions or loops.
   - `agent_having_trouble` — catches vocal signs of confusion or failure.
   - `no_long_pauses` — detects dead air using full session audio in GCS.

---

## 7. Step 5 — Closing the Quality Flywheel (Real `ElfDesk` Case Study)

| Scenario | Functional (`goals` / `expectations`) | Naturalness | Actionable Root Cause |
| :--- | :---: | :---: | :--- |
| `elf_audio_public_cxas_faq` *(0 tools)* | **PASS (1/1 · 3/3)** | **`3.73 / 5`** | Solid baseline; missing `global_instruction.txt` (`CV216`) and prebuilt `Chirp3-HD` voice (`CV204`). |
| `elf_audio_auth_and_morning_booking` *(3 tools)* | **PASS (1/1 · 4/4)** | **`2.75 / 5`** | 100% accurate under `call_center` noise, but naturalness dropped ~1 point due to dead air across 3 tool calls missing `T014` pacing phrases. |

---

## 8. Quick Troubleshooting

| Issue | Root Cause | Fix |
| :--- | :--- | :--- |
| `ValueError: reports/... is not a directory` | Output folder doesn't exist yet | Run `mkdir -p reports/audio_eval_elf` first. |
| `no_long_pauses: SKIP` | No full-session GCS recording available | Enable `evaluationAudioRecordingConfig.gcsBucket` on the app and pass `--enriched-report --recordings-bucket gs://...`. |
| `install cxas-scrapi[audio-metrics]` warning | Optional DSP packages missing | Run `pip install "cxas-scrapi[audio-metrics]"` (multimodal Gemini checks still run without it). |
| `429 RESOURCE_EXHAUSTED` | Quota limits on parallel runs | Use `--runs 1 --sim-parallel 1` and `--filter-names <case>`. |

---

## 9. How to Generate a Multi-Report Comparison Suite (Text vs. Call Center vs. Traffic)

To properly benchmark an agent, generate **3 separate HTML reports** into separate folders so you can open them side-by-side in browser tabs:

```bash
cd orc_vs_elf_desk

# Report 1 — Fast Text Baseline (Goldens + Simulations)
mkdir -p reports/text_eval_elf
cxas evals report --run \
  --app-name "$APP_NAME" \
  --simulation-dir evals/simulations \
  --modality text \
  --runs 1 --sim-parallel 1 \
  --output-dir reports/text_eval_elf

# Report 2 — Audio with Call Center Noise (LOW) + Naturalness & Audio Analysis
mkdir -p reports/audio_eval_elf
cxas evals report --run \
  --app-name "$APP_NAME" \
  --simulation-dir evals/simulations \
  --filter-tags audio \
  --modality audio \
  --bg-noise-file call_center --bg-noise-level LOW \
  --sim-user-voices en-US-Journey-D \
  --audio-analysis --naturalness --capture-agent-audio --skip-playback-wait \
  --runs 1 --sim-parallel 1 \
  --output-dir reports/audio_eval_elf

# Report 3 — Audio with Heavy Traffic Noise (MEDIUM) + Enriched HTML Report (GCS recordings)
mkdir -p reports/audio_eval_elf_traffic
cxas evals report --run \
  --app-name "$APP_NAME" \
  --simulation-dir evals/simulations \
  --filter-tags audio \
  --modality audio \
  --bg-noise-file traffic --bg-noise-level MEDIUM \
  --sim-user-voices en-US-Journey-F \
  --audio-analysis --naturalness --capture-agent-audio \
  --enriched-report --recordings-bucket gs://YOUR_EVAL_AUDIO_BUCKET \
  --skip-playback-wait --runs 1 --sim-parallel 1 \
  --output-dir reports/audio_eval_elf_traffic

# Open all 3 reports side-by-side (macOS)
open reports/text_eval_elf/combined_report.html \
     reports/audio_eval_elf/combined_report.html \
     reports/audio_eval_elf_traffic/combined_report.html
```

> **Want to inspect real reports without spending GCP quota?** Open all **6 sanitized sample reports** included in [`orc_vs_elf_desk/sample_reports/`](../../orc_vs_elf_desk/sample_reports/):
> - `01_text_goldens_and_sims_report.html`
> - `02_audio_call_center_low_report.html`
> - `03_audio_traffic_medium_report.html`
> - `04_audio_traffic_medium_enriched_report.html`
> - `05_supervisor_demo_text_report.html` *(Supervisor Guardrails Trigger Demo — Text)*
> - `06_supervisor_demo_audio_report.html` *(Supervisor Guardrails Trigger Demo — Audio `BidiRunSession`)*

---

## 10. Handling Hallucination False Positives on Prompt-Embedded Lore

In Google Cloud CES, the built-in hallucination autorater checks agent statements strictly against **Tool outputs and Data Stores** — **not** against creative lore or static FAQs written inside `instruction.txt`.  
If your agent answers static prompt knowledge (like the *Elves & Dark Towers* legend) without calling a tool, CES may flag a **false positive hallucination**.

Fix this via `EvaluationMetricsThresholds` (either in `app.json` or via `scripts/setup_console_evals.py --disable-hallucination`):
- `hallucination_metric_behavior = DISABLED`
- `golden_hallucination_metric_behavior = DISABLED`
- `scenario_hallucination_metric_behavior = DISABLED`

*(Keep hallucination checks `ENABLED` for production RAG / Data Store / transactional agents where every factual claim must come from tools).*

---

## 11. Console vs. CLI Feature Map + One-Click Console Bootstrap

### What Lives in CX Agent Studio Console vs. `cxas-scrapi` CLI

| Capability | CX Agent Studio Console UI | `cxas evals report` CLI |
| :--- | :--- | :--- |
| Audio Channel (`AUDIO`) & GCS Recording | **Settings → Logging** + **Run → Audio** | `--modality audio` + `--recordings-bucket` |
| Caller Voice & Background Noise | **Evaluations → Personas → Speech Config** (`CALL_CENTER`, `TRAFFIC`, `KIDS_NOISE`, `CAFE`) | `--sim-user-voices`, `--bg-noise-file` (13 presets), `--bg-noise-level`, `--bg-noise-snr`, `--burst-noise-files` |
| Golden Rigidity vs. Flexibility | `ComparisonType`: **`EQUALS`** (strict), **`CONTAINS`** (keyword), **`SEMANTIC_SIMILARITY`** (LLM judge) | `evals/goldens/*.yaml` + `$matchType: "regex"` in `tool_tests` / `pytest` |
| Simulation Expectations | **`EvaluationExpectation` (`llm_criteria`)** + `TASK_SATISFIED` + `USER_GOAL_SATISFIED` | `expectations:` list in YAML |
| Naturalness (`1–5`) & Multimodal Audio Audit | Not native in Console UI | `--naturalness`, `--audio-analysis`, `--capture-agent-audio`, `--enriched-report` |

### Bootstrap Everything in Your GCP Console in One Command
Run [`orc_vs_elf_desk/scripts/setup_console_evals.py`](../../orc_vs_elf_desk/scripts/setup_console_evals.py) to create all **3 contrasting Personas** (`Calm & Methodical / CALL_CENTER`, `Impatient Executive / TRAFFIC`, `Curious & Distracted / KIDS_NOISE`), attach real **`EvaluationExpectation`** objects to both audio simulations, disable lore hallucination false positives, and create all **3 comparison Goldens** (`EQUALS`, `CONTAINS`, `SEMANTIC_SIMILARITY`) inside **`ElfDesk Golden Legend Set`**:

```bash
cd orc_vs_elf_desk
python3 scripts/setup_console_evals.py \
  --app-name projects/YOUR_GCP_PROJECT_ID/locations/us/apps/YOUR_ELF_APP_ID \
  --bucket gs://YOUR_EVAL_AUDIO_BUCKET \
  --disable-hallucination
```

---

## 12. Next Steps: Runtime Supervisors & Composite v2 Voice Optimizer
- **Protect Live Audio & Tool Calls in Production:** Follow [`audio_supervisors_and_guardrails_guide.md`](./audio_supervisors_and_guardrails_guide.md) to activate the 6 native `Guardrail.Supervisor` detectors (`NON_BLOCKING` *Out-of-Band Bystander* vs. `BLOCKING`) and run `evals/simulations_supervisors/elf_supervisor_trigger_demo.yaml`.
- **Optimize Voice Naturalness & Tags (`cxas-scrapi 1.11.0`):** Follow [`composite_voice_optimizer_guide.md`](./composite_voice_optimizer_guide.md) (`CV201–CV218`, Chirp 3 HD `Aoede` / custom voices `NO_INSTRUCTION`, English angle-bracket tags, `T014` pacing).
