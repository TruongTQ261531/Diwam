"""Image-only VAL diagnostics. No decisions or CER claims. Uses the complete fixed roster."""
from rg_restore import *
from rg_gate import require1
from rg_input import ids,data,index
def run(s,arms):
    require1();old()
    from pilot_metrics import psnr,ssim
    from real import audit_pair
    for j,d in enumerate(ids('VAL')):
        out={a:V/'image_pass'/f'{a}_{s}'/(d+'.json') for a in arms}
        todo=[a for a in arms if not out[a].exists()]
        if not todo:continue
        x,y=data(d,'VAL')
        for a,pred in variants(x,todo,s):
            path=out[a];path.parent.mkdir(parents=True,exist_ok=True)
            rec=dict(arm=a,seed=s,doc=d,group=index()[d]['group'],psnr=psnr(pred,y),ssim=ssim(pred,y),sha=sha(pred.tobytes()))
            if a=='Input':
                tracks,shift,residual=audit_pair(x,y)
                rec.update(tracks=tracks,shift=float(shift) if shift is not None else None,
                           residual95=float(residual) if residual is not None else None)
                rec.update(up=psnr(x[:-1],y[1:]),down=psnr(x[1:],y[:-1]),left=psnr(x[:,:-1],y[:,1:]),right=psnr(x[:,1:],y[:,:-1]))
            lock(path,rec)
        if j%10==0:print(stamp(),j,flush=True)
    for a in arms:
        save(T/f'image_{a}_{s}.csv',[obj(V/'image_pass'/f'{a}_{s}'/(d+'.json')) for d in ids('VAL')])
if __name__=='__main__':
    seed=int(sys.argv[1]);pending=sys.argv[2:]
    # Finish complete rosters for the lightweight references independently of the long grid sweep.
    # M2 and M3 may already have their own diagnostic workers. Always check all receipts.
    families=[{'R4','R6','R6Combined'},set(grid())|{'M4'},set(pending)]
    for family in families:
        group=[a for a in pending if a in family and not (T/f'image_{a}_{seed}.csv').exists()]
        if group:
            print(stamp(),'Full roster',group,flush=True)
            run(seed,group)
        pending=[a for a in pending if a not in family]
