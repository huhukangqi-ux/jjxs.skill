"""
用百度千帆 ERNIE-Speed 对小说简介生成约100字摘要。
包含：故事背景、人物设定、核心冲突、核心网络看点
"""

import os
import time
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

_client = None

def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=os.environ.get("QIANFAN_API_KEY", ""),
            base_url="https://qianfan.baidubce.com/v2",
        )
    return _client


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
            resp = _get_client().chat.completions.create(
                model="ernie-3.5-8k",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user",   "content": prompt},
                ],
                max_tokens=300,
                temperature=0.7,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            print(f"  [WARN] 摘要失败（第{attempt+1}次）: {e}")
            if attempt < retries:
                time.sleep(2)
    return ""


def summarize_all(novels: list[dict], delay: float = 0.3) -> list[dict]:
    """为列表中每本书添加 'summary' 字段。"""
    total = len(novels)
    for i, novel in enumerate(novels, 1):
        print(f"  [{i}/{total}] 生成摘要：《{novel['title']}》")
        novel["summary"] = summarize(novel)
        if novel["summary"]:
            print(f"    {novel['summary'][:40]}...")
        if i < total:
            time.sleep(delay)
    return novels
