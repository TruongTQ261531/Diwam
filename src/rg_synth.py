"""No photo or human text. DW26B-based synthetic sheets. Evaluation code can load only VAL."""
from rg_base import *
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache
import random,subprocess
import numpy as np,cv2 as cv
cv.setNumThreads(1)
D=V/'v1/advance/verification'
FONTS=['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc']
CW,CH=336,64
ZH1='北京 上海 南京 杭州 武汉 长沙 合肥 成都 西安 深圳 天津 济南 青岛 重庆 长春 福州 南宁 太原 苏州 广州'.split()
ZH2='交通 工程 城市 环境 文化 图书 科学 技术 生产 物流 商品 教育 文学 信息 健康 体育 商业 资源 经济 设计'.split()
ZH3='中心 服务 计划 管理 系统 研究 报告 数据 记录 项目 资料 方案 目录 标准 新闻 市场 部门 发展 统计 价格'.split()
EN='paper books tools goods stock order ticket notes letter parcel crate box table office record'.split()
@lru_cache(None)
def font(lang,sz):
    return ImageFont.truetype(FONTS[int(lang=='ZH')],sz,index=2 if lang=='ZH' else 0)
def generate():
    master=D/'masters.pdf';fields=read(D/'source_fields.csv')
    text=subprocess.check_output(['pdftotext','-layout',str(master),'-']).decode().split('\f')
    check(len(fields)==720 and all(r['source'] in text[int(r['document'][-2:])-1] for r in fields))
    labels=sorted({r['source'].split()[0] for r in fields if r['source'].split()[0].isalpha()})
    check(len(labels)==8)
    seed=obj(L/'protocol_v2.json')['synth']['seed'];rnd=random.Random(seed)
    zh=[a+b+c for a in ZH1 for b in ZH2 for c in ZH3];rnd.shuffle(zh)
    nums=rnd.sample(range(1000,9999),2500)
    seen=set();public=[]
    for role,offset,n in [('VAL',0,120),('TEST',120,130)]:
        ledger=[]
        for j in range(n):
            for slot in range(20):
                i=(offset+j)*10+slot//2;lang='EN' if slot%2==0 else 'ZH'
                template=(0 if role=='VAL' else 12)+j%12
                src=fields[30*template+(j*7+slot)%30]
                base=src['source'].split()[0]
                word=base if base in labels else labels[sum(map(ord,base))%8]
                truth=(word+' '+EN[rnd.randrange(len(EN))]+' '+str(nums[i])) if lang=='EN' else zh[i]
                check(truth not in seen);seen.add(truth)
                ledger.append(dict(doc=f'{role}-{j:03}',slot=slot,lang=lang,source_sheet=template+1,
                    source_field=src['field'],size=24+int(src['pt'])-10 if lang=='EN' else 34,truth=truth))
        target=V/('synth_'+role+'.json');lock(target,ledger)
        public.append(dict(split=role,docs=n,fields=len(ledger),en=n*10,zh=n*10,sha256=sha(target)))
    check(len(seen)==5000)
    lock(L/'synthetic.json',dict(sheets=public,master=sha(master),source=sha(D/'source_fields.csv'),
          fonts=[sha(x) for x in FONTS],code=sha(__file__),protocol=sha(L/'protocol_v2.json'),distinct=5000))
    print(public)
def val():
    p=V/'synth_VAL.json'
    check(sha(p)==obj(L/'synthetic.json')['sheets'][0]['sha256'])
    a=obj(p)
    for i in range(0,len(a),20):yield a[i:i+20]
