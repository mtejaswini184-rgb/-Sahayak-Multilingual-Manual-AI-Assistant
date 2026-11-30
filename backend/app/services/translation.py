"""No-key translation adapter for the SAHAYAK prototype.

Uses the public Google Translate web endpoint; no API key or paid account is
configured. If the endpoint is unavailable, callers receive a clear error.
"""
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

LANG_CODES = {"English":"en", "Hindi":"hi", "Telugu":"te", "Tamil":"ta", "Kannada":"kn", "Malayalam":"ml"}

class TranslationError(RuntimeError):
    pass

def language_code(language: str) -> str:
    return LANG_CODES.get(language, "en")

def translate_text(text: str, target_language: str, source_language: str = "en") -> str:
    if not text or language_code(target_language) == language_code(source_language):
        return text
    params = urlencode({"client":"gtx", "sl":language_code(source_language), "tl":language_code(target_language), "dt":"t", "q":text[:3500]})
    request = Request("https://translate.googleapis.com/translate_a/single?" + params, headers={"User-Agent":"Mozilla/5.0"})
    try:
        with urlopen(request, timeout=7) as response:
            data = json.loads(response.read().decode("utf-8"))
        result = "".join(part[0] for part in data[0] if part and part[0]).strip()
        if not result:
            raise TranslationError("Translation service returned an empty result.")
        return result
    except (HTTPError, URLError, TimeoutError, ValueError, IndexError, KeyError) as exc:
        raise TranslationError(f"No-key translation is unavailable right now: {exc}") from exc
