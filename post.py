# post.py - Kenya's Daily - Posts Twisted Photo + Caption
# Fixes: 1) Posts PHOTO not just text  2) Only marks posted if Facebook REALLY succeeds

import requests
import os
import json

# Support both names - your Secrets use FB_PAGE_TOKEN / FB_PAGE_ID
token = os.getenv("FB_PAGE_TOKEN") or os.getenv("PAGE_ACCESS_TOKEN")
page_id = os.getenv("FB_PAGE_ID") or os.getenv("PAGE_ID")
ig_id = os.getenv("IG_USER_ID")

with open("drafts.json") as f:
    drafts = json.load(f)

found = False
for d in drafts:
    if d['status'] == 'approved':
        found = True
        print(f"Posting: {d.get('title')}")
        print(f"Category: {d.get('category_label')}")

        caption = d['facebook'] + "\n\nSource: " + d['link']
        fb_success = False

        # ===== 1. FACEBOOK - Try TWISTED PHOTO first (caption + logo = monetizable) =====
        twisted = d.get('twisted_image')
        if twisted and os.path.exists(twisted):
            print(f"Posting twisted photo: {twisted}")
            try:
                with open(twisted, "rb") as img_file:
                    fb = requests.post(
                        f"https://graph.facebook.com/v19.0/{page_id}/photos",
                        files={"source": img_file},
                        data={"caption": caption, "access_token": token},
                        timeout=60
                    )
                print("FB Photo:", fb.text)
                if "id" in fb.json():
                    fb_success = True
                else:
                    print("FB Photo failed, trying link post as fallback")
            except Exception as e:
                print(f"FB Photo Error: {e}")

        # ===== 2. FACEBOOK - Fallback: Link post if no photo / photo failed =====
        if not fb_success:
            fb = requests.post(
                f"https://graph.facebook.com/v19.0/{page_id}/feed",
                data={"message": caption, "link": d['link'], "access_token": token},
                timeout=30
            )
            print("FB Link:", fb.text)
            if "id" in fb.json():
                fb_success = True

        # ===== 3. INSTAGRAM - Needs a PUBLIC image_url, not local file =====
        # Instagram cannot use local twisted file, so we use image_url (public)
        if d.get('image_url'):
            try:
                ig_create = requests.post(
                    f"https://graph.facebook.com/v19.0/{ig_id}/media",
                    data={"image_url": d['image_url'], "caption": d['instagram'], "access_token": token},
                    timeout=30
                )
                print("IG Create:", ig_create.text)
                container_id = ig_create.json().get('id')
                if container_id:
                    ig_pub = requests.post(
                        f"https://graph.facebook.com/v19.0/{ig_id}/media_publish",
                        data={"creation_id": container_id, "access_token": token},
                        timeout=30
                    )
                    print("IG Publish:", ig_pub.text)
                else:
                    print("IG skipped: Instagram needs a public image_url, or IG not linked")
            except Exception as e:
                print("IG Error:", e)
        else:
            print("IG skipped: No image_url")

        # ===== 4. ONLY mark posted if Facebook REALLY succeeded =====
        if fb_success:
            d['status'] = 'posted'
            print("SUCCESS - Marked as posted")
        else:
            print("FAILED - Keeping as approved so it retries next run, NOT marking posted")
            # Keep as approved, do NOT change to posted

        break

if not found:
    print("No approved draft found")

with open("drafts.json", "w") as f:
    json.dump(drafts, f, indent=2)
