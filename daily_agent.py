import os
import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

# تنظیمات ایجنت خودکار روزانه (قابل اجرا روی Cron Job لیارا یا GitHub Actions)
API_BASE = os.environ.get("AI_API_BASE", "https://api.avalai.ir/v1")
API_KEY = os.environ.get("AI_API_KEY", "")
MODEL = os.environ.get("AI_MODEL", "gpt-4o-mini")

RSS_FEEDS = [
    "https://www.nato.int/cps/en/natohq/news.rss",
    "https://www.tasnimnews.com/fa/rss/feed/0/8/0/%D8%B3%DB%8C%D8%A7%D8%B3%DB%8C",
    "https://www.mehrnews.com/rss/tp/7"
]

def fetch_headlines(limit_per_feed=5):
    headlines = []
    for url in RSS_FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                root = ET.fromstring(resp.read())
                for item in root.findall(".//item")[:limit_per_feed]:
                    title = item.findtext("title")
                    if title:
                        headlines.append(title.strip())
        except Exception as e:
            print(f"Feed skipped ({url}): {e}")
    return headlines

def analyze_with_ai(headlines):
    if not API_KEY:
        raise ValueError("AI_API_KEY environment variable is not set.")
    prompt = (
        "تو ایجنت هوشمند رصد جنگ شناختی هستی. این تیترهای امروز را بررسی کن و خروجی را دقیقاً در قالب JSON "
        "با کلیدهای headline (تیتر جمع‌بندی)، summary (تحلیل ۳ خطی از منظر جنگ شناختی و روایت‌ها) و "
        "items (لیست ۳ آیتم شامل title و analysis) به فارسی برگردان:\n\n" + "\n".join(headlines)
    )
    payload = json.dumps({
        "model": MODEL,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "Output valid JSON only in Persian."},
            {"role": "user", "content": prompt}
        ]
    }).encode("utf-8")
    req = urllib.request.Request(
        API_BASE.rstrip("/") + "/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"}
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        return json.loads(content)

def main():
    headlines = fetch_headlines()
    result = analyze_with_ai(headlines)
    result["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open("daily_feed.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("daily_feed.json updated successfully!")

if __name__ == "__main__":
    main()
