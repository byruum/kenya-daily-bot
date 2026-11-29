# bot.py - Kenya's Daily - ALIGNED TAGS
# Each post = only its own region / politics, NO Google link, NO Google feeds
# Direct feeds only - real photo or text only

import feedparser, json, os, random, requests, re
from datetime import datetime
from io import BytesIO
from PIL import Image

os.makedirs("images", exist_ok=True)
FB_PAGE_ID = os.getenv("FB_PAGE_ID")
FB_TOKEN = os.getenv("FB_PAGE_TOKEN")

FEEDS = [
    "https://citizen.digital/feed/",
    "https://www.standardmedia.co.ke/rss/",
    "https://nation.africa/kenya/rss",
    "https://www.tuko.co.ke/rss.xml",
    "https://www.the-star.co.ke/rss",
    "https://www.capitalfm.co.ke/news/feed/",
    "https://kbc.co.ke/feed/",
    "https://www.pulselive.co.ke/rss",
]

def clean_title(t):
    return t.rsplit(" - ", 1)[0].strip() if " - " in t else t.strip()

def get_category(title):
    t = title.lower()
    if any(k in t for k in ["killed","dies","dead","accident","flood","explosion","collapsed","shooting","attack","emergency","earthquake"]): return "breaking"
    if title.lower().startswith("breaking:"): return "breaking"
    if any(k in t for k in ["sifuna","odm","odinga","linda mwananchi"]): return "sifuna_odm"
    if any(k in t for k in ["gachagua","dcp","wantam"]): return "gachagua"
    if any(k in t for k in ["mosiria","sakaja","nairobi"]): return "nairobi_politics"
    if any(k in t for k in ["tongaren","bungoma","ndalu"]): return "bungoma"
    if any(k in t for k in ["kitale","trans nzoia","natembeya"]): return "kitale"
    if any(k in t for k in ["ruto","raila","election","2027","parliament","president"]): return "politics"
    if any(k in t for k in ["football","harambee","athletics","marathon","gor mahia"]): return "sports"
    if any(k in t for k in ["shilling","fuel","price","economy","tax","m-pesa","bank","jobs"]): return "economy"
    return "general"

def clean_text(html):
    if not html: return ""
    txt = re.sub(r'<[^>]+>', ' ', html)
    txt = re.sub(r'&nbsp;|&amp;|&quot;|&#39;', ' ', txt)
    txt = re.sub(r'\s+', ' ', txt).strip()
    txt = txt.replace("Read more", "").strip()
    return txt

def get_real_summary(entry):
    raw = entry.get("summary", "") or entry.get("description", "")
    txt = clean_text(raw)
    if len(txt) < 40: return ""
    h = clean_title(entry.title)
    if txt.startswith(h):
        txt = txt[len(h):].strip()
    txt = re.sub(r'\s*(The Star, Kenya|The Star|Daily Nation|Citizen Digital|BBC|Pulse Kenya|The Standard|KNA|Tuko|Capital FM|KBC)\s*', ' ', txt).strip()
    if txt[:40].lower() in h.lower() or h[:40].lower() in txt.lower():
        parts = re.split(r'(?<=[.!?])\s+', txt)
        if len(parts) > 1: txt = " ".join(parts[1:]).strip()
    if len(txt) < 40: return ""
    parts = re.split(r'(?<=[.!?])\s+', txt)
    short = " ".join(parts[:2]).strip()
    if len(short) > 320: short = short[:320].rsplit(" ",1)[0] + "."
    return short

def get_real_photo(entry):
    try:
        if entry.get("media_content"):
            for m in entry["media_content"]:
                u = m.get("url","")
                if u.startswith("http") and "google" not in u.lower() and "logo" not in u.lower():
                    return u
        if entry.get("enclosures"):
            for e in entry["enclosures"]:
                u = e.get("href","") or e.get("url","")
                if u.startswith("http") and "google" not in u.lower() and any(x in u.lower() for x in [".jpg",".jpeg",".png",".webp"]):
                    return u
        if entry.get("media_thumbnail"):
            for m in entry["media_thumbnail"]:
                u = m.get("url","")
                if u.startswith("http") and "google" not in u.lower():
                    return u
    except: pass
    return None

