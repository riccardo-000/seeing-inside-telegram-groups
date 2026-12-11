# Decision log

Append-only. Format in `memory/README.md`. Newest at the bottom.

## 2026-09-22 — Project scope
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Seed ~100 crypto + ~100 conspiracy/malicious channels from TGDataset; join
  channels and their linked groups (public only); passive observation; download chats;
  analyze tone and authors (admin vs user); count scam DMs and whether senders are admins;
  compare channel vs group with focus on scam/carding communities.
- **Why:** Agreed with the supervisor.
- **Impact:** README, `src/collect/*`, `src/analyze/*`, paper methodology.

## 2026-09-22 — Stack and repo setup
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Python ≥ 3.11 + Telethon, pandas, python-dotenv, tqdm (pinned in
  `requirements.txt`). Private GitHub repo. Secrets only in local `.env`; `*.session`,
  `data/raw/`, `data/interim/` gitignored.
- **Why:** Telethon is the standard MTProto client for research collection; pandas 3.x
  requires Python 3.11. Session files are account credentials.
- **Impact:** `.gitignore`, `requirements.txt`, `src/utils/config.py`.

## 2026-09-22 — Pseudonymization approach (proposed)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Replace user ids with HMAC-SHA256(id, `PSEUDONYM_SALT`) before analysis;
  drop usernames/display names/phones. Salt shared out-of-band, never committed.
- **Why:** Keeps ids linkable across chats (needed for admin-vs-DM-sender analysis)
  without storing direct identifiers; a plain hash of a Telegram id is trivially reversible.
- **Impact:** `src/analyze/authors.py::pseudonymize`, Ethics section. To confirm with team.

## 2026-09-22 — Dedicated Telegram research account
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Use a dedicated Telegram account (not a personal number) for joining and DM logging.
- **Why:** Isolates the team's personal accounts; ban/restriction risk is accepted and
  noted as a limitation.
- **Impact:** `.env` (local), paper Limitations.

## 2026-09-22 — No formal ethics/DPO review requested
- **Author:** Riccardo (+ Claude Code)
- **Decision:** No separate ethics board / DPO consultation before collection; proceed under
  the scope agreed with the supervisor and the safeguards in README "Ethics & scope".
- **Why:** Team decision.
- **Impact:** Paper Ethics section must justify the safeguards explicitly.

## 2026-09-22 — Seed and group sources beyond TGDataset
- **Author:** Riccardo (+ Claude Code)
- **Decision:** TGDataset is the starting point (topic labels), but groups and channels are
  not limited to it: (1) groups advertised via t.me / public invite links in channels'
  *recent* posts, (2) TeraGram (ICWSM '26, 2015–2025, includes discussion groups — check
  access), (3) Telegram public search by keyword. Each seed records its `source`.
- **Why:** TGDataset stops in July 2022 and many channels will be dead; supervisor's brief
  also points to invite links in channel posts.
- **Impact:** `src/collect/channels.py`, README scope, Methodology 4.1. **Related work:**
  TeraGram already covers discussion groups → our novelty must be sharpened (admin vs user
  scam roles, received DMs, live observation of malicious groups). To mention to supervisor.

## 2026-09-22 — Pseudonymization at ingestion (supersedes "Pseudonymization approach (proposed)")
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Pseudonymize user ids (HMAC with shared salt) and redact personal data from
  text **before writing to disk**, not at analysis time. Details and open questions in
  `memory/data-protection.md`.
- **Why:** Supervisor's brief: "Store no personal data" / "redact at ingestion".
- **Impact:** new `src/utils/privacy.py`; `collect/messages.py`, `collect/dms.py`,
  `analyze/authors.py` now work on pseudonyms only.

## 2026-09-22 — Simple git workflow
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Everyone works directly on `main` (pull → commit → push). No feature
  branches or PR reviews required.
- **Why:** Repo is mainly shared memory, docs and some code; PR process is overkill for 3 people.
- **Impact:** `CONTRIBUTING.md`, `CLAUDE.md` rule 7.

## 2026-09-22 — Raw data shared via repo; privacy deferred
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `data/raw/` and `data/interim/` are committed to the private repo so all
  three members can see what is found. Pseudonymization/redaction is deferred to the
  paper-writing phase (supersedes "Pseudonymization at ingestion"). `.session`/`.env` stay
  out of git.
- **Why:** Team needs a simple way to share findings; privacy to be handled before publishing.
- **Impact:** `.gitignore`, `CLAUDE.md` rules 2/5/8, README Ethics, `memory/data-protection.md`.
  Notes: files must be < 100 MB (GitHub limit); anything committed stays in git history,
  so removing it later requires rewriting history. Supervisor's brief says "store no
  personal data" — to reconcile in the Ethics section / with the supervisor.

## 2026-09-22 — One shared Telegram research account on three machines
- **Author:** Riccardo (+ Claude Code)
- **Decision:** A single research account; all three members log in from their own machine
  (own `.env` with the same values, own `.session`) and run scripts. Coordination through
  `memory/collection-log.md`: joins one person at a time, disjoint chat assignment for
  dumps, a single DM logger instance, shared FloodWait log.
- **Why:** Everyone will run collection scripts; only one number available.
- **Impact:** `CLAUDE.md` rule 8, `CONTRIBUTING.md`, collectors must be resumable and
  deduplicate by (chat_id, message_id). Rate limits and the 500-chat cap are shared.

## 2026-09-29 — Config loading and per-machine login
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `src/utils/config.py` reads `.env` (api id/hash + phone required); each member
  runs `scripts/login.py` once on their own machine to create a local `research.session`.
  Session files are never copied between machines.
