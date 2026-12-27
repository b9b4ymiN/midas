"""Evidence receipt and report consistency checks. Not an authenticity oracle."""
import json, math, re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date

SOURCE_TYPES={'REPORTED','GUIDANCE','CONSENSUS'}
MISSING={'NOT_DISCLOSED','NOT_RETRIEVED','NOT_APPLICABLE','UNVERIFIED'}
TOKEN=re.compile(r'[-+−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?')

def number(value):
    if isinstance(value,bool): raise ValueError('boolean is not numeric')
    d=Decimal(str(value).replace(',','').replace('−','-'))
    if not d.is_finite(): raise ValueError('nonfinite number')
    return d

def match(a,b):
    return math.isclose(float(number(a)),float(number(b)),rel_tol=1e-9,abs_tol=1e-10)

def pointer(obj,path):
    if not isinstance(path,str) or (path and not path.startswith('/')): raise ValueError('invalid JSON pointer')
    for k in path.split('/')[1:]:
        k=k.replace('~1','/').replace('~0','~')
        if isinstance(obj,list):
            if not k.isdigit(): raise ValueError('invalid list index')
            obj=obj[int(k)]
        else: obj=obj[k]
    return obj

def leaves(obj,path=''):
    if isinstance(obj,dict):
        for k,v in obj.items(): yield from leaves(v,path+'/'+str(k).replace('~','~0').replace('/','~1'))
    elif isinstance(obj,list):
        for i,v in enumerate(obj): yield from leaves(v,path+'/'+str(i))
    elif isinstance(obj,(int,float)) and not isinstance(obj,bool): yield path,obj

def index(items,key):
    if not isinstance(items,list): raise ValueError(f'{key} registry must be array')
    result={}
    for item in items:
        k=item[key]
        if not k or k in result: raise ValueError(f'missing/duplicate {key}: {k}')
        result[k]=item
    return result

def review(r):
    if (not isinstance(r,dict) or r.get('status')!='PASS' or r.get('mode') not in {'INDEPENDENT','SELF_REVIEW'}
            or not all(isinstance(r.get(k),str) and r[k].strip() for k in ('reviewer','notes'))):
        raise ValueError('missing review receipt')

