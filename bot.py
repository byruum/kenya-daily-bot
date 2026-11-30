# bot.py - Kenya's Daily - ONE CODE - FINAL - AUTO CLEAN
# Deletes old fake drafts.json, Real photo only, Aligned tags, NO Google, NO picsum, NO KBC junk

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
    if len(txt) < 60: return ""
    low = txt.lower()
    if "appeared first on" in low: return ""
    if low.startswith("the post "): return ""
    if "the post " in low and "appeared" in low: return ""
    h = clean_title(entry.title)
    if txt.startswith(h):
        txt = txt[len(h):].strip()
    txt = re.sub(r'\s*(The Star, Kenya|The Star|Daily Nation|Citizen Digital|BBC|Pulse Kenya|The Standard|KNA|Tuko|Capital FM|KBC)\s*', ' ', txt).strip()
    if txt[:40].lower() in h.lower() or h[:40].lower() in txt.lower():
        parts = re.split(r'(?<=[.!?])\s+', txt)
        if len(parts) > 1: txt = " ".join(parts[1:]).strip()
    if len(txt) < 60: return ""
    parts = re.split(r'(?<=[.!?])\s+', txt)
    short = " ".join(parts[:2]).strip()
    if len(short) > 320: short = short[:320].rsplit(" ",1)[0] + "."
    return short

def get_real_photo(entry):
    # REAL PHOTO ONLY from RSS - NO picsum, NO google, NO logo
    try:
        if entry.get("media_content"):
            for m in entry["media_content"]:
                u = m.get("url","")
                if u.startswith("http") and "google" not in u.lower() and "logo" not in u.lower() and "picsum" not in u.lower():
                    return u
        if entry.get("enclosures"):
            for e in entry["enclosures"]:
                u = e.get("href","") or e.get("url","")
                if u.startswith("http") and "google" not in u.lower() and "picsum" not in u.lower() and any(x in u.lower() for x in [".jpg",".jpeg",".png",".webp"]):
                    return u
        if entry.get("media_thumbnail"):
            for m in entry["media_thumbnail"]:
                u = m.get("url","")
                if u.startswith("http") and "google" not in u.lower() and "picsum" not in u.lower():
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

ALIGNED_TAGS = {
    "sifuna_odm": "#Sifuna #ODM #LindaMwananchi #KenyaTrending",
    "gachagua": "#Gachagua #DCP #Wantam #KenyaTrending",
    "nairobi_politics": "#NairobiPolitics #Mosiria #Sakaja #KenyaTrending",
    "bungoma": "#NdaluNiKwetu #Bungoma #TongarenNiKwetu #KenyaTrending",
    "kitale": "#Kitale #TransNzoia #Natembeya #KenyaTrending",
    "politics": "#KenyaPolitics #KenyaTrending #Kenya",
    "breaking": "#BreakingKenya #KenyaTrending #Kenya",
    "sports": "#KenyaFootball #HarambeeStars #KenyaTrending",
    "economy": "#KenyaEconomy #KenyaTrending #Kenya",
    "general": "#KenyaTrending #Kenya #KenyasDaily",
}

def make_caption(entry, cat):
    h = clean_title(entry.title)
    summary = get_real_summary(entry)
    tags = ALIGNED_TAGS.get(cat, "#KenyaTrending #Kenya #KenyasDaily")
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
    r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/feed",
        data={"message": caption, "access_token": FB_TOKEN}, timeout=60)
    print("FB Text result:", r.text[:500])
    try:
        j = r.json()
        return "id" in j and "error" not in j
    except: return False

def main():
    # AUTO CLEAN - ignore old fake drafts.json, start fresh
    # This deletes the old file with picsum / MY TAKE / Google links you pasted
    try:
        if os.path.exists("drafts.json"):
            os.remove("drafts.json")
            print("Deleted old fake drafts.json - starting fresh")
    except: pass
    existing=[]
    seen=set()
    seen_links=set()
    posted=0
    for feed_url in FEEDS:
        feed=feedparser.parse(feed_url)
        for e in feed.entries[:5]:
            title=e.title; link=e.link
            if title.lower() in seen or link in seen_links: continue
            if "google" in link.lower() or "picsum" in link.lower():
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
                existing.append({"date":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"title":title,"link":link,"category":cat,"facebook":caption,"image":used_photo or "","status":"posted"})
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
