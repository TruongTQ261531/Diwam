"""Pinned, user-local tools. No installation into Program Files or general extraction of the data archive."""
from rg21_config import *
import subprocess as sp, shutil, tempfile, zipfile, urllib.request, contextlib, time
from functools import lru_cache
import numpy as np,cv2 as cv
BUNDLE='DiWaM-v21-private.zip'
def windows():
    import torch
    check(not V.is_relative_to(ROOT) and sys.platform=='win32' and sys.getwindowsversion().build>=22000 and torch.cuda.is_available(),'Requires Windows 11 and CUDA')
    card=torch.cuda.get_device_properties(0)
    check('RTX 3050' in card.name and 5.5<=card.total_memory/2**30<=6.5,'Requires RTX 3050 6 GB')
    return card
def sources():
    verify();t=obj(L/'transport21.json')
    check(t['plan']==sha(PLAN) and t['ranges']==sha(L/'ranges21.csv') and t['split']==sha(L/'group_manifest_v2.csv') and t['revision']==REV)
    rows=read(L/'ranges21.csv')
    expected={(z['role'],z['key'].split('/')[1],z['group']) for z in read(L/'group_manifest_v2.csv') if z['role'] in ['TRAIN','VAL','TEST_SEALED']}
    check(len(rows)==2053 and {(r['role'],r['doc'],r['group']) for r in rows}==expected)
    return rows
def unpack():
    info=obj(L/'private21.json')
    needed=info['payload']
    missing=[k for k,h in needed.items() if not (V/k).exists() or sha(V/k)!=h]
    if missing:
        z=next((p/BUNDLE for p in [P.home()/'Downloads',ROOT.parent,ROOT] if (p/BUNDLE).is_file()),None)
        check(z and sha(z)==info['sha256'],'Place the original private companion ZIP in Downloads')
        with zipfile.ZipFile(z) as f:
            check(set(f.namelist())==set(needed))
            for k in missing:
                dst=V/k
                check(dst.resolve().is_relative_to(V) and not dst.exists(),'Unexpected or modified private file')
                b=f.read(k);check(sha(b)==needed[k]);dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
    import rg_synth as syn
    syn.FONTS=[str(V/'fonts'/P(f).name) for f in syn.FONTS]
    check([sha(p) for p in syn.FONTS]==obj(L/'synthetic.json')['fonts'])
    os.environ['RG_TESSDATA']=str(V/'tessdata')
    os.environ['RG_PP_PYTHON']=str(V/'paddle/Scripts/python.exe')
def pull(url,hashval,dst):
    if not dst.exists():
        tmp=dst.with_suffix('.part')
        sp.run(['curl.exe','--proto','=https','-fsSL','--retry','4','-o',str(tmp),url],check=True)
        check(sha(tmp)==hashval);os.replace(tmp,dst)
    check(sha(dst)==hashval)
def provision():
    # Checksums in Microsoft winget-pkgs for 7zip.7zip 25.01 and tesseract-ocr.tesseract 5.5.0.20241111.
    b=V/'tools';b.mkdir(exist_ok=True)
    msi=b/'7z.msi';exe=b/'ocr.exe'
    pull('https://7-zip.org/a/7z2501-x64.msi','e7eb0b7ed5efa4e087b7b17f191797f7af5b7f442d1290c66f3a21777005ef57',msi)
    pull('https://github.com/tesseract-ocr/tesseract/releases/download/5.5.0/tesseract-ocr-w64-setup-5.5.0.20241111.exe','f3fc4236425b690c8be756f35793f77394ee004be0a6460a440c754d892f68bc',exe)
    if not list(b.rglob('7z.exe')):
        sp.run(['msiexec.exe','/a',str(msi),'/qn','TARGETDIR='+str(b/'7zip')],check=True)
    z=next(b.rglob('7z.exe'))
    if not list(b.rglob('libtesseract*.dll')):
        sp.run([str(z),'x','-y','-o'+str(b/'tess'),str(exe),'*.dll','-r'],check=True,stdout=sp.DEVNULL)
    lib=next(b.rglob('libtesseract*.dll'))
    global dll_dir
    dll_dir=os.add_dll_directory(str(lib.parent));os.environ['RG_TESS_LIB']=str(lib)
    return z
def TessWindows():
    import ctypes as c
    from rg_read import Tess
    q=Tess();q.lib.TessVersion.restype=c.c_char_p
    check(q.lib.TessVersion().startswith(b'5.5.0'))
    return q
