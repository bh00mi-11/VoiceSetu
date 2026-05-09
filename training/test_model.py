from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
import pickle

# -----------------------------
# Load model
# -----------------------------
model_path = "../models/intent_model"

tokenizer = AutoTokenizer.from_pretrained(model_path)
model = AutoModelForSequenceClassification.from_pretrained(model_path)

model.eval()

# -----------------------------
# Load label encoder
# -----------------------------
with open("../models/label_encoder.pkl", "rb") as f:
    label_encoder = pickle.load(f)


# -----------------------------
# Prediction function
# -----------------------------
def predict_intent(text):

    text_lower = text.lower()

    # Rule-based override
    if "login" in text_lower or "sign in" in text_lower:
        return "login_help_mahadbt"

    # Model prediction
    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=64
    )

    with torch.no_grad():
        outputs = model(**inputs)

    probs = torch.nn.functional.softmax(outputs.logits, dim=1)

    predicted_class = torch.argmax(probs).item()

    intent = label_encoder.inverse_transform([predicted_class])[0]

    return intent


# -----------------------------
# Interactive testing
# -----------------------------
print("\nModel Loaded. Type a question (type 'exit' to stop)\n")

while True:

    user_input = input("User: ")

    if user_input.lower() == "exit":
        break

    intent = predict_intent(user_input)

    print("\nFinal Predicted Intent:", intent)
    print()