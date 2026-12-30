"""Prospective v2.1 configuration. The older result ledgers stay immutable."""
from rg_base import *
work=V/'lean'
D=T/'lean'
FIXED=['Input','CLAHE','LocalContrast','BackgroundDivision']
METHODS=FIXED+['R4','R6','R6Combined','M1','M2','M3','M4','M5','NAFNet','CLAHE+M5','R6Combined+M5','NAFNet+M5']
BASES=['M4','CLAHE','R6Combined','NAFNet']
DATA=['DocHighlight','SynthText-Illum-v2.1']
PLAN=L/'protocol_v2.1.json'
def archive():
    dest=A/'history20';dest.mkdir(exist_ok=True)
    for f in ['pivot_decision','final_freeze','pivot_progress','official_status']:
        p=L/(f+'.json')
        if not (dest/p.name).exists():p.rename(dest/p.name)
    lock(L/'pivot_decision.json',dict(decision='UNIFIED_METHOD_AND_WRAPPER',version='2.1',selection='VAL only'))
    lock(L/'official_status.json',dict(DocHighlight_test=0,synthetic_test=0,state='SEALED',test_access=False))
    lock(L/'final_freeze.json',dict(status='HOLD',reason='Local three-seed NAFNet and complete VAL receipts required',datasets=DATA,seeds=[],hashes={}))
def setup():
    from rg_gate import gate1
    check(gate1())
    lock(PLAN,dict(version='2.1',base='acb21e3acb64204f3c49b2ec0ea24a5fcdcf0beb',revision=REV,
        datasets=DATA,methods=METHODS,readers=['PP-OCRv5 mobile 3.7.0','Tesseract 5.5.0'],seeds=SEEDS,
        split=sha(L/'split_lock_v2.json'),synthetic=sha(L/'synthetic_v2_1.json'),cpu_handoff=sha(L/'cpu_handoff.json'),
        source={p:sha(ROOT/'src'/p) for p in ['rg_arch.py','rg21_port.py','rg_synth.py']},
        decision='UNIFIED_METHOD_AND_WRAPPER',cpu_training_cap=14400,
        selection=dict(kappa=[32,64],tau=[-1,.04,.12,.28,.60],min_n=2000,max_cp=.005,levels=[3,4,5],
            rule='For each family use a common point feasible on both readers in every seed. Maximize worst reader mean CER recovery, then PSNR then lower tau, then lower kappa. No fallback.'),
        refinement=dict(epochs=10,grid=128,locations_per_page=128,p_id=.12,identity='zero first 3 epochs then linear to .15',activation='bounded additive RGB residual',branch='half-scale luminance Sobel and dark envelope'),
        naf=dict(width=32,epochs=30,patch=256,crops=2,batch=2,accum=4,lr=.0004,eta_min=.00004,mode='FP16 AdamW cosine',fallback='batch 1 accumulation 8'),
        target=dict(psnr_min=25.05,psnr_vs_R6Combined_min=0,ssim_gain_ci_lower_gt=0,latency_ms_lt=800),
        stats='10000 paired bootstrap resamples, seeds averaged within groups. Synthetic mirrored pairs form blocks. Exact one-sided CP95 per seed/reader. English whitespace WER only.',
        confirmation=obj(L/'protocol_v2.json')['confirmation'],test='Local Windows RTX 3050 only. Single exclusive receipt after verified freeze. No retuning.'))
    archive()
    print('LOCK',sha(PLAN))
def verify():
    q=obj(PLAN);check(q['datasets']==DATA and q['methods']==METHODS and q['seeds']==SEEDS and q['revision']==REV)
    check(sha(L/'split_lock_v2.json')==q['split'] and sha(L/'synthetic_v2_1.json')==q['synthetic'])
    check(sha(L/'group_manifest_v2.csv')==obj(L/'split_lock_v2.json')['groups'])
    check(all(sha(ROOT/'src'/f)==h for f,h in q['source'].items()))
    return q
if __name__=='__main__':setup()
