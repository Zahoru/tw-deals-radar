import os
import json
import re
import html
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

# 台灣時區
TW_TZ = timezone(timedelta(hours=8))
TODAY_STR = datetime.now(TW_TZ).strftime("%Y-%m-%d")

# Google News RSS 搜尋來源（飲料、速食、火鍋、燒肉、壽司、咖啡、超商與懶人包）
RSS_URLS = [
    "https://news.google.com/rss/search?q=%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+%E9%A3%B2%E6%96%99+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E6%89%8B%E6%90%96%E9%A3%B2+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E9%80%9F%E9%A3%9F+%E5%84%AA%E6%83%A0+OR+%E5%84%AA%E6%83%A0%E5%88%B8+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E7%81%AB%E9%8D%8B+OR+%E7%87%92%E8%82%89+OR+%E5%A3%BD%E5%8F%B8+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E6%98%9F%E5%B7%B4%E5%85%8B+OR+%E8%B7%AF%E6%98%93%E8%8E%8E+OR+85%E5%BA%A6C+OR+cama+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E5%BF%85%E5%8B%9D%E5%AE%A2+OR+%E6%8B%BF%E5%9D%A1%E9%87%8C+OR+%E6%BC%A2%E5%A0%A1%E7%8E%8B+OR+%E6%91%A9%E6%96%AF+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E5%84%AA%E6%83%A0%E6%87%B6%E4%BA%BA%E5%8C%85+%E9%A4%90%E9%A3%B2+OR+%E7%BE%8E%E9%A3%9F+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    # 超商專屬 RSS（7-ELEVEN、全家、萊爾富、OKmart）
    "https://news.google.com/rss/search?q=7-11+OR+7-ELEVEN+OR+%E5%85%A8%E5%AE%B6+OR+%E8%90%8A%E7%88%BE%E5%AF%8C+OR+OKmart+%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+OR+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
]

# 104 大品牌關鍵字（50 餐飲 + 50 手搖飲 + 4 超商）
BRANDS = [
    # 連鎖飲食
    "麥當勞", "八方雲集", "肯德基", "王品", "鼎泰豐", "摩斯漢堡", "爭鮮", "路易莎", "星巴克", "三商巧福",
    "壽司郎", "藏壽司", "必勝客", "築間", "石二鍋", "一蘭", "漢堡王", "拿坡里", "鬍鬚張", "屋馬",
    "美而美", "早安美芝城", "Q Burger", "弘爺漢堡", "麥味登", "拉亞漢堡", "Subway", "梁社漢", "四海遊龍", "大戶屋", "瓦城",
    "海底撈", "輕井澤", "肉多多", "錢都", "丸亀製麵", "Sukiya", "吉野家", "松屋", "金色三麥", "薩莉亞",
    "cama", "85度C", "Mister Donut", "頂呱呱", "丹丹漢堡", "起家雞", "茶六", "西堤", "六扇門",
    # 連鎖手搖飲
    "50嵐", "麻古", "得正", "一沐日", "迷客夏", "龜記", "可不可", "清心福全", "八曜和茶", "大苑子",
    "茶湯會", "鶴茶樓", "五桐號", "CoCo", "珍煮丹", "萬波", "UG", "茶の魔手", "茶之魔手", "再睡5分鐘", "約翰紅茶",
    "SOMA", "先喝道", "吃茶三千", "老賴茶棧", "鮮茶道", "烏弄", "天仁茗茶", "康青龍", "功夫茶", "大茗",
    "春陽茶事", "清原", "Mr. Wish", "COMEBUY", "季緣", "小佐お茶作", "日出茶太", "翰林茶館", "春水堂", "圓石",
    "發發", "甲文青", "有飲", "水巷茶弄", "紅太陽", "布萊恩紅茶", "樺達奶茶", "阿甘綠茶", "叮哥",
    # 連鎖超商（含常用別名）
    "7-ELEVEN", "7-11", "全家", "萊爾富", "OKmart", "OK超商",
]

