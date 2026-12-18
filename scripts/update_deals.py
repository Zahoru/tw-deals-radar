import os
import json
import re
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

# 台灣時區
TW_TZ = timezone(timedelta(hours=8))
TODAY_STR = datetime.now(TW_TZ).strftime("%Y-%m-%d")

# Google News RSS 搜尋來源（涵蓋飲料、速食、火鍋、燒肉、壽司、咖啡與懶人包）
RSS_URLS = [
    "https://news.google.com/rss/search?q=%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+%E9%A3%B2%E6%96%99+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E6%89%8B%E6%90%96%E9%A3%B2+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E9%80%9F%E9%A3%9F+%E5%84%AA%E6%83%A0+OR+%E5%84%AA%E6%83%A0%E5%88%B8+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E7%81%AB%E9%8D%8B+OR+%E7%87%92%E8%82%89+OR+%E5%A3%BD%E5%8F%B8+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E6%98%9F%E5%B7%B4%E5%85%8B+OR+%E8%B7%AF%E6%98%93%E8%8E%8E+OR+85%E5%BA%A6C+OR+cama+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E5%BF%85%E5%8B%9D%E5%AE%A2+OR+%E6%8B%BF%E5%9D%A1%E9%87%8C+OR+%E6%BC%A2%E5%A0%A1%E7%8E%8B+OR+%E6%91%A9%E6%96%AF+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E5%84%AA%E6%83%A0%E6%87%B6%E4%BA%BA%E5%8C%85+%E9%A4%90%E9%A3%B2+OR+%E7%BE%8E%E9%A3%9F+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
]

# 100 大品牌關鍵字（供 B 方案純 Python 備援比對）
BRANDS = [
    "麥當勞", "八方雲集", "肯德基", "王品", "鼎泰豐", "摩斯漢堡", "爭鮮", "路易莎", "星巴克", "三商巧福",
    "壽司郎", "藏壽司", "必勝客", "築間", "石二鍋", "一蘭", "漢堡王", "拿坡里", "鬍鬚張", "屋馬",
    "美而美", "早安美芝城", "Q Burger", "弘爺漢堡", "麥味登", "拉亞漢堡", "Subway", "梁社漢", "四海遊龍", "大戶屋", "瓦城",
    "海底撈", "輕井澤", "肉多多", "錢都", "丸亀製麵", "Sukiya", "吉野家", "松屋", "金色三麥", "薩莉亞",
    "cama", "85度C", "Mister Donut", "頂呱呱", "丹丹漢堡", "起家雞", "茶六", "西堤", "六扇門",
    "50嵐", "麻古", "得正", "一沐日", "迷客夏", "龜記", "可不可", "清心福全", "八曜和茶", "大苑子",
    "茶湯會", "鶴茶樓", "五桐號", "CoCo", "珍煮丹", "萬波", "UG", "茶の魔手", "茶之魔手", "再睡5分鐘", "約翰紅茶",
    "SOMA", "先喝道", "吃茶三千", "老賴茶棧", "鮮茶道", "烏弄", "天仁茗茶", "康青龍", "功夫茶", "大茗",
    "春陽茶事", "清原", "Mr. Wish", "COMEBUY", "季緣", "小佐お茶作", "日出茶太", "翰林茶館", "春水堂", "圓石",
    "發發", "甲文青", "有飲", "水巷茶弄", "紅太陽", "布萊恩紅茶", "樺達奶茶", "阿甘綠茶", "叮哥"
]

# 優惠關鍵字（供 B 方案篩選標題）
DEAL_KEYWORDS = ("買一送一", "買1送1", "半價", "優惠", "免費", "折", "特價", "送")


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
                if clean_title and clean_title not in seen:
                    seen.add(clean_title)
                    items.append({"title": clean_title, "link": link})
        except Exception as e:
            print(f"[警告] RSS 讀取失敗: {e}")
    return items


# --- 方案 A：OpenRouter AI 解析 ---
def parse_with_openrouter(news_items: list[dict], api_key: str) -> list[dict]:
    """呼叫 OpenRouter 免費模型將新聞標題整理成結構化 JSON"""
    url = "https://openrouter.ai/api/v1/chat/completions"
    prompt = f"""
今天是 {TODAY_STR}。請從以下台灣新聞標題中，篩選出連鎖餐飲與手搖飲的「優惠活動」，整理成合法的 JSON 陣列。
不要輸出任何 markdown 標記或解釋文字，只輸出 JSON 陣列。

每個物件欄位：
- "brand": 品牌常見簡稱（如：麥當勞、肯德基、星巴克、50嵐、得正、麻古茶坊、路易莎咖啡等）
- "title": 精簡優惠標題（18 字內）
- "type": 只能是 "買一送一"、"第二杯/份半價"、"折扣券"、"常態/會員優惠" 其中之一
- "end_date": 截止日期 "MM-DD"（沒寫就填 "近期"）
- "source_url": 對應新聞的 link

新聞列表：
{json.dumps(news_items, ensure_ascii=False)}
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
    # 移除可能夾帶的 ```json ... ``` 標記
    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.IGNORECASE).strip()
    deals = json.loads(content)
    return deals if isinstance(deals, list) else []


# --- 方案 B：純 Python 規則備援 ---
def detect_deal_type(text: str) -> str:
    """依標題關鍵字分類優惠類型"""
    if "買一送一" in text or "買1送1" in text:
        return "買一送一"
    if any(k in text for k in ("第二杯半價", "第2杯半價", "第二份半價", "第2份半價", "半價")):
        return "第二杯/份半價"
    if any(k in text for k in ("優惠券", "折扣碼", "代碼", "現折", "現省", "折價")):
        return "折扣券"
    return "常態/會員優惠"


def extract_end_date(text: str) -> str:
    """從標題擷取日期（格式：MM-DD）"""
    m = re.search(r"(\d{1,2}/\d{1,2})", text)
    return m.group(1).replace("/", "-") if m else "近期"


def parse_with_rules(news_items: list[dict]) -> list[dict]:
    """純 Python 關鍵字比對，支援同一則懶人包新聞配對多個品牌"""
    deals = []
    seen_brand_titles = set()
    for item in news_items:
        title = item["title"]
        if not any(k in title for k in DEAL_KEYWORDS):
            continue
        title_lower = title.lower()
        for brand in BRANDS:
            if brand.lower() in title_lower:
                key = (brand, title)
                if key in seen_brand_titles:
                    continue
                seen_brand_titles.add(key)
                deals.append({
                    "brand": brand,
                    "title": title[:32] + ("…" if len(title) > 32 else ""),
                    "type": detect_deal_type(title),
                    "end_date": extract_end_date(title),
                    "source_url": item["link"],
                })
                # 不中斷迴圈，讓懶人包內提到的其他品牌也能一併收錄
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
        print("執行方案 B (純 Python 規則比對)...")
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
