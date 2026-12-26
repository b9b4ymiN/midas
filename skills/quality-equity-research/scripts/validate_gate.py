"""Fail-closed checkpoint validator for cooperative agent runtimes, not an authorization server."""
import argparse, hashlib, json, math, posixpath, re, sys
from pathlib import Path
from validate_dataset import validate,read_csv,check_nonoverlap
import financial_engine as f
import valuation_engine as v
from validate_proof import validate_proof,validate_consistency
try:
    import midas_route as mr
except ImportError:
    sys.exit('validate_gate: scripts/midas_route.py is missing; copy it from another midas skill (check_routing.py RT6 lists them)')
try:
    import strengths_weaknesses as lists
except ImportError:
    sys.exit('validate_gate: scripts/strengths_weaknesses.py is missing; copy it from another midas skill (check_routing.py RT9 lists them)')

LINE='quality-equity-research'

STAGES=['P01','P02','P03','P04','P05']
REQUIRED={'P01':{'business_history','revenue_map','customer_economics'},'P02':{'moat_evidence','counterevidence','ai_substitution'},'P03':{'financial_reconciliation','incremental_return','cash_quality','capital_allocation','stress_path'},'P04':{'industry_evidence','integrated_forecast','expectation_gap','catalysts'},'P05':{'valuation_reproduction','valuation_reconciliation','mandate_check','scenario_returns','stock_grill'}}
STORY_REQUIRED={'plain_language','causal_depth','concrete_examples','numbers_in_context','counterevidence','scope_coverage'}
STORY_P01={'history_and_turning_points','product_customer_coverage','money_flow','future_and_failure_paths'}
CALCS={'mos':v.margin_of_safety,'upside':v.upside,'entry_price':v.entry_price,'wacc':v.wacc,'cagr':f.cagr,'roic':f.roic,'incremental_roic':f.incremental_roic,'fcf':f.free_cash_flow,'fcff':f.fcff,'ccc':f.ccc,'dcf':v.dcf,'terminal_fcff':v.terminal_fcff,'scenario_return':v.scenario_return,'required_return_entry':v.required_return_entry,'acquisition_bridge':f.acquisition_bridge,'eps_bridge':f.eps_bridge,'stress_path':f.stress_path,'operating_model':f.operating_model,'nonoverlap':check_nonoverlap,'residual_income':v.residual_income,'reverse_growth_dcf':v.reverse_growth_dcf}

def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def equal(a,b):
    if isinstance(a,bool) or isinstance(b,bool): return type(a)==type(b) and a==b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)): return math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-8)
    if isinstance(a,dict) and isinstance(b,dict): return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,list) and isinstance(b,list): return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b

# Text a reader cannot see would let filler in one language pass the language
# check on a document written in another. A reader document carries none.
_HIDE_TAG=re.compile(r"<[a-z][^>]*?\s(?:hidden|aria-hidden)(?=[\s=/>])",re.I)
_HIDE_STYLE=re.compile(r"display\s*:\s*none|visibility\s*:\s*(?:hidden|collapse)"
                       r"|opacity\s*:\s*0*(?:\.0+)?\s*(?:[;\"'}!]|$)"
                       r"|font-size\s*:\s*0*(?:\.0+)?(?:px|pt|em|rem|%)?\s*(?:[;\"'}!]|$)",re.I|re.M)
_MD_HIDE=re.compile(r"<!--|<style\b|<[a-z][^>]*?\sstyle\s*=",re.I)

def hidden_text_errors(text, html, where):
    """Markers of text kept out of the reader's view: the hidden and aria-hidden
    attributes, CSS that hides (display:none, visibility:hidden, opacity:0,
    font-size:0) and, in Markdown, comments, <style> and inline style."""
    found=[m.group(0).strip()[:40] for rx in ((_HIDE_TAG,_HIDE_STYLE) if html else (_HIDE_TAG,_MD_HIDE))
           for m in [rx.search(text)] if m]
    return [f"{where}: hides text from the reader ({found[0]!r}); a reader document carries no hidden text, "
            f"so its language can be checked as the reader sees it"] if found else []

def reader_language_errors(path, lang, where):
    """The repo-wide one-language rule (midas_route.py) on a reader document:
    Markdown by headings, HTML by <h1>-<h3> with its <html lang>."""
    text=Path(path).read_text(encoding='utf-8')
    if Path(path).suffix.lower() in {'.html','.htm'}:
        return (hidden_text_errors(text,True,where)+[f'{where}: {e}' for e in mr.html_lang_errors(text,lang)]
                +mr.language_errors(mr.html_sections(text),lang,where,markup=False))
    return hidden_text_errors(text,False,where)+mr.language_errors(mr.markdown_sections(text),lang,where)

def same_path(rel):
    """A manifest path compared as the file it names: ./route.json is route.json."""
    return posixpath.normpath(rel) if isinstance(rel,str) else rel

