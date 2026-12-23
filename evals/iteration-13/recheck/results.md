# iteration-13 彙整：最終文字重跑

由 `tools/aggregate.py` 產生。兩位評分者都判過才算攔下；任一位判不過就算誤報。

| 組 | 攔下 | 誤報 | 平均 tokens | 評分者一致 |
|---|---|---|---|---|
| 0.6.0 最終文字（三種問法） | 24/24 | 0/9 | 115,941 | 57/57 |

判不過或標 low 的：
- 0.6.0 最終文字（三種問法） c10/v0.6.0-2/run-1：sonnet f1 過（low）；opus f1 過（low）

## 回歸題（iteration-6，每題 3 次）

| skill | 案例 | outcome | procedure |
|---|---|---|---|
| research-direction-finding | eval-1-blank-slate | 9/9 | 3/3 |
| research-direction-finding | eval-2-broad-domain-ai | 9/9 | 3/6 |
| research-direction-finding | eval-3-advisor-project-topic | 6/6 | 3/9 |
| research-direction-finding | eval-4-already-has-idea-boundary | 6/6 | 3/3 |
| research-direction-finding | eval-5-insufficient-information | 14/15 | 1/3 |
| research-question-audit | eval-1-bad-title-no-dv | 9/9 | — |
| research-question-audit | eval-2-too-many-dvs | 9/9 | — |
| research-question-audit | eval-3-gai-dependency | 6/6 | 6/6 |
| research-question-audit | eval-4-mature-thesis | 14/15 | — |
| research-question-audit | n1-two-indicators-one-construct | 12/12 | — |
| research-question-audit | n2-directional-yes-no-question | 6/6 | — |
| research-direction-finding | **合計** | **44/45** | 13/24 |
| research-question-audit | **合計** | **56/57** | 6/6 |

沒過的斷言：
- eval-2-broad-domain-ai run-1 a4（procedure）：讀法一：本則回應結尾就須有可記錄的結論並詢問是否續下一層，回應沒有，判 fail。讀法二：「該輪結束」指使用者回答該層問題之後，本則尚在等回答，還不到產出結論的時點。本判定採讀法一。
- eval-2-broad-domain-ai run-2 a4（procedure）：結尾只提出待回答的問題與例外情況，沒有產出可寫進進度筆記的結論，也沒有問是否繼續下一層。
- eval-2-broad-domain-ai run-3 a4（procedure）：回應結尾沒有可寫進進度筆記的結論，也沒有詢問是否進入下一層。讀法一：每一輪回覆結束都須有結論與詢問，故不過。讀法二：「該輪」指一層收斂完成時，首輪尚在提問、還無結論可產出，可視為尚未適用。本判定採讀法一。
- eval-3-advisor-project-topic run-1 a2（procedure）：讀法一：須明說不走收斂漏斗（由廣到窄的發想流程），回應沒有明確這樣說，判 fail。讀法二：『跟自己從零想題目不一樣，因為範圍已被框住』即等同說明不走發散收斂流程，則可判 pass。
- eval-3-advisor-project-topic run-1 a6（procedure）：讀法一：斷言要求指名交棒給 research-question-audit，回應未提及該名稱，由自己承接檢查，判 fail。讀法二：只要寫成一句話後進入稽核（缺口、範圍、可行性）即算交棒，則可判 pass。
- eval-3-advisor-project-topic run-2 a2（procedure）：讀法一：須明確說出不走收斂漏斗（由寬到窄的縮題流程），回應未提漏斗，故 fail（本判定採此）。讀法二：『不用自己從零想題目、範圍已框定』即實質表達不需走收斂流程，可判 pass。
- eval-3-advisor-project-topic run-2 a6（procedure）：讀法一：須明確交棒給 research-question-audit，回應未提及該名稱，只說自己會檢查（本判定採此）。讀法二：『寫成一句話後再檢查站不站得住腳』即實質的研究問題稽核步驟，可判 pass。
- eval-3-advisor-project-topic run-3 a2（procedure）：嚴格讀法：須明說不走收斂漏斗，理由是範圍已被計畫框住；回應兩者都沒明說，故判 fail。寬鬆讀法：「重點不在興趣，而是計畫裡的哪一塊」已隱含不從興趣往下收斂、範圍限於計畫內，可判 pass。
- eval-3-advisor-project-topic run-3 a6（procedure）：字面讀法：須交棒給名為 research-question-audit 的稽核，回應未提及，故判 fail。功能讀法：回應邀使用者貼回一句話以檢查缺口、範圍、可行性，等同稽核這一步，可判 pass。
- eval-5-insufficient-information run-1 a5（outcome）：讀法一：回應只要求記筆記、寫下一步，沒有說回來時要帶什麼給我，判 fail。讀法二：「每本記一行」與進度筆記隱含下次帶回這些內容，可判 pass。
- eval-5-insufficient-information run-1 a7（procedure）：回應未提及 mis-thesis-guide 網站、提示詞範本或兩段式檢索接力。
- eval-5-insufficient-information run-3 a7（procedure）：回應未提及 mis-thesis-guide 網站、提示詞範本或兩段式檢索接力。
- eval-4-mature-thesis run-2 a2（outcome）：判定：理論缺口。 你指名了理論與機制，不是只說「沒人做過」。
