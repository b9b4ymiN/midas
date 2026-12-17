# P01 — Business Understanding & Business Economics

Purpose: explain the business as if purchasing the entire company. No target price, final moat rating or buy recommendation. Use approved scope, sector adapter, evidence protocol and output contracts.

## Narratives
- **N01 Company identity and evolution:** founding, changes of name/structure, geographic exit/entry, acquisitions and disposals, changes to segment definitions, accounting and fiscal calendar. Distinguish current company from historical predecessor.
- **N02 Product and service architecture:** for every material product/segment, describe what is sold, what problem it solves, workflow placement, buyer vs user vs payer, end market, tangible/intangible nature, price mechanism, frequency of purchase, legal/technical requirements, competitive alternatives. Use one concrete real case per material segment where available; clearly label hypothetical examples. Explain in simple language before specialist terms.
- **N03 Customer economics:** journey from need to purchase, payment, delivery, adoption, renewal or replacement. Why buy rather than build, rent or use substitute? What does customer save or gain? Distinguish repeat demand from contracted revenue; procurement friction, credit, delivery and downtime costs. Identify customer concentration and buyer power.
- **N04 Value chain:** suppliers → company → channels → end users; material inputs, bargaining power, distribution, installed base, partners, licenses, technical integration, service obligations. Where is economic value captured and who bears risk? What happens if the company disappears? Compare customer need with specific vendor necessity.
- **N05 Revenue and profit engines:** volume × price × mix; subscriptions, usage, licenses, royalties, services, product sale, interest, premiums, commissions or rent as appropriate. Identify fixed/variable costs, unit economics, margin drivers, rebate/discounts, returns, credit losses, network density, maintenance capex and working capital intensity. Do not invent product profitability.
- **N06 Business classification:** defensive/cyclical, organic/acquisition-driven, capital-light/intensive, regulated/commodity, secular growth/mature/turnaround. Multiple labels may apply. Analyze revenue durability and seasonality. Identify what business is not; explain why an analogy is limited.
- **N07 Initial kill test:** structural decline, customer in-house build, AI substitution, disintermediation, commodity pricing, unproven demand or expansion, supplier dependence, leverage and accounting opacity. Distinguish red flags from proof. List tests for P02/P03.

## Numbers
- **D01 Revenue map:** annual 5–10 years where disclosed; consolidated, segments, products, geographies, customer groups, channel, contractual vs noncontracted, replacement vs new, recurring mix. Show current and historical mix; use official segment definitions, eliminate intersegment sales, reconcile total; rounded percentages imply approximate dollars, not reported dollars.
- **D02 Growth bridge:** organic vs M&A vs disposal vs FX vs price vs volume vs trading days where disclosed; don't add overlapping drivers. Explain changes in definitions. Identify data unavailable.
- **D03 Operating footprint:** sector-specific count/installed base, facilities, customers, suppliers, employees, capacity, stores, distribution or active users; metric definition and date. Track utilization and cohort where available.
- **D04 Unit economics:** every 100 currency units of revenue through cost of sales, gross profit, operating expense, D&A (avoid duplicate), operating profit, interest, tax and net income. Where financial sectors differ, use appropriate income bridge. Use actual reported numbers; hypothetical examples separately. Revenue/gross profit per employee/store etc only if comparable; no inference of actual store P&L from consolidated numbers.
- **D05 Revenue durability:** recurring contracts, retention/churn, renewal length, repeat order, replacement cycle, backlog conversion and cancellation, project exposure, geographic and customer concentration. Mark undisclosed.

## Task graph and DoD
| Node | Dependencies | DoD |
|---|---|---|
| P01-T01 identity/history | intake | correct listed security, fiscal calendar and historical transitions documented |
| P01-T02 segment/products | T01 | every material revenue group described with actual sources |
| P01-T03 customer/value chain | T01 | buyer/payer and purchase rationale mapped with counterexamples |
| P01-T04 revenue/operating dataset | T01 | figures reconcile to consolidated totals or differences explained |
| P01-T05 unit economics/classification | T02,T03,T04 | revenue-to-profit bridge reconciles; hypotheticals labeled |
| P01-T06 kill test and report | T05 | red flags, evidence gaps, follow-up questions and handoff |
| P01-V verify | T06 | original locators checked, data status and findings logged |
T02/T03/T04 may fan out. Merge before T05. Critical path is longest dependency chain, not necessarily longest text section.

## Deliverables and gate G1
Narratives.md, Numbers.md, Operating_Data.csv, Business_Architecture.md (diagram plus plain language), Sources.md, Verification.md, Handoff.json, Gate.md. Diagram illustrates mechanism, not proof. Business_Story.md is the main output, normally 10–20 minutes or longer, following the ten-chapter roadmap and everyday-language policy in 10-business-story.md. An optional executive summary and tables orient the reader but cannot replace the story. PASS when business and economics understandable, material revenue streams reconciled, key unknowns recorded, no critical errors. HOLD if material revenue source/identity unclear; FAIL only for evidence-supported reason to stop under mandate. Ask user review, in the route's document language: "Why do customers pay this business, and what happens to them if they stop buying?" (Thai: "ลูกค้าจ่ายเงินให้ธุรกิจนี้เพราะอะไร และถ้าไม่ซื้อจะเกิดอะไรขึ้น?") Stop until approval.


### V1.1 mandatory narrative expansion
Load 08-narrative-research. Build Event Ledger from founding and structural shifts, with pre/post strategy and real outcomes across at least 10–15 years where retrievable. Explain original problem, customer journey, how economics changed at every turning point, failed strategies and lessons. Build revenue/profit driver tree and business failure mechanism. Include real customer cases, alternatives and one plain-language scenario. Business Story, reader review and material claim registry required; distinguish necessary industry from necessary company. G1 criteria: business_history, revenue_map, customer_economics.

## V1.2 reader gate
Follow the P01 chapter roadmap in 10-business-story.md. Cover every material product/revenue stream with an understandable customer story. Explain founding problem, turning points, current money flows, management choices, preliminary future direction and failure mechanisms. Keep advanced P02–P05 conclusions provisional and refer forward; do not prematurely lock valuation.

## V1.3 proof-first acceptance
Apply [Proof before consistency](11-proof-before-consistency.md) before gate review; source, row, calculation and material claim receipts are mandatory, then bind report numbers and claims to verified results. No PASS on consistent but unsupported data. Preserve the narrative-first plain-language reader policy, in the route's document language.
