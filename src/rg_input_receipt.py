"""Reuse untreated-input scores. Identity requires no second reader call."""
from rg_gate import *
def run():
    require1()
    for level in range(6):
        pages={}
        for k in ['PP','Tess']:
            public=T/f'optics_{k}_{level}.csv'
            src=read(public)
            check(len(src)==2400)
            for i in range(120):
                data=obj(V/f'optics_{k}/{level}_{i}.json')
                check(len(data)==20)
                for j,r in enumerate(data):
                    check({name:str(value) for name,value in r.items()}==src[20*i+j])
                    check(r['doc']==f'VAL-{i:03}' and r['slot']==j and r['reader']==k)
                    pages.setdefault(i,[]).append(dict(**r,input_edits=r['edits'],input_blank=r['blank'],input_mse=r['mse']))
        ledger=[]
        for i,rows in pages.items():
            check(len(rows)==40)
            d=V/'exact'/f'Input_{SEEDS[0]}';d.mkdir(exist_ok=True,parents=True)
            lock(d/f'{level}_{i}.json',rows)
            ledger.extend(dict(seed=SEEDS[0],arm='Input',**r) for r in rows)
        save(T/f'exact_Input_{SEEDS[0]}_{level}.csv',ledger)
        print('Untreated',level,len(ledger),flush=True)
if __name__=='__main__':run()
