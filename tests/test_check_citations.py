# -*- coding: utf-8 -*-
"""check_citations.py 的測試。作者與文獻都是虛構的。執行：python -m unittest discover -s tests"""
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "plugins/thesis-toolkit/skills/academic-writing-discipline"
sys.path.insert(0, str(SKILL / "scripts"))
sys.dont_write_bytecode = True
import check_citations as cc  # noqa: E402
import textio  # noqa: E402


def analyse(body, refs, gap="\n\n"):
    r = cc.analyse(textio._plain_lines(body + "\n\n參考文獻\n\n" + gap.join(refs)))
    return {"cites": r["cites"], "odd": [t for _, t in r["odd"]], "bad": len(r["bad"]), "entries": r["entries"],
            "missing": sorted(r["missing"]), "unused": [r["entries"][i].names[0] for i in r["unused"]], "wrong": sorted(r["wrong"])}


def run(text, name="稿件.md"):
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONUTF8", "PYTHONIOENCODING")}
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / name
        f.write_bytes(text.encode("utf-8"))
        r = subprocess.run([sys.executable, str(SKILL / "scripts/check_citations.py"), str(f)], capture_output=True, env=env)
    return r.returncode, r.stdout.decode("utf-8"), r.stderr.decode("utf-8")


ADAMS = "Adams, B. C. (2001). A title. *Journal*, 1(2), 3–4."
BAKER = "Baker, D., & Clark, E. F. (2010). Another title. Journal, 5, 6–7."
DIAZ = "Díaz-López, G., Evans, H., & Ford, I. (2015). Third title. Journal, 8, 9–10."
WANG = "王小明（2020）。某個主題。某期刊，1（2），3–4。"
LI = "李大華、張美玲與陳志強（2018）。另一個主題。某期刊，5（6），7–8。"
OUYANG = "歐陽文（2016）。複姓作者。某出版社。"


