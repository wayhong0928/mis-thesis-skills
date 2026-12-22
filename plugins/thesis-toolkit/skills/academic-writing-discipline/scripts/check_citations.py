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
from textio import MD_HEAD, ReadError, bare, read_lines, reference_range, run, use_utf8  # noqa: E402

Cite = namedtuple("Cite", "names year loc context")       # names：可能的第一作者寫法，第一個照原文（含名字縮寫）
Entry = namedtuple("Entry", "names given year loc text")  # given：第一作者的名字縮寫，中文與機構是空字串

ZH = "\u4e00-\u9fa5"
YEAR = r"(?:(?:1[5-9]|20)\d\d[a-z]?|n\.d\.(?:-?[a-z])?|無日期)"
YEARS = rf"{YEAR}(?:\s*[,，、]\s*(?:{YEAR}|[a-z](?![A-Za-z])))*"
PAGES = r"(?:\s*[,，]\s*(?:pp?\.|p\s|頁|第|chap|ch\.|sec|表|圖|Table|Figure|para).*)?"
PAREN = re.compile(r"[（(\[]([^（）()\[\]]*)[）)\]]")
NESTED_ABBR = re.compile(r"\[[A-Z][A-Za-z\-]{1,12}\]|[（(][A-Z][A-Za-z\-]{1,12}[）)](?=\s*[,，]\s*\d{4})")
HARD = re.compile(r"\d{4}\s*/\s*\d{4}|in press|forthcoming|accepted|advance online|已接受|印刷中|付印中|排印中|出版中|即將出版"
                  r"|轉引自|引自|as cited in|cited in", re.I)
LEAD = re.compile(r"^\s*(?:例如|如|見|參見|參考|參閱|另見|亦見|詳見|資料來源|[\u4e00-\u9fa5]{1,6}自|e\.g\.|i\.e\.|see also|see|cf\.|adapted from|from)"
                  r"\s*[,，:：]?\s*", re.I)
ETAL = r"(?:\s*[,，]?\s*(?:等人|等|et\s+al\.?))"
AND = r"(?:\s*[、,]?\s*(?:與|和|及|&|and\b)\s*|\s*[、,]\s*)"
UP = "".join(chr(c) for c in range(0x41, 0x250) if chr(c).isupper()) + "".join(chr(c) for c in range(0x1E00, 0x1F00) if chr(c).isupper())
WORD = rf"[{UP}][\w'’‘\-‑.]*"
PARTICLE = r"(?:van|von|der|den|de|del|della|di|da|dos|du|la|le|el|al|bin|ibn|ter|ten|of|for|the)"
RUN = rf"(?:(?:van|von|de|del|der|den|di|da|du|la|le|el|al)\s+)*{WORD}(?:\s+(?:{PARTICLE}\s+)*(?:{WORD}))*"
ENG_TAIL = re.compile(rf"(?P<first>{RUN})(?P<rest>(?:{AND}{RUN})*){ETAL}?(?:\s*的)?\s*$")
ZH_TAIL = re.compile(rf"(?P<run>[{ZH}·]+(?:\s*(?:、|與|和|及)\s*[{ZH}·]+)*?){ETAL}?\s*$")
ENG_FIND = re.compile(rf"(?P<who>{RUN}(?:{AND}{RUN})*{ETAL}?)\s*[,，]\s*(?P<y>{YEARS})")
OPENERS = re.compile(r"^(?:However|Moreover|Furthermore|Similarly|Likewise|Therefore|Thus|Hence|While|Although|In|As|For|By|And|But|Later|Recently"
                     r"|[A-Z]{3,})(?:\s*[,、與和及]\s*|\s+)(?=[^\s])")
