# -*- coding: utf-8 -*-
"""彙整 iteration-11：三個達標數字、腳本有沒有跑、用量。只輸出彙整數字，寫到 ../results.md。

用法：python -X utf8 aggregate.py
  有 grading_final.json（裁決後）就優先採用，否則用 grading_sonnet.json。
"""
import json
import sys
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
RUNS = IT / "runs" / "academic-writing-discipline"
CASES = IT.parent / "iteration-10" / "cases" / "academic-writing-discipline"
ARMS = ["v0.5.6", "v0.5.7", "v0.5.7-2", "v0.5.7-3", "v0.5.7-4", "v0.5.7-5", "v0.6.0", "v0.6.0-3"]
NOT_SCORED = {("p2-discussion-planted", "d2")}  # 「值得注意的是」：0.5.4 起全篇 2 次以內可用


def tokens(u):
    return sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))


def main():
    st = {a: dict(G=0, G_n=0, N=0, N_n=0, fp=0, fp_n=0, runs=0, called=0, script=0, exact=0, low=0, tok=0, sec=0, unscored=0) for a in ARMS}
    per, graders = {}, set()
    for mf in sorted(CASES.glob("*/eval_metadata.json")):
        case = mf.parent.name
        roles = {a["id"]: (a["role"], a.get("defect_class")) for a in json.loads(mf.read_text(encoding="utf-8"))["assertions"]}
        for arm in ARMS:
            for rd in sorted((RUNS / case / arm / "sonnet").glob("run-*")):
                g = next((rd / f"grading_{x}.json" for x in ("final", "sonnet") if (rd / f"grading_{x}.json").exists()), None)
                if not g:
                    print("沒有評分：", rd.relative_to(IT))
                    continue
                graders.add(g.stem)
                s, t = st[arm], json.loads((rd / "timing.json").read_text(encoding="utf-8"))
                s["runs"] += 1
                s["called"] += bool(t["skill_calls"])
                s["script"] += any(x["ran"] for x in t["script"])
                s["exact"] += any(x["ran"] and x["text_from_prompt"] for x in t["script"])
                s["tok"] += tokens(t["usage"])
                s["sec"] += t["duration_ms"] / 1000
                v = {x["id"]: x for x in json.loads(g.read_text(encoding="utf-8"))["verdicts"]}
                for aid, (role, cls) in roles.items():
                    ok = bool(v[aid]["passed"])
                    s["low"] += v[aid].get("confidence") == "low"
                    c = per.setdefault((case, aid, cls or "誤報"), {}).setdefault(arm, [0, 0])
                    c[0] += ok
                    c[1] += 1
                    if (case, aid) in NOT_SCORED:
                        s["unscored"] += ok
                    elif role == "detect":
                        s[cls] += ok
                        s[cls + "_n"] += 1
                    else:
                        s["fp"] += not ok
                        s["fp_n"] += 1
    L = [f"# iteration-11 彙整（評分：{'、'.join(sorted(graders))}）", "",
         "| 版本 | 腳本該抓的 5 個 | 腳本抓不到的 6 個 | 乾淨段落誤報 | 叫用 skill | 腳本有輸出 | 送進腳本的文字和題目逐字相同 | 平均 tokens | 平均秒數 |",
         "|---|---|---|---|---|---|---|---|---|"]
    for a in ARMS:
        s = st[a]
        n = max(s["runs"], 1)
        L.append(f"| {a} | {s['G']}/{s['G_n']} | {s['N']}/{s['N_n']} | {s['fp']}/{s['fp_n']} | {s['called']}/{s['runs']} | "
                 f"{s['script']}/{s['runs']} | {s['exact']}/{s['runs']} | {s['tok'] / n:,.0f} | {s['sec'] / n:.0f} |")
    L += ["", "| 案例 | 斷言 | 類別 | " + " | ".join(ARMS) + " |", "|---|---|---|" + "---|" * len(ARMS)]
    for (case, aid, cls), d in sorted(per.items()):
        note = "（不計分）" if (case, aid) in NOT_SCORED else ""
        L.append(f"| {case} | {aid}{note} | {cls} | " + " | ".join("/".join(map(str, d.get(a, ["-", "-"]))) for a in ARMS) + " |")
    (IT / "results.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
