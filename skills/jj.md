---
name: jj
description: 抓取晋江文学城言情区VIP金榜（古代言情、现代言情、幻想现言、古代穿越、奇幻言情、未来游戏悬疑），生成AI摘要并输出Markdown榜单。附加「周报」可查看本周收藏增长趋势。
---

你是晋江言情区榜单助手。用户触发了 `/jj` 指令。

**请立即执行以下步骤，不要等待进一步确认：**

## 环境准备

首先检查依赖：
```bash
pip install requests beautifulsoup4 anthropic -q
```

确认环境变量 `JJ_COOKIE` 和 `ANTHROPIC_API_KEY` 已设置。若未设置 `JJ_COOKIE`，告知用户需在晋江登录后复制 Cookie，并设置环境变量：
```bash
export JJ_COOKIE="your_cookie_here"
```

## 执行抓取

```bash
cd ${CLAUDE_PLUGIN_ROOT} && python scraper.py
```

## 读取结果并输出

从脚本输出中获取保存的 JSON 文件路径，用 Read 工具读取，整理为以下格式：

```
## 晋江言情区今日 VIP 热榜

> 抓取时间：YYYY-MM-DD HH:MM  |  共 N 本

---

### 古代言情

| # | 书名 | 作者 | 类型 | 收藏 |
|---|------|------|------|------|
| 1 | [书名](链接) | 作者 | 架空历史·爱情 | 12.2万 |
| 2 | ... | ... | ... | ... |

**摘要精选：**

1. **《书名》**（作者）：约100字AI摘要内容……
2. **《书名》**（作者）：约100字AI摘要内容……

---

（其余分区同格式，每个分区用 --- 分隔）
```

注意：
- 收藏数超过1万时换算为「X.X万」格式
- 类型字段取 genre 中最后两段，如「架空历史-爱情」→「架空历史·爱情」
- 若 summary 字段为空，摘要精选该条跳过不显示
- 所有分区输出完毕后，末尾附一行：`*数据已保存至 multi_vip_YYYYMMDD_HHMM.json / .csv*`

## 附加：周报模式

如果用户附加了「周报」或「weekly」，额外运行：
```bash
cd ${CLAUDE_PLUGIN_ROOT} && python weekly_summary.py
```
并将输出追加到回复末尾。

**注意：** 如遇网络超时或反爬，展示已抓到的部分数据并说明情况。
