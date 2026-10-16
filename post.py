#!/usr/bin/env python3
import os
from datetime import date
import requests
import re
from html import escape, unescape

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = "@daily_persian_tech_news"

AI_BRIEF = "https://aidailybrief.ai"

JAVA_TOPICS = [
    "JDK 27 preview features",
    "Virtual threads & Project Loom",
    "Spring Boot 4 highlights",
    "Record patterns in Java",
    "GraalVM native image tips",
]

TAKEAWAYS = [
    "Pick one AI tool from today's brief and try it on a real task.",
    "Open the Java Annotated link — bookmark one article for this weekend.",
    "Refactor one method using records or sealed classes.",
    "Enable virtual threads in one service and measure the diff.",
    "Write one test that didn't exist yesterday.",
]


def get_ai_brief():
    try:
        home = requests.get(AI_BRIEF, timeout=15).text
        path = re.search(r'href="(/e/\d{4}-\d{2}-\d{2})"', home).group(1)
        link = AI_BRIEF + path
        page = requests.get(link, timeout=15).text
        title = unescape(re.search(r'property="og:title" content="([^"]*)"', page).group(1))
        return title, link
    except (requests.RequestException, AttributeError):
        return "Latest edition", AI_BRIEF


def build_message(today: date) -> str:
    ai_title, ai_link = get_ai_brief()
    idx = today.weekday()  # 0=Mon … 4=Fri
    java_topic = JAVA_TOPICS[idx % len(JAVA_TOPICS)]
    takeaway = TAKEAWAYS[idx % len(TAKEAWAYS)]

    return (
        f"🚌 <b>Commute Learning · {today.strftime('%a, %d %b')}</b>\n\n"
        f"🎧 <b>AI in Dev:</b> {escape(ai_title)}\n{ai_link}\n\n"
        f"☕ <b>Java &amp; Spring:</b> {java_topic}\n"
        f"https://blog.jetbrains.com/idea/tag/java-annotated/\n\n"
        f"✅ {takeaway}"
    )


def send(text: str) -> None:
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    r = requests.post(url, data={"chat_id": CHAT_ID, "parse_mode": "HTML", "text": text}, timeout=15)
    r.raise_for_status()


def main():
    text = build_message(date.today())
    send(text)
    print("Posted.")


if __name__ == "__main__":
    main()
