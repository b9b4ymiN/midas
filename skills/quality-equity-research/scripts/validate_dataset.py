"""Structural and lineage checks; does not authenticate source contents."""
import argparse,csv,json,math
from datetime import date,datetime
from pathlib import Path

MISSING={'NOT_DISCLOSED','NOT_RETRIEVED','UNVERIFIED','NOT_APPLICABLE'}
TYPES=MISSING|{'REPORTED','CALCULATED','GUIDANCE','CONSENSUS','ASSUMPTION','INFERENCE'}

def read_csv(path):
    with open(path,encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

def parse_date(s): return date.fromisoformat(s[:10])

def validate(rows,sources,as_of=None):
    errors=[]; ids={}; keys=set(); source_map={}
    for s in sources:
        sid=s.get('source_id')
        if not sid or sid in source_map: errors.append('missing/duplicate source id')
        source_map[sid]=s
    for r in rows:
        rid=r.get('row_id'); typ=r.get('data_type'); val=r.get('value','')
        if not rid or rid in ids: errors.append(f'{rid}: duplicate/missing row id')
        ids[rid]=r
        key=tuple(r.get(k) for k in ('security_id','metric','segment','period_start','period_end','period_type','basis','data_type','scenario','as_of','publication_date','supersedes_row_id'))
        if key in keys: errors.append(f'{rid}: duplicate observation key')
        keys.add(key)
        if typ not in TYPES: errors.append(f'{rid}: invalid data_type')
        if not all(r.get(k) for k in ('security_id','metric','unit','basis','as_of')): errors.append(f'{rid}: missing identity/unit/basis/as_of')
        if typ in MISSING:
            if val or not r.get('notes'): errors.append(f'{rid}: missing must be blank with reason')
        else:
            try:
                if not math.isfinite(float(val)): raise ValueError()
            except (ValueError,TypeError): errors.append(f'{rid}: missing/nonfinite value')
        cutoff=None
        try:
            cutoff=parse_date(as_of or r['as_of'])
            if r.get('publication_date') and parse_date(r['publication_date'])>cutoff: errors.append(f'{rid}: look-ahead publication')
            if r.get('period_start') and r.get('period_end') and parse_date(r['period_start'])>parse_date(r['period_end']): errors.append(f'{rid}: reversed period')
        except (ValueError,KeyError,TypeError): errors.append(f'{rid}: invalid date')
        if typ in {'REPORTED','GUIDANCE','CONSENSUS'}:
            s=source_map.get(r.get('source_id'),{})
            if not r.get('source_locator') or s.get('access_status') not in {'READ','PARTIAL'} or not s.get('url_or_accession') or not r.get('publication_date'): errors.append(f'{rid}: source/locator/date not traceable')
            if s.get('publication_date'):
                try:
                    if cutoff is None or parse_date(s['publication_date'])>cutoff: errors.append(f'{rid}: source look-ahead')
                except (ValueError,UnboundLocalError): errors.append(f'{rid}: invalid source date')
        if typ=='CALCULATED' and (not r.get('formula') or not r.get('input_row_ids')): errors.append(f'{rid}: missing calculation lineage')
    for rid,r in ids.items():
        links=[x for x in (r.get('input_row_ids') or '').split(';') if x]
        if r.get('supersedes_row_id'): links.append(r['supersedes_row_id'])
        for x in links:
            if x not in ids or x==rid: errors.append(f'{rid}: invalid lineage {x}')
    def walk(rid,path):
        if rid in path: return True
        r=ids.get(rid,{})
        return any(walk(x,path|{rid}) for x in (r.get('input_row_ids') or '').split(';') if x in ids)
    if any(walk(rid,set()) for rid in ids): errors.append('cyclic calculation lineage')
    return errors

def check_nonoverlap(periods):
    """Only for additive components of an aggregation; inclusive dates."""
    ordered=sorted((parse_date(a),parse_date(b)) for a,b in periods)
    if any(a>b for a,b in ordered): raise ValueError('reversed period')
    if any(a<=prev_b for (_,prev_b),(a,_) in zip(ordered,ordered[1:])): raise ValueError('overlapping additive periods')
    return True

def main():
    p=argparse.ArgumentParser(); p.add_argument('dataset'); p.add_argument('sources'); p.add_argument('--as-of'); a=p.parse_args()
    errors=validate(read_csv(a.dataset),read_csv(a.sources),a.as_of)
    print(json.dumps({'ok':not errors,'errors':errors,'scope':'structural only'},ensure_ascii=False,indent=2)); return int(bool(errors))
if __name__=='__main__': raise SystemExit(main())
