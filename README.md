# Jarvis

Jarvis is a local voice-assistant project powered by Ollama. It supports typed prompts,
push-to-talk voice input, speech-to-text transcription, spoken replies, and a safe Windows control
layer for approved local actions.

## Features

- Local LLM responses through Ollama.
- Push-to-talk microphone recording.
- Speech-to-text transcription with Whisper.
- Local text-to-speech building blocks.
- Approved Windows actions for opening apps, opening websites, web search, typing text, and simple
  hotkeys.
- Environment-based configuration.

## Requirements

- Python 3.12+
- `uv`
- Ollama with a local model, defaulting to `llama3.2:3b`
- Windows for local desktop-control actions

## Setup

```powershell
uv sync
ollama pull llama3.2:3b
```

If Ollama is not running:

```powershell
ollama serve
```

## Commands

```powershell
uv run python -m jarvis doctor
uv run python -m jarvis ask "Give me a Jarvis project roadmap"
uv run python -m jarvis ask "Open Microsoft Word"
uv run python -m jarvis open-word
uv run python -m jarvis tools
uv run python -m jarvis voice --seconds 5
uv run python -m jarvis walkie
uv run python -m jarvis mic-devices
```

## Walkie-Talkie Mode

Run Jarvis once and keep it open:

```powershell
uv run python -m jarvis walkie
```

Then:

1. Hold `SPACE` while talking.
2. Release `SPACE` to send the recording.
3. Wait while Jarvis transcribes, thinks, and speaks back.
4. Hold `SPACE` again for the next message.
5. Press `Ctrl+C` to exit.

Use another key:

```powershell
uv run python -m jarvis walkie --key f8
```

Use a specific microphone:

```powershell
uv run python -m jarvis mic-devices
uv run python -m jarvis walkie --device 1
```

## Windows Control Layer

Jarvis checks whether a request should become an approved local action before sending it to the LLM
for a normal answer. If the rule matcher cannot tell, the local LLM is asked to choose from the
approved action schema.

List available actions:

```powershell
uv run python -m jarvis tools
```

Current approved action types:

- Open approved Windows apps.
- Open website aliases or URLs.
- Search the web in the default browser.
- Type or paste text into the currently focused window.
- Press simple keys and hotkeys.

Example typed commands:

```powershell
uv run python -m jarvis ask "Open Microsoft Word"
uv run python -m jarvis ask "Open calculator"
uv run python -m jarvis ask "Search web for local LLM resume project"
uv run python -m jarvis ask "Type hello from Jarvis"
uv run python -m jarvis ask "Press ctrl s"
```

Example voice commands:

```text
Open Microsoft Word
Open calculator
Search web for Python automation
Type this is a Jarvis demo
Press enter
```

Jarvis does not execute arbitrary terminal commands, delete files, install software, or perform
account, payment, or security actions from voice commands.

## Environment

Copy the example config if you want local overrides:

```powershell
Copy-Item .env.example .env
```

Defaults:

```text
JARVIS_MODEL=llama3.2:3b
OLLAMA_HOST=http://127.0.0.1:11434
JARVIS_WHISPER_MODEL=tiny.en
JARVIS_WAKE_WORD=jarvis
JARVIS_TTS_VOICE=
```

## Development

```powershell
uv run pytest
uv run ruff check .
```

## Roadmap

1. Local text assistant with Ollama.
2. Push-to-talk microphone recording, Whisper transcription, and spoken replies.
3. Wake word loop with `openwakeword`.
4. Local speech output with Piper voice models.
5. Safe tool execution for opening apps, searching files, and controlling approved workflows.
6. SQLite memory and transcript logging.
7. Optional dashboard for logs, memory, tools, and demo screenshots.
