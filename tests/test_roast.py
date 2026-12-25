"""python -m unittest discover tests"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
from PIL import Image

from roast import cli, note, rules, script, slides


def rule_ids(checks: list[dict]) -> set[str]:
    return {c["rule"] for c in checks if c["ok"] is False}


class Rules(unittest.TestCase):
    def test_every_rule_is_complete(self):
        book = rules.book()
        self.assertEqual(len(book), 53)
        need = set(json.loads((ROOT / "schema" / "rule.schema.json").read_text(encoding="utf-8"))["required"])
        for r in book.values():
            self.assertTrue(need <= set(r), r["编号"])
            self.assertTrue(all(str(r[k]).strip() for k in need), r["编号"])

    def test_handbook_and_data_agree(self):
        text = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "rules").glob("0[1-6]*.md"))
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


    def test_same_length_paragraphs(self):
        same = "\n\n".join("新的一年里我要把每一件小事都认认真真地做好做完不留下一点遗憾" + "啊" * k for k in (1, 3, 2, 4))
        m = script.measure(same)
        self.assertEqual([e["n"] for e in m["even"]], [31, 33, 32, 34])
        self.assertIn("稿13", rule_ids([c.dict() for c in script.judge(m)]))
        mixed = same.split("\n\n")
        mixed[1] = "三月我把一个大客户聊丢了。"
        self.assertNotIn("稿13", rule_ids([c.dict() for c in script.judge(script.measure("\n\n".join(mixed)))]))

    def test_stock_phrases(self):
        m = script.measure("时光荏苒，回顾这一年，在领导的指导下，我脚踏实地。")
        self.assertEqual(sum(k["rule"] == "稿14" for k in m["marks"]), 4)


def deck(path: Path, pages: list[tuple[list[tuple[str, float]], str]]) -> Path:
    """不靠别的库，手写一份最小的 .pptx：每页给几行（字，磅），再加一段备注。"""
    ns = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    rel = lambda rows: '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="{i}" Type="http://x/{k}" Target="{t}"/>' for i, k, t in rows) + "</Relationships>"
    body = lambda rows, ph="": f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="x"/><p:cNvSpPr/><p:nvPr>{ph}</p:nvPr></p:nvSpPr><p:spPr/><p:txBody><a:bodyPr/>' + "".join(f'<a:p><a:r><a:rPr sz="{int(s * 100)}"/><a:t>{t}</a:t></a:r></a:p>' for t, s in rows) + "</p:txBody></p:sp>"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("ppt/presentation.xml", f'<p:presentation {ns}><p:sldIdLst>' + "".join(f'<p:sldId id="{256 + i}" r:id="r{i}"/>' for i in range(len(pages))) + '</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/></p:presentation>')
        z.writestr("ppt/_rels/presentation.xml.rels", rel((f"r{i}", "slide", f"slides/slide{i + 1}.xml") for i in range(len(pages))))
        for i, (rows, note) in enumerate(pages, 1):
            z.writestr(f"ppt/slides/slide{i}.xml", f"<p:sld {ns}><p:cSld><p:spTree>{body(rows)}</p:spTree></p:cSld></p:sld>")
            z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", rel([("n", "notesSlide", f"../notesSlides/n{i}.xml")] if note else []))
            if note:
                z.writestr(f"ppt/notesSlides/n{i}.xml", f'<p:notes {ns}><p:cSld><p:spTree>{body([(note, 12)], chr(60) + "p:ph type=" + chr(34) + "body" + chr(34) + "/>")}</p:spTree></p:cSld></p:notes>')
    return path


class Slides(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_crowded_page_is_flagged_and_clean_page_is_not(self):
        f = deck(self.dir / "a.pptx", [([("全年成绩", 30)] + [("服务效率与客户体验双向突破", 14)] * 5, ""), ([("23秒", 190), ("平均接起一个电话", 34)], "剩下的我自己念")])
        r = slides.inspect(f)
        self.assertEqual(rule_ids(r["checks"]), {"报01", "报02"})
        self.assertEqual([p["bad"] for p in r["meta"]["slides"]], [["报01", "报02"], []])
        self.assertEqual([p["notes"] for p in r["meta"]["slides"]], [0, 7])

    def test_how_words_are_counted(self):
        self.assertEqual(slides.words("全年接了128,640个电话，满意度98.2%！"), 12)

    def test_old_format_says_what_to_do(self):
        f = self.dir / "old.ppt"
        f.write_bytes(b"x")
        with self.assertRaises(SystemExit) as e:
            cli.main([str(f)])
        self.assertIn("另存为 .pptx", str(e.exception))


class WebPage(unittest.TestCase):
    def test_built_page_is_up_to_date(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import build_page

        self.assertEqual(build_page.build(), (ROOT / "体检.html").read_text(encoding="utf-8"), "改了规矩或者报告以后，跑一遍 python tools/build_page.py")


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


def test_greeting_cliches():
    """群发的祝福要被划出来，说一件具体事的不划。"""
    from roast import script

    mass = script.measure("兄弟，元旦快乐！愿你事业顺风顺水，身体健健康康，钱包越来越鼓！")
    ours = script.measure("想起去年跨年，咱俩打不着车，蹲在便利店门口一人一桶泡面。又一年了，兄弟，新年快乐！")
    count = lambda m: next(c.value for c in script.judge(m) if c.rule == "稿14")
    assert count(mass) == 3
    assert count(ours) == 0
