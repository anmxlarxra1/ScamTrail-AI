"""Training pipeline: TF-IDF + Logistic Regression.

Leakage controls
* Duplicates removed before splitting (preprocessing.load_dataset).
* Stratified train/test split with a fixed seed.
* TF-IDF lives inside a sklearn Pipeline, so during cross-validation and final training it is
  fitted on training folds only. The test set is used exactly once, for the final metrics.
"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline

from app.ml.evaluation import compute_metrics
from app.ml.preprocessing import load_dataset
from app.ml.predict import readable_term

log = logging.getLogger(__name__)
RANDOM_SEED = 42
TEST_SIZE = 0.2


def build_pipeline(C: float = 4.0) -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    ngram_range=(1, 2),
                    min_df=2,
                    max_df=0.95,
                    max_features=60000,
                    sublinear_tf=True,
                    strip_accents="unicode",
                ),
            ),
            (
                "clf",
                LogisticRegression(
                    C=C,
                    class_weight="balanced",
                    max_iter=3000,
                    solver="liblinear",
                    random_state=RANDOM_SEED,
                ),
            ),
        ]
    )


def split_dataset(df, seed: int = RANDOM_SEED, test_size: float = TEST_SIZE):
    return train_test_split(
        df["text"], df["label"], test_size=test_size, stratify=df["label"], random_state=seed
    )


def train(
    dataset_path: str | Path,
    output_dir: str | Path,
    dataset_name: str,
    is_synthetic: bool = False,
    tune: bool = True,
) -> dict:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    df, stats = load_dataset(dataset_path)
    log.info("Loaded %s rows after cleaning: %s", len(df), stats["class_counts"])
    X_train, X_test, y_train, y_test = split_dataset(df)

    n_min = int(min(y_train.value_counts()))
    folds = max(2, min(5, n_min))
    pipeline = build_pipeline()
    cv_info: dict = {}
    if tune and n_min >= 2:
        grid = GridSearchCV(
            pipeline,
            {"clf__C": [1.0, 4.0, 10.0]},
            scoring="f1",
            cv=StratifiedKFold(n_splits=folds, shuffle=True, random_state=RANDOM_SEED),
            n_jobs=1,
        )
        grid.fit(X_train, y_train)
        pipeline = grid.best_estimator_
        cv_info = {
            "cv_folds": folds,
            "cv_scoring": "f1",
            "param_grid": {"clf__C": [1.0, 4.0, 10.0]},
            "best_params": grid.best_params_,
            "best_cv_f1": round(float(grid.best_score_), 4),
            "cv_mean_f1_per_C": {
                str(p["clf__C"]): round(float(s), 4)
                for p, s in zip(grid.cv_results_["params"], grid.cv_results_["mean_test_score"])
            },
        }
    else:
        pipeline.fit(X_train, y_train)

    proba = pipeline.predict_proba(X_test)[:, 1]
    metrics = compute_metrics(y_test.to_numpy(), proba, threshold=0.5)

    # Most influential vocabulary (global explanation)
    vocab = np.array(pipeline.named_steps["tfidf"].get_feature_names_out())
    coefs = pipeline.named_steps["clf"].coef_[0]
    order = np.argsort(coefs)
    top_fraud = [{"term": readable_term(vocab[i]), "weight": round(float(coefs[i]), 3)} for i in order[::-1][:25]]
    top_genuine = [{"term": readable_term(vocab[i]), "weight": round(float(coefs[i]), 3)} for i in order[:25]]

    now = datetime.now(timezone.utc)
    slug = re.sub(r"[^a-z0-9]+", "-", dataset_name.lower().split("(")[0]).strip("-")[:30] or "dataset"
    model_version = f"tfidf-lr-{slug}-{now.strftime('%Y%m%d%H%M')}"

    metadata = {
        "model_version": model_version,
        "algorithm": "TF-IDF (word 1-2 grams) + Logistic Regression (class_weight=balanced)",
        "dataset_name": dataset_name,
        "dataset_path": str(Path(dataset_path).name),
        "is_synthetic": is_synthetic,
        "random_seed": RANDOM_SEED,
        "test_size": TEST_SIZE,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "train_class_counts": {"genuine": int((y_train == 0).sum()), "fraudulent": int((y_train == 1).sum())},
        "test_class_counts": {"genuine": int((y_test == 0).sum()), "fraudulent": int((y_test == 1).sum())},
        "cleaning": stats,
        "cross_validation": cv_info,
        "vocabulary_size": int(len(vocab)),
        "sklearn_version": sklearn.__version__,
        "trained_at": now.isoformat(),
        "decision_threshold": 0.5,
        "probability_note": (
            "Trained with class_weight='balanced', so the probability reflects a balanced "
            "(50/50) prior rather than the real-world rate of fraud. Treat it as a relative "
            "model score, not a calibrated chance that the posting is a scam."
        ),
        "top_fraud_terms": top_fraud,
        "top_genuine_terms": top_genuine,
    }
    result = {**metadata, "test_metrics": metrics}

    joblib.dump({"pipeline": pipeline, "metadata": metadata}, output_dir / "fraud_model.joblib", compress=3)
    with open(output_dir / "metrics.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    log.info("Saved model %s", model_version)
    return result
