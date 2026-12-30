"""Negative-control, portable kit and offline statistical tests. Does not materialize holdout content."""
from rg21_config import *
from rg_gate import cp,shape,paired
from rg21_stats import ratio_ci
import numpy as np
def fixtures():
    hp={p.format(s=s):'a'*64 for s in SEEDS for p in ('fit/R4_{s}/model.pt','fit/R6_{s}/coefficients.npz','lean/fit/{s}/refiner.npz','lean/naf/{s}/model.pt')}
    f=dict(status='FROZEN',seeds=SEEDS,methods=METHODS,datasets=DATA,protocol=sha(PLAN),decision=verify()['decision'],
           points={b:'fixture' for b in BASES},hashes=hp)
    check(shape(f))
    for case in [dict(seeds=SEEDS[:-1]),dict(hashes={}),dict(status='HOLD'),dict(points={}),dict(methods=METHODS[:-1]),dict(datasets=DATA[:1]),dict(protocol='bad')]:
        check(not shape(dict(f,**case)))
    check(np.allclose(ratio_ci([2,4,6],[10,20,30]),[.2]*3))
    check(cp(4,2074)<=.005<cp(5,2074) and cp(6,2376)<=.005<cp(7,2376))
    try:paired({'page':{1:0}},{'other':{1:0}})
    except ValueError:pass
    else:raise AssertionError('unpaired groups accepted')
    print('Passed completeness, grouping, bootstrap and clean-loss boundary fixtures.')
def private():
    from rg21_eval import load,variants
    import rg21_windows as win
    from rg_synth import val,render,balanced
    from rg21_score import pixels
    win.unpack()
    for s in SEEDS:load(s)
    pages=list(val())
    check(len(pages)==120)
    roster=obj(L/'synthetic_v2_1.json')['rosters']['VAL']
    for i,page in enumerate(pages):
        y=render(page)
        check(sha(y.tobytes())==pixels()[i,0])
        if i in (0,1,59,119):
            for lev in range(1,6):check(sha(balanced(y,roster[i],lev).tobytes())==pixels()[i,lev])
    for s in SEEDS:
        q=dict(variants(y,['M4','M5_32_-1','R6Combined','R6Combined+M5_32_-1','CLAHE','CLAHE+M5_64_-1'],s))
        for a,b in [('M4','M5_32_-1'),('R6Combined','R6Combined+M5_32_-1'),('CLAHE','CLAHE+M5_64_-1')]:check(np.array_equal(q[a],q[b]))
    print('Isolated author kit, 9 weight files, 120 clean VAL render hashes, 20 degraded VAL hashes and identity-gate fixtures passed.')
if __name__=='__main__':
    fixtures()
    if sys.argv[1:]==['--kit']:private()
