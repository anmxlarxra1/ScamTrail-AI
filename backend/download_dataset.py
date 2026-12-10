"""Download the public EMSCAD fake job postings dataset (~50 MB, 17,880 labelled postings).

Source: Employment Scam Aegean Dataset (University of the Aegean), distributed on Kaggle as
"Real or Fake Job Posting Prediction" (shivamb/real-or-fake-fake-jobposting-prediction, CC0).

If the automatic download fails (no internet / blocked), download `fake_job_postings.csv`
manually from Kaggle and place it at backend/data/raw/fake_job_postings.csv.
"""
from __future__ import annotations

import sys
import urllib.request
from pathlib import Path

DEST = Path(__file__).resolve().parent / "data" / "raw" / "fake_job_postings.csv"
MIRRORS = [
    "https://raw.githubusercontent.com/abbylmm/fake_job_posting/main/data/fake_job_postings.csv",
]
KAGGLE = "https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction"


def main() -> int:
    if DEST.exists() and DEST.stat().st_size > 1_000_000:
        print(f"Dataset already present: {DEST}")
        return 0
    DEST.parent.mkdir(parents=True, exist_ok=True)
    for url in MIRRORS:
        try:
            print(f"Downloading {url} ...")
            tmp = DEST.with_suffix(".part")
            urllib.request.urlretrieve(url, tmp)
            head = tmp.read_text(encoding="utf-8", errors="ignore")[:500]
            if "fraudulent" not in head:
                raise ValueError("Downloaded file does not look like the EMSCAD CSV")
            tmp.replace(DEST)
            print(f"Saved to {DEST} ({DEST.stat().st_size / 1e6:.1f} MB)")
            return 0
        except Exception as exc:
            print(f"  failed: {exc}")
    print("\nAutomatic download failed. Download fake_job_postings.csv manually from:")
    print(f"  {KAGGLE}\nand save it as {DEST}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