def acquire(r,z,token=None):
    test=r['role']=='TEST_SEALED'
    if test:authorized(token)
    else:check(r['role'] in ['TRAIN','VAL'])
    dest=V/('test' if test else 'train');dest.mkdir(exist_ok=True)
    d=r['doc'];a,b=int(r['start']),int(r['end'])
    files={k:dest/f'{d}_{k}.jpg' for k in ('in','gt')}
    if not all(f.exists() and sha(f)==r[k] for k,f in files.items()):
        url=f'https://huggingface.co/datasets/shallwei/DocHighlight/resolve/{REV}/DocHighlight.rar'
        check(0<=a<=b and b-a<30000000)
        req=urllib.request.Request(url,headers={'Range':f'bytes={a}-{b}','Accept-Encoding':'identity'})
        for attempt in range(6):
            try:
                with urllib.request.urlopen(req,timeout=120) as resp:
                    check(resp.status==206 and resp.headers.get('Content-Range','').startswith(f'bytes {a}-{b}/'),'Pinned range unavailable')
                    data=resp.read(b-a+2);check(len(data)==b-a+1)
                break
            except (OSError,ValueError):
                if attempt==5:raise
                time.sleep(2**attempt)
        with tempfile.TemporaryDirectory(dir=dest) as td:
            p=P(td)/'slice.rar'
            p.write_bytes(bytes.fromhex(obj(L/'transport21.json')['start'])+data+bytes.fromhex('1d77565103050400'))
            for k,f in files.items():
                member='final_500/'+('test' if test else 'train')+'/'+f.name
                buf=sp.check_output([str(z),'e','-so','-ba','-y',str(p),member])
                check(sha(buf)==r[k],f.name);tmp=f.with_suffix('.part');tmp.write_bytes(buf);os.replace(tmp,f)
    if not test:
        folder=V/'checked';folder.mkdir(exist_ok=True)
        lock(folder/(d+'.json'),dict(existing=False,source=r['in'],gt=r['gt']))
def get_train():
    from rg_models import download
    from rg_external import provision as upstream
    rows=sources();unpack();download();upstream();z=provision()
    needed=sum(int(r['end'])-int(r['start'])+1 for r in rows if not (V/('test' if r['role']=='TEST_SEALED' else 'train')/(r['doc']+'_gt.jpg')).exists())
    check(shutil.disk_usage(V).free>needed+12*2**30,'Insufficient free disk for data and checkpoints')
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as pool:
        for j,_ in enumerate(pool.map(lambda r:acquire(r,z),[r for r in rows if r['role'] in ['TRAIN','VAL']])):
            if j%50==0:print('Verified TRAIN/VAL',j,flush=True)
    return z
_token=None
def authorized(token):
    check(sys.platform=='win32' and token is not None and token is _token and (work/'ONCE.json').is_file(),'TEST sealed')
def open_once():
    global _token
    windows()
    from rg_gate import freeze_ready
    check(_token is None and freeze_ready(),'FROZEN validation required')
    with (work/'ONCE.json').open('x') as f:
        json.dump(dict(start=stamp(),freeze=sha(L/'final_freeze.json')),f);f.flush();os.fsync(f.fileno())
    _token=object()
    return _token
def private_pages(token):
    authorized(token)
    import rg_synth as syn
    # Reconstruct the synthetic catalogue locally only after the irreversible marker.
    from random import Random
    p=V/'source_fields.csv';check(sha(p)==obj(L/'synthetic.json')['source'])
    fields=read(p)
    labels=sorted({r['source'].split()[0] for r in fields if r['source'].split()[0].isalpha()})
    rng=Random(obj(L/'protocol_v2.json')['synth']['seed'])
    zh=[a+b+c for a in syn.ZH1 for b in syn.ZH2 for c in syn.ZH3];rng.shuffle(zh)
    nums=rng.sample(range(1000,9999),2500)
    for _ in range(1200):rng.randrange(len(syn.EN))
    ledger=[]
    for j in range(130):
        for slot in range(20):
            i=(120+j)*10+slot//2;lang='EN' if slot%2==0 else 'ZH'
            template=12+j%12;src=fields[30*template+(j*7+slot)%30]
            base=src['source'].split()[0];word=base if base in labels else labels[sum(map(ord,base))%8]
            truth=(word+' '+syn.EN[rng.randrange(len(syn.EN))]+' '+str(nums[i])) if lang=='EN' else zh[i]
            ledger.append(dict(doc=f'TEST-{j:03}',slot=slot,lang=lang,source_sheet=template+1,
                 source_field=src['field'],size=24+int(src['pt'])-10 if lang=='EN' else 34,truth=truth))
    check(sha((json.dumps(ledger,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode())==obj(L/'synthetic.json')['sheets'][1]['sha256'])
    return [ledger[i:i+20] for i in range(0,len(ledger),20)]
def render_final(token,page):
    authorized(token)
    import rg_synth as syn
    check(len(page)==20 and all(f['doc'].startswith('TEST-') for f in page))
    from PIL import Image,ImageDraw
    w,h=syn.CW,syn.CH
    im=Image.new('RGB',(w*2,h*10),(242,242,239));pen=ImageDraw.Draw(im)
    for r in page:
        ix=r['slot'];ft=syn.font(r['lang'],r['size']);box=pen.textbbox((0,0),r['truth'],font=ft)
        check(box[2]<w-12 and box[3]<h-4)
        pen.text((ix%2*w+(w-box[2])//2,ix//2*h+(h-box[3]-box[1])//2),r['truth'],font=ft,fill=(24,26,30))
    return np.asarray(im)
def final_data(token,r):
    authorized(token)
    pair=[]
    for k in ['in','gt']:
        p=V/'test'/(r['doc']+'_'+k+'.jpg');check(sha(p)==r[k])
        u=cv.imdecode(np.fromfile(p,np.uint8),cv.IMREAD_COLOR|cv.IMREAD_IGNORE_ORIENTATION)
        h,w=u.shape[:2];scale=1024/max(h,w)
        pair.append(cv.cvtColor(cv.resize(u,(round(w*scale),round(h*scale)),interpolation=cv.INTER_AREA),cv.COLOR_BGR2RGB))
    check(pair[0].shape==pair[1].shape)
    return *pair,r['group']
