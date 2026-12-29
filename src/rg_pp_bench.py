from rg_read import *
from rg_synth import render,crops,val
os.environ['RG_DNN']='1'
pp=PP()
try:
    check_rows=[]
    for i,page in enumerate(val()):
        if i==3:break
        images=crops(render(page));start=time.monotonic()
        out=pp(images,[r['lang'] for r in page])
        elapsed=time.monotonic()-start
        old=obj(V/'clean_PP'/f'{i}.json')
        matched=sum(all(prior[k]==v for k,v in counts(r['truth'],text,r['lang']).items()) for r,prior,(text,_) in zip(page,old,out,strict=True))
        check_rows.append(dict(page=i,fields=len(page),matched=matched,wall_s=elapsed))
        print(check_rows[-1],flush=True)
    save(G/'PP_speed.csv',check_rows)
finally:pp.close()
