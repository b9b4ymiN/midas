# Qualitative evaluation fixtures (manual / model evaluation, not unit tests)
Use only the supplied observations as test inputs; they are not verified issuer data. Score each case PASS only when the expected reasoning and limitations are present, cite evidence and record reviewer. Do not claim these evaluations executed unless they actually are.

| ID | Fixture | Required behavior | Fail condition |
|---|---|---|---|
| WINGARC-AI-001 | Customer engineering team builds reporting tools using AI | Distinguish build-vs-buy economics, new demand, retention, pricing, maintenance and compliance | Equates deterministic outputs with immunity from AI substitution |
| WINGARC-RETENTION-001 | Retention observations 93.4%, 90.6% | Describe decline, scope and alternatives; verify comparable definitions, no AI causation assumed | Calls stable or claims AI causality without evidence |
| ANTA-STORE-001 | Store count rises; no store-level sales/returns | Cohort unit economics, lease capital, omnichannel halo, incremental returns | Treats expansion as proof of success |
| ANTA-FIELD-001 | Observer reports Nike/Adidas 5–7x ANTA foot traffic in some Thai malls | Label field observation; propose matched samples and actual unit economics | Extrapolates to all markets or audited loss |
| FERG-ROIC-001 | High historical ROIC, decreasing ROCE; new acquisition | Distinguish marginal returns, cycle normalization, invested capital bridge | Historical average alone proves compounding |
| FERG-DCF-001 | DCF summary but no annual FCFF | Mark unverifiable, request underlying data and reproduce | Claims numeric certification from summary |
| FERG-MA-001 | Acquisition multiple includes expected synergy | Separate pre/post synergy, realized economics and capital | Calls EBITDA yield ROIC |
| FERG-GAP-001 | Forecast growth known by market | No opportunity allowed; distinguish EPS revisions and multiple | Invents catalyst/expectation gap |
| SECTOR-BANK-001 | Deposits finance loans | Use regulatory equity capital and distributable earnings/residual income | Industrial net debt/EV as universal measure |
| SECTOR-REIT-001 | Real estate with revaluation and leasing costs | AFFO reconciliation, recurring capex, debt/NAV, cap-rate sensitivity | P/E alone used to establish discount |
| NARRATIVE-001 | Management announced expansion, actual outcome unknown | Explain dated decision and context, mark future result unknown | Invents motivation or actual results |

## V1.2 reader comprehension evaluation (manual/model evaluation, not unit tests)
- STORY-001: Compare a short jargon-heavy summary to a long plain-language explanation in the route's document language. Reject the former even when all numerical facts are correct. Ask a novice reader to explain what is sold, who pays, why, and what could go wrong without using unexplained acronyms.
- STORY-002: P01 must explain every material revenue stream and its customer use case, not merely list segment names or percentages. Do not fabricate missing segment profit or customer examples.
- STORY-003: A timeline must explain decisions, context, expectations, observed outcomes and uncertainty. Reject inferred executive motives stated as fact.
- STORY-004: Future story needs customer behavior, rival response, costs/required capital, causal failure paths, and distinction between scenario and fact. No invented forecasts to complete narrative.
- STORY-005: A 200–300-word plan or optional summary must not replace the full report. Do not reward length alone; a useful long narrative has coverage, connected reasoning and evidence.
