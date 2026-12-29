"""Reference-anchored proxy metrics on new validation only. No strings exported."""
from rg_restore import *
from rg_read import PP,Tess,counts
from rg_gate import require1
from rg_input import data,index,ids
from rg_lpips import load
import re
def regions(ref):
    gray=cv.cvtColor(ref,cv.COLOR_RGB2GRAY)
    src=cv.adaptiveThreshold(gray,255,cv.ADAPTIVE_THRESH_GAUSSIAN_C,cv.THRESH_BINARY_INV,25,12)
    src=cv.morphologyEx(src,cv.MORPH_CLOSE,np.ones((3,11),np.uint8))
    n,_,stats,_=cv.connectedComponentsWithStats(src)
    proposals=[];H,W=gray.shape
    for x,y,w,h,area in stats[1:]:
        if not (10<=h<=60 and 2<=w/h<=7 and .17<=area/(w*h)<=.98):continue
        proposals.append((int(w*h),[max(0,int(x)-3),max(0,int(y)-4),min(W,int(x+w)+3),min(H,int(y+h)+4)]))
    return [b for _,b in sorted(proposals,reverse=True)[:8]]
def get_lines(x,boxes):
    return [x[t:b,l:r] for l,t,r,b in boxes]
def anchor(key,x,y,readers):
    dest=V/'anchors';dest.mkdir(exist_ok=True)
    p=dest/(key+'.json')
    if p.is_file():return obj(p)
    boxes=regions(y);lines=get_lines(y,boxes)
    refs=[]
    if lines:
        pp=readers['PP'](lines,['EN']*len(lines))
        langs=['ZH' if re.search('[\u4e00-\u9fff]',s) else 'EN' for s,c in pp]
        tess=readers['Tess'](lines,langs)
        from rg_read import normalize
        for box,lang,(v,c),(w,u) in zip(boxes,langs,pp,tess,strict=True):
            if v and w and c>=.90 and u>=.75:
                refs.append(dict(box=box,lang=lang,PP=normalize(v,lang),Tess=w))
    checked=dict(doc=key,candidates=len(boxes),accepted=refs)
    if refs:checked['raw']=read_values(readers,refs,x)
    lock(p,checked);return checked
def read_values(readers,refs,x):
    b=get_lines(x,[r['box'] for r in refs])
    return {k:[s for s,_ in rd(b,[r['lang'] for r in refs])] for k,rd in readers.items()}
def proxy(readers,reference,pred,a):
    refs=reference['accepted'];out=[]
    if not refs:return out
    current=reference['raw'] if a=='Input' else read_values(readers,refs,pred)
    for k in readers:
        for i,r in enumerate(refs):
            before=counts(r[k],reference['raw'][k][i],r['lang'])
            after=counts(r[k],current[k][i],r['lang'])
            out.append(dict(reader=k,slot=i,lang=r['lang'],**after,input_edits=before['edits'],
              input_blank=before['blank'],regressed=before['exact']*(1-after['exact']),
              recovered=(1-before['exact'])*after['exact'],initially_exact=before['exact'],
              new_blank=(1-before['blank'])*after['blank']))
    return out
def run(arms,s):
    require1();old()
    from pilot_metrics import ssim,psnr
    scorers={'PP':PP(),'Tess':Tess()};metric=load()
    try:
        for j,d in enumerate(ids('VAL')):
            outputs={a:V/'real_scores'/f'{a}_{s}'/(d+'.json') for a in arms}
            todo=[a for a,v in outputs.items() if not v.is_file()]
            if not todo:continue
            x,y=data(d,'VAL');anchor_data=anchor(d,x,y,scorers)
            with torch.inference_mode():
                for a,pred in variants(x,todo,s):
                    check(pred.shape==y.shape)
                    fields=proxy(scorers,anchor_data,pred,a)
                    l=float(metric(tensors([pred]),tensors([y]),normalize=True).item())
                    images=dict(arm=a,seed=s,doc=d,group=index()[d]['group'],psnr=psnr(pred,y),ssim=ssim(pred,y),
                        lpips=l,ref_candidates=anchor_data['candidates'],accepted=len(anchor_data['accepted']),sha=sha(pred.tobytes()))
                    outputs[a].parent.mkdir(exist_ok=True,parents=True)
                    lock(outputs[a],dict(image=images,fields=fields))
            print('VAL',s,j,d,flush=True)
    finally:
        for v in scorers.values():v.close()
    for a in arms:
        q=[obj(V/'real_scores'/f'{a}_{s}'/(d+'.json')) for d in ids('VAL')]
        save(T/f'real_{a}_{s}.csv',[r['image'] for r in q])
        rows=[dict(arm=a,seed=s,doc=r['image']['doc'],group=r['image']['group'],**f) for r in q for f in r['fields']]
        if rows:save(T/f'proxy_{a}_{s}.csv',rows)
if __name__=='__main__':run(sys.argv[2:],int(sys.argv[1]))
