from rg_arch_v20 import *
import inspect
torch.manual_seed(20261228);torch.set_num_threads(1)
m=RGDIPR();n=sum(q.numel() for q in m.parameters());assert n<2_000_000
x=torch.rand(2,3,129,157);clean=torch.rand_like(x);x[1]=clean[1]
for k in range(1,5):
    m.zero_grad();out,a=m(x,dual=k>=2)
    assert out.shape==x.shape and 0<=out.min()<=out.max()<=1
    assert .35<=a['M'].min()<=a['M'].max()<=1 and 0<=a['S'].min()<=a['S'].max()<=.60
    loss=objective(out,clean,a,k,torch.tensor([False,k==4]));loss.backward()
    assert all(torch.isfinite(t.grad).all() for t in m.parameters())
    assert torch.equal(wrapper(x,x,a['d'],.04,32),x)
    print('M',k,n,float(loss.detach()))
p=torch.ones((1,1,8,8))
assert not torch.count_nonzero(gate_score(p,0*p,p))
assert floor(.5*x,clean).isfinite() and torch.allclose(floor(x,clean),floor(1-x,1-clean),atol=2e-6)
assert 'ocr' not in inspect.getsource(RGDIPR).lower()
print('All functional checks passed on fixtures only')
