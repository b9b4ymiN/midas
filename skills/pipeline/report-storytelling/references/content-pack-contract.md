# Report-ready content pack v1.1 — contract

Deliver three companion files in a `report-storytelling/` folder next to the ticker's research work:

- **`report-ready.md`**: complete reader-edited sections, tables, original caveats and sources. This is narrative content for BF-Report, **not HTML**.
- **`report-manifest.json`**: audit and mapping described below. A JSON file allows simple deterministic validation and traceability without parsing finance numbers from prose.
- **`evidence-review.md`**: verification summary, evidence reviewed, material issues, unresolved ambiguities, and suggested upstream fixes. It is **not** a substitute for original filings.

## `report-manifest.json`

Top-level keys:

- `schema_version`: `"1.1"`. Version 1.0 is refused: it had no proof binding (see "Proof binding" below).
- `report_id`, `ticker`, `as_of`, `language`, `audience`, `upstream_snapshot` (path or stable identifier, not a fabricated URL).
- `source_sections`: ordered array of original section identifiers including executive summary and appendix.
- `sections`: each `{ "id", "source_ids": [...], "content_heading", "completeness": "COMPLETE" }`; sections can be reordered/merged but every `source_sections` ID must remain covered.
- `claims`: each `{ "id", "source_step", "source_ref", "period", "unit", "basis", "classification", "verification", "value" }`. `value` is numeric when applicable, in the same unit the manuscript prints (write a claim in THB m if the text says ล้านบาท). Use unit `ratio`, `probability` or `fraction` for values that the text prints as a percent. May include description/source URL if available; don't make one up. A claim marked `PRIMARY_VERIFIED` or `CROSS_CHECKED` also carries `"evidence": {"path", "sha256"}`: the raw filing/page (PDF, HTML, XLSX) saved inside the pack folder and its SHA-256.
- `issues`: each `{ "id", "severity": "BLOCKER|MAJOR|MINOR", "status": "OPEN|RESOLVED|ACCEPTED_WITH_DISCLOSURE", "owner", "claim_ids": [...], "explanation", "suggested_action", "evidence_refs": [...] }`. A `BLOCKER` set to `RESOLVED` also carries `"resolution": {"by", "rerun_artifact"}`: `by` must equal `owner` (never `report-storytelling`) and `rerun_artifact` is a file inside the pack folder produced by the owner's re-run.
- `checks`: each `{ "id", "kind", "input_claims", "expected", "tolerance" }` (optional `inputs` must equal the bound claim values) with supported kinds `pct_change`, `difference`, `spread_pp`, `weighted_sum`, `sum`; see script documentation.
- `visuals`: each `{ "id", "question", "takeaway_title", "chart_type", "classification", "unit", "period", "basis", "source_claim_ids": [...], "data": [{"label","value", "claim_id"}], "source_note", "text_fallback" }`.
- `disclaimer`: contains "Not financial advice".

**Warning:** Do not generate manifest claims *from invented final prose*. The manifest is created from the *upstream facts* before the rewrite. The validator now refuses any number in `report-ready.md` that no claim carries (P1), but it cannot tell whether a claim itself came from upstream or was invented to make the text pass. Manual/AI QA remains necessary.

## Proof binding (schema 1.1)

`validate_pack.py` runs these with the manifest's folder as the pack directory:

