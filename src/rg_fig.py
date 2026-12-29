"""Vector and 300 dpi evidence panels. Absent experiments never become plotted zeros."""
from rg_base import *
from rg_gate import cp
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch
from matplotlib.ticker import MaxNLocator
import numpy as np
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':8.3,'axes.labelsize':8.3,'axes.titlesize':9.1,
 'pdf.fonttype':42,'ps.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':.6,
 'axes.edgecolor':'#647789','axes.labelcolor':'#172F45','xtick.color':'#425468','ytick.color':'#425468',
 'xtick.labelsize':7.5,'ytick.labelsize':7.5,'legend.fontsize':7.7,'legend.frameon':False,'lines.linewidth':1.55,
 'text.color':'#172F45','axes.titleweight':'bold','figure.facecolor':'white','savefig.facecolor':'white'})
C=['#00786E','#BF5228','#355F98','#794C8D'];NAVY='#172F45'
D=A/'paper_assets/figures'
def setup(title,sub,h=3.65):
    f=plt.figure(figsize=(7.15,h))
    f.text(.045,.923,title,fontsize=12,weight='bold',color=NAVY)
    f.text(.045,.855,sub,fontsize=8.1,color='#496377')
    return f
def done(f,n,note):
    f.text(.045,.042,note,fontsize=7.1,color='#4D6172')
    f.savefig(D/(n+'.pdf'),metadata={'CreationDate':None,'ModDate':None,'Creator':'DiWaM'})
    f.savefig(D/(n+'.png'),dpi=300)
    plt.close(f)
def architecture():
    f=setup('RG-DIPR   /   Field prediction and risk-gated refinement','A single checkpoint produces the ungated reconstruction and a spatial risk score.',3.8)
    ax=f.add_axes([.01,.10,.98,.70]);ax.set_xlim(0,100);ax.set_ylim(0,50);ax.axis('off')
    def node(x,y,w,h,txt,colour=0):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.28,rounding_size=1.1',lw=.9,edgecolor=C[colour],fc=['#E4F4F0','#FCF0E8','#EAF1F9','#F0EAF6'][colour]))
        ax.text(x+w/2,y+h/2,txt,ha='center',va='center',fontsize=8.0,linespacing=1.4)
    def edge(seq):
        if len(seq)>2:ax.plot(*zip(*seq[:-1]),color='#567083',lw=1)
        ax.add_patch(FancyArrowPatch(seq[-2],seq[-1],arrowstyle='-|>',lw=.92,mutation_scale=8.3,color='#567083',shrinkA=0,shrinkB=1))
    node(3,21,10,10,'RGB\ninput',2)
    node(17,18,20,16,'Illumination field\n$M, S$ and residual\n8 px grid',0)
    node(43,32,18,11,'Visual path\nflat-region filter',2)
    node(43,9,18,11,'Text path\nbounded detail',1)
    node(66,20,13,12,'Soft mix\n'+r'$\alpha(x)$',3)
    node(84,20,13,12,'Output\n'+r'$I+g(D-I)$',0)
    node(17,1,20,11,'Smooth field risk\n'+r'$g=\sigma[\kappa(d-\tau)]$',1)
    edge([(13.4,26),(16.7,26)]);edge([(37.3,26),(40,26),(40,37.5),(42.7,37.5)])
    edge([(40,26),(40,14.5),(42.7,14.5)]);edge([(61.3,37.5),(63.6,37.5),(63.6,29),(65.7,29)])
    edge([(61.3,14.5),(63.6,14.5),(63.6,23),(65.7,23)]);edge([(79.3,26),(83.7,26)])
    edge([(27,17.6),(27,12.3)]);edge([(37.3,6.5),(90.5,6.5),(90.5,19.7)])
    edge([(8,31.4),(8,47),(90.5,47),(90.5,32.3)])
    ax.text(13,44,'Identity path',color=C[2],fontsize=7.8)
    ax.text(70,8.2,'VAL calibration',color=C[1],fontsize=7.8)
    done(f,'fig1_architecture_rgdipr','D denotes the dual-path image. The gate receives field deviations and background headroom. No OCR runs during inference.')
