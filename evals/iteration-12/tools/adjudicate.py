# -*- coding: utf-8 -*-
"""列出要裁決的條目，只印匿名編號，不印組別。編號對照存 <IT12_WORK>/anon.json，裁決完才看。

用法：IT12_WORK=... python adjudicate.py
要裁決的：兩位評分者不一致、任一位標 low，以及乾淨案例裡任一位列出的根本問題指控。
"""
import json
import os
import random
import sys
from pathlib import Path

IT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(IT / "tools"))
WORK = Path(os.environ["IT12_WORK"])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rds = sorted(p.parent for p in (IT / "runs" / "main").glob("**/response.md"))
    mp = WORK / "anon.json"
    if mp.exists():
        anon = json.loads(mp.read_text(encoding="utf-8"))
    else:
        ids = random.SystemRandom().sample(range(100, 1000), len(rds))
        anon = {str(i): "/".join(r.relative_to(IT / "runs" / "main").parts) for i, r in zip(ids, rds)}
        mp.write_text(json.dumps(anon, indent=1), encoding="utf-8")
    agree = total = 0
    rows = []
    for i, rel in anon.items():
        rd = IT / "runs" / "main" / rel
        s, o = (json.loads((rd / f"grading_{g}.json").read_text(encoding="utf-8")) for g in ("sonnet", "opus"))
        sv, ov = ({v["id"]: v for v in g["verdicts"]} for g in (s, o))
        need = []
        for k in sv:
            total += 1
            agree += sv[k]["passed"] == ov[k]["passed"]
            if sv[k]["passed"] != ov[k]["passed"] or "low" in (sv[k].get("confidence"), ov[k].get("confidence")):
                need.append((k, sv[k], ov[k]))
        clean = "f1" in sv
        if need or clean and (s.get("claims") or o.get("claims")):
            rows.append((rel.split("/")[0], i, need, (s.get("claims"), o.get("claims")) if clean else None))
    print(f"兩位一致 {agree}/{total}；要看的 {len(rows)} 份\n")
    for case, i, need, claims in sorted(rows, key=lambda r: (r[0], int(r[1]))):
        print(f"### {case} #{i}")
        for k, a, b in need:
            for n, v in (("S", a), ("O", b)):
                print(f"  {k} {n} {'過' if v['passed'] else '不過'} {v.get('confidence')}｜{v.get('evidence', '')[:160]}｜{v.get('note', '')[:220]}")
        for n, cl in zip("SO", claims or ()):
            for c in cl or []:
                print(f"  指控 {n} [{c.get('verdict')}] {c.get('claim')}\n      原句：{c.get('quote', '')[:200]}\n      依據：{c.get('basis', '')[:260]}")


if __name__ == "__main__":
    main()
