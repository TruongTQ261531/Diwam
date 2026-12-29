"""Aggregate only complete ledgers, with common groups, reader-specific denominators and sign conventions."""
from rg_gate import *
from collections import defaultdict
from scipy.stats import spearmanr,kendalltau
import statistics
def total(q,k):return sum(int(r[k]) for r in q)
def rate(q,k,d):
    n=total(q,d)
    return 100*total(q,k)/n if n else None
def by(q,k):
    r=defaultdict(list)
    for v in q:r[v[k]].append(v)
    return r
def mean(q,k):return statistics.mean(float(r[k]) for r in q)
def exact(q):
    val=[]
    for key,z in by(q,'reader').items():
        c=[r for r in z if int(r['level'])==0]
        y=[r for r in z if int(r['level'])>=3]
        check(len(c)==2400 and len(y)==7200)
        n=total(c,'clean_ok');b=total(c,'clean_lost')
        m=by(y,'doc')
        cer={d:rate(p,'edits','chars') for d,p in m.items()}
        gain={d:rate(p,'input_edits','chars')-cer[d] for d,p in m.items()}
        val.append(dict(reader=key,n=n,broken=b,cp95=cp(b,n),risk=100*b/n,cer=statistics.mean(cer.values()),
                        wer=rate(y,'we','words'),gain=statistics.mean(gain.values()),empty_rate=100*total(y,'blank')/len(y)))
    return val
def proxy(rows,img):
    result=[]
    for k,x in by(rows,'reader').items():
        groups=by(x,'group')
        delta={g:rate(z,'input_edits','chars')-rate(z,'edits','chars') for g,z in groups.items()}
        clean=total(x,'initially_exact');recoverable=len(x)-clean
        gain=dict(reader=k,groups=len(groups),fields=len(x),proxy_cer=statistics.mean(rate(z,'edits','chars') for z in groups.values()),
            proxy_gain=statistics.mean(delta.values()),recovery=100*total(x,'recovered')/recoverable if recoverable else None,
            initially_correct=clean,proxy_clean_regression=100*total(x,'regressed')/clean if clean else None,
            empty_rate=100*total(x,'blank')/len(x),empty_drop_rate=100*total(x,'new_blank')/len(x))
        for metric in ['psnr','ssim']:
            a=[img[g][metric] for g in groups];b=list(delta.values())
            ok=len(groups)>2 and len(set(a))>1 and len(set(b))>1
            gain['spearman_'+metric]=float(spearmanr(a,b).statistic) if ok else None
            gain['kendall_'+metric]=float(kendalltau(a,b).statistic) if ok else None
        result.append(gain)
    return result
