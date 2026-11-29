# bot.py - Kenya's Daily - ONE CODE - Monetization Safe
# Topics: Sifuna/ODM, Nairobi/Mosiria, Tongaren, Kitale, Trending/Sensational
# Twist: Adds headline + logo on photo = YOUR original content

import feedparser
import json
import os
import random
import re
import requests
import urllib.parse
from datetime import datetime
from io import BytesIO

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except:
    HAS_PIL = False

os.makedirs("images", exist_ok=True)

# ===== 1. FEEDS - YOUR 5 PILLARS =====
FEEDS = [
    # Sifuna & ODM
    "https://news.google.com/rss/search?q=Edwin+Sifuna+OR+ODM+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    # Nairobi County / Mosiria
    "https://news.google.com/rss/search?q=Geoffrey+Mosiria+OR+Sakaja+OR+Nairobi+County&hl=en-KE&gl=KE&ceid=KE:en",
    # Tongaren
    "https://news.google.com/rss/search?q=Tongaren+OR+Tongaren+constituency+OR+Bungoma&hl=en-KE&gl=KE&ceid=KE:en",
    # Kitale
    "https://news.google.com/rss/search?q=Kitale+OR+Trans+Nzoia+OR+Natembeya&hl=en-KE&gl=KE&ceid=KE:en",
    # Trending / Sensational
    "https://news.google.com/rss/search?q=Trending+Kenya+OR+Viral+Kenya+OR+Breaking+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    # General Kenya backup
    "https://news.google.com/rss/search?q=Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Ruto+OR+Raila+OR+Sifuna+OR+Gachagua&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+football+OR+Harambee+Stars+OR+Kenya+athletics&hl=en-KE&gl=KE&ceid=KE:en",
]

def clean_title(title):
    if " - " in title:
        title = title.rsplit(" - ", 1)[0]
    return title.strip()

def get_category(title):
    t = title.lower()
    if any(k in t for k in ["sifuna", "odm", "orange democratic", "odinga"]):
        return "sifuna_odm"
    if any(k in t for k in ["mosiria", "sakaja", "nairobi county", "nairobi mca", "nairobi"]):
        return "nairobi_mosiria"
    if any(k in t for k in ["tongaren", "bungoma"]):
        return "tongaren"
    if any(k in t for k in ["kitale", "trans nzoia", "natembeya"]):
        return "kitale"
    if any(k in t for k in ["hack", "ecitizen", "data leak", "cyber", "dark web", "breach"]):
        return "cyber"
    if any(k in t for k in ["gachagua", "ruto", "raila", "election", "2027", "parliament", "senate", "governor", "mp ", "president"]):
        return "politics"
    if any(k in t for k in ["tanzania", "uganda", "east africa", "airspace", "border", "trade"]):
        return "region"
    if any(k in t for k in ["football", "harambee", "athletics", "kipchoge", "marathon", "champions", "league", "gor mahia", "afc leopards"]):
        return "sports"
    if any(k in t for k in ["shilling", "fuel", "price", "economy", "tax", "m-pesa", "bank", "inflation", "jobs", "salary"]):
        return "economy"
    if any(k in t for k in ["flood", "rain", "drought", "accident", "fire", "killed", "dead", "hospital", "disease"]):
        return "breaking"
    if any(k in t for k in ["trending", "viral", "scandal", "shocking"]):
        return "trending"
    return "general"

# ===== 2. GET LEGAL PHOTO - Openverse (Free, Monetization-Safe) =====
def get_legal_photo(query):
    try:
        url = f"https://api.openverse.org/v1/images/?q={urllib.parse.quote(query)}&page_size=3&license_type=commercial"
        r = requests.get(url, timeout=15)
        data = r.json()
        if data.get("results"):
            return random.choice(data["results"])["url"]
    except Exception as e:
        print(f"Photo error: {e}")
    return f"https://picsum.photos/1080/1080?random={random.randint(1,1000)}"

# ===== 3. THE TWIST - Headline + Logo on Photo =====
def twist_image(image_url, headline, category_label):
    if not HAS_PIL:
        return None
    try:
        r = requests.get(image_url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        img = Image.open(BytesIO(r.content)).convert("RGB")
        img = img.resize((1080, 1080))
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay, "RGBA")
        draw.rectangle([0, 750, 1080, 1080], fill=(0, 0, 0, 170))
        draw.rectangle([0, 0, 1080, 90], fill=(255, 204, 0, 255))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        draw = ImageDraw.Draw(img)
        try:
            font_big = ImageFont.truetype("arial.ttf", 58)
            font_small = ImageFont.truetype("arial.ttf", 36)
            font_logo = ImageFont.truetype("arial.ttf", 42)
        except:
            font_big = ImageFont.load_default()
            font_small = ImageFont.load_default()
            font_logo = ImageFont.load_default()
        draw.text((30, 18), "KENYA'S DAILY  •  BREAKING", fill=(0, 0, 0), font=font_logo)
        draw.text((30, 780), category_label, fill=(255, 204, 0), font=font_small)
        words = headline.split()
        lines, line = [], ""
        for w in words:
            if len(line + " " + w) > 28:
                lines.append(line)
                line = w
            else:
                line = (line + " " + w).strip()
        if line:
            lines.append(line)
        y = 830
        for l in lines[:3]:
            draw.text((30, y), l.upper(), fill=(255, 255, 255), font=font_big)
            y += 70
        draw.text((30, 1020), "Follow @ KENYA'S DAILY", fill=(255, 255, 255), font=font_small)
        filename = f"images/twisted_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(100,999)}.jpg"
        img.save(filename, "JPEG", quality=88)
        print(f"Twisted: {filename}")
        return filename
    except Exception as e:
        print(f"Twist error: {e}")
        return None

