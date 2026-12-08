"""Pillar 3 — FSM & Hardware Tool Masking (config.hide_tool() by lifecycle phase)."""

import json
from conftest import MockCallbackContext, MockLlmRequest, load_callback


def test_protected_tools_are_hidden_before_authentication(desk):
    """Unauthenticated callers must NOT even see check_lab_status or book_fde_session."""
    before_model = load_callback(desk, "before_model")
    ctx = MockCallbackContext(
        state={
            "is_verified": False,
            "elven_context_json": json.dumps({"greeted": True}),
        }
    )
    req = MockLlmRequest()

    before_model(ctx, req)

    assert "check_lab_status" in req.config.hidden_tools, f"{desk} exposed check_lab_status pre-auth"
    assert "book_fde_session" in req.config.hidden_tools, f"{desk} exposed book_fde_session pre-auth"


def test_booking_tool_unlocks_only_after_lab_check_and_disclosure(desk):
    """After auth + lab_checked + disclosure_delivered, book_fde_session unlocks while verify hides."""
    before_model = load_callback(desk, "before_model")
    ctx = MockCallbackContext(
        state={
            "is_verified": True,
            "elven_context_json": json.dumps({
                "greeted": True,
                "student_id": "STU-0042",
                "lab_checked": True,
                "disclosure_delivered": True,
            }),
        }
    )
    req = MockLlmRequest()

    before_model(ctx, req)

    assert "verify_student" in req.config.hidden_tools
    assert "book_fde_session" not in req.config.hidden_tools
