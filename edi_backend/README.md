# EDI Project — Backend
## AI-Based Voice Interaction System for Maharashtra Government Welfare Portals

---

## Project Structure

```
edi_backend/
├── main.py                    ← FastAPI app entry point
├── config.py                  ← All config in one place
├── seed_db.py                 ← Run once to populate MongoDB
├── requirements.txt
├── data/
│   └── seed_data.json         ← 18 intents across 3 schemes
├── routes/
│   └── voice.py               ← All API endpoints
├── services/
│   ├── stt_service.py         ← Faster-Whisper (Speech-to-Text)
│   ├── intent_service.py      ← DistilBERT/MuRIL classifier
│   ├── tts_service.py         ← gTTS (Text-to-Speech)
│   └── db_service.py          ← MongoDB async queries
└── models/
    └── intent_classifier/     ← Your fine-tuned model goes here
```

---

## Setup (Step by Step)

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Start MongoDB
```bash
# Make sure MongoDB is running locally
mongod --dbpath /data/db
```

### 3. Seed the database
```bash
python seed_db.py
```
This creates the `edi_project` database and inserts all 18 intent records.

### 4. Run the backend
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Open Swagger docs
```
http://localhost:8000/docs
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Root info |
| GET | `/voice/health` | Health check |
| POST | `/voice/process` | **Main endpoint** — audio in, response out |
| POST | `/voice/text` | Text-only input (testing without mic) |
| GET | `/voice/intents` | List all intents in DB |

### POST /voice/process
**Request (multipart/form-data):**
```
audio: <audio file>      (WAV or WebM)
language: "hi"           ("en", "hi", or "mr")
```

**Response:**
```json
{
  "success": true,
  "transcript": "mujhe pm kisan ki kist check karni hai",
  "intent": "check_installment_status",
  "intent_confidence": 0.94,
  "scheme_data": {
    "intent": "check_installment_status",
    "scheme": "PM Kisan",
    "title": "Check PM Kisan Installment Status",
    "description": "...",
    "steps": ["..."],
    "documents_required": [],
    "official_link": "https://pmkisan.gov.in"
  },
  "response_text": "Check PM Kisan Installment Status. ...",
  "audio_base64": "<base64 MP3 string>",
  "language": "hi",
  "method": "model"
}
```

### POST /voice/text
```json
{
  "text": "PM Kisan kist kab aayegi",
  "language": "hi"
}
```

---

## Supported Intents (18 total)

### PM Kisan
| Intent | Description |
|--------|-------------|
| `check_installment_status` | Check if installment was credited |
| `register_pmkisan` | New farmer registration |
| `beneficiary_list_pmkisan` | Village/district wise list |
| `eligibility_pmkisan` | Who can apply |
| `documents_pmkisan` | Required documents |
| `update_aadhaar_pmkisan` | Aadhaar linking/correction |

### Ladki Bahin Yojana
| Intent | Description |
|--------|-------------|
| `apply_ladki_bahin` | How to apply |
| `eligibility_ladki_bahin` | Who is eligible |
| `documents_ladki_bahin` | Required documents |
| `status_ladki_bahin` | Application status |
| `benefits_ladki_bahin` | Rs. 1500/month benefit |
| `last_date_ladki_bahin` | Registration deadline |

### MahaDBT
| Intent | Description |
|--------|-------------|
| `apply_subsidy_mahadbt` | Apply for subsidy |
| `subsidy_status_mahadbt` | Check application status |
| `eligibility_mahadbt` | Eligibility criteria |
| `documents_mahadbt` | Required documents |
| `scheme_information_mahadbt` | About MahaDBT portal |
| `login_help_mahadbt` | Login/password help |

---

## Pipeline Flow (Viva Explanation)

```
User Speaks
    ↓
React Frontend records audio + sends language code
    ↓
POST /voice/process (FastAPI)
    ↓
