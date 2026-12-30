"""Offline, fixed-box metrics. Never imported by the restoration model."""
from rg_base import *
import numpy as np,cv2 as cv,ctypes as ct,ctypes.util,subprocess,unicodedata,math
from rapidfuzz.distance import Levenshtein as LD
cv.setNumThreads(1)
def normalize(t,lang):
    t=' '.join(unicodedata.normalize('NFC',t).split())
    return t.replace(' ','') if lang=='ZH' else t
def counts(truth,pred,lang):
    t,p=normalize(truth,lang),normalize(pred,lang)
    check(t,'empty reference')
    return dict(chars=len(t),edits=LD.distance(t,p),words=len(t.split()) if lang=='EN' else 0,
        we=LD.distance(t.split(),p.split()) if lang=='EN' else 0,blank=int(not p),exact=int(t==p))
class Tess:
    def __init__(self):
        self.lib=ct.CDLL(os.getenv('RG_TESS_LIB') or ctypes.util.find_library('tesseract'))
        P,I,S=ct.c_void_p,ct.c_int,ct.c_char_p
        def hook(name,t,*args):
            h=getattr(self.lib,'Tess'+name);h.argtypes=args;h.restype=t;return h
        self.ptr={}
        for lang,code in [('EN','eng'),('ZH','chi_sim')]:
            t=hook('BaseAPICreate',P)()
            check(hook('BaseAPIInit3',I,P,S,S)(t,os.fsencode(os.getenv('RG_TESSDATA') or OLD/'private/real/tessdata'),code.encode())==0)
            hook('BaseAPISetPageSegMode',None,P,I)(t,7)
            self.ptr[lang]=t
        self.clear=hook('BaseAPIClearAdaptiveClassifier',None,P)
        self.image=hook('BaseAPISetImage',None,P,P,I,I,I,I)
        self.dpi=hook('BaseAPISetSourceResolution',None,P,I)
        self.rec=hook('BaseAPIRecognize',I,P,P)
        self.text=hook('BaseAPIGetUTF8Text',P,P)
        self.conf=hook('BaseAPIMeanTextConf',I,P)
        self.free=hook('DeleteText',None,P);self.delete=hook('BaseAPIDelete',None,P)
    def __call__(self,images,langs):
        out=[]
        for im,lang in zip(images,langs,strict=True):
            p=self.ptr[lang];x=cv.cvtColor(im,cv.COLOR_RGB2GRAY)
            if x.shape[0]<44:x=cv.resize(x,None,fx=2,fy=2,interpolation=cv.INTER_CUBIC)
            self.clear(p);self.image(p,x.ctypes.data,x.shape[1],x.shape[0],1,x.shape[1]);self.dpi(p,300)
            check(self.rec(p,None)==0)
            b=self.text(p);check(b)
            try:out.append((normalize(ct.string_at(b).decode(),lang),self.conf(p)/100))
            finally:self.free(b)
        return out
    def close(self):
        for p in self.ptr.values():self.delete(p)
class PP:
    def __init__(self):
        self.worker=subprocess.Popen([os.environ.get('RG_PP_PYTHON',str(V/'ocr/bin/python')),str(ROOT/'src/rg_pp.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.info=self.next();check(self.info['ready'])
    def next(self):
        while True:
            line=self.worker.stdout.readline()
            check(line,'PP inference process stopped')
            if line[:1] in (b'{',b'['):return json.loads(line)
    def __call__(self,images,langs):
        x=np.zeros((len(images),3,48,320),np.float32)
        for i,im in enumerate(images):
            w=min(320,math.ceil(48*im.shape[1]/im.shape[0]))
            x[i,:,:,:w]=cv.resize(im[:,:,::-1],(w,48)).transpose(2,0,1).astype(np.float32)/127.5-1
        self.worker.stdin.write((str(len(x))+'\n').encode()+x.tobytes());self.worker.stdin.flush()
        return [(normalize(r[0],l),r[1]) for r,l in zip(self.next(),langs,strict=True)]
    def close(self):
        self.worker.stdin.close();self.worker.wait(timeout=30)
def clean(key):
    from rg_synth import val,crops,render
    from scipy.stats import beta
    target=V/('clean_'+key);target.mkdir(exist_ok=True)
    rd={'PP':PP,'Tess':Tess}[key]();allrows=[]
    try:
        for i,page in enumerate(val()):
            dest=target/f'{i}.json'
            if not dest.is_file():
                z=rd(crops(render(page)),[r['lang'] for r in page])
                lock(dest,[dict(reader=key,doc=r['doc'],slot=r['slot'],lang=r['lang'],**counts(r['truth'],s,r['lang']))
                          for r,(s,_) in zip(page,z,strict=True)])
            allrows+=obj(dest)
            if (i+1)%20==0:print(i+1,flush=True)
    finally:rd.close()
    save(T/('clean_'+key+'.csv'),allrows)
    print(quality(allrows),flush=True)
def quality(records):
    result={}
    for lang in ['EN','ZH','all']:
        q=[v for v in records if lang=='all' or v['lang']==lang]
        total=lambda k:sum(int(r[k]) for r in q)
        result[lang]=dict(n=len(q),exact=total('exact'),CER=total('edits')/total('chars'),WER=total('we')/total('words') if total('words') else None,empty=total('blank'))
    return result
if __name__=='__main__':clean(sys.argv[1])
