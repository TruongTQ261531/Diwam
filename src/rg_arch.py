"""RG-DIPR 2.1. Fixed-grid R6 residuals and an OCR-independent gate."""
import numpy as np
import cv2 as cv
import torch.nn.functional as F
from rg21_port import grid,coarse,basis
def box(t,k):
    t=F.avg_pool2d(t,(1,k),1,(0,k//2),count_include_pad=False)
    return F.avg_pool2d(t,(k,1),1,(k//2,0),count_include_pad=False)
def clip8(x):
    return np.rint(np.clip(x,0,255,out=x),out=x).astype('uint8')
def offset(z,ridge):
    f,_=coarse(z[:,:,:3],z[:,:,3],z[:,:,4])
    b=basis(f.reshape(-1,f.shape[-1]),*[ridge[k] for k in ['mu','sd','proj','bias']])
    off=(b@ridge['weights']).reshape(*f.shape[:2],3)
    return cv.GaussianBlur(np.clip(off,0,.5),(5,5),.9)
def features(z,off):
    # Resize cell envelopes from the entire page, never from a training crop.
    s=cv.resize(z,(128,128),interpolation=cv.INTER_LINEAR).astype(np.float32)/255
    r=cv.resize(off,(128,128))
    lo=s[:,:,3].copy();hi=s[:,:,4].copy()
    low=cv.erode(lo,None)
    high=cv.medianBlur(cv.dilate(hi,None),3)
    u=s[:,:,:3].copy()
    lum=cv.cvtColor(u,cv.COLOR_RGB2GRAY)
    mean=r.mean(2)
    b=cv.blur(low,(13,13))
    bg=cv.blur(high,(17,17))
    one=np.ones_like(lo)
    fields=np.stack([one,mean,mean**2,low,b,low-b,high,bg,lum,cv.blur(lum,(13,13)),
        (lum-bg)*mean,np.maximum(0,high-.94),hi-lo,r[:,:,0]-mean,r[:,:,2]-mean],2)
    return fields,r,u,hi-lo
def smooth_risk(field):
    v=cv.GaussianBlur(field.mean(2),(9,9),2.5)
    return np.clip(np.abs(v-np.median(v))+.6*np.maximum(0,v),0,1)
def gate(x,out,d,kappa,tau):
    g=1/(1+np.exp(np.clip(kappa*(tau-d),-75,75)))
    h,w=x.shape[:2]
    g=cv.resize(g,(w,h))
    return clip8(x+cv.subtract(out,x,dtype=cv.CV_32F)*g[:,:,None])
def finish(x,field,dual,detail):
    h,w=x.shape[:2]
    corrected=cv.subtract(x,cv.resize(field*255,(w,h)),dtype=cv.CV_32F)
    if not dual:return clip8(corrected)
    y=cv.cvtColor(x,cv.COLOR_RGB2GRAY)
    yl=cv.resize(y,((w+1)//2,(h+1)//2),interpolation=cv.INTER_AREA)
    gx=cv.convertScaleAbs(cv.Sobel(yl,cv.CV_16S,1,0,ksize=3),alpha=.25)
    gy=cv.convertScaleAbs(cv.Sobel(yl,cv.CV_16S,0,1,ksize=3),alpha=.25)
    dark=cv.subtract(cv.medianBlur(cv.dilate(yl,None),3),yl)
    alpha=np.minimum(1,cv.max(dark,cv.max(gx,gy)).astype(np.float32)/18)
    alpha=cv.resize(alpha,(w,h))
    # Separate visual and text residuals, combined without materializing two RGB paths.
    flat=(1-alpha)*.57
    blur=cv.GaussianBlur(x,(3,3),.83)
    gain=np.clip((field.mean(2)-.025)*1.7,0,.30)
    boost=cv.subtract(y,cv.blur(y,(17,17)),dtype=cv.CV_32F)*cv.resize(gain,(w,h))
    stroke=np.clip(boost*(1+detail),-32,32)*alpha
    for j in range(3):
        corrected[:,:,j]+=stroke+flat*cv.subtract(blur[:,:,j],x[:,:,j],dtype=cv.CV_32F)
    return clip8(corrected)
def fast(x,ridge,model,arms):
    z=np.dstack(grid(x))
    f,r,_,_=features(z,offset(z,ridge))
    for arm in arms:
        name='M4' if arm=='M5' else arm
        w=model[name]
        residual=np.clip(f@w[:-1],-.06,.06)
        field=np.clip(r+cv.blur(residual,(5,5)),-.04,.55)
        yield arm,finish(x,field,name!='M1',float(w[-1,0])),smooth_risk(field)
