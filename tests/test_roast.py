"""python -m unittest discover tests"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
from PIL import Image

from roast import cli, note, rules, script


def rule_ids(checks: list[dict]) -> set[str]:
    return {c["rule"] for c in checks if c["ok"] is False}


class Rules(unittest.TestCase):
    def test_every_rule_is_complete(self):
        book = rules.book()
        self.assertEqual(len(book), 43)
        need = set(json.loads((ROOT / "schema" / "rule.schema.json").read_text(encoding="utf-8"))["required"])
        for r in book.values():
            self.assertTrue(need <= set(r), r["编号"])
            self.assertTrue(all(str(r[k]).strip() for k in need), r["编号"])

    def test_handbook_and_data_agree(self):
        text = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "rules").glob("0[1-4]*.md"))
        for r in rules.book().values():
            self.assertIn(r["编号"], text)
            self.assertIn(r["一句话"], text)


class Script(unittest.TestCase):
    BAD = "首先，先说结论，AI 赋能自媒体。经分析，我看了一千多条视频。第二，评论区扣1，保证你必火。"

    def test_catches_every_kind(self):
        got = rule_ids([c.dict() for c in script.judge(script.measure(self.BAD))])
        self.assertEqual(got, {"稿02", "稿03", "稿06", "稿07", "稿11", "声02"})

    def test_plain_talk_passes(self):
        m = script.measure("AI做的东西又假又廉价？我骂了它一整夜，骂出来一个工具，直接开源了。", benefit="开源")
        self.assertEqual(rule_ids([c.dict() for c in script.judge(m)]), set())
        self.assertEqual(m["benefit"]["at"], 28)

    def test_overlap(self):
        self.assertEqual(script.overlap("今天天气真的很好啊", "今天天气真的很好啊"), 100.0)
        self.assertEqual(script.overlap("今天天气真的很好啊", "我们去吃火锅怎么样呢"), 0.0)

    def test_notes_are_not_counted(self):
        self.assertEqual(script.body("# 标题\n> 备注\n正文（画面：一条街）\n---\n废话"), "正文")


class Pictures(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir)

    def picture(self, name: str, a: np.ndarray) -> Path:
        p = self.dir / name
        Image.fromarray(a.astype(np.uint8)).save(p, quality=95)
        return p

    def test_empty_picture_is_flagged(self):
        from roast import image

        p = self.picture("empty.jpg", np.full((720, 1280, 3), 170))
        self.assertEqual(rule_ids(image.inspect(p)["checks"]), {"画03", "画15"})

    def test_busy_picture_passes(self):
        from roast import image

        rng = np.random.default_rng(1)
        a = np.kron(rng.integers(40, 230, (90, 160, 1)), np.ones((8, 8, 1))).repeat(3, 2)
        self.assertEqual(rule_ids(image.inspect(self.picture("busy.jpg", a))["checks"]), set())

    def test_stretched_picture_is_flagged(self):
        from roast import image

        p = self.picture("odd.jpg", np.zeros((700, 1500, 3)))
        self.assertIn("画14", rule_ids(image.inspect(p)["checks"]))

    def test_report_is_one_safe_file(self):
        p = self.picture("x.jpg", np.zeros((720, 1280, 3)))
        out = self.dir / "r.html"
        code = cli.main([str(p), "--out", str(out), "--add", "画06", "</script><b>没人</b>"])
        html = out.read_text(encoding="utf-8")
        self.assertEqual(code, 1)
        self.assertNotIn("</script><b>", html)
        self.assertNotIn("/*DATA*/null", html)
        self.assertFalse(re.search(r'(?:src|href)="https?://(?!github)', html))


@unittest.skipUnless(shutil.which("ffmpeg"), "没装 ffmpeg")
class Films(unittest.TestCase):
    def film(self, source: str) -> dict:
        from roast import video

        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, "-t", "6", "-pix_fmt", "yuv420p", str(p)], check=True)
            return video.inspect(p)

    def test_still_film_is_dead(self):
        r = self.film("color=gray:s=640x360:r=30")
        self.assertEqual(r["meta"]["dead"], 100.0)
        self.assertTrue({"动01", "动03", "动04"} <= rule_ids(r["checks"]))

    def test_moving_film_is_alive(self):
        r = self.film("testsrc2=s=640x360:r=30")
        self.assertLess(r["meta"]["dead"], 5)
        self.assertNotIn("动01", rule_ids(r["checks"]))


class Notebook(unittest.TestCase):
    def test_note_is_written_and_read_back(self):
        old = rules.MINE
        with tempfile.TemporaryDirectory() as d:
            rules.MINE = Path(d) / "mine.md"
            rules.MINE.write_text(old.read_text(encoding="utf-8"), encoding="utf-8")
            try:
                self.assertEqual(rules.mine(), [])
                note.main(["像地摊货", "--why", "光从正面打", "--rule", "别顺光", "--check", "夹角不超过 120 度"])
                note.main(["太慢了", "--why", "铺垫太长", "--rule", "好处往前放", "--check", "数字数", "--number", "从 385 到 22"])
                got = rules.mine()
            finally:
                rules.MINE = old
        self.assertEqual([g["编号"] for g in got], ["我01", "我02"])
        self.assertEqual(got[1]["翻译成数"], "从 385 到 22")


if __name__ == "__main__":
    unittest.main()
