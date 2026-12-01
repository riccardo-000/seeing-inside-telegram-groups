"""Point 6b (decision 2026-12-01): do admins "let themselves go" in the group? (pandas only)

Compares the writing style of channel posts with the messages admins write in the group
(users as reference), per pair, as in point 6. Only the poster's own text: forwarded
messages are left out; URLs, @mentions, Telegram links and boilerplate lines (signatures and
footers repeated by the same voice, ``strip_boilerplate``) are removed before measuring.
Words dropped from the dictionaries after the spot check because they clash with another
language: "du" (French article), "te" (Dutch preposition), "eu" (EU); "bitchute" is not
profanity.

Every measure is a dictionary or character pattern, no model. Dictionaries cover the main
languages of the dataset (EN, RU, DE, IT, ES, FR, PT); typographic measures (emoji,
punctuation, capitals) work in any language. Matching is case-insensitive except the
English "I" (Italian "i" is an article).

Units: ``*_per100w`` = occurrences per 100 words, pooled over the voice's messages (long
messages weigh more); ``*_share`` = share of messages with at least one occurrence. Length
matters (channel posts are long, chat messages short), so every measure is also computed
within length bands (``short`` ≤ 10 words, ``medium`` 11–40, ``long`` > 40).
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from src.analyze.load import iter_pairs, read_admins


def _rx(words: str, flags=re.I) -> re.Pattern:
    """Word-boundary alternation from a whitespace-separated list (``*`` = any suffix)."""
    alts = []
    for w in words.split():
        w = re.escape(w.replace("_", " ")).replace(r"\*", r"\w*")
        alts.append(w)
    return re.compile(r"(?<!\w)(?:" + "|".join(alts) + r")(?!\w)", flags)


# --- dictionaries ----------------------------------------------------------------------------
PROFANITY = _rx("""
    fuck* motherfuck* shit shits shitty shithead* bullshit bitch bitches bitchy asshole* bastard* dick dicks
    dickhead* cunt* crap wtf stfu retard* idiot* moron* scum* pussy whore* slut* dumbass*
    бля* хуй* хуе* хуё* пизд* еба* ебл* ёб* сука суки сучк* мудак* долбо* дебил* идиот* придур*
    говн* нахуй нахер херн* мраз* ублюд* урод* тварь твари
    scheiß* scheiss* arschloch* fick* hurensohn* wichser* vollidiot* idiot* dreckspack*
    cazzo cazzat* merda stronz* vaffanculo coglion* puttan* idiota idioti minchia
    mierda puta puto putas joder gilipollas cabrón cabron pendej* imbécil* imbecil* coño
    merde putain connard* salope* enculé* encule*
    porra caralho""")
SLANG = _rx("""
    lol lool lmao lmfao rofl bro bruh wtf omg ngl tbh imo gonna wanna xd xdd
    haha* hehe* hihi* jaja* jeje* kkkk* ahah* mdr ptdr
    лол кек ору ахах* хаха* хах хехе* жиза имхо""")
PRON_1S_CS = re.compile(r"(?<!\w)I(?!\w)")  # case-sensitive English I
PRON_1S_CI = _rx("""me my mine myself ich mich mir mein meine meinen meinem meiner io mio mia
    miei mie yo mí mío mía je moi я меня мне мной мой моя моё мое мои""")
PRON_1P = _rx("""we us our ours ourselves wir uns unser unsere unseren unserem noi nostro nostra
    nostri nostre nosotros nosotras nuestro nuestra nuestros nuestras nous notre мы нас нам
    нами наш наша наше наши nós nosso nossa""")
PRON_2 = _rx("""you your yours yourself yourselves u ur dich dir dein deine deinen euch euer
    eure tu ti tuo tua tuoi tue voi vostro vostra vostri vostre tú usted ustedes vosotros
    vuestro vuestra vous votre toi ты тебя тебе тобой твой твоя твоё твое твои вы вас вам
    вами ваш ваша ваше ваши você vocês""")
HYPE = re.compile(r"(?<!\w)\d{2,5}\s?[xх](?!\w)|" + _rx("""
    moon mooning to_the_moon gem gems lambo wagmi lfg pump pumping pumped send_it bullish
    parabolic skyrocket* next_big don't_miss dont_miss do_not_miss free_money guaranteed
    100% easy_money huge_gains иксы ракета туземун гарантир* взлет* взлёт* памп*""").pattern,
    re.I)
HYPE_EMOJI = re.compile("[\U0001F680\U0001F48E\U0001F525\U0001F315\U0001F319\U0001F4C8"
                        "\U0001F4B0\U0001F911\U0001F4B8⚡\U0001F4B5\U0001F4B2]")
URGENCY = _rx("""hurry last_chance limited_time only_today urgent urgently asap immediately
    act_now right_now before_it's_too_late don't_miss dont_miss срочно успей успейте
    торопись спеши последний_шанс sofort jetzt_noch letzte_chance subito ultima_occasione
    urgente última_oportunidad dernière_chance""")
US_THEM = _rx("""sheep sheeple globalist* elite elites elitist* cabal deep_state nwo
    new_world_order wake_up wakeup awake awakening plandemic scamdemic mainstream_media msm
    psyop* traitor* tyrant* tyranny great_reset depopulation agenda_2030 satanic satanist*
    globalisten schlafschaf* schlafschafe eliten systemmedien lügenpresse luegenpresse
    mainstreammedien wacht_auf aufwachen tiefer_staat pecore élite globalisti svegliatevi
    risveglio plandemia nuovo_ordine_mondiale borregos élites globalistas despierten
    nuevo_orden_mundial moutons mondialiste* réveillez глобалист* элит* проснитесь овцы
    мировое_правительство""")
ALARM = _rx("""urgent breaking alert warning danger dangerous emergency achtung eilmeldung
    warnung gefahr urgente allerta attenzione pericolo alerta peligro alerte danger
    срочно внимание опасно тревога""")

_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿\U0001F1E6-\U0001F1FF]")
_CAPS = re.compile(r"(?<!\w)[A-ZÀ-ÖØ-ÞА-ЯЁ]{3,}(?!\w)")
_ELONG = re.compile(r"([^\W\d_])\1{2,}")
_CLEAN = re.compile(r"(?:https?://|www\.|t\.me/)\S+|@\w+", re.I)
_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?")

COUNTS = {  # name → pattern (counted per message)
    "emoji": _EMOJI, "exclam": re.compile(r"!"), "question": re.compile(r"\?"),
    "caps": _CAPS, "elong": _ELONG, "slang": SLANG, "profanity": PROFANITY,
    "pron1s": None, "pron1p": PRON_1P, "pron2": PRON_2,
    "hype": HYPE, "hype_emoji": HYPE_EMOJI, "urgency": URGENCY,
    "usthem": US_THEM, "alarm": ALARM,
}
BANDS = (("short", 0, 10), ("medium", 11, 40), ("long", 41, 10**9))


def message_features(text: pd.Series) -> pd.DataFrame:
    """Counts per message (after removing URLs and mentions)."""
    t = text.fillna("").str.replace(_CLEAN, " ", regex=True)
    out = {"n_words": t.str.count(_WORD), "n_chars": t.str.len()}
    for name, rx in COUNTS.items():
        if name == "pron1s":
            out[name] = t.str.count(PRON_1S_CS) + t.str.count(PRON_1S_CI)
        else:
            out[name] = t.str.count(rx)
    return pd.DataFrame(out, index=text.index)


def strip_boilerplate(w: pd.DataFrame, min_count: int = 5, min_share: float = 0.05) -> pd.Series:
    """Text without boilerplate lines: signatures and footers repeated by the same voice.

    A line (≥ 8 characters, compared lower-case and trimmed) is boilerplate when it appears in
    ≥ ``min_count`` messages and ≥ ``min_share`` of that voice's messages in the pair (e.g. a
    channel footer "Risveglio dalla Matrix GeoStorica" under 664 posts).
    """
    out = w["text"].copy()
    for _, s in w.groupby("voice"):
        lines = s["text"].str.split("\n")
        norm = lines.map(lambda ls: {x.strip().lower() for x in ls if len(x.strip()) >= 8})
        counts = pd.Series([x for ls in norm for x in ls]).value_counts()
        bad = set(counts[(counts >= min_count) & (counts >= min_share * len(s))].index)
        if bad:
            out[s.index] = lines.map(
                lambda ls: "\n".join(x for x in ls if x.strip().lower() not in bad))
    return out


def pair_style(pair: pd.Series, df: pd.DataFrame) -> pd.DataFrame:
    """Per voice × band aggregates of one pair (own text only)."""
    w = df[df["in_window"] & df["voice"].isin(["channel", "admin", "user"])
           & df["has_text"] & ~df["is_forward"].astype(bool)].copy()
    w["text"] = strip_boilerplate(w)
    f = message_features(w["text"])
    f = f[f["n_words"] > 0]
    w = w.loc[f.index]
    f["voice"] = w["voice"].values
    f["is_reply"] = w["reply_to"].notna().values & (w["side"] == "group").values
    f["band"] = pd.cut(f["n_words"], [b[1] - 1 for b in BANDS] + [10**9],
                       labels=[b[0] for b in BANDS]).astype(str)
    # admin answering as the channel (channel_reply): same "person" as the channel
    extra = f[w["role"].values == "channel_reply"].assign(voice="admin_as_channel")
    f = pd.concat([f, extra])
    rows = []
    for band in ("all", "short", "medium", "long", "long100"):
        if band == "all":
            g = f
        elif band == "long100":
            g = f[f["n_chars"] >= 100]
        else:
            g = f[f["band"] == band]
        for voice, s in g.groupby("voice"):
            r = {"topic": pair["topic"], "pair_id": pair["pair_id"], "voice": voice,
                 "band": band, "n_messages": len(s), "n_words": int(s["n_words"].sum()),
                 "median_words": float(s["n_words"].median()),
                 "reply_share": float(s["is_reply"].mean())}
            for name in COUNTS:
                r[f"{name}_per100w"] = 100 * s[name].sum() / max(s["n_words"].sum(), 1)
                r[f"{name}_share"] = float((s[name] > 0).mean())
            rows.append(r)
    out = pd.DataFrame(rows)
    out["admins_listed"] = len(read_admins(pair["group_file"]))
    return out


def compute(topic: str | None = None) -> pd.DataFrame:
    return pd.concat([pair_style(p, df) for p, df in iter_pairs(topic, text=True)],
                     ignore_index=True)


BASE = ["emoji", "exclam", "question", "caps", "elong", "slang", "profanity",
        "pron1s", "pron1p", "pron2"]
TOPIC_EXTRA = {"crypto": ["hype", "hype_emoji", "urgency"], "conspiracy": ["usthem", "alarm"]}


def measures_for(topic: str) -> list[str]:
    names = BASE + TOPIC_EXTRA[topic]
    return ([f"{n}_per100w" for n in names] + [f"{n}_share" for n in names]
            + ["reply_share", "median_words"])


CONTRASTS = {"admin_channel": ("admin", "channel"), "user_admin": ("user", "admin"),
             "user_channel": ("user", "channel"),
             "admin_as_channel_channel": ("admin_as_channel", "channel")}


def summary(st: pd.DataFrame, min_admin: int = 30, min_band: int = 10,
            exclude: set[str] | None = None, variant: str = "all") -> pd.DataFrame:
    """Paired median differences per topic, band, measure and contrast (as point 6).

    Eligibility: visible admin list and ≥ ``min_admin`` admin messages (band ``all``), ≥ 1
    user message; inside a band both voices need ≥ ``min_band`` messages (``all`` too, for
    the channel and the admins-as-channel). ``reply_share`` is 0 for the channel by
    construction (only meaningful between admins and users).
    """
    from src.analyze.authors import boot_median_ci, sign_test
    rows = []
    for topic, t in st.groupby("topic"):
        if exclude:
            t = t[~t["pair_id"].isin(exclude)]
        allb = t[t["band"] == "all"].pivot(index="pair_id", columns="voice", values="n_messages")
        listed = t.groupby("pair_id")["admins_listed"].max()
        base_ok = (listed > 0) & (allb.get("admin", 0) >= min_admin) & (allb.get("user", 0) >= 1)
        for band, b in t.groupby("band"):
            wide = b.pivot(index="pair_id", columns="voice")
            n = wide["n_messages"]
            for m in measures_for(topic):
                for name, (a, c) in CONTRASTS.items():
                    if a not in n or c not in n:
                        continue
                    ok = (n[a] >= min_band) & (n[c] >= min_band)
                    ok &= base_ok.reindex(ok.index).fillna(False)
                    d = (wide[(m, a)] - wide[(m, c)])[ok]
                    pos, neg, zero, p = sign_test(d)
                    lo, hi = boot_median_ci(d)
                    rows.append({"variant": variant, "topic": topic, "band": band,
                                 "measure": m, "contrast": name,
                                 "n_pairs": int(d.notna().sum()),
                                 "median_a": wide.loc[ok, (m, a)].median(),
                                 "median_b": wide.loc[ok, (m, c)].median(),
                                 "median_diff": d.median(), "ci_low": lo, "ci_high": hi,
                                 "n_pos": pos, "n_neg": neg, "n_zero": zero, "sign_p": p})
    return pd.DataFrame(rows)
