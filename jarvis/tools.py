import json
import os
import re
import subprocess
import webbrowser
from dataclasses import dataclass, field
from urllib.parse import quote_plus

from ollama import Client

from .config import Settings, settings


@dataclass(frozen=True)
class ToolResult:
    success: bool
    message: str


@dataclass(frozen=True)
class PlannedAction:
    action: str
    target: str = ""
    text: str = ""
    keys: list[str] = field(default_factory=list)


APP_ALIASES = {
    "calculator": "calc",
    "calc": "calc",
    "calendar": "outlookcal:",
    "camera": "microsoft.windows.camera:",
    "chrome": "chrome",
    "command prompt": "cmd",
    "cmd": "cmd",
    "control panel": "control",
    "edge": "msedge",
    "excel": "excel",
    "explorer": "explorer",
    "file explorer": "explorer",
    "mail": "outlookmail:",
    "notepad": "notepad",
    "paint": "mspaint",
    "powerpoint": "powerpnt",
    "power point": "powerpnt",
    "powershell": "powershell",
    "settings": "ms-settings:",
    "task manager": "taskmgr",
    "terminal": "wt",
    "vs code": "code",
    "vscode": "code",
    "word": "winword",
    "world": "winword",
}

WEBSITE_ALIASES = {
    "chatgpt": "https://chatgpt.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "google": "https://google.com",
    "linkedin": "https://linkedin.com",
    "youtube": "https://youtube.com",
}

SPECIAL_SENDKEYS = {
    "backspace": "{BACKSPACE}",
    "delete": "{DELETE}",
    "down": "{DOWN}",
    "end": "{END}",
    "enter": "{ENTER}",
    "esc": "{ESC}",
    "escape": "{ESC}",
    "f1": "{F1}",
    "f2": "{F2}",
    "f3": "{F3}",
    "f4": "{F4}",
    "f5": "{F5}",
    "f6": "{F6}",
    "f7": "{F7}",
    "f8": "{F8}",
    "f9": "{F9}",
    "f10": "{F10}",
    "f11": "{F11}",
    "f12": "{F12}",
    "home": "{HOME}",
    "left": "{LEFT}",
    "pagedown": "{PGDN}",
    "pageup": "{PGUP}",
    "right": "{RIGHT}",
    "space": " ",
    "tab": "{TAB}",
    "up": "{UP}",
}

MODIFIER_SENDKEYS = {
    "alt": "%",
    "control": "^",
    "ctrl": "^",
    "shift": "+",
}

OPEN_APP_PATTERN = re.compile(
    r"\b(?:open|launch|start|bring up|show)\b\s+(?:the\s+)?(?P<target>[\w .+-]+)",
)
OPEN_URL_PATTERN = re.compile(
    r"\b(?:open|go to|browse to)\b\s+(?P<target>(?:https?://)?[\w.-]+\.[a-z]{2,}(?:/\S*)?)",
)
SEARCH_PATTERN = re.compile(r"\b(?:search|google|look up)\b(?:\s+(?:for|web for))?\s+(?P<query>.+)")
TYPE_PATTERN = re.compile(r"\b(?:type|paste)\b\s+(?P<text>.+)")
PRESS_PATTERN = re.compile(r"\b(?:press|hit|tap)\b\s+(?P<key>[a-z0-9 +_-]+)")

PLANNER_SYSTEM_PROMPT = """You convert a user request into one approved Windows action.
Return only compact JSON with keys: action, target, text, keys.

Allowed actions:
- open_app: open an installed Windows app from the approved app list.
- open_url: open a website URL.
- web_search: search the web in the browser.
- type_text: paste exact text into the currently focused app.
- press_key: press one key.
- hotkey: press a keyboard shortcut.
- none: use when no Windows action is requested.

Rules:
- Never invent shell, PowerShell, filesystem deletion, install, payment, security, or account actions.
- Use type_text only when the user asks to type or paste into the active app.
- Use none for normal questions, advice, code help, or requests that need reasoning instead of Windows control.
- For Microsoft Word, target must be "word". If speech says "world" but the user means Microsoft Word, target "word".
- Approved apps: calculator, chrome, command prompt, control panel, edge, excel, file explorer,
  notepad, paint, powerpoint, powershell, settings, task manager, terminal, vs code, word.

Examples:
User: open microsoft word
{"action":"open_app","target":"word","text":"","keys":[]}
User: search web for local llm resume projects
{"action":"web_search","target":"local llm resume projects","text":"","keys":[]}
User: type hello there
{"action":"type_text","target":"","text":"hello there","keys":[]}
User: press enter
{"action":"press_key","target":"","text":"","keys":["enter"]}
User: save this
{"action":"hotkey","target":"","text":"","keys":["ctrl","s"]}
User: what is a vector database
{"action":"none","target":"","text":"","keys":[]}
"""


