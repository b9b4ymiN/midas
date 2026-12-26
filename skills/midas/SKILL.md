---
name: midas
description: Ask which investment skill in this repo fits your situation. A router over the skills — read this when you don't remember which skill to reach for, or when the user asks "which skill should I use".
disable-model-invocation: true
---

# Midas

_From ticker to decision — build the thesis, then try to break it._

The router over the **midas** investment skills — self-contained pipelines from construction to stress-test. You don't remember every skill, so ask here first.

**Three research lines, three different questions.** Pick the line first, before any analysis runs — see **Which line** below. They share the `har-to-api` data layer and the shared document rules (`route.json`, one document language) and nothing else.

## Which line (choose before anything runs)

Each research line answers one question. The list lives in `references/lines.json`, and `scripts/check_routing.py` fails CI when a line's description starts claiming another line's question.

| Line | The one question it answers | What you get | Not for |
|---|---|---|---|
| `both-stock-analysis` | What is it worth today, and what is the plan? | fair value, scenarios, an entry plan and one finished HTML report | whether the business can keep compounding for years |
| `future-compounder` | Can the business keep compounding for many years? | three separate verdicts (compounding potential, evidence maturity, confidence) and no price | what it is worth today or when to buy |
| `quality-equity-research` | Does this quality business pass my own return target at today's price, studied stage by stage with my approval at each gate? | a Business Story for each stage P01–P05 with proof receipts, each stage approved by the user before the next, and a check against the user's approved investment mandate | a one-shot finished report, or a long-horizon compounding verdict |

**When the request fits more than one line or none** ("analyze PTT", "should I invest in CPALL", "วิเคราะห์ PTT ให้หน่อย"), ask one question before running anything, in the user's language:

> Do you want to know what it is worth now, whether the business can keep compounding for years, or to study it stage by stage and approve each stage against your own return target?

**More than one question at once:** run each line as a separate run, each with its own `route.json` and its own report. Show them side by side; never merge them into one verdict. A pack from one line is refused by another line's gate.

**Every run starts by writing `route.json`** in its run directory — the line, the document language, the user's question in their words, and why this line:

```json
{"schema": "midas-route-v1", "line": "both-stock-analysis", "language": "th",
 "question": "PTT ราคานี้คุ้มไหม", "reason": "asks what it is worth now"}
```

`report-storytelling` started on its own (an existing report to rewrite) writes the same file with `"line": "report-storytelling"`.

## Document language (one rule for every skill)

- A run's documents are written in **one language: the one the user asked for; if they did not say, the language they wrote their request in.** It is recorded once as `route.json` `language` (`th` or `en`) and every later step reads it from there.
- **Never set by the stock's market.** A Thai stock asked about in English gets an English report; a US stock asked about in Thai gets a Thai report. If the user asks for the other language, write the other language.
- Inside Thai prose, standard terms may stay in English (DCF, WACC, ROIC, free cash flow) — explain each at first use. Numbers, tickers, company and product names, quotations and code are not prose and do not count either way.
- The HTML says its language in `<html lang>` and it must equal `route.json`. Step 5.5 (`validate_pack.py`, L1/R1) and Step 7 R0 (`LANG_*`) refuse a document whose prose is not in the declared language; `compounder-bf-report` runs `midas_route.py check-html` before handoff; `quality-equity-research` `validate_gate.py` checks each stage's Business_Story and the P05 final report, and refuses hidden text in them.
- What the check can and cannot tell (its thresholds are first estimates, set on a handful of documents, not on many real reports):
  - Thai: at least 50% of the counted letters are Thai, and at least 35% in every section long enough to judge. A paragraph that is mostly English terms with a few Thai words is refused; write more of it in Thai, or quote the English.
  - English: at least 85% Latin letters, and English's small words (the, and, of, is) must appear; French or Vietnamese marked `en` is refused. An English report that names a Thai company in Thai script should put the name in quotes.
  - Quotations and code are set aside, but may be at most half as long as the report's own prose.
  - Not judged: text inside images, Thai written in Latin letters (romanised Thai counts as English), and English Title Case headings with no small words (they read as names).

## Strengths and weaknesses (one rule for every finished report)

Every finished report says what the company is facing, tests it in a few scenarios on one business measure, and shows three numbered lists: **strengths in every scenario**, **good today, not proven**, and **weaknesses**. It then says which side is heavier, by weight and never by count, and which point decides it. A good number the report's own risks could take away is unproven, not a strength.

