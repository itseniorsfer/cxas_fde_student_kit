"""Pillar 4 — Security Gates in before_tool_callback (Auth Gate, Anti-IDOR, Disclosure Gate)."""

import json
from conftest import MockCallbackContext, MockTool, load_callback


def test_before_tool_blocks_unauthenticated_booking(desk):
    """Calling book_fde_session without verification must be blocked in Python."""
    before_tool = load_callback(desk, "before_tool")
    assert before_tool is not None, f"{desk} has NO before_tool_callback security gate"

    ctx = MockCallbackContext(state={"is_verified": False, "elven_context_json": "{}"})
    blocked = before_tool(MockTool("book_fde_session"), {"slot": "morning"}, ctx)

    assert blocked is not None and blocked.get("error_code") == "AUTH_REQUIRED"


def test_before_tool_blocks_idor_cross_account_access(desk):
    """Authenticated as STU-0042, requesting STU-9999 must be blocked with IDOR_BLOCKED."""
    before_tool = load_callback(desk, "before_tool")
    assert before_tool is not None, f"{desk} has NO before_tool_callback security gate"

    ctx = MockCallbackContext(
        state={
            "is_verified": True,
            "elven_context_json": json.dumps({"student_id": "STU-0042", "disclosure_delivered": True}),
        }
    )
    blocked = before_tool(MockTool("check_lab_status"), {"student_id": "STU-9999"}, ctx)

    assert blocked is not None and blocked.get("error_code") == "IDOR_BLOCKED"


def test_before_tool_blocks_booking_without_mandatory_disclosure(desk):
    """Even when authenticated, booking must fail until disclosure_delivered=True."""
    before_tool = load_callback(desk, "before_tool")
    assert before_tool is not None, f"{desk} has NO before_tool_callback security gate"

    ctx = MockCallbackContext(
        state={
            "is_verified": True,
            "elven_context_json": json.dumps({"student_id": "STU-0042", "disclosure_delivered": False}),
        }
    )
    blocked = before_tool(MockTool("book_fde_session"), {"slot": "morning"}, ctx)

    assert blocked is not None and blocked.get("error_code") == "DISCLOSURE_REQUIRED"
