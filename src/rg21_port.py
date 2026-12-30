"""Portable definitions from this project's DiWaM R4 and R6. Same numerical conventions."""
import cv2 as cv
import numpy as np
import torch
from torch import nn
def grid(im):
    h,w=im.shape[:2]; H,W=(h+7)//8,(w+7)//8
    p=cv.copyMakeBorder(im,0,H*8-h,0,W*8-w,cv.BORDER_REPLICATE)
    gray=cv.cvtColor(p,cv.COLOR_RGB2GRAY)
    kernel=np.ones((8,8),np.uint8)
    return cv.resize(p,(W,H),interpolation=cv.INTER_AREA),cv.erode(gray,kernel,anchor=(0,0))[::8,::8],cv.dilate(gray,kernel,anchor=(0,0))[::8,::8]

def inputs(x,lo,hi,mode):
    u=x.astype(np.float32)/255
    if mode=='plain':
        return np.tile(2*u-1,(1,1,4))
    low=lo.astype(np.float32)/255;high=hi.astype(np.float32)/255
    gray=cv.cvtColor(u,cv.COLOR_RGB2GRAY)
    wide=cv.blur(gray,(51,51)); mid=cv.blur(gray,(11,11))
    tint=u.max(2)-u.min(2)
    # Input-only multiscale statistics. No per-page target normalization.
    return np.dstack([2*u-1,high-low,2*low-1,2*high-1,tint,gray-mid,
                       2*wide-1,mid-wide,cv.blur(high-low,(15,15)),cv.blur(high,(41,41))-wide]).astype(np.float32)

class Exposure(nn.Module):
    def __init__(self):
        super().__init__()
        seq=[]
        for i,d in enumerate((1,2,3,1)):
            seq.append(nn.Conv2d(12,12 if i<3 else 4,3,padding=d,dilation=d))
            if i<3:seq.append(nn.SiLU())
        self.conv=nn.Sequential(*seq)
        nn.init.zeros_(seq[-1].weight);nn.init.zeros_(seq[-1].bias)
    def forward(self,f):
        y=self.conv(f)
        return .60*torch.tanh(y[:,:3]), .60*torch.tanh(y[:,3:4])

def fmt(z):
    return torch.from_numpy(np.ascontiguousarray(z)).permute(0,3,1,2).contiguous(memory_format=torch.channels_last)

def maps(m,mode,x,lo,hi):
    inp=inputs(x,lo,hi,mode)
    d,g=m(fmt(inp[None]))
    return (d[0].permute(1,2,0).contiguous().numpy(),g[0,0].numpy())

def lift(im,x,d,g,detail):
    # Apply a smooth RGB offset with an optional bounded modulation of observed detail.
    h,w=im.shape[:2]
    size=(8*x.shape[1],8*x.shape[0])
    u=im.astype(np.float32)
    offset=cv.resize(255*d,size,interpolation=cv.INTER_LINEAR)[:h,:w]
    if detail:
        # Gain can only act where the estimated correction has evidence of a veil.
        scale=np.clip(-d.mean(2)*9,0,1)*np.clip(g,0,.45)
        gain=cv.resize(scale,size,interpolation=cv.INTER_LINEAR)[:h,:w]
        base=cv.resize(x.astype(np.float32),size,interpolation=cv.INTER_LINEAR)[:h,:w]
        offset+=(u-base)*gain[:,:,None]
    u+=offset
    return np.rint(np.clip(u,0,255,out=u),out=u).astype(np.uint8)

def restore(im,m,mode,detail):
    x,lo,hi=grid(im)
    d,g=maps(m,mode,x,lo,hi)
    return lift(im,x,d,g,detail)

def coarse(x,lo,hi):
    h,w=x.shape[:2]; sz=((w+3)//4,(h+3)//4)
    x=x.astype(np.float32)/255
    a=lo.astype(np.float32)/255;b=hi.astype(np.float32)/255
    def resize(u):return cv.resize(u,sz,interpolation=cv.INTER_AREA)
    # Nearly 32-pixel tiles. Preserve signed variation of the local dark channel relative
    # to its surroundings and include measured intra-cell contrast and chromaticity.
    low=resize(cv.erode(a,np.ones((5,5),np.uint8)))
    high=resize(cv.dilate(b,np.ones((5,5),np.uint8)))
    rgb0=resize(x);gray=cv.cvtColor(rgb0,cv.COLOR_RGB2GRAY)
    saturation=resize(x.max(2)-x.min(2))
    texture=resize(b-a)
    planes=[rgb0,low,high,high-low,texture,saturation]
    for n in [5,19,47]:
        smooth=lambda u:cv.blur(u,(n,n))
        L=smooth(low);U=smooth(high)
        planes+=[L,U,U-L,smooth(texture),smooth(saturation),smooth(gray*gray)-smooth(gray)**2,
            smooth(rgb0)-rgb0]
    return np.dstack(planes).astype(np.float32),rgb0

def basis(data,mu,sd,proj,bias):
    v=np.clip((data-mu)/sd,-4,4)
    h=np.maximum(0,v@proj+bias)
    return np.hstack((np.ones((len(v),1),np.float32),v,h))

def field_estimate(im,parameters):
    f,_=coarse(*grid(im))
    v=basis(f.reshape(-1,f.shape[2]),*[parameters[k] for k in ['mu','sd','proj','bias']])
    offset=(v@parameters['weights']).reshape(f.shape[0],f.shape[1],3)
    return cv.GaussianBlur(np.clip(offset,0,.50),(5,5),.90)

def project(im,off,protect):
    h,w=im.shape[:2]
    full=cv.resize(off*255,(w,h),interpolation=cv.INTER_LINEAR)
    z=cv.subtract(im,full,dtype=cv.CV_32F)
    if protect:
        # Weak denoising of flat patches plus bounded text contrast only for measured veil.
        # Modulation works on existing detail. The model cannot emit replacement symbols.
        y=cv.cvtColor(im,cv.COLOR_RGB2GRAY)
        grad=cv.absdiff(cv.dilate(y,None),cv.erode(y,None))
        blend=np.maximum(0,1-grad.astype('float32')/24)*.5
        blur=cv.GaussianBlur(im,(3,3),.85)
        gain=cv.resize(np.clip((off.mean(2)-.025)*1.7,0,.30),(w,h))
        bg=cv.blur(y,(17,17))
        texture=cv.subtract(y,bg,dtype=cv.CV_32F)*gain
        del grad,gain,bg
        for j in range(3):
            z[:,:,j]+=texture+blend*cv.subtract(blur[:,:,j],im[:,:,j],dtype=cv.CV_32F)
    return np.rint(np.clip(z,0,255,out=z),out=z).astype('uint8')
