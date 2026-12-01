"""Point 7 of docs/analysis-plan.md: unsolicited DMs received by the research accounts.

Descriptive case study, unit = sender (all DMs of one sender to one account read together).
No Telegram access: reads data/raw/dms/<topic>/dms.jsonl, the join logs and the message dumps.

- Type of sender: hand label in ``data/interim/dms/sender_labels.csv`` (``bot_service``,
  ``bot_promo``, ``impersonation`` = fake admin / support, ``investment`` = coin pitch,
  ``opener`` = bare greeting, ``unclear``, ``self_initiated`` = answer to our own action,
  left out). We never reply, so an opener stays ambiguous: "unsolicited contact", not scam.
- Who the sender is: sender id against the **final** dumps of both arms (admin lists and
  authors), recomputed here (the logger matched against the dumps of its day).
- Timing: minutes between the account's most recent join event before the first DM and the
  DM (a short gap points to the group just joined as the source).
- Exposure: human senders per group the account was a member of, and per 100 group-days of
  membership (join event → removal or end of observation 2026-12-01).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
END = pd.Timestamp("2026-12-01T18:00:00Z")
MEMBER_STATUS = {"joined", "needs_verification", "restricted"}  # visible in the member list


def load_dms(topic: str) -> pd.DataFrame:
    d = pd.read_json(ROOT / f"data/raw/dms/{topic}/dms.jsonl", lines=True,
                     dtype={"sender": str}, convert_dates=False)
    d["received_at"] = pd.to_datetime(d["received_at"], utc=True)
    return d.assign(topic=topic)


def load_joins(topic: str) -> pd.DataFrame:
    j = pd.read_csv(ROOT / f"data/interim/{topic}/joins/joins.csv")
    j["t"] = pd.to_datetime(j["date_utc"] + " " + j["time_utc"], utc=True)
    return j.sort_values("t")


def membership(joins: pd.DataFrame) -> pd.DataFrame:
    """Per chat: first member event and end (removal or END)."""
    rows = []
    for chat, g in joins[joins["kind"] == "groups"].groupby("chat"):
        m = g[g["status"].isin(MEMBER_STATUS)]
        if m.empty:
            continue
        start = m["t"].min()
        rem = g[(g["status"] == "removed") & (g["t"] > start)]
        end = rem["t"].min() if len(rem) else END
        rows.append({"chat": chat, "start": start, "end": end,
                     "days": (end - start).total_seconds() / 86400})
    return pd.DataFrame(rows)


def dump_indexes() -> tuple[dict[str, set], dict[str, set]]:
    from src.collect.dms import build_indexes
    admins, authors = {}, {}
    for t in ("crypto", "conspiracy"):
        a, m = build_indexes(ROOT / f"data/raw/{t}/messages")
        admins.update(a)
        authors.update(m)
    return admins, authors


def senders(topic: str, labels: pd.DataFrame, admins: dict, authors: dict) -> pd.DataFrame:
    d, j = load_dms(topic), load_joins(topic)
    attempts = j[j["status"] != "removed"]
    rows = []
    for i, (s, g) in enumerate(d.sort_values("received_at").groupby("sender", sort=False), 1):
        first = g["received_at"].min()
        before = attempts[attempts["t"] <= first]
        last = before.iloc[-1] if len(before) else None
        rows.append({
            "topic": topic, "sender": s, "sender_ref": f"{topic[:2].upper()}{i:02d}",
            "n_dms": len(g), "first_dm": first, "last_dm": g["received_at"].max(),
            "is_bot": bool(g["sender_is_bot"].any()), "is_scam": bool(g["sender_is_scam"].any()),
            "is_fake": bool(g["sender_is_fake"].any()),
            "is_premium": bool(g["sender_is_premium"].any()),
            "has_link": bool(g["urls"].map(len).sum() > 0),
            "has_media": bool(g["media"].notna().any()),
            "admin_in": ";".join(sorted(c for c, ids in admins.items() if s in ids)),
            "author_in": ";".join(sorted(c for c, ids in authors.items() if s in ids)),
            "last_join_chat": last["chat"] if last is not None else "",
            "minutes_after_last_join": (first - last["t"]).total_seconds() / 60
            if last is not None else None,
            "joins_in_prev_60min": int(((before["t"] > first - pd.Timedelta("60min"))).sum()),
        })
    out = pd.DataFrame(rows).merge(labels[["topic", "sender", "label", "note"]],
                                    on=["topic", "sender"], how="left")
    out["n_admin_in"] = out["admin_in"].map(lambda x: len(x.split(";")) if x else 0)
    out["n_author_in"] = out["author_in"].map(lambda x: len(x.split(";")) if x else 0)
    return out


def summary(s: pd.DataFrame, mem: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for topic, t in s.groupby("topic"):
        t = t[t["label"] != "self_initiated"]
        h = t[~t["is_bot"]]
        m = mem[topic]
        r = {"topic": topic, "senders": len(t), "dms": int(t["n_dms"].sum()),
             "bot_senders": int(t["is_bot"].sum()), "human_senders": len(h),
             "observation_start": m["start"].min().date(), "observation_end": END.date(),
             "member_groups": len(m), "member_group_days": round(m["days"].sum(), 1),
             "human_per_group": len(h) / len(m) if len(m) else None,
             "human_per_100_group_days": 100 * len(h) / m["days"].sum() if len(m) else None,
             "humans_premium": int(h["is_premium"].sum()),
             "humans_scam_or_fake_flag": int((h["is_scam"] | h["is_fake"]).sum()),
             "humans_admin_somewhere": int((h["n_admin_in"] > 0).sum()),
             "humans_author_somewhere": int((h["n_author_in"] > 0).sum()),
             "humans_median_min_after_join": h["minutes_after_last_join"].median(),
             "humans_within_60min_of_join": int((h["minutes_after_last_join"] <= 60).sum())}
        for lab, n in t["label"].value_counts().items():
            r[f"label_{lab}"] = int(n)
        rows.append(r)
    return pd.DataFrame(rows)


def compute() -> tuple[pd.DataFrame, pd.DataFrame]:
    labels = pd.read_csv(ROOT / "data/interim/dms/sender_labels.csv", dtype={"sender": str})
    admins, authors = dump_indexes()
    s = pd.concat([senders(t, labels, admins, authors) for t in ("crypto", "conspiracy")],
                  ignore_index=True)
    mem = {t: membership(load_joins(t)) for t in ("crypto", "conspiracy")}
    return s, summary(s, mem)
