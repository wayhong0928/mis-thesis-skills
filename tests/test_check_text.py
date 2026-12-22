# -*- coding: utf-8 -*-
"""check_text.py 的測試。例句都是虛構的。執行：python -m unittest discover -s tests"""
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

SKILL = Path(__file__).resolve().parent.parent / "plugins/thesis-toolkit/skills/academic-writing-discipline"
sys.path.insert(0, str(SKILL / "scripts"))
sys.dont_write_bytecode = True
import check_text as ct  # noqa: E402
import textio  # noqa: E402

TERMS = ct.load_terms()


def lines(text):
    return textio._plain_lines(text)


def hits(text, kind=None):
    ls = lines(text)
    hs = ct.check_terms(ls, TERMS) + ct.check_notable(ls) + ct.check_rules(ls)
    return [h for h in hs if kind in (None, h.rule.kind)]


def names(text, kind=None):
    return [h.rule.name for h in hits(text, kind)]


def run(args, data=None, drop_utf8=True):
    """拿掉 PYTHONUTF8 再跑，模擬繁中 Windows 的預設編碼。"""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")} if drop_utf8 else None
    return subprocess.run([sys.executable, str(SKILL / "scripts/check_text.py"), *args], input=data, capture_output=True, env=env)


def docx(document, footnotes=None):
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("word/document.xml", f"<w:document {ns}><w:body>{document}</w:body></w:document>")
        if footnotes:
            z.writestr("word/footnotes.xml", f"<w:footnotes {ns}>{footnotes}</w:footnotes>")
    return f.getvalue()


def p(text):
    return f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>"


class Terms(unittest.TestCase):
    def test_every_term_is_found(self):
        missed = []
        for term, (advice, kind) in TERMS.items():
            if kind == ct.SKIP:
                continue
            got = [w for h in hits(f"本句含有{term}一詞。", kind) for w in h.words]
            if f"{term} → {advice}" not in got:
                missed.append(term)
        self.assertEqual(missed, [])

    def test_skip_words_are_not_reported(self):
        for word, (_, kind) in TERMS.items():
            if kind == ct.SKIP:
                self.assertFalse([h for h in hits(f"這裡寫{word}。") if "大陸用語" in h.rule.name], word)

    def test_skip_words_do_not_hide_real_ones(self):
        """「不算」的詞不能把真的大陸用語一起跳過。"""
        for text, term in (("平台蒐集用戶數據。", "用戶數據"), ("用戶數量成長。", "用戶數量"), ("服務質量測評。", "質量"), ("服務質量表現。", "質量"), ("產品質量差。", "產品質量"),
                           ("空氣質量不佳。", "質量"), ("整體質量提升。", "質量"), ("藥物質量。", "質量"), ("被試用手機作答。", "被試用"), ("被試行為。", "被試行"), ("被試驗證後進入。", "被試驗"),
                           ("政策落地方案。", "落地"), ("默認同意條款。", "默認"), ("受眾人數。", "受眾"), ("受眾多半是學生。", "受眾"), ("擬合成功。", "擬合"), ("擬合適配度。", "擬合"),
                           ("場景氣氛。", "場景"), ("方差異質性。", "方差異質"), ("激活動機。", "激活"), ("編程式樣。", "編程式"), ("給出現有答案。", "給出現"), ("雙方差異大，方差也大。", "方差"), ("政策全部落地。", "落地"), ("在農村落地。", "落地"), ("分階段落地。", "落地"), ("透過師資賦能。", "賦能"),
                           ("修改編程作業。", "編程"), ("學生親自編程。", "編程"), ("平均方差萃取量。", "平均方差"), ("設計算法。", "算法"), ("評估算法效能。", "算法"), ("促使用戶外流。", "用戶外")):
            self.assertIn(term, [w.split(" → ")[0] for h in hits(text) if "大陸用語" in h.rule.name for w in h.words], text)

    def test_usage_tables_are_covered(self):
        """用語表「大陸用法」「應避免」欄的詞，都在詞表裡或寫明不收。"""
        md = (SKILL / "references/taiwan-usage-apa.md").read_text(encoding="utf-8")
        tsv = (SKILL / "references/mainland-terms.tsv").read_text(encoding="utf-8")
        declined = re.findall(r"^#   (\S+?)（", tsv, re.M)
        phrases = {"本研究的被試為……": "被試", "使用……收集數據": "收集", "使用 SPSS 進行數據分析": "數據", "達到顯著性水平": "顯著性水平"}
        part, col, words = md.split("## 二、")[0], None, []
        for row in part.splitlines():
            if not row.startswith("|"):
                col = None
                continue
            cells = [c.strip() for c in row.strip("|").split("|")]
            if col is None:
                col = next(i for i, c in enumerate(cells) if c.startswith(("大陸用法", "應避免")))
            elif not set(cells[0]) <= set("-"):
                cell = re.sub(r"（.*?）", "", cells[col])
                words += [phrases[cell]] if cell in phrases else [w.strip() for w in cell.split("/")]
        self.assertGreater(len(words), 45)
        self.assertEqual([w for w in words if w not in TERMS and w not in declined], [])

    def test_common_words_are_not_errors(self):
        """台灣學術文章的一般寫法不能列進「應為空」。"""
        for ok in ("看電視頻道的時間與注視頻率。", "使用意圖受眾多因素影響，也遭受眾人批評。", "雙方差異與卡方差異。", "檢視頻繁使用者。", "部落地區的互助力量。", "市場景氣。", "採用戶外教學與戶籍資料。", "運用戶外場域。", "賣給出口商。", "改編程度與刺激活動參與率。", "人格特質量測。",
                   "供給出現短缺。", "產品被試用後簽了虛擬合約。", "混合方法採質量並重。", "回歸教育本質。", "供應鏈的縱向整合。", "坐在落地窗旁。",
                   "知識獲取的歷程。", "目標受眾的偏好。", "虛擬場景的設計。", "組織默認這個做法。", "過度擬合的問題。", "行動寬頻用戶數。",
                   "這種算法較簡單。", "護理賦能的研究。", "把阻力化為助力。", "流程優化。", "圖形用戶端介面。"):
            self.assertEqual([h.words for h in hits(ok, ct.EMPTY)], [], ok)


