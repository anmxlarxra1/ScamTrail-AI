"""Create the database tables (idempotent) and optionally load the synthetic demo data.

    python init_db.py           # create tables + default user + model metrics
    python init_db.py --demo    # also analyse & store the 35 SYNTHETIC demo examples
    python init_db.py --reset   # DELETE the SQLite file first (asks for confirmation)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND))

from app.core.config import get_settings  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--demo", action="store_true")
    p.add_argument("--reset", action="store_true")
    p.add_argument("--yes", action="store_true", help="Skip confirmation for --reset")
    a = p.parse_args()
    url = get_settings().database_url

    if a.reset and url.startswith("sqlite:///"):
        db_file = Path(url.replace("sqlite:///", ""))
        if db_file.exists():
            if not a.yes and input(f"Delete {db_file}? [y/N] ").strip().lower() != "y":
                print("Aborted.")
                return 1
            db_file.unlink()
            print(f"Deleted {db_file}")

    from app.database.database import SessionLocal, init_db

    init_db()
    print(f"Database ready: {url}")

    if a.demo:
        from app.schemas.analysis import AnalyzeRequest
        from app.services.analyzer import analyze_posting

        examples = json.loads((BACKEND / "data/demo/demo_examples.json").read_text(encoding="utf-8"))["examples"]
        fields = AnalyzeRequest.model_fields.keys()
        with SessionLocal() as db:
            for e in examples:
                analyze_posting(AnalyzeRequest(scan_type="detailed", **{k: v for k, v in e.items() if k in fields}),
                                db, scan_type="demo")
        print(f"Stored {len(examples)} SYNTHETIC demo analyses.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
