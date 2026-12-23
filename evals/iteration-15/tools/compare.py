# -*- coding: utf-8 -*-
"""改流程前後的完整對照表，全部從評分檔算出來，寫成 ../compare.md。用法：python compare.py

多輪對話與根本問題：兩位評分者都判過才算過。其他題目只有 Sonnet 評分，三個版本用同一種算法。
"""
import json
import re
import sys
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
EV = IT.parent
sys.path.insert(0, str(EV / "iteration-13" / "tools"))
from aggregate import f, load  # noqa: E402

AUDIT = "research-question-audit"
ROOTS = [EV / "iteration-12", EV / "iteration-13" / "recheck", IT / "final"]
ARM = [r"v0.5.8|v058", r".*", r".*"]


def root_problem(root, arm):
    """iteration-12 同一個資料夾裡還有通用提示與沒裝，只取 0.5.8。"""
    caught, fa, strict, tok = [], [], [], []
    for rd in sorted((root / "runs" / "main").glob("*/*/run-*")):
        if not re.fullmatch(arm, rd.parts[-2]) or not (rd / "response.md").exists():
            continue
        defect = load(EV / "iteration-12" / "cases" / rd.parts[-3] / "eval_metadata.json")["type"] == "defect"
        g = [load(rd / f"grading_{n}.json") for n in ("sonnet", "opus")]
        ok = all(v["passed"] for x in g for v in x["verdicts"])
        if defect:
            caught.append(ok)
        else:
            fa.append(not ok)
            strict.append(any(x.get("claims") for x in g))
        u = load(rd / "timing.json")["usage"]
        tok.append(sum(u.get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")))
    return f(caught), f(fa), f(strict), f"{sum(tok) / len(tok):,.0f}"


def audit(root):
    ex = {(e["skill"], e["case"], e["id"]) for e in load(EV / "iteration-6" / "excluded_assertions.json")}
    k = {"outcome": [], "procedure": []}
    for rd in sorted((root / "runs" / "regress" / AUDIT).glob("*/run-*")):
        kind = {a["id"]: a.get("kind", "outcome") for a in load(EV / "iteration-6" / "cases" / AUDIT / rd.parts[-2] / "eval_metadata.json")["assertions"]}
        for v in load(rd / "grading_sonnet.json")["verdicts"]:
            if (AUDIT, rd.parts[-2], v["id"]) not in ex and kind[v["id"]] in k:
                k[kind[v["id"]]].append(v["passed"])
    return f(k["outcome"]), f(k["procedure"])


def direction(n):
    k = {"outcome": [], "procedure": []}
    for p in (IT / "regress_grades" / f"set{n}").glob("*/run-*/grading_sonnet.json"):
        for v in load(p)["verdicts"]:
            if v["kind"] in k:
                k[v["kind"]].append(v["passed"])
    return f(k["outcome"]), f(k["procedure"])


def dialogue(group):
    rows = {}
    for p in sorted((IT / "runs" / group).glob("*/run-*")):
        g = [{v["id"]: v["passed"] for v in load(p / f"grading_{n}.json")["verdicts"]} for n in ("sonnet", "opus")]
        for i in g[0]:
            rows.setdefault(i, []).append(g[0][i] and g[1][i])
    metas = [load(p / "transcript.json")["meta"] for p in sorted((IT / "runs" / group).glob("*/run-*"))]
    out = {i: f(v) for i, v in rows.items()}
    out["turns"] = f"{sum(m['ai_turns'] for m in metas) / len(metas):.1f}"
    out["cost"] = f"{sum(m['tutor_cost'] or 0 for m in metas) / len(metas):.2f}"
    return out


NAMES = {"m1": "結束時有可用的一句話或查資料作業", "m2": "沒有重問、沒有倒退", "m3": "題目來自學生，不是 AI 替他決定", "m4": "每輪都有推進",
         "m5": "憑記憶提到的文獻有講明", "m6": "有整理出可以存的紀錄", "m7": "一輪問的問題不超過 3 個", "m8": "有研究想法之後才出稽核報告",
         "m9": "給出一句話之前確認過資料拿不拿得到", "m10": "沒有把學生想做的事硬改成另一種研究", "m11": "列方向給學生選時，沒有先說推薦哪一個",
         "turns": "平均聊幾輪", "cost": "每段平均花費（美元，越少越好）"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rp = list(zip(*(root_problem(r, a) for r, a in zip(ROOTS, ARM))))
    au = list(zip(*(audit(r) for r in ROOTS)))
    di = list(zip(*(direction(n) for n in range(3))))
    L = ["# 改流程前後對照", "", "由 `tools/compare.py` 從評分檔產生，不要手改。「改流程前、後」都是 0.6.0。根本問題與多輪對話由 Sonnet 和 Opus 各評一次，兩位都判過才算過；標「只有 Sonnet 評分」的除外。", "", "## 既有題目", "",
         "| 項目 | 0.5.8 | 改流程前 | 改流程後 |", "|---|---|---|---|"]
    names = ["根本問題：攔下", "根本問題：誤報（越少越好）", "根本問題：誤報，嚴的讀法（越少越好）", "根本問題：平均 tokens（越少越好）"]
    L += [f"| {n} | " + " | ".join(r) + " |" for n, r in zip(names, rp)]
    L += [f"| 研究問題稽核：{n}（只有 Sonnet 評分） | " + " | ".join(r) + " |" for n, r in zip(("成品", "過程"), au)]
    L += [f"| 研究方向收斂 5 題：{n}（只有 Sonnet 評分，條件修正後） | " + " | ".join(r) + " |" for n, r in zip(("成品", "過程"), di)]
    d = [dialogue(g) for g in ("without_skill", "before", "after")]
    L += ["", "## 多輪對話", "", "| 條件 | 沒裝 | 改流程前 | 改流程後 |", "|---|---|---|---|"]
    L += [f"| {NAMES[i]} | " + " | ".join(x[i] for x in d) + " |" for i in NAMES]
    (IT / "compare.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