- **Why:** `.session` is a full account credential; one login per machine keeps it local.
  Logins on different machines should be spaced out (new-device logins on a fresh account
  can trigger Telegram's anti-abuse checks).
- **Impact:** `src/utils/config.py`, `scripts/login.py`, `.venv` (Python 3.12, local).

## 2026-09-29 — No task split: equal contribution
- **Author:** Riccardo (+ Claude Code)
- **Decision:** No fixed roles; all three members work on every part (seeds, collection,
  analysis, writing). The paper states equal contribution.
- **Why:** Team decision.
- **Impact:** `CONTRIBUTING.md` "Who does what"; paper contribution statement. Course requires
  the paper to "state clearly who did what" → keep the git log / decisions.md author field
  accurate so concrete contributions can be listed if asked. Chat assignment for message
  dumps (collection-log.md) still applies: it is coordination, not a role split.

## 2026-09-29 — Username-resolve budget for the shared account
- **Author:** Riccardo (+ Claude Code)
- **Decision:** At most ~100 username resolves per day for the whole account (all people, all
  scripts), logged in `collection-log.md`. Scripts reuse the local session cache so already
  known chats cost nothing; 1 request every 6 s; stop at the first long FloodWait.
- **Why:** On 2026-09-29 ~250–300 resolves in one day on a new account triggered a 19 h
  FloodWait (68,674 s). Other read-only calls (history, channel info) were not the problem.
- **Impact:** `scripts/audit_channels.py --max-resolves`, collection-log, paper Limitations
  (collection speed).

## 2026-09-29 — What counts as "channel with a group"; single master file
- **Author:** Riccardo (+ Claude Code)
- **Decision:** A channel "has a group" if it points (description, posts, hidden links,
  buttons, @mentions) to a public supergroup that is active, or if its linked discussion group
  has a public username and is used as a chat. Thresholds (last 7 days): standalone group
  ≥ 20 messages from ≥ 5 users; linked "community" ≥ 10 free messages (not replies to posts)
  from ≥ 5 users. Private invite links are recorded but never opened. All channels/groups go
  into one file, `data/interim/master.csv`, rebuilt by `scripts/build_master.py` (manual columns
  are preserved); manual checks are done there.
- **Why:** Keyword search showed ~2% of active crypto channels link a standalone public group,
  but airdrop aggregators (@AirdropDetective, @Airdrop) link many project channels whose
  linked chat is an active community → project channel + community is the pair we study.
  Manual review of 42 channels (team, 2026-09-29) agreed with the script on aggregators and
  on "signals" channels having no public group.
- **Impact:** seed selection (Methodology), `audit_channels.py`, `build_master.py`,
  `master.csv`. Thresholds to be defended in the paper.

## 2026-10-07 — Second Telegram account for the conspiracy arm; data split by topic
- **Author:** Riccardo (+ Claude Code)
- **Decision:** A second dedicated research account collects the conspiracy arm; the first
  account keeps the crypto arm. One `.env` holds both (`TELEGRAM_*_CRYPTO`,
  `TELEGRAM_*_CONSPIRACY`; unsuffixed variables still read as crypto). Every script takes a
  required `--topic crypto|conspiracy` that selects both the account and the data folders
  (`src/utils/config.py: paths()`): `data/interim/<topic>/{seeds,prefilter,pairs,audit,peek}/`,
  `data/interim/<topic>/master.csv`, `data/raw/<topic>/messages/`, `data/raw/dms/<topic>/`.
  The daily resolve budget (100/day) is now per account:
  `data/interim/accounts/resolve_ledger_<account>.csv` (old ledger = crypto). Existing files
  were moved with `git mv` (all audit/pairs/master rows were crypto). For conspiracy,
  `audit_channels.py` queues only seed channels the web prefilter saw alive and posting.
  `dm_logger.py` runs once per account and matches senders against the dumps of both topics.
- **Why:** The resolve limit and FloodWaits are per account, so one shared account made the
  two arms compete for 100 resolves/day; two accounts double throughput and let the arms run
  in parallel without mixing files. Explicit `--topic` avoids writing one arm's data into the
  other's folders.
- **Impact:** all `scripts/`, `src/utils/config.py`, `src/utils/budget.py`, `.env.example`,
  CLAUDE.md rule 8, collection-log (account per entry). Paper Methodology: two research
  accounts; DM counts reported per account (a newer account may receive fewer/more DMs);
  supersedes the single-account part of "One shared Telegram research account on three
  machines" (2026-09-22).

## 2026-10-07 — Order of the conspiracy audit queue
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `audit_channels.py --topic conspiracy` audits only seeds the web prefilter saw
  alive and posting, ordered by: topic priority from `seeds_conspiracy.py` (Extremists,
  Covid, US/World news, Carding, Crypto, Religion, unlabelled); then channels whose
  description has group-like t.me links (chat/group/community...); then any t.me link; then
  posts in the last 30 days. First runs on the new account are capped low (≤30 resolves/run,
  ≤4 new resolves per channel, 8 s/request).
- **Why:** Resolves are the scarce resource (100/day/account). Channels that advertise a
  group in their description are the most likely to give a channel–group pair; a new account
  is more likely to be limited, so it starts slow.
- **Impact:** `scripts/audit_channels.py`, seed selection for the conspiracy arm (Methodology).

## 2026-10-08 — Conspiracy queue: channels with a visible preview first
- **Author:** Riccardo (+ Claude Code)
- **Decision:** In the conspiracy audit queue, channels whose t.me web preview shows recent
  posts come before every channel without a preview (`channel_no_preview`), across topics;
  the order from "Order of the conspiracy audit queue" (2026-10-07) applies inside each block.
  Second day of the conspiracy account: full 100-resolve daily budget.
- **Why:** On 2026-10-07, 15 of the 19 no-preview channels audited were inactive and used half
  of the resolves; the prefilter cannot tell their activity, so they are the least promising.
- **Impact:** `scripts/audit_channels.py` (conspiracy seed order), Methodology (seed selection).

## 2026-10-17 — Final list of 100 crypto channel–group pairs
- **Author:** Riccardo + Marco (+ Claude Code)
- **Decision:** The crypto arm studies the 100 pairs in `data/interim/crypto/pairs/final_pairs.csv`
  (100 channels, 100 distinct public groups, one group per channel). Built from Marco's manual
  list (`shared/Marco/definitive_100_pairs.csv`, itself based on
  `review/coppie_valide_2026-10-17.csv`): removed `@airdropo→@airdropninjagroup` (bot-run group,
  excluded in review), `@gambledemons` and `@binibitnews` (same group as `@demons` /
  `@binibit_top`), `@weexnews→@weex_official` (other app's group); for 4 channels with two groups
  kept the main one (`altri_gruppi`). Added 8 channels: 5 own linked chats from `master.csv` that
  pass the rules (ChainGPT, ASI Alliance, Lithosphere, BC.GAME, CoinTrendz) and 3 found via the
  public t.me pages, group page citing the channel (Watcher Guru, The VSЁ, Zcash). Working
  criteria: group is the channel's own (linked chat, Telegram community, or matching name / link
  back), shared by ≤ 2 channels, ≥ 10 msgs from ≥ 5 users in 7 days, < 50% bot messages,
  channel ≥ 1000 subscribers and posting in the last weeks, public username.
- **Open:** activity of `@watcherguruchat` and `@thevsechat` not measured via API (web only);
  `@crypgptcommunity` was "dubbia" (low activity); 3 crypto-casino pairs (ATOM, 2× BC.GAME):
  team to confirm they are in scope; 32 pairs passed the rules but were never checked by hand.
- **Why:** Marco's manual list kept groups that exist but have no messages and some ad links
  to other projects; the stricter rules, checked against the 73 hand-reviewed pairs, agree with
  the review ~85% of the time and reject all 16 "other project" pairs.
- **Impact:** seed selection (Methodology), message dumps (input list), paper table of pairs.

## 2026-10-18 — Selection rules for the conspiracy pairs; faster pair search
- **Author:** Riccardo (+ Claude Code)
- **Decision:** A conspiracy channel–group pair is chosen by `scripts/select_pairs.py`
  (output `data/interim/conspiracy/pairs/candidate_pairs.csv`, outcome `valida` /
  `da_controllare` / `esclusa` with the reason). Rules: the group is the channel's own (its
  linked discussion chat, or a group in the channel description that cites the channel back or
  has a matching name; description-only otherwise → check by hand; groups seen only in posts
  are not candidates); **the group has a public username** (a linked chat without one cannot
  be opened or checked from outside → excluded); ≥ 10 messages from ≥ 5 users in 7 days, bots
  excluded, < 50% bot messages; channel **≥ 2000 subscribers** and posts in the last 30 days;
  one group per channel and one channel per group; topic US/World news or channel not a
  TGDataset seed → check by hand. Final list = `valida` (sample-checked by hand) + the
  `da_controllare` rows accepted by hand.
  Pair search: `audit_channels.py --topic conspiracy --seeds-only --min-subs 2000 --links
  description --daily-limit 150`: only TGDataset seeds (no linked/recommended channels), small
  channels skipped from the web preview without a resolve, groups only from linked chat +
  description; the queue picks up new web-prefilter rows while it runs (prefilter of the
  ~7,300 unlabelled seeds restarted 2026-10-18). Daily resolve budget of the conspiracy
  account raised **from 100 to 150**.
- **Why:** The 105 hand-review rows mixed shared hub groups and ads found in posts; stricter
  rules applied by a script give a list that only needs a sample check. 2000 subscribers keeps
  the larger, more visible channels; groups without a public username cannot be verified.
  Covid/Extremists seeds were exhausted, so the unlabelled seeds are profiled for free on the
  web first. 150 resolves/day: 0 FloodWait in 9 runs at 100/day; the 19 h FloodWait of
  2026-09-29 came at ~250/day. Stop at the first long FloodWait.
- **Impact:** seed selection (Methodology), `scripts/select_pairs.py`, `scripts/audit_channels.py`
  (`--seeds-only`, `--min-subs`, `--daily-limit`, `group_about.csv`). The same script on crypto
  (≥ 1000 subs) finds 80 of the 100 final crypto pairs as `valida` (the other 20 came from manual
  and web search); the crypto list is unchanged.

## 2026-10-18 — Join the groups first; captcha groups are not verified; DMs checked daily
- **Author:** Riccardo (+ Claude Code)
- **Decision:** (1) Each account joins the **100 groups** of its final pairs first
  (`scripts/join_chats.py --kind groups`); channels are not joined for now (their history and
  comments are read without joining) and may be joined later (`--kind channels`) if joins are
  left over. (2) Joins are slow: ≤ 20 per run, 90–120 s apart, stop at the first FloodWait of
  any length; one person per account at a time. (3) The account never presses buttons or answers
  captchas: groups where a bot gates, restricts or removes new members are only detected (read-only,
  60 s after the join) and logged as `needs_verification` / `removed`; groups needing admin
  approval are skipped without sending a join request. Whether a human may press a plain
  "I'm not a robot" button by hand is **open**: decide as a team (and ask the supervisor) once we
  know how many groups are affected. (4) Nobody can keep `dm_logger.py` running, so DMs are
  collected by `dm_logger.py --once` about once a day (one instance per account at a time); the
  DM observation window of an account starts on the day its groups are joined.
- **Why:** For DM exposure groups matter most: their member list is visible to members, while a
  channel's subscribers are visible only to its admins (limited list). Joining only groups halves
  the joins (Telegram does not publish join limits; on our accounts we have no data yet, so 20/run
  is a cautious guess). Automating a captcha means bypassing an anti-bot check and breaks the
  passive-only rule (CLAUDE.md rule 3). Daily checks: DMs stay in the inbox with their arrival
  date, so counts and timing are kept.
- **Impact:** `scripts/join_chats.py` (log in `data/interim/<topic>/joins/joins.csv`),
  `scripts/dm_logger.py --once`. Paper: Methodology 4.2–4.3 (joins, DM window); Limitations:
  DMs from admins who pick targets from the channel subscriber list are not observed; DMs deleted
  by the sender before the daily check are lost and ex-scam accounts deleted in the meantime lose
  sender role → DM counts are lower bounds; groups behind a captcha are missing. Deviation from the
  scope "join the channels and their groups": tell the supervisor.

