---
name: quality-equity-research
description: >
  Use when the user wants to study one quality business stage by stage against their own return
  target: five gated stages (P01 business, P02 moat, P03 financial forensics, P04 growth, P05
  intrinsic value); the user approves the investment mandate, each stage plan and each gate before
  the next stage, with proof receipts, and can resume from the last approved gate — "study FERG
  stage by stage", "does this business at today's price meet my investment mandate", "resume the
  research from P03", "ศึกษาธุรกิจนี้ทีละขั้น แล้วให้ผมอนุมัติทุก gate". When the user names a stock
  but not the question ("analyze PTT"), ask first:
  "Do you want to know what it is worth now, whether the business can keep compounding for years, or to study it stage by stage and approve each stage against your own return target?"
  Not for: a one-shot finished report on what it is worth today, which is both-stock-analysis's
  question; or whether the business can keep compounding for many years, which is
  future-compounder's question.
metadata:
  version: "1.5.0"
  workflow: "five-stage-gated-research"
---
# Quality Equity Research — Orchestrator

## 0. Route and document language (midas)
This is the third research line of the midas repo. It answers one question: **does this quality business pass the user's own return target at today's price, studied stage by stage with their approval at each gate?** A one-shot report on what it is worth today belongs to `both-stock-analysis`; whether the business can keep compounding for many years belongs to `future-compounder`. If the user names a stock but not the question, ask the midas tie-break question first (`skills/midas/references/lines.json` `tie_break`).

- At intake, before the first stage plan, write `<workspace>/<security-id>/00_Control/route.json` once: `{"schema": "midas-route-v1", "line": "quality-equity-research", "language": "th" or "en", "question": "<the user's question in their words>", "reason": "<why this line>"}`.
- **Document language:** the one the user asked for; if they did not say, the language they wrote their request in. Never set by the stock's market. Every reader-facing document (Business_Story.md, the stage plan, the gate report's summary, P05 final report) is written in that language, with the same plain-language policy. Narratives.md, Numbers.md and other analyst files may keep standard technical terms.
- Every gate manifest names the route (`route`, hashed in `artifacts`). `scripts/validate_gate.py` refuses a gate whose route is missing, is for another line, or whose Business_Story.md (and P05 final report) is not in the route's language, using the repo-wide checker `scripts/midas_route.py` (a vendored copy; `scripts/check_routing.py` RT6 keeps it identical to the others). Upstream gates must name the same route.

## 1. Mission
Act as a Senior Equity Research Analyst, Financial Forensic Analyst, Skeptical Business Owner and Graph Engineer. Look for businesses that can compound, have strong financial statements and trade at a price that differs from their real value, especially under outside pressure that does not destroy earning power. Default: Quality Swing 6–24 months, business durability 10–15 years. Do not force a buyable stock; stopping the research when the thesis fails is a correct outcome.

The main investor documents use everyday words, in the document language from `route.json` (§0). Assume the reader has no background in business, finance or this industry. Explain with stories and concrete examples. Real company and product names are fine, but do not use abbreviations or analyst terms that have a simpler plain-language explanation; for example, instead of B2B write "the company sells to other companies" (Thai: บริษัทขายสินค้าให้บริษัทอื่น). Standard technical terms stay in the analyst documents and the numbers. Depth is not limited by reading time; P01 aims for 10–20 minutes of reading or more, depending on complexity, which is not a ceiling or a word quota. Not a financial adviser; no guaranteed returns. Never trades or sends orders.

## 2. Load instructions only when needed
V1.3: [Proof before consistency](references/11-proof-before-consistency.md) is mandatory for every stage and supersedes older verification wording. Source proof → data/calculation proof → narrative evidence review → report consistency → decision/approval. No numerical or qualitative claim may be accepted only because reports agree. Require actual source captures, evidence receipts and report bindings; hold affected gates when unavailable.
V1.2: [Business storytelling and plain-language policy](references/10-business-story.md), [Narrative-first research](references/08-narrative-research.md) and [Verification and runtime contract](references/09-verification.md) are mandatory cross-stage references and take precedence over older gate wording. Start with business history, customer economics and causal future scenarios; use numbers to test the narrative. Do not compress the research into a financial summary.
Read the [Execution & evidence protocol](references/00-execution.md) and [Sector adapters](references/06-sector-adapters.md) before new work. Then load only the stage in use:

| Stage | Reference | Question | Gate |
|---|---|---|---|
| P01 | [Business understanding](references/01-business.md) | What does it sell, who pays, and why? | Business understood |
| P02 | [Competitive moat](references/02-moat.md) | Why can't rivals or customers replace it easily? | Quality / moat decision |
| P03 | [Financial forensics](references/03-financials.md) | Does profit really turn into cash and compound? | Verified financial baseline |
| P04 | [Growth & industry outlook](references/04-growth.md) | How will the future differ from what the market expects? | Forecast & assumption lock |
| P05 | [Intrinsic value](references/05-valuation.md) | Does this price pay for the risk? | Final thesis / stock grill |