def render(page):
    check(len(page)==20 and all(r['doc'].startswith('VAL-') for r in page))
    image=Image.new('RGB',(CW*2,CH*10),(242,242,239));draw=ImageDraw.Draw(image)
    for r in page:
        ix=r['slot'];ft=font(r['lang'],r['size'])
        x,y=ix%2*CW,ix//2*CH;box=draw.textbbox((0,0),r['truth'],font=ft)
        check(box[2]<CW-12 and box[3]<CH-4)
        draw.text((x+(CW-box[2])//2,y+(CH-box[3]-box[1])//2),r['truth'],font=ft,fill=(24,26,30))
    return np.asarray(image)
def crops(x):
    return [x[i*CH:(i+1)*CH,j*CW:(j+1)*CW] for i in range(10) for j in range(2)]
def degrade(x,page,level):
    if level==0:return x.copy()
    check(1<=level<=5)
    rnd=np.random.default_rng(710291+page)
    yy,xx=np.mgrid[0:x.shape[0],0:x.shape[1]].astype('float32')
    xx=xx/x.shape[1];yy=yy/x.shape[0]
    # A broad soft shadow and a separate specular reflection, at fixed positions across levels.
    u,v=rnd.uniform(.22,.78,size=2).astype('float32')
    spread=np.float32(.22+.045*level)
    shadow=1/(1+np.exp((xx+.20*yy-u)*24))
    M=1-[0,.18,.35,.53,.72,.88][level]*shadow
    S=np.exp(-((xx-1+u)**2+(yy-v)**2)/(2*spread**2))*[0,.09,.26,.58,.89,1.34][level]
    q=x.astype('float32')*M[:,:,None]+255*S[:,:,None]
    q=cv.GaussianBlur(q,(5,5),.26+.18*level)
    noise=rnd.normal(0,.7*level,q.shape[:2]).astype('float32')
    return np.clip(np.rint(q+noise[:,:,None]),0,255).astype('uint8')
if __name__=='__main__':
    generate()
    for page in val():render(page)

# v2.1 pairs share one draw. Their physical illumination fields are exact mirror images.
def plan21(role):
    check(role in ['VAL','TEST'])
    n,offset=(120,0) if role=='VAL' else (130,120)
    order=list(range(n));random.Random(710291+offset).shuffle(order)
    result=[None]*n
    for j,(a,b) in enumerate(zip(order[::2],order[1::2])):
        for pos,flip in [(a,False),(b,True)]:
            result[pos]=dict(page=pos,pair=j,field=a+offset,reflected=flip)
    return result

def balanced(y,item,level):
    if not level:return y.copy()
    if item['reflected']:
        return cv.flip(degrade(cv.flip(y,1),item['field'],level),1)
    return degrade(y,item['field'],level)

def verify21():
    roster=plan21('VAL');planes=[]
    # Two constant reflectances let us recover M and S without using text.
    for item in roster:
        j=item['field'];rnd=np.random.default_rng(710291+j)
        u,v=rnd.uniform(.22,.78,size=2).astype('float32')
        yy,xx=np.mgrid[:CH*10,:CW*2].astype('float32');xx/=CW*2;yy/=CH*10
        m=1-.53/(1+np.exp((xx+.20*yy-u)*24))
        s=.58*np.exp(-((xx-1+u)**2+(yy-v)**2)/(2*np.float32(.22+.045*3)**2))
        a=np.stack([m,s])
        planes.append(a[:,:,::-1] if item['reflected'] else a)
    result=[]
    v=np.mean(planes,axis=0,dtype=np.float64)
    for k,f in enumerate(['M','S']):
        err=float(np.max(np.abs(v[k]-v[k,:,::-1])))
        check(err<1e-12)
        result.append(dict(plane=f,level=3,pages=120,original=60,reflected=60,
            left=v[k,:,:CW].mean(),right=v[k,:,CW:].mean(),max_pair_mean_error=err))
    save(T/'symmetry_L3.csv',result)
    del planes
    receipts=[]
    for i,page in enumerate(val()):
        y=render(page)
        for level in range(6):
            x=balanced(y,roster[i],level)
            receipts.append(dict(**roster[i],level=level,sha=sha(x.tobytes())))
    save(L/'synth_val_pixels.csv',receipts)
    sheets=obj(L/'synthetic.json')['sheets']
    lock(L/'synthetic_v2_1.json',dict(version='2.1',seed=710291,source=sheets,
        generator=sha(__file__),rosters={k:plan21(k) for k in ('VAL','TEST')},
        val_pixels=sha(L/'synth_val_pixels.csv'),symmetry=sha(T/'symmetry_L3.csv'),
        test='catalogue only',inference_unit='matched illumination pair, also report page sensitivity'))
    print(result)
