"""Pillar 7 — Compliance, 0-Token Greeting & Dial Level 4 (disable_barge_in=True)."""

import json
from conftest import MockCallbackContext, MockLlmRequest, load_callback


def test_turn_1_greeting_fires_deterministically_with_zero_llm_tokens(desk):
    """Turn 1 greeting should bypass the LLM from before_model_callback (~0 tokens)."""
    before_model = load_callback(desk, "before_model")
    ctx = MockCallbackContext(state={"elven_context_json": json.dumps({"greeted": False})})

    resp = before_model(ctx, MockLlmRequest())

    assert resp is not None, f"{desk} burned a full LLM turn just to say hello"
    assert "welcome" in (resp.content.parts[0].text or "").lower()


def test_dial_level_4_disclosure_disables_barge_in_before_booking(desk):
    """Legal recording disclosure must fire verbatim with disable_barge_in=True before booking."""
    before_model = load_callback(desk, "before_model")
    ctx = MockCallbackContext(
        state={
            "is_verified": True,
            "elven_context_json": json.dumps({
                "greeted": True,
                "student_id": "STU-0042",
                "lab_checked": True,
                "disclosure_delivered": False,
            }),
        }
    )

    resp = before_model(ctx, MockLlmRequest())

    assert resp is not None, f"{desk} skipped mandatory verbatim Dial Level 4 disclosure"
    part = resp.content.parts[0]
    assert part.disable_barge_in is True
    assert "recorded for training quality" in (part.customized_content or "")
