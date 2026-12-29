from rg_catalog import *
paths={'sd_data':'https://openxlab.org.cn/datasets/lkljty/ShadowDocument7K',
'sd_web':'https://cxh-research.github.io/DocShadow-SD7K/',
'sd_mirror':'https://1drv.ms/u/s!Avp0JjwC1wv5jhx6TxHfjlL4BMuA?e=GFTcze',
'jung_author':'https://www.kaggle.com/datasets/xuhangc/jungs-dataset',
'kligler_author':'https://www.kaggle.com/datasets/xuhangc/kliglers-dataset',
'RealDAE_readme':'https://huggingface.co/datasets/FahNos/RealDAE/raw/main/README.md',
'realdae_release':'https://github.com/amber-zheng/RealDAE',
'springer':'https://link.springer.com/journal/11760/submission-guidelines',
'lpips_pub':'https://raw.githubusercontent.com/richzhang/PerceptualSimilarity/master/LICENSE',
'lpips_alex':'https://download.pytorch.org/models/alexnet-owt-7be5be79.pth'}
if __name__=='__main__':
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(fetch,paths.items()):
            log(G/'access.jsonl',r);print(r['name'],r['http'],r['curl'],flush=True)
