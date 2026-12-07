"""ANTI-PATTERN C005: Brittle keyword/regex branching on raw user words + zero hide_tool()."""

import re


def before_model_callback(callback_context, llm_request):
    v = getattr(callback_context, "variables", None)
    if v is None:
        v = callback_context.state

    user_text = ""
    contents = getattr(llm_request, "contents", None) or []
    if contents:
        last = contents[-1]
        parts = getattr(last, "parts", None) or []
        if parts:
            user_text = str(getattr(parts[0], "text", "") or "")

    if re.search(r"\b(human|supervisor|agent|manager)\b", user_text.lower()):
        v["escalation_flag_old"] = True

    # Anti-pattern: NO config.hide_tool() — tools stay exposed even when unauthenticated!
    return None
