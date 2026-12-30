"""Portable inference with atomic, per-page receipts. No access to holdouts here."""
from rg21_config import *
import numpy as np, cv2 as cv, torch
import rg21_port as port
from rg_arch import fast,gate
from rg_restore import baseline
from functools import lru_cache
from rg_input import ids,index,data

def weights(s):
    return [V/'fit'/f'R4_{s}'/'model.pt',V/'fit'/f'R6_{s}'/'coefficients.npz',work/'fit'/str(s)/'refiner.npz']
def hashes(s):
    files=weights(s)
    out={}
    for p in files:
        q=obj(p.parent/'done.json')
        check(q['seed']==s and q['weights']==sha(p))
        if p==files[-1]:check(q['ridge']==sha(files[1]) and q['protocol']==sha(PLAN) and q['epochs']==10)
        else:check(q['split']==sha(L/'split_lock_v2.json') and q['status']=='COMPLETE')
        out[p.relative_to(V).as_posix()]=q['weights']
    return out
@lru_cache(None)
def load(s):
    hashes(s)
    a,b,c=weights(s)
    m=port.Exposure();m.load_state_dict(torch.load(a,weights_only=True,map_location='cpu'))
    def unpack(p):
        with np.load(p,allow_pickle=False) as z:return dict(z)
    return m.eval(),unpack(b),unpack(c)
def named(b):
    return 'M5' if b=='M4' else b+'+M5'
def sweep(base):
    sel=obj(PLAN)['selection']
    return [f'{named(base)}_{k}_{t}' for k in sel['kappa'] for t in sel['tau']]
def point(b,q):
    return f"{named(b)}_{q['kappa']}_{q['tau']}"
AB=['M1','M2','M3','M4']
RAW=['R4','R6','R6Combined']+AB
@torch.inference_mode()
def variants(x,arms,s,naf=None):
    need=set(arms)
    wrappers={a:a.split('_')[0].replace('+M5','') for a in arms if '_' in a}
    if wrappers:need|={'M4',*['M4' if b=='M5' else b for b in wrappers.values()]}
    raw={a:baseline(x,a) for a in FIXED if a in need}
    if need-set(FIXED+['NAFNet']):
        m,ridge,model=load(s)
        if 'R4' in need:raw['R4']=port.restore(x,m,'context',True)
        if need&{'R6','R6Combined'}:
            off=port.field_estimate(x,ridge)
            for a in need&{'R6','R6Combined'}:raw[a]=port.project(x,off,a=='R6Combined')
        if need&set(AB):
            for a,p,d in fast(x,ridge,model,[a for a in AB if a in need]):
                raw[a]=p
                if a=='M4':risk=d
    if 'NAFNet' in need:raw['NAFNet']=naf(x)
    for a in arms:
        if a in wrappers:
            b=wrappers[a];_,k,t=a.split('_')
            yield a,gate(x,raw['M4' if b=='M5' else b],risk,int(k),float(t))
        else:yield a,raw[a]
def atomic(p,r):
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_suffix('.tmp'+str(os.getpid()))
    tmp.write_text(json.dumps(r,allow_nan=False))
    os.replace(tmp,p)
def image(x,y,metric):
    if metric:return float(metric(x,y))
    def blur(u):return cv.GaussianBlur(u,(11,11),1.5)[5:-5,5:-5]
    a,b=x.astype(float),y.astype(float)
    p,q=blur(a),blur(b)
    return float(np.mean(((2*p*q+6.5025)*(2*(blur(a*b)-p*q)+58.5225))/((p*p+q*q+6.5025)*(blur(a*a)+blur(b*b)-p*p-q*q+58.5225))))
def psnr(x,y):
    return float(10*np.log10(65025*x.size/cv.norm(x,y,cv.NORM_L2SQR)))
def screen():
    verify()
    legacy()
    from pilot_metrics import ssim
    old={a:{r['doc']:r for r in read(T/f'image_{a}_{SEEDS[0]}.csv')} for a in RAW[:3]+FIXED}
    for s in SEEDS:
        while not (weights(s)[-1].parent/'done.json').exists():time.sleep(5)
        load(s)
        for i,d in enumerate(ids('VAL')):
            p=work/'screen'/str(s)/(d+'.json')
            if p.is_file():continue
            x,y=data(d,'VAL');out=[]
            arms=RAW if s!=SEEDS[0] else AB
            if s==SEEDS[0]:
                if not i:
                    for a,pred in variants(x,list(old),s):check(sha(pred.tobytes())==old[a][d]['sha'],a)
                out=[v[d] for v in old.values()]
            for a,pred in variants(x,arms,s):
                out.append(dict(arm=a,doc=d,group=index()[d]['group'],psnr=psnr(pred,y),seed=s,sha=sha(pred.tobytes()),ssim=image(pred,y,ssim)))
            atomic(p,out)
            if i%20==0:print(s,i,stamp(),flush=True)
def bench(threads):
    verify();cv.setNumThreads(threads);torch.set_num_threads(threads)
    s=SEEDS[0];load(s);results=[]
    for d in ids('VAL')[:5]:
        x,y=data(d,'VAL')
        for arm in ['R6Combined','M4','M5_32_0.12']:
            def call():return next(variants(x,[arm],s))[1]
            call()
            times=[]
            for i in range(3):
                t=time.perf_counter_ns();pred=call();times.append((time.perf_counter_ns()-t)*1e-6)
            results.append(dict(doc=d,threads=threads,seed=s,arm=arm,ms=np.median(times),rep1=times[0],rep2=times[1],rep3=times[2],sha=sha(pred.tobytes())))
    save(D/f'latency_{threads}.csv',results)
    print({a:np.median([r['ms'] for r in results if r['arm']==a]) for a in {v['arm'] for v in results}})
if __name__=='__main__':
    if sys.argv[1]=='bench':bench(int(sys.argv[2]))
    elif sys.argv[1]=='screen':screen()