def make_post(title, link, source):
    headline = clean_title(title)
    today = datetime.now().strftime("%d %B %Y")
    cat = get_category(title)

    # Category labels for image + hashtags
    labels = {
        "sifuna_odm": "SIFUNA & ODM",
        "nairobi_mosiria": "NAIROBI / MOSIRIA",
        "tongaren": "TONGAREN",
        "kitale": "KITALE",
        "trending": "TRENDING",
        "cyber": "CYBER",
        "politics": "POLITICS",
        "region": "EAST AFRICA",
        "sports": "SPORTS",
        "economy": "ECONOMY",
        "breaking": "BREAKING",
        "general": "KENYA NEWS"
    }
    label = labels.get(cat, "KENYA NEWS")

    # MY TAKE - This makes it ORIGINAL / monetizable
    takes = {
        "sifuna_odm": "MY TAKE: Sifuna is saying what others fear to say inside ODM. Is he brave or is he finished? ",
        "nairobi_mosiria": "MY TAKE: Mosiria does not rest. Nairobi people see him on the ground every day. Is Nairobi changing for the better? ",
        "tongaren": "MY TAKE: Tongaren people, this is OUR story. No other page covers Tongaren like we do. Share this to a Tongaren person. ",
        "kitale": "MY TAKE: Kitale people, have you heard this? This is the latest from home. Share to a Kitale friend. ",
        "trending": "MY TAKE: Kenyans are talking about this RIGHT NOW on X and TikTok. What is your opinion? ",
        "cyber": "MY TAKE: Kenyans, stay alert. Change your password and never share your OTP. ",
        "politics": "MY TAKE: This has split Kenyans online. Some say long overdue, others say politics for 2027. ",
        "region": "MY TAKE: This affects flights, travel and business across East Africa. ",
        "sports": "MY TAKE: Kenyan fans have a lot to say about this one. ",
        "economy": "MY TAKE: This one hits your pocket directly. ",
        "breaking": "MY TAKE: Developing story. Please avoid sharing unverified photos. ",
        "general": "MY TAKE: Kenyans are reacting to this across the country. ",
    }
    my_take = takes.get(cat, takes["general"])
    question = random.choice([
        "\n\nWhat do you say? YES or NO? Comment below 👇",
        "\n\nShare this to someone from " + label + " 👇",
        "\n\nDo you agree? Type AGREE or DISAGREE 👇",
        "\n\nTag a friend who needs to see this 👇",
    ])

    if cat == "cyber":
        facebook = f"""{headline}

Nairobi, {today} - Kenyans who use eCitizen for IDs, passports, driving licences and business services are being urged to stay alert after reports emerged of a major data leak.

According to {source}, hackers are said to have started sharing data allegedly linked to millions of users. Authorities are yet to confirm the full extent of the breach.

{my_take}Cyber-security experts are advising Kenyans to change passwords immediately, turn on two-factor authentication, and never share OTP codes or M-Pesa PINs.

Kenya Daily is following this developing story and will share verified updates as soon as the government responds.

Source: {source}{question}"""
        instagram = f"""{headline}

Nairobi - Reports say data linked to eCitizen users is circulating online. Change your password. Do not click strange links. Never share your OTP.

{my_take}Source: {source} | {today}
#KenyaDaily #Kenya #eCitizen"""
        tiktok = f"If you have ever used eCitizen, listen. Reports say hackers are leaking data of millions of Kenyans. Change your password tonight and never share your OTP. Follow Kenya Daily."

    elif cat in ["sifuna_odm", "nairobi_mosiria", "tongaren", "kitale", "politics", "trending"]:
        intros = [
            f"Nairobi, {today} - The political temperature rose again after this latest development, with supporters and critics taking to social media to share sharply different views.",
            f"Nairobi, {today} - This has become the talk in political circles across Nairobi and beyond, with many Kenyans asking what it means for the road to 2027.",
            f"Nairobi, {today} - The statement has stirred fresh debate, with allies defending it as long overdue, while opponents dismiss it as political positioning.",
        ]
        intro = random.choice(intros)
        facebook = f"""{headline}

{intro}

According to {source}, the remarks have already split opinion. Those close to the matter say more is expected in the coming days, as different camps move to shape the narrative.

{my_take}Word on the street is that behind-the-scenes meetings are ongoing, and this could be only the start of a louder push in the weeks ahead.

Kenya Daily will keep you updated as the story develops.

Source: {source}{question}"""
        instagram = f"""{headline}

Nairobi - This story has split Kenyans online. Some say it was long overdue, others say it is politics for 2027.

{my_take}Source: {source} | {today}
#KenyaDaily #Kenya #KenyaPolitics #Sifuna #ODM #Mosiria #Tongaren #Kitale"""
        tiktok = f"Kenya is talking about this: {headline}. Is this real leadership or just politics for 2027? Follow Kenya Daily for the update."

    elif cat == "region":
        facebook = f"""{headline}

Nairobi, {today} - The relationship between Kenya and its East African neighbours is once again in focus after this latest development.

According to {source}, the move is about sovereignty, revenue and regional influence. Aviation and trade insiders say talks between the two countries are expected to continue, with both sides keen to protect their interests.

{my_take}For ordinary Kenyans, the big question is what this will mean for flights, travel costs and business across the region.

Kenya Daily will follow the talks and explain what it means for you.

Source: {source}{question}"""
        instagram = f"""{headline}

Nairobi - A new twist in East Africa relations. What will this mean for flights and travel between Kenya and its neighbours?

Source: {source} | {today}
#KenyaDaily #Kenya #EastAfrica"""
        tiktok = f"Tanzania and Kenya are in a new standoff. This could change flights across East Africa. Follow Kenya Daily for what happens next."

    elif cat == "sports":
        facebook = f"""{headline}

Nairobi, {today} - Kenyan sports fans have a lot to talk about after this one.

According to {source}, the development has sparked excitement and debate among supporters, with many sharing their reactions online and in local joints across the country.

{my_take}Kenya Daily will bring you reactions, analysis and what comes next.

Source: {source}{question}"""
        instagram = f"""{headline}

Nairobi - Kenyans are talking sports today. Big reactions online.

Source: {source} | {today}
#KenyaDaily #Kenya #SportsKE"""
        tiktok = f"Kenyans, have you heard? {headline}. The reactions online are wild. Follow Kenya Daily for sports updates."

    elif cat == "economy":
        facebook = f"""{headline}

Nairobi, {today} - This is the story many Kenyans will feel directly in their pockets.

According to {source}, the development could affect prices, jobs and the cost of living at a time when many families are already struggling to make ends meet.

{my_take}Kenya Daily will break it down in simple language so you know exactly what it means for you.

Source: {source}{question}"""
        instagram = f"""{headline}

Nairobi - This one hits your pocket directly. Kenya Daily will break down what it means for you.

Source: {source} | {today}
#KenyaDaily #Kenya #KenyaEconomy"""
        tiktok = f"This one affects your pocket: {headline}. Kenya Daily will break it down simply. Follow for updates."

    elif cat == "breaking":
        facebook = f"""{headline}

Nairobi, {today} - This is a developing story.

According to {source}, details are still emerging. Kenya Daily is verifying information from the ground and from official sources before sharing further updates.

{my_take}We urge Kenyans to avoid sharing unverified photos or rumours that could cause panic to affected families.

We will update this story as soon as confirmed information becomes available.

Source: {source}{question}"""
        instagram = f"""{headline}

Nairobi - Developing story. Kenya Daily is verifying details. Please avoid sharing unverified photos.

Source: {source} | {today}
#KenyaDaily #Kenya"""
        tiktok = f"Developing story in Kenya: {headline}. Kenya Daily is verifying details. Follow for confirmed updates only."

    else:
        facebook = f"""{headline}

Nairobi, {today} - This story is generating conversation across the country.

According to {source}, more details are expected to emerge in the coming days. Kenyans online have already started sharing mixed reactions, with some welcoming the development and others raising questions.

{my_take}Kenya Daily is following it closely and will update you as soon as more information is confirmed.

Source: {source}{question}"""
        instagram = f"""{headline}

Nairobi - Kenyans are reacting to this story online. More details expected soon.

Source: {source} | {today}
#KenyaDaily #Kenya #KenyaNews"""
        tiktok = f"Kenya is talking about this right now: {headline}. Follow Kenya Daily for the update."

    return facebook, instagram, tiktok, cat, label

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
            facebook, instagram, tiktok, cat, label = make_post(title, link, source)

            # Photo + Twist
            photo_url = get_legal_photo(clean_title(title))
            twisted = twist_image(photo_url, clean_title(title), label)

            existing.append({
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "title": title,
                "link": link,
                "category": cat,
                "category_label": label,
                "facebook": facebook,
                "instagram": instagram,
                "tiktok_script": tiktok,
                # For post.py - it will use facebook as caption + twisted image
                "caption": facebook,
                "image_url": photo_url,
                "twisted_image": twisted,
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
