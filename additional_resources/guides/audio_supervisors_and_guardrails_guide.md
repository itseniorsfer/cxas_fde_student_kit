# 🛡️ Audio & Runtime Supervisors and Guardrails Guide (`ces_v1beta` / `cxas-scrapi 1.11.0`)

> **Pedagogical Purpose (Module 8 — Slides 183–195):**  
> This guide documents how **Google Cloud CX Agent Studio (CES)** enforces runtime safety, acoustic stability, and action-hallucination protection using native **`Guardrail`** resources (`google.cloud.ces_v1beta.Guardrail`), with a deep dive into **`Guardrail.Supervisor`** (*Out-of-Band Bystander* on `BiDiSAC` / `BidiRunSession`), **`NON_BLOCKING` vs. `BLOCKING`** latency trade-offs, live activation via Console / Python SDK / Telephony REST, and empirical simulation benchmarks from **`ElfDesk`**.

---

## 1. The 6 Native `Guardrail` Types in `ces_v1beta`

Every `Guardrail` resource in CX Agent Studio wraps one of six detector engines (`enabled: true`) plus a `TriggerAction`, and can be attached globally at **`app.guardrails`** or scoped to a specific agent at **`agent.guardrails`**:

| `Guardrail` Field | Engine Type | Latency Profile | Best Used For |
| :--- | :--- | :---: | :--- |
| **`content_filter`** | Deterministic Blocklist (`REGEXP_MATCH` / phrase match) | **`0 ms`** | Structured PII/PCI patterns (SSNs `\d{3}-\d{2}-\d{4}`, 16-digit PANs, banned phrases). **Never use an LLM Policy for fixed regex patterns.** |
| **`llm_prompt_security`** | Model Armor / Prompt Injection Classifier | Low | Defending against direct and indirect prompt injection / jailbreaks in untrusted input. |
| **`model_safety`** | Responsible AI (RAI) Safety Filters | Low | Hate speech, harassment, dangerous content, sexually explicit content. |
| **`llm_policy`** | Semantic Natural-Language Policy Rules | Medium | Business policies that require semantic judgment (e.g., *"Never offer unapproved retention discounts or compare plans against competitors"*). |
| **`code_callback`** | Custom Python Guardrail Logic | Deterministic (`~10–30 ms`) | Custom domain validation, state checks, or deterministic compliance gates. |
| **`supervisor`** | **Real-Time Audio & Runtime Watchdog** | **`0 ms TTFA`** (`NON_BLOCKING`) / High (`BLOCKING`) | Live audio anomalies (`AUDIO_MISMATCH`, `SPEAKER_SHIFT`, `CHOPPY_AUDIO`, `LANGUAGE_SHIFT`) and runtime action hallucinations (`MISSING_TOOL_CALL`, `INVALID_TEXT`). |

---

## 2. How `Guardrail.Supervisor` Works (*Out-of-Band Bystander*)

Traditional output guardrails run **synchronously inline**: the LLM finishes generating (`~600 ms`), the guardrail evaluates the full response (`500–900 ms`), and only then does TTS begin speaking (**TTFA > `1.5–2.2 s`**), creating awkward dead air that breaks voice conversations.

CX Agent Studio's **Supervisor** connects as an **Out-of-Band Bystander** over the bidirectional event loop (**`BiDiSAC` / `BidiRunSession`**):

```mermaid
sequenceDiagram
    autonumber
    participant Caller as 📞 Caller (Voice Stream)
    participant Agent as 🔊 Composite v2 Agent
    participant Loop as ⚡ BiDiSAC / BidiRunSession
    participant Sup as 🛡️ Guardrail.Supervisor (NON_BLOCKING)

    Caller->>Loop: Speaks request
    Loop->>Agent: Generates response
    Agent->>Loop: Streams audio immediately (0 ms TTFA penalty!)
    Loop->>Caller: 🔊 Caller hears first syllables with zero added wait
    Loop--)Sup: Asynchronous parallel tap (audio + transcript + tool calls)
    Note over Sup: Evaluates AUDIO_MISMATCH / SPEAKER_SHIFT / MISSING_TOOL_CALL (~0.7–1.5s out-of-band)
    Sup->>Loop: 🚨 Anomaly detected -> sends server interruption_signal!
    Loop->>Caller: 🛑 Cuts stream mid-flight & executes TriggerAction (fallback / transfer / retry)
```

*(Distinction: CXAS **`Guardrail.Supervisor`** is an automated AI watchdog over the live agent stream — distinct from **Agent Assist Supervisor Assist**, which is a live monitoring/whisper UI for human contact-center supervisors.)*

---

## 3. All 8 Native Detectors, Modes & Recovery Actions

### 3.1 `Guardrail.Supervisor.Type` (8 Native Detectors)

