"""Full page inference; neither OCR nor reference labels are consumed here."""
from rg_train import old,get,tensors,EXTERNAL
from rg_base import *
from rg_arch_v20 import wrapper
from functools import lru_cache
import torch,cv2 as cv,numpy as np
torch.set_num_threads(1);cv.setNumThreads(1)
FIXED=['Input','CLAHE','LocalContrast','BackgroundDivision']
INTERNAL=['R4','R6','R6Combined','M1','M2','M3','M4']
def rgb(x):
    return np.clip(np.rint(x),0,255).astype('uint8')
def array(t):return rgb(t[0].permute(1,2,0).contiguous().cpu().numpy()*255)
def baseline(x,a):
    if a=='Input':return x.copy()
    if a=='CLAHE':
        lab=cv.cvtColor(x,cv.COLOR_RGB2LAB);lab[:,:,0]=cv.createCLAHE(clipLimit=2,tileGridSize=(8,8)).apply(lab[:,:,0])
        return cv.cvtColor(lab,cv.COLOR_LAB2RGB)
    if a=='LocalContrast':
        d=x.astype('float32')-cv.GaussianBlur(x,(0,0),6)
        return rgb(x+np.clip(.35*d,-24,24))
    if a=='BackgroundDivision':
        env=cv.medianBlur(cv.dilate(x,np.ones((7,7),np.uint8)),21)
        return rgb(245*x.astype('float32')/np.maximum(env,12))
    raise KeyError(a)
def parent(a):
    if a.startswith('wrap_'):return a.split('_')[1]
    if a.startswith('M5'):return 'M4'
    if a=='R6Combined':return 'R6'
    return a
@lru_cache(maxsize=9)
def trained(a,s):return get(a,s)
def parameters(a,s):
    if a.startswith('wrap_'):return parameters('M4',s)+parameters(parent(a),s)
    if a in FIXED:return 0
    return obj(V/'fit'/f'{parent(a)}_{s}'/'done.json')['params']
@torch.inference_mode()
def predict(x,a,s):
    if a.startswith('wrap_'):return next(variants(x,[a],s))[1]
    if a in FIXED:return baseline(x,a)
    p=parent(a);model=trained(p,s)
    if p=='R6':
        _,base=old();return base.project(x,base.field_estimate(x,model),a=='R6Combined')
    if p=='R4':
        mod=old()[0];f,l,h=mod.grid(x)
        return mod.lift(x,f,*mod.maps(model,'context',f,l,h),True)
    u=tensors([x])
    if p in EXTERNAL:
        h,w=x.shape[:2];z=torch.nn.functional.pad(u,(0,-w%32,0,-h%32),mode='replicate')
        return array(model(z)[:,:,:h,:w])
    if a.startswith('M5'):
        _,k,t=a.split('_');return array(model(u,gate=(float(t),float(k)))[0])
    return array(model(u,dual=p!='M1')[0])
def grid():
    q=obj(L/'protocol_v2.json')['method']
    return [f'M5_{k}_{t}' for k in q['kappa'] for t in q['tau']]
@torch.inference_mode()
def variants(x,arms,seed):
    u=tensors([x]);state=None;raw={}
    for a in arms:
        if a.startswith('M5') or a.startswith('wrap_') or a=='M4':
            if state is None:state=trained('M4',seed)(u)[1]
            if a=='M4':yield a,array(state['dual']);continue
            if a.startswith('wrap_'):
                _,base,k,t=a.split('_')
                if base not in raw:raw[base]=tensors([predict(x,base,seed)])
                z=raw[base]
            else:_,k,t=a.split('_');z=state['dual']
            yield a,array(wrapper(u,z,state['d'],float(t),float(k)))
        else:yield a,predict(x,a,seed)
