"""Pillar 2 — Audio-Safety & Sandbox Hygiene (text=None voice mode, no C005, C012 return)."""

from conftest import (
    MockCallbackContext,
    MockContent,
    MockFunctionCall,
    MockLlmResponse,
    MockPart,
    callback_path,
    load_callback,
)


def test_no_c005_brittle_keyword_regex_in_before_model(desk):
    """Intent detection must NOT rely on brittle regexes over raw user words (C005)."""
    code = callback_path(desk, "before_model").read_text()

    assert "re.search(" not in code, (
        f"{desk} uses brittle regex intent detection in before_model_callback (anti-pattern C005)"
    )


def test_after_model_handles_voice_only_transcript_and_returns_response(desk):
    """Audio mode sends part.text=None with transcript; silent end_session must return LlmResponse (C012)."""
    after_model = load_callback(desk, "after_model")
    assert after_model is not None, f"{desk} is missing after_model_callback"

    # Case A: voice turn already has transcript (text=None) -> do NOT inject duplicate farewell
    voice_resp = MockLlmResponse.from_parts([
        MockPart(text=None, transcript="Goodbye from Silverwood!"),
        MockPart(function_call=MockFunctionCall(name="end_session")),
    ])
    assert after_model(MockCallbackContext(), voice_resp) is None

    # Case B: silent end_session -> must inject farewell AND explicitly return LlmResponse (C012)
    silent_resp = MockLlmResponse.from_parts([
        MockPart(function_call=MockFunctionCall(name="end_session")),
    ])
    fixed = after_model(MockCallbackContext(), silent_resp)
    assert fixed is not None, f"{desk} mutated response without returning LlmResponse (C012)"
    assert fixed.content.parts[0].text_or_transcript()
