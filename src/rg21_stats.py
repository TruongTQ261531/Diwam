"""Numeric-only summaries. Positive reductions always favor the restored page."""
import numpy as np
from collections import defaultdict
from rg21_config import *
from rg_gate import cp
from functools import lru_cache
@lru_cache(None)
def draws(n):
    g=np.random.default_rng(SEEDS[0])
    return g.multinomial(n,np.ones(n)/n,size=10000).astype(float)
def ratio_ci(num,den):
    x,y=np.asarray(num,float),np.asarray(den,float)
    check(x.shape==y.shape and len(x)>1 and min(y)>=0 and sum(y)>0)
    a=draws(len(x));u=a@y;check(min(u)>0)
    return [float(x.sum()/y.sum()),*map(float,np.quantile((a@x)/u,[.025,.975]))]
def row(reader,level,page,arm,seed,before,after):
    # Per-page sufficient statistics for the prespecified micro-averages.
    base=np.asarray(before,dtype=int);y=np.asarray(after,dtype=int)
    check(base.shape==(20,6) and y.shape==(20,4))
    return dict(reader=reader,level=level,page=page,arm=arm,seed=seed,
        chars=base[:,4].sum(),words=base[:,5].sum(),cells=20,
        input_edits=base[:,0].sum(),input_we=base[:,1].sum(),input_blank=base[:,2].sum(),
        edits=y[:,0].sum(),we=y[:,1].sum(),blank=y[:,2].sum(),
        initial=base[:,3].sum(),lost=(base[:,3]*(1-y[:,3])).sum(),regained=((1-base[:,3])*y[:,3]).sum(),
        edits_en=y[::2,0].sum(),edits_zh=y[1::2,0].sum(),chars_en=base[::2,4].sum(),chars_zh=base[1::2,4].sum())
def summary(rs,key,n=120,balanced=True):
    pages={int(r['page']) for r in rs};check(len(pages)==len(rs) and pages<=set(range(n)))
    complete=len(pages)==n
    total=lambda k:sum(int(q[k]) for q in rs)
    r=dict(pages=len(rs),fields=20*len(rs),complete=complete,lost='',eligible='',cp95='',cp95_best_possible='',status='PENDING')
    for name in ('CER','WER_EN','empty'):
        for k in ('gain','lo','hi'):r[name+'_'+k]=''
    if rs and int(rs[0]['level'])==0:
        init=total('initial');lost=total('lost')
        eligible=(2074 if key=='PP' else 2376) if n==120 else init
        if complete:check(init==eligible)
        upper=cp(lost,eligible)
        r.update(lost=lost,eligible=init,cp95_best_possible=upper if n==120 or complete else '',cp95=upper if complete else '')
        if upper>.005 and (n==120 or complete):r['status']='FAIL'
        elif complete:r['status']='PASS' if init>=2000 else 'INSUFFICIENT'
    elif complete:r['status']='MEASURED'
    if complete:
        roster=obj(L/'synthetic_v2_1.json')['rosters']['VAL' if n==120 else 'TEST'] if balanced else None
        for name,num,den in [('CER','edits','chars'),('WER_EN','we','words'),('empty','blank','cells')]:
            blocks=defaultdict(lambda:np.zeros(2))
            for z in rs:
                i=int(z['page']);j=roster[i]['pair'] if balanced else i
                blocks[j]+=[int(z['input_'+num])-int(z[num]),int(z[den])]
            values=ratio_ci(*np.array([blocks[k] for k in sorted(blocks)]).T)
            for k,v in zip(('gain','lo','hi'),values):r[name+'_'+k]=v
    return r
def diagnosis():
    from rg21_diag import HOME,ARMS,LEVELS
    raw=[];result=[]
    for lev in LEVELS:
        refs=defaultdict(list)
        for v in read(T/f'exact_Input_{SEEDS[0]}_{lev}.csv'):
            refs[v['reader'],int(v['doc'].split('-')[1])].append(v)
        for key in ['PP','Tess']:
            for a in ARMS:
                records=[]
                for i in range(120):
                    f=HOME/key/f'{lev}_{i}'/(a+'.json')
                    prior=V/'exact'/f'{a}_{SEEDS[0]}'/f'{lev}_{i}.json'
                    if a!='Input' and not (f.exists() or prior.exists()):continue
                    before=[[int(z[k]) for k in ('edits','we','blank','exact','chars','words')] for z in sorted(refs[key,i],key=lambda v:int(v['slot']))]
                    if a=='Input':out=[r[:4] for r in before]
                    elif f.exists():out=obj(f)
                    else:
                        held=sorted([r for r in obj(prior) if r['reader']==key],key=lambda r:int(r['slot']))
                        check(len(held)==20)
                        out=[[int(z[k]) for k in ('edits','we','blank','exact')] for z in held]
                    records.append(row(key,lev,i,a,SEEDS[0],before,out))
                raw+=records
                result.append(dict(arm=a,reader=key,level=lev,**summary(records,key,balanced=False)))
    save(T/'diagnostic_pages.csv',raw);save(T/'pareto_val_diagnostic.csv',result)
    note=['# v2.0 OCR diagnostic on the original VAL layout','',
       'This is a diagnostic of the original, asymmetric input. It cannot calibrate v2.1.',
       'The CP95 column is one-sided and appears only for complete L0. With incomplete coverage, the best possible final upper bound assumes zero additional losses. It can reject, never certify. Limits are 4/2074 (PP) and 6/2376 (Tess).',
       'Positive gains equal Input minus output, expressed as proportions. English whitespace WER only. Intervals require all 120 paired pages, 10,000 page bootstrap draws.',
       '', '|Reader|Method|L0 pages|Lost|Best possible CP95|Safety|L3 / L4 / L5 pages|','|---|---|---:|---:|---:|---|---|']
    for r in result:
        if r['level']:continue
        coverage=' / '.join(str(v['pages']) for v in result if v['arm']==r['arm'] and v['reader']==r['reader'] and v['level'])
        v=r['cp95_best_possible'];note.append('|{}|{}|{}|{}|{}|{}|{}|'.format(r['reader'],r['arm'],r['pages'],r['lost'],f'{v:.5%}' if v!='' else '',r['status'],coverage))
    (G/'task1_ocr_diagnosis.md').write_text('\n'.join(note)+'\n')
if __name__=='__main__':diagnosis()
