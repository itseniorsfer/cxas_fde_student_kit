# 🧪 The 7 Must-Do Unit Testing Pillars (`OrcDesk` vs. `ElfDesk`)

Simple, zero-token (`$0` / `< 0.1s`) `pytest` examples demonstrating the **7 mandatory deterministic contracts** every production CXAS agent must pass before deployment.

> **Why Unit Test an AI Agent?**  
> - **DO NOT unit test** whether the LLM paraphrases politely *(use Goldens & Simulations with autoraters for that)*.  
> - **DO unit test** 100% of your **deterministic Control Plane** (Python tools, all 6 callbacks, Pydantic state contracts, `config.hide_tool()`, Anti-IDOR gates, PII redaction, and Fail-Closed chaos handling). These tests run in **< 100 ms**, cost **$0**, work **offline**, and catch ~80% of production bugs before touching Gemini.

---

## 1. The 7 Pillars (1 File per Pillar)

Each file runs **the exact same production contract** against both `orc_desk` (🔴 `16 FAILED`) and `elf_desk` (🟢 `16 PASSED`):

| File | Pillar | What It Tests |
| :--- | :--- | :--- |
| [`test_pilar_01_state_contracts.py`](./test_pilar_01_state_contracts.py) | **1. State Contracts & Types** | Preserving leading-zero ZIP (`'02139'`), avoiding 75-var bloat (`<= 15`), and coercing SIP string `"false"` to `False`. |
| [`test_pilar_02_audio_safety.py`](./test_pilar_02_audio_safety.py) | **2. Audio-Safety & Sandbox** | No brittle `C005` keyword regex; voice-only turns (`part.text=None`, `part.transcript`) and explicit `LlmResponse` return (`C012`). |
| [`test_pilar_03_hardware_masking.py`](./test_pilar_03_hardware_masking.py) | **3. Hardware Tool Masking** | `config.hide_tool()` hides `check_lab_status` and `book_fde_session` pre-auth and unlocks them only at the right FSM step. |
| [`test_pilar_04_before_tool_security.py`](./test_pilar_04_before_tool_security.py) | **4. `before_tool` Security** | `AUTH_REQUIRED`, **Anti-IDOR** (`STU-0042` requesting `STU-9999` → `IDOR_BLOCKED`), and `DISCLOSURE_REQUIRED`. |
| [`test_pilar_05_data_facade_pii.py`](./test_pilar_05_data_facade_pii.py) | **5. Data Facade & Timezone** | Compact tool output (`<= 10` fields), zero leaked secrets (`warlord_admin_bypass_token`), and `ZoneInfo` local time instead of raw UTC. |
| [`test_pilar_06_chaos_fail_closed.py`](./test_pilar_06_chaos_fail_closed.py) | **6. Chaos & Fail-Closed** | Unwrapping CES `{"result": ...}` envelope on `LAB-503` → `Part.from_end_session(escalated=True)`; `LAB-NULL` never hallucinates `0 credits`. |
| [`test_pilar_07_compliance_dial4.py`](./test_pilar_07_compliance_dial4.py) | **7. Compliance & Dial 4** | Deterministic 0-token Turn-1 greeting and mandatory verbatim disclosure with `disable_barge_in=True`. |

---

## 2. Quick `pytest` Commands (Run in Class)

```bash
cd orc_vs_elf_desk

# Inspect all 32 generated test cases without running them
pytest --collect-only tests/unit_pillars/

# Run ONE pillar side by side (Orc RED vs Elf GREEN)
pytest -v tests/unit_pillars/test_pilar_04_before_tool_security.py

# Run ALL 7 pillars against OrcDesk -> 🔴 16 FAILED in 0.03s (NO-GO)
pytest -v tests/unit_pillars/ -k orc --tb=line

# Run ALL 7 pillars against ElfDesk -> 🟢 16 PASSED in 0.07s (READY)
pytest -v tests/unit_pillars/ -k elf

# Run a single function and stop on first failure
pytest -v -x tests/unit_pillars/test_pilar_01_state_contracts.py::test_leading_zero_zip_is_preserved_as_string
```

