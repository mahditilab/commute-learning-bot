# Commute Learning bot

Posts a short daily digest to the Telegram group [@Java_talks_ir](https://t.me/Java_talks_ir), topic `18988`:

- AI in Dev: newest [AI Daily Brief](https://aidailybrief.ai) episode (title + abstract + link)
- Java & Spring: one article per day from the latest [Java Annotated Monthly](https://blog.jetbrains.com/idea/tag/java-annotated/) (title + abstract + link)
- A one-line "take away one thing" prompt

Message language: English.

## Setup

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.
2. Add the bot to the group (admin if the topic is restricted) so it can post in the topic.
3. Add the token as a repo secret named `TELEGRAM_BOT_TOKEN` (Settings > Secrets and variables > Actions).

The token is only ever read from the environment, never hardcoded.

## Test

Actions tab > "Daily Telegram Post" > Run workflow (`workflow_dispatch`). Pick a **mode**: `dry-run` (print in the log only, default), `test` (posts to the channel [@daily_persian_tech_news](https://t.me/daily_persian_tech_news)) or `live` (the group). The daily schedule always runs `live`. Or:

```bash
gh workflow run daily.yml --raw-field mode=test && gh run watch
```

Local run:

```bash
pip install requests
python post.py   # dry-run by default; MODE=test or MODE=live plus TELEGRAM_BOT_TOKEN to post
```

## Schedule

Cron `30 4 * * *` (daily 04:30 UTC = 08:00 Iran time). Edit `.github/workflows/daily.yml` to change. GitHub cron can run a few minutes late.

## Notes

- Abstracts are the pages' own meta descriptions (no LLM). Java picks need a description of 80+ characters; shorter ones are skipped.
- The JetBrains blog sits behind a bot challenge that blocks some IPs (it blocked my laptop, not GitHub's runners). If it ever blocks the runner, the Java entry falls back to the issue link without an abstract.

## Customise

Targets for `live` and `test`: `TARGETS` at the top of `post.py`.


Edit `TAKEAWAYS` in `post.py`; they rotate by day.
