"""Audio-safe silent end_session guard using part.text_or_transcript()."""

from __future__ import annotations

from typing import Optional


def after_model_callback(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> Optional[LlmResponse]:
    content = getattr(llm_response, "content", None)
    parts = getattr(content, "parts", None) or []
    has_end = False
    has_speech = False
    for part in parts:
        fc = getattr(part, "function_call", None)
        if fc is not None and getattr(fc, "name", "") == "end_session":
            has_end = True
        spoken = part.text_or_transcript() if hasattr(part, "text_or_transcript") else getattr(part, "text", None)
        if spoken and str(spoken).strip():
            has_speech = True

    if has_end and not has_speech and "Part" in globals() and "LlmResponse" in globals():
        farewell = Part.from_text(
            text="May the starlight of Silverwood guide your path, traveler. Farewell from the ElfDesk!"
        )
        return LlmResponse.from_parts(parts=[farewell, *parts])
    return None
