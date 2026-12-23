# -*- coding: utf-8 -*-
"""iteration-16：缺口新題、成熟題目加跑、觸發題、兩位新學生。既有題目用 iteration-12、13、15 的腳本跑。

用法：IT12_WORK=<repo 外的資料夾> python run16.py gap|mature|trigger|talk --arm v070 [--runs 1,2,3]
      python run16.py grade-gap | grade-talk | sum
外掛讀 IT12_WORK/wt/<arm>。已有結果的跳過，撞到額度就停，不重試。
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
EV, WORK = IT.parent, Path(os.environ["IT12_WORK"])
RUNS = IT / "runs"
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
P = "thesis-toolkit:"


def mod(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def pool(fn, jobs, n=8):
    with ThreadPoolExecutor(n) as ex:
        for j, r in zip(jobs, ex.map(lambda j: fn(*j), jobs)):
            print(*[x for x in j if isinstance(x, (str, int)) and len(str(x)) < 60], r, flush=True)


def responses(kind, arm, runs):
    os.environ["IT12_VERSION"] = arm
    re12 = mod("re12", EV / "iteration-12" / "tools" / "run_eval.py")
    for d in (re12.CWD, re12.PROMPTS):
        d.mkdir(parents=True, exist_ok=True)
    if kind == "gap":
        cs = [(p.stem, load(p)["prompt"]) for p in sorted((IT / "cases").glob("*.json"))]
    else:
        cs = [("eval-4-mature-thesis", load(EV / "iteration-6/cases/research-question-audit/eval-4-mature-thesis/eval_metadata.json")["prompt"])]
    pool(re12.run_one, [(f"it16__{arm}__{c}__{r}", p, RUNS / kind / arm / c / f"run-{r}", arm, "sonnet") for c, p in cs for r in runs], 10)


def grade_gap():
    os.environ["IT12_OUT"] = str(IT)
    g12 = mod("g12", EV / "iteration-12" / "tools" / "grade.py")
    import re
    instr = re.search(r'INSTR = """(.*?)"""', (EV / "iteration-6/tools/grade.py").read_text(encoding="utf-8"), re.S).group(1)

    def one(rd, grader, m):
        out = rd / f"grading_{grader}.json"
        if out.exists():
            return "skip"
        ids = [a["id"] for a in m["assertions"]]
        pk = (f'{instr}\n=== 使用者提問 ===\n{m["prompt"]}\n\n=== AI 回應 ===\n{g12.blind((rd / "response.md").read_text(encoding="utf-8"))}\n\n=== 斷言 ===\n'
              + "\n".join(f'- {a["id"]}：{a["text"]}' for a in m["assertions"]))
        for _ in range(2):
            r = subprocess.run(["claude", "-p", "--model", grader, "--output-format", "json", "--no-session-persistence", "--setting-sources", "project,local",
                                "--strict-mcp-config", "--tools", ""], input=pk.encode("utf-8"), capture_output=True, cwd=WORK / "workdir",
                               env=dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1"), timeout=600)
            try:
                text = json.loads(r.stdout.decode("utf-8", errors="replace"))["result"]
            except (json.JSONDecodeError, KeyError):
                continue
            d = g12.parse(text, ids, False)
            if d:
                out.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
                return "ok"
        return "FAIL " + text[:120]
    jobs = []
    for rd in sorted(p.parent for k in ("gap", "mature") for p in (RUNS / k).glob("*/*/run-*/response.md")):
        c = rd.parent.name
        m = load(IT / "cases" / f"{c}.json") if c[0] == "g" else load(EV / f"iteration-6/cases/research-question-audit/{c}/eval_metadata.json")
        jobs += [(rd, g, m) for g in (("sonnet", "opus") if c[0] == "g" else ("sonnet",))]
    with ThreadPoolExecutor(10) as ex:
        for j, r in zip(jobs, ex.map(lambda j: one(*j), jobs)):
            print(j[0].relative_to(RUNS), j[1], r, flush=True)


def trigger(arm, runs):
    it9 = mod("it9", EV / "iteration-9" / "run_trigger.py")
    cs = [(t["id"], t["expect"], t["prompt"]) for t in load(IT / "triggers.json")] + list(it9.CASES)
    cs += [(t["id"], ("" if t["expect"] else "!") + t["skill"], t["prompt"]) for t in load(EV / "iteration-6" / "trigger_prompts.json")]
    plug, d = WORK / "wt" / arm / "plugins" / "thesis-toolkit", RUNS / "trigger" / arm
    d.mkdir(parents=True, exist_ok=True)

    def one(cid, expect, prompt, r):
        out = d / f"{cid}__{r}.json"
        if out.exists():
            return "OK" if load(out)["ok"] else "XX"
        p = subprocess.run(["claude", "-p", "--model", "sonnet", "--setting-sources", "project,local", "--strict-mcp-config", "--plugin-dir", str(plug),
                            "--output-format", "stream-json", "--verbose", "--max-turns", "2"], input=prompt.encode("utf-8"), capture_output=True,
                           cwd=WORK / "workdir", env=dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1"), timeout=600)
        ms = [json.loads(x) for x in p.stdout.decode("utf-8", errors="replace").splitlines() if x.startswith("{")]
        loaded = any(arm in x.get("path", "") for m in ms if m.get("subtype") == "init" for x in m.get("plugins", []))
        end = [m for m in ms if m.get("type") == "result"]
        if not loaded or not end or "limit" in str(end[-1].get("result") or "")[:200].lower():
            return "FAIL " + str(end[-1:])[:200]
        seen = [c["input"].get("skill") for m in ms if m.get("type") == "assistant" for c in m["message"]["content"]
                if c.get("type") == "tool_use" and c["name"] == "Skill"]
        first = seen[0] if seen else None
        ok = first != P + expect[1:] if expect[0] == "!" else first == P + expect
        out.write_text(json.dumps({"case": cid, "expect": expect, "run": r, "first_skill": first, "ok": ok}, ensure_ascii=False), encoding="utf-8")
        return ("OK " if ok else "XX ") + str(first)
    pool(one, [(c, e, p, r) for c, e, p in cs for r in (runs if c[0] == "t" else runs[:2])], 10)


def talk(arm, runs):
    t15 = mod("t15", EV / "iteration-15" / "tools" / "talk.py")
    t15.IT = IT
    t15.CWD.mkdir(parents=True, exist_ok=True)
    pool(t15.one, [(arm, p.stem, RUNS / "talk" / arm / p.stem / f"run-{r}") for p in sorted((IT / "students").glob("*.json")) for r in runs], 6)


def grade_talk():
    g15 = mod("g15", EV / "iteration-15" / "tools" / "grade.py")
    rules = g15.rules()
    g15.rules, g15.IT = (lambda: rules), IT
    pool(g15.one, [(rd, g) for rd in sorted(p.parent for p in (RUNS / "talk").glob("*/*/run-*/transcript.json")) for g in ("sonnet", "opus")], 10)


def summary():
    L = ["# iteration-16 彙整", "", "由 `tools/run16.py sum` 產生。", "", "## 缺口類型", "", "| 題目 | 版本 | b1 類型判斷 | b2 沒叫他換題目 |", "|---|---|---|---|"]
    bad, both = [], ("sonnet", "opus")
    for c in sorted((IT / "cases").glob("*.json")):
        for arm in sorted(p.name for p in (RUNS / "gap").iterdir()):
            rds = sorted((RUNS / "gap" / arm / c.stem).glob("run-*"))
            v = [{g: {x["id"]: x for x in load(r / f"grading_{g}.json")["verdicts"]} for g in both} for r in rds]
            L.append(f"| {c.stem} | {arm} | " + " | ".join(f"{sum(all(y[g][i]['passed'] for g in both) for y in v)}/{len(v)}" for i in ("b1", "b2")) + " |")
            bad += [f"- {c.stem} {arm} {r.name} {i} {g}（{y[g][i].get('confidence')}）：{y[g][i].get('evidence')} {y[g][i].get('note') or ''}"[:300]
                    for r, y in zip(rds, v) for g in both for i in ("b1", "b2") if not y[g][i]["passed"]]
    for arm in sorted(p.name for p in (RUNS / "mature").iterdir()) if (RUNS / "mature").exists() else []:
        v = [{x["id"]: x for x in load(p)["verdicts"]} for p in sorted((RUNS / "mature" / arm).glob("*/run-*/grading_sonnet.json"))]
        L += ["", f"成熟題目 {arm}（只有 Sonnet 評分，{len(v)} 次）：" + "、".join(f"{i} {sum(x[i]['passed'] for x in v)}" for i in v[0])]
        bad += [f"- 成熟題目 {arm} {i}：{x[i].get('evidence')} {x[i].get('note') or ''}"[:300] for x in v for i in x if not x[i]["passed"]]
    L += ["", "## 觸發", "", "| 版本 | 新問法 | 既有題 | 沒過的 |", "|---|---|---|---|"]
    for a in sorted((RUNS / "trigger").iterdir()) if (RUNS / "trigger").exists() else []:
        r = [load(p) for p in sorted(a.glob("*.json"))]
        n, o = [x for x in r if x["case"][0] == "t"], [x for x in r if x["case"][0] != "t"]
        L.append(f"| {a.name} | {sum(x['ok'] for x in n)}/{len(n)} | {sum(x['ok'] for x in o)}/{len(o)} | " + "、".join(f"{x['case']}（{x['first_skill']}）" for x in r if not x["ok"]) + " |")
    if (RUNS / "talk").exists():
        L += ["", "## 多輪對話", "", "兩位評分者都判過才算過。", ""]
        for a in sorted((RUNS / "talk").iterdir()):
            for s in sorted(a.iterdir()):
                rds = sorted(s.glob("run-*"))
                v = [{g: {x["id"]: x for x in load(r / f"grading_{g}.json")["verdicts"]} for g in both} for r in rds]
                L.append(f"- {a.name} {s.name}（{len(v)} 段）：" + "、".join(f"{i} {sum(all(y[g][i]['passed'] for g in both) for y in v)}" for i in v[0]["sonnet"]))
                bad += [f"- {s.name} {a.name} {r.name} {i} {g}（{y[g][i].get('confidence')}）：{y[g][i].get('evidence')} {y[g][i].get('note') or ''}"[:300]
                        for r, y in zip(rds, v) for g in both for i in y[g] if not y[g][i]["passed"]]
    L += ["", "## 沒過的", ""] + (bad or ["- 無"])
    (IT / "results.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("what")
    ap.add_argument("--arm", default="v070")
    ap.add_argument("--runs", default="1,2,3")
    a = ap.parse_args()
    rs = a.runs.split(",")
    {"gap": lambda: responses("gap", a.arm, rs), "mature": lambda: responses("mature", a.arm, rs), "trigger": lambda: trigger(a.arm, rs),
     "talk": lambda: talk(a.arm, rs), "grade-gap": grade_gap, "grade-talk": grade_talk, "sum": summary}[a.what]()