class Rules(unittest.TestCase):
    def test_half_width(self):
        name = "標點：中文行文用了半形標點"
        for ok in ("過去研究已指出 (Davis et al., 2009)。", "過去研究已指出（Wang 等人, 2021）。", "已有研究（Wang 等人, 2021; 王小明，2020）。",
                   "已有研究 (Davis, 1989; Wang 等人, 2021)。", '檢索 "perceived value" 與 "trust"。',
                   "（世界衛生組織（WHO），2019; Davis, 1989; 王小明，2020）"):
            self.assertNotIn(name, names(ok), ok)
        for bad in ("本研究,採用問卷。", "樣本為學生; 共 300 人。", "已有研究（王小明, 2021）。", '他說"很好"然後離開。'):
            self.assertIn(name, names(bad, ct.EMPTY), bad)

    def test_dash(self):
        self.assertIn("標點：破折號插說", names("這個結果——雖然不顯著——仍有意義。", ct.EMPTY))
        self.assertEqual(names("刺激—反應理論", ct.EMPTY), [])
        self.assertIn("標點：單個破折號", names("刺激—反應理論", ct.JUDGE))
        self.assertEqual(names("—"), [])
        self.assertEqual(names("| 變項 | 0.5 | — |", ct.EMPTY), [])
        self.assertIn("標點：破折號插說", names("這個結果 — 雖然不顯著 — 仍有意義。", ct.EMPTY))
        self.assertIn("APA 7：頁碼用了全形破折號", names("頁 12—15", ct.EMPTY))

    def test_etal(self):
        name = "APA 7：引用的「等」後面缺「人」"
        self.assertIn(name, names("王小明等（2020）指出", ct.EMPTY))
        self.assertIn(name, names("（王小明等，2020）", ct.EMPTY))
        for ok in ("包含問卷、訪談等，共三種。", "包含問卷、訪談等，2023 年完成。", "行政人員等（2023 年資料）。"):
            self.assertNotIn(name, names(ok), ok)

    def test_notable_limit(self):
        name = "去 AI 感：「值得注意的是」"
        self.assertNotIn(name, names("值得注意的是，甲。\n值得注意的是，乙。"))
        self.assertEqual(names("值得注意的是，甲。\n值得注意的是，乙。\n值得注意的是，丙。").count(name), 3)

    def test_cross_clause(self):
        self.assertEqual(names("不只是搬去新家，也可能是換了工作。", ct.EMPTY), [])
        self.assertEqual(names("這個工具早已存在，差異在於用法。", ct.EMPTY), [])
        self.assertEqual(len(names("兩組之間存在顯著差異。", ct.EMPTY)), 1)

    def test_sentence_only(self):
        h = [x for x in hits("第一句沒事。這個變數導致焦慮。第三句沒事。") if "高門檻" in x.rule.name][0]
        self.assertEqual((h.loc, h.words, h.sentence), ("第 1 行", ["導致"], "這個變數導致焦慮。"))


