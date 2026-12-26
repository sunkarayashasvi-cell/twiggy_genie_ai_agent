# ==============================================================================
# [BLOCK 1] Imports & Audio Paths  |  Category: Core · Config
# ==============================================================================
from pathlib import Path
from uuid import uuid4

try:
    import pyttsx3  # type: ignore
except ImportError:
    pyttsx3 = None

AUDIO_DIR = Path("data/audio")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

_WHISPER_MODEL = None


# ==============================================================================
# [BLOCK 2] Text-to-Speech Synthesizer  |  Category: Layer 2 · Voice Out
# ==============================================================================
def synthesize_voice_over(text: str, language: str = "en") -> str:
    """Generate a local WAV voice-over file and return its path."""
    if pyttsx3 is None:
        raise RuntimeError(
            "Voice synthesis (pyttsx3) is unavailable in this deployment environment."
        )

    filename = f"genie_{language}_{uuid4().hex[:8]}.wav"
    out_path = AUDIO_DIR / filename

    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", 170)
        engine.save_to_file(text, str(out_path))
        engine.runAndWait()
        return str(out_path)
    except Exception as exc:
        raise RuntimeError(f"TTS synthesis failed: {exc}") from exc


# ==============================================================================
# [BLOCK 3] STT Engine & Bytes Decoder  |  Category: Layer 2 · Voice In
# ==============================================================================
def _transcribe_with_faster_whisper(audio_path: Path, language: str | None) -> str | None:
    global _WHISPER_MODEL
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        return None

    try:
        if _WHISPER_MODEL is None:
            _WHISPER_MODEL = WhisperModel("base", device="cpu", compute_type="int8")

        lang_arg = None if not language or language == "auto" else language[:2]
        segments, _ = _WHISPER_MODEL.transcribe(str(audio_path), language=lang_arg)
        return " ".join(seg.text.strip() for seg in segments if seg.text).strip()
    except Exception as exc:
        raise ValueError(f"faster-whisper failed to decode '{audio_path.name}': {exc}") from exc


def _transcribe_with_whisper(audio_path: Path, language: str | None) -> str | None:
    global _WHISPER_MODEL
    try:
        import whisper  # type: ignore
    except ImportError:
        return None

    try:
        if _WHISPER_MODEL is None:
            _WHISPER_MODEL = whisper.load_model("base")

        kwargs = {}
        if language and language != "auto":
            kwargs["language"] = language[:2]
        result = _WHISPER_MODEL.transcribe(str(audio_path), **kwargs)
        return str(result.get("text") or "").strip()
    except Exception as exc:
        raise ValueError(f"whisper failed to decode '{audio_path.name}': {exc}") from exc


def _transcribe_with_speech_recognition(audio_path: Path, language: str | None) -> str | None:
    if audio_path.suffix.lower() != ".wav":
        return None
    try:
        import speech_recognition as sr  # type: ignore
    except ImportError:
        return None

    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(str(audio_path)) as source:
            audio_data = recognizer.record(source)
    except Exception as exc:
        raise ValueError(f"Invalid WAV audio '{audio_path.name}': {exc}") from exc

    lang_map = {
        "hi": "hi-IN",
        "mr": "mr-IN",
        "te": "te-IN",
        "ta": "ta-IN",
        "kn": "kn-IN",
        "hinglish": "en-IN",
        "en": "en-IN",
    }
    sr_lang = lang_map.get((language or "en").lower(), "en-IN")
    try:
        return recognizer.recognize_google(audio_data, language=sr_lang).strip()
    except Exception:
        return ""


# Safe STT entry point with explicit decode error reporting
def transcribe_audio_bytes(
    audio_bytes: bytes,
    filename: str = "input.wav",
    language: str | None = None,
) -> str:
    if not audio_bytes:
        raise ValueError("Uploaded audio file is empty.")

    suffix = Path(filename or "input.wav").suffix or ".wav"
    tmp_path = AUDIO_DIR / f"stt_{uuid4().hex[:8]}{suffix}"
    try:
        tmp_path.write_bytes(audio_bytes)

        tried_any = False
        for decoder in (
            _transcribe_with_faster_whisper,
            _transcribe_with_whisper,
            _transcribe_with_speech_recognition,
        ):
            transcript = decoder(tmp_path, language)
            if transcript is not None:
                tried_any = True
                if not transcript:
                    raise ValueError(f"Could not detect clear speech in '{filename}'.")
                return transcript

        if tried_any:
            raise ValueError(f"Unsupported audio format for '{filename}'.")

        raise NotImplementedError(
            f"No local STT backend installed for '{filename}'. "
            "Install `faster-whisper` or `SpeechRecognition` in your .venv."
        )
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


# ==============================================================================
# [BLOCK 4] Compatibility Seam  |  Category: Layer 2 · Voice In
# ==============================================================================
def transcribe_audio_placeholder(filename: str) -> str:
    """Backwards-compatible seam retained for callers expecting a filename hook."""
    raise NotImplementedError(
        f"STT backend not configured yet for '{filename}'. "
        "Use transcribe_audio_bytes() via POST /voice/chat."
    )