# R0 — internal consistency

The round that runs before anyone argues about the thesis.

## Why it exists

R1-R5 attack the *reasoning*. R0 attacks something cheaper and more embarrassing:
whether the document agrees with itself.

This became possible only when stock-grill's input changed from "the output of
five skills" to "one HTML file with a fixed section structure". A remembered
analysis cannot be cross-checked against itself; a file can.

It runs first because its findings invalidate the rounds above it. If §5 and §3
disagree about the current price, every return figure in §6 is computed off one
of two different numbers, and debating the bull case is premature.

## The checks

`scripts/read_report.py` runs these mechanically. Nine of the ten are pure
arithmetic or structure — no judgement, no false modesty needed about them.

| Code | Severity | What it catches |
|---|---|---|
| `NUMBER_UNBOUND` | high | R0-BIND (`--manifest`): a figure a reader sees (prose, table, stat card, chart text, alt/title/placeholder/option text, embedded SVG) equals no claim, and no check result, in the Step 5.5 manifest at the precision printed |
| `MANIFEST_INVALID` | high | the Step 5.5 pack no longer passes `validate_pack.py` |
| `MANIFEST_MISMATCH` | high | the manifest's ticker (case as written) is not in the report's title, header or headings — another company's pack. Another *run's* pack for the same ticker is not detected |
| `BIND_NOT_RUN` | high | `--strict` with no `--manifest`: nothing was checked against the evidence pack |
| `WORD_NUMBER` | high | a figure written in words (`forty baht`, `ห้าสิบบาท`), with or without a manifest |
| `TEXT_OUTSIDE_HTML` | high | a script, an event handler (`onerror=`) or CSS (`content:` with a digit, a number word, `counter()`, `attr()`; `quotes`, `list-style-type` strings; `@import`; `counter-reset`/`counter-set`/`counter-increment` with a number) adds text R0 cannot read |
| `EMBEDDED_CONTENT` | high | a frame, `<object>`, `srcdoc`, outside script or stylesheet, an image that is not a raster `data:` URI (an outside or relative file, an SVG in `srcset` or in a CSS `url()`), or `<meta http-equiv="refresh">` pulls in content R0 cannot read |
| `BIDI_OVERRIDE` | high | a bidi override character (U+202A–202E), `<bdo>` or `unicode-bidi: bidi-override` draws digits in reverse: the HTML says 12.4 and the reader sees 4.21 |
| `TEMPLATE_EXTERNAL` | high with `--strict`, else medium | `--template` named a file other than this repository's bf-report template, so any text in it would pass as template |
| `VALIDATOR_EXTERNAL` | high with `--strict`, else medium | the reading rules came from a `validate_pack.py` outside this repository (`--validator` or `MIDAS_VALIDATE_PACK`) |
| `SOURCE_NOT_DOCUMENT` | high | the report cites memory or general knowledge anywhere (`my own memory`, `what I remember`, `recollection`, `จำมา`), or the sources block cites an AI chat tool |
| `SOURCES_UNTRACEABLE` | high | the sources block names no link, filing, company document or data provider |
| `UNFILLED` | high | `<!-- FILL -->` markers left in the document |
| `PLACEHOLDER` | high | `[฿0,000]`-style template placeholders never replaced |
| `PRICE_DISAGREE` | high | "current price" differs between sections beyond tolerance — the sections were built from different data pulls |
| `PROB_SUM` | high | scenario probabilities do not sum to 100% |
| `NO_DISCLAIMER` | high | the not-financial-advice line is missing |
| `SECTION_MISSING` | medium | an expected numbered section is absent |
| `LINK_BROKEN` | medium | a cross-reference points at an anchor that does not exist |
| `TARGET_UNANCHORED` | medium | §6 carries a target >60% above the §3 fair value |
| `PROB_NO_VIEW` | medium | no scenario reaches 50% — `investment-synthesis`'s own rule calls that no view |
| `FV_NOT_FOUND` | medium | no fair-value stat card, so targets cannot be checked at all |
| `NO_SOURCES` | medium | no sources block near the end |
| `SOURCES_UNREAD` | medium | "source" appears near the end but no sources heading or `Sources:` paragraph could be read |
| `NO_ASOF` | medium | no as-of date, so staleness cannot be judged |
| `FALLBACK_PRESENT` | low | FALLBACK-tagged figures present — confirm the flag is explained, not just printed |
| `SECTION_THIN` | low | a section under 200 characters of prose — a stub |
| `WORDS_NOT_CHECKED` | low | `report-storytelling`'s `validate_pack.py` was not found, so word numbers were not checked |

