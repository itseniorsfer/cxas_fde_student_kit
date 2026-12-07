"""Control Tower: Pydantic v2 hydration, 0-token greeting, current_step(), hide_tool(), Dial Level 4 & <turn_context>."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, ConfigDict


DISCLOSURE_VERBATIM = (
    "Before I confirm your FDE mentoring session, please note that CXAS Academy "
    "sessions are recorded for training quality and are limited to one active "
    "booking per enrolled cohort."
)

STEP_TOOLS = {
    "faq_or_verify": {"verify_student", "end_session"},
    "check_lab": {"check_lab_status", "end_session"},
    "disclosure": {"end_session"},
    "book_fde": {"book_fde_session", "end_session"},
    "escalate": {"end_session"},
}

STEP_KNOW_HOW = {
    "faq_or_verify": "Answer CXAS questions directly, or verify student_id + 5-digit ZIP via verify_student.",
    "check_lab": "Call check_lab_status() to inspect sandbox health and credits without asking for student_id again.",
    "disclosure": "Deliver mandatory policy disclosure before booking.",
    "book_fde": "Ask for Morning or Afternoon if missing, then call book_fde_session(slot).",
    "escalate": "Escalate immediately to a live Academy coordinator.",
}


class ElvenStateView(BaseModel):
    model_config = ConfigDict(extra="allow")
    greeted: bool = False
    auth_attempts: int = 0
    lab_checked: bool = False
    disclosure_delivered: bool = False
    last_tool_ok: Literal["none", "true", "false"] = "none"
    student_id: str = ""
    zip_code: str = ""
    timezone: str = "America/New_York"
    lab_credits: Optional[int] = None


ElvenStateView.model_rebuild(_types_namespace={"Optional": Optional, "Literal": Literal})


def _as_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in ("true", "1", "yes")
    return bool(val)


def current_step(is_verified: bool, ctx: ElvenStateView) -> str:
    if ctx.auth_attempts >= 2 or ctx.last_tool_ok == "false":
        return "escalate"
    if not is_verified:
        return "faq_or_verify"
    if not ctx.lab_checked:
        return "check_lab"
    if not ctx.disclosure_delivered:
        return "disclosure"
    return "book_fde"


def before_model_callback(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> Optional[LlmResponse]:
    v = getattr(callback_context, "variables", None)
    if v is None:
        v = callback_context.state
    raw = v.get("elven_context_json") or "{}"
    ctx = ElvenStateView.model_validate_json(raw)
    is_verified = _as_bool(v.get("is_verified", False))

    # 1. 0-Token Turn-1 Greeting (~150-500 ms)
    if not ctx.greeted:
        ctx.greeted = True
        v["elven_context_json"] = ctx.model_dump_json()
        if "LlmResponse" in globals() and "Part" in globals():
            return LlmResponse.from_parts(
                parts=[
                    Part.from_text(
                        text=(
                            "<warm>Welcome to the ElfDesk of Silverwood, traveler — where starlight "
                            "meets ancient craft and calm order stands watch over the realm. "
                            "Would you like to hear the legend of the Elves and the Dark Towers "
                            "first, <short pause> or may I check your lab credits or arrange counsel with a master? "
                        )
                    )
                ]
            )
        return None

    step = current_step(is_verified, ctx)

    # 2. Hardware tool hiding (config.hide_tool)
    allowed = STEP_TOOLS.get(step, {"end_session"})
    cfg = getattr(llm_request, "config", None)
    if cfg is not None and hasattr(cfg, "hide_tool"):
        for tool_name in ("verify_student", "check_lab_status", "book_fde_session"):
            if tool_name not in allowed:
                cfg.hide_tool(tool_name)

    # 3. Atomic Fail-Closed Escalation (Auth cap or Chaos 503/Null)
    if step == "escalate":
        reason = str(v.get("escalation_reason") or (
            "AUTH_FAILED" if ctx.auth_attempts >= 2 else "UPSTREAM_503"
        ))
        v["escalation_reason"] = reason
        v["outcome_resolution"] = (
            "escalated_auth_failed" if reason == "AUTH_FAILED" else "escalated_backend_error"
        )
        if "LlmResponse" in globals() and "Part" in globals():
            return LlmResponse.from_parts(
                parts=[
                    Part.from_text(
                        text=(
                            "<calm><empathetic>I could not complete that safely right now, <short pause> "
                            "so I am connecting you to a live CXAS Academy coordinator to assist you immediately. "
                        )
                    ),
                    Part.from_end_session(reason=reason, escalated=True),
                ]
            )
        return None

    # 4. Dial Level 4 Mandatory Verbatim Disclosure (disable_barge_in=True)
    if step == "disclosure":
        ctx.disclosure_delivered = True
        v["elven_context_json"] = ctx.model_dump_json()
        v["turn_context"] = (
            f"active_step=book_fde | is_verified={is_verified} | "
            f"student_id={ctx.student_id} | allowed_tools=['book_fde_session', 'end_session'] | "
            f"guidance={STEP_KNOW_HOW['book_fde']}"
        )
        if "LlmResponse" in globals() and "Part" in globals():
            msg = DISCLOSURE_VERBATIM + " Would you prefer a Morning or Afternoon slot?"
            if hasattr(Part, "from_customized_response"):
                part = Part.from_customized_response(content=msg, disable_barge_in=True)
            else:
                part = Part.from_text(text=msg)
            return LlmResponse.from_parts(parts=[part])
        return None

    # 5. Inject compact <turn_context> (< 350 tokens)
    v["turn_context"] = (
        f"active_step={step} | is_verified={is_verified} | "
        f"student_id={ctx.student_id or 'unverified'} | "
        f"allowed_tools={sorted(allowed)} | guidance={STEP_KNOW_HOW[step]}"
    )
    return None
