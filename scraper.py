"""
晋江文学城言情区 VIP金榜 深度抓取器
- 分区：古代言情、现代言情、幻想现言、古代穿越、奇幻言情、未来游戏悬疑
- 每分区抓取 VIP金榜 前5本详情页
- 字段：书名、作者、类型、收藏数、完整简介（500字）
"""

import sys, io, requests, random, re, time, json, csv
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup
from summarizer import summarize_all

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUTPUT_DIR = Path(__file__).parent / "data"
OUTPUT_DIR.mkdir(exist_ok=True)

import os
COOKIE = os.environ.get("JJ_COOKIE", "")

MOBILE_UAS = [
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 13; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (Linux; Android 12; Redmi Note 11) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36",
]

# 6个目标分区：分区名 → 分区页URL（含VIP金榜静态HTML）
SECTIONS = [
    ("古代言情",     "https://www.jjwxc.net/fenzhan/yq/bgg.html"),
    ("现代言情",     "https://www.jjwxc.net/fenzhan/yq/bgx.html"),
    ("幻想现言",     "https://www.jjwxc.net/fenzhan/yq/qc.html"),
    ("古代穿越",     "https://www.jjwxc.net/fenzhan/yq/chy.html"),
    ("奇幻言情",     "https://www.jjwxc.net/fenzhan/yq/wx.html"),
    ("未来游戏悬疑", "https://www.jjwxc.net/fenzhan/yq/kh.html"),
]

LIMIT = 5  # 每分区抓前N本


# ──────────────── 工具函数 ────────────────

def _headers(referer: str = "https://www.jjwxc.net/") -> dict:
    return {
        "User-Agent": random.choice(MOBILE_UAS),
        "Cookie": COOKIE,
        "Referer": referer,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }


def _fetch(url: str, referer: str = "https://www.jjwxc.net/") -> BeautifulSoup | None:
    try:
        resp = requests.get(url, headers=_headers(referer), timeout=20)
        resp.encoding = "gbk"
        return BeautifulSoup(resp.text, "html.parser")
    except Exception as e:
        print(f"  [WARN] 请求失败 {url}: {e}")
        return None


def _clean(text: str) -> str:
    """清理GBK解码产生的乱码控制字符。"""
    return re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]', '', text).strip()


# ──────────────── 收集分区VIP金榜 novel_id ────────────────

def _get_section_vip_ids(section_url: str) -> list[str]:
    """
    分区页用jQuery tabs静态嵌入所有榜单HTML，
    ul.bdhe_lef_bod[0] 对应 VIP金榜。
    """
    soup = _fetch(section_url)
    if not soup:
        return []

    uls = soup.select("ul.bdhe_lef_bod")
    if not uls:
        print(f"  [WARN] 未找到 ul.bdhe_lef_bod，跳过 {section_url}")
        return []

    vip_ul = uls[0]
    seen, ids = set(), []
    for a in vip_ul.find_all("a", href=re.compile(r"novelid=\d+")):
        m = re.search(r"novelid=(\d+)", a["href"])
        if m:
            nid = m.group(1)
            if nid not in seen:
                seen.add(nid)
                ids.append(nid)
                if len(ids) >= LIMIT:
                    break
    return ids


# ──────────────── 详情页深度抓取 ────────────────

def _scrape_detail(novel_id: str, source: str) -> dict | None:
    url = f"https://www.jjwxc.net/onebook.php?novelid={novel_id}"
    soup = _fetch(url, referer="https://www.jjwxc.net/")
    if not soup:
        return None

    title_tag = soup.select_one("h1, span[itemprop='articleSection']")
    title = _clean(title_tag.get_text(strip=True)) if title_tag else ""
    if not title:
        return None

    author_tag = soup.select_one("span[itemprop='author']")
    author = _clean(author_tag.get_text(strip=True)) if author_tag else ""

    genre_tag = soup.select_one("span[itemprop='genre']")
    genre = _clean(genre_tag.get_text(strip=True)) if genre_tag else ""

    collect = ""
    m = re.search(r'当前被收藏数[^\d]*(\d+)', soup.get_text("\n"))
    if m:
        collect = m.group(1)

    intro_tag = soup.select_one("div[itemprop='description']")
    intro = _clean(intro_tag.get_text(" ", strip=True))[:500] if intro_tag else ""

    return {
        "novel_id": novel_id,
        "title":    title,
        "author":   author,
        "genre":    genre,
        "collect":  collect,
        "intro":    intro,
        "source":   source,
        "url":      url,
    }


# ──────────────── 主流程 ────────────────

def scrape_all() -> list[dict]:
    results = []
    total_sections = len(SECTIONS)

    for si, (section_name, section_url) in enumerate(SECTIONS, 1):
        print(f"\n[{si}/{total_sections}] 分区：{section_name}")
        print(f"  URL: {section_url}")

        ids = _get_section_vip_ids(section_url)
        print(f"  VIP金榜 novel_id: {ids}")

        if not ids:
            print(f"  [!] 未获取到书目，跳过")
            continue

        time.sleep(random.uniform(1.0, 2.0))

        for i, nid in enumerate(ids, 1):
            print(f"  [{i}/{LIMIT}] 抓取 novelid={nid} ...")
            novel = _scrape_detail(nid, f"VIP金榜-{section_name}")
            if novel:
                results.append(novel)
                print(f"    《{novel['title']}》{novel['author']} | 收藏:{novel['collect']}")
            if i < len(ids):
                time.sleep(random.uniform(2.0, 4.0))

        if si < total_sections:
            time.sleep(random.uniform(2.0, 3.0))

    return results


def save_results(novels: list[dict]) -> tuple[Path, Path]:
    date_str = datetime.now().strftime("%Y%m%d_%H%M")
    json_path = OUTPUT_DIR / f"multi_vip_{date_str}.json"
    csv_path  = OUTPUT_DIR / f"multi_vip_{date_str}.csv"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(novels, f, ensure_ascii=False, indent=2)

    fields = ["novel_id", "title", "author", "genre", "collect", "intro", "summary", "source", "url"]
    with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(novels)

    return json_path, csv_path


def run() -> tuple[list[dict], Path, Path]:
    print("=" * 60)
    print("晋江言情区 VIP金榜 深度抓取 —— 开始")
    print(f"分区：{', '.join(s[0] for s in SECTIONS)}")
    print(f"每分区前 {LIMIT} 本")
    print("=" * 60)

    novels = scrape_all()

    print(f"\n第三阶段：AI 摘要生成...")
    summarize_all(novels)

    json_path, csv_path = save_results(novels)

    print(f"\n{'=' * 60}")
    print(f"完成！共抓取 {len(novels)} 本（含摘要）")
    print(f"JSON: {json_path.name}")
    print(f"CSV:  {csv_path.name}")
    print("=" * 60)
    return novels, json_path, csv_path


if __name__ == "__main__":
    novels, jp, cp = run()
    if novels:
        print("\n各分区预览：")
        by_source: dict[str, list] = {}
        for n in novels:
            by_source.setdefault(n["source"], []).append(n)
        for src, lst in by_source.items():
            print(f"\n  【{src}】")
            for n in lst:
                print(f"    《{n['title']}》{n['author']} | 收藏:{n['collect']}")
