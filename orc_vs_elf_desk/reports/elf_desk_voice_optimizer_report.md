# CXAS Composite Voice Agent Optimizer — Readiness Assessment Report (`elf_desk`)

> **Generado con:** `cxas-composite-voice-agent-optimizer` (Mode 1: Pass 1 `audit_agent.py --report` + Pass 2 Semantic Voice & Policy Review)  
> **Workspace auditado:** `Curso_MasterClassCSX/Demos/orc_vs_elf_desk/elf_desk`  
> **Modelo objetivo:** `gemini-composite-v2` (`temperature: 1.0`, `bargeInAwareness: true`, `voice: elfion`, `speakingRate: 1.06`)  
> **Estado estructural (`cxas lint`):** ✅ `PASSED (0 errors, 0 warnings)`  
> **Estado funcional (`pytest`):** ✅ `9/9 PASSED (0.08 s)`

---

## Executive Summary

- **Readiness Status (`gemini-composite-v2`):** 🟡 **READY WITH MINOR POLISH** *(0 bloqueadores reales en V2; 1 falso positivo esperado de V1 en `audit_agent.py`, 2 mejoras de textura vocal en Python, y 3 recomendaciones opcionales `P2` de pacing en tools pendientes de aprobación)*.
- **Conteo de hallazgos:**
  - 🔴 **P0 (V1-only / Proto Guard):** `1` (`A007` — **NO aplicar `--remediate`**, incompatible con proto `ces_v1beta` y causa *Voice Drift* en V2)
  - 🟡 **P1 (Textura Vocal V2 & Cierre Reflexivo):** `3` (detectados en Pass 2 semántico)
  - 🟢 **P2 (Tool Conversational Pacing `T014`):** `3` (requieren aprobación explícita del usuario)

---

## Prioritized Assessment Table (`P0 / P1 / P2`)

| Priority | Issue Description | Possible Resolution | Open Questions |
| :--- | :--- | :--- | :--- |
| 🔴 **P0** *(V1-Only)* | **`A007 — MISSING_DIRECTORS_NOTE`**<br>`elf_desk/app.json:L16-L20` — `audit_agent.py` (escrito para V1) marca ausencia de `instruction` en `synthesizeSpeechConfigs['en-US']`. | **NO ejecutar `--remediate`.** Verificado contra `google.cloud.ces_v1beta.SynthesizeSpeechConfig`: el proto `v1beta` solo acepta `['voice', 'speaking_rate']`. Inyectar `instruction` rompe `cxas lint [V001]` y en `gemini-composite-v2` los bloques largos causan *Voice Drift*. El perfil completo de `elfion` se conserva en `audio_profiles/custom_voices_profile.json`. | *(None — keep V2-clean config)* |
| 🟡 **P1** | **`ISO_DATE_IN_SPOKEN_SAY`**<br>`elf_desk/tools/book_fde_session/python_function/python_code.py:L52,L59` — Formatea la fecha hablada como `"2026-12-04 10:00 AM EST"` (fecha ISO numérica suena robótica en TTS). | Cambiar `strftime("%Y-%m-%d %I:%M %p %Z")` a formato hablado natural: `strftime("%B %d at %I:%M %p %Z")` (ej. `"December 04 at 10:00 AM EST"`), manteniendo `EST`/`EDT` para `pytest`. | *(None — deterministic fix)* |
| 🟡 **P1** | **`REFLEXIVE_TURN_CLOSING`**<br>`elf_desk/tools/book_fde_session/python_function/python_code.py:L60` — `next_instruction` dice `"Ask if there is anything else before concluding cleanly."` (cierre reflexivo penalizado en P0 #12 de la skill). | Sustituir por cierre proactivo contextual: `"Confirm the booking warmly and close cleanly unless the learner has another request."` | *(None — deterministic fix)* |
| 🟡 **P1** | **`EXCLAMATION_AND_V2_TAG_IN_FALLBACK`**<br>`elf_desk/agents/elf_desk_root/after_model_callbacks/after_model_callbacks_01/python_code.py:L24` — La despedida fallback usa `!` (causa pico artificial de pitch en Composite) y no lleva tag `<warm>` + espacio final. | Cambiar a `"<warm>May the starlight of Silverwood guide your path, traveler. Farewell from the ElfDesk. "`. | *(None — deterministic fix)* |
| 🟢 **P2** | **`T014 — MISSING_TOOL_CONVERSATIONAL_PACING`**<br>`elf_desk/tools/verify_student/python_function/python_code.py:L88` — Docstring sin frase de transición ni límites `When to Call / When NOT to Call`. | Añadir guía breve de transición natural (*"Let me verify your traveler credentials..."*) y `When to Call / When NOT to Call` al docstring sin tocar la lógica. | ¿Apruebas agregar *conversational pacing* a `verify_student`? |
| 🟢 **P2** | **`T014 — MISSING_TOOL_CONVERSATIONAL_PACING`**<br>`elf_desk/tools/check_lab_status/python_function/python_code.py:L7` — Docstring sin frase de transición ni límites explícitos. | Añadir frase natural breve (*"Let me check your lab sandbox right now..."*) y `When to Call / When NOT to Call`. | ¿Apruebas agregar *conversational pacing* a `check_lab_status`? |
| 🟢 **P2** | **`T014 — MISSING_TOOL_CONVERSATIONAL_PACING`**<br>`elf_desk/tools/book_fde_session/python_function/python_code.py:L9` — Docstring sin frase de transición ni límites explícitos. | Añadir frase natural breve (*"One moment while I lock in your mentoring slot..."*) y `When to Call / When NOT to Call`. | ¿Apruebas agregar *conversational pacing* a `book_fde_session`? |

---

## Controles Semánticos de Pass 2 que ya están en VERDE ✅
- **`A010` (`temperature: 1.0`):** ✅ Configurado en `elf_desk/app.json:L13`.
- **`bargeInAwareness: true`:** ✅ Activado en `elf_desk/app.json:L22`.
- **Tags XML prohibidos (`I015`):** ✅ `0` tags prohibidos (`<thought>`, `<reasoning>`, `<context>`, `<state_update>`, `<Agent>`).
- **Mutación ilegal de variables en prosa:** ✅ `0` ocurrencias en `instruction.txt`.
- **Sintaxis de herramientas (`{@TOOL: ...}`):** ✅ `0` llamadas inválidas con argumentos embebidos.
- **Doble despedida / transferencia:** ✅ `after_model_callback` solo inyecta texto si `not has_speech`.
- **Cobertura multilingüe (`A009`):** ✅ App monolingüe `en-US` (no requiere `user_language`).
- **Entrega vocal `gemini-composite-v2`:** ✅ Tags angulares `<warm>`, `<calm><empathetic>`, `<short pause>` aplicados en `before_model_callback` y `instruction.txt` sin corchetes `[...]`.
