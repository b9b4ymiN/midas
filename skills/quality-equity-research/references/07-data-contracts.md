# Data contracts and workspace handoff

## Research workspace (outside skill directory)
Choose user-approved workspace and sanitized unique ID such as `NYSE-FERG`, `SET-NNCL`, or `TSE-4432`; include share class when needed. Never overwrite unrelated files. One issuer research instance per as-of/basis; retain previous versions. All paths below relative to workspace; if runtime cannot write files use equivalent copyable sections.

```
<workspace>/<security-id>/
  00_Control/
    route.json            # midas-route-v1: line, document language, the user's question (SKILL.md §0)
    Research_State.json
    Research_Plan.md
    Dependency_Graph.md
    Source_Registry.csv
    Assumptions_Register.csv
    Decision_Log.md
    Conflicts_and_Repairs.md
  01_Business/
  02_Moat/
  03_Financials/
  04_Growth/
  05_Valuation/
```
Each stage: Narratives.md, Numbers.md, Sources.md, Verification.md, Gate.md, Handoff.json + appropriate stage-specific files. Do not duplicate raw data unnecessarily; refer to row IDs in canonical dataset. Stage folders may be versioned. Keep one merge writer and use safe temporary file + atomic replace where available. Record hash/version if available, don't invent. Do not commit private data or secrets to public repositories.

## Financial dataset
Use `assets/financial-data.csv` as header. One row per metric/period/scope/basis/vintage/scenario; unique row_id. Distinguish absolute monetary values, ratios, percentages, per-share units and share counts. Do not mix millions and billions without conversion. Dates ISO 8601, time with timezone where relevant. `value` numeric or blank (missing); `data_type` enumerated in SKILL.md. `verification_status` = PENDING / VERIFIED / CONFLICT / BLOCKED / SELF_REVIEWED, with reviewer details in verification log. `source_id` references source registry; multiple input rows linked by `input_row_ids` (semicolon delimited inside quoted CSV). Derived fields use explicit formula and consistent unit. Guidance/consensus/forecast rows separate from actuals. Scenarios are assumption-tagged; no probabilities unless justified. Market timestamps and as-of date required. No blank source for reported data.

For raw vs restated data, keep both rows and point `supersedes_row_id` to previous row; do not silently replace. Select current verified basis explicitly. At G3 lock Financial_Master version; at G4 lock forecast assumptions version. Downstream file references these versions. Repairs affecting data increment version and mark affected stages REVIEW_REQUIRED in state; user reapprove material changes before final use.

## Source registry
CSV: `source_id,issuer,title,publisher,document_type,url_or_accession,publication_date,period_end,retrieved_at,source_grade,access_status,notes`.
Source IDs immutable per document/vintage. Locate each financial row by page/section/table; if webpage no pages use heading/table and URL. `access_status` = READ / PARTIAL / UNAVAILABLE. Never cite UNAVAILABLE as inspected. Preserve user-provided material as separate origin and verify material claims independently where possible.

## Narrative claim registry
Each narrative uses N01... IDs local to stage, claims use e.g. P02-N05-C001. For material claims write: claim, evidence IDs/locators, opposing evidence, fact/inference/assumption, confidence (high/medium/low with reason), linked metrics, open issues. Explicitly identify management claims. Use clear prose and tables; not every sentence needs separate ledger row, but consequential conclusions must be traceable. Numbers section D01... links to data row IDs, period and calculation definitions.

## Assumptions register
CSV: `assumption_id,stage,scenario,metric,value,unit,period,rationale,source_ids,confidence,sensitivity,approval_status,version`.
Never edit approved assumption silently. Distinguish management forecast, consensus, independent scenario and user constraints. Store valuation rate choices and sector adapter decisions.

## Gate status and handoff
Use assets/research-state.json as starting state. Approval objects include `status`, `approved_by` (actual user or delegated authorization), `approved_at` (actual or null), `scope`, and evidence/decision reference. Never prefill approval. Execution status: NOT_STARTED, PLAN, PLAN_APPROVED, RUNNING, VERIFY, REVIEW_READY, APPROVED, BLOCKED, REPAIR_REQUIRED, REVIEW_REQUIRED. Analytical outcome: NOT_ASSESSED, PASS, CONDITIONAL_PASS, HOLD, FAIL. Approval of report does not change outcome. Conditional scope explicitly lists permitted downstream tasks and pending requirements. Final model lock prohibited if material inputs unresolved. Handoff fields: security_id, stage, as_of, dataset_version, assumption_version, verified findings/row IDs, open issues, red flags, source IDs, gate report, tasks, next allowed tasks, blockers, approval. Record actual artifacts only.

## Cross-stage dependencies
P01 owns business taxonomy; P02 owns moat/peer claims; P03 owns historical financial definitions and data; P04 owns forecast assumptions and expectation evidence; P05 owns valuation/decision. No stage silently changes upstream definition. Reconcile P02 preliminary ratios with P03. Use locked forecast for all P05 valuation branches. Log repair impact with dependency IDs; stale reports cannot be used as approved baseline.


## V1.1 additions
Use 08/09. Add Business_Story.md (optional Investor_Brief.md as navigation), Event_Ledger.csv where relevant, Claim_Registry.json, Gate_Manifest.json, Calculation_Results.json and approved mandate snapshot. All material claims link to evidence; gate manifests reference hashed actual artifacts. Legacy state must be migrated to separate dimensions with PENDING/NOT_RUN unless evidence supports upgrade. Preserve original state and approval history.

## V1.2 reader artifacts
Every gate manifest names the run's `route` (`00_Control/route.json`, midas-route-v1, line `quality-equity-research`, hashed in `artifacts`; the same file for every stage of one run) — see SKILL.md §0. Each stage includes a hashed `Business_Story.md` referenced by `business_story` in the gate manifest and a `story_review` object with reviewer, mode and checks (see 10). The verification log records reviewer findings and actual section/claim locators. The story cites the same canonical sources and claims as the research dossier; no second dataset. For upgrades, preserve old manifests and approval history, reuse verified inputs, produce/review missing stories, version the revised manifests and run active state check. Existing gates lacking the new reader evidence require review before advancing under V1.2; do not erase earlier approval or rerun unaffected research.

## V1.3 proof-first acceptance
Apply [Proof before consistency](11-proof-before-consistency.md) before gate review; source, row, calculation and material claim receipts are mandatory, then bind report numbers and claims to verified results. No PASS on consistent but unsupported data. Preserve the narrative-first plain-language reader policy, in the route's document language.
