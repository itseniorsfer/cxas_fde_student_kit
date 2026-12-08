# 🔎 `cxas lint` Complete Rules Reference (`cxas-scrapi 1.11.0`)

> **Complete catalog of all deterministic static rules checked by `cxas lint`** — extracted verbatim from `cxas lint --list-rules` (`cxas-scrapi 1.11.0`). Use this reference during **Gate 4 (Lint Clean)** and in CI/CD pre-push checks.

---

## 📊 Catalog Summary

- **Total Unique Rules:** `94` across **8 categories**
- **Severity Breakdown:** 🔴 `61` `ERROR` · 🟡 `28` `WARNING` · 🔵 `5` `INFO`

### Quick CLI Cheat Sheet

```bash
# List all rules installed in your current cxas-scrapi version
cxas lint --list-rules

# Full app audit (including $env_var cross-check against environment.json)
cxas lint --app-dir <app_dir> --env-file <app_dir>/environment.json

# Show suggested fixes for every finding
cxas lint --app-dir <app_dir> --fix

# Run a single category only
cxas lint --app-dir <app_dir> --only callbacks   # instructions|callbacks|tools|evals|config|structure|schema

# Run specific rule IDs only
cxas lint --app-dir <app_dir> --rule C005,C018,V100 --fix

# Machine-readable JSON output for CI pipelines
cxas lint --app-dir <app_dir> --json
```

---

## App & Model Configuration (`A001–A017`) (15 rules)

Validates `app.json`, `rootAgent`, `end_session`, `$env_var` vs `environment.json`, voice sampling, and platform limits.

| Code | Severity | Scope | Models | Rule ID | What It Checks |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`A001`** | 🔴 `ERROR` | `config` | all | `config-json-parse` | Config file must be valid JSON |
| **`A002`** | 🔴 `ERROR` | `config` | all | `config-required-fields` | Config must have required fields (name, displayName) |
| **`A003`** | 🔴 `ERROR` | `config` | all | `config-tool-exists` | Agent config references non-existent tool |
| **`A004`** | 🔴 `ERROR` | `config` | all | `config-missing-instruction` | Agent directory must have an instruction.txt file |
| **`A005`** | 🔴 `ERROR` | `config` | all | `config-root-missing-end-session` | Root agent must have end_session tool associated |
| **`A006`** | 🔴 `ERROR` | `config` | all | `config-root-agent` | App config must have a valid rootAgent pointing to an existing agent directory |
| **`A007`** | 🔴 `ERROR` | `config` | `gemini-composite-v1` | `composite-audio-profile` | Validates synthesizeSpeechConfigs, Audio Profile, and Director's Notes for Gemini Composite V1 |
| **`A008`** | 🟡 `WARNING` | `config` | `gemini-composite-v1` | `composite-accent-specification` | Ensures natural language accent names instead of raw locale codes in Director's Notes |
| **`A009`** | 🔴 `ERROR` | `config` | `gemini-composite-v1` | `composite-multilang-coverage` | Audits multi-language voice parity across declared languages for Gemini Composite V1 |
| **`A010`** | 🟡 `WARNING` | `config` | `gemini-composite-v1` | `composite-sampling-temperature` | Enforces modelSettings.temperature = 1.0 for Gemini Composite V1 to prevent acoustic repetition deadlocks |
| **`A013`** | 🟡 `WARNING` | `config` | `gemini-composite-v2` | `composite-v2-speech-instruction` | Composite v2 synthesizeSpeechConfigs should clear legacy Director's Notes and set customVoiceSamples voiceInstructionMode |
| **`A014`** | 🔴 `ERROR` | `config` | all | `async-tool-missing-inactivity-timeout` | Apps with ASYNCHRONOUS tools must configure audioProcessingConfig.inactivityTimeout |
| **`A015`** | 🟡 `WARNING` | `config` | all | `variable-count-limit` | App variableDeclarations should stay at or below 95 top-level variables (platform limit ~100) |
| **`A016`** | 🟡 `WARNING` | `config` | all | `llm-policy-guardrail-limit` | At most 10 enabled llmPolicy guardrails should be attached |
| **`A017`** | 🔴 `ERROR` | `config` | all | `variable-defaults-and-env-vars` | Validates `variableDeclarations` default types and cross-checks `$env_var` placeholders against `environment.json` |

