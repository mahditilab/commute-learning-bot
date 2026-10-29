# commute-learning-bot: project notes for future sessions

Repo: https://github.com/mahditilab/commute-learning-bot (private, owner `mahditilab`, default branch `main`, solo repo: commits go straight to `main`).

## HARD RULE (set by the user, 2026-10-17): exactly ONE LLM call per run
Everything the LLM does (AI items, Java items, takeaway, Persian wording, names) must happen in a SINGLE call. No retries, no second pass, no "fix-up" call, no per-section calls. If the single call is incomplete or flawed, repair it deterministically in code, or fall back to the English digest (which makes no LLM call). `call_llm()` in `post.py` enforces this: a second call raises `RuntimeError`. Do not remove that guard and do not add LLM calls. If quality needs improving, change the prompt, the schema, or the deterministic repair code.

## RULE (set by the user, 2026-10-18): all news must be from the last 24 hours
`FRESH_HOURS = 24` in `post.py`. Every item given to the LLM must have been published within the last 24 hours (`is_fresh()`). Feeds with only a date (time 00:00:00) can't be more precise than the day, so such an item counts as fresh when its date is the cutoff date or later (in practice: yesterday or today, UTC; that can be up to ~48h old). If NOTHING is fresh the run posts nothing (an old-news fallback would break the rule); if only one section (AI or Java) has fresh news, the message contains only that section, and the prompt and tool schema are built for just those sections.

## What it does
A GitHub Actions cron job posts ONE Persian-language news message per day to Telegram. Readers are Iranian developers who read it on their commute and will NOT open the links, so the text itself must teach something.

