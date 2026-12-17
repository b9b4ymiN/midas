# P04 — Growth, Industry Outlook & Expectation Gap

Requires approved G2 for independent industry collection, G3 for forecast reconciliation. Objective: build an evidence-driven forward operating model, distinguish temporary external pressure from permanent impairment, identify catalysts 6–24 months. No final buy recommendation.

## Narratives
- **N01 Industry demand:** identify each material segment's demand drivers, installed base/replacement, volume and penetration, customer budgets, regulation, demographic or technological trends. Use actual leading/lagging indicators appropriate to sector. Separate announced opportunities, committed projects, realized demand and recognized revenue. TAM is not revenue.
- **N02 Macro & cycle:** rates, inflation/deflation, FX, credit, tariffs, commodity inputs, labor, government budgets, housing/industrial/infrastructure cycles as relevant. Link to company revenue, margins, capital and debt through causal mechanisms. Distinguish broad sell-off from macro impact that truly reduces earnings.
- **N03 Organic growth:** volume, price, mix, retention, market share, cross-sell, new products, capacity and geography. Compare demand vs capacity; test incremental returns and maturation of new cohorts. No linear extrapolation of past CAGR without drivers. Assess competitive response.
- **N04 M&A and capital:** separate committed deals and hypothetical future deals. Forecast acquired sales/profit, acquisition cash, integration costs, leverage, dilution and realized synergies consistently. If no credible acquisition assumptions, exclude unannounced deals from base or model separately.
- **N05 Technology and structural change:** AI as cost reduction, new demand, pricing/seat erosion, build-vs-buy or disintermediation. Map exposure by segment. Examine disruption of incumbents, regulatory constraints and evidence of actual monetization. Test whether an AI capex tailwind is temporary or sustainable.
- **N06 Market dislocation:** 24–36 month event chronology with event and publication dates, earnings/guidance, company-specific events, sector selloffs, relative market return. Check expectation revisions, multiple compression and alternative explanations. Concurrent moves do not prove causation. Identify which earnings risks remain unresolved. Do not label price fall as external if underlying economics deteriorate.
- **N07 Expectation gap:** compare management outlook, point-in-time consensus, observed operating KPIs and independently modeled results. Present positive and negative gaps and what evidence would resolve them. No retroactive consensus reconstruction presented as actual. If data paywalled, mark limitation and use disclosed guidance as proxy (not consensus).
- **N08 Catalyst research:** events within 3/6/12/24 months: reporting, capacity, contracts, regulation, product launch, cycle recovery, debt reduction, capital returns, integration, etc. For each state date window, confirmation status, earnings transmission, downside if fails, leading KPI and evidence grade. Avoid claiming certain timing for unannounced events.
- **N09 Bear/base/bull:** coherent operating stories, not just different multiples. Identify permanent impairment case and no-re-rating case. Falsification triggers linked to previous stage red flags.

## Numbers
- **D01 Industry panel:** 5–10 years/quarterly/monthly as relevant. Choose official statistics and peers, e.g. housing starts, capacity utilization, retail SSS, shipments, credit growth, claims inflation, commodity supply/demand. Record release date, revisions, seasonality, units, geography, data vintage. Measure only relevant indicators.
- **D02 Revenue driver tree:** prior revenue × volume/price/mix/organic share changes plus M&A/disposals/FX/trading days on reconciled basis. Use multiplicative vs additive convention consistent with disclosure; include reconciliation residual rather than force false precision. Where segments unavailable model consolidated and explain. Identify variable/fixed cost response, capex and working capital needs.
- **D03 Market data:** adjusted price series and total returns as appropriate; dividends/splits/FX, benchmark and peer basket chosen ex ante. Current share price with timestamp and close/intraday; valuation multiples on matched periods; drawdown not proof of discount. Use benchmark same currency or clearly convert. EPS/revenue/FCF consensus 1/3/6/12m revisions where actually available; preserve vintage, fiscal target period and provider. Management guidance revisions and earnings surprise versus pre-event forecasts.
- **D04 Price–earnings divergence:** for same forward EPS horizon and matched prices, price ratio = EPS ratio × P/E ratio (when EPS positive). Optional log decomposition; do not apply to negative EPS. Use constant target FY or explicitly roll NTM. Compare broad/sector/peer returns, event windows and explanations; avoid attribution percentages unsupported by model. Mark gaps if no historical point-in-time EPS.
- **D05 Forward operating model:** 3–5 years (extend in P05 with documented fade). Forecast product/segment revenue where possible, margin, tax, interest, diluted EPS, capex, working capital, FCF/FCFF/FCFE, debt and shares; use sector-specific alternatives. Opening balances from G3, explicit forecast year-end and stub handling, M&A financing and cash needs. Separate guidance/consensus/independent assumption, with source or rationale each.
- **D06 Scenario grid:** bear/base/bull volume/price/margin/retention/reinvestment/acquisition/leverage consistent with narratives, and standalone stress shocks. No arbitrary probabilities; use justified probabilities only when evidence permits. Provide forecast reconciliation and confidence bands. Avoid double counting drivers (AI benefits already in cost savings, acquisitions already in segment growth).
- **D07 Catalyst impact matrix:** event, status/date range, trigger, mechanism, financial metric, magnitude or N/A, timing, uncertainty, failure condition, monitoring source.

