from importlib.util import find_spec

import sounddevice as sd
from ollama import Client
from rich.console import Console
from rich.table import Table

from .config import Settings, settings

REQUIRED_PACKAGES = [
    "ollama",
    "faster_whisper",
    "openwakeword",
    "sounddevice",
    "numpy",
    "scipy",
    "piper",
    "dotenv",
    "pydantic",
    "rich",
    "typer",
]


def _model_names(raw_models: object) -> list[str]:
    models = raw_models.get("models", []) if isinstance(raw_models, dict) else raw_models.models
    names: list[str] = []
    for model in models:
        if isinstance(model, dict):
            names.append(model.get("model") or model.get("name") or "")
        else:
            names.append(getattr(model, "model", "") or getattr(model, "name", ""))
    return [name for name in names if name]


def run_doctor(config: Settings = settings) -> bool:
    console = Console()
    table = Table(title="Jarvis Environment Check")
    table.add_column("Check")
    table.add_column("Result")
    table.add_column("Details")

    ok = True

    for package in REQUIRED_PACKAGES:
        present = find_spec(package) is not None
        ok = ok and present
        table.add_row(
            f"Python package: {package}",
            "ok" if present else "missing",
            "installed" if present else "run: uv sync",
        )

    try:
        devices = sd.query_devices()
        input_devices = [device for device in devices if device.get("max_input_channels", 0) > 0]
        has_input = len(input_devices) > 0
        ok = ok and has_input
        table.add_row(
            "Microphone",
            "ok" if has_input else "missing",
            f"{len(input_devices)} input device(s) detected",
        )
    except Exception as exc:  # pragma: no cover - depends on local audio hardware
        ok = False
        table.add_row("Microphone", "error", str(exc))

    try:
        models = _model_names(Client(host=config.ollama_host).list())
        has_model = config.model in models
        ok = ok and has_model
        table.add_row(
            "Ollama",
            "ok" if has_model else "missing model",
            f"{config.model}; installed: {', '.join(models) or 'none'}",
        )
    except Exception as exc:
        ok = False
        table.add_row("Ollama", "error", str(exc))

    console.print(table)
    return ok