## 2026-10-18 — A group must be used as a chat, not only for post comments
- **Author:** Riccardo (+ Claude Code)
- **Decision:** On top of the 2026-10-18 rules, `select_pairs.py` requires the group to be
  used as a chat: ≥ 10 messages that are **not replies** (free messages) from ≥ 5 users in
  the last 7 days. A linked discussion group whose activity is only comments under the
  channel posts is excluded ("solo commenti ai post").
- **Why:** A comment section is part of the channel, not a separate community; the study
  compares channels with groups where users talk to each other. The first 150/day audit
  found mostly US-news channels whose linked chats are comment sections.
- **Impact:** conspiracy `candidate_pairs.csv`: 22 valida + 33 da_controllare (was 35 + 62).
  **Crypto:** the same rule would exclude 12 of the 80 final crypto pairs that the script
  can evaluate (crypto list not changed yet: team to decide, for consistency between arms).

## 2026-10-20 — Conspiracy topic: only Covid/Extremists auto-valid; keyword-ranked queue
- **Author:** Riccardo (+ Claude Code)
- **Decision:** In `select_pairs.py`, TGDataset topics Crypto and Religion join US/World news
  as `da_controllare`: only Covid and Extremists seeds can be `valida` without a manual
  topic check. A new keyword list (`src/utils/conspiracy_terms.py`: QAnon, awakening, deep
  state/NWO, "truth"/disclosure, Covid/vaccines/5G, UFO/esoteric, sovereign/freedom, plus
  DE/IT/ES/FR/RU terms) is applied to channel/group titles and descriptions: column
  `parole_chiave` in `candidate_pairs.csv` (rows with hits listed first), and the conspiracy
  audit queue now puts channels with hits first (before topic priority).
- **Why:** The 2026-10-19 audit turned up "valid" pairs under Crypto/Religion that are not
  conspiracy (crypto trading, Christian apologetics, meme channels). TGDataset's conspiracy
  file mixes topics, so the label alone is not enough. Keywords are a ranking aid and a
  hint for the reviewer, not a label: many clear Covid channels have no keyword (empty
  descriptions), and words like "truth" or "patriot" also hit ordinary channels.
- **Impact:** seed selection and topic check (Methodology); `candidate_pairs.csv` now 20 valida
  + 52 da_controllare.

## 2026-10-20 — Join outcomes: muted members count as observed groups (to confirm)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `join_chats.py` now records why a group is flagged (reason column) and has a
  read-only `--recheck STATUS`. Outcomes: `joined`; `restricted` (only media/links/stickers taken,
  e.g. for newcomers); `needs_verification` (we cannot write, or a bot prompt with buttons mentions
  us); `removed`. **Proposal, team to confirm:** a muted (`needs_verification`) or `restricted`
  group still counts as observed: we stay a member, read everything, appear in the member list and
  can receive DMs; we only cannot write, which we never do. Lost groups are only `removed` and
  `join_request`; their pairs are replaced from the reserve list.
- **Why:** Recheck of the 19 flagged crypto groups (2026-10-20): 6 had kicked us (captcha
  timeout), 10 kept us muted, 1 had media-only limits, 1 had lifted them. No button needs pressing
  for the muted ones, so the "press it by hand" question (2026-10-18) only concerns groups that
  kick unverified members (8 of 57 so far).
- **Impact:** `scripts/join_chats.py`; Methodology 4.2 (join outcomes table); Limitations: groups
  that kick unverified members and groups needing admin approval are missing (15 of 57 crypto
  groups so far) → replacement pairs, possible bias against stricter-moderated groups.

## 2026-10-28 — Message dumps: 90-day window from 2026-07-30, all pairs, 50k per chat per run
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Message dumps (`scripts/dump_messages.py --from-pairs --since 2026-07-30
  --max-messages 50000`) cover **both channel and group of every final pair**, joined or not,
  from a **fixed start date, 2026-07-30 (UTC)**, the same for both arms (conspiracy too); the
  common end date is set at analysis time (all chats cut to the same day). `--max-messages`
  only splits a long dump into runs (oldest first, resumed by message id), it does not cap
  the data: runs are repeated until every chat reaches the present. 6 s between requests.
- **Why:** Test dump of 2026-10-28 (8 chats, 30 days, 9 min, 0 FloodWait): public groups are
  readable without membership (the group that removed us was fully read), so dumps do not
  depend on joins; joins only matter for DMs. Volumes: most groups 5–20 msg/day, large exchange
  groups ~670 msg/day → 90 days ≈ 0.5–1 M messages, 10–15 h in 3–4 runs, files < 5 MB. 90 days
  gives enough messages per small group for per-group rates and catches rare scam waves; a
  fixed date keeps chats and arms comparable although runs happen on different days.
- **Impact:** `scripts/dump_messages.py` (`--since`, `--from-pairs`, `--max-messages`,
  `--dry-run`), records now carry `sender_is_bot`; Methodology 4.2 (observation window);
  Limitations: messages deleted before the dump (e.g. scams removed by admins) are missing.
  Test files kept apart in `data/raw/crypto/messages/test_2026-10-28/`. Open: member lists of
  the groups (the 4 DM senders never wrote in the dumped groups) → decide separately.

## 2026-10-28 — Final list of 100 conspiracy channel–group pairs; manual joins in the app
- **Author:** Riccardo + Marco (+ Claude Code)
- **Decision:** The conspiracy arm studies the 100 pairs in
  `data/interim/conspiracy/pairs/final_pairs.csv`: all 100 rows of
  `review/coppie_da_rivedere_2026-10-23.csv` (21 `valida` by the rules + 79 `da_controllare`),
  checked by hand by Riccardo and Marco on 2026-10-28 and all accepted (`final = valida`).
  Conspiracy groups are joined **by hand in the Telegram app** (group only, from the `t.me/<group>`
  link, never via search; no captcha or button pressed; no join requests), as the review goes;
  joins and their outcomes are imported read-only with `join_chats.py --import-manual` (join date
  as Telegram records it), so they end up in `conspiracy/joins/joins.csv` like the script joins.
- **Why:** Joining right after each check saves days; the join date kept by Telegram gives the
  same DM timing as script joins.
- **Impact:** seed selection (Methodology, conspiracy arm), joins (Methodology 4.2: manual vs
  script joins). Open: some accepted pairs are borderline on topic (e.g. US/World news,
  Religion, Crypto seeds, a Ukrainian war-analysis channel) or on channel activity → topic
  labels per pair in the analysis, sensitivity check without them.

## 2026-10-29 — Plain anti-bot buttons may be pressed by hand on joining (to confirm)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** When joining a group **by hand in the app**, a team member may press a plain
  verification button sent by the group's anti-bot ("I'm not a robot", "Verifica", 👁) so the
  account is not removed. Limits: only a single verification button; **never** type an answer
  to a quiz/question, never send a join request, never accept rules that require writing in the
  group, never press anything in a DM from a user; the scripts still never press anything. Each
  verification is noted in `joins.csv` (group, time, "verified by hand"). Already done on the
  conspiracy account on 2026-10-28 by Riccardo (at least TartarianEnglishGroup — the bot's DM
  confirms the CAPTCHA was passed and we were unmuted — and one Italian group). **To confirm
  with the team and the supervisor**; this settles the question left open on 2026-10-18.
- **Why:** On the crypto account, groups whose bot kicks unverified members were lost (12 of
  100 removed); pressing a verification button sends no content and contacts nobody, so the
  account stays a passive reader. Supersedes point (3) of "Join the groups first; captcha groups
  are not verified" (2026-10-18) for manual joins only.
- **Impact:** Ethics section (state it explicitly: verification buttons pressed by hand, nothing
  else); Methodology 4.2 (join outcomes); **arms differ**: crypto groups were joined without
  verification (removed ones lost) → either say so in Limitations or re-join the removed crypto
  groups by hand with the same rule (team to decide). CLAUDE.md rule 3 ("passive only") to be
  updated once confirmed.

## 2026-11-01 — Total cap of 200,000 messages per chat in the dumps
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Each chat keeps at most **200,000 messages** on disk
  (`dump_messages.py --max-total 200000`); a chat at the cap is skipped in later runs. Dumps go
  oldest first from 2026-07-30, so for a capped chat the observation window is **2026-07-30 →
  the date of its 200,000th message**, not the full 90 days. Capped so far: MGBX_English (crypto,
  ~8,500 msg/day → about 24 days) and chatDeepState (conspiracy); BinanceArabic (crypto, 150k)
  will reach it in the next run. May be revisited later if time allows.