# 別名正規化（統一對應到前端品牌名稱）
BRAND_ALIAS = {
    "7-11": "7-ELEVEN",
    "OK超商": "OKmart",
}

DEAL_KEYWORDS = ("買一送一", "買1送1", "半價", "優惠", "免費", "折", "特價", "送", "代碼", "優惠碼")

# 常見優惠碼正規表達式（例如：優惠碼：40599、代碼「BK2026」、輸入 K1234）
PROMO_CODE_PATTERNS = [
    r"(?:優惠代碼|優惠碼|折扣碼|兌換碼|領券碼)\s*[：:「『\"']*\s*([A-Z0-9]{4,12})",
    r"輸入\s*[：:「『\"']\s*([A-Z0-9]{4,12})\s*[」』\"']",
]
IGNORED_CODES = {"2024", "2025", "2026", "2027", "HTTP", "HTTPS", "NEWS", "FREE", "OPEN"}


def fetch_rss_items(urls: list[str], limit_per_feed: int = 30) -> list[dict]:
    """抓取多個 Google News RSS 來源並去除重複標題"""
    items = []
    seen = set()
    headers = {"User-Agent": "Mozilla/5.0"}

    for url in urls:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                root = ET.fromstring(resp.read())
            for item in root.findall(".//item")[:limit_per_feed]:
                raw_title = (item.findtext("title") or "").strip()
                clean_title = raw_title.split(" - ")[0].strip()
                link = (item.findtext("link") or "").strip()
                desc_html = (item.findtext("description") or "").strip()
                # 清除 HTML 標籤留純文字供擷取代碼
                desc_text = html.unescape(re.sub(r"<[^>]+>", " ", desc_html))
                if clean_title and clean_title not in seen:
                    seen.add(clean_title)
                    items.append({"title": clean_title, "link": link, "desc": desc_text})
        except Exception as e:
            print(f"[警告] RSS 讀取失敗: {e}")
    return items


def extract_promo_code(text: str) -> str:
    """從文字中擷取優惠代碼，找不到則回傳空字串"""
    if not text:
        return ""
    for pattern in PROMO_CODE_PATTERNS:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            candidate = m.group(1).upper().strip()
            if candidate not in IGNORED_CODES and not candidate.isdigit() or (candidate.isdigit() and len(candidate) >= 5):
                return candidate
    return ""


def fetch_article_snippet(url: str, timeout: int = 6) -> str:
    """若標題與摘要沒優惠碼，嘗試抓取新聞頁面純文字片段來找代碼"""
    if not url:
        return ""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content_type = resp.headers.get("Content-Type", "")
            if "text/html" not in content_type:
                return ""
            raw = resp.read(250_000).decode("utf-8", errors="ignore")
            # 移除 script/style 與 HTML 標籤
            raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.DOTALL | re.IGNORECASE)
            text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
            return re.sub(r"\s+", " ", text)[:8000]
    except Exception:
        return ""


# --- 方案 A：OpenRouter AI 解析 ---
def parse_with_openrouter(news_items: list[dict], api_key: str) -> list[dict]:
    """呼叫 OpenRouter 免費模型將新聞整理成結構化 JSON"""
    url = "https://openrouter.ai/api/v1/chat/completions"
    slim_items = [{"title": i["title"], "link": i["link"]} for i in news_items]
    prompt = f"""
今天是 {TODAY_STR}。請從以下台灣新聞標題中，篩選出連鎖餐飲、手搖飲與四大超商（7-ELEVEN、全家、萊爾富、OKmart）的「優惠活動」，整理成合法的 JSON 陣列。
不要輸出任何 markdown 標記或解釋文字，只輸出 JSON 陣列。

每個物件欄位：
- "brand": 品牌常見簡稱（如：麥當勞、肯德基、星巴克、50嵐、得正、7-ELEVEN、全家、萊爾富、OKmart 等）
- "title": 精簡優惠標題（20 字內）
- "type": 只能是 "買一送一"、"第二杯/份半價"、"折扣券"、"常態/會員優惠" 其中之一
- "end_date": 截止日期 "MM-DD"（沒寫就填 "近期"）
- "code": 若有明確優惠碼/代碼請填入（如 "40599"），沒有則填 ""
- "source_url": 對應新聞的 link

新聞列表：
{json.dumps(slim_items, ensure_ascii=False)}
"""
    payload = {
        "model": "openrouter/free",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=40) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    content = data["choices"][0]["message"]["content"].strip()
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.IGNORECASE).strip()
    deals = json.loads(content)
    return deals if isinstance(deals, list) else []


