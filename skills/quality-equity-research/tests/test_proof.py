import csv,json,tempfile,unittest
from pathlib import Path
import test_regression
from validate_gate import validate_gate,digest
from validate_proof import TOKEN

class ProofTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name); self.g=test_regression.GateTests().fixture(self.p)
        self.proof=json.loads((self.p/'proof.json').read_text()); self.bind=json.loads((self.p/'bindings.json').read_text())
        self.review=self.proof['sources'][0]['review']; self.proof['sources'][0]['excerpt']='Sales 100 and 121; measurement horizon 2 years.'
        (self.p/'source.txt').write_text(self.proof['sources'][0]['excerpt'])
        self.rows=[]
        for rid,metric,val in [('a','sales_start','100'),('b','sales_end','121'),('t','years','2')]:
            r={'row_id':rid,'security_id':'TEST','metric':metric,'unit':'years' if rid=='t' else 'M','basis':'GAAP','as_of':'2026-12-15','data_type':'REPORTED','value':val,'source_id':'s','source_locator':'p1','publication_date':'2026-01-01'}
            self.rows.append(r); self.proof['rows'].append({'row_id':rid,'kind':'REPORTED','reviewed_value':val,'context':self.context(r),'proof_id':'sp','literal':val,'excerpt_offset':self.proof['sources'][0]['excerpt'].rindex(val),'scale':1,'sign':1,'normalization_reason':'unchanged','review':self.review})
        self.g['calculations']=[{'id':'growth','operation':'cagr','inputs':{'start':100,'end':121,'years':2},'reported_output':.1}]
        self.proof['calculations']=[{'calculation_id':'growth','operation':'cagr','input_rows':{'/start':'a','/end':'b','/years':'t'},'methodology':'two-year CAGR','non_numeric_input_review':'none','review':self.review}]
        r={'row_id':'cagr','security_id':'TEST','metric':'growth','unit':'ratio','basis':'GAAP','as_of':'2026-12-15','data_type':'CALCULATED','value':'0.1','formula':'cagr','input_row_ids':'a;b;t'}
        self.rows.append(r); self.proof['rows'].append({'row_id':'cagr','kind':'CALCULATED','reviewed_value':.1,'context':self.context(r),'calculation_id':'growth','output_pointer':'','review':self.review})
        self.g['dataset']='data.csv'; self.write_report('Growth 10.0%')
    def context(self,r):
        return {k:r.get(k,'') for k in ('security_id','metric','segment','period_start','period_end','period_type','unit','currency','accounting_standard','basis','scenario','as_of','publication_date')}
    def write_report(self,text):
        (self.p/'Numbers.md').write_text(text+' Synthetic test fixture')
        entry=next(x for x in self.bind['reports'] if x['path']=='Numbers.md');entry['numbers']=[{'start':m.start(),'end':m.end(),'literal':m.group(),'kind':'ROW','row_id':'cagr','display_scale':100,'decimal_places':1,'display_unit':'%'} for m in TOKEN.finditer(text)]
    def run_gate(self):
        fields=sorted(set().union(*(r.keys() for r in self.rows)))
        with (self.p/'data.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(self.rows)
        for name,value in [('proof.json',self.proof),('bindings.json',self.bind)]: (self.p/name).write_text(json.dumps(value))
        self.g['artifacts']={p.name:digest(p) for p in self.p.iterdir()}
        return validate_gate(self.g,self.p)
    def test_proof_then_consistency_positive(self): self.assertTrue(self.run_gate()['ok'],self.run_gate())
    def test_wrong_but_consistent(self):
        # All downstream values agree with each other; source contradicts 110.
        self.rows[0]['value']='110';self.proof['rows'][0]['reviewed_value']='110'
        self.g['calculations'][0]['inputs']['start']=110
        val=(121/110)**.5-1;self.g['calculations'][0]['reported_output']=val
        self.rows[-1]['value']=str(val);self.proof['rows'][-1]['reviewed_value']=val
        self.write_report(f'Growth {val*100:.1f}%')
        out=self.run_gate();self.assertFalse(out['ok']);self.assertEqual(out['consistency_status'],'NOT_RUN_PROOF_FAILED')
        self.assertTrue(any('source value mismatch' in e for e in out['errors']))
    def test_fabricated_excerpt(self):
        self.proof['sources'][0]['excerpt']='Sales 999';self.assertFalse(self.run_gate()['ok'])
    def test_source_context_changed(self):
        self.rows[0]['unit']='B';self.assertFalse(self.run_gate()['ok'])
    def test_input_unbound(self):
        del self.proof['calculations'][0]['input_rows']['/start'];self.assertFalse(self.run_gate()['ok'])
    def test_cagr_report_wrong_proof_correct(self):
        self.write_report('Growth 11.0%');out=self.run_gate();self.assertEqual(out['proof_status'],'PASSED_RECEIPT_CHECKS');self.assertFalse(out['ok']);self.assertTrue(any('displayed number mismatch' in e for e in out['errors']))
    def test_unbound_report_number(self):
        (self.p/'Business_Story.md').write_text(test_regression.STORY+' 99');self.assertFalse(self.run_gate()['ok'])
    def test_missing_claim_proof(self): self.proof['claims']=[];self.assertFalse(self.run_gate()['ok'])
    def test_missing_report_claim(self):
        for r in self.bind['reports']: r['claims']=[]
        self.assertFalse(self.run_gate()['ok'])
    def test_partial_source_literal(self):
        self.proof['rows'][0].update(literal='10',reviewed_value='10');self.rows[0]['value']='10';self.assertFalse(self.run_gate()['ok'])
    def test_forged_snapshot_path(self):
        self.proof['sources'][0]['original_artifact']='missing.pdf';self.assertFalse(self.run_gate()['ok'])
    def test_future_source(self):
        self.proof['sources'][0]['publication_date']='2027-01-01';self.assertFalse(self.run_gate()['ok'])

class DecisionProofTests(unittest.TestCase):
    def fixture(self):
        from validate_gate import run_checks
        x={'price':241.37,'fair_value':154.19,'base_fair_value_low':154.19,'exit_price':256.50,'dividends':7.46,'months':24}
        m={'status':'APPROVED','policy':'STRICT','horizon_months':[6,24],'minimum_mos':.3,'minimum_annualized_return':.15,'fair_value_reference':'conservative_base_range_lower_bound'}
        from valuation_engine import margin_of_safety,scenario_return,entry_price,required_return_entry
        checks=[{'id':'m','operation':'mos','inputs':{'price':x['price'],'fair_value':x['fair_value']},'reported_output':margin_of_safety(x['price'],x['fair_value'])},{'id':'r','operation':'scenario_return','inputs':{k:x[k] for k in ('price','exit_price','dividends','months')},'reported_output':scenario_return(x['price'],x['exit_price'],x['dividends'],x['months'])},{'id':'a','operation':'entry_price','inputs':{'fair_value':x['fair_value'],'mos':.3},'reported_output':entry_price(x['fair_value'],.3)},{'id':'b','operation':'required_return_entry','inputs':{'exit_price':x['exit_price'],'dividends':x['dividends'],'months':x['months'],'required_return':.15},'reported_output':required_return_entry(x['exit_price'],x['dividends'],x['months'],.15)}]
        g={'decision_inputs':x,'calculations':checks,'verdict':'WATCHLIST_WAIT_FOR_PRICE'}; d={'mos_calculation_id':'m','return_calculation_id':'r','mos_entry_calculation_id':'a','return_entry_calculation_id':'b','strict_price_ceiling':154.19*.7,'verdict':g['verdict'],'price_levels':[{'kind':'MONITOR_ONLY','value':190,'not_entry_reason':'does not pass MOS'}]}; results,errors=run_checks(checks);self.assertFalse(errors);return g,d,m,results
    def test_strict_ceiling(self):
        from validate_proof import verify_strict_decision
        self.assertAlmostEqual(verify_strict_decision(*self.fixture()),107.933)
    def test_monitoring_price_as_strict_rejected(self):
        from validate_proof import verify_strict_decision
        g,d,m,r=self.fixture();d['price_levels']=[{'kind':'STRICT_PRICE_CEILING','value':190}]
        with self.assertRaises(ValueError): verify_strict_decision(g,d,m,r)
    def test_decision_inputs_not_same_as_calcs(self):
        from validate_proof import verify_strict_decision
        g,d,m,r=self.fixture();g['decision_inputs']['exit_price']=300
        with self.assertRaises(ValueError): verify_strict_decision(g,d,m,r)
