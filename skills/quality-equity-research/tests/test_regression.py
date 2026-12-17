import unittest,sys,tempfile,json,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import financial_engine as f
import valuation_engine as v
from validate_dataset import validate,check_nonoverlap
from validate_gate import validate_gate,run_checks,digest
from check_state import check_state

# English reader story for the synthetic gate: long enough for the repo's language check
# (midas_route.py) and still holding the claim excerpt the report bindings point at.
STORY='Synthetic test fixture. This short business story is written in plain English so that the gate can read the language of the story and check that it is the language the route asked for.'
ROUTE={'schema':'midas-route-v1','line':'quality-equity-research','language':'en','question':'Does this business pass my own return target, stage by stage?','reason':'synthetic fixture'}

class FinancialTests(unittest.TestCase):
    def test_ferg_mos(self):
        self.assertAlmostEqual(v.margin_of_safety(241.37,190.32),-.26823245,places=5)
        self.assertAlmostEqual(v.upside(241.37,190.32),-.21150019,places=5)
        self.assertAlmostEqual(v.entry_price(190.32,.25),142.74)
    def test_ferg_wrong_mos_rejected(self):
        _,errors=run_checks([{'id':'MOS','operation':'mos','inputs':{'price':241.37,'fair_value':190.32},'reported_output':-.212}]);self.assertTrue(errors)
    def test_wacc(self): self.assertAlmostEqual(v.wacc(.883,.117,.0903,.0377),.0841458)
    def test_wingarc_intangible_capex(self): self.assertEqual(f.free_cash_flow(100,10,20),70)
    def test_ferg_incremental_return(self):
        self.assertAlmostEqual(f.roic(30,100,100),.30); self.assertAlmostEqual(f.incremental_roic(30,38,100,200),.08)
        with self.assertRaises(ValueError): f.incremental_roic(30,38,100,100)
    def test_ferg_acquisition(self):
        x=f.acquisition_bridge(1600,10,45); self.assertEqual(x['standalone_ebitda_implied'],115); self.assertAlmostEqual(x['standalone_multiple'],1600/115)
    def test_ferg_stress(self):
        r=f.stress_path([{'opening_wc':100,'closing_wc':80,'pre_wc_fcff':10},{'opening_wc':80,'closing_wc':80,'pre_wc_fcff':10},{'opening_wc':80,'closing_wc':100,'pre_wc_fcff':15}]);self.assertEqual([x['fcff'] for x in r],[30,10,-5])
    def test_ferg_stress_repeated_release(self):
        with self.assertRaises(ValueError): f.stress_path([{'opening_wc':100,'closing_wc':80,'pre_wc_fcff':10}]*2)
    def test_eps_bridge(self):
        x=f.eps_bridge(100,10,90,8);self.assertAlmostEqual(x['end']-x['start'],x['earnings_effect']+x['share_count_effect'])
    def test_cagr(self): self.assertAlmostEqual(f.cagr(28566,30762,3),.025,places=3)
    def test_ccc(self): self.assertAlmostEqual(f.ccc(365,365,30,50,20)['ccc'],60)
    def test_nonfinite(self):
        with self.assertRaises(ValueError): f.free_cash_flow(float('nan'),0,0)
    def test_linked_model(self):
        r={'revenue':200,'ebit':30,'tax_rate':.2,'da':5,'capex':8,'closing_wc':25,'acquisitions':10,'interest':2,'debt_issued':5,'debt_repaid':3,'dividends':4,'buybacks':2,'buyback_price':10,'shares_issued':0,'equity_proceeds':0,'other_cash':0}
        x=f.operating_model({'cash':20,'debt':40,'wc':20,'ppe':100,'shares':10},[r])[0];self.assertAlmostEqual(x['fcff'],6);self.assertAlmostEqual(x['cash'],20+4.4+2-4-2);self.assertEqual(x['debt'],42);self.assertEqual(x['ppe'],103);self.assertAlmostEqual(x['shares'],9.8)
    def test_dcf_roundtrip(self):
        def price(g): return v.dcf([100*(1+g)**i for i in range(1,6)],.085,.03,100*(1+g)**5*1.03,-50,10)['per_share']
        self.assertAlmostEqual(v.reverse_dcf(price(.07),price,0,.2),.07,places=7)
    def test_invalid_terminal(self):
        with self.assertRaises(ValueError): v.dcf([10],.03,.03,11)
    def test_terminal_reinvestment(self): self.assertEqual(v.terminal_fcff(100,.03,.2),85)
    def test_return(self): self.assertAlmostEqual(v.scenario_return(100,130,2,24)['annualized_return'],1.32**.5-1)
    def test_bank_residual_income(self): self.assertAlmostEqual(v.residual_income(100,[0,0],.1,.02,0),100)
    def test_period_overlap(self):
        with self.assertRaises(ValueError): check_nonoverlap([('2024-08-01','2025-07-31'),('2025-01-01','2025-12-31')])
        self.assertTrue(check_nonoverlap([('2025-01-01','2025-07-31'),('2025-08-01','2025-12-31')]))

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.r={'row_id':'r1','security_id':'X','metric':'sales','unit':'M','basis':'GAAP','as_of':'2026-12-15','data_type':'REPORTED','value':'10','source_id':'s1','source_locator':'page 1','publication_date':'2026-10-01'}
        self.s={'source_id':'s1','access_status':'READ','url_or_accession':'fixture','publication_date':'2026-10-01'}
    def test_valid(self): self.assertFalse(validate([self.r],[self.s]))
    def test_missing_source(self): self.assertTrue(validate([self.r],[]))
    def test_lookahead(self): self.r['publication_date']='2027-01-01';self.assertTrue(validate([self.r],[self.s]))
    def test_missing_zero(self): self.r.update(data_type='NOT_RETRIEVED',value='0',notes='no access');self.assertTrue(validate([self.r],[self.s]))
    def test_lineage(self): self.r.update(data_type='CALCULATED',formula='r2/2',input_row_ids='r2');self.assertTrue(validate([self.r],[self.s]))

