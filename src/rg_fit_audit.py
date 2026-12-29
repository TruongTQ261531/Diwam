"""Read private files to publish numerical fit receipts only. Never exports tensors or OCR."""
from rg_base import *
import random
def run():
    if not (G/'training.jsonl').exists():return
    import numpy as np
    flagmap={}
    summaries=[]
    for line in (G/'training.jsonl').read_text().splitlines():
        q=json.loads(line)
        if q['status']!='COMPLETE':continue
        a,s=q['arm'],q['seed']
        folder=V/'fit'/f'{a}_{s}'
        check(datetime.datetime.fromisoformat(q['utc']).utcoffset()==datetime.timedelta(0))
        check(obj(folder/'done.json')=={k:v for k,v in q.items() if k!='utc'})
        path=folder/('coefficients.npz' if a=='R6' else 'model.pt')
        check(sha(path)==q['weights'])
        schedule=sorted(r['key'][6:] for r in read(L/'group_manifest_v2.csv') if r['role']=='TRAIN')
        random.Random(s).shuffle(schedule)
        order=sha(json.dumps(schedule).encode())
        check(q.get('schedule',order)==order and q['protocol']==sha(L/'protocol_v2.json') and q['split']==sha(L/'split_lock_v2.json'))
        n=''
        if a=='M4':
            f=T/f'identity_draws_{s}.csv'
            fingerprints=obj(V/'patches.json');draws=[]
            for pos,d in enumerate(schedule):
                p=V/'patch'/f'{d}.npz'
                check(sha(p)==fingerprints[d])
                with np.load(p,allow_pickle=False) as z:
                    draws.append(dict(doc=d,position=pos,seed=s,identity=int(z['flags'][SEEDS.index(s)])))
            n=sum(r['identity'] for r in draws);save(f,draws)
        summaries.append(dict(arm=a,seed=s,n=len(schedule),steps=q['steps'],identity_draws=n,order=order,
             model_sha256=q['weights'],split=q['split'],protocol=q['protocol']))
    if summaries:save(G/'fit_audit.csv',summaries)
if __name__=='__main__':run()
