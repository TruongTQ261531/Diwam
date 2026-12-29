"""Training/validation reader. Never resolves paths for old groups or TEST."""
from rg_base import *
import numpy as np,cv2 as cv
from functools import lru_cache
cv.setNumThreads(1)
@lru_cache(None)
def index():
    split=obj(L/'split_lock_v2.json')
    check(sha(L/'group_manifest_v2.csv')==split['groups'])
    return {r['key'].split('/')[1]:r for r in read(L/'group_manifest_v2.csv') if r['role'] in ['TRAIN','VAL']}
def ids(role):
    check(role in ('TRAIN','VAL'))
    return sorted(d for d,r in index().items() if r['role']==role)
def data(d,role,size=1024):
    check(index()[d]['role']==role)
    rec=obj(V/'checked'/f'{d}.json');check(not rec['existing'])
    if role=='VAL' and size==1024:
        cache=V/'val_cache'/f'{d}.npy'
        if cache.is_file() and cache.with_suffix('.json').exists():
            check(obj(cache.with_suffix('.json'))==dict(gt=rec['gt'],source=rec['source'],digest=sha(cache)))
            return list(np.load(cache,allow_pickle=False))
    pair=[]
    for k in ['in','gt']:
        p=V/'train'/f'{d}_{k}.jpg'
        check(sha(p)==rec['gt' if k=='gt' else 'source'])
        im=cv.imread(str(p),cv.IMREAD_COLOR|cv.IMREAD_IGNORE_ORIENTATION)
        h,w=im.shape[:2]
        if size:
            scale=size/max(h,w)
            im=cv.resize(im,(round(w*scale),round(h*scale)),interpolation=cv.INTER_AREA)
        pair.append(cv.cvtColor(im,cv.COLOR_BGR2RGB))
    check(pair[0].shape==pair[1].shape)
    if role=='VAL' and size==1024:
        cache.parent.mkdir(exist_ok=True)
        tmp=cache.with_suffix('.'+str(os.getpid())+'.tmp')
        with tmp.open('wb') as out:np.save(out,np.stack(pair),allow_pickle=False)
        os.replace(tmp,cache)
        lock(cache.with_suffix('.json'),dict(gt=rec['gt'],source=rec['source'],digest=sha(cache)))
    return pair
def crop(x,y,d,seed):
    rng=np.random.default_rng([seed,int(d)])
    h,w=x.shape[:2];check(min(h,w)>=128)
    j,i=rng.integers(h-127),rng.integers(w-127)
    turn=-1 if rng.random()<.5 else 1
    t=[np.ascontiguousarray(a[j:j+128,i:i+128][:,::turn]) for a in (x,y)]
    return t,rng.random()<.18
def prepare():
    # All inputs stored losslessly as private cache, never in Git.
    from rg_gate import require1
    require1()
    p=V/'patch';p.mkdir(exist_ok=True)
    from concurrent.futures import ThreadPoolExecutor
    import rg_cache
    legacy()
    from advance_model import grid
    rg_cache.grid=grid
    docs=ids('TRAIN')
    with ThreadPoolExecutor(2) as pool:
        for j,_ in enumerate(pool.map(rg_cache.one,docs)):
            if j%100==0:print('TRAIN cache',j,flush=True)
    lock(V/'patches.json',{d:sha(p/(d+'.npz')) for d in docs})
    lock(V/'ridge_grid_hashes.json',{d:sha(V/'ridge_grid'/(d+'.npz')) for d in docs})
if __name__=='__main__':prepare()
