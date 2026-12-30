"""VAL / single-shot tables, vector plots and hardware accounting, with explicit missing cells."""
from rg21_config import *
from collections import defaultdict
import numpy as np
def benchmark(points,predictor):
    from rg21_eval import variants,load,torch,ids,data,AB
    from rg21_score import recipe
    import gc
    s=SEEDS[0];m,ridge,w=load(s);rows=[]
    for size in (1024,2048):
        for device in ('cpu','cuda'):
            naf=predictor(s,device)
            counts=[0]
            def conv(layer,inputs,out):
                counts[0]+=out.numel()*layer.weight[0].numel()*2
            hooks=[u.register_forward_hook(conv) for u in naf.net.modules() if isinstance(u,torch.nn.Conv2d)]
            for d in ids('VAL')[:5]:
                x,_=data(d,'VAL',size);h,b=x.shape[:2]
                for a in recipe(s,True)+list(points.values()):
                    neural=a.startswith('NAFNet')
                    if not neural and device=='cuda':continue
                    def run():return next(variants(x,[a],s,naf))[1]
                    if neural and device=='cuda':torch.cuda.reset_peak_memory_stats()
                    run();counts[0]=0
                    if device=='cuda':torch.cuda.synchronize()
                    t=time.perf_counter_ns();run()
                    if device=='cuda':torch.cuda.synchronize()
                    dt=(time.perf_counter_ns()-t)*1e-6
                    peak=torch.cuda.max_memory_allocated()/2**20 if device=='cuda' else ''
                    params=0;ops=0
                    if a=='R4':
                        params=sum(v.numel() for v in m.parameters())
                        ops=2*((h+7)//8)*((b+7)//8)*sum(u.weight.numel() for u in m.conv if isinstance(u,torch.nn.Conv2d))
                    if neural:
                        params=sum(v.numel() for v in naf.net.parameters());ops=counts[0]
                    if a.startswith(('R6','M')) or '+M5' in a:
                        params+=ridge['weights'].size
                        ops+=2*((h+31)//32)*((b+31)//32)*(ridge['proj'].size+ridge['weights'].size)
                    if a.startswith('M') or '+M5' in a:
                        params+=45+int(not a.startswith(('M1','M2')))
                        ops+=2*128*128*45
                    rows.append(dict(doc=d,arm=a,seed=s,size=size,device=device,params_M=params/1e6,
                        GFLOPs_conv_dense=ops/1e9,peak_MiB=peak,ms=dt))
                    save(D/'hardware.csv',rows)
            for hook in hooks:hook.remove()
            predictor.cache_clear();del naf;gc.collect();torch.cuda.empty_cache()
def grouped(rs,keys):
    d=defaultdict(list)
    for r in rs:d[tuple(r[k] for k in keys)].append(r)
    return d
def mean(rs,k):return np.mean([float(r[k]) for r in rs])
def rate(rs,a,b):
    n=sum(int(r[b]) for r in rs)
    return sum(int(r[a]) for r in rs)/n if n else None
def tables(out,final):
    from rg_gate import cp
    n=500 if final else 311;pages=130 if final else 120
    image=[];ocr=[];proxy=[]
    for (a,s),rs in sorted(grouped(read(out/'real.csv'),['arm','seed']).items()):
        check(len(rs)==n)
        image.append(dict(arm=a,seed=s,n=n,PSNR=mean(rs,'psnr'),SSIM=mean(rs,'ssim'),LPIPS=mean(rs,'lpips')))
    for (a,s,k,l),rs in sorted(grouped(read(out/'ocr.csv'),['arm','seed','reader','level']).items()):
        check(len(rs)==pages)
        eligible=sum(int(r['initial']) for r in rs);lost=sum(int(r['lost']) for r in rs)
        ocr.append(dict(arm=a,seed=s,reader=k,level=l,CER=rate(rs,'edits','chars'),WER_EN=rate(rs,'we','words'),
              empty=rate(rs,'blank','cells'),lost=lost if l=='0' else '',initially_exact=eligible if l=='0' else '',
              CP95=cp(lost,eligible) if l=='0' and eligible else ''))
    for (a,s,k),rs in sorted(grouped(read(out/'proxy.csv'),['arm','seed','reader']).items()):
        proxy.append(dict(arm=a,seed=s,reader=k,n=len(rs),Reference_Anchored_Proxy_CER=rate(rs,'edits','chars'),
                      Proxy_Clean_Regression=rate(rs,'regressed','initially_exact')))
    for name,rows in [('images',image),('exact',ocr),('proxy_summary',proxy)]:
        save(out/(name+'.csv'),rows);latex(out/(name+'.tex'),rows)
    return image
def latex(path,rows):
    def fmt(x):
        if isinstance(x,float):return f'{x:.6f}'
        return str(x).replace('_',r'\_')
    bs=chr(92)
    body=[' & '.join(map(fmt,x))+' '+bs*2 for x in [list(rows[0]),*[list(r.values()) for r in rows]]]
    path.write_text(bs+'begin{longtable}{l'+'r'*(len(rows[0])-1)+'}\n'+'\n'.join(body)+'\n'+bs+'end{longtable}\n',encoding='utf8')
def figures(dest,out=None,images=None):
    import matplotlib as mpl
    mpl.use('Agg')
    import matplotlib.pyplot as plt
    mpl.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'font.family':'DejaVu Sans'})
    dest.mkdir(exist_ok=True,parents=True)
    def emit(f,k):
        f.tight_layout()
        f.savefig(dest/(k+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
        f.savefig(dest/(k+'.png'),dpi=300);plt.close(f)
    fig,ax=plt.subplots(figsize=(8,3.1));ax.axis('off')
    ax.set_title('RG-DIPR 2.1   |   Shared illumination estimate and output gate',loc='left',fontweight='bold')
    nodes=[(.06,.52,'RGB input'),(.27,.73,'R6 + residual\n128 × 128'),(.51,.76,'Flat / text blend\nM2 – M4'),(.51,.42,'Smoothed risk\nd(x)'),(.51,.12,'External method\nCLAHE / R6+ / NAFNet'),(.75,.52,'Risk gate\nκ, τ from VAL'),(.94,.52,'Output')]
    for j,(x,y,txt) in enumerate(nodes):
        ax.text(x,y,txt,ha='center',va='center',bbox=dict(boxstyle='round,pad=.55',edgecolor='#125565',facecolor='#e2f2f0' if j!=5 else '#faeac4'))
    for a,b in [(0,1),(1,2),(1,3),(0,4),(2,5),(3,5),(4,5),(5,6)]:
        ax.annotate('',nodes[b][:2],nodes[a][:2],arrowprops=dict(arrowstyle='->',color='#305565',shrinkA=40,shrinkB=42))
    emit(fig,'01_architecture')
    fig,axs=plt.subplots(1,3,figsize=(8,2.8))
    axs[0].bar(['Input','Restored'],[108.83,83.41],color=['#35698c','#d67741'])
    axs[0].set(title='Historical f13 · MSE',ylim=(0,136));axs[0].text(1,91,'Blank OCR\n9 characters',ha='center',fontsize=8)
    for j,(title,v) in enumerate([('Multiplicative shadow',[.18,.35,.53,.72,.88]),('Additive glare',[.09,.26,.58,.89,1.34])],1):
        xx=range(1,6);axs[j].plot(xx,v,'o-',color='#085f69')
        axs[j].set(xticks=list(xx),xlabel='Level · 60 mirror pairs each',title=title,ylabel='Operator coefficient')
    emit(fig,'02_mechanism')
    if out is None:return
    fig,axs=plt.subplots(1,2,figsize=(8,3.6))
    grid=read(D/'local-val/operating_points.csv')
    for ax,key in zip(axs,['PP','Tess']):
        for b in BASES:
            data=grouped([v for v in grid if v['reader']==key and v['base']==b],['arm'])
            pts=[(100*max(float(r['upper']) for r in rows),100*mean(rows,'gain')) for rows in data.values()]
            mark=ax.scatter(*zip(*pts),label=b,alpha=.8)
            # tau = -1 returns the ungated byte output; make the NAFNet control visible.
            if b=='NAFNet':
                plain=[z for z in grid if z['reader']==key and z['arm']=='NAFNet+M5_32_-1']
                ax.scatter(100*max(float(z['upper']) for z in plain),100*mean(plain,'gain'),marker='x',s=100,c='#202020',label='Bare NAFNet')
        ax.axvline(.5,ls='--',lw=1,c='#8c4917')
        ax.set(title=key+' · VAL L3–L5',xlabel='Worst seed clean CP95 (%)',ylabel='CER reduction (pp)')
        ax.legend(fontsize=7)
    emit(fig,'03_risk')
    hw=read(D/'hardware.csv');images=grouped(images,['arm'])
    fig,axs=plt.subplots(1,2,figsize=(8,3.6))
    hardware=[]
    for (arm,dev,size),rs in sorted(grouped(hw,['arm','device','size']).items()):
        check(len(rs)==5)
        r=dict(arm=arm,device=dev,size=size,params_M=float(rs[0]['params_M']),GFLOPs_conv_dense=mean(rs,'GFLOPs_conv_dense'),
               peak_MiB=max(float(v['peak_MiB']) for v in rs) if dev=='cuda' else '',median_ms=float(np.median([float(v['ms']) for v in rs])))
        hardware.append(r)
        if size!='1024' or (arm,) not in images:continue
        ax=axs[int(dev=='cuda')];x=r['median_ms'];y=mean(images[arm,],'PSNR')
        ax.scatter(x,y,s=20+42*np.log1p(100*r['params_M']),alpha=.65)
        ax.annotate(arm,(x,y),xytext=(2,4),textcoords='offset points',fontsize=6)
    for ax,title in zip(axs,['CPU · OpenCV and PyTorch','GPU · NAFNet family']):
        ax.set(xscale='log',xlabel='Median ms · 1024 px',ylabel='PSNR (dB)',title=title)
    emit(fig,'04_latency');save(D/'hardware_summary.csv',hardware);latex(D/'hardware.tex',hardware)
def publish(final):
    from rg21_audit import manifest,audit
    from rg21_freeze import stats
    import subprocess,shutil
    out=D/('official' if final else 'local-val')
    if final:
        record=stats(out,obj(L/'final_freeze.json')['points'],'TEST')
        lock(out/'paired.json',record)
    images=tables(out,final)
    figures(A/'paper_assets/lean',out,images)
    rows=read(A/'ALL_DEV_RUNS.csv')
    def add(a,k,s,d,n,src):
        rows.append(dict(phase='local',arm=a,reader=k,seed=s,dataset=d,n=n,result='COMPLETE',source=src.relative_to(A).as_posix()))
    for s in SEEDS:add('NAFNet','',s,'TRAIN epochs',30,D/'local-val/real.csv')
    for stage in ['local-val']+(['official'] if final else []):
        base=D/stage
        for k in ('real','ocr','grid','proxy'):
            f=base/(k+'.csv')
            if not f.exists():continue
            keys=['arm','seed']+(['reader'] if k in ('ocr','proxy') else [])
            for key,rs in grouped(read(f),keys).items():add(key[0],key[2] if len(key)>2 else '',key[1],stage+' '+k,len(rs),f)
    save(A/'ALL_DEV_RUNS.csv',rows)
    state='Official single shot measured' if final else 'VAL HOLD. Both TEST sets remain sealed'
    for name in ['MASTER_STATUS_V2_1.md','SIVIP_MANUSCRIPT_OUTLINE_V2_1.md']:
        f=A/name
        with f.open('a',encoding='utf8') as w:
            w.write('\n## Local evidence\n\n'+state+'. See '+out.relative_to(A).as_posix()+' for numerical tables. No automatic acceptance claim.\n')
    p=A/'CLAIM_EVIDENCE_MATRIX_V2_1.csv'
    rr=read(p);rr.append(dict(claim='Local panel',state=state,evidence=out.relative_to(A).as_posix()));save(p,rr)
    manifest();audit()
    git_bash=P(os.getenv('ProgramFiles','C:/Program Files'))/'Git/bin/bash.exe'
    shell=str(git_bash) if git_bash.is_file() else shutil.which('bash')
    subprocess.run([shell,'src/advance_v2_replay.sh'],cwd=ROOT,check=True)
