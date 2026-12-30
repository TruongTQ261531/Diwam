"""Restore original v2 synthetic VAL only, with the v2.0 checkpoints, prior to symmetry correction."""
from rg_val import *
from rg_base import *
from rg_synth import val,crops,render,degrade
from rg_read import counts
from rg_illum import initial
HOME=V/'lean/diagnostic'
LEVELS=[0,3,4,5]
GRID=grid()
ARMS=['Input','CLAHE','R6','R6Combined','M4',*GRID]+['wrap_'+k+a[2:] for a in GRID for k in ('R6Combined','CLAHE')]
def run21(key,start=0,stride=1):
    require1();old()
    reader={'PP':PP,'Tess':Tess}[key]()
    try:
        for level in LEVELS:
            for i,page in enumerate(val()):
                if i%stride!=start:continue
                dst=HOME/key/f'{level}_{i}'
                dst.mkdir(exist_ok=True,parents=True)
                todo=[a for a in ARMS if a!='Input' and not (dst/(a+'.json')).exists()]
                if not todo:continue
                before=obj(V/('optics_'+key)/f'{level}_{i}.json')
                y=render(page);x=degrade(y,i,level)
                langs=[f['lang'] for f in page]
                def keys(im):
                    return [(j,sha(k.tobytes())) for j,k in enumerate(crops(im))]
                cache=dict(zip(keys(x),before))
                for a,out in variants(x,todo,SEEDS[0]):
                    ks=keys(out)
                    prior=V/'exact'/f'{a}_{SEEDS[0]}'/f'{level}_{i}.json'
                    if prior.exists():
                        prev=[r for r in obj(prior) if r['reader']==key]
                        check(len(prev)==20)
                        cache.update(zip(ks,prev))
                    if (out==x).all():cache.update(zip(ks,before))
                    need=[j for j,k in enumerate(ks) if k not in cache]
                    if need:
                        # Same fixed 20-field batch as the input controls.
                        ans=reader(crops(out),langs)
                        for j in need:
                            cache[ks[j]]=counts(page[j]['truth'],ans[j][0],langs[j])
                    values=[[int(cache[k][f]) for f in ('edits','we','blank','exact')] for k in ks]
                    p=dst/(a+'.json');temp=p.with_suffix('.tmp')
                    temp.write_text(json.dumps(values));os.replace(temp,p)
                print(key,level,i,stamp(),flush=True)
    finally:reader.close()
if __name__=='__main__':run21(sys.argv[1],*map(int,sys.argv[2:]))