class Matching(unittest.TestCase):
    def clean(self, body, refs, n=None):
        r = analyse(body, refs)
        self.assertEqual((r["missing"], r["unused"], r["wrong"], r["odd"], r["bad"]), ([], [], [], [], 0), r)
        if n is not None:
            self.assertEqual(len(r["cites"]), n)

    def test_english(self):
        self.clean("Adams（2001）指出。已有研究 (Baker & Clark, 2010; Díaz-López et al., 2015)。", [ADAMS, BAKER, DIAZ], 3)
        self.clean("Baker 與 Clark（2010）。Díaz-López 等人 (2015)。（Adams, 2001）", [ADAMS, BAKER, DIAZ], 3)
        self.clean("However, Adams (2001) agreed. Díaz-López, Evans, and Ford (2015) did not. Baker and Clark's (2010) work.", [ADAMS, BAKER, DIAZ], 3)
        self.clean("（Diaz-Lopez 等人, 2015）", [DIAZ], 1)
        self.clean("B. C. Adams（2001）的研究。分組方式參考 Baker & Clark, 2010 的做法（流程圖參考 Baker & Clark, 2010 的做法修改）。", [ADAMS, BAKER], 2)

    def test_chinese(self):
        self.clean("根據王小明（2020）的研究。李大華等人（2018）指出。", [WANG, LI], 2)
        self.clean("學者李大華、張美玲與陳志強（2018）認為。（王小明，2020；李大華等人，2018）", [WANG, LI], 3)
        self.clean("依歐陽文（2016）所述。", [OUYANG], 1)

    def test_same_parenthesis_mixed(self):
        self.clean("（王小明，2020；Adams, 2001; Baker & Clark, 2010, p. 12）", [WANG, ADAMS, BAKER], 3)
        self.clean("（例如 Adams, 2001；改繪自 Baker & Clark, 2010）", [ADAMS, BAKER], 2)

    def test_same_author_same_year(self):
        a, b = ADAMS.replace("2001", "2001a"), ADAMS.replace("2001", "2001b")
        self.clean("（Adams, 2001a, 2001b）", [a, b], 2)
        self.clean("（Adams, 2001a, b）", [a, b], 2)
        r = analyse("Adams（2001）與 Adams（2001a）", [a, b])
        self.assertEqual(r["wrong"], [("Adams", "2001")])
        r = analyse("Adams（2001a）", [a, b])
        self.assertEqual(r["unused"], ["Adams"])

    def test_organisation(self):
        who = "World Health Organization. (2019). A report. https://example.org"
        moe = "教育部資訊及科技教育司（2021）。某報告。"
        self.clean("World Health Organization（2019）說明。教育部資訊及科技教育司（2021）公布。", [who, moe], 2)
        self.clean("（World Health Organization [WHO], 2019）。後來（WHO, 2019）又提到。", [who], 2)
        self.clean("（世界衛生組織（WHO），2019）", ["世界衛生組織（2019）。某報告。"], 1)
        self.clean("世界衛生組織（WHO）提出建議。（WHO, 2019）", ["世界衛生組織（2019）。某報告。"], 1)
        self.clean("（Organisation for Economic Co-operation and Development, 2020）", ["Organisation for Economic Co-operation and Development. (2020). Title."], 1)


    def test_draft_formats(self):
        """草稿常見、不完全合 APA 的寫法也要讀得到。"""
        self.clean("王小明（2020年）指出。（李大華等人，2018 年）", [WANG, LI], 2)
        self.clean("王小明（民109）指出。（李大華等人，民 107）", [WANG, LI], 2)
        self.clean("（某通訊社，2020年3月5日）", ["某通訊社（2020 年 3 月 5 日）。某新聞。"], 1)
        self.assertEqual(len(analyse("（資料蒐集，2020 年 3 月）", [WANG])["odd"]), 1)
        self.clean("王小明（2020）指出。", ["王小明（民109）。某個主題。某期刊。"], 1)
        self.clean("王小明（2020：45）。Adams（2001, 320）。（Baker & Clark, 2010: 6–7）", [WANG, ADAMS, BAKER], 3)
        self.clean("Adams (2001, p. 3) 指出。王小明（2020，頁 5）。", [ADAMS, WANG], 2)
        two = [ADAMS, ADAMS.replace("2001", "2005")]
        self.clean("Adams（2001；2005）", two, 2)
        self.clean("（Adams, 2001; 2005）", two, 2)
        self.clean("（Adams, 2001, p. 3; 2005, p. 5）", two, 2)

    def test_nested(self):
        self.clean("（科技接受模型（TAM），Adams, 2001）", [ADAMS], 1)
        self.clean("（見 Adams（2001）與 Baker & Clark, 2010）", [ADAMS, BAKER], 2)
        self.clean("（OpenAI（GPT-4）, 2023）", ["OpenAI. (2023). A report."], 1)

    def test_topic_before_author(self):
        self.clean("（科技接受模型，Adams, 2001）。（TAM, Adams, 2001）。（自我效能理論，王小明，2020）", [ADAMS, WANG], 3)
        self.clean("Adams提出的TAM（2001）。Adams的研究（2001）。", [ADAMS], 2)
        self.clean("Adams 提出的 TAM（2001）。王小明所提的模型（2020）。", [ADAMS, WANG], 2)
        self.clean("（β = .37, Adams, 2001）。（α = .88，p < .05，王小明，2020）", [ADAMS, WANG], 2)
        self.clean("（同時參考李大華與王小明，2018）", [LI], 1)
        self.clean("（高中生，王小明，2020）。王小明調查高中生（2020）。（王小明，2020 年，頁 1520-1535）", [WANG], 3)
        self.clean("Adams 與 Baker 的信任模型（2001）", ["Adams, B. C., & Baker, D. (2001). T."], 1)
        self.clean("（說明：王小明，2020）。（相關研究可參考 Adams, 2001）", [WANG, ADAMS], 2)

    def test_bank_and_government_as_topic(self):
        self.clean("（行動銀行，Adams, 2001）。（電子化政府，王小明，2020）", [ADAMS, WANG], 2)

    def test_separated_without_semicolon(self):
        self.clean("（王小明，2020、李大華等人，2018）", [WANG, LI], 2)
        self.clean("（Adams, 2001, Baker & Clark, 2010）", [ADAMS, BAKER], 2)
        self.clean("（Adams, 2001, p. 3, Baker & Clark, 2010）", [ADAMS, BAKER], 2)
        self.clean("（王小明，2020 與李大華等人，2018）", [WANG, LI], 2)

    def test_folded_lines(self):
        self.clean("Baker and\nClark (2010) 指出。Adams\n(2001) 指出。", [ADAMS, BAKER], 2)
        self.clean("過去研究指出（Adams,\n2001）有效。Baker 與 Clark\n（2010）指出。（Díaz-López et al.,\n2015; 王小明，2020）", [ADAMS, BAKER, DIAZ, WANG], 4)

    def test_author_variants(self):
        self.clean("Hair 等人（2017）。（Hair et al., 2017）", ["Hair Jr, J. F., Matthews, L. M., & Sars, M. (2017). T. Journal."], 2)
        self.clean("Hair Jr 等人（2017）", ["Hair, J. F., Jr., Matthews, L. M., & Sars, M. (2017). T. Journal."], 1)
        self.clean("王小明（2020）", ["王小明. (2020). 某主題. 某期刊, 1(2), 3-4."], 1)
        self.clean("Adams（2001）。Adams 與 Baker（2001）", ["Adams B. C., Baker D. (2001). T. Journal."], 2)
        self.clean("李和平（2020）指出。（李和平與王小明，2020）", ["李和平、王小明（2020）。某主題。某期刊。"], 2)
        self.clean("（陳柏年，2020）。林明月（2019）指出。", ["陳柏年（2020）。某主題。", "林明月（2019）。某主題。"], 2)
        self.clean("IBM Research（2022）。根據世界衛生組織（WHO）的建議。（WHO, 2019）", ["IBM Research. (2022). T.", "世界衛生組織（2019）。某報告。"], 2)

    def test_abbreviation_followed_by_year_is_a_citation(self):
        """「健康重要（WHO, 2020）」是引用，不能當成縮寫的定義。"""
        en, zh = "World Health Organization. ({}). A report.", "世界衛生組織（{}）。某報告。"
        intro = "世界衛生組織（World Health Organization, WHO）推動數位健康。"
        self.clean(intro + "數位健康重要（WHO, 2020）。", [en.format(2020)], 1)
        self.clean(intro + "策略重要（WHO, 2020）。", [zh.format(2020)], 1)
        self.clean("健康重要（WHO, 2019）。世界衛生組織（WHO）提出建議。", [zh.format(2019)], 1)
        self.clean("健康重要（WHO，2019）。根據世界衛生組織（World Health Organization；WHO）的建議。", [zh.format(2019)], 1)
        self.clean("健康重要（WHO）。世界衛生組織（WHO）提出建議（WHO, 2019）。", [zh.format(2019)], 1)
        # APA 7 敘述引用第一次出現時，縮寫和年份寫在同一個括號
        self.clean("世界衛生組織（WHO, 2019）指出數位健康重要。各國投入增加（WHO, 2019）。", [zh.format(2019)], 2)
        self.clean("根據世界衛生組織（WHO, 2019a）的建議。各國投入增加（WHO, 2019b, p. 5）。", [zh.format("2019a"), zh.format("2019b")], 2)
        self.clean("World Bank Group (WBG, n.d.) 也有報告。貸款增加（WBG, n.d.）。", ["World Bank Group. (n.d.). A report."], 2)
        self.assertEqual(analyse("世界衛生組織（WHO, 2019）指出數位健康重要。", [ADAMS])["missing"], [("WHO", "2019")])
        out = run(f"{intro}WHO 在 2020 年公布策略。各國投入增加（WHO, 2019）。\n\n參考文獻\n\n{en.format(2020)}\n\n{en.format(2019)}")[1]
        self.assertIn("清單沒有：0 組", out)
        self.assertEqual(out.count("｜待核對"), 1, out)
        # 模型名也寫成「中文（英文, 縮寫）」，不能把 TAM 當成某位作者
        r = analyse("科技接受模型（Technology Acceptance Model, TAM）很常用（TAM, 2001）。Adams（2001）指出。", [ADAMS])
        self.assertEqual(r["missing"], [("TAM", "2001")])

    def test_reference_headings(self):
        for head in ("參考文獻 References", "參 考 文 獻", "主要參考文獻", "Reference List", "引用書目", "中文參考文獻", "陸、參考文獻（中文）"):
            self.assertIn("清單沒有：0 組", run(f"王小明（2020）。\n\n{head}\n\n{WANG}")[1], head)
        split = f"王小明（2020）。（Adams, 2001）\n\n參考文獻\n\n{WANG}\n\nReferences\n\n{ADAMS}\n\n柒、附錄一\n\n（Adams, 2001）\n\n參考資料\n\n問卷題項如下。"
        out = run(split)[1]
        self.assertIn("讀到內文引用 3 筆、參考文獻 2 筆", out)
        self.assertIn("清單沒有：0 組", out)

    def test_entry_without_year_keeps_next(self):
        for first in ("某某單位。沒有年份的文件。", "某某單位，無年份之文件", "Some Unit, undated document"):
            r = analyse("李大華等人（2018）。", [first, LI, ADAMS], gap="\n")
            self.assertEqual((r["bad"], len(r["entries"]), r["missing"]), (1, 2, []), first)
        r = analyse("World Health Organization（2019）", ["某某單位。沒有年份的文件。", "World Health Organization. (2019). T."], gap="\n")
        self.assertEqual((r["bad"], r["missing"]), (1, []))


    def test_every_combination(self):
        """作者 × 前文 × 年份寫法，每一種都該剛好對上清單的一筆。"""
        baker = "Baker, D., & Clark, E. F. (2017). T. Journal."
        zh = "葉和謙、高年豐（2017）。某主題。某期刊。"
        authors = [(WANG.replace("2020", "2017"), ["王小明"]), (zh, ["葉和謙與高年豐", "葉和謙等人", "葉和謙、高年豐"]), ("張大同、李和平（2017）。某主題。某期刊。", ["張大同與李和平", "張大同、李和平"]),
                   ("資訊策進會（2017）。某報告。", ["資訊策進會"]), ("Díaz-López, G., Evans, H., & Ford, I. (2017). T.", ["Díaz-López等人", "Díaz-López et al. "]),
                   (baker, ["Baker與Clark", "Baker 與 Clark ", "Baker and Clark ", "Baker及Clark"]), ("van den Berg, K. (2017). T.", ["van den Berg "])]
        before = ["", "根據", "此結果與", "本研究與", "本研究結果與", "結論與", "結果和", "陳述與", "方法與", "調查結果與", "實施結果與", "本章結果與", "課程設計與", "信任程度與", "健康行為與", "上述調查結果支持", "動機、", "學者", "因此，", "本研究採用 TAM，",
                  "Adams（2001）的研究與", "採用Adams（2001）的量表、", "Adams (2001) 及",
                  "Olsen（2017）與", "整合陳志強（2017）的量表與", "陳志強（2017）、", "Olsen（2017）的模型經"]  # 同一句前一篇同年
        same_year = ["Olsen, P. (2017). T. Journal.", "陳志強（2017）。某主題。某期刊。"]
        bad = []
        for entry, names in authors:
            for body in [b + n + y + "一致。" for n in names for b in before for y in ("（2017）", " (2017, p. 3) ", "（2017年）")]:
                r = analyse(body, [entry, ADAMS, *same_year])
                if r["missing"] or r["wrong"] or r["odd"] or [u for u in r["unused"] if u not in ("Adams", "Olsen", "陳志強")]:
                    bad.append(body)
                r = analyse(body, [entry.replace("2017", "2011"), ADAMS, *same_year])
                if not (r["missing"] or r["wrong"] or r["odd"]):
                    bad.append("沒抓到年份不同：" + body)
        self.assertEqual(bad, [])


