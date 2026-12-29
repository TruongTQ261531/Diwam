"""Mask-free RG-DIPR. Tensor convention NCHW RGB [0,1]. No reader or target in forward()."""
import torch
import torch.nn as nn
import torch.nn.functional as F

def box(x,k):
    return F.avg_pool2d(x,k,stride=1,padding=k//2,count_include_pad=False)
def expand(x,ref):
    return F.interpolate(x,ref.shape[-2:],mode='bilinear',align_corners=False)
def intensity(x):
    return .299*x[:,0:1]+.587*x[:,1:2]+.114*x[:,2:3]
def gradient(x):
    a=F.pad(x,(1,1,1,1),mode='replicate')
    return torch.stack([(a[:,:,1:-1,2:]-a[:,:,1:-1,:-2]).abs(),(a[:,:,2:,1:-1]-a[:,:,:-2,1:-1]).abs(),
        .7071*(a[:,:,2:,2:]-a[:,:,:-2,:-2]).abs(),.7071*(a[:,:,2:,:-2]-a[:,:,:-2,2:]).abs()]).amax(0)
def delta(x):
    return x-box(x,7)
def median(x):
    return x.flatten(2).median(-1).values[:,:,None,None]
def gate_score(m,s,paper):
    # Only coarse smoothed fields and predicted background headroom enter the risk map.
    m,s=box(m,5),box(s,5)
    distance=((m-median(m)).abs()/median(m).clamp_min(.35)+(s-median(s)).abs()/median(paper).clamp_min(.1))
    headroom=(1-(median(paper)*m+s)).clamp_min(0)
    sat=torch.exp(-headroom/.05)
    return (distance*(1+sat)+.3*(1-m+s)*sat).mean(1,keepdim=True).clamp(0,1)
def wrapper(x,restored,score,tau,kappa):
    g=expand(torch.sigmoid(kappa*(score-tau)),x)
    return torch.lerp(x,restored,g).clamp(0,1)
def field_features(x):
    # 8px grid plus page-level context from the complete low-resolution envelope
    h,w=x.shape[-2:]
    u=F.pad(x,(0,-w%8,0,-h%8),mode='replicate')
    z=F.avg_pool2d(u,8,8);y=intensity(u)
    hi=F.max_pool2d(y,8,8);lo=-F.max_pool2d(-y,8,8)
    paper=F.max_pool2d(hi,5,1,2)
    paper=F.pad(paper,(1,1,1,1),mode='replicate').unfold(2,3,1).unfold(3,3,1).flatten(-2).median(-1).values
    gray=intensity(z)
    return torch.cat([z,lo,hi,hi-lo,paper,median(paper).expand_as(paper),gray-box(gray,5),
        gray-box(gray,15),paper-box(paper,31),z.amax(1,keepdim=True)-z.amin(1,keepdim=True)],1),paper

class RGDIPR(nn.Module):
    def __init__(self):
        super().__init__()
        layers=[]
        for i,d in enumerate([1,2,4,2,1]):
            layers.extend([nn.Conv2d(12 if i==0 else 32,32,3,dilation=d,padding=d),nn.SiLU()])
        self.net=nn.Sequential(*layers,nn.Conv2d(32,11,1))
        nn.init.zeros_(self.net[-1].weight);nn.init.zeros_(self.net[-1].bias)
        with torch.no_grad():self.net[-1].bias[:6].fill_(-3)
    def forward(self,x,dual=True,gate=None,features=None):
        f,paper=field_features(x) if features is None else features
        z=self.net(f)
        m=1-.65*z[:,:3].sigmoid();s=.60*z[:,3:6].sigmoid()
        residual=.06*z[:,6:9].tanh()*torch.sigmoid(20*(s+paper*m-.92))
        field=((x-expand(s,x))/expand(m,x)+expand(residual,x)).clamp(0,1)
        score=gate_score(m,s,paper)
        if dual:
            y=intensity(x);ink=expand(paper,x)-y
            strength=gradient(y)+ink.relu()
            alpha=torch.sigmoid(16*(strength-.11))
            flat=1-gradient(y).mul(6).clamp(0,1)
            smooth=box(field,3)
            visual=field+flat*(.45*expand(z[:,9:10].sigmoid(),x)*(smooth-field)+.025*(intensity(smooth)-smooth))
            detail=(.45*expand(z[:,10:11].sigmoid(),x)*delta(intensity(field))).clamp(-.07,.07)
            text=(field+detail).clamp(0,1)
            yout=torch.lerp(visual,text,alpha).clamp(0,1)
        else:yout=field
        final=wrapper(x,yout,score,*gate) if gate is not None else yout
        return final,dict(M=m,S=s,residual=residual,field=field,dual=yout,d=score)
def smooth(t):
    return (t[:,:,1:]-t[:,:,:-1]).square().mean()+(t[:,:,:,1:]-t[:,:,:,:-1]).square().mean()
def structural(x,y):
    # differentiable local SSIM surrogate used only in training
    a,b=box(x,7),box(y,7)
    return (((2*a*b+.01**2)*(2*(box(x*y,7)-a*b)+.03**2))/
            ((a*a+b*b+.01**2)*(box(x*x+y*y,7)-a*a-b*b+.03**2))).mean()
def floor(x,y):
    gt=intensity(y);edge=(gradient(gt)>.08).to(gt.dtype)
    return (edge*(delta(gt).abs()-delta(intensity(x)).abs()).relu()).sum()/edge.sum().clamp_min(1)
def objective(x,y,aux,level,identity):
    reg=smooth(aux['M'])+smooth(aux['S'])
    cost=((x-y).square()+1e-6).sqrt().mean()+.15*(1-structural(x,y))+.03*reg+.08*aux['residual'].abs().mean()
    if level>=3:cost=cost+.2*floor(x,y)
    if level>=4 and identity.any():cost=cost+(x[identity]-y[identity]).abs().mean()
    return cost
