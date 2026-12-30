"""Instantiate pinned upstream model classes without their trainers or any pretrained weights."""
from rg_base import *
import ast,subprocess
def provision():
    c=V/'catalog';c.mkdir(exist_ok=True)
    for k,r in obj(L/'external.json').items():
        if k not in ['NAFNet_license','naf_norm','naf_arch']:continue
        dst=c/k
        if not dst.exists():
            subprocess.run(['curl','--proto','=https','-fsSL','--retry','2','--max-filesize','256000','-o',str(dst),r['url']],check=True)
        check(sha(dst)==r['sha'],k)
def classes(name,include=None,exclude=(),deps=None):
    import torch,math,numbers,numpy as np
    from einops import rearrange
    from torch import nn
    from torch.nn import functional as F
    src=V/'catalog'/name
    check(sha(src)==obj(L/'external.json')[name]['sha'])
    tree=ast.parse(src.read_text(encoding='utf8'))
    tree.body=[x for x in tree.body if isinstance(x,(ast.ClassDef,ast.FunctionDef))
               and (include is None or x.name in include) and x.name not in exclude]
    module=dict(torch=torch,nn=nn,F=F,numbers=numbers,rearrange=rearrange,np=np,math=math,
                trunc_normal_=nn.init.trunc_normal_,__name__='rg_'+name)
    module.update(deps or {})
    exec(compile(tree,str(src),'exec'),module)
    return module
def build(name):
    provision()
    if name=='NAFNet':
        norm=classes('naf_norm',include=['LayerNormFunction','LayerNorm2d'])
        net=classes('naf_arch',exclude=['NAFNetLocal'],deps={'LayerNorm2d':norm['LayerNorm2d']})
        return net['NAFNet'](width=32,middle_blk_num=12,enc_blk_nums=[2,2,4,8],dec_blk_nums=[2,2,2,2])
    raise KeyError(name)
if __name__=='__main__':provision()
