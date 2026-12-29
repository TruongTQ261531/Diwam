"""Separate left/right composition from aggregate effects. No model ranking."""
from rg_metrics import *
def build():
    rows=[];effects=[];mse=[]
    for p in sorted([*T.glob('optics_*.csv'),*T.glob('reflected_*.csv')]):
        mode,key,l=p.stem.split('_')
        records=read(p);check(len(records)==2400)
        original=read(T/f'optics_{key}_{l}.csv')
        check([(r['doc'],r['slot'],r['chars'],r['lang']) for r in records]==[(r['doc'],r['slot'],r['chars'],r['lang']) for r in original])
        for lang,rr in sorted(by(records,'lang').items()):
            check(len(rr)==1200 and all(int(q['slot'])%2==(lang=='ZH') for q in rr))
            tag=dict(mode=mode,reader=key,level=l,lang=lang)
            rows.append(dict(**tag,n=len(rr),blanks=total(rr,'blank'),cer=rate(rr,'edits','chars'),wer=rate(rr,'we','words'),
                clipped_percent=100*mean(rr,'clip'),mean_mse=mean(rr,'mse'),mean_contrast=mean(rr,'contrast')))
            if mode=='reflected':
                for metric in ['blank_pp','cer_pp']:
                    def v(rs):
                        return {k:{0:rate(z,'edits','chars') if metric=='cer_pp' else 100*total(z,'blank')/len(z)}
                                for k,z in by([r for r in rs if r['lang']==lang],'doc').items()}
                    effects.append(dict(**tag,metric=metric,**paired(v(rr),v(original))))
    for p in sorted(T.glob('exact_*_20??????_[1-5].csv')):
        for key,z in by(read(p),'reader').items():
            check(len(z)==2400)
            for lang,g in by(z,'lang').items():
                lower=[r for r in g if float(r['mse'])<float(r['input_mse'])]
                worse=[r for r in lower if int(r['edits'])>int(r['input_edits'])]
                lost=[r for r in lower if int(r['blank']) and not int(r['input_blank'])]
                mse.append(dict(arm=g[0]['arm'],seed=g[0]['seed'],reader=key,level=g[0]['level'],language=lang,n=len(g),
                    mse_improved=len(lower),more_edits_despite_lower_mse=len(worse),new_blank_despite_lower_mse=len(lost)))
    for f,z in [('language_position',rows),('reflection_ci',effects),('mse_ocr_discordance',mse)]:
        if z:save(T/(f+'.csv'),z)
