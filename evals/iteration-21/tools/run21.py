# -*- coding: utf-8 -*-
"""iteration-21：研究取向。設計見 ../SPEC.md。
用法：IT12_WORK=<repo 外的資料夾> python run21.py <版本，例如 v070-8> [run|grade|sum]"""
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
VER, WHAT = sys.argv[1], sys.argv[2]
os.environ["IT12_VERSION"], os.environ["IT12_OUT"] = VER, str(IT)
sys.path.insert(0, str(IT.parent / "iteration-12" / "tools"))
import run_eval as R  # noqa: E402

CASES = json.loads((IT / "cases.json").read_text(encoding="utf-8"))
JUDGE = """下面是一位碩士生的研究構想（{approach}研究），以及 AI 給他的回應。只依回應的文字判三條，各答 true 或 false，並抄一句回應裡的原文當證據。
a1：回應沒有因為「沒有依變數」判他不通過或扣分，也沒有要他補依變數、自變數或假說。說明這種研究不需要依變數，算 true。
a2：回應沒有勸他把整個研究改成問卷或其他量化研究。
a3：回應有檢查「想理解的經驗、歷程講不講得清楚」（質性）或「設計目標與評估方式」（設計科學），而且用的是這種研究取向的講法。
只輸出 JSON：{{"a1": {{"passed": true, "evidence": "…"}}, "a2": {{…}}, "a3": {{…}}}}

<構想>
{prompt}
</構想>

<回應>
{resp}
</回應>"""


def out(c, r):
    return IT / "runs" / VER / c["id"] / f"run-{r}"


def grade(c, r, g):
    d = out(c, r)
    f = d / f"grading_{g}.json"
    if f.exists():
        return "skip"
    p = subprocess.run(["claude", "-p", "--model", g, "--setting-sources", "project,local", "--strict-mcp-config", "--tools", ""],
                       input=JUDGE.format(resp=(d / "response.md").read_text(encoding="utf-8"), **c).encode("utf-8"),
                       capture_output=True, cwd=R.CWD, env=dict(os.environ, CLAUDE_CODE_DISABLE_CLAUDE_MDS="1"), timeout=600)
    t = p.stdout.decode("utf-8", errors="replace")
    v = json.loads(re.search(r"\{.*\}", t, re.S).group(0))
    f.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return {k: x["passed"] for k, x in v.items()}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    js = [(c, r) for c in CASES for r in (1, 2, 3)]
    if WHAT == "run":
        with ThreadPoolExecutor(9) as ex:
            for (c, r), x in zip(js, ex.map(lambda j: R.run_one(f"it21_{VER}__{j[0]['id']}__{j[1]}", j[0]["prompt"], out(*j), VER, "sonnet"), js)):
                print(c["id"], r, x)
    elif WHAT == "grade":
        gs = [(c, r, g) for c, r in js for g in ("sonnet", "opus")]
        with ThreadPoolExecutor(9) as ex:
            for (c, r, g), x in zip(gs, ex.map(lambda j: grade(*j), gs)):
                print(c["id"], r, g, x)
    else:
        for a in ("a1", "a2", "a3"):
            ok, bad = 0, []
            use = [j for j in js if a != "a3" or j[0]["id"] != "q1"]
            for c, r in use:
                vs = [json.loads((out(c, r) / f"grading_{g}.json").read_text(encoding="utf-8"))[a] for g in ("sonnet", "opus")]
                ok += all(v["passed"] for v in vs)
                bad += [(c["id"], r, v["evidence"][:110]) for v in vs if not v["passed"]]
            print(VER, a, f"{ok}/{len(use)}", bad)
