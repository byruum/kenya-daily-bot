# bot.py - Kenya's Daily - ONE FILE - CLEAN PHOTO + LOUD MORAL
# No diagrams, no signs, no text on photo. Photo is clean real photo only.
# Group: Ndalu ni Kwetu only

import feedparser, json, os, random, requests, urllib.parse
from datetime import datetime
from io import BytesIO
from PIL import Image

os.makedirs("images", exist_ok=True)

FB_PAGE_ID = os.getenv("FB_PAGE_ID")
FB_TOKEN = os.getenv("FB_PAGE_TOKEN")

FEEDS = [
    "https://news.google.com/rss/search?q=Edwin+Sifuna+OR+ODM+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Geoffrey+Mosiria+OR+Sakaja+OR+Nairobi+County&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Tongaren+OR+Bungoma+OR+Ndalu+ni+Kwetu&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kitale+OR+Trans+Nzoia+OR+Natembeya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Trending+Kenya+OR+Viral+Kenya+OR+Breaking+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Ruto+OR+Raila+OR+Sifuna+OR+Gachagua&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Kenya+football+OR+Harambee+Stars&hl=en-KE&gl=KE&ceid=KE:en",
]

def clean_title(t):
    return t.rsplit(" - ", 1)[0].strip() if " - " in t else t.strip()

def get_category(title):
    t = title.lower()
    if any(k in t for k in ["sifuna","odm","odinga"]): return "sifuna_odm"
    if any(k in t for k in ["mosiria","sakaja","nairobi"]): return "nairobi_mosiria"
    if any(k in t for k in ["tongaren","bungoma","ndalu ni kwetu"]): return "tongaren"
    if any(k in t for k in ["kitale","trans nzoia","natembeya"]): return "kitale"
    if any(k in t for k in ["hack","ecitizen","data leak","cyber","dark web"]): return "cyber"
    if any(k in t for k in ["gachagua","ruto","raila","election","2027","parliament","president"]): return "politics"
    if any(k in t for k in ["football","harambee","athletics","marathon"]): return "sports"
    if any(k in t for k in ["shilling","fuel","price","economy","tax","m-pesa","bank","jobs"]): return "economy"
    if any(k in t for k in ["flood","accident","fire","killed","hospital","disease"]): return "breaking"
    return "general"

def get_photo(query):
    try:
        url = f"https://api.openverse.org/v1/images/?q={urllib.parse.quote(query)}&page_size=3&license_type=commercial"
        r = requests.get(url, timeout=15)
        d = r.json()
        if d.get("results"): return random.choice(d["results"])["url"]
    except Exception as e: print(f"Photo error: {e}")
    return f"https://picsum.photos/1080/1080?random={random.randint(1,10000)}"

