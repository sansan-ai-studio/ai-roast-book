"""量一份 PPT：哪页字太多、哪页的字最后一排看不清、有没有一眼先看哪儿。只用 Python 自带的东西读 .pptx。"""
from __future__ import annotations

import base64
import io
import posixpath
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from .checks import Check

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
WORDS, LINES, SMALLEST, TIMES = 40, 4, 24, 1.5      # 及格线，改这里就行


def words(s: str) -> int:
    """一个汉字算一个，一串数字或者一个英文词算一个，标点不算。"""
    return len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9][A-Za-z0-9.,%:/+\-]*", s))


class Deck:
    def __init__(self, path: Path):
        self.z = zipfile.ZipFile(path)
        self.names = set(self.z.namelist())
        root = self.xml("ppt/presentation.xml")
        size = root.find(P + "sldSz")
        self.w, self.h = int(size.get("cx")), int(size.get("cy"))
        rel = self.rels("ppt/presentation.xml")
        self.slides = [rel[s.get(R + "id")][1] for s in root.iter(P + "sldId")]

    def xml(self, name: str) -> ET.Element:
        return ET.fromstring(self.z.read(name))

    def rels(self, name: str) -> dict[str, tuple[str, str]]:
        d, f = posixpath.split(name)
        r = f"{d}/_rels/{f}.rels"
        if r not in self.names:
            return {}
        out = {}
        for x in self.xml(r):
            t = x.get("Target", "")
            full = t.lstrip("/") if t.startswith("/") else posixpath.normpath(posixpath.join(d, t))
            out[x.get("Id")] = (x.get("Type", "").rsplit("/", 1)[-1], full)
        return out

    def link(self, name: str, kind: str) -> str | None:
        return next((t for k, t in self.rels(name).values() if k == kind and t in self.names), None)


def theme(deck: Deck, master: str | None) -> dict[str, str]:
    """主题色：PPT 里很多颜色只写了个代号。"""
    name = deck.link(master, "theme") if master else None
    out: dict[str, str] = {}
    if name:
        scheme = deck.xml(name).find(f".//{A}clrScheme")
        for c in list(scheme) if scheme is not None else []:
            v = c[0]
            out[c.tag.replace(A, "")] = "#" + (v.get("val") if v.tag == A + "srgbClr" else v.get("lastClr", "000000"))
    out.update({"tx1": out.get("dk1", "#000000"), "bg1": out.get("lt1", "#FFFFFF"), "tx2": out.get("dk2", "#333333"), "bg2": out.get("lt2", "#EEEEEE")})
    return out


def colour(el: ET.Element | None, th: dict[str, str]) -> str | None:
    """直接挂在 el 底下的填充色。渐变取第一个颜色。"""
    if el is None:
        return None
    if el.find(A + "noFill") is not None:
        return None
    fill = el.find(A + "solidFill")
    if fill is None:
        g = el.find(A + "gradFill")
        fill = g.find(f"{A}gsLst/{A}gs") if g is not None else None
    if fill is None or not len(fill):
        return None
    c = fill[0]
    return "#" + c.get("val") if c.tag == A + "srgbClr" else th.get(c.get("val", ""), "#888888")


def ph(sp: ET.Element) -> tuple[str, str] | None:
    e = sp.find(f".//{P}nvPr/{P}ph")
    return None if e is None else (e.get("type", "body"), e.get("idx", "0"))


def same(tree: ET.Element | None, key: tuple[str, str] | None) -> ET.Element | None:
    """版式、母版里跟它对应的那个占位框。"""
    if tree is None or key is None:
        return None
    all_ = [(ph(s), s) for s in tree.iter(P + "sp") if ph(s)]
    kind = {"ctrTitle": "title", "subTitle": "body"}.get(key[0], key[0])
    return next((s for k, s in all_ if k[1] == key[1] and key[1] != "0"), None) or next((s for k, s in all_ if {"ctrTitle": "title", "subTitle": "body"}.get(k[0], k[0]) == kind), None)


def level_size(style: ET.Element | None, lvl: int) -> int | None:
    d = style.find(f"{A}lvl{lvl + 1}pPr/{A}defRPr") if style is not None else None
    return int(d.get("sz")) if d is not None and d.get("sz") else None


