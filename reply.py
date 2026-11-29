# reply.py - Kenya's Daily - Auto Reply to Comments - ONE CODE
import requests, os

token = os.getenv("FB_PAGE_TOKEN")
page_id = os.getenv("FB_PAGE_ID")

url = f"https://graph.facebook.com/v19.0/{page_id}/feed?fields=comments{{message,from}}&access_token={token}"
try:
    comments = requests.get(url, timeout=30).json()
except Exception as e:
    print(f"Error: {e}")
    comments = {}

for post in comments.get('data', []):
    for c in post.get('comments', {}).get('data', []):
        msg = c['message'].lower()
        comment_id = c['id']
        reply = None
        if 'yes' in msg:
            reply = "Asante sana! Follow Kenya Daily, more news at 8pm. What do you think will happen next?"
        elif 'no' in msg:
            reply = "Sawa, we hear you! Why do you say NO? Tell us in comments"
        elif 'hi' in msg or 'hello' in msg or 'habari' in msg:
            reply = "Karibu Kenya Daily! Reply 1 for Tech, 2 for Football, 3 for M-PESA news."

        if reply:
            r = requests.post(f"https://graph.facebook.com/v19.0/{comment_id}/comments",
                data={"message": reply, "access_token": token})
            print("Replied to", comment_id, r.text)
print("Reply bot done")
