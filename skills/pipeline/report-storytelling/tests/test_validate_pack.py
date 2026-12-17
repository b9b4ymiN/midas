"""Unit tests: structural gates, MINT-inspired arithmetic failures, and schema 1.1 proof binding."""
import copy
import hashlib
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_pack.py"
spec = importlib.util.spec_from_file_location("validate_pack", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
FIXTURE = json.loads((ROOT / "examples" / "minimal-report-manifest.json").read_text(encoding="utf8"))


def claim(cid, value, unit="THB m", verification="SOURCE_ONLY"):
    return {"id": cid, "source_step": "4", "source_ref": "fictional:test", "period": "2026",
            "unit": unit, "basis": "test value", "classification": "COMPANY_FACT",
            "verification": verification, "value": value}


def add_check(pack, cid, kind, links, expected, tol, values):
    for ref, value in values.items():
        pack["claims"].append(claim(ref, value))
    pack["checks"].append({"id": cid, "kind": kind, "input_claims": links,
                           "expected": expected, "tolerance": tol})


class ValidatePackTests(unittest.TestCase):
    def test_valid_manifest(self):
        self.assertEqual(module.validate(FIXTURE), [])

    def test_uncovered_original_section_is_error(self):
        pack = copy.deepcopy(FIXTURE)
        pack["sections"].pop()
        self.assertTrue(any("no coverage" in x for x in module.validate(pack)))

    def test_open_blocker_cannot_publish(self):
        pack = copy.deepcopy(FIXTURE)
        pack["issues"] = [{
            "id": "q3-conflict", "severity": "BLOCKER", "status": "OPEN",
            "owner": "earnings-preview", "claim_ids": [], "explanation": "YoY sign is wrong",
            "suggested_action": "Correct upstream baseline", "evidence_refs": ["Q3-2025"]
        }]
        self.assertTrue(any("handoff forbidden" in x for x in module.validate(pack)))
        pack["issues"][0]["status"] = "RESOLVED"
        pack["issues"][0]["resolution"] = {"by": "earnings-preview", "rerun_artifact": "rerun/earnings-preview.json"}
        self.assertEqual(module.validate(pack), [])

    def test_mint_q3_growth_mismatch(self):
        pack = copy.deepcopy(FIXTURE)
        add_check(pack, "mint-yoy", "pct_change", {"previous": "q3_prev", "current": "q3_now"},
                  10.0, 0.1, {"q3_prev": 2768, "q3_now": 2350})
        self.assertTrue(any("mint-yoy: arithmetic mismatch" in x for x in module.validate(pack)))
        pack["checks"][-1]["expected"] = -15.101156
        self.assertEqual(module.validate(pack), [])

    def test_wacc_roic_subtraction_error(self):
        pack = copy.deepcopy(FIXTURE)
        add_check(pack, "roic-wacc", "spread_pp", {"a": "roic", "b": "wacc"},
                  1.6, 0.01, {"roic": 9.96, "wacc": 9.50})
        self.assertTrue(any("roic-wacc: arithmetic mismatch" in x for x in module.validate(pack)))

    def test_probability_not_one(self):
        pack = copy.deepcopy(FIXTURE)
        for cid, value in (("p_bull", 0.4), ("p_base", 0.4), ("p_bear", 0.1)):
            next(c for c in pack["claims"] if c["id"] == cid)["value"] = value
        self.assertTrue(any("probability-sum: arithmetic mismatch" in x for x in module.validate(pack)))

    def test_chart_cannot_invent_untracked_value(self):
        pack = copy.deepcopy(FIXTURE)
        pack["visuals"][0]["data"][0]["value"] = 9.2
        self.assertTrue(any("plotted value differs" in x for x in module.validate(pack)))

    def test_unverified_chart_must_cite_claim(self):
        pack = copy.deepcopy(FIXTURE)
        pack["visuals"][0]["source_claim_ids"] = []
        self.assertTrue(any("requires source claim IDs" in x for x in module.validate(pack)))

    def test_contested_claim_rejected_from_chart(self):
        pack = copy.deepcopy(FIXTURE)
        pack["claims"][0]["verification"] = "CONTESTED"
        self.assertTrue(any("contested claim" in x for x in module.validate(pack)))

    def test_manuscript_heading_missing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "report-ready.md").write_text("# A document with no mapped sections", encoding="utf8")
            (root / "evidence-review.md").write_text("Evidence note", encoding="utf8")
            self.assertTrue(any("not found as Markdown heading" in x for x in module.validate(FIXTURE, root)))

    def test_denominator_zero_is_error(self):
        pack = copy.deepcopy(FIXTURE)
        add_check(pack, "division", "pct_change", {"previous": "zero", "current": "one"},
                  100, 0.1, {"zero": 0, "one": 1})
        self.assertTrue(any("cannot be zero" in x for x in module.validate(pack)))

    def test_weighted_sum(self):
        pack = copy.deepcopy(FIXTURE)
        add_check(pack, "fv", "weighted_sum",
                  {"values": ["fv_bull", "fv_base", "fv_bear"], "weights": ["w_bull", "w_base", "w_bear"]},
                  29.37, 0.001, {"fv_bull": 31.77, "fv_base": 25.90, "fv_bear": 29.64,
                                 "w_bull": 0.4, "w_base": 0.3, "w_bear": 0.3})
        self.assertEqual(module.validate(pack), [])



