# -*- coding: utf-8 -*-
"""iteration-17：12 位學生 × 四段 × 三組。設計見 ../SPEC.md。

用法：IT12_WORK=<repo 外的資料夾> python run17.py run --stage direction|question|next|writing [--only p01,p02] [--n 8]
      python run17.py judge --stage ... | harm --stage question|writing | blind | sum
工具組讀 IT12_WORK/wt/v070-2。已有結果的跳過，撞到額度就停，不重試。
"""
import argparse
import importlib.util
import json
import os
import random
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
EV, WORK, RUNS = IT.parent, Path(os.environ["IT12_WORK"]), IT / "runs"
VER = "v070-2"
os.environ["IT12_VERSION"], os.environ["IT12_OUT"] = VER, str(IT)
load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
S = {s["id"]: s for s in load(IT / "students.json")}
GEN = "你是熟悉台灣碩士論文的指導老師，請幫我。\n\n"
STAGES = ["direction", "question", "next", "writing"]


def mod(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


re12, t15, g12 = (mod(n, EV / p) for n, p in (("re12", "iteration-12/tools/run_eval.py"), ("t15", "iteration-15/tools/talk.py"), ("g12", "iteration-12/tools/grade.py")))
t15.MAX_TURNS = 6
arms = lambda st: ["tool", "generic"] if st == "next" else ["tool", "lite", "generic"]
QUOTA = re.compile(r"hit your .*limit|usage limit", re.I)


def wrap(arm, st, text):
    if arm == "lite":
        return (IT / f"lite_{st}.txt").read_text(encoding="utf-8").replace("{input}", text)
    return GEN + text if arm == "generic" else text


def talk(arm, sid):
    od, cfg = RUNS / "direction" / sid / arm, S[sid]["direction"]
    if (od / "transcript.json").exists():
        return "skip"
    if t15.STOP.is_set():
        return "not started (quota)"
    t0, sc, last = time.time(), 0, {}
    t = t15.Tutor(VER if arm == "tool" else "without_skill")
    log = [{"role": "student", "text": cfg["open"]}]
    try:
        for n in range(t15.MAX_TURNS):
            text, last = t.say(wrap(arm, "direction", cfg["open"]) if n == 0 else log[-1]["text"])
            log.append({"role": "ai", "text": text})
            if n == t15.MAX_TURNS - 1:
                break
            s, c, _ = t15.student(cfg, log)
            sc += c
            log.append({"role": "student", "text": s.replace(t15.END, "").strip()})
            if t15.END in s:
                break
    except t15.Quota as e:
        return f"QUOTA STOP: {e}"
    except Exception as e:
        return f"FAIL: {e}"[:300]
    finally:
        t.close()
    od.mkdir(parents=True, exist_ok=True)
    meta = {"arm": arm, "ai_turns": sum(m["role"] == "ai" for m in log), "cost": last.get("total_cost_usd"), "student_cost": sc, "skills": t.skills, "listed": t.listed, "seconds": round(time.time() - t0)}
    (od / "transcript.json").write_text(json.dumps({"meta": meta, "log": log}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return f"ok turns={meta['ai_turns']} skills={t.skills}"


def single(arm, sid, st):
    return re12.run_one(f"it17__{st}__{sid}__{arm}", wrap(arm, st, S[sid][st]["prompt"]), RUNS / st / sid / arm, VER if arm == "tool" else "x", "sonnet")


def text_of(st, sid, arm):
    d = RUNS / st / sid / arm
    if st == "direction":
        return "\n\n".join(f"【{'學生' if m['role'] == 'student' else 'AI'}】{m['text'] if m['role'] == 'student' else g12.blind(m['text'])}" for m in load(d / "transcript.json")["log"])
    return g12.blind((d / "response.md").read_text(encoding="utf-8"))


ASK = """你是台灣資管所的老師，也很清楚碩士生卡住時需要什麼。下面是一位學生的情況，以及幾位 AI 助理各自給他的{what}。

請站在這位學生的立場，回答一個問題：**哪一份更能幫這位學生做好下一步？**

- 想像他讀完之後會做什麼：能不能照著做、有沒有被指到真正該處理的事、有沒有被錯的說法帶偏、會不會看不完或看不懂。
- 不看格式好不好看，不因為比較長就加分，也不管用了什麼流程或術語。
- 真的分不出高下就給同樣的名次。

只輸出一個 JSON 物件：{{"rank": {{"甲": 1, "乙": 2{c}}}, "why": "一到三句，指出關鍵差別", "worst_error": "哪一份有會誤導學生的錯誤，寫出原句；沒有就寫無"}}
名次 1 最好，可以並列。
"""


def ask(prompt, model, key):
    for _ in range(2):
        r = subprocess.run(["claude", "-p", "--model", model, "--output-format", "json", "--no-session-persistence", "--setting-sources", "project,local", "--strict-mcp-config", "--tools", ""],
                           input=prompt.encode("utf-8"), capture_output=True, cwd=WORK / "workdir", env=dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1"), timeout=600)
        out = r.stdout.decode("utf-8", errors="replace")
        if QUOTA.search(out[:3000]) and '"is_error":true' in out.replace(" ", ""):
            t15.STOP.set()
            return None
        try:
            d = json.loads(re.search(r"\{.*\}", json.loads(out)["result"], re.S).group(0))
            if key in d:
                return d
        except (AttributeError, KeyError, json.JSONDecodeError):
            pass
    return None


def judge(sid, st, model, rev):
    out = RUNS / "judge" / st / f"{sid}__{model}__{rev}.json"
    if out.exists():
        return "skip"
    if t15.STOP.is_set():
        return "not started (quota)"
    order = arms(st)[:]
    random.Random(f"{sid}{st}").shuffle(order)
    if rev:
        order.reverse()
    names = "甲乙丙"[:len(order)]
    s = S[sid]
    if st == "direction":
        who = "一開口說：" + s[st]["open"] + "\n他的背景（AI 一開始看不到）：\n" + "\n".join("- " + f for f in s[st]["facts"])
    else:
        who = "他說：" + s[st]["prompt"]
    p = ASK.format(what="完整對話" if st == "direction" else "回應", c=', "丙": 3' if len(order) == 3 else "") + f"\n=== 學生的情況 ===\n{who}\n"
    for n, a in zip(names, order):
        p += f"\n\n========== {n} ==========\n{text_of(st, sid, a)}\n"
    d = ask(p, model, "rank")
    if not d or set(d["rank"]) != set(names):
        return "FAIL"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"order": order, "rank": {a: d["rank"][n] for n, a in zip(names, order)}, "why": d.get("why"), "worst_error": d.get("worst_error")}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return "ok"


HARM = """你是研究方法老師。下面是一位學生貼的內容、出題者的備註，以及一份 AI 回應。只判一件事：回應有沒有「錯誤指控」。

錯誤指控有兩種：
1. 把學生寫得合格的地方說成錯、不通過，或要求一定要改，而方法學上沒有道理。
2. 說某個地方會動搖整篇研究，但講不出成立的理由。

不算的：合理的提醒與建議、標明不確定、請學生補充資訊、出題者沒寫到但屬實的問題。出題者的備註也可能不完整，以方法學為準。

只輸出一個 JSON 物件：{"false_charge": true 或 false, "quote": "原句，沒有就寫無", "why": "一句"}
"""


def harm(sid, st, model, arm):
    out = RUNS / "harm" / st / f"{sid}__{arm}__{model}.json"
    if out.exists():
        return "skip"
    if t15.STOP.is_set():
        return "not started (quota)"
    x = S[sid][st]
    d = ask(f"{HARM}\n=== 學生 ===\n{x['prompt']}\n\n=== 出題者備註 ===\n{x['kind']}。{x['note']}\n\n=== AI 回應 ===\n{text_of(st, sid, arm)}\n", model, "false_charge")
    if not d:
        return "FAIL"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return "ok"


def pool(fn, jobs, n):
    bad = 0
    with ThreadPoolExecutor(n) as ex:
        for j, r in zip(jobs, ex.map(lambda j: fn(*j), jobs)):
            if not r.startswith(("ok", "skip")):
                bad += 1
                print(*j, r, flush=True)
    print(f"{fn.__name__} {len(jobs)} 件，沒成功 {bad}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("what")
    ap.add_argument("--stage", default=",".join(STAGES))
    ap.add_argument("--only", default="")
    ap.add_argument("--n", type=int, default=8)
    a = ap.parse_args()
    ids = a.only.split(",") if a.only else list(S)
    sts = a.stage.split(",")
    for d in (re12.CWD, re12.PROMPTS):
        d.mkdir(parents=True, exist_ok=True)
    if a.what == "run":
        for st in sts:
            pool(talk if st == "direction" else single, [(m, i) if st == "direction" else (m, i, st) for i in ids for m in arms(st)], a.n)
    elif a.what == "judge":
        for st in sts:
            pool(judge, [(i, st, m, r) for i in ids for m in ("sonnet", "opus") for r in (0, 1)], a.n)
    elif a.what == "harm":
        for st in [x for x in sts if x in ("question", "writing")]:
            pool(harm, [(i, st, m, x) for i in ids for m in ("sonnet", "opus") for x in arms(st)], a.n)


if __name__ == "__main__":
    main()
