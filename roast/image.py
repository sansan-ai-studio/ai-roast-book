"""量一张图，或者比改前改后两张图。量的是「差在哪」，不是「美不美」。"""
from __future__ import annotations

import base64
import io
from pathlib import Path

import numpy as np
from PIL import Image

from .checks import Check

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
RATIOS = (16 / 9, 9 / 16, 4 / 3, 3 / 4, 1, 2.35, 3 / 2, 2 / 3)
GRID = (32, 18)  # 细节热力图：横 32 格，竖 18 格


def load(path: Path, width: int = 960) -> tuple[np.ndarray, int, int]:
    im = Image.open(path).convert("RGB")
    w, h = im.size
    small = im.resize((width, round(h * width / w)), Image.LANCZOS)
    return np.asarray(small, np.float32) / 255, w, h


def data_url(path: Path, width: int = 1280, quality: int = 84) -> str:
    im = Image.open(path).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def measure(path: Path) -> dict:
    a, w, h = load(path)
    luma = a @ LUMA
    hi, lo = a.max(-1), a.min(-1)
    sat = np.where(hi > 1e-3, (hi - lo) / np.maximum(hi, 1e-3), 0)
    ex, ey = np.abs(np.diff(luma, axis=1)) > 0.04, np.abs(np.diff(luma, axis=0)) > 0.04
    p5, p50, p95 = np.percentile(luma, [5, 50, 95])
    bright = luma >= np.percentile(luma, 85)

    # 每一格里有多少细节：空的地方一眼看得出来
    gx, gy = GRID
    edges = np.zeros_like(luma)
    edges[:, 1:] += ex
    edges[1:, :] += ey
    ch, cw = luma.shape[0] // gy, luma.shape[1] // gx
    cells = edges[: ch * gy, : cw * gx].reshape(gy, ch, gx, cw).mean((1, 3)) * 100

    return {
        "detail": round(float(ex.mean() + ey.mean()) * 100, 1),
        "contrast": round(float(p95 - p5) * 100, 1),
        "black": round(float(p5) * 100, 1),
        "garish": round(float(((sat > 0.72) & (hi > 0.35)).mean() * 100), 1),
        "warmth": round(float((a[..., 0] - a[..., 2])[bright].mean()), 3),
        "night": bool(p50 < 0.25),
        "width": w,
        "height": h,
        "ratio": round(w / h, 3),
        "heat": [[round(float(v), 1) for v in row] for row in cells],
    }


def judge(m: dict) -> list[Check]:
    out = [
        Check("画03", "细节", m["detail"], "", 6, "high", 30, "东西太少，画面偏空。细节先加一个零。"),
        Check("画01", "扎眼的颜色", m["garish"], "%", 6, "low", 15, "大红大绿太多，容易有塑料味。把纯色压到 3% 以下。"),
    ]
    if m["night"]:
        out.append(Check("画03", "灯光冷暖", abs(m["warmth"]), "", 0.03, "high", 0.3, "灯是白的，没有颜色。往暖黄调，让它照亮旁边的墙和地。"))
    else:
        out.append(Check("画15", "明暗差", m["contrast"], "", 40, "high", 100, "最亮和最暗差得太少，灰蒙蒙一片。先换光。"))
    off = min(abs(m["ratio"] / r - 1) for r in RATIOS) * 100
    out.append(Check("画14", "偏离常见比例", round(off, 1), "%", 1, "low", 10, "比例不是常见的那几种，确认一下没有被拉伸。"))
    return out


def inspect(path: Path) -> dict:
    m = measure(path)
    checks = [c.dict() for c in judge(m)]
    return {"kind": "image", "file": path.name, "meta": m, "checks": checks, "picture": data_url(path)}
