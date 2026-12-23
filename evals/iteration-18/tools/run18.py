# -*- coding: utf-8 -*-
"""iteration-18：融合版對通用提示，三段各 5 題。設計見 ../SPEC.md。沿用 iteration-17 的執行與出頁方式。

用法：IT12_WORK=<repo 外的資料夾> python run18.py run --stage direction|question|writing [--n 5] | blind | score --answers "1左 2右 ..."
工具組讀 IT12_WORK/wt/v070-4。已有結果的跳過，撞到額度就停。
"""
import argparse
import html
import json
import random
import re
import sys
import types
from collections import Counter
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
T17 = IT.parent / "iteration-17" / "tools"
STAGES = {"direction": "找方向", "question": "檢查題目", "writing": "檢查寫作"}


def load17():
    f = T17 / "run17.py"
    src = f.read_text(encoding="utf-8")
    assert src.count('VER = "v070-2"') == 1
    m = types.ModuleType("run17")
    m.__file__ = str(f)
    sys.modules["run17"] = m
    exec(compile(src.replace('VER = "v070-2"', 'VER = "v070-4"'), str(f), "exec"), m.__dict__)
    m.S = {s["id"]: s for s in m.load(IT / "students.json")}
    m.RUNS = IT / "runs"
    assert m.re12.VER == "v070-4" and "v070-4" in str(m.re12.PLUGIN)
    return m


R = load17()
sys.path.insert(0, str(T17))
import report17 as P  # noqa: E402


def pairs():
    rnd, out = random.Random("it18-blind"), []
    for st in STAGES:
        ids = list(R.S)
        rnd.shuffle(ids)
        lefts = ["tool", "tool", "generic", "generic", rnd.choice(["tool", "generic"])]
        rnd.shuffle(lefts)
        out += [{"stage": st, "sid": i, "left": l, "right": "generic" if l == "tool" else "tool"} for i, l in zip(ids, lefts)]
    return out


def blind():
    ps, cards = pairs(), []
    for n, p in enumerate(ps, 1):
        st, s = p["stage"], R.S[p["sid"]][p["stage"]]
        who = f"<p>學生一開口說：{html.escape(s['open'])}</p><p>他的背景，AI 一開始看不到：{html.escape('；'.join(s['facts']))}</p>" if st == "direction" else P.md(s["prompt"])
        cards.append(f'<section data-n="{n}"><h2>第 {n} 組，共 {len(ps)} 組：{STAGES[st]}</h2><div class="who">{who}</div><div class="two"><article><h3>左</h3>{P.side2(st, p["sid"], p["left"])}</article><article><h3>右</h3>{P.side2(st, p["sid"], p["right"])}</article></div></section>')
    d = IT / "blind"
    d.mkdir(exist_ok=True)
    (d / "key.json").write_text(json.dumps(ps, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    t = (T17 / "blind2.html").read_text(encoding="utf-8").replace("it17-blind2", "it18-blind").replace("盲選第二輪", "盲選融合版").replace("<!--CARDS-->", "\n".join(cards))
    (d / "盲選融合版.html").write_text(t, encoding="utf-8", newline="\n")
    print(len(ps), "組已寫出")


def score(answers):
    ps = R.load(IT / "blind" / "key.json")
    got = dict(re.findall(r"(?:^|\s)(\d+)\s*(左|右|差不多)", answers))
    assert len(got) == len(ps), got
    c = {st: Counter() for st in STAGES}
    for n, p in enumerate(ps, 1):
        u = {"左": p["left"], "右": p["right"], "差不多": "tie"}[got[str(n)]]
        c[p["stage"]][u] += 1
        k = R.S[p["sid"]][p["stage"]]
        print(f"第{n}組 {STAGES[p['stage']]}（{k.get('kind') or k['start']}）：{({'tool': '融合版', 'generic': '通用提示', 'tie': '差不多'})[u]}")
    for st, x in c.items():
        print(f"{STAGES[st]}：融合版 {x['tool']}、差不多 {x['tie']}、通用提示 {x['generic']}　{'過' if x['tool'] >= 4 else '沒過'}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["run", "blind", "score"])
    ap.add_argument("--stage", default="direction")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--answers", default="")
    a = ap.parse_args()
    if a.what == "run":
        for d in (R.re12.CWD, R.re12.PROMPTS):
            d.mkdir(parents=True, exist_ok=True)
        st = a.stage
        R.pool(R.talk if st == "direction" else (lambda m, i: R.re12.run_one(f"it18__{st}__{i}__{m}", R.wrap(m, st, R.S[i][st]["prompt"]), R.RUNS / st / i / m, R.VER if m == "tool" else "x", "sonnet")),
               [(m, i) for i in R.S for m in ("tool", "generic")], a.n)
    elif a.what == "blind":
        blind()
    else:
        score(a.answers)
