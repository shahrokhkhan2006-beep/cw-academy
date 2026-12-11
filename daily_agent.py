import os
import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

# ایجنت جامع رصد جهانی، اندیشکده‌ها، سیاستمداران و شبکه‌های اجتماعی (نسخه ۵.۰)
API_BASE = os.environ.get("AI_API_BASE", "https://models.github.ai/inference")
API_KEY = os.environ.get("AI_API_KEY", "")
MODEL = os.environ.get("AI_MODEL", "openai/gpt-4o-mini")

RSS_FEEDS = [
    # ۱. غول‌های خبری بین‌المللی و خبرگزاری‌های مادر (AP, Reuters, AFP, BBC, DW, France24)
    ("رویترز / جهان (Google Index)", "https://news.google.com/rss/search?q=site:reuters.com+(Iran+OR+Israel+OR+Middle+East+OR+cyber+OR+information+warfare)&hl=en-US&gl=US&ceid=US:en"),
    ("آسوشیتدپرس / AP (Google Index)", "https://news.google.com/rss/search?q=site:apnews.com+(Iran+OR+Israel+OR+Pentagon+OR+disinformation)&hl=en-US&gl=US&ceid=US:en"),
    ("فرانس۲۴ / AFP", "https://www.france24.com/en/rss"),
    ("بی‌بی‌سی جهانی / BBC", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("دویچه‌وله / DW", "https://rss.dw.com/rdf/rss-en-world"),

    # ۲. رسانه‌ها و شبکه‌های مطرح آمریکا (CNN, NYT, Washington Post, Fox, Politico, The Hill, Axios)
    ("نیویورک تایمز / NYTimes", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"),
    ("واشنگتن پست / WashPost", "https://feeds.washingtonpost.com/rss/world"),
    ("فاکس نیوز / Fox News", "https://moxie.foxnews.com/google-publisher/world.xml"),
    ("پولیتیکو / Politico", "https://rss.politico.com/politics-news.xml"),
    ("هیل / The Hill", "https://thehill.com/feed/"),
    ("سی‌ان‌ان / CNN (Google Index)", "https://news.google.com/rss/search?q=site:cnn.com+(Iran+OR+Israel+OR+Trump+OR+Pentagon)&hl=en-US&gl=US&ceid=US:en"),

    # ۳. اندیشکده‌های راهبردی و پایگاه‌های استراتژیست‌ها (RAND, Carnegie, CSIS, Atlantic Council, Chatham House, Brookings, Foreign Affairs, Foreign Policy, INSS)
    ("اندیشکده RAND", "https://www.rand.org/news.xml"),
    ("شورای آتلانتیک / Atlantic Council", "https://www.atlanticcouncil.org/feed/"),
    ("فارن افرز / Foreign Affairs", "https://www.foreignaffairs.com/rss.xml"),
    ("فارن پالیسی / Foreign Policy", "https://foreignpolicy.com/feed/"),
    ("کارنگی / Carnegie Endowment", "https://carnegieendowment.org/rss/solr/?fa=feeds"),
    ("CSIS / مطالعات راهبردی و بین‌المللی", "https://www.csis.org/analysis/feed"),
    ("چتم هاوس / Chatham House (Google Index)", "https://news.google.com/rss/search?q=site:chathamhouse.org+(Iran+OR+Middle+East+OR+hybrid+warfare)&hl=en-US&gl=US&ceid=US:en"),
    ("اندیشکده INSS اسرائیل (Google Index)", "https://news.google.com/rss/search?q=site:inss.org.il+(Iran+OR+cognitive+OR+war)&hl=en-US&gl=US&ceid=US:en"),

    # ۴. پایگاه‌های تخصصی جنگ شناختی، اطلاعاتی، سایبری و دفاعی (NATO, Defense One, Breaking Defense, War on the Rocks, Lawfare, Small Wars Journal)
    ("ناتو / NATO News", "https://www.nato.int/cps/en/natohq/news.rss"),
    ("دیفنس وان / Defense One", "https://www.defenseone.com/rss/all/"),
    ("بریکینگ دیفنس / Breaking Defense", "https://breakingdefense.com/feed/"),
    ("وار آن د راکس / War on the Rocks", "https://warontherocks.com/feed/"),
    ("لاوفر / Lawfare (امنیت ملی و سایبر)", "https://www.lawfaremedia.org/rss.xml"),
    ("پژوهش‌های جنگ شناختی (Google Scholar/News)", "https://news.google.com/rss/search?q=%22cognitive+warfare%22+OR+%22narrative+warfare%22+OR+%22information+operations%22&hl=en-US&gl=US&ceid=US:en"),

    # ۵. مواضع رسمی سیاستمداران، کاخ سفید، پنتاگون و مقامات جهانی
    ("کاخ سفید و پنتاگون (مواضع رسمی)", "https://news.google.com/rss/search?q=(site:whitehouse.gov+OR+site:defense.gov+OR+site:state.gov)+(Iran+OR+Israel+OR+strategy)&hl=en-US&gl=US&ceid=US:en"),
    ("رژیم صهیونیستی - Times of Israel", "https://www.timesofisrael.com/feed/"),
    ("رژیم صهیونیستی - Jerusalem Post", "https://www.jpost.com/rss/rssfeedsfrontpage.aspx"),
    ("منطقه - الجزیره / Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
    ("روسیه - TASS و RT", "https://tass.com/rss/v2.xml"),
    ("چین - Xinhua و Global Times", "http://www.xinhuanet.com/english/rss/worldrss.xml"),

    # ۶. خبرگزاری‌های مطرح ایران
    ("ایران - تسنیم", "https://www.tasnimnews.com/fa/rss/feed/0/8/0/%D8%B3%DB%8C%D8%A7%D8%B3%DB%8C"),
    ("ایران - مهر", "https://www.mehrnews.com/rss/tp/8"),
    ("ایران - ایرنا", "https://www.irna.ir/rss/tp/1003"),
    ("ایران - فارس", "https://www.farsnews.ir/rss"),
    ("ایران - ایسنا", "https://www.isna.ir/rss/tp/14"),

    # ۷. شبکه‌های اجتماعی (X/Twitter، Truth Social، Instagram و Telegram)
    ("شبکه X / Twitter (موج‌های جهانی و ایران)", "https://news.google.com/rss/search?q=(site:x.com+OR+site:twitter.com)+(Iran+OR+Israel+OR+Cognitive+Warfare+OR+%D8%A7%DB%8C%D8%B1%D8%A7%D9%86)&hl=en-US&gl=US&ceid=US:en"),
    ("شبکه Truth Social (سخنان ترامپ و جناح راست آمریکا)", "https://news.google.com/rss/search?q=site:truthsocial.com+OR+%22Truth+Social%22+(Iran+OR+Israel+OR+Trump+OR+war)&hl=en-US&gl=US&ceid=US:en"),
    ("شبکه Instagram و Telegram (موج‌های فارسی)", "https://news.google.com/rss/search?q=(site:instagram.com+OR+site:t.me)+(%D8%A7%DB%8C%D8%B1%D8%A7%D9%86+OR+%D8%AC%D9%86%DA%AF+OR+%D8%B4%D8%A7%DB%8C%D8%B9%D9%87)&hl=fa&gl=IR&ceid=IR:fa")
]

def fetch_headlines(limit_per_feed=2):
    collected = []
    active_sources = 0
    for source_name, url in RSS_FEEDS:
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) CW-Global-Intel-Agent/5.0"}
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read()
                root = ET.fromstring(raw)
                count = 0
                for item in root.findall(".//item"):
                    title = item.findtext("title")
                    if title:
                        clean_title = " ".join(title.strip().split())
                        collected.append(f"[{source_name}] {clean_title}")
                        count += 1
                        if count >= limit_per_feed:
                            break
                if count > 0:
                    active_sources += 1
        except Exception as e:
            print(f"Skipped {source_name}: {e}")
    return collected, active_sources

def fallback_feed(headlines, active_sources, error_msg=""):
    sample_items = []
    for h in headlines[:6]:
        sample_items.append({
            "title": h,
            "source_type": "رصد مستقیم فید جهانی",
            "mechanism": "پایش جریان اطلاعات و مواضع رسمی/اندیشکده‌ای",
            "analysis": "این مورد مستقیماً از فیدهای زنده خبرگزاری‌ها، اندیشکده‌ها یا شبکه‌های اجتماعی استخراج شده است."
        })
    if not sample_items:
        sample_items = [{
            "title": "پایش ۴۰ پایگاه خبری، اندیشکده و شبکه اجتماعی فعال است",
            "source_type": "سامانه رصد جامع",
            "mechanism": "آماده تحلیل",
            "analysis": "ایجنت با موفقیت اجرا شد."
        }]
    return {
        "headline": "گزارش رصد جامع جهانی، اندیشکده‌ها و شبکه‌های اجتماعی",
        "summary": f"ایجنت تعداد {len(headlines)} تیتر زنده را از {active_sources} پایگاه فعال جمع‌آوری کرد. {error_msg}",
        "items": sample_items,
        "daily_lesson_tip": "طبق مدل خانه ناتو (HFM-ST-356) و پژوهش‌های RAND، رصد هم‌زمان اتاق‌های فکر (Think Tanks)، مواضع سیاستمداران و شبکه‌های اجتماعی (X و Truth Social) امکان کشف زودهنگام جنگ روایت‌ها را فراهم می‌کند."
    }

def analyze_with_ai(headlines, active_sources):
    if not API_KEY:
        return fallback_feed(headlines, active_sources, "توکن هوش مصنوعی یافت نشد.")
    prompt = (
        "تو استاد ارشد و ایجنت پژوهشی جنگ شناختی هستی. داده‌های زنده امروز از ۴۰ پایگاه (شامل خبرگزاری‌های مادر AP/Reuters/AFP، "
        "رسانه‌های آمریکا، اندیشکده‌های RAND/CSIS/Atlantic Council/Carnegie/Chatham House/INSS، پایگاه‌های دفاعی NATO/War on the Rocks، "
        "مواضع سیاستمداران، خبرگزاری‌های ایران و شبکه‌های X/Truth Social/Instagram) را تحلیل کن و خروجی را دقیقاً به صورت JSON فارسی بده:\n"
        "1. headline: تیتر راهبردی و جامع وضعیت جنگ شناختی و روایی امروز جهان و ایران\n"
        "2. summary: تحلیل ۴ خطی درباره هم‌سویی یا تقابل روایت‌های اندیشکده‌ها، سیاستمداران و رسانه‌ها در قبال ایران و منطقه\n"
        "3. items: آرایه‌ای شامل ۶ مورد متنوع (۱ مورد از اندیشکده‌ها، ۱ مورد از مواضع سیاستمداران/کاخ سفید/اسرائیل، ۱ مورد از خبرگزاری‌های مادر، "
        "۱ مورد از شرق/روسیه/چین، ۱ مورد از ایران، و ۱ مورد از شبکه‌های اجتماعی X/Truth Social)، هر کدام دارای:\n"
        "   - title: عنوان دقیق خبر، موضع یا موج رسانه‌ای\n"
        "   - source_type: نام پایگاه / اندیشکده / شبکه اجتماعی\n"
        "   - mechanism: مکانیسم شناختی یا شگرد رسانه‌ای (مثل جریان تحریف، مثلث ترس–ناامیدی–بی‌اعتمادی، قاب‌بندی، شلنگ آتش‌نشانی دروغ، مشروعیت‌زدایی)\n"
        "   - analysis: تحلیل علمی و راهکار پدافند شناختی برای ارائه دانشگاهی\n"
        "4. daily_lesson_tip: یک نکته کلیدی و کاربردی برگرفته از منابع مرجع (سند STO ناتو، LikeWar، RAND، دزاینفورماسییا یا علوم اعصاب).\n\n"
        "داده‌های خام رصدشده امروز:\n" + "\n".join(headlines[:55])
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
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
            "User-Agent": "CW-Global-Intel-Agent/5.0"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return json.loads(data["choices"][0]["message"]["content"])
    except Exception as e:
        print("AI API Error:", e)
        return fallback_feed(headlines, active_sources, f"(وضعیت اتصال AI: {str(e)})")

def main():
    headlines, active_sources = fetch_headlines(limit_per_feed=2)
    print(f"Fetched {len(headlines)} headlines from {active_sources} active sources.")
    result = analyze_with_ai(headlines, active_sources)
    result["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M UTC")
    result["sources_scanned"] = f"{len(headlines)} تیتر از {active_sources} پایگاه"
    with open("daily_feed.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("daily_feed.json updated successfully.")

if __name__ == "__main__":
    main()
