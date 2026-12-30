"""Build an author-only transport, with no TEST images or TEST transcript."""
from rg21_eval import *
from rg_synth import FONTS,D as source
import zipfile
def build_kit(dest):
    verify();payload={}
    for s in SEEDS:
        hashes(s)
        for p in weights(s):
            for k in (p,p.parent/'done.json'):payload[k.relative_to(V).as_posix()]=k
    for f in FONTS:payload['fonts/'+P(f).name]=P(f)
    for package in ['fonts-dejavu-core','fonts-noto-cjk']:
        payload['fonts/'+package+'.txt']=P('/usr/share/doc')/package/'copyright'
    for lang in ['eng','chi_sim']:
        name=lang+'.traineddata';payload['tessdata/'+name]=OLD/'private/real/tessdata'/name
    payload['tessdata/NOTICE.txt']=P('/usr/share/doc/tesseract-ocr-eng/copyright')
    payload['synth_VAL.json']=V/'synth_VAL.json'
    payload['source_fields.csv']=source/'source_fields.csv'
    check(sha(payload['synth_VAL.json'])==obj(L/'synthetic.json')['sheets'][0]['sha256'])
    check(sha(payload['source_fields.csv'])==obj(L/'synthetic.json')['source'])
    dest.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for k,f in sorted(payload.items()):
            z.writestr(zipfile.ZipInfo(k,(2026,12,28,0,0,0)),f.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    lock(L/'private21.json',dict(sha256=sha(dest),payload={k:sha(f) for k,f in payload.items()}))
    with zipfile.ZipFile(dest) as z:check(all(sha(z.read(n))==sha(f) for n,f in payload.items()))
    print(dest,sha(dest))
if __name__=='__main__':build_kit(P(sys.argv[1]))
