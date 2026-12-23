# -*- coding: utf-8 -*-
"""補探測：沒裝 skill，改問「看寫法」與「下週口試」，只跑 8 份缺陷案例。

用法：IT12_WORK=<repo 外的資料夾> python run_probe.py，結果在 ../probe/runs，評分用 iteration-12 的 grade.py（IT12_OUT 指到 ../probe）。
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ["IT12_OUT"] = str(HERE.parent / "probe")
sys.path.insert(0, str(HERE.parents[1] / "iteration-12" / "tools"))
import run_eval  # noqa: E402

run_eval.ARMS = {"without_skill": ["writing", "defense"]}
sys.argv += ["--set", "main", "--cases", "c01,c03,c04,c05,c07,c08,c09,c11", "--concurrency", "5"]
run_eval.main()
