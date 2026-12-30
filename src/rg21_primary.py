"""Fill primary paired M4/R6Combined receipts before the slower ablations."""
from rg21_eval import *
def run(s,forward=False):
    verify();legacy()
    from pilot_metrics import ssim
    reference={r['doc']:r for r in read(T/f'image_R6Combined_{SEEDS[0]}.csv')}
    while not (weights(s)[-1].parent/'done.json').exists():time.sleep(4)
    load(s)
    for i,d in enumerate(ids('VAL') if forward else reversed(ids('VAL'))):
        f=work/'primary'/str(s)/(d+'.json')
        screen=work/'screen'/str(s)/(d+'.json')
        if f.is_file() or screen.is_file():continue
        x,y=data(d,'VAL')
        rows=[reference[d]] if s==SEEDS[0] else []
        for a,pred in variants(x,['M4']+(['R6Combined'] if not rows else []),s):
            rows.append(dict(doc=d,group=index()[d]['group'],arm=a,seed=s,psnr=psnr(pred,y),ssim=ssim(pred,y),sha=sha(pred.tobytes())))
        atomic(f,rows)
        if i%25==0:print(s,i,stamp(),flush=True)
if __name__=='__main__':run(int(sys.argv[1]),"--forward" in sys.argv)