"Current price" is read under English and Thai labels (`ราคาปัจจุบัน`,
`ราคาหุ้นวันนี้`, `ราคาล่าสุด`, `ราคาตลาด`, `share price`, `last close`, …) on stat
cards in any markup (a value block next to its label), in a table row (label
cell, then value cell, skipping a unit cell such as `THB`), under a column head
in a two-row table, in a `<dt>`/`<dd>` pair, and in running text (the first
figure that reads as a price within 40 characters after the label: a currency
mark, a decimal or `บาท` after it). Values may carry `บาท`/`THB`. Running-text
labels include `trades at`, `closed at`, `ราคาหุ้นตอนนี้`, `ราคาหุ้น ณ วันนี้`,
`ราคาปิด`, `ปิดล่าสุด`, `ซื้อขายที่`. Short labels (`Close`, `Price
(THB)`, `Close (13 Aug)`, `Price, THB`, `ราคา ณ 13 ส.ค.`, `ราคาหุ้น`) count only
as a whole card or cell label. A word before the label (`week`, `from`) counts
against it only inside the label's own clause. Labels
for other prices (target, entry, stop, 52-week high, previous close, a price
the stock fell from, P/B) are excluded. Fair value is read under `มูลค่ายุติธรรม`, `ราคาเหมาะสม`,
`มูลค่าที่แท้จริง` as well as the English labels.

## R0-BIND: the report is the evidence pack, rendered

Step 5.5 binds every number in `report-ready.md` to a claim. Without R0-BIND the
chain broke at Step 6: `bf-report` could add a row, a target or a chart label and
nothing compared it with anything. With `--manifest`, R0 reads the HTML's text as markup, not as pixels: scripts
and styles skipped (and scanned for text they would add), inline tags and SVG
`<tspan>` joined, CDATA and declarative shadow roots read, embedded SVG/HTML
read, Thai, full-width, mathematical-letter and look-alike characters folded
(a letter O or l inside a number is read as 0 or 1, keycap digits are joined,
a superscript after a number is a separate footnote mark), alt, title,
placeholder and option text included, and list numbers set by `start` or
`value` read. `<label>` and `<math>` are inline, as browsers draw them. Text that `hidden`, inline
CSS or a single-class CSS rule may take out of view is read both with and
without it. It applies `validate_pack.py`'s own P1/P2 rules, imported from this
repository's `report-storytelling` (an outside copy is flagged), so the two gates
cannot disagree about what counts as a number.

What binds without being a claim:

- a check's proved result (`expected`), e.g. probabilities that sum to 100%;
- the bf-report template's own fixed text (contents numbers, `1.1`-style
  subsection headings, the sensitivity-grid column and row heads,
  `~12 mo`/`~24 mo`/`~36 mo`): the same text, in the same section, in the same
  kind of element (a column head stays a column head; a `<p>` or a data cell
  never matches), and no more times than the template has it. Change one
  character and it is bound again. Data cells and stat values are never
  template; the template's `100%` totals bind through the probability check;
- a heading's or contents link's own section number: a heading whose id names
  the section it sits in (`<h3 id="s7-2">7.2 …` inside `s7`), a contents link to
  a section or heading that exists, or a heading with no id that opens with its
  own section's number. A part above 20 (`4.50`) or a unit after the number
  (`45% upside`, `4.99 baht`) makes it a figure again.

Known limits (found by an independent adversarial review; open):