class PackCase(unittest.TestCase):
    """Example pack copied to a temp dir, so tests can edit the manuscript."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        for name in ("report-ready.md", "evidence-review.md", "route.json"):
            shutil.copy(ROOT / "examples" / name, self.dir / name)
        self.pack = copy.deepcopy(FIXTURE)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def run_with(self, extra_text=""):
        if extra_text:
            with (self.dir / "report-ready.md").open("a", encoding="utf8") as f:
                f.write("\n" + extra_text + "\n")
        return module.validate(self.pack, self.dir)

    def has(self, errors, code):
        return any(e.startswith(code) for e in errors)

    def blocker(self, **resolution):
        issue = {"id": "b1", "severity": "BLOCKER", "status": "RESOLVED", "owner": "earnings-preview",
                 "claim_ids": [], "explanation": "sign wrong", "suggested_action": "rerun"}
        if resolution:
            issue["resolution"] = resolution
        self.pack["issues"] = [issue]


class ProofBindingTests(PackCase):
    """Schema 1.1: the manifest must bind the manuscript (adversarial cases RS1-RS7)."""

    def test_example_pack_passes(self):
        self.assertEqual(self.run_with(), [])

    def test_schema_1_0_is_refused(self):
        self.pack["schema_version"] = "1.0"
        self.assertTrue(any("schema_version" in e for e in self.run_with()))

    def test_unbound_number_in_text(self):  # RS3
        self.assertTrue(self.has(self.run_with("มูลค่าที่ประเมินได้ 99.50 บาทต่อหุ้น"), "P1"))

    def test_number_glued_to_thai_text(self):
        self.assertTrue(self.has(self.run_with("ราคาเป้าหมาย99.50บาท"), "P1"))

    def test_thai_digits_are_read(self):
        self.assertTrue(self.has(self.run_with("ราคา ๙๙.๕๐ บาท"), "P1"))

    def test_bound_number_passes_with_display_rounding(self):
        self.pack["claims"].append(claim("rev", 5341.4))
        self.assertEqual(self.run_with("รายได้ 5,341 ล้านบาท"), [])

    def test_percent_of_probability_claim_passes(self):
        self.assertEqual(self.run_with("ฉากทัศน์กลางมีน้ำหนัก 27.5%"), [])

    def test_sign_flip_is_caught(self):
        self.pack["claims"].append(claim("yoy", -15.1, unit="%"))
        self.assertEqual(self.run_with("กำไรลดลง -15.1%"), [])
        self.pack["claims"][-1]["value"] = 15.1
        shutil.copy(ROOT / "examples" / "report-ready.md", self.dir / "report-ready.md")
        self.assertTrue(self.has(self.run_with("กำไรลดลง -15.1%"), "P1"))

    def test_range_hyphen_is_not_a_sign(self):
        self.pack["claims"] += [claim("lo", 4.6, unit="%"), claim("hi", 5.8, unit="%")]
        self.assertEqual(self.run_with("อัตรากำไรอยู่ในช่วง 4.6-5.8%"), [])

    def test_iso_dates_and_urls_are_not_data(self):
        self.assertEqual(self.run_with("ข้อมูล ณ 2026-10-20 จาก https://example.com/a/123"), [])

    def test_thai_word_number(self):  # RS4
        self.assertTrue(self.has(self.run_with("รายได้ห้าพันสามร้อยล้านบาท"), "P2"))

    def test_english_word_number(self):
        self.assertTrue(self.has(self.run_with("target forty baht"), "P2"))

    def test_empty_ledger(self):  # RS5
        self.pack["claims"], self.pack["checks"], self.pack["visuals"] = [], [], []
        self.assertTrue(self.has(self.run_with(), "P6"))
        (self.dir / "report-ready.md").write_text(
            "\n".join(f"## {s['content_heading']}\nข้อความ" for s in self.pack["sections"]), encoding="utf8")
        self.assertTrue(self.has(self.run_with(), "P6"))

    def test_verified_claim_needs_raw_evidence(self):  # RS1, RS2
        self.pack["claims"][0]["verification"] = "PRIMARY_VERIFIED"
        self.assertTrue(self.has(self.run_with(), "P3"))
        (self.dir / "notes.txt").write_text("trust me", encoding="utf8")
        digest = hashlib.sha256(b"trust me").hexdigest()
        self.pack["claims"][0]["evidence"] = {"path": "notes.txt", "sha256": digest}
        self.assertTrue(any("not a raw document" in e for e in self.run_with()))

    def test_verified_claim_with_raw_evidence_passes(self):
        raw = b"%PDF-1.7 fictional filing"
        (self.dir / "src").mkdir()
        (self.dir / "src" / "filing.pdf").write_bytes(raw)
        self.pack["claims"][0]["verification"] = "PRIMARY_VERIFIED"
        self.pack["claims"][0]["evidence"] = {"path": "src/filing.pdf", "sha256": hashlib.sha256(raw).hexdigest()}
        self.assertEqual(self.run_with(), [])
        self.pack["claims"][0]["evidence"]["sha256"] = "0" * 64
        self.assertTrue(any("sha256 does not match" in e for e in self.run_with()))

    def test_evidence_outside_pack_is_refused(self):
        self.pack["claims"][0]["verification"] = "CROSS_CHECKED"
        self.pack["claims"][0]["evidence"] = {"path": "../outside.pdf", "sha256": "0" * 64}
        self.assertTrue(any("not inside the pack" in e for e in self.run_with()))

    def test_editor_cannot_close_blocker(self):  # RS6
        self.blocker()
        self.assertTrue(self.has(self.run_with(), "P4"))
        self.blocker(by="report-storytelling", rerun_artifact="rerun.json")
        self.assertTrue(self.has(self.run_with(), "P4"))

    def test_owner_rerun_closes_blocker(self):
        (self.dir / "rerun.json").write_text("{}", encoding="utf8")
        self.blocker(by="earnings-preview", rerun_artifact="rerun.json")
        self.assertEqual(self.run_with(), [])
        self.blocker(by="earnings-preview", rerun_artifact="missing.json")
        self.assertTrue(self.has(self.run_with(), "P4"))

    def test_retyped_check_inputs_are_refused(self):  # RS7
        self.pack["checks"][0] = {"id": "ratio-difference", "kind": "difference",
                                  "inputs": {"a": 1.10, "b": 0.86}, "expected": 0.24}
        self.assertTrue(self.has(self.run_with(), "P5"))

    def test_typed_inputs_must_equal_claims(self):
        self.pack["checks"][0]["inputs"] = {"a": 1.50, "b": 0.86}
        self.assertTrue(self.has(self.run_with(), "P5"))


class ReviewerReproTests(PackCase):
    """Holes an independent reviewer found in the first schema 1.1 draft; each must stay closed."""

    def fails(self, text, code="P1", extra=()):
        self.pack["claims"] += list(extra)
        self.assertTrue(self.has(self.run_with(text), code), text)

    def passes(self, text, extra=()):
        self.pack["claims"] += list(extra)
        self.assertEqual(self.run_with(text), [], text)

    def test_markup_cannot_hide_a_number(self):
        self.fails("ราคา _99.50_ บาท")
        self.fails("ราคา **99.50** บาท")

    def test_url_cannot_swallow_glued_text(self):
        self.fails("ดู https://example.com/aราคาเป้า99.50บาท")

    def test_currency_prefixed_numbers_are_read(self):
        self.fails("target THB99.50")
        self.fails("target $99.50")

    def test_units_must_match(self):
        self.fails("ราคา 50 บาท")           # p_bull is a probability, not baht
        self.fails("เพิ่มขึ้น 0.86%")        # debt_prior is a ratio in times, not percent

    def test_signs_and_brackets(self):
        self.fails("กำไร –15.1%", extra=[claim("yoy", 15.1, unit="%")])
        self.fails("ขาดทุน (50) ล้านบาท", extra=[claim("loss", 50)])

    def test_bracketed_loss_binds_negative_claim(self):
        self.passes("ขาดทุน (50) ล้านบาท", extra=[claim("loss", -50)])

    def test_small_and_odd_numbers_are_read(self):
        self.fails("ปันผล 5 บาทต่อหุ้น")
        self.fails("ราคา .95 บาท")
        self.fails("ค่า 0.86,99 บาท")

    def test_half_up_display_rounding(self):
        self.passes("ฉากทัศน์ขาลงมีน้ำหนัก 23%")   # 0.225 -> 22.5 -> 23, not banker's 22

    def test_word_number_variants(self):
        for text in ("ปันผลห้าบาท", "ราคายี่สิบบาท", "โตร้อยละเจ็ด", "growth of seventeen percent",
                     "forty per share", "fifty dollars", "three trillion"):
            with self.subTest(text=text):
                shutil.copy(ROOT / "examples" / "report-ready.md", self.dir / "report-ready.md")
                self.assertTrue(self.has(self.run_with(text), "P2"), text)

    def test_honest_text_is_not_flagged(self):
        for text in ("ข้อมูล ณ 20 ต.ค. 2569", "งบปี 2569", "ไตรมาส 3/2569", "วันที่ 20/10/2026",
                     "เวลา 14:30 น.", "ดูหน้า 45 ของรายงาน", "แบบ 56-1 One Report", "ตามเชิงอรรถ[^13]",
                     "โทร 02-123-4567", "as of October 20, 2026", "ขั้นตอน 5.5 ของ pipeline",
                     "อุทยานสามร้อยยอด", "pays two times a year"):
            with self.subTest(text=text):
                shutil.copy(ROOT / "examples" / "report-ready.md", self.dir / "report-ready.md")
                self.assertEqual(self.run_with(text), [], text)

    def test_visual_text_is_bound(self):
        self.pack["visuals"][0]["text_fallback"] = "The ratio rose from 0.86 to 1.45 times."
        self.assertTrue(any(e.startswith("P1 visuals.debt-trend.text_fallback") for e in self.run_with()))
        self.pack["visuals"][0]["text_fallback"] = "ratio up"
        self.pack["visuals"][0]["takeaway_title"] = "หนี้ขึ้นเป็นห้าเท่า"
        self.assertTrue(any(e.startswith("P2 visuals.debt-trend.takeaway_title") for e in self.run_with()))

    def test_blocker_owner_must_be_upstream(self):
        (self.dir / "rerun.json").write_text("{}", encoding="utf8")
        for owner in ("Report-Storytelling ", "someone", "report-storytelling"):
            with self.subTest(owner=owner):
                self.blocker(by=owner, rerun_artifact="rerun.json")
                self.pack["issues"][0]["owner"] = owner
                self.assertTrue(self.has(self.run_with(), "P4"))

    def test_rerun_artifact_cannot_be_a_pack_file(self):
        self.blocker(by="earnings-preview", rerun_artifact="report-ready.md")
        self.assertTrue(self.has(self.run_with(), "P4"))

    def test_check_inputs_extra_key_and_duplicates(self):
        self.pack["checks"][0]["inputs"] = {"a": 1.10, "b": 0.86, "c": 5}
        self.assertTrue(self.has(self.run_with(), "P5"))
        del self.pack["checks"][0]["inputs"]
        self.pack["checks"][1]["input_claims"]["values"] = ["p_bull", "p_bull", "p_bear"]
        self.assertTrue(self.has(self.run_with(), "P5"))


class SecondReviewTests(PackCase):
    """Holes a second independent review found; each must stay closed."""

    def fresh(self):
        shutil.copy(ROOT / "examples" / "report-ready.md", self.dir / "report-ready.md")

    def test_hidden_data_is_read(self):
        for text in ("ราคาเป้าหมายปีหน้า 120 บาท", "มูลค่าในอีก 12 เดือนข้างหน้า 145 บาท", "คาดกำไรไตรมาสหน้า 35%",
                     "ราคาเป้าหมายปีหน้า 99.50 บาท", "Corp. 99 baht", "homepage 99 baht",
                     "Our fair value is Bt99.50 per share.", "Net profit Bt1.5bn", "fair value thb99.50",
                     "trading at PE15.2x", "Revenue decreased 1500 THB", "Margin 2500 bps",
                     "ราคาเหมาะสมตามข้อ 99.50 บาท", "หัวข้อ 99.50 บาท", "§99.50 บาท", "Upstep 99.50 baht",
                     "ส่วนที่ 45% ของรายได้มาจากต่างประเทศ", "ราคาเหมาะสม &#x39;&#x39;.&#x35;&#x30; บาท",
                     "ราคาเหมาะสม 1\u200b2\u200b0\u200b บาท", "9\u20609\u2060.\u20605\u20600 บาท",
                     "[^ราคาเหมาะสม 99.50 บาท]", "trades at 12 times earnings", "ราคาเป้าหมาย 12 ดอลลาร์",
                     "กำไร 5 ร้อยล้านบาท", "ราคา 2026-99-50", "fair value \u2079\u2079 baht"):
            with self.subTest(text=text):
                self.fresh()
                self.assertTrue(self.has(self.run_with(text), "P1"), text)

    def test_bare_magnitude_words(self):
        for text in ("ราคาร้อยบาท", "กำไรพันล้านบาท"):
            with self.subTest(text=text):
                self.fresh()
                self.assertTrue(self.has(self.run_with(text), "P2"), text)

    def test_honest_text_round_two(self):
        cases = [("Revenue was 1,500 million baht.", claim("r", 1500, unit="THB mn")),
                 ("กำไร 1.5 พันล้านบาท", claim("r", 1.5, unit="THB bn")),
                 ("margin up 2.4 pp", claim("m", 2.4, unit="pp")),
                 ("เพิ่มขึ้น 2.4 จุดเปอร์เซ็นต์", claim("m", 2.4, unit="pp"))]
        for text in ("กำไรปี 68 เพิ่มขึ้น", "Q3/68 และ ไตรมาส 3/68", "FY2025-26", "ปี 2568-69", "FY'25",
                     "ผลกระทบโควิด-19 และ COVID-19", "TFRS 16 และ IFRS 9", "ISO 9001",
                     "ตารางที่ 13 และ Figure 14 และ Table 3", "อยู่ใน SET 50 และ SET100", "แบบ 56-2",
                     "ประกาศงบ ณ 16.30 น.", "3Q25 และ Q3 2025", "ดูหน้า 45 และ page 12 และ p. 7",
                     "ขั้นตอน 5.5 และ Step 2.5"):
            cases.append((text, None))
        base = copy.deepcopy(self.pack["claims"])
        for text, extra in cases:
            with self.subTest(text=text):
                self.fresh()
                self.pack["claims"] = base + ([extra] if extra else [])
                self.assertEqual(self.run_with(text), [], text)

    def test_tolerance_cannot_be_wide(self):
        self.pack["checks"][0]["tolerance"] = 1000
        self.pack["checks"][0]["expected"] = 99.5
        self.assertTrue(any("tolerance" in e for e in self.run_with()))

    def test_result_claim_must_equal_expected(self):
        self.pack["claims"].append(claim("debt_change", 0.42, unit="times"))
        self.pack["checks"][0]["result_claim"] = "debt_change"
        self.assertTrue(any("result_claim" in e for e in self.run_with()))
        self.pack["claims"][-1]["value"] = 0.24
        self.assertEqual(self.run_with(), [])

    def test_visual_point_needs_claim_value(self):
        self.pack["claims"].append({k: v for k, v in claim("fv", 1).items() if k != "value"})
        self.pack["visuals"][0]["source_claim_ids"].append("fv")
        self.pack["visuals"][0]["data"].append({"label": "FV", "value": 99.5, "claim_id": "fv"})
        self.assertTrue(any("no numeric value to plot" in e for e in self.run_with()))

    def test_all_visual_text_is_bound(self):
        for field, value in (("question", "Is 99.50 fair?"), ("source_note", "Target 120 baht")):
            with self.subTest(field=field):
                pack = copy.deepcopy(self.pack)
                pack["visuals"][0][field] = value
                self.assertTrue(any(e.startswith(f"P1 visuals.debt-trend.{field}")
                                    for e in module.validate(pack, self.dir)))
        self.pack["visuals"][0]["data"][0]["label"] = "Fair value 99.50 baht"
        self.assertTrue(any(e.startswith("P1 visuals.debt-trend.data[0].label") for e in self.run_with()))

    def test_rerun_artifact_symlink_or_empty(self):
        (self.dir / "link.json").symlink_to(self.dir / "report-ready.md")
        self.blocker(by="earnings-preview", rerun_artifact="link.json")
        self.assertTrue(self.has(self.run_with(), "P4"))
        (self.dir / "empty.json").write_text("", encoding="utf8")
        self.blocker(by="earnings-preview", rerun_artifact="empty.json")
        self.assertTrue(self.has(self.run_with(), "P4"))


class TextStartSignTests(unittest.TestCase):
    """A number at the very start of a text kept its sign. Found while reusing
    these rules for stock-grill R0-BIND: "25%" in a table cell read as -25."""

    def test_number_at_text_start_is_positive(self):
        for text, want in (("25%", 25.0), ("7 Key Risks", None), ("99.50 บาท", 99.5), ("-22%", -22.0),
                           ("–5.0%", -5.0), ("x -3.5%", -3.5)):
            with self.subTest(text=text):
                got = [v for _, v, _, _ in module.manuscript_numbers(text)]
                self.assertEqual(got, [] if want is None else [want])

    def test_text_start_cannot_bind_a_negative_claim(self):
        errors = []
        module.check_text("5.0% growth", "t", {"g": claim("g", -5.0, unit="%")}, errors)
        self.assertTrue(errors)


class ReadingRuleTests(unittest.TestCase):
    """Reading rules shared with stock-grill R0-BIND, tightened after an
    independent review fooled them."""

    def nums(self, text):
        return [(v, pct) for _, v, _, pct in module.manuscript_numbers(text)]

    def words(self, text):
        t = module.reader_text(text)
        return [m.group() for rx in (module.THAI_WORD_NUMBER, module.EN_WORD_NUMBER) for m in rx.finditer(t)]

    def test_more_minus_signs(self):
        for sign in ("\u2011", "\u2010", "\u2012", "\uff0d", "\ufe63", "\u25bc", "\u2193"):
            with self.subTest(sign=hex(ord(sign))):
                self.assertEqual(self.nums(sign + "25%"), [(-25.0, True)])
        self.assertEqual(self.nums("13.00\u201113.60 baht"), [(13.0, False), (13.6, False)])

    def test_units_fractions_and_years(self):
        self.assertEqual(self.nums("margin at 12 pct"), [(12.0, True)])
        self.assertEqual(self.nums("EV/EBITDA 9\u00d7"), [(9.0, False)])
        self.assertEqual(self.nums("margin 12\u00bd%"), [(12.5, True)])
        self.assertEqual(self.nums("forecast 2,099 next year"), [(2099.0, False)])
        self.assertEqual(self.nums("in 2025 and ปี 2568"), [])
        self.assertEqual(self.nums("as of 13.08.2026, 52-week range"), [])

    def test_spelled_numbers(self):
        for text in ("target is forty.", "forty THB", "fourty baht", "a hundred baht", "forty-two",
                     "\uff46\uff4f\uff52\uff54\uff59 baht", "f\u043erty baht", "สี่สิบ", "ราคาเป้าหมายยี่สิบ"):
            with self.subTest(text=text):
                self.assertTrue(self.words(text))
        for text in ("twenty-first century", "one of the risks", "พันธมิตร", "เรียบร้อย", "ร้อยละ 25",
                     "1,500 million baht", "COVID-19"):
            with self.subTest(text=text):
                self.assertEqual(self.words(text), [])

    def test_second_review_reading(self):
        # typographic hyphens in standard names are not minus signs
        for text in ("COVID\u201119", "COVID\u201019", "COVID\u201319", "TFRS\u201116", "56\u20111", "โควิด\u201119"):
            with self.subTest(text=text):
                self.assertEqual(self.nums(text), [])
        # a year after ปี/in, followed by the next clause's currency word
        self.assertEqual(self.nums("ในปี 2568 บาทแข็งค่าขึ้น"), [])
        self.assertEqual(self.nums("In 2025 baht strength hurt exports"), [])
        self.assertEqual(self.nums("rose by 2500 baht"), [(2500.0, False)])
        # what a reader sees: keycaps, a footnote mark, a letter drawn as a digit
        self.assertEqual(self.nums("4\ufe0f\u20e35\ufe0f\u20e3 percent"), [(45.0, True)])
        self.assertEqual(self.nums("\u0e3f21.00\u00b2"), [(21.0, False)])
        self.assertEqual(self.nums("\u0e3f1O.75"), [(10.75, False)])
        self.assertEqual(self.nums("H2O and CO2"), [])

    def test_second_review_words(self):
        for text in ("เจ็ดแสนราย", "ห้าล้าน", "ห้าร้อย", "\U0001d41f\U0001d428\U0001d42b\U0001d42d\U0001d432 baht",
                     "two dozen baht", "thirty-day", "thirty days"):
            with self.subTest(text=text):
                self.assertTrue(self.words(text))
        for text in ("สามร้อยยอด", "twenty-first", "a dozen peers"):
            with self.subTest(text=text):
                self.assertEqual(self.words(text), [])


if __name__ == "__main__":
    unittest.main()


EN_HEADINGS = {"summary": "Business and risk summary", "financials": "Net debt changed",
               "valuation": "What drives the estimated value", "risks": "Limits and what could prove this wrong",
               "appendix": "Assumptions and sources"}
EN_MANUSCRIPT = """# Illustrative reader-ready manuscript

