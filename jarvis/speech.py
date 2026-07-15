from pathlib import Path
from time import monotonic, sleep

import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel
from scipy.io import wavfile

from .config import Settings, settings

DEFAULT_SAMPLE_RATE = 16_000
KEY_ALIASES = {
    "space": 0x20,
    "enter": 0x0D,
    "return": 0x0D,
    "shift": 0x10,
    "ctrl": 0x11,
    "control": 0x11,
    "alt": 0x12,
    "esc": 0x1B,
    "escape": 0x1B,
}


def virtual_key_code(key: str) -> int:
    normalized = key.strip().lower()
    if normalized in KEY_ALIASES:
        return KEY_ALIASES[normalized]

    if len(normalized) == 1:
        return ord(normalized.upper())

    if normalized.startswith("f") and normalized[1:].isdigit():
        function_number = int(normalized[1:])
        if 1 <= function_number <= 24:
            return 0x70 + function_number - 1

    supported = ", ".join(sorted(KEY_ALIASES))
    raise ValueError(f"Unsupported key '{key}'. Use a letter, number, F1-F24, or one of: {supported}.")


def _write_wav(destination: Path, audio: np.ndarray, sample_rate: int) -> Path:
    clipped = np.clip(audio, -1.0, 1.0)
    pcm_audio = (clipped * 32767).astype(np.int16)
    destination.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(destination, sample_rate, pcm_audio)
    return destination


def record_wav(
    destination: Path,
    seconds: float = 5.0,
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    device: int | None = None,
) -> Path:
    frames = int(seconds * sample_rate)
    audio = sd.rec(frames, samplerate=sample_rate, channels=1, dtype="float32", device=device)
    sd.wait()
    return _write_wav(destination, audio, sample_rate)


def record_while_key_held(
    destination: Path,
    key: str = "space",
    sample_rate: int = DEFAULT_SAMPLE_RATE,
    device: int | None = None,
    max_seconds: float = 60.0,
    poll_interval: float = 0.02,
) -> float:
    import win32api

    virtual_key = virtual_key_code(key)
    chunks: list[np.ndarray] = []

    def is_pressed() -> bool:
        return bool(win32api.GetAsyncKeyState(virtual_key) & 0x8000)

    def capture_callback(indata: np.ndarray, _frames: int, _time: object, _status: object) -> None:
        chunks.append(indata.copy())

    start = monotonic()
    with sd.InputStream(
        samplerate=sample_rate,
        channels=1,
        dtype="float32",
        device=device,
        callback=capture_callback,
    ):
        while is_pressed() and monotonic() - start < max_seconds:
            sleep(poll_interval)

    if not chunks:
        empty_audio = np.zeros((1, 1), dtype=np.float32)
        _write_wav(destination, empty_audio, sample_rate)
        return 0.0

    audio = np.concatenate(chunks, axis=0)
    _write_wav(destination, audio, sample_rate)
    return float(len(audio) / sample_rate)


def transcribe_audio(audio_path: Path, config: Settings = settings) -> str:
    model = WhisperModel(config.whisper_model, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(audio_path), beam_size=1, vad_filter=True)
    text = " ".join(segment.text.strip() for segment in segments)
    return " ".join(text.split())


def speak_text(text: str) -> None:
    import win32com.client

    speaker = win32com.client.Dispatch("SAPI.SpVoice")
    speaker.Speak(text)
