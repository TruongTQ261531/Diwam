"""DiWaM V2 configuration. Private and public roots never overlap."""
from pathlib import Path as P
import os,sys,csv,json,hashlib,time,datetime
ROOT=P(__file__).resolve().parent.parent
OLD=P(os.environ.get('DIWAM_V1',ROOT.parent/'diwam_docshr')).resolve()
V=P(os.environ.get('RG_PRIVATE',OLD/'private/v2')).resolve()
A=ROOT/'advance_v2';L=A/'locks';G=A/'logs';T=A/'metrics'
def check(flag,msg='invalid ledger'):
    if not flag:raise ValueError(msg)
def sha(o):
    if isinstance(o,bytes):return hashlib.sha256(o).hexdigest()
    with open(o,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def stamp():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):
    with open(p,encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def save(p,z):
    tmp=p.with_suffix(p.suffix+'.new')
    with tmp.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,list(z[0]),lineterminator='\n');w.writeheader();w.writerows(z)
    os.replace(tmp,p)
def obj(p):return json.loads(p.read_text(encoding='utf8'))
def lock(f,z):
    if f.exists():check(obj(f)==z,str(f)+' lock mismatch');return
    with open(f,'x',encoding='utf8',newline='\n') as out:out.write(json.dumps(z,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def log(f,z):
    with open(f,'a') as out:out.write(json.dumps(dict(utc=stamp(),**z))+'\n')
def legacy():
    check((OLD/'advance/locks/search.json').is_file(),'Missing private DiWaM workspace')
    os.chdir(OLD);sys.path.insert(0,str(OLD/'src'))
REV='94165eab2ea24bd9c4b533f1847c4450fc5ef378'
SEEDS=[20261228,20261229,20261230]