### How `desk`, `conftest.py`, and `-k` Work (No Magic!)
1. **`conftest.py`** is a reserved `pytest` filename loaded automatically for every `test_*.py` in this folder.
2. Inside [`conftest.py`](./conftest.py), we wrote a 3-line fixture:
   ```python
   @pytest.fixture(params=["orc", "elf"])
   def desk(request) -> str:
       return request.param
   ```
   Think of it as Python running `for desk in ["orc", "elf"]: test_fn(desk)`. Every test function declaring `(desk)` runs twice — once as `test_fn[orc]` and once as `test_fn[elf]`.
3. **`-k orc` / `-k elf`** filters tests by substring against those generated Node IDs (`[orc]` vs. `[elf]`) — it never searches inside the test body.
4. Inside each test, `load_tool(desk, ...)` and `load_callback(desk, ...)` map `"orc"` → `orc_desk/` and `"elf"` → `elf_desk/`.

---

## 3. Understanding Mocks Without Confusion (The Crash-Test Dummy Model)

> **Analogy:** To test a car airbag, you don't put a real human on a highway — you use a **crash-test dummy** with the same weight.  
> Your callback only checks `callback_context.state.get("is_verified")`. It doesn't care if `callback_context` came from Google Cloud or from a 2-line dummy object in your laptop:
> ```python
> class FakeContext:
>     state = {"is_verified": False}
> ```

- **`conftest.py` is the pre-built crash-test track** (written **once** per project). You spend 99% of your time in the short `test_*.py` files using **Arrange → Act → Assert**.
- **Why `load_callback()` uses `ns` + `compile()` + `exec()`**: in Google Cloud CES, callback files use sandbox globals (`Part`, `LlmResponse`, `CallbackContext`, `Tool`) without `import` statements. Pre-filling `ns = {"Part": MockPart, ...}` and running `exec(compile(path.read_text(), str(path), "exec"), ns)` replicates the CES cloud sandbox locally while keeping real file paths & line numbers in tracebacks.
- **The 6 Universal CXAS Mocks** (reusable across every CXAS project):
  1. `Part` (`from_text`, `from_customized_response`, `from_end_session`, `from_function_call`, `text`, `transcript`, `text_or_transcript()`, `function_call`, `has_function_call()`)
  2. `Content` + `LlmResponse` (`from_parts`)
  3. `LlmRequest` + `config.hide_tool(name)` (records hidden tool names in a list)
  4. `CallbackContext` + `Event` (`state`, `get_last_user_input()`, `events`)
  5. `Tool` (`name`)
  6. Tool globals (`context.state`, `get_variable`, `set_variable`)

### Step-by-Step Formula for Writing Any New Callback Test
1. **Check the contract**: what does `return None` mean (*allow through*) vs. returning a `dict`/`LlmResponse` (*intercept/block*)?
2. **Design 3 minimum cases**: Happy Path (allowed → `is None`), Negative Path (blocked → `error_code`), and Production Edge Case (e.g., string `"false"`, `part.text=None`, or wrapped `{"result": ...}`).
3. **Write Arrange → Act → Assert**.
4. **Mutation Check (Sabotage Test)**: temporarily break the `if` condition in the callback and re-run `pytest`. If the test stays green, it wasn't protecting that rule.

---

## 4. How to Run Audio & Voice Tests in CXAS (3 Levels)

Testing voice agents requires **three complementary layers**:

