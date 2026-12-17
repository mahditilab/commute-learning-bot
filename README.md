# Commute Learning bot

Posts one Persian message a day to the Telegram group [@Java_Talks_IR](https://t.me/Java_Talks_IR) (topic `18988`): fresh news about AI, Java and cloud, written so readers learn something without opening the links.

Slides: [mahditilab.github.io/commute-learning-bot](https://mahditilab.github.io/commute-learning-bot/) (source in `slides/`, published by `.github/workflows/pages.yml`).

## How it works

```mermaid
flowchart LR
  T["cron-job.org, 08:00 Tehran<br/>(GitHub schedules as backup)"] --> W["GitHub Actions<br/>daily.yml"]
  W --> F["Fetch feeds<br/>keep last 24h"]
  F --> L["One Claude call<br/>structured output"]
  L --> R["Repair in code"]
  R --> M["Render HTML"]
  M --> TG["Telegram<br/>sendMessage"]
```

1. **Trigger.** cron-job.org calls the GitHub API (`workflow_dispatch`, `mode=live`) at 08:00 Iran time. Two GitHub cron schedules (04:30 and 05:30 UTC) are a backup; a guard step skips them if a live post already succeeded today, because GitHub's own scheduler often starts hours late or not at all.
2. **Collect** (`fresh_candidates`). Reads every feed in `FEEDS` (RSS/Atom; Liara's blog has no feed and is read from its page data). Keeps only items from the last 24 hours, at most 2 per feed, deduplicates, and fetches each article's text (cut to 2,500 characters).
3. **Write** (`call_llm`). Sends all candidates to Claude (`claude-sonnet-5-5`) in **one** request, with a tool schema per section (`ai_items`, `java_items`, `cloud_items`, `takeaway`). The prompt holds the Persian style rules: formal register, explain instead of translating, names and product names in Latin letters.
4. **Repair** (`clean_items`). Fixes the model's typical mistakes in code: malformed JSON, missing candidate IDs, person names written in Persian letters, mixed-script words, sentences that talk about "the source" instead of the facts.
5. **Render and send** (`build_board`, `send`). Builds Telegram HTML (headline, summary, a "why it matters" line, link, Jalali date in the header), keeps it under 4,096 characters, and posts it.
6. **Fallback.** If the board can't be built, the bot posts a plain English digest of the same fresh items. If nothing is fresh, it posts nothing.

## Two rules

- **One LLM call per run.** `call_llm()` raises an error on a second call. Quality problems are fixed in the prompt or in code, never with retries.
- **Only news from the last 24 hours.** Feeds that give only a date count as fresh for yesterday and today. With nothing fresh, nothing is posted.

## Sources

| Section | Feeds |
|---|---|
| 🤖 AI and agents | AI Daily Brief, Simon Willison, Martin Fowler, Claude and GitHub YouTube channels |
| ☕ Java and Spring | Inside Java, Spring blog, Foojay, IntelliJ IDEA blog, InfoQ Java, Quarkus, LangChain4j and Spring AI releases, Baeldung |
| ☁️ Cloud | AWS News, Architecture and DevOps blogs, Azure blog, Java on Azure, Azure SDK, Google Cloud blog, GKE, Google Cloud release notes, ParsPack, Chabokan, Liara |

General-interest feeds (Simon Willison, Martin Fowler, GitHub YouTube) pass a topic filter first. All feeds live in `FEEDS` in `post.py`.

## Modes

| Mode | Effect |
|---|---|
| `dry-run` | Prints the prompt, the raw model output, token usage and the final message in the Actions log. Sends nothing. Default for manual runs. |
| `test` | Posts to the test channel [@daily_persian_tech_news](https://t.me/daily_persian_tech_news). |
| `live` | Posts to the group. Used by every scheduled run. |

## Setup

1. Create a Telegram bot with [@BotFather](https://t.me/BotFather); make it an admin of the group and the test channel.
2. Add two repository secrets: `TELEGRAM_BOT_TOKEN` and `LLM_API_KEY` (Anthropic API key).
3. On cron-job.org, create a daily job (`0 8 * * *`, Asia/Tehran) that sends `POST https://api.github.com/repos/mahditilab/commute-learning-bot/actions/workflows/daily.yml/dispatches` with a fine-grained GitHub token (this repository only, Actions read/write) and the body `{"ref":"main","inputs":{"mode":"live"}}`.

## Run and test

```bash
gh workflow run daily.yml --raw-field mode=dry-run   # or mode=test / mode=live
python test_post.py                                  # offline checks for the repair code
```

## Files

- `post.py`: the whole bot (fetch, LLM call, repair, render, send). Only dependency: `requests`.
- `.github/workflows/daily.yml`: schedules, manual trigger, guard against double posts.
- `test_post.py`: regression checks for malformed model output and the text repairs.
- `CLAUDE.md`: detailed notes and history for future Claude sessions.

## Cost

About 16,000 input and 6,000-8,000 output tokens per post on Sonnet 5.5: roughly $0.10 per post, about $3 a month (measured in October 2026).

## When something goes wrong

- **No post:** check the Actions run list, cron-job.org's failure emails, and whether the GitHub token expired.
- **English message instead of Persian:** the board failed; the run log prints the raw model output.
- **`feed failed` in the log:** some sites block GitHub's servers from time to time (JetBrains, Liara, Chabokan, ParsPack). The run continues without them.
