"""Paired VAL changes. Levels stay together and seeds are averaged before resampling."""
from rg_metrics import *
def estimates():
    effects=defaultdict(lambda:defaultdict(dict));records=[]
    def add(arm,seed,reader,metric,group,delta):
        row=effects[arm,reader,metric][group]
        check(seed not in row)
        row[seed]=float(delta)
    for path in sorted(T.glob('exact_*_20??????_5.csv')):
        arm,seed=path.stem[6:-2].rsplit('_',1)
        for level in range(6):
            rows=read(T/f'exact_{arm}_{seed}_{level}.csv')
            data=by(rows,'reader')
            check(set(data)=={'Tess','PP'})
            for key,q in data.items():
                control=read(T/f'optics_{key}_{level}.csv')
                check(len(q)==len(control)==2400)
                for r,c in zip(q,control,strict=True):
                    check(all(r[k]==c[k] for k in ['doc','slot','lang','chars','level','clean_ok']))
                    check(r['input_edits']==c['edits'] and r['input_blank']==c['blank'])
                    check(r['arm']==arm and r['seed']==seed)
                if level==0:
                    for g,v in by(q,'doc').items():
                        if total(v,'clean_ok'):
                            add(arm,seed,key,'exact_clean_damage_pp',g,rate(v,'clean_lost','clean_ok'))
                if level>=3:records.extend(q)
        for key,q in by(records,'reader').items():
            for g,v in by(q,'doc').items():
                check(len(v)==60)
                add(arm,seed,key,'exact_CER_reduction_L345_pp',g,rate(v,'input_edits','chars')-rate(v,'edits','chars'))
                add(arm,seed,key,'exact_blank_reduction_L345_pp',g,100*(total(v,'input_blank')-total(v,'blank'))/len(v))
        records.clear()
    rosters={}
    for path in sorted(T.glob('proxy_*_20??????.csv')):
        arm,seed=path.stem[6:].rsplit('_',1)
        raw=read(path)
        columns=('reader','group','doc','slot','lang','chars','input_edits','input_blank','initially_exact')
        roster=sorted(tuple(r[k] for k in columns) for r in raw)
        check(len(roster)==len(set(roster)) and rosters.setdefault('all',roster)==roster,'anchor mismatch')
        image=read(T/f'real_{arm}_{seed}.csv')
        check(2*total(image,'accepted')==len(raw))
        for reader,q in by(raw,'reader').items():
            for g,v in by(q,'group').items():
                add(arm,seed,reader,'reference_anchored_proxy_CER_reduction_pp',g,rate(v,'input_edits','chars')-rate(v,'edits','chars'))
                add(arm,seed,reader,'new_proxy_blanks_pp',g,100*total(v,'new_blank')/len(v))
                if total(v,'initially_exact'):
                    add(arm,seed,reader,'proxy_clean_regression_pp',g,rate(v,'regressed','initially_exact'))
    results=[]
    for (arm,reader,metric),a in sorted(effects.items()):
        if len(a)<2:continue
        baseline={d:{s:0 for s in v} for d,v in a.items()}
        results.append(dict(arm=arm,reader=reader,metric=metric,comparison='Input',**paired(a,baseline)))
        if metric!='proxy_clean_regression_pp':continue
        for reference in ['CLAHE','R6Combined']:
            b=effects.get((reference,reader,metric))
            if not b or reference==arm:continue
            check(a.keys()==b.keys())
            shared=next(iter(a.values())).keys() & next(iter(b.values())).keys()
            if not shared:continue
            def subset(data):return {g:{s:v[s] for s in shared} for g,v in data.items()}
            results.append(dict(arm=arm,reader=reader,metric=metric,comparison=reference,**paired(subset(a),subset(b))))
    if results:save(T/'ocr_paired_val.csv',results)
if __name__=='__main__':estimates()
