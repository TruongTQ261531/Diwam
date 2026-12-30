"""Paired evaluation. Cloud entry point is hard-wired to VAL. Only numbers leave the private cache."""
from rg21_eval import *
from rg_read import PP,Tess,counts
from rg21_stats import row,summary
from rg_real import anchor,proxy
from rg_train import tensors
import rg_synth as synth
from contextlib import contextmanager

READERS=['PP','Tess']
def engines():
    if sys.platform=='win32':
        from rg21_windows import TessWindows
        return dict(Tess=TessWindows(),PP=PP())
    return dict(Tess=Tess(),PP=PP())
@contextmanager
def session():
    readers=engines()
    try:yield readers
    finally:
        for r in readers.values():r.close()
def recipe(s,local=False):
    return (FIXED if s==SEEDS[0] else [])+RAW+(['NAFNet'] if local else [])
def candidates(local):
    return [a for b in BASES[:4 if local else 3] for a in sweep(b)]
def inputs(reader,imgs,page):
    z=reader(imgs,[f['lang'] for f in page])
    return [[int(r[k]) for k in ('edits','we','blank','exact','chars','words')] for r in
           [counts(f['truth'],t,f['lang']) for f,(t,c) in zip(page,z,strict=True)]]
def where(home,kind,s,i,l=None):
    return home/kind/str(s)/((str(l)+'_' if l is not None else '')+str(i)+'.json')
@lru_cache(None)
def pixels():
    check(sha(L/'synth_val_pixels.csv')==obj(L/'synthetic_v2_1.json')['val_pixels'])
    return {(int(r['page']),int(r['level'])):r['sha'] for r in read(L/'synth_val_pixels.csv')}
def valpages():return list(synth.val())
def artificial(home,readers,pages,render,s,arms,levels,naf=None,local_test=False):
    role='TEST' if local_test else 'VAL'
    roster=obj(L/'synthetic_v2_1.json')['rosters'][role]
    check(len(pages)==len(roster))
    for l in levels:
        for i,page in enumerate(pages):
            dest=where(home,'ocr',s,i,l)
            acc=obj(dest) if dest.is_file() else {}
            todo=[a for a in arms if a not in acc]
            if not todo:continue
            x=synth.balanced(render(page),roster[i],l)
            h=sha(x.tobytes())
            if not local_test:check(h==pixels()[i,l],'VAL pixel mismatch')
            ref=home/'ref'/f'{l}_{i}.json'
            if not ref.exists():
                r={}
                for k,engine in readers.items():
                    old=V/('optics_'+k)/f'{l}_{i}.json'
                    if not local_test and old.is_file() and (l==0 or not roster[i]['reflected']):
                        r[k]=[[int(t[f]) for f in ('edits','we','blank','exact','chars','words')] for t in obj(old)]
                    else:r[k]=inputs(engine,synth.crops(x),page)
                atomic(ref,dict(sha=h,readers=r))
            q=obj(ref);check(q['sha']==h);raw=q['readers']
            cache={h:raw}
            for a,pred in variants(x,todo,s,naf):
                digest=sha(pred.tobytes())
                if digest not in cache:
                    boxes=synth.crops(pred)
                    cache[digest]={k:inputs(rd,boxes,page) for k,rd in readers.items()}
                z=[]
                for k in readers:
                    r=row(k,l,i,a,s,raw[k],[v[:4] for v in cache[digest][k]])
                    z.append({j:int(v) if isinstance(v,np.integer) else v for j,v in r.items()})
                acc[a]=z
                atomic(dest,acc)
            if i%5==0:print('exact',s,l,i,len(acc),stamp(),flush=True)
def native(d,size=1024):
    return *data(d,'VAL',size),index()[d]['group']
@torch.inference_mode()
def documents(home,readers,docs,get,s,arms,lp,naf=None,metric=None,grid_only=False):
    for j,d in enumerate(docs):
        dest=where(home,'grid' if grid_only else 'real',s,d)
        acc=obj(dest) if dest.exists() else {}
        todo=[a for a in arms if a not in acc]
        if not todo:continue
        x,y,group=get(d)
        if not grid_only:
            ref=anchor(('test_' if group.startswith('test/') else '')+d,x,y,readers)
            ty=tensors([y]).to(next(lp.parameters()).device)
        cache={}
        for a,pred in variants(x,todo,s,naf):
            digest=sha(pred.tobytes())
            if digest not in cache:
                r=dict(doc=d,group=group,seed=s,psnr=psnr(pred,y),sha=digest)
                if not grid_only:
                    fields=proxy(readers,ref,pred,a)
                    r.update(ssim=image(pred,y,metric),lpips=float(lp(tensors([pred]).to(ty.device),ty,normalize=True).item()),
                             candidates=ref['candidates'],accepted=len(ref['accepted']),fields=fields)
                cache[digest]=r
            acc[a]=dict(arm=a,**cache[digest])
            atomic(dest,acc)
        if j%10==0:print('grid' if grid_only else 'real',s,j,len(acc),stamp(),flush=True)
