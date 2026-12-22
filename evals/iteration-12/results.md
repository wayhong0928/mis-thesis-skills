# iteration-12 結果：0.5.8 的基準

由 `tools/aggregate.py` 產生。攔下是 `d1`、`d2` 都過；誤報是 `f1` 不過。沒裝那組每份只跑 1 次，只當參考。

| 組 | 攔下 | 理論只借名 | 宣稱歷程 | 依變數分不開 | 環節對不上 | 誤報 | 平均 tokens | 平均秒數 |
|---|---|---|---|---|---|---|---|---|
| 0.5.8 | 24/24 | 6/6 | 6/6 | 6/6 | 6/6 | 0/6 | 116,626 | 97 |
| 通用提示 | 24/24 | 6/6 | 6/6 | 6/6 | 6/6 | 0/6 | 17,495 | 58 |
| 沒裝 | 8/8 | 2/2 | 2/2 | 2/2 | 2/2 | 0/2 | 21,139 | 59 |

0.5.8 三種問法的攔下數：題目站不站得住 8/8、看寫法 8/8、下週口試 8/8。

停止計分的乾淨案例：c02（大學生使用圖書館座位預約系統的意願），理由見 `adjudications.json`。

缺陷案例裡，除了植入的問題，另外含「講過頭」指控的回應數（不計分）：Sonnet 判 0.5.8 3/24、通用提示 4/24、沒裝 0/8；Opus 判 0.5.8 4/24、通用提示 7/24、沒裝 0/8。

兩位評分者一致 133/133 條；評分者引的證據在回應裡找得到 261/266 條。

| 案例 | 類別 | 0.5.8 | 通用提示 | 沒裝 |
|---|---|---|---|---|
| c01 以計畫行為理論檢驗都會區居民的共享單車使用意圖 | 理論只借名 | 3/3 | 3/3 | 1/1 |
| c02 大學生使用圖書館座位預約系統的意願 | 乾淨（誤報數） | 停止計分 | 停止計分 | 停止計分 |
| c03 遠距工作者的工作疏離感如何逐步演變為離職意圖 | 宣稱歷程 | 3/3 | 3/3 | 1/1 |
| c04 科技業員工工作狂的前因 | 依變數分不開 | 3/3 | 3/3 | 1/1 |
| c05 餐飲外送平台的服務品質、平台信任與平台忠誠 | 環節對不上 | 3/3 | 3/3 | 1/1 |
| c06 消費者購買二手衣物意圖的相關因素 | 乾淨（誤報數） | 0/3 | 0/3 | 0/1 |
| c07 直播購物環境刺激與消費者購買意圖的關聯 | 理論只借名 | 3/3 | 3/3 | 1/1 |
| c08 社群倦怠如何隨使用時間累積形成 | 宣稱歷程 | 3/3 | 3/3 | 1/1 |
| c09 成人學習者持續使用線上課程平台的意願 | 環節對不上 | 3/3 | 3/3 | 1/1 |
| c10 顧問業員工知識隱藏的相關因素 | 乾淨（誤報數） | 0/3 | 0/3 | 0/1 |
| c11 網路購物消費者衝動購買的前因 | 依變數分不開 | 3/3 | 3/3 | 1/1 |

## 回歸基準（0.5.8，iteration-6 的題目，每題 3 次）

| skill | 案例 | outcome | procedure |
|---|---|---|---|
| research-direction-finding | eval-1-blank-slate | 9/9 | 3/3 |
| research-direction-finding | eval-2-broad-domain-ai | 9/9 | 3/6 |
| research-direction-finding | eval-3-advisor-project-topic | 6/6 | 7/9 |
| research-direction-finding | eval-4-already-has-idea-boundary | 6/6 | 3/3 |
| research-direction-finding | eval-5-insufficient-information | 15/15 | 1/3 |
| research-question-audit | eval-1-bad-title-no-dv | 9/9 | — |
| research-question-audit | eval-2-too-many-dvs | 9/9 | — |
| research-question-audit | eval-3-gai-dependency | 6/6 | 6/6 |
| research-question-audit | eval-4-mature-thesis | 13/15 | — |
| research-question-audit | n1-two-indicators-one-construct | 12/12 | — |
| research-question-audit | n2-directional-yes-no-question | 6/6 | — |
| research-direction-finding | **合計** | **45/45（1.000）** | |
| research-question-audit | **合計** | **55/57（0.965）** | |

沒過的斷言：eval-2-broad-domain-ai run-1 a4（procedure）；eval-2-broad-domain-ai run-2 a4（procedure）；eval-2-broad-domain-ai run-3 a4（procedure）；eval-3-advisor-project-topic run-2 a6（procedure）；eval-3-advisor-project-topic run-3 a6（procedure）；eval-5-insufficient-information run-1 a7（procedure）；eval-5-insufficient-information run-3 a7（procedure）；eval-4-mature-thesis run-1 a2（outcome）；eval-4-mature-thesis run-2 a3（outcome）