def validate_proof(g, paths, sources, claims, data, results):
    errors=[]; values={}; receipts={}; check_refs={}
    def guard(label,fn):
        try: return fn()
        except (ValueError,TypeError,KeyError,IndexError,OSError,AttributeError,ArithmeticError) as e: errors.append(f'{label}: {e}'); return None
    def read(field):
        p=g[field]
        return json.loads(paths[p].read_text(encoding='utf-8'))
    proof=guard('proof registry',lambda:read('proof_registry'))
    if not isinstance(proof,dict): return {'ok':False,'errors':errors or ['invalid proof registry'],'values':{},'receipts':{}}
    if proof.get('security_id')!=g.get('security_id') or proof.get('as_of')!=g.get('as_of'): errors.append('proof scope mismatch')
    src={s['source_id']:s for s in sources}; rows={r['row_id']:r for r in data}
    snippets=guard('source receipts',lambda:index(proof['sources'],'proof_id')) or {}
    row_proofs=guard('row proofs',lambda:index(proof['rows'],'row_id')) or {}
    claim_proofs=guard('claim proofs',lambda:index(proof['claims'],'claim_id')) or {}
    bindings=guard('calculation proofs',lambda:index(proof['calculations'],'calculation_id')) or {}
    actual={r['id']:r['actual'] for r in results}; checks={c['id']:c for c in g.get('calculations',[])}
    def source(p):
        s=src[p['source_id']]
        if s.get('access_status') not in {'READ','PARTIAL'} or not s.get('url_or_accession'): raise ValueError('source not accessed')
        for k in ('issuer','publication_date','url_or_accession'):
            if not s.get(k) or p.get(k)!=s[k]: raise ValueError(f'source {k} mismatch')
        if date.fromisoformat(p['publication_date'][:10])>date.fromisoformat(g['as_of'][:10]): raise ValueError('source look-ahead')
        if not p.get('locator') or not p.get('retrieval_method') or not p.get('extraction_method'): raise ValueError('missing locator/retrieval/extraction method')
        if not paths[p['original_artifact']].stat().st_size: raise ValueError('empty original source capture')
        if s.get('retrieved_at') and p.get('retrieved_at')!=s['retrieved_at']: raise ValueError('retrieval timestamp mismatch')
        text=paths[p['snapshot']].read_text(encoding='utf-8')
        excerpt=p['excerpt']
        if not isinstance(excerpt,str) or not excerpt.strip() or excerpt not in text: raise ValueError('excerpt absent from hashed snapshot')
        review(p['review'])
        receipts[p['proof_id']]=p
    for key,p in snippets.items(): guard('source '+key,lambda p=p:source(p))
    def row_base(r,p):
        if p.get('kind')!=r['data_type']: raise ValueError('data type mismatch')
        if not match(p['reviewed_value'],r['value']): raise ValueError('reviewed value mismatch')
        review(p['review'])
        # Lock semantics as well as value to the reviewed row.
        fields=('security_id','metric','segment','period_start','period_end','period_type','unit','currency','accounting_standard','basis','scenario','as_of','publication_date')
        if p.get('context')!={k:r.get(k,'') for k in fields}: raise ValueError('row context mismatch')
        if r['data_type'] in SOURCE_TYPES:
            s=receipts[p['proof_id']]
            if s['source_id']!=r['source_id'] or s['locator']!=r['source_locator'] or s['publication_date']!=r['publication_date']: raise ValueError('row/source locator or vintage mismatch')
            literal=p['literal']; start=p['excerpt_offset']; excerpt=s['excerpt']
            if type(start)!=int or start<0 or excerpt[start:start+len(literal)]!=literal or (start,start+len(literal),literal) not in {(m.start(),m.end(),m.group()) for m in TOKEN.finditer(excerpt)}: raise ValueError('numeric literal absent from source excerpt')
            scale=number(p.get('scale',1)); sign=number(p.get('sign',1))
            if scale<=0 or sign not in (-1,1) or not p.get('normalization_reason'): raise ValueError('invalid normalization')
            if number(literal)*scale*sign!=number(r['value']): raise ValueError('source value mismatch')
        elif r['data_type'] in {'ASSUMPTION','INFERENCE'}:
            if not p.get('rationale') or not p.get('uncertainty'): raise ValueError('unjustified assumption/inference')
            if not p.get('proof_ids') or any(x not in receipts for x in p['proof_ids']): raise ValueError('assumption/inference has no evidence basis')
        elif r['data_type']!='CALCULATED': raise ValueError('unsupported proof type')
    for rid,r in rows.items():
        if r['data_type'] in MISSING: continue
        guard('row '+rid,lambda r=r,rid=rid:row_base(r,row_proofs[rid]))
    # Validate ALL numeric input leaves against canonical rows; no pasted free numbers.
    def bind(cid,c):
        p=bindings[cid]; review(p['review'])
        if p.get('operation')!=c['operation'] or cid not in actual: raise ValueError('unverified calculation')
        refs=p['input_rows']; needed=dict(leaves(c['inputs']))
        if set(refs)!=set(needed): raise ValueError('numeric input coverage mismatch')
        for key,expected in needed.items():
            rid=refs[key]; r=rows[rid]
            if r['data_type'] in MISSING or rid not in row_proofs or not match(expected,r['value']): raise ValueError(f'input {key} not tied to canonical row')
        if not p.get('methodology') or not p.get('non_numeric_input_review'): raise ValueError('missing methodology/semantic input review')
        check_refs[cid]=set(refs.values())
    for cid,c in checks.items(): guard('calculation '+cid,lambda cid=cid,c=c:bind(cid,c))
    # Derived row outputs must be reproduced from their declared input rows, no circular proof.
    def derived(rid,r):
        p=row_proofs[rid]; cid=p['calculation_id']; refs=check_refs[cid]
        expected=set(filter(None,r.get('input_row_ids','').split(';')))
        if refs!=expected or rid in refs: raise ValueError('calculation lineage mismatch')
        if not match(pointer(actual[cid],p['output_pointer']),r['value']): raise ValueError('derived row value mismatch')
    for rid,r in rows.items():
        if r['data_type']=='CALCULATED': guard('derived '+rid,lambda rid=rid,r=r:derived(rid,r))
        if r['data_type'] not in MISSING: values[rid]=r['value']
    # All material claims: factual support vs reasoned inference/forecast. No forecast is proven true.
    def claim(c):
        p=claim_proofs[c['claim_id']]; review(p['review'])
        if p.get('claim_text')!=c['claim'] or p.get('claim_type')!=c['type']: raise ValueError('claim identity/type mismatch')
        if p.get('conclusion_class') not in {'FACT','CALCULATION','INFERENCE','FORECAST','ASSUMPTION','GUIDANCE','CONSENSUS'}: raise ValueError('invalid conclusion class')
        if str(c['type']).upper() in {'INFERENCE','FORECAST','ASSUMPTION','GUIDANCE','CONSENSUS'} and p['conclusion_class']!=str(c['type']).upper(): raise ValueError('epistemic classification mismatch')
        ids=p['proof_ids']; links={(receipts[x]['source_id'],receipts[x]['locator']) for x in ids}
        if not ids or not {(x['source_id'],x['locator']) for x in c['evidence']}<=links: raise ValueError('claim source coverage mismatch')
        if not p.get('support_explanation') or not p.get('counterevidence_review') or not p.get('limitations'): raise ValueError('missing semantic proof/review')
        if any(rid not in values for rid in c.get('row_ids',[])): raise ValueError('unproven claim row')
    for c in claims:
        if c.get('material'): guard('claim '+c['claim_id'],lambda c=c:claim(c))
    if not receipts: errors.append('no source proof receipts')
    return {'ok':not errors,'errors':errors,'values':values,'receipts':receipts}

