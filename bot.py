import feedparser
import json
import os
import random
from datetime import datetime

FEEDS = [
    "https://news.google.com/rss/search?q=Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Nairobi&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Ruto+OR+Raila+OR+Sifuna+OR+Gachagua&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+football+OR+Harambee+Stars+OR+Kenya+athletics&hl=en-KE&gl=KE:en",
]

def clean_title(title):
    if " - " in title:
        title = title.rsplit(" - ", 1)[0]
    return title.strip()

def get_category(title):
    t = title.lower()
    if any(k in t for k in ["hack", "ecitizen", "data leak", "cyber", "dark web", "breach"]):
        return "cyber"
    if any(k in t for k in ["gachagua", "ruto", "raila", "sifuna", "election", "2027", "parliament", "senate", "governor", "mp ", "president"]):
        return "politics"
    if any(k in t for k in ["tanzania", "uganda", "east africa", "airspace", "border", "trade"]):
        return "region"
    if any(k in t for k in ["football", "harambee", "athletics", "kipchoge", "marathon", "champions", "league", "gor mahia", "afc leopards"]):
        return "sports"
    if any(k in t for k in ["shilling", "fuel", "price", "economy", "tax", "m-pesa", "bank", "inflation", "jobs", "salary"]):
        return "economy"
    if any(k in t for k in ["flood", "rain", "drought", "accident", "fire", "killed", "dead", "hospital", "disease"]):
        return "breaking"
    return "general"

def make_post(title, link, source):
    headline = clean_title(title)
    today = datetime.now().strftime("%d %B %Y")
    cat = get_category(title)

    if cat == "cyber":
        facebook = f"""{headline}

Nairobi, {today} - Kenyans who use eCitizen for IDs, passports, driving licences and business services are being urged to stay alert after reports emerged of a major data leak.

According to {source}, hackers are said to have started sharing data allegedly linked to millions of users. Authorities are yet to confirm the full extent of the breach.

Cyber-security experts are advising Kenyans to change passwords immediately, turn on two-factor authentication, and never share OTP codes or M-Pesa PINs with anyone calling or texting.

Kenya Daily is following this developing story and will share verified updates as soon as the government responds.

Source: {source}"""
        instagram = f"""{headline}

Nairobi - Reports say data linked to eCitizen users is circulating online. Change your password. Do not click strange links. Never share your OTP.

Source: {source} | {today}
#KenyaDaily #Kenya #eCitizen"""
        tiktok = f"If you have ever used eCitizen, listen. Reports say hackers are leaking data of millions of Kenyans. Change your password tonight and never share your OTP. Follow Kenya Daily."

    elif cat == "politics":
        intros = [
            f"Nairobi, {today} - The political temperature in the country rose again after this latest development, with supporters and critics taking to social media to share sharply different views.",
            f"Nairobi, {today} - This has become the talk in political circles across Nairobi and beyond, with many Kenyans asking what it means for the road to 2027.",
            f"Nairobi, {today} - The statement has stirred fresh debate, with allies defending it as long overdue, while opponents dismiss it as political positioning.",
        ]
        intro = random.choice(intros)
        facebook = f"""{headline}

{intro}

According to {source}, the remarks have already split opinion. Those close to the matter say more is expected in the coming days, as different camps move to shape the narrative.

Word on the street is that behind-the-scenes meetings are ongoing, and this could be only the start of a louder push in the weeks ahead.

Kenya Daily will keep you updated as the story develops.

Source: {source}"""
        instagram = f"""{headline}

Nairobi - This story has split Kenyans online. Some say it was long overdue, others say it is politics for 2027.

Source: {source} | {today}
#KenyaDaily #Kenya #KenyaPolitics"""
        tiktok = f"Kenya is talking about this: {headline}. Is this real leadership or just politics for 2027? Follow Kenya Daily for the update."

    elif cat == "region":
        facebook = f"""{headline}

Nairobi, {today} - The relationship between Kenya and its East African neighbours is once again in focus after this latest development.

According to {source}, the move is about sovereignty, revenue and regional influence. Aviation and trade insiders say talks between the two countries are expected to continue, with both sides keen to protect their interests.

For ordinary Kenyans, the big question is what this will mean for flights, travel costs and business across the region.

Kenya Daily will follow the talks and explain what it means for you.

Source: {source}"""
        instagram = f"""{headline}

Nairobi - A new twist in East Africa relations. What will this mean for flights and travel between Kenya and its neighbours?

Source: {source} | {today}
#KenyaDaily #Kenya #EastAfrica"""
        tiktok = f"Tanzania and Kenya are in a new standoff. This could change flights across East Africa. Follow Kenya Daily for what happens next."

    elif cat == "sports":
        facebook = f"""{headline}

Nairobi, {today} - Kenyan sports fans have a lot to talk about after this one.

According to {source}, the development has sparked excitement and debate among supporters, with many sharing their reactions online and in local joints across the country.

Kenya Daily will bring you reactions, analysis and what comes next.

Source: {source}"""
        instagram = f"""{headline}

Nairobi - Kenyans are talking sports today. Big reactions online.

Source: {source} | {today}
#KenyaDaily #Kenya #SportsKE"""
        tiktok = f"Kenyans, have you heard? {headline}. The reactions online are wild. Follow Kenya Daily for sports updates."

    elif cat == "economy":
        facebook = f"""{headline}

Nairobi, {today} - This is the story many Kenyans will feel directly in their pockets.

According to {source}, the development could affect prices, jobs and the cost of living at a time when many families are already struggling to make ends meet.

Economists say Kenyans should watch what happens next closely, as the full impact will become clearer in the coming days.

Kenya Daily will break it down in simple language so you know exactly what it means for you.

Source: {source}"""
        instagram = f"""{headline}

Nairobi - This one hits your pocket directly. Kenya Daily will break down what it means for you.

Source: {source} | {today}
#KenyaDaily #Kenya #KenyaEconomy"""
        tiktok = f"This one affects your pocket: {headline}. Kenya Daily will break it down simply. Follow for updates."

    elif cat == "breaking":
        facebook = f"""{headline}

Nairobi, {today} - This is a developing story.

According to {source}, details are still emerging. Kenya Daily is verifying information from the ground and from official sources before sharing further updates.

We urge Kenyans to avoid sharing unverified photos or rumours that could cause panic to affected families.

We will update this story as soon as confirmed information becomes available.

Source: {source}"""
        instagram = f"""{headline}

Nairobi - Developing story. Kenya Daily is verifying details. Please avoid sharing unverified photos.

Source: {source} | {today}
#KenyaDaily #Kenya"""
        tiktok = f"Developing story in Kenya: {headline}. Kenya Daily is verifying details. Follow for confirmed updates only."

    else:
        facebook = f"""{headline}

Nairobi, {today} - This story is generating conversation across the country.

According to {source}, more details are expected to emerge in the coming days. Kenyans online have already started sharing mixed reactions, with some welcoming the development and others raising questions.

Kenya Daily is following it closely and will update you as soon as more information is confirmed.

Source: {source}"""
        instagram = f"""{headline}

Nairobi - Kenyans are reacting to this story online. More details expected soon.

Source: {source} | {today}
#KenyaDaily #Kenya #KenyaNews"""
        tiktok = f"Kenya is talking about this right now: {headline}. Follow Kenya Daily for the update."

    return facebook, instagram, tiktok

def main():
    existing = []
    if os.path.exists("drafts.json"):
        try:
            with open("drafts.json") as f:
                existing = json.load(f)
        except:
            existing = []

    seen_titles = {d.get("title", "").lower() for d in existing}
    seen_links = {d.get("link", "") for d in existing}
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
