# bot.py - Kenya's Daily - Kenya Trending
# Tag ONLY famous groups from county, NOT county name
# BREAKING = tag ALL famous groups

import feedparser, json, os, random, requests, re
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
    "https://news.google.com/rss/search?q=Breaking+Kenya+OR+Breaking+News+Kenya+OR+Accident+Kenya+OR+Flood+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Trending+Kenya+OR+Viral+Kenya+OR+Breaking+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Ruto+OR+Raila+OR+Sifuna+OR+Gachagua&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+football+OR+Harambee+Stars&hl=en-KE&gl=KE&ceid=KE:en",
]

def clean_title(t):
    return t.rsplit(" - ", 1)[0].strip() if " - " in t else t.strip()

def get_category(title):
    t = title.lower()
    if any(k in t for k in ["breaking","killed","dies","dead","accident","flood","fire","explosion","collapsed","shooting","attack","hospital","emergency"]): return "breaking"
    if any(k in t for k in ["sifuna","odm","odinga"]): return "sifuna_odm"
    if any(k in t for k in ["mosiria","sakaja","nairobi"]): return "nairobi_mosiria"
    if any(k in t for k in ["tongaren","bungoma","ndalu ni kwetu"]): return "tongaren"
    if any(k in t for k in ["kitale","trans nzoia","natembeya"]): return "kitale"
    if any(k in t for k in ["hack","ecitizen","data leak","cyber","dark web"]): return "cyber"
    if any(k in t for k in ["gachagua","ruto","raila","election","2027","parliament","president"]): return "politics"
    if any(k in t for k in ["football","harambee","athletics","marathon"]): return "sports"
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
    # Google News puts headline + source inside summary - remove it
    if txt.startswith(h):
        txt = txt[len(h):].strip()
    # Remove source like "The Star, Kenya" ANYWHERE, not just end
    txt = re.sub(r'\s*(The Star, Kenya|The Star|Daily Nation|Citizen Digital|BBC|Pulse Kenya|The Standard|KNA|Tuko|Capital FM|KBC)\s*', ' ', txt).strip()
    # If still starts with headline words, cut first sentence
    if txt[:40].lower() in h.lower() or h[:40].lower() in txt.lower():
        parts = re.split(r'(?<=[.!?])\s+', txt)
        if len(parts) > 1: txt = " ".join(parts[1:]).strip()
    if len(txt) < 40: return ""
    parts = re.split(r'(?<=[.!?])\s+', txt)
    short = " ".join(parts[:2]).strip()
    if len(short) > 350: short = short[:350].rsplit(" ",1)[0] + "."
    return short

