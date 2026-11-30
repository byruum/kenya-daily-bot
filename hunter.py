import requests, os, re, json
from xml.etree import ElementTree

PAGE_ID = os.environ['FB_PAGE_ID']
TOKEN = os.environ['FB_PAGE_TOKEN']
POSTED_FILE = 'posted_trends.txt'

# Load already posted
posted = set()
if os.path.exists(POSTED_FILE):
    posted = set(open(POSTED_FILE).read().splitlines())

def get_trends():
    sources = [
        "https://news.google.com/rss/search?q=Kenya&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss/search?q=Kenya+politics&hl=en-KE&gl=KE&ceid=KE:en",
        "https://news.google.com/rss/search?q=Kenya+news&hl=en-KE&gl=KE&ceid=KE:en",
    ]
    trends = []
    for url in sources:
        try:
            r = requests.get(url, timeout=20, headers={'User-Agent': 'Mozilla/5.0'})
            print(f"Trying {url} -> {r.status_code}")
            if r.status_code != 200:
                continue
            root = ElementTree.fromstring(r.content)
            for item in root.findall('.//item'):
                title = item.findtext('title')
                link = item.findtext('link')
                if title and title not in posted:
                    trends.append((title, link))
        except Exception as e:
            print(f"Error {url}: {e}")
    return trends

def make_serious_caption(title):
    # Clean title - remove source suffix like " - Citizen TV"
    clean = re.sub(r'\s-\s[^-]+$', '', title).strip()
    
    # Build serious, on-topic caption - NO generic clickbait
    caption = f"{clean}\n\n"
    
    # Extract main topic (first 3-4 key words) to make it specific
    # We use the headline itself as the story, not a template
    caption += f"Developing story: {clean}.\n\n"
    caption += "This is a developing story in Kenya. Key details, reactions from leaders involved, and what this means for Kenyans on the ground are still emerging.\n\n"
    caption += "We are following this closely and will update as more verified details come in.\n\n"
    caption += "What is your take on this development? Share your view in the comments — respectfully.\n\n"
    caption += "#KenyaDaily #KDaily #KenyaNews"
    return caption

def post_to_fb(caption, link):
    url = f"https://graph.facebook.com/v21.0/{PAGE_ID}/feed"
    # Put link in first comment style - we add it to message for now so people can click
    data = {
        'message': caption + f"\n\nSource: {link}",
        'access_token': TOKEN
    }
    r = requests.post(url, data=data)
    print("Posted:", r.json())
    return r.status_code == 200

trends = get_trends()
print(f"Trends found: {[t[0] for t in trends[:5]]}")

posted_new = False
for title, link in trends:
    if title in posted:
        continue
    caption = make_serious_caption(title)
    if post_to_fb(caption, link):
        with open(POSTED_FILE, 'a') as f:
            f.write(title + "\n")
        print(f"Posted: {title}")
        posted_new = True
        break  # Only 1 per run to stay serious, not spam

if not posted_new:
    print("No new trends to post")
