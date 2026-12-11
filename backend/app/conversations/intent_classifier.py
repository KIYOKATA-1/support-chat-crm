from functools import lru_cache
from pathlib import Path
from threading import Lock

MODEL_DIR = (
    Path(__file__).resolve().parents[3]
    / "ml" / "artifacts" / "rubert-intent"
)
_load_lock = Lock()


@lru_cache(maxsize=1)
def _load_classifier():
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_DIR, local_files_only=True
    )
    model.eval()
    return tokenizer, model


def load_classifier():
    # A second request arriving during the first cache miss waits for the same model.
    with _load_lock:
        return _load_classifier()


def predict_intent(text: str) -> str:
    import torch

    tokenizer, model = load_classifier()
    inputs = tokenizer(text, truncation=True, max_length=64, return_tensors="pt")

    with torch.inference_mode():
        label_id = model(**inputs).logits.argmax(dim=-1).item()

    return model.config.id2label[label_id]