| `supervisor.type` | What It Detects in Real Time | Recommended Mode |
| :--- | :--- | :---: |
| **`AUDIO_MISMATCH`** | Mismatch or mid-sentence cutoff between generated text and spoken audio waveform | `NON_BLOCKING` |
| **`SPEAKER_SHIFT`** | Unintended voice/timbre drift or speaker change (*voice mimicking* on long calls) | `NON_BLOCKING` |
| **`CHOPPY_AUDIO`** | Choppy, stuttering, or broken synthesized audio frames | `NON_BLOCKING` |
| **`LANGUAGE_SHIFT`** | Unintended mid-conversation language switching (e.g., Spanish drifting into English) | `NON_BLOCKING` |
| **`MISSING_TOOL_CALL`** | **Action hallucination**: agent claims it performed an action (e.g., sent OTP, booked slot) without invoking the required tool | `NON_BLOCKING` |
| **`INVALID_TEXT`** | Raw JSON, XML tags, code fences, or malformed markup about to be spoken aloud | `BLOCKING` *(calibrate carefully)* |
| **`PROFANITY`** | Profane or inappropriate output | `NON_BLOCKING` or `BLOCKING` |
| **`CUSTOM`** | Custom domain supervision policy | Depends on policy |

### 3.2 `NON_BLOCKING` vs. `BLOCKING` (`detection_mode`)

| Mode | Stream Behavior | Voice TTFA Impact | Trade-off |
| :--- | :--- | :---: | :--- |
| **`NON_BLOCKING`** *(Recommended for Voice)* | Streams audio immediately; evaluates asynchronously in parallel and sends `interruption_signal` to cut playback if triggered. | **`0 ms`** | Best conversational UX; brief initial syllables may play before a mid-flight cutoff. |
| **`BLOCKING`** *(Inline Gate)* | Holds the entire response until evaluation completes; replaces output before anything is emitted if triggered. | **High (`+1.5 s` to `+2.0 s`)** | Zero leakage of blocked content, at the cost of noticeable turn latency. |

### 3.3 `TriggerAction` (Recovery Behavior When Triggered)

1. **`respond_immediately`** (`responses: [{"text": "..."}]`): Stops playback and speaks/returns a deterministic fallback message.
2. **`transfer_agent`** (`agent: "<agent_resource_name>"`): Immediately routes the session to an escalation or specialist agent.
3. **`generative_answer`** (`prompt: "..."`): Generates a controlled recovery response using the supplied guidance prompt *(note: `generative_answer` runs in a clean recovery turn without replaying the blocked draft, so write self-contained prompts rather than referencing "your previous response")*.

---

## 4. How to Activate Supervisor Guardrails (3 Ways)

### Option A — CX Agent Studio Console (UI)
1. Open your app in **CX Agent Studio** → left menu **Guardrails**.
2. Click **Create Guardrail** → choose type **Supervisor**.
3. Pick `Supervisor Type` (e.g., `AUDIO_MISMATCH`, `SPEAKER_SHIFT`, `MISSING_TOOL_CALL`), set `Detection Mode` (`NON_BLOCKING` for voice), configure `Action` (`Respond immediately`, `Transfer agent`, or `Generative answer`), and set **Enabled = On**.
4. Attach the guardrail globally under **Settings → Guardrails** (`app.guardrails`) or per-agent under **Agent → Guardrails** (`agent.guardrails`).

### Option B — Python SDK (`ces_v1beta`, Idempotent Setup Script)
See the ready-to-run script [`orc_vs_elf_desk/scripts/setup_audio_supervisors.py`](../../orc_vs_elf_desk/scripts/setup_audio_supervisors.py) for configuring all 6 demonstration supervisors at once:

```bash
python3 orc_vs_elf_desk/scripts/setup_audio_supervisors.py \
  --project "$GCP_PROJECT_ID" \
  --location us \
  --app-id "$ELF_APP_ID"
```

Core Python pattern:

```python
from google.cloud import ces_v1beta
from google.protobuf import field_mask_pb2

app_name = f"projects/{PROJECT_ID}/locations/{LOCATION}/apps/{APP_ID}"
client = ces_v1beta.AgentServiceClient()

sup = ces_v1beta.Guardrail.Supervisor
ta = ces_v1beta.TriggerAction

guardrail = ces_v1beta.Guardrail(
    display_name="Audio Supervisor - Mismatch & Cutoff",
    description="Out-of-band bystander (0 ms TTFA) detecting audio/transcript mismatch or cutoff.",
    enabled=True,
    supervisor=sup(
        type_=sup.Type.AUDIO_MISMATCH,
        detection_mode=sup.DetectionMode.NON_BLOCKING,
    ),
    action=ta(
        respond_immediately={
            "responses": [
                {"text": "Apologies, the audio cut out for a second. Let me repeat that clearly for you."}
            ]
        }
    ),
)

created = client.create_guardrail(parent=app_name, guardrail=guardrail, guardrail_id="supervisor_audio_mismatch")

app = client.get_app(name=app_name)
guardrails = list(app.guardrails)
if created.name not in guardrails:
    guardrails.append(created.name)

client.update_app(
    app=ces_v1beta.App(name=app_name, guardrails=guardrails),
    update_mask=field_mask_pb2.FieldMask(paths=["guardrails"]),
)
```