def download_photo(image_url):
    try:
        r = requests.get(image_url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        if len(r.content) < 5000: return None
        img = Image.open(BytesIO(r.content)).convert("RGB")
        w, h = img.size
        if w > 1080: img = img.resize((1080, int(h*1080/w)))
        fn = f"images/real_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(100,999)}.jpg"
        img.save(fn, "JPEG", quality=90)
        return fn
    except Exception as e:
        print(f"Download error: {e}")
        return None

# ===== ALIGNED TAGS - Each category = its own tags only =====
ALIGNED_TAGS = {
    # Sifuna / ODM - your main focus
    "sifuna_odm": "#Sifuna #ODM #LindaMwananchi #KenyaTrending",
    # Gachagua
    "gachagua": "#Gachagua #DCP #Wantam #KenyaTrending",
    # Nairobi Politics - Mosiria / Sakaja
    "nairobi_politics": "#NairobiPolitics #Mosiria #Sakaja #KenyaTrending",
    # Bungoma / Tongaren / Ndalu - your location
    "bungoma": "#NdaluNiKwetu #Bungoma #TongarenNiKwetu #KenyaTrending",
    # Kitale / Trans Nzoia
    "kitale": "#Kitale #TransNzoia #Natembeya #KenyaTrending",
    # General Politics
    "politics": "#KenyaPolitics #KenyaTrending #Kenya",
    # Breaking - aligned to breaking only
    "breaking": "#BreakingKenya #KenyaTrending #Kenya",
    # Sports
    "sports": "#KenyaFootball #HarambeeStars #KenyaTrending",
    # Economy
    "economy": "#KenyaEconomy #KenyaTrending #Kenya",
    # General
    "general": "#KenyaTrending #Kenya #KenyasDaily",
}

def get_tags(title, cat):
    return ALIGNED_TAGS.get(cat, "#KenyaTrending #Kenya #KenyasDaily")

def make_caption(entry, cat):
    h = clean_title(entry.title)
    summary = get_real_summary(entry)
    tags = get_tags(entry.title, cat)
    header = "BREAKING NEWS | Kenya Trending" if cat == "breaking" else "Kenya Trending"
    if summary:
        return f"{header}\n\n{h}\n\n{summary}\n\n{tags}"
    else:
        return f"{header}\n\n{h}\n\n{tags}"

def post_photo(photo_path, caption):
    with open(photo_path, "rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos",
            files={"source": f}, data={"caption": caption, "access_token": FB_TOKEN}, timeout=60)
    print("FB Photo result:", r.text[:500])
    try:
        j = r.json()
        return "id" in j and "error" not in j
    except: return False

def post_text(caption):
    # NO LINK - no Google link
    r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/feed",
        data={"message": caption, "access_token": FB_TOKEN}, timeout=60)
    print("FB Text result:", r.text[:500])
    try:
        j = r.json()
        return "id" in j and "error" not in j
    except: return False

def main():
    existing=[]
    if os.path.exists("drafts.json"):
        try:
            with open("drafts.json") as f: existing=json.load(f)
        except: existing=[]
    seen={d.get("title","").lower() for d in existing}
    seen_links={d.get("link","") for d in existing}
    posted=0
    for feed_url in FEEDS:
        feed=feedparser.parse(feed_url)
        for e in feed.entries[:5]:
            title=e.title; link=e.link
            if title.lower() in seen or link in seen_links: continue
            if "google" in link.lower():
                continue
            cat=get_category(title)
            caption=make_caption(e, cat)
            real_url = get_real_photo(e)
            ok=False
            used_photo=None
            if real_url:
                local = download_photo(real_url)
                if local and os.path.exists(local):
                    ok=post_photo(local, caption)
                    used_photo=local
            if not ok and not real_url:
                ok=post_text(caption)
            if ok:
                print(f"POSTED {'WITH REAL PHOTO' if used_photo else 'TEXT ONLY NO LINK'}: {title}")
                existing.append({"date":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"title":title,"link":link,"category":cat,"facebook":caption,"twisted_image":used_photo or "","status":"posted"})
                posted+=1
            else:
                print(f"FAILED: {title}")
            seen.add(title.lower()); seen_links.add(link)
            if posted>=3: break
        if posted>=3: break
    with open("drafts.json","w") as f: json.dump(existing,f,indent=2)
    print(f"Done. Posted {posted}")

if __name__=="__main__":
    main()
