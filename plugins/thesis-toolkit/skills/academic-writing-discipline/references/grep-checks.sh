#!/usr/bin/env bash
# grep-checks.sh：學術中文寫作的字面檢查。內容在 ../scripts/check_text.py，這支只負責找 Python 來跑。
#
# 用法：
#   bash grep-checks.sh 稿件.docx        也讀 md、txt
#   bash grep-checks.sh 稿件.md --all    「人工判讀」全部列出
#
# 輸出分兩區：「應為空」列出來的就是問題，逐條修正；「人工判讀」要看上下文才知道是不是問題。
# 引用與參考文獻的比對另外跑 ../scripts/check_citations.py。只列位置，不改檔案。

here="$(cd "$(dirname "$0")" && pwd)"
# Git Bash 的 /c/... 路徑，Windows 的 Python 看不懂
command -v cygpath >/dev/null 2>&1 && here="$(cygpath -m "$here")"

if [ $# -eq 0 ]; then
  echo "用法：bash grep-checks.sh 稿件路徑（md、txt、docx）" >&2
  exit 2
fi
for py in python3 python; do
  # Windows 沒裝 Python 時，python3 可能是只會開商店的空殼，先試跑一次
  if "$py" -c "import sys; sys.exit(sys.version_info < (3, 8))" >/dev/null 2>&1; then
    exec "$py" "$here/../scripts/check_text.py" "$@"
  fi
done
echo "沒有檢查：找不到 Python 3.8 以上，請先安裝（https://www.python.org/downloads/）。" >&2
exit 2
