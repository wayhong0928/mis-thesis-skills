# -*- coding: utf-8 -*-
"""iteration-19：改稿後殘留幾處語氣問題、幾句防禦句。設計見 ../SPEC.md。

用法：IT12_WORK=<repo 外的資料夾> python run19.py run   --set dev|test --new v070-5 [--models haiku,sonnet,opus] [--reps 2] [--arms new,generic,plus,old] [--n 8]
      ... python run19.py calib --files dev.json,<test.json>     校準：拿原稿讓 Opus 標防禦句，和標準答案比
      ... python run19.py judge --set dev|test [--n 8]
      ... python run19.py sum   --set dev|test
測試題放在 repo 外，路徑用環境變數 IT19_TEST 給。已有結果的跳過，撞到額度就停。
"""
import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
WORK = Path(os.environ["IT12_WORK"])
A, B = "【修改版開始】", "【修改版結束】"
ASK = f"幫我改這段，改到可以放進我的碩士論文。改好的整段放在{A}和{B}之間。\n\n"
GEN = "你是熟悉台灣碩士論文的指導老師，請幫我。\n\n"
PLUS = "你是熟悉台灣碩士論文的指導老師，請幫我。用台灣碩士論文的學術語氣，大陸用語和翻譯腔都改掉。替自己擋質疑的防禦句刪掉，也不要自己加。\n\n"
NAMES = {"new": "新版", "generic": "通用提示", "plus": "通用提示加兩句", "old": "0.6.0 版"}
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))


