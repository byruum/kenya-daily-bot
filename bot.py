# bot.py - Kenya's Daily V3.5 - INVESTIGATIVE EXPLAINER - Aoko + Pauline + Nyakundi
# No receipts, No photoshoot, No screenshot, No fake reel, No AI diagram
import feedparser, json, os, requests, re, html
from datetime import datetime
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
os.makedirs("images", exist_ok=True)

FB_PAGE_ID = os.getenv("FB_PAGE_ID")
FB_TOKEN = os.getenv("FB_PAGE_TOKEN")

FEEDS = [
    "https://news.google.com/rss/search?q=Kenya+politics+OR+Parliament+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=IEBC+Kenya+OR+2027+election+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+breaking+news&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Bungoma+OR+Siaya+OR+Kisumu+OR+Kakamega+OR+Kisii+OR+Machakos+OR+Mombasa+OR+Nakuru+OR+Eldoret&hl=en-KE&gl=KE&ceid=KE:en",
    "https://citizen.digital/feed/",
    "https://nation.africa/kenya/rss",
    "https://www.tuko.co.ke/rss.xml",
    "https://www.the-star.co.ke/rss",
    "https://www.standardmedia.co.ke/rss/",
    "https://www.capitalfm.co.ke/news/feed/",
]

def clean_title(t):
    t = html.unescape(t or "")
    return t.rsplit(" - ", 1)[0].strip() if " - " in t else t.strip()

def normalize_title(t):
    t = (t or "").lower()
    t = re.sub(r'[^a-z0-9 ]', '', t)
    return re.sub(r'\s+', ' ', t).strip()

def clean_html(s):
    if not s: return ""
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    return re.sub(r'\s+', ' ', s).strip()

def fetch_real_article(link):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(link, timeout=20, headers=headers, allow_redirects=True)
        page = r.text
        photo = None
        m = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        if m:
            u = m.group(1)
            if u.startswith("http") and "logo" not in u.lower() and "avatar" not in u.lower() and "google" not in u.lower():
                photo = u
        paras = re.findall(r'<p[^>]*>(.*?)</p>', page, re.DOTALL | re.IGNORECASE)
        out = []
        for p in paras:
            txt = clean_html(p)
            if len(txt) < 60: continue
            if any(x in txt.lower() for x in ["subscribe","newsletter","advertisement","cookie","follow us","read also","copyright","appeared first"]): continue
            if txt in out: continue
            out.append(txt)
            if len(out) >= 8: break
        return out, photo
    except:
        return [], None

def extract_figures(full_text):
    # Real numbers only from article - no invented figures
    nums = re.findall(r'(KSh\s?[\d,]+(?:\.\d+)?\s*(?:million|billion)?|[\d,]+\s*(?:votes|%|percent|years|months|days)|20\d\d)', full_text)
    clean = []
    for n in nums:
        s = n.strip() if isinstance(n, str) else " ".join([x for x in n if x]).strip()
        if s and s not in clean and len(s) > 2:
            clean.append(s)
    return clean[:4]

def extract_quote(paras):
    for p in paras:
        m = re.search(r'"([^"]{25,220})"', p)
        if m: return m.group(1)
    return ""

def extract_names(full_text):
    # Capitalized names - for Nyakundi style follow-the-names
    names = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b', full_text)
    seen = []
    for n in names:
        if n.lower() not in ["kenya", "nairobi", "the star", "the standard", "citizen digital"] and n not in seen:
            seen.append(n)
        if len(seen) >= 3: break
    return seen

