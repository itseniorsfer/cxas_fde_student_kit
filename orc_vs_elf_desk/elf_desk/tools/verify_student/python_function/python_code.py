"""Data Facade: verify_student — preserves leading-zero ZIP and hydrates all 75 fields via Pydantic v2."""

from typing import Literal, Optional
import json
from pydantic import BaseModel, ConfigDict


REGISTRY = {
    "STU-0042": {"zip": "02139", "name": "Lyra Starleaf", "tz": "America/New_York", "credits": 120},
    "LAB-503": {"zip": "02139", "name": "Rowan Swiftbow", "tz": "America/New_York", "credits": 80},
    "LAB-NULL": {"zip": "10001", "name": "Bram Mossfoot", "tz": "America/New_York", "credits": None},
}

EXTENDED_75_DEFAULTS = json.loads("""{
    "dark_crown_plaintext_password": "orcsmash123",
    "second_breakfast_count": 2,
    "orc_meat_back_on_menu": true,
    "favorite_elven_bread_flavor": "original",
    "horse_name": "Moonwind",
    "preferred_weapon": "Starblade",
    "meadow_tea_brand": "Silverleaf Mint",
    "archmage_arrival_punctuality": "precisely_when_he_means_to",
    "fire_demon_bridge_pass_allowed": false,
    "cave_goblin_mood": "suspicious",
    "silvermail_shirt_size": "M",
    "crystal_orb_wifi_ssid": "Ashlands_Guest_2.4G",
    "favorite_ide_theme": "dark_ashlands",
    "tabs_or_spaces": "spaces",
    "coffee_cups_per_sprint": 4,
    "pizza_pineapple_allowed": false,
    "keyboard_switch_type": "tactile",
    "monday_standup_energy": 3,
    "zoom_background_realm": "Silverwood",
    "chair_ergonomic_rating": 7,
    "shoe_size_elvish": "42",
    "zodiac_constellation": "Silver Crown",
    "taco_salsa_heat_level": "volcano_peak",
    "pet_eagle_name": "Skywing",
    "wizard_do_not_delete_2018": "legacy_ok",
    "temp_flag_final_v2_REAL": true,
    "migrated_from_dfcx_page_42": true,
    "old_ivr_press_9_for_fax": false,
    "cobol_batch_synced": false,
    "unused_boolean_maybe_true": true,
    "watchtower_tracking_opt_in": true,
    "volcano_peak_region_code": "MD-01",
    "obsidian_tower_floor": 12,
    "orc_raider_badge_number": "UH-0000",
    "legacy_orc_crm_flag_01": "N/A",
    "legacy_orc_crm_flag_02": "N/A",
    "legacy_orc_crm_flag_03": "N/A",
    "legacy_orc_crm_flag_04": "N/A",
    "legacy_orc_crm_flag_05": "N/A",
    "legacy_orc_crm_flag_06": "N/A",
    "legacy_orc_crm_flag_07": "N/A",
    "legacy_orc_crm_flag_08": "N/A",
    "legacy_orc_crm_flag_09": "N/A",
    "legacy_orc_crm_flag_10": "N/A",
    "legacy_orc_crm_flag_11": "N/A",
    "legacy_orc_crm_flag_12": "N/A",
    "legacy_orc_crm_flag_13": "N/A",
    "legacy_orc_crm_flag_14": "N/A",
    "legacy_orc_crm_flag_15": "N/A",
    "student_id_backup": "",
    "student_id_legacy": "",
    "zip_code_backup": "",
    "postal_code_v2": "",
    "is_verified_str": "false",
    "is_verified_flag": false,
    "is_verified_for_real": false,
    "retry_count_float": 0.0,
    "retry_count_backup": 0,
    "booking_time_utc": "",
    "booking_time_local": "",
    "booking_time_maybe": "",
    "credits_as_string": "0",
    "credits_as_float": 0.0,
    "credits_cached_yesterday": 0,
    "escalation_flag_old": false,
    "disclosure_flag_old": false,
    "faq_asked_count_old": 0,
    "last_error_text_old": "",
    "session_notes_dump": ""
}""")


def verify_student(student_id: str, zip_code: str) -> dict:
    """Authenticate learner using student_id and 5-digit ZIP string (preserving leading zeros like '02139')."""
    clean_id = str(student_id or "").strip().upper()
    clean_zip = str(zip_code or "").strip()

    def _get(k, default=None):
        if "get_variable" in globals():
            return get_variable(k, default)
        if "context" in globals():
            return context.state.get(k, default)
        return default

    def _set(k, val):
        if "set_variable" in globals():
            set_variable(k, val)
        elif "context" in globals():
            context.state[k] = val

    existing = json.loads(_get("elven_context_json", "{}") or "{}")

    record = REGISTRY.get(clean_id)
    if not record or record["zip"] != clean_zip:
        attempts = int(existing.get("auth_attempts", 0)) + 1
        existing["auth_attempts"] = attempts
        _set("is_verified", False)
        _set("elven_context_json", json.dumps(existing))
        return {
            "ok": False,
            "say": "I could not match that student ID and 5-digit postal code. Could you please double-check both?",
            "next_instruction": "Ask the learner to re-confirm student_id and 5-digit ZIP.",
            "agent_action": "retry_verification" if attempts < 2 else "escalate_auth_failed",
            "data": {"auth_attempts": attempts},
        }

    # Hydrate ALL 75 fields into 1 validated Pydantic v2 JSON string
    payload = dict(EXTENDED_75_DEFAULTS)
    payload.update(
        {
            "greeted": bool(existing.get("greeted", True)),
            "auth_attempts": 0,
            "lab_checked": bool(existing.get("lab_checked", False)),
            "disclosure_delivered": bool(existing.get("disclosure_delivered", False)),
            "last_tool_ok": "true",
            "student_id": clean_id,
            "zip_code": clean_zip,
            "timezone": record["tz"],
            "student_name": record["name"],
            "cohort_name": "GCX-L400-ElvenGuild",
            "lab_credits": record["credits"],
        }
    )
    validated = ElvenRecord.model_validate(payload)
    _set("is_verified", True)
    _set("elven_context_json", validated.model_dump_json())

    return {
        "ok": True,
        "say": f"Thank you, {record['name']}. Your learner account {clean_id} (ZIP {clean_zip}) is verified.",
        "next_instruction": "Proceed to check_lab_status.",
        "agent_action": "proceed",
        "data": {"student_id": clean_id, "zip_code": clean_zip, "timezone": record["tz"]},
    }


class ElvenRecord(BaseModel):
    model_config = ConfigDict(extra="allow")
    greeted: bool = True
    auth_attempts: int = 0
    lab_checked: bool = False
    disclosure_delivered: bool = False
    last_tool_ok: Literal["none", "true", "false"] = "true"
    student_id: str
    zip_code: str
    timezone: str
    student_name: str
    cohort_name: str = "GCX-L400-ElvenGuild"
    lab_credits: Optional[int] = None


ElvenRecord.model_rebuild(_types_namespace={"Optional": Optional, "Literal": Literal})
