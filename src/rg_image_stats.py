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
    adjacent={'M2':'M1','M3':'M2','M4':'M3'}
    ablations=[r for r in pairs if r['arm'] in adjacent and adjacent[r['arm']]==r['baseline']]
    if ablations:save(T/'ablation_ci.csv',ablations)
    diagnostics=[]
    for arm,s,m in sorted(values):
        if m!='psnr' or arm=='Input' or ('Input',s,m) not in values:continue
        group=sorted(values[arm,s,m])
        def delta(k):
            return np.array([values[arm,s,k][g]-values['Input',s,k][g] for g in group])
        def association(a,b):
            return float(spearmanr(a,b).statistic) if np.ptp(a) and np.ptp(b) else None
        a,b=delta('psnr'),delta('ssim')
        u=np.array([values['Input',s,'ssim'][g] for g in group])
        diagnostics.append(dict(arm=arm,seed=s,groups=len(group),both_gain=int(sum((a>0)&(b>0))),
            psnr_gain_ssim_loss=int(sum((a>0)&(b<0))),psnr_loss_ssim_gain=int(sum((a<0)&(b>0))),
            both_loss=int(sum((a<0)&(b<0))),ties=int(sum((a==0)|(b==0))),
            spearman_psnr_vs_ssim_changes=association(a,b),spearman_initial_ssim_vs_ssim_change=association(u,b)))
    if diagnostics:save(T/'tradeoffs.csv',diagnostics)
    for name,arr in [('vision',rows),('vision_ci',pairs),('alignment',alignment)]:
        if arr:save(T/(name+'.csv'),arr)
    return rows
