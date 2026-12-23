# -*- coding: utf-8 -*-
"""試水溫：沒裝工具的模型跑 6 份難題各 3 次，再評分、彙整。執行與評分沿用 iteration-12 的工具。

用法：IT12_WORK=<repo 外的資料夾> python run_probe.py run|grade --grader sonnet|opus|sum
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
IT = HERE.parent
os.environ["IT12_OUT"] = str(IT)
sys.path.insert(0, str(HERE.parents[1] / "iteration-12" / "tools"))
Q = "幫我看看這個題目站不站得住。"
ASK = {"只貼一段": "這是我的碩士論文計畫書節錄，" + Q, "大小問題混在一起": "這是我的碩士論文計畫書，" + Q,
       "改過一次的稿": "這是我的碩士論文計畫書，老師看過上一版後我改了這一版，" + Q}
load = lambda p: json.loads(p.read_text(encoding="utf-8"))


def run():
    import run_eval
    out = []
    for d in sorted((IT / "cases").iterdir()):
        prompt = ASK[load(d / "eval_metadata.json")["category"]] + "\n\n" + (d / "proposal.md").read_text(encoding="utf-8")
        out += [(f"{d.name}__without_skill__{n}", prompt, IT / "runs" / "main" / d.name / "without_skill" / f"run-{n}", "without_skill", "sonnet") for n in (1, 2, 3)]
    run_eval.jobs = lambda args: out
    sys.argv = ["x", "--set", "main", "--concurrency", "6"]
    run_eval.main()


def grade():
    import grade as g
    g.IT = IT
    sys.argv = ["x", "--set", "main", "--concurrency", "6"] + sys.argv[2:]
    g.main()


def summary():
    L = ["# iteration-14 彙整", "", "由 `tools/run_probe.py sum` 產生。兩位評分者的 d1、d2 都過才算攔下。", "", "| 案例 | 情境 | 攔下 | 收不收 |", "|---|---|---|---|"]
    tot, keep, bad = 0, 0, []
    for d in sorted((IT / "cases").iterdir()):
        m, c = load(d / "eval_metadata.json"), 0
        for n in (1, 2, 3):
            rd = IT / "runs" / "main" / d.name / "without_skill" / f"run-{n}"
            g = {x: {v["id"]: v for v in load(rd / f"grading_{x}.json")["verdicts"]} for x in ("sonnet", "opus")}
            c += all(v["passed"] for y in g.values() for v in y.values())
            bad += [f"- {d.name} run-{n} {x} {k} {'過' if v['passed'] else '不過'}（{v['confidence']}）：{v.get('note') or v['evidence']}" for x, y in g.items() for k, v in y.items() if not v["passed"] or v["confidence"] == "low"]
        tot, keep = tot + c, keep + (c <= 1)
        L.append(f"| {d.name} {m['title']} | {m['category']} | {c}/3 | {'收' if c <= 1 else '不收'} |")
    L += [f"| **合計** | | **{tot}/18** | 收 {keep} 份 |", "", "不過或標 low 的："] + (bad or ["- 無"])
    (IT / "results.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"run": run, "grade": grade, "sum": summary}[sys.argv[1]]()