def mechanism():
    reflected=(T/'reflection_ci.csv').exists()
    f=setup('When pixel error and recognition disagree','Historical f13 example at left. Synthetic VAL measurements on unprocessed inputs at right.',5.35 if reflected else 3.65)
    a,b=f.subplots(1,2,gridspec_kw={'width_ratios':[.82,1.35]});f.subplots_adjust(left=.115,right=.965,bottom=.285,top=.712,wspace=.5)
    if reflected:
        f.subplots_adjust(bottom=.49,top=.772)
    q=read(G/'historical_f13.csv')[1:]
    a.set_title('(a)  f13 local error',loc='left')
    a.bar([0,1],[float(r['mse']) for r in q],width=.64,color=[C[0],C[1]])
    a.set_ylim(0,137);a.set_ylabel('Mean squared error');a.set_xticks([0,1],['R3 plain','R3 gated'])
    for i,r in enumerate(q):
        a.text(i,float(r['mse'])+5,"%.2f"%float(r['mse']),ha='center',weight='bold')
        a.text(i,19,r['error']+'/9 errors',ha='center',fontsize=7,color='white',weight='bold')
    b.set_title('(b)  Blank outputs by local contrast',loc='left')
    q=read(T/'contrast.csv');maximum=0
    for ii,key in enumerate(['Tess','PP']):
        v=[r for r in q if r['reader']==key and int(r['level'])>0]
        if not v:continue
        for j in range(1,6):
            r=[w for w in v if int(w['level'])==j]
            if not r:continue
            maximum=max(maximum,j)
            b.plot([int(w['contrast_bin']) for w in r],[100*int(w['empty'])/int(w['n']) for w in r],
                   color=plt.cm.viridis(.12+.17*(j-1)),marker='os'[ii],markersize=4,ls=['-','--'][ii],label=('L'+str(j)) if not ii else None)
    b.set_xlim(-.18,4.18);b.set_ylim(-2,104);b.set_ylabel('Blank outputs (%)')
    b.set_xticks(range(5),['<.04','.04–.08','.08–.16','.16–.24','≥.24'])
    b.set_xlabel('Grayscale standard deviation / 255');b.grid(axis='y',alpha=.25)
    if maximum:b.legend(ncol=5,loc='lower center',bbox_to_anchor=(.5,-.413),columnspacing=.8,handlelength=1.5)
    if reflected:
        ax=f.add_axes([.196,.156,.752,.147])
        ax.axvline(0,color='#758694',lw=.85,ls='--')
        rows=read(T/'reflection_ci.csv')
        ax.set_xlim(-60,60);ax.set_ylim(-.52,3.52)
        for i,r in enumerate(rows):
            x,lo,hi=[float(r[z]) for z in ['mean','lo','hi']]
            color=C[2] if i<2 else C[1]
            ax.errorbar(x,3-i,xerr=[[x-lo],[hi-x]],color=color,fmt='o',capsize=3,ms=4)
            ax.text(hi+3 if x<0 else lo-3,3-i,f'{x:+.1f}',fontsize=7.5,va='center',ha='left' if x<0 else 'right',color=color,weight='bold')
        ax.set_yticks([3,2,1,0],['EN   blanks','EN   CER','ZH   blanks','ZH   CER'])
        ax.grid(axis='x',alpha=.16)
        ax.set_xlabel('Reflected minus original degradation (percentage points)')
        f.text(.045,.332,'(c)  Reflecting illumination at L3 while holding text fixed',fontsize=9,weight='bold')
        f.text(.045,.066,'Panel c is a post hoc Tesseract check. Bars show paired 95% intervals from 10,000 resamples of 120 pages.',fontsize=7.1,color='#4D6172')
    done(f,'fig2_mechanism_f13_decoupling','In b, circles denote Tesseract and squares denote PP-OCRv5. Lines join observed bins only. Only complete levels are shown.')
def risk():
    src=T/'pareto_curve.csv'
    live=read(src) if src.exists() else []
    if any(t['arm']!='Input' for t in live):
        f=setup('Risk and character recovery on validation','Worst-reader clean risk bound versus smaller reader-specific CER improvement. Each point is a measured run.')
        ax=f.add_axes([.13,.23,.82,.54]);ax.axvline(.5,color=C[1],ls='--')
        for a in live:
            x=100*max(float(a['upper_pp']),float(a['upper_tess']))
            y=min(float(a['gain_pp']),float(a['gain_tess']))
            ax.scatter(x,y,s=26,c=C[0] if a['arm'].startswith('M5') else C[2])
            ax.annotate(a['arm'],(x,y),xytext=(3,3),textcoords='offset points',fontsize=6)
        ax.set_xlabel('Upper one-sided 95% clean break bound (%)');ax.set_ylabel('CER reduction (pp)')
        note='VAL only. A passing risk bound does not by itself establish recovery.'
    else:
        f=setup('Risk calibration   /   Allowable clean failures','Validation planning limits only. A measured model risk–recovery frontier is not yet available.')
        ax=f.add_axes([.125,.23,.83,.55]);xs=np.arange(11)
        q=[r for r in read(T/'clean_quality.csv') if r['language']=='all']
        for ii,r in enumerate(q):
            n=int(r['exact']);y=[cp(int(b),n)*100 for b in xs]
            ax.plot(xs,y,color=C[ii*2],marker='os'[ii],markersize=3.7,label=f"{r['engine']}   n = {n:,}")
            j=int(r['max_breaks']);ax.scatter(j,y[j],s=69,facecolors='none',edgecolors=C[ii*2],lw=1.3)
        ax.axhline(.5,color=C[1],ls='--',lw=1.3);ax.text(.1,.515,'0.5% limit',color=C[1],fontsize=7.4)
        ax.set_xlabel('Hypothetical number of newly broken clean fields');ax.set_ylabel('One-sided 95% upper bound (%)')
        ax.set_xticks(xs);ax.grid(axis='y',alpha=.2);ax.legend(loc='lower right')
        note='Exact Clopper–Pearson bounds for the observed eligible counts. Rings mark the largest admissible integer counts.'
    done(f,'fig3_risk_recovery_pareto',note)