Faster-Whisper (STT)
  - Explicit language passed ("hi"/"mr"/"en")
  - VAD filter removes silence
  - Returns transcript
    ↓
Intent Classifier (DistilBERT fine-tuned)
  - Sequence classification
  - Returns intent label + confidence score
  - Fallback: keyword matching if model not loaded
    ↓
MongoDB Query (motor async)
  - Looks up intent in scheme_intents collection
  - Returns structured scheme data
    ↓
Response Generator (tts_service.build_response_text)
  - Builds natural language response from DB data
  - Language-aware (Hindi/Marathi/English templates)
    ↓
gTTS (Text-to-Speech)
  - Converts response text to MP3
  - Returns base64-encoded audio
    ↓
JSON Response to Frontend
  - transcript, intent, scheme_data, response_text, audio_base64
```

---

## Why These Tech Choices (Viva Answers)

**Faster-Whisper over standard Whisper:**
- 4x faster on CPU with same accuracy
- `int8` quantization reduces memory usage
- Same multilingual support

**gTTS over Coqui TTS:**
- Coqui has NO Marathi voice model
- gTTS supports Marathi (`mr`) cleanly
- Hindi quality is far better in gTTS
- Coqui is suitable only if fully offline is needed

**MuRIL over DistilBERT (recommended upgrade):**
- DistilBERT was pre-trained mostly on English
- MuRIL was pre-trained on 17 Indian languages including Hindi and Marathi
- Fine-tuning MuRIL on your dataset gives better accuracy for Indic language queries

**Motor (async MongoDB) over PyMongo:**
- FastAPI is async — blocking PyMongo calls would freeze the server
- Motor is the official async MongoDB driver — zero extra setup

---

## Training Your Intent Model

After your dataset is ready (90 sentences/intent × 18 intents):

```python
from transformers import AutoTokenizer, AutoModelForSequenceClassification, Trainer, TrainingArguments
from datasets import Dataset
import pandas as pd

# Load your CSV
df = pd.read_csv("intent_dataset_90.csv")

# Encode labels
label2id = {label: i for i, label in enumerate(df['intent'].unique())}
id2label = {i: label for label, i in label2id.items()}
df['label'] = df['intent'].map(label2id)

# Tokenize
model_name = "google/muril-base-cased"   # better than distilbert for Indic
tokenizer = AutoTokenizer.from_pretrained(model_name)

def tokenize(batch):
    return tokenizer(batch['sentence'], truncation=True, padding='max_length', max_length=128)

dataset = Dataset.from_pandas(df[['sentence', 'label']])
dataset = dataset.map(tokenize, batched=True)
dataset = dataset.train_test_split(test_size=0.2)

# Model
model = AutoModelForSequenceClassification.from_pretrained(
    model_name,
    num_labels=len(label2id),
    id2label=id2label,
    label2id=label2id
)

# Train
args = TrainingArguments(
    output_dir="./models/intent_classifier",
    num_train_epochs=5,
    per_device_train_batch_size=16,
    evaluation_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
)
trainer = Trainer(model=model, args=args, train_dataset=dataset['train'], eval_dataset=dataset['test'])
trainer.train()
trainer.save_model("./models/intent_classifier")
tokenizer.save_pretrained("./models/intent_classifier")
print("Model saved to ./models/intent_classifier")
```

Then update `config.py`:
```python
INTENT_MODEL_PATH = "./models/intent_classifier"
```

---

## Offline Support

| Component | Offline? |
|-----------|----------|
| Faster-Whisper STT | ✅ Fully offline |
| Intent Classifier | ✅ Fully offline (local model) |
| MongoDB | ✅ Local instance |
| gTTS | ❌ Needs internet |
| gTTS fallback | Shows text response only if TTS fails |

**For demo: say** — *"The system supports semi-offline operation. STT and NLP run entirely locally. TTS uses gTTS which requires internet, but the system gracefully degrades to text-only response if offline."*