- **Why:** In 4 days of dumps the three huge groups took ~1 h each per run and blocked the other
  pairs (one 2 h run added 100k messages to two groups and no new pair). 200k messages per chat is
  already far more than any per-group rate needs; without the cap these groups alone would need
  ~700k messages each.
- **Impact:** Methodology 4.2 (window per chat: report the effective end date of capped chats);
  analysis: per-chat rates use each chat's own window, comparisons over a common period use the
  part every chat covers; Limitations (largest groups observed for ~3–4 weeks only).

## 2026-11-10 — Message collection closed; effective window of the largest groups
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Message dumps are closed as of 2026-11-10. Conspiracy: 100/100 pairs; crypto:
  97/100 pairs (3 groups gone). Five very large groups were not dumped up to the present; their
  observation window is **2026-07-30 → date of the last message on disk**: MGBX_English
  (200k, → 2026-08-21), WeexGlobal_Group (180,200, → 2026-09-16), BinanceArabic (200k,
  → 2026-10-31), WatcherGuruChat (150k, → 2026-11-04), chatDeepState (conspiracy, 200k,
  → 2026-11-01). Every other chat reaches at least 2026-11-04.
- **Why:** Each of these already holds 150k–200k messages, far more than any per-group rate or
  admin/user comparison needs; finishing them would take several more daytime-slow runs
  (~150 msg/min) for little analytical gain.
- **Impact:** Analysis works per chat (rates, shares) on each chat's own window; for comparisons
  over a common period, use the part all chats cover or exclude these five (sensitivity check).
  Methodology 4.2 (table of effective windows), Limitations.

## 2026-11-10 — The three pairs listed in both arms belong to crypto
- **Author:** Riccardo (+ Claude Code)
- **Decision:** COTI (@cotichannel / @cotinetwork), Rekt Plebs (@rektplebs /
  @rektplebssubmission) and Quantum Stellar Initiative (@quantumstellarinitiative /
  @quantumstellarinitiativechat) are counted **only in the crypto arm**. In
  `data/interim/conspiracy/pairs/final_pairs.csv` their rows stay (so the row numbers used in
  the logs do not change) with `final = crypto` instead of `valida`; `dump_messages.py`,
  `join_chats.py` and `join_status.py` skip rows whose `final` is not `valida`.
- **Why:** A pair counted in both arms would be compared with itself in crypto vs conspiracy.
  All three have the TGDataset topic *Crypto* and were already in the crypto list; in the
  conspiracy list they were `da_controllare` with no conspiracy keyword. One rule for the three,
  no content judgement.
- **Impact:** **Conspiracy: 97 pairs** (was 100; about 48,800 messages fewer). **Crypto: 98
  pairs with data** (100 listed, the groups of @wavesnews and @detrade_exchange are gone).
  **195 distinct pairs in total.** The copies of these chats in `data/raw/conspiracy/messages/`
  stay on disk and are not used, with one exception: the crypto account cannot read
  @rektplebssubmission (ChannelPrivateError), so its only dump is the conspiracy account's
  (334 messages, 2026-10-27 → 2026-11-04). The analysis reads that file for the crypto arm;
  the window is short (9 days), to flag in the per-chat window table and in the sensitivity
  check. Methodology 4.1, 4.2; dataset table.

## 2026-11-10 — Bot messages are kept and reported as a result
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Messages from bots (`sender_is_bot`) are not dropped. They are counted per chat
  and reported on their own (share of bot messages, channel vs group, crypto vs conspiracy).
  They are left out only of the tone and content measures, which describe human authors.
- **Why:** Bots are part of what a group shows and a channel does not (welcome and captcha bots,
  but also automated promotion); dropping them silently would hide a result.
- **Impact:** Analysis scripts (per-chat table, channel vs group measures); Results 5.1, 5.2.

## 2026-11-10 — Analysis plan v1 (draft, under team review)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Analysis plan agreed point by point by Riccardo, written in
  `docs/analysis-plan.md` (points 1–9; point 10, who does what and when, still to decide).
  Main choices: unit = pair (group − channel); common core on both arms (structural measures,
  tone, group-only content, three voices channel → admins in group → users) plus one deep dive
  per arm (crypto: invitations to register on platforms; conspiracy: tone) instead of a full
  scam taxonomy with a large labelled sample; pre-trained multilingual models run locally;
  DM checks continue until 2026-12-01.
- **Why:** Answers RQ1–4 with ~2–3 h of manual labelling per person instead of 6–8.
- **Impact:** Not final until Marco and Simone have reviewed it; changes are logged here.
  `docs/scam-definitions.md` (full taxonomy draft) was not committed.

## 2026-11-10 — Data preparation for the analysis (plan point 1)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** All analysis reads the dumps through `src/analyze/load.py` (column contract in
  `src/analyze/README.md`). Roles in groups, first rule that matches: service; `channel_copy`
  (sent by the paired channel, not a reply = Telegram's copy of a channel post, excluded from
  group measures); `channel_reply` (sent as the paired channel as a reply = admin voice);
  `other_channel`; `anonymous_admin` (no sender on disk); `bot` (also when admin); `creator` /
  `admin` (from `.admins.json`); `user`. Every channel post is `channel`. Voices: channel /
  admin (creator, admin, anonymous admin, channel reply) / user. A group comment = reply to (or
  in the thread of) a channel copy. Nothing is deleted; analyses filter on `in_window`.
- **Why:** One shared preparation, so the points of the plan are computed on the same data.
  Checked on all 3.8 M messages: no duplicate (chat, id); the paired channel never sends as
  the group itself, while messages without sender carry admin titles ("Admin", "Core Team"),
  hence anonymous admins; 87 of 98 crypto and 92 of 97 conspiracy groups contain copies of
  their channel's posts (linked discussion groups), the others were paired by name/description.
- **Impact:** Methodology 4.2/4.4. Five conspiracy groups have no visible admin list
  (irishpatriotschat, crismartinj, ericsflatchat, chemtrailspartages,
  covidrechercheverite_chat): out of the admins-vs-users comparison. `data/processed/chats.csv`
  (`scripts/chat_table.py`) is the per-chat table.

## 2026-11-10 — Observation windows from the data (corrects "every other chat reaches 2026-11-04")
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Common window **2026-07-30 → 2026-11-04 00:00 UTC** for every chat. A chat's
  window is shortened when the silence before its first (after its last) message is longer
  than both 50 × its average gap between messages and 2 days (chats with ≥ 200 messages);
  groups that banned us end at their last message. Result, 21 chats:
  **ends early, dump stopped (9):** MGBX_English (→ 08-21), GateCom_EN (→ 08-31), OKXGroup_CN
  (→ 09-15), WeexGlobal_Group (→ 09-16), CryptoLibrarysRefferal (→ 10-16), kucoin_exchange
  (→ 10-25), binanceexchange (→ 10-30), BinanceArabic (→ 10-31), chatDeepState (→ 11-01);
  **banned (4):** VigilantFoxChat, FionaRoseDiamondChatOfficial, TheLightPaperDistribution
  (→ 10-29), greatreject_social (→ 11-01); **starts late (8):** bitcoinbase_community (08-27),
  coinlotto_chat (09-22), demonscha (09-27), zcash_community_chat (09-09), zeczcash channel
  (08-24), rektplebssubmission (10-27), offgridireland (08-01), hapaperspectivechat (08-05).
- **Why:** The 2026-11-10 closing entry listed 5 truncated groups, but the data show 5 more
  crypto groups stopped at round counts (50k–150k, the per-run cap) without reaching the
  present: GateCom_EN, OKXGroup_CN, CryptoLibrarysRefferal, kucoin_exchange, binanceexchange.
  WatcherGuruChat reaches 2026-11-04 and is not shortened. A rule from the data covers these
  and the late starts without a hand-kept list.
- **Impact:** Rates per day use each chat's `window_days` (`chats.csv`); sensitivity check
  without the 21 shortened chats (plan point 8). Methodology 4.2 (window table), Limitations.

## 2026-11-10 — Structural measures: definitions (plan point 2)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `src/analyze/structure.py` computes the 9 structural measures on **all**
  messages in each chat's window; definitions in `src/analyze/README.md`. Main choices: rates
  and shares use human messages only (voice channel / admin / user); bot share is over all group
  messages except service and channel copies; author concentration = share of messages by the
  top 10% authors; comment measures only for discussion groups (16 pairs have none); link
  targets = registered domain (heuristic: last two labels, three for `co.uk`-like) or
  `t.me/<chat>`, truncated URL fragments without a domain dropped, the pair's own chats count
  as known to the channel.
- **Why:** Plan point 2 approved 2026-11-10; one definition per measure, the same on both arms.
  No public-suffix library installed, hence the domain heuristic (to state in Methodology).
- **Impact:** `data/processed/structure_chats.csv`, `structure_pairs.csv`; Results 5.1–5.2;
  tests come later (plan point 8).