## Python Callbacks & Sandbox Safety (`C001–C019`) (12 rules)

Validates callback signatures, `snake_case`, return types, `C005` anti-pattern, and critical CES sandbox traps (`parts=[]`, `partial=True`, unimported `typing`).

| Code | Severity | Scope | Models | Rule ID | What It Checks |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`C001`** | 🔴 `ERROR` | `callbacks` | all | `callback-fn-name` | Callback function name must match callback type |
| **`C002`** | 🔴 `ERROR` | `callbacks` | all | `callback-args` | Callback must have correct argument count for its type |
| **`C003`** | 🔴 `ERROR` | `callbacks` | all | `callback-camelcase` | CES requires snake_case function names, not camelCase |
| **`C004`** | 🟡 `WARNING` | `callbacks` | all | `callback-return-type` | Model callbacks should return LlmResponse, not dict |
| **`C005`** | 🟡 `WARNING` | `callbacks` | all | `callback-hardcoded-phrases` | Hardcoded phrase lists for intent detection — keep detection in instructions |
| **`C006`** | 🟡 `WARNING` | `callbacks` | all | `callback-bare-except` | Bare except without logging swallows errors silently |
| **`C007`** | 🔵 `INFO` | `callbacks` | all | `callback-tool-naming` | Verify tools.* call uses correct naming convention |
| **`C010`** | 🔴 `ERROR` | `callbacks` | all | `callback-python-syntax` | Callback Python file must have valid syntax |
| **`C011`** | 🟡 `WARNING` | `callbacks, tools` | all | `state-none-assignment` | Session state keys should not be assigned None |
| **`C012`** | 🔴 `ERROR` | `callbacks` | all | `after-model-unreturned-response` | after_model_callback must explicitly return LlmResponse when mutating llm_response or constructing LlmResponse.from_parts |
| **`C018`** | 🔴 `ERROR` | `callbacks` | all | `callback-llm-response-traps` | Catches Part.from_text(partial=...), Part.from_end_session(session_escalated=...), partial=True hazards, and empty parts=[] |
| **`C019`** | 🔴 `ERROR` | `callbacks, tools` | all | `sandbox-typing-and-imports` | Checks CES sandbox unimported typing annotations, blocked HTTP/process modules, and ThreadPoolExecutor + tools.* usage |

## Prompt & Instruction Hygiene (`I003–I020`) (16 rules)

Validates `{@TOOL:}` / `{@AGENT:}` syntax, XML structure, prompt length, hardcoded PII/prices, and Composite v2 audio tags.

