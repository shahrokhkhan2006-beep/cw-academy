import os
import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime

# ایجنت جامع رصد جهانی، ترجمه خودکار و تحلیل راهبردی عمیق جنگ شناختی (نسخه ۶.۱)
API_BASE = os.environ.get("AI_API_BASE", "https://generativelanguage.googleapis.com/v1beta/openai")
API_KEY = os.environ.get("AI_API_KEY", "")
MODEL = os.environ.get("AI_MODEL", "gemini-2.5-flash")

RSS_FEEDS = [
    # ۱. خبرگزاری‌های مادر و غول‌های خبری بین‌المللی
    ("رویترز / Reuters", "https://news.google.com/rss/search?q=site:reuters.com+(Iran+OR+Israel+OR+Middle+East+OR+cyber+OR+information+warfare)&hl=en-US&gl=US&ceid=US:en"),
    ("آسوشیتدپرس / AP", "https://news.google.com/rss/search?q=site:apnews.com+(Iran+OR+Israel+OR+Pentagon+OR+disinformation)&hl=en-US&gl=US&ceid=US:en"),
    ("فرانس۲۴ / France24", "https://www.france24.com/en/rss"),
    ("بی‌بی‌سی جهانی / BBC", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("دویچه‌وله / DW", "https://rss.dw.com/rdf/rss-en-world"),

    # ۲. رسانه‌های مطرح آمریکا
    ("نیویورک تایمز / NYTimes", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml"),
    ("واشنگتن پست / WashPost", "https://feeds.washingtonpost.com/rss/world"),
    ("فاکس نیوز / Fox News", "https://moxie.foxnews.com/google-publisher/world.xml"),
    ("پولیتیکو / Politico", "https://rss.politico.com/politics-news.xml"),
    ("هیل / The Hill", "https://thehill.com/feed/"),

    # ۳. اندیشکده‌های راهبردی و پایگاه‌های استراتژیست‌ها
    ("اندیشکده RAND", "https://www.rand.org/news.xml"),
    ("شورای آتلانتیک / Atlantic Council", "https://www.atlanticcouncil.org/feed/"),
    ("فارن افرز / Foreign Affairs", "https://www.foreignaffairs.com/rss.xml"),
    ("فارن پالیسی / Foreign Policy", "https://foreignpolicy.com/feed/"),
    ("CSIS / مطالعات راهبردی", "https://www.csis.org/analysis/feed"),
    ("اندیشکده INSS اسرائیل", "https://news.google.com/rss/search?q=site:inss.org.il+(Iran+OR+cognitive+OR+war)&hl=en-US&gl=US&ceid=US:en"),

    # ۴. پایگاه‌های تخصصی جنگ شناختی و نظامی
    ("ناتو / NATO", "https://www.nato.int/cps/en/natohq/news.rss"),
    ("دیفنس وان / Defense One", "https://www.defenseone.com/rss/all/"),
    ("بریکینگ دیفنس / Breaking Defense", "https://breakingdefense.com/feed/"),
    ("وار آن د راکس / War on the Rocks", "https://warontherocks.com/feed/"),
    ("پژوهش‌های جنگ شناختی", "https://news.google.com/rss/search?q=%22cognitive+warfare%22+OR+%22narrative+warfare%22+OR+%22information+operations%22&hl=en-US&gl=US&ceid=US:en"),

    # ۵. مواضع رسمی کاخ سفید، پنتاگون و قدرت‌های جهانی
    ("کاخ سفید و پنتاگون", "https://news.google.com/rss/search?q=(site:whitehouse.gov+OR+site:defense.gov)+(Iran+OR+Israel+OR+strategy)&hl=en-US&gl=US&ceid=US:en"),
    ("تایمز آو اسرائیل", "https://www.timesofisrael.com/feed/"),
    ("الجزیره / Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
    ("تاس روسیه / TASS", "https://tass.com/rss/v2.xml"),
    ("شینهوا چین / Xinhua", "http://www.xinhuanet.com/english/rss/worldrss.xml"),

    # ۶. خبرگزاری‌های مطرح ایران
    ("ایران - تسنیم", "https://www.tasnimnews.com/fa/rss/feed/0/8/0/%D8%B3%DB%8C%D8%A7%D8%B3%DB%8C"),
    ("ایران - مهر", "https://www.mehrnews.com/rss/tp/8"),
    ("ایران - ایرنا", "https://www.irna.ir/rss/tp/1003"),
    ("ایران - فارس", "https://www.farsnews.ir/rss"),

    # ۷. شبکه‌های اجتماعی (X/Twitter، Truth Social، Instagram)
    ("شبکه X / Twitter", "https://news.google.com/rss/search?q=(site:x.com+OR+site:twitter.com)+(Iran+OR+Israel+OR+Cognitive+Warfare+OR+%D8%A7%DB%8C%D8%B1%D8%A7%D9%86)&hl=en-US&gl=US&ceid=US:en"),
    ("شبکه Truth Social", "https://news.google.com/rss/search?q=site:truthsocial.com+OR+%22Truth+Social%22+(Iran+OR+Israel+OR+Trump+OR+war)&hl=en-US&gl=US&ceid=US:en"),
    ("اینستاگرام و تلگرام", "https://news.google.com/rss/search?q=(site:instagram.com+OR+site:t.me)+(%D8%A7%DB%8C%D8%B1%D8%A7%D9%86+OR+%D8%AC%D9%86%DA%AF+OR+%D8%B4%D8%A7%DB%8C%D8%B9%D9%87)&hl=fa&gl=IR&ceid=IR:fa")
]


def translate_to_persian(text):
    """ترجمه خودکار و رایگان تیترهای انگلیسی به فارسی روان بدون نیاز به کلید"""
    if not any('a' <= c.lower() <= 'z' for c in text):
        return text
    try:
        q = urllib.parse.quote(text)
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=fa&dt=t&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            translated = "".join([part[0] for part in data[0] if part[0]])
            return translated
    except Exception:
        return text


def fetch_headlines(limit_per_feed=2):
    collected = []
    active_sources = 0
    for source_name, url in RSS_FEEDS:
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) CW-Global-Intel-Agent/6.1"}
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                raw = resp.read()
                root = ET.fromstring(raw)
                count = 0
                for item in root.findall(".//item"):
                    title = item.findtext("title")
                    if title:
                        clean_title = " ".join(title.strip().split())
                        collected.append((source_name, clean_title))
                        count += 1
                        if count >= limit_per_feed:
                            break
                if count > 0:
                    active_sources += 1
        except Exception as e:
            print(f"Skipped {source_name}: {e}")
    return collected, active_sources


def select_diverse_headlines(headlines, limit=6):
    """انتخاب متنوع از دسته‌های مختلف خبری به جای فقط ۶ مورد اول"""
    buckets = {
        "think_tank": [],
        "defense": [],
        "iran": [],
        "social": [],
        "global": []
    }
    for src, title in headlines:
        if any(k in src for k in ["RAND", "CSIS", "آتلانتیک", "فارن", "INSS"]):
            buckets["think_tank"].append((src, title))
        elif any(k in src for k in ["ناتو", "دیفنس", "بریکینگ", "وار آن", "شناختی", "کاخ سفید"]):
            buckets["defense"].append((src, title))
        elif "ایران" in src:
            buckets["iran"].append((src, title))
        elif any(k in src for k in ["X", "Truth", "اینستاگرام"]):
            buckets["social"].append((src, title))
        else:
            buckets["global"].append((src, title))

    selected = []
    order = ["think_tank", "defense", "iran", "social", "global"]
    idx = 0
    while len(selected) < limit and any(buckets.values()):
        key = order[idx % len(order)]
        if buckets[key]:
            selected.append(buckets[key].pop(0))
        idx += 1
    return selected


def deep_cognitive_fallback(headlines, active_sources, status_note=""):
    """تحلیل عمیق، دانشگاهی و کاملاً فارسی در صورت در دسترس نبودن مدل هوش مصنوعی"""
    items = []
    selected = select_diverse_headlines(headlines, limit=6)
    for src, raw_title in selected:
        fa_title = translate_to_persian(raw_title)
        if any(k in src for k in ["RAND", "CSIS", "آتلانتیک", "فارن", "INSS"]):
            mech = "قاب‌بندی راهبردی و مهندسی اجماع نخبگانی (Elite Consensus Framing)"
            analysis = (
                "این گزارش اندیشکده‌ای با هدف شکل‌دهی به دستگاه محاسباتی تصمیم‌گیران و القای ضرورت بازدارندگی یا فشار ترکیبی منتشر شده است. "
                "در لایه پنهان، تلاش می‌شود هزینه‌های تقابل برای طرف مقابل بزرگ‌نمایی شود تا تغییر رفتار بدون درگیری مستقیم رخ دهد. "
                "راهکار پدافندی: تفکیک تحلیل‌های واقعی از عملیات روانی اتاق‌های فکر و ارائه روایت جایگزین مبتنی بر توان بومی."
            )
        elif any(k in src for k in ["X", "Truth", "اینستاگرام"]):
            mech = "سرایت هیجانی، قطبی‌شدگی عاطفی و شلنگ آتش‌نشانی روایت (Firehose of Falsehood)"
            analysis = (
                "موج‌های شبکه‌های اجتماعی با تکیه بر سوگیری منفی‌نگری و اثر تقدم، به دنبال ایجاد اضطراب جمعی، هجوم رفتاری و بی‌اعتمادی به مراجع رسمی هستند. "
                "این الگو دقیقاً منطبق بر مدل «مثلث ترس، ناامیدی و بی‌اعتمادی» در عملیات‌های ترکیبی است. "
                "راهکار پدافندی: افشای منشأ هماهنگ موج‌ها، شکستن اتاق‌های پژواک و تزریق آرامش و شفافیت خبری."
            )
        elif "ایران" in src:
            mech = "پایش تقابل روایت‌ها و خنثی‌سازی جریان تحریف"
            analysis = (
                "در فضای رسانه‌ای داخلی، این محور در نقطه تقابل میان «جهاد تبیین و نمایش دستاوردها» با «جریان تحریف (امیدزدایی و آدرس غلط)» قرار دارد. "
                "نحوه تیترزنی و برچسب‌گذاری واژگان در این موضوع مستقیماً بر تاب‌آوری ادراکی مخاطب اثر می‌گذارد. "
                "راهکار پدافندی: تبیین مستند ریشه مسائل، پرهیز از انفعال رسانه‌ای و تقویت انسجام ملی."
            )
        else:
            mech = "عملیات روانی در خبر، برجسته‌سازی گزینشی و هدایت ادراک بین‌المللی"
            analysis = (
                "خبرگزاری‌های مادر و رسانه‌های غربی با بهره‌گیری از تکنیک‌های «برجسته‌سازی (Agenda Setting)» و «قاب‌بندی معنایی»، "
                "تلاش می‌کنند تصویر دلخواه خود را به عنوان واقعیت مسلط جهانی تثبیت کنند و افکار عمومی را با سیاست‌های مداخله‌گرانه همسو سازند. "
                "راهکار پدافندی: رصد تطبیقی با منابع متضاد، افشای سوگیری منبع و روایت‌گری پیش‌دستانه."
            )
        items.append({
            "title": fa_title,
            "original_en": raw_title if fa_title != raw_title else "",
            "source_type": src,
            "mechanism": mech,
            "analysis": analysis
        })

    return {
        "ai_status": f"FALLBACK: {status_note or 'AI_API_KEY is empty'}",
        "headline": "گزارش راهبردی رصد جهانی، اندیشکده‌ها و شبکه‌های اجتماعی (تحلیل ۵لایه فارسی)",
        "summary": (
            f"در پایش امروز، تعداد {len(headlines)} گزارش و خبر زنده از {active_sources} پایگاه معتبر بین‌المللی، اندیشکده‌ای، داخلی و شبکه‌های اجتماعی استخراج و به فارسی ترجمه شد. "
            "بررسی الگوهای غالب نشان می‌دهد کانون اصلی نبرد روایت‌ها بر «مهندسی ادراک مخاطب»، «الگوسازی از بحران» و «تأثیرگذاری بر دستگاه محاسباتی نخبگان و افکار عمومی» متمرکز است. "
            "در سطح شبکه‌های اجتماعی (X و Truth Social) نیز موج‌های سریع هیجانی برای ایجاد دوگانه و قطبی‌شدگی فعال هستند که نیازمند پدافند شناختی هوشمند و روایت‌گری پیش‌دستانه است."
        ),
        "items": items,
        "daily_lesson_tip": (
            "بر اساس مدل خانه جنگ شناختی ناتو (NATO STO HFM-ST-356) و دکترین جهاد تبیین، پیروزی در میدان نظامی بدون تثبیت برتری در «میدان روایت» شکننده است؛ "
            "زیرا دشمن از طریق «سلاح‌سازی از افکار عمومی» به دنبال خودتخریبی جامعه هدف از درون است."
        )
    }


def analyze_with_ai(headlines, active_sources):
    if not API_KEY:
        return deep_cognitive_fallback(headlines, active_sources, "AI_API_KEY is empty")

    formatted_lines = [f"[{src}] {title}" for src, title in headlines[:45]]
    prompt = (
        "تو استاد تمام دانشگاه، نظریه‌پرداز و استراتژیست ارشد جنگ شناختی هستی. داده‌های زنده امروز از خبرگزاری‌های مادر (AP, Reuters, BBC)، "
        "اندیشکده‌ها (RAND, CSIS, Atlantic Council, INSS)، ناتو، مواضع کاخ سفید/پنتاگون، خبرگزاری‌های ایران و شبکه‌های اجتماعی (X, Truth Social, Instagram) در اختیار توست.\n\n"
        "قوانین الزامی خروجی:\n"
        "1. تمام خروجی‌ها باید به زبان **فارسی کاملاً روان، دانشگاهی، عمیق و راهبردی** باشند و **هیچ تیتر انگلیسی بدون ترجمه فارسی رها نشود**.\n"
        "2. خروجی را دقیقاً در قالب JSON با کلیدهای زیر تولید کن:\n"
        "   - headline: تیتر کلان و استراتژیک تحلیل امروز\n"
        "   - summary: تحلیل جامع ۵ خطی در سطح یک اندیشکده راهبردی درباره آرایش نبرد روایت‌ها در ایران و جهان\n"
        "   - items: آرایه‌ای شامل ۶ پرونده تحلیلی عمیق (شامل اندیشکده‌ها، مواضع سیاستمداران، خبرگزاری‌های مادر، شرق، ایران و شبکه‌های اجتماعی)، که هر مورد دارای این کلیدها باشد:\n"
        "     * title: ترجمه دقیق و روان فارسی تیتر خبر یا موج رسانه‌ای\n"
        "     * original_en: متن اصلی انگلیسی تیتر (در صورتی که منبع انگلیسی بوده است)\n"
        "     * source_type: نام فارسی و انگلیسی منبع (مثلاً: اندیشکده RAND / آمریکا)\n"
        "     * mechanism: نام دقیق مکانیسم شناختی، سوگیری عصبی یا شگرد عملیات روانی (مثلاً: جریان تحریف، مثلث ترس–ناامیدی–بی‌اعتمادی، شلنگ آتش‌نشانی دروغ، قاب‌بندی معنایی، مشروعیت‌زدایی نهادی)\n"
        "     * analysis: تحلیل تخصصی و مفصل در ۴ تا ۵ جمله شامل: (الف) هدف تاکتیکی و لایه پنهان پیام، (ب) اثر عصب‌شناختی و رفتاری بر مخاطب، و (ج) راهکار عملیاتی پدافند شناختی و جهاد تبیین.\n"
        "   - daily_lesson_tip: یک نکته راهبردی و عمیق از کتب مرجع (سند STO ناتو ۲۰۲۵، LikeWar، RAND یا مبانی جنگ ترکیبی) برای تدریس در کلاس دانشگاه.\n\n"
        "تیترهای خام رصدشده امروز:\n" + "\n".join(formatted_lines)
    )
    payload = json.dumps({
        "model": MODEL,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": "You are a senior professor and strategist of Cognitive Warfare. Output deep, scholarly Persian JSON only."},
            {"role": "user", "content": prompt}
        ]
    }).encode("utf-8")
    req = urllib.request.Request(
        API_BASE.rstrip("/") + "/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
            "User-Agent": "CW-Global-Intel-Agent/6.1"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            raw_content = data["choices"][0]["message"]["content"].strip()
            if raw_content.startswith("```"):
                raw_content = raw_content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            parsed = json.loads(raw_content)
            parsed["ai_status"] = f"OK ({MODEL})"
            for item in parsed.get("items", []):
                if item.get("title"):
                    translated = translate_to_persian(item["title"])
                    if translated != item["title"]:
                        item["original_en"] = item["title"]
                        item["title"] = translated
            return parsed
    except Exception as e:
        print("AI API Error, using deep cognitive fallback:", e)
        return deep_cognitive_fallback(headlines, active_sources, str(e))


def main():
    headlines, active_sources = fetch_headlines(limit_per_feed=2)
    print(f"Fetched {len(headlines)} headlines from {active_sources} active sources.")
    result = analyze_with_ai(headlines, active_sources)
    result["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M UTC")
    result["sources_scanned"] = f"{len(headlines)} خبر از {active_sources} پایگاه فعال"
    with open("daily_feed.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("daily_feed.json updated successfully (v6.1).")


if __name__ == "__main__":
    main()
