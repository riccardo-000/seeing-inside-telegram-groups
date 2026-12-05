"""Point 5c (decision 2026-12-01): deep link analysis, both arms (pandas only).

Every link in the window, with who posted it (channel / admin / user, bots and other
channels apart), where it points (registered web domain, or Telegram chat), a category for
the domain and suspicion signals computed **without opening any site** (project rule).
Shorteners are not resolved: their destination stays unknown.

Unit: one row per (message, target). A message with the same domain twice counts once for
that domain. Service messages and copies of channel posts in the group are left out (as in
points 2 and 6).
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

import pandas as pd

from src.analyze.invites import REF_PARAM, SIGNUP_PATH
from src.analyze.load import iter_pairs, read_admins
from src.analyze.structure import base_domain, fragment_map

TELEGRAM_HOSTS = {"t.me", "telegram.me", "telegram.dog"}
_TG_PATH = re.compile(r"^(?:https?://)?(?:www\.)?(?:t\.me|telegram\.me|telegram\.dog)/(.*)$", re.I)
_START = re.compile(r"[?&]start(app|group)?=", re.I)


def who(role: str, voice) -> str:
    """Poster: channel / admin / user / bot / other_channel / other."""
    if isinstance(voice, str):
        return voice
    return role if role in ("bot", "other_channel") else "other"


def telegram_target(path: str) -> tuple[str, str]:
    """(target, tg_type) of a t.me path (no host), e.g. 'NotcoinBot/app?startapp=x'.

    tg_type: ``private_invite`` (t.me/+hash, joinchat: link to a private chat, often
    throwaway), ``business_dm`` (t.me/m/…: opens a chat with a person), ``folder``
    (addlist), ``private_msg`` (t.me/c/…), ``bot`` (username ending in bot),
    ``bot_ref`` (bot with ?start / startapp = referral or tracking), ``chat`` (public
    channel, group or user).
    """
    p = path.strip().lstrip("/")
    head = re.split(r"[/?#]", p, maxsplit=1)[0]
    low = head.lower()
    if low.startswith("+") or low == "joinchat":
        return "t.me/+private", "private_invite"
    if low == "m":
        return "t.me/m", "business_dm"
    if low == "addlist":
        return "t.me/addlist", "folder"
    if low == "c":
        return "t.me/c", "private_msg"
    if low in ("s", "iv", "share", "proxy", "socks", "setlanguage", "boost", "giftcode"):
        return f"t.me/{low}", "telegram_feature"
    name = low.lstrip("@")
    if not re.fullmatch(r"[a-z0-9_]{3,}", name):
        return "", ""
    if name.endswith("bot"):
        return f"t.me/{name}", "bot_ref" if _START.search(p) else "bot"
    return f"t.me/{name}", "chat"


def message_links(urls, tme) -> list[dict]:
    """Link rows of one message (before fragment repair): target, kind, tg_type, url, ref."""
    out: dict[str, dict] = {}
    seen_tg = set()
    for u in urls if isinstance(urls, list) else []:
        m = _TG_PATH.match(u.strip())
        if m:
            target, tg_type = telegram_target(m.group(1))
            if target:
                seen_tg.add(target)
                r = out.setdefault(target, {"target": target, "kind": "telegram",
                                            "tg_type": tg_type, "url": u, "ref": False})
                if tg_type == "bot_ref":
                    r["tg_type"], r["ref"] = "bot_ref", True
            continue
        d = base_domain(u)
        if not d or d in TELEGRAM_HOSTS or d == "me":
            continue
        r = out.setdefault(d, {"target": d, "kind": "web", "tg_type": "", "url": u, "ref": False})
        if REF_PARAM.search(u) or SIGNUP_PATH.search(u):
            r["ref"] = True
    for p in tme if isinstance(tme, list) else []:  # t.me paths not seen as URLs
        target, tg_type = telegram_target(p)
        if target and target not in seen_tg:
            out[target] = {"target": target, "kind": "telegram", "tg_type": tg_type,
                           "url": "t.me/" + p, "ref": tg_type == "bot_ref"}
    return list(out.values())


def pair_links(pair: pd.Series, df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(link rows, per-poster message counts) of one pair, inside the windows."""
    w = df[df["in_window"] & ~df["role"].isin(["service", "channel_copy"])]
    w = w.assign(who=[who(r, v) for r, v in zip(w["role"], w["voice"])])
    counts = (w.groupby(["side", "who"]).size().rename("n_messages").reset_index()
              .assign(topic=pair["topic"], pair_id=pair["pair_id"]))
    rows = []
    for m in w.itertuples(index=False):
        for link in message_links(m.urls, m.tme):
            rows.append({"topic": pair["topic"], "pair_id": pair["pair_id"], "side": m.side,
                         "chat": m.chat, "msg_id": m.msg_id, "date": m.date, "who": m.who,
                         "is_forward": bool(m.is_forward), **link})
    links = pd.DataFrame(rows)
    if len(links):
        # truncated-domain repair within the pair (as in points 2 and 5a)
        web = links["kind"] == "web"
        fix = fragment_map(set(links.loc[web, "target"]))
        links.loc[web, "target"] = links.loc[web, "target"].map(lambda d: fix.get(d, d))
        links = links.drop_duplicates(["side", "msg_id", "target"])
        own = {f"t.me/{pair['channel']}".lower(), f"t.me/{pair['group']}".lower()}
        ch_targets = set(links.loc[links["side"] == "channel", "target"])
        links["own_pair"] = links["target"].isin(own)
        links["channel_also"] = links["target"].isin(ch_targets) | links["own_pair"]
    counts["admins_listed"] = len(read_admins(pair["group_file"]))
    return links, counts


