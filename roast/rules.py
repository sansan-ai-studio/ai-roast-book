"""读错题本：里面的规矩，加上你自己骂出来的。"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "rules" / "rules.json"
MINE = ROOT / "notebook" / "我的错题.md"

# 每种活儿该查哪几章
CHAPTERS = {"image": ("画面",), "video": ("画面", "动效和剪辑", "声音"), "script": ("稿子和标题", "声音"), "slides": ("汇报和PPT",)}


@lru_cache(maxsize=1)
def book() -> dict[str, dict]:
    data = json.loads(BOOK.read_text(encoding="utf-8"))
    return {r["编号"]: r for r in data["条目"]}


def mine() -> list[dict]:
    """用户自己的错题。格式见 notebook/我的错题.md。"""
    if not MINE.exists():
        return []
    text = re.sub(r"```.*?```", "", MINE.read_text(encoding="utf-8"), flags=re.S)
    out = []
    for n, block in enumerate(re.split(r"^## ", text, flags=re.M)[1:], 1):
        head, *rest = block.strip().splitlines()
        row = {"编号": f"我{n:02d}", "章": "我的错题", "一句话": head.split("·")[-1].strip()}
        for line in rest:
            m = re.match(r"[-*]\s*(原话|骂的话|病根|翻译成数|规矩|怎么查)\s*[：:]\s*(.+)", line.strip())
            if m:
                row["骂的话" if m.group(1) == "原话" else m.group(1)] = m.group(2).strip()
        if row.get("规矩"):
            out.append(row)
    return out


def by_eye(kind: str, done: set[str]) -> list[dict]:
    """机器量不出来、要用眼睛对的那几条。"""
    return [r for r in book().values() if r["章"] in CHAPTERS[kind] and r["编号"] not in done] + mine()
