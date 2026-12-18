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
NOW_TW = datetime.now(TW_TZ)
TODAY_DATE = NOW_TW.date()
TODAY_STR = TODAY_DATE.strftime("%Y-%m-%d")

# 防空白保護門檻：若抓到的筆數低於此值且舊檔有資料，則不覆蓋 deals.json
MIN_DEALS_THRESHOLD = 5

# 1A. 一般新聞 RSS 搜尋來源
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

# 1B. 官方網站索引來源（透過 site: 穩定抓取官網公告頁）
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

# 支援：純數字(5碼)、英數混合(4~14碼)、含連字號代碼(如 APP-FRIES / BK2026)
PROMO_CODE_PATTERNS = [
    r"(?:優惠代碼|優惠碼|折扣碼|兌換碼|領券碼|輸入代碼|序號)\s*[：:「『\"'【\(]*\s*([A-Z0-9][A-Z0-9\-]{3,14})",
    r"輸入\s*[：:「『\"'【\(]*\s*([A-Z0-9][A-Z0-9\-]{3,14})\s*[」』\"'】\)]*",
    r"^([A-Z0-9]{4,12})\s*[-–－]\s*",  # 例如：50550-紙包雞套餐、BK2026-華堡優惠
]

IGNORED_CODES = {
    "2024", "2025", "2026", "2027",
    "HTTP", "HTTPS", "NEWS", "FREE", "OPEN", "LINE", "FOOD", "UBER", "APP", "VIP", "COCO", "SOMA"
}

# 雜訊標題黑名單
NOISE_KEYWORDS = ("Untitled", "賣家介紹", "維護中", "說明會", "行動電源推薦", "二創商品小鋪")
NOISE_EXACT = {"肯德基", "必勝客", "漢堡王", "星巴克", "APP專屬", "來送禮", "主題活動", "萊購物", "賣貨便"}


def is_noise_title(title: str) -> bool:
    """過濾非優惠的雜訊標題"""
    clean = re.sub(r"^[\-\s]+", "", title).strip()
    if len(clean) < 5 or clean in NOISE_EXACT:
        return True
    return any(n in clean for n in NOISE_KEYWORDS)


def match_brand_in_title(title: str, brand: str) -> bool:
    """精準品牌比對：避免短英文關鍵字（如 UG）誤傷 BURGER、SUGAR、HUG"""
    if brand.upper() == "UG":
        return bool(re.search(r"(?<![A-Za-z])UG(?![A-Za-z])", title, flags=re.IGNORECASE))
    return brand.lower() in title.lower()


def fetch_rss_list(urls: list[str], source_type: str, limit_per_feed: int = 30) -> list[dict]:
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
                # 安全檢查：僅接受 http/https 連結
                if not link.startswith(("http://", "https://")):
                    link = ""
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
    """透過 site: 索引穩定抓取品牌官方網站公告"""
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
                if not link.startswith(("http://", "https://")):
                    link = ""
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
    """從文字擷取英數或純數字優惠代碼，過濾掉常見英文單字與年份"""
    if not text:
        return ""
    for pattern in PROMO_CODE_PATTERNS:
        m = re.search(pattern, text.strip(), flags=re.IGNORECASE)
        if not m:
            continue
        candidate = m.group(1).upper().strip("-")
        if candidate in IGNORED_CODES:
            continue
        if candidate.isdigit() and len(candidate) >= 5:
            return candidate
        if any(c.isalpha() for c in candidate) and any(c.isdigit() for c in candidate):
            return candidate
        if "-" in candidate and len(candidate) >= 5:
            return candidate
        if pattern.startswith("(?:") and candidate.isalpha() and len(candidate) >= 5:
            return candidate
    return ""


def detect_deal_type(text: str) -> str:
    """依標題關鍵字分類優惠類型"""
    if "買一送一" in text or "買1送1" in text or "好友分享" in text:
        return "買一送一"
    if any(k in text for k in ("第二杯半價", "第2杯半價", "第二份半價", "第2份半價", "第二件半價", "半價")):
        return "第二杯/份半價"
    if any(k in text for k in ("優惠券", "折扣碼", "代碼", "優惠碼", "現折", "現省", "折價")):
        return "折扣券"
    return "常態/會員優惠"


def extract_end_date(text: str) -> str:
    """擷取最後一組有效日期並轉為完整 YYYY-MM-DD（支援跨年判斷）"""
    matches = re.findall(r"(?<!\d)(\d{1,2})/(\d{1,2})(?!\d)", text)
    valid = [(int(m), int(d)) for m, d in matches if 1 <= int(m) <= 12 and 1 <= int(d) <= 31]
    if not valid:
        return "近期"

    m, d = valid[-1]
    year = NOW_TW.year
    # 跨年修正：例如 12 月看到「1/5 截止」，自動視為隔年
    if NOW_TW.month >= 11 and m <= 2:
        year += 1

    try:
        dt = datetime(year, m, d, tzinfo=TW_TZ).date()
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        return "近期"


def is_expired(end_date_str: str) -> bool:
    """判斷優惠是否已明確過期"""
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", end_date_str):
        return False
    try:
        end_dt = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        return end_dt < TODAY_DATE
    except ValueError:
        return False


