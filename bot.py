# bot.py - Kenya's Daily V3.9 - HUMAN, NO REPETITION, NO TEMPLATE, NO KNA
import feedparser, json, os, requests, re, html, random
from datetime import datetime
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
os.makedirs("images", exist_ok=True)
FB_PAGE_ID = os.getenv("FB_PAGE_ID")
FB_TOKEN = os.getenv("FB_PAGE_TOKEN")

FEEDS = [
    "https://news.google.com/rss/search?q=IEBC+Kenya+OR+2027+election+Kenya+votes&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+fuel+price+OR+tax+OR+budget+KSh&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+politics+OR+Parliament+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+court+OR+DCI+OR+police+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://citizen.digital/feed/",
    "https://nation.africa/kenya/rss",
    "https://www.tuko.co.ke/rss.xml",
    "https://www.the-star.co.ke/rss",
    "https://www.standardmedia.co.ke/rss/",
]

def strip_kna(t):
    # Remove KNA / agency stamp from start - this is the fix
    if not t: return ""
    t = t.strip()
    # KNA, KBC, KNA - Thika, KNA: Thika, etc.
    t = re.sub(r'^(KNA|KBC|KTN|NTV|Citizen|The Star|Standard)\s*[-|:–—]\s*', '', t, flags=re.IGNORECASE)
    # KNA on its own at start
    t = re.sub(r'^KNA\s+', '', t, flags=re.IGNORECASE)
    # "By John Kamau -" byline at start
    t = re.sub(r'^By\s+[A-Z][a-z]+(\s+[A-Z][a-z]+){0,2}\s*[-|:–—]\s*', '', t)
    # "Thika, Dec 15 -" dateline at start
    t = re.sub(r'^[A-Z][a-z]+,\s*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}\s*[-|:–—]\s*', '', t)
    t = re.sub(r'^[A-Z][a-z]+,\s*', '', t) if t.startswith(("Thika,", "Mombasa,", "Nairobi,", "Kisumu,", "Nakuru,", "Eldoret,", "Kakamega,", "Bungoma,", "Kisii,", "Siaya,", "Machakos,")) else t
    return t.strip()

def clean_title(t):
    t = html.unescape(t or "")
    t = strip_kna(t)
    if " - " in t:
        t = t.rsplit(" - ", 1)[0].strip()
    # If title still starts with KNA after split, strip again
    t = strip_kna(t)
    return t.strip()

def normalize_title(t):
    t = (t or "").lower()
    t = re.sub(r'[^a-z0-9 ]', '', t)
    return re.sub(r'\s+', ' ', t).strip()

def clean_html(s):
    if not s: return ""
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = re.sub(r'\s+', ' ', s).strip()
    s = strip_kna(s)
    return s

def fetch_article(link):
    try:
        r = requests.get(link, timeout=20, headers={"User-Agent":"Mozilla/5.0"}, allow_redirects=True)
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
            # Skip KNA credit lines / bylines inside article
            if txt.lower().startswith(("kna", "by ", "photo:", "caption:")): continue
            if len(txt) < 60: continue
            if any(x in txt.lower() for x in ["subscribe","newsletter","advertisement","cookie","follow us","read also","copyright","appeared first"]): continue
            if txt in out: continue
            out.append(txt)
            if len(out) >= 5: break
        return out, photo
    except: return [], None

def dedup_sentences(title, paras):
    title_words = set(normalize_title(title).split())
    out = []
    for p in paras:
        sents = re.split(r'(?<=[.!?])\s+', p)
        for s in sents:
            s_clean = strip_kna(s.strip())
            if len(s_clean) < 40: continue
            s_words = set(normalize_title(s_clean).split())
            if s_words and len(s_words & title_words) / max(1, len(s_words)) > 0.6:
                continue
            if s_clean not in out:
                out.append(s_clean)
            if len(out) >= 2: break
        if len(out) >= 2: break
    return out

def extract_figures(text):
    nums = re.findall(r'(KSh\s?[\d,]+(?:\.\d+)?\s*(?:million|billion)?|[\d,]+\s*(?:votes|%|percent)|20\d\d)', text)
    out = []
    for n in nums:
        s = n.strip() if isinstance(n, str) else " ".join([x for x in n if x]).strip()
        if s and s not in out: out.append(s)
    return out[:2]

def extract_quote(paras):
    for p in paras:
        m = re.search(r'"([^"]{25,180})"', p)
        if m: return m.group(1)
    return ""