class Problems(unittest.TestCase):
    def test_second_author_is_not_a_substitute(self):
        for body in ("張大同與王小明（2020）指出。", "根據張大同與王小明（2020）", "此結果與張大同、王小明（2020）一致", "張大同、陳志強與王小明（2020）指出。", "（張大同與王小明，2020）"):
            r = analyse(body, [WANG])
            self.assertEqual((r["missing"], r["unused"]), ([("張大同", "2020")], ["王小明"]), body)

    def test_same_year_neighbour_is_not_a_substitute(self):
        """同一句前一篇同年、在清單裡，後一篇不在清單，要報後一篇。"""
        adams = ADAMS.replace("2001", "2020")
        for body in ("王小明（2020）與林志豪（2020）皆指出信任影響意圖。", "Adams（2020）與林志豪（2020）皆指出。", "Adams（2020）的科技接受模型經林志豪（2020）修正後，更適合。",
                     "本研究整合王小明（2020）的信任量表與林志豪（2020）的滿意度量表。", "王小明的研究與林志豪（2020）的結論相同。", "調查結果與林志豪（2020）一致。",
                     "研究者林志豪與王小明（2020）指出。", "本研究延伸林志豪與王小明（2020）的架構。"):
            self.assertEqual(analyse(body, [WANG, adams])["missing"], [("林志豪", "2020")], body)
        self.assertEqual(analyse("王小明（2020）、林志豪（2020）與陳怡君（2020）皆支持。", [WANG])["missing"], [("林志豪", "2020"), ("陳怡君", "2020")])

    def test_unused_is_marked_when_author_and_year_share_a_sentence(self):
        """引用沒讀出來時，不能只說「內文沒引用」。"""
        refs = "\n\n參考文獻\n\n" + WANG + "\n\n" + ADAMS + "\n\n" + BAKER
        for body in ("本研究採用王小明參考 Adams（2001）編製的知覺有用性量表（2020）作為測量工具。", "本研究採用王小明參考 Adams（2001）編製的量表（109）作為測量工具。"):
            out = run(body + "信任很重要。" + refs)[1]
            self.assertRegex(out, r"王小明（2020）.*｜待核對：內文第 1 行")
            self.assertNotRegex(out, r"Baker, D.*｜待核對")
        for who, entry in (("Díaz-López et al. ", DIAZ), ("Díaz-López and Evans ", DIAZ), ("Gavin Díaz-López ", DIAZ), ("van der Berg ", "van der Berg, K. (2015). T. Journal."),
                           ("World Health Organization ", "World Health Organization. (2015). T."), ("WHO ", "World Health Organization [WHO]. (2015). T."), ("李 大華 ", "李大華（2015）。某主題。"),
                           ("Sorensen ", "Sørensen, F. (2015). T. Journal."), ("O‘Brien ", "O’Brien, R. (2015). T. Journal."), ("World Bank ", "The World Bank. (2015). T."), ("World Bank ", "World  Bank. (2015). T.")):
            out = run(f"整合模型由 {who}於 2015 年提出（Adams, 2001）。\n\n參考文獻\n\n{entry}\n\n{ADAMS}")[1]
            self.assertEqual(out.count("｜待核對"), 1, who + out)
        for intro, entry in (("世界衛生組織（WHO）推動數位健康。", "世界衛生組織（2015）。某報告。"), ("世界衛生組織（World Health Organization, WHO）推動數位健康。", "World Health Organization. (2015). T."),
                             ("世界衛生合作組織（Organisation for Health Co-operation and Aid, WHO）推動數位健康。", "Organisation for Health Co-operation and Aid. (2015). T.")):
            out = run(f"{intro}WHO 於 2015 年公布策略（Adams, 2001）。\n\n參考文獻\n\n{entry}\n\n{ADAMS}")[1]
            self.assertEqual(out.count("｜待核對"), 1, out)
        self.assertEqual(len(analyse("陳志強提出的使用意圖（2020）為工具。", [ADAMS])["odd"]), 1)
        out = run("王小明指出信任重要。樣本在 2020 年蒐集（Adams, 2001）。" + refs)[1]
        self.assertNotIn("待核對", out)

    def test_draft_formats_not_in_list(self):
        for body in ("林美惠（2019年）", "（林美惠，2019 年）", "林美惠（民108）", "（林美惠，民 108）", "（β = .2，林美惠，2019）", "（林美惠，2019、王小明，2020）"):
            self.assertEqual(analyse(body, [WANG])["missing"], [("林美惠", "2019")], body)
        self.assertEqual(analyse("莊文傑（2019）。傅方明（2018）。", [WANG])["missing"], [("傅方明", "2018"), ("莊文傑", "2019")])

    def test_common_nouns_are_not_authors(self):
        r = analyse("採偏最小平方法（2020）。", [WANG])
        self.assertEqual((r["missing"], len(r["odd"])), ([], 1))

    def test_three_kinds(self):
        r = analyse("Adams（2011）指出。（Garcia, 2005）。林建宏（2017）認為。", [ADAMS, BAKER, WANG])
        self.assertEqual(r["wrong"], [("Adams", "2011")])
        self.assertEqual(r["missing"], [("Garcia", "2005"), ("林建宏", "2017")])
        self.assertEqual(r["unused"], ["Baker", "王小明"])

    def test_initial_mismatch(self):
        r = analyse("J. Adams (2001) 指出。B. Adams (2001) 也是。", [ADAMS])
        self.assertEqual((r["missing"], r["unused"]), ([("J. Adams", "2001")], []))

    def test_not_guessed(self):
        r = analyse("（Adams, 1991/2005）。（Baker, in press）。（王小明，2001，轉引自李大華，2018）。（陳志強，已接受）", [ADAMS])
        self.assertEqual((len(r["odd"]), r["cites"]), (4, []))
        r = analyse("（Adams, 2001；王小明，2001，轉引自李大華，2018）。（王小明，2001；轉引自李大華，2018）", [ADAMS])
        self.assertEqual((len(r["odd"]), len(r["cites"]), r["missing"]), (2, 1, []))
        r = analyse("（Adams, 2001；Baker, in press）", [ADAMS])
        self.assertEqual((len(r["odd"]), len(r["cites"]), r["unused"]), (1, 1, []))
        r = analyse("無", [ADAMS, "Baker, D. (in press). Title. Journal.", "Clark, E. (1991/2005). Title. Press."])
        self.assertEqual((r["bad"], len(r["entries"])), (2, 1))

    def test_not_citations(self):
        r = analyse("資料於 2020 年蒐集（2020 年 3 月）。樣本數（N = 2010）。見圖 3（2020）。民國期間 (1911-1949)。", [ADAMS])
        self.assertEqual((r["cites"], r["odd"]), ([], []))
        r = analyse("（居民 120 人）。（農民 105 位，漁民 98 位）。（2019 年至 2020 年）。（2019-2020）。（男性，120）。（高中生，120）。（方案一，120）。男性（105）與女性（98）。高中生（110）。第三組（95）", [ADAMS])
        self.assertEqual((r["cites"], r["odd"]), ([], []))

    def test_unreadable_year_is_listed(self):
        for body in ("（王小明等人，104）", "（王小明，2017/12）", "（王小明，民國一〇六年）", "（台北市，2020 年）", "（高雄市，2020 年）", "王小明（106）指出。", "王小明（民國一〇六年）指出。", "王小明（2017/12）指出。", "（王小明，106 年）", "（內政部，109）",
                     "林志豪（106）指出。", "本研究以林志豪（108）編製之量表為工具。", "據林志豪（108）指出。", "內政部（109）指出。", "林志豪（2017/12）指出。", "（台北市政府，109）", "（中央銀行，109）"):
            r = analyse(body, [WANG])
            self.assertEqual((r["cites"], len(r["odd"])), ([], 1), body)
        self.assertEqual(len(analyse("（王小明，2020。李大華等人，2018）", [WANG, LI])["cites"]), 2)