def extract(topic: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """All link rows and per-poster message counts for ``topic`` (both arms if None)."""
    links, counts = [], []
    for pair, df in iter_pairs(topic, text=False):
        l, c = pair_links(pair, df)
        links.append(l)
        counts.append(c)
    return pd.concat(links, ignore_index=True), pd.concat(counts, ignore_index=True)


# --- Phase 2: domain categories and suspicion signals ------------------------------------
# Brands imitated by crypto phishing (registered domains that really belong to the brand).
BRANDS = {
    "binance": {"binance.com", "binance.info", "binance.us", "binance.org"},
    "metamask": {"metamask.io"}, "trustwallet": {"trustwallet.com"},
    "coinbase": {"coinbase.com"}, "kraken": {"kraken.com"}, "kucoin": {"kucoin.com"},
    "bybit": {"bybit.com"}, "bitget": {"bitget.com"}, "okx": {"okx.com"},
    "mexc": {"mexc.com", "mexc.co"}, "phantom": {"phantom.app", "phantom.com"},
    "uniswap": {"uniswap.org"}, "pancakeswap": {"pancakeswap.finance"},
    "opensea": {"opensea.io"}, "ledger": {"ledger.com"}, "trezor": {"trezor.io"},
    "tonkeeper": {"tonkeeper.com"}, "telegram": {"telegram.org"},
    "etherscan": {"etherscan.io"}, "coingecko": {"coingecko.com"},
    "coinmarketcap": {"coinmarketcap.com"}, "dexscreener": {"dexscreener.com"},
    "exodus": {"exodus.com"}, "solflare": {"solflare.com"},
    "raydium": {"raydium.io"}, "jupiter": {"jup.ag"}, "pumpfun": {"pump.fun"},
    "hyperliquid": {"hyperliquid.xyz"}, "walletconnect": {"walletconnect.com", "walletconnect.network"},
}
# TLDs most abused for scams (Spamhaus / Interisle reports): weak signal, cheap domains.
RISKY_TLDS = set("""top xyz icu sbs cfd click ink fyi vip site online buzz lol bond cyou monster
    rest quest mom pw tk ml ga cf gq cc ltd live shop store app""".split())
YOUNG_DAYS = 180  # registered less than this many days before the message

# Deep-link services that carry the brand's own name (bitget.onelink.me) and Telegram's own
# publishing site (telegra.ph is one edit from "telegram").
NOT_LOOKALIKE = {"onelink.me", "app.link", "telegra.ph", "egra.ph"}
# Shared platforms that blocklists list whole (an abused page does not make the platform a
# scam): a hit on them is ignored. Big categories (social, news, blogs, …) are ignored too.
SHARED_PLATFORMS = {"share.google", "telegra.ph", "googleapis.com", "tr.ee", "is.gd", "wp.me",
                    "soundcloud.com", "ampproject.org", "getresponse.com", "did.li",
                    "shorten.world", "pages.dev", "vercel.app", "github.io", "netlify.app"}
BLOCKLIST_CATEGORIES = {"unlabelled", "earn_scheme", "gambling", "redirector", "crypto_project",
                        "trading_tool", "crypto_quest", "defi_wallet", "other"}

# Conspiracy-arm groups of categories
ALT_TECH = {"social_alt", "video_alt"}


def _host(url: str) -> str:
    u = str(url).strip().split()[0] if str(url).strip() else ""
    u = u.lstrip(".")
    if "://" not in u:
        u = "http://" + u
    try:
        return (urlsplit(u).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return ""


def _edit1(a: str, b: str) -> bool:
    """True if a and b are at edit distance exactly 1 (or one transposition)."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diff) == 1 or (len(diff) == 2 and diff[1] == diff[0] + 1
                                  and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]])
    s, t = (a, b) if len(a) < len(b) else (b, a)
    return any(t[:i] + t[i + 1:] == s for i in range(len(t)))


def lookalike(host: str, domain: str) -> str:
    """Brand imitated by a host that does not belong to the brand ('' if none).

    A brand name as a whole label or hyphen-separated token of the host (e.g.
    uniswap-claim.slothwallet.store, binance-support.pages.dev), or a registered domain one
    edit away from the brand (blnance.com, metamsk.io). Branded deep-link services
    (``NOT_LOOKALIKE``) are left out.
    """
    if domain in NOT_LOOKALIKE:
        return ""
    first = domain.split(".")[0].replace("-", "")
    tokens = set(re.split(r"[.-]", host))
    for brand, official in BRANDS.items():
        # the brand's own domains, and fragments of them cut by the dump (inance.com)
        if domain in official or any(o.endswith(domain) for o in official):
            continue
        if brand in tokens or (len(brand) >= 5 and brand != "telegram" and _edit1(first, brand)):
            return brand
    return ""


def load_blocklists(path) -> dict[str, set[str]]:
    """name → set of blocklisted hosts (lower case)."""
    import json
    from pathlib import Path
    p = Path(path)
    out = {}
    f = p / "metamask.raw"
    if f.exists():
        out["metamask"] = {d.lower() for d in json.loads(f.read_text())["blacklist"]}
    f = p / "scamsniffer.raw"
    if f.exists():
        out["scamsniffer"] = {d.lower() for d in json.loads(f.read_text())}
    f = p / "polkadot.raw"
    if f.exists():
        out["polkadot"] = {d.lower() for d in json.loads(f.read_text())["deny"]}
    f = p / "phishing_database.raw"
    if f.exists():
        out["phishing_database"] = {l.strip().lower() for l in f.read_text().splitlines()
                                    if l.strip() and not l.startswith("#")}
    return out


def blocklist_hit(host: str, domain: str, lists: dict[str, set[str]]) -> str:
    """Names of the lists that contain the host or one of its parents down to the
    registered domain (never above it, so 'x.pages.dev' does not flag pages.dev)."""
    if not host:
        host = domain
    labels = host.split(".")
    n_dom = domain.count(".") + 1
    cands = {".".join(labels[i:]) for i in range(0, max(1, len(labels) - n_dom + 1))}
    cands.add(domain)
    return ";".join(sorted(n for n, s in lists.items() if cands & s))


def add_signals(links: pd.DataFrame, lists: dict[str, set[str]], rdap: pd.DataFrame | None,
                labels_5a: pd.DataFrame | None = None) -> pd.DataFrame:
    """Category and suspicion signals for every link row (see module docstring)."""
    from src.analyze.link_labels import CATEGORY, SUSPICIOUS, SUSPICIOUS_DEFAULT
    l = links.copy()
    web = l["kind"] == "web"
    l["host"] = ""
    l.loc[web, "host"] = l.loc[web, "url"].map(_host)
    # category: Telegram types, hand labels, else 'unlabelled'
    l["category"] = "unlabelled"
    l.loc[web, "category"] = l.loc[web, "target"].map(CATEGORY).fillna("unlabelled")
    l.loc[~web, "category"] = "tg_" + l.loc[~web, "tg_type"].astype(str)
    # crypto suspicion label (5a review > explicit > category default)
    lab = l["target"].map(SUSPICIOUS)
    lab = lab.fillna(l["category"].map(SUSPICIOUS_DEFAULT))
    if labels_5a is not None:
        lab = l["target"].map(labels_5a.set_index("domain")["label_b"].dropna()).fillna(lab)
    l["label"] = lab.where(web & (l["topic"] == "crypto"), None)
    # generic signals
    hosts = dict(zip(l.loc[web, "host"], l.loc[web, "target"]))
    bl = {h: blocklist_hit(h, d, lists) for h, d in hosts.items()}
    la = {h: lookalike(h or d, d) for h, d in hosts.items()}
    l["blocklist"] = l["host"].map(bl).fillna("")
    l["lookalike"] = l["host"].map(la).fillna("")
    # a blocklist hit counts only on small / unknown sites, not on shared platforms
    keep = l["category"].isin(BLOCKLIST_CATEGORIES) & ~l["target"].isin(SHARED_PLATFORMS)
    l.loc[~keep, "blocklist"] = ""
    # a big platform's or a known legit site's domain is never a look-alike
    safe = ~l["category"].isin(["unlabelled", "earn_scheme", "gambling", "redirector", "other"])
    l.loc[safe & (l["label"] != "suspicious"), "lookalike"] = ""
    l["risky_tld"] = web & l["target"].str.rsplit(".", n=1).str[-1].isin(RISKY_TLDS)
    l["opaque"] = l["category"].isin(["shortener", "redirector"])
    l["young"] = False
    l["domain_age_days"] = pd.NA
    if rdap is not None and len(rdap):
        reg = pd.to_datetime(rdap.set_index("domain")["registered"], errors="coerce", utc=True)
        r = l["target"].map(reg)
        age = (pd.to_datetime(l["date"], utc=True) - r).dt.days
        l["domain_age_days"] = age
        # a registration after the message (negative age: domain dropped and re-registered
        # later) says nothing about the domain at posting time, so it is not "young"
        l["young"] = web & age.notna() & age.ge(0) & age.lt(YOUNG_DAYS)
    tg = l["kind"] == "telegram"
    l["private_invite"] = tg & (l["tg_type"] == "private_invite")
    l["bot_referral"] = tg & (l["tg_type"] == "bot_ref")
    # summary flags
    l["strong"] = (l["blocklist"] != "") | (l["lookalike"] != "") | (l["label"] == "suspicious")
    l["any_signal"] = l["strong"] | l["young"] | l["risky_tld"] | l["opaque"] \
        | l["private_invite"]
    return l


# --- Phase 3: where Telegram links lead ----------------------------------------------------
def tg_destination(links: pd.DataFrame, study_chats: dict[str, str]) -> pd.Series:
    """For Telegram link rows: own_pair / study_chat (another chat of the study, same or
    other topic) / bot / private (invite, business DM, private message, folder) / external."""
    out = pd.Series("", index=links.index, dtype="object")
    tg = links["kind"] == "telegram"
    t = links.loc[tg]
    name = t["target"].str.removeprefix("t.me/")
    dest = pd.Series("external", index=t.index, dtype="object")
    dest[t["tg_type"].isin(["bot", "bot_ref"])] = "bot"
    dest[t["tg_type"].isin(["private_invite", "business_dm", "private_msg", "folder"])] = "private"
    dest[t["tg_type"] == "telegram_feature"] = "telegram_feature"
    dest[(t["tg_type"] == "chat") & name.isin(study_chats)] = "study_chat"
    dest[t["own_pair"].astype(bool)] = "own_pair"
    out[tg] = dest
    return out


# --- Phase 4: measures per pair and poster, paired comparisons ------------------------------
CRYPTO_CATS = ["exchange", "trading_tool", "defi_wallet", "crypto_data", "crypto_project",
               "crypto_quest", "earn_scheme", "gambling", "social", "video", "news", "messaging"]
CONSP_CATS = ["news", "news_alt", "state_media", "social", "social_alt", "video", "video_alt",
              "blog", "donation", "shop", "religious", "government", "reference", "messaging"]
TG_DESTS = ["own_pair", "study_chat", "external", "bot", "private"]


def message_flags(l: pd.DataFrame) -> pd.DataFrame:
    """One row per message with a link: which signals / categories / destinations it has."""
    key = ["topic", "pair_id", "side", "who", "msg_id"]
    f = l.assign(
        web=l["kind"] == "web", tg=l["kind"] == "telegram",
        outside=~l["channel_also"].astype(bool),
        young_web=l["young"].astype(bool), ref_web=(l["kind"] == "web") & l["ref"].astype(bool))
    flags = ["web", "tg", "strong", "any_signal", "young_web", "risky_tld", "opaque",
             "private_invite", "bot_referral", "ref_web", "outside"]
    g = f.groupby(key)[flags].any()
    cats = pd.crosstab([f[k] for k in key], f["category"]).gt(0).add_prefix("cat_")
    ft = f[f["kind"] == "telegram"]
    dests = pd.crosstab([ft[k] for k in key], ft["tg_dest"]).gt(0).add_prefix("dest_")
    out = g.join(cats).join(dests).fillna(False).reset_index()
    return out


def voice_table(msgs: pd.DataFrame, counts: pd.DataFrame,
                windows: pd.DataFrame | None = None) -> pd.DataFrame:
    """Per pair × poster: messages, link messages and every rate.

    ``*_share``: per message (how often a reader meets it). ``*_of_links``: per message with a
    link (given a link, how often it is of that kind). Pseudo-poster ``group`` = admin + user
    (human group messages, as in point 2).
    """
    c = counts[counts["who"].isin(["channel", "admin", "user", "bot"])].copy()
    grp = (counts[counts["who"].isin(["admin", "user"])].groupby(["topic", "pair_id"])
           .agg(n_messages=("n_messages", "sum"), admins_listed=("admins_listed", "first"))
           .reset_index().assign(side="group", who="group"))
    c = pd.concat([c, grp], ignore_index=True)
    m = msgs[msgs["who"].isin(["channel", "admin", "user", "bot"])]
    mg = m[m["who"].isin(["admin", "user"])].assign(who="group")
    m = pd.concat([m, mg], ignore_index=True)
    flag_cols = [x for x in m.columns if x not in ("topic", "pair_id", "side", "who", "msg_id")]
    agg = m.groupby(["pair_id", "who"])[flag_cols].sum()
    agg["n_link_msgs"] = m.groupby(["pair_id", "who"]).size()
    t = c.merge(agg.reset_index(), on=["pair_id", "who"], how="left")
    t[flag_cols + ["n_link_msgs"]] = t[flag_cols + ["n_link_msgs"]].fillna(0)
    if windows is not None:  # chats.csv: window length per pair and side
        t = t.merge(windows[["pair_id", "side", "window_days"]], on=["pair_id", "side"],
                    how="left")
    r = {"link_share": t["n_link_msgs"] / t["n_messages"]}
    if "window_days" in t:
        r["link_msgs_per_day"] = t["n_link_msgs"] / t["window_days"]
    for x in ("strong", "any_signal"):
        r[f"{x}_share"] = t[x] / t["n_messages"]
    for x in flag_cols:
        r[f"{x}_of_links"] = t[x] / t["n_link_msgs"].where(t["n_link_msgs"] > 0)
    r["young_of_web"] = t["young_web"] / t["web"].where(t["web"] > 0)
    for d in TG_DESTS:
        if f"dest_{d}" in t:
            r[f"dest_{d}_of_tg"] = t[f"dest_{d}"] / t["tg"].where(t["tg"] > 0)
    return pd.concat([t, pd.DataFrame(r)], axis=1)


def measures_for(topic: str) -> list[str]:
    base = ["link_share", "link_msgs_per_day", "strong_share", "any_signal_share", "strong_of_links",
            "any_signal_of_links", "young_of_web", "risky_tld_of_links", "opaque_of_links",
            "outside_of_links", "tg_of_links", "private_invite_of_links"]
    cats = [f"cat_{c}_of_links" for c in (CRYPTO_CATS if topic == "crypto" else CONSP_CATS)]
    extra = ["bot_referral_of_links", "ref_web_of_links"] if topic == "crypto" else []
    dests = [f"dest_{d}_of_tg" for d in TG_DESTS]
    return base + extra + cats + dests


CONTRASTS = {  # name → (minuend, subtrahend)
    "group_channel": ("group", "channel"),
    "admin_channel": ("admin", "channel"),
    "user_admin": ("user", "admin"),
}


def paired_summary(vt: pd.DataFrame, min_admin: int = 30, min_links: int = 10,
                   exclude: set[str] | None = None, variant: str = "all") -> pd.DataFrame:
    """Median per poster and paired median difference (bootstrap CI, sign test).

    Per-message measures (``*_share``) need ≥ 1 message per poster; per-link measures need
    ``min_links`` link messages for both posters; ``*_of_tg`` / ``young_of_web`` need
    ``min_links`` Telegram / web link messages. Contrasts with admins follow point 6: visible
    admin list and ≥ ``min_admin`` admin messages.
    """
    from src.analyze.authors import boot_median_ci, sign_test
    rows = []
    for topic, t in vt.groupby("topic"):
        if exclude:
            t = t[~t["pair_id"].isin(exclude)]
        wide = t.pivot(index="pair_id", columns="who")
        listed = t.groupby("pair_id")["admins_listed"].max()
        for m in measures_for(topic):
            if m not in t:
                continue
            base = ("tg" if m.endswith("_of_tg") else "web" if m.endswith("_of_web")
                    else "n_link_msgs" if "_of_" in m else "n_messages")
            need = 1 if base == "n_messages" else min_links
            for name, (a, b) in CONTRASTS.items():
                ok = (wide[(base, a)] >= need) & (wide[(base, b)] >= need)
                if "admin" in (a, b):
                    ok &= (listed.reindex(wide.index) > 0) & (wide[("n_messages", "admin")] >= min_admin)
                    ok &= wide[("n_messages", "user")] >= 1
                d = (wide[(m, a)] - wide[(m, b)])[ok]
                pos, neg, zero, p = sign_test(d)
                lo, hi = boot_median_ci(d)
                rows.append({"variant": variant, "topic": topic, "measure": m, "contrast": name,
                             "n_pairs": int(d.notna().sum()),
                             f"median_a": wide.loc[ok, (m, a)].median(),
                             f"median_b": wide.loc[ok, (m, b)].median(),
                             "median_diff": d.median(), "ci_low": lo, "ci_high": hi,
                             "n_pos": pos, "n_neg": neg, "n_zero": zero, "sign_p": p})
    return pd.DataFrame(rows)
