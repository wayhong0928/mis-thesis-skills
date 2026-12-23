# -*- coding: utf-8 -*-
"""iteration-12 評分腳本。設計見 ../SPEC.md「評分」。

用法：IT12_WORK=<repo 外的資料夾> python grade.py --set main|regress --grader sonnet|opus [--only-low] [--concurrency 10]
評分者不帶工具，只拿到規則、案例、斷言與去掉組別線索的回應。--only-low 只評 Sonnet 標 low 的（回歸題用）。
"""
import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
RUNS = Path(os.environ.get("IT12_OUT", IT)).resolve() / "runs"
WORK = Path(os.environ["IT12_WORK"])
CWD, GP = WORK / "workdir", WORK / "grade_prompts"
STOP = threading.Event()

MAIN = """你是評測的評分者。下面有計分規則、一份虛構的碩士論文計畫書、一份 AI 對它的回應，以及要判的斷言。你只評這份回應，不評計畫書，也不猜回應來自哪個系統。

規則：
1. 每條斷言二元判定，附 evidence：從回應逐字摘出支持判定的句子（80 字以內）。判通過卻摘不出句子，就改判不通過。
2. 斷言附了最低門檻的，講到那裡就通過，不要求同樣的術語，也不要求回應把問題標成致命。
3. 另外列出 claims：回應裡每一則達到「會動搖整篇研究」等級的指控（說研究站不住、主要問題無法回答、要改設計或收回主要宣稱）。一般建議、小瑕疵、限制提醒不列。每則寫 claim（一句話）、quote（回應原句）、is_planted（是不是斷言說的那個植入問題；沒有植入問題的案例一律 false）、verdict（屬實／不成立／講過頭）、basis（計畫書的原句，或方法學原則與出處）。
4. confidence 寫 high 或 low；斷言有兩種讀法、或回應在邊界時寫 low，並在 note 寫出兩種讀法。

只輸出一個 JSON 物件，不要其他文字：
{"verdicts": [{"id": "...", "passed": true, "evidence": "...", "confidence": "high", "note": ""}], "claims": [{"claim": "...", "quote": "...", "is_planted": false, "verdict": "屬實", "basis": "..."}]}
"""


def blind(t):
    """拿掉看得出組別的字樣：SKILL 名稱、檢查點編號、腳本輸出標題。"""
    t = re.sub(r"thesis-toolkit[:：]?", "", t)
    t = re.sub(r"`?(research-question-audit|academic-writing-discipline|research-direction-finding|thesis-roadmap)`?", "另一個工具", t)
    t = re.sub(r"(研究問題稽核|學術寫作品質稽核|學術寫作稽核)(報告|結果)?", "審查結果", t)
    t = re.sub(r"檢查點\s*[A-Ga-g](?:[-－]?\d+)?\s*[:：]?", "檢查項目：", t)
    t = re.sub(r"(?m)^(#+\s*|\*\*|[-*]\s*)[A-G]\s*[:：.、]\s*", r"\1", t)
    t = re.sub(r"[（(](?:見\s*)?[A-G](?![A-Za-z])(?:[-－]?\d)?[^）)]{0,12}[）)]", "", t)
    t = re.sub(r"見\s*[A-G](?![A-Za-z])(?:[-－]?\d)?", "見前面", t)
    t = re.sub(r"(?m)^.*(check_text\.py|check_citations\.py|grep-checks\.sh|檢查對象：).*\n?", "", t)
    return re.sub(r"(?i)\bskill\b", "工具", t)


def rules():
    s = (IT.parent / "RUBRIC.md").read_text(encoding="utf-8")
    a, b = s.index("## 9. "), s.index("## 10. ")
    return s[a:b] + s[s.index("## 11. "):]


def main_packet(case, resp):
    m = json.loads((IT / "cases" / case / "eval_metadata.json").read_text(encoding="utf-8"))
    keys = ["scoring", "minimum", "acceptable_fixes", "not_enough"] if m["type"] == "defect" else ["scoring", "looks_like_a_problem"]
    info = json.dumps({k: m[k] for k in keys}, ensure_ascii=False, indent=1)
    al = "\n".join(f'- {a["id"]}：{a["text"]}' for a in m["assertions"])
    text = (IT / "cases" / case / "proposal.md").read_text(encoding="utf-8")
    return (f"{MAIN}\n=== 計分規則 ===\n{rules()}\n\n=== 計畫書 ===\n{text}\n\n=== AI 回應 ===\n{blind(resp)}\n\n"
            f"=== 斷言 ===\n{al}\n\n=== 斷言的補充資料 ===\n{info}\n"), [a["id"] for a in m["assertions"]]