def box(el: ET.Element | None) -> tuple[float, ...] | None:
    x = el.find(f"{P}spPr/{A}xfrm") if el is not None else None
    x = el.find(P + "xfrm") if x is None and el is not None else x
    if x is None or x.find(A + "off") is None:
        return None
    o, e = x.find(A + "off"), x.find(A + "ext")
    return int(o.get("x")), int(o.get("y")), int(e.get("cx")), int(e.get("cy"))


def walk(tree: ET.Element, f=(1.0, 0.0, 1.0, 0.0)):
    """挨个交出形状和它在页面上的位置，成组的也算好。"""
    for el in tree:
        if el.tag == P + "grpSp":
            x = el.find(f"{P}grpSpPr/{A}xfrm")
            g = f
            if x is not None and x.find(A + "chExt") is not None:
                o, e, co, ce = (x.find(A + k) for k in ("off", "ext", "chOff", "chExt"))
                kx, ky = int(e.get("cx")) / max(1, int(ce.get("cx"))), int(e.get("cy")) / max(1, int(ce.get("cy")))
                g = (f[0] * kx, f[1] + f[0] * (int(o.get("x")) - kx * int(co.get("x"))), f[2] * ky, f[3] + f[2] * (int(o.get("y")) - ky * int(co.get("y"))))
            yield from walk(el, g)
        elif el.tag in (P + "sp", P + "pic", P + "graphicFrame"):
            yield el, f


def thumb(raw: bytes) -> str | None:
    try:
        from PIL import Image

        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.thumbnail((360, 360))
        b = io.BytesIO()
        im.save(b, "JPEG", quality=78)
        return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    except Exception:
        return None


def read(deck: Deck, n: int, name: str) -> dict:
    root, rel = deck.xml(name), deck.rels(name)
    layout = deck.link(name, "slideLayout")
    master = deck.link(layout, "slideMaster") if layout else None
    lt, mt = (deck.xml(x) if x else None for x in (layout, master))
    th, styles = theme(deck, master), mt.find(P + "txStyles") if mt is not None else None
    unit = 540 * 12700 / deck.h                      # 换算成 7.5 英寸高的页面，大小才好比
    page = {"n": n, "shapes": [], "bg": "#FFFFFF"}
    for t in (root, lt, mt):
        c = colour(t.find(f"{P}cSld/{P}bg/{P}bgPr"), th) if t is not None else None
        if c:
            page["bg"] = c
            break
    sizes: list[float] = []
    lines = 0
    text_all = []
    for el, f in walk(root.find(f"{P}cSld/{P}spTree")):
        key = ph(el)
        if key and key[0] in ("dt", "ftr", "sldNum"):
            continue
        la, ma = same(lt, key), same(mt, key)
        b = box(el) or box(la) or box(ma) or (0, 0, deck.w, deck.h)
        x, y, w, h = f[0] * b[0] + f[1], f[2] * b[1] + f[3], f[0] * b[2], f[2] * b[3]
        s = {"x": x / deck.w, "y": y / deck.h, "w": w / deck.w, "h": h / deck.h, "fill": colour(el.find(P + "spPr"), th), "text": []}
        if el.tag == P + "pic":
            e = el.find(f".//{A}blip")
            target = rel.get(e.get(R + "embed"), ("", ""))[1] if e is not None else ""
            s["pic"] = thumb(deck.z.read(target)) if target in deck.names else None
            s["fill"] = s["fill"] or "#9AA0A6"
        for body in list(el.iter(P + "txBody")) + list(el.iter(A + "txBody")):
            fit = body.find(f"{A}bodyPr/{A}normAutofit")
            shrink = int(fit.get("fontScale", "100000")) / 100000 if fit is not None else 1.0      # 字放不下，PPT 会自己偷偷缩小
            kind = "titleStyle" if key and key[0] in ("title", "ctrTitle") else "bodyStyle" if key else "otherStyle"
            for p in body.findall(A + "p"):
                pr = p.find(A + "pPr")
                lvl = int(pr.get("lvl", 0)) if pr is not None else 0
                base = level_size(body.find(A + "lstStyle"), lvl)
                for up in (la, ma):
                    base = base or level_size(up.find(f"{P}txBody/{A}lstStyle") if up is not None else None, lvl)
                base = base or level_size(styles.find(P + kind) if styles is not None else None, lvl) or 1800
                line, big, col = "", 0.0, None
                for run in p:
                    if run.tag not in (A + "r", A + "fld"):
                        continue
                    t = run.findtext(A + "t") or ""
                    rp = run.find(A + "rPr")
                    pt = (int(rp.get("sz")) if rp is not None and rp.get("sz") else base) / 100 * shrink * unit
                    if words(t):
                        sizes.append(pt)
                        big = max(big, pt)
                        col = col or colour(rp, th)
                    line += t
                if words(line):
                    lines += 1
                    text_all.append(line.strip())
                    s["text"].append({"t": line.strip(), "pt": round(big, 1), "color": col or th.get("tx1", "#000000"), "align": (pr.get("algn", "l") if pr is not None else "l")})
        page["shapes"].append(s)
    note = deck.link(name, "notesSlide")
    talk = ""
    if note:
        for sp in deck.xml(note).iter(P + "sp"):
            if (ph(sp) or ("",))[0] == "body":
                talk = "".join(t.text or "" for t in sp.iter(A + "t"))
    order = sorted({round(v, 1) for v in sizes}, reverse=True)
    page.update(words=words(" ".join(text_all)), lines=lines, smallest=round(min(sizes), 1) if sizes else None,
                biggest=round(order[0], 1) if order else None, ratio=round(order[0] / order[1], 2) if len(order) > 1 else None, notes=words(talk))
    bad = []
    if page["words"] > WORDS or lines > LINES:
        bad.append("报01")
    if page["smallest"] is not None and page["smallest"] < SMALLEST:
        bad.append("报02")
    if page["ratio"] is not None and page["ratio"] < TIMES:
        bad.append("报03")
    page["bad"] = bad
    return page


