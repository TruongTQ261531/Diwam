from rg_restore import *
from rg_gate import require1
from rg_input import ids,data
import statistics
def run(a,s):
    require1();old()
    # Same first five IDs of fixed VAL order. Hardware estimates only, no score-based choice.
    path=T/f'bench_{a}_{s}.csv'
    if path.is_file():return
    docs=ids('VAL')[:5];out=[]
    for size in [1024,2048]:
        for j,d in enumerate(docs):
            x=data(d,'VAL',size)[0]
            if j==0:predict(x,a,s)
            st=time.perf_counter();y=predict(x,a,s);ms=(time.perf_counter()-st)*1000
            check(x.shape==y.shape)
            out.append(dict(arm=a,seed=s,size=size,doc=d,cpu_ms=ms,params=parameters(a,s),gpu_ms='',gpu_peak=''))
    save(path,out)
if __name__=='__main__':
    for a in sys.argv[2:]:run(a,int(sys.argv[1]))
