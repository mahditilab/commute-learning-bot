# Commute Learning bot

Posts a short weekday digest to the Telegram channel [@daily_persian_tech_news](https://t.me/daily_persian_tech_news):

- AI in Dev: newest [AI Daily Brief](https://aidailybrief.ai) episode (title + link)
- Java & Spring: rotating topic + [Java Annotated Monthly](https://blog.jetbrains.com/idea/tag/java-annotated/)
- A one-line "take away one thing" prompt

Message language: English.

## Setup

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.
2. Add the bot as an **admin** of the channel (permission: post messages).
3. Add the token as a repo secret named `TELEGRAM_BOT_TOKEN` (Settings > Secrets and variables > Actions).

The token is only ever read from the environment, never hardcoded.

## Test

Actions tab > "Daily Telegram Post" > Run workflow (`workflow_dispatch`), or:

```bash
gh workflow run daily.yml && gh run watch
```

Local run:

```bash
pip install requests
TELEGRAM_BOT_TOKEN=... python post.py
```

## Schedule

Cron `0 6 * * 1-5` (Mon–Fri 06:00 UTC). Edit `.github/workflows/daily.yml` to change. GitHub cron can run a few minutes late.

## Customise

Edit `JAVA_TOPICS` and `TAKEAWAYS` in `post.py`; they rotate by weekday.
