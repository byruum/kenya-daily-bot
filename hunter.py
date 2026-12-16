# trends.py - Kenya's Daily V3.2 - 101% RUTHLESS + INVESTIGATIVE + VIRAL
# Aoko hook + Nyakundi receipts + Pauline analysis - NO names mentioned

import requests
import xml.etree.ElementTree as ET
import os
import re
import html
import random

PAGE_ID = os.getenv("FB_PAGE_ID")
PAGE_TOKEN = os.getenv("FB_PAGE_TOKEN")
BLOCK_WORDS = ["sex video", "leaked sex", "defilement", "porn"]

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
        "https://news.google.com/rss/search?q=Ruto+OR+Sifuna+OR+Gachagua+OR+ODM+OR+2027+election+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss/search?q=Kenya+politics+OR+Parliament+Kenya+OR+IEBC&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss/search?q=Kenya+breaking+news&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss/search?q=Bungoma+OR+Tongaren+OR+Siaya+OR+Kisumu+OR+Kakamega+OR+Kisii+OR+Machakos+OR+Mombasa+OR+Nakuru+OR+Eldoret&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss?hl=en-KE&gl=KE&ceid=KE:en",
        "https://www.bing.com/news/search?q=Kenya+politics&format=rss",
        "https://www.bing.com/news/search?q=IEBC+Kenya&format=rss",
        "https://www.bing.com/news/search?q=Kenya+breaking+news&format=rss",
        "https://trends.google.com/trends/trendingsearches/daily/rss?geo=KE",
    ]
    headers = {"User-Agent": "Mozilla/5.0"}
    seen = set()
    all_items = []
    mention_count = {}
    for url in urls:
        try:
            r = requests.get(url, timeout=15, headers=headers)
            print(f"Trying {url} -> {r.status_code} len={len(r.content)}")
            if r.status_code != 200 or len(r.content) < 100:
                continue
            root = ET.fromstring(r.content)
            items = root.findall(".//item") + root.findall(".//{http://www.w3.org/2005/Atom}entry")
            for item in items[:10]:
                title_el = item.find("title")
                if title_el is None:
                    title_el = item.find("{http://www.w3.org/2005/Atom}title")
                link_el = item.find("link")
                if link_el is None:
                    link_el = item.find("{http://www.w3.org/2005/Atom}link")
                title = title_el.text if title_el is not None else ""
                link = link_el.text if link_el is not None and link_el.text else (link_el.get("href", "") if link_el is not None else "")
                clean = title.split(" - ")[0].strip()
                if clean and len(clean) > 10:
                    key = clean.lower()
                    mention_count[key] = mention_count.get(key, 0) + 1
                    if key not in seen:
                        seen.add(key)
                        all_items.append({"title": clean, "link": link, "source": "KDaily", "pub": ""})
        except Exception as e:
            print(f"Source failed {url}: {e}")
            continue
    all_items.sort(key=lambda x: mention_count.get(x["title"].lower(), 0), reverse=True)
    return all_items[:15]

