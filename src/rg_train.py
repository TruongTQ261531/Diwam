"""Matched CPU screening. Atomic continuation, same order and effective batch across trainable CNNs."""
from rg_input import *
from rg_gate import require1
from rg_external import build
from rg_arch_v20 import RGDIPR,objective
import torch,random,math,gc
torch.set_num_threads(1)
SEED0=SEEDS[0]
EXTERNAL=['NAFNet']
FITS=['R6','R4','M1','M2','M3','M4']+EXTERNAL
@lru_cache(None)
def old():
    legacy()
    import advance_model,advance_field
    return advance_model,advance_field
def folder(arm,seed):
    d=V/'fit'/f'{arm}_{seed}';d.mkdir(parents=True,exist_ok=True);return d
def total():
    return sum(obj(p)['core_seconds'] for p in (V/'fit').glob('*/meter.json'))
def record(d,elapsed):
    f=d/'meter.json';tmp=d/'meter.tmp'
    tmp.write_text(json.dumps(dict(core_seconds=elapsed)));os.replace(tmp,f)
def receipt(arm,seed,status,d,**fields):
    result=dict(arm=arm,seed=seed,status=status,cpu_s=obj(d/'meter.json')['core_seconds'],
                split=sha(L/'split_lock_v2.json'),protocol=sha(L/'protocol_v2.json'),**fields)
    log(G/'training.jsonl',result)
    if status=='COMPLETE':lock(d/'done.json',result)
    print(result,flush=True)
def descriptor(arm):
    if arm in EXTERNAL:return build(arm)
    if arm=='R4':return old()[0].Exposure()
    return RGDIPR()
def get(arm,seed):
    d=folder(arm,seed);q=obj(d/'done.json');p=d/('coefficients.npz' if arm=='R6' else 'model.pt')
    check(q['split']==sha(L/'split_lock_v2.json') and q['weights']==sha(p) and q['status']=='COMPLETE')
    if arm=='R6':
        with np.load(p,allow_pickle=False) as f:return {k:f[k] for k in f.files}
    m=descriptor(arm);m.load_state_dict(torch.load(p,map_location='cpu',weights_only=True))
    return m.eval()
def ridge(seed,schedule,d,started,prior,limit):
    mod,base=old()
    cache=V/'ridge_grid';cache.mkdir(exist_ok=True)
    rng=np.random.default_rng(seed);obs=[];truth=[];hashes=obj(V/'ridge_grid_hashes.json')
    for i,doc in enumerate(schedule):
        path=cache/(doc+'.npz')
        if not path.is_file():
            x,y=data(doc,'TRAIN');tmp=path.with_suffix('.tmp')
            with tmp.open('wb') as out:np.savez(out,x=np.dstack(mod.grid(x)),y=np.dstack(mod.grid(y)))
            os.replace(tmp,path)
        check(sha(path)==hashes[doc])
        with np.load(path,allow_pickle=False) as f:
            a,b=f['x'],f['y']
            for t,count in [(a,448),(b,64)]:
                feat,u=base.coarse(t[:,:,:3],t[:,:,3],t[:,:,4])
                y=cv.resize(b[:,:,:3].astype('float32')/255,(u.shape[1],u.shape[0]),interpolation=cv.INTER_AREA)
                ix=rng.choice(u.shape[0]*u.shape[1],count,replace=u.shape[0]*u.shape[1]<count)
                obs.append(feat.reshape(-1,feat.shape[2])[ix]);truth.append((u-y).reshape(-1,3)[ix])
        if i%25==0:
            record(d,prior+time.process_time()-started)
            if obj(d/'meter.json')['core_seconds']>=limit:
                return receipt('R6',seed,'CPU_LIMIT',d,steps=i+1)
            print('ridge',i,flush=True)
    X=np.vstack(obs);Y=np.vstack(truth)
    mu=X.mean(0);sd=np.maximum(X.std(0),.01)
    proj=rng.normal(0,X.shape[1]**-.5,(X.shape[1],384)).astype('float32')
    bias=rng.normal(0,.45,384).astype('float32')
    n=X.shape[1]+385
    gram=np.eye(n)*len(X)*.004;gram[0,0]=0;rhs=np.zeros((n,3))
    for a in range(0,len(X),4096):
        z=base.basis(X[a:a+4096],mu,sd,proj,bias).astype(float)
        gram+=z.T@z;rhs+=z.T@Y[a:a+4096]
    weights=np.linalg.solve(gram,rhs).astype('float32')
    path=d/'coefficients.npz';np.savez(path,weights=weights,proj=proj,bias=bias,mu=mu,sd=sd)
    record(d,prior+time.process_time()-started)
    return receipt('R6',seed,'COMPLETE',d,weights=sha(path),params=weights.size,steps=len(schedule),observations=len(X))
def tensors(data):
    return torch.from_numpy(np.ascontiguousarray(np.stack(data))).permute(0,3,1,2).float()/255