Each weakness reaches the numbers once: into the model when it can be sized, into a wider safety margin when it cannot.

The rule is `references/strengths-weaknesses.md` and the check is `strengths_weaknesses.py`, both copied byte for byte on each line (`scripts/check_routing.py` RT9 fails CI if the copies differ):

| Line | Sorted in | Checked by | Shown in |
|---|---|---|---|
| `both-stock-analysis` | `investment-synthesis` Step 6 | its own script, Steps 5 and 7 | `bf-report`, Executive Summary, after the thesis |
| `future-compounder` | `compounder-grill`, as `strengths_weaknesses` in the thesis pack | `validate_pack.py --require-lists` | `compounder-bf-report`, after the verdict panel |
| `quality-equity-research` | P05 | `validate_gate.py` | `Final_Investment_Report.md`, after the executive summary |

A run finished before the lists existed stays valid with a warning.

The repo has five layers:
- **Valuation pipeline** (`skills/pipeline/`) — `both-stock-analysis` orchestrates 12 construction sub-skills (`business-narrative` → `business-drivers` → `earnings-quality` → `company-valuation` → `peer-impact` → `earnings-recap`/`earnings-preview` → `growth-outlook` → `bf-tech-analysis` → `investment-synthesis` → `report-storytelling` → `bf-report`) over one shared `har-to-api` snapshot, then hands the finished report to `stock-grill`.
- **Compounding pipeline** (`skills/compounder/`) — `future-compounder` orchestrates 6 sub-skills (`business-identity-scope` → `market-growth-intelligence` → `business-economic-engine` → `reinvestment-runway` → `compounder-grill` → `compounder-bf-report`) to judge whether the next dollar of reinvested capital still earns well, and for how long.
- **Staged research** (`skills/quality-equity-research/`) — one skill that runs five gated stages (P01 business → P02 moat → P03 financial forensics → P04 growth → P05 intrinsic value); the user approves each stage plan and each gate before the next, and the run can resume from the last approved gate.
- **Adversarial** (`skills/stock-grill`) — attacks a finished thesis before you commit capital.
- **Standalone technical** (`skills/minervini-sepa`, `skills/option-flow`) — trade-timing tools usable on their own or as a follow-up check on the pipeline's technical-timing step.

## Skills (entry points)

### `both-stock-analysis` — full analysis + report (the orchestrator)
**Use when:** the user gives a ticker/company and wants the full picture — narrative + valuation + earnings + investment plan + a written HTML report. It chains the 12 construction sub-skills automatically and ends with the adversarial review.
**Not for:** attacking a thesis you already have (use `stock-grill`), or a single slice like pure valuation (use `company-valuation` directly).

### `future-compounder` — long-horizon compounding investigation (the second orchestrator)
**Use when:** the question is durability rather than price — "is this a compounder", "can it still grow for another decade", "100-bagger candidate", "will reinvested capital keep earning". It chains the 6 sub-skills, gating the market frame before the market research and the market research before the internal economics, and reports Compounding Potential, Evidence Maturity, and Confidence as three separate verdicts.
**Not for:** what the stock is worth or when to buy it — it produces no DCF, fair value, target price, position size, or entry timing (`both-stock-analysis` covers those). Also not a shortcut for a name you only want to trade.

### `quality-equity-research` — staged research with your approval at each gate (the third line)
**Use when:** the user wants to study one quality business stage by stage and decide against their own return target — they approve the investment mandate, then each stage plan and each gate before the next stage runs, and they can resume from the last approved gate. Every stage writes a Business Story in the route's document language, with proof receipts.
**Not for:** a one-shot finished report on what it is worth today (`both-stock-analysis`), or whether the business can keep compounding for many years (`future-compounder`).

### `report-storytelling` — beginner-investor editorial gate (Step 5.5)
**Use when:** a complete investment report or article must be rewritten faithfully for beginner investors, with clarified advanced concepts, numerical consistency checks and evidence-led chart specs. `both-stock-analysis` invokes it automatically before `bf-report`.
**Not for:** conducting new valuations, modifying investment theses or creating the HTML itself.

