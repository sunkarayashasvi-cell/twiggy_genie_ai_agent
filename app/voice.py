from pathlib import Path
from uuid import uuid4
import pyttsx3

AUDIO_DIR = Path("data/audio")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def synthesize_voice_over(text: str, language: str = "en") -> str:
    """Generate a local WAV voice-over file and return its path."""
    filename = f"genie_{language}_{uuid4().hex[:8]}.wav"
    out_path = AUDIO_DIR / filename

    engine = pyttsx3.init()
    engine.setProperty("rate", 170)
    engine.save_to_file(text, str(out_path))
    engine.runAndWait()
    return str(out_path)


def transcribe_audio_placeholder(filename: str) -> str:
    """
    Placeholder STT hook for Layer 2.2.
    Replace with a local Whisper model or speech API when ready.
    """
    raise NotImplementedError(
        f"STT backend not configured yet for '{filename}'. "
        "Wire a speech-to-text provider here or pass text to /voice/speak."
    )