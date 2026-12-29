"""Take an atomic, text-free inventory of private jobs for a public progress release."""
from rg_base import *
def inventory():
    q=[]
    for d in sorted((V/'checked').glob('*.json')):
        r=obj(d)
        check(d.stem.isdigit() and r['doc']==d.stem)
        q.append({k:r[k] for k in ['doc','existing','start','end','gt','source','feature_sha']})
    if not (G/'verified.csv').exists() and q:save(G/'verified_partial.csv',q)
    runs=[]
    def row(phase,arm,reader,dataset,n,result,source,seed=SEEDS[0]):
        runs.append(dict(phase=phase,arm=arm,reader=reader,seed=seed,dataset=dataset,n=n,result=result,source=source))
    for key in ['PP','Tess']:
        for level in range(1,6):
            if (T/f'optics_{key}_{level}.csv').exists():continue
            n=len(list((V/('optics_'+key)).glob(str(level)+'_*.json')))
            if n:row('optical QA','Input_L'+str(level),key,'Synth VAL',n*20,'PARTIAL_NO_SCORE','page checkpoints',710291)
    if not (T/'reflected_Tess_3.csv').is_file():
        n=len(list((V/'reflect_Tess').glob('*.json')))
        if n:row('post hoc optical diagnosis','Input_reflected_L3','Tess','Synth VAL',20*n,'PARTIAL_NO_SCORE','page checkpoints',710291)
    meters=[]
    if (G/'training.jsonl').exists() or (V/'fit').is_dir():
        for folder in sorted((V/'fit').glob('*_*')):
            if not folder.is_dir():continue
            a,s=folder.name.rsplit('_',1)
            state='COMPLETE' if (folder/'done.json').exists() else 'RESOURCE_HOLD' if (folder/'budget_hold.json').exists() else 'INCOMPLETE'
            meter=folder/'meter.json'
            curve=T/f'loss_{a}_{s}.csv'
            cpu=obj(meter)['core_seconds'] if meter.is_file() else None
            if cpu is not None:
                meters.append(dict(arm=a,seed=s,core_seconds=cpu,state=state,last_logged_step=len(read(curve)) if curve.exists() else '',
                                   resume_sha=sha(folder/'resume.pt') if state=='INCOMPLETE' and (folder/'resume.pt').exists() else ''))
            if state!='INCOMPLETE':continue
            p=T/f'loss_{a}_{s}.csv'
            if p.exists():row('fit',a,'','DocHighlight TRAIN',len(read(p)),'PARTIAL_NO_SCORE',str(p.relative_to(A)),s)
    if meters:save(G/'model_cpu.csv',meters)
    for folder,prefix,dataset in [('real_scores','real','DocHighlight VAL'),('exact','exact','Synth VAL'),('image_pass','image','DocHighlight VAL')]:
        for d in sorted((V/folder).glob('*')):
            if not d.is_dir():continue
            a,s=d.name.rsplit('_',1)
            suf='_5' if prefix=='exact' else ''
            if (T/f'{prefix}_{d.name}{suf}.csv').exists():continue
            n=len(list(d.glob('*.json')))
            if n:row(prefix,a,'both' if prefix!='image' else '',dataset,n,'PARTIAL_PAGES_NO_SCORE','page checkpoints',s)
    if runs:save(G/'runs_extra.csv',runs)
    elif (G/'runs_extra.csv').is_file():(G/'runs_extra.csv').unlink()
    print('Training pairs verified',len(q),'partial jobs',len(runs))
if __name__=='__main__':inventory()