## 2026-11-10 — Invitations to register: detector and hand work (plan point 5a)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `src/analyze/invites.py` finds invitations on **both arms** (crypto is the deep
  dive; conspiracy is computed for comparison at no extra cost). Invitation = registration /
  referral link on a platform domain or a Telegram bot `?start=` link, or registration wording
  plus a link to a platform domain; social / video / news / explorer sites are never platforms.
  Target domains get an automatic class with its source (Telegram bot, official = also linked by
  the pair's channel, exchange, trading tool, shortener, unknown); exchange and trading-tool
  lists are hand-written in the code and **to be reviewed by the team**. Fraud hallmarks are
  wording rules (fixed / guaranteed returns, "minimum deposit", …). Suspicious = hallmark, or
  an `unknown` domain labelled suspicious by hand (external scam lists may be added later).
  Hand work: two annotators label the 100 most frequent crypto unknown domains (85% of unknown
  invitations) without opening the sites, and the same 150 crypto messages (60 detected, 60 with
  a link not detected, 30 random; fixed seed) for precision / recall.
  Same day: truncated domains (`igilantfox.com`) are mapped back to the full domain of the pair
  (`fragment_map`); point 2 regenerated, only the two link columns changed (crypto median of
  `group_only_link_msg_share` 0.298 → 0.286).
- **Why:** Plan point 5a, with Riccardo's choice (2026-11-10) to take all invitations first and
  then decide which are suspicious, with external evidence where possible. A first broad rule
  counted x.com / YouTube as invitations ("claim" + any link), hence the platform restriction.
- **Impact:** `data/processed/invites_*.csv`, `data/interim/invites/` (label and validation
  files, never overwritten without `--force`). First counts: crypto 32,888 invitations (5,774 in
  channels = 20% of channel posts; 27,114 in groups = 1.2% of group messages), concentrated in a
  few groups (CryptoLibrarysRefferal 8,607, all by users, 1,227 with a fraud hallmark).

## 2026-11-11 — How the 5a hand labels become results
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `src/analyze/invite_labels.py` + `scripts/invites_results.py`. Domain label =
  `label_final`, else the common label of the two annotators, else unresolved. Suspicious
  invitation = fraud hallmark or a target labelled suspicious; invitations to unknown domains
  without a final label (or `unclear`) are **unresolved** and reported as a range (low = not
  suspicious, high = suspicious). Validation reference = common answer of A and B, else a third
  person's answer in `validation_final.csv`; still-disputed items are left out and counted.
  Detector precision / recall are weighted by the sampling pool parts (detected 478, link not
  detected 2,558, no link 27,692 messages). Agreement = Cohen's kappa.
- **Why:** The range makes the effect of unlabelled domains visible instead of hiding it in a
  choice; weighting the strata is needed because the sample over-represents detected messages.
- **Impact:** Results 5a and the "suspicious invite share" of the centerpiece figure; Methodology
  4.5 (error rates). Tested end to end on fake labels outside the repo; no real labels yet.

## 2026-11-11 — Claude Code is annotator A for the 5a hand labels
- **Author:** Riccardo (+ Claude Code)
- **Decision:** To speed up, Claude Code filled the **first annotator** columns: `label_a` of
  the 100 crypto domains (66 suspicious, 17 legit, 17 unclear; reason in `notes`, prefixed
  "A (Claude)") and `validation_a.csv` (150 messages, text only, without looking at the key:
  30 invitations, 7 suspicious, 8 unclear). Domains were judged from the name, counts, posters
  and example messages read locally; nothing was searched online and no site was opened. The
  team reviews it as **annotator B** (`label_b`, `validation_b.csv`), seriously and ideally
  without looking at A's answers first; disputes are settled by a third (human) person.
- **Why:** Riccardo's choice (2026-11-11) to have a base to check quickly. Caveat for the paper:
  annotator A is the same AI that wrote the detector, so the human B labels are the real check;
  report it as "one LLM annotator + one human, disputes settled by a second human", with the
  LLM–human agreement.
- **Impact:** First reading of A vs the detector (to confirm with B): of 60 detected messages A
  calls 19 invitations — 27 of the other 41 are bot token alerts / TA bots whose hidden buttons
  carry referral links, 11 are channel posts; of 60 link-not-detected messages A calls 10
  invitations (official project campaigns, quests, airdrops with no referral parameter or
  sign-up word). **Open (team):** do token alerts with hidden referral buttons count as
  invitations? If the detector is changed after this, a fresh validation sample is needed
  (otherwise the error rate is measured on the data used to tune it).

## 2026-11-11 — 5a domains: LLM labels reviewed by a human; validation stays independent
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Riccardo reviewed all 100 domain labels of annotator A (Claude Code) with their
  written reasons and approved them (one question, wamining.top, settled: kept suspicious).
  His review is recorded as `label_b` = `label_a`, with a note in `notes`. The 150-message
  validation (`validation_b.csv`) is **not** filled by review: Marco or Simone label it from
  scratch, without seeing `validation_a.csv` or the key.
- **Why:** Domain labels come with a written reason anyone can check, so a human review is
  acceptable; the validation is the detector's error rate, and annotator A wrote the detector,
  so it needs an independent human.
- **Impact:** Methodology: "domain labels proposed by an LLM and reviewed by a human" (the
  A–B agreement on domains is 100% by construction and must not be reported as inter-annotator
  agreement); validation agreement reported as LLM vs independent human. Still open: whether
  token alerts with hidden referral buttons count as invitations (entry above).

## 2026-11-19 — Point 4 (group-only content): method as run by Marco
- **Author:** Marco (logged after the fact by Riccardo + Claude Code from `docs/point4/`)
- **Decision:** Embeddings `OpenVINO/Qwen3-Embedding-0.6B-int8-ov` (normalized, max 512
  tokens, retrieval instruction on group messages); each eligible group message gets its max
  cosine similarity to the observed linked channel posts; **non-aligned = max cosine < 0.52**,
  threshold from a 100-example calibration, 0.50 / 0.55 as sensitivity. Main number = mean of
  pair-level non-alignment rates; crypto vs conspiracy by Welch test + pair bootstrap.
  Themes/functions of non-aligned messages: clustering (KMeans, UMAP/HDBSCAN) only for
  discovery, then a single-pass rule-guided coding of 1,170 messages (6 per pair). Plan point
  4.1 (comment ↔ its own post) was not run.
- **Why:** Plan point 4 (threshold fixed by hand on ~100 pairs, two nearby thresholds).
- **Impact:** 195 pairs, 445,584 eligible messages; non-aligned 74.68% crypto, 76.11%
  conspiracy, difference +1.43 pp (95% CI −3.95 to +6.74, p = 0.606): no topic difference.
  Coding is exploratory (49.7% low-confidence codes, no second annotator). Outputs:
  `shared/Marco/point4/` (results/, figs/, sections/poin4_section.tex). Matching corpus may
  include channel posts later than the group message (no temporal claim).

## 2026-11-19 — Conspiracy toxicity (plan 3 / 5b): model and full corpus, by Simone
- **Author:** Simone (logged after the fact by Riccardo + Claude Code from `shared/Simone/`)
- **Decision:** Model `abacusai/Toxicity-Lens`, ONNX INT8 (`model_int8_block32`), 7 scores
  (toxicity, severe toxicity, identity attack, insult, profanity, threat, sexually explicit),
  **threshold 0.50** (0.30 / 0.70 as sensitivity); long texts in overlapping 256-token windows,
  max score per category. INT8 vs FP32 check: 699/700 decisions equal at 0.50. **Whole corpus
  instead of the planned 5,000-message sample per chat**; excluded: no text, bots, service
  messages, channel copies, authors outside the studied roles. Main results on the **96
  complete pairs**; pair 097 (supremepatriots group) stopped at 36,608 / 93,498 for compute
  limits and is left out. Paired measure = median of group − channel differences, Wilcoxon +
  Holm over 7 categories, bootstrap 20,000. Voices: pairs with admin list, ≥ 30 admin messages
  and ≥ 1 user message (72 pairs).
- **Why:** Toxicity-Lens chosen after a preliminary comparison with TextDetox (faster on CPU:
  ~5,000 messages in 14 min vs 2.7 msg/s), which made the full corpus feasible.
- **Impact:** Toxicity 8.56% groups vs 2.02% channels; median paired difference +2.69 pp
  (95% CI +2.15 to +4.29), group higher in 82/96 pairs; channel 1.56%, admins 3.72%, users
  4.87%. **Not yet done:** human validation (~200 messages, 2 annotators), language coverage
  check, sentiment and style, and the whole crypto arm of point 3 (needs a sample: ~2.3 M
  messages). Sampling change (full corpus vs 5,000/chat) approved by Riccardo 2026-11-19.

## 2026-11-19 — Conspiracy community topics: chat-level labels, AI-assisted (Simone)
- **Author:** Simone (logged after the fact by Riccardo + Claude Code)
- **Decision:** Sample of 27,386 messages (seed 42, chronological, ≤ 100 per channel, ≤ 200
  per group, texts cut at 1,200 chars, some identifiers masked); TF-IDF terms + **ChatGPT**
  reading excerpts to give each chat (channel and group separately) a primary label from a
  12-label taxonomy, plus secondary labels, languages, promotion flag, confidence heuristic.
  Pair label for cross-analyses = channel label.
- **Why:** Exploratory description of what each community is about, to break toxicity and
  replies down by topic.
- **Impact:** 45 pairs same topic, 28 different, 24 mixed/uncertain; no high-confidence label.
  The plan said no LLM API and no message leaves the computer; **Riccardo accepted the
  ChatGPT coding as is (2026-11-19)**: kept, not redone locally. The paper must still state it
  (methods + ethics: excerpts with some identifiers masked were sent to ChatGPT). Labels stay
  exploratory until human review.

## 2026-11-19 — Conspiracy conversation analysis: replies to toxic messages (Simone)
- **Author:** Simone (logged after the fact by Riccardo + Claude Code)
- **Decision:** Reply edges from Telegram's reply reference within a group, reusing the
  toxicity scores (no new model); known self-replies excluded; per-group comparison only for
  groups with ≥ 20 replies to toxic and ≥ 20 to non-toxic messages (51 groups). Associational
  only, no causal claim.
- **Why:** Extra question beyond the plan: does toxicity propagate in replies?
- **Impact:** 384,251 edges; toxic replies 20.52% to toxic vs 7.92% to non-toxic messages;
  median per-group difference +7.46 pp (95% CI +6.44 to +8.86), positive in 51/51. Cross
  tables (topic × toxicity × replies, 96 / 51 pairs) are described in
  `shared/Simone/guida_analisi_conspiracy_v3.html` but their CSVs are not in the repo (only
  the 42-pair `community_topics_toxicity_partial.csv`).

## 2026-11-19 — Marco's and Simone's analysis choices approved
- **Author:** Riccardo
- **Decision:** The four 2026-11-19 entries above (point 4; conspiracy toxicity; community
  topics incl. ChatGPT use; conversation analysis) are approved as the team's methodology.
- **Why:** Results are complete and consistent with the plan's intent; deviations accepted.
- **Impact:** These choices go into the paper as they are. This is approval of the **methods**,
  not a human validation of the classifiers: the hand checks (toxicity ~200 msgs, topic labels,
  point 4 codes, 5a `validation_b.csv`) are still not done; until they are, the paper reports
  those outputs as unvalidated model/LLM labels.

## 2026-11-19 — Sentiment and style cut; no further hand validation
- **Author:** Riccardo
- **Decision:** (a) Plan point 3 is reduced to **toxicity only**: sentiment and style are
  dropped for both arms. (b) **No further hand validation** of the classifiers (toxicity
  ~200 msgs, community topic labels, point 4 codes): the team accepts the outputs as they are.
- **Why:** Time (paper due 2027-01-03, presentation next week).
- **Impact:** The paper reports toxicity, topics and point 4 codes as **model / LLM outputs
  without human validation** (limitations section); no inter-annotator agreement for them.
  The genre caveat (long channel posts vs short group messages) is stated without a style
  table. 5a still open: how to report the detector error rate without `validation_b.csv`
  (annotator A only, declared as LLM, or no error rate) and the token-alert bot question.

## 2026-11-19 — Point 6 (three voices) without models, both arms
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `src/analyze/authors.py` + `scripts/voices.py`. Per pair and voice (channel /
  admins in the group / users; bots and other-channel senders kept apart for context), per
  message: share with link, forwarded, with media (incl. link previews, as in point 2), and
  the 5a detector's invitations, invitations with fraud hallmark, invitations to an `unknown`
  domain. Paired comparison only for groups with a visible admin list, admins ≥ 30 messages
  (10 / 50 as sensitivity) and users ≥ 1: per pair user − admin and admin − channel; median,
  20,000-rep pair bootstrap 95% CI, exact sign test (scipy not installed, so no Wilcoxon).
  Toxicity per voice stays Simone's (conspiracy only).
- **Why:** Plan point 6 reuses existing measures; nothing here needs a model or hand work.
- **Impact:** Eligible pairs at 30: crypto 84, conspiracy 73 (Simone's toxicity uses 72).
  Crypto: channel posts carry links 78% (median), admins 9%, users 0.3%; invitations 4.2% of
  channel posts vs ~0 for admins and users (admin − channel −3.37 pp, CI −5.58 to −1.04,
  63/84 pairs lower) → in the typical crypto pair invitations come from the channel, not from
  group members. In raw totals (all 98 groups) bots post 10,534 invitations, users 9,288
  (8,607 of them in one group, CryptoLibrarysRefferal), admins 7,223, channels 5,774: group
  invitations are concentrated in a few groups. Conspiracy: invitations ~0 everywhere. Outputs:
  `data/processed/voices_{chats,pairs,summary}.csv`. Admin share matches point 2 exactly.

## 2026-11-19 — No toxicity on crypto; 5a bot invitations reported apart
- **Author:** Riccardo
- **Decision:** (a) Toxicity is **not** run on the crypto arm: tone stays the conspiracy deep
  dive (5b), invitations the crypto one (5a); the paper's focus is channel vs group within
  each topic, not crypto vs conspiracy. (b) 5a: invitations posted by **bots** (token alerts
  with hidden referral buttons and similar) are **not counted** in the main invitation rate;
  they are reported apart as their own number. The detector is unchanged (every invitation
  already carries its poster).
- **Why:** Keep the focus; avoid hours of compute for a measure outside the research
  questions. Bot alerts are automated feeds, not someone inviting others to register.
- **Impact:** Point 3 = conspiracy toxicity only. 5a results (`invites_results.py`) must split
  bot invitations out (crypto: 10,534 of 32,888 invitations are by bots).

## 2026-11-19 — 5a closed: final results without a second annotator; robustness of 2 and 5a
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `invites_results.py` run with: bot invitations out of every count and share
  (columns `n_invites_bot`, `n_suspicious_*_bot` apart); main invitation share now per
  non-bot message (`invite_share` in `invites_suspicious_*`). Validation reference =
  **annotator A only (Claude Code, LLM)**, since `validation_b.csv` stays empty (decision
  above); bot items (35 of 150) left out of the detector check. New `scripts/robustness.py`
  (point 8 for points 2 and 5a): median paired differences with all pairs, without
  short-window pairs, discussion groups only, without the largest group, without the group
  with most invitations → `data/processed/robustness.csv`.
- **Why:** Team decisions of 2026-11-19 (no more hand validation; bot invitations apart).
- **Impact (crypto):** non-bot invitations 5,774 in channels, 16,580 in groups (+10,534 by
  bots); median per pair 3.7% of channel posts vs 0.04% of group messages: 71/98 pairs lower
  in the group. Suspicious (low/high): channels 19/22, groups 7,731/8,519, but **7,438 in one
  group** (CryptoLibrarysRefferal, all by users); 9 of 98 groups have any. Detector vs
  annotator A: precision 0.59, recall 0.33 (misses project campaigns / quests with no
  referral parameter); suspicious flag precision 1.0 / recall 0.75 on 23 items (low).
  Domain A–B agreement is 1.0 by construction (review) — do not report as kappa.
  **Conspiracy:** invitations ~0.
  Robustness: every point 2 direction holds in all variants (groups 9× / 49× more messages
  per day; fewer links and media than channels); 5a medians unchanged in sign.

## 2026-12-01 — Point 5c: deep link analysis (reopened scope, supervisor's advice)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** After the 12-01 call, Mongardini advised (among other ideas) to analyse links
  more deeply: are group links more suspicious than channel links, and where do they lead.
  We start it now as a new point (`src/analyze/links.py`, `scripts/links.py`), both arms:
  (a) every link in the window (not only invitations), with its poster's voice (channel /
  admin / user, bots apart): how many links admins post in the group vs the channel posts;
  (b) a category for every domain (hand lists + **Claude labels the most frequent domains,
  reviewed by the team**, declared as LLM labels); (c) suspicion signals without opening
  sites: shortener, brand lookalike, risky TLD, young domain (RDAP lookup of the registry,
  ok'd), public blocklists downloaded once and used offline (ok'd), throwaway Telegram
  invite links, bot `?start=` referrals; crypto-scam signals on the crypto arm only, with
  conspiracy-specific measures (donations / fundraising, alt-tech platforms, state media,
  shops) on the conspiracy arm; (d) where Telegram links lead (graph of target chats);
  (e) paired channel vs group (and channel vs admin vs user) comparison as in point 6.
  **Shorteners are not resolved:** their destination stays unknown (no-click rule).
- **Why:** Supervisor's advice; reuses existing link extraction (points 2, 5a); no new
  Python dependencies.
- **Impact:** New outputs `data/processed/links_*.csv`; domain labels in
  `src/analyze/link_labels.py` (Claude = annotator; **Riccardo approved all labels on
  2026-12-01**, LLM + human review, not independent — same status as the 5a domain labels).
  Blocklists used: MetaMask eth-phishing-detect, ScamSniffer, Polkadot phishing,
  Phishing.Database (URLhaus hostfile no longer available); manifest with sha256 in
  `data/interim/links/blocklists_manifest.csv`.

## 2026-12-01 — Point 5c results (final run, RDAP complete)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Results of `scripts/links.py` with RDAP complete (12,233 domains: 9,014 with a
  registration date, 2,432 TLDs without RDAP e.g. .de/.at/.ch, 315 not found = mostly dump
  fragments; 78% of crypto and 87% of conspiracy web links have an age). Medians per pair;
  "strong" = blocklist or brand look-alike or label suspicious; "any signal" adds young
  domain (< 180 d), risky TLD, shortener/redirector, private Telegram invite.
