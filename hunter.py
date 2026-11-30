import requests
import random
import xml.etree.ElementTree as ET
import os

# FIXED: Use same secrets as your main bot.py
PAGE_ID = os.getenv("FB_PAGE_ID")
PAGE_TOKEN = os.getenv("FB_PAGE_TOKEN")

BLOCK_WORDS = ["raila", "ruto", "killed", "dead", "murder", "rigged", "protest", "arrested"]

def get_posted():
    try:
        with open("posted_trends.txt", "r") as f:
            return set(f.read().splitlines())
    except:
        return set()

def save_posted(title):
    with open("posted_trends.txt", "a") as f:
        f.write(title + "\n")

def check_and_post_trend():
    if not PAGE_ID or not PAGE_TOKEN:
        print("ERROR: FB_PAGE_ID or FB_PAGE_TOKEN missing")
        return

    posted = get_posted()
    url = "https://trends.google.com/trends/trendingsearches/daily/rss?geo=KE"
    try:
        r = requests.get(url, timeout=10)
        root = ET.fromstring(r.content)
        trends = [item.find("title").text for item in root.findall(".//item")][:5]
    except Exception as e:
        print(f"Trend error: {e}")
        return

    print(f"Trends found: {trends}")
    for trend in trends:
        if trend in posted:
            print(f"Already posted, skipping: {trend}")
            continue

        low = trend.lower()
        if any(w in low for w in BLOCK_WORDS):
            print(f"Blocked: {trend}")
            continue

        caption = random.choice([
            f"BREAKING: {trend}\n\nWhat just happened will SHOCK you...\n\nFull story in comments\n\n#KenyaDaily #KDaily",
            f"JUST IN: {trend}\n\nKenyans are talking about this RIGHT NOW...\n\nDo you agree? Comment below\n\n#KenyaDaily"
        ])

        fb = requests.post(
            f"https://graph.facebook.com/v19.0/{PAGE_ID}/feed",
            data={"message": caption, "access_token": PAGE_TOKEN}
        )
        print(f"Posted: {fb.json()}")
        if fb.status_code == 200:
            save_posted(trend)
            print(f"Posted: {trend}")
            break

if __name__ == "__main__":
    check_and_post_trend()
