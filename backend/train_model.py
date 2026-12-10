"""Train the ScamShield fraud classifier.

Usage (from the backend folder, virtualenv active):
    python train_model.py                       # trains on data/raw/fake_job_postings.csv (EMSCAD)
    python train_model.py --dataset path.csv --name "My dataset"
    python train_model.py --demo                # trains on the SYNTHETIC demo set (NOT a validated model)
    python train_model.py --no-tune             # skip the C grid search (faster)
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND))

from app.core.logging_config import setup_logging  # noqa: E402
from app.ml.train import train  # noqa: E402

DEFAULT_DATASET = BACKEND / "data" / "raw" / "fake_job_postings.csv"
DEMO_DATASET = BACKEND / "data" / "demo" / "demo_training_synthetic.csv"


def main() -> int:
    setup_logging()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dataset", type=Path, default=None)
    p.add_argument("--name", default=None, help="Dataset name stored in metrics")
    p.add_argument("--demo", action="store_true", help="Train on the small synthetic demo dataset")
    p.add_argument("--output", type=Path, default=BACKEND / "trained_models")
    p.add_argument("--no-tune", action="store_true")
    a = p.parse_args()

    if a.demo:
        dataset, name, synthetic = DEMO_DATASET, "SYNTHETIC demo dataset (not real-world)", True
    else:
        dataset = a.dataset or DEFAULT_DATASET
        name = a.name or ("EMSCAD (Employment Scam Aegean Dataset)" if dataset == DEFAULT_DATASET else dataset.stem)
        synthetic = False

    if not dataset.exists():
        print(f"\n[ERROR] Dataset not found: {dataset}")
        print("Download the public EMSCAD dataset with:  python download_dataset.py")
        print("Or train the clearly-labelled demo model with:  python train_model.py --demo\n")
        return 1

    logging.info("Training on %s", dataset)
    result = train(dataset, a.output, name, is_synthetic=synthetic, tune=not a.no_tune)
    m = result["test_metrics"]
    print("\n================ TRAINING COMPLETE ================")
    print(f"Model version : {result['model_version']}")
    print(f"Dataset       : {name}{'  [SYNTHETIC - NOT VALIDATED]' if synthetic else ''}")
    print(f"Train / test  : {result['train_rows']} / {result['test_rows']}")
    print(json.dumps({k: m[k] for k in ['accuracy', 'precision', 'recall', 'f1_score', 'roc_auc', 'pr_auc']}, indent=2))
    print(f"Confusion matrix [[TN, FP], [FN, TP]]: {m['confusion_matrix']['matrix']}")
    print(f"Saved to {a.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
