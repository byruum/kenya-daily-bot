# post.py - Kenya's Daily - FIXED - ONE CODE
# Fixes: 1) Real photo only, NO twisted  2) NO link, NO Google  3) Only mark posted if FB REALLY succeeds  4) Skip old fake drafts

import requests
import os
import json

token = os.getenv("FB_PAGE_TOKEN") or os.getenv("PAGE_ACCESS_TOKEN")
page_id = os.getenv("FB_PAGE_ID") or os.getenv("PAGE_ID")

print(f"DEBUG Using Page ID: {page_id}")
print(f"DEBUG Token starts with: {str(token)[:10] if token else 'NONE'}")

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
    fb_text = d.get('facebook','')
    if "MY TAKE" in fb_text or "MORAL:" in fb_text or "picsum" in fb_text.lower():
        print(f"SKIP OLD FAKE (MY TAKE/MORAL): {title}")
        d['status'] = 'skipped_old_fake'
        continue

    found = True
    print(f"Posting: {title}")
    print(f"Category: {d.get('category')}")

    # NO LINK - never add Source: link, never add Google link
    caption = fb_text.strip()
    fb_success = False

    # 1. FACEBOOK - REAL PHOTO ONLY - field is 'image' from new bot.py, fallback 'twisted_image' if it is real_*
    photo_path = d.get('image') or d.get('twisted_image') or ""
    # Only use if it is a real photo, NOT picsum / twisted fake
    is_real_photo = photo_path and os.path.exists(photo_path) and "twisted" not in photo_path and "picsum" not in photo_path.lower() and "clean_" not in photo_path

    if is_real_photo:
        print(f"Posting REAL photo: {photo_path}")
        try:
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
        print("No real photo - will post TEXT ONLY, NO LINK")

    # 2. FACEBOOK - Fallback: TEXT ONLY - NO LINK
    if not fb_success:
        fb = requests.post(
            f"https://graph.facebook.com/v19.0/{page_id}/feed",
            data={"message": caption, "access_token": token},
            timeout=30
        )
        print("FB Text:", fb.text[:500])
        j = fb.json()
        if "id" in j and "error" not in j:
            fb_success = True

    # 3. ONLY mark posted if Facebook REALLY succeeded
    if fb_success:
        d['status'] = 'posted'
        print("SUCCESS - Marked as posted")
    else:
        print("FAILED - Keeping as approved, NOT marking posted")
        # Keep as approved so you can retry, do not mark posted
        d['status'] = 'approved'

    break

if not found:
    print("No approved draft found - all remaining are old fake / already posted")

with open("drafts.json", "w") as f:
    json.dump(drafts, f, indent=2)
