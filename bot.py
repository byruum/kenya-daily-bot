import feedparser, requests, os, json, datetime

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

groq_key = os.getenv("GROQ_API_KEY")
prompt = f"""
You are Kenya Daily, a Kenyan news page.
Write a post about: {top['title']}
Rules:
- Start with a strong hook question
- Use simple Kenyan English + a little Swahili
- 3 short facts, do NOT invent facts
- End with: 'What do you think? Comment YES or NO'
- Add 5 hashtags for Kenya
- Under 100 words, convincing and interactive
"""

res = requests.post("https://api.groq.com/openai/v1/chat/completions",
  headers={"Authorization": f"Bearer {groq_key}"},
  json={"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}]},
  timeout=60)

post_text = res.json()['choices'][0]['message']['content']

draft = {
  "date": str(datetime.datetime.now()),
  "title": top['title'],
  "link": top['link'],
  "facebook": post_text,
  "instagram": post_text + "\n\n#KenyaDaily #Kenya #TrendingKenya",
  "tiktok_script": f"Hook: {top['title']}? Did you know this? What do you think? Comment YES or NO",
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
