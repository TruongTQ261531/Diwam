"""Independent identity, coverage and consistency checks for the shareable evidence."""
from rg_gate import *
import math
def run():
    check(sha(L/'protocol_v2.json')=='6eccbd7e115830b4d7568093d3f9db10acab2b7e6f390eae9d248db5d068de0c')
    protocol=obj(L/'protocol_v2.json')
    check(protocol['seeds']==SEEDS and protocol['revision']==REV)
    check(sha(ROOT/'src/rg_synth.py')==obj(L/'synthetic.json')['code'])
    check(obj(L/'synthetic.json')['protocol']==sha(L/'protocol_v2.json'))
    check([(r['split'],r['fields']) for r in obj(L/'synthetic.json')['sheets']]==[('VAL',2400),('TEST',2600)])
    check(clean())
    if (L/'gate1.json').exists():check(gate1())
    if (L/'split_lock_v2.json').exists():
        rows=read(L/'group_manifest_v2.csv')
        sizes=obj(L/'split_lock_v2.json')['sizes']
        check(all(sum(z['role']==k for z in rows)==v for k,v in sizes.items()))
        check(sum(sizes.values())==2201)
    logrows=[json.loads(l) for l in (G/'transfer.jsonl').read_text().splitlines()]
    regions={(r['doc'],r['start'],r['end']) for r in logrows if r['ok'] and r['http']=='206' and r['bytes']==r['end']-r['start']+1}
    verified=G/('verified.csv' if (G/'verified.csv').exists() else 'verified_partial.csv')
    if verified.exists():
        z=read(verified);check(len({r['doc'] for r in z})==len(z))
        for r in z:
            if r['existing']=='0':check((r['doc'],int(r['start']),int(r['end'])) in regions)
            for k in ['gt','source','feature_sha']:check(len(bytes.fromhex(r[k]))==32)
        if len(z)==1701:check(sum(int(r['existing']) for r in z)==128)
    for q in read(G/'fixture_cost.csv'):
        check(q['adapter']==sha(ROOT/'src/rg_external.py') and q['model']==sha(ROOT/'src/rg_arch.py'))
    for r in read(T/'clean_quality.csv'):
        if r['language']!='all':continue
        n=int(r['exact']);b=int(r['max_breaks'])
        check(abs(float(r['identity_upper'])-(1-.05**(1/n)))<1e-12)
        check(cp(b,n)<=.005<cp(b+1,n))
    for q in read(T/'severity_ci.csv'):
        k=q['engine'];c=read(T/f'clean_{k}.csv');w=read(T/f"optics_{k}_{q['level']}.csv")
        def rates(rows):
            sums={}
            for r in rows:
                ed,n=sums.get(r['doc'],(0,0));sums[r['doc']]=(ed+int(r['edits']),n+int(r['chars']))
            return np.array([100*e/n for _,(e,n) in sorted(sums.items())])
        delta=rates(w)-rates(c);check(len(delta)==120)
        ix=np.random.default_rng(SEEDS[0]).integers(0,120,size=(10000,120))
        lo,hi=np.percentile(delta[ix].mean(1),[2.5,97.5])
        check(np.allclose([delta.mean(),lo,hi],[float(q[k]) for k in ['mean','lo','hi']],atol=1e-10,rtol=0))
    if (T/'reflection_ci.csv').exists():
        import collections
        design=obj(L/'illumination_diagnostic.json')
        check(design['protocol']==sha(L/'protocol_v2.json') and design['level']==3)
        for r in read(T/'reflection_ci.csv'):
            def per_page(path):
                s=collections.defaultdict(list)
                for t in read(path):
                    if t['lang']==r['lang']:s[t['doc']].append(t)
                check(len(s)==120 and all(len(v)==10 for v in s.values()))
                def score(q):
                    if r['metric']=='blank_pp':return 10*sum(int(t['blank']) for t in q)
                    return 100*sum(int(t['edits']) for t in q)/sum(int(t['chars']) for t in q)
                return np.array([score(s[k]) for k in sorted(s)])
            dif=per_page(T/'reflected_Tess_3.csv')-per_page(T/'optics_Tess_3.csv')
            ix=np.random.default_rng(SEEDS[0]).integers(0,120,size=(10000,120))
            lo,hi=np.percentile(dif[ix].mean(1),[2.5,97.5])
            check(np.allclose([dif.mean(),lo,hi],[float(r[key]) for key in ['mean','lo','hi']],atol=1e-10,rtol=0))
    for r in read(A/'CLAIM_EVIDENCE_MATRIX_V2.csv'):check(sha(A/r['file'])==r['sha256'])
    for k in ['DocHighlight_test','synthetic_test','SD7K_test','zero_shot','test_access']:
        check(not obj(L/'official_status.json')[k])
    check(not freeze_ready())
    print('Verified locked protocol, numerical rosters, paired CIs, clean limits, references and TEST seals.')
if __name__=='__main__':run()
