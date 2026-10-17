# commute-learning-bot: project notes for future sessions

Repo: https://github.com/mahditilab/commute-learning-bot (private, owner `mahditilab`, default branch `main`, solo repo: commits go straight to `main`).

## HARD RULE (set by the user, 2026-10-17): exactly ONE LLM call per run
Everything the LLM does (AI items, Java items, takeaway, Persian wording, names) must happen in a SINGLE call. No retries, no second pass, no "fix-up" call, no per-section calls. If the single call is incomplete or flawed, repair it deterministically in code, or fall back to the English digest (which makes no LLM call). `call_llm()` in `post.py` enforces this: a second call raises `RuntimeError`. Do not remove that guard and do not add LLM calls. If quality needs improving, change the prompt, the schema, or the deterministic repair code.

## What it does
A GitHub Actions cron job posts ONE Persian-language news message per day to Telegram. Readers are Iranian developers who read it on their commute and will NOT open the links, so the text itself must teach something.

- Sources: newest episode of https://aidailybrief.ai (AI) and the latest "Java Annotated Monthly" issue on the JetBrains blog (Java/Spring; the issue only lists titles+links, so each linked article is fetched).
- Output: 2-3 AI items + 3-4 Java items. Each item = bold headline, 2-3 sentence factual summary, a "why it matters" quote line, a link ("ادامه مطلب"). Dividers between articles, section headers, labeled takeaway at the end. Header has the Jalali (Persian) date.
- Language: Persian only, written by Claude (model `claude-haiku-5-5`, the cheapest; the user explicitly chose to keep Haiku, twice, over Sonnet).
- Schedule: `30 4 * * *` UTC = 08:00 Iran time (UTC+3:30, no DST), every day. GitHub cron can start 10-20 min late.

## Files
- `post.py`: everything (fetch, LLM, repair, format, send). Only dependency: `requests`.
- `.github/workflows/daily.yml`: cron + `workflow_dispatch` with input `mode`.
- `README.md`: setup for humans. This file: context for Claude.

## Modes (`MODE` env var, workflow input `mode`)
| mode | effect |
|---|---|
| `dry-run` | prints the full LLM prompt, the raw LLM response (tool input JSON), input/output/total tokens, then the final message, in the Actions log; sends nothing (default for manual runs and local runs). test/live runs print only the final message. |
| `test` | posts to the channel `@daily_persian_tech_news` |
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
1. `get_ai_brief()`: homepage -> newest `/e/YYYY-MM-DD` link -> episode page (og:title, meta description, ~3.5k chars of body text). aidailybrief.ai has NO RSS feed.
2. `java_articles(day, 8)`: JetBrains feed `.../idea/tag/java-annotated/feed/` -> sections "Java News" and "Java Tutorials" -> single-link `<li>` items -> fetch each article; keep those with a meta description of 80+ chars; start offset rotates by `date.toordinal()` so days differ.
3. ONE `call_llm()` with a forced tool call (`publish_board`): schema has three required parts `ai_items` (2-3), `java_items` (3-4), `takeaway`, so output is structured and no JSON parsing is needed. All candidates (AI episode first, then Java articles) go into this one prompt (~10k input tokens).
4. Deterministic repair of the model output (no LLM):
   - `restore_names()`: Haiku often writes person names in Persian letters (چمث پالیهاپیتیا). The code compares consonant skeletons (`skeleton()`: Persian and Latin letters mapped to a common reduced form) and swaps the Persian spelling for the Latin name the model wrote elsewhere in the same output. Also handles a lone first/last name, and collapses a doubled Latin word ("Java Java Next"). `PERSIAN` must stay letters only: it once included the Arabic semicolon ؛ and caused a false name match. Tested offline on real bad outputs.
   - `drop_flagged()`: first cuts adverbial source phrases out of the sentence (`SOURCE_PHRASE`: "در این گفتار", "به گفته منبع،" ...) so the sentence and its subject (e.g. a person's name) survive; then deletes any sentence still matching `FORBIDDEN` (the source as subject: "این گزارش ... مرور می‌کند", "نویسنده", "منبع", "متن همچنین/استدلال می‌کند ...", "این خلاصه"; but not "منبع‌باز"/"متن‌باز" = open source, and not "متن یادداشت" = a message's text); fixes "جاوادوک" -> "JavaDoc". An item whose headline/summary becomes empty is dropped. (Whole-sentence deletion alone had removed the only sentence naming the speaker and left an orphan "او".)
   - URLs must come from the candidate list; one Java item per URL.
   - Takeaway falls back to `DEFAULT_TAKEAWAY` if empty. If fewer than 1 AI or 2 Java items survive, raise -> English digest fallback.