class CloseReferences(unittest.TestCase):
    def groups(self, *refs):
        return [(why, [e.year for e in es]) for why, es in cc.close_groups([cc.parse_entry("", t) for t in refs])]

    def test_same_or_next_year(self):
        y = lambda n: ADAMS.replace("2001", n)  # noqa: E731
        self.assertEqual(self.groups(y("2001"), y("2002")), [("同第一作者", ["2001", "2002"])])
        self.assertEqual(self.groups(y("2001a"), y("2001b")), [("同第一作者", ["2001a", "2001b"])])
        self.assertEqual(self.groups(y("2001"), y("2003"), BAKER), [])
        self.assertEqual(self.groups(WANG, WANG.replace("2020", "2021")), [("同第一作者", ["2020", "2021"])])

    def test_same_surname(self):
        self.assertEqual(self.groups(ADAMS, ADAMS.replace("B. C.", "J.")), [("同姓同年、名字縮寫不同", ["2001", "2001"])])

    def test_printed(self):
        code, out, _ = run(f"Adams（2001）。\n\n# 參考文獻\n\n{ADAMS}\n\n{ADAMS.replace('2001', '2002')}\n")
        self.assertEqual(code, 0)
        self.assertIn("相近文獻：1 組", out)
        self.assertIn("清單有，內文沒引用：1 筆", out)


