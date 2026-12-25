"""把报告的样子、网页版的查法、全部规矩合成一个双击就能开的 体检.html。改了规矩以后跑一遍：python tools/build_page.py"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from roast import REPO, __version__, rules, script  # noqa: E402

CSS = """
.gate{max-width:900px;margin:0 auto;padding:54px 0 0}
.drop{position:relative;display:grid;place-items:center;align-content:center;gap:12px;height:400px;border-radius:22px;cursor:pointer;background:radial-gradient(120% 130% at 50% 0,rgba(242,47,58,.20),rgba(242,47,58,.04) 60%),var(--panel);border:3px dashed rgba(242,47,58,.55);transition:transform .18s,border-color .18s,background .18s}
.drop:hover,.drop:focus-within{border-color:var(--red)}.drop.over{transform:scale(1.02);border-style:solid;border-color:var(--red);background:radial-gradient(120% 130% at 50% 0,rgba(242,47,58,.42),rgba(242,47,58,.12) 60%),var(--panel)}
.drop input{position:absolute;inset:0;opacity:0;cursor:pointer}.drop b{font-size:46px;font-weight:900;letter-spacing:.01em;line-height:1.2}.drop i{font-style:normal;color:var(--dim);font-size:16px}
.drop .hit{width:92px;height:116px;border-radius:9px 26px 9px 9px;margin-bottom:10px;background:linear-gradient(150deg,#f5efe4,#d9d0c0);box-shadow:0 18px 40px rgba(0,0,0,.5);position:relative;transition:transform .25s}.drop .hit:before{content:"";position:absolute;left:16px;right:16px;top:44px;height:9px;border-radius:5px;background:#1b1817;box-shadow:0 18px 0 rgba(27,24,23,.28),0 36px 0 rgba(27,24,23,.28)}.drop .hit:after{content:"";position:absolute;right:0;top:0;width:28px;height:28px;border-radius:0 26px 0 9px;background:var(--red)}.drop:hover .hit,.drop.over .hit{transform:translateY(-8px) rotate(-4deg)}
.drop.busy .hit{animation:spin 1s infinite ease-in-out}@keyframes spin{50%{transform:translateY(-10px) rotate(6deg)}}
.paste{display:grid;grid-template-columns:1fr auto;gap:12px;margin-top:18px}.paste textarea{height:92px;resize:vertical;font:inherit;font-size:16px;color:var(--ink);background:var(--panel);border:1px solid var(--line2);border-radius:14px;padding:14px 18px}.paste textarea:focus{outline:2px solid var(--red);border-color:transparent}
.paste button,.again{font:inherit;font-weight:800;color:#fff;background:var(--red);border:0;border-radius:14px;padding:0 30px;font-size:19px;cursor:pointer}.again{padding:3px 14px;font-size:13px;border-radius:8px}
.oops{margin-top:16px;padding:14px 18px;border-radius:12px;background:rgba(242,47,58,.14);border:1px solid rgba(242,47,58,.5);font-weight:700}
.what{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:26px;font-size:14px;color:var(--dim)}.what .chip{margin-right:9px;border-color:var(--red);color:var(--red)}
.grab{margin:64px 0 40px}.grab h2{font-size:30px;font-weight:900;margin:0 0 6px}.grab>p{color:var(--dim);font-size:16px;margin:0 0 22px}.grab>div{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.grab button{font:inherit;text-align:left;cursor:pointer;display:flex;flex-direction:column;gap:12px;min-height:212px;padding:20px 22px 18px;border:0;border-radius:18px;background:linear-gradient(170deg,#fbf6ec,#e6dccb);color:#1b1512;box-shadow:0 16px 34px rgba(0,0,0,.42);transition:transform .16s,box-shadow .16s}.grab button:hover{transform:translateY(-5px) rotate(-.6deg);box-shadow:0 24px 44px rgba(0,0,0,.5)}.grab button:focus-visible{outline:3px solid var(--red);outline-offset:3px}
.grab small{align-self:flex-start;font-size:14px;font-weight:800;color:#fff;background:var(--red);border-radius:7px;padding:3px 10px}.grab b{font-size:20px;line-height:1.5;font-weight:800;flex:1}.grab u{text-decoration:none;border-bottom:2px solid var(--red)}.grab i{font-style:normal;font-size:14px;color:#8a7b6c}.grab button.ok{background:linear-gradient(170deg,#eafbef,#c9ecd4)}.grab button.ok i{color:#1c8a47;font-weight:800}
@media(max-width:900px){.grab>div{grid-template-columns:1fr}.grab button{min-height:0}.gate{padding-top:26px}.drop{height:330px}.drop b{font-size:36px}.what{grid-template-columns:1fr 1fr}.paste{grid-template-columns:1fr}.paste button{height:52px}.home header .meta{width:100%}}
"""


def build() -> str:
    page = (ROOT / "roast" / "report.html").read_text(encoding="utf-8")
    keep = {n: r for n, r in rules.book().items() if r["章"] in ("汇报和PPT", "稿子和标题", "声音")}
    dump = lambda x: json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
    order = ["稿13", "报01", "稿14", "聊01", "聊02", "聊03"]
    say = sorted((r for r in rules.book().values() if r.get("抄走")), key=lambda r: order.index(r["编号"]) if r["编号"] in order else 99)
    say = [[r["什么时候"], r["抄走"]] for r in say]
    head = f"const VERSION={dump(__version__)},REPO={dump(REPO)},BOOK={dump(keep)},PATTERNS={dump(script.PATTERNS)},SAY={dump(say)};\n"
    engine = (ROOT / "tools" / "engine.js").read_text(encoding="utf-8")
    assert page.count("/*ENGINE*/") == 1 and page.count("</style>") == 1
    return page.replace("/*ENGINE*/", head + engine).replace("</style>", CSS + "</style>")


if __name__ == "__main__":
    out = ROOT / "体检.html"
    out.write_text(build(), encoding="utf-8")
    print(out, len(out.read_bytes()) // 1024, "KB")
