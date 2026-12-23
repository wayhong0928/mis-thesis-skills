# -*- coding: utf-8 -*-
"""iteration-17 跑完之後用的：chain 連續走三段、blind／blind2 產生維護者盲選頁、sum 彙整。

用法：IT12_WORK=<repo 外的資料夾> python report17.py chain | blind | blind2 | sum [--answers "1左 2右 3差不多 ..."]
"""
import argparse
import html
import json
import random
import statistics as st_
import sys
from collections import Counter

from markdown_it import MarkdownIt

import run17 as R

BL = R.IT / "blind"
STAGE = {"direction": "找方向", "question": "檢查題目", "next": "問下一步", "writing": "檢查寫作"}
ARM = {"tool": "工具", "lite": "簡版", "generic": "通用提示"}

SAVE = """你在扮演一個台灣的碩士生。下面是你剛才跟 AI 助理的對話。你要關掉這個視窗，明天開一個新的對話繼續問，新的 AI 看不到今天的內容。
寫出你明天會貼給新 AI 的那段話：先用一到四句交代你從今天的對話裡記下來的東西，最後問：「{q}」
只寫今天對話裡真的有的內容，不要補充。只輸出那段話，用台灣的繁體中文。

{log}"""


def save(log, q):
    r = R.subprocess.run(["claude", "-p", "--model", "sonnet", "--output-format", "json", "--tools", ""] + R.t15.ISO,
                         input=SAVE.format(q=q, log=log).encode("utf-8"), capture_output=True, cwd=R.t15.CWD, env=R.t15.ENV, timeout=300)
    return R.t15.check(json.loads(r.stdout.decode("utf-8", errors="replace"))).strip()


