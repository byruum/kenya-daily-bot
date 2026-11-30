# post.py - KDaily - V2.1 MERGED - FULL
# Fixes: 1) Real photo/video only, NO twisted, NO picsum, NO Google  2) NO link  3) Only mark posted if FB REALLY succeeds  4) Skip old fake drafts  5) KDaily watermark burned in for monetization

import requests
import os
import json
from PIL import Image, ImageDraw, ImageFont

token = os.getenv("FB_PAGE_TOKEN") or os.getenv("PAGE_ACCESS_TOKEN")
page_id = os.getenv("FB_PAGE_ID") or os.getenv("PAGE_ID")

print(f"DEBUG Using Page ID: {page_id}")
print(f"DEBUG Token starts with: {str(token)[:10] if token else 'NONE'}")

def add_kdaily_to_photo(path):
    # Burns KDaily fixed text into photo for monetization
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

found = False
for d in drafts:
    if d.get('status') != 'approved':
        continue

    title = d.get('title','')
    link = d.get('link','')
    # SKIP OLD FAKE DRAFTS - picsum, google, MY TAKE, MORAL
    if "google" in link.lower() or "picsum" in link.lower():
        print(f"SKIP OLD FAKE (Google/picsum link): {title}")
        d['status'] = 'skipped_old_fake'
        continue
    fb_text = d.get('facebook','') or d.get('caption','')
    if "MY TAKE" in fb_text or "MORAL:" in fb_text or "picsum" in fb_text.lower():
        print(f"SKIP OLD FAKE (MY TAKE/MORAL): {title}")
        d['status'] = 'skipped_old_fake'
        continue

    found = True
    print(f"Posting: {title}")
    print(f"Category: {d.get('category')}")

    # NO LINK - never add Source: link, never add Google link
    caption = fb_text.strip()
    # Ensure KDaily fixed text for monetization
    if "KDaily" not in caption:
        caption = f"KDaily | Kenya Trending\n\n{caption}"

    fb_success = False

    # 1. FACEBOOK - REAL PHOTO / VIDEO ONLY - field is 'image' from new bot.py
    photo_path = d.get('image') or d.get('twisted_image') or ""
    # Only use if it is a real file, NOT picsum / twisted fake / clean_ fake
    is_real_file = photo_path and os.path.exists(photo_path) and "twisted" not in photo_path and "picsum" not in photo_path.lower() and "clean_" not in photo_path and "google" not in photo_path.lower()

    if is_real_file and photo_path.lower().endswith(".mp4"):
        print(f"Posting REAL video with KDaily: {photo_path}")
        try:
            with open(photo_path, "rb") as vid_file:
                fb = requests.post(
                    f"https://graph.facebook.com/v19.0/{page_id}/videos",
                    files={"source": vid_file},
                    data={"description": caption, "access_token": token},
                    timeout=120
                )
            print("FB Video:", fb.text[:500])
            j = fb.json()
            if "id" in j and "error" not in j:
                fb_success = True
            else:
                print("FB Video failed")
        except Exception as e:
            print(f"FB Video Error: {e}")

    elif is_real_file:
        print(f"Posting REAL photo with KDaily: {photo_path}")
        try:
            # Add KDaily watermark before posting
            photo_path = add_kdaily_to_photo(photo_path)
            with open(photo_path, "rb") as img_file:
                fb = requests.post(
                    f"https://graph.facebook.com/v19.0/{page_id}/photos",
                    files={"source": img_file},
                    data={"caption": caption, "access_token": token},
                    timeout=60
                )
            print("FB Photo:", fb.text[:500])
            j = fb.json()
            if "id" in j and "error" not in j:
                fb_success = True
            else:
                print("FB Photo failed")
        except Exception as e:
            print(f"FB Photo Error: {e}")
    else:
        print("No real photo/video - will post TEXT ONLY, NO LINK")

    # 2. FACEBOOK - Fallback: TEXT ONLY - NO LINK
    if not fb_success:
        fb = requests.post(
            f"https://graph.facebook.com/v19.0/{page_id}/feed",
            data={"message": caption, "access_token": token},
            timeout=30
        )
        print("FB Text:", fb.text[:500])
        try:
            j = fb.json()
            if "id" in j and "error" not in j:
                fb_success = True
        except: pass

    # 3. ONLY mark posted if Facebook REALLY succeeded
    if fb_success:
        d['status'] = 'posted'
        print("SUCCESS - Marked as posted")
    else:
        print("FAILED - Keeping as approved, NOT marking posted - check token expired?")
        d['status'] = 'approved'

    break

if not found:
    print("No approved draft found - all remaining are old fake / already posted")
    for d in drafts:
        if d.get('status') == 'pending_review':
            print(f" - PENDING: {d.get('title')} - change to 'approved' to post it")

with open("drafts.json", "w") as f:
    json.dump(drafts, f, indent=2)
