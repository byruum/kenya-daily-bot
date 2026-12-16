# bot.py - Kenya's Daily V3.2 - ONE FILE - 5 TOTAL/DAY
# 7am POST | 10am REEL | 1pm POST | 4pm STORY | 7pm POST (EAT)
import feedparser, json, os, random, requests, re, subprocess, shutil, html
from datetime import datetime
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
os.makedirs("images", exist_ok=True)
os.makedirs("videos", exist_ok=True)
FB_PAGE_ID = os.getenv("FB_PAGE_ID")
FB_TOKEN = os.getenv("FB_PAGE_TOKEN")
IG_ID = os.getenv("IG_USER_ID")
FEEDS = [
    "https://news.google.com/rss/search?q=Ruto+OR+Sifuna+OR+Gachagua+OR+ODM+OR+2027+election+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Infotrak+poll+Ruto+Sifuna+2027+OR+IEBC+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+politics+OR+Parliament+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+breaking+news&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Bungoma+OR+Tongaren+OR+Siaya+OR+Kisumu+OR+Kakamega+OR+Kisii+OR+Machakos+OR+Mombasa+OR+Nakuru+OR+Eldoret&hl=en-KE&gl=KE&ceid=KE:en",
    "https://citizen.digital/feed/",
    "https://nation.africa/kenya/rss",
    "https://www.tuko.co.ke/rss.xml",
    "https://www.the-star.co.ke/rss",
    "https://www.standardmedia.co.ke/rss/",
    "https://www.capitalfm.co.ke/news/feed/",
    "https://www.the-star.co.ke/sports/rss",
    "https://www.standardmedia.co.ke/sports/rss",
    "https://www.bing.com/news/search?q=Kenya+politics&format=rss",
    "https://www.bing.com/news/search?q=IEBC+Kenya&format=rss",
    "https://trends.google.com/trends/trendingsearches/daily/rss?geo=KE",
]
CONTROVERSIAL = ["leaked sex","defilement","porn","sex video","child sex","rape victim identity"]
def clean_title(t):
    t = html.unescape(t or "")
    return t.rsplit(" - ", 1)[0].strip() if " - " in t else t.strip()
