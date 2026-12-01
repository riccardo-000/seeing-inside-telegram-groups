"""Point 6b (decision 2026-12-01): admin writing style, channel vs group. No Telegram.

Writes:
  data/processed/style_voices.csv   per pair × voice (channel, admin, user,
                                    admin_as_channel) × length band: counts and measures
  data/processed/style_summary.csv  per topic × band × measure × contrast: medians, paired
                                    median difference, bootstrap 95% CI, sign test, with
                                    robustness variants (min admin 10 / 50, no largest group)

Usage:
    python scripts/style.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.analyze.style import compute, summary
from src.utils.config import DATA_PROCESSED


def main() -> None:
    st = compute()
    allb = st[st["band"] == "all"]
    users = allb[allb["voice"] == "user"].set_index("pair_id")["n_messages"]
    parts = [summary(st), summary(st, min_admin=10, variant="min_admin_10"),
             summary(st, min_admin=50, variant="min_admin_50")]
    for topic in ("crypto", "conspiracy"):
        ids = allb.loc[allb["topic"] == topic, "pair_id"].unique()
        biggest = users.reindex(ids).idxmax()
        parts.append(summary(st[st["topic"] == topic], exclude={biggest},
                             variant="no_largest_group"))
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    for name, df in (("style_voices", st), ("style_summary", pd.concat(parts))):
        df.to_csv(DATA_PROCESSED / f"{name}.csv", index=False)
        print(f"-> {DATA_PROCESSED / name}.csv ({len(df)} rows)")


if __name__ == "__main__":
    main()
