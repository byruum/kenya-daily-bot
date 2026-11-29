import requests, os, json

token = os.getenv("FB_PAGE_TOKEN")
page_id = os.getenv("FB_PAGE_ID")
ig_id = os.getenv("IG_USER_ID")

with open("drafts.json") as f:
    drafts = json.load(f)

found = False
for d in drafts:
    if d['status'] == 'approved':
        found = True
        fb = requests.post(f"https://graph.facebook.com/v19.0/{page_id}/feed",
            data={"message": d['facebook'] + "\n\nSource: " + d['link'], "access_token": token})
        print("FB:", fb.text)
        try:
            ig_create = requests.post(f"https://graph.facebook.com/v19.0/{ig_id}/media",
                data={"caption": d['instagram'], "access_token": token})
            container_id = ig_create.json().get('id')
            if container_id:
                ig_pub = requests.post(f"https://graph.facebook.com/v19.0/{ig_id}/media_publish",
                    data={"creation_id": container_id, "access_token": token})
                print("IG:", ig_pub.text)
        except Exception as e:
            print("IG Error:", e)
        d['status'] = 'posted'
        break

if not found:
    print("No approved draft found")

with open("drafts.json", "w") as f:
    json.dump(drafts, f, indent=2)