5. `build_board()` renders HTML (Telegram `parse_mode=HTML`), drops trailing items if over 4096 visible chars, `send()` posts with link previews disabled.
6. If anything raises in the board path, `main` falls back to `build_message()`: a plain English digest (title + meta description + link). "Board failed" in the log means this happened.

## Persian / RTL rules (hard-won, keep them)
- Telegram picks text direction from the first strong character, so EVERY headline/summary/why/takeaway must start with a Persian word. `rtl()` prefixes U+200F as a safety net when the model slips (e.g. a headline that begins with a Latin person name).
- One polite formal register (no colloquial "داره", no "کن" endings). Latin letters only for product/company/library/language names and people's names. Abbreviations get spelled out in Persian first, e.g. "مالکیت فکری (IP)" (a bare "IP" reads as IP address to developers). A small glossary lives in `BOARD_PROMPT`.
- Jalali date is computed in `jalali()`/`fa_date()` (stdlib only; 2026-10-17 = Saturday 25 Mehr 1405).

## Token use / cost
One call: roughly 10k input and 2.5-3.5k output tokens per day on Haiku (the earlier multi-call design with retries reached 22k in / 5.4k out in the worst case). Dry runs print usage.

## Gotchas
- The JetBrains blog sits behind an AWS WAF bot challenge (HTTP 202, empty body). It blocked the user's laptop after many requests but not GitHub runners. If the runner is ever blocked, the Java list is empty and the run falls back to the English digest.
- The user's `~/.claude/hooks/guard-destructive.sh` sometimes wrongly blocks Bash commands as "force push" (seen when `git push -q` was chained with other commands, and with the `-f` flag of `gh workflow run`). Never bypass it: run edit, `git commit && git push -q`, and `gh workflow run ... --raw-field` as separate commands.
- Model output is not deterministic; Haiku still occasionally writes an awkward phrase or a wrong attribution. Review dry-run output before `test`/`live`, and spot-check facts against the source pages.
- History of what did NOT work (do not retry): (a) one combined call with a flat `items` list and a `section` field: Haiku returned only the AI items and no takeaway; (b) a `person` schema field with code prefixing "Name: headline": the model still wrote the transliterated name in the headline, so names were duplicated; (c) prompt-only rules for names and forbidden phrases: ignored in 3/3 runs. The current design (required `ai_items`/`java_items`/`takeaway` arrays + deterministic repair) replaces the earlier multi-call design (per-section calls, retries, a headline-fix call), which the user rejected for cost and complexity.
- This repo was created from a Claude Code "scratch workspace" inside the user's home-directory git repo (nested `git init`). The GitHub repo is the source of truth; clone it to continue.
- Image support was built and then removed (Telegram caption limit is 1024 chars with a photo vs 4096 for text only; the user chose text-only).

## How the user likes to work
- Always show a dry-run first, show the actual output in chat, and wait for approval before `test` or `live`. Only post when explicitly told ("run test", "post now").
- Keep the cheapest model (Haiku); iterate on the prompt and code checks instead of upgrading the model.
- Short answers; show real output rather than describing it.

## Ideas not done
- Weekend runs repeat the latest AI Daily Brief episode (it publishes on weekdays); could skip the AI section on weekends.
- GitHub disables scheduled workflows after 60 days of repo inactivity; any push resets it.