SURNAMES = set("王李張劉陳楊黃趙吳周徐孫馬朱胡郭何高林羅鄭梁謝宋唐許韓馮鄧曹彭曾蕭田董袁潘蔣蔡余杜葉程蘇魏呂丁任沈姚盧姜崔鍾鐘譚陸汪范"
               "金石廖賈夏韋付方白鄒孟熊秦邱江尹薛閻段雷侯龍史陶黎賀顧毛郝龔邵萬錢嚴覃武戴莫孔向湯溫康施游柯詹簡洪翁童紀凌倪連阮涂塗巫駱裴古卓藍"
               "甘殷利辛管歐區左包鮑畢柳祝柴盛俞喻章齊梅費房滕闕辜粘賴宮曲桂")
COMPOUND = ("歐陽", "司馬", "上官", "諸葛", "司徒", "張簡", "范姜", "夏侯", "皇甫", "東方", "尉遲")


def norm(name):
    """比對用的作者名：不分大小寫、重音、連字號種類與空白。"""
    s = unicodedata.normalize("NFKD", name.replace("’", "'").replace("‘", "'"))
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("ø", "o").replace("Ø", "O").replace("ł", "l").replace("Ł", "L")
    s = re.sub(r"[‐‑–]", "-", s).casefold().replace("'s", "") if s.endswith("'s") else re.sub(r"[‐‑–]", "-", s).casefold()
    s = re.sub(r"^the\s+", "", s)
    return re.sub(r"[\s.]+", " ", s).strip(" ,，、&") if not re.search(f"[{ZH}]", s) else re.sub(r"\s+", "", s)


def split_years(text):
    """「2024a, b」「1989, 1993」拆成一個一個年份。"""
    out = []
    for tok in re.findall(rf"{YEAR}|(?<![A-Za-z\d])[a-z](?![A-Za-z])", text):
        out.append(out[-1][:4] + tok if len(tok) == 1 and out else tok)
    return [y for y in out if len(y) > 1]


# ---------- 參考文獻清單 ----------

ENTRY_YEAR = re.compile(rf"[（(]\s*({YEAR})(?:\s*[,，年][^（）()]*)?\s*[）)]")
ENTRY_MARK = re.compile(r"^\s*(?:[-*+]\s+|\[\d+\]\s*|\d{1,3}[.)]\s+)")


def split_entries(lines, is_docx):
    """清單切成一筆一筆。docx 一段一筆；純文字檔把折行併回同一筆。"""
    blocks, prev_blank = [], True
    for ln in lines:
        text = ENTRY_MARK.sub("", ln.text).strip()
        text = re.sub(r"[*_]{1,2}(?=\S)|(?<=\S)[*_]{1,2}", "", text)
        if not text:
            prev_blank = True
            continue
        if MD_HEAD.match(ln.text) or (len(text) <= 20 and not re.search(r"\d", text) and re.search(r"文獻|部分|書目|資料|[Rr]eferences", text)):
            prev_blank = True
            continue
        marked = bool(ENTRY_MARK.match(ln.text))
        indented = bool(re.match(r"\s{2,}|\t|　", ln.text)) and not marked
        has_year = bool(blocks) and bool(ENTRY_YEAR.search(blocks[-1][1]) or HARD.search(blocks[-1][1]))
        starts = bool(ENTRY_YEAR.search(text[:400])) and bool(re.match(rf"[{UP}{ZH}a-z]", text))
        if is_docx or not blocks or marked or (not indented and (prev_blank or (has_year and starts))):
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
        first = re.split(r"\s*(?:、|，|,|與|和|及|&|;|；)\s*", head)[0]
        whole = norm(head)
        names = [first] + ([head] if whole != norm(first) else [])
        return Entry(names, "", year, loc, text)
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

def abbreviations(lines):
    """文中定義過的縮寫，{縮寫: 全名}，例如 World Health Organization [WHO]、世界衛生組織（WHO）。"""
    out = {}
    for ln in lines:
        for m in re.finditer(rf"((?:{WORD}\s+(?:{PARTICLE}\s+)*)+{WORD}|[{ZH}]{{4,20}})\s*[（(\[]\s*([A-Z][A-Z\-]{{1,10}})\s*(?=[）)\],，])", ln.text):
            out.setdefault(norm(m.group(2)), m.group(1).strip())
    return out


