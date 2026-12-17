"""midas line 3: every gate names the run's route.json, the route is for this line,
upstream gates share it, and reader documents are in the route's language."""
import json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_gate import validate_gate, digest, reader_language_errors
import test_regression as tr

THAI_STORY = ('Synthetic test fixture\n\nบริษัทนี้ขายสินค้าให้ร้านค้าทั่วประเทศ ลูกค้าซื้อซ้ำทุกเดือนเพราะสินค้าใช้หมดเร็ว '
              'และร้านค้าไม่อยากเสียเวลาหาผู้ขายรายใหม่ เงินที่ได้จากการขายส่วนใหญ่กลับไปเป็นค่าสินค้าและค่าขนส่ง '
              'ส่วนที่เหลือคือกำไรที่บริษัทใช้ขยายคลังสินค้าแห่งใหม่')


class RouteGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.p = Path(self.tmp.name); self.g = tr.GateTests().fixture(self.p)

    def rehash(self):
        self.g['artifacts'] = {x.name: digest(x) for x in self.p.iterdir() if x.is_file()}

    def write_route(self, **changes):
        route = dict(tr.ROUTE, **changes)
        (self.p / 'route.json').write_text(json.dumps(route)); self.rehash()

    def errors(self):
        out = validate_gate(self.g, self.p)
        return out['ok'], out['errors']

    def test_fixture_passes_with_route(self):
        ok, errors = self.errors(); self.assertTrue(ok, errors)

    def test_missing_route_field(self):
        del self.g['route']
        ok, errors = self.errors(); self.assertFalse(ok)
        self.assertTrue(any('missing hashed route' in e for e in errors), errors)

    def test_route_not_hashed(self):
        del self.g['artifacts']['route.json']
        ok, errors = self.errors(); self.assertFalse(ok)
        self.assertTrue(any('missing hashed route' in e for e in errors), errors)

    def test_route_changed_after_hash(self):
        (self.p / 'route.json').write_text(json.dumps(dict(tr.ROUTE, language='th')))
        ok, errors = self.errors(); self.assertFalse(ok)
        self.assertTrue(any('route.json' in e and 'hash' in e.lower() for e in errors), errors)

    def test_route_for_another_line(self):
        for line in ('both-stock-analysis', 'future-compounder', 'report-storytelling'):
            with self.subTest(line=line):
                self.write_route(line=line)
                ok, errors = self.errors(); self.assertFalse(ok)
                self.assertTrue(any('route:' in e for e in errors), errors)

    def test_bad_route_fields(self):
        for change in ({'schema': 'midas-route-v0'}, {'language': 'th-TH'}, {'language': 'jp'},
                       {'question': ' '}, {'reason': None}):
            with self.subTest(change=change):
                self.write_route(**change)
                ok, errors = self.errors(); self.assertFalse(ok)
                self.assertTrue(any(e.startswith('route:') for e in errors), errors)

    def test_route_not_json(self):
        (self.p / 'route.json').write_text('{not json'); self.rehash()
        ok, errors = self.errors(); self.assertFalse(ok)
        self.assertTrue(any(e.startswith('route:') for e in errors), errors)

    def test_english_route_refuses_thai_story(self):
        (self.p / 'Business_Story.md').write_text(THAI_STORY); self.rehash()
        ok, errors = self.errors(); self.assertFalse(ok)
        self.assertTrue(any(e.startswith('language: Business_Story.md') for e in errors), errors)

    def test_thai_route_refuses_english_story(self):
        self.write_route(language='th')
        ok, errors = self.errors(); self.assertFalse(ok)
        self.assertTrue(any(e.startswith('language: Business_Story.md') for e in errors), errors)

    def test_thai_route_accepts_thai_story(self):
        (self.p / 'Business_Story.md').write_text(THAI_STORY); self.write_route(language='th')
        ok, errors = self.errors(); self.assertTrue(ok, errors)

    def test_story_too_short_to_judge(self):
        (self.p / 'Business_Story.md').write_text('Synthetic test fixture'); self.rehash()
        ok, errors = self.errors(); self.assertFalse(ok)
        self.assertTrue(any('letters of prose to judge' in e for e in errors), errors)

    def test_final_report_language_checked(self):
        (self.p / 'Final_Report.md').write_text(THAI_STORY)
        bind = json.loads((self.p / 'bindings.json').read_text())
        bind['reports'].append({'path': 'Final_Report.md', 'numbers': [],
                                'claims': [{'claim_id': 'c', 'excerpt': 'Synthetic test fixture'}]})
        (self.p / 'bindings.json').write_text(json.dumps(bind))
        self.g['final_report'] = 'Final_Report.md'; self.rehash()
        ok, errors = self.errors(); self.assertFalse(ok)
        self.assertTrue(any(e.startswith('language: Final_Report.md') for e in errors), errors)
        (self.p / 'Final_Report.md').write_text(tr.STORY); self.rehash()
        ok, errors = self.errors(); self.assertTrue(ok, errors)

    def upstream(self, route_text=None):
        """A P02 manifest whose P01 upstream is the valid fixture; optionally a different route for P02."""
        p01 = dict(self.g); (self.p / 'gate_p01.json').write_text(json.dumps(p01))
        if route_text is not None:
            (self.p / 'route2.json').write_text(route_text)
        self.rehash()
        g = json.loads(json.dumps(p01)); g['stage'] = 'P02'
        g['authorization']['stages'] = ['P02']
        g['upstream'] = {'P01': {'path': 'gate_p01.json', 'sha256': digest(self.p / 'gate_p01.json')}}
        g['artifacts'] = self.g['artifacts']
        if route_text is not None:
            g['route'] = 'route2.json'
        return g

    def test_upstream_same_route_is_not_flagged(self):
        g = self.upstream()
        errors = validate_gate(g, self.p)['errors']
        self.assertFalse(any('upstream route differs' in e for e in errors), errors)

    def test_upstream_different_route_refused(self):
        g = self.upstream(json.dumps(dict(tr.ROUTE, question='a different question')))
        errors = validate_gate(g, self.p)['errors']
        self.assertTrue(any('P01: upstream route differs' in e for e in errors), errors)

    def test_html_reader_document(self):
        body = ('<p>' + 'The business sells to shops across the country and they buy again every '
                'month because the goods run out quickly. ' * 2 + '</p>')
        d = Path(self.tmp.name)
        (d / 'r.html').write_text(f'<html lang="en"><body><h2>Story</h2>{body}</body></html>')
        self.assertEqual(reader_language_errors(d / 'r.html', 'en', 'r.html'), [])
        (d / 'r.html').write_text(f'<html lang="th"><body><h2>Story</h2>{body}</body></html>')
        self.assertTrue(reader_language_errors(d / 'r.html', 'en', 'r.html'))
        self.assertTrue(reader_language_errors(d / 'r.html', 'th', 'r.html'))


    def test_upstream_same_route_written_differently(self):
        g = self.upstream(); g['route'] = './route.json'
        g['artifacts'] = dict(g['artifacts'], **{'./route.json': g['artifacts']['route.json']})
        errors = validate_gate(g, self.p)['errors']
        self.assertFalse(any('upstream route differs' in e for e in errors), errors)

    def html_final_report(self, html):
        (self.p / 'Final_Report.html').write_text(html)
        bind = json.loads((self.p / 'bindings.json').read_text())
        bind['reports'].append({'path': 'Final_Report.html', 'numbers': [],
                                'claims': [{'claim_id': 'c', 'excerpt': 'Synthetic test fixture'}]})
        (self.p / 'bindings.json').write_text(json.dumps(bind))
        self.g['final_report'] = 'Final_Report.html'; self.rehash()
        return self.errors()

    def test_html_final_report_through_the_gate(self):
        english = ('<p>Synthetic test fixture. ' + 'The business sells to shops across the country and they '
                   'buy again every month because the goods run out quickly. ' * 2 + '</p>')
        # No headings or digits in the markup: report consistency binds every number in the file.
        ok, errors = self.html_final_report(f'<html lang="en"><body>{english}</body></html>')
        self.assertTrue(ok, errors)
        ok, errors = self.html_final_report(f'<html lang="th"><body>{english}</body></html>')
        self.assertFalse(ok)
        self.assertTrue(any(e.startswith('language: Final_Report.html') for e in errors), errors)

    def test_hidden_filler_refused(self):
        visible = tr.STORY
        filler = THAI_STORY * 3
        cases = {
            'md comment': ('Business_Story.md', f'{visible}\n<!--\n{filler}\n-->\n'),
            'md hidden div': ('Business_Story.md', f'{visible}\n<div style="display:none">{filler}</div>\n'),
            'md hidden attr': ('Business_Story.md', f'{visible}\n<div hidden>{filler}</div>\n'),
            'md style block': ('Business_Story.md', f'<style>.x{{display:none}}</style>\n{visible}\n<p class="x">{filler}</p>'),
        }
        for name, (rel, text) in cases.items():
            with self.subTest(name=name):
                (self.p / rel).write_text(text); self.write_route(language='th')
                ok, errors = self.errors(); self.assertFalse(ok)
                self.assertTrue(any('hides text from the reader' in e for e in errors), errors)
        english = ('<p>Synthetic test fixture. ' + 'The business sells to shops across the country and they '
                   'buy again every month because the goods run out quickly. ' * 2 + '</p>')
        html_cases = {
            'html hidden attr': f'<p hidden>{filler}</p>',
            'html aria font 0': f'<p aria-hidden="true" style="font-size:0">{filler}</p>',
            'html style block': f'<style>.x{{visibility:hidden}}</style><p class="x">{filler}</p>',
            'html opacity': f'<p style="opacity:0;">{filler}</p>',
            'html display none': f'<style>.x{{display: none}}</style><p class="x">{filler}</p>',
        }
        for name, hide in html_cases.items():
            with self.subTest(name=name):
                (self.p / 'Business_Story.md').write_text(tr.STORY)
                (self.p / 'r.html').write_text(f'<html lang="en"><body><h2>Story</h2>{hide}{english}{hide}</body></html>')
                errors = reader_language_errors(self.p / 'r.html', 'en', 'r.html')
                self.assertTrue(any('hides text from the reader' in e for e in errors), errors)

    def test_visible_styles_still_pass(self):
        english = ('<p style="opacity:0.8;font-size:10px">Synthetic test fixture. ' + 'The business sells to '
                   'shops across the country and they buy again every month because the goods run out '
                   'quickly. ' * 2 + '</p>')
        (self.p / 'r.html').write_text(f'<html lang="en"><body><h2>Story</h2>{english}</body></html>')
        self.assertEqual(reader_language_errors(self.p / 'r.html', 'en', 'r.html'), [])


class TemplateTests(unittest.TestCase):
    def test_manifest_template_names_route(self):
        root = Path(__file__).resolve().parents[1]
        g = json.loads((root / 'assets/gate-manifest.json').read_text(encoding='utf-8'))
        self.assertIn('route', g)


if __name__ == '__main__':
    unittest.main()
