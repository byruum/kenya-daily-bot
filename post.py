# post.py - KDaily V2.3 - REBUILD CAPTION FROM REAL ARTICLE
# Fixes: 1) Posts approved + pending_review (after check) 2) Rebuilds AI caption -> real long caption 3) Adds LINK so FB pulls real thumbnail 4) Only mark posted if FB REALLY succeeds

import requests
import os
import json
import re
import html
from PIL import Image, ImageDraw, ImageFont

token = os.getenv("FB_PAGE_TOKEN") or os.getenv("PAGE_ACCESS_TOKEN")
page_id = os.getenv("FB_PAGE_ID") or os.getenv("PAGE_ID")

print(f"DEBUG Using Page ID: {page_id}")
print(f"DEBUG Token starts with: {str(token)[:10] if token else 'NONE'}")

def clean_html_text(s):
    if not s: return ""
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def fetch_real_article(link):
    """Re-read real article - this kills the AI template"""
    try:
        r = requests.get(link, timeout=20, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36"})
        page = r.text
        paras = re.findall(r'<p[^>]*>(.*?)</p>', page, re.DOTALL | re.IGNORECASE)
        clean_paras = []
        for p in paras:
            txt = clean_html_text(p)
            if len(txt) < 80: continue
            if any(x in txt.lower() for x in ["subscribe","sign up","newsletter","advertisement","cookie","follow us","click here","read also","also read","copyright","appeared first"]): continue
            if txt.count(" ") < 12: continue
            if txt in clean_paras: continue
            clean_paras.append(txt)
            if len(clean_paras) >= 8: break
        return clean_paras
    except Exception as e:
        print(f"Article fetch error: {e}")
        return []

def rebuild_caption(d, paras):
    """If old caption has AI template, rebuild it from real paragraphs"""
    title = d.get('title','')
    link = d.get('link','')
    cat = d.get('category','general')
    if cat=="breaking": header = "KDaily | BREAKING NEWS"
    elif cat=="sports": header = "KDaily | SPORTS"
    else: header = "KDaily | Kenya Trending"

    if not paras:
        return None

    body = paras[:6]
    quote = ""
    for p in body:
        m = re.search(r'"([^"]{20,200})"', p)
        if m:
            quote = m.group(1)
            break

    caption = f"{header}\n\n{title}\n\n"
    for p in body:
        caption += f"{p}\n\n"
    if quote:
        caption += f'"{quote}"\n\n'
    caption += f"Source: Kenya News\nRead full story: {link}\n\n"
    caption += "#KenyaPolitics #KenyaNews #KDaily #KenyaDaily #KenyaTrending\nFollow KDaily for verified updates."
    return caption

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
        print(f"Watermark error: {e}")
        return path

if not os.path.exists("drafts.json"):
    print("No drafts.json found")
    exit()

with open("drafts.json") as f:
    drafts = json.load(f)

# AI template phrases = OLD post, must be rebuilt, not posted as-is
AI_TEMPLATE = ["Why it matters:", "This is a developing situation", "has reignited debate", "This has direct implications", "What do you think", "Share your view", "We are following this story closely", "What is your take", "SHOCK you", "You won't believe", "MY TAKE", "MORAL:", "Full story in comments"]

found = False
for d in drafts:
    # V2.3: bot.py V2.3 already posts directly, so post.py should only handle
    # drafts that are approved OR pending_review that you approved manually.
    # If your bot.py already posted it, skip it.
    if d.get('status') not in ['approved', 'pending_review']:
        continue

    title = d.get('title','')
    link = d.get('link','')
    fb_text = d.get('facebook','') or d.get('caption','')

    # SKIP OLD FAKE
    if "picsum" in link.lower() or "picsum" in fb_text.lower():
        print(f"SKIP OLD FAKE: {title}")
        d['status'] = 'skipped_old_fake'
        continue

    found = True
    print(f"Posting: {title}")
    print(f"Category: {d.get('category')} Link: {link}")

    # REBUILD if caption contains AI template
    is_ai = any(bad in fb_text for bad in AI_TEMPLATE)
    if is_ai:
        print("OLD AI CAPTION DETECTED - rebuilding from real article...")
        paras = fetch_real_article(link)
        new_caption = rebuild_caption(d, paras)
        if new_caption and len(new_caption) >= 400:
            caption = new_caption
            print(f"REBUILT - new length {len(caption)} chars, real paragraphs")
        else:
            print(f"SKIP - could not get real article content for: {title}")
            d['status'] = 'skipped_no_real_content'
            continue
    else:
        caption = fb_text.strip()
        if "KDaily" not in caption:
            caption = f"KDaily | Kenya Trending\n\n{caption}"

    # If caption still has no link, add it - Facebook needs link for real thumbnail
    if link and link not in caption:
        caption += f"\nRead full story: {link}"

    fb_success = False
    photo_path = d.get('image') or d.get('twisted_image') or ""
    is_real_file = photo_path and os.path.exists(photo_path) and "twisted" not in photo_path and "picsum" not in photo_path.lower() and "clean_" not in photo_path and "google" not in photo_path.lower()

    if is_real_file and photo_path.lower().endswith(".mp4"):
        print(f"Posting REAL video: {photo_path}")
        try:
            with open(photo_path, "rb") as vid_file:
                fb = requests.post(f"https://graph.facebook.com/v19.0/{page_id}/videos", files={"source": vid_file}, data={"description": caption, "access_token": token}, timeout=120)
            print("FB Video:", fb.text[:500])
            j = fb.json()
            if "id" in j and "error" not in j:
                fb_success = True
        except Exception as e:
            print(f"FB Video Error: {e}")

    elif is_real_file:
        print(f"Posting REAL photo: {photo_path}")
        try:
            photo_path = add_kdaily_to_photo(photo_path)
            with open(photo_path, "rb") as img_file:
                fb = requests.post(f"https://graph.facebook.com/v19.0/{page_id}/photos", files={"source": img_file}, data={"caption": caption, "access_token": token}, timeout=60)
            print("FB Photo:", fb.text[:500])
            j = fb.json()
            if "id" in j and "error" not in j:
                fb_success = True
        except Exception as e:
            print(f"FB Photo Error: {e}")

    if not fb_success:
        # TEXT + LINK - so Facebook pulls real photo/video thumbnail from article
        print("No real photo/video - posting TEXT + LINK (real thumbnail)")
        fb = requests.post(f"https://graph.facebook.com/v19.0/{page_id}/feed", data={"message": caption, "link": link, "access_token": token}, timeout=30)
        print("FB Text:", fb.text[:500])
        try:
            j = fb.json()
            if "id" in j and "error" not in j:
                fb_success = True
        except: pass

    if fb_success:
        d['status'] = 'posted'
        print("SUCCESS - Marked as posted")
    else:
        print("FAILED - Keeping as approved, NOT marking posted - check token expired?")
        d['status'] = 'approved'
    break

if not found:
    print("No approved / pending draft found")
    for d in drafts:
        if d.get('status') == 'pending_review':
            print(f" - PENDING: {d.get('title')}")

with open("drafts.json", "w") as f:
    json.dump(drafts, f, indent=2)
