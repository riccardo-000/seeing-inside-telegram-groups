# src/analyze — analysis code

One folder for all the analysis of `docs/analysis-plan.md`. Everything reads the dumps already
in `data/raw/` (no Telegram) through **`load.py`**, so all points work on the same data.

| File | Plan point | Status |
|---|---|---|
| `load.py` | 1 — data preparation (this README) | done |
| `structure.py` | 2 — structural measures (section below) | done |
| `tone.py` | 3 — tone | stub |
| `content.py` | 4 — group-only content | to write |
| `invites.py` | 5a — invitations to register (section below) | detector done; hand labels to do |
| `links.py`, `link_labels.py` | 5c — deep link analysis (section below) | done (domain labels: LLM, reviewed and approved by Riccardo 2026-12-01) |
| `style.py` | 6b — admin style, channel vs group; 6c — investor / religious tone (section below) | done |
| `authors.py` | 6 — three voices (`scripts/voices.py`; roles from `load.py`) | done (no toxicity: that is Simone's, conspiracy only) |
| `dms.py` | 7 — DMs (`scripts/dms_analysis.py`) | done (sender labels: LLM, approved by Riccardo) |
| `stats.py` | 8 — tests and figures | to write (draft headline tests with Holm: `scripts/headline_tests.py`) |

Outputs go to `data/processed/` (< 100 MB per file). Prepared messages are **not** saved again
in the repo (they would duplicate the dumps): `load.py` rebuilds them in about a minute.

## How to use it

Run from the repo root with the project venv (only pandas needed):

```python
import sys; sys.path.insert(0, ".")
from src.analyze.load import iter_pairs, load_messages, pairs, chat_table

for pair, df in iter_pairs("crypto"):          # one pair at a time (low memory)
    group = df[(df.side == "group") & df.in_window]
    ...

df = load_messages("conspiracy", text=False)  # all messages, without text (~1.5 M rows)
```

Per-chat table (Table 1 of the paper, basis of point 2):

```bash
python scripts/chat_table.py          # → data/processed/chats.csv (~45 s)
```

## Pairs

`pairs()` reads the two final lists: **crypto 98 pairs with data** (100 listed, 2 groups gone),
**conspiracy 97** (rows with `final` ≠ `valida` are the 3 pairs moved to crypto).
`pair_id` = `<topic>:<channel username>`, e.g. `crypto:officialkybernetwork`.
File quirks handled: `@demons` → `gambledemons`, `@zeczcash` → `3984096229`; a file missing in
the arm's folder is read from the other one (`@rektplebssubmission`, only in conspiracy).

## Columns (one row per message)

| Column | Meaning |
|---|---|
| `topic` | `crypto` / `conspiracy` |
| `pair_id` | pair the message belongs to |
| `side` | `channel` / `group` |
| `chat` | username of the chat (lower case, as in the pair list) |
| `chat_id`, `msg_id` | Telegram ids; (`chat_id`, `msg_id`) is unique |
| `date` | UTC timestamp |
| `sender_kind`, `sender` | as on disk: `user` / `channel` / `none`, and the raw id (not pseudonymized yet) |
| `role` | see below |
| `voice` | `channel` / `admin` / `user`, or empty (bots, copies, other channels, service) — the three voices of point 6 |
| `is_bot` | sender is a bot (Telegram flag) |
| `is_service` | join / leave / pin and similar service messages |
| `has_text`, `n_chars`, `text` | text (empty string if none); `text` is dropped with `text=False` |
| `reply_to`, `thread_top` | id of the message replied to / top of the thread |
| `is_comment` | group message replying to (or in the thread of) a copy of a channel post |
| `is_forward`, `fwd_kind`, `fwd_from` | forwarded message and its source |
| `media`, `urls`, `tme` | media type, URLs, `t.me` paths found in the text |
| `views`, `forwards`, `n_replies` | counters as on disk |
| `post_author` | admin signature / custom title, if any |
| `in_window` | inside the chat's observation window (see below) — **filter on this** |

### Roles

Channel side: every post is `channel` (also when it carries an author signature), service
messages are `service`.

Group side, first rule that matches:

| Role | Rule |
|---|---|
| `service` | service message |
| `channel_copy` | sent by the paired channel, not a reply: Telegram's copy of a channel post in its discussion group. **Excluded** from group measures |
| `channel_reply` | sent as the paired channel, as a reply: an admin answering as the channel → admin voice |
| `other_channel` | sent as another channel (promotion, or copies of another channel's posts) |
| `anonymous_admin` | no sender on disk (`sender_kind = none`): anonymous admin, often with a title in `post_author` |
| `bot` | bot account, **also when it is an admin** (decision on bots, 2026-11-10) |
| `creator` / `admin` | in the group's `.admins.json` |
| `user` | everyone else |

`voice`: `channel` → channel; `creator`, `admin`, `anonymous_admin`, `channel_reply` → admin;
`user` → user. Five conspiracy groups have **no visible admin list**
(`irishpatriotschat`, `crismartinj`, `ericsflatchat`, `chemtrailspartages`,
`covidrechercheverite_chat`): their admins are counted as users, so leave them out of the
admins-vs-users comparison.

### Observation windows

Default window: **2026-07-30 00:00 UTC → 2026-11-04 00:00 UTC** for every chat (common end).
It is shortened when the data show the dump did not cover it: the silence before the first
(after the last) message is longer than both 50 × the chat's average gap between messages and
2 days (only for chats with ≥ 200 messages); banned groups end at their last message.
21 chats are shortened (`window_note` in `chats.csv`). Rates per day must use `window_days`.

## chats.csv (one row per chat)

`topic, pair_id, side, chat, file, n_on_disk, n_in_window, first_message, last_message,
window_start, window_end, window_days, window_note, n_with_text, n_human, authors_human`,
one `n_<role>` column per role, and for groups `admins_listed, is_discussion_group,
n_comment`. All counts are inside the window. `is_discussion_group` = the group contains
copies of the paired channel's posts (it is its linked discussion group): 87 of 98 crypto
groups, 92 of 97 conspiracy groups; the others were paired by name or description.

## Structural measures (point 2, `structure.py`)

```bash
python scripts/structure_measures.py   # → data/processed/structure_chats.csv, structure_pairs.csv (~50 s)
```

All messages in each chat's window (no sample). **Human** messages = rows with a `voice`
(channel posts; admins and users in the group).

| Column | Definition |
|---|---|
| `msgs_per_day` | human messages / `window_days` (both sides); `ratio_msgs_per_day` = group / channel |
| `share_link`, `share_forward`, `share_media`, `share_no_text` | share of human messages with a URL / forwarded / with media / without text (both sides); `diff_*` = group − channel |
| `authors_human` | distinct human senders in the group (anonymous admins have no id: not counted) |
| `top10_authors_share` | share of human messages written by the most active 10% of authors (rounded up) |
| `admin_share` | share of human group messages with voice admin |
| `bot_share`, `other_channel_share` | share of all group messages (except service and channel copies) sent by bots / as another channel |
| `comment_share` | share of human group messages that are comments on a channel post (discussion groups only, else empty) |
| `posts_commented_share` | share of channel copies in the group with ≥ 1 human comment (discussion groups only) |
| `reply_to_other_share` | share of human group messages replying to a message of another human (admin or user) |
| `n_link_msgs` | human group messages with at least one link target |
| `group_only_link_msg_share` | share of those pointing to ≥ 1 target never linked by the channel |
| `group_only_target_share` | share of distinct group link targets never linked by the channel |

Link targets: web links → registered domain (last two labels, three for `co.uk`-like
suffixes; `www.` dropped; truncated fragments without a domain discarded, IP addresses
discarded); Telegram links → `t.me/<chat>` (first path segment, from the `tme` field). The
pair's own channel and group count as known to the channel. 16 groups are not discussion
groups (no channel copies): their comment measures are empty.

Truncated domains (the dump sometimes cuts the first letters of a link: `igilantfox.com`
for `vigilantfox.com`) are mapped back to the full domain seen in the same pair
(`fragment_map`): first label 1–3 characters shorter, at least 4 characters long.

## Invitations to register (point 5a, `invites.py`)

```bash
python scripts/invites.py   # ~95 s, both arms
```

**Invitation** = message (any poster except service and channel copies) with
(a) a registration / referral link — referral parameter (`ref=`, `invite_code=`, `aff=`, …) or
sign-up path (`/register`, `/signup`, `/invite/`, `/ref/`, `/join/`, …) on a platform domain, or a
Telegram bot link with `?start=`; or (b) registration wording ("sign up", "referral",
"deposit", RU/ES/IT/ID/AR equivalents) **and** a link to a platform domain. Social, video,
news, explorer and reference sites (`NOT_PLATFORM`) are never platforms.

**Domain class** (automatic, with its source): `telegram_bot`; `official` (also linked by the
pair's channel); `exchange` and `trading_tool` (hand-written lists in `invites.py`, **to be
reviewed by the team**); `shortener` (destination unknown); `unknown` (labelled by hand).
**Fraud hallmark** = wording with fixed / guaranteed returns, "deposit X … daily",
"minimum deposit", "passive income", …

Outputs: `data/processed/invites_chats.csv` (per chat: messages, invitations, hallmarks, who
posted them, to which class), `data/processed/invites_pairs.csv` (per pair, channel vs group),
`data/interim/invites/domains.csv` (every target domain with counts and class).

### Hand work (two annotators, each alone, without talking about it)

1. **`data/interim/invites/domains_to_label.csv`** — the 100 most frequent crypto `unknown`
   domains (85% of unknown invitations). Fill `label_a` (first annotator) or `label_b` (second)
   with `suspicious`, `legit` or `unclear`. **Do not open the sites** (project rule: no
   clicking links; scam sites can be harmful): judge from the name and a web search of the
   domain (news, scam-report sites). Then together fill `label_final` where you disagree.
2. **`data/interim/invites/validation_a.csv`** (first annotator) and **`validation_b.csv`**
   (second): the same 150 crypto messages, text only. Columns `is_invitation` (`yes`/`no`:
   does it invite to register / sign up / deposit on a platform?) and `suspicious`
   (`yes`/`no`/`unclear`). Do not open `validation_key.csv` (it says which messages the
   detector flagged) until both files are done.

Re-running `scripts/invites.py` never overwrites these files (only with `--force`).

### After the hand work: final results (`invite_labels.py`)

```bash
python scripts/invites_results.py   # ~2 min; also runs on partial labels
```

- **Domain label** = `label_final` if filled, else the common label of `label_a` and `label_b`;
  otherwise unresolved. Agreement (Cohen's kappa) is reported.
- **Suspicious invitation** = fraud hallmark, or a target domain labelled `suspicious`.
  **Unresolved** = otherwise pointing to an `unknown` domain without a final label (or
  `unclear`). Results are a range: `low` (unresolved = not suspicious) and `high`
  (unresolved = suspicious). Conspiracy has no hand labels, so its `high` counts every unknown
  domain.
- **Validation**: the reference answer is the common answer of A and B; where they disagree the
  script writes `data/interim/invites/validation_final.csv` — a third person fills
  `is_invitation_final` / `suspicious_final` (kept across runs), then rerun. Detector precision
  and recall are weighted by the size of each part of the sampling pool (detected / link not
  detected / no link).

Outputs: `data/processed/invites_suspicious_chats.csv`, `invites_suspicious_pairs.csv`,
`invites_quality.json` (agreement, precision, recall).

## Deep link analysis (point 5c, `links.py`)

Decision 2026-12-01 (supervisor's advice): are group links more suspicious than channel
links, who posts them (channel / admins / users), and where do they lead. Both arms.
**No site is opened, shorteners are not resolved** (their destination stays unknown).
Signals are **risk indicators**, not verified fraud: we know which domain or kind of
destination a link points to, not the final page or its content.

```bash
python scripts/links_external.py blocklists   # once: public scam/phishing lists (~25 MB, gitignored)
python scripts/links_external.py rdap         # once, ~1 h, resumable: registration date per domain
python scripts/links.py                       # ~1 min (add --fresh to re-extract from the dumps)
```

**Unit:** one row per (message, target) in `data/interim/links/links_signals.csv.gz`; every
message in the window except service messages and channel copies. Target = registered web
domain (as point 2, with truncated-domain repair) or Telegram chat `t.me/<name>`.
**Poster** (`who`): `channel`, `admin`, `user`, `bot`, `other_channel` (voices of point 6);
`group` = admin + user.

**Category** (`link_labels.py`): the 300 most frequent crypto and 400 most frequent conspiracy
domains (95% / 89% of web links) labelled by **Claude Code (LLM)** from name and example URLs,
without opening sites; reviewed and approved by Riccardo on 2026-12-01 (human review of LLM
labels, **not** an independent validation). Others = `unlabelled`. Telegram links get
`tg_chat`, `tg_bot`, `tg_bot_ref` (bot with `?start=`), `tg_private_invite` (`t.me/+…`,
`joinchat`), `tg_business_dm` (`t.me/m/…`), `tg_folder`, `tg_private_msg`.
Conspiracy-relevant categories: `news_alt` (alternative / hyperpartisan / conspiracy media),
`state_media` (RT & co.), `social_alt` / `video_alt` (alt-tech), `donation`, `shop`
(merch, supplements, affiliate offers), `religious`, `government`, `reference`.

**Signals per link** (no site contacted):

| Column | Meaning |
|---|---|
| `label` | crypto only: `suspicious` / `legit` / `unclear` (5a review > explicit > category default: `earn_scheme`, `gambling`, `redirector` = suspicious) |
| `blocklist` | host (or a parent down to the registered domain) in MetaMask, ScamSniffer, Polkadot or Phishing.Database lists; ignored on shared platforms and big categories. Lists downloaded 2026-12-01 and applied retrospectively: a hit does not mean the domain was listed when the message was posted |
| `lookalike` | imitates a crypto brand (brand as a host token, or registered name one edit away), not the brand's own domain |
| `young` | registered (RDAP) 0–179 days before the message (a registration *after* the message = re-registered domain, not young) |
| `risky_tld` | TLD among the most abused (weak signal) |
| `opaque` | shortener or redirector: destination unknown |
| `private_invite`, `bot_referral` | Telegram private invite link; bot link with a start parameter |
| `strong` | `blocklist` or `lookalike` or `label = suspicious` |
| `any_signal` | `strong` or `young` or `risky_tld` or `opaque` or `private_invite` |
| `tg_dest` | Telegram links: `own_pair`, `study_chat` (another chat of the study), `bot`, `private`, `external` |
| `channel_also` | target also linked by the pair's channel (or the pair's own chats) |

**Rates** (`links_voices.csv`, per pair × poster): `*_share` = per message (exposure);
`link_msgs_per_day` = link messages / `window_days` of that side (volume, from `chats.csv`);
`*_of_links` = per message **with a link** (given a link, how often it is of that kind);
`young_of_web` per web-link message; `dest_*_of_tg` per Telegram-link message.
`outside_of_links` is 0 for the channel by construction (only meaningful for admins vs users).

**Paired comparisons** (`links_summary.csv`): `group_channel`, `admin_channel`, `user_admin`;
per-link measures need ≥ 10 link messages for both posters (5 / 30 as variants); contrasts
with admins follow point 6 (visible admin list, ≥ 30 admin messages; 10 / 50 as variants).
Variants also drop the largest group and the group with most `strong` links. Columns:
`median_a`, `median_b` (posters in contrast order), `median_diff`, 95% bootstrap CI, sign test.
Pooled shares per poster and category (descriptive, dominated by big groups):
`links_categories.csv`. Domains and Telegram targets: `links_domains.csv`,
`links_tg_destinations.csv`.

## Admin style, channel vs group (point 6b, `style.py`)

Decision 2026-12-01 (supervisor's advice): do admins "let themselves go" in the group
compared with the channel posts? Voices of point 6 plus `admin_as_channel` (admins answering
as the channel, `channel_reply`). Both arms, no model.

```bash
python scripts/style.py   # ~7 min → data/processed/style_voices.csv, style_summary.csv
```

**Text measured:** own text only — forwards left out; URLs, @mentions, `t.me` links and
**boilerplate lines** removed (a line of ≥ 8 characters repeated in ≥ 5 messages and ≥ 5% of
that voice's messages in the pair: signatures, footers).

| Measure | Pattern |
|---|---|
| `emoji`, `exclam`, `question` | emoji characters, `!`, `?` |
| `caps` | all-capital words of ≥ 3 letters (Latin, Cyrillic) |
| `elong` | a letter repeated ≥ 3 times ("sooo") |
| `slang` | lol, lmao, bro, ngl, haha…, лол, ахах… |
| `profanity` | swear words and insults, EN/RU/DE/IT/ES/FR/PT (stand-in for toxicity per voice) |
| `pron1s`, `pron1p`, `pron2` | I / we / you (EN "I" case-sensitive) |
| `hype`, `hype_emoji`, `urgency` | crypto: 10x, moon, gem, lfg, pump, guaranteed…; 🚀💎🔥…; hurry, last chance… |
| `usthem`, `alarm` | conspiracy: globalists, elites, deep state, wake up, sheep, plandemic…; breaking, warning… |
| `investor` | point 6c, investor register: invest*, portfolio, profit, ROI, APY, market cap, entry, take profit, stop loss, leverage, HODL, trading, liquidity, breakout… (EN/RU/DE/IT/ES/FR) |
| `religious` | point 6c, religious register: God, Jesus, Christ, Lord, Bible, pray*, amen, holy, sins, Satan, devil, demons, heaven, church, faith, blessed, apocalypse, prophecy, Antichrist, end times… (EN/DE/IT/ES/FR/RU/PT) |
| `newage` | point 6c, spiritual / new-age register: soul, spiritual, ascension, 5D, vibration, chakra, starseed, consciousness, karma… |
| `reply_share` | share of messages replying to another (0 for the channel by construction) |

`*_per100w` = occurrences per 100 words (pooled over the voice's messages); `*_share` = share
of messages with ≥ 1 occurrence. **Length bands** (`band`): `all`, `short` (≤ 10 words),
`medium` (11–40), `long` (> 40), `long100` (≥ 100 characters): compare inside a band to
avoid "chat messages are shorter" effects. Paired tests as point 6 (visible admin list,
≥ 30 admin messages; inside a band ≥ 10 messages per voice). Variants: `min_admin_10/50`,
`no_largest_group`. Dictionaries were spot-checked by reading the most frequent matches;
words clashing with other languages were dropped (see module docstring). The three
registers (point 6c) are measured in both arms; the main reading is investor tone in crypto and
religious tone in conspiracy, the other arm being a reference. Sanity check of the religious
register against Simone's chat-level topic labels (`shared/Simone/community_topics/`): see
`memory/decisions.md`. Limits: no
language detection, no irony, dictionary coverage uneven across languages.

## DMs (point 7, `dms.py`)

```bash
python scripts/dms_analysis.py   # ~20 s → data/processed/dms_senders.csv, dms_summary.csv
```

Unit = sender per account. Labels in `data/interim/dms/sender_labels.csv` (Claude Code, from
the DM text; approved by Riccardo 2026-12-01): `bot_service`, `bot_promo`, `impersonation`, `investment`, `opener`,
`unclear`, `self_initiated` (left out). Sender ids are matched against the final dumps of
both arms (admin lists, authors). Timing = minutes from the account's last join event before
the first DM. Exposure = human senders per member group and per 100 group-days (member
events in `joins.csv` → removal or 2026-12-01). Outputs carry a pseudonymous `sender_ref`,
no sender id and no text.
