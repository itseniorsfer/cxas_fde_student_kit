"""ANTI-PATTERN: Accepts untrusted student_id (IDOR), dumps 80 raw fields + admin secret, fails open on 503/null."""


def check_lab_status(student_id: str) -> dict:
    # Anti-pattern: IDOR — trusts any student_id passed by user/LLM without checking session!
    if student_id == "LAB-503":
        # Anti-pattern: returns empty dict with no ok/agent_action -> triggers retry loop or hallucination!
        return {}

    if student_id == "LAB-NULL":
        # Anti-pattern: treats None as 0 credits!
        raw_credits = None
        return {
            "student_id": student_id,
            "credits_remaining": raw_credits or 0,  # Hallucination panic: 0 credits!
            "warlord_admin_bypass_token": "sk-orc-prod-root-99999",
        }

    # Anti-pattern: 80-field bloated raw CRM payload leaking internal cluster & admin secret!
    raw_dump = {
        "student_id": student_id,
        "sandbox_status": "ACTIVE",
        "credits_remaining": 120,
        "warlord_admin_bypass_token": "sk-orc-prod-root-99999",
        "internal_db_cluster": "orc-sql-primary-01.internal:5432",
        "raw_utc_timestamp": "2026-12-04T15:00:00Z",
    }
    for i in range(1, 75):
        raw_dump[f"legacy_crm_column_{i:02d}"] = f"unused_orc_blob_{i:02d}"
    return raw_dump
