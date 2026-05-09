import logging
from typing import Optional

from fastapi import APIRouter, File, UploadFile, Form, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from config import SUPPORTED_LANGUAGES, MAX_AUDIO_SIZE_MB
from services.stt_service import transcribe_audio, _whisper_model
from services.intent_service import classify_intent
from services.db_service import get_intent_data, get_all_intents
from services.tts_service import text_to_speech, build_response_text, extract_scheme_response

logger = logging.getLogger(__name__)
router = APIRouter()


def _normalize_language(raw: str) -> str:
    raw = (raw or "en").strip().lower()
    if raw in SUPPORTED_LANGUAGES:           # "hindi" → "hi"
        return SUPPORTED_LANGUAGES[raw]
    if raw in SUPPORTED_LANGUAGES.values():  # "hi" → "hi"
        return raw
    logger.warning(f"Unknown language '{raw}', defaulting to 'en'")
    return "en"


async def _pipeline(transcript: str, lang: str) -> dict:
    # ── THIS LOG tells you exactly what language is being used ────────────────
    logger.info(f"Pipeline START | lang={lang} | transcript='{transcript}'")

    intent_result = classify_intent(transcript, lang)
    intent        = intent_result.get("intent", "unknown")
    confidence    = intent_result.get("confidence", 0.0)
    logger.info(f"Intent={intent} confidence={confidence:.2f} method={intent_result.get('method')}")

    raw_scheme = await get_intent_data(intent, lang)
    if not raw_scheme:
        return {
            "success": False, "transcript": transcript,
            "intent": intent, "confidence": confidence,
            "error": f"No data found for intent '{intent}'.", "stage": "db"
        }

    # Extract language-correct flat fields — lang flows all the way through
    scheme_data   = extract_scheme_response(raw_scheme, lang)
    response_text = build_response_text(raw_scheme, lang)

    logger.info(f"Response text ({lang}): '{response_text[:80]}...'")

    # gTTS uses the same lang code
    tts_result = text_to_speech(response_text, lang)

    logger.info(f"TTS success={tts_result.get('success')} | Pipeline DONE")

    return {
        "success":           True,
        "transcript":        transcript,
        "intent":            intent,
        "intent_confidence": round(confidence, 4),
        "scheme_data":       scheme_data,
        "response_text":     response_text,
        "audio_base64":      tts_result.get("audio_base64", ""),
        "tts_available":     tts_result.get("success", False),
        "language":          lang,
        "method":            intent_result.get("method", "model")
    }


@router.get("/health")
async def health():
    import motor.motor_asyncio as motor_async
    try:
        c = motor_async.AsyncIOMotorClient("mongodb://localhost:27017", serverSelectionTimeoutMS=2000)
        await c.server_info()
        mongo_ok, mongo_msg = True, "connected"
    except Exception as e:
        mongo_ok, mongo_msg = False, str(e)
    return {
        "status": "ok" if (mongo_ok and _whisper_model) else "degraded",
        "components": {
            "mongodb":       {"ok": mongo_ok,               "detail": mongo_msg},
            "whisper_model": {"ok": _whisper_model is not None, "detail": "loaded" if _whisper_model else "failed"},
            "api":           {"ok": True,                    "detail": "running"},
        }
    }


@router.post("/process")
async def process_voice(audio: UploadFile = File(...), language: str = Form("en")):
    lang = _normalize_language(language)
    logger.info(f"/process called | raw_language='{language}' → normalized='{lang}'")

    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=422, detail="Audio is empty.")
    if len(audio_bytes) > MAX_AUDIO_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Audio too large. Max {MAX_AUDIO_SIZE_MB}MB.")

    stt = transcribe_audio(audio_bytes, language=lang)
    if not stt["success"]:
        return JSONResponse({"success": False, "error": stt["error"], "transcript": "", "stage": "stt"})

    return JSONResponse(await _pipeline(stt["transcript"], lang))


class TextRequest(BaseModel):
    text:     str
    language: Optional[str] = "en"

@router.post("/text")
async def process_text(req: TextRequest):
    lang = _normalize_language(req.language or "en")
    logger.info(f"/text called | raw_language='{req.language}' → normalized='{lang}'")
    if not req.text.strip():
        raise HTTPException(status_code=422, detail="text cannot be empty.")
    return JSONResponse(await _pipeline(req.text.strip(), lang))


@router.get("/intents")
async def list_intents():
    intents = await get_all_intents()
    return {"count": len(intents), "intents": intents}
