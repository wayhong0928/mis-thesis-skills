#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""內文引用與參考文獻清單互相比對。只列出對不上的地方，不改檔案。

用法：
  python check_citations.py 稿件.docx      也讀 md、txt；要整份稿件，含參考文獻一節

用第一作者加年份（含 a／b）比對：英文作者比姓氏，中文作者比全名，機構比全名或文中定義過的縮寫。
書名、期刊、頁碼有沒有寫對不在檢查範圍。
有沒有發現都回傳 0；讀不到檔，或找不到參考文獻一節，回傳 2。
"""
import argparse
import re
import sys
import unicodedata
from collections import namedtuple

sys.dont_write_bytecode = True
from textio import MD_HEAD, Line, ReadError, bare, read_lines, reference_range, run, use_utf8  # noqa: E402

Cite = namedtuple("Cite", "names year loc context")       # names：可能的第一作者寫法，第一個照原文（含名字縮寫）
Entry = namedtuple("Entry", "names given year loc text")  # given：第一作者的名字縮寫，中文與機構是空字串

ZH = "\u4e00-\u9fa5"
YEAR = r"(?:(?:1[5-9]|20)\d\d[a-z]?|n\.d\.(?:-?[a-z])?|無日期)"
YEARS = rf"{YEAR}(?:\s*[,，、]\s*(?:{YEAR}|[a-z](?![A-Za-z])))*"
PAGES = r"(?:\s*[,，]\s*(?:pp?\.|p\s|頁|第|chap|ch\.|sec|表|圖|Table|Figure|para)[^;；]*)?"
HARD = re.compile(r"\d{4}\s*/\s*\d{4}|in press|forthcoming|accepted|advance online|已接受|印刷中|付印中|排印中|出版中|即將出版"
                  r"|轉引自|引自|as cited in|cited in", re.I)
SECOND_HAND = r"(?:轉引自|引自|as cited in|cited in)"
LEAD = re.compile(r"^\s*(?:例如|如|見|參見|參考|參閱|另見|亦見|詳見|資料來源|[\u4e00-\u9fa5]{1,6}自|e\.g\.|i\.e\.|see also|see|cf\.|adapted from|from)"
                  r"\s*[,，:：]?\s*", re.I)
ETAL = r"(?:\s*[,，]?\s*(?:等人|等|et\s+al\.?))"
AND = r"(?:\s*[、,]?\s*(?:與|和|及|&|and\b)\s*|\s*[、,]\s*)"
UP = "".join(chr(c) for c in range(0x41, 0x250) if chr(c).isupper()) + "".join(chr(c) for c in range(0x1E00, 0x1F00) if chr(c).isupper())
LAT = "A-Za-z\\d\u00c0-\u024f\u1e00-\u1eff"  # 不用 \\w，它會把後面的中文一起吃進名字
WORD = rf"[{UP}][{LAT}'’‘\-‑.]*"
PARTICLE = r"(?:van|von|der|den|de|del|della|di|da|dos|du|la|le|el|al|bin|ibn|ter|ten|of|for|the)"
RUN = rf"(?:(?:van|von|de|del|der|den|di|da|du|la|le|el|al)\s+)*{WORD}(?:\s+(?:{PARTICLE}\s+)*(?:{WORD}))*"
RUN_NO_INITIAL = rf"(?:(?:van|von|de|del|della|der|den|di|da|du|la|le|el|al)\s+)*[{UP}][{LAT}'’\-‑]*[a-z][{LAT}'’\-‑]*"
ENG_TAIL = re.compile(rf"(?P<first>{RUN})(?P<rest>(?:{AND}{RUN})*){ETAL}?(?:\s*的)?\s*$")
ZH_TAIL = re.compile(rf"(?P<run>[{ZH}·]+(?:\s*(?:、|與|和|及)\s*[{ZH}·]+)*?){ETAL}?\s*$")
ENG_FIND = re.compile(rf"(?P<who>{RUN}(?:{AND}{RUN})*{ETAL}?)\s*[,，]\s*(?P<y>{YEARS})")
OPENERS = re.compile(r"^(?:However|Moreover|Furthermore|Similarly|Likewise|Therefore|Thus|Hence|While|Although|In|As|For|By|And|But|Later|Recently"
                     r")(?:\s*[,、與和及]\s*|\s+)(?=[^\s])")
COINED = re.compile(r"^[A-Z][A-Z\d\-]{2,}\s*(?:[,、]\s*|\s)(?=[^\s])")  # 「PLS-SEM、Dalton（1989）」的前半；也可能是 IBM Research
SURNAMES = set("王李張劉陳楊黃趙吳周徐孫馬朱胡郭何高林羅鄭梁謝宋唐許韓馮鄧曹彭曾蕭田董袁潘蔣蔡余杜葉程蘇魏呂丁任沈姚盧姜崔鍾鐘譚陸汪范"
               "金石廖賈夏韋付方白鄒孟熊秦邱江尹薛閻段雷侯龍史陶黎賀顧毛郝龔邵萬錢嚴覃武戴莫孔向湯溫康施游柯詹簡洪翁童紀凌倪連阮涂塗巫駱裴古卓藍"
               "甘殷利辛管歐區左包鮑畢柳祝柴盛俞喻章齊梅費房滕闕辜粘賴宮曲桂莊傅尤池卜佘翟聶岳鄔穆葛竇樊牟祁卞麥仇鈕芮靳伍冉艾蒲鞏饒鄺隋邢裘查冼岑官季易樂竺勞刁闞桑伏匡屈晏柏荊麻鹿")
# 開頭的字剛好是姓氏、但其實是一般名詞的，猜作者時不算
NOT_NAME = re.compile("方[法式面向案程]|程[度序式]|高[度中低齡等級]|金[融額管]|管[理道制]|任[務何教]|張[力貼]|石油|白[皮色]|包[含括]|左右|章節|施[行測政]"
                      "|古[典蹟]|史料|溫[度室]|游泳|田野|毛利|夏季|雷達|康復|辛苦|利[益率用潤]|連[結續鎖]|段落|武器|歐[盟洲]|區[域間隔]|向[度量]|余弦|易用|查[詢核]|官方|季[節度]"
                      "|陳[述列設]|樂[觀趣]|勞[動工]|曲線|房[屋價]|齊全|宮廷|桂冠|孔隙|江湖|傅立葉|麻醉|伏特|童年|紀[錄念]|簡[單介稱]|平[均台]|安全")
CUE = re.compile("^.{0,12}?(?:根據|依據|依照|按照|依|如同|如|例如|學者|研究者|作者|參考自|參考|參照|參閱|採用|採|沿用|引用|運用|使用|應用|延伸|整合|結合|綜合|針對|關於|對於|因此|所以|此外|另外|然而|近期|近年|早期|先前|國內|國外|改編自|改編|以|據|另|透過|至於|有關|有鑑於|驗證|中|了|修改自|取自|來自|自|由|而|但|與|支持|呼應|延續|有別於|不同於|相較於|過去|後來|其中)(?=.{2,4}$)")
COMPOUND = ("歐陽", "司馬", "上官", "諸葛", "司徒", "張簡", "范姜", "夏侯", "皇甫", "東方", "尉遲")


def fold(text):
    """不分大小寫、重音、引號與連字號種類，連續空白併成一個。"""
    s = unicodedata.normalize("NFKD", text.replace("’", "'").replace("‘", "'"))
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("ø", "o").replace("Ø", "O").replace("ł", "l").replace("Ł", "L")
    return re.sub(r"\s+", " ", re.sub(r"[‐‑–]", "-", s)).casefold().strip()


def norm(name):
    """比對用的作者名：fold 之後再去掉所有格、the、句點；中文名去掉空白。"""
    s = fold(name)
    s = s.replace("'s", "") if s.endswith("'s") else s
    s = re.sub(r"^the\s+", "", s)
    return re.sub(r"[\s.]+", " ", s).strip(" ,，、&") if not re.search(f"[{ZH}]", s) else re.sub(r"\s+", "", s)


MAYBE_NAME = re.compile("張[力貼]|方向|高[中等度低]|樂觀|江湖|安全|簡[單介稱]|紀[錄念]|童年|溫[度室]|康復|古典|夏季|季節|連續|平均|任何|查核|麻醉")  # 後面再接一個字也可能是人名（張力元）


def split_years(text):
    """「2024a, b」「1989, 1993」拆成一個一個年份。"""
    out = []
    for tok in re.findall(rf"{YEAR}|(?<![A-Za-z\d])[a-z](?![A-Za-z])", text):
        out.append(out[-1][:4] + tok if len(tok) == 1 and out else tok)
    return [y for y in out if len(y) > 1]


def plain_year(text):
    """括號裡的年份統一寫法：民109、2019年 換成西元數字，「2020：45」「1989, 320」的頁碼補上 p.。"""
    if re.search(rf"(?<![頁p.])(?<![頁p.]\s){YEAR}\s*年?\s*(?:至|到|-|–|—|~|～)\s*(?:民國\s*)?\d", text):  # 期間，不是引用
        return text
    text = re.sub(rf"(?:民國|(?<![{ZH}])民)\s*(\d{{2,3}})\s*([a-z]?)(?=\s*(?:年|$|[;；:：,，、）)]))", lambda m: f"{int(m.group(1)) + 1911}{m.group(2)}", text)
    text = re.sub(rf"([,，]\s*{YEAR})\s*年\s*\d{{1,2}}\s*月(?:\s*\d{{1,2}}\s*日)?(?=\s*(?:$|[;；）)]))", r"\1", text)
    text = re.sub(rf"({YEAR})\s*年(?=\s*(?:$|[;；,，、）)]))", r"\1", text)
    return re.sub(rf"({YEAR})\s*[:：,，]\s*(\d{{1,3}}(?:\s*[-–—]\s*\d+)?)(?=\s*(?:$|[;；）)]))", r"\1, p. \2", text)


def split_zh(run):
    """中文作者串拆成一個一個作者。名字裡的「和」（李和平）後面只剩一個字，不拆；「與李和平」的「與」要拆。"""
    return [p for p in re.split(rf"\s*(?:、|，|,|&|;|；|(?:與|和|及)(?:(?=[{ZH}][與和及][{ZH}]\s*(?:$|[、，,&;；]))|(?!\s*[{ZH}]?\s*(?:$|[、，,&;；與和及]))))\s*", run.strip()) if p]


def zh_person(name):
    """像不像中文人名：兩到四個字、第一個字是姓氏，而且不是「方法」「方法論」這類名詞。"""
    noun = NOT_NAME.match(name) and (len(name) == 2 or not MAYBE_NAME.match(name) or name[-1] in "論學式性化者法型度局會權表率量業品人生書")
    return bool(re.fullmatch(rf"[{ZH}]{{2,4}}", name)) and not noun and \
        (name.startswith(COMPOUND) if len(name) == 4 else name[0] in SURNAMES or name.startswith(COMPOUND))


# ---------- 參考文獻清單 ----------

ENTRY_YEAR = re.compile(rf"[（(]\s*({YEAR})(?:\s*[,，年][^（）()]*)?\s*[）)]")
ENTRY_MARK = re.compile(r"^\s*(?:[-*+]\s+|\[\d+\]\s*|\d{1,3}[.)]\s+)")


def split_entries(lines, is_docx):
    """清單切成一筆一筆。docx 一段一筆；純文字檔把折行併回同一筆。"""
    blocks, prev_blank = [], True
    for ln in lines:
        text = ENTRY_MARK.sub("", ln.text).strip()
        text = re.sub(r"[*_]{1,2}(?=\S)|(?<=\S)[*_]{1,2}", "", text)
        text = re.sub(r"[（(][^（）()]{1,30}[）)]", lambda m: plain_year(m.group()), text)
        if not text:
            prev_blank = True
            continue
        if MD_HEAD.match(ln.text) or (len(text) <= 20 and not re.search(r"\d", text) and re.search(r"文獻|部分|書目|資料|[Rr]eferences", text)):
            prev_blank = True
            continue
        marked = bool(ENTRY_MARK.match(ln.text))
        indented = bool(re.match(r"\s{2,}|\t|　", ln.text)) and not marked
        # 上一筆已經有年份，或不像作者寫到一半折行（年份讀不出來的文獻），這一行又有作者和年份，就是新的一筆
        ended = bool(blocks) and bool(ENTRY_YEAR.search(blocks[-1][1]) or HARD.search(blocks[-1][1])
                                      or re.search(r"[。.]\s*$|https?://\S+$", blocks[-1][1]) and not re.search(rf"\b[{UP}]\.\s*$", blocks[-1][1])  # 名字縮寫中間折行
                                      or (not re.search(rf"(?:[,，、&;；與和及]|\band|\b{PARTICLE})\s*$", blocks[-1][1])
                                          and re.match(rf"[{ZH}]|{RUN},\s*[{UP}]\.", text)))
        starts = bool(ENTRY_YEAR.search(text[:400])) and bool(re.match(rf"[{UP}{ZH}a-z]", text))
        if is_docx or not blocks or marked or (not indented and (prev_blank or (ended and starts))):
            blocks.append([ln.loc, text])
        else:
            blocks[-1][1] += " " + text
        prev_blank = False
    return blocks


def parse_entry(loc, text):
    """回傳 Entry；看不懂就回傳 None。"""
    m = ENTRY_YEAR.search(text)
    head = text[:m.start()] if m else ""
    if not m or not head.strip() or len(head) > 1500 or HARD.search(text[:m.end() + 5]):
        return None
    year = m.group(1)
    head = head.strip().rstrip("。")
    head = re.sub(r"[（(](?:Eds?\.|主編|編|譯)[）)]\.?\s*$", "", head).strip()
    if re.match(rf"[{ZH}]", head):
        head = head.rstrip(". ")
        if "。" in head:  # 前一筆沒有年份，和這一筆黏在一起了
            return None
        first = re.sub(rf"{ETAL}$", "", split_zh(head)[0])
        return Entry([first] + ([head] if norm(head) != norm(first) else []), "", year, loc, text)
    head = re.sub(r"(?<=\w)\s+(?:Jr|Sr|I{2,3}|IV)\b\.?(?=\s*(?:,|$))", "", head)
    m = re.match(rf"({RUN_NO_INITIAL})\s+((?:[{UP}]\.[\s\-]*)+|[{UP}]{{1,2}})(?=\s*(?:[,;&]|and\b|$))", head)
    if m:  # 「Dalton F. R., Baggs R. P.」姓和縮寫之間沒有逗號
        return Entry([m.group(1), head], norm(m.group(2)[0]).upper(), year, loc, text)
    m = re.match(rf"\s*([^,，]+?)\s*[,，]\s*((?:[{UP}][\w'’]*\.?[\s\-‑]*)+)", head)
    if m and re.match(rf"[{UP}]\w?\.|[{UP}]\.?$|[{UP}][\s,，]", m.group(2)):
        return Entry([m.group(1)], norm(m.group(2)[0]).upper(), year, loc, text)
    org = head.rstrip(". ")
    names = [org]
    abbr = re.search(r"[（(\[]([A-Z][\w\-]{1,12})[）)\]]\s*$", org)
    if abbr:
        names = [org[:abbr.start()].strip(), abbr.group(1)]
    elif "," in org:
        names.append(org.split(",")[0])
    return Entry(names, "", year, loc, text)


# ---------- 內文引用 ----------

def loose_abbreviations(lines):
    """比 abbreviations 寬，也收「（World Health Organization, WHO）」。模型名（…Model, TAM）也這樣寫，所以只給待核對標記用。"""
    return {norm(m.group(2)): m.group(1).strip() for ln in lines
            for m in re.finditer(r"([A-Z][A-Za-z\-'’&. ]{3,90}?)\s*[,，;；（(\[]\s*([A-Z][A-Z\-]{1,10})\s*[）)\]]", ln.text)}


def abbreviations(lines, known=frozenset()):
    """文中定義過的縮寫，{縮寫: 全名}，例如 World Health Organization [WHO]、世界衛生組織（WHO）。

    同一個縮寫抓到幾個全名時，先用對得上清單作者的那個。有兩種寫法一定要對得上清單才收：
    縮寫後面接年份的，「世界衛生組織（WHO, 2020）」是定義，「健康重要（WHO, 2020）」只是引用；
    「世界衛生組織（World Health Organization, WHO）」，因為模型名也這樣寫。
    """
    found = {}
    for ln in lines:
        for m in re.finditer(rf"((?:{WORD}\s+(?:{PARTICLE}\s+)*)+{WORD}|[{ZH}]{{3,20}})\s*[（(\[]\s*([A-Z][A-Z\-]{{1,10}})\s*(?:[）)\]]|[,，](?P<cited>\s*(?:{YEAR}|\d))?)", ln.text):
            found.setdefault(norm(m.group(2)), []).append((m.group(1).strip(), not m.group("cited")))
        for m in re.finditer(rf"([{ZH}]{{3,20}})\s*[（(]\s*([A-Z][A-Za-z\-'’&. ]{{3,90}}?)\s*[,，;；]\s*([A-Z][A-Z\-]{{1,10}})\s*[）)]", ln.text):
            found.setdefault(norm(m.group(3)), []).extend([(m.group(2).strip(), False), (m.group(1), False)])
    out = {}
    for short, names in found.items():
        for full, _ in names:  # 「根據世界衛生組織（WHO）」會連前面的字一起抓到，改用清單裡的寫法
            hits = [k for k in known if len(k) > 2 and re.match(f"[{ZH}]", k) and norm(full).endswith(k)]
            if hits or norm(full) in known:
                out[short] = max(hits, key=len) if hits else full
                break
        else:
            sure = [full for full, defined in names if defined]
            if sure:
                out[short] = sure[0]
    return out


def first_names(run):
    """英文作者串的可能寫法：整串，再來是去掉名字縮寫後的姓。"""
    run = run.strip()
    run = re.sub(r"['’]s$", "", run)
    run = re.sub(r"\s+(?:Jr|Sr|I{2,3}|IV)\b\.?$", "", run)
    no_init = re.sub(rf"^(?:[{UP}]\.[\s\-]*)+", "", run)
    names = [run] + ([no_init] if no_init and no_init != run else [])
    last = names[-1].split()[-1]
    if last != names[-1]:
        names.append(last)
    return names


def initial(name):
    """「J. Liu」的 J；沒寫名字縮寫就是空字串。"""
    m = re.match(rf"([{UP}])\.", name)
    return norm(m.group(1)).upper() if m else ""


def parse_segment(seg, known=frozenset()):
    """括號引用裡的一篇。回傳 (作者寫法, 年份清單)；不是引用回傳 None；像引用但看不懂回傳 False。"""
    seg = LEAD.sub("", re.sub(r"^\s*(?:以及|與|和|及|&|and\b)\s*", "", seg.strip()))
    seg = re.sub(r"^(?:[^,，]*[=＝<>＜＞≤≥][^,，]*[,，]\s*)+", "", seg)  # 「β = .37, Dalton, 1989」前面是統計數值
    if not re.search(YEAR, seg) or re.search(r"[=＝]", seg):
        return None
    m = re.match(rf"^(?P<who>.*?[^\s,，\d])\s*[,，]?\s+?(?P<y>{YEARS}){PAGES}$", seg) or \
        re.match(rf"^(?P<who>.*?[^\s,，\d])\s*[,，]\s*(?P<y>{YEARS}){PAGES}$", seg)
    if not m or not re.search(rf"[A-Za-z{ZH}]", m.group("who")):
        # 日期、期間與以年份開頭的說明文字不是引用
        return None if re.search(rf"{YEAR}\s*(?:年|月|/|-|–|至|到|~|～)|^\W*{YEAR}", seg) else False
    who = re.sub(r"[（(\[].*$", "", m.group("who")).strip()
    comma = bool(re.search(rf"[,，]\s*{YEARS}{PAGES}$", seg))
    if re.search(r"[:：。]", who):  # 「說明：王小明，2020」只看最後一段
        who = LEAD.sub("", re.split(r"[:：。]\s*", who)[-1])
        if not who:
            return False
    parts = re.split(r"\s*[,，]\s*", who)
    for i in range(1, len(parts)):  # 「科技接受模型，Dalton, 1989」前面是名詞，後面才是作者
        rest = ", ".join(parts[i:])
        lead = norm(parts[i - 1]) not in known and is_topic(parts[i - 1])
        if lead and (re.match(rf"(?:{RUN})(?:{AND}{RUN})*{ETAL}?$", rest) or norm(split_zh(re.sub(rf"{ETAL}$", "", rest))[0]) in known
                     or zh_person(split_zh(re.sub(rf"{ETAL}$", "", rest))[0])):
            who = rest
            break
        if not lead:
            break
    tail = re.match(rf"[{ZH}\s]*[{ZH}]\s*(?<![與和及])(?P<eng>(?:{RUN})(?:{AND}{RUN})*{ETAL}?)$", who)
    if tail:  # 「相關研究可參考 Dalton, 1989」
        who = tail.group("eng")
    if re.match(rf"^[{ZH}]", who):
        zh = re.sub(rf"{ETAL}$", "", who)
        first = split_zh(zh)[0]
        hits = [k for k in known if len(first) > 4 and norm(first).endswith(k) and re.match(f"[{ZH}]", k)]
        if norm(first) not in known and hits:  # 「同時參考李四維，2021」
            first = max(hits, key=len)
        if re.search(r"\d\s*[年月日]", who) or len(first) > 25:
            return False if comma else None
        return [first] + ([zh] if zh != first else []), split_years(m.group("y"))
    first = re.split(rf"{ETAL}|\s*(?:、|,|，|與|和|及|&)\s*|\s+and\s+(?={WORD}$)", who)[0].strip()
    if not re.match(rf"^(?:{RUN})$", first):
        return False
    whole = re.sub(rf"{ETAL}$", "", who).strip()
    return first_names(first) + ([whole] if whole != first else []), split_years(m.group("y"))


def looks_cited(seg, known):
    """作者後面的年份讀不懂，例如「王小明，104」「王小明，2017/12」「王小明，民國一〇六年」。"""
    m = re.match(r"\s*([^,，]+)[,，]\s*(?:\d{2,4}\b|民國)", seg)
    who = re.sub(rf"{ETAL}$", "", LEAD.sub("", m.group(1))) if m else ""
    first = split_zh(who)[0] if split_zh(who) else ""
    return bool(first) and (norm(first) in known or zh_person(first) and first[-1] not in "市縣區鄉鎮村里省州國" or bool(ORG_TAIL.search(first)))


def author_before(before, known):
    """括號前面是不是作者：清單裡有的，或整段像人名、像機構名的。"""
    who = re.sub(rf"{ETAL}\s*$", "", before[-60:])
    if any(norm(who).endswith(k) for k in known if len(k) > 1):
        return True
    m = ZH_TAIL.search(who)
    last = CUE.sub("", split_zh(m.group("run"))[-1]) if m else ""
    return zh_person(last) and last[-1] not in "市縣區鄉鎮村里省州國" or len(last) > 2 and bool(ORG_TAIL.search(last))


ORG_TAIL = re.compile(r"[部局署處院會司所社校]$|大學$|組織$|公司$|中心$|政府$|銀行$")


def is_topic(name):
    """引用括號裡，作者前面那個逗號之前的是不是名詞（科技接受模型、TAM、Technology Acceptance Model）。"""
    if re.match(f"[{ZH}]", name):
        return not zh_person(split_zh(name)[0]) and not re.search(ORG_TAIL.pattern.replace("|政府$|銀行$", ""), name)  # 行動銀行、電子化政府是主題
    return bool(re.fullmatch(r"[A-Z][A-Z\d\-]{1,9}", name)) or (len(name.split()) > 2 and not re.search(rf"\b{PARTICLE}\b|\.|&|\band\b", name))


def find_in_segment(seg):
    """「分組方式參考 Baker & Clark, 2010 的做法」這種夾在句子裡的英文引用。"""
    out = []
    for m in ENG_FIND.finditer(seg):
        got = parse_segment(f"{m.group('who')}, {m.group('y')}")
        if got:
            out.append(got)
    return out


def zh_author(before, known, years, everyone):
    """敘述引用前面的中文作者。先看清單裡有的名字，都對不到才用姓氏猜；猜不出回傳 None。

    中文沒有空格，光看姓氏會把「調查結果」切出「查結果」，所以猜的永遠排在後面。
    """
    m = ZH_TAIL.search(before)
    if not m:
        return None
    run = re.sub(rf"{ETAL}$", "", m.group("run")).strip()

    def ends_with(part):
        return max((k for k in known if norm(part).endswith(k)), key=len, default=None)

    whole = ends_with(run)
    if whole and len(whole) > 4:
        return [whole]
    parts = split_zh(run)
    first = len(parts) - 1  # 往前找，後面每一段都像人名長度才算同一串作者
    while first > 0 and all(2 <= len(p) <= 4 for p in parts[first:]):
        first -= 1
    chain = parts[first:]
    for n, part in enumerate(chain):
        if ends_with(part):
            return [ends_with(part)]
        # 後面有清單裡的作者時，前一段去掉「根據」這類開頭後，整段都是人名才當第一作者；其他當成名詞（此結果與王小明）
        lead = CUE.sub("", part)
        if zh_person(lead) and n + 1 < len(chain):
            return [lead]
    names = [CUE.sub("", p) for p in chain]
    n = len(names)  # 緊接在括號前面、整段都是人名的那幾段（調查結果與林志豪）
    while n and zh_person(names[n - 1]):
        n -= 1
    if n < len(names):
        return [names[n]]
    rescued = author_in_clause(before, years, everyone)
    if rescued:
        return rescued
    for part in chain:
        for n in (4, 3, 2):
            if len(part) >= n and zh_person(part[-n:]):
                return [part[-n:]]
    return None


def eng_author(before, known):
    """敘述引用前面的英文作者，沒有就回傳 None。"""
    m = ENG_TAIL.search(before[-200:])
    if m and OPENERS.match(m.group()):
        m = ENG_TAIL.search(OPENERS.sub("", m.group())) or m
    if not m:
        return None

    def names(m):
        whole = re.sub(rf"{ETAL}?(?:\s*的)?\s*$", "", m.group()).strip()
        return first_names(m.group("first")) + ([whole] if whole != m.group("first") else [])

    cut = COINED.match(m.group()) and ENG_TAIL.search(COINED.sub("", m.group()))
    if cut and norm(m.group("first")) not in known and any(norm(n) in known for n in names(cut)):
        return names(cut)
    return names(m)


def author_in_clause(before, years, known):
    """「Dalton 提出的 TAM（1989）」：括號前面不是作者，就在同一個子句裡找清單有、年份也對的作者。

    前面已經有自己年份的引用不跨過去：「王小明（2020）與林志豪（2020）」的第二個 2020 不是王小明的。
    """
    clause = re.split(rf"[。；;！？，]|[（(][^（）()]*{YEAR}[^（）()]*[）)]", before)[-1]
    low = norm(clause) if re.search(f"[{ZH}]", clause) else clause
    for name, have in sorted(known.items(), key=lambda kv: -len(kv[0])):
        n = name.replace(" ", "") if re.search(f"[{ZH}]", clause) else name
        m = re.search(rf"(?<![a-z]){re.escape(n)}(?![a-z])", low if low != clause else clause.casefold())
        if m and set(years) <= have and not re.search(r"(?:[、與和及&,]|and\s)\s*$", low[:m.start()]):
            return [name]
    return None


def narrative_author(before, years, known, abbr):
    before = re.sub(r"[（(\[][^（）()\[\]]*[）)\]]\s*$", "", before.rstrip()).rstrip()
    names = eng_author(before, known)
    if names:
        coined = re.fullmatch(r"[A-Z][A-Z\d\-]{1,9}", names[0]) and not any(norm(n) in known or norm(n) in abbr for n in names)
        return author_in_clause(before, years, known) or (None if coined else names) if coined else names
    names = zh_author(re.sub(r"的$", "", before[-60:]), {k for k in known if re.search(f"[{ZH}]", k)}, years, known)
    return names or author_in_clause(before, years, known)


def parens(text):
    """每一對括號，含巢狀的裡外各層。回傳 (起點, 終點, 內容)，內容裡更深的括號換成空白。"""
    stack, found = [], []
    for i, ch in enumerate(text):
        if ch in "（([":
            stack.append(i)
        elif ch in "）)]" and stack:
            found.append((stack.pop(), i + 1))
    for a, b in sorted(found):
        inner = list(text[a + 1:b - 1])
        for c, d in found:
            if a < c and d < b:
                # 裡層自己是引用（「見 Dalton（1989）與 Baggs 等人，2012」）就當成一篇的結束
                inner[c - a - 1:d - a - 1] = (";" if re.search(YEAR, text[c:d]) else " ") + " " * (d - c - 1)
        yield a, b, "".join(inner)


# 同一個括號裡沒用分號隔開的下一篇：「1989, Smithson, 2020」「2020、李四維，2021」
NEXT_CITE = re.compile(rf"(?<=[\da-z.])\s*(?:[,，、]|與|和|及|&|and\b)\s*(?!頁|第|圖|表|Table|Figure|pp?\.)(?=[A-Za-z{UP}{ZH}][^\d;；]*[A-Za-z{ZH}.]\s*[,，]\s*{YEAR})")


def segments(inner):
    """一個括號拆成一篇一篇。"""
    for seg in re.split(rf"(?:[;；]|(?<=\d)。)(?!\s*{SECOND_HAND})", inner):
        pos = 0
        for m in NEXT_CITE.finditer(seg) if not re.search(SECOND_HAND, seg, re.I) else ():
            if re.search(YEAR, seg[pos:m.start()]):
                yield seg[pos:m.start()]
                pos = m.end()
        yield seg[pos:]


def unfold(lines):
    """純文字檔的引用可能折成兩行，把下一行接回來。位置用第一行的。"""
    out = []
    for ln in lines:
        prev = out[-1].text if out else ""
        cut_open = re.search(r"[（(][^（）()]{0,200}$", prev) and re.match(r"[^（(]{0,200}[）)]", ln.text)
        cut_before = prev.strip() and re.match(rf"\s*[（(]\s*{YEAR}", ln.text)
        cut_name = re.search(r"(?:\band|&|[與和及、])\s*$", prev) or prev.strip() and re.match(rf"\s*(?:and\b|&|[與和及])[^（(。]{{1,40}}[（(]\s*{YEAR}", ln.text)
        if out and ln.text.strip() and not MD_HEAD.match(ln.text) and (cut_open or cut_before or cut_name):
            gap = "" if re.search(rf"[{ZH}，、（(]$", prev.rstrip()) else " "
            out[-1] = Line(out[-1].loc, prev.rstrip() + gap + ln.text.lstrip(), out[-1].body)
        else:
            out.append(ln)
    return out


def text_citations(lines, known, abbr=()):
    """回傳 (引用清單, 看不懂的 [(位置, 原文)])。known 是 {清單裡的作者: 年份集合}。"""
    cites, odd = [], []
    years_only = re.compile(rf"^\s*(?P<y>{YEARS}){PAGES}\s*$")
    for ln in lines:
        text = ln.text
        for start, end, raw in parens(text):
            inner = plain_year(raw)
            around = text[max(0, start - 30):end].strip()[:130]
            if not re.search(rf"{YEAR}|[,，]\s*(?:\d{{2,3}}\s*(?:$|[;；年])|民國)", inner) and not HARD.search(inner):
                # 「王小明（106）」「王小明（民國一〇六年）」：前面是清單裡的作者，年份讀不懂
                if re.match(r"\s*(?:民國?\s*)?(?:[89]\d|1[01]\d|[一二三四五六七八九十百○〇零]{2,5})\s*年?\s*$", inner) and author_before(text[:start], known):
                    odd.append((ln.loc, around))
                continue
            names = None
            for k, seg in enumerate(segments(inner)):
                if HARD.search(seg):
                    if re.search(r"[A-Za-z]{2}|\d{4}|自|[,，]", seg):
                        odd.append((ln.loc, around))
                    continue
                only = years_only.match(seg)
                if only:  # 只有年份：第一篇看括號前面是誰，後面的接續前一篇的作者
                    years = split_years(only.group("y"))
                    if k == 0:
                        names = narrative_author(text[:start], years, known, abbr)
                    if names:
                        cites += [Cite(names, y, ln.loc, around) for y in years]
                    elif k or not re.search(r"(?:(?:(?<![企試])(?<!(?<!示)意)圖|(?<!量)表)\s*[\d\-–.]*|[年第於在至])\s*$", text[:start]):
                        odd.append((ln.loc, around))
                    continue
                got = parse_segment(seg, known)
                if got and re.search(r"\d\s*年", raw) and not (zh_person(got[0][0]) and got[0][0][-1] not in "市縣區鄉鎮村里省州國") and not any(norm(n) in known for n in got[0]):
                    got = False  # 「（台北市，2020 年）」是地點日期，還是漏列的機構，要人看
                if got is None and (looks_cited(seg, known) or (k == 0 and re.match(r"\s*\d{4}\s*/", seg) and author_before(text[:start], known))):
                    got = False
                found = [got] if got else find_in_segment(seg)
                if got is False and not found:
                    odd.append((ln.loc, seg.strip()[:80]))
                for names, years in found:
                    cites += [Cite(names, y, ln.loc, text[start:end][:100]) for y in years]
    return cites, odd


# ---------- 比對 ----------

def compare(cites, entries, abbr):
    by_name = {}
    for i, e in enumerate(entries):
        for n in e.names:
            by_name.setdefault(norm(n), []).append(i)
    for short, full in abbr.items():
        for a, b in ((short, norm(full)), (norm(full), short)):
            if a in by_name and b not in by_name:
                by_name[b] = by_name[a]

    used, missing, wrong_year, near = set(), {}, {}, set()
    for c in cites:
        found = next((by_name[norm(n)] for n in c.names if norm(n) in by_name), None)
        if found is None:
            missing.setdefault((c.names[0], c.year), []).append(c)
            continue
        ini = initial(c.names[0])
        found = [i for i in found if not ini or not entries[i].given or entries[i].given == ini]
        if not found:  # 清單只有同姓的別人
            missing.setdefault((c.names[0], c.year), []).append(c)
            continue
        same = [i for i in found if entries[i].year == c.year]
        if same:
            used.update(same)
        else:
            wrong_year.setdefault((c.names[0], c.year), (found, []))[1].append(c)
            near.update(found)
    unused = [i for i in range(len(entries)) if i not in used and i not in near]
    return missing, unused, wrong_year


def same_sentence(entry, lines, abbr):
    """內文有沒有哪一句同時出現這篇的作者（或文中定義的縮寫）和年份。有就回傳位置，代表引用可能存在、只是沒讀出來。"""
    year = entry.year[:4]
    if not year.isdigit():
        return None
    own = {norm(n) for n in entry.names}
    names = list(entry.names) + [short for short, full in abbr.items() if norm(full) in own] + [full for short, full in abbr.items() if short in own]
    names = [re.sub(r"^the ", "", fold(n)) for n in names]
    names = [n.replace(" ", "") if re.match(f"[{ZH}]", n) else rf"(?<![a-z]){re.escape(n)}(?![a-z])" for n in names if n]
    if not names:
        return None
    who = re.compile("|".join(re.escape(n) if re.match(f"[{ZH}]", n) else n for n in names))
    when = re.compile(rf"(?<!\d)(?:{year}|{int(year) - 1911})(?!\d)")
    for ln in lines:
        if when.search(ln.text):
            for s in re.split(r"[。！？!?]", ln.text):
                if when.search(s) and who.search(re.sub(rf"(?<=[{ZH}]) (?=[{ZH}])", "", fold(s))):
                    return ln.loc
    return None


def close_groups(entries):
    """同第一作者、年份相同或差一年的文獻，另標出同姓同年但名字縮寫不同的。"""
    authors, surnames = {}, {}
    for e in entries:
        if e.year[:4].isdigit():
            authors.setdefault((norm(e.names[0]), e.given), []).append(e)
            surnames.setdefault((norm(e.names[0]), e.year[:4]), []).append(e)
    out = []
    for es in authors.values():
        es.sort(key=lambda e: e.year)
        run = [es[0]]
        for e in es[1:] + [None]:
            if e and int(e.year[:4]) - int(run[-1].year[:4]) <= 1:
                run.append(e)
                continue
            if len(run) > 1:
                out.append(("同第一作者", run))
            run = [e]
    out += [("同姓同年、名字縮寫不同", es) for es in surnames.values() if len({e.given for e in es}) > 1]
    return out


def analyse(lines, is_docx=False):
    """整份稿件比對一次。找不到參考文獻一節回傳 None，其他回傳各項結果的字典。"""
    ref = reference_range(lines)
    if ref is None:
        return None
    body = lines[:ref[0] - 1] + lines[ref[1]:]
    parsed = [(parse_entry(loc, text), loc, text) for loc, text in split_entries(lines[ref[0]:ref[1]], is_docx)]
    entries = [e for e, _, _ in parsed if e]
    known = {}
    for e in entries:
        for n in e.names:
            known.setdefault(norm(n), set()).add(e.year)
    abbr = abbreviations(lines, known)
    body = body if is_docx else unfold(body)
    cites, odd = text_citations(body, known, abbr)
    missing, unused, wrong_year = compare(cites, entries, abbr)
    for_mark = {**loose_abbreviations(body), **abbr}
    return {"title": lines[ref[0] - 1], "entries": entries, "bad": [(loc, text) for e, loc, text in parsed if not e],
            "cites": cites, "odd": odd, "missing": missing, "unused": unused, "wrong": wrong_year,
            "seen": {i: loc for i in unused if (loc := same_sentence(entries[i], body, for_mark))}}


def short(e, n=90):
    return f"{e.loc} {e.text if len(e.text) <= n else e.text[:n] + '…'}"


def where(cs):
    locs = list(dict.fromkeys(c.loc for c in cs))
    return "、".join(locs[:6]) + (f" 等 {len(locs)} 處" if len(locs) > 6 else "")


def main(argv=None):
    use_utf8()
    ap = argparse.ArgumentParser(description="內文引用與參考文獻清單互相比對，只列位置不改檔案")
    ap.add_argument("file", help="整份稿件的路徑（md、txt、docx）")
    args = ap.parse_args(argv)
    try:
        lines = read_lines(args.file)
    except ReadError as e:
        print(f"沒有比對：{e}", file=sys.stderr)
        return 2
    r = analyse(lines, args.file.lower().endswith(".docx"))
    if r is None:
        print("無法比對：找不到「參考文獻」一節。標題要自成一行，例如「參考文獻」「參考書目」「References」。", file=sys.stderr)
        return 2
    entries, bad_entries, cites, odd = r["entries"], r["bad"], r["cites"], r["odd"]
    missing, unused, wrong_year = r["missing"], r["unused"], r["wrong"]
    if not entries:
        print(f"無法比對：「{bare(r['title'].text)}」一節（{r['title'].loc}）讀不出任何一筆文獻。", file=sys.stderr)
        return 2

    print(f"比對對象：{args.file}")
    print(f"讀到內文引用 {len(cites)} 筆、參考文獻 {len(entries)} 筆；解析不了的引用 {len(odd)} 處、文獻 {len(bad_entries)} 筆，列在最後。")
    if not cites:
        print("內文沒有讀到任何引用，下面的結果不能用，請確認給的是整份稿件。")

    print(f"\n===== 內文有引用，清單沒有：{len(missing)} 組 =====")
    for (name, year), cs in missing.items():
        print(f"  {name}, {year}｜{where(cs)}｜{cs[0].context}")
    print(f"\n===== 清單有，內文沒引用：{len(unused)} 筆 =====")
    for i in unused:
        print(f"  {short(entries[i])}" + (f"｜待核對：內文{r['seen'][i]}有一句同時出現這個作者和年份" if i in r["seen"] else ""))
    print(f"\n===== 作者相同，年份對不上：{len(wrong_year)} 組 =====")
    for (name, year), (found, cs) in wrong_year.items():
        years = "、".join(sorted({entries[i].year for i in found}))
        print(f"  {name}：內文 {year}，清單是 {years}｜{where(cs)}｜{cs[0].context}")

    groups = close_groups(entries)
    print(f"\n===== 提示，容易引錯的相近文獻：{len(groups)} 組 =====")
    for why, es in groups:
        print(f"  [{why}]")
        for e in es:
            print(f"    {short(e)}")

    print(f"\n===== 解析不了，要人工看：{len(odd) + len(bad_entries)} 條 =====")
    for loc, text in odd:
        print(f"  內文 {loc}｜{text}")
    for loc, text in bad_entries:
        print(f"  清單 {loc}｜{text[:100]}")
    print("\n只比第一作者與年份。同姓同年的不同作者、其他作者的順序、書名與頁碼都要自己核對。")
    return 0


if __name__ == "__main__":
    run(main)
