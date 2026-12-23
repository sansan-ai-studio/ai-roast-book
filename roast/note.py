"""骂一句，记一条：把新的错题写进 notebook/我的错题.md。"""
from __future__ import annotations

import argparse
from datetime import date

from . import rules


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="roast note", description="把刚挨的一句骂记到本子上，下次先查它。")
    p.add_argument("said", help="他原话怎么骂的")
    p.add_argument("--why", required=True, help="病根：到底错在哪儿")
    p.add_argument("--rule", required=True, help="规矩：以后怎么做")
    p.add_argument("--check", required=True, help="怎么查：量什么、多少算过")
    p.add_argument("--number", default="", help="从多少改到多少")
    p.add_argument("--title", help="一句话的名字，不写就用规矩的前十个字")
    a = p.parse_args(argv)

    line = lambda s: " ".join(s.split())
    row = [f"## {date.today():%Y-%m-%d} · {line(a.title or a.rule)[:14 if a.title else 10]}", f"- 原话：{line(a.said)}", f"- 病根：{line(a.why)}"]
    if a.number:
        row.append(f"- 翻译成数：{line(a.number)}")
    row += [f"- 规矩：{line(a.rule)}", f"- 怎么查：{line(a.check)}"]

    text = rules.MINE.read_text(encoding="utf-8").replace("（从这里往下加）", "").rstrip()
    rules.MINE.write_text(text + "\n\n" + "\n".join(row) + "\n", encoding="utf-8")
    n = len(rules.mine())
    print(f"记上了。你自己的第 {n} 条，本子上一共 {len(rules.book()) + n} 条。")
    return 0
