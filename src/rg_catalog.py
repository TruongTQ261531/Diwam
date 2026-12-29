from rg_sources import *
import re
pairs={'SD7K':'CXH-Research/DocShadow-SD7K','ShadowRefiner':'movingforward100/Shadow_R','DocRes':'ZZZHANG-jx/DocRes','Restormer':'swz30/Restormer','NAFNet':'megvii-research/NAFNet'}
def visit(name,url):
    r=fetch((name,url));log(G/'access.jsonl',r);print(name,r['http'],flush=True)
    if r['http']=='200':return (V/'catalog'/name).read_text()
def lookup(item):
    name,repo=item
    page=visit(name,'https://github.com/'+repo)
    if not page:return
    rev=re.search('currentOid":"([0-9a-f]{40})',page).group(1)
    for path in set(re.findall('"path":"((?:license|readme)(?:[.][a-z]+)?)"',page,re.I)):
        visit(name+'_'+path.lower(),'https://raw.githubusercontent.com/'+repo+'/'+rev+'/'+path)
if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:list(pool.map(lookup,pairs.items()))
    for k in ['sd7k','sd7k_v1']:visit('hf_'+k,'https://huggingface.co/api/datasets/jsonjiao/'+k)
    for k in ['RealDAE','Jung+Kligler+document+shadow','Kligler+shadow']:visit('git_'+k,'https://github.com/search?q='+k+'&type=repositories')