- Sources (fresh items only), all configured in `FEEDS` (section, name, url) in `post.py`: **AI section** ("هوش مصنوعی و عامل‌ها"): newest AI Daily Brief episode (weekdays only, date from the `/e/YYYY-MM-DD` URL), Simon Willison and Martin Fowler feeds (agentic-coding tips, AI-assisted/spec-driven development; not Java-specific), and the YouTube channels @claude and @GitHub (added 2026-10-21 via their RSS feeds `youtube.com/feeds/videos.xml?channel_id=UCV03SRZXJEz-hchIAogeJOg` and `...UC7c3Kb6jYCRj4JOHHZTxKsQ`; channel IDs come from the channel page's `externalId`). Only the video DESCRIPTION is available (no transcript), so the prompt tells the model to say it is a video and not to claim anything beyond the description; `clean_items()` enforces it in code: a YouTube item whose HEADLINE lacks "ویدیو" gets the prefix "ویدیو: " (checking the summary too let the model satisfy the rule with a meta sentence like "این یک ویدیو است و توضیح آن فقط همین موارد را می‌گوید", which `FORBIDDEN` now deletes). Shorts and long videos with the same title are deduped; the GitHub channel is topic-filtered (it posts things like "What's in your tech bag?"). **Cloud section** ("رایانش ابری", added 2026-10-19): AWS News Blog, AWS Architecture and DevOps blogs, Azure Blog, Java on Azure, Azure SDK Blog, Google Cloud Blog (capped at 1), GCP Containers & Kubernetes, Google Cloud release notes, plus the Iranian providers ParsPack and Chabokan (RSS) and Liara (no feed: `liara_items()` reads the JSON-LD `blogPost` list on liara.ir/blog; dates carry the +03:30 offset). Those three are Persian already, so the LLM restates them rather than translating. **Java section** ("جاوا و Spring"): Inside Java, Spring blog, Foojay, IntelliJ IDEA blog, InfoQ Java, Quarkus, LangChain4j releases, Spring AI releases, Baeldung. "Java Annotated Monthly" was dropped: it only links last month's articles, so it can never satisfy the 24h rule.
- Output: up to 3 AI + 4 Java + 3 cloud items (`SECTIONS` in `post.py` defines key, tool field, max items, header) (fewer or none when little is fresh; weekends are thin). Each item = bold headline, 2-3 sentence factual summary, a "why it matters" quote line, a link ("ادامه مطلب"). Dividers between articles, section headers, labeled takeaway at the end. Header has the Jalali (Persian) date.
- Language: Persian only, written by Claude (model `claude-haiku-5-5`, the cheapest; the user explicitly chose to keep Haiku, twice, over Sonnet).
- Schedule: `30 4 * * *` UTC = 08:00 Iran time (UTC+3:30, no DST), every day. GitHub cron can start 10-20 min late.

## Files
- `post.py`: everything (fetch, LLM, repair, format, send). Only dependency: `requests`.
- `.github/workflows/daily.yml`: cron + `workflow_dispatch` with input `mode`.
- `test_post.py`: offline regression checks for malformed model output.
- `README.md`: setup for humans. This file: context for Claude.

## Modes (`MODE` env var, workflow input `mode`)
| mode | effect |
|---|---|
| `dry-run` | prints the full LLM prompt, the raw LLM response (tool input JSON), input/output/total tokens, then the final message, in the Actions log; sends nothing (default for manual runs and local runs). test/live runs print only the final message. |
| `test` | posts to the channel `@daily_persian_tech_news` |
| (input `model`) | optional, manual runs only: overrides `LLM_MODEL` (e.g. `claude-sonnet-5-5`) for a side-by-side comparison; empty = `claude-haiku-5-5`. The schedule never sets it. |
| `live` | posts to group `@Java_Talks_IR`, topic (message_thread_id) `18988`. The cron always runs `live`. |

Secrets (repo secrets, never print them): `TELEGRAM_BOT_TOKEN` (the bot is admin in the channel and a member of the group) and `LLM_API_KEY` (Anthropic API key; the account needed credits added once).

Commands (use `--raw-field`, not `-f`, see Gotchas):
```bash
gh workflow run daily.yml --repo mahditilab/commute-learning-bot --raw-field mode=dry-run
ID=$(gh run list --repo mahditilab/commute-learning-bot --limit 1 --json databaseId -q '.[0].databaseId')
gh run watch $ID --repo mahditilab/commute-learning-bot
gh run view $ID --repo mahditilab/commute-learning-bot --log | sed -n '/MODE: dry-run/,/Post job cleanup/p'
```

## How the pipeline works (post.py)
1. `get_ai_brief(now)`: homepage -> newest `/e/YYYY-MM-DD` link -> skipped unless fresh -> episode page (og:title, meta description, ~3.5k chars of body text). aidailybrief.ai has NO RSS feed.
2. `fresh_candidates(now)`: AI episode first, then every feed in `FEEDS` (sites without a feed use `READERS`, currently only Liara; `PER_FEED_CAP` lowers the cap for noisy feeds; `SUMMARY_ONLY` link patterns such as GitHub releases and GCP release notes use the feed text instead of fetching the page) (`feed_items()` parses RSS/Atom): keeps fresh items, at most `PER_FEED_MAX`=2 per feed, newest first, capped by `MAX_CANDIDATES` (ai 5, java 8), deduped by URL; fetches each article for its text (GitHub release feeds use the feed's release notes instead of the page). Logs `source: N fresh of M items` per feed.
3. ONE `call_llm()` with a forced tool call (`publish_board`): schema has three required parts `ai_items` (2-3), `java_items` (3-4), `takeaway`, so output is structured and no JSON parsing is needed. The tool schema (`board_tool()`) and the prompt tasks are built only for sections that have fresh candidates. All candidates (AI episode first, then Java articles, each tagged SECTION/SOURCE/PUBLISHED) go into this one prompt (~10k input tokens). If nothing at all is fresh, `main` prints "No fresh news" and exits without posting.
4. Deterministic repair of the model output (no LLM):
   - `restore_names()`: Haiku often writes person names in Persian letters (چمث پالیهاپیتیا). Since 2026-10-29 it matches WORD BY WORD (`part_matches()`: each Persian word against the corresponding name part, same first consonant, skeleton ratio >= 0.75). The earlier version compared a whole window as one skeleton at 0.8, and the live post of 2026-10-29 had "کرده است"/"رسیده است" (krdhst/rsdhst) replaced by "Red Hat" (rdht) three times. Trade-off: "جمت پالیهاپیتیا" and one-syllable parts such as "جاوا" are no longer repaired. The code compares consonant skeletons (`skeleton()`: Persian and Latin letters mapped to a common reduced form) and swaps the Persian spelling for the Latin name the model wrote elsewhere in the same output. Also handles a lone first/last name ONLY when the word is mixed-script like "چمath" (applying it to plain Persian words turned "مثل" = "such as" into "Metal", because both reduce to the skeleton "mtl" once "Apple Metal" was in the name list), and collapses a doubled Latin word ("Java Java Next"). `PERSIAN` must stay letters only: it once included the Arabic semicolon ؛ and caused a false name match. Tested offline on real bad outputs.
   - `fix_script()`: repairs a Persian letter glued in front of a Latin word: it restores the full word when it occurs in the sources ("تلemetry" -> "telemetry"; plain removal had produced "emetry"), else drops the stray letters ("اaugust" -> "august") and turns English month names next to a number into Persian months (August -> اوت).
   - `drop_flagged()`: first cuts adverbial source phrases out of the sentence (`SOURCE_PHRASE`: "در این گفتار", "به گفته منبع،" ...) so the sentence and its subject (e.g. a person's name) survive; then deletes any sentence still matching `FORBIDDEN` (the source as subject: "این گزارش ... مرور می‌کند", "نویسنده"/"نویسندگان", "متن خبر", "این خبر", "این پست", "منبع", "متن همچنین/استدلال می‌کند ...", "این خلاصه"; but not "منبع‌باز"/"متن‌باز" = open source, and not "متن یادداشت" = a message's text); fixes "جاوادوک" -> "JavaDoc". An item whose headline/summary becomes empty is dropped. (Whole-sentence deletion alone had removed the only sentence naming the speaker and left an orphan "او".)
   - Items are linked to sources by a numeric `candidate` ID (first field of each item; candidates are numbered `ID: n` in the prompt), never by a URL the model has to copy. ROOT CAUSE of the intermittent "kept ai=0 java=0 -> English digest" failure: the model sometimes omitted the last field (`url`) from every item although the schema marked it required (tool-schema `required` is not enforced). `resolve_candidate()` now recovers: valid ID wins, otherwise the candidate of that section sharing the most Latin words with the item (unused one first for Java). One item per candidate in BOTH sections (`clean_items(..., unique=True)`), except the AI Daily Brief episode, which covers several stories and may yield several items (the model once padded a single Simon Willison post into two items).
   - Takeaway falls back to `DEFAULT_TAKEAWAY` if empty. If no item survives, raise -> English digest fallback (built from the same fresh candidates, still no LLM).
5. `build_board()` renders HTML (Telegram `parse_mode=HTML`), shrinks the section with the most items (last item first, ties go to the later section) while the message exceeds 4096 visible chars, `send()` posts with link previews disabled.
6. If anything raises in the board path, `main` falls back to `build_message()`: a plain English digest of the fresh candidates (title + meta description + link). "Board failed" in the log means this happened.

## Persian / RTL rules (hard-won, keep them)
- Telegram picks text direction from the first strong character, so EVERY headline/summary/why/takeaway must start with a Persian word. `rtl()` prefixes U+200F as a safety net when the model slips (e.g. a headline that begins with a Latin person name).
- One polite formal register (no colloquial "داره", no "کن" endings). Latin letters only for product/company/library/language names and people's names. Abbreviations get spelled out in Persian first, e.g. "مالکیت فکری (IP)" (a bare "IP" reads as IP address to developers). A small glossary lives in `BOARD_PROMPT`.
- "Explain, don't translate" (2026-10-29): Haiku coined literal Persian compounds for jargon ("جهان‌ساز", "جهان‌های قابل تغییر" for a world model) and wrote "با دستور متنی جهان را تغییر دهد". The prompt now forbids coining Persian compounds for English terms (keep the term in Latin and explain it) and carries one bad/good example. `fix_script()` turns a standalone "بۀ" into "به".
- Jalali date is computed in `jalali()`/`fa_date()` (stdlib only; 2026-10-17 = Saturday 25 Mehr 1405).

## Token use / cost
One call: with 3 sections and ~15 candidates the prompt was 52k chars / 21k input tokens before `BODY_MAX` (2500) and `MAX_CANDIDATES` (ai 4, java 6, cloud 6) were reduced; earlier 2-section runs used roughly 10k input and 2.5-3.5k output tokens per day on Haiku (the earlier multi-call design with retries reached 22k in / 5.4k out in the worst case). Dry runs print usage.

## Gotchas
- The JetBrains blog sits behind an AWS WAF bot challenge (HTTP 202, empty body) for some IPs (it blocked the user's laptop after many requests, not GitHub runners). A failing feed is skipped and logged (`feed failed`); the other feeds still run.
- The user's `~/.claude/hooks/guard-destructive.sh` sometimes wrongly blocks Bash commands as "force push" (seen when `git push -q` was chained with other commands, and with the `-f` flag of `gh workflow run`). Never bypass it: run edit, `git commit && git push -q`, and `gh workflow run ... --raw-field` as separate commands.
- 2026-10-23 incident (scheduled live run posted the English fallback): the model returned an item list as a JSON *string* (or elements as JSON strings), and `i.get(...)` on a character raised `'str' object has no attribute 'get'`. Reproduced offline with a fake `call_llm`. CONFIRMED ROOT CAUSE (reproduced in a dry run the same day): the model wrote the whole `java_items` array as TEXT and left inner double quotes unescaped (`@Value("#{jobParameters['x']}")`), so `json.loads` failed at that character. Fix: `as_items()` normalises every section (parses JSON strings; if that fails `lenient_items()` cuts the text apart by the `candidate/headline/summary/why` field markers, which recovered all 4 items from the real string; skips non-dicts; logs a `note:` line). Regression test: `python test_post.py` (no network, no LLM). Live/test runs print only the final message, so a failure used to leave no trace of the raw output: `main` now prints the raw LLM output (truncated to 2500 chars) whenever the board fails. `get()` retries once after 2s (network only, never the LLM). Feed failures now log the reason (`feed failed (HTTPError: 429 ...)`): the Claude and GitHub YouTube feeds failed that morning with an unknown HTTP status after working on 2026-10-21.
- Model output is not deterministic; Haiku still occasionally writes an awkward phrase or a wrong attribution. Review dry-run output before `test`/`live`, and spot-check facts against the source pages.
- History of what did NOT work (do not retry): (a) one combined call with a flat `items` list and a `section` field: Haiku returned only the AI items and no takeaway; (b) a `person` schema field with code prefixing "Name: headline": the model still wrote the transliterated name in the headline, so names were duplicated; (c) prompt-only rules for names and forbidden phrases: ignored in 3/3 runs. The current design (required `ai_items`/`java_items`/`takeaway` arrays + deterministic repair) replaces the earlier multi-call design (per-section calls, retries, a headline-fix call), which the user rejected for cost and complexity.
- This repo was created from a Claude Code "scratch workspace" inside the user's home-directory git repo (nested `git init`). The GitHub repo is the source of truth; clone it to continue.
- Image support was built and then removed (Telegram caption limit is 1024 chars with a photo vs 4096 for text only; the user chose text-only).

## How the user likes to work
- Always show a dry-run first, show the actual output in chat, and wait for approval before `test` or `live`. Only post when explicitly told ("run test", "post now").
- Keep the cheapest model (Haiku); iterate on the prompt and code checks instead of upgrading the model.
- Short answers; show real output rather than describing it.

## Topic filter (general-interest feeds only)
`TOPIC_FILTERED = {Simon Willison, Martin Fowler}`: a post passes only if its TITLE contains a term from `TOPIC_TERMS` or two different terms appear in the title plus the first 500 chars of its summary (a single term in the summary is not enough: that let a tiny-tool post through on the word "prompts"). Terms come from `TOPIC_TERMS` (whole word, case-insensitive, optional plural; AI/LLM/agents/Claude/MCP, Java/Spring/Rust/JavaScript..., architecture, testing, DevOps/cloud, data, security, performance/tooling) or an acronym from `TOPIC_ACRONYMS` (case-sensitive: AI, LLM, API, JIT, SQL, ...). "Go" and "CI" were deliberately left out (match ordinary words). The dry-run log prints, per general-feed post, `on topic via '<term>'` or `off topic` (`topic_match()`), so weak generic terms can be spotted and removed. 'release' was already removed (it let every "Release: <tiny tool>" post through); candidates to check next: 'memory', 'cloud', 'cache', 'streaming'. The list is broad on purpose (the user asked for all development topics), so some off-topic posts can still pass, e.g. a JavaScript trick. Java feeds and AI Daily Brief are not filtered.

## Iranian providers: what was checked (2026-10-19)
- **ArvanCloud blog is NOT usable**: from outside Iran, `/blog/fa/` and every post return a "Transferring to the website..." shell (a script picks the page by visitor timezone), so the runner never gets article text. Its sitemap works but only lists URLs and lastmod (newest 2026-10-06). Also EU-sanctioned (2022) and US Treasury designations; the user chose to skip it.
- From the GitHub-hosted runner, Liara and Chabokan fail with `ConnectionError` (they respond from the user's laptop; likely IP-range blocking of US cloud ranges), while ParsPack works. They only contribute when reachable (`feed failed` is logged and the run continues). A self-hosted runner outside the US would fix it.
- Liara, ParsPack, Chabokan are included. Hamravesh has a working feed (`hamravesh.com/blog/feed`, last post 2026-10-10) but was not requested. Darkube and Liara's `/blog/feed` paths did not respond.
- `get()` decodes pages as UTF-8 itself: `requests` assumes Latin-1 when a page declares no charset (liara.ir), which garbled Persian.

## YouTube notes
The channel feeds (`videos.xml?channel_id=UC...`) return 404 from GitHub runners on some days (2026-10-23) although they work from a laptop; the uploads-playlist feeds (`videos.xml?playlist_id=UU...`, same videos, `UU` + channel id minus `UC`) work from the runner, so those are used. Feeds respond from the laptop and the runner; entries carry `<published>` with time and `<media:description>` (400-1300 chars). `feed_items()` reads `media:description`; `SUMMARY_ONLY` contains `youtube.com/` so video pages are never fetched. Env note for local tests: the scratchpad venv was recreated as `venv2` (the old one lost its packages).

## Removed feeds
- AWS What's New (removed 2026-10-29): mostly routine notices (patch support, regions, versions) of little use to Java developers; real AWS launches also appear in the AWS News Blog.

## Feed notes
Verified 2026-10-18 (all respond; Inside Java/Spring/Foojay/Quarkus/nipafx give date-only stamps, the rest give times). Not used: nipafx.dev/feed.xml (good Java deep dives, ~1 post/week), javacodegeeks.com/feed, reddit.com/r/java/.rss (noisy), Helidon and JetBrains AI blogs. 404 at the URLs tried: micronaut.io/feed/, anthropic.com/engineering/rss.xml. Release feeds (LangChain4j, Spring AI) rarely have anything in a 24h window.

## Ideas not done
- Weekend runs repeat the latest AI Daily Brief episode (it publishes on weekdays); could skip the AI section on weekends.
- GitHub disables scheduled workflows after 60 days of repo inactivity; any push resets it.