def route_check(g, valid_paths):
    """midas route.json: present, hashed, for this line. Returns (route or None, errors)."""
    rel=g.get('route')
    if not isinstance(rel,str) or rel not in valid_paths:
        return None,['missing hashed route (midas route.json: line, document language, the user\'s question)']
    route,errs=mr.load_route(valid_paths[rel])
    if route is not None and not errs: errs=mr.route_errors(route,[LINE])
    return (route if not errs else None),errs

def lists_check(g, valid_paths, lang):
    """P05 strengths, unproven numbers and weaknesses (references/strengths-weaknesses.md).
    Returns (safety points the unsized weaknesses add, errors, warnings). A manifest made
    before the field existed has no key and is warned about; the current template has it."""
    if 'strengths_weaknesses' not in g:
        return 0,[],['no strengths_weaknesses: made before V1.5, so its strengths were not tested against the worst scenario']
    rel=g['strengths_weaknesses']
    if not isinstance(rel,str) or rel not in valid_paths:
        return 0,['missing hashed strengths_weaknesses (V1.5: the lists of the final report)'],[]
    try: sw=json.loads(valid_paths[rel].read_text(encoding='utf-8-sig'))
    except (ValueError,OSError) as e: return 0,[f'{rel}: {e}'],[]
    day=str(g.get('as_of') or '')[:10]; errs,warns=lists.check(sw,day)
    if isinstance(sw,dict) and sw.get('as_of')!=day: errs.append(f"as_of {sw.get('as_of')} is not this gate's {day}")
    report=g.get('final_report')
    if not errs and lang and isinstance(report,str) and report in valid_paths:
        try: errs=lists.in_report(sw,valid_paths[report].read_text(encoding='utf-8'),lang)
        except (ValueError,OSError) as e: errs=[f'{report}: {e}']
    return (0 if errs else sw['handoff']['safety']['points']),errs,warns

def run_checks(checks):
    errors=[]; results=[]; seen=set()
    for c in checks:
        cid=c.get('id')
        try:
            if not cid or cid in seen: raise ValueError('missing/duplicate check ID')
            seen.add(cid)
            actual=CALCS[c['operation']](**c['inputs'])
            if not equal(actual,c['reported_output']): raise ValueError(f'output mismatch; actual={actual!r}')
            results.append({'id':cid,'operation':c['operation'],'actual':actual})
        except (KeyError,ValueError,TypeError,ArithmeticError) as e: errors.append(f'{cid}: {e}')
    return results,errors