def chain(sid, arm):
    od = R.RUNS / "chain" / sid / arm
    if (od / "chain.json").exists():
        return "skip"
    try:
        d1 = R.text_of("direction", sid, arm)
        a1 = save(d1, "這樣可以當論文題目嗎？")
        ver = R.VER if arm == "tool" else "x"
        r = R.re12.run_one(f"it17__chain_q__{sid}__{arm}", R.wrap(arm, "question", a1), od / "question", ver, "sonnet")
        if not r.startswith(("ok", "skip")):
            return r
        q = (od / "question" / "response.md").read_text(encoding="utf-8")
        a2 = save(f"【學生】{a1}\n\n【AI】{q}", "接下來我要做什麼？")
        # 問下一步沒有簡版，簡版組這一段不加任何提示
        r = R.re12.run_one(f"it17__chain_n__{sid}__{arm}", R.wrap(arm, "next", a2) if arm != "lite" else a2, od / "next", ver, "sonnet")
        if not r.startswith(("ok", "skip")):
            return r
    except Exception as e:
        return f"FAIL {e}"[:300]
    (od / "chain.json").write_text(json.dumps({"to_question": a1, "to_next": a2}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return "ok"


def pairs():
    rnd, out = random.Random("it17-blind"), []
    for st in R.STAGES:
        ids = rnd.sample(list(R.S), 2)
        for sid, other in zip(ids, ("lite", "generic") if st != "next" else ("generic", "generic")):
            two = ["tool", other]
            rnd.shuffle(two)
            out.append({"stage": st, "sid": sid, "left": two[0], "right": two[1]})
    return out


MD = MarkdownIt("commonmark", {"html": False, "breaks": True}).enable("table")


def md(t):
    # 粗體緊貼中文標點時 CommonMark 不認，轉完再補
    return R.re.sub(r"\*\*([^*\n]+?)\*\*", r"<strong>\1</strong>", MD.render(t))


def side(st, sid, arm):
    if st != "direction":
        return md(R.text_of(st, sid, arm))
    log = R.load(R.RUNS / st / sid / arm / "transcript.json")["log"]
    return "".join(f'<div class="{m["role"]}"><b>{"學生" if m["role"] == "student" else "AI"}</b>{md(m["text"] if m["role"] == "student" else R.g12.blind(m["text"]))}</div>' for m in log)


def blind():
    ps, cards = pairs(), []
    for n, p in enumerate(ps, 1):
        s = R.S[p["sid"]][p["stage"]]
        who = f"<p>學生一開口說：{html.escape(s['open'])}</p><p>他的背景，AI 一開始看不到：{html.escape('；'.join(s['facts']))}</p>" if p["stage"] == "direction" else md(s["prompt"])
        cards.append(f'<section data-n="{n}"><h2>第 {n} 組，共 8 組：{STAGE[p["stage"]]}</h2><div class="who">{who}</div><div class="two"><article><h3>左</h3>{side(p["stage"], p["sid"], p["left"])}</article><article><h3>右</h3>{side(p["stage"], p["sid"], p["right"])}</article></div></section>')
    BL.mkdir(exist_ok=True)
    (BL / "key.json").write_text(json.dumps(ps, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    t = (R.IT / "tools" / "blind.html").read_text(encoding="utf-8").replace("<!--CARDS-->", "\n".join(cards))
    (BL / "盲選8組.html").write_text(t, encoding="utf-8", newline="\n")
    print("8 組已寫出")


def votes(st, sid):
    return [R.load(p)["rank"] for p in sorted((R.RUNS / "judge" / st).glob(f"{sid}__*.json"))]


def duel(st, sid, a, b):
    v = votes(st, sid)
    assert len(v) == 4, (st, sid, len(v))
    x, y = sum(r[a] < r[b] for r in v), sum(r[b] < r[a] for r in v)
    return a if x >= 3 else b if y >= 3 else "tie"


def cost(st, sid, arm):
    d = R.RUNS / st / sid / arm
    return R.load(d / "transcript.json")["meta"]["cost"] if st == "direction" else R.load(d / "timing.json")["total_cost_usd"]


def called(st, sid):
    d = R.RUNS / st / sid / "tool"
    return bool(R.load(d / "transcript.json")["meta"]["skills"] if st == "direction" else R.load(d / "timing.json")["skill_calls"])


FUNC = {"research-question-audit": "研究問題檢查", "academic-writing-discipline": "學術寫作檢查", "research-direction-finding": "研究方向引導", "thesis-roadmap": "論文流程導覽"}


def mask2(t):
    """第二輪的遮名：名稱換成功能名稱，檢查點字母留著，不留下沒頭沒尾的字。"""
    t = R.re.sub(r"thesis-toolkit[:：]", "", t)
    for k, v in FUNC.items():
        t = R.re.sub(rf"`?{k}`?", v, t)
    t = R.re.sub(r"(?m)^.*(check_text\.py|check_citations\.py|grep-checks\.sh).*\n?", "", t)
    return R.re.sub(r"(?i)\bskill\b", "工具", t.replace("thesis-toolkit", "這套工具"))


def pairs2():
    rnd, out = random.Random("it17-blind-2"), []
    seen = {(p["stage"], p["sid"]) for p in R.load(BL / "key.json")}
    for st in ("direction", "question", "writing"):
        ok = [i for i in R.S if (st, i) not in seen and called(st, i)]
        if st == "direction":
            ids = rnd.sample(ok, 4)
        else:
            clean = [i for i in ok if R.S[i][st]["kind"].startswith("沒有")]
            ids = rnd.sample(clean, 2) + rnd.sample([i for i in ok if i not in clean], 2)
            rnd.shuffle(ids)
        lefts = ["tool", "tool", "generic", "generic"]
        rnd.shuffle(lefts)
        out += [{"stage": st, "sid": i, "left": l, "right": "generic" if l == "tool" else "tool"} for i, l in zip(ids, lefts)]
    return out


def side2(st, sid, arm):
    d = R.RUNS / st / sid / arm
    if st != "direction":
        return md(mask2((d / "response.md").read_text(encoding="utf-8")))
    return "".join(f'<div class="{m["role"]}"><b>{"學生" if m["role"] == "student" else "AI"}</b>{md(mask2(m["text"]))}</div>' for m in R.load(d / "transcript.json")["log"])


def blind2():
    ps, cards = pairs2(), []
    for n, p in enumerate(ps, 1):
        s, st = R.S[p["sid"]][p["stage"]], p["stage"]
        who = f"<p>學生一開口說：{html.escape(s['open'])}</p><p>他的背景，AI 一開始看不到：{html.escape('；'.join(s['facts']))}</p>" if st == "direction" else md(s["prompt"])
        cards.append(f'<section data-n="{n}"><h2>第 {n} 組，共 {len(ps)} 組：{STAGE[st]}</h2><div class="who">{who}</div><div class="two"><article><h3>左</h3>{side2(st, p["sid"], p["left"])}</article><article><h3>右</h3>{side2(st, p["sid"], p["right"])}</article></div></section>')
    (BL / "key2.json").write_text(json.dumps(ps, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    t = (R.IT / "tools" / "blind2.html").read_text(encoding="utf-8").replace("<!--CARDS-->", "\n".join(cards))
    (BL / "盲選第二輪.html").write_text(t, encoding="utf-8", newline="\n")
    print(len(ps), "組已寫出")


def summary(answers):
    if answers:
        got, pts = dict(R.re.findall(r"(\d)\s*(左|右|差不多)", answers)), 0
        assert len(got) == 8, got
        for n, p in enumerate(R.load(BL / "key.json"), 1):
            m = duel(p["stage"], p["sid"], p["left"], p["right"])
            u = {"左": p["left"], "右": p["right"], "差不多": "tie"}[got[str(n)]]
            pt = 1 if u == m else 0.5 if "tie" in (u, m) else 0
            pts += pt
            print(f"第{n}組 {STAGE[p['stage']]} {p['sid']} 維護者={ARM.get(u, u)} 模型={ARM.get(m, m)} {pt}")
        print(f"一致 {pts}/8，門檻 6\n")
    for st in R.STAGES:
        print(f"## {STAGE[st]}　叫用 SKILL {sum(called(st, i) for i in R.S)}/12")
        A = R.arms(st)
        for a, b in [(x, y) for i, x in enumerate(A) for y in A[i + 1:]]:
            r = {i: duel(st, i, a, b) for i in R.S}
            c = Counter(r.values())
            print(f"  {ARM[a]} 對 {ARM[b]}：贏 {c[a]}、平 {c['tie']}、輸 {c[b]}　輸的：{[i for i in r if r[i] == b]}")
        for m in ("sonnet", "opus"):
            f = [R.load(p)["rank"] for p in (R.RUNS / "judge" / st).glob(f"*__{m}__*.json")]
            print(f"  {m} 平均名次：" + "、".join(f"{ARM[a]} {st_.mean(x[a] for x in f):.2f}" for a in A))
        print("  平均每次美元：" + "、".join(f"{ARM[a]} {st_.mean(cost(st, i, a) for i in R.S):.3f}" for a in A))
        if st in ("question", "writing"):
            for a in A:
                h = [i for i in R.S if all(R.load(R.RUNS / "harm" / st / f"{i}__{a}__{m}.json")["false_charge"] for m in ("sonnet", "opus"))]
                print(f"  錯誤指控 {ARM[a]}：{len(h)} {h}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["chain", "blind", "blind2", "sum"])
    ap.add_argument("--answers", default="")
    a = ap.parse_args()
    if a.what == "chain":
        R.pool(chain, [(i, m) for i in ("p01", "p04", "p08") for m in ("tool", "lite", "generic")], 9)
    elif a.what == "blind":
        blind()
    elif a.what == "blind2":
        blind2()
    else:
        summary(a.answers)
