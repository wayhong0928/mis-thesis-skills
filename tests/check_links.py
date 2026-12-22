# -*- coding: utf-8 -*-
"""檢查 README 與 plugin 裡的網址打不打得開，含頁內錨點。用法：python tests/check_links.py（要連網，不在單元測試裡跑）"""
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
OWN = "wayhong0928"  # 只查維護者自己的網站與 repo，期刊網站常擋自動連線


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    where = {}
    for f in [*ROOT.glob("README*.md"), *(ROOT / "plugins").rglob("*.md")]:
        for u in re.findall(r"https?://[^\s)>\]\"'`，。、）]+", f.read_text(encoding="utf-8")):
            if OWN in u:
                where.setdefault(u, set()).add(f.relative_to(ROOT).as_posix())

    def check(u):
        url, _, anchor = u.partition("#")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "link-check"})
            html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
        except (urllib.error.URLError, OSError) as e:
            return u, f"打不開：{e}"
        ids = {unescape(x) for x in re.findall(r"\b(?:id|name)=[\"']([^\"']+)", html)}
        return u, "" if not anchor or unquote(anchor) in ids else "頁面在，找不到錨點"

    with ThreadPoolExecutor(8) as ex:
        bad = [(u, m) for u, m in ex.map(check, sorted(where)) if m]
    for u, m in bad:
        print(f"{u}\n  {m}（{'、'.join(sorted(where[u]))}）")
    print(f"查了 {len(where)} 個網址，{len(bad)} 個有問題")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
