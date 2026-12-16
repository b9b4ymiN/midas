# midas-skills

## 1.1.0

### Minor Changes

- [#1](https://github.com/b9b4ymiN/midas/pull/1) [`1bf1535`](https://github.com/b9b4ymiN/midas/commit/1bf153554924b556a28dee0693a91037732b44ad) Thanks [@b9b4ymiN](https://github.com/b9b4ymiN)! - Make the report gates prove what they pass, and stop growth on a short history

  The Step 5.5 validator checked the pack's own structure and the arithmetic it declared, so a pack could pass with a fair value typed into the prose and no claim behind it, a number spelled out in Thai words, a claim labelled PRIMARY_VERIFIED with a one-line text file as its source, or a BLOCKER closed by the editor itself. Each of those passed in an adversarial run; each is now refused. The validator still cannot tell an invented claim from an upstream one, and a model-written fake HTML file still passes P3; the contract lists these limits.

  - **`report-storytelling`** content pack is now schema 1.1. `validate_pack.py` binds every number in `report-ready.md` and in chart text to a claim value of the same unit (P1), refuses numbers written in words (P2), pins PRIMARY_VERIFIED and CROSS_CHECKED claims to a raw-looking document in the pack by SHA-256 (P3), lets only a BLOCKER's upstream owner close it with a re-run artifact (P4), feeds checks from claim ids instead of retyped numbers (P5), and refuses numbers with an empty ledger (P6). Packs at 1.0 are refused with a migration hint.
  - **`earnings-quality`** `normalize.py` no longer answers YES to stacking growth on fewer than 5 years of history: the base is `PROVISIONAL`, and `--strict` (used by the pipeline) exits 3.
  - **CI** runs every Python and shell test suite through `scripts/run-tests.sh`, with `requirements.txt` for numpy, scipy and pytest. The lockfile is regenerated so `npm ci` installs cleanly on npm 10.

- [`819de08`](https://github.com/b9b4ymiN/midas/commit/819de0888c34f0b5dbe34dc23377b7cd33988287) Thanks [@b9b4ymiN](https://github.com/b9b4ymiN)! - Let the compounding line finish the thought: what the market thinks, and what to do about it

  The Future Compounder run used to stop at the verdict. A reader who had just been told a business could compound for a decade was left with nowhere to go with it, and the write-up itself was typeset from scratch every time — no house style, no logo, no charts.

  Three changes:

  - **`compounder-stage-chart`** reads the share price on monthly and weekly bars at long-horizon settings, dates the phase it has been in, and crosses that with where the business is in its own life cycle. The disagreements are the point: a business compounding while its chart has been falling for two years is a question, not a coincidence. It runs for every company, including one that failed.
  - **`compounder-accumulation-plan`** runs only for companies the compounding work cleared, behind a mechanical gate that reads the thesis pack and never sees a price. Where it passes, it answers what today's price already assumes rather than what the company is worth — the growth baked into the price against the growth the engine has shown — and turns that into three price bands and a conditional plan whose shape depends on which leg binds the thesis. Where it blocks, the report stops at the verdict and says what would reopen it.
  - **The report becomes a document.** `compounder-bf-report` ships a green design system, a fillable HTML scaffold with a theme-aware palette, a working mobile table of contents and print rules, and a logo chain. Its opening is now an article of 3,000–6,000 characters rather than a capped summary block, because at 2,000 characters the only way to fit the finding was to write a specification.

  The core layers are unchanged and still refuse to look at price: the exclusions now bind layers 0–5 explicitly, and the two new layers may never revise a verdict, a leg rating, or an evidence class. No fair value, no target price, and no entry geometry is produced anywhere in the run.

- [#2](https://github.com/b9b4ymiN/midas/pull/2) [`114efff`](https://github.com/b9b4ymiN/midas/commit/114effff9eaa84258a35c9046a8d54fd2955eb0f) Thanks [@b9b4ymiN](https://github.com/b9b4ymiN)! - stock-grill R0-BIND: with `--manifest`, every figure a reader sees in the BF-Report HTML must be a claim in the Step 5.5 content pack (same reading rules as `validate_pack.py`). R0 reads text hidden by markup both ways, embedded SVG/HTML, CDATA, shadow roots and form text, and refuses numbers written in words, text added by scripts, handlers or CSS (counters included), frames, outside or SVG images, bidi overrides, a validator or template from outside the repo, and memory or AI chat cited as a source; it reads Thai and English current-price labels on cards, tables, definition lists and prose. The bf-report template's fixed text (same section, same kind of element, once each) and a check's proved result bind. `validate_pack.py` (shared with Step 5.5): a number at the very start of a text is no longer read as negative; more minus signs (non-breaking and full-width hyphens, ▼), `pct`, `×`, fractions, full-width and look-alike letters, comma-grouped numbers are never years, dotted dates and `52-week` are labels, spelled-out numbers from thirteen up (`forty`, `thirty-day`, `สี่สิบ`, `ห้าล้าน`) are refused with or without a unit, typographic hyphens in `COVID‑19`/`TFRS‑16`/`56‑1` are not minus signs, a year after `ปี`/`in` stays a year before `บาท`, and keycaps, math letters, superscript marks and a letter O inside a number are read as a reader sees them.

### Patch Changes

- [`dac9547`](https://github.com/b9b4ymiN/midas/commit/dac9547eb8ef41046fe4199ecea251689effee5e) Thanks [@b9b4ymiN](https://github.com/b9b4ymiN)! - Two defects the ANTA Sports run found in the accumulation layer

  Running the pipeline end to end on a company it was not built against surfaced both of these. Neither was visible from reading the code.

  - **The gate told the pack it had no binding constraint.** The `proven-compounder` branch carried "with no binding constraint" as fixed wording, which contradicted the `binding_leg` field sitting beside it in the same pack. It now names the leg and says that it constrains the rate rather than blocking the plan.
  - **The bands stopped discriminating and said nothing about it.** ANTA trades below what a no-growth business would be worth at a 10% required return, so inverting the expectations arithmetic put the accumulate ceiling at 3.28 times the traded price — every price a buyer could pay landed in one band. The arithmetic was right and the output was useless. `plan_math.py` now reports `band_discrimination`, flagging `BANDS_DO_NOT_DISCRIMINATE` when the ceiling is more than twice the price, and `accumulation-plan.md` requires the report to say so in words instead of quoting a ceiling nobody will ever see. The plan's shape then has to come from the staging and the kill conditions.