This is a fictional example, not a full stock report. It shows how to explain the figures to a new investor.

## Business and risk summary

This example shows how to explain the data to a beginner investor, without suggesting a buy or a sell.

## Net debt changed

Compared with shareholders' equity, net debt in this made-up example rose from 0.86 times in December 2025
to 1.10 times in June 2026. That is a reason to look at interest costs, but one ratio alone does not
show a liquidity problem.

## What drives the estimated value

The estimated value depends on assumptions about growth, cash flow and the cost of capital, not on a price
anyone can observe directly.

## Limits and what could prove this wrong

There is no real company data in this example, so it cannot confirm the finances of any listed security.

## Assumptions and sources

All figures here are fictional and were made up to show the format.
"""


class LanguageRouteTests(PackCase):
    """Phase 1: L1 the prose is in the pack's language; R1 the pack belongs to a run's route."""

    def route(self, **changes):
        route = json.loads((ROOT / "examples" / "route.json").read_text(encoding="utf8"))
        route.update(changes)
        (self.dir / "route.json").write_text(json.dumps(route, ensure_ascii=False), encoding="utf8")

    def english(self):
        (self.dir / "report-ready.md").write_text(EN_MANUSCRIPT, encoding="utf8")
        for section in self.pack["sections"]:
            section["content_heading"] = EN_HEADINGS[section["id"]]
        v = self.pack["visuals"][0]
        v.update(question="Did the debt-to-equity ratio rise?", takeaway_title="Net debt to equity rose",
                 source_note="Fictional fixture, not real stock data",
                 text_fallback="The ratio rose from 0.86 to 1.10 times in this fictional example.")
        self.pack["language"] = "en"
        self.route(language="en")

    def test_relative_manifest_path_finds_the_route(self):
        import os
        import subprocess
        import sys
        # run/<id>/route.json beside run/<id>/report-storytelling/, validated from inside the pack folder
        pack_dir = self.dir / "report-storytelling"
        pack_dir.mkdir()
        for name in ("report-ready.md", "evidence-review.md"):
            shutil.move(str(self.dir / name), pack_dir / name)
        (pack_dir / "report-manifest.json").write_text(json.dumps(self.pack, ensure_ascii=False), encoding="utf8")
        out = subprocess.run([sys.executable, "-I", str(SCRIPT), "report-manifest.json"], cwd=pack_dir,
                             capture_output=True, text=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.assertNotIn("R1 route: no route.json", out.stdout + out.stderr)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_english_text_fallback_beside_thai_title_is_refused(self):
        v = self.pack["visuals"][0]
        # about 90 English letters: judged on its own it is English; merged with the
        # Thai question, title and note beside it, it would pass as Thai
        v["text_fallback"] = "we think the ratio rose because the company borrowed money to build its new plant this year and last year"
        self.assertTrue(self.has(self.run_with(), "L1"))

    # --- what must be refused -------------------------------------------------
    def test_thai_pack_declared_english_is_refused(self):
        self.pack["language"] = "en"
        self.route(language="en")
        self.assertTrue(self.has(self.run_with(), "L1"))

    def test_english_pack_declared_thai_is_refused(self):
        self.english()
        self.pack["language"] = "th"
        self.route(language="th")
        self.assertTrue(self.has(self.run_with(), "L1"))

    def test_unknown_language_code_is_refused(self):
        for code in ("klingon", "x", "TH", "thai", "en-US"):
            with self.subTest(code=code):
                self.pack["language"] = code
                self.assertTrue(any(e.startswith("L1 language:") for e in module.validate(self.pack)), code)

    def test_one_english_section_in_a_thai_report_is_refused(self):
        errors = self.run_with("## Outlook\n\nWe think the company will keep growing its margins over the next "
                               "three years because demand for its products is rising across the region.")
        self.assertTrue(any(e.startswith("L1") and "Outlook" in e for e in errors), errors)

    def test_english_visual_text_counts(self):
        self.pack["visuals"][0]["text_fallback"] = ("The ratio rose in this fictional example and the chart "
                                                    "shows how the balance sheet became more stretched over "
                                                    "the period, which matters for the interest burden.")
        self.assertTrue(self.has(self.run_with(), "L1"))

    def test_quotes_cannot_be_most_of_the_report(self):
        long_quote = " ".join(f'"the company said its margins would recover strongly in part {i}"' for i in range(30))
        self.assertTrue(any(e.startswith("L1") and "quotations" in e for e in self.run_with(long_quote)))

    def test_fenced_english_cannot_carry_the_report(self):
        fence = "```\n" + "We believe the stock is cheap and margins will expand next year.\n" * 40 + "```"
        self.assertTrue(any(e.startswith("L1") and "quotations or code" in e for e in self.run_with(fence)))

    def test_route_json_is_required(self):
        (self.dir / "route.json").unlink()
        self.assertTrue(any(e.startswith("R1") and "no route.json" in e for e in self.run_with()))

    def test_compounder_route_cannot_hand_its_pack_here(self):
        self.route(line="future-compounder")
        self.assertTrue(any(e.startswith("R1") and "future-compounder" in e for e in self.run_with()))

    def test_staged_line_route_cannot_hand_its_pack_here(self):
        self.route(line="quality-equity-research")
        self.assertTrue(any(e.startswith("R1") and "quality-equity-research" in e for e in self.run_with()))

    def test_route_language_must_equal_pack_language(self):
        self.route(language="en")
        self.assertTrue(any(e.startswith("R1") and "route.json says 'en'" in e for e in self.run_with()))

    def test_route_fields_are_required(self):
        for change in ({"schema": "v0"}, {"line": "no-such-line"}, {"question": ""},
                       {"reason": None}, {"language": "fr"}):
            with self.subTest(change=change):
                self.route(**change)
                self.assertTrue(self.has(self.run_with(), "R1"), change)

    def test_route_that_is_not_json_is_refused(self):
        (self.dir / "route.json").write_text("{not json", encoding="utf8")
        self.assertTrue(any(e.startswith("R1") and "cannot read" in e for e in self.run_with()))

    # --- what must pass -------------------------------------------------------
    def test_route_in_the_run_directory_is_found(self):
        run = self.dir / "run"
        pack = run / "report-storytelling"
        pack.mkdir(parents=True)
        for name in ("report-ready.md", "evidence-review.md"):
            shutil.copy(self.dir / name, pack / name)
        shutil.move(str(self.dir / "route.json"), run / "route.json")
        self.assertEqual(module.validate(self.pack, pack), [])

    def test_english_report_passes(self):
        self.english()
        self.assertEqual(self.run_with(), [])

    def test_english_report_may_quote_thai(self):
        self.english()
        self.assertEqual(self.run_with('The filing calls it “ภาระหนี้สุทธิ” (net interest-bearing debt).'), [])

    def test_thai_report_keeps_english_terms_and_names(self):
        text = ("## มุมมองของผม\n\nผมใช้ DCF และ WACC ประเมินมูลค่า Thai Union Group ส่วน free cash flow "
                "ของบริษัทยังเป็นบวก แม้ margin จะลดลงบ้าง ตามที่ผู้บริหารบอกว่า “demand remains soft” "
                "ดูรายละเอียดที่ https://www.set.or.th/th/market/product/stock/quote/TU/factsheet "
                "และไฟล์ `valuation.xlsx`")
        self.assertEqual(self.run_with(text), [])

    def test_structure_only_mode_skips_files(self):
        self.assertEqual(module.validate(self.pack), [])
