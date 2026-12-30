"""Re-derive the gate from validated raw tables. An incomplete panel cannot be frozen."""
from rg21_config import *
from rg21_stats import ratio_ci
from rg_gate import require1,paired
from rg21_score import calibration,recipe,hashes,READERS
from collections import defaultdict
import numpy as np

def panels(out,points,role='VAL'):
    n=120 if role=='VAL' else 130
    split={r['key'].split('/')[1]:r['group'] for r in read(L/'group_manifest_v2.csv') if r['role']==('VAL' if role=='VAL' else 'TEST_SEALED')}
    check(len(split)==(311 if role=='VAL' else 500))
    images=defaultdict(dict);exact=defaultdict(dict);proxy=defaultdict(dict)
    wanted={(a,s) for s in SEEDS for a in recipe(s,True)+list(points.values())}
    for r in read(out/'real.csv'):
        a,s,d=r['arm'],int(r['seed']),r['doc']
        check((a,s) in wanted and d not in images[a,s] and r['group']==split[d])
        check(all(np.isfinite(float(r[k])) for k in ['psnr','ssim','lpips']))
        images[a,s][d]=r
    check(set(images)==wanted and all(set(x)==set(split) for x in images.values()))
    for r in read(out/'ocr.csv'):
        a,s,v=r['arm'],int(r['seed']),r['reader']
        if (a,s) not in wanted:continue
        key=int(r['level']),int(r['page'])
        check(v in READERS and int(r['cells'])==20 and key not in exact[a,s,v])
        exact[a,s,v][key]=r
    for r in read(out/'proxy.csv'):
        a,s,v=r['arm'],int(r['seed']),r['reader']
        key=r['doc'],int(r['slot'])
        check((a,s) in wanted and v in READERS and key not in proxy[a,s,v] and r['group']==split[key[0]])
        proxy[a,s,v][key]=r
    ids={(l,i) for l in range(6) for i in range(n)}
    for a,s in sorted(wanted):
        for v in READERS:
            truth=exact['Input',SEEDS[0],v];raw=proxy['Input',SEEDS[0],v]
            check(set(exact[a,s,v])==ids and set(raw)==set(proxy[a,s,v]) and len(raw)>0)
            check(len(raw)==sum(int(r['accepted']) for r in images[a,s].values()))
            for key,r in exact[a,s,v].items():
                check(all(truth[key][k]==r[k] for k in ['initial','chars','words','input_edits','input_we','input_blank']))
            for key,r in proxy[a,s,v].items():
                check(all(raw[key][k]==r[k] for k in ['input_edits','chars','initially_exact','input_blank']))
    return images,exact,proxy

def stats(out,points,role='VAL'):
    images,exact,proxy=panels(out,points,role)
    roster=obj(L/'synthetic_v2_1.json')['rosters'][role]
    def image_values(arm,k):
        groups=defaultdict(lambda:defaultdict(list))
        for s in SEEDS:
            for r in images[arm,s if arm not in FIXED else SEEDS[0]].values():
                groups[r['group']][s].append(float(r[k]))
        return {d:{s:np.mean(x) for s,x in m.items()} for d,m in groups.items()}
    def delta(arm,ref,key):
        return paired(image_values(arm,key),image_values(ref,key),False)
    def reduction(arm,ref,reader,metric,denom,exact_mode=False):
        blocks=defaultdict(lambda:np.zeros(2))
        table=exact if exact_mode else proxy
        for s in SEEDS:
            raw=table[ref,SEEDS[0] if ref in FIXED else s,reader]
            for key,r in table[arm,s,reader].items():
                if exact_mode and key[0]<3:continue
                g=roster[key[1]]['pair'] if exact_mode else r['group']
                blocks[g]+=[int(raw[key][metric])-int(r[metric]),int(r[denom]) if denom else 1]
        items=np.array([blocks[k] for k in sorted(blocks)])
        # Never drop groups with zero eligible fields. Undefined resamples prevent certification.
        if len(items)<2 or items[:,1].sum()==0:return None
        return ratio_ci(*items.T)
    ours=points['M4']
    raw_psnr=np.mean([v for seeds in image_values(ours,'psnr').values() for v in seeds.values()])
    res={'mean_psnr':float(raw_psnr)}
    for arm in ['R4','R6Combined','NAFNet','M4']:
        for k in ['psnr','ssim','lpips']:res[arm+'_'+k]=delta(ours,arm,k)
    for v in READERS:
        res[v+'_exact']=reduction(ours,'Input',v,'edits','chars',True)
        res[v+'_proxy']=reduction(ours,'Input',v,'edits','chars')
        res[v+'_new_blank']=reduction(ours,'R6Combined',v,'new_blank',None)
        for a in ['Input','R6Combined','CLAHE']:
            res[v+'_clean_'+a]=reduction(ours,a,v,'regressed','initially_exact')
    return res

