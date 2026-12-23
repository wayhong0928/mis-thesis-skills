[繁體中文](README.md) | English

# mis-thesis-skills

Tools for narrowing a research direction and checking a research question. They turn part of the [mis-thesis-guide](https://wayhong0928.github.io/mis-thesis-guide/) website into installable Claude Code skills, so students don't have to copy and paste prompts by hand.

**The skills are written for Traditional Chinese.** They answer in Traditional Chinese, and the instructions and reference files are all in Chinese.

This repo is a [Claude Code plugin marketplace](https://code.claude.com/docs/en/plugin-marketplaces) with one plugin, `thesis-toolkit`. It holds two skills, one for narrowing a research direction and one for checking a research question. For checking how the text is written, [one prompt](#checking-the-writing) is enough.

## Skills

| Skill | What it does | What it doesn't do |
|---|---|---|
| `research-direction-finding` | For students with no research direction, or only a field too broad to be a topic. It uses starter strategies and a narrowing funnel (field → topic → subtopic → research topic → research question), moving one level per round until you have a one-sentence research idea. It adds a progress note whenever something new is decided | Doesn't judge whether the resulting topic holds up (that's the next skill). Doesn't read the literature for you |
| `research-question-audit` | Audits a research question or idea you already have: which gap it fills, how narrow it is, how it is phrased, whether it is consistent, and whether it is feasible. If you want to go on and revise, it works through one item at a time and ends with a revised research question | Won't come up with a topic from scratch. Doesn't cover execution details such as writing survey items or running statistics. Doesn't fully check research design (see [Limits](#limits)) |

Most criteria come from public research methods sources, listed in each skill's `references/`. Some of the direction-finding steps come from practical advice that information management faculty in Taiwan shared in classes and advising, with no external source. How they were designed and distilled is written up in [Turning course material into a skill](https://wayhong0928.github.io/ai-agent-notes/pages/skill-build.html) (Chinese).

## Usage

Once installed, there are no commands to memorize. Say what you want in Chinese and Claude picks the skill. To call one directly, type its name, for example `/thesis-toolkit:research-question-audit`.

| You say | Skill | What you get |
|---|---|---|
| "My advisor wants me to find my own topic and I have no idea where to start" | `research-direction-finding` | With no direction, one task you can do today; with a broad field, a few angles to choose from; with a topic to carve out of your advisor's project, it asks you to paste the project description and then draws two or three directions from it. It asks which case is yours only when it can't tell. After that it moves one step per round and adds a progress note whenever something new is decided. When you reach a one-sentence idea, you also get the participants, the data source, the likeliest obstacle, and a message you can send your advisor |
| "I want to build a food bank inventory system for my thesis. Which database should I use?" | `research-direction-finding` | A short answer to the technical question, then why building a system is not yet a research question, a few angles with the data each one needs, and one thing you can do this week |
| "I want to study how remote work affects employee burnout. Does this topic hold up?" | `research-question-audit` | A direct answer on whether the topic works as it stands, up to four things to fix first, a reworded version, and what already holds up. Ask for the full item-by-item report if you want one |

## Installation

### Claude Code

Type these in the Claude Code prompt, one line at a time:

```
/plugin marketplace add wayhong0928/mis-thesis-skills
/plugin install thesis-toolkit@mis-thesis-skills
```

### Claude Cowork

Customize → Plugins → Add marketplace, enter `wayhong0928/mis-thesis-skills`, then install `thesis-toolkit`.

### Claude.ai (web)

The web app doesn't support plugin marketplaces. Zip a single skill folder (for example `plugins/thesis-toolkit/skills/research-question-audit/`) and upload it under Customize → Skills.

If you only use web chat apps (Claude.ai, ChatGPT, Gemini), use the [web-lite prompts](https://wayhong0928.github.io/mis-thesis-guide/pages/prompts.html#skill-lite) on mis-thesis-guide instead; nothing to package or upload. The lite versions lack the full criteria in `references/`; what they leave out is noted under each section on that page.

### Codex (OpenAI)

Codex also supports the open [Agent Skills](https://agentskills.io/) format. It reads from `.agents/skills/` rather than Claude Code's `.claude/skills/`. Copy the skill folders there, or symlink them so both tools share one copy. This doesn't go through the plugin marketplace, which is Claude-only packaging; it only relies on the open SKILL.md format.

## Checking the writing

Paste this into any AI chat; nothing to install. It is in Chinese because it is for Chinese drafts:

```text
你是熟悉台灣碩士論文的指導老師，請幫我。用台灣碩士論文的學術語氣，大陸用語和翻譯腔都改掉。替自己擋質疑的防禦句刪掉，也不要自己加。

幫我改這段，改到可以放進我的碩士論文：

（貼上你的段落）
```

It asks for the academic tone of Taiwanese master's theses, for replacing mainland Chinese terms and translated-sounding phrasing, and for removing (and not adding) defensive sentences such as "causality cannot be inferred". Up to 0.6.0 a skill did this job; 0.7.0 dropped it. We tested on six fictional thesis passages with these problems planted in them, each revised twice by Haiku, Sonnet, and Opus. Problems left per revision: 1.89 with only the first sentence of the prompt ("You are an advisor who knows Taiwanese master's theses well, please help me"), and 0.47 with the full prompt. A rewritten version of the skill also left 0.47, at almost five times the cost, so it was never released. The 0.6.0 skill was tested on Sonnet only and left 0.92, against 0.42 for the prompt on Sonnet. See [`evals/iteration-19/`](evals/iteration-19/).

## Updating

Third-party marketplaces don't update automatically by default. To update, run in a terminal:

```
claude plugin marketplace update mis-thesis-skills
claude plugin update thesis-toolkit@mis-thesis-skills
```

Or type `/plugin` in Claude Code, open the Marketplaces tab, select `mis-thesis-skills`, and choose **Update marketplace**. Choosing **Enable auto-update** in the same place keeps it updated from then on. New sessions load the new version; in a running session, type `/reload-plugins`. See the [CHANGELOG](plugins/thesis-toolkit/CHANGELOG.md) for what each version changed.

## Evals

Both skills were evaluated with the workflow from Anthropic's [skill-creator](https://github.com/anthropics/skills): write test cases, compare output with and without the skill, and grade each assertion.

[`evals/iteration-6/`](evals/iteration-6/), 2026-09-28: Sonnet 5 three runs per case, Opus 5.5 one run per case. The table counts only outcome assertions, the ones about whether what the user actually gets is right.

| Skill | Model | Without | 0.3.0 | 0.4.0 |
|---|---|---|---|---|
| research-question-audit | Sonnet | 0.67 | 0.96 | 1.00 |
| | Opus | 0.73 | 0.93 | 1.00 |
| research-direction-finding | Sonnet | 0.55 | 0.93 | 0.98 |
| | Opus | 0.65 | 1.00 | 1.00 |

The table shows whether each skill meets its own criteria, not whether it beats an ordinary prompt. For 0.7.0 the maintainer therefore ran a blind comparison ([`evals/iteration-18/`](evals/iteration-18/)): for the same student question, one answer came from the skill and one from a single generic prompt ("You are an advisor who knows Taiwanese master's theses well, please help me"). There were five pairs per skill, and the bar, set beforehand, was four wins.

| Skill | Won | About the same | Lost | Decision |
|---|---|---|---|---|
| research-question-audit | 4 | 0 | 1 | Kept |
| research-direction-finding | 3 | 1 | 1 | One short of the bar, kept by the maintainer |

In one pair per skill, the skill never triggered, so that answer came from Claude without it: the audit pair won, the direction pair lost. Counting only the four pairs where it did trigger, the audit skill won 3 and lost 1, and the direction skill won 3 and tied 1. The opening that failed to trigger the direction skill was "I want to build a system for my thesis"; it was covered before release.

The model was Sonnet 5.6 with no other configuration files, and the maintainer was the only judge. Results may differ with your model or setup.

On 2026-12-23 we also tested 0.6.0 on eight fictional proposals, each hiding one problem that undermines the whole study, such as claiming change over time from a one-time survey ([`evals/iteration-12/`](evals/iteration-12/), [`evals/iteration-13/`](evals/iteration-13/); Sonnet, three runs per proposal). It caught 24/24, but so did a single generic prompt asking Claude to act as a committee member, and so did Claude with nothing installed. If this is all you want to find, the generic prompt is enough: the plugin did no better, and it used more than six times the tokens of the generic prompt.

How to read the table, evals after 0.4.1, and why earlier numbers deserve caution are in [`evals/README.md`](evals/README.md) (Chinese).

## Limits

- Three things are not fully checked: whether a borrowed theory's required constructs are all measured, whether a construct can be told apart from similar ones, and whether the data can support the claims. `research-question-audit` covers only part of this, such as wording about change over time on one-time survey data, or a self-made scale with no discriminant validity reported. Claude may point out the rest when it sees it, but silence doesn't mean there is no problem. Check with your advisor.
- The skills only see what you paste. If it says the topic works, that means nothing wrong was found in that text.
- The two skills point out problems and suggest fixes. They don't read the literature for you or run statistics, and whether to accept a finding is your call.
- The maintainer wrote the eval cases, so the numbers only show direction (see [Evals](#evals)).
- On Claude.ai you upload each skill by hand, and on Codex you copy the skill folders yourself. Neither updates automatically.

## Reporting problems

If a criterion is wrong, a skill doesn't trigger, or the output is off, open an [issue](https://github.com/wayhong0928/mis-thesis-skills/issues) with what you pasted and what it returned.

## License

MIT License, see [LICENSE](LICENSE). The license covers the maintainer's original text, compilation, and code, including practical advice that has no external source. It doesn't cover any book, lecture, or unlicensed third-party framework or proprietary term.

## Related

| Resource | For |
|---|---|
| [mis-thesis-guide](https://wayhong0928.github.io/mis-thesis-guide/) | A knowledge base on research methods and thesis writing, for looking up concepts and criteria |
| [One-hour quickstart](https://wayhong0928.github.io/mis-thesis-guide/pages/ai-quickstart.html) | Students who only use the ChatGPT, Claude, or Gemini web apps and want a thesis assistant set up in an hour (there's also a [Claude Code and Codex version](https://wayhong0928.github.io/mis-thesis-guide/pages/ai-quickstart-agent.html)) |
| [md-to-slides](https://wayhong0928.github.io/md-to-slides/) | Students who want to write slides in Markdown, with sample decks to start from |
| [AI Agent Notes](https://wayhong0928.github.io/ai-agent-notes/) | Anyone who wants the concepts and setup behind AI agent tools such as Claude and Codex |
| [thesis-notes-template](https://github.com/wayhong0928/thesis-notes-template) | Students who want to take literature notes in Obsidian with a ready-made template and filling rules |
| [mis-thesis-skills](https://github.com/wayhong0928/mis-thesis-skills) | Students using Claude Code or Codex who want AI to help narrow a direction and check a topic |
| [claude-workflow-template](https://github.com/wayhong0928/claude-workflow-template) | Students using Claude Code on a thesis or research project who want a ready-made workflow setup: session handoff, dispatch templates, independent verification |

All linked sites and templates are in Traditional Chinese.
