"""量一份口播稿：像不像人说的话、好处来得早不早、跟上一条重不重。不用装任何东西。"""
from __future__ import annotations

import re
from pathlib import Path

from .checks import Check

# 类别：(规矩编号, 查的是什么, 正则, 怎么说)
PATTERNS = {
    "报数": ("稿02", "报数的词", r"第[一二三四五六七八九十]+[，,、：:条点步]|首先|其次|再次|最后一点|总之|综上|总的来说", "在报数。改成用事情推着走。"),
    "含糊": ("稿03", "含糊的数", r"大量|众多|多条|若干|不少|许多|一千多|几百条|上百", "数字含糊。给准的，或者别给。"),
    "大词": ("稿06", "大词", r"智能体|赋能|闭环|底层逻辑|生态|矩阵|抓手|颗粒度|范式|维度|链路|沉淀", "有大词。能换成具体名字就换。"),
    "废话": ("稿07", "废话开场", r"先交个底|先说结论|话不多说|言归正传|众所周知|在当今|随着.{0,8}的发展|不得不说|值得一提", "垫了废话。直接说。"),
    "催人": ("稿11", "催人的话", r"评论区|点赞|关注我|扣\s*[1１]|一键三连|收藏起来|私信我", "在催人。删掉，停在最有力的那句上。"),
    "许诺": ("稿11", "不该许的诺", r"保证|百分百|100%|必火|必爆|一键(?!三连)|包会|稳赚", "许诺太满。做不到的话别写。"),
    "套话": ("稿14", "谁都能说的话", r"时光荏苒|岁月如梭|光阴似箭|回顾这一年|回顾全年|在.{0,14}(?:指导|领导|支持|带领|帮助|关怀)下|现将.{0,14}(?:如下|汇报)|取得了一定的?成绩|再接再厉|砥砺前行|脚踏实地|努力拼搏|贡献(?:更多|自己的)?力量|以.{2,8}为(?:中心|导向|核心|基础|抓手)|成绩属于过去|奋斗成就未来|不断提升|持续提升|进一步(?:提升|加强|提高|积累)|顺风顺水|有滋有味|健健康康|越来越鼓|披荆斩棘|所向披靡|万事如意|心想事成|身体健康|[阖合]家(?:欢乐|幸福|安康)|财源(?:滚滚|广进)|步步高升|事事顺[心利]|平安(?:喜乐|顺遂)|一切顺遂|前程似锦|笑口常开|大吉大利|福气满满|好运连连|有梦有远方", "换谁的名字都能用。写一件只有你干过的事。"),
    "书面": ("声02", "书面语", r"经分析|研究表明|分析得出|综合来看|具有重要|能够有效|进行了|从而|因此|然而|此外", "书面语。换成嘴上会说的词。"),
}


def bare(s: str) -> str:
    return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s)


def body(text: str) -> str:
    """去掉备注：一行 --- 后面的、# 和 > 开头的、（画面：……）。"""
    text = re.split(r"^---\s*$", text, flags=re.M)[0]
    text = re.sub(r"（画面[：:].*?）", "", text, flags=re.S)
    return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(("#", ">", "---"))).strip()


def same_length(text: str, least: int = 30, ratio: float = 1.28) -> list[tuple[int, int]]:
    """连着几段差不多一样长：最长的一串，每一段给出（从第几个字符开始，多少个字）。短句和小标题不算。"""
    paras = [(x.start(), len(bare(x.group(0)))) for x in re.finditer(r"[^\n]+", text)]
    paras = [p for p in paras if p[1] >= least]
    best: list[tuple[int, int]] = []
    for i in range(len(paras)):
        for j in range(i + 1, len(paras) + 1):
            run = [n for _, n in paras[i:j]]
            if max(run) > ratio * min(run):
                break
            if j - i > len(best):
                best = paras[i:j]
    return best


def overlap(a: str, b: str, n: int = 6) -> float:
    """六个字以上一模一样的地方，占这篇的百分之几。"""
    a, b = bare(a), bare(b)
    seen = {b[i : i + n] for i in range(len(b) - n + 1)}
    hit = [False] * len(a)
    for i in range(len(a) - n + 1):
        if a[i : i + n] in seen:
            hit[i : i + n] = [True] * n
    return round(100 * sum(hit) / max(1, len(a)), 1)


def measure(text: str, benefit: str | None = None, previous: str | None = None) -> dict:
    s = body(text)
    c = bare(s)
    lines = [bare(x) for x in re.split(r"[。？！?!\n]", s) if bare(x)]
    m = {
        "chars": len(c),
        "seconds": round(len(c) / 5.8),
        "mean": round(sum(map(len, lines)) / max(1, len(lines)), 1),
        "longest": max(map(len, lines), default=0),
        "text": s,
        "marks": [],
    }
    for kind, (rule, _, pattern, _) in PATTERNS.items():
        for x in re.finditer(pattern, s):
            m["marks"].append({"kind": kind, "rule": rule, "start": x.start(), "end": x.end(), "word": x.group(0)})
    m["even"] = [{"start": a, "end": a + len(s[a:].split("\n", 1)[0]), "n": n} for a, n in same_length(s)]
    if benefit:
        at = c.find(bare(benefit))
        m["benefit"] = {"word": benefit, "at": at + 1 if at >= 0 else None}
    if previous is not None:
        m["overlap"] = overlap(s, body(previous))
    return m


def judge(m: dict) -> list[Check]:
    out = []
    if "benefit" in m:
        at = m["benefit"]["at"]
        note = f"第 {at} 个字才说到好处，太晚了，往前 25 个字里挪。" if at else "整篇没提观众能得到什么。"
        out.append(Check("稿04", "好处在第几个字", at if at else 999, "", 60, "low", 120, note))
    for kind, (rule, name, _, say) in PATTERNS.items():
        words = [k["word"] for k in m["marks"] if k["kind"] == kind]
        out.append(Check(rule, name, len(words), "处", 0, "low", 5, say, sorted(set(words))))
    if len(m["even"]) > 1:
        out.append(Check("稿13", "几段一样长", len(m["even"]), "段", 3, "low", 8, f"有 {len(m['even'])} 段差不多长（{'、'.join(str(e['n']) for e in m['even'])} 个字）。该长的长，该短的短。"))
    out.append(Check("声02", "最长一句几个字", m["longest"], "字", 45, "low", 90, f"最长一句 {m['longest']} 个字，一口气念不完，拆开。"))
    if "overlap" in m:
        out.append(Check("动10", "和上一条重合", m["overlap"], "%", 8, "low", 30, f"和上一条有 {m['overlap']}% 重合，压到 5% 以下。"))
    return out


def inspect(path: Path, benefit: str | None = None, previous: Path | None = None) -> dict:
    prev = previous.read_text(encoding="utf-8") if previous else None
    m = measure(path.read_text(encoding="utf-8"), benefit, prev)
    return {"kind": "script", "file": path.name, "meta": m, "checks": [c.dict() for c in judge(m)]}
