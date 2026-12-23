# -*- coding: utf-8 -*-
"""iteration-11 執行腳本（從 iteration-10 改）。設計見 ../SPEC.md。

用法：
  IT11_WORK=<repo 外的工作資料夾> python run_eval.py --models sonnet --trials 3 [--cases ...] [--arms ...]

IT11_WORK 底下要先有兩個版本的快照：wt/v056、wt/v057（git archive 解開）。
和 iteration-10 的差別：--tools 多了 Bash，但 --allowedTools 沒列 Bash，所以能不能執行只看 skill 自己的
allowed-tools；案例沿用 ../../iteration-10/cases；多記腳本有沒有真的跑、收到的文字和案例是否相同。
已有 response.md 的 run 會跳過，可以中斷後續跑。撞到額度就停，不重試。
"""
import argparse
import json
import os
import subprocess
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
IT = HERE.parent
CASES = IT.parent / "iteration-10" / "cases"
RUNS = IT / "runs"

# 執行環境：repo 外的空目錄、兩個版本各一個 worktree、prompt 放 repo 外
WORK = Path(os.environ["IT11_WORK"])
CWD = WORK / "workdir"
PROMPTS = WORK / "prompts"
WT = {"v0.5.6": WORK / "wt" / "v056", "v0.5.7": WORK / "wt" / "v057",
      "v0.5.7-2": WORK / "wt" / "v057-2",  # 第一輪沒達標，修過 SKILL.md
      "v0.5.7-3": WORK / "wt" / "v057-3",  # -2 的例子用了題目植入的詞，換掉後重跑 p1、p3
      "v0.5.7-4": WORK / "wt" / "v057-4",  # 年份規則縮小範圍後重跑 p1
      "v0.5.7-5": WORK / "wt" / "v057-5",  # 最後版本，全部重跑
      "v0.6.0-3": WORK / "wt" / "v060-3",  # 0.6.0 最終文字，補測
      "v0.6.0": WORK / "wt" / "v060"}  # 0.6.0 發版前回歸，結果記在 iteration-13
ARMS = list(WT)
TOOLS = "Skill,Read,Glob,Grep,Bash"
ALLOWED = "Skill,Read,Glob,Grep"
STOP = threading.Event()


def build_cmd(model, arm):
    cmd = ["claude", "-p", "--model", model, "--output-format", "stream-json", "--verbose",
           "--setting-sources", "project,local", "--strict-mcp-config",
           "--tools", TOOLS, "--allowedTools", ALLOWED,
           "--plugin-dir", str(WT[arm] / "plugins" / "thesis-toolkit")]
    return cmd


def parse_stream(raw):
    result, init, tool_calls, by_id = None, None, [], {}
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if d.get("type") == "system" and d.get("subtype") == "init":
            init = d
        elif d.get("type") == "assistant":
            for c in d.get("message", {}).get("content", []):
                if c.get("type") == "tool_use":
                    call = {"name": c.get("name"), "input": c.get("input"), "result": ""}
                    tool_calls.append(call)
                    by_id[c.get("id")] = call
        elif d.get("type") == "user" and isinstance(d.get("message", {}).get("content"), list):
            for c in d["message"]["content"]:
                if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") in by_id:
                    x = c.get("content")
                    by_id[c["tool_use_id"]]["result"] = x if isinstance(x, str) else "".join(
                        y.get("text", "") for y in x or [] if isinstance(y, dict))
        elif d.get("type") == "result":
            result = d
    return init, tool_calls, result


def script_check(calls, prompt):
    """腳本有沒有跑出結果；heredoc 裡的文字是不是逐字來自題目。"""
    out = []
    squash = lambda s: re.sub(r"\s+", "", s)
    for c in calls:
        cmd = (c.get("input") or {}).get("command", "") if c["name"] == "Bash" else ""
        if "check_text.py" not in cmd and "grep-checks.sh" not in cmd:
            continue
        m = re.search(r"<<\s*'?(\w+)'?[^\n]*\n(.*?)\n\1", cmd, re.S)
        body = squash(m.group(2)) if m else ""
        head = re.search(r"檢查對象：.*", c["result"])
        out.append({"ran": head is not None, "head": head.group(0) if head else c["result"][:200],
                    "sent_chars": len(body), "text_from_prompt": bool(body) and body in squash(prompt)})
    return out


