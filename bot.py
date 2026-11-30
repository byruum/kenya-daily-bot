# bot.py - Kenya's Daily - V2.2 - SERIOUS + ON-TOPIC
# Real Photo OR Real Video + KDaily burned in + Serious caption + Sports/Breaking/Politics + Controversial=pending + Ad slot

import feedparser, json, os, random, requests, re, subprocess, shutil
from datetime import datetime
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

os.makedirs("images", exist_ok=True)
os.makedirs("videos", exist_ok=True)
FB_PAGE_ID = os.getenv("FB_PAGE_ID")
FB_TOKEN = os.getenv("FB_PAGE_TOKEN")
IG_ID = os.getenv("IG_USER_ID")

FEEDS = [
    "https://citizen.digital/feed/",
    "https://www.standardmedia.co.ke/rss/",
    "https://nation.africa/kenya/rss",
    "https://www.tuko.co.ke/rss.xml",
    "https://www.the-star.co.ke/rss",
    "https://www.capitalfm.co.ke/news/feed/",
    "https://kbc.co.ke/feed/",
    "https://www.pulselive.co.ke/rss",
    "https://www.the-star.co.ke/sports/rss",
    "https://www.standardmedia.co.ke/sports/rss",
    "https://www.capitalfm.co.ke/sports/feed/",
]

CONTROVERSIAL = ["accused","alleged","scandal","sex","rape","murder suspect","arrested for","corruption scandal","fake","exposed","leaked sex","defilement","assaulted"]

def clean_title(t):
    return t.rsplit(" - ", 1)[0].strip() if " - " in t else t.strip()

def get_category(title):
    t = title.lower()
    if any(k in t for k in ["killed","dies","dead","accident","flood","explosion","collapsed","shooting","attack","emergency","earthquake","breaking"]): return "breaking"
    if any(k in t for k in ["sifuna","odm","odinga","linda mwananchi"]): return "sifuna_odm"
    if any(k in t for k in ["gachagua","dcp","wantam"]): return "gachagua"
    if any(k in t for k in ["mosiria","sakaja","nairobi"]): return "nairobi_politics"
    if any(k in t for k in ["tongaren","bungoma","ndalu"]): return "bungoma"
    if any(k in t for k in ["kitale","trans nzoia","natembeya"]): return "kitale"
    if any(k in t for k in ["ruto","raila","election","2027","parliament","president"]): return "politics"
    if any(k in t for k in ["football","harambee","athletics","marathon","gor mahia","tusker","leopards","kenya cup","premier league","champions"]): return "sports"
    if any(k in t for k in ["shilling","fuel","price","economy","tax","m-pesa","bank","jobs"]): return "economy"
    return "general"

def is_controversial(title, summary):
    txt = (title + " " + summary).lower()
    return any(k in txt for k in CONTROVERSIAL)

def clean_text(html):
    if not html: return ""
    txt = re.sub(r'<[^>]+>', ' ', html)
    txt = re.sub(r'&nbsp;|&amp;|&quot;|&#39;', ' ', txt)
    txt = re.sub(r'\s+', ' ', txt).strip().replace("Read more","").strip()
    return txt

def get_real_summary(entry):
    raw = entry.get("summary","") or entry.get("description","")
    txt = clean_text(raw)
    if len(txt) < 60: return ""
    low = txt.lower()
    if "appeared first on" in low: return ""
    if low.startswith("the post "): return ""
    h = clean_title(entry.title)
    if txt.startswith(h): txt = txt[len(h):].strip()
    parts = re.split(r'(?<=[.!?])\s+', txt)
    short = " ".join(parts[:2]).strip()
    if len(short) > 320: short = short[:320].rsplit(" ",1)[0] + "."
    return short

