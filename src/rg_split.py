"""Conservative connected components. Only pre-existing metadata for sealed TEST."""
from rg_base import *
from collections import defaultdict
import numpy as np,cv2 as cv
cv.setNumThreads(1)
def feature_edges(ids):
    paths=[V/'features'/f'{d}.npz' for d in ids]
    data=[]
    for p in paths:
        with np.load(p,allow_pickle=False) as a:data.append((a['z'],a['ph']))
    z=np.stack([x[0] for x in data]);ph=np.stack([x[1] for x in data]).copy().view(np.uint64).reshape(len(ids),4)
    a=z.reshape(len(ids),-1)
    sim=np.maximum.reduce([a@np.rot90(z,i,axes=(2,3)).reshape(a.shape).T for i in range(4)])/a.shape[1]
    dist=np.minimum.reduce([np.bitwise_count(ph[:,0,None]^ph[None,:,i]) for i in range(4)])
    candidates=set(); edges=[]
    for i in range(len(ids)):
        for j in set(np.argsort(-sim[i])[:9])|set(np.argsort(dist[i])[:9]):
            if i!=j:candidates.add(tuple(sorted((i,int(j)))))
    for i,j in zip(*np.where(np.triu((sim>.90)|(dist<=6),1))):
        edges.append((ids[i],ids[j],'phash' if dist[i,j]<=6 else 'layout'))
    from functools import lru_cache
    @lru_cache(None)
    def get(i):
        with np.load(paths[i],allow_pickle=False) as f:return f['xy'],f['des']
    print(stamp(),'SIFT proposals',len(candidates),flush=True)
    for count,(i,j) in enumerate(sorted(candidates)):
        if count%1000==0:print(stamp(),'SIFT index',count,flush=True)
        p,d=get(i);q,e=get(j)
        if min(len(d),len(e))<8:continue
        good=[m for m,n in cv.BFMatcher().knnMatch(d,e,k=2) if m.distance<.72*n.distance]
        if len(good)<12:continue
        x=p[[m.queryIdx for m in good]];y=q[[m.trainIdx for m in good]]
        H,mask=cv.findHomography(x,y,cv.RANSAC,3,maxIters=300)
        if H is not None and mask.sum()>=12:
            ok=mask.ravel().astype(bool)
            if min(cv.contourArea(cv.convexHull(k[ok])) for k in (x,y))>=.06*384**2:
                edges.append((ids[i],ids[j],'SIFT'))
    return edges,len(candidates)
def run():
    rows=read(OLD/'group_manifest.csv');images=read(OLD/'data_manifest.csv')
    old={x['doc'] for x in read(OLD/'advance/locks/roles.csv')+read(OLD/'advance/locks/roles_B.csv')}
    prior=[r['source_id'] for r in rows if r['official_split']=='train']
    verified=read(G/'verified.csv')
    check(len(old)==128 and len(verified)==len(set(prior))==1701 and {r['doc'] for r in verified}==set(prior))
    check(all(sha(V/'features'/(r['doc']+'.npz'))==r['feature_sha'] for r in verified))
    ref={r[k]:r['official_split']+'/'+r['source_id'] for r in rows for k in ['reference','input']}
    parent={n:n for n in set(ref.values())};links=[]
    def root(k):
        while parent[k]!=k:
            parent[k]=parent[parent[k]];k=parent[k]
        return k
    def join(a,b,kind):
        if a!=b:
            links.append(dict(first=a,second=b,kind=kind))
            u,v=sorted([root(a),root(b)]);parent[v]=u
    groups=defaultdict(list)
    for r in rows:groups['old'+r['candidate_group']].append(ref[r['reference']])
    for x in images:
        for typ in ['sha256_jpeg','sha256_bgr8']:groups[typ+x[typ]].append(ref[x['key']])
    for g in groups.values():
        for k in g[1:]:join(g[0],k,'hash_or_archived_group')
    for r in read(OLD/'quarantine_edges.csv'):join(ref[r['reference_a']],ref[r['reference_b']],'archived_suspect')
    for r in read(OLD/'advance/logs/edges_B.csv'):
        if r['flag']=='1':join('train/'+r['ref1'],'train/'+r['ref2'],'prior_SIFT')
    edges,neighbors=feature_edges(sorted(prior,key=int))
    for a,b,typ in edges:join('train/'+a,'train/'+b,typ)
    components=defaultdict(list)
    for n in parent:components[root(n)].append(n)
    rejected={root(n) for n in parent if n.startswith('test/') or n[6:] in old}
    candidates=sorted(set(components)-rejected,key=lambda g:sha(('RG-v2'+g).encode()))
    counts=np.cumsum([0]+[len(components[k]) for k in candidates])
    split=int(np.argmin(np.abs(counts-.8*counts[-1])))
    fit=set(candidates[:split]);val=set(candidates[split:])
    role={k:('TEST_SEALED' if k.startswith('test/') else 'PRIOR_HELD' if k[6:] in old else
        'QUARANTINE' if root(k) in rejected else 'TRAIN' if root(k) in fit else 'VAL') for k in parent}
    check(all(root(x['first'])==root(x['second']) for x in links))
    records=[dict(key=k,group=root(k),role=role[k]) for k in sorted(parent)]
    save(L/'group_manifest_v2.csv',records);save(L/'edges_v2.csv',links)
    audit(records,links)
    sizes={y:sum(r['role']==y for r in records) for y in sorted(set(role.values()))}
    lock(L/'split_lock_v2.json',dict(protocol=sha(L/'protocol_v2.json'),sizes=sizes,verified=sha(G/'verified.csv'),
        groups=sha(L/'group_manifest_v2.csv'),links=sha(L/'edges_v2.csv'),phash_pairs=len(prior)*(len(prior)-1)//2,
        sift_candidates=neighbors,detected_cross_edges=0,test_content_checked=False,
        scope='Archived test exclusion metadata only. No certification of unseen content or provenance. TRAIN text similarity via local SIFT and layout, not exhaustive transcription matching.'))
    print(sizes)
def audit(records,edges):
    d={r['key']:r for r in records};check(len(d)==len(records)==2201)
    live={'TRAIN','VAL','TEST_SEALED'}
    for e in edges:
        a,b=d[e['first']],d[e['second']]
        check(a['group']==b['group'] and not ({a['role'],b['role']}<=live and a['role']!=b['role']))
    q={r['group'] for r in records if r['role'] in ('PRIOR_HELD','QUARANTINE','TEST_SEALED')}
    tr={r['group'] for r in records if r['role']=='TRAIN'};va={r['group'] for r in records if r['role']=='VAL'}
    check(tr and va and tr.isdisjoint(va) and q.isdisjoint(tr|va))
    check(sum(r['role']=='TEST_SEALED' for r in records)==500 and sum(r['role']=='PRIOR_HELD' for r in records)==128)
if __name__=='__main__':run()
