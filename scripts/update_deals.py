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

# 1A. 一般新聞 RSS 搜尋來源（補齊 IG/FB/LINE 推播與懶人包優惠）
NEWS_RSS_URLS = [
    "https://news.google.com/rss/search?q=%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+%E9%A3%B2%E6%96%99+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E6%89%8B%E6%90%96%E9%A3%B2+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E9%80%9F%E9%A3%9F+%E5%84%AA%E6%83%A0+OR+%E5%84%AA%E6%83%A0%E5%88%B8+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E7%81%AB%E9%8D%8B+OR+%E7%87%92%E8%82%89+OR+%E5%A3%BD%E5%8F%B8+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E6%98%9F%E5%B7%B4%E5%85%8B+OR+%E8%B7%AF%E6%98%93%E8%8E%8E+OR+85%E5%BA%A6C+OR+cama+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E5%BF%85%E5%8B%9D%E5%AE%A2+OR+%E6%8B%BF%E5%9D%A1%E9%87%8C+OR+%E6%BC%A2%E5%A0%A1%E7%8E%8B+OR+%E6%91%A9%E6%96%AF+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=%E5%84%AA%E6%83%A0%E6%87%B6%E4%BA%BA%E5%8C%85+%E9%A4%90%E9%A3%B2+OR+%E7%BE%8E%E9%A3%9F+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
    "https://news.google.com/rss/search?q=7-11+OR+7-ELEVEN+OR+%E5%85%A8%E5%AE%B6+OR+%E8%90%8A%E7%88%BE%E5%AF%8C+OR+OKmart+%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+OR+%E5%84%AA%E6%83%A0+when:14d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant",
]

# 1B. 官方網站索引來源（透過 site: 穩定抓取官網公告頁，避免被 Cloudflare 阻擋）
OFFICIAL_RSS_URLS = [
    ("星巴克", "https://news.google.com/rss/search?q=site:starbucks.com.tw+%E5%84%AA%E6%83%A0+OR+%E5%A5%BD%E5%8F%8B%E5%88%86%E4%BA%AB+OR+%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+when:30d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"),
    ("麥當勞", "https://news.google.com/rss/search?q=site:mcdonalds.com/tw+%E5%84%AA%E6%83%A0+OR+%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+when:30d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"),
    ("肯德基", "https://news.google.com/rss/search?q=site:kfcclub.com.tw+%E5%84%AA%E6%83%A0+OR+%E4%BB%A3%E7%A2%BC+when:30d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"),
    ("必勝客", "https://news.google.com/rss/search?q=site:pizzahut.com.tw+%E5%84%AA%E6%83%A0+OR+%E4%BB%A3%E7%A2%BC+when:30d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"),
    ("漢堡王", "https://news.google.com/rss/search?q=site:burgerking.com.tw+%E5%84%AA%E6%83%A0+OR+%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+when:30d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"),
    ("7-ELEVEN", "https://news.google.com/rss/search?q=site:7-11.com.tw+%E5%84%AA%E6%83%A0+OR+%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+when:30d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"),
    ("全家", "https://news.google.com/rss/search?q=site:family.com.tw+%E5%84%AA%E6%83%A0+OR+%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+when:30d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"),
    ("萊爾富", "https://news.google.com/rss/search?q=site:hilife.com.tw+%E5%84%AA%E6%83%A0+OR+%E8%B2%B7%E4%B8%80%E9%80%81%E4%B8%80+when:30d&hl=zh-TW&gl=TW&ceid=TW:zh-Hant"),
]

# 104 大品牌關鍵字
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
    "發發", "甲文青", "有飲", "水巷茶弄", "紅太陽", "布萊恩紅茶", "樺達奶茶", "阿甘綠茶", "叮哥",
    "7-ELEVEN", "7-11", "全家", "萊爾富", "OKmart", "OK超商",
]

BRAND_ALIAS = {"7-11": "7-ELEVEN", "OK超商": "OKmart"}
DEAL_KEYWORDS = ("買一送一", "買1送1", "半價", "優惠", "免費", "折", "特價", "送", "代碼", "優惠碼", "好友分享")

