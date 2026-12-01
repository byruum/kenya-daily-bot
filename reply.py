# reply.py - Kenya's Daily - Auto Reply V2.0 - ONE CODE - FULL
# Understands comments + replies like a human + never replies twice + never replies to itself
# FREE - no AI key needed. Runs every 30 mins via GitHub Actions.

import requests, os, json, random

FB_TOKEN = os.getenv("FB_PAGE_TOKEN")
FB_PAGE_ID = os.getenv("FB_PAGE_ID")
REPLIED_FILE = "replied_comments.json"

def load_replied():
    if os.path.exists(REPLIED_FILE):
        try:
            with open(REPLIED_FILE) as f:
                return set(json.load(f))
        except:
            return set()
    return set()

def save_replied(s):
    try:
        with open(REPLIED_FILE, "w") as f:
            json.dump(list(s)[-500:], f, indent=2)
    except Exception as e:
        print(f"Save error: {e}")

# Human-like replies - varied, not robotic. Random pick each time.
REPLIES = {
    "yes": [
        "Asante sana! Follow Kenya Daily, more news at 8pm. What do you think will happen next?",
        "Kabisa! Umesema ukweli. Unaona hii itaenda wapi?",
        "Yes! Wengi wanakubaliana na wewe hapa 👊",
    ],
    "no": [
        "Sawa, we hear you! Why do you say NO? Tell us in comments",
        "Hmm, sawa. Unaona ingekuwa aje basi? Tunataka kusikia view yako.",
        "Fair enough, kila mtu ana opinion yake. What would you change?",
    ],
    "hi": [
        "Karibu Kenya Daily! 🙏 Reply 1 for Tech, 2 for Football, 3 for M-PESA news.",
        "Habari! Karibu sana KDaily. Unataka habari gani leo? Politics, Sports ama Economy?",
        "Hello! Welcome to Kenya's Daily. Stay hapa, news kali zinakuja.",
    ],
    "agree": [
        "True kabisa, umesema ukweli hapo 👊",
        "Exactly! Wengi wanafikiria hivyo pia.",
        "Uko sahihi 100%. Thanks for sharing your view.",
    ],
    "question": [
        "Good question! Full details ziko kwa link hapo juu 👆",
        "Swali mzuri. Story kamili iko kwa link, usome hapo utapata jibu.",
        "Nimeona swali lako, check link ya full story — iko na kila kitu.",
    ],
    "funny": [
        "😂😂 Hii comment imenimaliza!",
        "Haha! Wewe ni mwalimu 😂",
        "😅 Wakenya hamchoki kutu entertain!",
    ],
    "sad": [
        "Pole sana, hii ni ngumu kweli. 🙏",
        "Tunaelewa, hii story imegusa wengi. Stay strong.",
        "Sad indeed. Tunatumai mambo yata improve.",
    ],
    "angry": [
        "Tunaelewa hasira yako, hii story inakasirisha wengi.",
        "Pole, tunasikia frustration yako. Hope leaders watasikia.",
    ],
    "praise": [
        "Asante sana kwa support! Follow KDaily for more updates 🙏",
        "Thank you! Tunafanya kazi kwa bidii kuleta verified news.",
        "Asante! Share na wengine wapate habari pia.",
    ],
    "politics": [
        "Politics ya Kenya haiwahi kuwa boring 😅 Unaona 2027 itakuwaje?",
        "Hii ndio politics ya Kenya sasa. Wewe uko team gani?",
        "Siasa ni hivyo, kila siku kitu mpya. Stay tuned hapa KDaily.",
    ],
    "default": [
        "Asante kwa comment! Unaonaje hii story?",
        "Thanks for sharing your thoughts 🙏 Unafikiria nini kuhusu hii?",
        "Nimeona comment yako, asante. Wengine wanasema nini?",
        "True! Keep the conversation going 👇",
    ],
}

