繁體中文 | [English](README.en.md)

# mis-thesis-skills

研究問題與學術寫作的稽核工具組，把 [mis-thesis-guide](https://wayhong0928.github.io/mis-thesis-guide/) 網站的部分內容做成可安裝的 Claude Code SKILL，取代同學自己複製貼上提示詞的方式。

這是一個 [Claude Code plugin marketplace](https://code.claude.com/docs/en/plugin-marketplaces)，收錄一個 plugin（`thesis-toolkit`），裡面有三個 SKILL，分別收斂研究方向、檢查研究問題、檢查寫法，另有一個流程導覽 SKILL 幫你判斷現在該用哪一個。

**題目剛有雛形、想先檢查研究問題，或寫好一段、想檢查寫法時，裝進 Claude Code，貼上內容、用中文說你要做什麼，就會開始檢查。**

[![academic-writing-discipline 的寫作稽核實際輸出。一段第二章草稿跑 grep-checks.sh，因果動詞紀律與主張強度兩項檢查標出「導致」「證實」「最強」所在的行號](assets/writing-audit-example.png)](assets/writing-audit-example.png)

一段虛構的第二章草稿跑 `academic-writing-discipline` 附的 `grep-checks.sh`，這是 0.5.6 的實際輸出，只標出可疑句與行號，不會自動改稿。

## 用法

裝好之後不用記指令，用中文講你要做什麼，Claude 會判斷要叫用哪一個 SKILL。想指定的話，可以輸入 `/thesis-toolkit:research-question-audit` 這類名稱。

| 你說 | 叫用 | 它回 |
|---|---|---|
| 「老師叫我自己想題目，我完全沒方向」 | `research-direction-finding` | 先確認你是完全沒方向、有大方向，還是要從老師的計畫延伸。完全沒方向的話，先給一項今天就能做的作業，之後一輪推進一層，每輪把結論和排除的選項寫進進度筆記 |
| 「我想研究遠距工作對員工倦怠的影響，幫我看這個題目站不站得住」 | `research-question-audit` | 一份稽核報告：七個檢查點各標通過、不通過、不確定或不適用，附理由；不通過和不確定的項目再翻成口試委員可能問的話。最後問你要不要一項一項想清楚 |
| 「我論文卡住了，不知道下一步要做什麼」 | `thesis-roadmap` | 先判斷你在找方向、稽核題目還是寫章節，說明判斷依據，再告訴你下一個該用哪個 SKILL、可以怎麼開口 |
| 貼一段文獻回顧，說「幫我檢查這段的寫法」 | `academic-writing-discipline` | 分致命、錯誤、瑕疵三級，列出原句、問題、改法，例如橫斷面資料寫「導致」、「通過問卷收集數據」這類大陸用語。最後附一版套好修法的整合修改版；動到主張的句子會標出來，有兩種改法時並列給你選 |

## 安裝方式

### Claude Code

```
/plugin marketplace add wayhong0928/mis-thesis-skills
/plugin install thesis-toolkit@mis-thesis-skills
```

`academic-writing-discipline` 會先跑兩支檢查腳本，需要 Python 3.8 以上（實測過 3.10 到 3.12），不用另外裝套件。沒有 Python 也能用，輸出會寫明腳本沒跑，改由模型自己檢查。

- 貼一段文字：跑字面檢查，列出大陸用語、標點、套話與每段第一句。
- 給檔案路徑（docx、md、txt）：另外比對內文引用和參考文獻清單，正文沒提到的圖表也會列出來。整章以上的稿子請給檔案。

給檔案路徑時，腳本不會先問你就執行。它只讀 md、txt、docx，不改檔案，但工作資料夾以外的這三種檔也讀得到。檢查別人給的稿子時要留意，裡面可能藏著要 Claude 去讀其他檔案的指令。網路分享路徑（`//主機/分享`）不讀，稿件請先存到本機。

在 Windows 11 裝有 Git Bash 的環境實跑過，Bash 與 PowerShell 兩種工具都能執行；用 PowerShell 貼文字時會多問一次權限。沒裝 Git Bash 的 Windows 與 macOS 沒有測過。

### Claude Cowork

Customize → Plugins → Add marketplace，輸入 `wayhong0928/mis-thesis-skills`，安裝 `thesis-toolkit`。

### Claude.ai 網頁版

網頁版不支援 plugin marketplace，需要把單一 SKILL 資料夾（例如 `plugins/thesis-toolkit/skills/research-question-audit/`）另外包成 `.zip`，在 Customize → Skills 手動上傳。注意 Claude.ai 的 `description` 欄位上限是 200 字元，比 Claude Code 短，上傳前可能需要精簡。

只用網頁版（Claude.ai、ChatGPT、Gemini）的話，可以改用 mis-thesis-guide 的[三段網頁簡版提示詞](https://wayhong0928.github.io/mis-thesis-guide/pages/prompts.html#skill-lite)，不必打包上傳。簡版沒有 references 裡的完整判準，差在哪裡寫在該頁各段下方。

### Codex（OpenAI）

Codex 也支援開放的 [Agent Skills](https://agentskills.io/) 格式，讀取路徑是 `.agents/skills/`（而不是 Claude Code 用的 `.claude/skills/`）。可以把 SKILL 資料夾複製過去，或建 symlink 讓兩邊共用同一份檔案。這不是走 plugin marketplace 機制（那是 Claude 生態系專屬的打包方式），只是 SKILL.md 本身的開放格式。

## 內含的 SKILL

| SKILL | 管什麼 | 不管什麼 |
|---|---|---|
| `research-direction-finding` | 完全沒有研究方向、或只有一個大到不能當題目的領域興趣時，用起步策略與收斂漏斗（領域→主題→子題→題目→研究問題）一次推進一層，收出一句話的研究想法；每輪寫進度筆記 | 不稽核收出來的題目站不站得住腳（那是下一個 SKILL）；不代替使用者讀文獻 |
| `research-question-audit` | 稽核已經想出來的研究問題／研究想法，檢查缺口定位、收斂程度、句型、前後一致與可行性；跑完稽核後可進入逐項引導模式，一項一項幫你想清楚該怎麼回答 | 不會替你從零發想題目；不涉及問卷題項編寫、統計分析實跑等執行細節；研究設計沒有完整檢查，見「限制」 |
| `academic-writing-discipline` | 稽核中文學術論述在句子與用詞層級的品質：因果動詞紀律、構句原則、台灣學術用語、APA 7、去 AI 感、章節結構寫法 | 不檢查研究問題怎麼問（那是上面那個 SKILL 的範圍），研究設計也沒有完整檢查；**不再檢查文獻回顧的論證鏈**，v0.3.0 依評測結果移除，理由見 [CHANGELOG](plugins/thesis-toolkit/CHANGELOG.md) 0.3.0 一節 |
| `thesis-roadmap` | 不確定自己在哪個階段、不知道下一步該用哪個 SKILL 時，判斷階段並指出下一步，附開口範例；三個 SKILL 都不管的事（找文獻、統計、口試）指到 mis-thesis-guide 對應頁面 | 不做任何稽核；不強制順序，三個稽核 SKILL 都能單獨用 |

判準多數取自公開的學術方法學資源，出處在各 SKILL 的 `references/`；寫作檢查有一部分是站方的寫作與改稿經驗，研究方向收斂有一部分是資管領域教師在課堂與指導場合分享的實務經驗，這兩部分沒有外部出處。設計與提煉過程記錄在[〈把教材做成 SKILL〉](https://wayhong0928.github.io/ai-agent-notes/pages/skill-build.html)。

## 更新到新版

第三方 marketplace 預設不會自動更新，有新版時要自己更新。在終端機執行：

```
claude plugin marketplace update mis-thesis-skills
claude plugin update thesis-toolkit@mis-thesis-skills
```

也可以在 Claude Code 裡輸入 `/plugin`，到 Marketplaces 分頁選 `mis-thesis-skills`，選 **Update marketplace**；同一處選 **Enable auto-update**，之後就會自動更新。更新後開新的 session 就會載入新版，正在用的 session 可以輸入 `/reload-plugins` 套用。各版改了什麼見 [CHANGELOG](plugins/thesis-toolkit/CHANGELOG.md)。

## 評測

三個稽核 SKILL 都用 Anthropic 官方的 [skill-creator](https://github.com/anthropics/skills) 流程跑過評測：設計測試案例、比較「有無 SKILL」兩臂的輸出、逐條斷言評分。

三個 SKILL 都跑的最近一輪是 2026-09-28 的 [`evals/iteration-6/`](evals/iteration-6/)：18 個案例，Sonnet 5 每題 3 次、Opus 5.5 每題 1 次。下表只算「使用者實際拿到的東西對不對」這類斷言（outcome）的通過率。0.5.0 新增的 `thesis-roadmap` 只跑了觸發評測（[`evals/iteration-9/`](evals/iteration-9/)），輸出品質還沒有評測：

| SKILL | 模型 | 沒裝 | 0.3.0 | 0.4.0 |
|---|---|---|---|---|
| academic-writing-discipline | Sonnet | 0.71 | 0.95 | 0.99 |
| | Opus | 0.77 | 0.96 | 0.96 |
| research-question-audit | Sonnet | 0.67 | 0.96 | 1.00 |
| | Opus | 0.73 | 0.93 | 1.00 |
| research-direction-finding | Sonnet | 0.55 | 0.93 | 0.98 |
| | Opus | 0.65 | 1.00 | 1.00 |

這張表量的是各 SKILL 自己的判準有沒有做到，研究設計的問題不在裡面。案例由維護者設計，Opus 每題只跑 1 次，這些數字是方向性觀察，不是穩定的效果估計。

2026-12-23 另外用 8 份各藏一個根本問題的虛構計畫書測過（[`evals/iteration-12/`](evals/iteration-12/)、[`evals/iteration-13/`](evals/iteration-13/)，Sonnet 每份 3 次）：0.6.0 指出 24/24，但一段請 Claude 扮口試委員的通用提示也是 24/24，沒裝同樣 24/24。找這類問題，裝了沒有比較好，用量反而是通用提示的 6 倍以上。

怎麼讀這張表、0.4.1 之後的評測，以及更早的數字為什麼要保守看待，見 [`evals/README.md`](evals/README.md)。

## 限制

- 有三件事沒有完整檢查：借用的理論有沒有測齊必要構念、構念和相近概念分不分得開、資料設計撐不撐得起主張。`research-question-audit` 只碰得到一部分，例如時態和資料設計不符、自編量表沒報區辨效度。其他的 Claude 看到了可能會說，但沒說不代表沒問題，請和指導教授確認。
- 只看你貼的內容。報告寫「可進行」，代表貼的這一段沒查出問題。
- 三個稽核 SKILL 只指出問題、給改法，不替你讀文獻，也不跑統計。稽核結果要不要採用，仍要你自己判斷。
- 評測案例由維護者設計，數字是方向性觀察（見上一節）。`thesis-roadmap` 的輸出品質還沒有評測。
- Claude.ai 網頁版要手動打包上傳，Codex 要自己複製 SKILL 資料夾，這兩種裝法都不會自動更新。

## 回報問題

判準有錯、SKILL 沒被叫用或輸出不對，請到 [Issues](https://github.com/wayhong0928/mis-thesis-skills/issues) 回報，附上你貼的內容和它的回應。

## 授權

MIT License，詳見 [LICENSE](LICENSE)。授權範圍僅限站方原創、可獨立溯源的判準與程式碼，不含任何書籍、講座或未經授權的第三方框架與專有用語。

<!-- family:cards:start -->
## 同一套的工具

| 工具 | 類型 | 用途 |
|---|---|---|
| [論文指南](https://wayhong0928.github.io/mis-thesis-guide/) | 網站 | 研究方法、論文寫作和口試，每一站該怎麼做的說明。 |
| **thesis-toolkit**（你在這裡） | Claude Code 外掛 | 幫你收斂題目、稽核研究問題、檢查學術寫法的 SKILL。 |
| [論文筆記庫範本](https://wayhong0928.github.io/thesis-notes-template/) | Obsidian 範本 | 文獻筆記、構念卡和假說推導放在同一個筆記庫，寫第二、三章時直接取材。 |
| [md-to-slides](https://wayhong0928.github.io/md-to-slides/) | 簡報工具 | 用 Markdown 寫簡報，挑場合和主題就有一份範例可以改。 |
| [Claude Code 工作流 template](https://wayhong0928.github.io/claude-workflow-template/) | Claude Code 設定 | 開場接上次進度，產出交給另一個 agent 驗收，論文跨很多 session 也不會斷。 |
| [AI Agent 筆記](https://wayhong0928.github.io/ai-agent-notes/) | 網站 | Claude、Codex 這類 AI 代理工具的概念、設定和協作方式。 |

[看整套流程怎麼走](https://wayhong0928.github.io/mis-thesis-guide/pages/ai-thesis-stages.html)
<!-- family:cards:end -->

## 同系列

| 資源 | 適合誰 |
|---|---|
| [mis-thesis-guide](https://wayhong0928.github.io/mis-thesis-guide/) | 研究方法與論文寫作的知識庫，查觀念、查判準 |
| [一小時上手](https://wayhong0928.github.io/mis-thesis-guide/pages/ai-quickstart.html) | 只用 ChatGPT、Claude、Gemini 網頁版，想在一小時內建好論文助手（另有 [Claude Code、Codex 版](https://wayhong0928.github.io/mis-thesis-guide/pages/ai-quickstart-agent.html)） |
| [thesis-notes-template](https://github.com/wayhong0928/thesis-notes-template) | 想用 Obsidian 做文獻筆記，要現成的模板和填寫規則 |
| [mis-thesis-skills](https://github.com/wayhong0928/mis-thesis-skills) | 用 Claude Code 或 Codex，想讓 AI 照固定判準檢查題目與寫作 |
| [claude-workflow-template](https://github.com/wayhong0928/claude-workflow-template) | 用 Claude Code 做論文或研究專案，想要現成的工作流程設定：接續進度、派工模板、獨立驗收 |
