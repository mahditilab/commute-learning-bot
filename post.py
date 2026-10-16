#!/usr/bin/env python3
import json
import os
import re
from datetime import date
from html import escape, unescape

import requests

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = "@Java_talks_ir"
TOPIC_ID = 18988

AI_BRIEF = "https://aidailybrief.ai"
JAM_FEED = "https://blog.jetbrains.com/idea/tag/java-annotated/feed/"
JAM_SECTIONS = ("Java News", "Java Tutorials")
ABSTRACT_MIN = 80
ABSTRACT_MAX = 380

TAKEAWAYS = [
    "Pick one AI tool from today's brief and try it on a real task.",
    "Bookmark one Java article from this week for the weekend.",
    "Refactor one method using records or sealed classes.",
    "Enable virtual threads in one service and measure the diff.",
    "Write one test that didn't exist yesterday.",
]


def get(url):
    r = requests.get(url, timeout=15, headers={"User-Agent": "commute-learning-bot"})
    r.raise_for_status()
    return r.text


def meta_description(page):
    m = re.search(r'<meta[^>]+(?:property="og:description"|name="description")[^>]+content="([^"]*)"', page)
    return unescape(m.group(1)).strip() if m else ""


def shorten(text, n=ABSTRACT_MAX):
    if len(text) <= n:
        return text
    return text[:n].rsplit(" ", 1)[0].rstrip(",;:-") + "…"


def get_ai_brief():
    try:
        path = re.search(r'href="(/e/\d{4}-\d{2}-\d{2})"', get(AI_BRIEF)).group(1)
        link = AI_BRIEF + path
        page = get(link)
        title = unescape(re.search(r'property="og:title" content="([^"]*)"', page).group(1))
        return title, shorten(meta_description(page)), link
    except (requests.RequestException, AttributeError):
        return "Latest edition", "", AI_BRIEF


def get_java(day):
    """Rotate through the articles listed in the latest Java Annotated Monthly."""
    try:
        xml = get(JAM_FEED)
        item = xml.split("<item>")[1]
        issue_link = re.search(r"<link>(.*?)</link>", item).group(1)
        body = re.search(r"<content:encoded><!\[CDATA\[(.*?)\]\]>", item, re.S).group(1)
        pool = []
        for section in body.split("<h2")[1:]:
            if re.sub(r"^[^>]*>", "", section).startswith(JAM_SECTIONS):
                pool += re.findall(r'<li><a href="(http[^"]+)"[^>]*>(.*?)</a></li>', section)
        for i in range(len(pool)):
            url, title = pool[(day + i) % len(pool)]
            url = unescape(url).split("?utm_")[0]
            try:
                abstract = shorten(meta_description(get(url)))
            except requests.RequestException:
                continue
            if len(abstract) >= ABSTRACT_MIN:
                return unescape(re.sub("<[^>]+>", "", title)), abstract, url
        return "Java Annotated Monthly", "", issue_link
    except (requests.RequestException, AttributeError, IndexError):
        return "Java Annotated Monthly", "", "https://blog.jetbrains.com/idea/tag/java-annotated/"


def entry(emoji, label, title, abstract, link):
    body = f"{emoji} <b>{label}:</b> {escape(title, quote=False)}\n"
    if abstract:
        body += f"{escape(abstract, quote=False)}\n"
    return body + escape(link, quote=False)


def build_message(today):
    day = today.toordinal()
    return (
        f"🚌 <b>Commute Learning · {today.strftime('%a, %d %b')}</b>\n\n"
        + entry("🎧", "AI in Dev", *get_ai_brief())
        + "\n\n"
        + entry("☕", "Java &amp; Spring", *get_java(day))
        + f"\n\n✅ {TAKEAWAYS[day % len(TAKEAWAYS)]}"
    )


def send(text):
    r = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={
            "chat_id": CHAT_ID,
            "message_thread_id": TOPIC_ID,
            "parse_mode": "HTML",
            "text": text,
            "link_preview_options": json.dumps({"is_disabled": True}),
        },
        timeout=15,
    )
    r.raise_for_status()


if __name__ == "__main__":
    message = build_message(date.today())
    if os.environ.get("DRY_RUN"):
        print(message)
    else:
        send(message)
        print("Posted.")