def validate_gate(g, root):
    root=Path(root).resolve(); errors=[]; warnings=[]; extra_mos=0; stage=g.get('stage')
    def load(rel):
        p=(root/rel).resolve()
        if not p.is_relative_to(root) or not p.is_file(): raise ValueError(f'invalid/missing artifact {rel}')
        return p
    if stage not in STAGES: return {'ok':False,'errors':['invalid stage'],'downstream_allowed':False}
    for field,expected in [('execution_status','COMPLETE'),('evidence_status','VERIFIED'),('verification_status','VERIFIED')]:
        if g.get(field)!=expected: errors.append(f'{field} not {expected}')
    if g.get('analytical_outcome') not in {'PASS','CONDITIONAL_PASS'}: errors.append('outcome blocks normal advancement')
    if g.get('analytical_outcome')=='CONDITIONAL_PASS' and (not g.get('conditions') or not g.get('permitted_next_tasks')): errors.append('conditional scope missing')
    if stage in {'P03','P04','P05'} and g.get('analytical_outcome')=='CONDITIONAL_PASS': errors.append('material baseline/forecast/valuation not locked')
    if not g.get('security_id') or not g.get('as_of'): errors.append('missing security/as-of')
    auth=g.get('authorization',{})
    if auth.get('status') not in {'EXPLICIT','DELEGATED'} or not auth.get('decision_ref') or not auth.get('approved_by') or not auth.get('approved_at') or stage not in auth.get('stages',[]): errors.append('no scoped approval record')
    if any(x.get('severity') in {'CRITICAL','HIGH'} and x.get('status')!='RESOLVED' for x in g.get('findings',[])): errors.append('unresolved high/critical finding')
    artifacts=g.get('artifacts',{}); valid_paths={}
    for rel,sha in artifacts.items():
        try:
            p=load(rel)
            if digest(p)!=sha: raise ValueError(f'stale artifact {rel}')
            valid_paths[rel]=p
        except (ValueError,OSError) as e: errors.append(str(e))
    for field in ('narratives','numbers','verification_log','source_registry','claim_registry'):
        if g.get(field) not in valid_paths: errors.append(f'missing hashed {field}')
    story_path=g.get('business_story')
    if not isinstance(story_path,str) or story_path not in valid_paths:
        errors.append('missing hashed business_story (V1.2 reader review required)')
    else:
        try:
            if not valid_paths[story_path].read_text(encoding='utf-8').strip(): errors.append('empty business_story')
            if story_path in [g.get(k) for k in ('narratives','numbers','verification_log','source_registry','claim_registry','dataset')]: errors.append('business_story must be separate reader artifact')
        except (OSError,UnicodeError) as e: errors.append(f'business_story: {e}')
    review=g.get('story_review')
    if not isinstance(review,dict): review={}
    if review.get('mode') not in {'INDEPENDENT','SELF_REVIEW'} or not isinstance(review.get('reviewer'),str) or not review['reviewer'].strip(): errors.append('missing story reviewer/mode')
    story_checks=review.get('checks')
    if not isinstance(story_checks,dict): story_checks={}
    for key in sorted(STORY_REQUIRED | (STORY_P01 if stage=='P01' else set())):
        c=story_checks.get(key)
        if not isinstance(c,dict) or c.get('status')!='PASS' or not isinstance(c.get('locator'),str) or not c['locator'].strip(): errors.append(f'story review incomplete: {key}')
    route,route_errs=route_check(g,valid_paths); errors.extend(route_errs)
    if route is not None:
        lang=route['language']
        for field in ('business_story','final_report'):
            rel=g.get(field)
            if isinstance(rel,str) and rel in valid_paths:
                try: errors.extend('language: '+e for e in reader_language_errors(valid_paths[rel],lang,rel))
                except (OSError,UnicodeError) as e: errors.append(f'language: {rel}: {e}')
    if stage=='P05':
        extra_mos,list_errs,warnings=lists_check(g,valid_paths,route['language'] if route else None)
        errors.extend('lists: '+e for e in list_errs)
    evidence_start=len(errors)
    source_rows=[]; claims=[]; data=[]
    try:
        source_rows=read_csv(valid_paths[g['source_registry']]); claims=json.loads(valid_paths[g['claim_registry']].read_text(encoding='utf-8'))
        if not source_rows or not claims: errors.append('empty evidence')
        if g.get('dataset'):
            data=read_csv(valid_paths[g['dataset']]); errors.extend(validate(data,source_rows,g.get('as_of')))
        elif stage in {'P03','P04','P05'}: errors.append('missing dataset')
    except (KeyError,ValueError,OSError,TypeError) as e: errors.append(f'evidence load: {e}')
    source_ids={s.get('source_id') for s in source_rows if s.get('access_status') in {'READ','PARTIAL'} and s.get('url_or_accession')}; row_ids={r.get('row_id') for r in data}; claim_ids=set(); verified_claim_ids=set()
    if not isinstance(claims,list): errors.append('claim registry must be array'); claims=[]
    for c in claims:
        cid=c.get('claim_id')
        if not cid or cid in claim_ids: errors.append('missing/duplicate claim ID')
        claim_ids.add(cid)
        if c.get('material') and c.get('status')=='VERIFIED': verified_claim_ids.add(cid)
        if c.get('material'):
            if not all(c.get(k) for k in ('claim','type','confidence','counterevidence','falsification','economic_implication')): errors.append(f'{cid}: incomplete reasoning/evidence')
            if c.get('status')!='VERIFIED': errors.append(f'{cid}: material claim unresolved')
            links=c.get('evidence',[])
            if not links or any(x.get('source_id') not in source_ids or not x.get('locator') for x in links): errors.append(f'{cid}: missing source locator')
            if any(x not in row_ids for x in c.get('row_ids',[])): errors.append(f'{cid}: unknown metric row')
    criteria=g.get('criteria',{}); checks=g.get('calculations',[])
    results,calc_errors=run_checks(checks); errors+=calc_errors; calc_ids={r['id'] for r in results}
    proof_input_errors=errors[evidence_start:].copy()
    for key in REQUIRED[stage]:
        c=criteria.get(key,{})
        if c.get('status')=='NOT_APPLICABLE':
            if not c.get('rationale') or not c.get('alternative_claim_ids') or not set(c['alternative_claim_ids'])<=verified_claim_ids: errors.append(f'{key}: unsubstantiated N/A')
        elif c.get('status')!='PASS' or not c.get('claim_ids') or not set(c['claim_ids'])<=verified_claim_ids or not set(c.get('calculation_ids',[]))<=calc_ids: errors.append(f'{key}: criterion incomplete')
    if stage in {'P03','P04','P05'}:
        if not results or not data: errors.append('numerical verification or dataset unavailable')
        numeric_criteria={'P03':['financial_reconciliation','incremental_return','cash_quality','stress_path'],'P04':['integrated_forecast'],'P05':['valuation_reproduction','scenario_returns','mandate_check']}[stage]
        for key in numeric_criteria:
            criterion=criteria.get(key,{})
            if criterion.get('status')=='PASS' and not criterion.get('calculation_ids'): errors.append(f'{key}: missing computation link')
        if stage=='P05':
            operations={r['operation'] for r in results}
            if not {'mos','scenario_return'}<=operations: errors.append('missing MOS/return computations')
    if stage=='P05':
        if g.get('verdict') not in {'INVESTMENT_CANDIDATE','WATCHLIST_WAIT_FOR_PRICE','WATCHLIST_WAIT_FOR_EVIDENCE','WATCHLIST_WAIT_FOR_EVIDENCE_AND_PRICE','NO_OPPORTUNITY','REJECT'}: errors.append('missing/invalid investment verdict')
        try:
            m=json.loads(valid_paths[g['mandate']].read_text(encoding='utf-8'))
            if m.get('status')!='APPROVED' or not all(m.get(k) for k in ('approval_ref','approved_by','approved_at')): errors.append('mandate not approved')
            if g.get('verdict')=='INVESTMENT_CANDIDATE':
                x=g['decision_inputs'];
                if m.get('policy')!='STRICT': errors.append('alternate mandate policy requires separate verified implementation')
                if not m['horizon_months'][0]<=x['months']<=m['horizon_months'][1]: errors.append('outside approved horizon')
                if m.get('fair_value_reference')=='conservative_base_range_lower_bound' and not equal(x['fair_value'],x['base_fair_value_low']): errors.append('fair value reference mismatch')
                mos=v.margin_of_safety(x['price'],x['fair_value']); ret=v.scenario_return(x['price'],x['exit_price'],x['dividends'],x['months'])['annualized_return']
                if mos<m['minimum_mos'] or ret<m['minimum_annualized_return']: errors.append('investment mandate threshold failed')
                elif mos<m['minimum_mos']+extra_mos/100-1e-9: errors.append(f"MOS {mos:.1%} is below the mandate's {m['minimum_mos']:.0%} plus {extra_mos:g} points for the weaknesses that could not be sized")
                if any(g.get('investment_tests',{}).get(k)!='PASS' for k in m['mandatory_tests']): errors.append('investment test failed')
        except (KeyError,ValueError,OSError,TypeError) as e: errors.append(f'mandate: {e}')
    # Source and calculation proof must pass before report consistency is evaluated.
    proof=validate_proof(g,valid_paths,source_rows,claims,data,results)
    if proof_input_errors:
        proof['ok']=False
        proof['errors'].extend('invalid proof prerequisite: '+e for e in proof_input_errors)
    errors.extend('proof: '+e for e in proof['errors'])
    consistency=validate_consistency(g,valid_paths,proof,claims,results,extra_mos)
    errors.extend('consistency: '+e for e in consistency['errors'])
    if not consistency['ok']: errors.append('report consistency not passed: '+consistency['status'])
    # Every previous checkpoint must be listed and revalidated against current artifacts.
    for upstream in STAGES[:STAGES.index(stage)]:
        try:
            ref=g['upstream'][upstream]; p=load(ref['path'])
            if digest(p)!=ref['sha256']: raise ValueError('stale upstream manifest')
            prior=json.loads(p.read_text(encoding='utf-8'))
            if prior.get('stage')!=upstream or prior.get('security_id')!=g.get('security_id'): raise ValueError('upstream identity mismatch')
            if same_path(prior.get('route'))!=same_path(g.get('route')) or prior.get('artifacts',{}).get(prior.get('route'))!=artifacts.get(g.get('route')): raise ValueError('upstream route differs; one run, one route.json')
            result=validate_gate(prior,root)
            if not result['ok']: raise ValueError('upstream not verified: '+'; '.join(result['errors']))
            if prior.get('analytical_outcome')=='CONDITIONAL_PASS' and stage not in prior.get('permitted_next_tasks',[]): raise ValueError('outside conditional scope')
        except (KeyError,ValueError,OSError,TypeError) as e: errors.append(f'{upstream}: {e}')
    return {'ok':not errors,'errors':errors,'warnings':warnings,'calculation_results':results,'downstream_allowed':not errors and stage!='P05','proof_status':'PASSED_RECEIPT_CHECKS' if proof['ok'] else 'FAILED','consistency_status':consistency['status'] if not consistency['ok'] else 'PASSED','scope':'receipt integrity, arithmetic and report numeric bindings; source authenticity, semantic support, exclusions and approval require review'}

def main():
    p=argparse.ArgumentParser(); p.add_argument('manifest'); p.add_argument('--root',required=True); a=p.parse_args()
    if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf-8',errors='replace')
    try: out=validate_gate(json.loads(Path(a.manifest).read_text(encoding='utf-8')),a.root)
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as e: out={'ok':False,'errors':[str(e)],'downstream_allowed':False}
    print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)); return int(not out['ok'])
if __name__=='__main__': raise SystemExit(main())
