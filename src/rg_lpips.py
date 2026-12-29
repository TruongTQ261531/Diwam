"""LPIPS v0.1 AlexNet. Use vendor hash prefix and full local provenance digest."""
from rg_base import *
def load():
    import torch,lpips
    cache=V/'torch/hub/checkpoints';cache.mkdir(parents=True,exist_ok=True)
    os.environ['TORCH_HOME']=str(V/'torch')
    model=cache/'alexnet-owt-7be5be79.pth'
    if not model.exists():
        torch.hub.download_url_to_file('https://download.pytorch.org/models/'+model.name,str(model),hash_prefix='7be5be79',progress=False)
    check(sha(model).startswith('7be5be79'))
    calibration=P(lpips.__file__).parent/'weights/v0.1/alex.pth'
    lock(L/'lpips.json',dict(checkpoint=sha(model),calibration=sha(calibration),net='alex',version='0.1'))
    return lpips.LPIPS(net='alex',verbose=False).eval()
if __name__=='__main__':
    import torch
    m=load()
    x=torch.full((1,3,128,128),.5)
    print('LPIPS identity',m(x,x,normalize=True).item())