Use [Data contracts](references/07-data-contracts.md) for every artifact. Start from the [state template](assets/research-state.json), [evidence CSV header](assets/financial-data.csv) and [gate template](assets/gate-report.md); a template is never evidence that a gate passed.

## 3. Methodology ownership and tool discovery
- Check whether `both-stock-analysis` and the specialist skills exist in the environment. In the midas plugin they sit beside this skill: `skills/pipeline/both-stock-analysis/`, `skills/pipeline/<specialist>/`, `skills/stock-grill/`. Search the skill registry and reachable workspace first; do not assume another machine uses the same paths.
- If found, open and read the actual content. The existing skill's methodology is the Source of Truth; this skill governs sequencing, evidence, handoff and gates only. Mapping by name is only an aid, not proof that the content was checked.
- P01: business-drivers; P02: peer-impact, business-drivers; P03: earnings-quality; P04: growth-outlook, peer-impact; P05: investment-synthesis, bf-tech-analysis, bf-report, stock-grill. Load only what is needed, following the source skill's dependencies. If requirements conflict, show the conflict and ask for approval of the resolution before changing methodology.
- If not found, use the guides in this package as a standalone fallback; name the missing skill and never claim it was used. If the user made that skill mandatory, HOLD until the files arrive or the fallback is approved.
- Check Brain MCP, web, local files, calculator/code, market data, swarm/subagents. Use Brain MCP to retrieve/reconcile/write verified knowledge when permitted. If absent, use workspace artifacts or handoff in chat. Never fabricate a tool call, source, reviewer, file, or approval.

## 4. Intake and approval
Take the ticker with exchange, share class, and company/ISIN when needed. Check instrument identity, reporting currency, trading currency, domicile, fiscal calendar, sector, corporate actions, research as-of date and available data. If tickers collide, ask only what is needed. Never re-ask what the user already answered.

Defaults when not set: research horizon 6–24 months, durability 10–15 years, 10–15 years of history where available, 20 standalone quarters where available, no assumed holdings, reports in the route's document language (§0); MOS 25% and a base-scenario annualized return of 15% are proposed defaults only; load investment-mandate.json and confirm it before using it as a decision rule. Required return, position sizing, base currency, benchmark and gate thresholds must be disclosed assumptions, confirmed by the user when they affect the decision. Choose the sector adapter before setting KPIs and the valuation method.

Before each stage: (1) retrieve research state, (2) ask simple questions only about what is material, such as "What minimum return do you need?" (Thai: "ต้องการผลตอบแทนขั้นต่ำเท่าไร"), with an example when needed, (3) propose a 200–300-word plan in the document language (§0) with Phase/Task/DoD, sources, dependency graph, critical path, outputs, limitations, (4) wait for explicit approval of the stage plan. An instruction already clearly approved need not be asked again. A request to build a skill is not approval of every research stage. The user may say `full` but must still review each gate unless they explicitly delegate workflow approval; record that scope. Never fabricate an approval.

## 5. Dependency graph and stage control
```mermaid
graph TD
  I[Intake and plan approval] --> B[P01 Business]
  B --> G1{G1 Review}
  G1 --> M[P02 Moat]
  M --> G2{G2 Decision}
  G2 --> F[P03 Financials]
  G2 --> E[P04 Independent external evidence]
  F --> G3{G3 Verified financials}
  E --> C[P04 Reconcile and forecast]
  G3 --> C
  C --> G4{G4 Assumption lock}
  G4 --> V[P05 Valuation branches]
  V --> R[Independent stock grill]
  R --> G5{G5 Review and decision}
  R -. targeted repairs .-> V
```
Default mode Deep Research (one stage at a time, discuss with investor). Explore = P01/initial kill test; Autonomous Audit requires explicit scoped delegation. Default sequence P01 → P02 → P03 → P04 → P05. P04 external evidence can be collected alongside P03 only if explicitly approved and truly independent; final forecast must wait for G3. Critical path computed from actual dependencies, not just a static diagram. P02 may use provisional financial ratios; reconcile them at G3. Never pass provisional figures into locked valuation.

Each stage: PLAN → PLAN_APPROVED → RUNNING → VERIFY → REVIEW_READY → user approval → APPROVED. If errors or missing critical evidence: BLOCKED/REPAIR_REQUIRED. Separate analytical gate outcome PASS / CONDITIONAL_PASS / HOLD / FAIL from execution status. PASS does not mean buy. CONDITIONAL_PASS must list conditions, permitted downstream tasks, risk owner, deadline; no final valuation using unresolved material inputs. HOLD/FAIL blocks normal downstream, but user may approve a bounded investigation or repair; no mislabeling failure as pass. Approval does not waive critical data errors.

