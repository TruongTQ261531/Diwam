"""Recompute numerical conclusions offline, independent of PyTorch, network, or private data."""
from rg21_report import results,latency,summary,grouped
from rg21_config import *
from rg_gate import cp,require1,shape
import math
def paths():
    docs=['.gitignore','.gitattributes','README.md','DIWAM_STATUS.md','run_local_rtx3050.sh','run_local_rtx3050.ps1']
    files=[ROOT/p for p in docs]+[p for p in (ROOT/'src').glob('*') if p.suffix in ['.py','.sh']]
    for p in A.rglob('*'):
        if p.is_dir():continue
        check(p.suffix in ['.csv','.log','.txt','.json','.jsonl','.tex','.md','.png','.pdf'],str(p))
        check(p.suffix not in ['.png','.pdf'] or (A/'paper_assets') in p.parents)
        files.append(p)
    for p in files:check(not p.is_symlink() and p.stat().st_size<50_000_000,p.name)
    return sorted(files,key=lambda p:p.relative_to(ROOT).as_posix())
def manifest():
    s=''.join(sha(p)+'  '+p.relative_to(ROOT).as_posix()+'\n' for p in paths())
    (ROOT/'SHA256SUMS').write_bytes(s.encode())
def equal(expected,actual):
    check(len(expected)==len(actual))
    for a,b in zip(expected,actual):
        check(set(a)==set(b))
        for k,v in a.items():
            if str(v)==str(b[k]):continue
            check(math.isclose(float(v),float(b[k]),abs_tol=1e-11,rel_tol=1e-11),'mismatch '+str((k,v,b[k])))
def audit():
    files={k:h for h,k in (r.split('  ',1) for r in (ROOT/'SHA256SUMS').read_text().splitlines())}
    for k,h in files.items():
        p=ROOT/k;check(p.resolve().is_relative_to(ROOT) and not p.is_symlink() and sha(p)==h,k)
    q=verify();require1()
    check(set(files)>={p.relative_to(ROOT).as_posix() for p in paths() if (D/'local-val') not in p.parents and p.name!='hardware.csv'})
    check(sha(L/'cpu_handoff.json')==q['cpu_handoff'] and sha(G/'verified.csv')==obj(L/'split_lock_v2.json')['verified'])
    check(sha(L/'edges_v2.csv')==obj(L/'split_lock_v2.json')['links'])
    tr=obj(L/'transport21.json')
    check(sha(L/'ranges21.csv')==tr['ranges'] and tr['plan']==sha(PLAN))
    rows=read(L/'ranges21.csv')
    check(len(rows)==2053)
    truth={r['doc']:r for r in read(G/'verified.csv')}
    for r in rows:
        if r['role']=='TEST_SEALED':continue
        z=truth[r['doc']]
        check(r['gt']==z['gt'] and r['in']==z['source'] and r['start']==z['start'] and r['end']==z['end'])
    for role,n,g in [('TRAIN',1242,1207),('VAL',311,303),('TEST_SEALED',500,None)]:
        subset=[r for r in rows if r['role']==role]
        check(len(subset)==len(set(r['doc'] for r in subset))==n)
        if g:check(len(set(r['group'] for r in subset))==g)
    check(all(len(set(z['role'] for z in v))==1 for v in grouped(rows,['group']).values()))
    synthetic=obj(L/'synthetic_v2_1.json')
    check(sha(T/'symmetry_L3.csv')==synthetic['symmetry'] and sha(L/'synth_val_pixels.csv')==synthetic['val_pixels'])
    check(len(read(L/'synth_val_pixels.csv'))==720)
    for r in read(T/'symmetry_L3.csv'):check(float(r['max_pair_mean_error'])<1e-12 and abs(float(r['left'])-float(r['right']))<1e-12)
    for name,n in [('VAL',120),('TEST',130)]:
        roster=synthetic['rosters'][name];check([p['page'] for p in roster]==list(range(n)))
        for v in grouped(roster,['pair']).values():
            check(len(v)==2 and len({r['field'] for r in v})==1 and {r['reflected'] for r in v}=={False,True})
    frozen=obj(L/'final_freeze.json')
    if frozen['status']=='HOLD':
        check(obj(L/'official_status.json')['state']=='SEALED')
    else:
        check(shape(frozen) and all(frozen['checks'].values()))
        check(all(sha(ROOT/k)==h for k,h in frozen['bindings'].items()))
    check(sum(float(r['core_seconds']) for r in read(G/'model_cpu.csv'))<=q['cpu_training_cap'])
    ckpt=read(D/'checkpoints.csv')
    check(len(ckpt)==9 and {(r['arm'],int(r['seed'])) for r in ckpt}=={(a,s) for a in ['R4','R6','M1-M4'] for s in SEEDS})
    check(all(obj(L/'private21.json')['payload'][r['path']]==r['sha256'] for r in ckpt))
    smoke=obj(G/'smoke21.json')
    check(smoke['resume_equal'] and smoke['incomplete_freeze_rejected'] and smoke['parameters']==29159715 and smoke['steps']==1)
    tab,ci=results();equal(tab,read(D/'summary.csv'));equal(ci,read(D/'paired.csv'));equal(latency(),read(D/'latency.csv'))
    current=grouped(read(D/'ocr.csv'),['arm','seed','reader','level'])
    equal([dict(arm=a,seed=s,reader=v,level=l,**summary(z,v)) for (a,s,v,l),z in sorted(current.items())],read(D/'coverage_ocr.csv'))
    original=grouped(read(T/'diagnostic_pages.csv'),['arm','reader','level'])
    diag=read(T/'pareto_val_diagnostic.csv')
    check(len(diag)==280)
    for r in diag:
        z=original[r['arm'],r['reader'],r['level']]
        equal([dict(arm=r['arm'],reader=r['reader'],level=r['level'],**summary(z,r['reader'],balanced=False))],[r])
    print(f'{len(files)} hashes verified. Replayed {len(ci)} paired comparisons, {len(diag)} diagnostic rows and {len(current)} OCR coverage rows.')
if __name__=='__main__':
    if sys.argv[1:]==['--manifest']:manifest()
    audit()
