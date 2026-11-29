# bot.py - Kenya's Daily - REAL NEWS ONLY
# - Real photo from article only, if no real photo = text only, NO fake photo, NO Google logo
# - No headline repeated, no source inside caption
# - No interactive lines, no questions, just news
# - Tag related groups per story

import feedparser, json, os, random, requests, urllib.parse, re
from datetime import datetime
from io import BytesIO
from PIL import Image

os.makedirs("images", exist_ok=True)
FB_PAGE_ID = os.getenv("FB_PAGE_ID")
FB_TOKEN = os.getenv("FB_PAGE_TOKEN")

FEEDS = [
    "https://news.google.com/rss/search?q=Edwin+Sifuna+OR+ODM+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Geoffrey+Mosiria+OR+Sakaja+OR+Nairobi+County&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Tongaren+OR+Bungoma+OR+Ndalu+ni+Kwetu&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kitale+OR+Trans+Nzoia+OR+Natembeya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Trending+Kenya+OR+Viral+Kenya+OR+Breaking+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Ruto+OR+Raila+OR+Sifuna+OR+Gachagua&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+football+OR+Harambee+Stars&hl=en-KE&gl=KE&ceid=KE:en",
]

def clean_title(t):
    return t.rsplit(" - ", 1)[0].strip() if " - " in t else t.strip()

def get_category(title):
    t = title.lower()
    if any(k in t for k in ["sifuna","odm","odinga"]): return "sifuna_odm"
    if any(k in t for k in ["mosiria","sakaja","nairobi"]): return "nairobi_mosiria"
    if any(k in t for k in ["tongaren","bungoma","ndalu ni kwetu"]): return "tongaren"
    if any(k in t for k in ["kitale","trans nzoia","natembeya"]): return "kitale"
    if any(k in t for k in ["hack","ecitizen","data leak","cyber","dark web"]): return "cyber"
    if any(k in t for k in ["gachagua","ruto","raila","election","2027","parliament","president"]): return "politics"
    if any(k in t for k in ["football","harambee","athletics","marathon"]): return "sports"
    if any(k in t for k in ["shilling","fuel","price","economy","tax","m-pesa","bank","jobs"]): return "economy"
    if any(k in t for k in ["flood","accident","fire","killed","hospital","disease"]): return "breaking"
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
    if len(txt) < 40:
        return ""
    h = clean_title(entry.title)
    # Google News puts headline + source inside summary - remove it
    if txt.startswith(h):
        txt = txt[len(h):].strip()
    # Remove trailing source like "The Star, Kenya" at end
    txt = re.sub(r'\s+(The Star|Daily Nation|Citizen Digital|BBC|Pulse Kenya|The Standard|KNA|Tuko|Capital FM|KBC)[, ]?.*$', '', txt).strip()
    # If summary still starts with headline words, cut first sentence if it duplicates headline
    if txt[:40].lower() in h.lower() or h[:40].lower() in txt.lower():
        parts = re.split(r'(?<=[.!?])\s+', txt)
        if len(parts) > 1:
            txt = " ".join(parts[1:]).strip()
    if len(txt) < 40:
        return ""
    parts = re.split(r'(?<=[.!?])\s+', txt)
    short = " ".join(parts[:2]).strip()
    if len(short) > 350: short = short[:350].rsplit(" ",1)[0] + "."
    return short