PROMO_CODE_PATTERNS = [
    r"(?:優惠代碼|優惠碼|折扣碼|兌換碼|領券碼)\s*[：:「『\"']*\s*([A-Z0-9]{4,12})",
    r"輸入\s*[：:「『\"']\s*([A-Z0-9]{4,12})\s*[」』\"']",
]
IGNORED_CODES = {"2024", "2025", "2026", "2027", "HTTP", "HTTPS", "NEWS", "FREE", "OPEN"}


def fetch_rss_list(urls: list[str], source_type: str, limit_per_feed: int = 30) -> list[dict]:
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
                desc_text = html.unescape(re.sub(r"<[^>]+>", " ", desc_html))
                if clean_title and clean_title not in seen:
                    seen.add(clean_title)
                    items.append({
                        "title": clean_title,
                        "link": link,
                        "desc": desc_text,
                        "source_type": source_type,
                    })
        except Exception as e:
            print(f"[警告] {source_type} RSS 讀取失敗: {e}")
    return items


def fetch_official_rss(official_configs: list[tuple[str, str]], limit_per_brand: int = 10) -> list[dict]:
    items = []
    seen = set()
    headers = {"User-Agent": "Mozilla/5.0"}

    for brand, url in official_configs:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                root = ET.fromstring(resp.read())
            for item in root.findall(".//item")[:limit_per_brand]:
                raw_title = (item.findtext("title") or "").strip()
                clean_title = raw_title.split(" - ")[0].strip()
                link = (item.findtext("link") or "").strip()
                desc_html = (item.findtext("description") or "").strip()
                desc_text = html.unescape(re.sub(r"<[^>]+>", " ", desc_html))
                key = (brand, clean_title)
                if clean_title and key not in seen:
                    seen.add(key)
                    items.append({
                        "brand_hint": brand,
                        "title": clean_title,
                        "link": link,
                        "desc": desc_text,
                        "source_type": "official",
                    })
        except Exception as e:
            print(f"[警告] 官網索引讀取失敗 ({brand}): {e}")
    return items


def extract_promo_code(text: str) -> str:
    if not text:
        return ""
    for pattern in PROMO_CODE_PATTERNS:
        m = re.search(pattern, text, flags=re.IGNORECASE)
        if m:
            candidate = m.group(1).upper().strip()
            if candidate not in IGNORED_CODES and (not candidate.isdigit() or len(candidate) >= 5):
                return candidate
    return ""


def fetch_article_snippet(url: str, timeout: int = 6) -> str:
    if not url:
        return ""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if "text/html" not in resp.headers.get("Content-Type", ""):
                return ""
            raw = resp.read(250_000).decode("utf-8", errors="ignore")
            raw = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.DOTALL | re.IGNORECASE)
            text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
            return re.sub(r"\s+", " ", text)[:8000]
    except Exception:
        return ""


def detect_deal_type(text: str) -> str:
    if "買一送一" in text or "買1送1" in text or "好友分享" in text:
        return "買一送一"
    if any(k in text for k in ("第二杯半價", "第2杯半價", "第二份半價", "第2份半價", "半價")):
        return "第二杯/份半價"
    if any(k in text for k in ("優惠券", "折扣碼", "代碼", "優惠碼", "現折", "現省", "折價")):
        return "折扣券"
    return "常態/會員優惠"


def extract_end_date(text: str) -> str:
    m = re.search(r"(\d{1,2}/\d{1,2})", text)
    return m.group(1).replace("/", "-") if m else "近期"


def parse_deals_from_items(items: list[dict]) -> list[dict]:
    deals = []
    seen_keys = set()
    article_fetch_count = 0

    for item in items:
        title = item["title"]
        desc = item.get("desc", "")
        source_type = item.get("source_type", "news")
        if source_type == "news" and not any(k in title for k in DEAL_KEYWORDS):
            continue

        matched_brands = []
        if item.get("brand_hint"):
            matched_brands.append(item["brand_hint"])
        else:
            title_lower = title.lower()
            for brand in BRANDS:
                if brand.lower() in title_lower:
                    canonical = BRAND_ALIAS.get(brand, brand)
                    if canonical not in matched_brands:
                        matched_brands.append(canonical)

        if not matched_brands:
            continue

        code = extract_promo_code(f"{title} {desc}")
        if not code and article_fetch_count < 12 and any(k in title for k in ("代碼", "優惠碼", "優惠券", "折扣碼", "肯德基", "必勝客", "漢堡王")):
            article_fetch_count += 1
            snippet = fetch_article_snippet(item["link"])
            code = extract_promo_code(snippet)

        for brand in matched_brands:
            key = (brand, title, source_type)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            deals.append({
                "brand": brand,
                "title": title[:34] + ("…" if len(title) > 34 else ""),
                "type": detect_deal_type(title),
                "end_date": extract_end_date(title),
                "code": code,
                "source_url": item["link"],
                "source_type": source_type,  # "official" | "news"
                "verified": False,
            })
    return deals


