# ==============================================================================
# [BLOCK 1] Imports & Audio Paths  |  Category: Core · Config
# ==============================================================================
from pathlib import Path
from uuid import uuid4
import wave
import pyttsx3

AUDIO_DIR = Path("data/audio")
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

_WHISPER_MODEL = None
_AV_SHIM_APPLIED = False


# ==============================================================================
# [BLOCK 2] Text-to-Speech Synthesizer  |  Category: Layer 2 · Voice Out
# ==============================================================================
def synthesize_voice_over(text: str, language: str = "en") -> str:
    """Generate a local WAV voice-over file and return its path."""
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
def _ensure_av_metadata_shim() -> None:
    """Allow older PyAV versions to ignore faster-whisper's metadata_errors kwarg."""
    global _AV_SHIM_APPLIED
    if _AV_SHIM_APPLIED:
        return
    try:
        import av  # type: ignore
    except ImportError:
        return

    orig_open = av.open

    def _compat_open(*args, **kwargs):
        try:
            return orig_open(*args, **kwargs)
        except TypeError as exc:
            if "metadata_errors" in kwargs and "metadata_errors" in str(exc):
                kwargs.pop("metadata_errors", None)
                return orig_open(*args, **kwargs)
            raise

    av.open = _compat_open
    _AV_SHIM_APPLIED = True


def _is_valid_wav(audio_path: Path) -> bool:
    try:
        with wave.open(str(audio_path), "rb") as wf:
            return wf.getnframes() > 0 and wf.getframerate() > 0
    except Exception:
        return False


def _transcribe_with_faster_whisper(audio_path: Path, language: str | None) -> tuple[str | None, bool]:
    global _WHISPER_MODEL
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        return None, False

    _ensure_av_metadata_shim()

    try:
        if _WHISPER_MODEL is None:
            _WHISPER_MODEL = WhisperModel("base", device="cpu", compute_type="int8")

        lang_arg = None if not language or language == "auto" else language[:2]
        segments, _ = _WHISPER_MODEL.transcribe(str(audio_path), language=lang_arg)
        transcript = " ".join(seg.text.strip() for seg in segments if seg.text).strip()
        return transcript, True
    except Exception:
        return None, True


def _transcribe_with_whisper(audio_path: Path, language: str | None) -> tuple[str | None, bool]:
    global _WHISPER_MODEL
    try:
        import whisper  # type: ignore
    except ImportError:
        return None, False

    try:
        if _WHISPER_MODEL is None:
            _WHISPER_MODEL = whisper.load_model("base")

        kwargs = {}
        if language and language != "auto":
            kwargs["language"] = language[:2]
        result = _WHISPER_MODEL.transcribe(str(audio_path), **kwargs)
        transcript = str(result.get("text") or "").strip()
        return transcript, True
    except Exception:
        return None, True


def _transcribe_with_speech_recognition(audio_path: Path, language: str | None) -> tuple[str | None, bool]:
    if audio_path.suffix.lower() != ".wav" or not _is_valid_wav(audio_path):
        return None, False
    try:
        import speech_recognition as sr  # type: ignore
    except ImportError:
        return None, False

    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(str(audio_path)) as source:
            audio_data = recognizer.record(source)
    except Exception:
        return None, True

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
        return recognizer.recognize_google(audio_data, language=sr_lang).strip(), True
    except Exception:
        return "", True


# [UPDATED] Multi-decoder STT with graceful fallback instead of hard 400/500 crashes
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

        installed_any = False
        decoded_any = False

        for decoder in (
            _transcribe_with_faster_whisper,
            _transcribe_with_whisper,
            _transcribe_with_speech_recognition,
        ):
            transcript, attempted = decoder(tmp_path, language)
            if attempted:
                installed_any = True
            if transcript is not None:
                decoded_any = True
                if transcript:
                    return transcript

        if decoded_any:
            raise ValueError(f"Could not detect clear speech in '{filename}'.")

        if installed_any:
            raise NotImplementedError(
                f"Unable to decode '{filename}' with current local STT dependencies. "
                "Use the fallback transcript or align `av` / `faster-whisper`."
            )

        raise NotImplementedError(
            f"No local STT backend installed for '{filename}'. "
            "Install `faster-whisper` or use the fallback transcript."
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