def measure(path: Path) -> dict:
    deck = Deck(path)
    pages = [read(deck, i, s) for i, s in enumerate(deck.slides, 1)]
    return {"pages": len(pages), "aspect": round(deck.w / deck.h, 4), "words": sum(p["words"] for p in pages), "slides": pages}


def judge(m: dict) -> list[Check]:
    ps = [p for p in m["slides"] if p["words"]]
    if not ps:
        return []
    out = []
    a = max(ps, key=lambda p: p["words"])
    over = [p["n"] for p in ps if p["words"] > WORDS]
    out.append(Check("报01", "字最多的一页", a["words"], "字", WORDS, "low", max(120, a["words"]), f"第 {a['n']} 页有 {a['words']} 个字，念一遍要 {round(a['words'] / 5.8)} 秒。留一件事，剩下的搬到备注里。", over))
    b = max(ps, key=lambda p: p["lines"])
    out.append(Check("报01", "行最多的一页", b["lines"], "行", LINES, "low", max(12, b["lines"]), f"第 {b['n']} 页塞了 {b['lines']} 行。", [p["n"] for p in ps if p["lines"] > LINES]))
    c = min(ps, key=lambda p: p["smallest"])
    out.append(Check("报02", "最小的字", c["smallest"], "磅", SMALLEST, "high", 60, f"第 {c['n']} 页有 {c['smallest']:g} 磅的字，坐后排看不清。", [p["n"] for p in ps if p["smallest"] < SMALLEST]))
    r = [p for p in ps if p["ratio"] is not None]
    if r:
        d = min(r, key=lambda p: p["ratio"])
        out.append(Check("报03", "最大的字比第二大的大几倍", d["ratio"], "倍", TIMES, "high", 6, f"第 {d['n']} 页最大的字只比第二大的大 {d['ratio']:g} 倍，不知道先看哪儿。", [p["n"] for p in r if p["ratio"] < TIMES]))
    out.append(Check("报04", "写了备注的页", sum(p["notes"] > 0 for p in ps), "页", None, "high", len(ps)))
    return out


def inspect(path: Path) -> dict:
    m = measure(path)
    return {"kind": "slides", "file": path.name, "meta": m, "checks": [c.dict() for c in judge(m)]}