def normalize_for_match(text: str) -> set[str]:
    """取出中英數 2-gram 特徵，用於新聞與官網標題的相似度比對"""
    clean = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9]", "", text.lower())
    if len(clean) < 2:
        return {clean} if clean else set()
    return {clean[i:i+2] for i in range(len(clean) - 1)}


def cross_check_and_merge(official_deals: list[dict], news_deals: list[dict]) -> list[dict]:
    """交叉比對官網與新聞優惠：重疊活動標記雙重驗證並互補欄位，其餘保留互補"""
    merged = [dict(d) for d in official_deals]
    used_official_idx = set()

    for nd in news_deals:
        nd_grams = normalize_for_match(nd["title"])
        matched_idx = None
        best_score = 0.0

        for idx, od in enumerate(merged):
            if od["brand"] != nd["brand"]:
                continue
            # 同品牌且優惠類型相同，比對標題 2-gram 重疊度
            od_grams = normalize_for_match(od["title"])
            if not nd_grams or not od_grams:
                continue
            overlap = len(nd_grams & od_grams) / min(len(nd_grams), len(od_grams))
            if overlap >= 0.38 or (od["type"] == nd["type"] and overlap >= 0.25):
                if overlap > best_score:
                    best_score = overlap
                    matched_idx = idx

        if matched_idx is not None:
            # 命中交叉比對：標記為雙重確認並互補欄位
            target = merged[matched_idx]
            target["verified"] = True
            target["source_type"] = "both"
            used_official_idx.add(matched_idx)
            # 若官網沒寫截止日期但新聞有寫，補進來
            if target["end_date"] == "近期" and nd["end_date"] != "近期":
                target["end_date"] = nd["end_date"]
            # 若官網沒寫優惠碼但新聞有抓到，補進來
            if not target["code"] and nd["code"]:
                target["code"] = nd["code"]
            # 保留新聞連結供對照
            if nd["source_url"] and nd["source_url"] != target["source_url"]:
                target["news_url"] = nd["source_url"]
        else:
            # 只有新聞有：直接收錄互補
            merged.append(nd)

    # 雙重確認的排最前面，其次官網，最後新聞
    priority = {"both": 0, "official": 1, "news": 2}
    merged.sort(key=lambda d: priority.get(d.get("source_type", "news"), 3))
    return merged


def main():
    print(f"開始執行新聞 × 官網交叉比對 ({TODAY_STR})...")
    news_items = fetch_rss_list(NEWS_RSS_URLS, source_type="news", limit_per_feed=30)
    official_items = fetch_official_rss(OFFICIAL_RSS_URLS, limit_per_brand=10)
    print(f"抓到新聞 {len(news_items)} 則、官網公告 {len(official_items)} 則")

    official_deals = parse_deals_from_items(official_items)
    news_deals = parse_deals_from_items(news_items)
    merged_deals = cross_check_and_merge(official_deals, news_deals)

    both_count = sum(1 for d in merged_deals if d.get("source_type") == "both")
    off_count = sum(1 for d in merged_deals if d.get("source_type") == "official")
    news_count = sum(1 for d in merged_deals if d.get("source_type") == "news")
    print(f"交叉比對完成：雙重確認 {both_count} 筆 / 僅官網 {off_count} 筆 / 僅新聞 {news_count} 筆（合計 {len(merged_deals)} 筆）")

    output = {
        "updated_at": datetime.now(TW_TZ).strftime("%Y-%m-%d %H:%M"),
        "mode": "cross-check",
        "stats": {
            "total": len(merged_deals),
            "verified_both": both_count,
            "official_only": off_count,
            "news_only": news_count,
        },
        "deals": merged_deals,
    }
    with open("deals.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
