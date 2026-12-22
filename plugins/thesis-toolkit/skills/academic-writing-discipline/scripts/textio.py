# -*- coding: utf-8 -*-
"""check_text.py 與 check_citations.py 共用的讀檔程式。只用 Python 標準函式庫。

讀進來的稿件一律是 Line 的清單：
  loc   給人看的位置，例如「第 12 行」「第 12 段」「註腳 3」
  text  那一行（docx 是那一段）的文字
  body  True 是正文（含表格），False 是註腳與章節附註
"""
import errno
import io
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import namedtuple
from pathlib import Path

Line = namedtuple("Line", "loc text body")

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"

MAX_XML = 200 * 1024 * 1024


class ReadError(Exception):
    """讀不到或讀不懂檔案。"""


def use_utf8():
    """標準輸入輸出固定用 UTF-8。繁中 Windows 的預設是 cp950，沒指定時會漏抓中文又不報錯。"""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def run(main):
    """執行 main。輸出接到 head 這類提早關閉的指令時安靜結束，不印錯誤。"""
    try:
        code = main()
        sys.stdout.flush()
    except OSError as e:
        if e.errno not in (errno.EPIPE, errno.EINVAL):
            raise
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        code = 0
    sys.exit(code)


def _decode(raw, name):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "cp950"):
        try:
            text = raw.decode(enc)
        except UnicodeDecodeError:
            continue
        if enc == "cp950":
            print(f"注意：{name} 不是 UTF-8，改用 Big5（cp950）讀取，請確認下面的中文沒有亂碼。", file=sys.stderr)
        return text
    raise ReadError(f"{name} 不是 UTF-8 也不是 Big5，請另存成 UTF-8 再跑")


