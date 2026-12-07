"""Reusable L400 Agent Control Plane Starter Template.

Framework-agnostic deterministic scaffold (Pydantic v2 + Pure DSM + Tool Masking
+ Prefix-Cache-safe turn_context) ready for CX Agent Studio, Google ADK, or LangGraph.
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict

Step = Literal["verify", "precheck", "disclosure", "action", "complete", "escalate"]


class AgentState(BaseModel):
    """Typed domain & control state stored inside a single JSON session variable."""

    model_config = ConfigDict(extra="allow")

    greeted: bool = False
    is_verified: bool = False
    user_requested_human: bool = False
    auth_attempts: int = 0
    precheck_done: bool = False
    disclosure_delivered: bool = False
    action_done: bool = False
    tool_in_flight: bool = False
    last_tool_ok: Literal["none", "true", "false"] = "none"
    account_id: str = ""
    zip_code: str = ""  # Always str to preserve leading zeros (e.g., "02139")

    @property
    def masked_account(self) -> str:
        return f"ending in {self.account_id[-4:]}" if len(self.account_id) >= 4 else "unverified"


AgentState.model_rebuild(_types_namespace={"Optional": Optional, "Literal": Literal})

STEP_TOOLS: dict[Step, set[str]] = {
    "verify": {"verify_user", "request_human", "end_session"},
    "precheck": {"run_precheck", "request_human", "end_session"},
    "disclosure": {"end_session"},  # 0-token preempt in before_model_callback
    "action": {"execute_action", "request_human", "end_session"},
    "complete": {"end_session"},
    "escalate": {"end_session"},  # 0-token preempt in before_model_callback
}

TASK_KNOW_HOW: dict[Step, str] = {
    "verify": "Ask for the user's account ID and 5-digit postal code, then call verify_user.",
    "precheck": "Call run_precheck() using verified session state and relay its 'say' field.",
    "action": "Confirm the required preference and call execute_action().",
    "complete": "Confirm completion briefly and deliver a warm spoken farewell before end_session.",
}


def as_bool(val: Any) -> bool:
    """Safely parse SIP/Protobuf boolean strings ('false', '0', 'true', '1')."""
    if isinstance(val, bool):
        return val
    return str(val or "").strip().lower() in ("true", "1", "yes")


def as_int(val: Any, default: int = 0) -> int:
    """Safely parse Protobuf float-coerced integers (e.g., 2.0 -> 2)."""
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return default


def unwrap_tool_response(tool_response: Any) -> dict[str, Any]:
    """Unwrap CES {'result': {...}} envelope safely (Fail-Closed)."""
    if not isinstance(tool_response, dict):
        return {}
    inner = tool_response.get("result", tool_response)
    return inner if isinstance(inner, dict) else {}


def is_tool_ok(tool_response: Any) -> bool:
    """Strict Fail-Closed boolean identity check."""
    return unwrap_tool_response(tool_response).get("ok") is True


def current_step(state: AgentState, llm_steps: int = 0) -> Step:
    """Pure, deterministic state machine (100% unit-testable without an LLM)."""
    # 1. Circuit breakers (Explicit + Implicit) — Priority #1
    if state.user_requested_human:
        return "escalate"
    if state.auth_attempts >= 2 or state.last_tool_ok == "false" or llm_steps >= 5:
        return "escalate"

    # 2. Business DAG prerequisites
    if not state.is_verified:
        return "verify"
    if not state.precheck_done:
        return "precheck"
    if not state.disclosure_delivered:
        return "disclosure"
    if not state.action_done:
        return "action"
    return "complete"


def build_turn_context(state: AgentState, step: Step, allowed: set[str]) -> str:
    """Build compact (< 350 tokens) per-turn guidance placed at the bottom of instruction.txt."""
    flight_note = (
        " | tool_in_flight=true (do not re-trigger or fabricate results)"
        if state.tool_in_flight
        else ""
    )
    return (
        f"step: {step}\n"
        f"account_masked: {state.masked_account}\n"
        f"allowed_tools: {', '.join(sorted(allowed))}\n"
        f"know_how: {TASK_KNOW_HOW.get(step, '')}{flight_note}"
    )
