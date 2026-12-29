"""Fetch public PP-OCRv5 mobile recognizer with immutable HF revision. No OCR service."""
from rg_base import *
import subprocess
REVISION='682f20538d8c086cb2128e5cfac775e6c4904e85'
def download():
    dest=V/'ppocr';dest.mkdir(exist_ok=True)
    hashes={}
    for file in ['inference.json','inference.yml','inference.pdiparams','config.json']:
        url=f'https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_rec/resolve/{REVISION}/{file}'
        p=dest/file
        if not p.is_file():
            tmp=p.with_suffix('.part')
            q=subprocess.run(['curl','-fsSL','--proto','=https','--max-time','180','--retry','2','--max-filesize','50000000','-o',str(tmp),url])
            check(q.returncode==0 and tmp.stat().st_size>12,'missing '+file)
            os.replace(tmp,p)
        hashes[file]=sha(p)
    lock(L/'ppocr.json',dict(model='PaddlePaddle/PP-OCRv5_mobile_rec',revision=REVISION,license='Apache-2.0',hashes=hashes))
if __name__=='__main__':download()