| Code | Severity | Scope | Models | Rule ID | What It Checks |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`I003`** | 🟡 `WARNING` | `instructions` | all | `excessive-if-else` | Excessive IF/ELSE logic in instructions (should be in callbacks) |
| **`I004`** | 🟡 `WARNING` | `instructions` | all | `negative-triggers` | Negative conditions in triggers confuse the LLM |
| **`I005`** | 🟡 `WARNING` | `instructions` | all | `conditional-logic-block` | conditional_logic blocks for intent classification confuse the LLM |
| **`I006`** | 🟡 `WARNING` | `instructions` | all | `hardcoded-data` | Hardcoded data (phone numbers, prices) should come from tools |
| **`I007`** | 🔵 `INFO` | `instructions` | all | `instruction-too-long` | Instruction exceeds word count threshold — consider splitting into sub-agents |
| **`I008`** | 🔴 `ERROR` | `instructions` | all | `invalid-agent-ref` | Agent reference points to non-existent agent |
| **`I010`** | 🔴 `ERROR` | `instructions` | all | `wrong-agent-syntax` | Wrong agent reference syntax (must use `{@AGENT: Name}`) |
| **`I011`** | 🔴 `ERROR` | `instructions` | all | `wrong-tool-syntax` | Wrong tool reference syntax (must use `{@TOOL: Name}`) |
| **`I012`** | 🟡 `WARNING` | `instructions` | all | `unused-tool-in-config` | Tool in agent JSON but not referenced in instruction |
| **`I014`** | 🟡 `WARNING` | `instructions` | all | `missing-current-date` | Instruction should reference `{current_date}` so the agent knows today's date |
| **`I015`** | 🔴 `ERROR` | `instructions` | all | `banned-legacy-xml-tags` | Instruction contains legacy CamelCase, state-machine, or prohibited internal platform XML tags |
| **`I016`** | 🟡 `WARNING` | `instructions` | all | `prose-state-machine` | Instruction encodes a state machine in prose (named-step GOTOs, retry counters, STOP tokens, state writes, orchestrator agent_action traversal) instead of in deterministic code |
| **`I017`** | 🔴 `ERROR` | `callbacks, instructions` | `gemini-composite-v2` | `composite-v2-invalid-audio-tags` | Composite v2 instructions and callbacks must not use `</prosody>`, `<slow>`, square-bracket `[tag]` markup, or translated audio tags |
| **`I018`** | 🟡 `WARNING` | `instructions` | `gemini-composite-v2` | `composite-v2-normalization-scope` | Spoken text normalization blocks must include a Scope: guard excluding tool arguments and JSON payloads |
| **`I019`** | 🔴 `ERROR` | `callbacks, instructions` | `gemini-3.1-flash-live, gemini-3-flash-native-audio, gemini-3.0-flash-native-audio-preview, gemini-2.5-flash-native-audio-preview` | `live-audio-inline-tags` | Native audio-to-audio (live) models must not emit inline TTS tags |
| **`I020`** | 🔴 `ERROR` | `instructions` | all | `ces-jinja-subset-syntax` | Instructions must avoid unsupported CES Jinja constructs ('not in', dict['key'] subscripts, and `{# ... #}` comments) |

## Python Tools & Docstrings (`T002–T016`) (14 rules)

Validates docstrings, `-> dict` annotations, first top-level `def`, forbidden `**kwargs` / `None` defaults, and pacing directives.

| Code | Severity | Scope | Models | Rule ID | What It Checks |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`T002`** | 🟡 `WARNING` | `tools` | all | `tool-docstring` | Tool missing docstring — CES uses this as tool description |
| **`T003`** | 🔵 `INFO` | `tools` | all | `tool-type-hints` | Tool function arguments lack type hints |
| **`T004`** | 🟡 `WARNING` | `tools` | all | `tool-fn-name` | Tool function name should match tool directory name |
| **`T005`** | 🔵 `INFO` | `tools` | all | `tool-high-cardinality` | High-cardinality input arguments reduce deterministic tool selection |
| **`T006`** | 🔵 `INFO` | `tools` | all | `tool-return-explosion` | Tool returning excessive data bloats LLM context |
| **`T008`** | 🟡 `WARNING` | `tools` | all | `tool-displayname-unreferenced` | Tool displayName not referenced by any agent's tools array |
| **`T009`** | 🔴 `ERROR` | `tools` | all | `tool-kwargs-signature` | Tool function uses `**kwargs` — platform requires explicit named parameters |
| **`T010`** | 🔴 `ERROR` | `tools` | all | `tool-python-syntax` | Tool Python file must have valid syntax |
| **`T011`** | 🔴 `ERROR` | `tools` | all | `tool-none-default` | Tool parameter uses None as default — platform silently drops these tools |
| **`T012`** | 🔴 `ERROR` | `tools` | all | `tool-json-missing-description` | Tool JSON configuration must include top-level description or nested tool type description. |
| **`T013`** | 🔴 `ERROR` | `tools` | all | `tool-config-invalid` | Tool JSON configuration must be a valid JSON object/dictionary |
| **`T014`** | 🟡 `WARNING` | `tools` | `gemini-composite-v1` | `composite-tool-pacing` | Tool docstring or description must include a conversational pacing directive in Gemini Composite V1 to prevent dead air |
| **`T015`** | 🔴 `ERROR` | `tools` | all | `tool-entry-first-def` | Entry tool function must be the first top-level def in python_code.py |
| **`T016`** | 🟡 `WARNING` | `tools` | all | `tool-return-dict-annotation` | Python tool entry function should declare a -> dict return annotation |

