# P02 — Competitive Moat, Industry Structure & AI Resilience

Goal: test the firm's ability to maintain excess returns, not merely industry survival. Requires approved P01. Provisional financial metrics must be reconciled in P03. Select sector adapter and competitors based on actual business mix.

## Narratives
- **N01 Industry structure:** value chain, TAM definition, geographic markets, concentration, regulation, barriers, cyclical vs structural demand. Porter five forces by material segment: rivalry, supplier/customer power, entrants, substitutes. Avoid treating management TAM as market share evidence.
- **N02 Moat hypotheses:** brand, switching cost, scale/density, network effects, cost advantage, proprietary data/IP, regulatory qualification, distribution, installed base, exclusive supply, trust and service. For each: mechanism → observable financial consequence → supporting evidence → disconfirming evidence → replicability/time/cost → KPI. Distinguish customer convenience from genuine switching cost; physical assets alone do not prove a moat.
- **N03 Competitor mapping:** direct rivals by segment/geography, adjacent substitutes, best-in-class benchmarks. Verify acquisition/delisting status. Compare like-for-like, business mix, accounting, size, customer and geographic differences. At least 3 meaningful peers if available; explain exceptions. Identify competitor advantage, not just subject advantage.
- **N04 Customer and supplier evidence:** actual reviews, case studies, procurement requirements, public interviews and industry studies, contract terms and concentration; distinguish management marketing from independent evidence; anecdote vs representative data. Test why customers stay and what causes switching. Assess price/quality/availability, qualification, liability and credit.
- **N05 AI substitution and disintermediation:** for each material revenue stream, assess AI-enabled build vs buy, open source, workflow/seat reduction, AI procurement/direct sales, bundled platforms, cheaper entrants, price erosion. Compare full cost (development, reliability, integration, security, certification, operations, maintenance and switching), not just coding. Analyze AI benefits separately from threats; test new customer acquisition and expansion before churn. Physical businesses may still lose intermediary margin. Evaluate 1–2, 5 and 10–15 years; identify quantitative leading indicators. Do not claim causation from concurrent AI adoption and churn.
- **N06 Moat durability and flywheel:** causal loop connecting advantage to margin, turnover, retention, incremental return or cash flow. Analyze what happens if competitors replicate assets, undercut price or acquire scale. What portion of revenue is exposed? Separate proven, plausible and unproven mechanisms.
- **N07 Red team:** strongest bearish thesis; counterfactual competitor with sufficient capital; regulatory, pricing, demand and capital allocation threat; falsifiable tests and monitoring signals. Explicitly identify whether observed weakness is temporary or structural, with uncertainty.

## Numbers
- **D01 Market share and growth:** independently defined market vs management TAM; subject and peer organic growth, volume/price, share gain/loss, penetration, relevant geographic/segment benchmarks. Do not use mismatched TAM denominator.
- **D02 Peer financial panel:** 5–10 years if available, annual/TTM on comparable basis; revenue growth, organic growth, margin, sector-appropriate return on capital, cash flow, dilution, leverage, capex, inventory/receivables/payables if relevant. For banks/insurers/REITs replace with sector adapter metrics; currency conversion only when comparing amounts, with date/rate. P03 reconciles provisional subject metrics.
- **D03 Operational metrics:** sales per branch/store/employee, local density, capacity/utilization, output per asset, ARR/retention, cost per unit, same-store sales, renewal or other industry KPIs. Show comparability caveats.
- **D04 Pricing power:** historical volume-price-mix and margins through inflation/deflation and downturn; retention after price hikes, discounts, concentration, cost pass-through. Distinguish price increase from pricing power.
- **D05 Moat and AI stress matrix:** revenue exposure, substitution mechanism, evidence, potential impact range on growth/margin/retention, time horizon, defense and monitoring trigger. No fabricated probability/segment profit. Stress scenarios tagged assumptions, not forecast.

## Task graph and DoD
| Node | Dependencies | DoD |
|---|---|---|
| P02-T01 industry/forces | G1 | market scope and forces documented by segment |
| P02-T02 peer map/benchmark | G1 | relevant peers and comparable metrics with caveats |
| P02-T03 customer/supplier | G1 | evidence for switching and bargaining, including adverse examples |
| P02-T04 AI/red team | G1 | each material revenue stream has test and failure conditions |
| P02-T05 moat synthesis | T01–T04 | evidence matrix supports or rejects each hypothesis |
| P02-V verification | T05 | sources/metrics checked, disagreements and gaps resolved or flagged |
Fan-out first four nodes as resources allow; merge before synthesis.

## Outputs and G2
Narratives.md, Numbers.md, Peer_Benchmark.csv, Moat_Evidence_Matrix.md, AI_Stress_Test.md, Red_Team.md, Sources.md, Verification.md, Handoff.json, Gate.md. Matrix columns: moat_id, mechanism, segment, pro/con evidence IDs, observed economic consequence, replicability, trend, confidence, monitoring KPI, unresolved risk. PASS sufficient evidence to continue; CONDITIONAL_PASS specify bounded tests; HOLD insufficient evidence; FAIL structural moat erosion/other mandate failure supported by evidence. No score can override material unresolved risk. Ask, in the route's document language: "Do customers really have to buy from this company, or could they buy from anyone?" (Thai: "ลูกค้าจำเป็นต้องซื้อจากบริษัทนี้จริง หรือซื้อจากใครก็ได้?") Stop for review.


### V1.1 mandatory additions
Trace each hypothesized moat through historical changes and competitor entry; show strengthening/stable/eroding with evidence. Compare replicated capability and customer economics, including internal build vs buy total cost and AI procurement. Field research records site, time, duration, sample and comparator; do not generalize anecdote. Distinguish observed competition from future risk. Link each mechanism to measurable KPI, counterevidence and falsification condition. G2 criteria: moat_evidence, counterevidence, ai_substitution.

## V1.2 reader deliverable
Produce Business_Story.md and review it under 10-business-story.md. Tell the story of how a customer chooses a supplier today, how that changed historically, and what a rival or new technology could do to win that customer. Explain the actual costs and consequences, not moat labels. Keep detailed N/D sections, calculations, sources and gates unchanged. Link back to prior chapters instead of repeating them.

## V1.3 proof-first acceptance
Apply [Proof before consistency](11-proof-before-consistency.md) before gate review; source, row, calculation and material claim receipts are mandatory, then bind report numbers and claims to verified results. No PASS on consistent but unsupported data. Preserve the narrative-first plain-language reader policy, in the route's document language.