| Code | Rule | Closes |
|---|---|---|
| P1 | Every number a reader sees equals a claim value at the precision printed, rounded half-up. Scanned: `report-ready.md` and each visual's `question`, `takeaway_title`, `source_note`, `text_fallback` and data labels. Read as a reader sees it: HTML entities decoded, zero-width characters dropped, Thai/full-width/superscript digits, inside `_`/`*` markup, glued to Thai text, after a price prefix (`THB`, `Bt`, `TP`, `PE`, `$`, `฿`, any case), and letter-glued numbers that carry a unit (`PE15.2x`, `Bt1.5bn`). A percent (`%`, `pp`, `จุดเปอร์เซ็นต์`) binds percent claims (`%`, `pp`) and `ratio`/`probability`/`fraction` claims ×100; any other number binds non-percent claims. A leading minus or en dash, and `(50) ล้านบาท`, are negative; a range `4.6-5.8%` is not. Not data: years (1900–2100, BE 2400–2700; `ปี 68`, `3/68`, `FY'25`, `FY2025-26`, `2568-69`), integers 0–12 with no unit, dates, times (`14:30`, `16.30 น.`), URLs, footnote marks `[^13]`, page/table/figure/step/section numbers with no unit after them, phone numbers, and names such as `TFRS 16`, `ISO 9001`, `SET50`, `โควิด-19`, `56-1` (any hyphen or dash). A year after `ปี`/`พ.ศ.`/`in`/`since`/`FY` stays a year when `บาท`/`baht` follows. Numbers from thirteen up must be digits: `forty`, `thirty-day`, `สี่สิบ`, `ห้าล้าน` are refused with or without a unit. | Unbound fair value or price in prose or chart text |
| P2 | Numbers spelled in words are refused: Thai (`ห้าพันสามร้อยล้าน`, `ห้าบาท`, `สองเท่า`, `ร้อยละเจ็ด`, `ร้อยบาท`, `พันล้านบาท`) and English with a unit or magnitude (`forty per share`, `seventeen percent`, `three trillion`). Digits followed by a magnitude word (`1,500 million baht`, `1.5 พันล้านบาท`) are numbers, not words. | Word numbers that dodge P1 |
| P3 | `PRIMARY_VERIFIED`/`CROSS_CHECKED` claims need `evidence {path, sha256}` to a raw document inside the pack. | Self-applied verification labels, fake URLs |
| P4 | A `RESOLVED` BLOCKER needs an `owner` from the upstream analysis skills (exact name), `resolution.by == owner`, and a non-empty `rerun_artifact` file in the pack that is not, and does not link to, one of the pack's own files. | Editor closing its own blocker |
| P5 | Checks bind inputs with `input_claims` (`{"a": "claim_id"}`, `{"values": ["id", ...]}`); typed `inputs` must equal the bound values and name no extra key; a claim id may not repeat in one list; `tolerance` may not exceed 1% of `expected` (or 0.01). Optional `result_claim` names the claim the text prints for the result; its value must equal `expected`. | Arithmetic on retyped numbers, checks too loose to prove anything |
| P6 | An empty claim ledger is refused. | Empty manifest |

Known limits (checked by an adversarial run, not closed by this version):

- P1 matches values, and "unit" means only percent versus non-percent. A wrong number that equals another claim passes (`1.10 บาท` binds a 1.10 times claim), and a whole number rounds coarsely (`1 บาท` binds 0.86). A claim must be written in the scale the text prints: a 5,300 THB m claim does not bind `5.3 พันล้านบาท`.
- A derived number the text prints is bound to its check only when the check names it in `result_claim`; nothing forces that link yet.
- Visuals classified `ILLUSTRATION` may plot any value. English word numbers without a unit (`ninety-nine and a half`) are not refused.
- A bare number right after a label word with no unit after it (`หน้า 120`, `ข้อ 9.5`) is read as a label, not data.
- The validator cannot tell an upstream claim from one invented to make the text pass. A claim marked `SOURCE_ONLY` binds as well as a verified one; only P3 claims carry proof.
- P3 proves a raw-looking file (PDF, HTML, ZIP-based office file) with the stated hash sits in the pack, not that it came from the cited source. A model can still write a fake `<html>` file. Closing this needs the fetch tool, not the model, to write raw files and a hash log.
- P4 checks a RESOLVED BLOCKER. A `rerun_artifact` is any non-empty file; P4 cannot tell a real re-run output from a copied file. It cannot see history, so an issue rewritten from BLOCKER to MAJOR, or to ACCEPTED_WITH_DISCLOSURE, is not caught here.
- Counts that are honest data still need a claim: `ถือหุ้น 100%`, `30 ปี`. Integers 0–12 without a unit are not checked, nor are years with no unit and no thousands comma.
- The HTML report from `bf-report` is not checked here; `stock-grill`'s R0-BIND (`read_report.py --manifest`) applies P1/P2 to it against this manifest.

## Check semantics

Inputs come from `input_claims`; the values below are the bound claim values.

- `pct_change`: inputs `{ "previous": 2768, "current": 2350 }`; expected percentage, e.g. `-15.101156`.
- `difference`: inputs `{ "a": 1.10, "b": 0.86 }`; expected `a-b` in the **same input unit** (e.g. 0.24 times).
- `spread_pp`: inputs `{ "a": 9.96, "b": 9.5 }`; expected `a-b` in **percentage points**; do not apply this name to leverage ratios.
- `weighted_sum`: inputs `{ "values": [...], "weights": [...] }`; expected sum of weight*value, weights must total 1 (tolerance 0.00001).
- `sum`: inputs `{ "values": [...] }`; expected arithmetic sum.

All check values and weights must be finite numbers. JSON booleans are not valid numbers.

## Handoff and refusal

- Run the validator and record exit status. A `BLOCKER` in any non-`RESOLVED` state refuses final handoff; so do a check mismatch and any P1–P6 failure.
- A completed editorial `content pack` is not itself a verified equity analysis. The reader-ready manuscript must still undergo primary-source review and subsequent HTML R0/R1–R5 checks.
- If user requests only a standalone reader edition of historical content, the pack may be produced with disclosed blockers as **DRAFT** for educational use; do not declare it validated or publish it as final.
- BF-Report should keep independent original upstream data available when rendering and must not overwrite its financial figures from editorial guesses.

## Export example

See `examples/minimal-report-manifest.json` for structural behavior. It is a fictional fixture, **not current MINT market data**.