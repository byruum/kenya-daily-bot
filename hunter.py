# trends.py - Kenya's Daily V2.3 - REAL LONG + POLITICS ALLOWED
# Fixed: No BLOCK on Ruto/Raila, no template, reads real article

import requests
import xml.etree.ElementTree as ET
import os
import re
import html

PAGE_ID = os.getenv("FB_PAGE_ID")
PAGE_TOKEN = os.getenv("FB_PAGE_TOKEN")

# ONLY block truly unsafe, NOT politics. Ruto/Raila/Protest are NEWS, not blocked.
BLOCK_WORDS = ["sex video", "leaked sex", "defilement", "porn"]

def get_posted():
    try:
        with open("posted_trends.txt", "r") as f:
            return set(f.read().splitlines())
    except:
        return set()

def save_posted(title):
    with open("posted_trends.txt", "a") as f:
        f.write(title + "\n")

def get_trends():
    # POLITICS FIRST + LATEST
    urls = [
        "https://news.google.com/rss/search?q=Ruto+OR+Sifuna+OR+Gachagua+OR+ODM+OR+2027+election+Kenya&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss/search?q=Kenya+politics+OR+Parliament+Kenya+OR+IEBC&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss/search?q=Kenya+breaking+news&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss/search?q=Kenya&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss?hl=en-KE&gl=KE&ceid=KE:en",
    ]
    headers = {"User-Agent": "Mozilla/5.0"}
    seen = set()
    all_items = []
    for url in urls:
        try:
            r = requests.get(url, timeout=15, headers=headers)
            print(f"Trying {url} -> {r.status_code} len={len(r.content)}")
            if r.status_code != 200 or len(r.content) < 100:
                continue
            root = ET.fromstring(r.content)
            for item in root.findall(".//item")[:10]:
                title_el = item.find("title")
                link_el = item.find("link")
                pub_el = item.find("pubDate")
                title = title_el.text if title_el is not None else ""
                link = link_el.text if link_el is not None else ""
                clean = title.split(" - ")[0].strip()
                if clean and len(clean) > 10 and clean.lower() not in seen:
                    seen.add(clean.lower())
                    # Keep source name after " - "
                    source = title.split(" - ")[-1].strip() if " - " in title else "Google News"
                    all_items.append({"title": clean, "link": link, "source": source, "pub": pub_el.text if pub_el is not None else ""})
            if all_items:
                # Don't return early, collect from all feeds then sort newest first below
                pass
        except Exception as e:
            print(f"Source failed {url}: {e}")
            continue
    # Newest first = latest searched news
    # pubDate string sort works roughly for RSS, keep feed order as fallback
    return all_items[:10]

def clean_html_text(s):
    if not s: return ""
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def fetch_real_article(link):
    """Open real article, get real paragraphs + real photo"""
    try:
        r = requests.get(link, timeout=20, headers={"User-Agent": "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36"})
        page = r.text
        photo = None
        m = re.search(r'property="og:image"\s+content="([^"]+)"', page) or re.search(r'content="([^"]+)"\s+property="og:image"', page)
        if m:
            u = m.group(1)
            if u.startswith("http") and "logo" not in u.lower() and "avatar" not in u.lower():
                photo = u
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
        return clean_paras, photo
    except Exception as e:
        print(f"Article fetch error: {e}")
        return [], None

def make_real_caption(item, paras):
    """LONG real news - NO template, NO 'We are following', NO question"""
    title = item["title"]
    link = item["link"]
    source = item["source"]

    if not paras:
        return None

    body = paras[:6]
    quote = ""
    for p in body:
        m = re.search(r'"([^"]{20,200})"', p)
        if m:
            quote = m.group(1)
            break

    caption = f"KDaily | Kenya Trending\n\n{title}\n\n"
    for p in body:
        caption += f"{p}\n\n"
    if quote:
        caption += f'"{quote}"\n\n'
    caption += f"Source: {source}\nRead full story: {link}\n\n"
    caption += "#KenyaPolitics #KenyaNews #KDaily #KenyaDaily #KenyaTrending\nFollow KDaily for verified updates."
    return caption

def check_and_post_trend():
    if not PAGE_ID or not PAGE_TOKEN:
        print("ERROR: FB_PAGE_ID or FB_PAGE_TOKEN missing")
        return

    posted = get_posted()
    trends = get_trends()
    print(f"Trends found: {len(trends)}")

    if not trends:
        print("No trends found, will try again next run")
        return

    for item in trends:
        trend = item["title"]
        if trend in posted:
            print(f"Already posted, skipping: {trend}")
            continue
        low = trend.lower()
        if any(w in low for w in BLOCK_WORDS):
            print(f"Blocked (unsafe only): {trend}")
            continue

        print(f"Trying: {trend} -> {item['link']}")
        paras, photo_url = fetch_real_article(item["link"])
        caption = make_real_caption(item, paras)

        if not caption or len(caption) < 400:
            print(f"SKIP - no real article content, too short: {trend}")
            continue

        # Post with real photo if available, else text + link (Facebook pulls real thumbnail)
        fb = None
        if photo_url:
            try:
                img_data = requests.get(photo_url, timeout=20, headers={"User-Agent": "Mozilla/5.0"}).content
                if len(img_data) > 5000:
                    fb = requests.post(
                        f"https://graph.facebook.com/v19.0/{PAGE_ID}/photos",
                        files={"source": ("photo.jpg", img_data)},
                        data={"caption": caption, "access_token": PAGE_TOKEN},
                        timeout=60
                    )
                    print(f"Photo post: {fb.text[:400]}")
            except Exception as e:
                print(f"Photo failed, fallback to text: {e}")
                fb = None

        if fb is None or fb.status_code != 200:
            fb = requests.post(
                f"https://graph.facebook.com/v19.0/{PAGE_ID}/feed",
                data={"message": caption, "link": item["link"], "access_token": PAGE_TOKEN},
                timeout=60
            )
            print(f"Text+link post: {fb.text[:400]}")

        print(f"Posted: {fb.json()}")
        if fb.status_code == 200:
            save_posted(trend)
            print(f"POSTED LONG REAL: {trend}")
            break
        else:
            print(f"FAILED: {trend}")

if __name__ == "__main__":
    check_and_post_trend()