def parse_deals_from_items(items: list[dict]) -> list[dict]:
    """將 RSS 項目解析為結構化優惠清單（保留完整標題，不截斷）"""
    deals = []
    seen_keys = set()

    for item in items:
        title = item["title"]
        if is_noise_title(title):
            continue

        desc = item.get("desc", "")
        source_type = item.get("source_type", "news")
        if source_type == "news" and not any(k in title for k in DEAL_KEYWORDS):
            continue

        end_date = extract_end_date(title)
        if is_expired(end_date):
            continue

        matched_brands = []
        if item.get("brand_hint"):
            matched_brands.append(item["brand_hint"])
        else:
            for brand in BRANDS:
                if match_brand_in_title(title, brand):
                    canonical = BRAND_ALIAS.get(brand, brand)
                    if canonical not in matched_brands:
                        matched_brands.append(canonical)

        if not matched_brands:
            continue

        code = extract_promo_code(title) or extract_promo_code(desc)
        deal_type = detect_deal_type(title)
        if code and deal_type == "常態/會員優惠":
            deal_type = "折扣券"

        for brand in matched_brands:
            key = (brand, title, source_type)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            deals.append({
                "brand": brand,
                "title": title,  # 保留完整標題，截斷交給前端 CSS
                "type": deal_type,
                "end_date": end_date,
                "code": code,
                "source_url": item["link"],
                "source_type": source_type,
                "verified": False,
            })
    return deals


def normalize_for_match(text: str) -> set[str]:
    """取出中英數 2-gram 特徵，用於新聞與官網標題相似度比對"""
    clean = re.sub(r"[^\u4e00-\u9fa5a-zA-Z0-9]", "", text.lower())
    if len(clean) < 2:
        return {clean} if clean else set()
    return {clean[i:i+2] for i in range(len(clean) - 1)}


def cross_check_and_merge(official_deals: list[dict], news_deals: list[dict]) -> list[dict]:
    """交叉比對官網與新聞優惠：重疊活動標記雙重驗證並互補欄位"""
    merged = [dict(d) for d in official_deals]

    for nd in news_deals:
        nd_grams = normalize_for_match(nd["title"])
        matched_idx = None
        best_score = 0.0

        for idx, od in enumerate(merged):
            if od["brand"] != nd["brand"]:
                continue
            od_grams = normalize_for_match(od["title"])
            if not nd_grams or not od_grams:
                continue
            overlap = len(nd_grams & od_grams) / min(len(nd_grams), len(od_grams))
            if overlap >= 0.38 or (od["type"] == nd["type"] and overlap >= 0.25):
                if overlap > best_score:
                    best_score = overlap
                    matched_idx = idx

        if matched_idx is not None:
            target = merged[matched_idx]
            target["verified"] = True
            target["source_type"] = "both"
            if target["end_date"] == "近期" and nd["end_date"] != "近期":
                target["end_date"] = nd["end_date"]
            if not target["code"] and nd["code"]:
                target["code"] = nd["code"]
            if nd["source_url"] and nd["source_url"] != target["source_url"]:
                target["news_url"] = nd["source_url"]
        else:
            merged.append(nd)

    priority = {"both": 0, "official": 1, "news": 2}
    merged.sort(key=lambda d: (0 if d.get("code") else 1, priority.get(d.get("source_type", "news"), 3)))
    return merged


def main():
    print(f"開始執行新聞 × 官網交叉比對 ({TODAY_STR})...")
    news_items = fetch_rss_list(NEWS_RSS_URLS, source_type="news", limit_per_feed=30)
    official_items = fetch_official_rss(OFFICIAL_RSS_URLS, limit_per_brand=10)
    print(f"抓到新聞 {len(news_items)} 則、官網公告 {len(official_items)} 則")

    official_deals = parse_deals_from_items(official_items)
    news_deals = parse_deals_from_items(news_items)
    merged_deals = cross_check_and_merge(official_deals, news_deals)

    # 防空白保護：若抓回筆數異常偏少且舊檔存在，保留舊資料不覆蓋
    if len(merged_deals) < MIN_DEALS_THRESHOLD and os.path.exists("deals.json"):
        print(f"[保護機制] 本次僅取得 {len(merged_deals)} 筆有效優惠（低於門檻 {MIN_DEALS_THRESHOLD}），保留既有 deals.json 不覆蓋。")
        return

    both_count = sum(1 for d in merged_deals if d.get("source_type") == "both")
    off_count = sum(1 for d in merged_deals if d.get("source_type") == "official")
    news_count = sum(1 for d in merged_deals if d.get("source_type") == "news")
    code_count = sum(1 for d in merged_deals if d.get("code"))
    print(f"完成：雙重確認 {both_count} / 僅官網 {off_count} / 僅新聞 {news_count} / 含優惠碼 {code_count}（合計 {len(merged_deals)} 筆）")

    output = {
        "updated_at": NOW_TW.strftime("%Y-%m-%d %H:%M"),
        "mode": "cross-check",
        "stats": {
            "total": len(merged_deals),
            "verified_both": both_count,
            "official_only": off_count,
            "news_only": news_count,
            "with_code": code_count,
        },
        "deals": merged_deals,
    }
    with open("deals.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