def get_real_photo(entry, link):
    # 1. Try image inside RSS feed itself - skip Google logo
    try:
        if entry.get("media_content"):
            for m in entry["media_content"]:
                u = m.get("url","")
                if u and u.startswith("http") and "google" not in u.lower() and "logo" not in u.lower() and "picsum" not in u: return u
        if entry.get("enclosures"):
            for e in entry["enclosures"]:
                u = e.get("href","") or e.get("url","")
                if u and u.startswith("http") and "google" not in u.lower() and any(x in u.lower() for x in [".jpg",".jpeg",".png",".webp"]): return u
    except: pass
    # 2. Google News link is a redirect - resolve to REAL article first
    try:
        if "news.google.com" in link:
            r = requests.get(link, timeout=15, headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=True)
            real_link = r.url
            if "news.google.com" in real_link or "google.com" in real_link:
                return None
            link = real_link
            html = r.text
        else:
            r = requests.get(link, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            html = r.text
        m = re.search(r'property="og:image"\s+content="([^"]+)"', html) or re.search(r'content="([^"]+)"\s+property="og:image"', html)
        if m:
            u = m.group(1)
            bad = ["logo", "avatar", "google", "icon", "placeholder", "default"]
            if u.startswith("http") and not any(b in u.lower() for b in bad):
                return u
        m2 = re.search(r'name="twitter:image"\s+content="([^"]+)"', html)
        if m2:
            u = m2.group(1)
            if u.startswith("http") and "logo" not in u.lower() and "google" not in u.lower():
                return u
    except Exception as e: print(f"Real photo fetch error: {e}")
    # 3. NO real photo = None, post TEXT ONLY. Never Google logo, never fake photo.
    return None

def download_photo(image_url):
    try:
        r = requests.get(image_url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        if len(r.content) < 5000: return None
        img = Image.open(BytesIO(r.content)).convert("RGB")
        w, h = img.size
        if w > 1080:
            img = img.resize((1080, int(h*1080/w)))
        fn = f"images/real_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(100,999)}.jpg"
        img.save(fn, "JPEG", quality=90)
        return fn
    except Exception as e:
        print(f"Download error: {e}")
        return None

GROUP_TAGS = {
    "tongaren": "Ndalu ni Kwetu | Tongaren | Bungoma | #NdaluNiKwetu #Tongaren #Bungoma #TongarenNiKwetu",
    "sifuna_odm": "ODM | Sifuna | Linda Mwananchi | #Sifuna #ODM #LindaMwananchi #KenyaPolitics",
    "nairobi_mosiria": "Nairobi | Mosiria | Sakaja | #Mosiria #Nairobi #Sakaja #NairobiCounty",
    "kitale": "Kitale | Trans Nzoia | Natembeya | #Kitale #TransNzoia #Natembeya",
    "cyber": "eCitizen Kenya | Cyber Kenya | #eCitizen #CyberKenya #Kenya",
    "politics": "Kenya Politics | 2027 | #KenyaPolitics #Kenya #Ruto #Raila",
    "sports": "Harambee Stars | Kenya Football | #HarambeeStars #KenyaFootball #Kenya",
    "economy": "Kenya Economy | #KenyaEconomy #Unga #FuelPrice #Kenya",
    "breaking": "Breaking Kenya | #BreakingKenya #Kenya",
    "general": "Kenya's Daily | #Kenya #KenyaDaily #KenyaNews",
}

def make_caption(entry, cat):
    h = clean_title(entry.title)
    summary = get_real_summary(entry)
    tags = GROUP_TAGS.get(cat, GROUP_TAGS["general"])
    # NEWS ONLY - headline + real summary + tags. No questions, no MORAL repetition.
    if summary:
        return f"{h}\n\n{summary}\n\n{tags}\n\nKenya's Daily"
    else:
        return f"{h}\n\n{tags}\n\nKenya's Daily"

def post_photo(photo_path, caption):
    with open(photo_path, "rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos",
            files={"source": f}, data={"caption": caption, "access_token": FB_TOKEN}, timeout=60)
    print("FB Photo result:", r.text[:500])
    try:
        j = r.json()
        return "id" in j and "error" not in j
    except: return False

def post_text(caption, link):
    r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/feed",
        data={"message": caption, "link": link, "access_token": FB_TOKEN}, timeout=60)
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
            cat=get_category(title)
            caption=make_caption(e, cat)
            real_url = get_real_photo(e, link)
            ok=False
            used_photo=None
            if real_url:
                local = download_photo(real_url)
                if local and os.path.exists(local):
                    ok=post_photo(local, caption)
                    used_photo=local
            if not ok and not real_url:
                ok=post_text(caption, link)
            if ok:
                print(f"POSTED {'WITH REAL PHOTO' if used_photo else 'TEXT ONLY'}: {title}")
                existing.append({"date":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"title":title,"link":link,"category":cat,"facebook":caption,"twisted_image":used_photo or "","status":"posted"})
                posted+=1
            else:
                print(f"FAILED / SKIPPED FAKE PHOTO: {title}")
            seen.add(title.lower()); seen_links.add(link)
            if posted>=3: break
        if posted>=3: break
    with open("drafts.json","w") as f: json.dump(existing,f,indent=2)
    print(f"Done. Posted {posted}")

if __name__=="__main__":
    main()
