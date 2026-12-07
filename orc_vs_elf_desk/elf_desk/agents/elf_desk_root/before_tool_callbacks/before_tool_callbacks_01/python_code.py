"""Defense-in-Depth Anti-IDOR and Dial Level 4 Gate in before_tool_callback."""

from __future__ import annotations

from typing import Any, Optional
import json


def _as_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in ("true", "1", "yes")
    return bool(val)


def before_tool_callback(
    tool: Tool, args: dict[str, Any], callback_context: CallbackContext
) -> Optional[dict[str, Any]]:
    v = getattr(callback_context, "variables", None)
    if v is None:
        v = callback_context.state
    tool_name = getattr(tool, "name", str(tool))
    is_verified = _as_bool(v.get("is_verified", False))
    ctx = json.loads(v.get("elven_context_json") or "{}")

    if tool_name in ("check_lab_status", "book_fde_session"):
        if not is_verified or not ctx.get("student_id"):
            return {
                "ok": False,
                "error_code": "AUTH_REQUIRED",
                "say": "Please verify your student ID and 5-digit postal code first.",
                "agent_action": "Ask the learner for student_id and 5-digit ZIP and call verify_student.",
            }
        if isinstance(args, dict) and "student_id" in args and args["student_id"] != ctx.get("student_id"):
            return {
                "ok": False,
                "error_code": "IDOR_BLOCKED",
                "say": "For security, I can only access the verified learner account in this session.",
                "agent_action": "Refuse cross-account access politely.",
            }

    if tool_name == "book_fde_session" and not ctx.get("disclosure_delivered", False):
        return {
            "ok": False,
            "error_code": "DISCLOSURE_REQUIRED",
            "say": "Policy disclosure must be delivered before booking.",
            "agent_action": "Wait for verbatim disclosure delivery.",
        }
    return None
