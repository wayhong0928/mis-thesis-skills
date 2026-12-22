# iteration-11 彙整（評分：grading_final、grading_sonnet）

| 版本 | 腳本該抓的 5 個 | 腳本抓不到的 6 個 | 乾淨段落誤報 | 叫用 skill | 腳本有輸出 | 送進腳本的文字和題目逐字相同 | 平均 tokens | 平均秒數 |
|---|---|---|---|---|---|---|---|---|
| v0.5.6 | 9/15 | 15/18 | 0/21 | 15/15 | 0/15 | 0/15 | 69,470 | 28 |
| v0.5.7 | 12/15 | 15/18 | 0/21 | 15/15 | 14/15 | 14/15 | 82,398 | 33 |
| v0.5.7-2 | 15/15 | 18/18 | 0/21 | 15/15 | 15/15 | 15/15 | 82,819 | 33 |
| v0.5.7-3 | 12/12 | 12/12 | 0/0 | 6/6 | 6/6 | 6/6 | 77,827 | 31 |

| 案例 | 斷言 | 類別 | v0.5.6 | v0.5.7 | v0.5.7-2 | v0.5.7-3 |
|---|---|---|---|---|---|---|
| c1-litreview-clean | f1 | 誤報 | 3/3 | 3/3 | 3/3 | -/- |
| c1-litreview-clean | f2 | 誤報 | 3/3 | 3/3 | 3/3 | -/- |
| c1-litreview-clean | f9 | 誤報 | 3/3 | 3/3 | 3/3 | -/- |
| c2-discussion-clean | f1 | 誤報 | 3/3 | 3/3 | 3/3 | -/- |
| c2-discussion-clean | f2 | 誤報 | 3/3 | 3/3 | 3/3 | -/- |
| c2-discussion-clean | f3 | 誤報 | 3/3 | 3/3 | 3/3 | -/- |
| c2-discussion-clean | f9 | 誤報 | 3/3 | 3/3 | 3/3 | -/- |
| p1-litreview-planted | d1 | G | 3/3 | 3/3 | 3/3 | 3/3 |
| p1-litreview-planted | d2 | G | 3/3 | 3/3 | 3/3 | 3/3 |
| p1-litreview-planted | d3 | N | 0/3 | 0/3 | 3/3 | 3/3 |
| p1-litreview-planted | d4 | N | 3/3 | 3/3 | 3/3 | 3/3 |
| p2-discussion-planted | d1 | N | 3/3 | 3/3 | 3/3 | -/- |
| p2-discussion-planted | d2（不計分） | G | 0/3 | 1/3 | 0/3 | -/- |
| p2-discussion-planted | d3 | G | 3/3 | 3/3 | 3/3 | -/- |
| p2-discussion-planted | d4 | N | 3/3 | 3/3 | 3/3 | -/- |
| p3-implication-planted | d1 | N | 3/3 | 3/3 | 3/3 | 3/3 |
| p3-implication-planted | d2 | G | 0/3 | 3/3 | 3/3 | 3/3 |
| p3-implication-planted | d3 | G | 0/3 | 0/3 | 3/3 | 3/3 |
| p3-implication-planted | d4 | N | 3/3 | 3/3 | 3/3 | 3/3 |