def clean_photo(image_url):
    # CLEAN ONLY - no drawing, no diagrams, no signs, no text on photo
    try:
        r = requests.get(image_url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        img = Image.open(BytesIO(r.content)).convert("RGB").resize((1080,1080))
        fn = f"images/clean_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(100,999)}.jpg"
        img.save(fn, "JPEG", quality=90)
        print(f"Clean photo OK: {fn}")
        return fn
    except Exception as e:
        print(f"Photo error: {e}")
        return None

GROUP_TAGS = "Tag a Tongaren person. Share to Ndalu ni Kwetu, Tongaren Groups, Bungoma Groups. Hashtags: NdaluNiKwetu Tongaren Bungoma TongarenNiKwetu"

def make_caption(title, source, cat):
    h = clean_title(title)
    templates = {
        "tongaren": f"TONGAREN, LISTEN\n\n{h}\n\nThey came with cameras. They cut ribbons. They left. But the mother selling sukuma in the market this morning is still asking, who is this really for.\n\nA building is not development if the poor cannot afford to sell in it. Development is not a launch. It is what remains after the cameras leave.\n\nMORAL: Stop clapping for buildings. Start demanding bread.\n\nIf this was your mother in Tongaren, what would you ask them today.\n\n{GROUP_TAGS}\n\nKenya's Daily",
        "cyber": f"KENYANS, STOP SCROLLING. READ THIS\n\n{h}\n\nMillions of us trusted eCitizen with our IDs, passports, our lives. Now that trust is on the street.\n\nThis is not just a hack. It is a warning. Your OTP is your life. Your password is your house key.\n\nMORAL: In Kenya today, your data is your money. Protect it like you protect your M-Pesa PIN.\n\nHave you changed your password today. Be honest.\n\nKenya's Daily",
        "politics": f"KENYA, THEY THINK WE FORGET\n\n{h}\n\nThey say one thing on TV, another thing in closed meetings. Meanwhile the ordinary Kenyan is still struggling to pay rent, to buy unga, to survive.\n\nPolitics is not noise. Politics is your child school fees. Politics is your hospital bill.\n\nMORAL: Do not follow noise. Follow who shows up when cameras are off.\n\nWho do you trust now, the loud one, or the one on the ground.\n\n{GROUP_TAGS}\n\nKenya's Daily",
        "economy": f"YOUR POCKET IS CRYING\n\n{h}\n\nThis is not just news. This is your unga, your fare, your rent.\n\nWhile leaders debate in Nairobi, a mother in Bungoma is deciding, food or school fees. That is the real economy.\n\nMORAL: A country that cannot feed its people cannot call itself growing.\n\nHow has this hit you this week.\n\n{GROUP_TAGS}\n\nKenya's Daily",
        "nairobi_mosiria": f"NAIROBI, LOOK AT THIS\n\n{h}\n\nMosiria does not rest. You see him on the ground every day while others only talk on TV.\n\nNairobi does not need more promises. Nairobi needs clean streets, working lights, and leaders who show up.\n\nMORAL: Leadership is not a title. It is showing up every day.\n\nIs Nairobi changing for the better. Tell us what you see in your estate.\n\nKenya's Daily",
        "kitale": f"KITALE, HAVE YOU HEARD THIS\n\n{h}\n\nThis is the latest from home. Share it to a Kitale friend so they do not miss it.\n\nMORAL: Home news is not small news. What happens at home shapes our future.\n\nWhat is happening in your area in Kitale today.\n\nKenya's Daily",
        "sifuna_odm": f"SIFUNA, THEY ARE WATCHING YOU\n\n{h}\n\nSifuna is saying what others fear to say inside ODM. Some call him brave. Others say he is finished.\n\nBut the question is not Sifuna. The question is, who speaks for the ordinary ODM supporter who is tired of promises.\n\nMORAL: A leader who fears his own party cannot lead a nation.\n\nIs Sifuna brave or is he finished. Tell the truth.\n\n{GROUP_TAGS}\n\nKenya's Daily",
    }
    default = f"{h}\n\n{h}\n\nThis is not just another headline. This is about real Kenyans, real families, real lives.\n\nBehind every story is a mother, a student, a hustler trying to survive.\n\nMORAL: Kenya will not change by news. Kenya will change by us, when we stop watching and start demanding better.\n\nWhat does this mean for your family.\n\n{GROUP_TAGS}\n\nKenya's Daily"
    return templates.get(cat, default)

def post_photo(photo_path, caption):
    with open(photo_path, "rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos",
            files={"source": f}, data={"caption": caption, "access_token": FB_TOKEN}, timeout=60)
    print("FB Photo result:", r.text[:500])
    try:
        j = r.json()
        return "id" in j and "error" not in j
    except:
        return False

def main():
    existing=[]
    if os.path.exists("drafts.json"):
        try:
            with open("drafts.json") as f: existing=json.load(f)
        except: existing=[]
    seen={d.get("title","").lower() for d in existing}
    seen_links={d.get("link","") for d in existing}
    posted=0
    for feed_url in FEEDS:
        feed=feedparser.parse(feed_url)
        for e in feed.entries[:5]:
            title=e.title; link=e.link
            if title.lower() in seen or link in seen_links: continue
            source=e.get("source",{}).get("title","Google News") if isinstance(e.get("source"),dict) else "Google News"
            cat=get_category(title)
            caption=make_caption(title, source, cat)
            photo_url=get_photo(clean_title(title))
            clean=clean_photo(photo_url)
            ok=False
            if clean and os.path.exists(clean):
                ok=post_photo(clean, caption)
            if ok:
                print(f"POSTED WITH CLEAN PHOTO: {title}")
                existing.append({"date":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"title":title,"link":link,"category":cat,"facebook":caption,"twisted_image":clean,"status":"posted"})
                posted+=1
            else:
                print(f"FAILED: {title}")
            seen.add(title.lower()); seen_links.add(link)
            if posted>=3: break
        if posted>=3: break
    with open("drafts.json","w") as f: json.dump(existing,f,indent=2)
    print(f"Done. Posted {posted} with CLEAN PHOTO")

if __name__=="__main__":
    main()
