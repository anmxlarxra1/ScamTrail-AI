"""Generate demo CSV files from data/demo/demo_examples.json (all SYNTHETIC).

* demo_training_synthetic.csv : text,label  - for `python train_model.py --demo` only
* demo_bulk_upload.csv        : sample file for the Bulk Analysis (CSV upload) feature
"""
import csv
import json
from pathlib import Path

DEMO = Path(__file__).resolve().parents[1] / "data" / "demo"


def main() -> None:
    examples = json.loads((DEMO / "demo_examples.json").read_text(encoding="utf-8"))["examples"]

    with open(DEMO / "demo_training_synthetic.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["text", "label"])
        for e in examples:
            if e["label"] not in ("FRAUDULENT", "GENUINE"):
                continue  # UNVERIFIED examples have no ground truth
            text = "\n".join(x for x in [e["job_title"], e["company_name"], e["salary_offered"], e["job_text"],
                                         e["additional_requirements"]] if x)
            w.writerow([text, 1 if e["label"] == "FRAUDULENT" else 0])

    cols = ["job_title", "company_name", "company_website", "recruiter_email", "salary_offered", "job_location",
            "employment_type", "experience_required", "application_fee", "interview_process", "application_url",
            "job_description"]
    with open(DEMO / "demo_bulk_upload.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols + ["synthetic_label"])
        for e in examples:
            row = [e.get(c, "") for c in cols[:-1]] + [e["job_text"] + (" " + e["additional_requirements"] if e["additional_requirements"] else "")]
            w.writerow(row + [f"SYNTHETIC-{e['label']}"])
    print(f"Wrote {len(examples)} synthetic examples to {DEMO}")


if __name__ == "__main__":
    main()
