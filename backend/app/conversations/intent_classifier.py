from functools import lru_cache
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

MODEL_DIR = (
    Path(__file__).resolve().parents[3]
    / "ml" / "artifacts" / "rubert-intent"
)


@lru_cache(maxsize=1)
def load_classifier():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_DIR, local_files_only=True
    )
    model.eval()
    return tokenizer, model


def predict_intent(text: str) -> str:
    tokenizer, model = load_classifier()
    inputs = tokenizer(text, truncation=True, max_length=64, return_tensors="pt")

    with torch.inference_mode():
        label_id = model(**inputs).logits.argmax(dim=-1).item()

    return model.config.id2label[label_id]