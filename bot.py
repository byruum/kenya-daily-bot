# bot.py - Kenya's Daily V8 FINAL - ONE CODE - REAL PHOTO FIX
import feedparser, json, os, requests, re, html, time, subprocess
from datetime import datetime, timezone, timedelta
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

os.makedirs("images", exist_ok=True)
FB_PAGE_ID = os.getenv("FB_PAGE_ID")
FB_TOKEN = os.getenv("FB_PAGE_TOKEN")

# REAL SOURCES FIRST - Google News LAST (Google gives fake logo photo)
FEEDS = [
    ("https://citizen.digital/feed/", 1),
    ("https://nation.africa/kenya/rss", 1),
    ("https://www.tuko.co.ke/rss.xml", 1),
    ("https://www.the-star.co.ke/rss", 1),
    ("https://news.google.com/rss/search?q=Sifuna+OR+Linda+Mwananchi+OR+Mayuba&hl=en-KE&gl=KE&ceid=KE:en", 2),
    ("https://news.google.com/rss/search?q=IEBC+Kenya+OR+2027+election+Kenya&hl=en-KE&gl=KE&ceid=KE:en", 2),
    ("https://news.google.com/rss/search?q=Kenya+fuel+price+OR+tax+OR+budget+KSh&hl=en-KE&gl=KE&ceid=KE:en", 2),
    ("https://news.google.com/rss/search?q=Kenya+politics+OR+Parliament+Kenya&hl=en-KE&gl=KE&ceid=KE:en", 2),
]

def clean_title(t):
    t = html.unescape(t or "")
    t = re.sub(r'^(Kenya News Agency|KNA|Citizen|Nation|Star|Standard)\s*[-|:]*\s*', '', t, flags=re.I)
    if " - " in t:
        left, right = t.rsplit(" - ", 1)
        if len(left) < 40: t = right
    return t.strip()

def normalize_title(t):
    t = (t or "").lower()
    t = re.sub(r'[^a-z0-9 ]', '', t)
    return " ".join(t.split()[:8])

def clean_html(s):
    if not s: return ""
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    return re.sub(r'\s+', ' ', s).strip()

def fix_sentence(s):
    s = (s or "").strip()
    if not s: return ""
    s = s[0].upper() + s[1:] if len(s) > 1 else s.upper()
    if not s.endswith(('.', '!', '?')): s += '.'
    return s

def is_fake_photo(url):
    if not url: return True
    u = url.lower()
    bad = ["google", "logo", "placeholder", "default", "icon", "gstatic", "news.google", "lh3.google"]
    return any(b in u for b in bad)

def get_feed_image(e):
    # Try RSS media thumbnail first - this is REAL photo, not Google logo
    try:
        if e.get("media_content"):
            for m in e.media_content:
                if m.get("url") and not is_fake_photo(m["url"]): return m["url"]
        if e.get("media_thumbnail"):
            for m in e.media_thumbnail:
                if m.get("url") and not is_fake_photo(m["url"]): return m["url"]
        if e.get("links"):
            for l in e.links:
                if l.get("type", "").startswith("image") and not is_fake_photo(l.get("href","")):
                    return l["href"]
        # Enclosures
        if e.get("enclosures"):
            for en in e.enclosures:
                if en.get("href") and not is_fake_photo(en["href"]): return en["href"]
    except: pass
    return None