def cost(net,arm,batch):
    x,y,flags=zip(*batch)
    if arm=='R4':
        mod,_=old();features=[];gt=[]
        for a,b in zip(x,y):
            u,lo,hi=mod.grid(a);v,l,h=mod.grid(b)
            features.append(mod.inputs(u,lo,hi,'context'))
            gt.append(np.dstack((u,v,hi-lo,h-l)).astype(np.float32)/255)
        return mod.objective(net(mod.fmt(np.stack(features))),mod.fmt(np.stack(gt)))
    a,b=tensors(x),tensors(y)
    if arm in EXTERNAL:return ((net(a)-b).square()+1e-6).sqrt().mean()
    k=int(arm[1]);idx=torch.tensor(flags,dtype=torch.bool)
    if k==4:a[idx]=b[idx]
    pred,aux=net(a,dual=k>=2)
    return objective(pred,b,aux,k,idx)
def train(arm,seed):
    check(arm in ('R4','R6'), 'v2.1 CPU training restricted to R4, R6 and the separate fast refiner')
    require1();check(arm in FITS and seed in SEEDS)
    d=folder(arm,seed)
    if (d/'done.json').is_file():return
    if (d/'budget_hold.json').is_file():return
    started=time.process_time();prior=obj(d/'meter.json')['core_seconds'] if (d/'meter.json').exists() else 0
    cap=obj(L/'protocol_v2.json')['cpu_plan']['model_meter_cap_s']-total()+prior
    check(cap>prior,'CPU budget spent')
    np.random.seed(seed);torch.manual_seed(seed);random.seed(seed)
    torch.use_deterministic_algorithms(True);schedule=ids('TRAIN')
    random.Random(seed).shuffle(schedule)
    if arm=='R6':return ridge(seed,schedule,d,started,prior,cap)
    if arm in EXTERNAL:
        r=next(c for c in read(G/'fixture_cost.csv') if c['arm']==arm)
        # Feasibility estimate only. Scale by pixels, ignore backward and optimizer.
        projection=float(r['fixture_cpu'])*len(schedule)*(128/int(r['fixture_side']))**2
        if projection>cap:
            record(d,prior+time.process_time()-started)
            lock(d/'budget_hold.json',dict(projected_forward_s=projection,available_s=cap,fixture=sha(G/'fixture_cost.csv')))
            return receipt(arm,seed,'FORWARD_ESTIMATE_EXCEEDS_CAP',d,steps=0,projected_s=projection,available_s=cap)
    net=descriptor(arm).train();ticks=math.ceil(len(schedule)/4)
    optim=torch.optim.AdamW(net.parameters(),lr=.0004,foreach=False)
    scheduler=torch.optim.lr_scheduler.CosineAnnealingLR(optim,T_max=ticks,eta_min=.00004)
    start=0;micro=4;curve=[];fingerprints=obj(V/'patches.json')
    state=d/'resume.pt';plan=sha(json.dumps(schedule).encode())
    if state.exists():
        q=torch.load(state,map_location='cpu',weights_only=True);check(q['schedule']==plan)
        net.load_state_dict(q['model']);optim.load_state_dict(q['optim']);scheduler.load_state_dict(q['scheduler'])
        start=q['at'];micro=q['micro'];curve=q['curve'];torch.set_rng_state(q['rng']);del q
    def save_at(n):
        p=d/'checkpoint.tmp'
        torch.save(dict(schedule=plan,model=net.state_dict(),optim=optim.state_dict(),scheduler=scheduler.state_dict(),
                        rng=torch.get_rng_state(),at=n,curve=curve,micro=micro),p)
        os.replace(p,state)
    for i in range(start,ticks):
        batch=[]
        for doc in schedule[i*4:i*4+4]:
            f=V/'patch'/f'{doc}.npz';check(sha(f)==fingerprints[doc])
            with np.load(f,allow_pickle=False) as z:batch.append((*z[str(seed)],bool(z['flags'][SEEDS.index(seed)])))
        while True:
            optim.zero_grad(set_to_none=True);eq=0.
            try:
                for j in range(0,len(batch),micro):
                    part=batch[j:j+micro]
                    loss=cost(net,arm,part)*(len(part)/len(batch))
                    check(torch.isfinite(loss),'non-finite loss');loss.backward();eq+=float(loss.detach())
                break
            except (torch.OutOfMemoryError,RuntimeError,MemoryError) as exc:
                if not isinstance(exc,(torch.OutOfMemoryError,MemoryError)) and not any(s in str(exc).lower() for s in ('out of memory','allocate memory')):raise
                log(G/'oom.jsonl',dict(arm=arm,seed=seed,step=i,micro=micro))
                if micro==1:raise
                micro//=2;gc.collect()
        torch.nn.utils.clip_grad_norm_(net.parameters(),1)
        optim.step();scheduler.step()
        used=prior+time.process_time()-started;record(d,used)
        curve.append(dict(step=i+1,loss=eq,lr=float(optim.param_groups[0]['lr']),micro=micro))
        if (i+1)%25==0 or i<2 or i+1==ticks:
            print(arm,seed,i+1,ticks,round(eq,5),round(used,2),flush=True)
            save(T/f'loss_{arm}_{seed}.csv',curve)
        if (i+1)%25==0 and i+1<ticks:save_at(i+1)
        if used>=cap and i+1<ticks:
            save_at(i+1);return receipt(arm,seed,'CPU_LIMIT',d,steps=i+1)
        if arm in EXTERNAL and i==1 and start==0:
            estimate=used*ticks/2
            if estimate>cap:
                save_at(i+1);lock(d/'budget_hold.json',dict(measured_s=used,n=2,projected_s=estimate,available_s=cap))
                return receipt(arm,seed,'PROJECTED_OVER_BUDGET',d,steps=i+1,projected_s=estimate)
    p=d/'model.pt';torch.save(net.state_dict(),p);record(d,prior+time.process_time()-started)
    receipt(arm,seed,'COMPLETE',d,steps=ticks,schedule=plan,params=sum(v.numel() for v in net.parameters()),weights=sha(p))
