"""Point 5c (decision 2026-12-01): deep link analysis, both arms. No Telegram, no site opened.

Steps:
  1. every link in the window with its poster (src/analyze/links.py; ~75 s, cached in
     data/interim/links/links_raw.csv.gz — use --fresh to rebuild);
  2. category (hand labels, src/analyze/link_labels.py) and suspicion signals: blocklists and
     RDAP registration dates (run scripts/links_external.py first; without them those
     signals are just empty), brand look-alikes, risky TLDs, shorteners / redirectors,
     private Telegram invites, bot referrals;
  3. where Telegram links lead (own pair, other chats of the study, bots, private, external);
  4. per pair × poster rates and paired comparisons: group − channel, admin − channel,
     user − admin (as point 6), with robustness variants.

Writes:
  data/interim/links/links_signals.csv.gz   one row per (message, target), with signals
  data/processed/links_domains.csv          per topic × web domain: counts, who, signals
  data/processed/links_tg_destinations.csv  per topic × Telegram target
  data/processed/links_categories.csv       per topic × poster × category (pooled shares)
  data/processed/links_voices.csv           per pair × poster: counts and rates
  data/processed/links_summary.csv          medians, paired differences, CI, sign test

Usage:
    python scripts/links.py [--fresh]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.analyze.links import (add_signals, extract, load_blocklists, message_flags,
                               paired_summary, tg_destination, voice_table)
from src.analyze.load import pairs
from src.utils.config import DATA_INTERIM, DATA_PROCESSED

LINKS = DATA_INTERIM / "links"


def domain_table(l: pd.DataFrame) -> pd.DataFrame:
    w = l[l["kind"] == "web"]
    g = w.groupby(["topic", "target"])
    out = g.agg(n_link_msgs=("msg_id", "size"), n_pairs=("pair_id", "nunique"),
                category=("category", "first"), label=("label", "first"),
                blocklist=("blocklist", lambda s: ";".join(sorted({x for x in s if x}))),
                lookalike=("lookalike", lambda s: ";".join(sorted({x for x in s if x}))),
                risky_tld=("risky_tld", "any"), min_age_days=("domain_age_days", "min"),
                ref_share=("ref", "mean"), channel_also_share=("channel_also", "mean"))
    who = pd.crosstab([w["topic"], w["target"]], w["who"], normalize="index").add_prefix("who_share_")
    side = pd.crosstab([w["topic"], w["target"]], w["side"], normalize="index").add_prefix("side_share_")
    return out.join(side).join(who).reset_index().sort_values(["topic", "n_link_msgs"],
                                                              ascending=[True, False])


def tg_table(l: pd.DataFrame) -> pd.DataFrame:
    t = l[l["kind"] == "telegram"]
    g = t.groupby(["topic", "target"])
    out = g.agg(n_link_msgs=("msg_id", "size"), n_source_pairs=("pair_id", "nunique"),
                tg_type=("tg_type", "first"), destination=("tg_dest", "first"))
    who = pd.crosstab([t["topic"], t["target"]], t["who"], normalize="index").add_prefix("who_share_")
    side = pd.crosstab([t["topic"], t["target"]], t["side"], normalize="index").add_prefix("side_share_")
    return out.join(side).join(who).reset_index().sort_values(["topic", "n_link_msgs"],
                                                              ascending=[True, False])


def category_table(msgs: pd.DataFrame) -> pd.DataFrame:
    m = msgs[msgs["who"].isin(["channel", "admin", "user", "bot"])]
    m = pd.concat([m, m[m["who"].isin(["admin", "user"])].assign(who="group")])
    cols = [c for c in m.columns if c.startswith(("cat_", "dest_"))]
    g = m.groupby(["topic", "who"])
    out = g[cols].mean().stack().rename("share_of_link_msgs").reset_index()
    out = out.rename(columns={"level_2": "category"})
    out["n_link_msgs"] = out.set_index(["topic", "who"]).index.map(g.size())
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true", help="re-extract links from the dumps")
    a = ap.parse_args()
    LINKS.mkdir(parents=True, exist_ok=True)
    raw, cnt = LINKS / "links_raw.csv.gz", LINKS / "counts.csv"
    if a.fresh or not raw.exists():
        links, counts = extract()
        links.to_csv(raw, index=False)
        counts.to_csv(cnt, index=False)
    links, counts = pd.read_csv(raw), pd.read_csv(cnt)
    print(f"{len(links):,} link rows")

    rdap_path = LINKS / "rdap.csv"
    rdap = pd.read_csv(rdap_path) if rdap_path.exists() else None
    lab5a = pd.read_csv(DATA_INTERIM / "invites" / "domains_to_label.csv")
    l = add_signals(links, load_blocklists(LINKS / "blocklists"), rdap, lab5a)
    p = pairs()
    study = {str(x).lower() for x in pd.concat([p["channel"], p["group"]])}
    l["tg_dest"] = tg_destination(l, study)
    l.to_csv(LINKS / "links_signals.csv.gz", index=False)

    msgs = message_flags(l)
    vt = voice_table(msgs, counts, pd.read_csv(DATA_PROCESSED / "chats.csv"))
    # robustness: without the largest group, without the group with most strong links
    gsize = vt[vt["who"] == "group"].set_index("pair_id")["n_messages"]
    gstrong = vt[vt["who"] == "group"].set_index("pair_id")["strong"]
    summ = [paired_summary(vt)]
    for topic in ("crypto", "conspiracy"):
        ids = vt.loc[vt["topic"] == topic, "pair_id"].unique()
        summ.append(paired_summary(vt[vt["topic"] == topic],
                                   exclude={gsize[ids].idxmax()}, variant="no_largest_group"))
        summ.append(paired_summary(vt[vt["topic"] == topic],
                                   exclude={gstrong[ids].idxmax()}, variant="no_top_strong"))
    summ.append(paired_summary(vt, min_links=5, variant="min_links_5"))
    summ.append(paired_summary(vt, min_links=30, variant="min_links_30"))
    summ.append(paired_summary(vt, min_admin=10, variant="min_admin_10"))
    summ.append(paired_summary(vt, min_admin=50, variant="min_admin_50"))

    out = {"links_domains": domain_table(l), "links_tg_destinations": tg_table(l),
           "links_categories": category_table(msgs), "links_voices": vt,
           "links_summary": pd.concat(summ, ignore_index=True)}
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    for name, df in out.items():
        df.to_csv(DATA_PROCESSED / f"{name}.csv", index=False)
        print(f"-> {DATA_PROCESSED / name}.csv ({len(df)} rows)")


if __name__ == "__main__":
    main()
