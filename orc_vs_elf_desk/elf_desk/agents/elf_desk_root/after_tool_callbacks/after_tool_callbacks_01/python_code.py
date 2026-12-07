"""Fail-Closed Tri-State: unwrap CES {'result': {...}} envelope and flag backend errors."""

from __future__ import annotations

from typing import Any, Optional
import json


def after_tool_callback(
    tool: Tool,
    args: dict[str, Any],
    callback_context: CallbackContext,
    tool_response: dict[str, Any],
) -> Optional[dict[str, Any]]:
    v = getattr(callback_context, "variables", None)
    if v is None:
        v = callback_context.state
    tool_name = getattr(tool, "name", str(tool))
    payload = tool_response.get("result", tool_response) if isinstance(tool_response, dict) else {}
    ctx = json.loads(v.get("elven_context_json") or "{}")

    ok = payload.get("ok") is True if isinstance(payload, dict) else False

    if tool_name == "verify_student":
        ctx["last_tool_ok"] = "true" if ok else "none"
    elif tool_name in ("check_lab_status", "book_fde_session"):
        if ok:
            ctx["last_tool_ok"] = "true"
            if tool_name == "check_lab_status":
                ctx["lab_checked"] = True
        else:
            ctx["last_tool_ok"] = "false"
            if payload.get("escalation_reason"):
                v["escalation_reason"] = str(payload["escalation_reason"])

    v["elven_context_json"] = json.dumps(ctx)
    return None
