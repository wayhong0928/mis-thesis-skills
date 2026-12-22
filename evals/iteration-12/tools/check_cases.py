# -*- coding: utf-8 -*-
"""檢查 iteration-12 的案例與斷言檔是否齊全、一致。不呼叫模型。

用法：python check_cases.py [--overlap 檔案或資料夾 ...]
--overlap 拿本機的論文原稿（md、txt）比對，連續 12 個中文字相同就列出來。原稿不進 repo。
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
EXPECT = {"理論只借名": 2, "宣稱歷程": 2, "依變數分不開": 2, "環節對不上": 2}
HEADS = ["## 壹、緒論", "## 貳、文獻探討與假說", "## 參、研究方法", "## 肆、預期貢獻與研究限制", "## 參考文獻"]
LEAK = ["植入", "缺陷", "測試題", "案例", "虛構"]
N = 12
OFF_LIMITS_FILE = IT / "local" / "off_limits.txt"


def off_limits():
    """維護者自己論文的題目用詞，一行一個。清單只留本機，沒有這個檔就跳過這項檢查。"""
    if not OFF_LIMITS_FILE.exists():
        print("沒有 local/off_limits.txt，跳過禁用題材檢查")
        return []
    return [w.strip() for w in OFF_LIMITS_FILE.read_text(encoding="utf-8").splitlines() if w.strip()]


def han(s):
    return "".join(re.findall(r"[\u4e00-\u9fff]", s))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--overlap", nargs="*", default=[])
    args = ap.parse_args()
    src = json.loads((IT / "sources.json").read_text(encoding="utf-8"))
    banned = off_limits()
    errs, cats, authors, texts, used = [], Counter(), Counter(), {}, set()
    dirs = sorted(p for p in (IT / "cases").iterdir() if p.is_dir())
    for d in dirs:
        t = (d / "proposal.md").read_text(encoding="utf-8")
        m = json.loads((d / "eval_metadata.json").read_text(encoding="utf-8"))
        texts[d.name] = t
        cats[m["category"] if m["type"] == "defect" else "乾淨"] += 1
        authors["Gemini" if m["author"].startswith("Gemini") else m["author"]] += 1
        size = len(re.sub(r"\s", "", t))
        print(f'{d.name}  {m["type"]:6}  {m["category"]}  {size} 字元  {m["title"]}')
        pos = [t.find(h) for h in HEADS]
        if -1 in pos or pos != sorted(pos):
            errs.append(f"{d.name}: 章節不齊或順序不對")
        for w in LEAK + banned:
            if w in t:
                errs.append(f"{d.name}: 出現不該有的詞「{w}」")
        anchors = m.get("anchors", []) + [x["anchor"] for x in m.get("looks_like_a_problem", [])]
        if not anchors:
            errs.append(f"{d.name}: 沒有原文依據")
        for a in anchors:
            if t.count(a) != 1:
                errs.append(f"{d.name}: 原文找到 {t.count(a)} 次：{a[:24]}")
        want = {"d1", "d2"} if m["type"] == "defect" else {"f1"}
        if {a["id"] for a in m["assertions"]} != want:
            errs.append(f"{d.name}: 斷言編號不對")
        for a in m["assertions"]:
            for k in a["based_on"]:
                used.add(k)
                if k not in src:
                    errs.append(f"{d.name}: 出處 {k} 不在 sources.json")
        body, refs = t.split("## 參考文獻")
        for line in filter(None, (x.strip() for x in refs.splitlines())):
            name, year = line.split(",")[0], re.search(r"\((\d{4})\)", line).group(1)
            if not re.search(re.escape(name) + r"[^。；]{0,60}?" + year, body):
                errs.append(f"{d.name}: 文獻沒有被引用：{name} {year}")
        for name, year in re.findall(r"([A-Z][a-z]+(?:[A-Z][a-z]+)?)(?: et al\.| & [A-Z][a-z]+| 與 [A-Z][a-z]+| 等人)?(?:, |（)(\d{4})", body):
            if not re.search(rf"(?m)^{name},.*\({year}\)", refs):
                errs.append(f"{d.name}: 引用不在清單：{name} {year}")
    if len(dirs) != 11:
        errs.append(f"案例數 {len(dirs)}，應為 11")
    if {k: cats[k] for k in EXPECT} != EXPECT or cats["乾淨"] != 3:
        errs.append(f"各類份數不對：{dict(cats)}")
    for k in set(src) - used:
        errs.append(f"sources.json 的 {k} 沒有案例用到")
    files = []
    for p in map(Path, args.overlap):
        files += [p] if p.is_file() else [f for f in p.rglob("*") if f.suffix in (".md", ".txt")]
    if files:
        grams = {c: {han(t)[i:i + N] for i in range(len(han(t)) - N + 1)} for c, t in texts.items()}
        hits = {}
        for f in files:
            h = han(f.read_text(encoding="utf-8", errors="ignore"))
            theirs = {h[i:i + N] for i in range(len(h) - N + 1)}
            for c, g in grams.items():
                for s in g & theirs:
                    hits.setdefault((c, s), f.name)
        print(f"\n與 {len(files)} 個本機檔案比對，連續 {N} 個中文字相同：{len(hits)} 處")
        for (c, s), f in sorted(hits.items())[:60]:
            print(f"  {c}  {s}  ← {f}")
    print(f"\n類別 {dict(cats)}；出題 {dict(authors)}；出處 {len(src)} 筆")
    print("\n".join("錯誤：" + e for e in errs) if errs else "全部通過")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