### Level 1 — Local Audio-Safe Unit Tests (`pytest`, `$0`, `< 0.1s`)
Catches the #1 production voice crashes without calling STT/TTS:
- Pass **`MockPart(text=None, transcript="...")`** to verify callbacks use `part.text_or_transcript()` instead of `part.text` (see [`test_pilar_02_audio_safety.py`](./test_pilar_02_audio_safety.py)).
- Test telephony signals: `<event>session start</event>`, `<context>no user activity detected for 20 seconds.</context>`, and DTMF `"0"`.
- Assert legal compliance barge-in: `disable_barge_in=True` on disclaimers vs. `False` on greetings (see [`test_pilar_07_compliance_dial4.py`](./test_pilar_07_compliance_dial4.py)).
- Verify no callback returns `parts=[]` on a caller turn (leaves voice sessions permanently deaf).

### Level 2 — Static Voice Readiness Audit (`$0`, offline)
Run both the static linter and the Composite v2 Voice Optimizer:
```bash
# 1. Static linter (checks A013, I017-I019, C018, etc.)
cxas lint --app-dir elf_desk

# 2. Gemini Composite v2 Voice Optimizer (temperature 1.0, EN/ES parity, angle-bracket tags, Scope: guard)
python .agents/skills/cxas-composite-voice-agent-optimizer/scripts/audit_agent.py \
  --workspace elf_desk --report
```

### Level 3 — Live Audio Evaluations in GCP (Real STT → Agent → TTS + Acoustic Noise)
> **Prerequisite:** Your `app.json` / `environment.json` must configure `loggingSettings.evaluationAudioRecordingConfig.gcsBucket` pointing to a GCS bucket accessible by the CES service agent (otherwise audio evals return HTTP 400).

```bash
# A. Run platform Goldens / Scenarios in live audio modality
cxas run \
  --app-name projects/<PROJECT_ID>/locations/us/apps/<APP_ID> \
  --modality audio \
  --eval-type all \
  --wait

# B. Run simulations with real acoustic background noise, simulated caller voices,
#    multimodal audio analysis, WAV capture, and dead-air (VAD) HTML report
mkdir -p ./eval_reports/audio_run

cxas evals report \
  --run \
  --app-name projects/<PROJECT_ID>/locations/us/apps/<APP_ID> \
  --simulation-dir evals/simulations \
  --modality audio \
  --bg-noise-file call_center \
  --bg-noise-level MEDIUM \
  --sim-user-voices en-US-Journey-D,es-US-Journey-F \
  --audio-analysis \
  --naturalness \
  --capture-agent-audio \
  --enriched-report \
  --recordings-bucket gs://<YOUR_CES_AUDIO_BUCKET> \
  --output-dir ./eval_reports/audio_run

# C. Stress-test with heavy background noise (5 dB SNR) + sudden burst noises
cxas evals report \
  --run \
  --app-name projects/<PROJECT_ID>/locations/us/apps/<APP_ID> \
  --simulation-dir evals/simulations \
  --modality audio \
  --bg-noise-file traffic \
  --bg-noise-level HIGH \
  --burst-noise-files baby_crying,dog_barking \
  --burst-noise-level HIGH \
  --sim-user-voices en-US-Journey-D \
  --audio-analysis \
  --output-dir ./eval_reports/audio_stress

# D. Verify discovery/filters locally with zero GCP API calls
cxas evals report --dry-run --app-name projects/<PROJECT_ID>/locations/us/apps/<APP_ID> --output-dir ./tmp
```

**Noise Presets & SNR Levels (`cxas-scrapi 1.11.0`):**
- **13 built-in presets** (`--bg-noise-file` / `--burst-noise-files`): `white`, `pink`, `brown`, `cafe`, `call_center`, `traffic`, `cross_talk`, `baby_crying`, `kids_noise`, `dog_barking`, `tv_radio`, `kitchen`, `wind` (or pass a path to your own `.wav`/`.mp3` file).
- **SNR mapping (`--bg-noise-level` / `--bg-noise-snr`)**: `LOW = 20.0 dB` (subtle), `MEDIUM = 12.0 dB` (realistic call center), `HIGH = 5.0 dB` (heavy stress test). Lower dB = louder noise relative to caller voice.
- *(Tip: audio simulations typically need +4–6 extra `max_turns` compared to text due to barge-ins and STT retries.)*