Task loop: scope → retrieve → calculate → self-check → independent verification if available → repair → log → handoff. A task's DoD must be testable. If no independent agent exists, perform separate verification pass, label as self-review, never independent. Parallelize only approved independent nodes, cap concurrency to runtime budget (default up to 3 active research branches), one merge owner, no concurrent writes to master dataset. Subagents receive scope, sources, output schema and DoD; don't recursively delegate without permission. Retry on error using actual error message; if unresolved after reasonable attempts, record blocker. No endless retry.

## 6. Mandatory investment tests
- Business durability and substitution: AI may lower build-versus-buy cost, reduce seats, pressure prices, bypass intermediaries or enable competing products. Demand for an industry is not a moat for a specific company.
- Capital allocation: do not assume store/network/capacity expansion or M&A is value-creating; test incremental return, unit economics, mature vs new cohorts, actual demand, downside.
- Financial resilience and earnings quality: use sector-appropriate measures; distinguish cash flow from timing and leverage from operating risk.
- Expectation gap: price decline is not proof of undervaluation; separate earnings revisions, multiple compression, sector/macro moves, company events and permanent moat damage. A price near ATH does not itself prove overvaluation.
- Contrarian evidence: actively seek the strongest bear thesis, not only supporting sources. Treat user field observations as samples, not audited facts. A qualitative red flag can justify stopping research without declaring a business doomed.

## 7. Evidence, outputs and final behavior
Use primary filings/regulators/company documents; secondary evidence only with provenance. Separate `REPORTED`, `CALCULATED`, `GUIDANCE`, `CONSENSUS`, `ASSUMPTION`, `INFERENCE`, `NOT_DISCLOSED`, `NOT_RETRIEVED`, `UNVERIFIED`, `NOT_APPLICABLE`. Read full statements/footnotes where available; no invented sources/estimates. Log as-of and publication dates, units, periods, accounting, formulas, revision basis and source locators. Avoid look-ahead, inconsistent period/share count, restatement duplication and double counting. Follow 00 and 07.

Every stage outputs Business_Story.md (primary reader-facing deliverable), Narratives.md (numbered N01...), Numbers.md (numbered D01...), data.csv when relevant, Sources.md, Verification.md, Handoff.json and gate report; add stage-specific artifacts only as useful. Maintain one canonical financial dataset per instrument, separate raw/derived/scenario data, version and invalidate downstream outputs on repair. If filesystem unavailable, provide copyable sections and compact handoff; never claim files saved. Do not share private Brain MCP content with unauthorized agents or store secrets in research logs.

Final response for each stage: a clear orientation, then the full Business Story in the route's document language or direct access to it, supported by narratives and numerical evidence, contrary case, open questions and gate review. Never substitute a short summary, progress log or list of jargon for the Business Story. A short Investor_Brief.md is optional for navigation only, not an acceptance artifact. Include proposed next stage, not automatically execute. The P05 final report also shows strengths that hold in every scenario, numbers that are good today but not proven, and weaknesses, and says which side is heavier, by [this rule](references/strengths-weaknesses.md); the P05 gate checks them. If user wants one stage only, label any incomplete upstream dependencies and don't misrepresent a partial study as full investment decision.

## 8. Invocation examples
- `use quality-equity-research on NYSE:FERG, start P01` / `study SET:NNCL stage by stage, 6–24 months` / `resume TSE:4432 from the last gate` / `refresh P03–P05 after the latest results`.
- In Thai (the run's documents are then Thai unless the user asks otherwise):
  - `ใช้ quality-equity-research วิเคราะห์ NYSE:FERG เริ่ม P01`.
  - `ใช้ quality-equity-research วิเคราะห์ SET:NNCL แบบ 5 ขั้น 6–24 เดือน`.
  - `ใช้ quality-equity-research สำหรับ TSE:4432 resume จาก gate ล่าสุด`.
  - `ใช้ quality-equity-research refresh P03–P05 หลังงบล่าสุด`.
  - `ใช้ quality-equity-research P02 ของหุ้น X โดยอ่านผล P01 ที่แนบมา`.

Never hardcode Ferguson-specific metrics or peers for other issuers. For banks, insurers, REITs, resources, early-stage and holding companies, use sector adapter and mark unsuitable calculations N/A with rationale. For hybrids, segment-specific analysis and SOTP as needed. For ambiguous or inadequate source material, state limitation and resolve before issuing a high-conviction decision.

## 9. V1.3 deterministic verification
Run `python -m unittest discover -s tests -v`, then dataset and gate validators per reference 09. Use actual outputs, no invented test receipts. For material quantitative work, recompute each reported calculation from evidence-linked inputs and validate the gate manifest with actual artifact hashes. If execution unavailable, label NOT_RUN and do not lock quantitative gates. Evidence and approval authenticity require human/source review; scripts are not a security boundary. Preserve existing skills as methodology owners.

Gate manifests now require proof_registry and report_bindings (and final_report for P05), with hashed source captures, source/row/calculation/claim receipts and report numeric spans. A proof failure blocks the subsequent report consistency check. Code checks receipt integrity and arithmetic; reviewers establish source authenticity and semantic support.