# --- 方案 B：純 Python 規則備援 ---
def detect_deal_type(text: str) -> str:
    if "買一送一" in text or "買1送1" in text:
        return "買一送一"
    if any(k in text for k in ("第二杯半價", "第2杯半價", "第二份半價", "第2份半價", "半價")):
        return "第二杯/份半價"
    if any(k in text for k in ("優惠券", "折扣碼", "代碼", "優惠碼", "現折", "現省", "折價")):
        return "折扣券"
    return "常態/會員優惠"


def extract_end_date(text: str) -> str:
    m = re.search(r"(\d{1,2}/\d{1,2})", text)
    return m.group(1).replace("/", "-") if m else "近期"


def parse_with_rules(news_items: list[dict]) -> list[dict]:
    deals = []
    seen_brand_titles = set()
    # 最多嘗試抓取前 15 則疑似有代碼的新聞內文，避免 Actions 執行過久
    article_fetch_count = 0

    for item in news_items:
        title = item["title"]
        desc = item.get("desc", "")
        if not any(k in title for k in DEAL_KEYWORDS):
            continue

        title_lower = title.lower()
        matched_brands = []
        for brand in BRANDS:
            if brand.lower() in title_lower:
                canonical = BRAND_ALIAS.get(brand, brand)
                if canonical not in matched_brands:
                    matched_brands.append(canonical)

        if not matched_brands:
            continue

        # 優先從標題與 RSS 摘要找優惠碼
        code = extract_promo_code(f"{title} {desc}")

        # 若沒找到且標題像優惠券/代碼類，嘗試抓新聞內文片段（限量 15 篇）
        if not code and article_fetch_count < 15 and any(k in title for k in ("代碼", "優惠碼", "優惠券", "折扣碼", "肯德基", "必勝客", "漢堡王", "摩斯")):
            article_fetch_count += 1
            snippet = fetch_article_snippet(item["link"])
            code = extract_promo_code(snippet)

        for brand in matched_brands:
            key = (brand, title)
            if key in seen_brand_titles:
                continue
            seen_brand_titles.add(key)
            deals.append({
                "brand": brand,
                "title": title[:32] + ("…" if len(title) > 32 else ""),
                "type": detect_deal_type(title),
                "end_date": extract_end_date(title),
                "code": code,
                "source_url": item["link"],
            })
    return deals


def main():
    print(f"開始抓取優惠情報 ({TODAY_STR})...")
    news_items = fetch_rss_items(RSS_URLS)
    print(f"共抓到 {len(news_items)} 則新聞")
    if not news_items:
        return

    deals = []
    mode = "rule-fallback"
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()

    if api_key:
        try:
            print("嘗試使用方案 A (OpenRouter AI) 解析...")
            deals = parse_with_openrouter(news_items, api_key)
            if deals:
                mode = "openrouter-ai"
                print(f"OpenRouter 成功解析 {len(deals)} 筆優惠！")
        except Exception as e:
            print(f"[備援觸發] OpenRouter 失敗 ({e})，自動切換為方案 B...")

    if not deals:
        print("執行方案 B (純 Python 規則比對 + 優惠碼擷取)...")
        deals = parse_with_rules(news_items)
        print(f"規則比對產出 {len(deals)} 筆優惠！")

    output = {
        "updated_at": datetime.now(TW_TZ).strftime("%Y-%m-%d %H:%M"),
        "mode": mode,
        "deals": deals,
    }
    with open("deals.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