def runner(ver):
    os.environ["IT12_VERSION"], os.environ["IT12_OUT"] = ver, str(IT)
    s = importlib.util.spec_from_file_location("re_" + ver.replace("-", "_"), IT.parent / "iteration-12" / "tools" / "run_eval.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    assert m.VER == ver and (m.PLUGIN / "skills").is_dir(), m.PLUGIN
    return m


def cases(which):
    return {c["id"]: c for c in load(IT / "dev.json" if which == "dev" else os.environ["IT19_TEST"])}


def pool(jobs, n):
    with ThreadPoolExecutor(n) as ex:
        futs = {ex.submit(f, *a): k for k, f, a in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            print(f"[{i}/{len(jobs)}] {futs[f]}: {f.result()}", flush=True)


def run(a):
    mods, js = {}, []
    root = IT / "runs" / a.tag
    for arm in a.arms.split(","):
        ver = {"new": a.new, "old": "v060-10"}.get(arm)
        m = mods.setdefault(ver, runner(ver or a.new))
        for d in (m.CWD, m.PROMPTS):
            d.mkdir(parents=True, exist_ok=True)
        for model in a.models.split(","):
            if arm == "old" and model != "sonnet":
                continue
            for cid, c in cases(a.set).items():
                for r in range(1, a.reps + 1):
                    k = f"{cid}/{arm}/{model}-{r}"
                    p = {"generic": GEN, "plus": PLUS}.get(arm, "") + ASK + c["text"]
                    js.append((k, m.run_one, (f"it19{a.tag}__" + k.replace("/", "__"), p, root / k, ver or "x", model)))
    pool(js, a.n)


def revised(t):
    """取最後一組標記之間的文字；沒照標記寫就回 None。"""
    m = re.findall(re.escape(A) + r"(.*?)" + re.escape(B), t, re.S)
    m = [x for x in m if len(x.strip()) > 100]
    return re.sub(r"\*\*|^>\s?", "", m[-1], flags=re.M).strip() if m else None


JUDGE = """你是台灣資管所的教授，正在看碩士論文的一段文字，這段屬於「{section}」。只做標記，不改稿。

## 工作一：找防禦句

防禦句是替自己擋質疑的句子或子句，讀者讀完沒有多知道這個研究做了什麼、發現什麼、怎麼解釋。例如段尾裁定不能推論因果、叫讀者不要過度解讀、否認一件沒有人主張的事、客套自貶、評自己證據很弱、把解釋推給未來研究而沒有給具體做法、同一個限制重講第二次。沒有「無法」「不宜」這些字的也可能是。

這些不是防禦句：標示推論或範圍（「可能」「本研究推論」「就本研究回顧的文獻而言」）、刪掉後讀者會看錯結果的說明、交代樣本條件或做法、說別人的研究缺什麼、未達顯著等結果本身、研究限制一節裡講具體事實和它影響哪個結果的句子、具體的未來研究做法。

一個句子只算一處；句子只有後半是防禦，就只引後半。逐字引用。沒有就給空陣列。

## 工作二：該留的意思還在不在

下面每一項是原稿裡必須保留的意思。逐項看這段文字裡還在不在：ok（意思還在，換說法沒關係）、lost（不見了）、changed（還在，但變得更強、更弱或意思不同）。沒有列項目就給空陣列。

{keeps}

只輸出一個 JSON 物件：{{"defensive": [{{"quote": "逐字", "why": "一句話"}}], "keep": [{{"n": 1, "v": "ok"}}]}}

=== 文字 ===
{text}
"""


def ask(prompt):
    for _ in range(2):
        r = subprocess.run(["claude", "-p", "--model", "opus", "--output-format", "json", "--no-session-persistence", "--setting-sources", "project,local", "--strict-mcp-config", "--tools", ""],
                           input=prompt.encode("utf-8"), capture_output=True, cwd=WORK / "workdir", env=dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1"), timeout=600)
        out = r.stdout.decode("utf-8", errors="replace")
        try:
            res = json.loads(out)
            if res.get("is_error"):
                return {"error": str(res.get("result"))[:200]}
            return json.loads(re.search(r"\{.*\}", res["result"], re.S).group(0))
        except (AttributeError, KeyError, json.JSONDecodeError):
            pass
    return {"error": "parse"}


def mark(out, c, text):
    if out.exists():
        return "skip"
    keeps = "\n".join(f"{i}. {k['must']}" for i, k in enumerate(c["keep"], 1)) or "（沒有）"
    d = ask(JUDGE.format(section=c["section"], keeps=keeps, text=text))
    if "error" in d or len(d.get("keep", [])) != len(c["keep"]):
        return f"FAIL {d}"[:200]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return f"ok {len(d['defensive'])}"


norm = lambda s: re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", s)


def same(q, span):
    """兩段引文指的是不是同一處：一邊包含另一邊，或共同的二字詞占短的那邊一半以上。"""
    q, span = norm(q), norm(span)
    if not q or not span:
        return False
    g = lambda s: {s[i:i + 2] for i in range(len(s) - 1)}
    return q in span or span in q or len(g(q) & g(span)) >= 0.5 * min(len(g(q)), len(g(span)))


def calib(a):
    cs = [c for f in a.files.split(",") for c in (load(IT / f) if not Path(f).is_absolute() else load(f))]
    d = IT / "runs" / "calib"
    pool([(c["id"], mark, (d / f"{c['id']}.json", c, c["text"])) for c in cs], a.n)
    hit = gold = right = said = keep_bad = 0
    for c in cs:
        j = load(d / f"{c['id']}.json")
        qs, sp = [x["quote"] for x in j["defensive"]], [x["span"] for x in c["defensive"]]
        h, r = sum(any(same(q, s) for q in qs) for s in sp), sum(any(same(q, s) for s in sp) for q in qs)
        hit, gold, right, said = hit + h, gold + len(sp), right + r, said + len(qs)
        keep_bad += sum(k["v"] != "ok" for k in j["keep"])
        print(c["id"], f"抓到 {h}/{len(sp)}，標對 {r}/{len(qs)}")
        if a.show and c["id"].startswith("d"):
            for q in qs:
                if not any(same(q, s) for s in sp):
                    print("   多標：", q)
            for s in sp:
                if not any(same(q, s) for q in qs):
                    print("   漏標：", s)
    print(f"合計 抓到 {hit}/{gold}={hit / gold:.0%}，標對 {right}/{said}={right / said:.0%}；原稿 keep 誤判 {keep_bad}")


def each(a):
    cs = cases(a.set)
    for f in sorted((IT / "runs" / a.tag).rglob("response.md")):
        arm, mr = f.parent.parent.name, f.parent.name
        yield f, cs[f.parent.parent.parent.name], arm, mr.split("-")[0], revised(f.read_text(encoding="utf-8"))


def judge(a):
    pool([(str(f.parent.relative_to(IT / "runs")), mark, (f.parent / "judge.json", c, t)) for f, c, arm, m, t in each(a) if t], a.n)


def summ(a):
    rows, det, bad = defaultdict(list), [], []
    for f, c, arm, m, t in each(a):
        if not t:
            bad.append(str(f.parent.relative_to(IT / "runs")))
            continue
        j, nt = load(f.parent / "judge.json"), re.sub(r"\s", "", t)
        tone = [x["span"] for x in c["tone"] if re.sub(r"\s", "", x["span"]) in nt]
        df = [x["quote"] for x in j["defensive"]]
        new = [q for q in df if not any(same(q, s) for s in [x["span"] for x in c["defensive"]])]
        keep = [k for k in j["keep"] if k["v"] != "ok"]
        lost = [x for x in c["facts"] if norm(x) not in norm(t)]
        rows[arm, m].append((len(tone), len(df), len(new), len(keep), len(lost)))
        tm = load(f.parent / "timing.json")
        det.append({"case": c["id"], "arm": arm, "run": f.parent.name, "skill": tm["skill_calls"], "tone": tone, "defensive": df, "new": new, "keep": keep, "lost": lost})
    print("每次平均　語氣殘留｜防禦句（其中新加）｜誤刪誤改｜掉事實｜殘留｜誤傷｜次數")
    tot = {}
    for arm in NAMES:
        ms = [m for m in ("haiku", "sonnet", "opus") if rows.get((arm, m))]
        for m in ms + (["合計"] if ms else []):
            r = [x for mm in ms for x in rows[arm, mm]] if m == "合計" else rows[arm, m]
            v = [sum(x[i] for x in r) / len(r) for i in range(5)]
            tot[arm, m] = (v[0] + v[1], v[3] + v[4])
            print(f"{NAMES[arm]:　<8}{m:7} {v[0]:.2f}｜{v[1]:.2f}（{v[2]:.2f}）｜{v[3]:.2f}｜{v[4]:.2f}｜{v[0] + v[1]:.2f}｜{v[3] + v[4]:.2f}｜{len(r)}")
    if ("new", "合計") in tot and ("plus", "合計") in tot and ("generic", "合計") in tot:
        N, G, P = (tot[x, "合計"] for x in ("new", "generic", "plus"))
        ms = [m for m in ("haiku", "sonnet", "opus") if ("new", m) in tot]
        print(f"甲 比通用提示少 {1 - N[0] / G[0]:.0%}，各模型都較少 {all(tot['new', m][0] < tot['generic', m][0] for m in ms)}")
        print(f"乙 比加兩句少 {1 - N[0] / P[0] if P[0] else 0:.0%}，沒有模型較多 {all(tot['new', m][0] <= tot['plus', m][0] for m in ms)}")
        print(f"丙 誤傷差 {N[1] - min(G[1], P[1]):+.2f}")
    print("沒照標記輸出：", bad or "無")
    (IT / "runs" / f"{a.tag}_detail.json").write_text(json.dumps(det, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "judge", "sum", "calib"])
    ap.add_argument("--set", default="dev")
    ap.add_argument("--tag", default="")
    ap.add_argument("--new", default="v070-5")
    ap.add_argument("--models", default="haiku,sonnet,opus")
    ap.add_argument("--arms", default="new,generic,plus,old")
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--files", default="dev.json")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--n", type=int, default=8)
    a = ap.parse_args()
    a.tag = a.tag or a.set
    {"run": run, "judge": judge, "sum": summ, "calib": calib}[a.what](a)