if __name__=='__main__':train(sys.argv[1],int(sys.argv[2]))

def fit_fast(seed):
    """Per-page full-grid samples. Fit four nested arms with shared draws."""
    from rg_arch import features,offset
    from rg21_config import verify,work
    verify()
    f=work/'fit'/str(seed);f.mkdir(parents=True,exist_ok=True)
    if (f/'done.json').exists():return
    meter=f/'meter.json';prior=obj(meter)['core_seconds'] if meter.exists() else 0
    start=time.process_time()
    def bill():
        sec=prior+time.process_time()-start
        record(f,sec)
        check(total()+sum(obj(p)['core_seconds'] for p in (work/'fit').glob('*/meter.json'))<14400,'training budget')
        return sec
    ridge_model=get('R6',seed)
    rng=np.random.default_rng(seed);samples=[];hashes=obj(V/'ridge_grid_hashes.json')
    for j,doc in enumerate(ids('TRAIN')):
        path=V/'ridge_grid'/f'{doc}.npz';check(sha(path)==hashes[doc])
        with np.load(path,allow_pickle=False) as raw:x,y=raw['x'],raw['y']
        target=cv.resize(y,(128,128)).astype('float32')/255.
        pair=[]
        ix=rng.choice(128*128,128,replace=False)
        for a in [x,y]:
            z,r,u,contrast=features(a,offset(a,ridge_model))
            vals=[item.reshape(128*128,-1)[ix] for item in [z,u-r-target[:,:,:3],contrast,target[:,:,4]-target[:,:,3],r.mean(2)]]
            pair.append(np.column_stack(vals))
        samples.append(np.stack(pair))
        if j%50==0:print('grid',j,bill(),flush=True)
    sample=torch.from_numpy(np.stack(samples));del samples
    epochs=10;trace=[];final={}
    # Vectorized arms have separate moments, weights and losses.
    w=torch.zeros((4,16,3),requires_grad=True)
    opt=torch.optim.AdamW([w],lr=.002,weight_decay=.002,foreach=False)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,epochs,eta_min=.00008)
    for e in range(epochs):
        ids_order=rng.permutation(len(sample))
        n_id=0
        lam=.15*max(0,(e+1-3)/7)
        for a in range(0,len(sample),48):
            ix=ids_order[a:a+48]
            flags=torch.tensor(rng.random(len(ix))<.12)
            n_id+=int(flags.sum())
            z=sample[ix,0].unsqueeze(0).expand(4,-1,-1,-1).clone()
            z[3,flags]=sample[ix,1][flags]
            x=z[:,:,:,:15]
            correction=torch.bmm(x.flatten(1,2),w[:,:15]).clamp(-.06,.06).reshape(4,len(ix),128,3)
            err=z[:,:,:,15:18]-correction
            loss=err.square().mean((2,3))+0.03*err.abs().mean((2,3))
            before,after,veil=z[:,:,:,18],z[:,:,:,19],z[:,:,:,20]
            contrast=before*(1+((veil-.025)*1.7).clamp(0,.30)*(1+w[:,15,0,None,None]))
            floor=((after.abs()-contrast.abs()).relu()*(after.abs()>.08)).mean(-1)
            visual=loss[:3].mean(-1)
            deg=loss[3,~flags].mean()+.02*floor[3,~flags].mean()
            identity=err[3,flags].abs().mean() if flags.any() else 0.
            cost=visual.sum()+.02*floor[2].mean()+deg+lam*identity
            opt.zero_grad();cost.backward();opt.step()
            with torch.no_grad():w[:,15].clamp_(-.15,.15)
        sched.step();check(torch.isfinite(w).all())
        trace.append(dict(seed=seed,epoch=e+1,lambda_id=lam,identities=n_id,pages=len(sample),last_batch_loss=float(cost.detach())))
        save(T/f'lean/fit_{seed}.csv',trace);print('epoch',e+1,bill(),flush=True)
    p=f/'refiner.npz'
    np.savez(p,**{f'M{i+1}':q for i,q in enumerate(w.detach().numpy())})
    lock(f/'done.json',dict(seed=seed,protocol=sha(L/'protocol_v2.1.json'),weights=sha(p),ridge=sha(folder('R6',seed)/'coefficients.npz'),cpu_s=bill(),epochs=epochs))
