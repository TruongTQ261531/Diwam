"""Synthetic VAL production, blind OCR observations and field-level diagnostics."""
from rg_read import *
from rg_synth import val,render,crops,degrade
from functools import lru_cache
@lru_cache(None)
def initial(key):
    return {(r['doc'],int(r['slot'])):int(r['exact']) for r in read(T/f'clean_{key}.csv')}
def score(key,reader,raw,out,ref,page,level):
    labeled=[r['lang'] for r in page]
    y=crops(out);x=crops(raw);gt=crops(ref)
    r=reader(y,labeled);rows=[]
    for k,(f,(s,conf)) in enumerate(zip(page,r,strict=True)):
        metrics=counts(f['truth'],s,f['lang']);base=initial(key)[f['doc'],k]
        a=cv.cvtColor(x[k],cv.COLOR_RGB2GRAY)
        c=float(a.std()/255)
        rows.append(dict(reader=key,doc=f['doc'],slot=k,lang=f['lang'],level=level,**metrics,
            clean_ok=base,clean_lost=base*(1-metrics['exact']) if not level else 0,
            contrast=c,contrast_bin=int(np.searchsorted([.04,.08,.16,.24],c,'right')),
            clip=float(np.mean(a>=254)),mse=cv.norm(y[k],gt[k],cv.NORM_L2SQR)/gt[k].size))
    return rows
def cache_level0(key,ref,page):
    fields=[r for r in read(T/f'clean_{key}.csv') if r['doc']==page[0]['doc']]
    z=[]
    for x,r in zip(crops(ref),fields,strict=True):
        a=cv.cvtColor(x,cv.COLOR_RGB2GRAY);c=float(a.std()/255)
        z.append(dict(reader=key,doc=r['doc'],slot=int(r['slot']),lang=r['lang'],level=0,
              **{k:int(r[k]) for k in ['chars','edits','words','we','blank','exact']},
              clean_ok=int(r['exact']),clean_lost=0,contrast=c,contrast_bin=int(np.searchsorted([.04,.08,.16,.24],c,'right')),
              clip=float(np.mean(a>=254)),mse=0.))
    return z
def inspect(key):
    rd={'PP':PP,'Tess':Tess}[key]();folder=V/('optics_'+key);folder.mkdir(exist_ok=True)
    try:
        for level in range(6):
            data=[]
            for i,page in enumerate(val()):
                p=folder/f'{level}_{i}.json'
                if not p.exists():
                    ref=render(page);im=degrade(ref,i,level)
                    out=score(key,rd,im,im,ref,page,level) if level else cache_level0(key,ref,page)
                    lock(p,out)
                data.extend(obj(p))
            check(len(data)==2400)
            save(T/f'optics_{key}_{level}.csv',data)
            print(key,level,len(data),sum(r['blank'] for r in data),flush=True)
    finally:rd.close()
if __name__=='__main__':inspect(sys.argv[1])
