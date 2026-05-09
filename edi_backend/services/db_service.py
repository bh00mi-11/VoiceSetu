"""
services/db_service.py — MongoDB async queries using Motor

Exports:
    get_intent_data(intent, language)  — fetch scheme data for a given intent
    get_all_intents()                  — list all intent names in the collection
"""

import logging
from motor.motor_asyncio import AsyncIOMotorClient
from config import MONGO_URI, DB_NAME, COLLECTION_NAME

logger = logging.getLogger(__name__)

# ── Single shared client (created once, reused across requests) ───────────────
_client     = AsyncIOMotorClient(MONGO_URI)
_db         = _client[DB_NAME]
_collection = _db[COLLECTION_NAME]


async def get_intent_data(intent: str, language: str = "en") -> dict | None:
    """
    Fetch scheme response document for a given intent from MongoDB.

    Args:
        intent:   e.g. "check_installment_status"
        language: "en" | "hi" | "mr"

    Returns:
        The matching document (as dict) or None if not found.
    """
    if not intent or intent == "unknown":
        return None

    try:
        doc = await _collection.find_one(
            {"intent": intent},
            {"_id": 0}          # exclude Mongo's internal _id from the response
        )
        if doc is None:
            logger.warning(f"No DB record found for intent='{intent}'")
        return doc

    except Exception as e:
        logger.error(f"MongoDB query failed for intent='{intent}': {e}")
        return None


async def get_all_intents() -> list:
    """
    Return a list of all intent names stored in the collection.
    Used by GET /voice/intents
    """
    try:
        cursor = _collection.find({}, {"_id": 0, "intent": 1, "scheme": 1, "title": 1})
        docs   = await cursor.to_list(length=100)
        return docs

    except Exception as e:
        logger.error(f"MongoDB get_all_intents failed: {e}")
        return []


async def get_all_intents_raw() -> list:
    """Return full documents for all intents (for debugging/admin use)."""
    try:
        cursor = _collection.find({}, {"_id": 0})
        return await cursor.to_list(length=100)
    except Exception as e:
        logger.error(f"MongoDB get_all_intents_raw failed: {e}")
        return []