def run_tool_if_requested(prompt: str, config: Settings = settings) -> ToolResult | None:
    direct_action = detect_direct_action(prompt)
    if direct_action is not None:
        return execute_action(direct_action)

    if not _looks_like_action_request(prompt):
        return None

    planned_action = plan_windows_action(prompt, config=config)
    if planned_action.action == "none":
        return None

    return execute_action(planned_action)


def detect_direct_action(prompt: str) -> PlannedAction | None:
    normalized = _normalize(prompt)

    url_match = OPEN_URL_PATTERN.search(normalized)
    if url_match:
        return PlannedAction("open_url", target=url_match.group("target").strip())

    search_match = SEARCH_PATTERN.search(normalized)
    if search_match:
        query = search_match.group("query").strip()
        if query:
            return PlannedAction("web_search", target=query)

    type_match = TYPE_PATTERN.search(prompt)
    if type_match:
        text = type_match.group("text").strip().strip('"')
        if text:
            return PlannedAction("type_text", text=text)

    press_match = PRESS_PATTERN.search(normalized)
    if press_match:
        keys = _parse_keys(press_match.group("key"))
        if len(keys) == 1:
            return PlannedAction("press_key", keys=keys)
        if len(keys) > 1:
            return PlannedAction("hotkey", keys=keys)

    app_match = OPEN_APP_PATTERN.search(normalized)
    if app_match:
        target = _clean_target(app_match.group("target"))
        website = WEBSITE_ALIASES.get(target)
        if website is not None:
            return PlannedAction("open_url", target=website)

        app = _match_app_alias(target)
        if app is not None:
            return PlannedAction("open_app", target=app)

        if _looks_like_url(target):
            return PlannedAction("open_url", target=target)

        return PlannedAction("open_app", target=target)

    if "save" in normalized and ("document" in normalized or normalized in {"save", "save this"}):
        return PlannedAction("hotkey", keys=["ctrl", "s"])

    return None