def get_real_photo(entry, link):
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
    try:
        if "news.google.com" in link:
            r = requests.get(link, timeout=15, headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=True)
            real_link = r.url
            if "news.google.com" in real_link or "google.com" in real_link: return None
            link = real_link
            html = r.text
        else:
            r = requests.get(link, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            html = r.text
        m = re.search(r'property="og:image"\s+content="([^"]+)"', html) or re.search(r'content="([^"]+)"\s+property="og:image"', html)
        if m:
            u = m.group(1)
            bad = ["logo", "avatar", "google", "icon", "placeholder", "default"]
            if u.startswith("http") and not any(b in u.lower() for b in bad): return u
        m2 = re.search(r'name="twitter:image"\s+content="([^"]+)"', html)
        if m2:
            u = m2.group(1)
            if u.startswith("http") and "logo" not in u.lower() and "google" not in u.lower(): return u
    except Exception as e: print(f"Real photo fetch error: {e}")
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

# ===== FAMOUS GROUPS ONLY - NOT county name =====
COUNTY_GROUPS = {
    "nairobi": "Nairobi Gossip Club | Nairobi Trending | Nairobi County Updates | #NairobiGossipClub #NairobiTrending #NairobiCountyUpdates #KenyaTrending",
    "mombasa": "Mombasa County Updates | Pwani Trending | Mombasa Gossip | #MombasaCountyUpdates #PwaniTrending #MombasaGossip #KenyaTrending",
    "kisumu": "Kisumu Dala | Luo Nation | Kisumu Trending | #KisumuDala #LuoNation #KisumuTrending #KenyaTrending",
    "nakuru": "Nakuru Trending | Nakuru County Updates | #NakuruTrending #NakuruCountyUpdates #KenyaTrending",
    "eldoret": "Eldoret Trending | Uasin Gishu Updates | Eldoret Gossip | #EldoretTrending #UasinGishuUpdates #EldoretGossip #KenyaTrending",
    "uasin gishu": "Eldoret Trending | Uasin Gishu Updates | Eldoret Gossip | #EldoretTrending #UasinGishuUpdates #EldoretGossip #KenyaTrending",
    "kiambu": "Kiambu Trending | Kiambu County Updates | #KiambuTrending #KiambuCountyUpdates #KenyaTrending",
    "machakos": "Machakos Trending | Machakos County Updates | #MachakosTrending #MachakosCountyUpdates #KenyaTrending",
    "kajiado": "Kajiado Trending | Maasai Trending | #KajiadoTrending #MaasaiTrending #KenyaTrending",
    "meru": "Meru Trending | Meru County Updates | #MeruTrending #MeruCountyUpdates #KenyaTrending",
    "nyeri": "Nyeri Trending | Nyeri County Updates | #NyeriTrending #NyeriCountyUpdates #KenyaTrending",
    "kakamega": "Kakamega Trending | Kakamega County Updates | #KakamegaTrending #KakamegaCountyUpdates #KenyaTrending",
    "bungoma": "Ndalu ni Kwetu | Bungoma Today | Tongaren Ni Kwetu | #NdaluNiKwetu #BungomaToday #TongarenNiKwetu #KenyaTrending",
    "tongaren": "Ndalu ni Kwetu | Bungoma Today | Tongaren Ni Kwetu | #NdaluNiKwetu #BungomaToday #TongarenNiKwetu #KenyaTrending",
    "ndalu": "Ndalu ni Kwetu | Bungoma Today | Tongaren Ni Kwetu | #NdaluNiKwetu #BungomaToday #TongarenNiKwetu #KenyaTrending",
    "kitale": "Kitale Trending | Trans Nzoia Updates | Kitale Gossip | #KitaleTrending #TransNzoiaUpdates #KitaleGossip #KenyaTrending",
    "trans nzoia": "Kitale Trending | Trans Nzoia Updates | Kitale Gossip | #KitaleTrending #TransNzoiaUpdates #KitaleGossip #KenyaTrending",
    "kericho": "Kericho Trending | Kericho County Updates | #KerichoTrending #KerichoCountyUpdates #KenyaTrending",
    "kisii": "Kisii Trending | Gusii Trending | Kisii County Updates | #KisiiTrending #GusiiTrending #KisiiCountyUpdates #KenyaTrending",
    "migori": "Migori Trending | Migori County Updates | #MigoriTrending #MigoriCountyUpdates #KenyaTrending",
    "homa bay": "Homa Bay Trending | Homa Bay County Updates | #HomaBayTrending #HomaBayCountyUpdates #KenyaTrending",
    "siaya": "Siaya Trending | Siaya County Updates | #SiayaTrending #SiayaCountyUpdates #KenyaTrending",
    "busia": "Busia Trending | Busia County Updates | #BusiaTrending #BusiaCountyUpdates #KenyaTrending",
    "vihiga": "Vihiga Trending | Vihiga County Updates | #VihigaTrending #VihigaCountyUpdates #KenyaTrending",
    "bomet": "Bomet Trending | Bomet County Updates | #BometTrending #BometCountyUpdates #KenyaTrending",
    "nandi": "Nandi Trending | Nandi County Updates | #NandiTrending #NandiCountyUpdates #KenyaTrending",
    "baringo": "Baringo Trending | Baringo County Updates | #BaringoTrending #BaringoCountyUpdates #KenyaTrending",
    "elgeyo": "Elgeyo Marakwet Trending | #ElgeyoMarakwetTrending #KenyaTrending",
    "west pokot": "West Pokot Trending | #WestPokotTrending #KenyaTrending",
    "turkana": "Turkana Trending | #TurkanaTrending #KenyaTrending",
    "marsabit": "Marsabit Trending | #MarsabitTrending #KenyaTrending",
    "isiolo": "Isiolo Trending | #IsioloTrending #KenyaTrending",
    "mandera": "Mandera Trending | #ManderaTrending #KenyaTrending",
    "wajir": "Wajir Trending | #WajirTrending #KenyaTrending",
    "garissa": "Garissa Trending | Garissa County Updates | #GarissaTrending #GarissaCountyUpdates #KenyaTrending",
    "lamu": "Lamu Trending | #LamuTrending #KenyaTrending",
    "kilifi": "Kilifi Trending | Kilifi County Updates | #KilifiTrending #KilifiCountyUpdates #KenyaTrending",
    "kwale": "Kwale Trending | Diani Trending | #KwaleTrending #DianiTrending #KenyaTrending",
    "taita": "Taita Taveta Trending | #TaitaTavetaTrending #KenyaTrending",
    "muranga": "Muranga Trending | #MurangaTrending #KenyaTrending",
    "murang'a": "Muranga Trending | #MurangaTrending #KenyaTrending",
    "kirinyaga": "Kirinyaga Trending | #KirinyagaTrending #KenyaTrending",
    "embu": "Embu Trending | #EmbuTrending #KenyaTrending",
    "tharaka": "Tharaka Nithi Trending | #TharakaNithiTrending #KenyaTrending",
    "nyandarua": "Nyandarua Trending | #NyandaruaTrending #KenyaTrending",
    "nyamira": "Nyamira Trending | #NyamiraTrending #KenyaTrending",
    "narok": "Narok Trending | Maasai Mara Trending | #NarokTrending #MaasaiMaraTrending #KenyaTrending",
    "laikipia": "Laikipia Trending | #LaikipiaTrending #KenyaTrending",
    "samburu": "Samburu Trending | #SamburuTrending #KenyaTrending",
    "makueni": "Makueni Trending | #MakueniTrending #KenyaTrending",
    "kitui": "Kitui Trending | #KituiTrending #KenyaTrending",
}

BREAKING_GROUPS = "Ndalu ni Kwetu | Bungoma Today | Tongaren Ni Kwetu | Nairobi Gossip Club | Nairobi Trending | ODM Updates | Linda Mwananchi | Kitale Trending | Trans Nzoia Updates | Kisumu Dala | Luo Nation | Mombasa County Updates | Pwani Trending | Nakuru Trending | Eldoret Trending | Kiambu Trending | Machakos Trending | Meru Trending | Nyeri Trending | Kakamega Trending | Kisii Trending | Gusii Trending | Migori Trending | Homa Bay Trending | Siaya Trending | Busia Trending | Kenya Politics Updates | Breaking Kenya | #NdaluNiKwetu #BungomaToday #TongarenNiKwetu #NairobiGossipClub #NairobiTrending #ODMUpdates #LindaMwananchi #KitaleTrending #TransNzoiaUpdates #KisumuDala #LuoNation #MombasaCountyUpdates #PwaniTrending #NakuruTrending #EldoretTrending #KiambuTrending #MachakosTrending #MeruTrending #NyeriTrending #KakamegaTrending #KisiiTrending #GusiiTrending #MigoriTrending #HomaBayTrending #SiayaTrending #BusiaTrending #KenyaPoliticsUpdates #BreakingKenya #BreakingNews #KenyaTrending"

def get_groups(title, cat):
    if cat == "breaking":
        t = title.lower()
        for county, groups in COUNTY_GROUPS.items():
            if county in t:
                return groups + " | " + BREAKING_GROUPS
        return BREAKING_GROUPS
    t = title.lower()
    for county, groups in COUNTY_GROUPS.items():
        if county in t:
            return groups
    if cat == "sifuna_odm": return "ODM Updates | Linda Mwananchi | Sifuna Updates | #ODMUpdates #LindaMwananchi #SifunaUpdates #KenyaTrending"
    if cat == "nairobi_mosiria": return COUNTY_GROUPS["nairobi"]
    if cat == "tongaren": return COUNTY_GROUPS["bungoma"]
    if cat == "kitale": return COUNTY_GROUPS["kitale"]
    if cat == "politics": return "Kenya Politics Updates | 2027 Updates | #KenyaPoliticsUpdates #KenyaTrending"
    if cat == "sports": return "Harambee Stars Updates | Kenya Football Trending | #HarambeeStarsUpdates #KenyaFootballTrending #KenyaTrending"
    if cat == "economy": return "Kenya Economy Updates | #KenyaEconomyUpdates #KenyaTrending"
    if cat == "cyber": return "eCitizen Updates | Cyber Kenya | #ECitizenUpdates #CyberKenya #KenyaTrending"
    return "Kenya's Daily | Kenya Trending Updates | #KenyasDaily #KenyaTrendingUpdates #KenyaTrending"

def make_caption(entry, cat):
    h = clean_title(entry.title)
    summary = get_real_summary(entry)
    tags = get_groups(entry.title, cat)
    header = "🚨 BREAKING NEWS | 🇰🇪 Kenya Trending" if cat == "breaking" else "🇰🇪 Kenya Trending"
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
