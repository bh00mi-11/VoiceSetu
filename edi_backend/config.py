import os

# ── MongoDB ───────────────────────────────────────────────────────────────────
MONGO_URI  = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME    = "edi_voice_assistant"
COLLECTION_NAME = "intents"

# ── Model (absolute path so it works regardless of where uvicorn is run from) ─
BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.getenv("MODEL_PATH", os.path.join(BASE_DIR, "..", "models", "intent_model"))
LABEL_ENCODER_PATH = os.getenv(
    "LABEL_ENCODER_PATH",
    os.path.join(BASE_DIR, "models", "label_encoder.pkl")
)

# ── Whisper ───────────────────────────────────────────────────────────────────
# FIX: "medium" is ~1.5 GB and causes timeouts on first load.
# Use "small" — same multilingual accuracy for short voice commands, loads in seconds.
WHISPER_MODEL_SIZE = "small"   # tiny | small | medium

# ── Supported languages ───────────────────────────────────────────────────────
SUPPORTED_LANGUAGES = {
    "english": "en",
    "hindi":   "hi",
    "marathi": "mr"
}

# ── TTS language codes for gTTS ───────────────────────────────────────────────
TTS_LANGUAGE_CODES = {
    "english": "en",
    "hindi":   "hi",
    "marathi": "mr"
}

# ── Request limits ────────────────────────────────────────────────────────────
MAX_AUDIO_SIZE_MB  = 10
STT_TIMEOUT_SEC    = 30