class Figures(unittest.TestCase):
    def test_unmentioned(self):
        text = "\n".join([
            "圖 2-1 研究架構 12", "如圖 2-1 所示，本研究有四個構念。", "圖 2-1 研究架構", "**表 4-1** 樣本結構", "表 4-2 信度", "表 4-3 效度", "表 4-4 迴歸結果",
            "表 4-1 至表 4-3 列出結果。", "圖 5-1 沒人提到的圖", "這代表 4-4 是一個編號。"])
        total, missing = ct.check_figures(lines(text))
        self.assertEqual(total, 6)
        self.assertEqual([m[0] for m in missing], ["表 4-4", "圖 5-1"])

    def test_list_and_chinese_number(self):
        text = "圖一 甲\n圖二 乙\n圖三 丙\nFigure 4 D\n由圖一、二可知有差異。\n見 Figure 4。"
        self.assertEqual([m[0] for m in ct.check_figures(lines(text))[1]], ["圖 三"])
        self.assertEqual(ct.check_figures(lines("圖一 甲\n圖二 乙\n圖三 丙\n如圖一至圖三所示。"))[1], [])


class FirstSentence(unittest.TestCase):
    def test_paragraphs(self):
        text = "# 標題。副標。\n本節說明架構。接著談細節。\n只有一句話。\n- 清單。第二句。\n| 表。格。 |\n問卷共 300 份。回收率八成。"
        self.assertEqual(ct.first_sentences(lines(text)), [("第 2 行", "本節說明架構。"), ("第 6 行", "問卷共 300 份。")])

    def test_printed(self):
        out = run(["-"], "本節說明架構。接著談細節。".encode()).stdout.decode("utf-8")
        self.assertIn("[每段第一句]", out)
        self.assertIn("第 1 行 本節說明架構。", out)


