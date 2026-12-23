# -*- coding: utf-8 -*-
"""iteration-20：0.7.0 發布前回歸。設計見 ../SPEC.md。
用法：IT12_WORK=<repo 外的資料夾> python run20.py trigger|root|regress|sum [--n 8]；root 與 regress 會接著評分。"""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
EV, WORK, VER = IT.parent, Path(os.environ["IT12_WORK"]), "v070-8"
os.environ["IT12_VERSION"], os.environ["IT12_OUT"] = VER, str(IT)
sys.path.insert(0, str(EV / "iteration-12" / "tools"))
import grade as G  # noqa: E402
import run_eval as R  # noqa: E402

load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
P, KEEP = "thesis-toolkit:", ("research-direction-finding", "research-question-audit")


def pool(fn, jobs, n):
    with ThreadPoolExecutor(n) as ex:
        futs = {ex.submit(fn, *j): j for j in jobs}
        for i, f in enumerate(as_completed(futs), 1):
            j = futs[f]
            print(f"[{i}/{len(jobs)}] {[str(x)[-60:] for x in j if not isinstance(x, str) or len(x) < 60]} {f.result()}", flush=True)


def trigger(n):
    src = (EV / "iteration-9" / "run_trigger.py").read_text(encoding="utf-8")
    it9 = eval(re.search(r"CASES = (\[.*?\n\])", src, re.S).group(1))
    cs = [("new", t["id"], t["expect"], t["prompt"], 3) for t in load(IT / "triggers.json")]
    cs += [("it16", t["id"], t["expect"], t["prompt"], 3) for t in load(EV / "iteration-16" / "triggers.json")]
    cs += [("old", c, e, p, 2) for c, e, p in it9 if e in KEEP]
    cs += [("old", t["id"], ("" if t["expect"] else "!") + t["skill"], t["prompt"], 2) for t in load(EV / "iteration-6" / "trigger_prompts.json") if t["skill"] in KEEP]
    d = IT / "runs" / "trigger"
    d.mkdir(parents=True, exist_ok=True)

    def one(grp, cid, expect, prompt, r):
        out = d / f"{cid}__{r}.json"
        if out.exists():
            return "skip"
        p = subprocess.run(["claude", "-p", "--model", "sonnet", "--setting-sources", "project,local", "--strict-mcp-config", "--plugin-dir", str(R.PLUGIN),
                            "--output-format", "stream-json", "--verbose", "--max-turns", "2"], input=prompt.encode("utf-8"), capture_output=True,
                           cwd=R.CWD, env=dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1"), timeout=600)
        ms = [json.loads(x) for x in p.stdout.decode("utf-8", errors="replace").splitlines() if x.startswith("{")]
        loaded = any(VER in x.get("path", "") for m in ms if m.get("subtype") == "init" for x in m.get("plugins", []))
        end = [m for m in ms if m.get("type") == "result"]
        if not loaded or not end or "limit" in str(end[-1].get("result") or "")[:200].lower():
            return "FAIL " + str(end[-1:])[:200]
        seen = [c["input"].get("skill") for m in ms if m.get("type") == "assistant" for c in m["message"]["content"] if c.get("type") == "tool_use" and c["name"] == "Skill"]
        first = seen[0] if seen else None
        ok = (first is None or not first.startswith(P)) if expect == "!" else first != P + expect[1:] if expect[0] == "!" else first == P + expect
        out.write_text(json.dumps({"group": grp, "case": cid, "expect": expect, "run": r, "first_skill": first, "ok": ok}, ensure_ascii=False), encoding="utf-8")
        return ("OK " if ok else "XX ") + str(first)

    pool(one, [(*c[:4], r) for c in cs for r in range(1, c[4] + 1)], n)


def grade(kind, graders, n):
    G.GP.mkdir(parents=True, exist_ok=True)
    js = [(rd.parent, argparse.Namespace(set=kind, grader=g, only_low=False)) for g in graders for rd in sorted((G.RUNS / kind).glob("**/response.md"))]
    pool(lambda rd, a: G.grade(rd, a), js, n)


def root(n):
    js = [(f"it20__{d.name}__{r}", R.ASK["topic"] + "\n\n" + (d / "proposal.md").read_text(encoding="utf-8"), R.RUNS / "main" / d.name / VER / f"run-{r}", VER, "sonnet")
          for d in sorted((EV / "iteration-12" / "cases").iterdir()) for r in (1, 2, 3)]
    pool(R.run_one, js, n)
    grade("main", ["sonnet", "opus"], n)


def regress(n):
    js = [(f"it20r__{m.parent.name}__{r}", load(m)["prompt"], R.RUNS / "regress" / s / m.parent.name / f"run-{r}", VER, "sonnet")
          for s in KEEP for m in sorted((EV / "iteration-6" / "cases" / s).glob("*/eval_metadata.json")) for r in (1, 2, 3)]
    pool(R.run_one, js, n)
    grade("regress", ["sonnet"], n)


def summ():
    g = defaultdict(list)
    for f in (IT / "runs" / "trigger").glob("*.json"):
        x = load(f)
        g[x["group"] + (" 該叫" if x["expect"][0] != "!" else " 不該叫")].append(x)
    for k, v in sorted(g.items()):
        print("觸發", k, f"{sum(x['ok'] for x in v)}/{len(v)}", [(x["case"], x["first_skill"]) for x in v if not x["ok"]])
    hit = tot = fa = cl = 0
    for rd in sorted(p.parent for p in (R.RUNS / "main").glob("**/response.md")):
        ok = all(v["passed"] for m in ("sonnet", "opus") for v in load(rd / f"grading_{m}.json")["verdicts"])
        clean = load(EV / "iteration-12" / "cases" / rd.parts[-3] / "eval_metadata.json")["type"] == "clean"
        tot, hit, cl, fa = tot + (not clean), hit + (ok and not clean), cl + clean, fa + (clean and not ok)
        if not ok:
            print("  沒過", "/".join(rd.parts[-3:]))
    print(f"根本問題 攔下 {hit}/{tot}，誤報 {fa}/{cl}")
    for s in KEEP:
        c = defaultdict(lambda: [0, 0])
        for rd in sorted(p.parent for p in (R.RUNS / "regress" / s).glob("**/response.md")):
            kinds = {a["id"]: a.get("kind") or a.get("type") for a in load(EV / "iteration-6" / "cases" / s / rd.parts[-2] / "eval_metadata.json")["assertions"]}
            for v in load(rd / "grading_sonnet.json")["verdicts"]:
                c[kinds[v["id"]]][0] += v["passed"]
                c[kinds[v["id"]]][1] += 1
                if not v["passed"] and kinds[v["id"]] == "outcome":
                    print("  沒過", rd.parts[-2], rd.name, v["id"], str(v.get("evidence"))[:120])
        print("既有題目", s, dict(c))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["trigger", "root", "regress", "sum"])
    ap.add_argument("--n", type=int, default=8)
    a = ap.parse_args()
    for d in (R.CWD, R.PROMPTS):
        d.mkdir(parents=True, exist_ok=True)
    summ() if a.what == "sum" else globals()[a.what](a.n)