def thresholds(res,plan):
    c=plan['confirmation'];t=plan['target']
    ok={'PSNR':res['mean_psnr']>=t['psnr_min'] and res['R6Combined_psnr']['mean']>=t['psnr_vs_R6Combined_min'],
        'SSIM':res['R6Combined_ssim']['lo']>t['ssim_gain_ci_lower_gt'] and res['R4_ssim']['lo']>=c['ssim_lower_min'],
        'LPIPS':res['R6Combined_lpips']['mean']<=c['lpips_max_delta'],
        'R4':res['R4_psnr']['lo']>c['psnr_r4_lower_gt'] and res['R4_psnr']['mean']>=c['psnr_r4_min'],
        'NAFNet':res['NAFNet_psnr']['mean']>=-c['sota_tolerance_db']}
    better=[]
    for v in READERS:
        x=res[v+'_exact'];p=res[v+'_proxy'];b=res[v+'_new_blank']
        ok[v+'_CER']=x[0]*100>=c['exact_cer_reduction_pp'] and x[1]>c['cer_lower_gt']
        better.append(p[1]>0 and b[0]>0)
        ok[v+'_proxy']=p[0]>=0 and b[0]>=0
        ok[v+'_clean']=res[v+'_clean_Input'][0]*100>=-c['proxy_clean_input_tolerance_pp'] and all(
           -res[v+'_clean_'+a][1]<c['real_proxy_clean_upper_vs_combined_clahe_lt'] for a in ('R6Combined','CLAHE'))
    ok['proxy_gain']=any(better)
    return ok
def evidence():
    require1();q=verify()
    from run_local_rtx3050 import validate_naf
    out=D/'local-val'
    h={}
    for s in SEEDS:
        h.update(hashes(s));h[f'lean/naf/{s}/model.pt']=validate_naf(s)
    points=calibration(out,True)
    f=dict(status='HOLD',seeds=SEEDS,datasets=DATA,methods=METHODS,points=points,hashes=h,
           protocol=sha(PLAN),decision=q['decision'],checks={})
    if set(points)!=set(BASES):return f
    res=stats(out,points);ok=thresholds(res,q)
    speeds=[]
    for t in (1,4):
        rows=read(D/f'latency_{t}.csv')
        values=[float(r['ms']) for r in rows if r['arm'].startswith('M5_')]
        check(len(values)==5);speeds.append(np.median(values))
    ok['latency']=max(speeds)<q['target']['latency_ms_lt']
    f.update(checks={k:bool(v) for k,v in ok.items()},statistics=res)
    f['bindings']={p.relative_to(ROOT).as_posix():sha(p) for p in [
        *(out.glob('*.csv')),D/'hardware.csv',L/'transport21.json',L/'private21.json',L/'pivot_decision.json',
        L/'split_lock_v2.json',L/'synthetic_v2_1.json',*sorted((ROOT/'src').glob('*.py'))]}
    if all(ok.values()):f['status']='FROZEN'
    return f