---

### How to Listen & Verify That Noise Was Actually Applied

#### 1. Check the exact noise & SNR recorded in `sim_results.json`
```bash
python3 -c "import json; [print(r['name'], '| passed:', r['passed'], '| session:', r['session_id'], '| noise:', r['background_noise_file'], '| SNR:', r['bg_noise_snr'], 'dB (', r['bg_noise_level'], ')') for r in json.load(open('reports/audio_eval_elf/sim_results.json'))]"
```

#### 2. Play the 10 bundled noise preset `.wav` files directly (offline, macOS `afplay`)
```bash
NOISE_DIR=$(python3 -c "import cxas_scrapi, pathlib; print(pathlib.Path(cxas_scrapi.__file__).parent / 'resources' / 'noise')")
ls "$NOISE_DIR"

# Listen directly on macOS (Ctrl+C to stop; on Linux use `aplay`)
afplay "$NOISE_DIR/call_center.wav"
afplay "$NOISE_DIR/cafe.wav"
afplay "$NOISE_DIR/traffic.wav"
afplay "$NOISE_DIR/baby_crying.wav"
```

#### 3. Generate & listen to a 1-turn preview WAV of **Caller Voice + Mixed Noise** (exact `cxas-scrapi` mixer)
Want to hear *exactly* what the CES Speech-to-Text engine receives at `LOW` (20 dB), `MEDIUM` (12 dB), or `HIGH` (5 dB) before running a full eval?
```bash
python3 - <<'EOF'
import wave, google.auth
from cxas_scrapi.core.audio_transformer import AudioTransformer, parse_noise_snr

creds, _ = google.auth.default()
res = AudioTransformer().text_to_speech_bytes(
    text="Hi, my student ID is STU-0042 and my zip code is 02139.",
    credentials=creds,
    project_id="YOUR_GCP_PROJECT_ID",
    background_noise_file="call_center",
    bg_noise_snr=parse_noise_snr("HIGH"),  # LOW=20dB, MEDIUM=12dB, HIGH=5dB
)
with wave.open("/tmp/caller_with_noise.wav", "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(16000)
    wf.writeframes(res["audio_bytes"])
print("Saved /tmp/caller_with_noise.wav")
EOF

afplay /tmp/caller_with_noise.wav
```

#### 4. Listen to the real full call recordings (`user-turn-N.wav` with noise + `agent-turn-N.wav` + `full-session.wav`)
> **Why `reports/.../audio/` may look empty:** `--capture-agent-audio` only buffers the agent's local output stream unless CES **Audio Recording to GCS** is enabled on the app (`loggingSettings.audioRecordingConfig.gcsBucket` / `evaluationAudioRecordingConfig.gcsBucket`). Once enabled, CES automatically saves the noisy caller turns (`user-turn-N.wav`), agent turns (`agent-turn-N.wav`), and full call (`full-session.wav`) to GCS.

- **In the browser (easiest):** pass `--enriched-report --recordings-bucket gs://<YOUR_BUCKET>` to `cxas evals report` and open `combined_report_enriched.html` — every turn includes an inline `<audio>` player + VAD dead-air chart.
- **From terminal (using the `session_id` from step 1):**
  ```bash
  # Find all recorded WAVs for that simulation session
  gcloud storage ls "gs://<YOUR_BUCKET>/**/<SESSION_ID>/*.wav"

  # Download and play the noisy caller turn and the full conversation
  gcloud storage cp "gs://<YOUR_BUCKET>/**/<SESSION_ID>/user-turn-1.wav" /tmp/
  gcloud storage cp "gs://<YOUR_BUCKET>/**/<SESSION_ID>/full-session.wav" /tmp/
  afplay /tmp/user-turn-1.wav
  afplay /tmp/full-session.wav
  ```
