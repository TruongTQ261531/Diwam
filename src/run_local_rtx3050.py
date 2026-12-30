"""Windows local coordinator. The only CPU execution path is a one-step isolated smoke test."""
import argparse,os,sys,gc,tempfile
from pathlib import Path
if sys.platform=='win32':
    os.environ.setdefault('RG_PRIVATE',str(Path(os.environ['LOCALAPPDATA'])/'DiWaM21'))
os.environ.setdefault('OMP_NUM_THREADS','1')
from rg21_config import *
from rg_external import build
from rg21_eval import torch,np,cv,atomic,ids,data,hashes
from rg_gate import shape,freeze_ready
import rg21_windows as win
from torch.nn import functional as F
from functools import lru_cache
def persist(dst,blob):
    tmp=dst.with_suffix('.part')
    with tmp.open('wb') as f:
        torch.save(blob,f);f.flush();os.fsync(f.fileno())
    os.replace(tmp,dst)
def resume(dst):
    return torch.load(dst,weights_only=True,map_location='cpu')
def smoke():
    torch.set_num_threads(1);torch.manual_seed(SEEDS[0])
    verify();win.sources()
    check(not shape(dict(status='FROZEN')) and not freeze_ready())
    m=build('NAFNet').train();n=sum(v.numel() for v in m.parameters())
    opt=torch.optim.SGD(m.parameters(),lr=.001)
    x=torch.rand(1,3,32,32);y=torch.rand_like(x)
    loss=F.l1_loss(m(x),y)
    loss.backward()
    check(torch.isfinite(loss) and all(torch.isfinite(v.grad).all() for v in m.parameters() if v.grad is not None))
    opt.step();opt.zero_grad(set_to_none=True)
    with tempfile.TemporaryDirectory() as d,torch.inference_mode():
        f=P(d)/'resume.pt'
        m.eval();pred=m(x).clone()
        persist(f,dict(model=m.state_dict(),optimizer=opt.state_dict(),epoch=1))
        state=resume(f);m.load_state_dict(state['model']);opt.load_state_dict(state['optimizer'])
        check(state['epoch']==1 and torch.equal(pred,m(x)))
        try:win.authorized(None)
        except ValueError:pass
        else:raise ValueError('missing TEST seal')
    return dict(status='PASS',device='CPU',steps=1,width=32,parameters=n,patch=32,loss=float(loss.detach()),
                resume_equal=True,incomplete_freeze_rejected=True,windows_cuda_executed=False,protocol=sha(PLAN))
def modeldir(s):return work/'naf'/str(s)
def batches(s,epoch):
    rng=np.random.default_rng([s,epoch])
    docs=ids('TRAIN')*2
    rng.shuffle(docs)
    for j in range(0,len(docs),8):
        chunks=[]
        for d in docs[j:j+8]:
            x,y=data(d,'TRAIN',0)
            h,w=x.shape[:2];check(min(h,w)>=256)
            a=int(rng.integers(h-255));b=int(rng.integers(w-255))
            step=1 if rng.integers(2) else -1
            chunks.append(np.stack([v[a:a+256,b:b+256][:,::step] for v in (x,y)]))
        yield torch.from_numpy(np.stack(chunks)).permute(1,0,4,2,3).contiguous()
def batch_grad(m,scaler,batch,bs):
    # Each micro-batch is normalized by the actual effective batch, including the last short one.
    n=batch.shape[1]
    for j in range(0,n,bs):
        x,y=batch[:,j:j+bs].cuda().float().div_(255)
        with torch.cuda.amp.autocast(dtype=torch.float16):
            loss=F.l1_loss(m(x),y)*len(x)/n
        check(torch.isfinite(loss),'nonfinite loss')
        scaler.scale(loss).backward()
