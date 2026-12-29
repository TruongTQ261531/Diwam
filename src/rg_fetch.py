"""Pinned Quick Open RAR5. Retrieve only missing TRAIN pairs. Never read a TEST member."""
from rg_base import *
import concurrent.futures as cf,threading,shutil
import cv2 as cv,numpy as np
cv.setNumThreads(1)
legacy()
for line in (OLD/'real/logs/prerequisites.txt').read_text().splitlines():
    h,k=line.split();check(sha(k)==h)
import pilot_fetch as pf
check(__debug__ and REV==pf.rev and sha(pf.out/'index')==pf.indexsha)
pf.entries=pf.idx((pf.out/'index').read_bytes());pf.start=(pf.out/'start').read_bytes()
check(sha(pf.start)==next(r['sha256'] for r in pf.tx if r['name']=='real/start'))
check(set(pf.entries)==set(pf.img))
train=sorted(k for k in pf.entries if '/train/' in k and k.endswith('_in.jpg'))
check(len(train)==1701 and sum('/test/' in k for k in pf.entries)==1000)
for name in ('train','parts','checked','features','sealed'): (V/name).mkdir(exist_ok=True)
(V/'sealed').chmod(0o500)
mx=threading.Lock();usage=G/'transfer.jsonl'
def feature(d,x):
    im=cv.cvtColor(cv.resize(x,(384,384),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY)
    layout=np.stack([cv.resize(z,(24,24),interpolation=cv.INTER_AREA).astype('float32') for z in [im,cv.Canny(im,45,105)]])
    z=(layout-layout.mean((1,2),keepdims=True))/np.maximum(layout.std((1,2),keepdims=True),1)
    thumb=cv.resize(im,(32,32),interpolation=cv.INTER_AREA).astype('float32')
    bits=[]
    for i in range(4):
        v=cv.dct(np.rot90(thumb,i).copy())[:8,:8].ravel()
        bits.append(np.packbits(v>np.median(v[1:])))
    pts,des=cv.SIFT_create(nfeatures=280,contrastThreshold=.03).detectAndCompute(im,None)
    if des is None:des=np.zeros((0,128),np.float32)
    np.savez(V/'features'/(d+'.npz'),z=z,ph=bits,xy=np.float32([p.pt for p in pts]),des=des)
def work(k):
    d=P(k).stem.split('_')[0];receipt=V/'checked'/(d+'.json')
    gt=k.replace('_in','_gt');keys=[gt,k]
    a,e,*_=pf.entries[gt];u,b,*_=pf.entries[k];check(e+1==u and b-a<30000000 and '/train/' in gt)
    old=(pf.out/gt).exists()
    paths=[(pf.out/key if old else V/'train'/P(key).name) for key in keys]
    if receipt.exists():
        q=obj(receipt)
        for key,p in zip(keys,paths):check(sha(p)==pf.img[key]['sha256_jpeg'])
        check(q['feature_sha']==sha(V/'features'/(d+'.npz')))
        return q
    arc=V/'parts'/(d+'.rar')
    if not old:
        check(shutil.disk_usage(V).free>3*2**30,'disk guard')
        name='v2/parts/'+d+'.bin';tmp=OLD/'private'/name
        for trial in range(3):
            rec=pf.retrieve(name,pf.root+'DocHighlight.rar',(a,b))
            with mx:log(usage,dict(doc=d,start=a,end=b,bytes=rec['bytes'],http=rec['http'],status=rec['curl'],ok=rec['ok'],digest=rec['sha256']))
            if rec['ok']:break
            if rec['http'] in ['403','401']:raise RuntimeError('Access '+rec['http'])
            time.sleep(1+trial)
        check(rec['ok'],'range failed '+d)
        arc.write_bytes(pf.start+tmp.read_bytes()+bytes.fromhex('1d77565103050400'))
        tmp.unlink()
        pair=dict(pf.readrar(arc,keys))
    dims=None
    for key,p in zip(keys,paths):
        data=p.read_bytes() if old else pair[key]
        r=pf.img[key];check(sha(data)==r['sha256_jpeg'])
        im=cv.imdecode(np.frombuffer(data,np.uint8),cv.IMREAD_COLOR|cv.IMREAD_IGNORE_ORIENTATION)
        check(im.shape==(int(r['height']),int(r['width']),3) and sha(im.tobytes())==r['sha256_bgr8'])
        if dims is None:dims=im.shape;feature(d,im)
        check(dims==im.shape)
        if not p.exists():
            with p.open('xb') as f:f.write(data)
        check(sha(p)==r['sha256_jpeg'])
    q=dict(doc=d,existing=int(old),start=a,end=b,gt=pf.img[gt]['sha256_jpeg'],source=pf.img[k]['sha256_jpeg'],feature_sha=sha(V/'features'/(d+'.npz')))
    lock(receipt,q)
    if arc.exists():arc.unlink()
    return q
if __name__=='__main__':
    failed=[];out=[]
    with cf.ThreadPoolExecutor(6) as pool:
        jobs={pool.submit(work,k):k for k in train}
        for f in cf.as_completed(jobs):
            try:out.append(f.result())
            except Exception as exc:
                log(G/'transfer_failures.jsonl',dict(key=jobs[f],reason=str(exc)[:100]));failed.append(jobs[f])
                if len(failed)>=10 and len(out)<100:
                    for j in jobs:j.cancel()
                    break
            if len(out)%50==0:print(stamp(),len(out),'verified',len(failed),'errors',flush=True)
    if out:save(G/'verified.csv',sorted(out,key=lambda r:int(r['doc'])))
    check(len(out)==1701,'incomplete TRAIN manifest')
