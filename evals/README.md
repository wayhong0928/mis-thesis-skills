# 評測紀錄

三個 SKILL 都用 Anthropic 官方的 [skill-creator](https://github.com/anthropics/skills) 流程跑過評測：設計測試案例、比較「有無 SKILL」兩臂的輸出、逐條斷言評分。各輪的設定與評分方式寫在該輪資料夾的 README 或 SPEC。

## iteration-6（2026-09-28，三個 SKILL）

18 個案例，Sonnet 5 每題 3 次、Opus 5.5 每題 1 次，比較沒裝、0.3.0、0.4.0 三個版本。數字表在專案根目錄的 README；完整設定、逐題數字、評分者一致率（96.4%）與限制，見 [`iteration-6/README.md`](iteration-6/README.md)。

讀那張表時要知道的事：

- 效益主要來自在地規則與「不要把合格的地方判成錯」。沒裝 SKILL 的模型會對已經改好的段落挑出不存在的錯誤、把合格的「影響」判成因果越線、抓不到「判別效度」「模型擬合」這類大陸統計術語，也會在使用者資訊不足時繼續追問。
- Opus 5.5 沒裝 SKILL 也答得不差，差距比 Sonnet 小，但仍有 +0.20 到 +0.35。
- 案例由維護者設計，Opus 每題只跑 1 次，這些數字是方向性觀察，不是穩定的效果估計。

## iteration-7、iteration-8（2026-10-05，只測 academic-writing-discipline）

0.4.1 到 0.4.3 只改了 academic-writing-discipline，另外跑了兩輪：

- [`iteration-7/`](iteration-7/)：13 個案例，Sonnet 每題 3 次、Opus 每題 1 次。0.4.2 有一個副作用：沒有原文時，會在修改稿裡改寫原作者的比較說法，所以沒有發布。0.4.3 修掉之後重測 6 題，其餘 7 題沿用 0.4.2 的結果。合併後的 outcome 通過率，0.4.0 → 0.4.3 是 Sonnet 0.950 → 0.974、Opus 0.985 → 1.000，假陽性 4 → 0、1 → 0。進步主要來自不再把「影響」誤判成因果越線。
- [`iteration-8/`](iteration-8/)：驗證 0.4.1／0.4.2 新規則本身的效益，只跑 Sonnet，每臂 1 到 3 次。三項規則（轉述細節列待核對、範圍對上證據、方法論引用列待核對）0.4.0 試跑時就做到了。表格與版面那一項，判準寬嚴不同，結論也不同，所以無法判定。評測沒有顯示這四項規則讓 0.4.3 比 0.4.0 好。

## iteration-9（2026-10-11，thesis-roadmap 觸發）

[`iteration-9/`](iteration-9/) 只測 0.5.0 新增的 `thesis-roadmap` 會不會被正確叫用、會不會搶走另外三個 SKILL 的觸發，不評輸出品質。11 題，Sonnet 每題 2 次、Opus 1 次：初版 description 31/33，補一句之後 33/33，兩輪的反例都是 18/18。做法、題目與限制見該資料夾的 README。

## iteration-10（2026-10-14，academic-writing-discipline 與 grep 基線）

[`iteration-10/`](iteration-10/) 用兩篇未發表碩論的三段真實文字，植入 12 個錯（grep 抓得到、抓不到的各 6 個），另放 2 段原文當乾淨對照，比較 `grep-checks.sh`、沒裝 skill、0.5.2 三方。Sonnet 每臂每題 3 次。偵測合計 grep 6/12、沒裝 27/36、0.5.2 29/36；grep 抓得到的那 6 個，grep 全中，0.5.2 是 13/18。依事先寫定的規則，判定是「勝過 grep」與「比沒裝方向一致但不足」：skill 的差距集中在大陸用語，語意層的錯沒裝的模型已經抓得到，模型之外仍要跑 grep。另外發現 skill 內部對「值得注意的是」的規則互相矛盾（grep 清單寫應為空，用語檔寫最多 2 次）。案例、回應與評分只留在維護者本機，別人無法重跑。做法與限制見該資料夾的 SPEC 與 VERDICT。

## iteration-11（2026-12-22，academic-writing-discipline 先跑腳本）

[`iteration-11/`](iteration-11/) 沿用 iteration-10 的 5 段，看 0.5.7 改成先跑檢查腳本之後，字面錯誤有沒有補齊。Sonnet 每題 3 次，和 0.5.6 比。第一輪沒達標：腳本該抓的錯 12/15、抓不到的 15/18，原因都在 `SKILL.md` 的指示。修過之後是 15/15 與 18/18（0.5.6 是 9/15 與 15/18），乾淨段落 0 誤報，每次都有腳本輸出；觸發 51/51。之後又改了用語例子和年份規則，最後版本全部重跑，數字相同。進步有一部分來自新補的規則，不全是先跑腳本帶來的；修正是看了失敗才寫的，又用同一批題目重測，數字偏樂觀。做法與限制見該資料夾的 SPEC 與 VERDICT。

## iteration-12（2026-12-23，根本問題的案例）

[`iteration-12/`](iteration-12/) 有 11 份虛構的問卷研究計畫書，8 份各藏一個會動搖整篇研究的問題，3 份沒有。要量的是 SKILL 說不說得出這種問題，以及會不會對沒問題的計畫書誤報。0.5.8 的基準：攔下 24/24、誤報 0/9，和一段通用提示相同，用量是它的 6.7 倍。圖書館座位那份乾淨案例第一版被指出屬實的問題，改過後三組重跑。限制見 [`VERDICT.md`](iteration-12/VERDICT.md)。計分方式見 [`RUBRIC.md`](RUBRIC.md) 第 9 到 11 節。

## iteration-13（2026-12-23，0.6.0 發版前回歸）

[`iteration-13/`](iteration-13/) 用現有題目看 0.6.0 有沒有退步：根本問題攔下 24/24、誤報 0/9，研究問題稽核 56/57，研究方向收斂 45/45，寫作稽核 15/15 與 18/18，觸發 51/51，都不低於前一版。之後又改了幾處說明文字，用最終文字重跑，研究方向收斂是 44/45，少的一條判定是每次執行的起伏，上列其餘數字相同。不計入過關的過程分數從 16/24 降到 13/24，嚴的讀法誤報從 3/9 變 4/9，重跑範圍見 [`VERDICT.md`](iteration-13/VERDICT.md)。另外補問沒裝那組另外兩種問法，也是 16/16，所以 iteration-12 的 8 份缺陷案例分不出有沒有裝 SKILL，之後只當回歸題。

## iteration-14（2026-12-23，難題試水溫）

[`iteration-14/`](iteration-14/) 出了 6 份比較難的題目（只貼一段、大小問題混在一起、改過一次的稿），看沒裝工具的 Sonnet 會不會漏掉根本問題。結果 18 次全抓到，照事先寫好的規則停下來，不做正式比較，也先不加找根本問題的規則。限制見 [`VERDICT.md`](iteration-14/VERDICT.md)。

## iteration-15（2026-12-23，研究方向收斂的多輪對話）

[`iteration-15/`](iteration-15/) 查過程分數為什麼從 17/24 降到 13/24，並第一次測多輪對話：由模型扮演七位學生，和 SKILL 聊到收出題目或該停下來為止。扣分主要是評分條件過時或在考內部用語。另外修了五個流程問題，例如學生還沒有研究想法就出稽核報告。進步和退步都列在[改流程前後對照](iteration-15/compare.md)，原因與限制見 [`VERDICT.md`](iteration-15/VERDICT.md)。

## 每個 SKILL 留著的理由

- `research-direction-finding`：一次收一層；資訊不足時停下來請使用者去讀文獻，沒裝時模型會繼續追問。依據是 iteration-6（0.55 對 0.98，用的是 SKILL 自己的判準）。
- `research-question-audit`：固定檢查缺口定位、句型與「台灣還沒人做」這類理由。依據是 iteration-6（0.67 對 1.00，同上）；找根本問題則和通用提示分不出高下。
- `academic-writing-discipline`：先跑檢查腳本並補了規則之後，字面錯誤抓到 15/15，沒先跑腳本的 0.5.6 是 9/15（iteration-11，同一批題目重測，偏樂觀），另有台灣用語與「不要把合格的寫法判錯」的規則。
- `thesis-roadmap`：指出階段與網站頁面。只測過觸發，輸出品質沒有評測。

## iteration-5 以前

[`iteration-5/`](iteration-5/) 量的是 0.2.0。iteration-6 發現當時沒裝 SKILL 的一臂很可能讀到了維護者本機的全域設定，那批數字要保守看待，細節見 [`iteration-6/README.md`](iteration-6/README.md)。academic-writing-discipline 在 0.3.0 移除論證鏈檢查，依據的就是 iteration-5 的數字，見 [`iteration-5/README.md`](iteration-5/README.md) 與 [CHANGELOG](../plugins/thesis-toolkit/CHANGELOG.md)。
