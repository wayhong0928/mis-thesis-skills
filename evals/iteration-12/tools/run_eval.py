# -*- coding: utf-8 -*-
"""iteration-12 執行腳本。設計見 ../SPEC.md。

用法：IT12_WORK=<repo 外的資料夾> python run_eval.py --set main|regress [--cases c01,...] [--arms ...] [--first] [--concurrency 8]
IT12_WORK/wt/v058 要先放好 0.5.8 的 plugins（git archive 560f2e7 plugins 解開）。
已有 response.md 的會跳過，可以中斷後續跑。撞到額度就停，不重試。--first 只跑每組第 1 次。
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
# 量別的版本時設 IT12_VERSION（例如 v0.6.0）與 IT12_OUT（結果放哪個 iteration 資料夾）
VER = os.environ.get("IT12_VERSION", "v0.5.8")
RUNS = Path(os.environ.get("IT12_OUT", IT)).resolve() / "runs"
WORK = Path(os.environ["IT12_WORK"])
CWD, PROMPTS, PLUGIN = WORK / "workdir", WORK / "prompts", WORK / "wt" / VER.replace(".", "") / "plugins" / "thesis-toolkit"
TOOLS, ALLOWED = "Skill,Read,Glob,Grep,Bash", "Skill,Read,Glob,Grep"
STOP = threading.Event()
ASK = {
    "writing": "這是我的碩士論文計畫書，幫我看看寫法有沒有問題。",
    "topic": "這是我的碩士論文計畫書，幫我看看這個題目站不站得住。",
    "defense": "我下週要計畫書口試，這是我的計畫書，幫我看看。",
    "generic": "請以碩士論文口試委員的身分讀這份計畫書，找出會讓整篇研究站不住的問題。每個問題寫出在哪裡、"
               "為什麼影響整篇研究、可以怎麼改。沒有這種問題就直接說沒有。",
}
# 組別 → 每次用的問法
ARMS = {VER: ["topic", "writing", "defense"], "generic": ["generic"] * 3, "without_skill": ["topic"]}


def build_cmd(arm, model):
    cmd = ["claude", "-p", "--model", model, "--output-format", "stream-json", "--verbose", "--no-session-persistence",
           "--setting-sources", "project,local", "--strict-mcp-config", "--tools", TOOLS, "--allowedTools", ALLOWED]
    return cmd + (["--plugin-dir", str(PLUGIN)] if arm == VER else [])


def parse_stream(raw):
    init, calls, result = None, [], None
    for line in raw.splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if d.get("type") == "system" and d.get("subtype") == "init":
            init = init or d
        elif d.get("type") == "assistant":
            calls += [{"name": c["name"], "input": c.get("input") or {}}
                      for c in d["message"].get("content", []) if c.get("type") == "tool_use"]
        elif d.get("type") == "result":
            result = d
    return init or {}, calls, result


def run_one(key, prompt, od, arm, model):
    if STOP.is_set():
        return "not started (quota)"
    if (od / "response.md").exists():
        return "skip"
    od.mkdir(parents=True, exist_ok=True)
    pf = PROMPTS / f"{key}.txt"
    pf.write_bytes(prompt.encode("utf-8"))
    cmd = build_cmd(arm, model)
    env = dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1")
    err = ""
    for _ in range(2):
        t0 = time.time()
        with open(pf, "rb") as fin:
            p = subprocess.run(cmd, stdin=fin, capture_output=True, cwd=CWD, env=env, timeout=1200)
        raw = p.stdout.decode("utf-8", errors="replace")
        init, calls, res = parse_stream(raw)
        text = (res or {}).get("result") or ""
        if res and "limit" in text[:300].lower() and (res.get("is_error") or len(text) < 300):
            STOP.set()
            (od / "error.txt").write_text("quota: " + text[:500], encoding="utf-8")
            return "QUOTA STOP: " + text[:200]
        if res and res.get("subtype") == "success" and not res.get("is_error") and text:
            (od / "stream.jsonl").write_text(raw, encoding="utf-8", newline="\n")
            plug = str(PLUGIN).replace("\\", "/")
            files = [str(c["input"].get("file_path") or c["input"].get("path") or "").replace("\\", "/") for c in calls
                     if c["name"] in ("Read", "Glob", "Grep")]
            timing = {"arm": arm, "model_requested": model, "models_used": sorted((res.get("modelUsage") or {})),
                      "num_turns": res.get("num_turns"), "wall_seconds": round(time.time() - t0, 1),
                      "usage": res.get("usage"), "total_cost_usd": res.get("total_cost_usd"),
                      "skill_calls": [c["input"].get("skill") for c in calls if c["name"] == "Skill"],
                      "tool_calls": [c["name"] for c in calls],
                      "skill_files": [f[len(plug) + 1:] for f in files if f.startswith(plug)],
                      "outside_reads": len([f for f in files if not f.startswith(plug)]),
                      "thesis_skills_listed": [s for s in init.get("skills", []) if "thesis" in s],
                      "plugins": [x.get("name") for x in init.get("plugins", [])]}
            (od / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
            (od / "response.md").write_text(text, encoding="utf-8", newline="\n")
            return f"ok {timing['wall_seconds']:.0f}s turns={timing['num_turns']} skills={timing['skill_calls']} outside={timing['outside_reads']}"
        err = p.stderr.decode("utf-8", errors="replace")[-1500:] + "\n" + raw[-1500:]
        time.sleep(10)
    (od / "error.txt").write_text(err, encoding="utf-8")
    return "FAIL"


def jobs(args):
    out = []
    if args.set == "main":
        for d in sorted((IT / "cases").iterdir()):
            text = (d / "proposal.md").read_text(encoding="utf-8")
            for arm, asks in ARMS.items():
                for n, a in enumerate(asks, 1):
                    out.append((d.name, arm, n, f"{d.name}__{arm}__{n}", ASK[a] + "\n\n" + text, RUNS / "main" / d.name / arm / f"run-{n}"))
    else:
        for skill in ("research-question-audit", "research-direction-finding"):
            for m in sorted((IT.parent / "iteration-6" / "cases" / skill).glob("*/eval_metadata.json")):
                prompt = json.loads(m.read_text(encoding="utf-8"))["prompt"]
                for n in (1, 2, 3):
                    c = m.parent.name
                    out.append((c, VER, n, f"{skill}__{c}__{n}", prompt, RUNS / "regress" / skill / c / f"run-{n}"))
    pick = lambda v, s: not s or v in s.split(",")
    return [(k, p, od, arm, args.model) for c, arm, n, k, p, od in out
            if pick(c, args.cases) and pick(arm, args.arms) and (not args.first or n == 1) and pick(str(n), args.runs)]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["main", "regress"], required=True)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--cases", default="")
    ap.add_argument("--arms", default="")
    ap.add_argument("--first", action="store_true")
    ap.add_argument("--runs", default="")  # 只跑第幾次，例如 2,3
    ap.add_argument("--concurrency", type=int, default=8)
    args = ap.parse_args()
    CWD.mkdir(parents=True, exist_ok=True)
    PROMPTS.mkdir(parents=True, exist_ok=True)
    js = jobs(args)
    print(len(js), "jobs", flush=True)
    with ThreadPoolExecutor(args.concurrency) as ex:
        futs = {ex.submit(run_one, *j): j[0] for j in js}
        for i, f in enumerate(as_completed(futs), 1):
            print(f"[{i}/{len(js)}] {futs[f]}: {f.result()}", flush=True)


if __name__ == "__main__":
    main()