class Document(unittest.TestCase):
    def test_no_reference_section(self):
        code, out, err = run("Adams（2001）指出。")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("無法比對", err)

    def test_never_says_all_passed(self):
        code, out, _ = run(f"Adams（2001）。\n\n## 參考文獻\n\n{ADAMS}")
        self.assertEqual(code, 0)
        self.assertIn("讀到內文引用 1 筆、參考文獻 1 筆", out)
        self.assertNotIn("通過", out)

    def test_no_citations_is_flagged(self):
        self.assertIn("沒有讀到任何引用", run(f"內文。\n\n參考文獻\n\n{ADAMS}")[1])

    def test_contents_page_and_appendix(self):
        r = run(f"目錄\n參考文獻 98\n\nAdams（2001）。\n\n陸、參考文獻\n\n一、中文部分\n\n{WANG}\n\n二、英文部分\n\n{ADAMS}\n\n附錄一\n\nZed（1999）。（王小明，2020）")
        self.assertIn("內文有引用，清單沒有：1 組", r[1])
        self.assertIn("清單有，內文沒引用：0 筆", r[1])

    def test_wrapped_plain_text(self):
        wrapped = "Díaz-López, G., Evans, H., &\n    Ford, I. (2015). Third title\n    in many lines. Journal, 8, 9–10.\nAdams, B. C. (2001). A title.\nJournal, 1(2), 3–4.\nBaker, D., & Clark, E. F. (2010). T."
        code, out, _ = run(f"（Adams, 2001; Baker & Clark, 2010; Díaz-López et al., 2015）\n\nReferences\n{wrapped}")
        self.assertIn("參考文獻 3 筆", out)
        self.assertIn("文獻 0 筆", out)
        self.assertIn("清單沒有：0 組", out)
        code, out, _ = run("Adams（2001）。\n\nReferences\nAdams, B.\nC. (2001). A title. Journal, 1(2), 3–4.\n")  # 名字縮寫中間折行
        self.assertIn("參考文獻 1 筆", out)
        self.assertIn("清單沒有：0 組", out)

    def test_speed(self):
        t = time.time()
        body = ("根據" + "某某理論與模型的說明" * 30 + "Aa Bb Cc Dd Ee Ff Gg Hh, Ii, Jj（2001 年間的資料與 2002 比較）。") * 40
        analyse(body + "\n" + "A" * 3000 + " (2001)", [ADAMS])
        self.assertLess(time.time() - t, 10)


if __name__ == "__main__":
    unittest.main()
