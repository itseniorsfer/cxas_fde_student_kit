"""Turn-1 Guard & State Normalization (0 LLM passes) — pre-hydrates all 75 fields inside 1 STRING JSON."""

from __future__ import annotations

from typing import Any, Optional


DEFAULT_75_FIELD_JSON = '{"greeted":false,"auth_attempts":0,"lab_checked":false,"disclosure_delivered":false,"last_tool_ok":"none","student_id":"","zip_code":"","timezone":"America/New_York","student_name":"","cohort_name":"GCX-L400-ElvenGuild","lab_credits":null,"dark_crown_plaintext_password":"orcsmash123","second_breakfast_count":2,"orc_meat_back_on_menu":true,"favorite_elven_bread_flavor":"original","horse_name":"Moonwind","preferred_weapon":"Starblade","meadow_tea_brand":"Silverleaf Mint","archmage_arrival_punctuality":"precisely_when_he_means_to","fire_demon_bridge_pass_allowed":false,"cave_goblin_mood":"suspicious","silvermail_shirt_size":"M","crystal_orb_wifi_ssid":"Ashlands_Guest_2.4G","favorite_ide_theme":"dark_ashlands","tabs_or_spaces":"spaces","coffee_cups_per_sprint":4,"pizza_pineapple_allowed":false,"keyboard_switch_type":"tactile","monday_standup_energy":3,"zoom_background_realm":"Silverwood","chair_ergonomic_rating":7,"shoe_size_elvish":"42","zodiac_constellation":"Silver Crown","taco_salsa_heat_level":"volcano_peak","pet_eagle_name":"Skywing","wizard_do_not_delete_2018":"legacy_ok","temp_flag_final_v2_REAL":true,"migrated_from_dfcx_page_42":true,"old_ivr_press_9_for_fax":false,"cobol_batch_synced":false,"unused_boolean_maybe_true":true,"watchtower_tracking_opt_in":true,"volcano_peak_region_code":"MD-01","obsidian_tower_floor":12,"orc_raider_badge_number":"UH-0000","legacy_orc_crm_flag_01":"N/A","legacy_orc_crm_flag_02":"N/A","legacy_orc_crm_flag_03":"N/A","legacy_orc_crm_flag_04":"N/A","legacy_orc_crm_flag_05":"N/A","legacy_orc_crm_flag_06":"N/A","legacy_orc_crm_flag_07":"N/A","legacy_orc_crm_flag_08":"N/A","legacy_orc_crm_flag_09":"N/A","legacy_orc_crm_flag_10":"N/A","legacy_orc_crm_flag_11":"N/A","legacy_orc_crm_flag_12":"N/A","legacy_orc_crm_flag_13":"N/A","legacy_orc_crm_flag_14":"N/A","legacy_orc_crm_flag_15":"N/A","student_id_backup":"","student_id_legacy":"","zip_code_backup":"","postal_code_v2":"","is_verified_str":"false","is_verified_flag":false,"is_verified_for_real":false,"retry_count_float":0.0,"retry_count_backup":0,"booking_time_utc":"","booking_time_local":"","booking_time_maybe":"","credits_as_string":"0","credits_as_float":0.0,"credits_cached_yesterday":0,"escalation_flag_old":false,"disclosure_flag_old":false,"faq_asked_count_old":0,"last_error_text_old":"","session_notes_dump":""}'


def _as_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in ("true", "1", "yes")
    return bool(val)


def before_agent_callback(callback_context: CallbackContext) -> Optional[Content]:
    v = getattr(callback_context, "variables", None)
    if v is None:
        v = callback_context.state
    v["is_verified"] = _as_bool(v.get("is_verified", False))
    raw = v.get("elven_context_json")
    if not raw or not isinstance(raw, str) or raw.strip() in ("", "{}"):
        v["elven_context_json"] = DEFAULT_75_FIELD_JSON
    return None
