"""Versioned development queue. No TEST data is routed through training or calibration."""
from rg_base import *
import subprocess,traceback
from rg_gate import require1,freeze_ready
def cmd(script,*args):
    label='_'.join(map(str,[script,*args[:2]]))[:90]
    location=V/'runlogs';location.mkdir(exist_ok=True)
    out=location/(label+'.log')
    call=[sys.executable,'-u',str(ROOT/'src'/('rg_'+script+'.py')),*map(str,args)]
    print(stamp(),'RUN',label,flush=True)
    with out.open('a') as stream:
        res=subprocess.run(call,stdout=stream,stderr=subprocess.STDOUT)
    log(G/'queue.jsonl',dict(script=script,args=args,exit=res.returncode))
    if res.returncode:print('FAILED',label,res.returncode,flush=True)
    return res.returncode==0
def ready(a,s):
    return (V/'fit'/f'{a}_{s}'/'done.json').is_file()
def train(s,names):
    require1()
    if not (V/'patches.json').exists():check(cmd('input'),'patch cache')
    for arm in names:
        if ready(arm,s):continue
        if (V/'fit'/f'{arm}_{s}'/'budget_hold.json').exists():continue
        if not cmd('train',arm,s):
            log(G/'training.jsonl',dict(arm=arm,seed=s,status='FAILED_SEE_PRIVATE_TRACE',steps=None))
def evaluate(s,arms):
    require1()
    check(arms)
    pending=[a for a in arms if not (T/f'real_{a}_{s}.csv').exists()]
    if pending:check(cmd('real',s,*pending),'Real VAL')
    speed=[a for a in arms if not (T/f'bench_{a}_{s}.csv').exists()]
    if speed:check(cmd('bench',s,*speed),'Speed')
    exact=[a for a in arms if not (T/f'exact_{a}_{s}_5.csv').exists()]
    if exact:check(cmd('val',s,*exact),'Exact VAL')
def stage2():
    from rg_restore import FIXED,INTERNAL,EXTERNAL,parent,grid
    from rg_metrics import decide
    s=SEEDS[0]
    from concurrent.futures import ThreadPoolExecutor
    def image_pass(arms):
        pending=[a for a in arms if not (T/f'image_{a}_{s}.csv').exists()]
        if pending:check(cmd('vision',s,*pending),'Vision pass')
    # Validation work has no influence on fitting. Start fixed diagnostics first.
    with ThreadPoolExecutor(2) as pool:
        fixed=pool.submit(image_pass,FIXED)
        train(s,['M1','M2','M3','M4','R4','R6'])
        local=[a for a in INTERNAL if ready(parent(a),s)]
        if ready('M4',s):local+=grid()
        vision=pool.submit(image_pass,local)
        train(s,EXTERNAL)
        ext=[a for a in EXTERNAL if ready(a,s)]
        fixed.result()
        vision.result()
    arms=FIXED+local+ext
    evaluate(s,arms)
    result=decide()
    if result['decision']=='WRAPPER':
        p=result['calibration']
        wrappers=[f"wrap_{a}_{p['kappa']}_{p['tau']}" for a in ['R6','CLAHE',*EXTERNAL]]
        evaluate(s,wrappers)
    dp=L/'pivot_decision.json'
    if dp.exists() and obj(dp).get('provisional'):
        log(G/'decision_history.jsonl',obj(dp))
        dp.unlink()
    lock(dp,result)
def stage3():
    # Ranking is by validation only, common training plan on the other two seeds.
    from rg_metrics import collect
    from rg_restore import grid
    p=obj(L/'pivot_decision.json')
    if p['decision'] not in ['METHOD','WRAPPER']:return
    top=sorted([k for k in p['completed'] if k!='M5'],key=lambda k:-p['completed'][k]['psnr'])[:3]
    for s in SEEDS[1:]:
        names=list(dict.fromkeys(['M4','R4','R6']+top))
        train(s,names);check(all(ready(k,s) for k in names),'missing seed')
        a=['Input','CLAHE','R4','R6','R6Combined','M4',*top,*grid()]
        if p['decision']=='WRAPPER':
            cfg=p['calibration']
            a.extend(f"wrap_{k}_{cfg['kappa']}_{cfg['tau']}" for k in ['R6','CLAHE']+top)
        evaluate(s,a)
    collect()
def record_holds():
    from rg_metrics import decide
    if not (L/'pivot_decision.json').exists() or obj(L/'pivot_decision.json').get('provisional'):
        q=dict(decision='HOLD_GATE1',eligible_for_test=False)
        if (L/'gate1.json').exists() and obj(L/'gate1.json')['status']=='PASS':q=decide()
        # A progress snapshot is not an immutable selection.
        (L/'pivot_progress.json').write_text(json.dumps(q,indent=2)+'\n')
        progress=L/'pivot_decision.json'
        if q.get('decision','').startswith('HOLD'):
            progress.write_text(json.dumps(dict(q,provisional=True),indent=2)+'\n')
    # Lack of an authorized SD7K asset is an independent scientific stop.
    if not (L/'final_freeze.json').exists():
        (L/'final_freeze.json').write_text(json.dumps(dict(status='HOLD',seeds=[],datasets=[],hashes={},
           reason='No SD7K image rights or authorized data. No complete matched three-seed confirmatory freeze. No official TEST access.'),indent=2)+'\n')
    check(not freeze_ready(),'new scientific freeze requires a verified data-specific single-shot runner')
    lock(L/'official_status.json',dict(DocHighlight_test=0,SD7K_test=0,synthetic_test=0,zero_shot=0,
        state='SEALED',test_access=False,reason='SD7K unavailable, incomplete matched freeze'))
if __name__=='__main__':
    if sys.argv[1]=='2':stage2()
    elif sys.argv[1]=='3':stage3()
    elif sys.argv[1]=='4':record_holds()
