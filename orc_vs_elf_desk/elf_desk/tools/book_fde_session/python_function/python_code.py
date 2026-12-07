"""Data Facade: book_fde_session — Anti-IDOR + Law 6 IANA Timezone conversion."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import json


def book_fde_session(slot: str) -> dict:
    """Book a Morning or Afternoon FDE mentoring session in the verified learner's local timezone."""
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
    tz_name = ctx.get("timezone", "America/New_York")

    if not student_id:
        return {
            "ok": False,
            "say": "Please verify your learner account before booking.",
            "next_instruction": "Verify identity first.",
            "agent_action": "require_auth",
            "data": {},
        }

    norm_slot = str(slot or "").strip().lower()
    if norm_slot not in ("morning", "afternoon"):
        return {
            "ok": False,
            "say": "Please choose either the Morning or Afternoon mentoring slot.",
            "next_instruction": "Ask the learner to choose Morning or Afternoon.",
            "agent_action": "clarify_slot",
            "data": {},
        }

    utc_dt = (
        datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc)
        if norm_slot == "morning"
        else datetime(2026, 12, 4, 20, 0, tzinfo=timezone.utc)
    )
    local_dt = utc_dt.astimezone(ZoneInfo(tz_name))
    local_str = local_dt.strftime("%Y-%m-%d %I:%M %p %Z")
    booking_id = f"FDE-{student_id[-4:]}-{'AM' if norm_slot == 'morning' else 'PM'}"

    _set("outcome_resolution", "fde_booked")

    return {
        "ok": True,
        "say": f"Your FDE mentoring session {booking_id} is confirmed for {local_str}.",
        "next_instruction": "Ask if there is anything else before concluding cleanly.",
        "agent_action": "confirm_booking",
        "data": {"booking_id": booking_id, "local_time": local_str, "timezone": tz_name},
    }
