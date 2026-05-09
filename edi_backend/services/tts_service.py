import io, base64, logging
from gtts import gTTS, gTTSError

logger = logging.getLogger(__name__)

def _lang_key(language: str) -> str:
    """Convert any language input to the seed_data.json key format."""
    language = (language or "en").strip().lower()
    return {
        "en": "english", "english": "english",
        "hi": "hindi",   "hindi":   "hindi",
        "mr": "marathi", "marathi": "marathi",
    }.get(language, "english")

def _pick(field, language: str) -> str:
    """Extract correct language string from a multilingual dict field."""
    if not field:
        return ""
    if isinstance(field, str):
        return field
    if isinstance(field, dict):
        key = _lang_key(language)
        # Try exact key, then english fallback, then first available
        return (field.get(key)
                or field.get("english")
                or next((v for v in field.values() if isinstance(v, str) and v), ""))
    return str(field)

def _pick_list(field, language: str) -> list:
    """Extract correct language list from a multilingual dict field."""
    if not field:
        return []
    if isinstance(field, list):
        return [str(i) for i in field if i]
    if isinstance(field, dict):
        key = _lang_key(language)
        result = field.get(key) or field.get("english") or []
        return [str(i) for i in result if i] if isinstance(result, list) else []
    return []

def text_to_speech(text: str, language: str = "en") -> dict:
    # Normalize to ISO code for gTTS
    lang_code = {
        "en": "en", "english": "en",
        "hi": "hi", "hindi":   "hi",
        "mr": "mr", "marathi": "mr",
    }.get((language or "en").strip().lower(), "en")

    if not text or not text.strip():
        return {"success": False, "audio_base64": "", "error": "Empty text."}
    try:
        tts = gTTS(text=text, lang=lang_code, slow=False)
        buf = io.BytesIO()
        tts.write_to_fp(buf)
        buf.seek(0)
        return {"success": True, "audio_base64": base64.b64encode(buf.read()).decode("utf-8")}
    except gTTSError as e:
        if lang_code == "mr":
            logger.warning("Marathi TTS failed — retrying with Hindi")
            return text_to_speech(text, language="hi")
        return {"success": False, "audio_base64": "", "error": f"gTTS failed: {e}"}
    except Exception as e:
        return {"success": False, "audio_base64": "", "error": f"TTS error: {e}"}

def build_response_text(scheme_data: dict, language: str = "en") -> str:
    if not scheme_data:
        return "Sorry, I could not find information for your query."
    parts = []
    title = _pick(scheme_data.get("title"), language)
    if title: parts.append(title)
    desc = _pick(scheme_data.get("description"), language)
    if desc: parts.append(desc)
    steps = _pick_list(scheme_data.get("steps"), language)
    if steps:
        parts.append("Steps: " + ". ".join(steps))
    link = scheme_data.get("official_link", "")
    if link: parts.append(f"Official portal: {link}")
    return " ".join(parts) or "Information retrieved. Please check the screen for details."

def extract_scheme_response(scheme_data: dict, language: str = "en") -> dict:
    """Flatten multilingual MongoDB doc → plain strings in correct language for frontend."""
    if not scheme_data:
        return {}
    lang_used = _lang_key(language)
    logger.info(f"extract_scheme_response: language='{language}' → key='{lang_used}'")
    return {
        "intent":             scheme_data.get("intent", ""),
        "scheme":             scheme_data.get("scheme", ""),
        "title":              _pick(scheme_data.get("title"), language),
        "description":        _pick(scheme_data.get("description"), language),
        "steps":              _pick_list(scheme_data.get("steps"), language),
        "documents_required": _pick_list(scheme_data.get("documents_required"), language),
        "official_link":      scheme_data.get("official_link", ""),
    }