def _plain_lines(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return [Line(f"第 {i} 行", t, True) for i, t in enumerate(text.split("\n"), 1)]


def _para_text(p):
    """一個 w:p 的文字。略過文字方塊裡的段落（另外算一段）與已刪除、已移走的追蹤修訂。"""
    out = []

    def walk(node):
        for child in node:
            tag = child.tag
            if tag in (W + "p", W + "del", W + "moveFrom", W + "pPr", MC_FALLBACK):
                continue
            if tag == W + "t":
                out.append(child.text or "")
            elif tag in (W + "tab", W + "br", W + "cr"):
                out.append(" ")
            elif tag == W + "noBreakHyphen":
                out.append("-")
            else:
                walk(child)

    walk(p)
    return "".join(out)


def _iter_paras(root):
    for child in root:
        if child.tag in (MC_FALLBACK, W + "del", W + "moveFrom"):
            continue
        if child.tag == W + "p":
            yield child
        yield from _iter_paras(child)


def _xml(z, part, name):
    """讀 docx 裡的一個 XML。標準函式庫的解析器不防實體展開，Word 的檔案也不會有 DTD，看到就不讀。"""
    if z.getinfo(part).file_size > MAX_XML:
        raise ReadError(f"{name} 解壓後太大，不讀")
    data = z.read(part)
    if b"<!DOCTYPE" in data.replace(b"\0", b""):
        raise ReadError(f"{name} 含有 DTD，不是一般的 Word 檔，不讀")
    return ET.fromstring(data)


def _docx_lines(raw, name):
    try:
        z = zipfile.ZipFile(io.BytesIO(raw))
        names = set(z.namelist())
        if "word/document.xml" not in names:
            raise ReadError(f"{name} 不是 Word 的 docx 檔")
        lines = [Line(f"第 {i} 段", _para_text(p), True)
                 for i, p in enumerate(_iter_paras(_xml(z, "word/document.xml", name)), 1)]
        for part, tag, label in (("word/footnotes.xml", "footnote", "註腳"), ("word/endnotes.xml", "endnote", "章節附註")):
            if part not in names:
                continue
            notes = [n for n in _xml(z, part, name).iter(W + tag) if n.get(W + "type") in (None, "normal")]
            for i, note in enumerate(notes, 1):
                lines += [Line(f"{label} {i}", _para_text(p), False) for p in _iter_paras(note)]
        return lines
    except (zipfile.BadZipFile, ET.ParseError, KeyError) as e:
        raise ReadError(f"{name} 打不開：{e}") from e


ALLOWED = (".md", ".txt", ".docx", ".markdown")


def _check_suffix(suffix, path):
    # 腳本在 SKILL.md 裡預先核准、執行不會詢問，所以 .env、金鑰這類沒有副檔名的檔也不讀
    if suffix not in ALLOWED:
        raise ReadError(f"只讀 md、txt、docx，不讀{f' {suffix}' if suffix else '沒有副檔名的檔'}：{path}")


def _check_local(target, path):
    """網路分享與裝置路徑不讀：光是嘗試開啟，Windows 就可能把登入驗證資訊送給對方。"""
    if str(target).replace("\\", "/").startswith(("//", "/??/")):
        raise ReadError(f"不讀網路分享或裝置路徑，請把稿件存到本機再給路徑：{path}")


def _absolute(path):
    # Windows 開檔時本來就先消掉「..」；macOS 與 Linux 是先跟著捷徑走，先消掉會讀到別的檔
    return Path(os.path.abspath(path) if os.name == "nt" else os.path.join(os.getcwd(), path))


def _resolve(path):
    """檢查路徑並跟著捷徑（symlink）走到真正的檔案。每一步先檢查目標再碰檔案，所以不用 Path.resolve()。"""
    _check_local(path, path)
    _check_suffix(Path(path).suffix.lower(), path)
    cur = _absolute(path)
    for _ in range(40):
        link = next((q for q in [*reversed(cur.parents), cur] if os.path.islink(q)), None)
        if link is None:
            _check_suffix(cur.suffix.lower(), path)
            return cur
        target = os.readlink(link)
        if re.match(r"\\\\[?]\\[A-Za-z]:", target):  # Windows 的絕對路徑捷徑讀出來會帶這個開頭
            target = target[4:]
        _check_local(target, path)
        cur = _absolute(os.path.join(link.parent, target, cur.relative_to(link)))
    raise ReadError(f"捷徑繞太多層，不讀：{path}")


def read_lines(path):
    """讀 md、txt、docx；path 是 - 時從標準輸入讀純文字。"""
    if path == "-":
        return _plain_lines(_decode(sys.stdin.buffer.read(), "標準輸入"))
    try:
        p = _resolve(path)
        raw = p.read_bytes()
    except OSError as e:
        raise ReadError(f"讀不到檔案：{path}（{e.strerror}）") from e
    return _docx_lines(raw, p.name) if p.suffix.lower() == ".docx" else _plain_lines(_decode(raw, p.name))


REF_HEAD = re.compile(
    r"^(?:第?[一二三四五六七八九十壹貳參肆伍陸柒捌玖拾\d]+[章節、.．]?\s*)?"
    r"(?:(?:主要|中文|英文|外文|西文|中英文)\s*)?(?:參\s*考\s*文\s*獻|參考書目|參考資料|引用文獻|引用書目|references?(?:\s+list)?|bibliography|works cited)"
    r"(?:\s*[（(/／]?\s*(?:references?|bibliography|參考文獻|中文|英文|外文|西文)(?:部分)?\s*[）)]?)?$", re.I)
# 清單裡的一筆：年份括號後面緊接句點。內文段落的引用很少這樣寫，用來分辨哪一節真的是清單
ENTRY_LIKE = re.compile(r"[（(]\s*(?:民國?\s*\d{2,3}|(?:1[5-9]|20)\d\d|n\.d\.|無日期)[^（）()]{0,20}[）)]\s*[.。]")
REF_END = re.compile(r"^(?:第?[一二三四五六七八九十壹貳參肆伍陸柒捌玖拾\d]+[章節、.．]\s*)?(?:附錄|附件|appendix|appendices|作者簡介|個人簡歷|簡歷|自傳|致謝|誌謝)", re.I)
MD_HEAD = re.compile(r"^\s{0,3}#{1,6}\s")


def bare(text):
    """去掉 Markdown 的標題、粗體、引用、清單符號，方便比對標題與圖表名稱。"""
    return re.sub(r"[*_`#]+", "", re.sub(r"^[\s>#*\-+!\[]+", "", text)).strip(" 　:：\t]")


def reference_range(lines):
    """參考文獻一節在 lines 裡的範圍 (標題的下一行, 結尾)。找不到回傳 None。

    標題要整行相符，目錄裡帶頁碼的那一行不算。有好幾個時取最後一個底下真的有文獻的；
    中文、英文各立一個標題而且相連，就合成一節。
    """
    heads = [i for i, ln in enumerate(lines) if ln.body and REF_HEAD.match(bare(ln.text))]
    if not heads:
        return None
    sections = []
    for h, after in zip(heads, heads[1:] + [len(lines)]):
        end = h + 1
        while end < after and lines[end].body:
            t = bare(lines[end].text)
            if len(t) <= 40 and REF_END.match(t):
                break
            end += 1
        filled = [ln for ln in lines[h + 1:end] if ln.text.strip()]
        sections.append((h + 1, end, sum(bool(ENTRY_LIKE.search(ln.text)) for ln in filled), len(filled)))
    last = max((i for i, s in enumerate(sections) if s[2]), default=len(sections) - 1)
    start, end = sections[last][:2]
    while last and sections[last - 1][1] == start - 1 and sections[last - 1][2] * 4 >= max(sections[last - 1][3], 1):
        last -= 1
        start = sections[last][0]
    return start, end
