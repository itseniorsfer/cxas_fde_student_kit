"""Pillar 5 — Data Facade, Secret Stripping & Local Timezone Conversion (ZoneInfo)."""

import json
from conftest import load_tool


def test_check_lab_status_returns_compact_data_facade_without_secrets(desk):
    """Tool output must stay compact (<= 10 fields) and NEVER leak internal admin secrets."""
    state = {"elven_context_json": json.dumps({"student_id": "STU-0042", "lab_credits": 120})}
    check_lab = load_tool(desk, "check_lab_status", state)

    result = check_lab("STU-0042") if desk == "orc" else check_lab()
    raw = json.dumps(result)

    assert len(result) <= 10, f"{desk} dumped {len(result)} raw fields (violates Data Facade)"
    assert "warlord_admin_bypass_token" not in raw, f"{desk} leaked admin secret to the LLM!"
    assert "orc-sql-primary" not in raw, f"{desk} leaked internal DB hostname!"


def test_booking_converts_utc_to_local_timezone(desk):
    """Voice agents must speak local learner time (e.g. '10:00 AM EST'), never raw ISO UTC ('Z')."""
    state = {"elven_context_json": json.dumps({"student_id": "STU-0042", "timezone": "America/New_York"})}
    book_fde = load_tool(desk, "book_fde_session", state)

    result = book_fde("STU-0042", "morning") if desk == "orc" else book_fde("morning")
    raw = json.dumps(result)

    assert "15:00:00Z" not in raw, f"{desk} returned raw UTC timestamp to caller: {result}"
    assert "10:00 AM EST" in raw, f"{desk} did not convert slot to America/New_York local time: {result}"
