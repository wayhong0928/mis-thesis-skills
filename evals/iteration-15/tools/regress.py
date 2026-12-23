# -*- coding: utf-8 -*-
"""研究方向收斂 5 題（單一回應）的回歸，斷言用修正過的版本（../regress_changes.json）。

用法：IT12_WORK=<repo 外的資料夾> python regress.py run --version v060-5 | grade | sum
grade 會把 0.5.8、0.6.0 舊文字、0.6.0 新文字三組都用同一份斷言重判，舊的評分檔不動。
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
IT = HERE.parent
EV = IT.parent
S = "research-direction-finding"
CASES = EV / "iteration-6" / "cases" / S
CH = json.loads((IT / "regress_changes.json").read_text(encoding="utf-8"))
SETS = {"0.5.8": EV / "iteration-12" / "runs" / "regress" / S, "0.6.0 改流程前": EV / "iteration-13" / "recheck" / "runs" / "regress" / S,
        "0.6.0 改流程後": IT / "final" / "runs" / "regress" / S}
OUT = IT / "regress_grades"


def meta(case):
    m = json.loads((CASES / case / "eval_metadata.json").read_text(encoding="utf-8"))
    ch = CH.get(case, {})
    m["assertions"] = [dict(a, text=ch[a["id"]]["text"]) if a["id"] in ch and ch[a["id"]].get("text") else a
                       for a in m["assertions"] if not ch.get(a["id"], {}).get("drop")]
    return m


def run():
    os.environ["IT12_VERSION"], os.environ["IT12_OUT"] = sys.argv[3], str(IT / "final")
    sys.path.insert(0, str(EV / "iteration-12" / "tools"))
    import run_eval
    js = run_eval.jobs
    run_eval.jobs = lambda a: [j for j in js(a) if j[0].startswith(S)]
    sys.argv = ["x", "--set", "regress", "--concurrency", "8"]
    run_eval.main()


def grade():
    os.environ.setdefault("IT6_WORK", os.environ["IT12_WORK"])
    sys.path.insert(0, str(EV / "iteration-6" / "tools"))
    import grade as g
    jobs = []
    for n, (name, root) in enumerate(SETS.items()):
        for rd in sorted(p.parent for p in root.glob("*/run-*/response.md")):
            od = OUT / f"set{n}" / rd.parent.name / rd.name
            od.mkdir(parents=True, exist_ok=True)
            (od / "response.md").write_bytes((rd / "response.md").read_bytes())
            jobs.append((od, meta(rd.parent.name), "sonnet"))
    g.RUNS = OUT
    g.CWD.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as ex:
        for rd, st in ex.map(lambda j: g.grade_one(*j), jobs):
            if st != "ok":
                print(rd, st)


def summary():
    L = ["# 研究方向收斂 5 題，用修正過的斷言重判", "", "由 `tools/regress.py sum` 產生，Sonnet 評分。", "", "| 版本 | 成品 | 過程 |", "|---|---|---|"]
    bad = []
    for n, name in enumerate(SETS):
        k = {"outcome": [], "procedure": []}
        for f in sorted((OUT / f"set{n}").glob("*/run-*/grading_sonnet.json")):
            for v in json.loads(f.read_text(encoding="utf-8"))["verdicts"]:
                if v["kind"] in k:
                    k[v["kind"]].append(v["passed"])
                if not v["passed"]:
                    bad.append(f"- {name} {f.parts[-3]} {f.parts[-2]} {v['id']}（{v['kind']}）：{v.get('note') or v['evidence']}"[:260])
        L.append(f"| {name} | {sum(k['outcome'])}/{len(k['outcome'])} | {sum(k['procedure'])}/{len(k['procedure'])} |")
    L += ["", "沒過的："] + (bad or ["- 無"])
    (IT / "regress_results.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"run": run, "grade": grade, "sum": summary}[sys.argv[1]]()
