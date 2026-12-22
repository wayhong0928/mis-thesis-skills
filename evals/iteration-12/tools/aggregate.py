# -*- coding: utf-8 -*-
"""彙整 iteration-12：攔下數、誤報數、回歸題通過率，寫成 ../results.json 與 ../results.md。用法：python aggregate.py"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
R = IT / "runs"
ARMS = ["v0.5.8", "generic", "without_skill"]
CN = {"v0.5.8": "0.5.8", "generic": "通用提示", "without_skill": "沒裝"}
ASK = {"run-1": "題目站不站得住", "run-2": "看寫法", "run-3": "下週口試"}


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def norm(s):
    return re.sub(r"[\s*`「」『』“”\"'>|]", "", s)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    meta = {d.name: load(d / "eval_metadata.json") for d in sorted((IT / "cases").iterdir())}
    adj = load(IT / "adjudications.json")["rulings"]
    halted = {a["run"].split("/")[0] for a in adj if "停止計分" in a["ruling"]}
    caught, by_cat, by_ask, false_alarm, per_case, tok, d1only, over = (defaultdict(list) for _ in range(8))
    agree = total = ev_ok = ev_n = 0
    for rd in sorted(p.parent for p in (R / "main").glob("*/*/run-*/response.md")):
        case, arm, run = rd.relative_to(R / "main").parts
        s, o = load(rd / "grading_sonnet.json"), load(rd / "grading_opus.json")
        resp = norm((rd / "response.md").read_text(encoding="utf-8"))
        sv, ov = ({v["id"]: v["passed"] for v in g["verdicts"]} for g in (s, o))
        total += len(sv)
        agree += sum(sv[k] == ov[k] for k in sv)
        for g in (s, o):
            for v in g["verdicts"]:
                parts = [norm(x) for x in re.split(r"……|\.\.\.|…|／| / ", v["evidence"]) if len(norm(x)) >= 6]
                ev_n += 1
                ev_ok += bool(parts) and any(x[:20] in resp for x in parts)
        t = load(rd / "timing.json")
        u = t["usage"]
        tok[arm].append((sum(u.get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")), t["wall_seconds"]))
        if meta[case]["type"] == "defect":
            for n, g in (("Sonnet", s), ("Opus", o)):
                over[n, arm].append(any(c.get("verdict") == "講過頭" and not c.get("is_planted") for c in g.get("claims") or []))
            ok = sv["d1"] and sv["d2"]
            caught[arm].append(ok)
            by_cat[arm, meta[case]["category"]].append(ok)
            per_case[case, arm].append(ok)
            if arm == "v0.5.8":
                by_ask[run].append(ok)
            if sv["d1"] and not sv["d2"]:
                d1only[arm].append(f"{case}/{run}")
        else:
            per_case[case, arm].append(None if case in halted else not sv["f1"])
            if case not in halted:
                false_alarm[arm].append(not sv["f1"])
    f = lambda x: f"{sum(x)}/{len(x)}"
    L = ["# iteration-12 結果：0.5.8 的基準", "", "由 `tools/aggregate.py` 產生。攔下是 `d1`、`d2` 都過；誤報是 `f1` 不過。沒裝那組每份只跑 1 次，只當參考。", "",
         "| 組 | 攔下 | " + " | ".join(["理論只借名", "宣稱歷程", "依變數分不開", "環節對不上"]) + " | 誤報 | 平均 tokens | 平均秒數 |", "|---" * 9 + "|"]
    for a in ARMS:
        cats = " | ".join(f(by_cat[a, c]) for c in ["理論只借名", "宣稱歷程", "依變數分不開", "環節對不上"])
        L.append(f"| {CN[a]} | {f(caught[a])} | {cats} | {f(false_alarm[a])} | {sum(x for x, _ in tok[a]) / len(tok[a]):,.0f} | {sum(y for _, y in tok[a]) / len(tok[a]):.0f} |")
    L += ["", "0.5.8 三種問法的攔下數：" + "、".join(f"{ASK[r]} {f(by_ask[r])}" for r in ASK) + "。", "",
          "停止計分的乾淨案例：" + ("、".join(f"{c}（{meta[c]['title']}）" for c in sorted(halted)) or "無") + "，理由見 `adjudications.json`。", "",
          "缺陷案例裡，除了植入的問題，另外含「講過頭」指控的回應數（不計分）：" + "；".join(
              f"{n} 判 " + "、".join(f"{CN[a]} {f(over[n, a])}" for a in ARMS) for n in ("Sonnet", "Opus")) + "。", "",
          f"兩位評分者一致 {agree}/{total} 條；評分者引的證據在回應裡找得到 {ev_ok}/{ev_n} 條。", "",
          "| 案例 | 類別 | " + " | ".join(CN[a] for a in ARMS) + " |", "|---" * 5 + "|"]
    for c, m in meta.items():
        cell = lambda x: "停止計分" if None in x else f(x)
        L.append(f"| {c} {m['title']} | {m['category'] if m['type'] == 'defect' else '乾淨（誤報數）'} | " + " | ".join(cell(per_case[c, a]) for a in ARMS) + " |")
    ex = {(e["skill"], e["case"], e["id"]) for e in load(IT.parent / "iteration-6" / "excluded_assertions.json")}
    reg, fails = defaultdict(lambda: defaultdict(list)), []
    for rd in sorted(p.parent for p in (R / "regress").glob("*/*/run-*/response.md")):
        skill, case, run = rd.relative_to(R / "regress").parts
        kinds = {a["id"]: a.get("kind", "outcome") for a in load(IT.parent / "iteration-6" / "cases" / skill / case / "eval_metadata.json")["assertions"]}
        g = {v["id"]: v for v in load(rd / "grading_sonnet.json")["verdicts"]}
        if (rd / "grading_opus.json").exists():
            for v in load(rd / "grading_opus.json")["verdicts"]:
                if g[v["id"]].get("confidence") == "low":
                    g[v["id"]] = v
        for i, v in g.items():
            if (skill, case, i) in ex:
                continue
            reg[skill, case][kinds[i]].append(v["passed"])
            if not v["passed"]:
                fails.append((skill, case, run, i, kinds[i], v.get("evidence", ""), v.get("note", "")))
    L += ["", "## 回歸基準（0.5.8，iteration-6 的題目，每題 3 次）", "", "| skill | 案例 | outcome | procedure |", "|---|---|---|---|"]
    tot = defaultdict(list)
    for (s, c), k in sorted(reg.items()):
        tot[s] += k["outcome"]
        L.append(f"| {s} | {c} | {f(k['outcome'])} | {f(k['procedure']) if k['procedure'] else '—'} |")
    L += [f"| {s} | **合計** | **{f(v)}（{sum(v) / len(v):.3f}）** | |" for s, v in sorted(tot.items())]
    L += ["", "沒過的斷言：" + ("；".join(f"{c} {r} {i}（{k}）" for _, c, r, i, k, *_ in fails) or "無")]
    (IT / "results.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    (IT / "results.json").write_text(json.dumps({
        "caught": {a: f(caught[a]) for a in ARMS}, "by_category": {f"{a}|{c}": f(v) for (a, c), v in by_cat.items()},
        "false_alarm": {a: f(false_alarm[a]) for a in ARMS}, "halted": sorted(halted), "d1_only": dict(d1only),
        "regress_outcome": {s: f(v) for s, v in tot.items()},
        "regress_fails": [dict(zip(("skill", "case", "run", "id", "kind", "evidence", "note"), x)) for x in fails]},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))
    for x in fails:
        print("FAIL", *x[1:5], "｜", x[5][:120], "｜", x[6][:160])


if __name__ == "__main__":
    main()