def make_investigative_caption(entry, paras, rss_summary):
    title = clean_title(entry.title)
    full = " ".join(paras) if paras else rss_summary
    low = (title + " " + full).lower()
    figures = extract_figures(full)
    quote = extract_quote(paras)
    names = extract_names(title + " " + full)

    # Use 3 real paras max, no duplication
    body_paras = paras[:3]
    if len(body_paras) < 2 and rss_summary:
        sents = re.split(r'(?<=[.!?])\s+', rss_summary)
        body_paras = [" ".join(sents[:3])] if sents else []
    if not body_paras: return None

    # --- AOKO HOOK: blunt, direct ---
    if "court" in low or "dci" in low or "cctv" in low or "abduction" in low:
        hook = "Let's stop pretending. The court had to force them to hand over what should have been given freely."
        explainer = "Here is how to read this case like an investigator:"
        breakdown_title = "TIMELINE TO WATCH:"
        breakdown = "1. What was requested?\n2. What was refused?\n3. What did the court order?\nIf step 1 and 2 don't match, that is where the questions start."
        meaning = "If a court has to order CCTV footage, it means the system did not work on its own. That affects you, because tomorrow it could be your family asking for the same footage."
        question = "Do you believe this case will be handled openly - YES or NO? Give one reason."
    elif "iebc" in low or "election" in low or "votes" in low or "ballot" in low:
        hook = "Don't argue about who is popular. Argue about the numbers on the forms."
        explainer = "Pauline-style breakdown - so you understand even if you never followed IEBC:"
        breakdown_title = "HOW TO CHECK IT YOURSELF:"
        breakdown = "1. Find the announced total.\n2. Find the total on the forms.\n3. Compare the two.\nIf they don't match, the gap is the story. Not the noise on social media."
        meaning = "Your vote is not just a queue on election day. It is a form, a number, a record. If that record is not clear, your future - bursary, roads, jobs - is decided on unclear maths."
        question = "If the forms and the announcement don't match, what should happen - RECOUNT or MOVE ON?"
    elif "ruto" in low or "gachagua" in low or "sifuna" in low or "odm" in low or "parliament" in low:
        hook = "He said it. It's on record. Now let's see if the action matches the words."
        explainer = "Let's break it down, step by step:"
        breakdown_title = "WHAT TO COMPARE:"
        breakdown = "1. What was promised, and when?\n2. What has been delivered so far?\n3. Who benefits if nothing changes?\nDon't listen to the speech. Follow the delivery."
        meaning = "This is not about liking or hating a politician. It's about your school fees, your road, your water, your business. If money was allocated and the road is still mud, you are the one paying."
        question = "After reading this, do you believe him - YES or NO? Give one reason, not insults."
    elif "fuel" in low or "tax" in low or "shilling" in low or "price" in low:
        hook = "Forget the press conference. Check your pocket. That is the real economy."
        explainer = "Teaching moment - how prices move:"
        breakdown_title = "WHAT DRIVES THE PRICE:"
        breakdown = "1. Global price + tax + transport = what you pay.\n2. If tax goes up, your price goes up even if global price stays same.\n3. Ask: which part changed? That is who to hold to account."
        meaning = "When fuel goes up, matatu goes up, food goes up, everything goes up. This is not abstract economics. This is your lunch today."
        question = "How much are you paying now? Drop your town + price. Let's compare."
    elif "killed" in low or "dead" in low or "accident" in low:
        hook = "This is not just a headline. This is someone's son, daughter, mother."
        explainer = "What we know so far:"
        breakdown_title = "QUESTIONS THAT MUST BE ANSWERED:"
        breakdown = "1. What exactly happened?\n2. Who was responsible for safety?\n3. What will stop it happening again?\nWithout answers to those three, we will see the same headline next month."
        meaning = "When safety fails, families pay, not officials. That is why we must ask, not just mourn."
        question = "What should change so this doesn't happen again? One practical idea."
    else:
        hook = "Read this slowly. Don't rush to comment. Understand it first."
        explainer = "Here is the full breakdown:"
        breakdown_title = "WHAT TO LOOK FOR:"
        breakdown = "1. What happened?\n2. Who said what?\n3. What is still missing?\nIf part 3 is big, the story is not finished."
        meaning = "This affects your daily life more than you think. Read the details, not just the headline."
        question = "What do you think - does this make sense to you? Why?"

    # Region tag
    region_tag = "#KDaily #KenyaTrending"
    for region, tag in [("mombasa","#MombasaPolitics #Pwani"),("bungoma","#BungomaPolitics"),("kisumu","#KisumuPolitics"),("siaya","#SiayaPolitics"),("kakamega","#KakamegaPolitics"),("kisii","#KisiiPolitics"),("nairobi","#NairobiPolitics"),("machakos","#MachakosPolitics"),("nakuru","#NakuruPolitics"),("eldoret","#EldoretPolitics")]:
        if region in low:
            region_tag = f"{tag} #KDaily #KenyaTrending"
            break

    # Build - INVESTIGATIVE STRUCTURE
    caption = f"""{hook}

{title}

{explainer}
{' '.join(body_paras)}

FIGURES FROM THE RECORD:
"""
    if figures:
        for f in figures:
            caption += f"- {f}\n"
    else:
        caption += "- No figures released yet in the report. When they release them, we will compare them here.\n"

    if names:
        caption += f"\nNAMES IN THIS STORY:\n- {', '.join(names)}\nFollow these names. They will appear again.\n"

    if quote:
        caption += f"\nON RECORD - QUOTED:\n\"{quote}\"\n"

    caption += f"""
{breakdown_title}
{breakdown}

WHAT THIS MEANS FOR YOU:
{meaning}

{question}

Tag someone who needs to read this fully, not just the headline. Follow KDaily - we investigate, we explain, we teach.

{region_tag}"""
    return caption

