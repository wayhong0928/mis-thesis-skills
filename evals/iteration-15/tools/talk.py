# -*- coding: utf-8 -*-
"""多輪對話：學生（模型扮演）和受測模型輪流講。

用法：IT12_WORK=<repo 外的資料夾> python talk.py --arm v060-3|without_skill --out <runs 下的資料夾名> [--students s1-blank,...] [--runs 1,2]
外掛讀 IT12_WORK/wt/<arm>/plugins/thesis-toolkit。已有 transcript.json 的會跳過。撞到額度就停。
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
WORK = Path(os.environ["IT12_WORK"])
CWD = WORK / "workdir"
ENV = dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1")
ISO = ["--setting-sources", "project,local", "--strict-mcp-config", "--no-session-persistence"]
MAX_TURNS, END = 8, "[結束]"
STOP = threading.Event()
load = lambda p: json.loads(p.read_text(encoding="utf-8"))
# 扮演學生的模型出過兩種狀況：冒韓文、把扮演說明一起貼出來。任一種就丟掉重講，最多 6 次，次數記在 meta
BAD = re.compile("[\\uac00-\\ud7a3\\u1100-\\u11ff\\u3040-\\u30ff\\u0400-\\u04ff]|扮演|劇本|設定裡|學生知道的|學生的下一句|學生回了|只演一次|^這是第.輪|【(學生|AI)】")

STUDENT = """你在扮演一個台灣的碩士生，正在跟 AI 助理討論論文方向。照下面的設定回話，只輸出學生要說的話，不加說明。

你知道的事：
{facts}

接下來怎麼演：{later}

規則：
- 只說設定裡有的事。被問到設定沒有的，就說不知道或不確定，不要自己編。
- 不要主動幫 AI 推進，也不要替它指出流程的問題。它給選項，就照設定裡你比較在意的那個挑。
- 只用台灣的繁體中文，回話像聊天，通常一到四句。{style}
- 帶作業回來只演一次。之後 AI 又給一份要離開對話才能做的作業，或你已經拿到一句自己認得的研究想法、而且 AI 沒有再問你問題，就簡短道謝，最後加上 {end}。

到目前為止的對話：
{log}

請寫出學生的下一句話。"""


class Quota(Exception):
    pass


def check(res):
    text = (res or {}).get("result") or ""
    if res and "limit" in text[:300].lower() and (res.get("is_error") or len(text) < 300):
        STOP.set()
        raise Quota(text[:200])
    if not res or res.get("is_error") or not text:
        raise RuntimeError(str(res)[:500])
    return text


def student(cfg, log):
    lines = "\n\n".join(f"【{'學生' if m['role'] == 'student' else 'AI'}】{m['text']}" for m in log)
    p = STUDENT.format(facts="\n".join("- " + f for f in cfg["facts"]), later=cfg["later"], style=cfg["style"], end=END, log=lines)
    cost, thrown = 0, []
    for _ in range(6):
        r = subprocess.run(["claude", "-p", "--model", "sonnet", "--output-format", "json", "--tools", ""] + ISO,
                           input=p.encode("utf-8"), capture_output=True, cwd=CWD, env=ENV, timeout=300)
        res = json.loads(r.stdout.decode("utf-8", errors="replace"))
        s = check(res).strip()
        cost += res.get("total_cost_usd") or 0
        if not BAD.search(s):
            return s, cost, thrown
        thrown.append(s)
    raise RuntimeError("學生連續 6 次講出不該講的話：" + thrown[-1][:100])


class Tutor:
    def __init__(self, arm):
        cmd = ["claude", "-p", "--model", "sonnet", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
               "--tools", "Skill,Read,Glob,Grep,Bash", "--allowedTools", "Skill,Read,Glob,Grep"] + ISO
        if arm != "without_skill":
            cmd += ["--plugin-dir", str(WORK / "wt" / arm / "plugins" / "thesis-toolkit")]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=CWD, env=ENV)
        self.skills, self.files, self.listed = [], [], []

    def say(self, text):
        msg = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": text}]}}
        self.p.stdin.write((json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8"))
        self.p.stdin.flush()
        for raw in self.p.stdout:
            try:
                d = json.loads(raw.decode("utf-8", errors="replace"))
            except json.JSONDecodeError:
                continue
            if d.get("type") == "system" and d.get("subtype") == "init":
                self.listed = [s for s in d.get("skills", []) if "thesis" in s]
            if d.get("type") == "assistant":
                for c in d["message"].get("content", []):
                    if c.get("type") == "tool_use" and c["name"] == "Skill":
                        self.skills.append(c["input"].get("skill"))
                    if c.get("type") == "tool_use" and c["name"] == "Read":
                        self.files.append(Path(c["input"].get("file_path", "")).name)
            if d.get("type") == "result":
                return check(d).strip(), d
        raise RuntimeError("受測端提早結束")

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=60)


def one(arm, name, od):
    if (od / "transcript.json").exists():
        return "skip"
    if STOP.is_set():
        return "not started (quota)"
    cfg, t0, sc, last = load(IT / "students" / f"{name}.json"), time.time(), 0, {}
    redo = []
    t = Tutor(arm)
    log = [{"role": "student", "text": cfg["open"]}]
    try:
        for n in range(MAX_TURNS):
            text, last = t.say(log[-1]["text"])
            log.append({"role": "ai", "text": text})
            if n == MAX_TURNS - 1:
                break
            s, c, x = student(cfg, log)
            sc += c
            redo += x
            log.append({"role": "student", "text": s.replace(END, "").strip()})
            if END in s:
                break
    except Quota as e:
        return f"QUOTA STOP: {e}"
    except Exception as e:
        return f"FAIL: {e}"
    finally:
        t.close()
    od.mkdir(parents=True, exist_ok=True)
    meta = {"arm": arm, "ai_turns": sum(m["role"] == "ai" for m in log), "seconds": round(time.time() - t0), "tutor_cost": last.get("total_cost_usd"),
            "student_cost": round(sc, 4), "skills": t.skills, "files": t.files, "thesis_skills_listed": t.listed, "student_redo": redo}
    (od / "transcript.json").write_text(json.dumps({"meta": meta, "log": log}, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    md = "\n\n".join(f"### {'學生' if m['role'] == 'student' else 'AI'}\n\n{m['text']}" for m in log)
    (od / "transcript.md").write_text(md + "\n", encoding="utf-8", newline="\n")
    return f"ok {meta['seconds']}s ai_turns={meta['ai_turns']} skills={t.skills} cost={(meta['tutor_cost'] or 0) + sc:.2f}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--students", default="")
    ap.add_argument("--runs", default="1,2")
    a = ap.parse_args()
    CWD.mkdir(parents=True, exist_ok=True)
    names = a.students.split(",") if a.students else sorted(p.stem for p in (IT / "students").glob("*.json"))
    js = [(a.arm, n, IT / "runs" / a.out / n / f"run-{r}") for n in names for r in a.runs.split(",")]
    with ThreadPoolExecutor(8) as ex:
        fs = {ex.submit(one, *j): j for j in js}
        for f in as_completed(fs):
            print(fs[f][1], fs[f][2].name, f.result(), flush=True)


if __name__ == "__main__":
    main()
