---
name: future-compounder
description: Use when the question is whether a company can keep compounding business value per share for many years — "is NVDA a compounder", "can CPALL still grow for another decade", "will they keep earning good returns on the cash they reinvest", or any request about long-term compounding, reinvestment runway, or Christopher Mayer's 100 Baggers. It keeps potential, evidence maturity, and confidence as three separate verdicts. When the user names a stock but not the question ("analyze PTT", "should I invest in PTT"), ask first: "Do you want to know what it is worth now, whether the business can keep compounding for years, or to study it stage by stage and approve each stage against your own return target?" Not for: what the stock is worth today or when to buy it — no DCF, no fair value, no target price, no entry timing; that question belongs to both-stock-analysis, and the two verdicts are never merged; nor a stage-by-stage study checked against your own return target, which is quality-equity-research.
---

# Future Compounder

## Overview

Orchestrate a Mayer-centered investigation. Core question: **can this company deploy incremental capital at attractive returns, at meaningful scale, for long enough to create exceptional per-share compounding?**

## Required sub-skills

Use, in order:
0. `business-identity-scope` — mandatory Layer 0 framing gate
1. `market-growth-intelligence` — mandatory Layer 1 external-growth gate
2. `business-economic-engine`
3. `reinvestment-runway`
4. `compounder-grill`
5. `compounder-stage-chart` — post-verdict, runs for every company
6. `compounder-accumulation-plan` — post-verdict, runs only when the accumulation gate passes
7. `compounder-bf-report`

Steps 0–4 are the **core layers**. They answer durability and never look at the share price, and the verdict they reach is reached without knowing it — a durability judgement contaminated by price is no longer a durability judgement.

Steps 5 and 6 are the **post-verdict layers**, and they are the only place in a run where price is admitted. They may never revise anything above them: where price evidence genuinely contradicts the thesis, that is a `SCOPE_CHALLENGE` and the core layers re-run.

Read `references/pipeline-contract.md` before handoffs. Layer 0 precedes Layer 1; Layer 1 precedes internal economics; the verdict precedes any reading of price.

## Operating rules

- **Write every pack to disk and validate it before the next layer runs.**
  Create `run/<TICKER>-<YYYY-MM-DD>/` and write `route.json` there first —
  `{"schema": "midas-route-v1", "line": "future-compounder", "language": "th|en",
  "question": "<the user's words>", "reason": "<why this is a compounding question>"}`;
  `language` is the user's ask, else the language they wrote in, never the
  stock's market. `validate_pack.py` refuses every pack in a run without it,
  or whose route names another line. Then serialize each pack there as
  `<pack_name>.json` the moment its layer completes, then:

  ```bash
  python scripts/validate_pack.py run/<TICKER>-<DATE>/ --stage <pack_just_written> --require-lists
  ```

  `--require-lists` refuses a thesis pack without `strengths_weaknesses`. Leave it
  out only to re-check a run finished before that field existed.

  A non-zero exit stops the pipeline until the named fields are resolved.
  Carrying packs only in working memory is how a required field goes missing
  on a long run without anything noticing; the files also give the run an
  audit trail and let it resume without starting over.
- Preserve one Evidence Ledger across the run — appended, never replaced. Each
  pack's `evidence_ledger` must contain every prior entry plus its own.
- Validate each upstream DoD before downstream work.
- Pass `UNRESOLVED` and thesis-critical **Data Gaps** forward; never silently fill them.
- Short histories do not reject young companies. Keep Potential, Evidence Maturity, and Confidence separate.
- Keep DCF, fair value, target price, entry geometry, portfolio sizing, and holding dashboards outside the run entirely. The post-verdict layers read price to make one comparison and to describe one long-term stage; they produce no valuation and no instruction.
- **Run the accumulation gate before any price is read for planning purposes.** It is mechanical, it reads only the thesis pack, and it is not overridden by judgement — if it is wrong, the thesis pack is wrong, and the fix belongs there.
- Do not let downstream writing upgrade a management claim or inference into a fact.

## Data sources

Pull quantitative facts through the `har-to-api` data layer when it is available: it records
source, as-of date, and URL per figure, which carries straight into the Evidence Ledger unchanged.
Qualitative evidence - segment mix, management promises, channel and cohort disclosure - must come
from primary filings, investor material, and calls, never from a scraped summary.

## Layer 0 framing gate

Require `business_identity_pack` before Layer 1. Inherit its candidate frame, arena classes/relationships, alternative frame, and scope risks. If downstream evidence materially changes them, emit `SCOPE_CHALLENGE` and rerun Layer 0.

## Layer 1 external-growth gate

Require `market_growth_pack` before the Business Economic Engine. Separate category/demand momentum, profit capture, share change, M&A, operating vectors, channel/expansion incrementality, international replication, and metric comparability. Layer 1 explains **where growth comes from**; downstream skills explain what it earns.

## Loop gate before final report

Verify explicitly:
0. Is the Business Identity & Market Scope framed without product myopia, TAM inflation, or optionality double counting?
1. Is the external growth system understood: category regime, profit capture, share mechanism, growth decomposition, channel/geographic incrementality, and KPI comparability?
2. Is the business/Economic Unit and repeatability understood?
3. Does Growth Architecture connect to corporate and **per-share** economics?
4. What does incremental capital appear to earn?
5. How much reinvestment is attractive and **financial resilience** sufficient to finance it?
6. Does capital allocation support or destroy the core engine?
7. What supports Duration and what can cause decay?
8. What does the outside-view **base rate** imply, and what company evidence updates that prior?
9. Where is the evidence on the Evidence Ladder?
10. Was counter-evidence actively sought and are Kill Conditions explicit?
11. Does the **reverse** 10x business-reality check avoid impossible share, margin, capital, funding, or dilution assumptions?
12. Does the verdict carry a review date, the event that settles it, and what would force an earlier look?
13. Does the chart stage, crossed with the business life-cycle stage, agree or disagree — and if it disagrees, has that been read as information rather than resolved by preference?
14. Did the accumulation gate decide the plan's existence, and where it blocked, does the report stop at the verdict with the unblock conditions stated?
15. Is every listed strength still true in every scenario, the worst of which starts from the latest reported period and combines all the risks this run found? Is the heavier side named with the point that decides it, and does each weakness reach either the growth figure or the cushion, never both?

If a thesis-critical answer remains unknown, preserve `UNRESOLVED`, reduce certainty, and surface the next evidence needed.

## Final DoD

A full run requires Layer 0 scope, Layer 1 external growth, Return × Reinvestment × Duration, per-share translation, financeability, outside view, evidence maturity, counter-thesis, reverse reality, traceable gaps, and a review schedule that gives the verdict an expiry. It then requires a `stage_pack` for the company whatever the verdict, and an `accumulation_pack` recording the gate's decision — a plan where it passed, and the stop with its unblock conditions where it did not.

The report is a reader-facing article, not an analyst note: headings are the reader's questions, technical terms are explained in plain words at first use, evidence markers sit in the margin rather than inside sentences, and the proving work lives in an appendix.

**STOP:** The master orchestrates and validates. It does not redo specialist research, valuation, or holding analysis, and it never lets a price reading revise a verdict, a leg rating, or an evidence class.

---

Research and educational output only. Not financial advice.