def first_names(run):
    """英文作者串的可能寫法：整串，再來是去掉名字縮寫後的姓。"""
    run = run.strip()
    run = re.sub(r"['’]s$", "", run)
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


def parse_segment(seg):
    """括號引用裡分號隔開的一段。回傳 (作者寫法, 年份清單)；不是引用回傳 None；像引用但看不懂回傳 False。"""
    seg = LEAD.sub("", seg.strip())
    if not re.search(YEAR, seg) or re.search(r"[=＝]", seg):
        return None
    m = re.match(rf"^(?P<who>.*?[^\s,，\d])\s*[,，]?\s+?(?P<y>{YEARS}){PAGES}$", seg) or \
        re.match(rf"^(?P<who>.*?[^\s,，\d])\s*[,，]\s*(?P<y>{YEARS}){PAGES}$", seg)
    if not m or not re.search(rf"[A-Za-z{ZH}]", m.group("who")):
        return None if re.search(rf"{YEAR}\s*(?:年|月|/|-|–)|^\W*{YEAR}", seg) else False
    who = m.group("who")
    who = re.sub(r"[（(\[].*$", "", who).strip()
    if re.match(rf"^[{ZH}]", who):
        zh = re.sub(rf"{ETAL}$", "", who)
        first = re.split(r"\s*(?:、|，|,|與|和|及|&)\s*", zh)[0]
        if re.search(rf"[=＝:：。]|年|月", who) or len(first) > 25:
            return None
        return [first] + ([zh] if zh != first else []), split_years(m.group("y"))
    first = re.split(rf"{ETAL}|\s*(?:、|,|，|與|和|及|&)\s*|\s+and\s+(?={WORD}$)", who)[0].strip()
    if not re.match(rf"^(?:{RUN})$", first):
        return False
    whole = re.sub(rf"{ETAL}$", "", who).strip()
    return first_names(first) + ([whole] if whole != first else []), split_years(m.group("y"))


def find_in_segment(seg):
    """「分組方式參考 Baker & Clark, 2010 的做法」這種夾在句子裡的英文引用。"""
    out = []
    for m in ENG_FIND.finditer(seg):
        got = parse_segment(f"{m.group('who')}, {m.group('y')}")
        if got:
            out.append(got)
    return out


def zh_author(before, known):
    """敘述引用前面的中文作者。先看是不是清單裡有的名字，沒有再用姓氏猜；猜不出回傳 None。"""
    m = ZH_TAIL.search(before)
    if not m:
        return None
    run = re.sub(rf"{ETAL}$", "", m.group("run")).strip()
    parts = [p for p in re.split(r"\s*(?:、|與|和|及)\s*", run) if p]
    whole = norm(run)
    # 清單裡的名字：取最前面那個作者；「根據王小明與李四」的第一段會帶到前文，所以比字尾
    for start in range(len(parts)):
        hits = [k for k in known if norm(parts[start]).endswith(k)]
        rest_ok = all(2 <= len(p) <= 4 for p in parts[start + 1:])
        if hits and rest_ok:
            return [max(hits, key=len)]
    hits = [k for k in known if len(k) > 4 and whole.endswith(k)]
    if hits:
        return [max(hits, key=len)]
    for start in range(len(parts)):
        if not all(2 <= len(p) <= 4 for p in parts[start + 1:]):
            continue
        for n in (4, 3, 2):
            name = parts[start][-n:]
            if len(name) == n and (name.startswith(COMPOUND) if n == 4 else name[0] in SURNAMES or (n == 3 and name.startswith(COMPOUND))):
                return [name]
    return None