def train(s):
    cfg=verify()['naf'];check(s in SEEDS)
    root=modeldir(s);root.mkdir(parents=True,exist_ok=True)
    done=root/'done.json';file=root/'resume.pt'
    if done.exists():
        validate_naf(s);return
    torch.manual_seed(s);torch.cuda.manual_seed_all(s)
    torch.backends.cudnn.benchmark=False
    model=build('NAFNet').cuda().train()
    optim=torch.optim.AdamW(model.parameters(),lr=cfg['lr'],foreach=False)
    scheduler=torch.optim.lr_scheduler.CosineAnnealingLR(optim,cfg['epochs'],eta_min=cfg['eta_min'])
    scaler=torch.cuda.amp.GradScaler();start=0;bs=2
    if file.is_file():
        u=resume(file);check(u['plan']==sha(PLAN) and u['seed']==s)
        model.load_state_dict(u['model']);optim.load_state_dict(u['optimizer'])
        scheduler.load_state_dict(u['schedule']);scaler.load_state_dict(u['scaler'])
        start=u['epoch'];bs=u['batch']
        torch.set_rng_state(u['rng']);torch.cuda.set_rng_state(u['cuda_rng']);del u
    for epoch in range(start,cfg['epochs']):
        t=time.monotonic();torch.cuda.reset_peak_memory_stats()
        for i,batch in enumerate(batches(s,epoch)):
            while True:
                optim.zero_grad(set_to_none=True)
                try:
                    batch_grad(model,scaler,batch,bs)
                    break
                except torch.cuda.OutOfMemoryError:
                    if bs==1:raise
                    # No optimizer mutation has happened. Leave the exception scope before releasing memory.
                    bs=1
                optim.zero_grad(set_to_none=True);gc.collect();torch.cuda.empty_cache()
                log(root/'events.jsonl',dict(epoch=epoch,batch=i,mode='OOM_RETRY_1x8'))
            scaler.step(optim);scaler.update()
        scheduler.step()
        persist(file,dict(plan=sha(PLAN),seed=s,model=model.state_dict(),optimizer=optim.state_dict(),schedule=scheduler.state_dict(),
             scaler=scaler.state_dict(),rng=torch.get_rng_state(),cuda_rng=torch.cuda.get_rng_state(),epoch=epoch+1,batch=bs))
        event=dict(seed=s,epoch=epoch+1,batch=bs,accum=8//bs,peak=torch.cuda.max_memory_allocated(),seconds=time.monotonic()-t,steps=i+1)
        log(root/'events.jsonl',event);print(event,flush=True)
    f=root/'model.pt';persist(f,model.state_dict())
    lock(done,dict(seed=s,plan=sha(PLAN),epochs=cfg['epochs'],weights=sha(f),resume=sha(file),width=32))
def validate_naf(s):
    p=modeldir(s);q=obj(p/'done.json')
    check(q==dict(seed=s,plan=sha(PLAN),epochs=30,weights=sha(p/'model.pt'),resume=sha(p/'resume.pt'),width=32))
    return q['weights']
@lru_cache(maxsize=1)
def predictor(s,device='cuda'):
    validate_naf(s);net=build('NAFNet')
    net.load_state_dict(resume(modeldir(s)/'model.pt'));net.to(device).eval()
    @torch.inference_mode()
    def predict(x):
        u=torch.from_numpy(x.copy()).permute(2,0,1).unsqueeze(0).to(device).float()/255
        h,w=x.shape[:2]
        with torch.autocast(device_type=device,dtype=torch.float16,enabled=device=='cuda'):
            y=net(F.pad(u,(0,-w%32,0,-h%32),mode='replicate'))[:,:,:h,:w]
        return np.clip(np.rint(y[0].float().permute(1,2,0).cpu().numpy()*255),0,255).astype('uint8')
    predict.net=net
    return predict
def final(z,points):
    from rg21_score import session,documents,artificial,recipe,export
    from rg_lpips import load
    table={r['doc']:r for r in win.sources() if r['role']=='TEST_SEALED'}
    check(len(table)==500)
    home=work/'official'
    check(not home.exists() and not (V/'test').exists(),'Official run already present')
    token=win.open_once()
    atomic(L/'official_status.json',dict(state='STARTED',freeze=sha(L/'final_freeze.json')))
    pages=win.private_pages(token)
    for r in table.values():win.acquire(r,z,token)
    with session() as readers:
        lp=load().cuda()
        for s in SEEDS:
            arms=recipe(s,True)+list(points.values());naf=predictor(s)
            documents(home,readers,sorted(table),lambda d:win.final_data(token,table[d]),s,arms,lp,naf)
            artificial(home,readers,pages,lambda p:win.render_final(token,p),s,arms,list(range(6)),naf,True)
    export(home,D/'official')
    atomic(L/'official_status.json',dict(state='COMPLETE',DocHighlight_test=500,synthetic_test=2600,freeze=sha(L/'final_freeze.json')))
def local():
    card=win.windows();print(card)
    from rg21_score import validate
    from rg21_freeze import evidence
    from rg21_paper import benchmark,publish
    from rg21_audit import audit
    if (work/'ONCE.json').exists():raise RuntimeError('Single shot consumed. No repeat evaluation.')
    audit();win.sources();work.mkdir(exist_ok=True,parents=True)
    import msvcrt
    with (work/'runner.lock').open('a+b') as handle:
        handle.seek(0);msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        z=win.get_train()
        from rg21_score import pixels,session,inputs
        from rg_synth import val,render,crops
        with session() as readers:
            totals={'PP':0,'Tess':0}
            for i,page in enumerate(val()):
                clean=render(page)
                check(sha(clean.tobytes())==pixels()[i,0],'VAL font/render mismatch')
                for key,rd in readers.items():
                    totals[key]+=sum(r[3] for r in inputs(rd,crops(clean),page))
            check(totals=={'PP':2074,'Tess':2376},'Reader calibration differs from the locked L0')
        for s in SEEDS:
            hashes(s);train(s);gc.collect();torch.cuda.empty_cache()
        points=validate(work/'local-val',D/'local-val',True,predictor)
        benchmark(points,predictor)
        f=evidence()
        atomic(D/'local-val/decision.json',f)
        if not shape(f):
            publish(False);raise SystemExit('HOLD. VAL evidence incomplete or criterion failed. TEST stays sealed.')
        atomic(L/'final_freeze.json',f)
        check(freeze_ready());final(z,points);publish(True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--dry-run',action='store_true');p.add_argument('--smoke-cpu',action='store_true')
    args=p.parse_args()
    if args.dry_run or args.smoke_cpu:
        if not (args.dry_run and args.smoke_cpu):p.error('Use both smoke flags together')
        q=smoke();print(q)
        if sys.platform!='win32':atomic(G/'smoke21.json',q)
    else:local()
if __name__=='__main__':main()
