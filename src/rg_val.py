"""Full synthetic validation. Identical line crops are scored once per reader and page."""
from rg_restore import *
from rg_illum import val,render,crops,degrade,score,initial
from rg_read import PP,Tess
from rg_gate import require1
def share(rd):
    cache={}
    def evaluate(ims,langs):
        keys=[(sha(x.tobytes()),l) for x,l in zip(ims,langs)]
        new=[i for i,k in enumerate(keys) if k not in cache]
        if new:
            values=rd([ims[i] for i in new],[langs[i] for i in new])
            cache.update({keys[i]:v for i,v in zip(new,values,strict=True)})
        return [cache[k] for k in keys]
    return evaluate
def run(arms,seed):
    require1();old()
    engines={'PP':PP(),'Tess':Tess()}
    try:
        for level in range(6):
            for i,page in enumerate(val()):
                folder=V/'exact'
                paths={a:folder/f'{a}_{seed}'/f'{level}_{i}.json' for a in arms}
                missing=[a for a in arms if not paths[a].exists()]
                if not missing:continue
                y=render(page);x=degrade(y,i,level)
                readers={k:share(rd) for k,rd in engines.items()}
                for a,pred in variants(x,missing,seed):
                    out=[]
                    for k,rd in readers.items():
                        raw=V/('optics_'+k)/f'{level}_{i}.json'
                        if not raw.is_file():
                            raw.parent.mkdir(exist_ok=True)
                            lock(raw,score(k,rd,x,x,y,page,level))
                        before=obj(raw)
                        values=before if np.array_equal(x,pred) else score(k,rd,x,pred,y,page,level)
                        for a0,a1 in zip(before,values,strict=True):
                            check(a0['doc']==a1['doc'] and a0['slot']==a1['slot'])
                            out.append(dict(**a1,input_edits=a0['edits'],input_blank=a0['blank'],input_mse=a0['mse']))
                    paths[a].parent.mkdir(parents=True,exist_ok=True);lock(paths[a],out)
                if i%10==0:print('synth',seed,level,i,flush=True)
            for a in arms:
                rows=[dict(seed=seed,arm=a,**r) for i in range(120) for r in obj(V/'exact'/f'{a}_{seed}'/f'{level}_{i}.json')]
                check(len(rows)==4800)
                save(T/f'exact_{a}_{seed}_{level}.csv',rows)
    finally:
        for rd in engines.values():rd.close()
if __name__=='__main__':run(sys.argv[2:],int(sys.argv[1]))
