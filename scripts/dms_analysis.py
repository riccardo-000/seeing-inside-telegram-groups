"""Point 7: DM case study (no Telegram). Writes data/processed/dms_senders.csv (one row per
sender, pseudonymous ref, no message text, no sender id) and dms_summary.csv (per arm).

Usage:
    python scripts/dms_analysis.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.analyze.dms import compute
from src.utils.config import DATA_PROCESSED


def main() -> None:
    s, summ = compute()
    s.drop(columns=["sender"]).to_csv(DATA_PROCESSED / "dms_senders.csv", index=False)
    summ.to_csv(DATA_PROCESSED / "dms_summary.csv", index=False)
    print(f"-> dms_senders.csv ({len(s)} senders), dms_summary.csv")


if __name__ == "__main__":
    main()