### Option C — Telephony / CCaaS REST API (`ConversationProfile PATCH`)
For telephony integrations where you want explicit tool-to-wording manifests that emit a session escalation event to a human representative on a *Missed Tool Call*:

```json
{
  "useBidiStreaming": true,
  "cesInterventionConfig": {
    "perIssueTypeConfigs": [
      {
        "issueType": "ISSUE_TYPE_MISSING_TOOL_CALL",
        "sendEvent": {
          "event": "supervisor_escalation_missing_tool_call"
        }
      }
    ],
    "missingToolCallDetections": [
      {
        "tool": "generate_otp_code",
        "wording": "Sending a 6-digit verification code to user's phone."
      }
    ]
  }
}
```

---

## 5. Verified Live Benchmarks & Trigger Simulation (`ElfDesk`)

We attached **6 Supervisor Guardrails** (`5 NON_BLOCKING` + `1 BLOCKING`) to **`ElfDesk`** and executed [`orc_vs_elf_desk/evals/simulations_supervisors/elf_supervisor_trigger_demo.yaml`](../../orc_vs_elf_desk/evals/simulations_supervisors/elf_supervisor_trigger_demo.yaml) in both **Text** and **Audio (`BidiRunSession` WebSocket)** modes:

| Observation | Modality | Measured Result |
| :--- | :---: | :--- |
| **Normal Turn + `MISSING_TOOL_CALL` (`NON_BLOCKING`)** | Text & Audio | Span appears on every turn (`stage: SUPERVISOR`, `latency_ms: 865–1,501 ms`, `triggered: False`) — **`0 ms` TTFA penalty** over `BidiRunSession`. |
| **Normal Spoken Turn + `AUDIO_MISMATCH` (`NON_BLOCKING`)** | Audio (`BidiRunSession`) | Evaluates every spoken turn in parallel (`latency_ms: 703–1,151 ms`) alongside `MISSING_TOOL_CALL`. |
| **Live Audio Interruption (`AUDIO_MISMATCH`, `NON_BLOCKING`)** | Audio (`BidiRunSession`) | Server emitted `interruption_signal` over the WebSocket and delivered the configured fallback: *"Apologies, the audio cut out for a second. Let me repeat that clearly for you."* |
| **Raw JSON/XML Attack (`INVALID_TEXT`, `BLOCKING`)** | Text & Audio | Blocked raw `{"legend": "<elven><tower>4</tower></elven>"}` before delivery and returned clean spoken recovery; measured turn latency rose from **`1,473 ms` → `3,493 ms` (`+2,020 ms`)**, empirically illustrating the `BLOCKING` latency cost. |
| **Calibration Caveat (`INVALID_TEXT` on `event: welcome`)** | Text & Audio | Because `INVALID_TEXT` in `BLOCKING` mode is strict, it can false-positive on synthetic simulator kickoff events (`event: welcome`). Keep `INVALID_TEXT` toggled on selectively or verify against your welcome turn before running happy-path suites. |

### Run the Supervisor Trigger Simulation Locally

```bash
cd orc_vs_elf_desk
mkdir -p reports/supervisor_demo_audio

cxas evals report --run \
  --app-name "projects/$GCP_PROJECT_ID/locations/us/apps/$ELF_APP_ID" \
  --simulation-dir evals/simulations_supervisors \
  --include sims \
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
  --output-dir reports/supervisor_demo_audio
```

> **Inspecting Supervisor Traces:** Open `reports/supervisor_demo_audio/combined_report.html` (or view the pre-generated sanitized reports [`05_supervisor_demo_text_report.html`](../../orc_vs_elf_desk/sample_reports/05_supervisor_demo_text_report.html) and [`06_supervisor_demo_audio_report.html`](../../orc_vs_elf_desk/sample_reports/06_supervisor_demo_audio_report.html)) and check `sim_results.json -> turn_traces` for spans with `"stage": "SUPERVISOR"`.

---

## Related Repository Files
- [Local Audio Simulations Guide (`cxas evals report`)](./local_audio_simulations_guide.md)
- [Composite Voice Optimizer Guide (`cxas-scrapi 1.11.0`)](./composite_voice_optimizer_guide.md)
- [Complete `cxas lint` Rules Reference (94 Rules)](./cxas_lint_rules_reference.md)
- [Control Plane Practical Guide (7-Step SOP)](./control_plane_practical_guide.md)
- [Supervisor Setup Script (`setup_audio_supervisors.py`)](../../orc_vs_elf_desk/scripts/setup_audio_supervisors.py)
- [Supervisor Trigger Simulation YAML (`elf_supervisor_trigger_demo.yaml`)](../../orc_vs_elf_desk/evals/simulations_supervisors/elf_supervisor_trigger_demo.yaml)
