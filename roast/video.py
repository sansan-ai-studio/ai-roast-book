"""量一条片子：死画面有多少、开头动不动、几秒换一个主意、声音和画面齐不齐。需要系统里有 ffmpeg。"""
from __future__ import annotations

import base64
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

from .checks import Check

W, H, FPS = 320, 180, 10


def _run(*args: str) -> bytes:
    return subprocess.run(args, stdout=subprocess.PIPE, check=True).stdout


def probe(path: Path) -> dict:
    raw = _run("ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,avg_frame_rate,duration:format=duration", "-of", "json", str(path))
    info = json.loads(raw)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    num, den = (video.get("avg_frame_rate") or "0/1").split("/")
    seconds = lambda s: float(s["duration"]) if s and s.get("duration") else None
    return {
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": round(float(num) / max(float(den), 1), 2),
        "video_seconds": seconds(video) or float(info["format"]["duration"]),
        "audio_seconds": seconds(audio),
    }


def frames(path: Path) -> np.ndarray:
    raw = _run("ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-")
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def strip(path: Path, seconds: float, count: int = 24, width: int = 320) -> list[dict]:
    """均匀抽几张小图，画时间线用。"""
    out = []
    for i in range(count):
        t = seconds * (i + 0.5) / count
        jpg = _run("ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "5", "-f", "mjpeg", "-")
        out.append({"t": round(t, 2), "src": "data:image/jpeg;base64," + base64.b64encode(jpg).decode()})
    return out


def runs(mask: np.ndarray) -> list[tuple[int, int]]:
    edge = np.flatnonzero(np.diff(np.r_[False, mask, False].astype(np.int8)))
    return list(zip(edge[::2].tolist(), edge[1::2].tolist()))


def measure(path: Path) -> dict:
    a = frames(path).astype(np.int16)
    n = len(a)
    step = np.abs(np.diff(a, axis=0)).mean(-1)
    moving = (step > 10).mean((1, 2))          # 这一刻，画面里有多大面积在动
    dead = moving < 0.002                      # 千分之二都不到，就算死的
    still = [(s / FPS, e / FPS) for s, e in runs(dead)]
    blocks = a.reshape(n, 9, 20, 16, 20, 3).mean((2, 4))
    drift = np.abs(blocks[30:] - blocks[:-30]).mean((1, 2, 3)) if n > 31 else np.array([0.0])
    jump = step.mean((1, 2)) > 28
    cuts = [round((s + 1) / FPS, 1) for s, _ in runs(jump)]
    info = probe(path)
    av = None if info["audio_seconds"] is None else round(abs(info["video_seconds"] - info["audio_seconds"]), 3)
    return {
        **info,
        "seconds": round(n / FPS, 1),
        "dead": round(float(dead.mean() * 100), 1),
        "longest": round(max((e - s for s, e in still), default=0), 1),
        "opening": round(float(moving[: 2 * FPS].mean() * 100), 1),
        "drift": round(float(np.median(drift)), 1),
        "cuts": cuts,
        "pace": round(n / FPS / max(1, len(cuts) + 1), 1),
        "av": av,
        "still": [(round(s, 1), round(e, 1)) for s, e in still if e - s >= 0.4],
        "motion": [round(float(v) * 100, 1) for v in moving],
    }


def judge(m: dict) -> list[Check]:
    long_ones = [s for s in m["still"] if s[1] - s[0] > 1.5]
    out = [
        Check("动01", "死画面占比", m["dead"], "%", 21, "low", 60, f"有 {m['dead']}% 的时间画面一动不动，压到两成以下。", m["still"]),
        Check("动01", "最长一次停顿", m["longest"], "秒", 1.5, "low", 4, f"有一次停了 {m['longest']} 秒没动，别超过 1.5 秒。", long_ones),
        Check("动03", "开头两秒在动的面积", m["opening"], "%", 10, "high", 60, f"开头两秒只有 {m['opening']}% 的画面在动，开头要大动。", [(0, 2)]),
        Check("动04", "和三秒前的差别", m["drift"], "", 11, "high", 60, "画面和三秒前差不多，看着单调。每三秒换一个主意。"),
        Check("动05", "平均几秒换一次画面", m["pace"], "秒", None, "low", 10),
    ]
    if m["av"] is not None:
        out.append(Check("动11", "声音和画面差几秒", m["av"], "秒", 0.05, "low", 0.5, f"声音和画面差 {m['av']} 秒，先查是不是接歪了。"))
    return out


def inspect(path: Path) -> dict:
    if not shutil.which("ffmpeg"):
        raise SystemExit("没找到 ffmpeg，先装上再来：https://ffmpeg.org/download.html")
    m = measure(path)
    return {"kind": "video", "file": path.name, "meta": m, "checks": [c.dict() for c in judge(m)], "strip": strip(path, m["video_seconds"])}
