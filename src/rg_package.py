"""Freeze a numerical research snapshot separately from active CPU jobs."""
from rg_base import *
import subprocess,shutil,zipfile,re,tempfile
fig=re.compile('fig(1_architecture_rgdipr|2_mechanism_f13_decoupling|3_risk_recovery_pareto|4_efficiency_bubble)\\.(pdf|png)')
def files(root):
    a=root/'advance_v2'
    src=list((root/'src').glob('rg_*.py'))+[root/k for k in ['src/queue_rgdipr.sh','src/advance_v2_replay.sh','src/rg_diagnostic.sh','README.md']]
    for f in sorted(src+[k for k in a.rglob('*') if k.is_file()]):
        if f.name.endswith(('.new','.tmp','.part')):continue
        if f.name=='verified_partial.csv' and (a/'logs/verified.csv').exists():continue
        check(not f.is_symlink() and f.resolve().is_relative_to(root.resolve()) and f.stat().st_size<30*1024**2,str(f))
        path=f.relative_to(root)
        if f.suffix in ['.pdf','.png']:
            check(path.parent==P('advance_v2/paper_assets/figures') and fig.fullmatch(f.name))
        else:
            check(f.suffix in ['.py','.sh','.md','.tex','.csv','.json','.jsonl','.txt','.log'],path)
            s=f.read_text()
            check(not re.search(r'(?i)(?:AKIA[A-Z0-9]{16}|gh[pousr]_[0-9a-z]{30,}|hf_[a-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|x-amz-signature=[a-f0-9]+|[?&]access_token=)',s),path)
            if f.suffix=='.csv':
                h=s.partition('\n')[0]
                check(not set(h.lower().split(','))&{'truth','transcript','prediction','text','string','ocr','label','raw','secret','password','token'},path)
            if f.suffix=='.jsonl':
                for line in s.splitlines():json.loads(line)
        yield path
def manifest(root):
    (root/'SHA256SUMS').write_text(''.join(f'{sha(root/p)}  {p}\n' for p in files(root)))
def archive(root,path):
    with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in [P('SHA256SUMS'),*files(root)]:
            item=zipfile.ZipInfo(str(p),date_time=(2026,1,1,0,0,0))
            item.compress_type=zipfile.ZIP_DEFLATED
            item.external_attr=(0o100755 if p.suffix=='.sh' else 0o100644)<<16
            z.writestr(item,(root/p).read_bytes())
def run():
    check(V.is_dir() and not V.is_relative_to(ROOT))
    bucket=V/'releases';bucket.mkdir(exist_ok=True)
    d=P(tempfile.mkdtemp(prefix='release_',dir=bucket));root=d/'snapshot'
    print('Release directory',d,flush=True)
    for p in files(ROOT):
        (root/p).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/p,root/p)
        if p.suffix=='.sh':(root/p).chmod(0o700)
    env=dict(os.environ,PYTHONPATH='src',PYTHONHASHSEED='0',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    for script in ['progress','fit_audit','stats','stage','fig','report','audit']:
        subprocess.run([sys.executable,'src/rg_'+script+'.py']+(['4'] if script=='stage' else []),check=True,cwd=root,env=env)
    manifest(root)
    z=d/'DiWaM-v2-evidence.zip';archive(root,z)
    with zipfile.ZipFile(z) as f:
        check(f.testzip() is None)
        f.extractall(d/'clean')
    with (d/'replay.log').open('w') as log:
        subprocess.run(['bash','src/advance_v2_replay.sh'],cwd=d/'clean',env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    print((d/'replay.log').read_text(),flush=True)
    check(list(files(root))==list(files(d/'clean')))
    (d/'archive.sha256').write_text(sha(z)+'  '+z.name+'\n')
    print(sha(z),flush=True)
    temp=bucket/'last.tmp';temp.write_text(str(d));os.replace(temp,bucket/'last')
if __name__=='__main__':run()
