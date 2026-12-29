"""Rebuild all derived development evidence from numerical receipts."""
from rg_metrics import *
def build():
    counts=[];bins=[];runs=[];all_clean=[];effects=[]
    for key in ['PP','Tess']:
        f=T/f'clean_{key}.csv'
        if not f.exists():continue
        c=read(f);q=quality(c)
        for language,stats in q.items():
            n=stats['exact']
            all_clean.append(dict(engine=key,language=language,**stats,identity_upper=cp(0,n),max_breaks=next(b-1 for b in range(n+1) if cp(b,n)>.005)))
        runs.append(dict(phase='reader',arm='Input',reader=key,seed='fixed',dataset='Synth VAL clean',n=len(c),result='COMPLETE',source=str(f.relative_to(A))))
        base={(r['doc'],r['slot']):r for r in c}
        if key=='PP':
            f0=T/'PP_initial_timing_only.csv'
            if f0.exists():
                runs.append(dict(phase='reader',arm='PP_no_oneDNN',reader='PP',seed='fixed',dataset='Synth VAL clean',n=len(read(f0)),result='STOPPED_TIMING',source=str(f0.relative_to(A))))
        for level in range(6):
            p=T/f'optics_{key}_{level}.csv'
            if not p.exists():continue
            w=read(p)
            check(len(w)==len(base)==2400 and set(base)=={(r['doc'],r['slot']) for r in w})
            for r in w:
                old=base[r['doc'],r['slot']]
                check(int(r['level'])==level and old['chars']==r['chars'] and old['exact']==r['clean_ok'])
                r['drop']=int(r['blank'])*(1-int(old['blank']))
            counts.append(dict(reader=key,level=level,n=len(w),cer=rate(w,'edits','chars'),wer=rate(w,'we','words'),empty=total(w,'blank'),
                 empty_rate=100*total(w,'blank')/len(w),new_empty=total(w,'drop'),clean_lost=total(w,'clean_lost'),mse=mean(w,'mse')))
            if level:
                runs.append(dict(phase='optical QA',arm='Input_L'+str(level),reader=key,seed=710291,dataset='Synth VAL',n=len(w),result='COMPLETE',source=str(p.relative_to(A))))
                d=by(w,'doc')
                a={v:{0:rate(r,'edits','chars')} for v,r in d.items()}
                b={v:{0:rate([base[t['doc'],t['slot']] for t in r],'edits','chars')} for v,r in d.items()}
                effects.append(dict(engine=key,level=level,metric='CER increase vs clean, pp',**paired(a,b)))
            for bin_id,h in sorted(by(w,'contrast_bin').items()):
                bins.append(dict(reader=key,level=level,contrast_bin=bin_id,n=len(h),empty=total(h,'blank'),new_empty=total(h,'drop'),mean_mse=mean(h,'mse'),cer=rate(h,'edits','chars')))
    for p,arr in [('clean_quality.csv',all_clean),('severity.csv',counts),('contrast.csv',bins),('severity_ci.csv',effects)]:
        if arr:save(T/p,arr)
    for r in read(G/'fixture_cost.csv'):
        runs.append(dict(phase='fixture',arm=r['arm'],reader='',seed=20261228,dataset='constant tensor',n=1,result='FORWARD_ONLY',source='logs/fixture_cost.csv'))
    if (G/'training.jsonl').exists():
        for r in map(json.loads,(G/'training.jsonl').read_text().splitlines()):
            runs.append(dict(phase='fit',arm=r['arm'],reader='',seed=r['seed'],dataset='DocHighlight TRAIN',n=r.get('steps',0),result=r['status'],source='logs/training.jsonl'))
    from rg_mechanism import build as mechanism
    mechanism()
    if (T/"reflected_Tess_3.csv").exists():
        runs.append(dict(phase="post hoc optical diagnosis",arm="Input_reflected_L3",reader="Tess",seed=710291,dataset="Synth VAL",n=2400,result="COMPLETE_NO_SELECTION",source="metrics/reflected_Tess_3.csv"))
    from rg_image_stats import summarize
    for r in summarize():
        runs.append(dict(phase='image diagnostic',arm=r['arm'],reader='',seed=r['seed'],dataset='DocHighlight VAL',n=r['n'],result='PSNR_SSIM_ONLY',source=f"metrics/image_{r['arm']}_{r['seed']}.csv"))
    real,synthetic,proxy,timing,pareto=collect()
    for q in real:
        runs.append(dict(phase='validation',arm=q['arm'],reader='both',seed=q['seed'],dataset='DocHighlight VAL',n=q['docs'],result='IMAGE_COMPLETE',source='metrics/real_'+q['arm']+'_'+str(q['seed'])+'.csv'))
    for q in synthetic:
        runs.append(dict(phase='validation',arm=q['arm'],reader=q['reader'],seed=q['seed'],dataset='Synth VAL',n=q['n'],result='EXACT_COMPLETE',source='metrics/exact_summary.csv'))
    from rg_ocr_stats import estimates
    estimates()
    for r in timing:
        runs.append(dict(phase='latency',arm=r['arm'],reader='',seed=r['seed'],dataset='VAL '+r['long_edge']+'px',n=5,result='CPU_ONLY',source=f"metrics/bench_{r['arm']}_{r['seed']}.csv"))
    if (G/'runs_extra.csv').is_file():runs+=read(G/'runs_extra.csv')
    save(A/'ALL_DEV_RUNS.csv',runs)
    print(len(runs),'runs and',len(effects),'paired severity intervals')
if __name__=='__main__':build()
