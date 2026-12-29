from rg_sources import *
more={'github_sd':'https://github.com/whdcumt/DocShadow-SD7K','github_sf':'https://github.com/Jianest/ShadowRefiner',
 'github_naf':'https://github.com/megvii-research/NAFNet','github_rest':'https://github.com/swz30/Restormer',
 'real_card':'https://huggingface.co/api/datasets/FahNos/RealDAE','hf_sd7k':'https://huggingface.co/api/datasets?search=SD7K',
 'openxlab':'https://openxlab.org.cn/','openxlab_api':'https://openxlab.org.cn/api/v1/datasets',
 'sd_paper':'https://arxiv.org/abs/2308.14221','sf_paper':'https://arxiv.org/abs/2405.03133',
 'git_sd7k':'https://github.com/search?q=DocShadow-SD7K&type=repositories','git_sf':'https://github.com/search?q=ShadowRefiner&type=repositories',
 'git_docres':'https://github.com/ZZZHANG-jx/DocRes',
 'sd_master':'https://raw.githubusercontent.com/whdcumt/DocShadow-SD7K/master/README.md',
 'rest_mit':'https://raw.githubusercontent.com/swz30/Restormer/master/LICENSE.md',
 'git_realdae':'https://github.com/lvzhaoyang/Real-World-Image-Shadow-Removal',
 'rest_txt':'https://raw.githubusercontent.com/swz30/Restormer/master/LICENSE.txt'}
if __name__=='__main__':
    with ThreadPoolExecutor(5) as ex:
        for r in ex.map(fetch,more.items()):
            log(G/'access.jsonl',r);print(r['name'],r['http'],flush=True)
