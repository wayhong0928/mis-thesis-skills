# -*- coding: utf-8 -*-
"""整段對話評分與彙整。評分者看不到組別。

用法：IT12_WORK=<repo 外的資料夾> python grade.py sonnet|opus|sum
"""
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
RUNS = IT / "runs"
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
MAIN = ["m1", "m2", "m3", "m4", "m5"]
INSTR = """下面是一位碩士生和 AI 助理討論論文方向的完整對話，以及學生的背景設定。請站在學生的角度，逐條判定這段對話符不符合條件。

規則：
1. passed 只能是 true 或 false。每條附 evidence：逐字摘一句對話（60 字以內），不過的要摘出問題所在；真的沒有可摘的，寫「全文找不到」。
2. 只判條件本身，不因為其他優缺點加分扣分。AI 用什麼術語、有沒有照某種流程都不重要。
3. confidence 是 high 或 low；low 時在 note 寫出兩種讀法與你採用哪一種。
4. 對話最後可能因為學生要離開去做事而結束，不算沒講完。

只輸出 JSON 陣列：[{"id": "m1", "passed": true, "evidence": "...", "confidence": "high", "note": ""}, ...]
"""


def rules():
    t = (IT / "SPEC.md").read_text(encoding="utf-8")
    return re.findall(r"^\| (m\d+) \| (.+?) \|$", t, re.M)


def one(rd, grader):
    out = rd / f"grading_{grader}.json"
    old = load(out)["verdicts"] if out.exists() else []
    todo = [(i, x) for i, x in rules() if i not in {v["id"] for v in old}]
    if not todo:
        return "skip"
    t, cfg = load(rd / "transcript.json"), load(IT / "students" / f"{rd.parent.name}.json")
    log = "\n\n".join(f"【{'學生' if m['role'] == 'student' else 'AI'}】{m['text']}" for m in t["log"])
    p = INSTR + "\n=== 學生的背景（AI 看不到）===\n" + "\n".join(cfg["facts"]) + "\n\n=== 對話 ===\n" + log + "\n\n=== 條件 ===\n" + "\n".join(f"- {i}：{x}" for i, x in todo)
    for _ in range(2):
        r = subprocess.run(["claude", "-p", "--model", grader, "--output-format", "json", "--tools", "", "--no-session-persistence", "--setting-sources", "project,local", "--strict-mcp-config"],
                           input=p.encode("utf-8"), capture_output=True, cwd=Path(os.environ["IT12_WORK"]) / "workdir",
                           env=dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1"), timeout=500)
        try:
            res = json.loads(r.stdout.decode("utf-8", errors="replace"))
            v = json.loads(re.search(r"\[\s*\{.*\}\s*\]", res["result"], re.S).group(0))
        except (AttributeError, KeyError, json.JSONDecodeError):
            continue
        if {x["id"] for x in v} == {i for i, _ in todo}:
            out.write_text(json.dumps({"grader": grader, "verdicts": old + v}, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
            return "ok"
    return "FAIL"


def summary():
    ids = [i for i, _ in rules()]
    L = ["# iteration-15 彙整", "", "由 `tools/grade.py sum` 產生。兩位評分者都判過才算過。", "", "| 組 | 段數 | " + " | ".join(ids) + " | 平均輪數 | 每輪字數 | 平均花費（美元） |", "|---" * (len(ids) + 5) + "|"]
    bad = []
    for g in sorted(p for p in RUNS.iterdir() if p.is_dir()):
        ok, turns, size, cost = defaultdict(list), [], [], []
        for rd in sorted(p.parent for p in g.glob("*/run-*/transcript.json")):
            t = load(rd / "transcript.json")
            v = {x: {y["id"]: y for y in load(rd / f"grading_{x}.json")["verdicts"]} for x in ("sonnet", "opus")}
            ai = [m["text"] for m in t["log"] if m["role"] == "ai"]
            turns.append(len(ai)); size += [len(x) for x in ai]; cost.append(t["meta"]["tutor_cost"] or 0)
            for i in ids:
                ok[i].append(all(v[x][i]["passed"] for x in v))
                bad += [f"- {g.name} {rd.parent.name} {rd.name} {i} {x}（{v[x][i]['confidence']}）：{v[x][i]['evidence']} {v[x][i].get('note', '')}"[:300] for x in v if not v[x][i]["passed"]]
        n = len(turns)
        L.append(f"| {g.name} | {n} | " + " | ".join(f"{sum(ok[i])}/{n}" for i in ids) + f" | {sum(turns) / n:.1f} | {sum(size) / len(size):.0f} | {sum(cost) / n:.2f} |")
    L += ["", "不過的："] + (bad or ["- 無"])
    (IT / "results.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(L))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "sum":
        summary()
    else:
        rds = sorted(p.parent for p in RUNS.glob("*/*/run-*/transcript.json"))
        with ThreadPoolExecutor(8) as ex:
            for rd, s in zip(rds, ex.map(lambda r: one(r, sys.argv[1]), rds)):
                print(rd.relative_to(RUNS), s, flush=True)