def run_one(prompt_file, outdir, model, arm, label):
    if STOP.is_set():
        return label, "not started (quota)"
    outdir.mkdir(parents=True, exist_ok=True)
    if (outdir / "response.md").exists():
        return label, "skip"
    cmd = build_cmd(model, arm)
    env = dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1")
    (outdir / "cli_command.txt").write_text(
        "CLAUDE_CODE_DISABLE_CLAUDE_MDS=1 " + " ".join(cmd) + f"\n(stdin: {prompt_file.name}; cwd: {CWD})\n", encoding="utf-8")
    last_err = ""
    for attempt in range(2):  # 只有非額度的失敗才重試一次
        t0 = time.time()
        with open(prompt_file, "rb") as fin:
            p = subprocess.run(cmd, stdin=fin, capture_output=True, cwd=CWD, env=env, timeout=1200)
        wall = time.time() - t0
        raw = p.stdout.decode("utf-8", errors="replace")
        init, calls, res = parse_stream(raw)
        limited = res and res.get("is_error") and "limit" in (res.get("result") or "") or res and any(s in (res.get("result") or "") for s in ("hit your session limit", "usage limit", "rate limit", "hit your limit"))
        if limited:
            STOP.set()
            (outdir / "error.txt").write_text("quota: " + res["result"][:500], encoding="utf-8")
            return label, "QUOTA STOP: " + res["result"][:200]
        if res and res.get("subtype") == "success" and res.get("result") and not limited:
            (outdir / "stream.jsonl").write_text(raw, encoding="utf-8")
            skills = [c["input"].get("skill") for c in calls if c["name"] == "Skill" and isinstance(c.get("input"), dict)]
            timing = {
                "model_requested": model,
                "models_used": sorted((res.get("modelUsage") or {}).keys()),
                "init_model": init.get("model") if init else None,
                "arm": arm,
                "num_turns": res.get("num_turns"),
                "duration_ms": res.get("duration_ms"),
                "wall_seconds": round(wall, 1),
                "total_cost_usd": res.get("total_cost_usd"),
                "usage": res.get("usage"),
                "skill_calls": skills,
                "tool_calls": [c["name"] for c in calls],
                "script": script_check(calls, prompt_file.read_text(encoding="utf-8")),
                "read_files": [str((c.get("input") or {}).get("file_path", "")).replace("\\", "/").split("/")[-1]
                               for c in calls if c["name"] == "Read"],
                "plugins": [pl.get("path") for pl in (init or {}).get("plugins", []) if pl.get("path") != "builtin"],
            }
            (outdir / "timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
            (outdir / "response.md").write_text(res["result"], encoding="utf-8")
            return label, f"ok turns={res.get('num_turns')} skills={skills} script={[(s['ran'], s['text_from_prompt']) for s in timing['script']]} {wall:.0f}s"
        last_err = (p.stderr.decode("utf-8", errors="replace")[-1500:] + "\n" + raw[-1500:])
        time.sleep(20)
    (outdir / "error.txt").write_text(last_err, encoding="utf-8")
    return label, "FAIL"


def write_prompt(key, text):
    PROMPTS.mkdir(parents=True, exist_ok=True)
    f = PROMPTS / f"{key}.txt"
    f.write_bytes(text.encode("utf-8"))
    return f


def jobs_main(args):
    jobs = []
    for meta_file in sorted(CASES.glob("*/*/eval_metadata.json")):
        skill, case = meta_file.parent.parent.name, meta_file.parent.name
        if args.cases and case not in args.cases:
            continue
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        pf = write_prompt(f"{skill}__{case}", meta["prompt"])
        for arm in ARMS:
            if args.arms and arm not in args.arms:
                continue
            for model in args.models:
                for n in range(1, args.trials + 1):
                    od = RUNS / skill / case / arm / model / f"run-{n}"
                    jobs.append((pf, od, model, arm, f"{case}/{arm}/{model}/{n}"))
    return jobs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="sonnet")
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--cases", default="")
    ap.add_argument("--arms", default="")
    ap.add_argument("--concurrency", type=int, default=4)
    args = ap.parse_args()
    for k in ("models", "cases", "arms"):
        v = getattr(args, k)
        setattr(args, k, [x for x in v.split(",") if x])
    CWD.mkdir(parents=True, exist_ok=True)
    jobs = jobs_main(args)
    print(f"{len(jobs)} jobs", flush=True)
    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futs = [ex.submit(run_one, *j) for j in jobs]
        for i, f in enumerate(as_completed(futs), 1):
            label, status = f.result()
            print(f"[{i}/{len(jobs)}] {label}: {status}", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
