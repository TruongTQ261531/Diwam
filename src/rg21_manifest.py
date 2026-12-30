"""Derive byte offsets from the previously locked index. Never read a TEST member."""
from rg21_config import *
def main():
    from rg_fetch import pf
    verify()
    span=[]
    for r in read(L/'group_manifest_v2.csv'):
        if r['role'] not in ['TRAIN','VAL','TEST_SEALED']:continue
        folder,d=r['key'].split('/')
        rec=dict(role=r['role'],doc=d,group=r['group'])
        for typ in ['gt','in']:
            k=f'final_500/{folder}/{d}_{typ}.jpg'
            a,b,*_=pf.entries[k]
            rec[typ]=pf.img[k]['sha256_jpeg']
            if typ=='gt':rec.update(start=a,split=b)
            else:check(a==rec['split']+1);rec.update(end=b)
        span.append(rec)
    check(len(span)==2053)
    save(L/'ranges21.csv',span)
    lock(L/'transport21.json',dict(revision=REV,plan=sha(PLAN),split=sha(L/'group_manifest_v2.csv'),
        ranges=sha(L/'ranges21.csv'),start=pf.start.hex(),index=pf.indexsha))
if __name__=='__main__':main()
