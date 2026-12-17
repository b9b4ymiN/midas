# Narrative-first research: business understanding before valuation

## Objective
The investor should be able to explain the business, its history, its future and what could prove the thesis wrong without reading a spreadsheet. Numbers are tests of causal explanations, not a substitute for understanding. Do not equate a lengthy report with depth. Use everyday words in the route's document language, concrete examples and the reader contract in 10-business-story.md; keep specialist terminology in the research dossier. Do not give a valuation in P01–P04.

## Historical business archaeology (P01 establishes, P02–P04 extend)
Build a dated timeline from founding through present (at least 10–15 years where sources exist; earlier milestones if economically material). Select events by consequences, not evenly by year. Cover founding problem and original customer, breakthrough product, channel change, geography, pricing model, major investments/divestitures, acquisitions, management changes, competitors, regulation, technological transitions, crisis/recovery and strategic failures. Include earlier cycles where data allows; explicitly distinguish predecessor entity, discontinued operations, accounting and share-class changes. For each event:
- What was happening before? What did the company believe, decide and commit? Cite contemporary evidence rather than retrospective marketing.
- What alternative was available? What did customers/competitors do? What mechanisms changed economics?
- What was expected then, what actually happened later? Show actual revenue/volume/margin/cash/returns or operational KPIs, normalized when possible. Separate observed results from attribution.
- What persists today? What lesson, risk or assumption should affect the future? State evidence limitations and plausible counterfactual.
Use `Event_Ledger.csv`: event_id,event_date,publication_date,period,decision,context,expected_result,actual_result,metric_row_ids,source_ids,counterevidence,lesson,confidence. Unknown date or result stays unknown; never reconstruct management motives as fact.

## Present: walk the business from the customer's perspective
Describe each material product and use case: job to be done, who chooses/pays/uses, purchase trigger, ordering and delivery, pricing/contract, switching friction, alternatives including doing nothing or building internally. Trace money from customer to company to suppliers, staff, capex and reinvestment. Map revenue/profit/required capital by activity only as disclosed or explicitly modeled. Explain what fails if the company disappears, and distinguish necessity of the product from necessity of this vendor. Include at least one representative real case and one clearly hypothetical stress example where useful. Case studies are selected evidence, not proof of average outcomes. Explain channels, geography, concentrations and customer segments with differences in economics. If profit pools undisclosed, state unknown, not assumed equal to revenue mix.

## Reasoning loop for every material thesis (all stages)
1. Observation: what was actually observed, with date, scope, source; label anecdote or management claim.
2. Hypothesis: specific causal mechanism and alternative explanation, not just a trend.
3. Numbers / evidence: link to raw rows, source locators, time comparison, comparable benchmark. Include nonnumerical evidence where relevant; never force an invented metric.
4. Counterevidence: strongest contrary data, competing mechanism, selection bias, and missing observations. Seek outside management materials.
5. Economic implication: connect to demand/volume/price/mix, margin, capital, cash, per-share value or risk.
6. Falsification: leading and lagging KPI, threshold justified by history, time window, evidence that would reverse view, owner of follow-up.
7. Conclusion: what is known, inferred, unresolved, confidence with rationale; decide whether to proceed, investigate or reject. A material unknown must remain visible.
Use Claim Registry; connect D sections to claim IDs and explain Numbers in prose. Separate observation from hypothesis at all times. For example: fewer visitors at some stores does not prove global store economics; AI can reduce vendor demand without replacing its software entirely.

## Future: causal scenarios, not a single extrapolation (P04)
Construct a future history at 6–24 months, 3–5 years and 10–15 years. Start from present business constraints; describe how a change propagates through customers, competitors, suppliers, pricing, volume, capital requirements and cash. For each material segment: adoption/penetration, capacity, substitution, demand durability, regulatory and competitive responses, realistic time to scale. Compare company plans and prior execution against outside evidence. Distinguish leading signals, committed contracts and actual monetization. Include base, bear, bull, structural impairment and no-opportunity outcome; scenario assumptions are not facts. Explain what must happen in sequence, what is outside management control, and what could invalidate each scenario. Tie each driver to model rows and scenario-specific assumptions; do not use unsupported probabilities. In P05 describe how expected economics translate to value today vs prospective market price.

## Deliverables and human review
- `Business_Story.md`: primary long-form narrative in every stage, written in the route's document language. P01 normally takes 10–20 minutes or longer to read; other stages use the depth appropriate to their question. No fixed maximum. Follow 10-business-story.md, including causal explanations, concrete examples, source links and comprehension review. An optional `Investor_Brief.md` is only a short navigation aid, never a replacement. End with 2–4 meaningful discussion questions.
- `Narratives.md`: deep research in chronological/contextual sections with case studies and reasoning loops. No arbitrary word cap; depth proportional to complexity and evidence. In P01 prioritize history, business model and actual customer needs over financial ratios. P02–P04 should build on history instead of duplicating it. P05 synthesizes only verified prior work.
- `Numbers.md` and dataset: trace material claims; no unsupported precision. Graphs/tables explain an economic question and include time and basis.
- `Event_Ledger.csv`, `Claim_Registry.json`, scenario/catalyst maps and Handoff as appropriate. A missing historical record is a gap, not a reason to fabricate.
Default Deep Research: present each stage to investor; discuss implications and capture their counter-hypotheses. User approval means permission to advance, not verification of truth. If they ask to stop, preserve work and stop. Explore and explicitly authorized Autonomous Audit do not relax evidence requirements.