def get_real_media(entry):
    try:
        if entry.get("media_content"):
            for m in entry["media_content"]:
                u = m.get("url",""); typ = m.get("medium","") or m.get("type","")
                if not u.startswith("http"): continue
                if "google" in u.lower() or "logo" in u.lower() or "picsum" in u.lower(): continue
                if "video" in typ or u.lower().endswith(".mp4"):
                    return ("video", u)
                if any(x in u.lower() for x in [".jpg",".jpeg",".png",".webp"]):
                    return ("photo", u)
        if entry.get("enclosures"):
            for e in entry["enclosures"]:
                u = e.get("href","") or e.get("url","")
                if not u.startswith("http"): continue
                if "google" in u.lower() or "picsum" in u.lower(): continue
                if u.lower().endswith(".mp4"): return ("video", u)
                if any(x in u.lower() for x in [".jpg",".jpeg",".png",".webp"]): return ("photo", u)
        if entry.get("media_thumbnail"):
            for m in entry["media_thumbnail"]:
                u = m.get("url","")
                if u.startswith("http") and "google" not in u.lower() and "picsum" not in u.lower():
                    return ("photo", u)
    except: pass
    return (None, None)

# ===== KDAILY WATERMARK - PHOTO =====
def add_kdaily_to_photo(path):
    try:
        img = Image.open(path).convert("RGB")
        draw = ImageDraw.Draw(img)
        w,h = img.size
        try: font = ImageFont.truetype("DejaVuSans-Bold.ttf", 32)
        except: font = ImageFont.load_default()
        try: font2 = ImageFont.truetype("DejaVuSans-Bold.ttf", 28)
        except: font2 = ImageFont.load_default()
        draw.rectangle([0,0,w,55], fill=(0,0,0))
        draw.text((15, 10), "KDaily  |  Kenya's Daily", fill=(255,255,255), font=font)
        draw.rectangle([0,h-42,w,h], fill=(0,0,0))
        draw.text((15, h-34), "KDaily", fill=(255,255,0), font=font2)
        img.save(path, "JPEG", quality=90)
        print("KDaily watermark added to photo")
        return path
    except Exception as e:
        print(f"Watermark photo error: {e}")
        return path

def download_photo(url):
    try:
        r = requests.get(url, timeout=20, headers={"User-Agent":"Mozilla/5.0"})
        if len(r.content) < 5000: return None
        if r.content[:5].lower().startswith(b'<svg') or b'<html' in r.content[:500].lower(): return None
        img = Image.open(BytesIO(r.content)).convert("RGB")
        w,h = img.size
        if w > 1080: img = img.resize((1080, int(h*1080/w)))
        fn = f"images/real_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(100,999)}.jpg"
        img.save(fn, "JPEG", quality=90)
        return add_kdaily_to_photo(fn)
    except: return None

# ===== KDAILY WATERMARK - VIDEO =====
def add_kdaily_to_video(input_path):
    if not shutil.which("ffmpeg"):
        print("ffmpeg not found - video will post without burn, caption still has KDaily")
        return input_path
    try:
        output = input_path.replace(".mp4", "_kdaily.mp4")
        cmd = ["ffmpeg","-y","-i",input_path,"-vf","drawtext=text='KDaily | Kenyas Daily':fontcolor=white:fontsize=36:box=1:boxcolor=black@0.7:x=20:y=20,drawtext=text='KDaily':fontcolor=yellow:fontsize=30:box=1:boxcolor=black@0.7:x=w-tw-20:y=h-th-20","-c:a","copy",output]
        subprocess.run(cmd, timeout=120, capture_output=True)
        if os.path.exists(output) and os.path.getsize(output) > 10000:
            os.remove(input_path)
            print("KDaily watermark burned into video - monetization safe")
            return output
        return input_path
    except Exception as e:
        print(f"Watermark video error: {e}")
        return input_path

