"""
weekly_summary.py — 对比本周抓取数据，输出收藏增长最快前10 + 趋势总结
"""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

DATA_DIR = Path(__file__).parent / "data"


def _load_week_files() -> list[tuple[datetime, list[dict]]]:
    """加载本周（最近7天）内所有 JSON 文件，按时间排序。"""
    cutoff = datetime.now() - timedelta(days=7)
    results = []
    for f in sorted(DATA_DIR.glob("jj_*.json")):
        # 文件名格式：jj_YYYYMMDD_HHMM.json
        m = re.search(r"jj_(\d{8}_\d{4})\.json", f.name)
        if not m:
            continue
        dt = datetime.strptime(m.group(1), "%Y%m%d_%H%M")
        if dt >= cutoff:
            with open(f, encoding="utf-8") as fp:
                data = json.load(fp)
            results.append((dt, data))
    return results


def _to_collect_int(val: str) -> int:
    try:
        return int(str(val).replace(",", "").strip())
    except (ValueError, TypeError):
        return 0


def compute_growth(snapshots: list[tuple[datetime, list[dict]]]) -> list[dict]:
    """计算本周内各书收藏增长，返回排序后列表。"""
    if len(snapshots) < 2:
        return []

    earliest_map: dict[str, dict] = {}
    latest_map: dict[str, dict] = {}

    for dt, novels in snapshots:
        for n in novels:
            nid = n["novel_id"]
            if nid not in earliest_map:
                earliest_map[nid] = {**n, "_dt": dt}
            latest_map[nid] = {**n, "_dt": dt}

    growth = []
    for nid, latest in latest_map.items():
        if nid not in earliest_map:
            continue
        c_start = _to_collect_int(earliest_map[nid].get("collect", 0))
        c_end = _to_collect_int(latest.get("collect", 0))
        delta = c_end - c_start
        if delta > 0 or c_end > 0:
            growth.append({
                "novel_id": nid,
                "title": latest["title"],
                "author": latest["author"],
                "category": latest.get("category", ""),
                "collect_start": c_start,
                "collect_end": c_end,
                "growth": delta,
                "source": latest.get("source", ""),
                "url": latest.get("url", ""),
            })

    growth.sort(key=lambda x: x["growth"], reverse=True)
    return growth


def _trend_summary(top10: list[dict], all_growth: list[dict]) -> str:
    """根据 top10 和全量数据生成趋势文字。"""
    if not top10:
        return "本周数据不足，无法生成趋势报告。"

    # 分区统计
    cat_count: dict[str, int] = defaultdict(int)
    for n in all_growth:
        cat = n.get("category") or _infer_cat(n.get("source", ""))
        cat_count[cat] += 1

    top_cat = sorted(cat_count.items(), key=lambda x: x[1], reverse=True)[:3]
    cat_str = "、".join(f"{k}（{v}本）" for k, v in top_cat if k)

    # top10 主力分区
    top_cats = [n.get("category") or _infer_cat(n.get("source", "")) for n in top10]
    dominant = max(set(top_cats), key=top_cats.count) if top_cats else ""

    lines = [
        f"- 本周热门分区：{cat_str or '数据不足'}",
        f"- 增速榜 Top10 主力类型：**{dominant}**" if dominant else "",
        f"- 增速最快：《{top10[0]['title']}》（+{top10[0]['growth']} 收藏），作者 {top10[0]['author']}",
    ]
    return "\n".join(l for l in lines if l)


def _infer_cat(source: str) -> str:
    for kw in ["古言", "现言", "幻言", "同人"]:
        if kw in source:
            return kw
    return ""


def weekly_report() -> str:
    """生成 Markdown 格式周报，返回字符串。"""
    snapshots = _load_week_files()
    if not snapshots:
        return "## 周报\n\n本周暂无抓取数据，请先运行 `/jj` 进行抓取。"

    if len(snapshots) == 1:
        _, novels = snapshots[0]
        lines = [
            "## 晋江言情区周报",
            f"\n> 本周仅有 1 次抓取（{snapshots[0][0].strftime('%Y-%m-%d %H:%M')}），无法计算增长量。以下为当次数据前 10：\n",
        ]
        for i, n in enumerate(novels[:10], 1):
            lines.append(f"{i}. **{n['title']}**（{n['author']}）收藏：{n.get('collect','?')}")
        return "\n".join(lines)

    growth = compute_growth(snapshots)
    top10 = growth[:10]

    week_start = snapshots[0][0].strftime("%Y-%m-%d")
    week_end = snapshots[-1][0].strftime("%Y-%m-%d")

    lines = [
        f"## 晋江言情区周报（{week_start} ~ {week_end}）",
        f"\n共对比 **{len(snapshots)}** 次抓取，追踪 **{len(growth)}** 本小说。\n",
        "### 收藏增长 Top 10\n",
        "| # | 书名 | 作者 | 分区 | 增长 | 当前收藏 |",
        "|---|------|------|------|------|----------|",
    ]
    for i, n in enumerate(top10, 1):
        lines.append(
            f"| {i} | [{n['title']}]({n['url']}) | {n['author']} | "
            f"{n.get('category','')or'—'} | +{n['growth']} | {n['collect_end']} |"
        )

    lines += [
        "\n### 本周趋势\n",
        _trend_summary(top10, growth),
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(weekly_report())
