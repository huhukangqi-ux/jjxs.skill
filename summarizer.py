"""
用 Claude API 对小说简介生成约100字摘要。
包含：故事背景、人物设定、核心冲突、核心网络看点
"""

import anthropic
import time

CLIENT = anthropic.Anthropic()

SYSTEM_PROMPT = (
    "你是一位专业的网文编辑，擅长用简洁有力的语言总结言情小说卖点。"
    "总结时语言流畅自然，避免列条目，写成一段话。"
)

USER_TEMPLATE = """请根据以下小说简介，写一段约100字的总结。
要涵盖：故事背景、人物设定、核心冲突、核心网络看点。

书名：《{title}》
作者：{author}
简介：
{intro}

直接输出总结内容，不要加任何前缀。"""


def summarize(novel: dict, retries: int = 2) -> str:
    """对单本小说生成摘要，失败返回空字符串。"""
    prompt = USER_TEMPLATE.format(
        title=novel.get("title", ""),
        author=novel.get("author", ""),
        intro=novel.get("intro", ""),
    )
    for attempt in range(retries + 1):
        try:
            msg = CLIENT.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=300,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
            return msg.content[0].text.strip()
        except Exception as e:
            print(f"  [WARN] 摘要失败（第{attempt+1}次）: {e}")
            if attempt < retries:
                time.sleep(2)
    return ""


def summarize_all(novels: list[dict], delay: float = 0.5) -> list[dict]:
    """为列表中每本书添加 'summary' 字段。"""
    total = len(novels)
    for i, novel in enumerate(novels, 1):
        print(f"  [{i}/{total}] 生成摘要：《{novel['title']}》")
        novel["summary"] = summarize(novel)
        if i < total:
            time.sleep(delay)
    return novels