- **Impact (crypto, 98 pairs; admin contrasts 84):** channel posts carry a link 77%, admins in
  the group 9%, users 0.3% (83/84 pairs admin < channel); in volume admins post as many link
  messages per day as the channel (0.43 vs 0.73, n.s.), users far fewer. Suspicious links are
  **concentrated**: pooled, 7.7% of user link messages are "strong" vs 3.7% channel and 3.2%
  admins, and 19% of user web links go to domains registered < 180 days before (channel 2%,
  admins 3%), but 86% of strong group links are in one group (cryptolibrarysairdrop), only 25
  of 98 groups have any, so pair medians are 0 and no paired contrast is significant. Group
  links point to targets the channel never links: 26% of group link messages (users > admins,
  p = 0.014). Channels link exchanges and social media; group Telegram links go mostly to
  trading bots. Casino channels (bcgamewin, atom_casi, game_time_one) carry most strong links
  on the channel side.
- **Impact (conspiracy, 97 pairs; admin contrasts 73):** link share channel 49%, group 16%,
  admins 9%; per day groups post more link messages than channels (5.2 vs 1.2) because of
  users (users 3.1 vs admins 0.75). Strong (scam) signals ~absent (26 messages). Group links
  carry more weak signals than channel links (4.9% vs 2.0% of link messages, 54/80 pairs,
  p = 0.002): private Telegram invites (p < 0.001), shorteners, risky TLDs; Telegram links in
  the group go more to private chats (13% vs 2%, p = 0.001) and less to the own channel. 52%
  of group link messages point to targets the channel never links. Groups link more video
  (YouTube), alt-tech, blogs, religious and reference sites; donations slightly more. Health
  "cure" spam (fenbendazole, eye detox via rebrand.ly / cutt.ly / tinyurl) appears in groups.
  All directions hold in the robustness variants (`links_summary.csv`, column `variant`).