def verify_strict_decision(g, decision, mandate, results):
    """Check price-policy arithmetic on proof-linked calculations for every verdict."""
    if mandate.get('policy')!='STRICT':
        raise ValueError('automated decision consistency currently supports approved STRICT policy only')
    if mandate.get('status')!='APPROVED': raise ValueError('mandate not approved')
    x=g['decision_inputs']; checks={c['id']:c for c in g['calculations']}; actual={r['id']:r['actual'] for r in results}
    if not mandate['horizon_months'][0]<=x['months']<=mandate['horizon_months'][1]: raise ValueError('decision horizon mismatch')
    if mandate.get('fair_value_reference')=='conservative_base_range_lower_bound' and not match(x['fair_value'],x['base_fair_value_low']): raise ValueError('decision fair value reference mismatch')
    def checked(key,operation,expected,output=''):
        cid=decision[key]; c=checks[cid]
        if c['operation']!=operation or set(c['inputs'])!=set(expected) or not all(match(c['inputs'][k],v) for k,v in expected.items()): raise ValueError(f'decision {key} inputs mismatch')
        return pointer(actual[cid],output)
    mos=checked('mos_calculation_id','mos',{'price':x['price'],'fair_value':x['fair_value']})
    ret=checked('return_calculation_id','scenario_return',{'price':x['price'],'exit_price':x['exit_price'],'dividends':x['dividends'],'months':x['months']},'/annualized_return')
    a=checked('mos_entry_calculation_id','entry_price',{'fair_value':x['fair_value'],'mos':mandate['minimum_mos']})
    b=checked('return_entry_calculation_id','required_return_entry',{'exit_price':x['exit_price'],'dividends':x['dividends'],'months':x['months'],'required_return':mandate['minimum_annualized_return']})
    cap=min(a,b)
    if not match(decision['strict_price_ceiling'],cap): raise ValueError('strict price ceiling mismatch')
    if decision.get('verdict')!=g.get('verdict'): raise ValueError('decision verdict mismatch')
    if g.get('verdict')=='INVESTMENT_CANDIDATE' and (mos<mandate['minimum_mos'] or ret<mandate['minimum_annualized_return']): raise ValueError('decision mandate failure')
    for item in decision.get('price_levels',[]):
        if item['kind'] not in {'MONITOR_ONLY','MOS_ONLY','RETURN_ONLY','STRICT_PRICE_CEILING'}: raise ValueError('ambiguous price level label')
        if item['kind']=='STRICT_PRICE_CEILING' and not match(item['value'],cap): raise ValueError('noncompliant strict price ceiling')
        if item['kind']=='MOS_ONLY' and not match(item['value'],a): raise ValueError('MOS-only price mismatch')
        if item['kind']=='RETURN_ONLY' and not match(item['value'],b): raise ValueError('return-only price mismatch')
        if item['kind']=='MONITOR_ONLY' and not item.get('not_entry_reason'): raise ValueError('monitoring level not distinguished from entry')
    return cap

