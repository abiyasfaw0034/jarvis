# Jarvis

Local Jarvis-style assistant project for a resume-ready AI demo. The first version is a
command-line assistant that talks to a local Ollama model. The installed stack also includes the
building blocks for wake word activation, speech-to-text, microphone input, and local TTS.

## Current Machine Setup

Installed or verified on this machine:

- Git: installed already.
- Python: `Python 3.12.10` installed through `winget`.
- `uv`: installed through `winget`.
- Ollama: `0.31.2` installed and running.
- Local LLM: `llama3.2:3b` downloaded in Ollama.
- Python project environment: `.venv` created with the Jarvis dependencies.

After system installs, open a new PowerShell window so Windows picks up the new PATH entries for
`python`, `uv`, and `ollama`.

## Start Everything

From a new PowerShell terminal:

```powershell
cd C:\Users\LENOVO\Desktop\project\ai\jarvis
uv sync
ollama list
uv run python -m jarvis doctor
uv run python -m jarvis ask "What can you do right now?"
uv run python -m jarvis ask "Open Microsoft Word"
uv run python -m jarvis open-word
uv run python -m jarvis tools
uv run python -m jarvis voice --seconds 5
uv run python -m jarvis walkie
```

If Ollama is not running:

```powershell
ollama serve
```

If the local model is missing:

```powershell
ollama pull llama3.2:3b
```

## Project Commands

```powershell
uv run python -m jarvis doctor
uv run python -m jarvis ask "Give me a Jarvis project roadmap"
uv run python -m jarvis ask "Open Microsoft Word"
uv run python -m jarvis open-word
uv run python -m jarvis tools
uv run python -m jarvis voice --seconds 5
uv run python -m jarvis walkie
uv run python -m jarvis mic-devices
uv run pytest
uv run ruff check .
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

Jarvis has a safe Windows control layer. Before sending text to the LLM for a normal answer, it
checks whether the request should become an approved local action. If the rule matcher cannot tell,
the local LLM is asked to choose from the approved action schema.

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

Typed command:

```powershell
uv run python -m jarvis ask "Open Microsoft Word"
uv run python -m jarvis ask "Open calculator"
uv run python -m jarvis ask "Search web for local LLM resume project"
uv run python -m jarvis ask "Type hello from Jarvis"
uv run python -m jarvis ask "Press ctrl s"
```

Direct command:

```powershell
uv run python -m jarvis open-word
```

Voice command in walkie mode:

```text
Open Microsoft Word
Open calculator
Search web for Python automation
Type this is a Jarvis demo
Press enter
```

Jarvis does not execute arbitrary terminal commands, delete files, install software, or perform
account/payment/security actions from voice commands. Add those as explicit reviewed tools when they
are needed.

## Installed Python Stack

Core runtime:

- `ollama`: local LLM client.
- `faster-whisper`: speech-to-text.
- `openwakeword`: wake word activation.
- `sounddevice`: microphone and speaker device access.
- `numpy` and `scipy`: audio/data processing.
- `piper-tts`: local text-to-speech.
- `pywin32`: Windows automation hooks.
- `python-dotenv`: local config from `.env`.
- `pydantic`, `rich`, `typer`: app config and CLI UX.

Dev tools:

- `pytest`: tests.
- `ruff`: linting.

## Environment Config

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

## Roadmap

1. Local text assistant with Ollama.
2. Push-to-talk microphone recording, Whisper transcription, and spoken replies.
3. Wake word loop with `openwakeword`.
4. Local speech output with Piper voice models.
5. Safe tool execution for opening apps, searching files, and controlling approved workflows.
6. SQLite memory and transcript logging.
7. Optional dashboard for logs, memory, tools, and demo screenshots.

## Adding Another GitHub Account

Your current global Git identity is:

```powershell
git config --global user.name
git config --global user.email
```

On this machine it is currently set to:

```text
abiy asfaw <abiyasfaw1998@gmail.com>
```

For multiple GitHub accounts such as `addis-ale`, `vineeth...`, and a third account, use SSH
aliases. Each GitHub account gets its own SSH key and its own `Host` alias.

### 1. Generate A New SSH Key

Replace the email and filename with the new GitHub account details:

```powershell
ssh-keygen -t ed25519 -C "new-account-email@example.com" -f "$env:USERPROFILE\.ssh\id_ed25519_github_newaccount"
```

### 2. Add The Key To GitHub

Print the public key:

```powershell
Get-Content "$env:USERPROFILE\.ssh\id_ed25519_github_newaccount.pub"
```

Then add it in GitHub:

```text
GitHub -> Settings -> SSH and GPG keys -> New SSH key
```

### 3. Add An SSH Host Alias

Edit:

```powershell
notepad "$env:USERPROFILE\.ssh\config"
```

Add this block:

```sshconfig
Host github-newaccount
  HostName github.com
  User git
  IdentityFile ~/.ssh/id_ed25519_github_newaccount
  IdentitiesOnly yes
```

For your existing accounts, use the same pattern:

```sshconfig
Host github-addis-ale
  HostName github.com
  User git
  IdentityFile ~/.ssh/id_ed25519_github_addis_ale
  IdentitiesOnly yes

Host github-vineeth
  HostName github.com
  User git
  IdentityFile ~/.ssh/id_ed25519_github_vineeth
  IdentitiesOnly yes
```

### 4. Test The Account

```powershell
ssh -T git@github-newaccount
```

GitHub should answer with the username for that account.

### 5. Use That Account For This Repo

When this project has a GitHub repo, add the remote using the alias:

```powershell
git remote add origin git@github-newaccount:new-github-username/jarvis.git
```

If an `origin` remote already exists, update it instead:

```powershell
git remote set-url origin git@github-newaccount:new-github-username/jarvis.git
```

Set the repo-specific commit identity:

```powershell
git config user.name "Your New GitHub Name"
git config user.email "new-account-email@example.com"
```

Verify:

```powershell
git remote -v
git config user.name
git config user.email
```

Use repo-specific `git config user.email ...` instead of changing the global identity when you work
with multiple GitHub accounts.