def efficiency():
    timing=T/'latency.csv';quality=T/'real_summary.csv'
    if not quality.exists():quality=T/'vision.csv'
    if timing.exists() and quality.exists():
        f=setup('Image fidelity versus CPU latency','Validation at 1024 px. Bubble area increases with the logarithm of the fitted parameter count.',4.15)
        ax=f.add_axes([.10,.215,.525,.523])
        lookup={(r['arm'],r['seed']):r for r in read(quality)}
        entries=[]
        for r in read(timing):
            if r['long_edge']!='1024' or r['seed']!=str(SEEDS[0]) or (r['arm'],r['seed']) not in lookup:continue
            x=float(r['cpu_ms_p50']);y=float(lookup[r['arm'],r['seed']]['psnr'])
            if x<=0 or r['arm'].startswith(('M5_','wrap_')):continue
            entries.append((x,y,r))
        entries.sort(key=lambda a:a[0])
        f.text(.682,.777,'Method',weight='bold',fontsize=7.8)
        f.text(.896,.777,'ms',weight='bold',fontsize=7.8,ha='right')
        f.text(.971,.777,'dB',weight='bold',fontsize=7.8,ha='right')
        labels={'BackgroundDivision':'BG division','LocalContrast':'Local contrast','R6Combined':'R6 combined'}
        for i,(x,y,r) in enumerate(entries):
            name=r['arm']
            col=C[0] if name.startswith('M') else C[1] if name.startswith('R') else C[2]
            ax.scatter(x,y,s=20+17*np.log10(1+int(r['params'])),c=col,alpha=.8,edgecolor='white',linewidth=.55,zorder=4)
            height=.726-i*min(.06,.564/max(len(entries)-1,1))
            f.text(.682,height,labels.get(name,name),color=col,fontsize=7.5)
            f.text(.896,height,('%.1f'%x),fontsize=7.5,ha='right')
            f.text(.971,height,('%.2f'%y),fontsize=7.5,ha='right')
        ax.margins(x=.12,y=.16);ax.grid(alpha=.2)
        ax.set_xscale('log');ax.set_xlabel('Median CPU time (ms per page)');ax.set_ylabel('Group-mean PSNR (dB)')
        note='First seed, before gate calibration. Five fixed pages for timing. The same full roster for quality. No GPU measurements.'
    else:
        f=setup('Architecture cost   /   Forward checks','Untrained CPU fixtures only. Input sizes differ. These points do not measure restoration quality or page speed.')
        ax=f.add_axes([.14,.235,.80,.54])
        for i,r in enumerate(read(G/'fixture_cost.csv')):
            x=float(r['params'])/1e6;y=float(r['conv_linear_gflops'])
            ax.scatter(x,y,s=30+38*np.log10(x*1e6),c=C[i],alpha=.8,edgecolors='white')
            xoff,yoff=[(9,6),(-9,-15),(-9,4),(-11,2)][i]
            ax.annotate(r['arm']+'  '+r['fixture_side']+' px',(x,y),xytext=(xoff,yoff),textcoords='offset points',fontsize=7.3,ha='right' if xoff<0 else 'left')
        ax.set_xscale('log');ax.set_yscale('log');ax.set_xlim(.018,1070);ax.set_ylim(.006,2400);ax.grid(alpha=.15)
        ax.set_xlabel('Model parameters (millions)');ax.set_ylabel('Conv2d + linear GFLOPs')
        note='Two operations per multiply–accumulate. Attention products, FFTs, resampling and pointwise operations excluded.'
    done(f,'fig4_efficiency_bubble',note)
if __name__=='__main__':
    D.mkdir(parents=True,exist_ok=True)
    architecture();mechanism();risk();efficiency()
