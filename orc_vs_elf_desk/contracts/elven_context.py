"""Canonical Pydantic v2 State Contract for ElfDesk (Silverwood L400).

Holds ALL 75 learner profile fields (100% data parity with OrcDesk's 75 flat app.json variables)
plus 5 typed runtime control flags inside ONE single STRING JSON variable (`elven_context_json`).
"""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict


class ElvenContext(BaseModel):
    model_config = ConfigDict(extra="ignore")

    # --- 5 Typed Runtime Control Flags (replaces brittle Protobuf flat flags) ---
    greeted: bool = False
    auth_attempts: int = 0
    lab_checked: bool = False
    disclosure_delivered: bool = False
    last_tool_ok: Literal["none", "true", "false"] = "none"

    # --- Exact 75 Learner Profile Fields (100% parity with OrcDesk) ---
    student_id: str = ''
    zip_code: str = ""
    timezone: str = 'America/New_York'
    student_name: str = ''
    cohort_name: str = 'GCX-L400-ElvenGuild'
    lab_credits: Optional[int] = None
    dark_crown_plaintext_password: str = 'orcsmash123'
    second_breakfast_count: int = 2
    orc_meat_back_on_menu: bool = True
    favorite_elven_bread_flavor: str = 'original'
    horse_name: str = 'Moonwind'
    preferred_weapon: str = 'Starblade'
    meadow_tea_brand: str = 'Silverleaf Mint'
    archmage_arrival_punctuality: str = 'precisely_when_he_means_to'
    fire_demon_bridge_pass_allowed: bool = False
    cave_goblin_mood: str = 'suspicious'
    silvermail_shirt_size: str = 'M'
    crystal_orb_wifi_ssid: str = 'Ashlands_Guest_2.4G'
    favorite_ide_theme: str = 'dark_ashlands'
    tabs_or_spaces: str = 'spaces'
    coffee_cups_per_sprint: int = 4
    pizza_pineapple_allowed: bool = False
    keyboard_switch_type: str = 'tactile'
    monday_standup_energy: int = 3
    zoom_background_realm: str = 'Silverwood'
    chair_ergonomic_rating: int = 7
    shoe_size_elvish: str = '42'
    zodiac_constellation: str = 'Silver Crown'
    taco_salsa_heat_level: str = 'volcano_peak'
    pet_eagle_name: str = 'Skywing'
    wizard_do_not_delete_2018: str = 'legacy_ok'
    temp_flag_final_v2_REAL: bool = True
    migrated_from_dfcx_page_42: bool = True
    old_ivr_press_9_for_fax: bool = False
    cobol_batch_synced: bool = False
    unused_boolean_maybe_true: bool = True
    watchtower_tracking_opt_in: bool = True
    volcano_peak_region_code: str = 'MD-01'
    obsidian_tower_floor: int = 12
    orc_raider_badge_number: str = 'UH-0000'
    legacy_orc_crm_flag_01: str = 'N/A'
    legacy_orc_crm_flag_02: str = 'N/A'
    legacy_orc_crm_flag_03: str = 'N/A'
    legacy_orc_crm_flag_04: str = 'N/A'
    legacy_orc_crm_flag_05: str = 'N/A'
    legacy_orc_crm_flag_06: str = 'N/A'
    legacy_orc_crm_flag_07: str = 'N/A'
    legacy_orc_crm_flag_08: str = 'N/A'
    legacy_orc_crm_flag_09: str = 'N/A'
    legacy_orc_crm_flag_10: str = 'N/A'
    legacy_orc_crm_flag_11: str = 'N/A'
    legacy_orc_crm_flag_12: str = 'N/A'
    legacy_orc_crm_flag_13: str = 'N/A'
    legacy_orc_crm_flag_14: str = 'N/A'
    legacy_orc_crm_flag_15: str = 'N/A'
    student_id_backup: str = ''
    student_id_legacy: str = ''
    zip_code_backup: str = ''
    postal_code_v2: str = ''
    is_verified_str: str = 'false'
    is_verified_flag: bool = False
    is_verified_for_real: bool = False
    retry_count_float: float = 0.0
    retry_count_backup: int = 0
    booking_time_utc: str = ''
    booking_time_local: str = ''
    booking_time_maybe: str = ''
    credits_as_string: str = '0'
    credits_as_float: float = 0.0
    credits_cached_yesterday: int = 0
    escalation_flag_old: bool = False
    disclosure_flag_old: bool = False
    faq_asked_count_old: int = 0
    last_error_text_old: str = ''
    session_notes_dump: str = ''


ElvenContext.model_rebuild(_types_namespace={"Optional": Optional, "Literal": Literal})


def default_elven_payload(student_id: str = "STU-0042", zip_code: str = "02139") -> dict:
    """Return a full 75-field student profile dictionary for apples-to-apples testing & benchmarks."""
    ctx = ElvenContext(
        student_id=student_id,
        zip_code=zip_code,
        timezone="America/New_York",
        student_name="Lyra Starleaf",
        lab_credits=120 if student_id == "STU-0042" else None,
    )
    return ctx.model_dump()
