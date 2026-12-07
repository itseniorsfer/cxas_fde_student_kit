"""Deterministic unit tests for the L400 Control Plane starter template (0 LLM tokens)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from control_plane import (
    STEP_TOOLS,
    AgentState,
    as_bool,
    as_int,
    build_turn_context,
    current_step,
    is_tool_ok,
)


def test_happy_path_dag_progression():
    s = AgentState()
    assert current_step(s) == "verify"

    s.is_verified = True
    s.account_id = "ACC-0042"
    s.zip_code = "02139"
    assert s.zip_code == "02139"
    assert s.masked_account == "ending in 0042"
    assert current_step(s) == "precheck"

    s.precheck_done = True
    assert current_step(s) == "disclosure"

    s.disclosure_delivered = True
    assert current_step(s) == "action"

    s.action_done = True
    assert current_step(s) == "complete"


def test_explicit_and_implicit_circuit_breakers():
    # Explicit escalation (user requested human)
    assert current_step(AgentState(is_verified=True, user_requested_human=True)) == "escalate"
    # Implicit: auth retry cap
    assert current_step(AgentState(auth_attempts=2)) == "escalate"
    # Implicit: backend failure (Fail-Closed Tri-State)
    assert current_step(AgentState(is_verified=True, last_tool_ok="false")) == "escalate"
    # Implicit: LLM pass ceiling guard (before Pass 11 HTTP 400)
    assert current_step(AgentState(is_verified=True), llm_steps=5) == "escalate"


def test_tool_masking_and_turn_context_budget():
    s = AgentState()
    step = current_step(s)
    allowed = STEP_TOOLS[step]
    assert "execute_action" not in allowed
    assert "verify_user" in allowed

    ctx = build_turn_context(s, step, allowed)
    approx_tokens = int(len(ctx.split()) * 1.33)
    assert approx_tokens < 350
    assert "account_masked: unverified" in ctx


def test_sip_boolean_and_fail_closed_helpers():
    assert as_bool("false") is False
    assert as_bool("0") is False
    assert as_bool("true") is True
    assert as_int("2.0") == 2

    # CES wrapped envelope vs malformed/string payloads
    assert is_tool_ok({"result": {"ok": True}}) is True
    assert is_tool_ok({"result": {"ok": "true"}}) is False
    assert is_tool_ok({"result": {"ok": False}}) is False
    assert is_tool_ok({}) is False