## Task graph and DoD
| Node | Dependencies | DoD |
|---|---|---|
| P04-T01 industry/macro | G2 + approved scope | driver indicators with official data and caveats |
| P04-T02 segment/competition growth | G2 | driver tree mapped to business and moat |
| P04-T03 market/consensus/events | G2 | price/earnings basis, event dates and missing revisions documented |
| P04-T04 catalyst and red team | G2 | catalysts tied to measurable drivers and failure tests |
| P04-T05 reconcile forecast inputs | T01–T04,G3 | actual baseline, assumptions, scope consistent |
| P04-T06 forward scenarios | T05 | reconciled operating model and scenario bridges |
| P04-V verification | T06 | all material assumptions traced, no overlaps/double counts |
Independent collection can overlap P03 only with explicit approval. Assumption lock waits for G3. Use independent review if possible; otherwise label self-review.

## Outputs and G4
Narratives.md, Numbers.md, Industry_Data.csv, Forward_Model.csv, Scenario_Assumptions.csv, Market_Dislocation.md, Expectation_Gap.md, Catalyst_Calendar.md, Sources.md, Verification.md, Handoff.json, Gate.md. PASS when drivers and forecast trace to G3, uncertainty and downside explicit, no invented consensus, material assumptions approved and locked. If expectation gap cannot be established, state it rather than force contrarian thesis. Ask, in the route's document language: "What would make future profit differ from what the market expects, and when can we check?" (Thai: "อะไรจะทำให้กำไรในอนาคตต่างจากที่ตลาดคาด และจะตรวจสอบได้เมื่อไหร่?") Stop until review.


### V1.1 mandatory additions
Load 08 for future causal scenarios at 6–24 months, 3–5 years and 10–15 years. Explain management's prior promises vs realized execution, competitor response, structural trend vs cyclical recovery, and failure path. Link operating drivers to integrated revenue/EBIT/tax, working capital, D&A, CapEx, acquisition cost, debt, interest, cash, dilution and per-share forecast. Prefer complete three-statement model when supported; bundled operating_model is a reduced cash/debt/PPE/share schedule, not full balance-sheet/PPA accounting. Reconcile year opening/closing balances; negative cash = funding gap, not free financing. Use sector adapter for banks/insurance/REIT. Reconcile growth price/volume/mix/acquisition/FX without double counting. Price/forward EPS/multiple/relative-return time series on same point-in-time basis; if inaccessible mark missing, do not invent gap. No opportunity is a valid result. Each catalyst has mechanism, timing, observable trigger, failure condition and economic impact. G4 criteria: industry_evidence, integrated_forecast, expectation_gap, catalysts.

## V1.2 reader deliverable
Produce Business_Story.md and review it under 10-business-story.md. Describe how the future unfolds from today: customer behavior, competitor responses, management actions, capacity and money required, delays and failure paths. Walk through distinct future scenarios in everyday words in the route's document language. Keep detailed N/D sections, calculations, sources and gates unchanged. Link back to prior chapters instead of repeating them.

## V1.3 proof-first acceptance
Apply [Proof before consistency](11-proof-before-consistency.md) before gate review; source, row, calculation and material claim receipts are mandatory, then bind report numbers and claims to verified results. No PASS on consistent but unsupported data. Preserve the narrative-first plain-language reader policy, in the route's document language.
