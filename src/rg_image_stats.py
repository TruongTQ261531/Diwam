from rg_metrics import *
def summarize():
    rows=[];pairs=[];values={};alignment=[]
    for p in sorted(T.glob('image_*_20??????.csv')):
        a,s=p.stem[6:].rsplit('_',1)
        ledger=read(p)
        roster={(r['key'][6:],r['group']) for r in read(L/'group_manifest_v2.csv') if r['role']=='VAL'}
        check({(r['doc'],r['group']) for r in ledger}==roster and len(ledger)==len(roster))
        check(all((r['arm'],r['seed'])==(a,s) for r in ledger))
        other=T/f'real_{a}_{s}.csv'
        if other.exists():
            check({r['doc']:r['sha'] for r in ledger}=={r['doc']:r['sha'] for r in read(other)})
        if a=='Input':
            for r in ledger:
                best=max(float(r[k]) for k in ['up','down','left','right'])
                alignment.append(dict(seed=s,doc=r['doc'],group=r['group'],gain_db=best-float(r['psnr']),tracks=r['tracks'],shift=r['shift'],residual95=r['residual95']))
        group=by(ledger,'group')
        row=dict(arm=a,seed=s,n=len(ledger),groups=len(group))
        for m in ['psnr','ssim']:
            z={g:mean(v,m) for g,v in group.items()}
            row[m]=statistics.mean(z.values())
            values[a,s,m]=z
        rows.append(row)
    for a in sorted({a for a,s,m in values}):
        for base in ['Input','CLAHE','R4','R6','R6Combined','M1','M2','M3','M4']:
            if a==base:continue
            seeds=sorted(s for k,s,m in values if k==a and m=='psnr' and (base,s,m) in values)
            if not seeds:continue
            for m in ['psnr','ssim']:
                def v(k):return {g:{s:values[k,s,m][g] for s in seeds} for g in values[k,seeds[0],m]}
                pairs.append(dict(arm=a,baseline=base,metric=m,**paired(v(a),v(base))))
    for name,arr in [('vision',rows),('vision_ci',pairs),('alignment',alignment)]:
        if arr:save(T/(name+'.csv'),arr)
    return rows