### `stock-grill` — adversarial thesis stress-test
**Use when:** you have a **BF-Report** (or a thesis / Investment Synthesis / SEPA verdict) and want to **attack it before committing capital**. Point it at the report file — R0 checks the document against itself, then R1-R5 attack the reasoning — pre-mortem, sensitivity attack, variant-perception check, gate audit, sell pre-commit.
**Not for:** building a valuation or trade plan — build first (`both-stock-analysis`), then grill.

### `minervini-sepa` — SEPA trade timing
**Use when:** you want a Specific Entry Point Analysis on a stock — the 4-gate screen (Q33 fundamentals → Trend Template → VCP → risk geometry) with entry/stop/target/size.
**Not for:** fundamental valuation (use `company-valuation`) or a full report (use `both-stock-analysis`).

### `option-flow` — dealer gamma exposure (GEX) read
**Use when:** you want to know whether hedging flows will currently absorb or extend a move — dealer gamma exposure, call/put walls, gamma-flip level, and whether a proposed stop sits inside the stock's own option-implied noise band. US-listed names only; it refuses rather than guesses on a thin chain.
**Not for:** predicting direction (it only answers sticky/slippery, never up/down) or non-US tickers (options liquidity is almost always too thin).

### Sub-skills (usually reached via an orchestrator, not directly)
Under `both-stock-analysis`: `report-storytelling` (editorial gate before `bf-report`) · `business-narrative` · `business-drivers` · `earnings-quality` · `company-valuation` · `earnings-preview` · `earnings-recap` · `peer-impact` · `growth-outlook` · `bf-tech-analysis` · `investment-synthesis` · `bf-report`.

Under `future-compounder`: `business-identity-scope` · `market-growth-intelligence` · `business-economic-engine` · `reinvestment-runway` · `compounder-grill` · `compounder-bf-report`.

Reach directly only when the user wants a single slice (e.g. just the valuation, just the unit economics).

## How to choose (when to use what)

| Situation | Use |
|---|---|
| New stock, but which question? ("analyze X", "should I invest in X") | ask the **Which line** question first |
| "What is it worth?" / "is it cheap here?" / want the full report + plan | `both-stock-analysis` (valuation line) |
| "Can it keep compounding?" / "is this a 100-bagger?" / holding 3-10 years | `future-compounder` (compounding line) |
| "Study it stage by stage" / "does it meet my return target?" / "resume the research from P03" | `quality-equity-research` (staged line) |
| "What does the last dollar they reinvest actually earn?" | `reinvestment-runway` |
| "Is that growth real, or a TAM story?" / share vs category vs M&A | `market-growth-intelligence` |
| "What business is this company really in?" / the TAM looks inflated | `business-identity-scope` |
| "How does one store / one customer actually make money?" | `business-economic-engine` |
| Finished investment report/article, need reader-friendly full rewrite | `report-storytelling` |
| Have a thesis/Synthesis, want to check before committing | `stock-grill` |
| Already in a position, want a pre-mortem ("why would this drop 40%?") | `stock-grill` |
| Want pure SEPA / trade timing on a stock | `minervini-sepa` |
| "Is this a gamma squeeze?" / "where's the call wall / put wall?" / stop-width sanity check | `option-flow` |
| Want just one slice (valuation, narrative, earnings, report) | the specific sub-skill |
| "Are these earnings real?" / strip out one-off items | `earnings-quality` |
| "What actually moves this stock?" / input-cost or FX exposure | `business-drivers` |
| "Is this growth real?" / "what catalysts are coming?" | `growth-outlook` |
| "Who actually competes with this?" / a rival adds capacity | `peer-impact` |
| Need the same numbers twice, or "where did this figure come from" | `har-to-api` (data layer) |
| "Pull the data for X" / before any analysis | `har-to-api` — Step 0 of the pipeline |

## Vocabulary

Canonical terms (thesis-breaker, variant perception, sensitivity grid, VCP, etc.) are defined inline where used across the pipeline. The repo's root `CONTEXT.md` is the authoring single-source-of-truth for the maintainer (not a runtime dependency).

## Principles inherited by every skill

- **Decision quality ≠ outcome quality** — these skills judge the *reasoning process*, not predict whether the stock goes up or down.
- **The adversarial skill is an adversary by role** — challenging is the job, not nuisance. It is what makes dissent legitimate rather than overstepping.
- **Output is a conditional plan**, never a buy/sell command — decision authority stays with the human.
- **Not financial advice** — research and educational output only.