## 2026-12-01 — Supervisor's other ideas: AI-text detection dropped
- **Author:** Riccardo
- **Decision:** Of Mongardini's 12-01 suggestions, the check whether admin messages are
  AI-generated is **dropped**. Still open: admins channel vs group style ("do they let
  themselves go in the group?") and investor (crypto) / religious (conspiracy) tone.
- **Why:** AI-text detectors are unreliable on short, multilingual, jargon-heavy messages;
  no ground truth; local models are heavy and API detectors would send text off the machine.

## 2026-12-01 — Point 6b: admin style, channel vs group (style reopened for admins)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** On Mongardini's advice ("do admins let themselves go in the group?") the
  style measures cut on 2026-11-19 are reopened **only** for the voice comparison of point 6:
  channel posts vs admin messages in the group (users as reference), both arms. Measures need
  no model: informality (emoji, !/?, all-caps words, letter repetition, slang/laughter),
  profanity/insults (**multilingual dictionary instead of toxicity per voice**: Simone's
  toxicity is per side only), first/second-person pronouns, replies; crypto hype/urgency;
  conspiracy "us vs them" / alarm wording. Own text only (no forwards, URLs and @mentions
  removed). Length is controlled by per-100-word densities, length bands and a long-text
  variant. Dictionaries spot-checked by reading flagged messages (no formal validation,
  decision of 2026-11-19 stands). Same eligibility and tests as point 6.
- **Why:** Supervisor's advice; cheap (pandas only); toxicity per voice would need hours.
- **Impact:** `src/analyze/style.py`, `scripts/style.py`, `data/processed/style_*.csv`.

## 2026-12-01 — Point 6b results (admin style, channel vs group)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Results of `scripts/style.py` after the dictionary spot check (fixes: footer /
  signature lines removed per voice — e.g. one Italian channel repeated "Risveglio dalla
  Matrix GeoStorica" under 664 posts; "bitchute", "du", "te", "eu" removed from the
  dictionaries). Medians of per-pair admin − channel differences, per 100 words; band
  `long100` (messages ≥ 100 characters, comparable length) quoted first, all bands in
  `style_summary.csv`. Eligible pairs as point 6 (crypto 75, conspiracy 60 in band `all`;
  66 / 51 in `long100`).
- **Impact:** In both arms admins **do "let themselves go"** in the group, even at equal
  length: more first person (crypto +0.38 per 100 words, 51/62 pairs; conspiracy +0.79,
  40/51), more second person (+0.66, 46/66; +0.27, 34/51), more slang (p < 0.001 both) and
  more profanity (conspiracy +0.04, 33/45, p = 0.002; crypto small, p = 0.02); and less
  broadcast style: fewer all-caps words (crypto −2.6, 53/66; conspiracy −0.7, 39/51), fewer
  emoji (crypto), fewer hype emoji 🚀💎🔥 (crypto, 48/60), less alarm wording ("breaking",
  "warning": conspiracy, 36/48). Hype words and "us vs them" wording do not differ. All
  directions hold with min admin 10 / 50 and without the largest group. Compared with users:
  conspiracy admins write like users (no difference in profanity, slang, pronouns); crypto
  admins sit between channel and users (users more slang, profanity and "I"; admins more
  "you" — they address users, support role). Admins answering as the channel
  (`channel_reply`) are too few for a test (9 conspiracy pairs, 2 crypto).

## 2026-12-01 — Point 6c: investor (crypto) and religious (conspiracy) tone, by dictionary
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Mongardini's last suggestion is done as three dictionary registers inside
  `style.py` (same text cleaning, bands, voices and tests as point 6b): `investor`,
  `religious`, `newage` (spiritual / new age, close to religion in conspiracy chats). Both
  arms measured; main reading = investor in crypto, religious in conspiracy. Spot check by
  reading matches removed generic or clashing words (support, fund(s), returns, yield, trade,
  рынок; Spanish "sin"; demon* → demonstrate, библи* → библиотека; "frequency", mostly 5G).
  Simone's chat-level topic labels (LLM-assisted) are used only as a sanity check of the
  religious register, not as ground truth.
- **Why:** Cheap (pandas), consistent with 6b; no model, no extra hand labelling.

## 2026-12-01 — Point 6c results (investor / religious tone)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Results of `scripts/style.py` (registers per 100 words, band `long100` =
  messages ≥ 100 characters quoted first; all bands and variants in `style_summary.csv`).
- **Sanity check:** chats Simone labelled "Religion & Spirituality" as primary topic score
  ~9× higher on the religious register (median 1.79 vs 0.19 per 100 words; 14 vs 179 chats).
- **Impact (crypto, investor tone):** the investor register is a **channel** voice: 0.58 per
  100 words in channel posts vs 0.22 for admins in the group (−0.32, 51/65 pairs, p < 0.001)
  and 0.39 for users; 22% of long channel posts use it vs 7% of admin messages. In the group
  users talk "investor" more than admins (+0.09, 54/73, p < 0.001): admins do not carry the
  pitch into the group (consistent with 6b: support-like, "you"). Holds in every variant.
- **Impact (conspiracy, religious tone):** religion is **stronger in the group** than in the
  channel: users +0.07 per 100 words (0.28 vs 0.16, 38/51 pairs, p = 0.001), admins +0.07
  (33/50, p = 0.03; p ≈ 0.07–0.08 with min admin 10 / 50, so admins: weak). New-age /
  spiritual wording: admins use less than both the channel (−0.02, 31/43 negative, p = 0.005)
  and users (users > admins, 44/56, p < 0.001). Investor wording in conspiracy is rare
  (channel > admins). Crypto users use slightly more religious words than channels ("God",
  "bless"), very low levels.