- R0-BIND checks values, not meaning: a wrong figure that equals another claim
  passes (`operating margin 20%` binds to a 20% margin-of-safety claim), and
  units are not compared (`13.40x` binds to a ฿13.40 price), the same as Step
  5.5's P1.
- Rounding binds: a claim of 16.80 printed as `17` passes, because a printed
  integer is read at integer precision.
- Whole numbers 0–12 with no unit in prose, and years (1900–2100, 2400–2700)
  with no unit and no thousands comma, are not checked. A bare 0–12 in a table
  cell or stat value is.
- Accounting brackets on a percent (`(22%)`) are read as positive; print `−22%`.
- A unit conversion (`฿135.4bn` for a 135,440 THB m claim) is refused; print
  the figure as the pack holds it.
- Two inline values with no space between them (`<span>13.40</span><span>16.80</span>`)
  read as one number, as they would on screen without CSS spacing.
- CSS is not run: text hidden or moved by a complex selector, a media query or a
  stylesheet rule other than a single class is read as shown. Obfuscated script
  that the write patterns miss is not read.
- Axis tick labels on a chart are figures; they must be claims or left off.
- Automatic list numbering is not read: an `<ol>` of 13 or more items, or
  `<ol reversed>`, shows numbers that are not in the HTML. `start`, `value` and
  CSS counters with a number are read or refused.
- Text inside a raster `data:` image (the logo, the TradingView chart snapshot)
  is not read.
- The template's column heads can be moved within their section as long as they
  stay column heads and are not repeated.
- A claim appended to the manifest after Step 5.5 binds as long as the pack still
  validates. Nothing yet records the manifest's hash at Step 5.5.
- Without `--manifest`, a figure that contradicts another (R03: margin 12% in §7
  vs 4.6–5.8% elsewhere) is not caught. The pipeline runs `--strict`.
- The sources check proves the block names something openable, not that the
  figures came from it.

## Two things the checks get right that are easy to get wrong

**Numbers live in tables, not only in prose.** A scenario target is always in a
table cell. An early version of the parser read only the narrative text, so
`TARGET_UNANCHORED` silently never fired on any real report — the check existed,
passed, and was worthless. Section numbers are now gathered from prose *and*
table cells.

**A return and a price can be the same number.** `+55%` and `฿55.00` both reduce
to `55` once symbols are stripped, and treating a bull-case return as a price
target produced a confident finding on a perfectly correct report. Target
detection now prefers **currency-marked** figures, falls back to
percent-excluded numbers only when a report carries no currency marks at all,
and downgrades its own severity when it has to.

That second one is the general lesson for this round: a check that fires wrongly
is worse than no check, because it trains the reader to skim past R0.

## Judgement checks R0 hands to the reader

Mechanically detectable is not the same as mechanically decidable. These are
surfaced with evidence, then handed over:

- **Does §7's ranked risk match the most sensitive input in §3's grid?** If the
  grid says terminal growth moves fair value most but §7 leads on competition,
  the report is watching the wrong thing.
- **Does §5's stop contradict §6's thesis-breaker?** A technical stop 8% below
  entry and a thesis-breaker 20% below leaves no rule for what to do in between.
- **Does every figure in the prose appear in the sources table?** A number with
  no provenance is a number someone typed.

## Running it

```bash
python scripts/read_report.py TU_BF-Report.html            # readable
python scripts/read_report.py report.html --json           # findings as JSON
python scripts/read_report.py report.html --extract        # structured extract for R1-R5
python scripts/read_report.py report.html --tolerance 2    # looser price agreement
python scripts/read_report.py report.html --manifest pack/report-manifest.json --strict   # pipeline: R0-BIND on
```

Exit 0 clean, 1 findings, 2 unreadable (report, manifest or validator).

## Feeding R1-R5

`--extract` emits sections, stat cards, tables, anchors and per-section numbers.
Use it so every later question can cite a section: not "what if margins fall"
but "§3 assumes 5.1% operating margin and §2 shows the last reported year at
4.6% — which one is the thesis relying on".
