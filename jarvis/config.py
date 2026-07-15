from dataclasses import dataclass
from os import getenv

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    model: str = getenv("JARVIS_MODEL", "llama3.2:3b")
    ollama_host: str = getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    whisper_model: str = getenv("JARVIS_WHISPER_MODEL", "tiny.en")
    wake_word: str = getenv("JARVIS_WAKE_WORD", "jarvis")
    tts_voice: str = getenv("JARVIS_TTS_VOICE", "")


settings = Settings()
