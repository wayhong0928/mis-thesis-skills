# -*- coding: utf-8 -*-
"""iteration-11 觸發評測：iteration-9 的 11 題，加 iteration-6 專測 academic-writing-discipline 的 6 題。

看模型第一個 Skill 工具呼叫叫了哪個 skill。題目直接讀舊檔，不重抄。
用法：IT11_WORK=<repo 外的工作資料夾> python run_trigger.py [--arm v0.5.7] [--cases r1,w1] [--models sonnet:1,sonnet:2,opus:1]
已有結果的跳過；撞到額度就停，不重試。
"""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
WORK = Path(os.environ["IT11_WORK"])
CWD = WORK / "workdir"
WT = {"v0.5.6": WORK / "wt" / "v056", "v0.5.7": WORK / "wt" / "v057", "v0.6.0": WORK / "wt" / "v060",
      "v0.6.0-2": WORK / "wt" / "v060-2"}  # 發版驗收後改過說明文字，重跑觸發
P = "thesis-toolkit:"
SK = os.environ.get("IT11_TRIGGER_SKILL", "academic-writing-discipline")  # 另加 iteration-6 專測哪個 skill 的 6 題
STOP = threading.Event()


def load_cases():
    spec = importlib.util.spec_from_file_location("it9", IT.parent / "iteration-9" / "run_trigger.py")
    it9 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(it9)
    cases = [(c, e, p) for c, e, p in it9.CASES]
    for t in json.loads((IT.parent / "iteration-6" / "trigger_prompts.json").read_text(encoding="utf-8")):
        if t["skill"] == SK:
            cases.append((t["id"].split("__")[1], SK if t["expect"] else "!" + SK, t["prompt"]))
    return cases


def run(job):
    cid, expect, prompt, model, rep, arm = job
    d = IT / "runs" / "trigger" / arm
    out = d / f"{cid}_{model}_{rep}.jsonl"
    d.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        if STOP.is_set():
            return dict(case=cid, status="not started (quota)")
        cmd = ["claude", "-p", "--model", model, "--setting-sources", "project,local", "--strict-mcp-config",
               "--plugin-dir", str(WT[arm] / "plugins" / "thesis-toolkit"),
               "--output-format", "stream-json", "--verbose", "--max-turns", "2"]
        env = dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1")
        p = subprocess.run(cmd, input=prompt.encode("utf-8"), capture_output=True, cwd=CWD, env=env, timeout=600)
        raw = p.stdout.decode("utf-8", errors="replace")
        for line in raw.splitlines():
            if '"type":"result"' in line:
                r = json.loads(line)
                if r.get("is_error") and "limit" in (r.get("result") or ""):
                    STOP.set()
                    return dict(case=cid, status="QUOTA STOP " + r["result"][:150])
        out.write_text(raw, encoding="utf-8")
    first, plugins, sub, seen = None, [], None, []
    for line in out.read_text(encoding="utf-8").splitlines():
        try:
            m = json.loads(line)
        except json.JSONDecodeError:
            continue
        if m.get("type") == "system" and m.get("subtype") == "init":
            plugins = [x.get("path", "").replace("\\", "/") for x in m.get("plugins", [])]
        if m.get("type") == "assistant":
            seen += [c["input"].get("skill") for c in m["message"]["content"]
                     if c.get("type") == "tool_use" and c["name"] == "Skill"]
        if m.get("type") == "result":
            sub = m.get("subtype")
    first = seen[0] if seen else None
    ok = first != P + expect[1:] if expect[0] == "!" else first == P + expect
    loaded = any(WT[arm].name in x for x in plugins)
    return dict(case=cid, expect=expect, model=model, rep=rep, arm=arm, first_skill=first, ok=ok and loaded and sub is not None,
                plugin_loaded=loaded, result=sub, status="done")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="v0.5.7")
    ap.add_argument("--cases", default="")
    ap.add_argument("--models", default="sonnet:1,sonnet:2,opus:1")
    ap.add_argument("--concurrency", type=int, default=4)
    a = ap.parse_args()
    CWD.mkdir(parents=True, exist_ok=True)
    keep = {x for x in a.cases.split(",") if x}
    runs = [m.split(":") for m in a.models.split(",")]
    jobs = [(c, e, p, m, r, a.arm) for c, e, p in load_cases() if not keep or c in keep for m, r in runs]
    print(len(jobs), "jobs", flush=True)
    rows = []
    with ThreadPoolExecutor(max_workers=a.concurrency) as ex:
        for f in as_completed([ex.submit(run, j) for j in jobs]):
            r = f.result()
            rows.append(r)
            print(r["case"], r.get("model"), r.get("rep"), "OK" if r.get("ok") else "XX", r.get("first_skill"),
                  r.get("result"), r["status"], flush=True)
    done = [r for r in rows if r["status"] == "done"]
    print(f"{a.arm}：正確 {sum(r['ok'] for r in done)}/{len(done)}，沒跑 {len(rows) - len(done)}")
    (IT / "runs" / "trigger" / f"results_{a.arm}.json").write_text(
        json.dumps(sorted(rows, key=lambda r: (r["case"], str(r.get("model")), str(r.get("rep")))), ensure_ascii=False, indent=1),
        encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