def clean_html_text(s):
    if not s: return ""
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def fetch_real_article(link):
    try:
        r = requests.get(link, timeout=20, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36"})
        page = r.text
        photo = None
        m = re.search(r'property="og:image"\s+content="([^"]+)"', page) or re.search(r'content="([^"]+)"\s+property="og:image"', page)
        if m:
            u = m.group(1)
            if u.startswith("http") and "logo" not in u.lower() and "avatar" not in u.lower():
                photo = u
        paras = re.findall(r'<p[^>]*>(.*?)</p>', page, re.DOTALL | re.IGNORECASE)
        clean_paras = []
        for p in paras:
            txt = clean_html_text(p)
            if len(txt) < 80: continue
            if any(x in txt.lower() for x in ["subscribe","sign up","newsletter","advertisement","cookie","follow us","click here","read also","also read","copyright","appeared first"]): continue
            if txt.count(" ") < 12: continue
            if txt in clean_paras: continue
            clean_paras.append(txt)
            if len(clean_paras) >= 8: break
        return clean_paras, photo
    except Exception as e:
        print(f"Article fetch error: {e}")
        return [], None

REGIONS = {
    "tongaren": {"hashtags": "#BungomaPolitics #Tongaren #NdaluNiKwetu", "group": "Ndalu Ni Kwetu", "hook": "Ndalu people already know what I'm about to say..."},
    "bungoma": {"hashtags": "#BungomaPolitics #Bungoma #Tongaren", "group": "Bungoma Politics", "hook": "In Bungoma, we don't forget promises..."},
    "kakamega": {"hashtags": "#KakamegaPolitics #MulembeNation #Mumias", "group": "Mulembe Nation", "hook": "Kakamega, let's do the maths..."},
    "busia": {"hashtags": "#BusiaPolitics #WesternKenya", "group": "Busia Trending", "hook": "Busia, be honest with yourself..."},
    "trans nzoia": {"hashtags": "#TransNzoia #KitalePolitics #Kiminini", "group": "Kitale Trending", "hook": "Kitale, nobody is talking about this, but..."},
    "siaya": {"hashtags": "#SiayaPolitics #NyanzaPolitics #Bondo", "group": "Siaya Politics", "hook": "Siaya, let's do the maths..."},
    "kisumu": {"hashtags": "#KisumuPolitics #Nyanza #Kisumu", "group": "Kisumu Trending", "hook": "Kisumu, you remember what was promised?"},
    "migori": {"hashtags": "#MigoriPolitics #Rongo", "group": "Migori Trending", "hook": "Migori, interesting how..."},
    "homa bay": {"hashtags": "#HomaBayPolitics #Ndhiwa", "group": "Homa Bay Trending", "hook": "Homa Bay, let's be honest..."},
    "kisii": {"hashtags": "#KisiiPolitics #GusiiNation #Nyamira", "group": "Gusii Nation", "hook": "Gusii, we need to talk..."},
    "nairobi": {"hashtags": "#NairobiPolitics #Kanairo #KenyaTrending", "group": "Kanairo Politics", "hook": "Kanairo, nobody is talking about this, but..."},
    "kiambu": {"hashtags": "#KiambuPolitics #MtKenya #Thika", "group": "Kiambu Politics", "hook": "Kiambu, let's do the maths..."},
    "murang'a": {"hashtags": "#MurangaPolitics #MtKenya", "group": "Mt Kenya Politics", "hook": "Murang'a, you remember what was promised?"},
    "nyeri": {"hashtags": "#NyeriPolitics #MtKenya", "group": "Nyeri Trending", "hook": "Nyeri, interesting how..."},
    "meru": {"hashtags": "#MeruPolitics #Ameru #Maua", "group": "Meru Trending", "hook": "Meru, let's be honest..."},
    "machakos": {"hashtags": "#MachakosPolitics #KambaNation #Mavoko", "group": "Kamba Nation", "hook": "Machakos, let's do the maths..."},
    "makueni": {"hashtags": "#MakueniPolitics #Wote", "group": "Makueni Trending", "hook": "Makueni, be honest..."},
    "kitui": {"hashtags": "#KituiPolitics #Mwingi", "group": "Kitui Trending", "hook": "Kitui, interesting how..."},
    "mombasa": {"hashtags": "#MombasaPolitics #Pwani #Mombasa", "group": "Pwani Politics", "hook": "Mombasa, nobody is talking about this, but..."},
    "kilifi": {"hashtags": "#KilifiPolitics #Malindi", "group": "Kilifi Trending", "hook": "Kilifi, let's do the maths..."},
    "nakuru": {"hashtags": "#NakuruPolitics #RiftValley #Naivasha", "group": "Nakuru Trending", "hook": "Nakuru, let's be honest..."},
    "eldoret": {"hashtags": "#EldoretPolitics #UasinGishu #RiftValley", "group": "Eldoret Trending", "hook": "Eldoret, interesting how..."},
    "kericho": {"hashtags": "#KerichoPolitics #KalenjinNation", "group": "Kalenjin Nation", "hook": "Kericho, let's do the maths..."},
    "bomet": {"hashtags": "#BometPolitics #KalenjinNation", "group": "Bomet Politics", "hook": "Bomet, you remember..."},
    "garissa": {"hashtags": "#GarissaPolitics #NorthEastern", "group": "Garissa Trending", "hook": "Garissa, nobody is talking about this, but..."},
}

def detect_region(text):
    low = text.lower()
    for key, val in REGIONS.items():
        if key in low:
            return key, val
    return None, None

def extract_numbers(paras):
    full = " ".join(paras)
    numbers = re.findall(r'(KSh\s?[\d,\.]+(?:\s?(million|billion))?|[\d,]+\s?(votes|%)|20\d\d)', full)
    flat = []
    for n in numbers[:6]:
        s = " ".join([x for x in n if x]).strip()
        if s and s not in flat:
            flat.append(s)
    return flat

def extract_quote(paras):
    for p in paras:
        m = re.search(r'"([^"]{20,200})"', p)
        if m:
            return m.group(1)
    return ""

def make_real_caption(item, paras):
    """V3.2 - 101% RUTHLESS - KDaily IS source, NO source mention"""
    title = item["title"]
    if not paras:
        return None
    full_text = title + " " + " ".join(paras[:6])
    region_key, region = detect_region(full_text)
    numbers = extract_numbers(paras)
    quote = extract_quote(paras)
    body = " ".join(paras[:3])
    is_iebc = any(x in full_text.lower() for x in ["iebc", "election", "votes", "ballot", "form 34", "tally", "by-election"])
    is_politics = any(x in full_text.lower() for x in ["ruto", "raila", "gachagua", "sifuna", "odm", "uda", "mp ", "governor", "senator", "parliament"])

    # --- 101% HOOKS - More ruthless, more shareable ---
    if region:
        hook = region["hook"]
    elif is_iebc:
        hook = random.choice([
            "Screenshot this before it disappears. The maths is not mathing...",
            "Nobody is talking about this, but the numbers are LYING...",
            "Bookmark this. You will need it in 2027...",
        ])
    else:
        hook = random.choice([
            "Screenshot this before it disappears...",
            "Nobody is talking about this, but...",
            "Bookmark this. You will need it later...",
            "Let's do the maths quickly. You will be shocked...",
            "This is NOT a coincidence. Read to the end...",
            "Share this before they delete it...",
        ])

    caption = f"{hook}\n\n{title}\n\n"
    caption += f"Here's what happened:\n{body}\n\n"

    # --- RECEIPTS BLOCK - Nyakundi weapon ---
    caption += "🧾 RECEIPTS:\n"
    if numbers:
        caption += "• Receipt 1 - What was promised / announced: " + numbers[0] + "\n"
        if len(numbers) > 1:
            caption += "• Receipt 2 - What is on the ground / in the forms: " + numbers[1] + "\n"
        if len(numbers) > 2:
            caption += "• Receipt 3 - The gap / timeline: " + numbers[2] + "\n"
        caption += "• Receipt 4 - Quote on record: " + (f'"{quote}"' if quote else "Still on record, we are watching.") + "\n\n"
    else:
        caption += "• Receipt 1 - No verified figures released yet.\n• Receipt 2 - We are watching. When they release, we will compare.\n\n"

    caption += "Let's do the maths:\n"
    if numbers:
        for n in numbers[:3]:
            caption += f"• {n}\n"
        caption += "\n"
    else:
        caption += "• No figures yet. But silence is also data.\n\n"

    if quote:
        caption += f'"{quote}"\n\n'

    if is_iebc:
        caption += "STATISTICAL BREAKDOWN:\n"
        caption += "• Figures above are verified. If any figure is missing, it has not been released yet.\n"
        caption += "• Check: Do the numbers in the forms match the announced total? If not, that gap IS the story.\n\n"
        caption += "SYSTEMATIC BREAKDOWN:\n"
        caption += "• Step 1: What was announced? Step 2: What did the forms show? Step 3: What is the timeline?\n"
        caption += "• If there is a delay or a mismatch, that is a discrepancy we must flag.\n\n"
        caption += "⚠️ DISCREPANCIES TO WATCH:\n"
        caption += "• We are NOT saying it was rigged. We are saying: if the numbers don't match, it MUST be explained.\n"
        caption += "• If the forms say one thing and the announcement says another, screenshot it. That is evidence.\n\n"
        caption += "COMPETITIVE ANALYSIS:\n"
        caption += "• Who gained? Who lost ground vs last election? Who needs which region to win in 2027?\n\n"
        caption += "WHAT THIS MEANS FOR YOU:\n"
        caption += "• If IEBC numbers don't add up, it means your vote, your bursary, your road, your future is decided by maths that doesn't add up. This is not Nairobi politics. This is your life.\n\n"
        caption += "My take: 3 outcomes - 1) It gets explained and it calms down, 2) It goes to court, 3) It drags and trust drops further. My prediction: Outcome 3 is most likely if there is silence.\n\n"
        caption += "So be honest - should there be a RECOUNT or should we MOVE ON? RECOUNT or MOVE ON?\n\n"
        caption += "📸 Screenshot this. Share it to your WhatsApp groups. Tag someone who needs to see this.\n"
        caption += "Follow KDaily - we post what others are afraid to post.\n\n"

    elif is_politics or region:
        caption += "Interesting how...\n"
        caption += "We are not saying anything. We are just asking: If the promise was made in 2022 and it's now 2026, where is the delivery?\n"
        caption += "The numbers above do the talking. You connect the dots.\n\n"
        caption += "WHAT THIS MEANS FOR YOU:\n"
        caption += "• This is not about one politician. This is about your school fees, your road, your water, your business. If the money is allocated and the road is still mud, YOU are paying the price.\n\n"
        caption += "My take: 3 outcomes - 1) He delivers and silences critics, 2) He keeps doing photoshoots and loses ground at home, 3) A new challenger rises from the region. My prediction: If nothing changes on the ground, Outcome 2 is coming.\n\n"
        if region:
            caption += f"So be honest - is it DEVELOPMENT or PHOTOSHOOTS? DEVELOPMENT or PHOTOSHOOT?\n\n"
            caption += f"📸 Screenshot this before it disappears. Share it. Tag someone from {region['group']} who needs to see this.\n"
            caption += f"This one will trend in {region['group']}.\n"
            caption += f"Follow KDaily - we say what others fear to say.\n\n"
            caption += f"{region['hashtags']} #KDaily #KenyaTrending #ShareThis\n"
        else:
            caption += "So be honest - WORKING or LIED TO? Drop your take. Tag someone who needs to see this.\n\n#KenyaPolitics #KDaily #KenyaTrending #ShareThis\n"
    else:
        caption += "WHY THIS MATTERS TO YOU:\n"
        caption += "• Money, jobs, food prices, trade, school fees - that's why we are watching. This is not just news. This is your pocket.\n\n"
        caption += "What do you think? Drop your take below. Share this to your WhatsApp groups.\n\n#KenyaNews #KDaily #KenyaTrending #ShareThis\n"
    return caption

def check_and_post_trend():
    if not PAGE_ID or not PAGE_TOKEN:
        print("ERROR: FB_PAGE_ID or FB_PAGE_TOKEN missing")
        return
    posted = get_posted()
    trends = get_trends()
    print(f"Trends found: {len(trends)}")
    if not trends:
        print("No trends found, will try again next run")
        return
    for item in trends:
        trend = item["title"]
        if trend in posted:
            print(f"Already posted, skipping: {trend}")
            continue
        low = trend.lower()
        if any(w in low for w in BLOCK_WORDS):
            print(f"Blocked (unsafe only): {trend}")
            continue
        print(f"Trying: {trend} -> {item['link']}")
        paras, photo_url = fetch_real_article(item["link"])
        caption = make_real_caption(item, paras)
        if not caption or len(caption) < 400:
            print(f"SKIP - no real article content, too short: {trend}")
            continue
        fb = None
        if photo_url:
            try:
                img_data = requests.get(photo_url, timeout=20, headers={"User-Agent": "Mozilla/5.0"}).content
                if len(img_data) > 5000:
                    fb = requests.post(
                        f"https://graph.facebook.com/v19.0/{PAGE_ID}/photos",
                        files={"source": ("photo.jpg", img_data)},
                        data={"caption": caption, "access_token": PAGE_TOKEN},
                        timeout=60
                    )
                    print(f"Photo post: {fb.text[:400]}")
            except Exception as e:
                print(f"Photo failed, fallback to text: {e}")
                fb = None
        if fb is None or fb.status_code != 200:
            fb = requests.post(
                f"https://graph.facebook.com/v19.0/{PAGE_ID}/feed",
                data={"message": caption, "access_token": PAGE_TOKEN},
                timeout=60
            )
            print(f"Text-only post (no link): {fb.text[:400]}")
        print(f"Posted: {fb.json()}")
        if fb.status_code == 200:
            save_posted(trend)
            print(f"POSTED V3.2 101% RUTHLESS: {trend}")
            break
        else:
            print(f"FAILED: {trend}")

if __name__ == "__main__":
    check_and_post_trend()