def collect():
    real=[];synthetic=[];pr=[];timing=[];pareto=[];pairs=[];groups={}
    for path in sorted(T.glob('real_*_20??????.csv')):
        tag=path.stem[5:];a,s=tag.rsplit('_',1)
        z=read(path);meta=dict(arm=a,seed=int(s));valid=read(L/'group_manifest_v2.csv')
        expected={(r['key'][6:],r['group']) for r in valid if r['role']=='VAL'}
        check({(r['doc'],r['group']) for r in z}==expected and len(z)==len(expected))
        im={g:{k:mean(rr,k) for k in ['psnr','ssim','lpips']} for g,rr in by(z,'group').items()}
        groups[a,s]=im
        real.append(dict(**meta,docs=len(z),groups=len(im),accepted=total(z,'accepted'),candidates=total(z,'ref_candidates'),
                         **{k:statistics.mean(m[k] for m in im.values()) for k in ['psnr','ssim','lpips']}))
        pf=T/f'proxy_{tag}.csv'
        if pf.exists() and (T/f'real_Input_{s}.csv').exists():
            base=by(read(T/f'real_Input_{s}.csv'),'group')
            dif={g:{k:v[k]-mean(base[g],k) for k in ['psnr','ssim']} for g,v in im.items()}
            for r in proxy(read(pf),dif):pr.append(dict(**meta,**r))
    for path in sorted(T.glob('exact_*_5.csv')):
        tag=path.stem[6:-2];a,s=tag.rsplit('_',1)
        records=[r for lev in range(6) for r in read(T/f'exact_{tag}_{lev}.csv')]
        check(len(records)==28800)
        for r in exact(records):synthetic.append(dict(arm=a,seed=int(s),**r))
    for path in sorted(T.glob('bench_*.csv')):
        for size,z in by(read(path),'size').items():
            timing.append(dict(arm=z[0]['arm'],seed=z[0]['seed'],long_edge=size,params=z[0]['params'],
                               cpu_ms_p50=statistics.median(float(r['cpu_ms']) for r in z),gpu_ms=None,vram=None))
    for f,q in [('real_summary.csv',real),('exact_summary.csv',synthetic),('proxy_summary.csv',pr),('latency.csv',timing)]:
        if q:save(T/f,q)
    for img in real:
        a,s=img['arm'],img['seed']
        metrics={r['reader']:r for r in synthetic if r['arm']==a and r['seed']==s}
        if len(metrics)!=2:continue
        k,t=map(float,a.split('_')[1:]) if a.startswith('M5_') else (None,None)
        p=dict(arm=a,seed=s,kappa=k,tau=t,psnr=img['psnr'],ssim=img['ssim'])
        for key,row in metrics.items():
            tag=key.lower()
            p.update({f'n_{tag}':row['n'],f'upper_{tag}':row['cp95'],f'gain_{tag}':row['gain']})
        pareto.append(p)
    if pareto:save(T/'pareto_curve.csv',pareto)
    for a in sorted({k for k,s in groups}):
        for base in ['Input','R4','R6','R6Combined','NAFNet','Restormer','ShadowRefiner']:
            ss=sorted({s for b,s in groups if b==a and (base,s) in groups})
            if not ss or a==base:continue
            for m in ['psnr','ssim','lpips']:
                values=lambda a:{g:{s:groups[a,s][g][m] for s in ss} for g in groups[a,ss[0]]}
                pairs.append(dict(arm=a,baseline=base,metric=m,**paired(values(a),values(base),m=='lpips')))
    if pairs:save(T/'paired_val.csv',pairs)
    return real,synthetic,pr,timing,pareto
def decide():
    require1()
    img,ex,pr,cost,curve=collect()
    grid=[r for r in curve if r['arm'].startswith('M5_') and r['seed']==SEEDS[0]]
    trial=choose(grid) if len(grid)==10 else None
    scores={}
    if trial:
        target=next(r for r in grid if r['tau']==trial['tau'] and r['kappa']==trial['kappa'])
        for name in ['M5','NAFNet','Restormer','ShadowRefiner']:
            arm=target['arm'] if name=='M5' else name
            r=next((row for row in curve if row['arm']==arm and row['seed']==SEEDS[0]),None)
            if not r:continue
            c=[row for row in cost if row['arm']==arm and int(row['seed'])==SEEDS[0]]
            proxy=[row for row in pr if row['arm']==arm and row['seed']==SEEDS[0]]
            if len(c)!=2 or len(proxy)!=2:continue
            scores[name]=dict(complete=True,psnr=r['psnr'],risk=max(r['upper_pp'],r['upper_tess']),gain=min(r['gain_pp'],r['gain_tess']),
                params=int(c[0]['params']),cost={item['long_edge']:item['cpu_ms_p50'] for item in c})
        if 'M5' in scores:
            m=scores['M5'];others=[q for a,q in scores.items() if a!='M5']
            m['frontier']=all(m['risk']<=q['risk'] and m['gain']>=q['gain'] for q in others) and m['gain']>0
            m['cost_lead']=all(m['params']<q['params'] and all(m['cost'][s]<q['cost'][s] for s in ['1024','2048']) for q in others)
    n=obj(L/'split_lock_v2.json')['sizes']['TRAIN']
    decision=pivot(scores,n)
    return dict(decision=decision,calibration=trial,fit=n,completed=scores,grid_points=len(grid),
        eligible_for_test=False,reason='VAL only. Separate complete freeze and both required datasets mandatory.')
if __name__=='__main__':collect()
