# Commute Learning bot

Posts a short weekday digest to the Telegram channel [@daily_persian_tech_news](https://t.me/daily_persian_tech_news):

- AI in Dev: newest [AI Daily Brief](https://aidailybrief.ai) episode (title + abstract + link)
- Java & Spring: one article per day from the latest [Java Annotated Monthly](https://blog.jetbrains.com/idea/tag/java-annotated/) (title + abstract + link)
- A one-line "take away one thing" prompt

Message language: English.

## Setup

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.
2. Add the bot as an **admin** of the channel (permission: post messages).
3. Add the token as a repo secret named `TELEGRAM_BOT_TOKEN` (Settings > Secrets and variables > Actions).

The token is only ever read from the environment, never hardcoded.

## Test

Actions tab > "Daily Telegram Post" > Run workflow (`workflow_dispatch`). Tick **dry_run** to print the message in the log instead of posting. Or:

```bash
gh workflow run daily.yml --raw-field dry_run=true && gh run watch
```

Local run:

```bash
pip install requests
DRY_RUN=1 python post.py   # print only; drop DRY_RUN and set TELEGRAM_BOT_TOKEN to post
```

## Schedule

Cron `0 6 * * 1-5` (Mon–Fri 06:00 UTC). Edit `.github/workflows/daily.yml` to change. GitHub cron can run a few minutes late.

## Notes

- Abstracts are the pages' own meta descriptions (no LLM). Java picks need a description of 80+ characters; shorter ones are skipped.
- The JetBrains blog sits behind a bot challenge that blocks some IPs (it blocked my laptop, not GitHub's runners). If it ever blocks the runner, the Java entry falls back to the issue link without an abstract.

## Customise

Edit `TAKEAWAYS` in `post.py`; they rotate by day.
