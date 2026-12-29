"""Purely deterministic, non-fitted feature and crop cache for fresh TRAIN. No model, readers or scoring."""
from rg_input import *

def one(d):
    patch=V/'patch'/f'{d}.npz';ridge=V/'ridge_grid'/f'{d}.npz'
    if patch.exists() and ridge.exists():return
    r=obj(V/'checked'/f'{d}.json');check(r['existing']==0)
    pair=[]
    for k,field in [('in','source'),('gt','gt')]:
        p=V/'train'/f'{d}_{k}.jpg'
        check(sha(p)==r[field])
        im=cv.imread(str(p),cv.IMREAD_COLOR|cv.IMREAD_IGNORE_ORIENTATION)
        h,w=im.shape[:2];scale=1024/max(h,w)
        pair.append(cv.cvtColor(cv.resize(im,(round(w*scale),round(h*scale)),interpolation=cv.INTER_AREA),cv.COLOR_BGR2RGB))
    x,y=pair
    if not patch.exists():
        samples={};flags=[]
        for s in SEEDS:
            crops,q=crop(x,y,d,s);samples[str(s)]=np.stack(crops);flags.append(q)
        tmp=patch.with_suffix('.'+str(os.getpid())+'.tmp')
        with tmp.open('wb') as out:np.savez(out,flags=flags,**samples)
        os.replace(tmp,patch)
    if not ridge.exists():
        tmp=ridge.with_suffix('.'+str(os.getpid())+'.tmp')
        with tmp.open('wb') as out:np.savez(out,x=np.dstack(grid(x)),y=np.dstack(grid(y)))
        os.replace(tmp,ridge)
if __name__=='__main__':
    legacy()
    from advance_model import grid
    for p in ['patch','ridge_grid']:(V/p).mkdir(exist_ok=True)
    ready=[r.stem for r in sorted((V/'checked').glob('*.json')) if not obj(r)['existing']]
    for j,d in enumerate(ready[int(sys.argv[1]) if len(sys.argv)>1 else 0:]):
        one(d)
        if j%100==0:print(j,len(ready),flush=True)
