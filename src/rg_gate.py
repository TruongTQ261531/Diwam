"""Gate evidence. Failure or missing evidence never advances the confirmatory state."""
from rg_base import *
from rg_read import quality
from rg_split import audit
from scipy.stats import beta
import numpy as np
def cp(fail,n):
    check(0<=fail<=n and n>0)
    return 1. if fail==n else float(beta.ppf(.95,fail+1,n-fail))
def paired(a,b,is_error=False):
    # input maps index a source group, then shared seed ID
    check(a.keys()==b.keys() and len(a)>1)
    seeds=set(next(iter(a.values())))
    check(all(set(q)==seeds for p in (a,b) for q in p.values()))
    delta=np.array([np.mean([a[d][s]-b[d][s] for s in sorted(seeds)]) for d in sorted(a)])*(-1 if is_error else 1)
    check(np.all(np.isfinite(delta)))
    rng=np.random.default_rng(SEEDS[0]);n=len(delta)
    dist=np.concatenate([rng.choice(delta,(500,n)).mean(axis=1) for _ in range(20)])
    lo,hi=np.quantile(dist,[.025,.975])
    return dict(n=n,seeds=len(seeds),mean=float(delta.mean()),lo=float(lo),hi=float(hi),wins=int(sum(delta>0)),ties=int(sum(delta==0)),losses=int(sum(delta<0)))
def clean():
    q={};protocol=obj(L/'protocol_v2.json')['clean_gate'];ok=True
    for key in ['PP','Tess']:
        raw=read(T/f'clean_{key}.csv')
        check(len(raw)==2400 and {(r['doc'],int(r['slot'])) for r in raw}=={(f'VAL-{i:03}',j) for i in range(120) for j in range(20)})
        q[key]=quality(raw)
        ok&=all(1-q[key][lang]['CER']>=protocol['min_character_accuracy_each_language'] for lang in ['EN','ZH'])
        ok&=q[key]['all']['exact']>=protocol['min_exact_each_reader']
    lock(L/'readers.json',dict(pass_clean=ok,values=q,protocol=sha(L/'protocol_v2.json'),synth=sha(L/'synthetic.json')))
    return ok
def gate1():
    ok=clean();split=obj(L/'split_lock_v2.json')
    pairs=read(G/'verified.csv')
    check(len(pairs)==1701 and sum(int(r['existing']) for r in pairs)==128)
    check(sha(G/'verified.csv')==split['verified'] and sha(L/'edges_v2.csv')==split['links'] and sha(L/'group_manifest_v2.csv')==split['groups'])
    audit(read(L/'group_manifest_v2.csv'),read(L/'edges_v2.csv'))
    held=not (ok and split['detected_cross_edges']==0)
    lock(L/'gate1.json',dict(status='HOLD' if held else 'PASS',eligible_scope='DocHighlight TRAIN internal and synthetic VAL only',
                             readers=sha(L/'readers.json'),split=sha(L/'split_lock_v2.json'),protocol=sha(L/'protocol_v2.json')))
    print('Gate 1',obj(L/'gate1.json')['status'])
    return not held
def require1():
    f=obj(L/'gate1.json')
    check(f['status']=='PASS' and f['readers']==sha(L/'readers.json') and f['split']==sha(L/'split_lock_v2.json') and f['protocol']==sha(L/'protocol_v2.json'))
def choose(grid):
    available=[q for q in grid if min(q['n_pp'],q['n_tess'])>=2000 and max(q['upper_pp'],q['upper_tess'])<=.005]
    if not available:return None
    safe=max(available,key=lambda q:(min(q['gain_pp'],q['gain_tess']),q['psnr'],-q['tau']))
    visual=max([r for r in grid if r['kappa']==safe['kappa']],key=lambda q:q['psnr'])
    return dict(kappa=safe['kappa'],tau=safe['tau'],tau_visual=visual['tau'])
def pivot(*args):
    return 'UNIFIED_METHOD_AND_WRAPPER'
def shape(f):
    from rg21_config import DATA,METHODS,BASES,PLAN
    if not (f.get('status')=='FROZEN' and f.get('datasets')==DATA and f.get('seeds')==SEEDS
            and f.get('methods')==METHODS and f.get('protocol')==sha(PLAN)
            and set(f.get('points',{}))==set(BASES) and f.get('decision')==pivot()):return False
    exp={p.format(s=s) for s in SEEDS for p in ['fit/R4_{s}/model.pt','fit/R6_{s}/coefficients.npz',
         'lean/fit/{s}/refiner.npz','lean/naf/{s}/model.pt']}
    return set(f.get('hashes',{}))==exp and all(len(h)==64 for h in f['hashes'].values())
def freeze_ready():
    from rg21_config import verify
    p=L/'final_freeze.json'
    if not p.is_file() or not shape(obj(p)):return False
    require1();verify()
    check(obj(L/'pivot_decision.json')['decision']==pivot())
    from rg21_freeze import evidence
    f=obj(p)
    return f==evidence() and all(sha(V/k)==v for k,v in f['hashes'].items())
if __name__=='__main__':
    if sys.argv[1]=='readers':print(clean())
    elif sys.argv[1]=='gate1':sys.exit(0 if gate1() else 3)
