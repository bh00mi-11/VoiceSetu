import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from transformers import BertTokenizer, BertForSequenceClassification, Trainer, TrainingArguments
from datasets import Dataset
import pickle
from sklearn.metrics import accuracy_score, f1_score
import numpy as np

# -----------------------------
# Load Dataset
# -----------------------------
df = pd.read_csv("../dataset/intent_dataset.csv")

df = df[["sentence", "intent"]]

# Remove empty rows
df = df.dropna()

# -----------------------------
# Encode Labels
# -----------------------------
label_encoder = LabelEncoder()
df["label"] = label_encoder.fit_transform(df["intent"])

# Save label encoder (needed for prediction later)
with open("../models/label_encoder.pkl", "wb") as f:
    pickle.dump(label_encoder, f)

# -----------------------------
# Train Test Split
# -----------------------------
train_texts, test_texts, train_labels, test_labels = train_test_split(
    df["sentence"],
    df["label"],
    test_size=0.2,
    random_state=42,
    stratify=df["label"]
)

# -----------------------------
# Convert to HuggingFace Dataset
# -----------------------------
train_dataset = Dataset.from_dict({
    "text": list(train_texts),
    "label": list(train_labels)
})

test_dataset = Dataset.from_dict({
    "text": list(test_texts),
    "label": list(test_labels)
})

# -----------------------------
# Load Tokenizer
# -----------------------------
tokenizer = BertTokenizer.from_pretrained("bert-base-multilingual-cased")

# -----------------------------
# Tokenization
# -----------------------------
def tokenize(example):
    return tokenizer(
        example["text"],
        padding="max_length",
        truncation=True,
        max_length=64
    )

train_dataset = train_dataset.map(tokenize, batched=True)
test_dataset = test_dataset.map(tokenize, batched=True)

# Format dataset for PyTorch
train_dataset.set_format(type="torch", columns=["input_ids", "attention_mask", "label"])
test_dataset.set_format(type="torch", columns=["input_ids", "attention_mask", "label"])

# -----------------------------
# Load Model
# -----------------------------
model = BertForSequenceClassification.from_pretrained(
    "bert-base-multilingual-cased",
    num_labels=len(label_encoder.classes_)
)
# -----------------------------
# Metrics — IMPORTANT for viva (F1, Accuracy)
# -----------------------------
def compute_metrics(eval_pred):
    logits, labels = eval_pred
    predictions = np.argmax(logits, axis=1)
    acc = accuracy_score(labels, predictions)
    f1  = f1_score(labels, predictions, average="weighted")
    return {"accuracy": round(acc, 4), "f1": round(f1, 4)}
# -----------------------------
# Training Arguments
# -----------------------------
training_args = TrainingArguments(
    output_dir="../models",
    num_train_epochs=15,             
    per_device_train_batch_size=16,   
    per_device_eval_batch_size=16,
    learning_rate=3e-5,               
    eval_strategy="epoch",
    save_strategy="epoch",
    load_best_model_at_end=True,
    metric_for_best_model="f1",     
    greater_is_better=True,           
    logging_dir="../logs",
    logging_steps=20,
    warmup_ratio=0.1,                 
    weight_decay=0.01,
)

# -----------------------------
# Trainer
# -----------------------------
trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
    compute_metrics=compute_metrics,
    eval_dataset=test_dataset
)

# -----------------------------
# Train
# -----------------------------
trainer.train()

# -----------------------------
# Save Model
# -----------------------------
model.save_pretrained("../models/intent_model")
tokenizer.save_pretrained("../models/intent_model")

print("Training complete. Model saved.")