def download_video(url):
    try:
        r = requests.get(url, timeout=60, headers={"User-Agent":"Mozilla/5.0"}, stream=True)
        if int(r.headers.get("content-length",0)) > 50*1024*1024: return None
        fn = f"videos/real_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(100,999)}.mp4"
        with open(fn,"wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk: f.write(chunk)
        if os.path.getsize(fn) < 10000: os.remove(fn); return None
        return add_kdaily_to_video(fn)
    except: return None

TAGS = {
    "sifuna_odm": "#Sifuna #ODM #LindaMwananchi #KDaily #KenyaTrending",
    "gachagua": "#Gachagua #DCP #Wantam #KDaily #KenyaTrending",
    "nairobi_politics": "#NairobiPolitics #Mosiria #Sakaja #KDaily #KenyaTrending",
    "bungoma": "#NdaluNiKwetu #Bungoma #TongarenNiKwetu #KDaily #KenyaTrending",
    "kitale": "#Kitale #TransNzoia #Natembeya #KDaily #KenyaTrending",
    "politics": "#KenyaPolitics #KDaily #KenyaTrending #Kenya",
    "breaking": "#BreakingKenya #KDaily #KenyaTrending #Kenya",
    "sports": "#KenyaFootball #HarambeeStars #GorMahia #KDaily #KenyaTrending #SportsKenya",
    "economy": "#KenyaEconomy #KDaily #KenyaTrending #Kenya",
    "general": "#KDaily #KenyaTrending #Kenya #KenyasDaily",
}

# ===== NEW V2.2 - SERIOUS + ON-TOPIC CAPTION =====
def get_context_and_question(cat, title):
    if cat == "breaking":
        return ("This is a developing situation. Authorities and witnesses are still confirming the full details, and the impact on those affected is being assessed.", "What more should be done to prevent such incidents?")
    if cat in ["sifuna_odm", "gachagua", "nairobi_politics", "politics"]:
        return ("This development has reignited debate in Kenya's political space. Supporters and critics are weighing in on what it means for leadership, alliances, and the road to 2027.", "Do you think this move strengthens or weakens their political standing?")
    if cat in ["bungoma", "kitale"]:
        return ("For residents on the ground, this is not just national news — it affects local leadership, development, and daily life in the county.", "What should leaders in this region prioritize right now?")
    if cat == "sports":
        return ("Kenyan sports continues to draw national attention, with fans closely following both performance on the field and decisions off it.", "What does this mean for Kenyan sports going forward?")
    if cat == "economy":
        return ("This has direct implications for the cost of living, businesses, and households across Kenya, at a time when many Kenyans are already feeling economic pressure.", "How will this affect ordinary Kenyans in your view?")
    return ("This is a developing story in Kenya, with more details still emerging about what happened and what it means for those affected.", "What is your take on this development?")

def make_caption(entry, cat, viral=False):
    h = clean_title(entry.title)
    summary = get_real_summary(entry)
    tags = TAGS.get(cat, "#KDaily #KenyaTrending #Kenya #KenyasDaily")
    if cat=="breaking": header = "KDaily | BREAKING NEWS"
    elif cat=="sports": header = "KDaily | SPORTS"
    elif viral: header = "KDaily | TRENDING NOW"
    else: header = "KDaily | Kenya Trending"
    
    context, question = get_context_and_question(cat, h)
    
    # SERIOUS STRUCTURE: Header + Headline + Real Summary + Why It Matters + Question + Tags
    caption = f"{header}\n\n{h}\n\n"
    if summary:
        caption += f"{summary}\n\n"
    caption += f"Why it matters: {context}\n\n"
    caption += f"{question} Share your view in the comments — respectfully.\n\n"
    caption += f"{tags}\nFollow KDaily for verified updates."
    return caption

def post_photo(path, caption):
    with open(path,"rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos", files={"source":f}, data={"caption":caption,"access_token":FB_TOKEN}, timeout=60)
    print("FB Photo:", r.text[:400])
    try: j=r.json(); return "id" in j and "error" not in j
    except: return False

def post_video(path, caption):
    with open(path,"rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos", files={"source":f}, data={"description":caption,"access_token":FB_TOKEN}, timeout=120)
    print("FB Video:", r.text[:400])
    try: j=r.json(); return "id" in j and "error" not in j
    except: return False

def post_text(caption):
    r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/feed", data={"message":caption,"access_token":FB_TOKEN}, timeout=60)
    print("FB Text:", r.text[:400])
    try: j=r.json(); return "id" in j and "error" not in j
    except: return False

def post_ad(ad):
    caption = f"KDaily | SPONSORED ADVERTISEMENT\n\n{ad.get('title','')}\n\n{ad.get('text','')}\n\nTo advertise here, WhatsApp KDaily\n\n#Ad #Sponsored #KDaily #KenyaTrending"
    photo = ad.get("image","")
    if photo and os.path.exists(photo):
        add_kdaily_to_photo(photo)
        return post_photo(photo, caption)
    return post_text(caption)

def main():
    try:
        if os.path.exists("drafts.json"): os.remove("drafts.json"); print("Deleted old drafts.json")
    except: pass
    if os.path.exists("ads.json"):
        try:
            with open("ads.json") as f: ads = json.load(f)
            for ad in ads:
                if ad.get("status")=="approved":
                    print(f"Posting AD: {ad.get('title')}")
                    if post_ad(ad): ad["status"]="posted"; print("AD POSTED")
                    break
            with open("ads.json","w") as f: json.dump(ads,f,indent=2)
        except Exception as e: print(f"Ad error: {e}")
    all_items=[]; title_counts={}
    for feed_url in FEEDS:
        try: feed=feedparser.parse(feed_url)
        except: continue
        for e in feed.entries[:8]:
            if not e.get("title") or not e.get("link"): continue
            if "google" in e.link.lower(): continue
            key = clean_title(e.title).lower()[:60]
            title_counts[key]=title_counts.get(key,0)+1
            all_items.append(e)
    def score(e):
        cat=get_category(e.title)
        key=clean_title(e.title).lower()[:60]
        s=title_counts.get(key,0)*10
        if cat=="breaking": s+=20
        if cat in ["sifuna_odm","nairobi_politics","bungoma","kitale"]: s+=5
        if cat=="sports": s+=3
        return s
    all_items.sort(key=score, reverse=True)
    posted=0; drafts=[]; seen=set()
    for e in all_items:
        if posted>=3: break
        title=clean_title(e.title); link=e.link
        if title.lower() in seen: continue
        seen.add(title.lower())
        cat=get_category(title)
        summary=get_real_summary(e)
        if is_controversial(title, summary):
            print(f"CONTROVERSIAL -> PENDING: {title}")
            drafts.append({"date":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"title":title,"link":link,"category":cat,"facebook":make_caption(e,cat),"status":"pending_review","reason":"controversial - approve manually"})
            continue
        viral = title_counts.get(title.lower()[:60],0) >= 2
        caption=make_caption(e, cat, viral=viral)
        mtype, murl = get_real_media(e)
        ok=False; used=""
        if mtype=="video" and murl:
            local=download_video(murl)
            if local: ok=post_video(local, caption); used=local
        elif mtype=="photo" and murl:
            local=download_photo(murl)
            if local: ok=post_photo(local, caption); used=local
        if not ok:
            ok=post_text(caption)
        if ok:
            print(f"POSTED {'VIDEO+KDaily' if mtype=='video' else 'PHOTO+KDaily' if used else 'TEXT+KDaily'} {'VIRAL' if viral else ''}: {title}")
            drafts.append({"date":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"title":title,"link":link,"category":cat,"facebook":caption,"image":used,"status":"posted"})
            posted+=1
        else:
            print(f"FAILED (check token): {title}")
    with open("drafts.json","w") as f: json.dump(drafts,f,indent=2)
    print(f"Done V2.2 KDaily. Posted {posted}, Pending {len([d for d in drafts if d['status']=='pending_review'])}")

if __name__=="__main__":
    main()
