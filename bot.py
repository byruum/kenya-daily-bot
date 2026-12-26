# bot.py - Kenya's Daily V6.0 - NEWS + VIDEO AUTOPOST, FIXED FOR VIEWS
import feedparser, json, os, requests, re, html, time, subprocess
from datetime import datetime, timezone, timedelta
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

BLOCKED_PHRASES = ["automated queries", "can't process your request", "to protect our users", "unusual traffic", "verify you are human", "are you a robot", "captcha", "please verify", "access denied", "403 forbidden", "enable javascript", "enable cookies", "but your computer", "your computer or network", "sending automated", "we can't process"]

def is_blocked_text(s):
    return any(p in (s or "").lower() for p in BLOCKED_PHRASES)

def strip_kna(t):
    if not t: return ""
    t = t.strip()
    t = re.sub(r'^(Kenya News Agency|KNA|KBC|KTN|NTV|Citizen|The Star|Standard)\s*[-|:–—\.]*\s*', '', t, flags=re.IGNORECASE)
    t = re.sub(r'^Kenya News Agency\s*-\s*\.\.\s*', '', t, flags=re.IGNORECASE)
    t = re.sub(r'^Kenya News Agency\s*-\s*', '', t, flags=re.IGNORECASE)
    t = re.sub(r'^\.\.\s*', '', t)
    t = re.sub(r'^(KNA|KBC)\s+', '', t, flags=re.IGNORECASE)
    t = re.sub(r'^By\s+[A-Z][a-z]+(\s+[A-Z][a-z]+){0,2}\s*[-|:–—]\s*', '', t)
    t = re.sub(r'^[A-Z][a-z]+,\s*(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}\s*[-|:–—]\s*', '', t)
    return t.strip()

def clean_title(t):
    t = html.unescape(t or "")
    t = strip_kna(t)
    if " - " in t:
        left, right = t.rsplit(" - ", 1)
        if len(left) < 40 and any(x in left.lower() for x in ["kenya news", "kna", "citizen", "nation", "star", "standard", "daily nation"]):
            t = right
    t = strip_kna(t)
    return t.strip()

