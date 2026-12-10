"""Load the trained model once and score new postings."""
from __future__ import annotations

import json
import logging
import threading
from pathlib import Path

import joblib
import numpy as np
import sklearn

from app.ml.preprocessing import normalize_text

log = logging.getLogger(__name__)

_TOKEN_LABELS = {"urltoken": "[link]", "emailtoken": "[email address]", "phonetoken": "[phone number]", "moneytoken": "[money amount]"}


def readable_term(term: str) -> str:
    return " ".join(_TOKEN_LABELS.get(w, w) for w in term.split())


class FraudModel:
    def __init__(self, model_path: str, metrics_path: str | None = None):
        self.model_path = Path(model_path)
        self.metrics_path = Path(metrics_path) if metrics_path else None
        self.pipeline = None
        self.metadata: dict = {}
        self.load_error: str | None = None
        self.version_warning: str | None = None
        self._lock = threading.Lock()
        self.load()

    def load(self) -> None:
        with self._lock:
            self.pipeline, self.metadata, self.load_error, self.version_warning = None, {}, None, None
            if not self.model_path.exists():
                self.load_error = (
                    f"No trained model at {self.model_path}. Run: python download_dataset.py "
                    "then python train_model.py"
                )
                log.warning(self.load_error)
                return
            try:
                bundle = joblib.load(self.model_path)
                self.pipeline = bundle["pipeline"]
                self.metadata = bundle.get("metadata", {})
                trained_with = self.metadata.get("sklearn_version")
                if trained_with and trained_with != sklearn.__version__:
                    self.version_warning = (
                        f"Model trained with scikit-learn {trained_with}, running {sklearn.__version__}. "
                        "Retrain with `python train_model.py` if predictions look wrong."
                    )
                    log.warning(self.version_warning)
                log.info("Loaded model %s", self.metadata.get("model_version"))
            except Exception as exc:  # corrupt / incompatible pickle
                self.load_error = f"Could not load model: {exc}. Retrain with `python train_model.py`."
                log.exception("Model load failed")

    @property
    def available(self) -> bool:
        return self.pipeline is not None

    @property
    def version(self) -> str:
        return self.metadata.get("model_version", "unavailable")

    def predict(self, raw_text: str, top_n: int = 8) -> dict | None:
        if not self.available:
            return None
        text = normalize_text(raw_text)
        proba = float(self.pipeline.predict_proba([text])[0, 1])
        threshold = float(self.metadata.get("decision_threshold", 0.5))

        # Local explanation: per-term contribution = tfidf value * coefficient
        tfidf = self.pipeline.named_steps["tfidf"]
        clf = self.pipeline.named_steps["clf"]
        vec = tfidf.transform([text])
        idx = vec.indices
        contrib = vec.data * clf.coef_[0][idx]
        vocab = tfidf.get_feature_names_out()
        order = np.argsort(contrib)
        fraud_terms = [
            {"term": readable_term(str(vocab[idx[i]])), "contribution": round(float(contrib[i]), 4)}
            for i in order[::-1][:top_n] if contrib[i] > 0
        ]
        genuine_terms = [
            {"term": readable_term(str(vocab[idx[i]])), "contribution": round(float(contrib[i]), 4)}
            for i in order[:top_n] if contrib[i] < 0
        ]
        return {
            "probability": proba,
            "prediction": "FRAUDULENT" if proba >= threshold else "GENUINE",
            "threshold": threshold,
            "fraud_terms": fraud_terms,
            "genuine_terms": genuine_terms,
            "known_terms": int(vec.nnz),
        }

    def metrics(self) -> dict | None:
        if self.metrics_path and self.metrics_path.exists():
            with open(self.metrics_path, encoding="utf-8") as f:
                return json.load(f)
        return None


_model: FraudModel | None = None


def get_model() -> FraudModel:
    global _model
    if _model is None:
        from app.core.config import get_settings

        s = get_settings()
        _model = FraudModel(s.model_path, s.metrics_path)
    return _model


def set_model(model: FraudModel) -> None:
    global _model
    _model = model
