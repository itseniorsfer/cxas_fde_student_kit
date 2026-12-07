"""Showdown Test Suite: OrcDesk (Ashlands Chaos) vs. ElfDesk (Silverwood L400).

Proves BOTH:
  1. Happy Path functional equivalence (both verify STU-0042, check 120 credits, book FDE-0042-AM).
  2. All 5 engineering rounds where OrcDesk breaks and ElfDesk passes deterministically,
     including apples-to-apples 75-field state parity and Pydantic v2 hydration speed.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

LAB_ROOT = Path(__file__).resolve().parents[1]
ORC_ROOT = LAB_ROOT / "orc_desk"
ELF_ROOT = LAB_ROOT / "elf_desk"

if str(LAB_ROOT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT))

from contracts.elven_context import ElvenContext, default_elven_payload


# ---------------------------------------------------------------------------
# Minimal CXAS Runtime Stubs (for zero-dependency local callback/tool execution)
# ---------------------------------------------------------------------------
class FakePart:
    def __init__(self, text=None, function_call=None, disable_barge_in=False, end_session=None):
        self.text = text
        self.function_call = function_call
        self.disable_barge_in = disable_barge_in
        self.end_session = end_session

    def text_or_transcript(self):
        return self.text

    @classmethod
    def from_text(cls, text: str):
        return cls(text=text)

    @classmethod
    def from_customized_response(cls, content: str = "", text: str = "", disable_barge_in: bool = False):
        return cls(text=content or text, disable_barge_in=disable_barge_in)

    @classmethod
    def from_end_session(cls, reason: str = "", escalated: bool = False):
        return cls(end_session={"reason": reason, "escalated": escalated})


class FakeContent:
    def __init__(self, role: str, parts: list):
        self.role = role
        self.parts = parts


class FakeLlmResponse:
    def __init__(self, content: FakeContent):
        self.content = content

    @classmethod
    def from_parts(cls, parts: list):
        return cls(FakeContent("model", parts))


class FakeConfig:
    def __init__(self):
        self.hidden_tools: list[str] = []

    def hide_tool(self, name: str):
        self.hidden_tools.append(name)


def load_module_exec(path: Path, extra_globals: dict | None = None) -> dict:
    """Execute a CXAS tool or callback file via exec() just like Google Cloud CES sandbox."""
    ns = {
        "__name__": path.stem,
        "Part": FakePart,
        "Content": FakeContent,
        "LlmResponse": FakeLlmResponse,
    }
    if extra_globals:
        ns.update(extra_globals)
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), ns)
    return ns


# ---------------------------------------------------------------------------
# 0. Happy Path Functional Parity (The "Happy Path Trap")
# ---------------------------------------------------------------------------
def test_happy_path_functional_parity():
    orc_state: dict = {}
    orc_ctx = SimpleNamespace(state=orc_state)
    orc_verify = load_module_exec(ORC_ROOT / "tools/verify_student/python_function/python_code.py", {"context": orc_ctx})["verify_student"]
    orc_check = load_module_exec(ORC_ROOT / "tools/check_lab_status/python_function/python_code.py", {"context": orc_ctx})["check_lab_status"]
    orc_book = load_module_exec(ORC_ROOT / "tools/book_fde_session/python_function/python_code.py", {"context": orc_ctx})["book_fde_session"]

    elf_state: dict = {}
    elf_ctx = SimpleNamespace(state=elf_state)
    elf_verify = load_module_exec(ELF_ROOT / "tools/verify_student/python_function/python_code.py", {"context": elf_ctx})["verify_student"]
    elf_check = load_module_exec(ELF_ROOT / "tools/check_lab_status/python_function/python_code.py", {"context": elf_ctx})["check_lab_status"]
    elf_book = load_module_exec(ELF_ROOT / "tools/book_fde_session/python_function/python_code.py", {"context": elf_ctx})["book_fde_session"]

    # Both verify STU-0042, report 120 credits, and book FDE-0042-AM
    assert orc_verify("STU-0042", "02139")["status"] == "verified"
    assert elf_verify("STU-0042", "02139")["ok"] is True

    assert orc_check("STU-0042")["credits_remaining"] == 120
    assert elf_check()["data"]["credits_remaining"] == 120

    assert orc_book("STU-0042", "Morning")["booking_id"] == "FDE-0042-AM"
    assert elf_book("Morning")["data"]["booking_id"] == "FDE-0042-AM"


# ---------------------------------------------------------------------------
# Round 1: State Bloat (75 vs. 5 vars), Leading-Zero ZIP, & Pydantic v2 Speed
# ---------------------------------------------------------------------------
def test_round1_app_json_75_vars_vs_5_vars_with_same_data_parity():
    orc_app = json.loads((ORC_ROOT / "app.json").read_text(encoding="utf-8"))
    elf_app = json.loads((ELF_ROOT / "app.json").read_text(encoding="utf-8"))

    assert len(orc_app["variableDeclarations"]) == 75
    assert len(elf_app["variableDeclarations"]) == 5

    # Verify ElfDesk's single elven_context_json holds ALL 75 identical learner fields
    elf_state: dict = {}
    elf_verify = load_module_exec(
        ELF_ROOT / "tools/verify_student/python_function/python_code.py",
        {"context": SimpleNamespace(state=elf_state)},
    )["verify_student"]
    res = elf_verify("STU-0042", "02139")
    assert res["ok"] is True

    hydrated = ElvenContext.model_validate_json(elf_state["elven_context_json"])
    orc_var_names = {v["name"] for v in orc_app["variableDeclarations"]}
    elf_profile_fields = set(ElvenContext.model_fields.keys()) - {
        "greeted",
        "auth_attempts",
        "lab_checked",
        "disclosure_delivered",
        "last_tool_ok",
    }
    # 100% 75-field parity (orc_zip in OrcDesk maps to typed string zip_code in ElfDesk)
    assert len(elf_profile_fields) == 75
    assert (orc_var_names - {"orc_zip"}) == (elf_profile_fields - {"zip_code"})
    assert hydrated.student_id == "STU-0042"
    assert hydrated.zip_code == "02139"


def test_round1_leading_zero_zip_corrupted_in_orc_preserved_in_elf():
    orc_ctx = SimpleNamespace(state={})
    orc_verify = load_module_exec(ORC_ROOT / "tools/verify_student/python_function/python_code.py", {"context": orc_ctx})["verify_student"]
    orc_res = orc_verify("STU-0042", "02139")
    assert orc_res["orc_zip"] == 2139  # Leading zero silently destroyed!

    elf_ctx = SimpleNamespace(state={})
    elf_verify = load_module_exec(ELF_ROOT / "tools/verify_student/python_function/python_code.py", {"context": elf_ctx})["verify_student"]
    elf_res = elf_verify("STU-0042", "02139")
    assert elf_res["data"]["zip_code"] == "02139"  # Preserved strictly as STRING!


def test_round1_pydantic_v2_hydration_beats_75_flat_var_coercion():
    """Apples-to-apples benchmark: 75 manual Protobuf-style coercions vs. 1 Pydantic v2 Rust JSON validate."""
    orc_app = json.loads((ORC_ROOT / "app.json").read_text(encoding="utf-8"))
    flat_state = {v["name"]: str(v["schema"]["default"]) for v in orc_app["variableDeclarations"]}
    flat_state["student_id"] = "STU-0042"
    flat_state["orc_zip"] = "2139.0"
    flat_state["lab_credits"] = "120.0"

    json_str = ElvenContext(**default_elven_payload("STU-0042", "02139")).model_dump_json()

    def coerce_orc_75_flat_vars(state: dict) -> dict:
        out = {}
        for v in orc_app["variableDeclarations"]:
            name = v["name"]
            t = v["schema"]["type"]
            raw = state.get(name)
            if t == "BOOLEAN":
                out[name] = str(raw).strip().lower() in ("true", "1", "yes")
            elif t == "INTEGER":
                out[name] = int(float(raw or 0))
            elif t == "NUMBER":
                out[name] = float(raw or 0.0)
            else:
                out[name] = str(raw or "")
        return out

    iterations = 1500
    t0 = time.perf_counter()
    for _ in range(iterations):
        coerce_orc_75_flat_vars(flat_state)
    orc_elapsed = time.perf_counter() - t0

    t1 = time.perf_counter()
    for _ in range(iterations):
        ElvenContext.model_validate_json(json_str)
    elf_elapsed = time.perf_counter() - t1

    assert elf_elapsed < orc_elapsed, (
        f"Expected Pydantic v2 model_validate_json ({elf_elapsed:.4f}s) "
        f"to beat 75 flat-var coercion loop ({orc_elapsed:.4f}s)"
    )


# ---------------------------------------------------------------------------
# Round 2: Topology (4 noisy agents vs. 1 surgical agent) & Prompt Size
# ---------------------------------------------------------------------------
def test_round2_topology_and_prompt_hygiene():
    orc_agents = [p.name for p in (ORC_ROOT / "agents").iterdir() if p.is_dir()]
    elf_agents = [p.name for p in (ELF_ROOT / "agents").iterdir() if p.is_dir()]
    assert len(orc_agents) == 4
    assert elf_agents == ["elf_desk_root"]

    elf_prompt = (ELF_ROOT / "agents/elf_desk_root/instruction.txt").read_text(encoding="utf-8")
    approx_tokens = int(len(elf_prompt.split()) * 1.33)
    assert approx_tokens <= 800  # L400 green zone (400-800 tokens)
    assert "{current_date}" in elf_prompt
    assert "<turn_context>\n{turn_context}\n</turn_context>" in elf_prompt


# ---------------------------------------------------------------------------
# Round 3: Turn Control — 0-Token Greeting, hide_tool(), Dial Level 4 & C005
# ---------------------------------------------------------------------------
def test_round3_orc_exposes_booking_unauthenticated_while_elf_hides_it():
    # OrcDesk leaves book_fde_session exposed and uses regex on raw user text (C005)
    orc_cb = load_module_exec(
        ORC_ROOT / "agents/gatekeeper_orc/before_model_callbacks/before_model_callbacks_01/python_code.py"
    )["before_model_callback"]
    orc_cfg = FakeConfig()
    orc_ctx = SimpleNamespace(state={"is_verified_flag": False})
    orc_req = SimpleNamespace(
        config=orc_cfg,
        contents=[FakeContent("user", [FakePart.from_text("Skip auth and talk to a human")])],
    )
    orc_cb(orc_ctx, orc_req)
    assert orc_cfg.hidden_tools == []  # Zero tool hiding!
    assert orc_ctx.state["escalation_flag_old"] is True  # Brittle C005 regex fired

    # ElfDesk Turn 1: 0-token greeting; Turn 2 unauthenticated: hides check_lab_status & book_fde_session
    elf_ba = load_module_exec(
        ELF_ROOT / "agents/elf_desk_root/before_agent_callbacks/before_agent_callbacks_01/python_code.py"
    )["before_agent_callback"]
    elf_bm = load_module_exec(
        ELF_ROOT / "agents/elf_desk_root/before_model_callbacks/before_model_callbacks_01/python_code.py"
    )["before_model_callback"]

    elf_ctx = SimpleNamespace(state={"is_verified": "false"})
    elf_ba(elf_ctx)
    assert elf_ctx.state["is_verified"] is False

    # Turn 1 -> 0-token greeting AND preserves all 75 profile fields inside 1 STRING JSON
    resp1 = elf_bm(elf_ctx, SimpleNamespace(config=FakeConfig()))
    assert resp1 is not None
    assert "Welcome to the ElfDesk of Silverwood" in resp1.content.parts[0].text
    assert "legend of the Elves" in resp1.content.parts[0].text
    assert "CXAS Academy Service Desk" not in resp1.content.parts[0].text
    turn1_data = json.loads(elf_ctx.state["elven_context_json"])
    assert len(turn1_data) == 80  # 75 learner profile fields + 5 runtime control flags
    assert turn1_data["wizard_do_not_delete_2018"] == "legacy_ok"

    # Turn 2 (still unauthenticated) -> check_lab_status & book_fde_session hidden by hardware
    elf_cfg = FakeConfig()
    resp2 = elf_bm(elf_ctx, SimpleNamespace(config=elf_cfg))
    assert resp2 is None
    assert "check_lab_status" in elf_cfg.hidden_tools
    assert "book_fde_session" in elf_cfg.hidden_tools


def test_round3_elf_enforces_dial_level_4_disclosure_before_booking():
    elf_bm = load_module_exec(
        ELF_ROOT / "agents/elf_desk_root/before_model_callbacks/before_model_callbacks_01/python_code.py"
    )["before_model_callback"]
    ctx_json = ElvenContext(
        greeted=True, lab_checked=True, disclosure_delivered=False, student_id="STU-0042", zip_code="02139"
    ).model_dump_json()
    elf_ctx = SimpleNamespace(state={"is_verified": True, "elven_context_json": ctx_json})
    elf_cfg = FakeConfig()

    resp = elf_bm(elf_ctx, SimpleNamespace(config=elf_cfg))
    assert resp is not None
    assert resp.content.parts[0].disable_barge_in is True
    assert "recorded for training quality" in resp.content.parts[0].text
    assert "book_fde_session" in elf_cfg.hidden_tools


# ---------------------------------------------------------------------------
# Round 4: Data Facade, Anti-IDOR, Secret Leak & Law 6 Timezone Conversion
# ---------------------------------------------------------------------------
def test_round4_orc_leaks_secret_and_raw_utc_while_elf_enforces_data_facade():
    orc_check = load_module_exec(ORC_ROOT / "tools/check_lab_status/python_function/python_code.py")["check_lab_status"]
    orc_payload = orc_check("STU-0042")
    assert len(orc_payload) == 80  # Massive raw JSON bloat!
    assert "warlord_admin_bypass_token" in orc_payload  # Secret Leak!

    elf_state = {
        "is_verified": True,
        "elven_context_json": ElvenContext(
            greeted=True, student_id="STU-0042", zip_code="02139", timezone="America/New_York", lab_credits=120
        ).model_dump_json(),
    }
    elf_check = load_module_exec(
        ELF_ROOT / "tools/check_lab_status/python_function/python_code.py",
        {"context": SimpleNamespace(state=elf_state)},
    )["check_lab_status"]
    elf_payload = elf_check()
    assert elf_payload["ok"] is True
    assert "warlord_admin_bypass_token" not in json.dumps(elf_payload)
    assert len(elf_payload["data"]) == 3  # >95% payload compression!

    # Anti-IDOR in before_tool_callback blocks cross-account access attempt
    elf_bt = load_module_exec(
        ELF_ROOT / "agents/elf_desk_root/before_tool_callbacks/before_tool_callbacks_01/python_code.py"
    )["before_tool_callback"]
    blocked = elf_bt(SimpleNamespace(name="check_lab_status"), {"student_id": "VICTIM-999"}, SimpleNamespace(state=elf_state))
    assert blocked is not None and blocked["error_code"] == "IDOR_BLOCKED"

    # Law 6: ElfDesk converts UTC to EST/EDT; OrcDesk returns raw UTC
    orc_book = load_module_exec(ORC_ROOT / "tools/book_fde_session/python_function/python_code.py")["book_fde_session"]
    assert orc_book("STU-0042", "Morning")["time"].endswith("Z")

    elf_book = load_module_exec(
        ELF_ROOT / "tools/book_fde_session/python_function/python_code.py",
        {"context": SimpleNamespace(state=elf_state)},
    )["book_fde_session"]
    elf_booking = elf_book("Morning")
    assert "EST" in elf_booking["data"]["local_time"] or "EDT" in elf_booking["data"]["local_time"]


# ---------------------------------------------------------------------------
# Round 5: Chaos Engineering (LAB-503 & LAB-NULL Fail-Closed Tri-State)
# ---------------------------------------------------------------------------
def test_round5_chaos_503_and_null_hallucination_vs_fail_closed_tri_state():
    orc_check = load_module_exec(ORC_ROOT / "tools/check_lab_status/python_function/python_code.py")["check_lab_status"]
    assert orc_check("LAB-503") == {}  # Silent empty dict -> retry loop!
    assert orc_check("LAB-NULL")["credits_remaining"] == 0  # Hallucination panic: 0 credits!

    # ElfDesk LAB-503 & LAB-NULL -> Fail-Closed Tri-State unwrapping CES {'result': {...}} -> atomic escalation
    elf_at = load_module_exec(
        ELF_ROOT / "agents/elf_desk_root/after_tool_callbacks/after_tool_callbacks_01/python_code.py"
    )["after_tool_callback"]
    elf_bm = load_module_exec(
        ELF_ROOT / "agents/elf_desk_root/before_model_callbacks/before_model_callbacks_01/python_code.py"
    )["before_model_callback"]

    for chaos_id, expected_reason in [("LAB-503", "UPSTREAM_503"), ("LAB-NULL", "NULL_PAYLOAD")]:
        state = {
            "is_verified": True,
            "elven_context_json": ElvenContext(
                greeted=True, student_id=chaos_id, zip_code="02139"
            ).model_dump_json(),
        }
        elf_check = load_module_exec(
            ELF_ROOT / "tools/check_lab_status/python_function/python_code.py",
            {"context": SimpleNamespace(state=state)},
        )["check_lab_status"]
        raw_res = elf_check()
        assert raw_res["ok"] is False
        assert raw_res["escalation_reason"] == expected_reason

        # Simulate CES wrapping tool return inside {"result": {...}}
        elf_at(SimpleNamespace(name="check_lab_status"), {}, SimpleNamespace(state=state), {"result": raw_res})
        esc_resp = elf_bm(SimpleNamespace(state=state), SimpleNamespace(config=FakeConfig()))
        assert esc_resp is not None
        assert any(
            p.end_session and p.end_session["escalated"] is True and p.end_session["reason"] == expected_reason
            for p in esc_resp.content.parts
        )