## Folder Layout & Resource References (`S002–S013`) (12 rules)

Validates app-relative paths, single-parent sub-agent rules, `RE2` guardrail regexes, and on-disk file existence.

| Code | Severity | Scope | Models | Rule ID | What It Checks |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`S002`** | 🔴 `ERROR` | `structure` | all | `agent-tool-references` | Instruction references tools that exist in the agent's tool list |
| **`S003`** | 🔴 `ERROR` | `structure` | all | `callback-file-references` | Callback code files referenced in agent JSON exist on disk |
| **`S004`** | 🔴 `ERROR` | `structure` | all | `child-agent-references` | Child agent references in agent JSON point to existing agents |
| **`S005`** | 🔴 `ERROR` | `structure` | all | `strict-agent-path-layout` | Agent config relative paths must be app-relative and prefixed with agents/`{agent_name}`/ |
| **`S006`** | 🔴 `ERROR` | `structure` | all | `strict-tool-path-layout` | Tool config relative paths must be app-relative and prefixed with tools/`{tool_name}`/ |
| **`S007`** | 🔴 `ERROR` | `structure` | all | `sub-agent-single-parent` | Sub-agents have at most one parent agent |
| **`S008`** | 🔴 `ERROR` | `structure` | all | `singleton-guardrail-types` | At most one guardrail of each singleton type (llmPromptSecurity) |
| **`S009`** | 🔴 `ERROR` | `structure` | all | `guardrail-re2-quantifier-spacing` | Guardrail contentFilter regexes must not include spaces inside RE2 repetition quantifiers (`{m,n}`) |
| **`S010`** | 🔴 `ERROR` | `structure` | all | `app-resource-references` | Guardrails and globalInstruction file referenced in app config exist |
| **`S011`** | 🔴 `ERROR` | `structure` | all | `agent-resource-references` | Guardrails, toolsets, and instruction file referenced in agent JSON exist on disk |
| **`S012`** | 🔴 `ERROR` | `structure` | all | `tool-file-references` | Tool pythonCode and openApiSchema files referenced in tool config exist on disk |
| **`S013`** | 🔴 `ERROR` | `structure` | all | `toolset-file-references` | Toolset openApiSchema file path must be prefixed with toolsets/`{toolset_name}`/ and exist on disk |

## CES `v1beta` Protobuf Schema (`V001–V007`) (7 rules)

Strict validation of App, Agent, Tool, Toolset, Guardrail, Evaluation, and Expectation JSON files against Google Cloud CES protos.

| Code | Severity | Scope | Models | Rule ID | What It Checks |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`V001`** | 🔴 `ERROR` | `schema` | all | `schema-app-valid` | App config conforms to CES proto schema |
| **`V002`** | 🔴 `ERROR` | `schema` | all | `schema-agent-valid` | Agent config conforms to CES proto schema |
| **`V003`** | 🔴 `ERROR` | `schema` | all | `schema-tool-valid` | Tool config conforms to CES proto schema |
| **`V004`** | 🔴 `ERROR` | `schema` | all | `schema-toolset-valid` | Toolset config conforms to CES proto schema |
| **`V005`** | 🔴 `ERROR` | `schema` | all | `schema-guardrail-valid` | Guardrail config conforms to CES proto schema |
| **`V006`** | 🔴 `ERROR` | `schema` | all | `schema-evaluation-valid` | Evaluation config conforms to CES proto schema |
| **`V007`** | 🔴 `ERROR` | `schema` | all | `schema-eval-expectation-valid` | Evaluation expectation config conforms to CES proto schema |

## State Variables & Type Safety (`V100–V104`) (5 rules)

Cross-checks state reads/writes across callbacks, tools, instructions, and evals against `variableDeclarations`.

