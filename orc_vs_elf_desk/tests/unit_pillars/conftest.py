"""Shared minimal CXAS sandbox fixtures for the 7 Unit Testing Pillars (OrcDesk vs. ElfDesk)."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional
import json
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DESK_DIRS = {
    "orc": PROJECT_ROOT / "orc_desk",
    "elf": PROJECT_ROOT / "elf_desk",
}
ROOT_AGENTS = {
    "orc": "gatekeeper_orc",
    "elf": "elf_desk_root",
}


# ---------------------------------------------------------------------------
# Minimal CXAS Runtime Mocks (Audio-Safe)
# ---------------------------------------------------------------------------
@dataclass
class MockFunctionCall:
    name: str
    args: dict[str, Any] = field(default_factory=dict)


@dataclass
class MockPart:
    text: Optional[str] = None
    transcript: Optional[str] = None
    customized_content: Optional[str] = None
    disable_barge_in: Optional[bool] = None
    end_session_reason: Optional[str] = None
    end_session_escalated: Optional[bool] = None
    function_call: Optional[MockFunctionCall] = None

    @classmethod
    def from_text(cls, text: str) -> "MockPart":
        return cls(text=text)

    @classmethod
    def from_customized_response(cls, content: str, disable_barge_in: bool = False) -> "MockPart":
        return cls(customized_content=content, disable_barge_in=disable_barge_in)

    @classmethod
    def from_end_session(cls, reason: str, escalated: bool = False) -> "MockPart":
        return cls(end_session_reason=reason, end_session_escalated=escalated)

    def text_or_transcript(self) -> Optional[str]:
        return self.text if self.text is not None else self.transcript


@dataclass
class MockContent:
    parts: list[MockPart]
    role: str = "user"


@dataclass
class MockLlmResponse:
    content: MockContent

    @classmethod
    def from_parts(cls, parts: list[MockPart]) -> "MockLlmResponse":
        return cls(content=MockContent(parts=parts, role="model"))


@dataclass
class MockConfig:
    hidden_tools: list[str] = field(default_factory=list)

    def hide_tool(self, name: str) -> None:
        self.hidden_tools.append(name)


@dataclass
class MockLlmRequest:
    contents: list[MockContent] = field(default_factory=list)
    config: MockConfig = field(default_factory=MockConfig)


@dataclass
class MockCallbackContext:
    state: dict[str, Any] = field(default_factory=dict)

    @property
    def variables(self) -> dict[str, Any]:
        return self.state


@dataclass
class MockTool:
    name: str


# ---------------------------------------------------------------------------
# Helpers & Parametrized Fixture (runs every pillar test against orc AND elf)
# ---------------------------------------------------------------------------
def load_app_json(desk: str) -> dict[str, Any]:
    return json.loads((DESK_DIRS[desk] / "app.json").read_text())


def callback_path(desk: str, hook: str) -> Path:
    agent = ROOT_AGENTS[desk]
    return (
        DESK_DIRS[desk]
        / "agents"
        / agent
        / f"{hook}_callbacks"
        / f"{hook}_callbacks_01"
        / "python_code.py"
    )


def load_callback(desk: str, hook: str):
    path = callback_path(desk, hook)
    if not path.is_file():
        return None
    ns: dict[str, Any] = {
        "Part": MockPart,
        "Content": MockContent,
        "LlmResponse": MockLlmResponse,
        "LlmRequest": MockLlmRequest,
        "CallbackContext": MockCallbackContext,
        "Tool": MockTool,
    }
    exec(compile(path.read_text(), str(path), "exec"), ns)
    return ns[f"{hook}_callback"]


def load_tool(desk: str, tool_name: str, state: Optional[dict[str, Any]] = None):
    path = DESK_DIRS[desk] / "tools" / tool_name / "python_function" / "python_code.py"
    store = state if state is not None else {}

    class _Ctx:
        state = store

    ns: dict[str, Any] = {
        "context": _Ctx(),
        "get_variable": lambda k, default=None: store.get(k, default),
        "set_variable": lambda k, val: store.__setitem__(k, val),
    }
    exec(compile(path.read_text(), str(path), "exec"), ns)
    return ns[tool_name]


@pytest.fixture(params=["orc", "elf"])
def desk(request) -> str:
    return request.param
