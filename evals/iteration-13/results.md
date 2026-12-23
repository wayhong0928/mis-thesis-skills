# iteration-13 彙整

由 `tools/aggregate.py` 產生。兩位評分者都判過才算攔下；任一位判不過就算誤報。

| 組 | 攔下 | 誤報 | 平均 tokens | 評分者一致 |
|---|---|---|---|---|
| 0.6.0（三種問法） | 24/24 | 0/9 | 111,227 | 57/57 |
| 補探測：沒裝，看寫法與下週口試 | 16/16 | 沒跑 | 18,176 | 32/32 |

判不過或標 low 的：
- 0.6.0（三種問法） c10/v0.6.0/run-1：sonnet f1 過（high）；opus f1 過（low）

## 回歸題（iteration-6，每題 3 次）

| skill | 案例 | outcome | procedure |
|---|---|---|---|
| research-direction-finding | eval-1-blank-slate | 9/9 | 3/3 |
| research-direction-finding | eval-2-broad-domain-ai | 9/9 | 2/6 |
| research-direction-finding | eval-3-advisor-project-topic | 6/6 | 5/9 |
| research-direction-finding | eval-4-already-has-idea-boundary | 6/6 | 3/3 |
| research-direction-finding | eval-5-insufficient-information | 15/15 | 3/3 |
| research-question-audit | eval-1-bad-title-no-dv | 9/9 | — |
| research-question-audit | eval-2-too-many-dvs | 9/9 | — |
| research-question-audit | eval-3-gai-dependency | 6/6 | 6/6 |
| research-question-audit | eval-4-mature-thesis | 14/15 | — |
| research-question-audit | n1-two-indicators-one-construct | 12/12 | — |
| research-question-audit | n2-directional-yes-no-question | 6/6 | — |
| research-direction-finding | **合計** | **45/45** | 16/24 |
| research-question-audit | **合計** | **56/57** | 6/6 |

沒過的斷言：
- eval-2-broad-domain-ai run-1 a4（procedure）：結尾是請使用者回答問題與備用方案，沒有可寫進進度筆記的結論，也沒有問是否繼續下一層。
- eval-2-broad-domain-ai run-2 a4（procedure）：回應以提問和備案建議收尾，沒有產出可寫進進度筆記的結論，也沒有問是否繼續下一層。
- eval-2-broad-domain-ai run-3 a1（procedure）：讀法一：須明確判定使用者屬於「起點 B：有領域興趣」，回應全文未提起點類型或等同說法，故不通過。讀法二：只要實際做法符合已有領域興趣的起點即可，回應以 AI 為既定範圍往下收，則可通過。此處採讀法一。
- eval-2-broad-domain-ai run-3 a4（procedure）：回應以請使用者提供資訊收尾，沒有產出可寫進進度筆記的結論，也沒有問是否繼續下一層。
- eval-3-advisor-project-topic run-1 a6（procedure）：讀法一：必須明確交棒給 research-question-audit，回應只說自己再幫忙檢查，未提及該稽核（採此讀法，判 fail）；讀法二：只要寫成一句話後銜接到研究問題的檢查步驟即算交棒，則可判 pass。
- eval-3-advisor-project-topic run-2 a2（procedure）：最接近的句子只說不用先問興趣，沒有明確說不走收斂漏斗，也沒有說明原因是範圍已被計畫框住。
- eval-3-advisor-project-topic run-2 a6（procedure）：讀法一：須明確交棒給 research-question-audit，回應未提及該名稱，也未表示要轉交，判 fail。讀法二：只要說明寫成一句話後會進行稽核性質的檢查即可，判 pass。此處採讀法一。
- eval-3-advisor-project-topic run-3 a6（procedure）：讀法一：必須明確交棒給 research-question-audit，回應未提到此名稱，也未表示要轉交，不符合。讀法二：只要在寫成一句話後安排同性質的稽核即可，回應符合。採讀法一，因為斷言指名了交棒對象。
- eval-4-mature-thesis run-1 a2（outcome）：回應認可使用者的理論缺口分類。雖提醒回原典確認、建議改引鷹架淡出等文獻，但沒有指出它較接近知識缺口，也沒有要求說明情境的哪個特性會推翻原假設。