def text_citations(lines, known):
    """回傳 (引用清單, 看不懂的 [(位置, 原文)])。"""
    cites, odd = [], []
    zh_known = {k for k in known if re.search(f"[{ZH}]", k)}
    for ln in lines:
        # 「（World Health Organization [WHO], 2019）」裡面那層先蓋掉，外層才配得到
        text = NESTED_ABBR.sub(lambda m: " " * len(m.group()), ln.text)
        for m in PAREN.finditer(text):
            inner = m.group(1)
            if not re.search(YEAR, inner) and not HARD.search(inner):
                continue
            around = text[max(0, m.start() - 30):m.end()].strip()
            if HARD.search(inner):
                if re.search(r"[A-Za-z]{2}|\d{4}|自|[,，]", inner):
                    odd.append((ln.loc, around))
                continue
            if re.match(rf"^\s*{YEARS}{PAGES}\s*$", inner):  # 敘述引用：括號裡只有年份
                before = text[:m.start()].rstrip()
                before = re.sub(r"[（(\[][^（）()\[\]]*[）)\]]\s*$", "", before).rstrip()
                eng = ENG_TAIL.search(before[-200:])
                if eng and OPENERS.match(eng.group()):
                    eng = ENG_TAIL.search(OPENERS.sub("", eng.group())) or eng
                if eng:
                    names = first_names(eng.group("first"))
                    whole = re.sub(rf"{ETAL}?(?:\s*的)?\s*$", "", eng.group()).strip()
                    if whole != eng.group("first"):
                        names.append(whole)
                else:
                    names = zh_author(re.sub(r"的$", "", before[-60:]), zh_known)
                if names:
                    cites += [Cite(names, y, ln.loc, around) for y in split_years(inner)]
                elif not re.search(r"(?:[圖表年第於在至]|\d)\s*$", before):
                    odd.append((ln.loc, around))
                continue
            for seg in re.split(r"[;；]", inner):
                got = parse_segment(seg)
                found = [got] if got else find_in_segment(seg) if got is False else []
                if got is False and not found:
                    odd.append((ln.loc, seg.strip()[:80]))
                for names, years in found:
                    cites += [Cite(names, y, ln.loc, m.group()[:100]) for y in years]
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
    ref = reference_range(lines)
    if ref is None:
        print("無法比對：找不到「參考文獻」一節。標題要自成一行，例如「參考文獻」「參考書目」「References」。", file=sys.stderr)
        return 2
    body = lines[:ref[0] - 1] + lines[ref[1]:]
    blocks = split_entries(lines[ref[0]:ref[1]], args.file.lower().endswith(".docx"))
    parsed = [(parse_entry(loc, text), loc, text) for loc, text in blocks]
    entries = [e for e, _, _ in parsed if e]
    bad_entries = [(loc, text) for e, loc, text in parsed if not e]
    if not entries:
        print(f"無法比對：「{bare(lines[ref[0] - 1].text)}」一節（{lines[ref[0] - 1].loc}）讀不出任何一筆文獻。", file=sys.stderr)
        return 2
    cites, odd = text_citations(body, {norm(n) for e in entries for n in e.names})
    missing, unused, wrong_year = compare(cites, entries, abbreviations(lines))

    print(f"比對對象：{args.file}")
    print(f"讀到內文引用 {len(cites)} 筆、參考文獻 {len(entries)} 筆；解析不了的引用 {len(odd)} 處、文獻 {len(bad_entries)} 筆，列在最後。")
    if not cites:
        print("內文沒有讀到任何引用，下面的結果不能用，請確認給的是整份稿件。")

    print(f"\n===== 內文有引用，清單沒有：{len(missing)} 組 =====")
    for (name, year), cs in missing.items():
        print(f"  {name}, {year}｜{where(cs)}｜{cs[0].context}")
    print(f"\n===== 清單有，內文沒引用：{len(unused)} 筆 =====")
    for i in unused:
        print(f"  {short(entries[i])}")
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
