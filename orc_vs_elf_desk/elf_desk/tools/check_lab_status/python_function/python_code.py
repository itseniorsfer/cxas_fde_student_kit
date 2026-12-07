"""Data Facade: check_lab_status — Anti-IDOR, strips raw secrets, Fail-Closed on 503 / Null."""

import json


def check_lab_status() -> dict:
    """Check lab sandbox health and remaining credits for the verified session learner."""
    def _get(k, default=None):
        if "get_variable" in globals():
            return get_variable(k, default)
        if "context" in globals():
            return context.state.get(k, default)
        return default

    def _set(k, val):
        if "set_variable" in globals():
            set_variable(k, val)
        elif "context" in globals():
            context.state[k] = val

    ctx = json.loads(_get("elven_context_json", "{}") or "{}")
    student_id = ctx.get("student_id", "")

    if not student_id:
        return {
            "ok": False,
            "escalation_reason": "AUTH_REQUIRED",
            "say": "Please verify your learner account first.",
            "next_instruction": "Ask the learner to verify first.",
            "agent_action": "require_auth",
            "data": {},
        }

    if student_id == "LAB-503":
        _set("escalation_reason", "UPSTREAM_503")
        _set("outcome_resolution", "escalated_backend_error")
        return {
            "ok": False,
            "escalation_reason": "UPSTREAM_503",
            "say": "Our lab status service is temporarily unavailable.",
            "next_instruction": "Escalate immediately without guessing lab status.",
            "agent_action": "escalate_upstream_503",
            "data": {},
        }

    if student_id == "LAB-NULL":
        _set("escalation_reason", "NULL_PAYLOAD")
        _set("outcome_resolution", "escalated_backend_error")
        return {
            "ok": False,
            "escalation_reason": "NULL_PAYLOAD",
            "say": "Your lab credit balance could not be read reliably right now.",
            "next_instruction": "Never claim 0 credits; escalate immediately.",
            "agent_action": "escalate_null_payload",
            "data": {},
        }

    credits = ctx.get("lab_credits", 120)
    _set("outcome_resolution", "lab_checked")
    return {
        "ok": True,
        "say": f"Your CXAS sandbox for {student_id} is healthy and active with {credits} lab credits remaining.",
        "next_instruction": "Offer to book a 30-minute FDE mentoring session.",
        "agent_action": "offer_booking",
        "data": {"student_id": student_id, "sandbox_status": "ACTIVE", "credits_remaining": credits},
    }