def normalize_title(t):
    t = strip_kna(t or "")
    t = t.lower()
    t = re.sub(r'[^a-z0-9 ]', '', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return " ".join(t.split()[:8])

def clean_html(s):
    if not s: return ""
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = re.sub(r'\s+', ' ', s).strip()
    s = strip_kna(s)
    s = re.sub(r'\s*-\s*Facebook\.?\s*$', '', s, flags=re.IGNORECASE)
    s = re.sub(r'\s*Photo by [^.]*\.\s*', ' ', s, flags=re.IGNORECASE)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def fix_sentence(s):
    s = strip_kna((s or "").strip())
    if not s: return ""
    s = re.sub(r'\s*-\s*Facebook\.?\s*$', '', s, flags=re.IGNORECASE)
    s = re.sub(r'\s*Photo by [^.]*\.?', '', s, flags=re.IGNORECASE)
    s = re.sub(r'^(but|and|so|because)\s+', '', s, flags=re.IGNORECASE)
    s = s[0].upper() + s[1:] if len(s) > 1 else s.upper()
    if not s.endswith(('.', '!', '?')): s += '.'
    s = re.sub(r'Ksh\.?\s*', 'KSh ', s, flags=re.IGNORECASE)
    return s

def is_junk_para(txt):
    low = txt.lower().strip()
    if low.startswith(("photo by", "photo:", "image by", "caption:", "credit:", "courtesy")): return True
    if low in ["2026.", "2025.", "2026", "facebook.", "- facebook."]: return True
    if re.match(r'^\d{4}\.?$', low): return True
    if len(txt) < 40: return True
    if "facebook." in low and len(txt) < 60: return True
    return False

def fetch_article(link):
    try:
        r = requests.get(link, timeout=20, headers={"User-Agent":"Mozilla/5.0"}, allow_redirects=True)
        if r.status_code in [403, 429, 503] or is_blocked_text(r.text[:3000]):
            return [], None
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
            if is_blocked_text(txt): continue
            if is_junk_para(txt): continue
            if txt.lower().startswith(("kna", "kenya news agency", "by ", "photo:", "caption:")): continue
            if any(x in txt.lower() for x in ["subscribe","newsletter","advertisement","cookie","follow us","read also","copyright","appeared first"]): continue
            if any(txt.lower()[:60] in x.lower() for x in out): continue
            if txt in out: continue
            out.append(txt)
            if len(out) >= 5: break
        return out, photo
    except: return [], None

def overlap(a, b):
    def words(s):
        s = (s or "").lower()
        s = re.sub(r'[^a-z0-9 ]', '', s)
        return set(s.split())
    wa, wb = words(a), words(b)
    if not wa or not wb: return 0
    return len(wa & wb) / max(1, min(len(wa), len(wb)))

def get_sentences(title, paras, rss):
    candidates = []
    for p in paras:
        if is_blocked_text(p) or is_junk_para(p): continue
        candidates.extend(re.split(r'(?<=[.!?])\s+', p))
    if rss and not is_blocked_text(rss):
        candidates.extend(re.split(r'(?<=[.!?])\s+', clean_html(rss)))
    out = []
    seen = set()
    for s in candidates:
        s_clean = fix_sentence(s)
        if len(s_clean) < 30: continue
        if is_blocked_text(s_clean) or is_junk_para(s_clean): continue
        key = re.sub(r'[^a-z0-9]', '', s_clean.lower())
        if key in seen: continue
        seen.add(key)
        if overlap(s_clean, title) > 0.75: continue
        if any(overlap(s_clean, x) > 0.70 for x in out): continue
        out.append(s_clean)
        if len(out) >= 3: break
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
    title = fix_sentence(clean_title(entry.title))
    full = " ".join(paras) if paras else rss
    if is_blocked_text(full): return None
    low = (title + " " + full).lower()
    voice = pick_voice(low)
    figures = extract_figures(full)
    quote = extract_quote(paras)
    new_sents = get_sentences(title, paras, rss)
    if len(new_sents) < 1:
        rss_clean = clean_html(rss)
        if len(rss_clean) > 40 and overlap(rss_clean, title) < 0.75:
            new_sents = [fix_sentence(rss_clean)]
        else:
            return f"{title}\n\nMore details to follow as this story develops."
    detail = new_sents[0]
    detail2 = new_sents[1] if len(new_sents) > 1 else ""
    detail3 = new_sents[2] if len(new_sents) > 2 else ""
    recovered = ""
    m = re.search(r'(recovered|seized|found with|confiscated)[^.]{10,150}', full, re.IGNORECASE)
    if m:
        rec = fix_sentence(m.group(0).strip())
        if not is_blocked_text(rec) and overlap(rec, detail) < 0.65 and overlap(rec, detail2) < 0.65:
            recovered = rec
    # V6: Build body only - Hook + CTA added in main()
    if voice == "aoko":
        post = f"{title}\n\n{detail}"
        if detail2: post += f"\n\n{detail2}"
        if quote: post += f"\n\n\"{quote}\""
        if recovered: post += f"\n\n{recovered}"
        return post
    if voice == "nyakundi":
        post = f"{title}\n\n{detail}"
        if detail2: post += f"\n\n{detail2}"
        if detail3: post += f"\n\n{detail3}"
        if recovered: post += f"\n\n{recovered}"
        if figures: post += f"\n\n{', '.join(figures)}."
        if quote: post += f"\n\n\"{quote}\""
        return post
    if voice == "data":
        post = f"{title}\n\n{detail}"
        if detail2: post += f"\n\n{detail2}"
        if figures: post += f"\n\n{', '.join(figures)}."
        return post
    if voice == "pauline":
        post = f"{title}\n\n{detail}"
        if detail2: post += f"\n\nIn simple terms, {detail2[0].lower() + detail2[1:] if detail2 else ''}"
        if recovered: post += f"\n\n{recovered}"
        return post
    if voice == "human":
        post = f"{title}\n\n{detail}"
        if detail2: post += f"\n\n{detail2}"
        post += "\n\nRest in peace."
        return post
    return f"{title}\n\n{detail}"

def add_engagement(caption, title):
    # V6: Hook + Question + Follow - NO LINK in caption
    caption = caption.strip()
    # Remove any link that slipped in
    caption = re.sub(r'https?://\S+', '', caption).strip()
    caption = re.sub(r'\n{3,}', '\n\n', caption)
    hook = clean_title(title).upper()
    # If caption already starts with title, don't duplicate hook
    if caption.upper().startswith(hook[:30]):
        final = caption
    else:
        final = f"{hook}\n\n{caption}"
    final += "\n\nDo you believe this? Comment YES or NO 👇\nFollow Kenya's Daily for updates.\n#Kenya #KenyasDaily #KenyaNews"
    return final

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
    try:
        j = r.json()
        return j.get("id")
    except: return None

def post_text(caption):
    r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/feed", data={"message":caption,"access_token":FB_TOKEN}, timeout=60)
    print(r.text[:400])
    try:
        j = r.json()
        return j.get("id")
    except: return None

def post_first_comment(post_id, comment_text):
    # V6: Link goes here, NOT in post
    try:
        r = requests.post(f"https://graph.facebook.com/v19.0/{post_id}/comments", data={"message":comment_text,"access_token":FB_TOKEN}, timeout=60)
        print("FIRST COMMENT:", r.text[:300])
        return "id" in r.json()
    except Exception as e:
        print("COMMENT FAILED:", e)
        return False

def get_pub_time(entry):
    try:
        if entry.get("published_parsed"):
            return datetime.fromtimestamp(time.mktime(entry.published_parsed), tz=timezone.utc)
        if entry.get("updated_parsed"):
            return datetime.fromtimestamp(time.mktime(entry.updated_parsed), tz=timezone.utc)
    except: pass
    return None

# ===== VIDEO FROM DRIVE - V6 NO BLUR, CLEAN 9:16 =====
def edit_video_from_drive(link, logo="logo.png"):
    m = re.search(r'/d/([a-zA-Z0-9_-]+)', link)
    if not m:
        m = re.search(r'id=([a-zA-Z0-9_-]+)', link)
    if not m:
        print("BAD DRIVE LINK - use Drive /file/d/ link")
        return None
    file_id = m.group(1)
    inp = "input_large.mp4"
    out = "output_edited.mp4"
    print(f"Downloading video {file_id}...")
    subprocess.run(["gdown", f"https://drive.google.com/uc?id={file_id}", "-O", inp], check=True)
    if not os.path.exists(inp):
        print("DOWNLOAD FAILED - Set Drive Share to Anyone with link")
        return None
    print(f"Downloaded {os.path.getsize(inp)//1024//1024} MB - Editing CLEAN 9:16...")
    # V6 FIX: NO boxblur - clean crop only
    if os.path.exists(logo):
        cmd = ["ffmpeg","-y","-i",inp,"-i",logo,"-filter_complex",
        "[0:v]crop=ih*9/16:ih,scale=720:1280,setsar=1[v];"
        "[1:v]scale=140:-1[logo];[v][logo]overlay=W-w-15:15[outv]",
        "-map","[outv]","-map","0:a?","-c:v","libx264","-preset","veryfast","-c:a","aac",out]
    else:
        cmd = ["ffmpeg","-y","-i",inp,"-vf","crop=ih*9/16:ih,scale=720:1280","-c:v","libx264","-preset","veryfast","-c:a","aac",out]
    subprocess.run(cmd, check=True)
    print(f"EDITED CLEAN: {out}")
    return out

def post_reel(path, caption):
    # V6: Post as Reel for max reach
    with open(path, "rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/video_reels",
            files={"video_file": f},
            data={"description": caption, "access_token": FB_TOKEN}, timeout=900)
    print(r.text[:500])
    try:
        j = r.json()
        return j.get("id")
    except: return None

def post_video_fallback(path, caption):
    # Fallback if Reels endpoint fails
    with open(path, "rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos", files={"source": f}, data={"description": caption, "access_token": FB_TOKEN}, timeout=900)
    print(r.text[:500])
    try: return r.json().get("id")
    except: return None

def main():
    print("V6.0 NEWS + VIDEO AUTOPOST - FIXED FOR VIEWS")
    # VIDEO MODE - if link is set, do video only and stop
    video_link = os.getenv("VIDEO_DRIVE_LINK")
    video_caption_raw = os.getenv("VIDEO_CAPTION", "Kenya's Daily | Video from today. Follow for full coverage.")
    if video_link:
        print(f"VIDEO MODE: {video_link}")
        # V6: Add engagement to video caption too
        video_caption = video_caption_raw.strip()
        if "YES or NO" not in video_caption:
            video_caption += "\n\nDo you believe this? Comment YES or NO 👇\nFollow Kenya's Daily for updates.\n#Kenya #KenyasDaily"
        edited = edit_video_from_drive(video_link)
        if edited:
            post_id = post_reel(edited, video_caption)
            if not post_id:
                print("REEL FAILED - trying normal video...")
                post_id = post_video_fallback(edited, video_caption)
            print(f"VIDEO POSTED: {post_id is not None} ID: {post_id}")
        else:
            print("VIDEO FAILED")
        return

    history = set()
    hist_size = 0
    if os.path.exists("posted_history.json"):
        try:
            with open("posted_history.json") as f:
                data = json.load(f)
                hist_size = len(data)
                for x in data: history.add(normalize_title(x))
        except: pass
    print(f"HISTORY SIZE: {hist_size}")
    if hist_size > 100:
        print("HISTORY TOO BIG - trimming to last 50")
        history = set(list(history)[-50:])

    all_items = []
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=72)
    skipped_old = skipped_posted = 0
    for url in FEEDS:
        try:
            feed = feedparser.parse(url)
            print(f"FEED {url[:50]} -> {len(feed.entries)} entries")
            for e in feed.entries[:15]:
                if e.get("title") and e.get("link"):
                    pub = get_pub_time(e)
                    if pub and pub < cutoff:
                        skipped_old += 1
                        continue
                    e["_pub"] = pub or datetime.min.replace(tzinfo=timezone.utc)
                    all_items.append(e)
        except Exception as ex:
            print(f"FEED FAILED: {url[:50]} - {ex}")

    all_items.sort(key=lambda x: x.get("_pub", datetime.min.replace(tzinfo=timezone.utc)), reverse=True)
    print(f"Found {len(all_items)} items in last 72h, skipped_old={skipped_old}, history={len(history)}")

    posted = 0
    for e in all_items:
        if posted >= 1: break
        title = clean_title(e.title)
        if normalize_title(title) in history:
            skipped_posted += 1
            print(f"SKIP - ALREADY POSTED: {title}")
            continue
        if len(title) < 15: continue
        rss = clean_html(e.get("summary","") or e.get("description",""))
        paras, photo_url = fetch_article(e.link)
        caption_raw = build_human_post(e, paras, rss)
        if not caption_raw: continue
        for bad in ["Watch who goes quiet now", "On record:", "Figures:", "Numbers:", "Number to remember:", "Kenya News Agency", "KNA", "automated queries", "to protect our users", "can't process your request", "but your computer", "Photo by", "- Facebook", "Facebook."]:
            caption_raw = caption_raw.replace(bad, "").strip()
        caption_raw = re.sub(r'\n{3,}', '\n\n', caption_raw)
        if is_blocked_text(caption_raw): continue

        # V6: Add Hook + Question, Remove Link
        caption = add_engagement(caption_raw, title)
        first_comment = f"Full story here: {e.link}\nWhat do you think? YES or NO?"

        post_id = None
        if photo_url:
            local = download_photo(photo_url)
            if local:
                post_id = post_photo(local, caption)
        if not post_id:
            post_id = post_text(caption)

        if post_id:
            # V6: Link in comment
            time.sleep(3)
            post_first_comment(post_id, first_comment)
            history.add(normalize_title(title))
            with open("posted_history.json","w") as f: json.dump(sorted(list(history))[-100:], f, indent=2)
            print(f"POSTED: {title} - ID: {post_id}")
            posted = 1
        else:
            print(f"FAILED TO POST TO FB - check FB_PAGE_ID / FB_PAGE_TOKEN: {title}")

    print(f"SUMMARY: posted={posted}, skipped_already={skipped_posted}, skipped_old={skipped_old}, total_candidates={len(all_items)}")
    if posted == 0: print("NO POST - See SUMMARY above.")
    print(f"Done. Posted {posted}")

if __name__ == "__main__":
    main()
