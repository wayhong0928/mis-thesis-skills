繁體中文 | [English](README.en.md)

# mis-thesis-skills

收斂研究方向、檢查研究問題的工具組，把 [mis-thesis-guide](https://wayhong0928.github.io/mis-thesis-guide/) 網站的部分內容做成可安裝的 Claude Code SKILL，取代同學自己複製貼上提示詞的方式。

這是一個 [Claude Code plugin marketplace](https://code.claude.com/docs/en/plugin-marketplaces)，收錄一個 plugin（`thesis-toolkit`），裡面有兩個 SKILL，分別收斂研究方向、檢查研究問題。檢查寫法用一段提示詞就夠，放在[下面](#檢查寫法用這段提示詞)。

**還沒有題目，或題目剛有雛形、想先檢查站不站得住時，裝進 Claude Code，用中文說你要做什麼，就會開始。**

## 用法

裝好之後不用記指令，用中文講你要做什麼，Claude 會判斷要叫用哪一個 SKILL。想指定的話，可以輸入 `/thesis-toolkit:research-question-audit` 這類名稱。

| 你說 | 叫用 | 它回 |
|---|---|---|
| 「老師叫我自己想題目，我完全沒方向」 | `research-direction-finding` | 完全沒方向的話，先給一項今天就能做的作業；有大方向就給幾個切入角度；題目要從老師的計畫延伸，就從你貼的內容列兩三個方向給你選。看不出你是哪一種才會先問。之後一輪推進一步，有新決定時附進度筆記，收出一句話時附對象、資料來源、最可能卡住的事和可以傳給老師的訊息 |
| 「我想做一個食物銀行的庫存系統當論文，資料庫用哪個好？」 | `research-direction-finding` | 先簡短回答技術問題，再說明做一個系統還不算研究問題，給你幾個切入角度、各要什麼資料，以及這週就能做的一件事 |
| 「我想研究遠距工作對員工倦怠的影響，幫我看這個題目站不站得住」 | `research-question-audit` | 先直接說這個題目現在能不能做，再講最多四件要先處理的事、改成什麼樣子，以及已經站得住的地方。想要逐項的完整報告，跟它說一聲就有 |

## 安裝方式

### Claude Code

```
/plugin marketplace add wayhong0928/mis-thesis-skills
/plugin install thesis-toolkit@mis-thesis-skills
```

### Claude Cowork

Customize → Plugins → Add marketplace，輸入 `wayhong0928/mis-thesis-skills`，安裝 `thesis-toolkit`。

### Claude.ai 網頁版

網頁版不支援 plugin marketplace，需要把單一 SKILL 資料夾（例如 `plugins/thesis-toolkit/skills/research-question-audit/`）另外包成 `.zip`，在 Customize → Skills 手動上傳。

只用網頁版（Claude.ai、ChatGPT、Gemini）的話，可以改用 mis-thesis-guide 的[網頁簡版提示詞](https://wayhong0928.github.io/mis-thesis-guide/pages/prompts.html#skill-lite)，不必打包上傳。簡版沒有 references 裡的完整判準，差在哪裡寫在該頁各段下方。

### Codex（OpenAI）

Codex 也支援開放的 [Agent Skills](https://agentskills.io/) 格式，讀取路徑是 `.agents/skills/`（而不是 Claude Code 用的 `.claude/skills/`）。可以把 SKILL 資料夾複製過去，或建 symlink 讓兩邊共用同一份檔案。這不是走 plugin marketplace 機制（那是 Claude 生態系專屬的打包方式），只是 SKILL.md 本身的開放格式。

## 內含的 SKILL

| SKILL | 管什麼 | 不管什麼 |
|---|---|---|
| `research-direction-finding` | 完全沒有研究方向、或只有一個大到不能當題目的領域興趣時，用起步策略與收斂漏斗（領域→主題→子題→題目→研究問題）一次推進一層，收出一句話的研究想法；有新決定時附進度筆記 | 不稽核收出來的題目站不站得住腳（那是下一個 SKILL）；不代替使用者讀文獻 |
| `research-question-audit` | 稽核已經想出來的研究問題／研究想法，檢查缺口定位、收斂程度、句型、前後一致與可行性；跑完稽核後可進入逐項引導模式，一項一項幫你想清楚該怎麼回答 | 不會替你從零發想題目；不涉及問卷題項編寫、統計分析實跑等執行細節；研究設計沒有完整檢查，見「限制」 |

判準多數取自公開的學術方法學資源，出處在各 SKILL 的 `references/`；研究方向收斂有一部分是資管領域教師在課堂與指導場合分享的實務經驗，沒有外部出處。設計與提煉過程記錄在[〈把教材做成 SKILL〉](https://wayhong0928.github.io/ai-agent-notes/pages/skill-build.html)。

## 檢查寫法用這段提示詞

貼進任何 AI 都能用，不用安裝：

```text
你是熟悉台灣碩士論文的指導老師，請幫我。用台灣碩士論文的學術語氣，大陸用語和翻譯腔都改掉。替自己擋質疑的防禦句刪掉，也不要自己加。

幫我改這段，改到可以放進我的碩士論文：

（貼上你的段落）
```

0.6.0 以前有一個檢查寫法的 SKILL，0.7.0 拿掉了。我們用 6 份虛構的論文段落比過，每份埋了大陸用語、翻譯腔和「尚無法推論因果」這類防禦句，讓 Haiku、Sonnet、Opus 各改 2 次。改完平均還剩幾處問題：只寫第一句「你是熟悉台灣碩士論文的指導老師，請幫我」是 1.89 處，上面這段是 0.47 處。我們另外重寫了一版 SKILL，也是 0.47 處，花費卻將近五倍，所以沒有發布。0.6.0 的舊版只用 Sonnet 測，剩 0.92 處，同樣只看 Sonnet，上面這段是 0.42 處。稿件、標準答案與計分方式見 [`evals/iteration-19/`](evals/iteration-19/)。

## 更新到新版

第三方 marketplace 預設不會自動更新，有新版時要自己更新。在終端機執行：

```
claude plugin marketplace update mis-thesis-skills
claude plugin update thesis-toolkit@mis-thesis-skills
```

也可以在 Claude Code 裡輸入 `/plugin`，到 Marketplaces 分頁選 `mis-thesis-skills`，選 **Update marketplace**；同一處選 **Enable auto-update**，之後就會自動更新。更新後開新的 session 就會載入新版，正在用的 session 可以輸入 `/reload-plugins` 套用。各版改了什麼見 [CHANGELOG](plugins/thesis-toolkit/CHANGELOG.md)。

## 評測

兩個 SKILL 都用 Anthropic 官方的 [skill-creator](https://github.com/anthropics/skills) 流程跑過評測：設計測試案例、比較「有無 SKILL」兩臂的輸出、逐條斷言評分。

2026-09-28 的 [`evals/iteration-6/`](evals/iteration-6/)：Sonnet 5 每題 3 次、Opus 5.5 每題 1 次，下表是「使用者實際拿到的東西對不對」這類斷言的通過率。

| SKILL | 模型 | 沒裝 | 0.3.0 | 0.4.0 |
|---|---|---|---|---|
| research-question-audit | Sonnet | 0.67 | 0.96 | 1.00 |
| | Opus | 0.73 | 0.93 | 1.00 |
| research-direction-finding | Sonnet | 0.55 | 0.93 | 0.98 |
| | Opus | 0.65 | 1.00 | 1.00 |

這張表量的是各 SKILL 自己的判準有沒有做到，不等於比一般提示詞好用。所以 0.7.0 另外做了盲選（[`evals/iteration-18/`](evals/iteration-18/)）：同一個學生的問題，一份由 SKILL 回，一份由一句通用提示「你是熟悉台灣碩士論文的指導老師，請幫我」回，維護者遮住來源選比較有用的那份，每個 SKILL 5 組，事先訂好贏 4 組才留。

| SKILL | 贏 | 差不多 | 輸 | 去留 |
|---|---|---|---|---|
| research-question-audit | 4 | 0 | 1 | 留 |
| research-direction-finding | 3 | 1 | 1 | 差一組沒過，維護者決定留下 |

兩個 SKILL 各有一組沒被叫用，那組比的其實是沒用 SKILL 的回答：檢查題目那組贏，找方向那組輸。只看有叫用的 4 組，檢查題目 3 勝 1 敗，找方向 3 勝 1 平。找方向沒叫到的是「想做一個系統當論文」這種開場，0.7.0 已經補上。

受測的是 Sonnet 5.6，環境沒有其他設定檔，選的人只有維護者一位。你的模型或設定不同，結果可能不一樣。

2026-12-23 另外用 8 份各藏一個根本問題的虛構計畫書測過 0.6.0（[`evals/iteration-12/`](evals/iteration-12/)、[`evals/iteration-13/`](evals/iteration-13/)，Sonnet 每份 3 次）：指出 24/24，但請 Claude 扮口試委員的通用提示也是 24/24，沒裝同樣 24/24。找這類問題，裝了沒有比較好，用量反而是通用提示的 6 倍以上。

怎麼讀這張表、0.4.1 之後的評測，以及更早的數字為什麼要保守看待，見 [`evals/README.md`](evals/README.md)。

## 限制

- 有三件事沒有完整檢查：借用的理論有沒有測齊必要構念、構念和相近概念分不分得開、資料設計撐不撐得起主張。`research-question-audit` 只碰得到一部分，例如時態和資料設計不符、自編量表沒報區辨效度。其他的 Claude 看到了可能會說，但沒說不代表沒問題，請和指導教授確認。
- 只看你貼的內容。它說可以做，代表貼的這一段沒查出問題。
- 兩個 SKILL 只指出問題、給改法，不替你讀文獻，也不跑統計。稽核結果要不要採用，仍要你自己判斷。
- 評測案例由維護者設計，數字是方向性觀察（見上一節）。
- Claude.ai 網頁版要手動打包上傳，Codex 要自己複製 SKILL 資料夾，這兩種裝法都不會自動更新。

## 回報問題

判準有錯、SKILL 沒被叫用或輸出不對，請到 [Issues](https://github.com/wayhong0928/mis-thesis-skills/issues) 回報，附上你貼的內容和它的回應。

## 授權

MIT License，詳見 [LICENSE](LICENSE)。授權範圍是站方原創的文字、整理與程式碼，包括沒有外部出處的實務經驗整理；不含任何書籍、講座或未經授權的第三方框架與專有用語。

<!-- family:cards:start -->
## 同一套的工具

| 工具 | 類型 | 用途 |
|---|---|---|
| [論文指南](https://wayhong0928.github.io/mis-thesis-guide/) | 網站 | 研究方法、論文寫作和口試，每一站該怎麼做的說明。 |
| **thesis-toolkit**（你在這裡） | Claude Code 外掛 | 幫你收斂題目、檢查研究問題的 SKILL。 |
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
| [mis-thesis-skills](https://github.com/wayhong0928/mis-thesis-skills) | 用 Claude Code 或 Codex，想讓 AI 陪你收斂方向、檢查題目 |
| [claude-workflow-template](https://github.com/wayhong0928/claude-workflow-template) | 用 Claude Code 做論文或研究專案，想要現成的工作流程設定：接續進度、派工模板、獨立驗收 |