| Code | Severity | Scope | Models | Rule ID | What It Checks |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`V100`** | 🔴 `ERROR` | `callbacks, evals, tools` | all | `variable-declared` | State reads/writes must reference a declared variableDeclarations entry / Eval session_parameters/variables must reference declared variables |
| **`V101`** | 🔴 `ERROR` | `callbacks, tools` | all | `variable-type-match` | State write must match the declared schema type for the variable |
| **`V102`** | 🔴 `ERROR` | `callbacks, tools` | all | `nested-property-exists` | Dotted state keys must resolve to declared OBJECT properties |
| **`V103`** | 🟡 `WARNING` | `callbacks, instructions, tools` | all | `no-stale-flat-var-regression` | Top-level state key matches a nested property — likely a stale flat-variable reference / Instruction template reference matches a nested property — likely a stale flat-variable reference |
| **`V104`** | 🔴 `ERROR` | `instructions` | all | `instruction-variable-ref` | Instruction `{var}` references must resolve to a declared variable |

## Evaluation YAML Quality (`E001–E013`) (13 rules)

Validates golden conversations, simulation tags, tool-test schemas, duplicate YAML keys, and `$matchType` operators.

| Code | Severity | Scope | Models | Rule ID | What It Checks |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **`E001`** | 🔴 `ERROR` | `evals` | all | `eval-yaml-parse` | Eval file must be valid YAML |
| **`E002`** | 🔴 `ERROR` | `evals` | all | `eval-structure` | Golden eval must have 'conversations' key |
| **`E003`** | 🟡 `WARNING` | `evals` | all | `eval-tool-exists` | Tool calls in evals must reference existing tools |
| **`E004`** | 🟡 `WARNING` | `evals` | all | `eval-session-param` | Session parameters should reference known variables |
| **`E005`** | 🔴 `ERROR` | `evals` | all | `eval-duplicate-keys` | Duplicate YAML keys in same mapping (second overwrites first) |
| **`E006`** | 🟡 `WARNING` | `evals` | all | `eval-no-mocks` | Golden eval with tool_calls but no session_parameters |
| **`E007`** | 🔴 `ERROR` | `evals` | all | `eval-agent-not-string` | Golden agent response must be a string or list of strings, not a dict |
| **`E008`** | 🟡 `WARNING` | `evals` | all | `eval-missing-agent` | Golden turn missing 'agent' field — causes automatic FAIL from unexpected response |
| **`E009`** | 🟡 `WARNING` | `evals` | all | `eval-sim-missing-tags` | Simulation eval missing 'tags' field — won't match --priority filters |
| **`E010`** | 🔴 `ERROR` | `evals` | all | `eval-tool-test-wrong-key` | Tool test YAML uses 'test_cases' instead of 'tests' — SCRAPI silently returns 0 tests |
| **`E011`** | 🔴 `ERROR` | `evals` | all | `eval-invalid-match-type` | Invalid `$matchType` value in golden `tool_calls` args |
| **`E012`** | 🔴 `ERROR` | `evals` | all | `eval-shadow-structure` | Shadow eval must specify conversation_id and non-empty natural expectations, use a valid replay_mode, and only known keys |
| **`E013`** | 🔴 `ERROR` | `evals` | all | `eval-simulation-structure` | Simulation/milestone eval must define name, valid steps, step actions, first-step-only inject_variables, and known keys |

---

## ⚙️ Customizing Severities with `cxaslint.yaml`

Place a `cxaslint.yaml` file in your app root (next to `app.json`) to override rule severities (`error`, `warning`, `info`, `off`) for your team or CI pipeline:

```yaml
app_dir: .
evals_dir: evals/

rules:
  # Promote critical Control Plane & hygiene checks to hard CI blockers
  C005: error    # Hardcoded phrase lists for intent detection
  C011: error    # Assigning None to session state keys
  T016: error    # Missing -> dict return annotation on Python tools

  # Downgrade or disable project-specific rules only with explicit justification
  # I007: info
```

> **Tip:** For semantic prompt quality (tone, persona consistency, dynamic instructions, and business logic clarity), pair static `cxas lint` with **`cxas llm-lint --agent-dir <agent_dir>`** and the **[Composite Voice Optimizer Guide](./composite_voice_optimizer_guide.md)**.