def pick_reply(msg_lower):
    t = msg_lower
    # Keep your original logic FIRST, then add smart understanding
    if t.strip() in ["yes", "yeah", "ndio", "kabisa", "yes"]:
        return random.choice(REPLIES["yes"])
    if t.strip() in ["no", "hapana", "sio", "nope"]:
        return random.choice(REPLIES["no"])
    if any(k in t for k in ["hi", "hello", "habari", "mambo", "niaje", "karibu"]):
        return random.choice(REPLIES["hi"])
    # Smart understanding - more than yes/no/hi
    if any(k in t for k in ["?", "kwani", "mbona", "how", "why", "when", "lini", "wapi", "nini"]):
        return random.choice(REPLIES["question"])
    if any(k in t for k in ["😂", "😅", "lol", "haha", "funny", "mchezo"]):
        return random.choice(REPLIES["funny"])
    if any(k in t for k in ["pole", "sad", "rip", "rest in peace", "so sad", "huruma"]):
        return random.choice(REPLIES["sad"])
    if any(k in t for k in ["stupid", "ujinga", "wizi", "corrupt", "thief", "mwizi", "nonsense", "upumbavu"]):
        return random.choice(REPLIES["angry"])
    if any(k in t for k in ["good job", "asante", "nice", "great", "well done", "keep it up", "love this", "congrats"]):
        return random.choice(REPLIES["praise"])
    if any(k in t for k in ["ruto", "raila", "gachagua", "sifuna", "odm", "2027", "election", "parliament", "president"]):
        return random.choice(REPLIES["politics"])
    if any(k in t for k in ["true", "ukweli", "exactly", "kabisa", "sahihi", "agree", "nakubali", "yes"]):
        return random.choice(REPLIES["agree"])
    if any(k in t for k in ["hapana", "sio", "wrong", "uongo", "lie", "fake", "no"]):
        return random.choice(REPLIES["no"])
    return random.choice(REPLIES["default"])

def main():
    if not FB_TOKEN or not FB_PAGE_ID:
        print("Missing FB_PAGE_TOKEN or FB_PAGE_ID")
        return

    replied = load_replied()
    print(f"Loaded {len(replied)} already-replied comments, will skip them")

    # Get last 5 posts - correct API, your old code used /feed?fields=comments which often returns empty
    try:
        r = requests.get(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/posts?fields=id&limit=5&access_token={FB_TOKEN}", timeout=30)
        posts = r.json().get("data", [])
    except Exception as e:
        print(f"Error getting posts: {e}")
        return

    print(f"Found {len(posts)} posts to check")
    new_replies = 0

    for p in posts:
        pid = p["id"]
        try:
            cr = requests.get(f"https://graph.facebook.com/v19.0/{pid}/comments?fields=id,message,from&limit=20&access_token={FB_TOKEN}", timeout=30)
            comments = cr.json().get("data", [])
        except Exception as e:
            print(f"Error getting comments for {pid}: {e}")
            continue

        for c in comments:
            cid = c.get("id")
            msg = c.get("message", "")
            if not cid or not msg:
                continue

            # 1. Never reply twice
            if cid in replied:
                continue

            # 2. Never reply to yourself (your own Page)
            if c.get("from", {}).get("id") == FB_PAGE_ID:
                replied.add(cid)
                continue

            # 3. Skip spam / links / too short
            if len(msg.strip()) < 2:
                replied.add(cid)
                continue
            if "http" in msg.lower() and "whatsapp" in msg.lower():
                replied.add(cid)
                continue

            reply = pick_reply(msg.lower())
            print(f"Replying to: '{msg[:60]}' -> '{reply}'")

            rr = requests.post(
                f"https://graph.facebook.com/v19.0/{cid}/comments",
                data={"message": reply, "access_token": FB_TOKEN},
                timeout=30
            )
            print(f"FB Reply result: {rr.text[:300]}")
            try:
                if "id" in rr.json():
                    replied.add(cid)
                    new_replies += 1
                else:
                    # If failed (e.g. permission), still mark to avoid retry loop, but log it
                    print(f"Reply failed, will retry later for {cid}")
            except:
                pass

            # Max 10 replies per run - don't look like spam to Facebook
            if new_replies >= 10:
                break
        if new_replies >= 10:
            break

    save_replied(replied)
    print(f"Reply bot done. New replies: {new_replies}, Total tracked: {len(replied)}")

if __name__ == "__main__":
    main()
