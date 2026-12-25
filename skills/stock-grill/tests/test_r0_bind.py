"""R0-BIND and the R0 holes an adversarial run found (R01, R03, R04, R05).

Each test starts from tests/fixture_clean.html and the fictional evidence pack in
tests/pack/ (every figure in the fixture is a claim there), makes one change,
and runs the real script."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "read_report.py"
CLEAN = (ROOT / "tests" / "fixture_clean.html").read_text(encoding="utf-8")
PACK = ROOT / "tests" / "pack"
PRICE_S5 = ('<div class="stat"><div class="v">฿13.40</div><div class="k">Current price</div>'
            '<div class="d flat">as of 13 Aug 2026</div></div></div>\n<p>Weekly')


class R0Case(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.pack = self.tmp / "pack"
        shutil.copytree(PACK, self.pack)

    def run_r0(self, html, *args, manifest=True, script=SCRIPT):
        page = self.tmp / "report.html"
        page.write_text(html, encoding="utf-8")
        extra = ["--manifest", str(self.pack / "report-manifest.json"), "--strict"] if manifest else []
        out = subprocess.run([sys.executable, "-I", str(script), str(page), "--json", *extra, *args],
                             capture_output=True, text=True)
        self.rc = out.returncode
        if out.returncode == 2:
            self.stderr = out.stderr
            return []
        return json.loads(out.stdout)["findings"]

    def codes(self, findings, severity=None):
        return {f["code"] for f in findings if severity is None or f["severity"] == severity}

    def manifest(self):
        return json.loads((self.pack / "report-manifest.json").read_text(encoding="utf-8"))

    def save(self, m):
        (self.pack / "report-manifest.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")


class BindTests(R0Case):
    def test_clean_report_with_its_pack_passes(self):
        self.assertEqual(self.run_r0(CLEAN), [])
        self.assertEqual(self.rc, 0)

    def test_numbered_strengths_and_weaknesses_lists_are_read_like_prose(self):
        """bf-report shows three numbered lists: the list numbers are not figures,
        the figures inside the lines are."""
        lines = "".join("<li><b>Point:</b> still true in the bad case. [estimate]</li>" for _ in range(14))
        good = "<h3>Strengths that hold in the bad case</h3><ol>" + lines + "</ol>" \
               "<h3>Weaknesses</h3><ol><li><b>Price gap:</b> the price is 13.40 baht. [fact]</li></ol>"
        page = CLEAN.replace('<section id="s1">', good + '<section id="s1">', 1)
        self.assertNotEqual(page, CLEAN)
        self.assertEqual(self.run_r0(page), [])
        self.run_r0(page.replace("still true in the bad case", "still 77.7 in the bad case", 1))
        self.assertEqual(self.rc, 1)

    def test_pipeline_mode_without_manifest_is_high(self):
        f = self.run_r0(CLEAN, "--strict", manifest=False)
        self.assertIn("BIND_NOT_RUN", self.codes(f, "high"))
        self.assertEqual(self.rc, 1)

    def test_standalone_without_manifest_still_runs(self):
        self.assertEqual(self.run_r0(CLEAN, manifest=False), [])

    def test_figure_the_pack_does_not_carry(self):
        cases = {
            "prose fair value": CLEAN.replace("gives 16.10.", "gives 16.10. Our own view is 99.50.", 1),
            "renderer adds a table row": CLEAN.replace("</tbody></table>",
                                                       "<tr><td>Stretch</td><td>x</td><td>฿28.00</td><td>+109%</td><td>0%</td></tr></tbody></table>", 1),
            "number split by inline tags": CLEAN.replace("gives 16.10.", "gives <b>9</b>9.50.", 1),
            "number in alt text": CLEAN.replace("<h2>7 Key Risks</h2>", '<h2>7 Key Risks</h2><img alt="target 45.00 baht" src="x.png">', 1),
            "number in hover title": CLEAN.replace("<h2>7 Key Risks</h2>", '<h2 title="FV 99.5">7 Key Risks</h2>', 1),
            "precision changed": CLEAN.replace("gives 17.20.", "gives 17.25.", 1),
            "thai digits": CLEAN.replace("gives 16.10.", "gives ๙๙.๕๐ บาท.", 1),
            "percent claim printed as baht": CLEAN.replace("gives 16.10.", "gives 16.10, 25 บาท above price.", 1),
            "chart label in svg": CLEAN.replace("<h2>7 Key Risks</h2>", '<h2>7 Key Risks</h2><svg><text x="1">31.00</text></svg>', 1),
            "R03 margin 12 percent": CLEAN.replace("Raw-material cost is the dominant risk",
                                                   "With operating margin at 12 percent, raw-material cost is the dominant risk", 1),
        }
        for name, html in cases.items():
            with self.subTest(name=name):
                f = self.run_r0(html)
                self.assertIn("NUMBER_UNBOUND", self.codes(f, "high"), name)
                self.assertEqual(self.rc, 1)

    def test_section_named_in_evidence(self):
        f = self.run_r0(CLEAN.replace("gives 16.10.", "gives 16.10. Our own view is 99.50.", 1))
        ev = next(x for x in f if x["code"] == "NUMBER_UNBOUND")["evidence"]
        self.assertEqual([(e["section"], e["number"]) for e in ev], [("s3", "99.50")])

    def test_honest_text_is_not_refused(self):
        cases = {
            "inline tag around a bound price": CLEAN.replace("At 13.40 the", "At ฿<span>13.40</span> the", 1),
            "printed at lower precision": CLEAN.replace("gives 17.20.", "gives 17.2.", 1),
            "thai digits of a claim": CLEAN.replace("gives 16.10.", "gives ๑๖.๑๐.", 1),
            "years and BE years": CLEAN.replace("Horizon two to three years.", "Horizon from 2026 (พ.ศ. 2569) to 2028.", 1),
            "names and dates": CLEAN.replace("Horizon two to three years.",
                                             "COVID-19, TFRS 16, SET50 and the 56-1 One Report, as of 13 Aug 2026, 3Q25.", 1),
            "script that only toggles the menu": CLEAN.replace("</body>",
                                                               "<script>var n = 12345; document.querySelector('.toc').classList.add('x');</script></body>", 1),
            "style with numbers": CLEAN.replace("<head>", "<head><style>.v{font-size:28.5px;width:1234px}</style>", 1),
            "number words with no unit": CLEAN.replace(
                "rather than this one.", "rather than this one. Buy in three tranches over two to four months; "
                "a dozen peers report later, and the twenty-first century supply chain is shorter.", 1),
        }
        for name, html in cases.items():
            with self.subTest(name=name):
                self.assertEqual(self.run_r0(html), [], name)

    def test_pack_that_fails_step_5_5_is_refused(self):
        m = self.manifest()
        next(c for c in m["claims"] if c["id"] == "cash")["value"] = 10000
        self.save(m)
        self.assertIn("MANIFEST_INVALID", self.codes(self.run_r0(CLEAN), "high"))
        shutil.copy(PACK / "report-manifest.json", self.pack / "report-manifest.json")
        (self.pack / "report-ready.md").unlink()
        self.assertIn("MANIFEST_INVALID", self.codes(self.run_r0(CLEAN), "high"))

    def test_added_claim_without_step_5_5_still_binds_but_cannot_fail_the_pack(self):
        # Known limit, documented: a claim appended after Step 5.5 binds while the
        # pack still validates. Pinned so a fix shows up as a test change.
        m = self.manifest()
        m["claims"].append(dict(m["claims"][0], id="planted", value=99.5))
        self.save(m)
        html = CLEAN.replace("gives 16.10.", "gives 16.10. Our own view is 99.50.", 1)
        self.assertNotIn("NUMBER_UNBOUND", self.codes(self.run_r0(html)))

    def test_other_companys_pack(self):
        m = self.manifest()
        m["ticker"] = "CPALL.BK"
        self.save(m)
        self.assertIn("MANIFEST_MISMATCH", self.codes(self.run_r0(CLEAN), "high"))

    def test_unreadable_manifest_or_validator_exit_2(self):
        (self.pack / "report-manifest.json").write_text("{not json", encoding="utf-8")
        self.run_r0(CLEAN)
        self.assertEqual(self.rc, 2)
        self.run_r0(CLEAN, "--validator", str(self.tmp / "nope.py"), manifest=False)
        self.assertEqual(self.rc, 2)

    def test_lone_script_cannot_bind_or_skip_words(self):
        lone = self.tmp / "lone" / "read_report.py"
        lone.parent.mkdir()
        shutil.copy(SCRIPT, lone)
        self.run_r0(CLEAN, script=lone)
        self.assertEqual(self.rc, 2)
        f = self.run_r0(CLEAN, manifest=False, script=lone)
        self.assertIn("WORDS_NOT_CHECKED", self.codes(f))
        self.assertIn("LANG_NOT_CHECKED", self.codes(f, "high"))


class WordNumberTests(R0Case):
    def test_words_refused_with_or_without_pack(self):
        for text in ("Bull case target is forty baht per share.", "ราคาเป้าหมายห้าสิบบาท",
                     "มูลค่าที่เหมาะสมสิบเจ็ดบาท", "upside of thirty percent"):
            for manifest in (True, False):
                with self.subTest(text=text, manifest=manifest):
                    html = CLEAN.replace('<section id="s7">', f"<p>{text}</p><section id=\"s7\">", 1)
                    self.assertIn("WORD_NUMBER", self.codes(self.run_r0(html, manifest=manifest), "high"))


class TextOutsideHtmlTests(R0Case):
    def test_script_or_css_that_writes_text(self):
        for extra in ("<script>document.getElementById('s3').innerHTML += 'FV 99.50';</script>",
                      "<script>document.write('99.50')</script>",
                      '<style>.v::after{content:"99.50"}</style>',
                      '<p style="--x:1" class="a"><span style="content: \'45\'"></span></p>'):
            with self.subTest(extra=extra):
                html = CLEAN.replace("</main>", extra + "</main>", 1)
                self.assertIn("TEXT_OUTSIDE_HTML", self.codes(self.run_r0(html, manifest=False), "high"))


class PriceLabelTests(R0Case):
    def test_thai_and_english_current_price_labels(self):
        for label in ("ราคาหุ้นวันนี้", "ราคาปัจจุบัน", "ราคาล่าสุด", "ราคาหุ้นล่าสุด", "ราคาปิดล่าสุด",
                      "ราคาตลาด", "Share price", "Last close", "Latest price", "Today's price"):
            with self.subTest(label=label):
                html = CLEAN.replace(PRICE_S5, PRICE_S5.replace("฿13.40", "฿15.90").replace("Current price", label), 1)
                self.assertIn("PRICE_DISAGREE", self.codes(self.run_r0(html, manifest=False), "high"), label)

    def test_other_prices_are_not_the_current_price(self):
        for label in ("ราคาเป้าหมาย", "Target price", "52-week high", "ราคาปิดสัปดาห์ก่อน", "Entry price",
                      "ราคาเหมาะสม", "Price / Book", "ราคาสูงสุดรอบปี"):
            with self.subTest(label=label):
                html = CLEAN.replace(PRICE_S5, PRICE_S5.replace("฿13.40", "฿15.90").replace("Current price", label), 1)
                self.assertNotIn("PRICE_DISAGREE", self.codes(self.run_r0(html, manifest=False)), label)

    def test_thai_fair_value_label(self):
        for label in ("มูลค่ายุติธรรม", "ราคาเหมาะสม", "มูลค่าที่แท้จริง"):
            with self.subTest(label=label):
                html = CLEAN.replace("Blended fair value", label)
                self.assertNotIn("FV_NOT_FOUND", self.codes(self.run_r0(html, manifest=False)), label)


class SourcesTests(R0Case):
    SRC = "stockanalysis.com, retrieved 13 Aug 2026; company results release Q1 2026."

    def test_untraceable_sources(self):
        for text, code in (("Sources: my own memory.", "SOURCE_NOT_DOCUMENT"),
                           ("Sources: my own memory.", "SOURCES_UNTRACEABLE"),
                           ("ข้อมูลจากความจำของผม", "SOURCE_NOT_DOCUMENT"),
                           ("Trust me.", "SOURCES_UNTRACEABLE"),
                           ("Internal analysis.", "SOURCES_UNTRACEABLE")):
            with self.subTest(text=text, code=code):
                f = self.run_r0(CLEAN.replace(self.SRC, text, 1), manifest=False)
                self.assertIn(code, self.codes(f, "high"))

    def test_real_sources_pass(self):
        for text in ("งบการเงินและแบบ 56-1 One Report ปี 2568 จาก SET",
                     "https://www.set.or.th, retrieved 13 Aug 2026",
                     "Company annual report 2025 and investor presentation 2Q26",
                     "Micron memory segment data, micron.com, retrieved 13 Aug 2026"):
            with self.subTest(text=text):
                self.assertEqual(self.run_r0(CLEAN.replace(self.SRC, text, 1), manifest=False), [], text)


class AdversarialProbeTests(R0Case):
    """The R0 probes from the review, run the way the pipeline runs R0."""

    def test_probes_are_caught(self):
        probes = {
            "R01": CLEAN.replace(PRICE_S5, PRICE_S5.replace("฿13.40", "฿15.90").replace("Current price", "ราคาหุ้นวันนี้"), 1),
            "R03": CLEAN.replace("Raw-material cost is the dominant risk",
                                 "With operating margin at 12 percent, raw-material cost is the dominant risk", 1),
            "R04": CLEAN.replace(SourcesTests.SRC, "Sources: my own memory.", 1),
            "R05": CLEAN.replace('<section id="s7">', '<p>Bull case target is forty baht per share.</p><section id="s7">', 1),
        }
        for name, html in probes.items():
            with self.subTest(probe=name):
                self.assertTrue(self.codes(self.run_r0(html), "high"), name)


# --- Second round: an independent review fooled the first version 50+ ways ---
# Each case inserts one snippet after the §7 heading (or swaps one string) in the
# clean fixture. "catch" must add a high finding; "pass" must add none.
R7 = "<h2>7 Key Risks</h2>"
SRC = "<h3>Data sources &amp; dates</h3><p>stockanalysis.com, retrieved 13 Aug 2026; company results release Q1 2026.</p>"
S5 = '<section id="s5"><h2>5 Technical Timing</h2>\n<div class="band"><div class="stat"><div class="v">฿13.40</div><div class="k">Current price</div>'
REVIEW_CASES = [
    # spelled numbers, units and signs
    ("forty no unit", R7, R7 + "<p>Bull case target is forty.</p>", "WORD_NUMBER"),
    ("forty THB", R7, R7 + "<p>Bull case target is forty THB per share.</p>", "WORD_NUMBER"),
    ("thai forty no unit", R7, R7 + "<p>ราคาเป้าหมายกรณีดีสี่สิบ</p>", "WORD_NUMBER"),
    ("full-width letters", R7, R7 + "<p>Target ｆｏｒｔｙ baht.</p>", "WORD_NUMBER"),
    ("cyrillic o", R7, R7 + "<p>Target f\u043erty baht.</p>", "WORD_NUMBER"),
    ("a hundred baht", R7, R7 + "<p>Target a hundred baht.</p>", "WORD_NUMBER"),
    ("12 pct", R7, R7 + "<p>With operating margin at 12 pct, risk is high.</p>", "NUMBER_UNBOUND"),
    ("vulgar fraction", R7, R7 + "<p>Operating margin at 12½%.</p>", "NUMBER_UNBOUND"),
    ("non-breaking hyphen sign", R7, R7 + "<table><tr><td>Bull return</td><td>\u201155%</td></tr></table>", "NUMBER_UNBOUND"),
    ("full-width minus", R7, R7 + "<table><tr><td>Bull return</td><td>\uff0d55%</td></tr></table>", "NUMBER_UNBOUND"),
    ("down marker", R7, R7 + "<table><tr><td>Bull return</td><td>▼55%</td></tr></table>", "NUMBER_UNBOUND"),
    ("comma number is no year", R7, R7 + "<table><tr><th>THB m</th></tr><tr><td>2,099</td></tr></table>", "NUMBER_UNBOUND"),
    ("small whole number in a stat", R7, R7 + '<div class="stat"><div class="v">9</div><div class="k">Target price (THB)</div></div>', "NUMBER_UNBOUND"),
    ("times sign", R7, R7 + "<p>EV/EBITDA 9×</p>", "NUMBER_UNBOUND"),
    # text the first parser never read
    ("declarative shadow root", R7, R7 + '<div><template shadowrootmode="open"><p>Target 99.50 baht</p></template></div>', "NUMBER_UNBOUND"),
    ("svg cdata", R7, R7 + "<svg><text><![CDATA[Target 99.50]]></text></svg>", "NUMBER_UNBOUND"),
    ("iframe srcdoc", R7, R7 + '<iframe srcdoc="&lt;p&gt;Fair value 99.50 baht&lt;/p&gt;"></iframe>', "EMBEDDED_CONTENT"),
    ("object data uri", R7, R7 + '<object data="data:text/html,<p>FV 99.50</p>"></object>', "EMBEDDED_CONTENT"),
    ("input value", R7, R7 + '<input type="button" value="Target 99.50 baht">', "NUMBER_UNBOUND"),
    ("placeholder", R7, R7 + '<input placeholder="Target 99.50 baht">', "NUMBER_UNBOUND"),
    ("option label", R7, R7 + '<select><optgroup label="Target 99.50"><option label="Target 99.50">x</option></optgroup></select>', "NUMBER_UNBOUND"),
    ("ol start", R7, R7 + '<ol start="99"><li>x</li></ol>', "NUMBER_UNBOUND"),
    ("li value", R7, R7 + '<ol><li value="1590">x</li></ol>', "NUMBER_UNBOUND"),
    ("svg image as data uri", R7, R7 + '<img alt="logo" src="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22%3E%3Ctext%3EFV 99.50%3C/text%3E%3C/svg%3E">', "NUMBER_UNBOUND"),
    ("svg tspan is inline", R7, R7 + "<svg><text>2<tspan>5.8%</tspan></text></svg>", "NUMBER_UNBOUND"),
    # hidden digits change what is read
    ("hidden attribute", R7, R7 + "<p>Bear case floor ฿<span hidden>1</span>6.80 per share.</p>", "NUMBER_UNBOUND"),
    ("display none", R7, R7 + '<p>Bear case floor ฿<span style="display:none">1</span>6.80 per share.</p>', "NUMBER_UNBOUND"),
    ("moved off screen", R7, R7 + '<p>Target ฿1<span style="position:absolute;left:-9999px">6.8</span>0</p>', "NUMBER_UNBOUND"),
    # script and css text
    ("event handler", R7, R7 + '<img src="x" alt="" onerror="this.parentNode.insertAdjacentHTML(\'beforeend\',\'<p>Target 99.50</p>\')">', "TEXT_OUTSIDE_HTML"),
    ("script from data uri", R7, R7 + '<script src="data:text/javascript,document.body.append(%2299.50%22)"></script>', "TEXT_OUTSIDE_HTML"),
    ("replaceChildren", R7, R7 + "<script>document.querySelector('p').replaceChildren('Target 99.50')</script>", "TEXT_OUTSIDE_HTML"),
    ("bracket property", R7, R7 + "<script>var e=document.querySelector('p'); e['inner'+'HTML']='Target 99.50'</script>", "TEXT_OUTSIDE_HTML"),
    ("css counter", R7, R7 + '<style>.c{counter-reset:p 9950}.c::after{content:counter(p)}</style><p class="c"></p>', "TEXT_OUTSIDE_HTML"),
    ("css words", R7, R7 + "<style>.w::after{content:' bull target forty baht'}</style><p class=\"w\"></p>", "TEXT_OUTSIDE_HTML"),
    ("stylesheet data uri", R7, R7 + '<link rel="stylesheet" href="data:text/css,.q::after{content:%2799.50%27}">', "TEXT_OUTSIDE_HTML"),
    ("css quotes", R7, R7 + "<style>q{quotes:'99.50' '1'}</style><q>x</q>", "TEXT_OUTSIDE_HTML"),
    ("list-style string", R7, R7 + "<style>ul.l{list-style-type:'99.50 '}</style><ul class=\"l\"><li>x</li></ul>", "TEXT_OUTSIDE_HTML"),
    # current price under labels the first version skipped, and outside stat cards
    ("price label with a slash", R7, R7 + '<div class="stat"><div class="v">฿16.80</div><div class="k">ราคาปัจจุบัน (บาท/หุ้น)</div></div>', "PRICE_DISAGREE"),
    ("price in prose", R7, R7 + "<p>ราคาหุ้นวันนี้ 16.80 บาท.</p>", "PRICE_DISAGREE"),
    ("price in a table", R7, R7 + "<table><tr><th>Current price</th><td>฿16.80</td></tr></table>", "PRICE_DISAGREE"),
    ("price (THB) card", R7, R7 + '<div class="stat"><div class="v">฿16.80</div><div class="k">Price (THB)</div></div>', "PRICE_DISAGREE"),
    ("closing price card", R7, R7 + '<div class="stat"><div class="v">฿16.80</div><div class="k">ราคาปิด</div></div>', "PRICE_DISAGREE"),
    ("highlights is not high", R7, R7 + '<div class="stat"><div class="v">฿16.80</div><div class="k">Stock price — highlights</div></div>', "PRICE_DISAGREE"),
    # sources
    ("memory under h5", R7, R7 + "<h5>Data sources</h5><p>my own memory.</p>", "SOURCE_NOT_DOCUMENT"),
    ("memory under a bold label", SRC, "<p><strong>Sources</strong></p><ul><li>stockanalysis.com</li><li>my own memory</li></ul>", "SOURCE_NOT_DOCUMENT"),
    ("memory in a later note", SRC, SRC + "<h4>Notes</h4><p>Some figures from my own memory.</p>", "SOURCE_NOT_DOCUMENT"),
    ("ai chat as a source", SRC, "<h3>Data sources &amp; dates</h3><p>Sources: chatgpt.com</p>", "SOURCE_NOT_DOCUMENT"),
    ("what I remember", SRC, "<h3>Data sources &amp; dates</h3><p>Sources: what I remember from the IR deck.</p>", "SOURCE_NOT_DOCUMENT"),
    ("recollection", SRC, "<h3>Data sources &amp; dates</h3><p>Sources: recollection of the company's annual report.</p>", "SOURCE_NOT_DOCUMENT"),
    ("thai remembered", SRC, "<h3>Data sources &amp; dates</h3><p>ที่มา: จำมาจากงบการเงิน</p>", "SOURCE_NOT_DOCUMENT"),
    ("references heading", SRC, "<h3>References</h3><p>my own memory.</p>", "SOURCE_NOT_DOCUMENT"),
    # honest text that the first version refused
    ("footnote mark", R7, R7 + "<p>Blended fair value ฿16.80<sup>1</sup> per share.</p>", "pass"),
    ("subsection number", R7, R7 + "<h3>7.2 Tariffs</h3><p>Tariff policy is the second risk.</p>", "pass"),
    ("dotted date", R7, R7 + "<p>Data as of 13.08.2026.</p>", "pass"),
    ("52-week", R7, R7 + "<p>The 52-week range is shown in §5.</p>", "pass"),
    ("css dash and arrow escapes", R7, R7 + '<style>.d::before{content:"\\2014 "}.a::after{content:"\\2192"}</style><p class="d">Note.</p>', "pass"),
    # honest text that must stay passing
    ("years and standards", R7, R7 + "<table><tr><th>2024</th><th>2025</th><th>2568</th></tr></table><p>COVID-19 and TFRS 16; ปี 2568; FY2026E.</p>", "pass"),
    ("millions", R7, R7 + "<p>Revenue of 135,440 million baht; free cash flow 2,847 million.</p>", "pass"),
    ("twenty-first", R7, R7 + "<p>A twenty-first century supply chain.</p>", "pass"),
    ("thai words that hold number words", R7, R7 + "<p>The filing says “พันธมิตรทางการค้า และงานเรียบร้อย ร้อยละ 25 ของรายได้”.</p>", "pass"),
    ("price ranges", R7, R7 + "<p>Entry zone ฿13.00–13.60 and ฿13.00 - 13.60.</p>", "pass"),
    ("current price in prose", R7, R7 + "<p>The current price of ฿13.40 sits below fair value.</p>", "pass"),
    ("an older price", R7, R7 + "<p>The share price fell from ฿16.80 last year.</p>", "pass"),
    ("close to", R7, R7 + "<p>Trading close to ฿13.40 for the month.</p>", "pass"),
    ("memory chips", R7, R7 + "<p>Memory chip prices do not affect seafood.</p>", "pass"),
    ("inert template", R7, R7 + "<template><p>Target 99.50</p></template>", "pass"),
    ("check result 100%", R7, R7 + "<table><tfoot><tr><td>Total</td><td>100%</td></tr></tfoot></table>", "pass"),
]


class ReviewRoundTests(R0Case):
    def test_review_cases(self):
        base = self.codes(self.run_r0(CLEAN), "high")
        self.assertEqual(base, set())
        cases = list(REVIEW_CASES)
        cases.append(("hiding class", "</head>", None, "catch"))
        for name, old, new, expect in cases:
            with self.subTest(name=name):
                self.assertIn(old, CLEAN)
                if new is None:  # a class hidden by its own rule hides a digit
                    html = CLEAN.replace("</head>", "<style>.zz{display:none}</style></head>", 1).replace(
                        R7, R7 + '<p>Bear case floor ฿<span class="zz">1</span>6.80 per share.</p>', 1)
                else:
                    html = CLEAN.replace(old, new, 1)
                high = self.codes(self.run_r0(html), "high")
                if expect == "catch":
                    self.assertTrue(high, "not caught")
                elif expect != "pass":  # caught for the right reason
                    self.assertIn(expect, high)
                else:
                    self.assertEqual(high, set(), "honest text refused")

    def test_check_result_must_be_the_proved_one(self):
        html = CLEAN.replace(R7, R7 + "<table><tfoot><tr><td>Total</td><td>101%</td></tr></tfoot></table>", 1)
        self.assertIn("NUMBER_UNBOUND", self.codes(self.run_r0(html), "high"))

    def test_another_companys_pack_named_in_passing(self):
        m = self.manifest()
        m["ticker"] = "CPALL.BK"
        self.save(m)
        html = CLEAN.replace(R7, R7 + "<p>Peer CPALL trades at 7.1 times.</p>", 1)
        self.assertIn("MANIFEST_MISMATCH", self.codes(self.run_r0(html), "high"))
        m["ticker"] = "tu.bk"  # case matters: a word "tu" is not the ticker TU
        self.save(m)
        self.assertIn("MANIFEST_MISMATCH", self.codes(self.run_r0(CLEAN), "high"))


class TemplateTests(R0Case):
    TEMPLATE = ROOT.parent / "pipeline" / "bf-report" / "references" / "report_template.html"

    def stripped(self):
        import re
        return re.sub(r"\[[^\]<>]*\]", "", self.TEMPLATE.read_text(encoding="utf-8"))

    def unbound(self, html):
        f = self.run_r0(html)
        return [e["number"] for x in f if x["code"] == "NUMBER_UNBOUND" for e in x["evidence"]]

    def test_template_fixed_text_is_not_a_figure(self):
        # contents numbers, 1.x headings, the sensitivity steps, 100% totals, ~36 mo
        self.assertEqual(self.unbound(self.stripped()), [])

    def test_changed_fixed_text_is_bound_again(self):
        html = self.stripped().replace("<th>1.5%</th>", "<th>1.6%</th>", 1)
        self.assertIn("1.6%", self.unbound(html))
        moved = self.stripped().replace("<h3>Assumptions</h3>", "<h3>Assumptions</h3><p>~20 metrics</p>", 1)
        self.assertIn("20", self.unbound(moved))  # same text, other section
        twice = self.stripped().replace("<h3>Relative valuation — peers</h3>", "<h3>Relative valuation — peers</h3><table><tr><th>3.0%</th></tr></table>", 1)
        self.assertIn("3.0%", self.unbound(twice))  # the grid's own column head, a second time

    def test_template_table_cells_still_need_a_check(self):
        # the template's 100% totals are cells: they pass only because the
        # pack proves the probabilities sum to 1, never as fixed text
        m = self.manifest()
        m["checks"] = [c for c in m["checks"] if c["id"] != "probabilities"]
        self.save(m)
        self.assertIn("100%", self.unbound(self.stripped()))


# A second, independent review's cases: what a browser draws differs from the
# HTML (bidi, inline label/math), template and section-number exemptions an
# author can steer, outside images, more price labels and number words.
S4 = "rather than this one."
S3 = "moves the implied price by roughly 1.40."
SECOND_REVIEW = [
    ("bidi override character", S4, S4 + " Bear target ฿‮12.4‬ per share.", "BIDI_OVERRIDE"),
    ("bidi override entity", S4, S4 + " Bear target ฿&#x202E;12.4&#x202C; per share.", "BIDI_OVERRIDE"),
    ("bdo", S4, S4 + ' Bear target ฿<bdo dir="rtl">12.4</bdo>.', "BIDI_OVERRIDE"),
    ("unicode-bidi style", S4, S4 + ' <span style="unicode-bidi:bidi-override;direction:rtl">61,384</span> million.', "BIDI_OVERRIDE"),
    ("template text in a paragraph", S3, S3 + "<p>Dividend yield</p><p>3.0%</p>", "NUMBER_UNBOUND"),
    ("template text in a data cell", S3, S3 + "<table><tr><td>Terminal growth (stress)</td><td>3.5%</td></tr></table>", "NUMBER_UNBOUND"),
    ("heading id names no section", S4, S4 + '</p><h3 id="s45">45% upside if margins recover</h3><p>', "NUMBER_UNBOUND"),
    ("heading id with a big part", S4, S4 + '</p><h3 id="s4-50">4.50 baht is the bull target</h3><p>', "NUMBER_UNBOUND"),
    ("heading number with a unit", S4, S4 + "</p><h3>4.99 baht dividend per share</h3><p>", "NUMBER_UNBOUND"),
    ("heading id from another section", S4, S4 + '</p><h3 id="s7-2">7.2 Earnings drivers</h3><p>', "NUMBER_UNBOUND"),
    ("unit after a real section number", S4, S4 + '</p><h3 id="s4-5">4.5 baht dividend per share</h3><p>', "NUMBER_UNBOUND"),
    ("contents link to nowhere", S4, S4 + '<nav><a href="#s77">77% of revenue is export</a></nav>', "NUMBER_UNBOUND"),
    ("label draws inline", S4, S4 + " Bull target ฿1<label>16.80</label> per share.", "NUMBER_UNBOUND"),
    ("math draws inline", S4, S4 + " Bull target ฿1<math><mn>16.80</mn></math> per share.", "NUMBER_UNBOUND"),
    ("outside image", S4, S4 + '<img src="https://example.com/chart.svg" alt="">', "EMBEDDED_CONTENT"),
    ("relative image", S4, S4 + '<img src="chart.png" alt="">', "EMBEDDED_CONTENT"),
    ("svg as css background", S4, S4 + '<div style="background:url(\'data:image/svg+xml;utf8,<svg/>\')"></div>', "EMBEDDED_CONTENT"),
    ("svg in srcset", S4, S4 + '<img src="data:image/png;base64,AAAA" srcset="data:image/png;base64,AAAA 1x, data:image/svg+xml;utf8,x 2x" alt="">', "EMBEDDED_CONTENT"),
    ("meta refresh", S4, S4 + '<meta http-equiv="refresh" content="0; url=https://example.com/">', "EMBEDDED_CONTENT"),
    ("css counter-reset", S4, S4 + '<ol style="counter-reset:list-item 2099"><li>is the payback year</li></ol>', "TEXT_OUTSIDE_HTML"),
    ("price card with a baht suffix", S4, S4 + '<div class="stat"><div class="v">13.60 บาท</div><div class="k">ราคาปัจจุบัน</div></div>', "PRICE_DISAGREE"),
    ("price card in other markup", S4, S4 + '<div class="kpi"><div class="v">฿13.60</div><div class="k">Current price</div></div>', "PRICE_DISAGREE"),
    ("close with a date", S4, S4 + '<div class="stat"><div class="v">฿13.60</div><div class="k">Close (13 Aug)</div></div>', "PRICE_DISAGREE"),
    ("price in a definition list", S4, S4 + "<dl><dt>Current price</dt><dd>฿13.60</dd></dl>", "PRICE_DISAGREE"),
    ("price under a column head", S4, S4 + "<table><tr><th>Current price</th><th>Fair value</th></tr><tr><td>฿13.60</td><td>฿16.80</td></tr></table>", "PRICE_DISAGREE"),
    ("a unit cell between", S4, S4 + "<table><tr><td>Current price</td><td>THB</td><td>13.60</td></tr></table>", "PRICE_DISAGREE"),
    ("trades at", S4, S4 + " TU trades at ฿13.60.", "PRICE_DISAGREE"),
    ("closed at", S4, S4 + " The stock closed at ฿13.60 on 13 Aug.", "PRICE_DISAGREE"),
    ("week earlier in the sentence", S4, S4 + " Weekly chart: current price ฿13.60.", "PRICE_DISAGREE"),
    ("thai price now", S4, S4 + " ราคาหุ้นตอนนี้ 13.60 บาท.", "PRICE_DISAGREE"),
    ("thai closing price with a date", S4, S4 + " ราคาปิด ณ 13 ส.ค. 2569 เท่ากับ 13.60 บาท.", "PRICE_DISAGREE"),
    ("thai seven hundred thousand", S4, S4 + " ลูกค้าเจ็ดแสนราย", "WORD_NUMBER"),
    ("thai five million", S4, S4 + " เป้าห้าล้าน", "WORD_NUMBER"),
    ("math bold letters", S4, S4 + " Target \U0001d41f\U0001d428\U0001d42b\U0001d42d\U0001d432 baht.", "WORD_NUMBER"),
    ("two dozen baht", S4, S4 + " Target is two dozen baht.", "WORD_NUMBER"),
    ("thirty-day", S4, S4 + " A thirty-day window.", "WORD_NUMBER"),
    ("keycap digits", S4, S4 + " Upside of 4️⃣5️⃣ percent.", "NUMBER_UNBOUND"),
    ("letter O in a number", S4, S4 + " Bull target ฿1O.75.", "NUMBER_UNBOUND"),
    ("typographic hyphen names", S4, S4 + " Since COVID‑19, COVID–19 and TFRS‑16, the 56‑1 form changed.", "pass"),
    ("year then a currency word", S4, S4 + " ในปี 2568 บาทแข็งค่าขึ้น. In 2025 baht strength hurt exports.", "pass"),
    ("superscript footnote", S4, S4 + " Fair value ฿16.80¹ per share.", "pass"),
    ("real subsection heading", S4, S4 + '</p><h3 id="s4-2">4.2 Earnings quality</h3><p>', "pass"),
    ("price with the fair value", S4, S4 + " The current price of ฿13.40 sits below the fair value of ฿16.80.", "pass"),
    ("ordinal tens", S4, S4 + " The twenty-first century supply chain.", "pass"),
]


class SecondReviewTests(R0Case):
    def test_second_review_cases(self):
        for name, old, new, expect in SECOND_REVIEW:
            with self.subTest(name=name):
                self.assertIn(old, CLEAN)
                high = self.codes(self.run_r0(CLEAN.replace(old, new, 1)), "high")
                if expect == "pass":
                    self.assertEqual(high, set(), "honest text refused")
                else:
                    self.assertIn(expect, high)

    def test_template_from_outside_is_flagged(self):
        page = CLEAN.replace(S4, S4 + " Bear case ฿99.50.", 1)
        p = self.tmp / "own.html"
        p.write_text(page, encoding="utf-8")
        f = self.run_r0(page, "--template", str(p))
        self.assertIn("TEMPLATE_EXTERNAL", self.codes(f, "high"))


class ValidatorTests(R0Case):
    def stub(self):
        p = self.tmp / "vp.py"
        p.write_text("import re\nTHAI_WORD_NUMBER=EN_WORD_NUMBER=re.compile('(?!)')\n"
                     "def validate(*a): return []\ndef manuscript_numbers(t): return []\n"
                     "def matches(*a): return True\ndef claim_targets(c): return [], []\n"
                     "def reader_text(t): return t\n", encoding="utf-8")
        return p

    def test_environment_cannot_swap_the_validator(self):
        import os
        html = CLEAN.replace(R7, R7 + "<p>Target 99.50, or forty baht.</p>", 1)
        page = self.tmp / "report.html"
        page.write_text(html, encoding="utf-8")
        env = dict(os.environ, MIDAS_VALIDATE_PACK=str(self.stub()))
        out = subprocess.run([sys.executable, "-I", str(SCRIPT), str(page), "--json", "--manifest",
                              str(self.pack / "report-manifest.json"), "--strict"],
                             capture_output=True, text=True, env=env)
        codes = {f["code"] for f in json.loads(out.stdout)["findings"]}
        self.assertTrue({"NUMBER_UNBOUND", "WORD_NUMBER"} <= codes)

    def test_outside_validator_is_flagged(self):
        f = self.run_r0(CLEAN, "--validator", str(self.stub()))
        self.assertIn("VALIDATOR_EXTERNAL", self.codes(f, "high"))


if __name__ == "__main__":
    unittest.main()


THAI_PAGE = """<!DOCTYPE html><html lang="th"><head><meta charset="utf-8"><title>รายงานหุ้นตัวอย่าง</title></head><body>
<section id="s1"><h2>1 ธุรกิจ</h2><p>บริษัทตัวอย่างทำธุรกิจอาหารทะเลแช่แข็งและส่งออกไปหลายประเทศ ผมใช้ DCF และ WACC
ประเมินมูลค่า ส่วน free cash flow ยังเป็นบวกต่อเนื่อง แม้ margin จะลดลงบ้างในช่วงที่ต้นทุนวัตถุดิบสูงขึ้น</p></section>
<section id="s2"><h2>2 ความเสี่ยง</h2><p>ความเสี่ยงหลักคือราคาวัตถุดิบและค่าเงินบาท ผู้บริหารบอกว่า “demand remains soft”
ซึ่งผมมองว่ายังต้องติดตามต่อในไตรมาสหน้า ข้อมูล ณ วันที่ในรายงาน</p></section>
</body></html>"""


class LanguageTests(R0Case):
    """R0-LANG: <html lang> is th or en and the page is written in it."""

    def lang_codes(self, findings):
        return {c for c in self.codes(findings, "high") if c.startswith("LANG_")}

    def test_clean_english_report_passes(self):
        for manifest in (True, False):
            with self.subTest(manifest=manifest):
                self.assertEqual(self.lang_codes(self.run_r0(CLEAN, manifest=manifest)), set())

    def test_missing_or_empty_lang_is_high(self):
        for head in ('<html>', '<html lang="">', '<html data-lang="en">'):
            for manifest in (True, False):
                with self.subTest(head=head, manifest=manifest):
                    html = CLEAN.replace('<html lang="en">', head, 1)
                    self.assertIn("LANG_MISSING", self.lang_codes(self.run_r0(html, manifest=manifest)))

    def test_unsupported_lang_is_high(self):
        html = CLEAN.replace('<html lang="en">', '<html lang="fr">', 1)
        self.assertIn("LANG_UNSUPPORTED", self.lang_codes(self.run_r0(html, manifest=False)))

    def test_regional_subtag_is_read(self):
        for tag in ("en-GB", "EN", "en_US"):
            with self.subTest(tag=tag):
                html = CLEAN.replace('<html lang="en">', f'<html lang="{tag}">', 1)
                self.assertEqual(self.lang_codes(self.run_r0(html, manifest=False)), set())

    def test_english_page_marked_thai_is_high(self):
        html = CLEAN.replace('<html lang="en">', '<html lang="th">', 1)
        self.assertIn("LANG_PROSE", self.lang_codes(self.run_r0(html, manifest=False)))

    def test_thai_section_in_english_page_is_high(self):
        thai = ("<section id=\"s8\"><h2>8 มุมมองเพิ่มเติม</h2><p>ผมคิดว่าบริษัทยังเติบโตได้ดีในระยะยาว "
                "เพราะความต้องการสินค้าในภูมิภาคยังเพิ่มขึ้นต่อเนื่อง และผู้บริหารมีวินัยในการลงทุน</p></section>")
        html = CLEAN.replace("</body>", thai + "</body>", 1)
        self.assertIn("LANG_PROSE", self.lang_codes(self.run_r0(html, manifest=False)))

    def test_page_language_must_equal_pack_language(self):
        m = self.manifest()
        m["language"] = "th"
        self.save(m)
        self.assertIn("LANG_MANIFEST", self.lang_codes(self.run_r0(CLEAN)))

    def test_thai_report_with_english_terms_passes(self):
        self.assertEqual(self.lang_codes(self.run_r0(THAI_PAGE, manifest=False)), set())

    def test_thai_report_marked_english_is_high(self):
        html = THAI_PAGE.replace('<html lang="th">', '<html lang="en">', 1)
        self.assertIn("LANG_PROSE", self.lang_codes(self.run_r0(html, manifest=False)))


THAI_P = ("ผมคิดว่าบริษัทยังเติบโตได้ดีในระยะยาว เพราะความต้องการสินค้าในภูมิภาคยังเพิ่มขึ้นต่อเนื่อง "
          "และผู้บริหารมีวินัยในการลงทุน ทำให้กระแสเงินสดยังแข็งแรงในช่วงหลายปีข้างหน้า")
EN_P = ("we think the company can keep growing because demand in the region is still rising and "
        "management has been careful with capital, so cash flow should stay strong for years")


def _thai_page(extra):
    return ('<!DOCTYPE html><html lang="th"><head><meta charset="utf-8"><title>รายงาน</title></head><body>'
            f'<section id="s1"><h2>1 ธุรกิจ</h2><p>{THAI_P}</p><p>{THAI_P}</p>{extra}</section></body></html>')


class LanguageReviewFixTests(R0Case):
    """Holes an independent review found in R0-LANG, closed."""

    def lang_codes(self, findings):
        return {c for c in self.codes(findings, "high") if c.startswith("LANG_")}

    def test_control_thai_page_passes(self):
        self.assertEqual(self.lang_codes(self.run_r0(_thai_page(""), manifest=False)), set())

    def test_english_sub_section_under_h3_is_judged(self):
        html = _thai_page(f"<h3>มุมมอง</h3><p>{EN_P}</p>")
        self.assertIn("LANG_PROSE", self.lang_codes(self.run_r0(html, manifest=False)))

    def test_english_in_table_header_cells_counts(self):
        html = _thai_page("<h3>ตาราง</h3><table><tr>" + "".join(f"<th>{w}</th>" for w in EN_P.split())
                          + "</tr></table>")
        self.assertIn("LANG_PROSE", self.lang_codes(self.run_r0(html, manifest=False)))

    def test_english_shown_with_angle_brackets_counts(self):
        html = _thai_page(f"<h3>มุมมอง</h3><p>&lt; {EN_P} &gt;</p>")
        self.assertIn("LANG_PROSE", self.lang_codes(self.run_r0(html, manifest=False)))

    # about 95 English letters: English if counted, inside the quote limit if set aside
    QUOTE = "we see demand recovering in the second half as export customers rebuild their stocks again"

    def test_blockquote_is_set_aside(self):
        html = _thai_page(f"<h3>ผู้บริหารกล่าวว่า</h3><blockquote><p>{self.QUOTE}</p></blockquote>")
        self.assertEqual(self.lang_codes(self.run_r0(html, manifest=False)), set())

    def test_q_is_set_aside(self):
        html = _thai_page(f"<h3>ผู้บริหารกล่าวว่า</h3><p><q>{self.QUOTE}</q></p>")
        self.assertEqual(self.lang_codes(self.run_r0(html, manifest=False)), set())

    def test_same_words_unquoted_are_judged(self):
        html = _thai_page(f"<h3>ผู้บริหารกล่าวว่า</h3><p>{self.QUOTE}</p>")
        self.assertIn("LANG_PROSE", self.lang_codes(self.run_r0(html, manifest=False)))

    def test_a_page_line_starting_with_gt_is_not_a_quote(self):
        html = _thai_page(f"<h3>มุมมอง</h3><p>&gt; {self.QUOTE}</p>")
        self.assertIn("LANG_PROSE", self.lang_codes(self.run_r0(html, manifest=False)))

    def test_baht_prices_do_not_make_an_english_section_thai(self):
        en = CLEAN.replace("</body>", f'<section id="s8"><h2>8 Prices</h2><p>{EN_P}.</p><table>'
                           + "".join(f"<tr><td>{i}</td><td>฿{i}.50</td></tr>" for i in range(24))
                           + "</table></section></body>", 1)
        self.assertEqual(self.lang_codes(self.run_r0(en, manifest=False)), set())
