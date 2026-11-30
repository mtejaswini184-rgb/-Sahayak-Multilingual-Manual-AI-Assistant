"""Server-side multilingual speech synthesis for SAHAYAK.

Uses the public Microsoft Edge online TTS service through edge-tts. It does not
use browser speechSynthesis or Windows-installed voices and requires internet
access from the backend container. No API key is required.
"""

from io import BytesIO
import edge_tts

TTS_LANGUAGES = {
    "English": "en-IN-NeerjaNeural",
    "Hindi": "hi-IN-SwaraNeural",
    "Telugu": "te-IN-ShrutiNeural",
    "Tamil": "ta-IN-PallaviNeural",
    "Kannada": "kn-IN-SapnaNeural",
    "Malayalam": "ml-IN-SobhanaNeural",
}

async def synthesize_speech(text: str, language: str) -> bytes:
    voice = TTS_LANGUAGES.get(language)
    if not voice:
        raise ValueError(f"Unsupported speech language: {language}")

    communicate = edge_tts.Communicate(text=text, voice=voice, rate="+0%")
    audio = BytesIO()
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            audio.write(chunk["data"])

    result = audio.getvalue()
    if not result:
        raise RuntimeError("The speech service returned no audio data.")
    return result
