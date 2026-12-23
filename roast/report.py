"""把结果排成一整页报告。一个 html 文件，断网也能打开。"""
from __future__ import annotations

import json
from pathlib import Path

from . import REPO

TEMPLATE = Path(__file__).with_name("report.html")


def write(result: dict, path: Path) -> Path:
    data = json.dumps({**result, "repo": REPO}, ensure_ascii=False).replace("</", "<\\/")
    path.write_text(TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/null", data), encoding="utf-8")
    return path