def plan_windows_action(prompt: str, config: Settings = settings) -> PlannedAction:
    client = Client(host=config.ollama_host)
    response = client.chat(
        model=config.model,
        messages=[
            {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        format="json",
        options={"temperature": 0},
    )
    content = response["message"]["content"]
    return _planned_action_from_json(content)


def execute_action(action: PlannedAction) -> ToolResult:
    match action.action:
        case "open_app":
            return open_app(action.target)
        case "open_url":
            return open_url(action.target)
        case "web_search":
            return search_web(action.target)
        case "type_text":
            return type_text(action.text)
        case "press_key":
            if not action.keys:
                return ToolResult(False, "I could not tell which key to press.")
            return press_key(action.keys[0])
        case "hotkey":
            return hotkey(action.keys)
        case _:
            return ToolResult(False, f"I do not have an approved Windows tool for `{action.action}` yet.")


def open_app(app_name: str) -> ToolResult:
    normalized = _match_app_alias(app_name) or _normalize(app_name)
    if normalized in {"word", "world", "winword"}:
        return open_microsoft_word()

    command = APP_ALIASES.get(normalized)
    if command is None:
        return ToolResult(
            False,
            f"I understood the app as `{app_name}`, but it is not in my approved app list yet.",
        )

    try:
        if command.endswith(":"):
            os.startfile(command)  # noqa: S606 - explicit Windows URI from an internal allowlist.
        else:
            subprocess.Popen([command], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return ToolResult(True, f"Opening {normalized}.")
    except Exception as exc:
        return ToolResult(False, f"I tried to open {normalized}, but Windows could not start it: {exc}")


def open_microsoft_word() -> ToolResult:
    try:
        import win32com.client

        word = win32com.client.Dispatch("Word.Application")
        word.Visible = True
        try:
            word.Activate()
        except Exception:
            pass
        return ToolResult(True, "Opening Microsoft Word.")
    except Exception as com_error:
        try:
            subprocess.Popen(["winword"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return ToolResult(True, "Opening Microsoft Word.")
        except Exception as fallback_error:
            return ToolResult(
                False,
                "I tried to open Microsoft Word, but Windows could not start it. "
                "Make sure Microsoft Word is installed. "
                f"COM error: {com_error}; launcher error: {fallback_error}",
            )


def open_url(target: str) -> ToolResult:
    url = WEBSITE_ALIASES.get(_normalize(target), target.strip())
    if not url:
        return ToolResult(False, "I could not tell which website to open.")

    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    webbrowser.open(url)
    return ToolResult(True, f"Opening {url}.")


def search_web(query: str) -> ToolResult:
    query = query.strip()
    if not query:
        return ToolResult(False, "I could not tell what to search for.")
    url = f"https://www.google.com/search?q={quote_plus(query)}"
    webbrowser.open(url)
    return ToolResult(True, f"Searching the web for {query}.")


def type_text(text: str) -> ToolResult:
    text = text.strip()
    if not text:
        return ToolResult(False, "I could not tell what text to type.")

    try:
        import win32clipboard
        import win32com.client

        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(text)
        finally:
            win32clipboard.CloseClipboard()

        shell = win32com.client.Dispatch("WScript.Shell")
        shell.SendKeys("^v")
        return ToolResult(True, "Typed the requested text into the active window.")
    except Exception as exc:
        return ToolResult(False, f"I tried to type into the active window, but Windows rejected it: {exc}")


def press_key(key: str) -> ToolResult:
    return hotkey([key])


def hotkey(keys: list[str]) -> ToolResult:
    if not keys:
        return ToolResult(False, "I could not tell which key to press.")

    try:
        import win32com.client

        shell = win32com.client.Dispatch("WScript.Shell")
        shell.SendKeys(_sendkeys_expression(keys))
        return ToolResult(True, f"Pressed {'+'.join(keys)}.")
    except ValueError as exc:
        return ToolResult(False, str(exc))
    except Exception as exc:
        return ToolResult(False, f"I tried to press {'+'.join(keys)}, but Windows rejected it: {exc}")


def list_capabilities() -> list[str]:
    return [
        "Open approved apps: " + ", ".join(sorted(APP_ALIASES)),
        "Open websites and website aliases: " + ", ".join(sorted(WEBSITE_ALIASES)),
        "Search the web in the default browser.",
        "Type or paste text into the focused window.",
        "Press keys and simple shortcuts like enter, tab, ctrl+s, alt+tab.",
    ]


def _planned_action_from_json(content: str) -> PlannedAction:
    try:
        raw = json.loads(content)
    except json.JSONDecodeError:
        return PlannedAction("none")

    action = str(raw.get("action", "none")).strip().lower()
    target = str(raw.get("target", "")).strip()
    text = str(raw.get("text", "")).strip()
    keys = raw.get("keys", [])
    if isinstance(keys, str):
        keys = _parse_keys(keys)
    elif isinstance(keys, list):
        keys = [str(key).strip().lower() for key in keys if str(key).strip()]
    else:
        keys = []

    if action not in {"open_app", "open_url", "web_search", "type_text", "press_key", "hotkey", "none"}:
        return PlannedAction("none")

    return PlannedAction(action=action, target=target, text=text, keys=keys)


def _sendkeys_expression(keys: list[str]) -> str:
    normalized_keys = [key.strip().lower().replace("control", "ctrl") for key in keys if key.strip()]
    modifiers = "".join(MODIFIER_SENDKEYS[key] for key in normalized_keys if key in MODIFIER_SENDKEYS)
    regular_keys = [key for key in normalized_keys if key not in MODIFIER_SENDKEYS]

    if not regular_keys:
        raise ValueError("A shortcut needs at least one non-modifier key.")
    if len(regular_keys) > 1:
        raise ValueError("Only one non-modifier key is supported per shortcut right now.")

    key = regular_keys[0]
    if key in SPECIAL_SENDKEYS:
        return f"{modifiers}{SPECIAL_SENDKEYS[key]}"
    if len(key) == 1:
        return f"{modifiers}{key}"

    raise ValueError(f"I do not know how to press `{key}` yet.")


def _parse_keys(raw: str) -> list[str]:
    cleaned = raw.lower().replace("control", "ctrl").replace("plus", "+")
    parts = re.split(r"\s*\+\s*|\s+", cleaned)
    return [part for part in parts if part]


def _looks_like_action_request(prompt: str) -> bool:
    normalized = _normalize(prompt)
    action_words = {
        "browse",
        "click",
        "google",
        "hit",
        "launch",
        "look up",
        "open",
        "paste",
        "press",
        "save",
        "search",
        "start",
        "tap",
        "type",
    }
    return any(word in normalized for word in action_words)


def _match_app_alias(target: str) -> str | None:
    normalized = _normalize(target)
    if normalized in APP_ALIASES:
        return normalized

    if normalized.startswith(("microsoft ", "ms ")):
        stripped = re.sub(r"^(microsoft|ms)\s+", "", normalized)
        if stripped in APP_ALIASES:
            return stripped

    for alias in sorted(APP_ALIASES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(alias)}\b", normalized):
            return alias
    return None


def _clean_target(target: str) -> str:
    cleaned = _normalize(target)
    cleaned = re.sub(r"\bplease\b", "", cleaned)
    cleaned = re.sub(r"\bfor me\b", "", cleaned)
    return " ".join(cleaned.split())


def _looks_like_url(target: str) -> bool:
    return bool(re.search(r"(?:https?://)?[\w.-]+\.[a-z]{2,}", target.strip()))


def _normalize(text: str) -> str:
    return " ".join(text.lower().replace("msword", "ms word").split())
