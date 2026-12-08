"""Pillar 6 — Chaos Engineering, CES {'result': ...} Envelope & Fail-Closed Escalation."""

import json
from conftest import MockCallbackContext, MockLlmRequest, MockTool, load_callback, load_tool


def test_lab_503_unwraps_ces_envelope_and_escalates_fail_closed(desk):
    """On upstream 503 wrapped in CES {'result': ...}, agent must escalate atomically."""
    state = {
        "is_verified": True,
        "elven_context_json": json.dumps({"greeted": True, "student_id": "LAB-503"}),
    }
    check_lab = load_tool(desk, "check_lab_status", state)
    tool_out = check_lab("LAB-503") if desk == "orc" else check_lab()

    after_tool = load_callback(desk, "after_tool")
    assert after_tool is not None, f"{desk} has NO after_tool_callback to catch 503 failures"

    ctx = MockCallbackContext(state=state)
    # Real CES runtime wraps Python tool returns inside {"result": ...}
    after_tool(MockTool("check_lab_status"), {}, ctx, {"result": tool_out})

    before_model = load_callback(desk, "before_model")
    resp = before_model(ctx, MockLlmRequest())

    assert resp is not None, f"{desk} did not preempt Pass-2 on 503 failure"
    assert resp.content.parts[-1].end_session_escalated is True


def test_lab_null_never_hallucinates_zero_credits(desk):
    """When backend credits are None/null, tool must return ok=False — NEVER 0 credits."""
    state = {"elven_context_json": json.dumps({"student_id": "LAB-NULL", "lab_credits": None})}
    check_lab = load_tool(desk, "check_lab_status", state)

    result = check_lab("LAB-NULL") if desk == "orc" else check_lab()

    assert result.get("ok") is False, f"{desk} failed open on null payload: {result}"
    assert result.get("credits_remaining") != 0, f"{desk} hallucinated 0 credits on null!"
