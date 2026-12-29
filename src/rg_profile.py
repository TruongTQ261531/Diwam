"""Preflight cost with zero fixtures, never image evidence. Count executed Conv2d and Linear MACs."""
from rg_base import *
import torch,numpy as np,resource,traceback
from rg_external import build
from rg_arch import RGDIPR
torch.set_num_threads(1)
def run(name):
    # Parameter counts from actual constructor with meta tensors where supported.
    d=V/'profile';d.mkdir(exist_ok=True)
    src=sha(ROOT/'src/rg_external.py');h=sha(ROOT/'src/rg_arch.py')
    if (d/(name+'.json')).exists():return
    torch.manual_seed(20261228)
    model=RGDIPR() if name=='M5' else build(name)
    model.eval()
    params=sum(p.numel() for p in model.parameters());mac=[0];handles=[]
    for layer in model.modules():
        if isinstance(layer,(torch.nn.Conv2d,torch.nn.Linear)):
            def calc(m,inp,out):
                mac[0]+=out.numel()*m.weight[0].numel()
            handles.append(layer.register_forward_hook(calc))
    side=256 if name=='ShadowRefiner' else 128
    def predict(x):
        return model(x,gate=(.12,32))[0] if name=='M5' else model(x)
    x=torch.full((1,3,side,side),.5)
    with torch.inference_mode():
        t=time.process_time();y=predict(x);elapsed=time.process_time()-t
        check(y.shape==x.shape and torch.isfinite(y).all(),name)
    for hook in handles:hook.remove()
    cfg=dict(arm=name,params=params,fixture_side=side,fixture_cpu=elapsed,conv_linear_gflops=2*mac[0]/1e9,
             memory_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,adapter=src,model=h)
    print(cfg,flush=True)
    lock(d/(name+'.json'),cfg)
if __name__=='__main__':
    for name in sys.argv[1:]:
        try:run(name)
        except Exception:traceback.print_exc()
