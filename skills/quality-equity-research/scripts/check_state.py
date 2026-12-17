"""Detect stale active checkpoint references; never edits the user's approvals."""
import argparse,json
from pathlib import Path
from validate_gate import STAGES,digest,validate_gate

def check_state(state,root):
    root=Path(root).resolve(); active=state.get('current_gate_manifests',{}); invalid={}; manifests={}
    for stage in STAGES:
        if stage not in active: continue
        try:
            ref=active[stage]; p=(root/ref['path']).resolve()
            if not p.is_relative_to(root) or digest(p)!=ref['sha256']: raise ValueError('active hash mismatch')
            g=json.loads(p.read_text(encoding='utf-8')); manifests[stage]=g
            if g.get('stage')!=stage or g.get('security_id')!=state.get('security',{}).get('id'): raise ValueError('identity mismatch')
            errors=validate_gate(g,root)['errors']
            for upstream in STAGES[:STAGES.index(stage)]:
                if upstream in invalid or g.get('upstream',{}).get(upstream)!=active.get(upstream) or upstream not in active: errors.append(f'{upstream}: active upstream missing/changed/invalid')
            if errors: invalid[stage]=errors
        except (KeyError,OSError,ValueError,TypeError,AttributeError) as e: invalid[stage]=[str(e)]
    return {'ok':not invalid,'invalid_stages':invalid,'recommended_status':{k:'REVIEW_REQUIRED' for k in invalid},'scope':'active version checks; no state mutations'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('state');p.add_argument('--root',required=True);a=p.parse_args()
    try: out=check_state(json.loads(Path(a.state).read_text(encoding='utf-8')),a.root)
    except (ValueError,OSError,TypeError,KeyError) as e: out={'ok':False,'errors':[str(e)]}
    print(json.dumps(out,ensure_ascii=False,indent=2));raise SystemExit(int(not out['ok']))
