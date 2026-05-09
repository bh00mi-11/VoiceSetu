"""
fix_model_labels.py — Run from edi_backend folder:
    python fix_model_labels.py

Prints current id2label, then patches it with correct intent names.
"""
import json
from pathlib import Path

BASE_DIR    = Path(__file__).parent
MODEL_PATH  = BASE_DIR.parent / "models" / "intent_model"
CONFIG_FILE = MODEL_PATH / "config.json"

if not CONFIG_FILE.exists():
    print(f"ERROR: config.json not found at {CONFIG_FILE}")
    exit(1)

with open(CONFIG_FILE, "r", encoding="utf-8") as f:
    config = json.load(f)

print("CURRENT id2label:")
for k, v in sorted(config.get("id2label", {}).items(), key=lambda x: int(x[0])):
    print(f"  {k}: {v}")

print(f"\nnum_labels: {config.get('num_labels')}")

# Alphabetically sorted — default HuggingFace Trainer order
ALL_INTENTS_SORTED = sorted([
    "apply_ladki_bahin",
    "apply_subsidy_mahadbt",
    "beneficiary_list_pmkisan",
    "benefits_ladki_bahin",
    "check_installment_status",
    "documents_ladki_bahin",
    "documents_mahadbt",
    "documents_pmkisan",
    "eligibility_ladki_bahin",
    "eligibility_mahadbt",
    "eligibility_pmkisan",
    "last_date_ladki_bahin",
    "login_help_mahadbt",
    "register_pmkisan",
    "scheme_information_mahadbt",
    "status_ladki_bahin",
    "subsidy_status_mahadbt",
    "update_aadhaar_pmkisan",
])

print("\nWILL SET TO:")
for i, label in enumerate(ALL_INTENTS_SORTED):
    print(f"  {i}: {label}")

ans = input("\nPatch config.json? (y/n): ").strip().lower()
if ans != "y":
    print("Aborted.")
    exit(0)

config["id2label"]   = {str(i): l for i, l in enumerate(ALL_INTENTS_SORTED)}
config["label2id"]   = {l: i for i, l in enumerate(ALL_INTENTS_SORTED)}
config["num_labels"] = len(ALL_INTENTS_SORTED)

with open(CONFIG_FILE, "w", encoding="utf-8") as f:
    json.dump(config, f, indent=2, ensure_ascii=False)

print(f"\nPatched! Restart uvicorn now.")
