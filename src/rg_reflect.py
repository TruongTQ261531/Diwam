"""Extra post hoc check for position confounding, restricted to input Tesseract VAL."""
from rg_illum import *
def run():
    design=obj(L/'illumination_diagnostic.json')
    check(design['protocol']==sha(L/'protocol_v2.json') and design['level']==3 and design['reader']=='Tess')
    key='Tess';level=3;target=V/'reflect_Tess';target.mkdir(exist_ok=True)
    rd=Tess();allrows=[]
    try:
        for i,page in enumerate(val()):
            p=target/f'{i}.json'
            if not p.exists():
                y=render(page);x=cv.flip(degrade(cv.flip(y,1),i,level),1)
                lock(p,score(key,rd,x,x,y,page,level))
            allrows.extend(obj(p))
            if i%10==0:print('reflected',i,flush=True)
    finally:rd.close()
    check(len(allrows)==2400)
    save(T/'reflected_Tess_3.csv',allrows)
if __name__=='__main__':run()
