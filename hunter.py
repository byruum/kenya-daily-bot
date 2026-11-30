import requests
import random
import xml.etree.ElementTree as ET
import os
import re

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

def get_trends():
    urls = [
        "https://news.google.com/rss/search?q=Kenya&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss?hl=en-KE&gl=KE&ceid=KE:en",
    ]
    headers = {"User-Agent": "Mozilla/5.0"}
    for url in urls:
        try:
            r = requests.get(url, timeout=15, headers=headers)
            print(f"Trying {url} -> {r.status_code} len={len(r.content)}")
            if r.status_code != 200 or len(r.content) < 100:
                continue
            root = ET.fromstring(r.content)
            trends = []
            for item in root.findall(".//item")[:10]:
                title = item.find("title").text if item.find("title") is not None else ""
                clean = title.split(" - ")[0].strip()
                if clean and len(clean) > 10 and clean not in trends:
                    trends.append(clean)
            if trends:
                return trends[:5]
        except Exception as e:
            print(f"Source failed {url}: {e}")
            continue
    return []

def make_serious_caption(trend):
    # Clean headline
    clean = trend.strip()
    
    # Detect topic from headline so caption is ON-TOPIC, not generic
    low = clean.lower()
    
    if "sifuna" in low or "senator" in low or "mp " in low or "governor" in low or "election" in low or "president" in low or "parliament" in low:
        context = "This development has reignited debate in Kenya's political space, with supporters and critics weighing in on what it means for leadership and the 2027 political landscape."
        question = "Do you think this move strengthens or weakens his political standing?"
    elif "economy" in low or "tax" in low or "shilling" in low or "fuel" in low or "price" in low or "ksh" in low or "budget" in low or "business" in low:
        context = "This has direct implications for the cost of living, businesses, and households across Kenya, at a time when many Kenyans are already feeling economic pressure."
        question = "How will this affect ordinary Kenyans in your view?"
    elif "school" in low or "exam" in low or "kcse" in low or "university" in low or "student" in low or "education" in low:
        context = "The education sector remains central to Kenya's future, and developments like this affect students, parents, and teachers countrywide."
        question = "What should the government prioritize for students right now?"
    elif "court" in low or "judge" in low or "case" in low or "sued" in low or "law" in low:
        context = "The legal implications of this case are being closely watched, as the outcome could set a precedent for similar matters in Kenya."
        question = "Do you think the courts will handle this fairly?"
    elif "football" in low or "harambee" in low or "gor mahia" in low or "afc" in low or "sport" in low or "athlete" in low:
        context = "Kenyan sports continues to draw national attention, with fans closely following developments on and off the field."
        question = "What does this mean for Kenyan sports going forward?"
    else:
        context = "This is a developing story in Kenya, with more details still emerging about what happened and what it means for those affected."
        question = "What is your take on this development?"
    
    caption = f"{clean}\n\n"
    caption += f"{context}\n\n"
    caption += "We are following this story closely and will share verified updates as they come in.\n\n"
    caption += f"{question} Share your view in the comments — respectfully.\n\n"
    caption += "#KenyaDaily #KDaily #KenyaNews"
    return caption

def check_and_post_trend():
    if not PAGE_ID or not PAGE_TOKEN:
        print("ERROR: FB_PAGE_ID or FB_PAGE_TOKEN missing")
        return

    posted = get_posted()
    trends = get_trends()
    print(f"Trends found: {trends}")

    if not trends:
        print("No trends found, will try again next run")
        return

    for trend in trends:
        if trend in posted:
            print(f"Already posted, skipping: {trend}")
            continue
        low = trend.lower()
        if any(w in low for w in BLOCK_WORDS):
            print(f"Blocked: {trend}")
            continue
        
        # NEW: Serious, on-topic caption - NOT generic
        caption = make_serious_caption(trend)
        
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
