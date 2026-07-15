from jarvis.config import Settings
from jarvis.speech import virtual_key_code
from jarvis.tools import (
    PlannedAction,
    _planned_action_from_json,
    detect_direct_action,
    run_tool_if_requested,
)


def test_default_model_is_small_local_model() -> None:
    assert Settings().model == "llama3.2:3b"


def test_virtual_key_code_accepts_common_keys() -> None:
    assert virtual_key_code("space") == 0x20
    assert virtual_key_code("a") == ord("A")
    assert virtual_key_code("F5") == 0x74


def test_tool_detection_for_open_word(monkeypatch) -> None:
    monkeypatch.setattr(
        "jarvis.tools.open_microsoft_word",
        lambda: type("Result", (), {"success": True, "message": "Opening Microsoft Word."})(),
    )

    result = run_tool_if_requested("please open MS Word")

    assert result is not None
    assert result.message == "Opening Microsoft Word."


def test_tool_detection_handles_transcription_world_mistake(monkeypatch) -> None:
    monkeypatch.setattr(
        "jarvis.tools.open_microsoft_word",
        lambda: type("Result", (), {"success": True, "message": "Opening Microsoft Word."})(),
    )

    result = run_tool_if_requested("I want you to open MS world")

    assert result is not None
    assert result.message == "Opening Microsoft Word."


def test_direct_action_detection_for_apps() -> None:
    assert detect_direct_action("open calculator") == PlannedAction("open_app", target="calculator")


def test_direct_action_detection_for_web_search() -> None:
    assert detect_direct_action("search web for python automation") == PlannedAction(
        "web_search",
        target="python automation",
    )


def test_direct_action_detection_for_typing() -> None:
    assert detect_direct_action("type hello from jarvis") == PlannedAction(
        "type_text",
        text="hello from jarvis",
    )


def test_planned_action_from_json() -> None:
    action = _planned_action_from_json(
        '{"action":"hotkey","target":"","text":"","keys":["ctrl","s"]}',
    )

    assert action == PlannedAction("hotkey", keys=["ctrl", "s"])
