"""Read only public metadata and license evidence. No remote code execution."""
from rg_base import *
from concurrent.futures import ThreadPoolExecutor
import subprocess
refs=dict(naf='megvii-research/NAFNet',rest='swz30/Restormer',sd='whdcumt/DocShadow-SD7K',
    shadow='Jianestlover/ShadowRefiner',docres='ZZZHANG-jx/DocRes',realdae='yaksoy/Document-Enhancement',kligler='yaksoy/Document-Enhancement')
urls={n+'_'+k:'https://raw.githubusercontent.com/'+r+'/'+branch+'/'+k for n,r in refs.items() for branch in ['main' if n not in ('rest','kligler') else 'master'] for k in ['LICENSE','README.md']}
urls.update(sd7k='https://openxlab.org.cn/datasets/detail/whdcumt/DocShadow-SD7K',paddle='https://huggingface.co/api/models/PaddlePaddle/PP-OCRv5_mobile_rec',paddleonnx='https://huggingface.co/api/models/monkt/paddleocr-onnx',paddle_en='https://huggingface.co/api/models/PaddlePaddle/en_PP-OCRv5_mobile_rec',ocr2='https://huggingface.co/api/models/deepseek-ai/DeepSeek-OCR-2',sd7kmirror='https://huggingface.co/api/datasets?search=DocShadow-SD7K',real='https://huggingface.co/api/datasets?search=RealDAE',jung='https://huggingface.co/api/datasets?search=Jung%20shadow',kligler_data='https://huggingface.co/api/datasets?search=Kligler',pp_mobile='https://huggingface.co/api/models?search=PP-OCRv5_mobile_rec&limit=30')
def fetch(item):
    name,url=item;dest=V/'catalog'/name
    dest.parent.mkdir(exist_ok=True)
    proc=subprocess.run(['curl','--proto','=https','--max-time','25','-LsS','--max-filesize','1500000','-o',str(dest),'-w','%{http_code}',url],capture_output=True)
    code=proc.stdout.decode()
    return dict(name=name,url=url,http=code,curl=proc.returncode,sha256=sha(dest) if code=='200' and dest.exists() else '')
if __name__=='__main__':
    with ThreadPoolExecutor(5) as ex:
        for r in ex.map(fetch,urls.items()):
            log(G/'access.jsonl',r);print(r['name'],r['http'],flush=True)