def download_photo(url):
    try:
        r = requests.get(url, timeout=20, headers={"User-Agent":"Mozilla/5.0"})
        if len(r.content) < 5000: return None
        img = Image.open(BytesIO(r.content)).convert("RGB")
        w,h = img.size
        if w > 1080: img = img.resize((1080, int(h*1080/w)))
        fn = f"images/real_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        draw = ImageDraw.Draw(img)
        w2,h2 = img.size
        draw.rectangle([0,0,w2,40], fill=(0,0,0))
        try: f = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
        except: f = ImageFont.load_default()
        draw.text((10, 8), "KDaily | Kenya's Daily", fill=(255,255,255), font=f)
        img.save(fn, "JPEG", quality=90)
        return fn
    except: return None

def post_photo(path, caption):
    with open(path,"rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos", files={"source":f}, data={"caption":caption,"access_token":FB_TOKEN}, timeout=60)
    print(r.text[:500])
    try: return "id" in r.json()
    except: return False

def post_text(caption):
    r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/feed", data={"message":caption,"access_token":FB_TOKEN}, timeout=60)
    print(r.text[:500])
    try: return "id" in r.json()
    except: return False

def main():
    print("V3.5 Investigative Explainer Run")
    history = set()
    if os.path.exists("posted_history.json"):
        try:
            with open("posted_history.json") as f:
                for x in json.load(f): history.add(normalize_title(x))
        except: pass
    all_items = []
    for url in FEEDS:
        try:
            feed = feedparser.parse(url)
            for e in feed.entries[:10]:
                if e.get("title") and e.get("link"): all_items.append(e)
        except: pass
    posted = 0
    for e in all_items:
        if posted >= 1: break
        title = clean_title(e.title)
        if normalize_title(title) in history: continue
        if len(title) < 15: continue
        rss = clean_html(e.get("summary","") or e.get("description",""))
        paras, photo_url = fetch_real_article(e.link)
        caption = make_investigative_caption(e, paras, rss)
        if not caption or len(caption) < 400: continue
        ok = False
        if photo_url:
            local = download_photo(photo_url)
            if local: ok = post_photo(local, caption)
        if not ok: ok = post_text(caption)
        if ok:
            history.add(normalize_title(title))
            with open("posted_history.json","w") as f: json.dump(sorted(list(history))[-200:], f, indent=2)
            print(f"POSTED: {title}")
            posted = 1
    print(f"Done. Posted {posted}")

if __name__ == "__main__":
    main()
