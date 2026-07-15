import subprocess
from datetime import datetime
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from .config import settings
from .doctor import run_doctor
from .llm import ask_local_llm
from .speech import record_wav, record_while_key_held, speak_text, transcribe_audio, virtual_key_code
from .tools import list_capabilities, open_microsoft_word, run_tool_if_requested

app = typer.Typer(help="Local Jarvis assistant CLI.")
console = Console()


def handle_prompt(text: str) -> str:
    tool_result = run_tool_if_requested(text)
    if tool_result is not None:
        return tool_result.message
    return ask_local_llm(text)


@app.command()
def doctor() -> None:
    """Verify the local Jarvis runtime."""
    ok = run_doctor()
    raise typer.Exit(code=0 if ok else 1)


@app.command()
def ask(prompt: list[str] = typer.Argument(..., help="Prompt to send to the local model.")) -> None:
    """Ask the local Ollama model a question."""
    text = " ".join(prompt).strip()
    if not text:
        raise typer.BadParameter("Prompt cannot be empty.")

    console.print(handle_prompt(text))


@app.command()
def voice(
    seconds: float = typer.Option(5.0, "--seconds", "-s", min=1.0, max=30.0),
    device: int | None = typer.Option(None, "--device", "-d"),
    speak: bool = typer.Option(True, "--speak/--no-speak"),
) -> None:
    """Record your voice, ask the local model, and speak the answer."""
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    audio_path = Path("audio_captures") / f"voice-{timestamp}.wav"

    console.print(f"Recording for {seconds:g} seconds. Speak now.")
    record_wav(audio_path, seconds=seconds, device=device)

    console.print("Transcribing...")
    transcript = transcribe_audio(audio_path)
    if not transcript:
        console.print("I did not catch any speech. Try again closer to the microphone.")
        raise typer.Exit(code=1)

    console.print(f"[bold]You:[/bold] {transcript}")
    answer = handle_prompt(transcript)
    console.print(f"[bold]Jarvis:[/bold] {answer}")

    if speak:
        speak_text(answer)


@app.command()
def walkie(
    key: str = typer.Option("space", "--key", "-k", help="Hold this key to record."),
    device: int | None = typer.Option(None, "--device", "-d"),
    max_seconds: float = typer.Option(60.0, "--max-seconds", min=1.0, max=300.0),
    min_seconds: float = typer.Option(0.35, "--min-seconds", min=0.0, max=5.0),
    speak: bool = typer.Option(True, "--speak/--no-speak"),
) -> None:
    """Run a walkie-talkie loop: hold a key, release to ask Jarvis, repeat."""
    try:
        virtual_key_code(key)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc

    console.print(f"Walkie mode running. Hold {key.upper()} to talk; release to send.")
    console.print("Press Ctrl+C to exit.")

    try:
        while True:
            _wait_for_key_press(key)

            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            audio_path = Path("audio_captures") / f"walkie-{timestamp}.wav"
            console.print("Recording...")
            duration = record_while_key_held(
                audio_path,
                key=key,
                device=device,
                max_seconds=max_seconds,
            )

            if duration < min_seconds:
                console.print("Skipped. Hold the key a little longer before releasing.")
                continue

            console.print("Thinking...")
            transcript = transcribe_audio(audio_path)
            if not transcript:
                console.print("I did not catch any speech. Try again.")
                continue

            console.print(f"[bold]You:[/bold] {transcript}")
            answer = handle_prompt(transcript)
            console.print(f"[bold]Jarvis:[/bold] {answer}")

            if speak:
                speak_text(answer)

            console.print(f"Ready. Hold {key.upper()} to talk again.")
    except KeyboardInterrupt:
        console.print("\nWalkie mode stopped.")


def _wait_for_key_press(key: str) -> None:
    import win32api
    from time import sleep

    virtual_key = virtual_key_code(key)
    while not bool(win32api.GetAsyncKeyState(virtual_key) & 0x8000):
        sleep(0.03)


@app.command("mic-devices")
def mic_devices() -> None:
    """List detected audio devices."""
    import sounddevice as sd

    table = Table(title="Audio Devices")
    table.add_column("ID")
    table.add_column("Name")
    table.add_column("Inputs")
    table.add_column("Outputs")

    for index, device in enumerate(sd.query_devices()):
        table.add_row(
            str(index),
            str(device.get("name", "")),
            str(device.get("max_input_channels", 0)),
            str(device.get("max_output_channels", 0)),
        )

    console.print(table)


@app.command("open-word")
def open_word() -> None:
    """Open Microsoft Word through Jarvis' safe tool layer."""
    result = open_microsoft_word()
    console.print(result.message)
    raise typer.Exit(code=0 if result.success else 1)


@app.command("tools")
def tools() -> None:
    """List Windows actions Jarvis can execute."""
    table = Table(title="Jarvis Windows Control Tools")
    table.add_column("Capability")
    for capability in list_capabilities():
        table.add_row(capability)
    console.print(table)


@app.command("ollama-list")
def ollama_list() -> None:
    """Show installed Ollama models."""
    result = subprocess.run(
        ["ollama", "list"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        console.print(
            f"Ollama CLI was not found on PATH. Open a new terminal or use model `{settings.model}` "
            "through the Python client after Ollama is running."
        )
        raise typer.Exit(code=result.returncode)
    console.print(result.stdout)