def pick_voice(low):
    if any(x in low for x in ["killed","dead","died","accident"]): return "human"
    if any(x in low for x in ["iebc","election","votes","fuel","tax","budget","ksh"]): return "data"
    if any(x in low for x in ["tender","scandal","embezzle","stolen","corruption","audit"]): return "nyakundi"
    if any(x in low for x in ["court","bill","constitution","policy"]): return "pauline"
    return "aoko"

def build_human_post(entry, paras, rss):
    title = clean_title(entry.title)
    # Final safety: if title still has KNA, kill it
    if title.upper().startswith("KNA"):
        title = strip_kna(title)
    full = " ".join(paras) if paras else rss
    low = (title + " " + full).lower()
    voice = pick_voice(low)
    figures = extract_figures(full)
    quote = extract_quote(paras)
    new_sents = dedup_sentences(title, paras)
    if not new_sents and rss:
        rss_sents = re.split(r'(?<=[.!?])\s+', rss)
        for s in rss_sents:
            s = strip_kna(s.strip())
            if len(s) > 40 and normalize_title(s)[:40] not in normalize_title(title)[:40]:
                new_sents.append(s)
                break
    if not new_sents:
        print(f"SKIP - ALL REPETITION: {title}")
        return None
    if voice == "data" and len(figures) < 1:
        print(f"SKIP - DATA needs figure: {title}")
        return None
    if voice in ["aoko","nyakundi"] and not quote and not figures and len(new_sents) < 1:
        print(f"SKIP - NO QUOTE/FIGURE: {title}")
        return None

    detail = strip_kna(new_sents[0])
    detail2 = strip_kna(new_sents[1]) if len(new_sents) > 1 else ""

    if voice == "aoko":
        openers = [f"{title}\n\n{detail}", f"{title}\n\n{quote}" if quote else f"{title}\n\n{detail}", f"{title}\n\n{detail}"]
        closers = ["You know what this means. I'm not going to spell it out.", "Don't act surprised. You saw this coming.", "Say what you want, but the record is there."]
        post = f"{random.choice(openers)}\n\n{random.choice(closers)}"
        if detail2 and random.random() > 0.5:
            post = f"{title}\n\n{detail}\n\n{detail2}\n\n{random.choice(closers)}"
        return post

    if voice == "nyakundi":
        post = f"{title}\n\n{detail}"
        if quote:
            post += f"\n\n\"{quote}\""
        if detail2:
            post += f"\n\n{detail2}"
        post += "\n\nWatch who goes quiet now."
        return post

    if voice == "data":
        fig = figures[0] if figures else ""
        post = f"{title}\n\n{detail}\n\nNumber to remember: {fig}"
        return post

    if voice == "pauline":
        post = f"{title}\n\n{detail}\n\nIn simple terms: {detail2 if detail2 else detail[:120]}"
        return post

    if voice == "human":
        post = f"{title}\n\n{detail}\n\nRest in peace."
        return post

    return f"{title}\n\n{detail}"

def download_photo(url):
    try:
        r = requests.get(url, timeout=20, headers={"User-Agent":"Mozilla/5.0"})
        if len(r.content) < 5000: return None
        img = Image.open(BytesIO(r.content)).convert("RGB")
        w,h = img.size
        if w > 1080: img = img.resize((1080, int(h*1080/w)))
        fn = f"images/real_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        draw = ImageDraw.Draw(img)
        draw.rectangle([0,0,img.size[0],40], fill=(0,0,0))
        try: f = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
        except: f = ImageFont.load_default()
        draw.text((10, 8), "KDaily | Kenya's Daily", fill=(255,255,255), font=f)
        img.save(fn, "JPEG", quality=90)
        return fn
    except: return None

def post_photo(path, caption):
    with open(path,"rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos", files={"source":f}, data={"caption":caption,"access_token":FB_TOKEN}, timeout=60)
    print(r.text[:400])
    try: return "id" in r.json()
    except: return False

def post_text(caption):
    r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/feed", data={"message":caption,"access_token":FB_TOKEN}, timeout=60)
    print(r.text[:400])
    try: return "id" in r.json()
    except: return False

def main():
    print("V3.9 HUMAN NO KNA NO REPETITION")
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
        paras, photo_url = fetch_article(e.link)
        caption = build_human_post(e, paras, rss)
        if not caption: continue
        # Final check - if KNA still in caption, strip it
        if "KNA" in caption:
            caption = caption.replace("KNA", "").replace("  ", " ")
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
    if posted == 0: print("NO POST - No story passed checks. Better nothing than AI filler.")
    print(f"Done. Posted {posted}")

if __name__ == "__main__":
    main()
