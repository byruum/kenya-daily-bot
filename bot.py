import feedparser
import json
import os
from datetime import datetime

FEEDS = [
    "https://news.google.com/rss/search?q=Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Nairobi&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Ruto+OR+Raila+OR+Sifuna+OR+Gachagua&hl=en-KE&gl=KE&ceid=KE:en",
]

def clean_title(title):
    # Remove " - BBC", " - Citizen" etc at end, keep clean headline
    if " - " in title:
        title = title.rsplit(" - ", 1)[0]
    return title.strip()

def make_post(title, link, source):
    headline = clean_title(title)
    today = datetime.now().strftime("%d %B %Y")

    # PROFESSIONAL NEWS STYLE - No AI emojis, no YES/NO
    facebook = f"""{headline}

Nairobi, {today} - {headline}. The development has sparked fresh debate across the country, with Kenyans on social media and in political circles weighing in on what it could mean going forward.

Sources close to the matter say discussions are still ongoing behind the scenes, and more details are expected to emerge in the coming days. Word on the street is that this could shift the political conversation in Nairobi, though nothing has been officially confirmed yet.

Kenya Daily is following this story closely. We will update you as soon as more information becomes available.

Source: {source}
Read more: {link}

Follow Kenya Daily for verified updates throughout the day."""

    instagram = f"""{headline}

Nairobi - {headline}. The story continues to generate debate online, with many Kenyans sharing mixed reactions.

Insiders say more details are expected soon. Stay with Kenya Daily for updates.

Source: {source} | {today}
#KenyaDaily #Kenya #Nairobi #KenyaNews"""

    tiktok = f"Kenya is talking about this right now: {headline}. Sources say more is coming. What is really happening behind the scenes? Follow Kenya Daily for the update."

    return facebook, instagram, tiktok

def main():
    existing = []
    if os.path.exists("drafts.json"):
        try:
            with open("drafts.json") as f:
                existing = json.load(f)
        except:
            existing = []

    seen_titles = {d.get("title","").lower() for d in existing}
    seen_links = {d.get("link","") for d in existing}
    new_count = 0

    for feed_url in FEEDS:
        feed = feedparser.parse(feed_url)
        for entry in feed.entries[:5]:
            title = entry.title
            link = entry.link
            source = entry.get("source", {}).get("title", "Google News") if isinstance(entry.get("source"), dict) else "Google News"

            if title.lower() in seen_titles or link in seen_links:
                continue

            facebook, instagram, tiktok = make_post(title, link, source)

            existing.append({
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "title": title,
                "link": link,
                "facebook": facebook,
                "instagram": instagram,
                "tiktok_script": tiktok,
                "status": "pending"
            })
            seen_titles.add(title.lower())
            seen_links.add(link)
            new_count += 1
            if new_count >= 3:
                break
        if new_count >= 3:
            break

    with open("drafts.json", "w") as f:
        json.dump(existing, f, indent=2)

    print(f"Added {new_count} new drafts")

if __name__ == "__main__":
    main()