class InputOutput(unittest.TestCase):
    def test_stdin_without_pythonutf8(self):
        r = run(["-"], "本研究的用戶很多。".encode("utf-8"))
        self.assertEqual(r.returncode, 0)
        self.assertIn("用戶 → 使用者", r.stdout.decode("utf-8"))

    def test_exit_codes(self):
        self.assertEqual(run(["-"], "這段文字沒有問題。".encode()).returncode, 0)
        r = run(["沒有這個檔.md"])
        self.assertEqual((r.returncode, "沒有檢查" in r.stderr.decode("utf-8")), (2, True))
        self.assertEqual(run(["-"], b"").returncode, 2)
        self.assertEqual(run(["稿件.pdf"]).returncode, 2)

    def test_long_list_says_so(self):
        text = "\n".join(f"第{i}個因素影響結果。" for i in range(20)).encode()
        out = run(["-"], text).stdout.decode("utf-8")
        self.assertIn("另有 5 條沒列", out)
        self.assertNotIn("沒列", run(["-", "--all"], text).stdout.decode("utf-8"))

    def test_text_only(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.docx"
            f.write_bytes(docx(p("用戶。") + p("") + p("第二段。")))
            self.assertEqual(run([str(f), "--text"]).stdout.decode("utf-8").splitlines(), ["第 1 段 用戶。", "第 3 段 第二段。"])

    def test_does_not_open_other_files(self):
        """腳本不經詢問就能跑，不能拿來讀稿件以外的檔。"""
        with tempfile.TemporaryDirectory() as d:
            for name, args in ((".env", []), (".env", ["--text"]), ("id_rsa", []), ("a.md", ["--text"]), ("a.json", [])):
                f = Path(d) / name
                f.write_text("SECRET=數據庫,abc", encoding="utf-8")
                r = run([str(f), *args])
                self.assertEqual((r.returncode, r.stdout), (2, b""), name)

    def test_network_path(self):
        """網路分享與裝置路徑在碰到檔案系統之前就擋掉。"""
        bad = AssertionError("碰到檔案系統了")
        with mock.patch("os.path.islink", side_effect=bad), mock.patch("os.readlink", side_effect=bad), \
                mock.patch.object(Path, "read_bytes", side_effect=bad):
            for path in ("//host/share/a.md", r"\\host\share\a.docx", r"\/host/share/a.md", r"/\host\share\a.txt",
                         r"\\?\UNC\host\share\a.md", r"\\.\C:\a.md", r"\??\UNC\host\share\a.md"):
                with self.assertRaisesRegex(textio.ReadError, "網路分享", msg=path):
                    textio.read_lines(path)

    def test_link_target_checked_before_opening(self):
        """不能建捷徑的系統也測得到：捷徑指向網路路徑時不開檔。"""
        with tempfile.TemporaryDirectory() as d:
            link = Path(os.path.realpath(d)) / "a.md"
            for target in (r"\\host\share\b.md", r"\\?\UNC\host\share\b.md", "//host/share/b.md"):
                with mock.patch("os.path.islink", side_effect=lambda q: Path(q) == link), \
                        mock.patch("os.readlink", return_value=target), \
                        mock.patch.object(Path, "read_bytes", side_effect=AssertionError("開檔了")):
                    with self.assertRaisesRegex(textio.ReadError, "網路分享", msg=target):
                        textio.read_lines(str(link))
                    with self.assertRaisesRegex(textio.ReadError, "網路分享", msg=f"資料夾 {target}"):
                        textio.read_lines(str(link / "b.md"))

    @unittest.skipUnless(os.name == "nt", "只有 Windows 的捷徑會帶這個開頭")
    def test_windows_link_prefix(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(os.path.realpath(d))
            (d / "b.md").write_text("用戶。", encoding="utf-8")
            with mock.patch("os.path.islink", side_effect=lambda q: Path(q) == d / "a.md"), \
                    mock.patch("os.readlink", return_value="\\\\?\\" + str(d / "b.md")):
                self.assertEqual([x.text for x in textio.read_lines(str(d / "a.md"))], ["用戶。"])

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "real").mkdir()
            (d / "real" / "ch.md").write_text("用戶。", encoding="utf-8")
            (d / ".env").write_text("SECRET=數據庫", encoding="utf-8")
            try:
                os.symlink(d / "real" / "ch.md", d / "ok.md")
            except OSError:
                self.skipTest("這台電腦不能建捷徑")
            os.symlink("real", d / "folder", target_is_directory=True)
            (d / "real" / "sub").mkdir()
            (d / "real" / "up.md").write_text("用戶。", encoding="utf-8")
            (d / "up.md").write_text("別的檔。", encoding="utf-8")
            os.symlink("real/sub", d / "deep", target_is_directory=True)
            os.symlink("ok.md", d / "twice.md")
            os.symlink(".env", d / "env.md")
            os.symlink("env.md", d / "env2.md")
            os.symlink("loop.md", d / "loop.md")
            os.symlink("//host/share/a.md", d / "net.md")
            for name in ("ok.md", "twice.md", "folder/ch.md"):
                self.assertEqual([x.text for x in textio.read_lines(str(d / name))], ["用戶。"], name)
            path = os.path.join(str(d), "deep", "..", "up.md")
            self.assertEqual([x.text for x in textio.read_lines(path)], [Path(path).read_text(encoding="utf-8")])
            for name in ("env.md", "env2.md", "loop.md", "net.md"):
                r = run([str(d / name)])
                self.assertEqual((r.returncode, r.stdout), (2, b""), name)

    def test_docx(self):
        body = p("本研究的用戶很多。") + "<w:tbl><w:tr><w:tc>" + p("表格裡的視頻") + "</w:tc></w:tr></w:tbl>"
        body += "<w:p><w:del><w:r><w:t>刪掉的反饋</w:t></w:r></w:del><w:r><w:t>保留</w:t></w:r></w:p>"
        body += "<w:p><w:r><w:t>參考</w:t></w:r><w:r><w:t>文獻</w:t></w:r></w:p>" + p("王小明（2020）。用戶研究。某期刊。")
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "稿件 測試.docx"
            f.write_bytes(docx(body, "<w:footnote>" + p("註腳裡的打造") + "</w:footnote>"))
            r = run([str(f)])
            bad = Path(d) / "壞掉.docx"
            bad.write_bytes(b"not a zip")
            dtd = Path(d) / "dtd.docx"
            with zipfile.ZipFile(dtd, "w") as z:
                z.writestr("word/document.xml", '<!DOCTYPE x [<!ENTITY a "b">]><x>&a;</x>')
            self.assertEqual((run([str(bad)]).returncode, run([str(dtd)]).returncode), (2, 2))
        out = r.stdout.decode("utf-8")
        for want in ("第 1 段〔用戶", "第 2 段〔視頻", "註腳 1〔打造", "參考文獻一節"):
            self.assertIn(want, out)
        self.assertNotIn("反饋", out)
        self.assertNotIn("某期刊", out)

    def test_big5_file(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.txt"
            f.write_bytes("這是用戶。".encode("cp950"))
            r = run([str(f)])
        self.assertIn("用戶 → 使用者", r.stdout.decode("utf-8"))
        self.assertIn("Big5", r.stderr.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
