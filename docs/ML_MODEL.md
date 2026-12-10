# ML model card – ScamShield fraud classifier

| | |
|---|---|
| Task | Binary text classification: FRAUDULENT (1) vs GENUINE (0) job posting |
| Algorithm | TF-IDF (word 1–2 grams, min_df 2, max_df 0.95, 60k features, sublinear TF) → Logistic Regression (liblinear, class_weight=balanced, C = 10 chosen by CV) |
| Code | `backend/app/ml/preprocessing.py`, `train.py`, `evaluation.py`, `predict.py`; CLIs `train_model.py`, `evaluate_model.py`, `predict.py` |
| Artefacts | `trained_models/fraud_model.joblib` (pipeline + metadata), `metrics.json`, `evaluation_report.json` |
| Reproducibility | Fixed seed 42; two independent training runs produced identical metrics |

## Dataset
**EMSCAD – Employment Scam Aegean Dataset** (University of the Aegean; Vidros et al., *Future Internet* 2017), via Kaggle "Real or Fake Job Posting Prediction" (CC0).
* 17,880 postings (17,014 genuine, 866 fraudulent), published 2012–2014 through the Workable ATS.
* Fields used as text: title, location, department, salary_range, company_profile, description, requirements, benefits, employment_type, required_experience, required_education, industry, function.

## Pipeline
1. Load CSV (EMSCAD format, or any CSV with `text` + `label` columns).
2. Clean: fill missing values, drop rows without labels or with <20 characters, drop texts with conflicting labels, **remove exact duplicates (420)** so copies cannot leak across the split.
3. Normalise: strip HTML, split glued words, replace URLs/emails/phones/money with tokens, lowercase, remove punctuation.
4. Stratified 80/20 split (13,968 train / 3,492 test).
5. 5-fold stratified CV **on the training set only** to choose C ∈ {1, 4, 10} by F1 (CV F1: 0.841 / 0.865 / 0.877). TF-IDF sits inside the Pipeline, so it is refitted on each training fold.
6. Single evaluation on the untouched test set; save with Joblib.

## Test-set results
| Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|
| 0.9877 | 0.9211 | 0.8187 | 0.8669 | 0.9894 | 0.9280 |

Confusion matrix: TN 3309, FP 12, FN 31, TP 140 (threshold 0.5).

## Explainability
* Global: the top positive and negative coefficients are stored in `metrics.json` and shown on the About page.
* Local: for each prediction, the contribution of each term (tf-idf × coefficient) is computed and the top "fraud-leaning" and "genuine-leaning" terms are shown on the results page.

## Limitations (please read)
* **Domain shift:** EMSCAD is mostly US/UK/Greek postings from 2012–2014. Indian scams (UPI, Aadhaar, Telegram tasks) are rare or absent. On short Indian-style scam texts the model often outputs low probabilities, e.g. 0.24 for *"Pay Rs 999 registration fee… WhatsApp only. Guaranteed selection."* The rule engine covers this gap; the hybrid score still rates that text HIGH (88).
* Some top fraud terms (e.g. *hospital*, *subsea*, *offshore*) reflect specific scam campaigns in the dataset, not general fraud signals.
* Probabilities come from class-balanced training and are **not calibrated** to real-world prevalence.
* Not validated on any Indian dataset. The synthetic demo examples were written by the developers and are **not** used for any reported metric.
* Text-only: no logo, domain-age or company-registry features.

## Retraining with your own data
```
python train_model.py --dataset path/to/your.csv --name "My dataset"
```
CSV needs `text` and `label` columns (labels: 1/0, fraud/genuine, fake/real…). Collecting labelled Indian postings and retraining is the most valuable next step.
