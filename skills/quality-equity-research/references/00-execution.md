# Execution, research planning and evidence protocol

## T00 — Intake (DoD: resolved security identity and research scope)
Resolve exchange + ticker + share class + entity/ISIN, fiscal calendar, currency (reporting/trading/investor), accounting basis, corporate actions, consolidated scope, industry and business model. ADR ratio and shares/units must be handled explicitly. Resolve user objective, horizon, benchmark, risk tolerance/required return if decision stage, existing files, source constraints. Defaults are documented, not invented preferences. Do not ask known answers again. If new issue is unclear, use a short, plain-language question (in the route's document language; e.g. "Do you want a cheap stock within 1–2 years, or will you wait 5 years if the business is good?", Thai: "ต้องการหุ้นราคาถูกใน 1–2 ปี หรือยอมรอ 5 ปีถ้าธุรกิจดี?").

## T01 — Capability and methodology discovery (DoD: capability register)
List tools actually available: filings, web, local workspace, skills, Brain MCP, market data, calculation runtime, independent agents. Read applicable existing skill content, not just name. Record path/version/hash if available, precedence/conflicts. For Brain MCP use documented discovery/API only; read scoped research records by issuer; cross-check age and sources; store findings with source IDs and status, not secrets. If unavailable, local state is enough; in pure chat export a handoff. Never assume access to paths or simulate calls. If mandated capability missing, HOLD or explicit fallback approval.

## T02 — Plan and graph (DoD: user approval recorded)
Present a 200–300-word overview in the route's document language plus task table: node_id, question, upstream IDs, source requirements, deliverable, DoD, expected verification. Mark critical path, fan-out/fan-in, gate dependencies; critical path reflects actual durations if known, otherwise describe logical bottleneck. No unapproved research beyond intake/plan preparation. At plan review offer scope tradeoffs, not speculative results. For user-approved auto-advance, record exact authorization and still enforce evidence gates.

## T03 — Execute and merge (DoD: all mandatory tasks verified or blocked)
Researcher branches produce immutable source-specific drafts. Merge owner deduplicates by security + metric + period + basis + scenario + revision; conflict ledger records discrepancies and chosen basis. Preserve raw evidence. Reviewer checks original source locators, arithmetic, definition and interpretation. If tools support separate agents, assign reviewer distinct from producer; otherwise label self-review explicitly. Default max 3 active branches, adjust to actual runtime; no claims of speed/parallelism without execution. Use localized repair with affected-node list, rerun downstream calculations if inputs changed. If error persists or source locked, report and stop that branch; don't bypass access controls.

## Evidence rules
1. Prefer regulatory filings, audited notes, company presentations, official statistics, issuer announcements. Management claims are not independent proof of moat. Use customer, supplier and trade sources with conflicts/sampling limits. News must distinguish event date from publication date.
2. For numerical data: direct document + URL or accession + page/table/section + reporting period + units + currency + accounting standard + publication date + retrieval timestamp. For qualitative claims: claim_id, source_id, exact locator, paraphrase, claim type, evidence against, confidence. Do not use an inaccessible document title as if read. If PDF table unreadable, inspect its pages or mark not retrieved.
3. Use as-of date; distinguish publication date, historical observation and retrieved date. No future data in historical backtests. Identify restatements; retain both original and restated vintages. For TTM avoid overlapping YTD totals. Reconstruct standalone quarters by subtraction only on consistent basis; tag calculated.
4. Quote sparingly; summarize accurately. Separate facts, management views, consensus, analyst inference, scenarios and missing data. Never turn estimates into reported figures. Missing data is blank/null with reason, not zero. For ratios state numerator/denominator periods and formula. Record conflicting values, tolerance and explanation. Use exact source figures for calculations, round presentation only.
5. Do not force a number when disclosure unavailable. Separate NOT_DISCLOSED (confirmed absence), NOT_RETRIEVED (not accessed), UNVERIFIED (found but not verified), NOT_APPLICABLE (inappropriate metric). No invented historical EPS revisions or segment margins. Proprietary data unavailable is a limitation, not a license to guess.
6. Source quality: direct official audited > official unaudited/management statements > regulator statistics/credible independent sources > aggregators > anecdote. Prioritize fit and freshness; source grade is not truth by itself. Cross-check consequential claims with additional independent evidence where possible.

## Verification gates
- Critical: wrong company/share class/currency; material erroneous period/valuation, fabricated source, unsupported assumption driving thesis, arithmetic or double-count errors. Block dependent stages.
- High: unresolved material moat/earnings uncertainty, missing significant liability or acquisition economics; repair or hold. If legitimately unavoidable, reflect in bounds and gate outcome; never mark as fully proven.
- Medium/Low: nonmaterial gaps/presentation; log and proceed only if gate allows.
- For each task record acceptance criteria, observed result, evidence IDs, verification mode, finding severity, repair ID and status. No fake PASS. A completed research task can have outcome FAIL for investment thesis.

## Gate report and handoff
Use templates in assets. Every module ends with the primary Business_Story.md, optional orientation summary, N/D sections, evidence matrix, unresolved questions, key bear case, artifact paths (only if written), task verification log, analytical outcome, approval status. User may approve an accurate report whose conclusion is FAIL. Do not automatically begin next module. When resuming, identify last approved checkpoint and stale sources; refresh material changes, invalidate dependent approvals where needed. If requested stage skips upstream, make a limited-scope report; no final investability claim.


## V1.1 execution override
Use 08-narrative-research and 09-verification. Run numerical verification before lock, store actual output, distinguish artifact integrity from source truth. Preserve scoped approvals and version snapshots. Independent review only when actually separate. Default Deep Research.

V1.2: the 200–300-word plan is a planning constraint only, never a report-length constraint. Review the actual Business Story under 10-business-story.md before approval. If a specialist reporting instruction is shorter, retain it as an optional summary, not a substitute for the reader-facing story.

## V1.3 proof-first acceptance
Apply [Proof before consistency](11-proof-before-consistency.md) before gate review; source, row, calculation and material claim receipts are mandatory, then bind report numbers and claims to verified results. No PASS on consistent but unsupported data. Preserve the narrative-first plain-language reader policy, in the route's document language.
