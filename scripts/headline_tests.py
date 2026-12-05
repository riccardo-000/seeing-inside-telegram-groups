"""Point 8 (draft, 2026-12-05): headline tests of points 5c, 6b, 6c with Holm correction.

`style_summary.csv` and `links_summary.csv` hold thousands of rows (bands, variants,
exploratory measures) with uncorrected sign-test p-values. The paper quotes only the few
contrasts below as **headline** results; their p-values are Holm-corrected, both within each
family and across all headline tests. Everything else stays exploratory.

The list follows the research questions (informality of admins, the register of each
community, where group links lead), not the p-values. It is a **draft** to be agreed by the
team (see memory/decisions.md, 2026-12-05): it was drawn up after the results were seen, so
the paper must say so (plan section 8 asked for a list frozen in advance).

Reads data/processed/style_summary.csv, links_summary.csv (run scripts/style.py and
scripts/links.py first). Writes data/processed/headline_tests.csv.

Usage:
    python scripts/headline_tests.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.utils.config import DATA_PROCESSED

# (family, source, topic, measure, contrast); style rows: band long100, variant all
STYLE_6B = ["pron1s", "pron2", "slang", "profanity", "caps", "emoji"]
HEADLINE = (
    [("6b_admin_style", "style", t, f"{m}_per100w", "admin_channel")
     for t in ("crypto", "conspiracy") for m in STYLE_6B]
    + [("6c_registers", "style", "crypto", "investor_per100w", "admin_channel"),
       ("6c_registers", "style", "crypto", "investor_per100w", "user_admin"),
       ("6c_registers", "style", "conspiracy", "religious_per100w", "admin_channel"),
       ("6c_registers", "style", "conspiracy", "religious_per100w", "user_channel")]
    + [("5c_links", "links", t, m, c) for t in ("crypto", "conspiracy") for m, c in (
        ("any_signal_of_links", "group_channel"),    # risk indicators, not verified fraud
        ("dest_private_of_tg", "group_channel"),
        ("outside_of_links", "user_admin"))]         # channel = 0 by construction
)


def holm(p: pd.Series) -> pd.Series:
    """Holm step-down adjusted p-values (same index as p)."""
    s = p.sort_values()
    m = len(s)
    adj = (s * (m - pd.Series(range(m), index=s.index))).cummax().clip(upper=1.0)
    return adj.reindex(p.index)


def main() -> None:
    style = pd.read_csv(DATA_PROCESSED / "style_summary.csv")
    style = style[(style["variant"] == "all") & (style["band"] == "long100")]
    links = pd.read_csv(DATA_PROCESSED / "links_summary.csv")
    links = links[links["variant"] == "all"]
    src = {"style": style, "links": links}
    rows = []
    for fam, s, topic, measure, contrast in HEADLINE:
        d = src[s]
        r = d[(d["topic"] == topic) & (d["measure"] == measure) & (d["contrast"] == contrast)]
        if len(r) != 1:
            raise SystemExit(f"missing or duplicate row: {s} {topic} {measure} {contrast}")
        rows.append({"family": fam, "source": s, **r.iloc[0].drop(["variant", "band"],
                                                                     errors="ignore").to_dict()})
    out = pd.DataFrame(rows)
    out["p_holm_family"] = out.groupby("family", group_keys=False)["sign_p"].apply(holm)
    out["p_holm_all"] = holm(out["sign_p"])
    # a zero median with a small p only says the signs are unbalanced, not that the level moved
    out["median_zero"] = out["median_diff"].abs() < 1e-12
    path = DATA_PROCESSED / "headline_tests.csv"
    out.to_csv(path, index=False)
    print(f"-> {path} ({len(out)} rows)")
    cols = ["family", "topic", "measure", "contrast", "n_pairs", "median_diff", "n_pos",
            "n_neg", "sign_p", "p_holm_family", "p_holm_all", "median_zero"]
    with pd.option_context("display.width", 200):
        print(out[cols].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
