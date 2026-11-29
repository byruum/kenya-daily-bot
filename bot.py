import feedparser, json, datetime

feeds = [
  "https://news.google.com/rss/search?q=Kenya&hl=en-KE&gl=KE&ceid=KE:en",
  "https://www.tuko.co.ke/rss.xml",
]
all_news = []
for url in feeds:
    try:
        f = feedparser.parse(url)
        for e in f.entries[:3]:
            all_news.append({"title": e.title, "link": e.link})
    except:
        pass

if not all_news:
    print("No news found")
    exit()

top = all_news[0]
print("Top news:", top['title'])

post_text = f"""🇰🇪 BREAKING: {top['title']}

What do you think about this? Is this good news or bad news for Kenya?

Tell us in comments - Comment YES if you agree, NO if you disagree 👇

Follow Kenya Daily for news at 8pm every day!

#KenyaDaily #Kenya #TrendingKenya #Nairobi #Kenyans"""

draft = {
  "date": str(datetime.datetime.now()),
  "title": top['title'],
  "link": top['link'],
  "facebook": post_text,
  "instagram": post_text,
  "tiktok_script": f"Hook: {top['title']}? What do you think? Comment YES or NO",
  "status": "pending"
}

try:
    with open("drafts.json") as f:
        drafts = json.load(f)
except:
    drafts = []
drafts.append(draft)

with open("drafts.json", "w") as f:
    json.dump(drafts, f, indent=2)

print("Draft saved!")