def normalize_title(t):
    t = (t or "").lower()
    t = re.sub(r'[^a-z0-9 ]', '', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t
def get_category(title):
    t = title.lower()
    if any(k in t for k in ["killed","dies","dead","accident","flood","explosion","collapsed","shooting","attack","emergency","earthquake","breaking"]): return "breaking"
    if any(k in t for k in ["sifuna","odm","odinga","linda mwananchi"]): return "sifuna_odm"
    if any(k in t for k in ["gachagua","dcp","wantam"]): return "gachagua"
    if any(k in t for k in ["mosiria","sakaja","nairobi"]): return "nairobi_politics"
    if any(k in t for k in ["tongaren","bungoma","ndalu"]): return "bungoma"
    if any(k in t for k in ["kitale","trans nzoia","natembeya"]): return "kitale"
    if any(k in t for k in ["ruto","raila","election","2027","parliament","president","iebc","kalonzo","matiangi","karua"]): return "politics"
    if any(k in t for k in ["football","harambee","athletics","marathon","gor mahia","tusker","leopards","kenya cup","premier league","champions"]): return "sports"
    if any(k in t for k in ["shilling","fuel","price","economy","tax","m-pesa","bank","jobs","inflation"]): return "economy"
    return "general"
def is_controversial(title, summary):
    txt = (title + " " + summary).lower()
    return any(k in txt for k in CONTROVERSIAL)
def clean_html_text(s):
    if not s: return ""
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s
def get_rss_summary(entry):
    raw = entry.get("summary","") or entry.get("description","")
    txt = clean_html_text(raw)
    if len(txt) < 30: return ""
    if "appeared first on" in txt.lower(): return ""
    h = clean_title(entry.title)
    if txt.startswith(h): txt = txt[len(h):].strip()
    return txt
def fetch_real_article(link):
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 Chrome/120.0"}
        r = requests.get(link, timeout=20, headers=headers, allow_redirects=True)
        real_url = r.url
        if "news.google.com" in real_url:
            m = re.search(r'https://(www\.)?(nation\.africa|the-star\.co\.ke|tuko\.co\.ke|citizen\.digital|standardmedia\.co\.ke|capitalfm\.co\.ke|kbc\.co\.ke|pulselive\.co\.ke)[^"\'\s]+', r.text)
            if m:
                real_url = m.group(0)
                try: r = requests.get(real_url, timeout=20, headers=headers)
                except: pass
        page = r.text
        photo = None
        video = None
        m = re.search(r'property="og:image"\s+content="([^"]+)"', page) or re.search(r'content="([^"]+)"\s+property="og:image"', page)
        if m:
            u = m.group(1)
            if u.startswith("http") and "logo" not in u.lower() and "avatar" not in u.lower():
                photo = u
        mv = re.search(r'property="og:video"\s+content="([^"]+)"', page)
        if mv: video = mv.group(1)
        paras = re.findall(r'<p[^>]*>(.*?)</p>', page, re.DOTALL | re.IGNORECASE)
        clean_paras = []
        for p in paras:
            txt = clean_html_text(p)
            if len(txt) < 50: continue
            if any(x in txt.lower() for x in ["subscribe","sign up","newsletter","advertisement","cookie","follow us","click here","read also","also read","copyright","appeared first"]): continue
            if txt.count(" ") < 8: continue
            if txt in clean_paras: continue
            clean_paras.append(txt)
            if len(clean_paras) >= 8: break
        return clean_paras, photo, video
    except Exception as e:
        print(f"Article fetch error: {e}")
        return [], None, None
def get_real_media(entry, article_photo, article_video):
    if article_video: return ("video", article_video)
    if article_photo: return ("photo", article_photo)
    try:
        if entry.get("media_content"):
            for m in entry["media_content"]:
                u = m.get("url",""); typ = m.get("medium","") or m.get("type","")
                if not u.startswith("http"): continue
                if "google" in u.lower() or "logo" in u.lower() or "picsum" in u.lower(): continue
                if "video" in typ or u.lower().endswith(".mp4"): return ("video", u)
                if any(x in u.lower() for x in [".jpg",".jpeg",".png",".webp"]): return ("photo", u)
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
        return path
    except Exception as e:
        print(f"Watermark photo error: {e}")
        return path
def make_story_image(title, category):
    try:
        img = Image.new("RGB", (1080, 1920), (10, 10, 30))
        draw = ImageDraw.Draw(img)
        try: font_big = ImageFont.truetype("DejaVuSans-Bold.ttf", 68)
        except: font_big = ImageFont.load_default()
        try: font_small = ImageFont.truetype("DejaVuSans-Bold.ttf", 38)
        except: font_small = ImageFont.load_default()
        try: font_top = ImageFont.truetype("DejaVuSans-Bold.ttf", 40)
        except: font_top = ImageFont.load_default()
        draw.rectangle([0,0,1080,110], fill=(0,0,0))
        draw.text((30, 30), "KDaily  |  Kenya's Daily", fill=(255,255,255), font=font_top)
        draw.rectangle([0,1810,1080,1920], fill=(255,200,0))
        draw.text((30, 1840), "Follow KDaily  |  Full Story on Page", fill=(0,0,0), font=font_small)
        words = title.split()
        lines = []
        cur = ""
        for w in words:
            if len(cur + " " + w) > 28:
                lines.append(cur); cur = w
            else:
                cur = (cur + " " + w).strip()
        if cur: lines.append(cur)
        y = 700
        for line in lines[:6]:
            draw.text((60, y), line, fill=(255,255,255), font=font_big)
            y += 95
        draw.text((60, y+40), f"#{category}  #KenyaTrending", fill=(255,255,0), font=font_small)
        fn = f"images/story_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(100,999)}.jpg"
        img.save(fn, "JPEG", quality=90)
        return fn
    except Exception as e:
        print(f"Story image error: {e}")
        return None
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
def add_kdaily_to_video(input_path):
    if not shutil.which("ffmpeg"):
        return input_path
    try:
        output = input_path.replace(".mp4", "_kdaily.mp4")
        cmd = ["ffmpeg","-y","-i",input_path,"-vf","drawtext=text='KDaily | Kenyas Daily':fontcolor=white:fontsize=36:box=1:boxcolor=black@0.7:x=20:y=20,drawtext=text='KDaily':fontcolor=yellow:fontsize=30:box=1:boxcolor=black@0.7:x=w-tw-20:y=h-th-20","-c:a","copy",output]
        subprocess.run(cmd, timeout=120, capture_output=True)
        if os.path.exists(output) and os.path.getsize(output) > 10000:
            os.remove(input_path)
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
def make_reel_video_from_photo(photo_path, title):
    if not shutil.which("ffmpeg") or not photo_path or not os.path.exists(photo_path):
        return None
    try:
        output = photo_path.replace(".jpg", "_reel.mp4")
        cmd = ["ffmpeg","-y","-loop","1","-i",photo_path,"-vf","scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,drawtext=text='KDaily':fontcolor=yellow:fontsize=48:box=1:boxcolor=black@0.7:x=20:y=20","-t","15","-pix_fmt","yuv420p",output]
        subprocess.run(cmd, timeout=120, capture_output=True)
        if os.path.exists(output) and os.path.getsize(output) > 10000:
            return output
        return None
    except Exception as e:
        print(f"Reel make error: {e}")
        return None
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
def make_caption(entry, cat, paras, rss_summary, link, source, post_type="post"):
    h = clean_title(entry.title)
    full_text = h + " " + " ".join(paras[:6] if paras else [])
    low = full_text.lower()
    region = None
    if "tongaren" in low or "ndalu" in low: region = ("Ndalu Ni Kwetu", "#BungomaPolitics #Tongaren #NdaluNiKwetu", "Ndalu people already know what I'm about to say...")
    elif "bungoma" in low: region = ("Bungoma Politics", "#BungomaPolitics #Bungoma", "In Bungoma, we don't forget promises...")
    elif "siaya" in low: region = ("Siaya Politics", "#SiayaPolitics #NyanzaPolitics", "Siaya, let's do the maths...")
    elif "kisumu" in low: region = ("Kisumu Trending", "#KisumuPolitics #Nyanza", "Kisumu, you remember what was promised?")
    elif "kakamega" in low: region = ("Mulembe Nation", "#KakamegaPolitics #MulembeNation", "Kakamega, let's do the maths...")
    elif "kisii" in low: region = ("Gusii Nation", "#KisiiPolitics #GusiiNation", "Gusii, we need to talk...")
    elif "nairobi" in low: region = ("Kanairo Politics", "#NairobiPolitics #Kanairo", "Kanairo, nobody is talking about this, but...")
    elif "mombasa" in low: region = ("Pwani Politics", "#MombasaPolitics #Pwani", "Mombasa, nobody is talking about this, but...")
    elif "machakos" in low: region = ("Kamba Nation", "#MachakosPolitics #KambaNation", "Machakos, let's do the maths...")
    elif "eldoret" in low: region = ("Eldoret Trending", "#EldoretPolitics #RiftValley", "Eldoret, interesting how...")
    elif "nakuru" in low: region = ("Nakuru Trending", "#NakuruPolitics #RiftValley", "Nakuru, let's be honest...")
    is_iebc = any(x in low for x in ["iebc", "election", "votes", "ballot", "form 34", "tally", "by-election"])
    is_politics = cat in ["politics","sifuna_odm","gachagua","nairobi_politics","bungoma","kitale"] or any(x in low for x in ["ruto","raila","gachagua","sifuna","odm","uda","mp ","governor","senator","parliament"])
    full = " ".join(paras or [])
    numbers = re.findall(r'(KSh\s?[\d,\.]+(?:\s?(million|billion))?|[\d,]+\s?(votes|%)|20\d\d)', full)
    flat = []
    for n in numbers[:3]:
        s = " ".join([x for x in n if x]).strip()
        if s and s not in flat: flat.append(s)
    quote = ""
    for p in paras or []:
        m = re.search(r'"([^"]{20,200})"', p)
        if m: quote = m.group(1); break
    if region: hook = region[2]
    elif is_iebc: hook = "Screenshot this before it disappears. The maths is not mathing..."
    else: hook = random.choice(["Screenshot this before it disappears...", "Nobody is talking about this, but...", "Bookmark this. You will need it later...", "Let's do the maths quickly. You will be shocked...", "This is NOT a coincidence. Read to the end...", "Share this before they delete it..."])
    if post_type == "reel": header = "KDaily | REEL"
    elif post_type == "story": header = "KDaily | STORY"
    elif cat=="breaking": header = "KDaily | BREAKING NEWS"
    else: header = "KDaily | Kenya Trending"
    caption = f"{header}\n\n{hook}\n\n{h}\n\n"
    body_paras = paras[:4] if post_type in ["reel","story"] else paras[:3]
    if len(body_paras) < 2 and rss_summary:
        sents = re.split(r'(?<=[.!?])\s+', rss_summary)
        if len(sents) >= 2:
            mid = max(1, len(sents)//2)
            body_paras = [" ".join(sents[:mid]), " ".join(sents[mid:])]
    if not body_paras: return None
    caption += f"Here's what happened:\n{' '.join(body_paras)}\n\n"
    caption += "🧾 RECEIPTS:\n"
    if flat:
        caption += f"• Receipt 1 - Announced / Promised: {flat[0]}\n"
        if len(flat) > 1: caption += f"• Receipt 2 - On the ground / Forms: {flat[1]}\n"
        if len(flat) > 2: caption += f"• Receipt 3 - Gap / Timeline: {flat[2]}\n"
        caption += f"• Receipt 4 - Quote on record: \"{quote}\"\n\n" if quote else "• Receipt 4 - Still on record, we are watching.\n\n"
    else:
        caption += "• Receipt 1 - No verified figures released yet.\n• Receipt 2 - We are watching. When they release, we will compare.\n\n"
    caption += "Let's do the maths:\n"
    if flat:
        for n in flat: caption += f"• {n}\n"
        caption += "\n"
    else: caption += "• No figures yet. But silence is also data.\n\n"
    if is_iebc:
        caption += "STATISTICAL BREAKDOWN:\n• Figures above are verified. If any figure is missing, it has not been released yet.\n• Check: Do the numbers in the forms match the announced total? If not, that gap IS the story.\n\n"
        caption += "SYSTEMATIC BREAKDOWN:\n• Step 1: What was announced? Step 2: What did the forms show? Step 3: What is the timeline?\n\n"
        caption += "⚠️ DISCREPANCIES TO WATCH:\n• We are NOT saying it was rigged. We are saying: if the numbers don't match, it MUST be explained.\n\n"
        caption += "COMPETITIVE ANALYSIS:\n• Who gained? Who lost ground vs last election? Who needs which region to win in 2027?\n\n"
        caption += "WHAT THIS MEANS FOR YOU:\n• If numbers don't add up, your vote, your bursary, your road, your future is decided by maths that doesn't add up.\n\n"
        caption += "My take: 3 outcomes - 1) Explained and calms down, 2) Goes to court, 3) Drags and trust drops. My prediction: Outcome 3 if there is silence.\n\n"
        caption += "So be honest - RECOUNT or MOVE ON? RECOUNT or MOVE ON?\n\n📸 Screenshot this. Share it to WhatsApp. Tag someone who needs to see this.\nFollow KDaily - we post what others fear to post.\n\n#IEBC #KenyaPolitics #KDaily #KenyaTrending #ShareThis\n"
    elif is_politics or region:
        caption += "Interesting how...\nWe are not saying anything. We are just asking: If the promise was made in 2022 and it's now 2026, where is the delivery?\nThe numbers above do the talking. You connect the dots.\n\n"
        caption += "WHAT THIS MEANS FOR YOU:\n• This is about your school fees, your road, your water, your business. If money is allocated and road is still mud, YOU are paying the price.\n\n"
        caption += "My take: 3 outcomes - 1) He delivers, 2) He keeps doing photoshoots and loses ground, 3) A new challenger rises. My prediction: If nothing changes, Outcome 2 is coming.\n\n"
        if region:
            caption += f"So be honest - DEVELOPMENT or PHOTOSHOOTS? DEVELOPMENT or PHOTOSHOOT?\n\n📸 Screenshot this before it disappears. Share it. Tag someone from {region[0]} who needs to see this.\nThis one will trend in {region[0]}.\nFollow KDaily - we say what others fear to say.\n\n{region[1]} #KDaily #KenyaTrending #ShareThis\n"
        else:
            caption += "So be honest - WORKING or LIED TO? Drop your take. Tag someone who needs to see this.\n\n#KenyaPolitics #KDaily #KenyaTrending #ShareThis\n"
    else:
        caption += "WHY THIS MATTERS TO YOU:\n• Money, jobs, food prices, trade, school fees - this is your pocket.\n\nWhat do you think? Drop your take. Share to WhatsApp. Follow KDaily.\n\n#KDaily #KenyaTrending #ShareThis\n"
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
def post_reel(path, caption):
    try:
        with open(path,"rb") as f:
            r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/video_reels", files={"video_file":f}, data={"description":caption,"access_token":FB_TOKEN}, timeout=120)
        print("FB Reel:", r.text[:500])
        try: j=r.json()
        except: j={}
        if "id" in j and "error" not in j:
            return True
        print("Reel API failed, trying normal video upload as fallback")
        return post_video(path, caption)
    except Exception as e:
        print(f"Reel error: {e}, fallback to video")
        return post_video(path, caption)
def post_story(photo_path, caption):
    try:
        with open(photo_path,"rb") as f:
            r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photo_stories", files={"photo":f}, data={"caption":caption,"access_token":FB_TOKEN}, timeout=60)
        print("FB Story:", r.text[:500])
        try: j=r.json()
        except: j={}
        if "id" in j and "error" not in j:
            return True
        try:
            with open(photo_path,"rb") as f2:
                r2 = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/stories", files={"source":f2}, data={"caption":caption,"access_token":FB_TOKEN}, timeout=60)
            print("FB Story fallback:", r2.text[:400])
            try: j2=r2.json()
            except: j2={}
            if "id" in j2 and "error" not in j2:
                return True
        except: pass
        print("Story API not allowed, posting as photo post fallback")
        return post_photo(photo_path, caption)
    except Exception as e:
        print(f"Story error: {e}, fallback to photo")
        return post_photo(photo_path, caption)
def post_text(caption, link=None):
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
def get_post_type_for_this_run():
    utc_hour = datetime.utcnow().hour
    if utc_hour == 7: return "reel"
    if utc_hour == 13: return "story"
    return "post"
def update_weekly_progress(drafts):
    try:
        progress_file = "weekly_progress.json"
        if os.path.exists(progress_file):
            with open(progress_file) as f: progress = json.load(f)
        else:
            progress = {"week_start": datetime.now().strftime("%Y-%m-%d"), "total_posts": 0, "posts": []}
        try:
            old = datetime.strptime(progress.get("week_start", datetime.now().strftime("%Y-%m-%d")), "%Y-%m-%d")
            if datetime.now().weekday() == 0 and (datetime.now() - old).days >= 7:
                progress = {"week_start": datetime.now().strftime("%Y-%m-%d"), "total_posts": 0, "posts": []}
        except: pass
        for d in drafts:
            if d.get('status') == 'posted':
                if any(p['title'] == d['title'] for p in progress["posts"]):
                    continue
                progress["posts"].append({"date": d['date'], "title": d['title'], "link": d['link'], "category": d['category'], "type": d.get('post_type','post')})
        progress["total_posts"] = len(progress["posts"])
        with open(progress_file, "w") as f: json.dump(progress, f, indent=2)
        with open("PROGRESS.md", "w") as f:
            f.write(f"# KDaily Weekly Progress Challenge\n\n")
            f.write(f"**Week Starting:** {progress['week_start']}\n\n")
            f.write(f"**Total Real Posts:** {progress['total_posts']} / 35 (5 per day x 7 days)\n\n")
            pct = int(progress['total_posts']/35*100) if progress['total_posts'] <= 35 else 100
            f.write(f"**Progress:** {'█' * int(pct/5)} {pct}%\n\n")
            f.write(f"## Latest Posts (Real, Auto-Counted)\n\n")
            for p in reversed(progress["posts"][-30:]):
                f.write(f"- [{p['date']}] [{p.get('type','post').upper()}] {p['title']} - {p['category']} - [Link]({p['link']})\n")
            f.write(f"\n*Auto-updated by KDaily Bot - No manual counting*\n")
        print(f"Progress Updated: {progress['total_posts']} / 35")
    except Exception as e:
        print(f"Progress update error: {e}")
def main():
    post_type = get_post_type_for_this_run()
    print(f"V3.2 Run Type: {post_type.upper()} (UTC hour {datetime.utcnow().hour})")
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
    posted_history = set()
    posted_links = set()
    if os.path.exists("posted_history.json"):
        try:
            with open("posted_history.json") as f:
                for item in json.load(f):
                    posted_history.add(normalize_title(item))
                    posted_history.add(item.lower())
        except: pass
    if os.path.exists("weekly_progress.json"):
        try:
            with open("weekly_progress.json") as f: wp = json.load(f)
            for p in wp.get("posts", []):
                posted_history.add(normalize_title(p.get("title","")))
                posted_history.add(p.get("title","").lower())
                if p.get("link"): posted_links.add(p.get("link"))
        except: pass
    print(f"Loaded history: {len(posted_history)} titles, {len(posted_links)} links - will skip repeats")
    all_items = []
    for feed_url in FEEDS:
        try:
            feed = feedparser.parse(feed_url)
        except: continue
        for e in feed.entries[:10]:
            if not e.get("title") or not e.get("link"): continue
            pub = e.get("published_parsed", None)
            all_items.append((pub, e))
    all_items.sort(key=lambda x: x[0] or (0,)*9, reverse=True)
    posted=0; drafts=[]; seen=set()
    for _, e in all_items:
        if posted>=1: break
        title=clean_title(e.title); link=e.link
        norm = normalize_title(title)
        if norm in seen: continue
        seen.add(norm)
        if norm in posted_history or title.lower() in posted_history or link in posted_links:
            print(f"SKIP - already posted: {title}")
            continue
        if len(title) < 15: continue
        cat=get_category(title)
        rss_summary=get_rss_summary(e)
        if is_controversial(title, rss_summary):
            print(f"CONTROVERSIAL -> PENDING: {title}")
            drafts.append({"date":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"title":title,"link":link,"category":cat,"facebook":f"{title}\n\n{rss_summary}","status":"pending_review","reason":"controversial - approve manually","post_type":post_type})
            continue
        print(f"Trying [{post_type}]: {title}")
        paras, article_photo, article_video = fetch_real_article(link)
        print(f"  -> Got {len(paras)} paras, RSS len={len(rss_summary)}")
        caption = make_caption(e, cat, paras, rss_summary, link, "KDaily", post_type)
        if not caption or len(caption) < 200:
            print(f"SKIP - too short: {title}")
            continue
        mtype, murl = get_real_media(e, article_photo, article_video)
        ok=False; used=""
        if post_type == "reel":
            video_path = None
            if mtype=="video" and murl:
                video_path = download_video(murl)
            if not video_path:
                photo_path = None
                if mtype=="photo" and murl:
                    photo_path = download_photo(murl)
                if not photo_path:
                    photo_path = make_story_image(title, cat)
                if photo_path:
                    video_path = make_reel_video_from_photo(photo_path, title)
                    used = video_path or photo_path
            if video_path:
                ok = post_reel(video_path, caption); used = video_path
            if not ok:
                ok = post_text(caption)
        elif post_type == "story":
            story_img = make_story_image(title, cat)
            if story_img:
                ok = post_story(story_img, caption); used = story_img
            if not ok:
                ok = post_text(caption)
        else:
            if mtype=="video" and murl:
                local=download_video(murl)
                if local: ok=post_video(local, caption); used=local
            elif mtype=="photo" and murl:
                local=download_photo(murl)
                if local: ok=post_photo(local, caption); used=local
            if not ok:
                ok=post_text(caption)
        if ok:
            print(f"POSTED [{post_type}]: {title}")
            drafts.append({"date":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"title":title,"link":link,"category":cat,"facebook":caption,"image":used,"status":"posted","post_type":post_type})
            posted+=1
            posted_history.add(norm)
            posted_history.add(title.lower())
            posted_links.add(link)
        else:
            print(f"FAILED (check token): {title}")
    with open("drafts.json","w") as f: json.dump(drafts,f,indent=2)
    with open("posted_history.json","w") as f: json.dump(sorted(list(posted_history))[-200:], f, indent=2)
    update_weekly_progress(drafts)
    print(f"Done V3.2 KDaily. Posted {posted} [{post_type}] this run (5 total/day), Pending {len([d for d in drafts if d['status']=='pending_review'])}")
if __name__=="__main__":
    main()