class GateTests(unittest.TestCase):
    def fixture(self,p):
        for name in ('Narratives.md','Numbers.md','Verification.md'): (p/name).write_text('Synthetic test fixture')
        (p/'Business_Story.md').write_text(STORY); (p/'route.json').write_text(json.dumps(ROUTE))
        (p/'sources.csv').write_text('source_id,access_status,url_or_accession,issuer,publication_date\ns,READ,fixture,TEST,2026-01-01\n')
        review={'status':'PASS','mode':'SELF_REVIEW','reviewer':'synthetic fixture','notes':'synthetic receipt; not actual source'}
        (p/'source.txt').write_text('Synthetic source excerpt')
        (p/'proof.json').write_text(json.dumps({'security_id':'TEST','as_of':'2026-12-15','sources':[{'proof_id':'sp','source_id':'s','issuer':'TEST','publication_date':'2026-01-01','url_or_accession':'fixture','locator':'p1','snapshot':'source.txt','excerpt':'Synthetic source excerpt','retrieval_method':'synthetic fixture','extraction_method':'plain text','original_artifact':'source.txt','review':review}],'rows':[],'calculations':[],'claims':[{'claim_id':'c','claim_text':'fixture','claim_type':'FACT','conclusion_class':'FACT','proof_ids':['sp'],'support_explanation':'fixture','counterevidence_review':'fixture','limitations':'synthetic fixture','review':review}]}))
        (p/'bindings.json').write_text(json.dumps({'review':review,'material_claim_coverage_review':'fixture','decision_consistency_review':'fixture','reports':[{'path':name,'numbers':[],'claims':[{'claim_id':'c','excerpt':'Synthetic test fixture'}]} for name in ('Narratives.md','Numbers.md','Business_Story.md')]}))
        (p/'claims.json').write_text(json.dumps([{'claim_id':'c','material':True,'claim':'fixture','type':'FACT','confidence':'fixture','counterevidence':'fixture','falsification':'fixture','economic_implication':'fixture','status':'VERIFIED','evidence':[{'source_id':'s','locator':'p1'}]}]))
        return {'security_id':'TEST','as_of':'2026-12-15','stage':'P01','proof_registry':'proof.json','report_bindings':'bindings.json','execution_status':'COMPLETE','evidence_status':'VERIFIED','verification_status':'VERIFIED','analytical_outcome':'PASS','authorization':{'status':'EXPLICIT','decision_ref':'synthetic test only','approved_by':'fixture','approved_at':'2026-12-15','stages':['P01']},'artifacts':{x.name:digest(x) for x in p.iterdir()},'route':'route.json','business_story':'Business_Story.md','story_review':{'reviewer':'synthetic fixture','mode':'SELF_REVIEW','checks':{k:{'status':'PASS','locator':'fixture section'} for k in ('plain_language','causal_depth','concrete_examples','numbers_in_context','counterevidence','scope_coverage','history_and_turning_points','product_customer_coverage','money_flow','future_and_failure_paths')}},'narratives':'Narratives.md','numbers':'Numbers.md','verification_log':'Verification.md','source_registry':'sources.csv','claim_registry':'claims.json','criteria':{k:{'status':'PASS','claim_ids':['c']} for k in ('business_history','revenue_map','customer_economics')}}
    def test_valid_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); self.assertTrue(validate_gate(self.fixture(p),p)['ok'])
    def test_ferg_autoadvance_no_approval(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); g=self.fixture(p);g['authorization']={'status':'DELEGATED'}; self.assertFalse(validate_gate(g,p)['ok'])
    def test_critical_error(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);g=self.fixture(p);g['findings']=[{'severity':'CRITICAL','status':'OPEN'}];self.assertFalse(validate_gate(g,p)['ok'])
    def test_stale_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);g=self.fixture(p);(p/'Numbers.md').write_text('changed');self.assertFalse(validate_gate(g,p)['ok'])
    def test_missing_criterion(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);g=self.fixture(p);del g['criteria']['business_history'];self.assertFalse(validate_gate(g,p)['ok'])
    def test_partial_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);g=self.fixture(p);g['evidence_status']='PARTIAL';self.assertFalse(validate_gate(g,p)['ok'])
    def test_failed_thesis(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);g=self.fixture(p);g['analytical_outcome']='FAIL';self.assertFalse(validate_gate(g,p)['downstream_allowed'])
    def test_active_version_invalidation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); g=self.fixture(p); manifest=p/'gate.json';manifest.write_text(json.dumps(g));state={'security':{'id':'TEST'},'current_gate_manifests':{'P01':{'path':'gate.json','sha256':digest(manifest)}}}
            self.assertTrue(check_state(state,p)['ok']); (p/'Numbers.md').write_text('repair changed source');self.assertEqual(check_state(state,p)['recommended_status']['P01'],'REVIEW_REQUIRED')
    def test_story_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); g=self.fixture(p); del g['business_story']; self.assertFalse(validate_gate(g,p)['ok'])
    def test_story_empty_even_with_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); g=self.fixture(p); (p/'Business_Story.md').write_text('  '); g['artifacts']['Business_Story.md']=digest(p/'Business_Story.md'); self.assertFalse(validate_gate(g,p)['ok'])
    def test_story_missing_check(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); g=self.fixture(p); del g['story_review']['checks']['product_customer_coverage']; self.assertFalse(validate_gate(g,p)['ok'])
    def test_story_failed_check(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); g=self.fixture(p); g['story_review']['checks']['plain_language']['status']='FAIL'; self.assertFalse(validate_gate(g,p)['ok'])
    def test_story_missing_locator(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); g=self.fixture(p); g['story_review']['checks']['causal_depth']['locator']=' '; self.assertFalse(validate_gate(g,p)['ok'])
    def test_story_missing_reviewer(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); g=self.fixture(p); g['story_review']['reviewer']=None; self.assertFalse(validate_gate(g,p)['ok'])
    def test_story_stale_hash(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); g=self.fixture(p); (p/'Business_Story.md').write_text('changed'); self.assertFalse(validate_gate(g,p)['ok'])
    def test_story_technical_artifact_not_substitute(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); g=self.fixture(p); g['business_story']='Numbers.md'; self.assertFalse(validate_gate(g,p)['ok'])
    def test_wrong_formula_result(self):
        _,errors=run_checks([{'id':'a','operation':'entry_price','inputs':{'fair_value':190.32,'mos':.25},'reported_output':210}]);self.assertTrue(errors)
    def test_template_blocked(self):
        root=Path(__file__).resolve().parents[1];g=json.loads((root/'assets/gate-manifest.json').read_text());self.assertFalse(validate_gate(g,root)['ok'])
if __name__=='__main__': unittest.main()
