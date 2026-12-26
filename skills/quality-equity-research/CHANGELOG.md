# V1.5.0 — Strengths and weaknesses, weighed

- The P05 final report says what the company is facing, tests it in a few scenarios on one business measure, and lists strengths that hold in every scenario, numbers that are good today but not proven, and weaknesses. It then names the heavier side and the point that decides it (`references/strengths-weaknesses.md`, the same file on every midas line).
- A weakness that can be sized goes into the model; one that cannot adds points to the mandate's minimum MOS. Never both.
- `validate_gate.py` checks the lists at P05 (`scripts/strengths_weaknesses.py`), finds them in the final report, and holds INVESTMENT_CANDIDATE to the raised MOS. A manifest without the `strengths_weaknesses` key, made before this version, is warned about and stays valid.

# V1.4.0 — midas line 3

- Lives in the midas repo as the router's third research line, with an English description that owns the stage-by-stage, approve-each-gate, own-return-target question and names the other two lines under "Not for".
- `00_Control/route.json` (midas-route-v1, line `quality-equity-research`) is required; `validate_gate.py` checks the route, refuses another line's route and a changed upstream route, and checks Business_Story.md (and P05 final report) against the route's document language with the repo-wide `midas_route.py`.
- A reader document carries no hidden text: comments, the `hidden`/`aria-hidden` attributes and CSS that hides (display:none, visibility:hidden, opacity:0, font-size:0) fail the gate, so the language is checked as the reader sees it.
- One language rule: the language the user asked for, else the language they wrote in; never set by the stock's market. Replaces the Thai-only default; the plain-language reader policy stays.
- Personal machine paths replaced with plugin-relative locations.

# V1.3.0 — Proof before consistency

- Mandatory retained source capture, exact excerpt, issuer/vintage/locator receipt, reviewed row context and numeric normalization.
- Canonical input bindings for actual calculation replay and derived row outputs; material claim support/counterevidence receipts.
- Fail-closed report consistency with numeric span coverage, rounding, claim anchors and P05 final report requirement.
- Proof failure skips final report consistency; active gate validation automatically checks new requirements.
- V1.2 plain-Thai narrative policy, financial/valuation engines, sector adapters and investment mandate template retained.
- Added synthetic positive and adversarial tests; no live issuer certification or runtime integration claimed.

# Changelog

## 1.2.0 — Business Understanding First
- Mandatory long-form Business_Story.md in all five stages; P01 normally 10–20 minutes or longer.
- Everyday Thai policy, chapter roadmap, customer stories, causal history and future scenarios; optional short summaries only.
- Reader-review contract and gate checks for hashed story and completed review coverage; legacy manifests require targeted presentation review.
- Financial engines, sector adapters, investment mandate defaults and core research methodology retained.

## 1.1.0
- Preserved all five original stages and 12 sector adapters; expanded their mandatory tasks.
- Added narrative-first historical event ledger, causal future scenarios, falsification and investor briefs.
- Added deterministic calculation helpers, structured claim/financial checks, gate and active version validation.
- Added proposed immutable-by-policy mandate and separate workflow/evidence/verification/analytical/authorization states.
- Added regression tests and manual qualitative evaluation cases. No live issuer certification or client integration test.
- Deliberate limits: no new database/server; no automatic trading; no claim of source authenticity or secure approval enforcement. Reduced operating model does not replace full three-statement accounting. See README and reference 09.
