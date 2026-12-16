# bot.py - Kenya's Daily V3.7 - ONE VOICE PER POST - Authentic, Human, Ruthless, Careless
import feedparser, json, os, requests, re, html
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
            if len(txt) < 60: continue
            if any(x in txt.lower() for x in ["subscribe","newsletter","advertisement","cookie","follow us","read also","copyright","appeared first"]): continue
            if txt in out: continue
            out.append(txt)
            if len(out) >= 6: break
        return out, photo
    except: return [], None

def extract_figures(text):
    nums = re.findall(r'(KSh\s?[\d,]+(?:\.\d+)?\s*(?:million|billion)?|[\d,]+\s*(?:votes|%|percent|years|months|days)|20\d\d)', text)
    out = []
    for n in nums:
        s = n.strip() if isinstance(n, str) else " ".join([x for x in n if x]).strip()
        if s and s not in out: out.append(s)
    return out[:4]
def extract_quote(paras):
    for p in paras:
        m = re.search(r'"([^"]{25,220})"', p)
        if m: return m.group(1)
    return ""
def extract_names(text):
    names = re.findall(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b', text)
    seen = []
    for n in names:
        if n.lower() not in ["kenya","nairobi","the star","the standard"] and n not in seen:
            seen.append(n)
        if len(seen) >= 3: break
    return seen

def pick_voice(low):
    # ONE voice only - no mixing
    if any(x in low for x in ["killed","dead","dies","accident","died","mourning","buried"]):
        return "human"
    if any(x in low for x in ["iebc","election","votes","ballot","fuel","tax","budget","shilling","price","ksh","inflation"]):
        return "data"
    if any(x in low for x in ["tender","scandal","embezzle","stolen","corruption","audit","missing millions","contract"]):
        return "nyakundi"
    if any(x in low for x in ["court","law","bill","constitution","policy","explained","how does","what is"]):
        return "pauline"
    # Default for politics / lies / drama = AOKO
    return "aoko"

def build_caption(entry, paras, rss):
    title = clean_title(entry.title)
    full = " ".join(paras) if paras else rss
    low = (title + " " + full).lower()
    figures = extract_figures(full)
    quote = extract_quote(paras)
    names = extract_names(title + " " + full)
    voice = pick_voice(low)

    # DATA GATE per voice - no fake filler
    if voice == "data" and len(figures) < 2:
        print(f"SKIP - DATA voice needs figures: {title}")
        return None
    if voice == "nyakundi" and not names and len(figures) < 1:
        print(f"SKIP - NYAKUNDI needs names/figures: {title}")
        return None
    if voice == "aoko" and not quote and not names:
        print(f"SKIP - AOKO needs quote or names: {title}")
        return None
    if len(paras) < 2 and len(rss) < 250:
        print(f"SKIP - TOO SHORT: {title}")
        return None

    body = " ".join(paras[:2]) if paras else rss[:500]
    region_tag = "#KDaily #KenyaTrending"
    for region, tag in [("mombasa","#MombasaPolitics"),("bungoma","#BungomaPolitics"),("kisumu","#KisumuPolitics"),("siaya","#SiayaPolitics"),("kakamega","#KakamegaPolitics"),("kisii","#KisiiPolitics"),("nairobi","#NairobiPolitics"),("machakos","#MachakosPolitics"),("nakuru","#NakuruPolitics"),("eldoret","#EldoretPolitics")]:
        if region in low:
            region_tag = f"{tag} #KDaily #KenyaTrending"
            break

    # ===== ONE VOICE ONLY =====

    if voice == "aoko":
        # Ruthless, careless, blunt. No teaching. No data breakdown. No explainer.
        return f"""{title}

{body}

Look, I'm not going to sugarcoat it.

{quote if quote else "He said it himself. It's on record."}

You already know what this means. Don't act surprised.

So - are you going to keep quiet or are you going to talk? YES or NO?

Tag someone who needs to see this. Follow KDaily.

{region_tag}"""

    if voice == "nyakundi":
        # Investigative only. Names, timeline, follow money. No emotions.
        fig_line = "\n".join([f"- {f}" for f in figures]) if figures else "- Figures not in report yet."
        names_line = ", ".join(names) if names else "Names withheld in report."
        return f"""{title}

{body}

Let's follow this properly.

NAMES: {names_line}

FIGURES:
{fig_line}

ON RECORD: "{quote}" if quote else "No direct quote in report."

Timeline: 1) It happened. 2) It was reported. 3) Now watch who goes quiet.

Who benefits from this? That's the question.

Follow KDaily. We follow the trail.

{region_tag}"""

    if voice == "data":
        # Data only. Numbers. No insults. No teaching.
        fig_line = "\n".join([f"- {f}" for f in figures])
        return f"""{title}

{body}

Numbers:

{fig_line}

That's it. No noise. Compare the numbers yourself.

What do you see in these numbers? Drop your town + what you're paying / seeing.

Follow KDaily.

{region_tag}"""

    if voice == "pauline":
        # Teaching only. Step by step. No ruthless.
        return f"""{title}

Let me explain this simply, so you understand it fully.

{body}

Step 1: What happened?
{body[:200]}...

Step 2: Why does it matter?
Because this touches your daily life - your money, your safety, your future.

Step 3: What happens next?
Watch what they do, not what they say.

Do you understand it now? Ask me one question in the comments and I will explain.

Follow KDaily - we explain, not confuse.

{region_tag}"""

    if voice == "human":
        # Human only. No ruthless. No data.
        return f"""{title}

{body}

This is not politics. This is a family. A mother, a father, a child.

Let's not turn this into jokes or arguments today.

If you have lost someone like this, I am sorry. Truly.

Rest in peace. Share to send condolences.

{region_tag}"""

    return None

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
    print("V3.7 ONE VOICE Run")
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
        caption = build_caption(e, paras, rss)
        if not caption: continue
        ok = False
        if photo_url:
            local = download_photo(photo_url)
            if local: ok = post_photo(local, caption)
        if not ok: ok = post_text(caption)
        if ok:
            history.add(normalize_title(title))
            with open("posted_history.json","w") as f: json.dump(sorted(list(history))[-200:], f, indent=2)
            print(f"POSTED [{pick_voice((title+' '+' '.join(paras)).lower())}]: {title}")
            posted = 1
    if posted == 0: print("NO POST - No story had enough real data for its voice. Better nothing than AI filler.")
    print(f"Done. Posted {posted}")

if __name__ == "__main__":
    main()
