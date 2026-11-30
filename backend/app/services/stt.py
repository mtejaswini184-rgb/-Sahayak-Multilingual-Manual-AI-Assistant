"""Optional local Whisper transcription adapter. Browser speech recognition is preferred."""
from pathlib import Path
import os
_model = None
LANG_CODES = {"English":"en", "Hindi":"hi", "Telugu":"te", "Tamil":"ta", "Kannada":"kn", "Malayalam":"ml"}
def transcribe_audio(audio_path: Path, language_name: str):
    if not audio_path.exists() or audio_path.stat().st_size < 1000:
        raise RuntimeError("The recording is empty or too short. Speak for 2-5 seconds and try again.")
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Local Whisper is not installed in this lightweight Docker build. Use Chrome or Edge voice input, or install faster-whisper separately for offline transcription.") from exc
    global _model
    if _model is None:
        _model = WhisperModel(os.getenv("WHISPER_MODEL", "base"), device="cpu", compute_type="int8")
    segments, info = _model.transcribe(str(audio_path), language=LANG_CODES.get(language_name), task="transcribe", beam_size=3, vad_filter=False)
    transcript = " ".join(seg.text.strip() for seg in segments).strip()
    if not transcript:
        raise RuntimeError(f"No speech detected for {language_name}. Please try again.")
    return {"text": transcript, "language": info.language, "language_probability": round(float(info.language_probability), 3)}
