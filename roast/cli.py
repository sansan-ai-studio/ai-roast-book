"""命令行入口：python -m roast <图|片子|稿子|PPT>"""
from __future__ import annotations

import argparse
import json
import os
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

from . import __version__, report, rules

IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
SCRIPT = {".txt", ".md"}
SLIDES = {".pptx", ".pptm", ".potx"}


def parse(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog="roast", description="交活之前，先照着错题本查一遍。", formatter_class=argparse.RawDescriptionHelpFormatter,
                                epilog="例子：\n  python -m roast 片子.mp4\n  python -m roast 新图.jpg --before 旧图.jpg\n  python -m roast 稿子.txt --benefit 开源 --previous 上一条.txt\n  python -m roast 年终汇报.pptx\n  python -m roast note 像地摊货 --why 光从正面打 --rule 别顺光 --check 夹角不超过120度")
    p.add_argument("file", type=Path, help="一张图、一条片子、一篇稿子，或者一份 PPT")
    p.add_argument("--before", type=Path, help="改之前的那张图，放一起比")
    p.add_argument("--benefit", help="稿子里给观众的好处是哪个词")
    p.add_argument("--previous", type=Path, help="上一条稿子，查重合")
    p.add_argument("--add", nargs=2, action="append", default=[], metavar=("编号", "说明"), help="自己用眼睛看出来的刺，写进报告，可以加好几条")
    p.add_argument("--out", type=Path, help="报告放哪儿，默认放在原文件旁边")
    p.add_argument("--json", action="store_true", help="只打印 JSON，给 AI 读")
    p.add_argument("--open", action="store_true", help="查完直接在浏览器里打开报告")
    p.add_argument("--version", action="version", version=f"roast {__version__}")
    return p.parse_args(argv)


def inspect(a: argparse.Namespace) -> dict:
    kind = a.file.suffix.lower()
    if kind in IMAGE:
        from . import image

        r = image.inspect(a.file)
        if a.before:
            r["before"] = image.inspect(a.before)
    elif kind in VIDEO:
        from . import video

        r = video.inspect(a.file)
    elif kind in SCRIPT:
        from . import script

        r = script.inspect(a.file, a.benefit, a.previous)
    elif kind in SLIDES:
        from . import slides

        r = slides.inspect(a.file)
    elif kind == ".ppt":
        raise SystemExit("这是老格式的 .ppt。用 PowerPoint 或者 WPS 打开，另存为 .pptx 再来。")
    else:
        raise SystemExit(f"不认识这种文件：{a.file.suffix}。图、片子（mp4/mov）、稿子（txt/md）、PPT（pptx）都行。")

    book = {**rules.book(), **{x["编号"]: x for x in rules.mine()}}
    used = {c["rule"] for c in r["checks"]}
    r["added"] = [{"rule": n.strip(), "note": s} for n, s in a.add]
    r["rules"] = {n: book[n] for n in used | {x["rule"] for x in r["added"]} if n in book}
    r["eyes"] = [{"编号": x["编号"], "一句话": x["一句话"], "怎么查": x.get("怎么查", "")} for x in rules.by_eye(r["kind"], used | {x["rule"] for x in r["added"]})]
    judged = [c for c in r["checks"] if c["ok"] is not None]
    r["score"] = {"passed": sum(c["ok"] for c in judged), "total": len(judged), "thorns": sum(not c["ok"] for c in judged) + len(r["added"])}
    r["version"], r["time"] = __version__, datetime.now().strftime("%Y-%m-%d %H:%M")
    return r


def show(r: dict, path: Path | None) -> None:
    tty = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None
    paint = lambda s, c: f"\033[{c}m{s}\033[0m" if tty else s
    red, green, dim, bold = (lambda s: paint(s, "31")), (lambda s: paint(s, "32")), (lambda s: paint(s, "2")), (lambda s: paint(s, "1"))
    print(f"\n  {bold('AI 挨骂手册')} {dim('v' + r['version'])}   {r['file']}\n")
    for c in r["checks"]:
        mark = dim("·") if c["ok"] is None else green("✓") if c["ok"] else red("✗")
        value = "没提到" if c["value"] == 999 else f"{c['value']:g}{c['unit']}"
        line = "" if c["limit"] is None else dim(f"  及格线 {'≤' if c['better'] == 'low' else '≥'} {c['limit']:g}")
        print(f"  {mark} {c['rule']}  {c['name']}  {bold(value)}{line}")
    bad = [c for c in r["checks"] if c["ok"] is False]
    s = r["score"]
    print(f"\n  自动查了 {s['total']} 项，过了 {s['passed']} 项。" + (red(f"挑出 {s['thorns']} 根刺：") if s["thorns"] else green("机器没挑出刺。")))
    for c in bad:
        print(f"    {red(c['rule'])}  {c['note']}")
    for x in r["added"]:
        print(f"    {red(x['rule'])}  {x['note']}  {dim('（自己看出来的）')}")
    print(f"  还有 {len(r['eyes'])} 条要用眼睛看，报告里列好了。")
    if path:
        print(f"\n  报告：{path}\n")


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):      # 有的 Windows 命令行认不全这些字
        sys.stdout.reconfigure(errors="replace", **({"encoding": "utf-8"} if "--json" in argv else {}))
    if argv[:1] == ["note"]:
        from . import note

        return note.main(argv[1:])
    a = parse(argv)
    for f in filter(None, (a.file, a.before, a.previous)):
        if not f.exists():
            raise SystemExit(f"没有这个文件：{f}")
    r = inspect(a)
    if a.json:
        slim = {k: v for k, v in r.items() if k not in ("picture", "strip")}
        slim["meta"] = {k: v for k, v in r["meta"].items() if k not in ("motion", "heat", "text", "slides")}
        if r["kind"] == "slides":
            slim["pages"] = [{k: v for k, v in p.items() if k not in ("shapes", "bg")} for p in r["meta"]["slides"]]
        if "before" in r:
            slim["before"] = {"file": r["before"]["file"], "checks": r["before"]["checks"]}
        print(json.dumps(slim, ensure_ascii=False, indent=1))
    else:
        path = report.write(r, a.out or a.file.with_name(a.file.stem + "_体检报告.html"))
        show(r, path)
        if a.open:
            webbrowser.open(path.resolve().as_uri())
    return 1 if r["score"]["thorns"] else 0
