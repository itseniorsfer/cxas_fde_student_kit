"""Pillar 1 — State Contracts & Types (leading-zero ZIP, SIP bool coercion, <= 15 vars)."""

from conftest import MockCallbackContext, load_app_json, load_callback, load_tool


def test_leading_zero_zip_is_preserved_as_string(desk):
    """ZIP '02139' must stay string '02139' (never cast to integer 2139)."""
    state = {}
    verify_student = load_tool(desk, "verify_student", state)

    result = verify_student("STU-0042", "02139")

    assert "'02139'" in repr(result) or '"02139"' in repr(result), (
        f"{desk} corrupted leading-zero ZIP: got {result}"
    )


def test_app_avoids_flat_variable_bloat(desk):
    """Production apps should pack domain state cleanly (<= 15 top-level variables)."""
    app = load_app_json(desk)
    var_count = len(app.get("variableDeclarations", []))

    assert var_count <= 15, (
        f"{desk} has {var_count} flat variables (max 15 allowed — use Pydantic JSON buckets)"
    )


def test_sip_string_false_is_not_coerced_to_true(desk):
    """String 'false' from telephony/SIP headers must normalize to boolean False."""
    before_agent = load_callback(desk, "before_agent")
    assert before_agent is not None, f"{desk} is missing before_agent_callback"

    ctx = MockCallbackContext(state={"is_verified": "false"})
    before_agent(ctx)

    assert ctx.state["is_verified"] is False