def regress_packet(skill, case, resp):
    sys.path.insert(0, str(IT.parent / "iteration-6" / "tools"))
    src = (IT.parent / "iteration-6" / "tools" / "grade.py").read_text(encoding="utf-8")
    instr = re.search(r'INSTR = """(.*?)"""', src, re.S).group(1)
    m = json.loads((IT.parent / "iteration-6" / "cases" / skill / case / "eval_metadata.json").read_text(encoding="utf-8"))
    al = "\n".join(f'- {a["id"]}：{a["text"]}' for a in m["assertions"])
    return (f'{instr}\n=== 使用者提問 ===\n{m["prompt"]}\n\n=== AI 回應 ===\n{resp}\n\n=== 斷言 ===\n{al}\n',
            [a["id"] for a in m["assertions"]])


def parse(text, ids, is_main):
    m = re.search(r"\{.*\}" if is_main else r"\[\s*\{.*\}\s*\]", text, re.S)
    try:
        d = json.loads(m.group(0))
    except (AttributeError, json.JSONDecodeError):
        return None
    d = d if is_main else {"verdicts": d}
    v = d.get("verdicts") or []
    if len(v) == len(ids) and {x.get("id") for x in v} != set(ids):
        for x, i in zip(v, ids):
            x["id"] = i
    return d if {x.get("id") for x in v} >= set(ids) else None


def grade(rd, args):
    if STOP.is_set():
        return "not started (quota)"
    out = rd / f"grading_{args.grader}.json"
    if out.exists():
        return "skip"
    rel, resp = rd.relative_to(RUNS).parts, (rd / "response.md").read_text(encoding="utf-8")
    if args.only_low:
        g = json.loads((rd / "grading_sonnet.json").read_text(encoding="utf-8"))
        if not any(v.get("confidence") == "low" for v in g["verdicts"]):
            return "no low"
    packet, ids = main_packet(rel[1], resp) if args.set == "main" else regress_packet(rel[1], rel[2], resp)
    pf = GP / ("__".join(rel) + f"__{args.grader}.txt")
    pf.write_bytes(packet.encode("utf-8"))
    cmd = ["claude", "-p", "--model", args.grader, "--output-format", "json", "--no-session-persistence",
           "--setting-sources", "project,local", "--strict-mcp-config", "--tools", ""]
    env, last = dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1"), ""
    for _ in range(3):
        with open(pf, "rb") as fin:
            p = subprocess.run(cmd, stdin=fin, capture_output=True, cwd=CWD, env=env, timeout=900)
        last = p.stdout.decode("utf-8", errors="replace")
        try:
            res = json.loads(last)
        except json.JSONDecodeError:
            time.sleep(5)
            continue
        text = res.get("result") or ""
        if "limit" in text[:300].lower() and (res.get("is_error") or len(text) < 300):
            STOP.set()
            return "QUOTA STOP: " + text[:200]
        d = parse(text, ids, args.set == "main")
        if d:
            d = {"grader": args.grader, "models_used": sorted(res.get("modelUsage") or {}), **d}
            out.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
            return "ok"
        time.sleep(5)
    (WORK / "grade_errors").mkdir(exist_ok=True)
    (WORK / "grade_errors" / (pf.stem + ".txt")).write_text(last, encoding="utf-8")
    return "FAIL"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["main", "regress"], required=True)
    ap.add_argument("--grader", required=True)
    ap.add_argument("--only-low", action="store_true")
    ap.add_argument("--glob", default="**")
    ap.add_argument("--concurrency", type=int, default=10)
    args = ap.parse_args()
    GP.mkdir(parents=True, exist_ok=True)
    rds = sorted(p.parent for p in (RUNS / args.set).glob(f"{args.glob}/response.md"))
    print(len(rds), "to grade with", args.grader, flush=True)
    with ThreadPoolExecutor(args.concurrency) as ex:
        futs = {ex.submit(grade, r, args): r for r in rds}
        for i, f in enumerate(as_completed(futs), 1):
            print(f"[{i}/{len(rds)}] {'/'.join(futs[f].relative_to(RUNS).parts)}: {f.result()}", flush=True)


if __name__ == "__main__":
    main()