def fetch_article(link):
    try:
        r = requests.get(link, timeout=20, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"})
        page = r.text
        photo = None
        m = re.search(r'property="og:image"\s+content="([^"]+)"', page)
        if m and not is_fake_photo(m.group(1)): photo = m.group(1)
        paras = re.findall(r'<p[^>]*>(.*?)</p>', page, re.DOTALL | re.I)
        out = []
        for p in paras:
            txt = clean_html(p)
            if len(txt) < 50: continue
            if any(x in txt.lower() for x in ["subscribe","newsletter","advertisement","cookie","copyright","sign up","follow us"]): continue
            if txt not in out: out.append(txt)
            if len(out) >= 3: break
        return out, photo
    except: return [], None

def download_photo(url):
    try:
        if is_fake_photo(url): print(f"SKIP FAKE PHOTO: {url[:60]}"); return None
        r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        if len(r.content) < 8000: print("PHOTO TOO SMALL - SKIP"); return None
        img = Image.open(BytesIO(r.content)).convert("RGB")
        # Reject tiny logos / square Google icons
        if img.size[0] < 300 or img.size[1] < 200: print(f"PHOTO TOO SMALL {img.size} - SKIP"); return None
        w,h = img.size
        if w > 1080: img = img.resize((1080, int(h*1080/w)))
        fn = f"images/photo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        draw = ImageDraw.Draw(img)
        draw.rectangle([0,0,img.size[0],40], fill=(0,0,0))
        try: f = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
        except: f = ImageFont.load_default()
        draw.text((10, 8), "KDaily | Kenya's Daily", fill=(255,255,255), font=f)
        img.save(fn, "JPEG", quality=90)
        return fn
    except Exception as e: print(f"PHOTO FAIL: {e}"); return None

def download_video_from_source(article_url):
    try:
        r = requests.get(article_url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        page = r.text
        m = re.search(r'property="og:video[^"]*"\s+content="([^"]+\.mp4[^"]*)"', page)
        if not m: m = re.search(r'"videoUrl"\s*:\s*"([^"]+\.mp4[^"]*)"', page)
        if not m: m = re.search(r'src="([^"]+\.mp4[^"]*)"', page)
        if not m: print("NO SOURCE VIDEO - will make photo video"); return None
        video_url = m.group(1).replace("\\/", "/")
        vr = requests.get(video_url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
        if len(vr.content) < 100000: return None
        with open("source_video.mp4", "wb") as f: f.write(vr.content)
        print(f"AUTO DOWNLOADED VIDEO: {len(vr.content)//1024//1024} MB")
        return "source_video.mp4"
    except Exception as e: print(f"SOURCE DOWNLOAD FAILED: {e}"); return None

def auto_edit_video(inp):
    out = f"edited_{datetime.now().strftime('%H%M%S')}.mp4"
    if os.path.exists("logo.png"):
        cmd = ["ffmpeg","-y","-i",inp,"-i","logo.png","-filter_complex","[0:v]crop=ih*9/16:ih,scale=720:1280,setsar=1[v];[1:v]scale=140:-1[logo];[v][logo]overlay=W-w-15:15[outv]","-map","[outv]","-map","0:a?","-c:v","libx264","-preset","veryfast","-c:a","aac",out]
    else:
        cmd = ["ffmpeg","-y","-i",inp,"-vf","crop=ih*9/16:ih,scale=720:1280","-c:v","libx264","-preset","veryfast","-c:a","aac",out]
    subprocess.run(cmd, check=True)
    return out if os.path.exists(out) else None

def make_video_from_news(photo_path, title):
    img = Image.open(photo_path).convert("RGB")
    img = img.resize((720, 1280))
    draw = ImageDraw.Draw(img)
    try:
        f_title = ImageFont.truetype("DejaVuSans-Bold.ttf", 32)
        f_small = ImageFont.truetype("DejaVuSans-Bold.ttf", 24)
    except:
        f_title = ImageFont.load_default(); f_small = f_title
    draw.rectangle([0, 0, 720, 50], fill=(0, 0, 0))
    draw.rectangle([0, 1080, 720, 1280], fill=(0, 0, 0))
    draw.text((20, 10), "KDaily", fill=(255, 215, 0), font=f_small)
    words = title[:90].split()
    lines, cur = [], ""
    for w in words:
        if len(cur + " " + w) > 30: lines.append(cur); cur = w
        else: cur = (cur + " " + w).strip()
    if cur: lines.append(cur)
    y = 1100
    for line in lines[:3]:
        draw.text((20, y), line, fill=(255, 255, 255), font=f_title); y += 40
    final_img = f"final_{datetime.now().strftime('%H%M%S')}.jpg"
    img.save(final_img, "JPEG", quality=90)
    out = f"auto_{datetime.now().strftime('%H%M%S')}.mp4"
    cmd = ["ffmpeg","-y","-loop","1","-i",final_img,"-vf","scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,zoompan=z='min(zoom+0.0015,1.2)':d=450:s=720x1280:fps=30","-t","15","-c:v","libx264","-pix_fmt","yuv420p", out]
    subprocess.run(cmd, check=True)
    return out if os.path.exists(out) else None

def post_photo(path, caption):
    with open(path,"rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos", files={"source":f}, data={"caption":caption,"access_token":FB_TOKEN}, timeout=60)
    print(r.text[:300]); return r.json().get("id") if r.ok else None

def post_text(caption):
    r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/feed", data={"message":caption,"access_token":FB_TOKEN}, timeout=60)
    print(r.text[:300]); return r.json().get("id") if r.ok else None

def post_reel(path, caption):
    with open(path, "rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/video_reels", files={"video_file": f}, data={"description": caption, "access_token": FB_TOKEN}, timeout=900)
    print(r.text[:400]); j = r.json()
    if j.get("id"): return j.get("id")
    with open(path, "rb") as f:
        r2 = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos", files={"source": f}, data={"description": caption, "access_token": FB_TOKEN}, timeout=900)
    print("FALLBACK:", r2.text[:300]); return r2.json().get("id") if r2.ok else None

def post_first_comment(pid, text):
    try: requests.post(f"https://graph.facebook.com/v19.0/{pid}/comments", data={"message":text,"access_token":FB_TOKEN}, timeout=60)
    except: pass

def add_engagement(caption, title):
    caption = re.sub(r'https?://\S+', '', caption).strip()
    hook = clean_title(title).upper()
    if not caption.upper().startswith(hook[:30]): caption = f"{hook}\n\n{caption}"
    caption += "\n\nDo you believe this? Comment YES or NO 👇\nFollow Kenya's Daily for updates.\n#Kenya #KenyasDaily #KenyaNews"
    return caption

def main():
    print("V8 FINAL - REAL PHOTO FIX")
    history = set()
    if os.path.exists("posted_history.json"):
        try:
            with open("posted_history.json") as f:
                for x in json.load(f): history.add(normalize_title(x))
        except: pass
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=24)
    all_items = []
    for url, priority in FEEDS:
        try:
            feed = feedparser.parse(url)
            for e in feed.entries[:10]:
                if e.get("title") and e.get("link"):
                    pub = None
                    try:
                        if e.get("published_parsed"): pub = datetime.fromtimestamp(time.mktime(e.published_parsed), tz=timezone.utc)
                    except: pass
                    if pub and pub < cutoff: continue
                    e["_pub"] = pub or datetime.min.replace(tzinfo=timezone.utc)
                    e["_priority"] = priority
                    all_items.append(e)
        except Exception as ex: print(f"FEED FAIL {ex}")
    # Sort: Real sources first, then newest
    all_items.sort(key=lambda x: (x.get("_priority", 2), x.get("_pub", datetime.min.replace(tzinfo=timezone.utc))), reverse=False)
    # Actually sort by priority asc, then pub desc - do two-step
    all_items.sort(key=lambda x: x.get("_pub", datetime.min.replace(tzinfo=timezone.utc)), reverse=True)
    all_items.sort(key=lambda x: x.get("_priority", 2))
    print(f"Found {len(all_items)} most recent in last 24h")
    for e in all_items:
        title = clean_title(e.title)
        if normalize_title(title) in history: continue
        if len(title) < 15: continue
        paras, photo_url = fetch_article(e.link)
        # Prefer RSS image if article photo is fake/missing
        feed_img = get_feed_image(e)
        if is_fake_photo(photo_url) and feed_img: photo_url = feed_img
        if is_fake_photo(photo_url): photo_url = feed_img
        # Build caption WITHOUT fake filler
        if paras:
            detail = fix_sentence(paras[0])
            detail2 = fix_sentence(paras[1]) if len(paras) > 1 else ""
            body = f"{fix_sentence(title)}\n\n{detail}\n\n{detail2}".strip()
        else:
            # No detail scraped - use title only + summary from RSS if exists
            rss_summary = clean_html(e.get("summary", ""))[:300]
            if len(rss_summary) > 60: body = f"{fix_sentence(title)}\n\n{fix_sentence(rss_summary)}"
            else: body = fix_sentence(title)
        caption = add_engagement(body, title)
        pid = None
        src_video = download_video_from_source(e.link)
        if src_video:
            try:
                edited = auto_edit_video(src_video)
                if edited: pid = post_reel(edited, caption)
            except Exception as ex: print(f"EDIT SOURCE FAILED: {ex}")
        if not pid and photo_url:
            local = download_photo(photo_url)
            if local:
                try:
                    vid = make_video_from_news(local, title)
                    if vid: pid = post_reel(vid, caption)
                except Exception as ex: print(f"MAKE VIDEO FAILED: {ex}")
                if not pid: pid = post_photo(local, caption)
        # If photo was fake, SKIP this article and try next one with real photo
        # Don't post text-only with Google logo
        if not pid and not photo_url:
            print(f"SKIP - NO REAL PHOTO for: {title[:60]} - trying next")
            continue
        if not pid: pid = post_text(caption)
        if pid:
            time.sleep(3)
            post_first_comment(pid, f"Full story here: {e.link}\nWhat do you think? YES or NO?")
            history.add(normalize_title(title))
            with open("posted_history.json","w") as f: json.dump(sorted(list(history))[-100:], f, indent=2)
            print(f"POSTED: {title} ID: {pid}")
            return
    print("NO NEW POST - All recent already posted")

if __name__ == "__main__":
    main()
