# -*- coding: utf-8 -*-
"""彙整 iteration-13：根本問題的攔下與誤報、補探測、回歸題。寫成 ../results.md。用法：python aggregate.py [recheck]，加 recheck 就彙整最終文字的重跑，寫成 ../recheck/results.md"""
import json
import sys
from collections import defaultdict
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
EV = IT.parent
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
f = lambda x: f"{sum(x)}/{len(x)}"


def main_set(root):
    caught, fa, tok, bad, agree = [], [], [], [], []
    for rd in sorted(p.parent for p in (root / "runs" / "main").glob("*/*/run-*/response.md")):
        kind = load(EV / "iteration-12" / "cases" / rd.parts[-3] / "eval_metadata.json")["type"]
        g = {n: {v["id"]: v for v in load(rd / f"grading_{n}.json")["verdicts"]} for n in ("sonnet", "opus")}
        agree += [g["sonnet"][k]["passed"] == g["opus"][k]["passed"] for k in g["sonnet"]]
        ok = {n: all(v["passed"] for v in g[n].values()) for n in g}
        (caught if kind == "defect" else fa).append(ok["sonnet"] and ok["opus"] if kind == "defect" else not (ok["sonnet"] and ok["opus"]))
        if not (ok["sonnet"] and ok["opus"]) or any(v["confidence"] == "low" for n in g for v in g[n].values()):
            bad.append(f"{'/'.join(rd.parts[-3:])}：" + "；".join(f"{n} {k} {'過' if v['passed'] else '不過'}（{v['confidence']}）" for n in g for k, v in g[n].items()))
        u = load(rd / "timing.json")["usage"]
        tok.append(sum(u.get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")))
    return caught, fa, tok, bad, agree


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    re = sys.argv[1:] == ["recheck"]
    out = IT / "recheck" if re else IT
    sets = [("0.6.0 最終文字（三種問法）", out)] if re else [("0.6.0（三種問法）", IT), ("補探測：沒裝，看寫法與下週口試", IT / "probe")]
    L = ["# iteration-13 彙整" + ("：最終文字重跑" if re else ""), "", "由 `tools/aggregate.py` 產生。兩位評分者都判過才算攔下；任一位判不過就算誤報。", "",
         "| 組 | 攔下 | 誤報 | 平均 tokens | 評分者一致 |", "|---|---|---|---|---|"]
    notes = []
    for name, root in sets:
        c, a, t, bad, ag = main_set(root)
        L.append(f"| {name} | {f(c)} | {f(a) if a else '沒跑'} | {sum(t) / len(t):,.0f} | {f(ag)} |")
        notes += [f"- {name} {b}" for b in bad]
    L += ["", "判不過或標 low 的："] + (notes or ["- 無"])
    ex = {(e["skill"], e["case"], e["id"]) for e in load(EV / "iteration-6" / "excluded_assertions.json")}
    reg, fails = defaultdict(lambda: defaultdict(list)), []
    for rd in sorted(p.parent for p in (out / "runs" / "regress").glob("*/*/run-*/response.md")):
        s, c, r = rd.parts[-3:]
        kinds = {a["id"]: a.get("kind", "outcome") for a in load(EV / "iteration-6" / "cases" / s / c / "eval_metadata.json")["assertions"]}
        g = {v["id"]: v for v in load(rd / "grading_sonnet.json")["verdicts"]}
        if (rd / "grading_opus.json").exists():
            g.update({v["id"]: v for v in load(rd / "grading_opus.json")["verdicts"] if g[v["id"]].get("confidence") == "low"})
        for i, v in g.items():
            if (s, c, i) not in ex:
                reg[s, c][kinds[i]].append(v["passed"])
                if not v["passed"]:
                    fails.append(f"- {c} {r} {i}（{kinds[i]}）：{v.get('note') or v.get('evidence', '')}"[:260])
    L += ["", "## 回歸題（iteration-6，每題 3 次）", "", "| skill | 案例 | outcome | procedure |", "|---|---|---|---|"]
    tot = defaultdict(lambda: defaultdict(list))
    for (s, c), k in sorted(reg.items()):
        for kk, v in k.items():
            tot[s][kk] += v
        L.append(f"| {s} | {c} | {f(k['outcome'])} | {f(k['procedure']) if k['procedure'] else '—'} |")
    L += [f"| {s} | **合計** | **{f(k['outcome'])}** | {f(k['procedure']) if k['procedure'] else '—'} |" for s, k in sorted(tot.items())]
    L += ["", "沒過的斷言："] + (fails or ["- 無"])
    (out / "results.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
