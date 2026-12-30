"""Fast offline checks. No actual evidence may come from these fixtures."""
from rg_gate import *
def run():
    check(abs(cp(0,2000)-(1-.05**.0005))<1e-13)
    check(cp(4,2000)<.005<cp(5,2000))
    check(pivot()=='UNIFIED_METHOD_AND_WRAPPER')
    check(cp(4,2074)<.005<cp(5,2074) and cp(6,2376)<.005<cp(7,2376))
    check(not shape({'status':'FROZEN'}))
    q=dict(upper_pp=.004,upper_tess=.003,n_pp=2100,n_tess=2200,gain_pp=2,gain_tess=1,kappa=32,tau=.12,psnr=21)
    check(choose([dict(q,n_tess=1999)]) is None)
    check(choose([dict(q,upper_pp=.0051)]) is None)
    check(choose([q,dict(q,upper_pp=.1,psnr=22,tau=.04)])==dict(kappa=32,tau=.12,tau_visual=.04))
    a={d:{s:d+s for s in [1,2,3]} for d in range(4)}
    b={d:{s:r-1 for s,r in t.items()} for d,t in a.items()}
    check(paired(a,b)['lo']==1 and paired(a,b,True)['hi']==-1)
    check(obj(L/'final_freeze.json')['status'] in ['HOLD','FROZEN'])
    print('CPU fixtures passed for Clopper-Pearson, paired groups, threshold selection, pivot and sealed holdout')
if __name__=='__main__':run()