## 2026-12-01 — Point 7 results (DMs, observation closed 2026-12-01)
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `src/analyze/dms.py` + `scripts/dms_analysis.py`. Sender types labelled by
  Claude Code from the DM text (`data/interim/dms/sender_labels.csv`); **Riccardo approved
  all labels on 2026-12-01** (LLM + human review, not independent; the file's `annotator`
  column still says "to review": superseded by this entry);
  the @SpamBot answer to the team's own account check is `self_initiated` and left out.
  Sender ids re-matched against the final dumps (not the logger's day).
- **Impact:** **Crypto** (account in 77 groups, 2,668 group-days, 2026-10-18 → 12-01):
  11 senders, 23 DMs; 2 bots (welcome / CAPTCHA), **9 humans**: 3 impersonation (fake
  Kyber admins / "Biconomy support" asking about the wallet), 2 investment openers about
  the same coin (DGAI, 4 weeks apart), 3 bare greetings, 1 group-call link. The 3
  impersonators and the call link arrived **0–7 minutes after a join** (burst of joins on
  10-19 incl. kybernetwork; curvefi on 10-29): the fake-admin pattern is triggered by joining.
  5/9 humans have Telegram Premium; none is flagged scam/fake by Telegram; **none is an admin
  or an author in any dump** (they watch member lists, do not post). Exposure 0.34 human
  senders per 100 group-days. **Conspiracy** (44 groups, 1,195 group-days, from 10-28):
  6 senders, 16 DMs; 5 bots (4 join / CAPTCHA services, 1 group-admin bot that later sent
  an Amazon-deals promo with a private invite link), **1 human** (bare wave). Exposure
  0.08 per 100 group-days, ~4× lower than crypto. Limitations as in the plan (one account
  per arm, different windows, deleted DMs lost, openers ambiguous because we never reply).

## 2026-12-05 — Marco's review of 5c / 6b / 6c: fixes and paper wording
- **Author:** Riccardo (+ Claude Code), after Marco's review of 2026-12-05
- **Decision (bug, 5c):** a domain registered *after* the message (negative RDAP age:
  dropped and re-registered later) was counted as `young`. Now `young` = age 0–179 days
  (`src/analyze/links.py`); 5c rerun. Impact small: 33 link rows, 19 domains (14 crypto,
  5 conspiracy). `links_domains`, `links_categories`, `links_tg_destinations` unchanged;
  87 rows of `links_summary.csv` shift slightly, no median changes sign. Conspiracy group −
  channel "any signal" of link messages +2.21 → **+2.29 pp** (54/80, p = 0.002 unchanged);
  conspiracy `young_of_web` group − channel p 0.08 → 0.046 (exploratory, not headline).
  Numbers quoted in the 5c results entry (4.9% vs 2.0%, crypto young 19% / 2% / 3%) unchanged.
- **Decision (6c kept as is):** Mongardini asked for "investor (crypto) / religious
  (conspiracy) tone" (entry 2026-12-01), which is what 6c measures. No sentiment / toxicity
  model is added. In the paper 6c is called **linguistic registers**, not a sentiment or
  toxicity comparison; the main tests are between voices within each community, not a
  direct crypto-vs-conspiracy test on a common tone scale.
- **Decision (headline tests, DRAFT for Marco and Simone):** `scripts/headline_tests.py` →
  `data/processed/headline_tests.csv`: 22 tests (6b: 6 style measures × 2 arms, admin −
  channel; 6c: investor crypto admin − channel and user − admin, religious conspiracy admin −
  channel and user − channel; 5c: any-signal share of link messages and private share of
  Telegram links group − channel, off-channel targets user − admin, both arms), band
  `long100` and variant `all`, sign-test p with **Holm** within family and across all 22.
  Chosen by research question, but **after** seeing results (plan section 8 wanted a list
  frozen in advance): the paper says so. All other rows of `style_summary` / `links_summary`
  are exploratory. After Holm (family): no longer < 0.05 = crypto profanity (0.07),
  conspiracy second person (0.07), conspiracy emoji (0.09), crypto off-channel user − admin
  (0.055); conspiracy religious admin − channel 0.03 within family but 0.16 across all
  (admins: weak, as already said).
- **Paper wording (Marco):** (1) 6b: "group admins write in a more personal, informal style
  than the corresponding channel posts", **not** "the same people become more informal"
  (who writes channel posts is unknown); the 100-character band does not equalise length.
  (2) Medians of 0 (crypto slang, profanity) = unbalanced signs only, not a sizeable
  increase (`median_zero` column). (3) 5c signals are **risk indicators / flagged links**,
  not confirmed malicious links; no site visited and no redirect followed (passive rule), so
  we know the domain / kind of destination, not the final page. (4) Blocklists downloaded
  2026-12-01 and applied retrospectively: a hit does not show the domain was listed when
  posted. (5) `outside_of_links` is 0 for channels by construction: compare admins vs
  users, not group vs channel. (6) Domain labels = LLM labels reviewed by Riccardo, not an
  independent validation (`src/analyze/README.md` aligned).
- **Why:** Marco's review (recomputed 8 statistics from the CSVs: all matched) asked for the
  bug fix, multiple-testing handling and careful wording before the analyses are final.

## 2026-12-06 — First full draft of the paper on Overleaf
- **Author:** Riccardo (+ Claude Code)
- **Decision:** `samplepaper.tex` on Overleaf is now a complete draft (14 pages with the start of
  the references, limit 16 without), as a base for the team's review and manual rewrite.
  Structure kept (Problem → Approach → Data → Measures → Results → Related Work → Ethics →
  Conclusion); "Crypto pilot" framing and Temporal Analysis dropped, results ordered by question.
  Centerpiece figure = one line per pair, channel → admins → users
  (`scripts/paper_figure_voices.py`, plain TikZ). `% SRC` comments give the file behind the numbers.
- **Found while checking numbers:** (1) only 25 of the 98 crypto channels are TGDataset seeds
  (89 of 97 conspiracy). (2) Conspiracy "any signal" / private-invite result holds for pair
  medians only: pooled, channels are higher (27.5% vs 12.4%) because of one channel
  (the_uk_channel, 16,638 private invites). (3) Strong crypto links by admins + users: 21 of 98
  groups, 87% in one group (the 25 / 86% of 2026-12-01 include bots). (4) The old text said we
  never joined and never requested access: false (joins, anti-bot buttons, 5 join requests by
  hand) → stated in Ethics.
- **Open (red TODOs):** raw data pseudonymisation / deletion before submission; author
  contributions; AI-use statement (DTU: undeclared AI-written text is plagiarism, L1 slide 26).
- **Impact:** paper; the 22 headline tests are in Table 3 (still to confirm with Marco and Simone).

## 2026-12-11 — Raw data: no pseudonymization, private repo, deleted at the end
- **Author:** Riccardo (+ Claude Code)
- **Decision:** The pseudonymization deferred on 2026-09-22 is not applied. Raw data (user ids,
  post signatures, message texts) stay as collected in this private repo, accessible only to
  the three authors, and are deleted at the end of the project. Mongardini agreed. Anything
  that leaves the repo (paper, slides, public code) holds aggregates only.
- **Why:** All messages were publicly readable without membership; the paper contains no user
  data (checked 2026-12-11: no ids, @handles, t.me links, emails, phone numbers, community
  names or quoted messages in the Overleaf files).
- **Impact:** paper Section 8.1 "Personal data" and "Review" rewritten (TODO removed);
  README Ethics & scope, CLAUDE.md rule 9, `memory/data-protection.md` status aligned.
  If the data are kept after the project, update README, CLAUDE.md and the paper.

## 2026-12-11 — Paper review: section split, equal contribution, review fixes
- **Author:** Riccardo (+ Claude Code)
- **Decision:** Review of the Overleaf draft split by equal pages (~4 each), based on the
  presentation split: Riccardo 1, 2, 4, Measures "Activity and structure", 6.1, 6.6; Marco
  Measures (content, invitations, links, style), 6.2, 6.3, 6.4, 9; Simone 3, Measures
  (toxicity, statistics), 6.5, 7, 8; together abstract, 6.7, credits. Cross-check: Marco reads
  Riccardo's parts, Riccardo Simone's, Simone Marco's. Author contributions: "equal
  contribution" (ask Dragoni whether it is enough: the course asks who did what).
- **Fixes after review of Riccardo's parts (own + zero-context agent):** corpus is **3.62 M
  distinct messages** (the 3.79 M of `chats.csv` counts the 176,121 channel copies twice);
  messages posted 30 Jul – 3 Nov, downloaded 28 Oct – 10 Nov; 21 shortened windows = 9 dump
  stopped, 4 banned (ban also blocks reading), 8 late start; joins 18–29 Oct (crypto) and
  28 Oct – 10 Nov (conspiracy); 6.6 retitled "Impersonators Write Minutes after Joining".
  Also: abstract number, 6.4 note on the 73-pair subset, Conclusion sentence on what is new.
- **Open:** "Use of AI tools" TODO in the credits (all three, last).