def export(home,out):
    out.mkdir(exist_ok=True,parents=True)
    for kind in ['ocr','grid','real']:
        rows=[];fields=[]
        for p in sorted((home/kind).glob('*/*.json')):
            if p.stem.endswith('tmp'):continue
            for a,r in obj(p).items():
                if kind=='ocr':rows.extend(r);continue
                if kind=='real':
                    fields.extend(dict(arm=a,seed=r['seed'],doc=r['doc'],group=r['group'],**v) for v in r.pop('fields'))
                rows.append(r)
        if rows:save(out/(kind+'.csv'),rows)
        if fields:save(out/'proxy.csv',fields)
def calibration(out,local):
    from collections import defaultdict
    from rg_gate import cp
    exact=defaultdict(list);real=defaultdict(list)
    for z in read(out/'ocr.csv'):exact[z['arm'],int(z['seed']),z['reader'],int(z['level'])].append(z)
    for z in read(out/'grid.csv'):real[z['arm'],int(z['seed'])].append(z)
    details=[];selected={}
    for b in BASES[:4 if local else 3]:
        choices=[]
        for a in sweep(b):
            _,k,t=a.split('_');safe=True;gains={v:[] for v in READERS};scores=[]
            for s in SEEDS:
                p=real[a,s]
                check(len(p)==311 and {r['doc'] for r in p}==set(ids('VAL')))
                groups=defaultdict(list)
                for y in p:groups[y['group']].append(float(y['psnr']))
                check(len(groups)==303)
                scores.append(float(np.mean([np.mean(g) for g in groups.values()])))
                for v in READERS:
                    z=[]
                    for lev in [0,3,4,5]:
                        rs=exact[a,s,v,lev];check(len(rs)==120 and {int(r['page']) for r in rs}==set(range(120)))
                        if lev:z.extend(rs)
                        else:
                            n=sum(int(r['initial']) for r in rs);lost=sum(int(r['lost']) for r in rs)
                            check(n==(2074 if v=='PP' else 2376));upper=cp(lost,n)
                            safe &= upper<=.005 and n>=2000
                    gain=sum(int(r['input_edits'])-int(r['edits']) for r in z)/sum(int(r['chars']) for r in z)
                    gains[v].append(gain)
                    details.append(dict(base=b,arm=a,seed=s,reader=v,n=n,lost=lost,upper=upper,gain=gain,psnr=scores[-1]))
            if safe:choices.append((min(np.mean(v) for v in gains.values()),np.mean(scores),-float(t),-int(k),a))
        if choices:selected[b]=max(choices)[-1]
    save(out/'operating_points.csv',details)
    return selected
def validate(home,out,local=False,model=None):
    from rg_lpips import load as lpips
    verify();pages=valpages();docs=ids('VAL')
    metric=None
    if not local:
        legacy()
        from pilot_metrics import ssim
        metric=ssim
    with session() as readers:
        lp=lpips()
        if local:lp.cuda()
        for s in SEEDS:
            while not local and not (weights(s)[-1].parent/'done.json').exists():time.sleep(5)
            naf=model(s) if local else None
            documents(home,readers,docs,native,s,recipe(s,local),lp,naf,metric)
        for s in SEEDS:
            naf=model(s) if local else None
            documents(home,readers,docs,native,s,candidates(local),None,naf,grid_only=True)
        if not local and os.getenv('RG_EARLY')=='1':
            while not (work/'early_complete.json').is_file():time.sleep(30)
        for lev in (0,3,4,5,1,2):
            for s in SEEDS:
                naf=model(s) if local else None
                arms=recipe(s,local)+(candidates(local) if lev not in (1,2) else [])
                artificial(home,readers,pages,synth.render,s,arms,[lev],naf)
        export(home,out)
        selected=calibration(out,local)
        for s in SEEDS:
            naf=model(s) if local else None
            arms=list(selected.values())
            if not arms:continue
            artificial(home,readers,pages,synth.render,s,arms,[1,2],naf)
            documents(home,readers,docs,native,s,arms,lp,naf,metric)
        export(home,out)
        return selected
if __name__=='__main__':
    check(sys.argv[1]=='val')
    print(validate(work/'val',work/'numerical'))

def early():
    # Disjoint OCR checkpoint tree while the document queue computes LPIPS.
    verify()
    with session() as readers:
        pages=valpages()
        for lev in [0,3,4,5,1,2]:
            for s in SEEDS:
                while not (weights(s)[-1].parent/'done.json').exists():time.sleep(5)
                artificial(work/'val',readers,pages,synth.render,s,recipe(s)+(candidates(False) if lev not in (1,2) else []),[lev])
    atomic(work/'early_complete.json',{'sha':sha(PLAN)})