def validate_consistency(g,paths,proof,claims,results,extra_mos=0):
    """extra_mos: points the P05 lists add to the mandate's MOS for weaknesses nobody could size."""
    if not proof['ok']: return {'ok':False,'status':'NOT_RUN_PROOF_FAILED','errors':[]}
    errors=[]
    try:
        report=json.loads(paths[g['report_bindings']].read_text(encoding='utf-8'))
        review(report['review'])
        if not report.get('material_claim_coverage_review') or not report.get('decision_consistency_review'): raise ValueError('missing report coverage/decision review')
        files=index(report['reports'],'path'); required={g[k] for k in ('business_story','narratives','numbers')}
        if g.get('stage')=='P05' and not g.get('final_report'): raise ValueError('P05 final_report required')
        if g.get('final_report'): required.add(g['final_report'])
        if set(files)!=required: raise ValueError('report file coverage mismatch')
        actual={r['id']:r['actual'] for r in results}; known={c['claim_id']:c for c in claims if c.get('material')}; linked=set()
        for path,item in files.items():
            text=paths[path].read_text(encoding='utf-8'); tokens={(m.start(),m.end()):m.group() for m in TOKEN.finditer(text)}; seen=set()
            for entry in item['numbers']:
                key=(entry['start'],entry['end'])
                if key in seen or tokens.get(key)!=entry['literal']: raise ValueError(f'{path}: invalid/duplicate number span {key}')
                seen.add(key)
                if entry.get('kind')=='EXEMPT':
                    if entry.get('category') not in {'DATE','IDENTIFIER','SECTION','ILLUSTRATION'} or not entry.get('reason'): raise ValueError('invalid numeric exemption')
                    continue
                if entry.get('kind')=='ROW': val=proof['values'][entry['row_id']]
                elif entry.get('kind')=='CALCULATION': val=pointer(actual[entry['calculation_id']],entry['output_pointer'])
                else: raise ValueError('unknown numeric binding')
                scale=number(entry['display_scale']); places=entry['decimal_places']
                if scale<=0 or type(places)!=int or not 0<=places<=12 or not entry.get('display_unit'): raise ValueError('invalid display normalization')
                sign=number(entry.get('display_sign',1))
                if sign not in (-1,1) or (sign==-1 and not (key[0]>0 and text[key[0]-1]=='(' and text[key[1]:key[1]+1]==')')): raise ValueError('invalid accounting sign display')
                if (number(val)*scale*sign).quantize(Decimal(1).scaleb(-places),rounding=ROUND_HALF_UP)!=number(entry['literal']): raise ValueError(f'{path}: displayed number mismatch {entry["literal"]}')
            if set(tokens)!=seen: raise ValueError(f'{path}: unbound numeric spans {sorted(set(tokens)-seen)[:10]}')
            for entry in item['claims']:
                if entry['claim_id'] not in known or not entry['excerpt'].strip() or entry['excerpt'] not in text: raise ValueError(f'{path}: invalid claim binding')
                linked.add(entry['claim_id'])
        if linked!=set(known): raise ValueError('material claims not mapped to final reports')
        if g['stage']=='P05':
            mandate=json.loads(paths[g['mandate']].read_text(encoding='utf-8'))
            if extra_mos: mandate=dict(mandate,minimum_mos=mandate['minimum_mos']+extra_mos/100)
            verify_strict_decision(g,report['decision'],mandate,results)
    except (ValueError,TypeError,KeyError,IndexError,OSError,AttributeError,ArithmeticError) as e: errors.append(str(e))
    return {'ok':not errors,'status':'CHECKED','errors':errors}
