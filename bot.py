# bot.py - Kenya's Daily - ONE FILE - LOUD + MORAL + PHOTO
# Makes photo + posts photo directly to Facebook

import feedparser, json, os, random, requests, urllib.parse
from datetime import datetime
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont

os.makedirs("images", exist_ok=True)

FB_PAGE_ID = os.getenv("FB_PAGE_ID")
FB_TOKEN = os.getenv("FB_PAGE_TOKEN")

FEEDS = [
    "https://news.google.com/rss/search?q=Edwin+Sifuna+OR+ODM+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Geoffrey+Mosiria+OR+Sakaja+OR+Nairobi+County&hl=en-KE&gl=KE&ceid=KE:en",
    "https://news.google.com/rss/search?q=Tongaren+OR+Bungoma&hl=en-KE&gl=KE&ceid=KE:en",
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
    if any(k in t for k in ["tongaren","bungoma"]): return "tongaren"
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

def get_font(size, bold=True):
    # GitHub Linux has DejaVu, NOT arial.ttf - this was breaking text
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "arial.ttf"]:
        try: return ImageFont.truetype(p, size)
        except: continue
    return ImageFont.load_default()

def twist_image(image_url, headline, label):
    try:
        r = requests.get(image_url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
        img = Image.open(BytesIO(r.content)).convert("RGB").resize((1080,1080))
        overlay = Image.new("RGBA", img.size, (0,0,0,0))
        d = ImageDraw.Draw(overlay, "RGBA")
        d.rectangle([0,780,1080,1080], fill=(0,0,0,170))
        d.rectangle([0,0,1080,85], fill=(255,204,0,255))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        d = ImageDraw.Draw(img)
        d.text((30,18), "KENYA'S DAILY", fill=(0,0,0), font=get_font(40))
        d.text((30,800), label, fill=(255,204,0), font=get_font(34))
        words = headline.split(); lines=[]; line=""
        for w in words:
            if len(line+" "+w) > 28: lines.append(line); line=w
            else: line=(line+" "+w).strip()
        if line: lines.append(line)
        y=845
        for l in lines[:3]:
            d.text((30,y), l.upper(), fill=(255,255,255), font=get_font(52))
            y+=68
        d.text((30,1025), "Follow @ KENYA'S DAILY", fill=(255,255,255), font=get_font(30))
        fn = f"images/twisted_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{random.randint(100,999)}.jpg"
        img.save(fn, "JPEG", quality=88)
        print(f"Twisted OK: {fn}")
        return fn
    except Exception as e:
        print(f"Twist error: {e}")
        return None

def make_caption(title, source, cat):
    h = clean_title(title)
    labels = {"sifuna_odm":"SIFUNA & ODM","nairobi_mosiria":"NAIROBI / MOSIRIA","tongaren":"TONGAREN","kitale":"KITALE","cyber":"CYBER ALERT","politics":"POLITICS","sports":"SPORTS","economy":"ECONOMY","breaking":"BREAKING","general":"KENYA NEWS"}
    label = labels.get(cat, "KENYA NEWS")
    # LOUD + MORAL - No date in middle, No big Source, No YES/NO
    templates = {
        "tongaren": f"TONGAREN, LISTEN!\n\n{h}\n\nThey came with cameras. They cut ribbons. They left. But the mother selling sukuma in the market this morning is still asking: WHO IS THIS REALLY FOR?\n\nA building is not development if the poor cannot afford to sell in it. Development is not a launch. It is what remains after the cameras leave.\n\nMORAL: Stop clapping for buildings. Start demanding BREAD.\n\nIf this was your mother in Tongaren, what would you ask them today?\n\n— Kenya's Daily",
        "cyber": f"KENYANS, STOP SCROLLING. READ THIS.\n\n{h}\n\nMillions of us trusted eCitizen with our IDs, passports, our lives. Now that trust is on the street.\n\nThis is not just a hack. It is a warning. Your OTP is your life. Your password is your house key.\n\nMORAL: In Kenya today, your data IS your money. Protect it like you protect your M-Pesa PIN.\n\nHave you changed your password today? Be honest.\n\n— Kenya's Daily",
        "politics": f"KENYA, THEY THINK WE FORGET.\n\n{h}\n\nThey say one thing on TV, another thing in closed meetings. Meanwhile the ordinary Kenyan is still struggling to pay rent, to buy unga, to survive.\n\nPolitics is not noise. Politics is your child's school fees. Politics is your hospital bill.\n\nMORAL: Don't follow noise. Follow who shows up when cameras are OFF.\n\nWho do you trust now — the loud one, or the one on the ground?\n\n— Kenya's Daily",
        "economy": f"YOUR POCKET IS CRYING.\n\n{h}\n\nThis is not just news. This is your unga, your fare, your rent.\n\nWhile leaders debate in Nairobi, a mother in Bungoma is deciding: food or school fees? That is the real economy.\n\nMORAL: A country that cannot feed its people cannot call itself growing.\n\nHow has this hit YOU this week?\n\n— Kenya's Daily",
    }
    default = f"{h.upper()}\n\n{h}\n\nThis is not just another headline. This is about real Kenyans, real families, real lives.\n\nBehind every story is a mother, a student, a hustler trying to survive.\n\nMORAL: Kenya will not change by news. Kenya will change by us — when we stop watching and start demanding better.\n\nWhat does this mean for YOUR family?\n\n— Kenya's Daily"
    return templates.get(cat, default)

def post_photo(photo_path, caption):
    # POST AS PHOTO - NOT /feed + link - this is why photos were missing
    with open(photo_path, "rb") as f:
        r = requests.post(f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos",
            files={"source": f}, data={"caption": caption, "access_token": FB_TOKEN}, timeout=60)
    print("FB Photo result:", r.text[:500])
    return "id" in r.json() and "error" not in r.json()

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
            label={"sifuna_odm":"SIFUNA & ODM","nairobi_mosiria":"NAIROBI / MOSIRIA","tongaren":"TONGAREN","kitale":"KITALE","cyber":"CYBER ALERT","politics":"POLITICS","sports":"SPORTS","economy":"ECONOMY","breaking":"BREAKING","general":"KENYA NEWS"}.get(cat,"KENYA NEWS")
            caption=make_caption(title, source, cat)
            photo_url=get_photo(clean_title(title))
            twisted=twist_image(photo_url, clean_title(title), label)
            ok=False
            if twisted and os.path.exists(twisted):
                ok=post_photo(twisted, caption)
            if ok:
                print(f"POSTED WITH PHOTO: {title}")
                existing.append({"date":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"title":title,"link":link,"category":cat,"facebook":caption,"twisted_image":twisted,"status":"posted"})
                posted+=1
            else:
                print(f"FAILED: {title}")
            seen.add(title.lower()); seen_links.add(link)
            if posted>=3: break
        if posted>=3: break
    with open("drafts.json","w") as f: json.dump(existing,f,indent=2)
    print(f"Done. Posted {posted} with PHOTO")

if __name__=="__main__":
    main()
