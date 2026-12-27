"""P05 carries the strengths and weaknesses lists: checked, shown in the final report,
and their unsized weaknesses raise the MOS a candidate needs. Figures are invented."""
import copy, json, re, tempfile, unittest
from pathlib import Path

import test_regression as tr
from validate_gate import validate_gate, digest
import strengths_weaknesses as sw

ROOT = Path(__file__).resolve().parents[1]
RULE = (ROOT / 'references/strengths-weaknesses.md').read_text(encoding='utf-8')
LISTS = dict(json.loads(re.search(r'```json\n(.*?)\n```', RULE, re.S).group(1)), as_of='2026-12-15')
MANDATE = dict(json.loads((ROOT / 'assets/investment-mandate.json').read_text(encoding='utf-8')),
               status='APPROVED', approval_ref='fixture', approved_by='fixture', approved_at='2026-12-15')


class ListsGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.p = Path(self.tmp.name); self.g = tr.GateTests().fixture(self.p)
        self.write(LISTS)
        (self.p / 'Final.md').write_text(tr.STORY + '\n\n' + sw.render(LISTS, 'en'), encoding='utf-8')
        (self.p / 'mandate.json').write_text(json.dumps(MANDATE))
        self.g.update(stage='P05', final_report='Final.md', strengths_weaknesses='lists.json', mandate='mandate.json',
                      verdict='INVESTMENT_CANDIDATE', investment_tests={k: 'PASS' for k in MANDATE['mandatory_tests']})
        self.price(69)

    def write(self, lists):
        (self.p / 'lists.json').write_text(json.dumps(lists), encoding='utf-8')

    def price(self, price):
        """Fair value 100, so the MOS is 100 - price percent."""
        self.g['decision_inputs'] = {'price': price, 'fair_value': 100, 'base_fair_value_low': 100, 'exit_price': 200,
                                     'dividends': 0, 'months': 12}

    def run_gate(self):
        self.g['artifacts'] = {x.name: digest(x) for x in self.p.iterdir() if x.is_file()}
        out = validate_gate(self.g, self.p)
        return [e for e in out['errors'] if e.startswith('lists:') or 'MOS ' in e or e.startswith('investment mandate')], out['warnings']

    def test_checked_and_shown_lists_pass(self):
        errors, warnings = self.run_gate()
        self.assertEqual(errors, []); self.assertIn('export ban', warnings[0])

    def test_a_manifest_from_before_the_lists_is_warned_not_refused(self):
        del self.g['strengths_weaknesses']; self.price(74)
        errors, warnings = self.run_gate()
        self.assertEqual(errors, []); self.assertIn('before V1.5', warnings[0])

    def test_the_current_template_requires_them(self):
        template = json.loads((ROOT / 'assets/gate-manifest.json').read_text())
        self.g['strengths_weaknesses'] = template['strengths_weaknesses']
        self.assertIn('missing hashed', self.run_gate()[0][0])

    def test_unhashed_or_broken_file(self):
        self.g['strengths_weaknesses'] = 'other.json'
        self.assertIn('missing hashed', self.run_gate()[0][0])
        self.g['strengths_weaknesses'] = 'lists.json'; (self.p / 'lists.json').write_text('{')
        self.assertIn('lists.json', self.run_gate()[0][0])

    def test_lists_that_fail_the_check_fail_the_gate(self):
        self.write(dict(LISTS, weaknesses=[]))
        self.assertTrue(any('bull-only' in e for e in self.run_gate()[0]))

    def test_the_final_report_shows_the_same_lists(self):
        text = (self.p / 'Final.md').read_text(encoding='utf-8')
        (self.p / 'Final.md').write_text(text.replace('Export markets', 'Abroad'), encoding='utf-8')
        self.assertIn('Export markets', self.run_gate()[0][0])

    def test_unsized_weaknesses_raise_the_required_mos(self):
        """The mandate asks 25%; the export ban adds 5 points."""
        for price, ok in ((70, True), (70.1, False), (74, False)):
            with self.subTest(price=price):
                self.price(price); errors, _ = self.run_gate()
                self.assertEqual(errors == [], ok, errors)
                if not ok: self.assertIn('plus 5 points', errors[0])
        self.price(76); self.assertIn('threshold failed', self.run_gate()[0][0])

    def test_the_entry_price_uses_the_raised_mos(self):
        from validate_proof import validate_consistency, verify_strict_decision
        import test_proof as tp
        g, d, m, r = tp.DecisionProofTests().fixture()      # entry price computed at 30%
        with self.assertRaises(ValueError): verify_strict_decision(g, d, dict(m, minimum_mos=.25), r)
        self.assertAlmostEqual(verify_strict_decision(g, d, dict(m, minimum_mos=round(.25 + 5 / 100, 6)), r), 107.933)
        review = {'status': 'PASS', 'mode': 'SELF_REVIEW', 'reviewer': 'x', 'notes': 'x'}
        for n in 'abcd': (self.p / n).write_text('no figures')
        (self.p / 'm.json').write_text(json.dumps(dict(m, minimum_mos=.25)))
        (self.p / 'b.json').write_text(json.dumps({
            'review': review, 'material_claim_coverage_review': 'x', 'decision_consistency_review': 'x', 'decision': d,
            'reports': [{'path': n, 'numbers': [], 'claims': []} for n in 'abcd']}))
        g.update(stage='P05', business_story='a', narratives='b', numbers='c', final_report='d', mandate='m.json', report_bindings='b.json')
        paths = {x.name: x for x in self.p.iterdir()}
        self.assertEqual(validate_consistency(g, paths, {'ok': True, 'values': {}}, [], r, 5)['errors'], [])
        self.assertIn('mos_entry', validate_consistency(g, paths, {'ok': True, 'values': {}}, [], r)['errors'][0])

    def test_lists_belong_to_this_gate(self):
        self.write(dict(LISTS, as_of='2026-10-01'))
        self.assertIn("not this gate's", ' '.join(self.run_gate()[0]))

    def test_unreadable_report_is_an_error_not_a_crash(self):
        (self.p / 'Final.md').write_bytes(b'\xff\xfe\x00bad')
        self.assertTrue(any(e.startswith('lists: Final.md') for e in self.run_gate()[0]))

    def test_other_stages_do_not_ask_for_the_lists(self):
        self.g['stage'] = 'P04'; self.g['strengths_weaknesses'] = None
        self.assertEqual(self.run_gate(), ([], []))


if __name__ == '__main__': unittest.main()
