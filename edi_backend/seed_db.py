"""
Run this ONCE to populate MongoDB with all 18 intent response records.
Command: python seed_db.py
"""

import json
import pymongo
from config import MONGO_URI, DB_NAME, COLLECTION_NAME

def seed():
    client = pymongo.MongoClient(MONGO_URI)
    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]

    with open("data/seed_data.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    # Drop existing and re-insert (fresh seed)
    collection.drop()
    result = collection.insert_many(data)

    print(f"Seeded {len(result.inserted_ids)} intent records into MongoDB.")
    print(f"   Database  : {DB_NAME}")
    print(f"   Collection: {COLLECTION_NAME}")

    count = collection.count_documents({})
    print(f"   Total docs: {count}")
    client.close()

if __name__ == "__main__":
    seed()
