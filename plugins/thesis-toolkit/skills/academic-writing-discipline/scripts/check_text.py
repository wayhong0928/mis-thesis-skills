#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""學術中文寫作的字面檢查。只列出位置，不改檔案。

用法：
  python check_text.py 稿件.docx      也讀 md、txt
  python check_text.py -              從標準輸入讀貼上的文字
  python check_text.py 稿件.docx --all  「人工判讀」全部列出，預設每條規則最多 15 條
  python check_text.py 稿件.docx --text 不檢查，只印出帶位置的全文，讓讀不了 docx 的模型看原文

輸出分兩區。「應為空」列出來的就是問題；「人工判讀」要看上下文才知道是不是問題。
有沒有發現都回傳 0，讀不到檔回傳 2。
"""
import argparse
import re
import sys
import unicodedata
from collections import namedtuple
from pathlib import Path

sys.dont_write_bytecode = True
from textio import ReadError, bare, read_lines, reference_range, run, use_utf8  # noqa: E402

TERMS = Path(__file__).resolve().parent.parent / "references" / "mainland-terms.tsv"
EMPTY, JUDGE, SKIP = "應為空", "人工判讀", "不算"
ZH = r"[\u4e00-\u9fa5]"

Rule = namedtuple("Rule", "name hint kind pattern")
Hit = namedtuple("Hit", "rule loc words sentence")

RULES = [
    Rule("構句：「存在」濫用", "改成直接陳述", EMPTY,
         r"存在著|問題[^，。；、]{0,4}存在|存在[^，。；、]{0,4}(?:差異|關係|現象)"),
    Rule("APA 7：引用的「等」後面缺「人」", "改成「等人」", EMPTY,
         r"等\s*[，,（(]\s*(?:1[6-9]|20)\d\d(?!\s*年)"),
    Rule("APA 7：頁碼用了全形破折號", "改成 en dash（–）", EMPTY, r"[0-9]+—[0-9]+"),
    Rule("標點：破折號插說", "改成逗號、括號或拆句", EMPTY, r"—{2,}|─{2,}|(?<=[^\s|])\s+—\s+(?=[^\s|])"),
    Rule("標點：中文行文用了半形標點", "改成全形；英文作者的括號引用不算", EMPTY, None),
    Rule("去 AI 感：套話與空泛結語", "刪掉或直接陳述", EMPTY,
         r"綜上所述|不可否認|眾所周知|總而言之|至關重要|前所未有|具有重要意涵|填補研究缺口|奠定[^，。]{0,4}基礎|開啟[^，。]{0,4}可能"),
    Rule("標點：單個破折號", "名稱裡的連接號（例如刺激—反應）照用；當插說用的改掉", JUDGE, r"(?<=[^\s\d—])—(?=[^\s\d—])"),
    Rule("防禦句：訊號詞", "照 defensive-sentences.md 先問兩題；結果、做法、範圍與推論標示要留，其他刪掉或改寫成發現", JUDGE,
         r"無法(?!獲得.{0,6}支持)|不能|不宜|不代表|不表示|不意味|不得而知|尚待|有待|僅供|僅能|謹慎|審慎|過度(?:推論|解讀|詮釋|延伸|類推)|斟酌|在所難免|拋磚引玉|能力所限|初步證據|說服力|並未|尚未|未必"),
    Rule("語氣：翻譯腔", "照 taiwan-academic-tone.md §二.1 改", JUDGE,
         r"意味著|作為一[個種項]|被(?:認為|發現|視為|證明)|在[^，。]{2,20}的(?:情況|背景|前提)之?下|對於?[^，。]{2,16}(?:來說|而言)|[者員生客]們|帶來了"),
    Rule("語氣：大陸論文腔與口語", "照 taiwan-academic-tone.md §二.2 到 §二.4 改", JUDGE,
         r"現實意義|有益|關鍵在於|其實|蠻|滿多|真的|很多|一大堆|也就是說|這個|那個|這種|像是|我們|筆者"),
    Rule("連接詞：換言之", "後面真的換了說法才留；只是重講就刪", JUDGE, r"換句話說|換言之"),
    Rule("因果：高門檻越線動詞", "區分引用別人的實驗與自己的橫斷面宣稱", JUDGE,
         r"導致|固化為|促使形成|讓.{0,6}變得|引發|造成"),
    Rule("因果：「影響」", "商管慣例可用；只看同一句或同一節的因果與相關語言有沒有前後不一致", JUDGE, r"影響"),
    Rule("主張強度：強度詞", "確認有一句原文直接支撐", JUDGE,
         r"最強|確實|正是|毫無|取代|核心主張|證實|驗證了|驅動|形塑|大幅|完全中介"),
    Rule("主張強度：全稱句", "有文獻直接這樣說就附頁碼；沒有就限定在回顧範圍並寫出篇數，或刪。「往往」「每當」加限定即可", JUDGE, r"多數研究|大多數研究|每當|往往|普遍認為"),
    Rule("構句：弱動詞加抽象名詞", "能不能還原成單純動詞", JUDGE,
         rf"進行了?{ZH}{{2}}|予以{ZH}|加以{ZH}|做出{ZH}{{2}}|給予{ZH}{{2}}"),
    Rule("構句：抽象名詞化主語", "能不能還原成動作短語", JUDGE, r"的進行|的建構|的收集|的蒐集|的形成|的產生|的提出"),
    Rule("構句：中間肥大易發句型", "中間的修飾是否過長", JUDGE, r"由於.{15,}因此|對於.{10,}的問題|在.{15,}的情況"),
    Rule("去 AI 感：列舉詞", "是否連用超過三段", JUDGE, r"首先|其次|再者|最後|第一，|第二，|第三，|其一|其二|其三"),
    Rule("去 AI 感：「不是 X 而是 Y」句型", "全篇最多 1 次", JUDGE,
         r"而非|取而代之|不[^，。]{0,8}而是|固然.{0,15}真正|與其.{0,10}不如"),
    Rule("去 AI 感：推測語氣連疊", "是否四連疊", JUDGE, r"可能.{0,4}或許.{0,4}大概|或許.{0,4}也許"),
    Rule("去 AI 感：流水帳式「作者（年）指出」開頭", "是否連續三段以上", JUDGE,
         r"^[A-Za-z\u4e00-\u9fa5]+[（(][0-9]{4}[）)](?:指出|發現|提出|認為)"),
    Rule("去 AI 感：句中冒號", "列舉、定義、引用前照用；引出解釋或結論的改成完整句", JUDGE, rf"{ZH}：[\u4e00-\u9fa5「]"),
    Rule("去 AI 感：全形分號", "串接並列子句的改句號、「，而」或逗號", JUDGE, r"；"),
    Rule("APA 7：敘述引用後又加括號引用", "括號裡是同一篇就刪", JUDGE,
         r"[（(][0-9]{4}[a-z]?[）)][^。]*[（(][^（）()]*[,，] ?[0-9]{4}[a-z]?[）)]"),
    Rule("連接詞：「因」開頭的句子", "後面要有結果", JUDGE, r"(?:^|(?<=。))因[^此為而應]"),
    Rule("文獻回顧：他人研究的統計數字", "轉述別人的研究時寫方向與顯著與否即可", JUDGE, r"β ?=|p ?[<=＜]|[Nn] ?="),
]
NOTABLE, NOTABLE_MAX = "值得注意的是", 2
JUDGE_MAX = 15  # 整本論文光「影響」就上百條，全列會蓋過真的要看的；「應為空」一律全列

# 引號裡只有英文的不算，「檢索 "perceived value" 一詞」照用
HALF = re.compile(rf"(?<![A-Za-z0-9])\"[^\"]*{ZH}[^\"]*\"(?![A-Za-z0-9])|{ZH}[,;]|[,;] ?{ZH}")
PAREN = re.compile(r"[（(](?:[^（）()]|[（(][^（）()]*[）)])*[）)]")
CITE_YEAR = re.compile(r"[,，]\s*(?:(?:1[6-9]|20)\d\d[a-z]?|n\.d\.|in press)")
SENT = re.compile(r"[^。！？!?]*[。！？!?]+[」』）)]*|[^。！？!?]+$")


def load_terms(path=TERMS):
    """讀詞表，回傳 {詞: (建議用法, 類別)}。"""
    terms = {}
    for i, row in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not row.strip() or row.startswith("#"):
            continue
        cells = row.split("\t")
        if len(cells) != 3 or cells[2] not in (EMPTY, JUDGE, SKIP):
            raise ReadError(f"{path.name} 第 {i} 行格式不對，要有詞、建議用法、類別三欄")
        terms[cells[0]] = (cells[1], cells[2])
    return terms


def sentence_span(text, start, end):
    """命中處所在句子的範圍；跨句就從頭句到尾句。"""
    spans = [m.span() for m in SENT.finditer(text)] or [(0, len(text))]
    return max((s for s, _ in spans if s <= start), default=0), min((e for _, e in spans if e >= end), default=len(text))


def excerpt(text, a, b, start, limit=120):
    """句子太長時，留命中處前後的一段。"""
    if b - a <= limit:
        return text[a:b].strip()
    a2 = max(a, min(start - limit // 3, b - limit))
    b2 = min(b, a2 + limit)
    return ("…" if a2 > a else "") + text[a2:b2].strip() + ("…" if b2 < b else "")


def half_width_spans(text):
    """半形標點。含英文字母的括號引用（（Davis, 1989; Wang 等人, 2021）），裡面的逗號與分號不算。"""
    exempt = []
    for m in PAREN.finditer(text):
        if not CITE_YEAR.search(m.group()):
            continue
        pos = m.start()
        for seg in re.split(r"([;；])", m.group()):
            if seg in (";", "；") or (re.search(r"[A-Za-z]", CITE_YEAR.sub("", seg)) and CITE_YEAR.search(seg)):
                exempt.append((pos, pos + len(seg)))
            pos += len(seg)
    for m in HALF.finditer(text):
        marks = [m.start() + i for i, c in enumerate(m.group()) if c in ",;"]
        if '"' not in m.group() and marks and all(any(a <= k < b for a, b in exempt) for k in marks):
            continue
        yield m.span()


def _group(rule, line, spans, show=None):
    """同一句裡同一條規則的多個命中併成一列。show 有給就用它代替命中的字。"""
    rows = {}
    for s, e in spans:
        word = show or line.text[s:e]
        first, words = rows.setdefault(sentence_span(line.text, s, e), (s, []))
        words.append(word if show or len(word) <= 20 else word[:18] + "…")
    return [Hit(rule, line.loc, list(dict.fromkeys(words)), excerpt(line.text, a, b, first))
            for (a, b), (first, words) in rows.items()]


def check_rules(lines):
    hits = []
    for rule in RULES:
        for line in lines:
            if rule.pattern is None:
                spans = half_width_spans(line.text)
            else:
                spans = (m.span() for m in re.finditer(rule.pattern, line.text))
            hits += _group(rule, line, spans)
    return hits


def check_terms(lines, terms):
    alt = re.compile("|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True)))
    hits = []
    for kind in (EMPTY, JUDGE):
        rule = Rule("台灣用語：大陸用語", "", kind, None)
        for line in lines:
            found = {}
            for m in alt.finditer(line.text):
                if terms[m.group()][1] == kind:
                    found.setdefault(m.group(), []).append(m.span())
            for term, spans in found.items():
                hits += _group(rule, line, spans, f"{term} → {terms[term][0]}")
    return hits


def check_notable(lines):
    rule = Rule("去 AI 感：「值得注意的是」", f"全篇最多 {NOTABLE_MAX} 次", EMPTY, None)
    hits = []
    for line in lines:
        hits += _group(rule, line, [m.span() for m in re.finditer(NOTABLE, line.text)])
    return hits if sum(line.text.count(NOTABLE) for line in lines) > NOTABLE_MAX else []


ZH_NUM = "一二三四五六七八九十"
ZH_COUNT = [t + u for t in ("", "十", "二十", "三十") for u in [""] + list(ZH_NUM[:9])][1:]  # 一到三十九
LABEL = r"([圖表])\s*(\d+(?:\s*[-–‑.．]\s*\d+)*|[" + ZH_NUM + r"]+)"
LABEL_EN = r"\b(Figure|Fig\.|Table)\s*(\d+(?:[-–.]\d+)*)"
CAPTION = re.compile(rf"^(?:{LABEL}|{LABEL_EN})", re.I)
# 「代表一」「發表 2023」「附圖」這類字尾不是圖表編號
MENTION = re.compile(rf"(?<![代發量列填報外儀地製])(?:{LABEL}|{LABEL_EN})", re.I)
MORE = re.compile(r"\s*(、|,|，|與|和|及|至|到|~|～|—|–)\s*(?:圖|表)?\s*(\d+(?:\s*[-–‑.．]\s*\d+)*|[" + ZH_NUM + r"]+)")


def _label(kind, num):
    kind = {"figure": "圖", "fig.": "圖", "table": "表"}.get(kind.lower(), kind)
    num = re.sub(r"\s", "", unicodedata.normalize("NFKC", num))
    return kind, re.sub(r"[–‑]", "-", num)


def _between(first, last):
    """「圖 2-1 至 2-4」中間的編號。"""
    if first in ZH_COUNT and last in ZH_COUNT:
        return ZH_COUNT[ZH_COUNT.index(first) + 1:ZH_COUNT.index(last)]
    a, b = re.split(r"[-.]", first), re.split(r"[-.]", last)
    if a[:-1] != b[:-1] or not (a[-1].isdigit() and b[-1].isdigit()):
        return []
    sep = "-" if "-" in first else "."
    return [sep.join(a[:-1] + [str(n)]) for n in range(int(a[-1]) + 1, min(int(b[-1]), int(a[-1]) + 50))]


def check_figures(lines):
    """回傳 (圖表數, 正文沒提到的 [(標籤, 位置, 標題)])。

    以圖表編號開頭、沒有句號的短行當成標題（圖目錄、表目錄也是這種行），其他地方出現編號才算提到。
    """
    captions, mentioned = {}, set()
    for line in lines:
        text = bare(line.text)
        m = CAPTION.match(text)
        start = 0
        if m and len(text) <= 120 and "。" not in text:
            g = [x for x in m.groups() if x]
            captions[_label(*g)] = (line.loc, text)
            start = m.end()
        for m in MENTION.finditer(text, start):
            kind, num = _label(*[x for x in m.groups() if x])
            mentioned.add((kind, num))
            pos = m.end()
            while True:
                more = MORE.match(text, pos)
                if not more:
                    break
                nxt = _label(kind, more.group(2))[1]
                if more.group(1) in "至到~～—–":
                    mentioned.update((kind, n) for n in _between(num, nxt))
                mentioned.add((kind, nxt))
                num, pos = nxt, more.end()
    return len(captions), [(f"{k} {n}", loc, text) for (k, n), (loc, text) in captions.items() if (k, n) not in mentioned]


def first_sentences(lines):
    """兩句以上的段落，各取第一句。標題、表格、清單與參考文獻不算。"""
    out = []
    for line in lines:
        text = line.text.strip()
        if not line.body or re.match(r"[#|>\-*+]|\d+[.)]\s", text):
            continue
        sents = [m.group().strip() for m in SENT.finditer(text) if m.group().strip()]
        if len(sents) >= 2 and re.search(ZH, sents[0]) and text.count("。") >= 2:
            out.append((line.loc, sents[0]))
    return out


def print_area(title, hits, limit=None):
    print(f"\n===== {title}：{len(hits)} 條 =====")
    seen = {}
    for h in hits:
        seen.setdefault((h.rule.name, h.rule.hint), []).append(h)
    for (name, hint), rows in seen.items():
        print(f"\n[{name}]{'（' + hint + '）' if hint else ''} {len(rows)} 條")
        for h in rows[:limit]:
            print(f"  {h.loc}〔{'、'.join(h.words)}〕{h.sentence}")
        if limit and len(rows) > limit:
            print(f"  …另有 {len(rows) - limit} 條沒列，加 --all 全部列出")


def main(argv=None):
    use_utf8()
    ap = argparse.ArgumentParser(description="學術中文寫作的字面檢查，只列位置不改檔案")
    ap.add_argument("file", help="md、txt、docx 的路徑，或用 - 從標準輸入讀")
    ap.add_argument("--all", action="store_true", help=f"「人工判讀」每條規則全部列出，預設最多 {JUDGE_MAX} 條")
    ap.add_argument("--text", action="store_true", help="不檢查，只印出 docx 帶位置的全文")
    args = ap.parse_args(argv)
    if args.text and not args.file.lower().endswith(".docx"):
        print("沒有讀取：--text 只給 docx 用，md 與 txt 請直接讀檔", file=sys.stderr)
        return 2
    try:
        lines = read_lines(args.file)
        terms = load_terms()
    except (ReadError, OSError) as e:
        print(f"沒有檢查：{e}", file=sys.stderr)
        return 2
    chars = sum(len(ln.text.strip()) for ln in lines)
    if not chars:
        print("沒有檢查：讀到的內容是空的", file=sys.stderr)
        return 2
    if args.text:
        for ln in lines:
            if ln.text.strip():
                print(f"{ln.loc} {ln.text.strip()}")
        return 0
    ref = reference_range(lines)
    prose = lines[:ref[0]] + lines[ref[1]:] if ref else lines

    print(f"檢查對象：{'貼上的文字' if args.file == '-' else args.file}，{chars} 字")
    if ref:
        print(f"參考文獻一節（{lines[ref[0] - 1].loc}起）不檢查用語與標點，請另跑 check_citations.py。")
    hits = check_terms(prose, terms) + check_notable(prose) + check_rules(prose)
    print_area("應為空", [h for h in hits if h.rule.kind == EMPTY])
    print_area("人工判讀", [h for h in hits if h.rule.kind == JUDGE], None if args.all else JUDGE_MAX)

    total, missing = check_figures(prose)
    if total:
        print(f"\n[圖表：正文沒提到的編號] 讀到 {total} 個圖表標題，{len(missing)} 個沒在正文提到")
        for label, loc, text in missing:
            print(f"  {loc}〔{label}〕{text[:60]}")
    firsts = first_sentences(prose)
    if firsts:
        print(f"\n[每段第一句]（看是不是一開頭就下結論或只預告內容）{len(firsts)} 段")
        for loc, sent in firsts:
            print(f"  {loc} {sent if len(sent) <= 80 else sent[:78] + '…'}")
    return 0


if __name__ == "__main__":
    run(main)
