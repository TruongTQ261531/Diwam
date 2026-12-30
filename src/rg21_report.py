"""Snapshot active queues without mixing old ablations or extrapolating partial panels."""
from rg21_stats import *
from rg_gate import paired
from rg21_paper import grouped,latex,figures
M=['M1','M2','M3','M4']
LIGHT=['R4','R6','R6Combined',*M]
COLS=['arm','doc','group','psnr','seed','sha','ssim']
def reuse_input():
    # At L0 every raster is unchanged. L1–5 use only the unchanged unreflected half.
    records=read(D/'ocr.csv')
    existing={(r['reader'],int(r['level']),int(r['page'])):r for r in records if r['arm']=='Input'}
    roster=obj(L/'synthetic_v2_1.json')['rosters']['VAL']
    for lev in range(6):
        for v in ('PP','Tess'):
            old=grouped(read(T/f'optics_{v}_{lev}.csv'),['doc'])
            for i,p in enumerate(roster):
                if lev and (p['reflected'] or p['field']!=i):continue
                fields=sorted(old[f'VAL-{i:03}',],key=lambda r:int(r['slot']))
                b=[[int(r[k]) for k in ('edits','we','blank','exact','chars','words')] for r in fields]
                q=row(v,lev,i,'Input',SEEDS[0],b,[r[:4] for r in b])
                if (v,lev,i) in existing:
                    check(all(str(y)==existing[v,lev,i][k] for k,y in q.items()))
                else:records.append(q)
    save(D/'ocr.csv',records)
    # The old Input panel already has all 311 full-resolution comparisons and both readers.
    others=[z for z in read(D/'real.csv') if z['arm']!='Input']
    for z in read(T/f'real_Input_{SEEDS[0]}.csv'):
        z['candidates']=z.pop('ref_candidates');others.append(z)
    save(D/'real.csv',others)
    f=D/'proxy.csv'
    proxy=[z for z in read(f) if z['arm']!='Input'] if f.exists() else []
    save(f,proxy+read(T/f'proxy_Input_{SEEDS[0]}.csv'))
def collect():
    from rg21_eval import hashes
    from rg21_score import export
    verify();D.mkdir(exist_ok=True,parents=True)
    fitted=obj(L/'cpu_handoff.json')['rows'];inventory=[]
    for s in SEEDS:
        for k,h in hashes(s).items():
            p=V/k;q=obj(p.parent/'done.json')
            a=q.get('arm','M1-M4')
            inventory.append(dict(arm=a,seed=s,path=k,sha256=h,cpu_s=q['cpu_s']))
            if s!=SEEDS[0] or a=='M1-M4':
                fitted.append(dict(arm=a,seed=s,core_seconds=q['cpu_s'],state='COMPLETE',last_logged_step=q.get('steps',10),resume_sha=''))
    save(G/'model_cpu.csv',fitted);save(D/'checkpoints.csv',inventory)
    diagnosis();export(work/'val',D);reuse_input()
    rows={}
    def insert(r):
        key=r['arm'],int(r['seed']),r['doc']
        if key in rows:
            check(rows[key]['sha']==r['sha'] and abs(float(rows[key]['ssim'])-float(r['ssim']))<1e-8,'nonmatching prediction')
        rows[key]={k:r[k] for k in COLS}
    for a in FIXED+LIGHT[:3]:
        for r in read(T/f'image_{a}_{SEEDS[0]}.csv'):insert(r)
    for sub in ['primary','screen']:
        for p in sorted((work/sub).glob('*/*.json')):
            for r in obj(p):insert(r)
    if (D/'real.csv').exists():
        for r in read(D/'real.csv'):
            if r['arm'] in FIXED+LIGHT:insert(r)
    save(D/'images.csv',[rows[k] for k in sorted(rows)])
    save(D/'snapshot.csv',[dict(utc=stamp(),plan=sha(PLAN),primary=len(rows),test_access=0)])
    return rows
def bygroup(rows,metric):
    return {k:float(np.mean([float(r[metric]) for r in z])) for (k,),z in grouped(rows,['group']).items()}
def results():
    data=grouped(read(D/'images.csv'),['arm','seed'])
    ids={r['key'].split('/')[1]:r['group'] for r in read(L/'group_manifest_v2.csv') if r['role']=='VAL'}
    scores={};table=[];diff=[]
    for s in SEEDS:
        for a in (FIXED if s==SEEDS[0] else [])+LIGHT:
            z=data[a,str(s)]
            check(len(z)==len({r['doc'] for r in z}) and all(ids[r['doc']]==r['group'] for r in z))
            ok=len(z)==311
            v=dict(arm=a,seed=s,pages=len(z),groups=len({r['group'] for r in z}),state='COMPLETE' if ok else 'PENDING')
            for k in ['psnr','ssim']:
                g=bygroup(z,k)
                if ok:scores[a,s,k]=g
                v[k]=float(np.mean(list(g.values()))) if ok else ''
            table.append(v)
    for a in LIGHT:
        if a=='R6Combined':continue
        for seeds in [[s] for s in SEEDS]+[SEEDS]:
            for k in ('psnr','ssim'):
                b='R6Combined'
                if not all((q,s,k) in scores for s in seeds for q in (a,b)):continue
                def bundle(q):return {d:{s:scores[q,s,k][d] for s in seeds} for d in scores[q,seeds[0],k]}
                diff.append(dict(arm=a,reference=b,seed=seeds[0] if len(seeds)==1 else 'pooled',metric=k,**paired(bundle(a),bundle(b))))
    return table,diff
def latency():
    out=[]
    for t in (1,4):
        for (a,),rs in sorted(grouped(read(D/f'latency_{t}.csv'),['arm']).items()):
            check(len(rs)==5 and len(set(r['doc'] for r in rs))==5)
            ms=[float(r['ms']) for r in rs]
            out.append(dict(threads=t,arm=a,pages=5,median_ms=np.median(ms),max_ms=max(ms),min_ms=min(ms)))
    return out
def ledger(img):
    out=read(G/'history_before_21.csv')
    def add(a,s,n,phase,dataset,state,f,reader=''):
        out.append(dict(phase=phase,arm=a,reader=reader,seed=s,dataset=dataset,n=n,result=state,source=f.relative_to(A).as_posix()))
    for f in sorted(T.glob('image_M5_*_20261228.csv')):
        z=read(f);add(z[0]['arm'],SEEDS[0],len(z),'v2.0 image','DocHighlight VAL','COMPLETE',f)
    for f in [T/'real_Input_20261228.csv',T/'proxy_Input_20261228.csv']:
        add('Input',SEEDS[0],len(read(f)),'v2.0 '+f.name.split('_')[0],'DocHighlight VAL','COMPLETE',f)
    for r in read(D/'checkpoints.csv'):
        add(r['arm'],r['seed'],1242,'2.1 fit','DocHighlight TRAIN','REUSED' if r['arm'] in LIGHT[:2] and int(r['seed'])==SEEDS[0] else 'COMPLETE',D/'checkpoints.csv')
    for z in img:
        add(z['arm'],z['seed'],z['pages'],'2.1 image','DocHighlight VAL',z['state'],D/'images.csv')
    for z in read(T/'pareto_val_diagnostic.csv'):
        add(z['arm'],SEEDS[0],z['fields'],'2.0 diagnostic','Synth VAL L'+z['level'],z['status'],T/'pareto_val_diagnostic.csv',z['reader'])
    for k in ['real','proxy','grid','ocr']:
        f=D/(k+'.csv')
        if not f.exists():continue
        keys=['arm','seed']+(['reader'] if k in ['proxy','ocr'] else [])+(['level'] if k=='ocr' else [])
        for key,rs in sorted(grouped(read(f),keys).items()):
            syn=k=='ocr'
            tag='Synth 2.1 VAL L'+key[3] if syn else 'DocHighlight VAL'
            add(key[0],key[1],len(rs)*(20 if syn else 1),'2.1 '+k,tag,'COMPLETE' if len(rs)==(120 if syn else 311) and k!='proxy' else 'PARTIAL',f,key[2] if len(key)>2 else '')
    for r in latency():add(r['arm'],SEEDS[0],5,'2.1 latency '+str(r['threads'])+'T','DocHighlight VAL','COMPLETE',D/'latency.csv')
    add('NAFNet',SEEDS[0],1,'2.1 smoke','random CPU fixture','PASS',G/'smoke21.json')
    save(A/'ALL_DEV_RUNS.csv',out)
def text_report(table,diff):
    cpu=sum(float(r['core_seconds']) for r in read(G/'model_cpu.csv'))
    start=read(D/'snapshot.csv')[0]['utc']
    blanks=read(T/'pareto_val_diagnostic.csv')
    lines=['# DiWaM 2.1 · Kết quả phát triển', '',f'Ảnh chụp tiến độ {start}. Mã protocol SHA-256 `{sha(PLAN)}`.','',
       '**HOLD.** Chưa có bằng chứng để kết luận dương. DocHighlight TEST 0/500 cặp và SynthText-Illum TEST 0/2.600 ô. Chưa chọn τ. NAFNet CPU dừng ở bước 150/311. Smoke test chỉ dùng tensor ngẫu nhiên.','',
       f'Huấn luyện đã ghi {cpu:.2f}/14.400 giây CPU. Còn {14400-cpu:.2f} giây trong ngân sách huấn luyện. Thời gian suy luận và OCR được theo dõi riêng. Mỗi seed có mô hình R4, hồi quy R6 và bốn bộ tham số tinh chỉnh. R6Combined dùng lại R6. M5 là cổng hậu xử lý.','',
       '## DocHighlight VAL · 1024 px','','Trung bình đều theo 303 nhóm sau khi tính trung bình các trang cùng nhóm. Chỉ báo điểm nếu đủ 311 trang. Dấu gạch thể hiện công việc chưa hoàn tất.','',
       '| Phương pháp | Seed | Trang | PSNR (dB) | SSIM |','|---|---:|---:|---:|---:|']
    for r in table:
        nums=[format(r[k],'.6f') if r[k]!='' else '—' for k in ('psnr','ssim')]
        lines.append('| {} | {} | {} | {} | {} |'.format(r['arm'],r['seed'],r['pages'],*nums))
    lines+=['','## M4 trừ R6Combined','','Bootstrap ghép cặp 10.000 lần theo nhóm. Dòng pooled lấy trung bình các seed trong cùng nhóm trước khi lấy mẫu lại.','',
        '| Seed | Chỉ số | Chênh lệch | KTC 95% |','|---|---|---:|---:|']
    for r in diff:
        if r['arm']=='M4':lines.append('| {} | {} | {:+.6f} | [{:+.6f}, {:+.6f}] |'.format(r['seed'],r['metric'],r['mean'],r['lo'],r['hi']))
    if any(z['seed']=='pooled' and z['arm']=='M4' for z in diff):
        mean=lambda a,k:np.mean([z[k] for z in table if z['arm']==a])
        lines+=['',f"Trung bình ba seed đạt {mean('M4','psnr'):.5f} dB, SSIM {mean('M4','ssim'):.6f} ở M4 và {mean('R6Combined','psnr'):.5f} dB, SSIM {mean('R6Combined','ssim'):.6f} ở R6Combined. M4 chưa đạt mục tiêu đồng thời. M5 vẫn cần hiệu chuẩn trên VAL trước khi có thể kết luận."]
    lines+=['','## Độ trễ CPU độc lập','','Trung vị của 5 trang VAL cố định sau khởi động, 3 lần đo mỗi trang. Điểm κ=32 và τ=0,12 chỉ dùng đo tốc độ. Các phép đo CPU trước đây khác điều kiện tải.','',
        '| Luồng | Phương pháp | ms/trang |','|---:|---|---:|']
    for r in latency():lines.append('| {} | {} | {:.2f} |'.format(r['threads'],r['arm'],r['median_ms']))
    lines+=['','## Bảo toàn ký tự và kiểm tra đối xứng','',
        'VAL tổng hợp có 120 trang, 2.400 ô ở mỗi mức L0–L5. Tại L3, mỗi trường có 60 bản gốc và 60 bản phản chiếu. Trung bình trái và phải bằng nhau trong sai số máy cho M (0,790587) và S (0,292673). Cân bằng vật lý chưa bảo đảm CER bằng nhau giữa EN và ZH.',
        '','L0 Input có 2.074 ô đúng với PP và 2.376 ô đúng với Tess. Giới hạn 4 và 6 lỗi mới tương ứng. Dữ liệu cũ bất đối xứng chỉ có giá trị chẩn đoán. Xem [bảng chẩn đoán](logs/task1_ocr_diagnosis.md).']
    for f,caption in [('real','LPIPS và chỉ số ảnh thật'),('proxy','Reference-Anchored Proxy-CER và Proxy Clean-Regression'),('ocr','Exact OCR tổng hợp')]:
        if not (D/(f+'.csv')).exists():continue
        rows=read(D/(f+'.csv'))
        if f=='ocr':
            z=[r for r in rows if r['arm']=='M4' and int(r['level'])==0 and r['reader']=='PP' and int(r['seed'])==SEEDS[0]]
            lines+=['',f'{caption} có {len(rows)} dòng trang × mức × phương pháp × seed × bộ đọc. M4 seed đầu có {len(z)}/120 trang L0 PP.']
        elif f=='real':
            lines+=['',f'{caption} có {len(rows)} dòng trang × phương pháp × seed. Chỉ dùng làm bằng chứng về độ phủ khi còn thiếu trang.']
        else:lines+=['',f'{caption} có {len(rows)} dòng ô × phương pháp × seed × bộ đọc. Đây là thước đo dựa trên tham chiếu OCR.']
    lines+=['','## Còn phải làm','',
       'Hoàn thành các hàng đợi VAL, kiểm định L0 và chọn điểm vận hành từ lưới cố định. Chạy NAFNet và xác minh lại trên Windows theo [runbook](LOCAL_RTX3050_RUNBOOK.md). Kiểm tra bất lợi PSNR của nhánh có điều chuẩn đồng nhất bằng M3 và M4 trên cùng nhóm. Nếu bất kỳ điều kiện nào không đạt, giữ TEST khóa. Chỉ đánh giá xác nhận một lần sau FROZEN.','',
       'Mọi ảnh, văn bản nhận dạng và trọng số vẫn nằm ngoài Git. Phân nhóm ảnh là biện pháp chống trùng gần, chưa chứng minh độc lập theo phiên chụp. Không có kết luận về tính mới, xếp hạng SOTA hay khả năng được nhận đăng.']
    (A/'MASTER_STATUS_V2_1.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    matrix=[dict(claim=k,state=v,evidence=f) for k,v,f in [
        ('Val illumination symmetry','SUPPORTED','metrics/symmetry_L3.csv'),('Three light fits','SUPPORTED','metrics/lean/checkpoints.csv'),
        ('CPU <800 ms at timing point','SUPPORTED','metrics/lean/latency.csv'),('M4 versus R6Combined','PSNR LOWER, SSIM HIGHER','metrics/lean/paired.csv'),
        ('Dual OCR and clean safety','PENDING','metrics/lean/ocr.csv'),('Reference-Anchored Proxy-CER and Proxy Clean-Regression','PENDING','metrics/lean/real.csv'),
        ('NAFNet CPU smoke','SUPPORTED','logs/smoke21.json'),('NAFNet CUDA and GPU runtime','UNTESTED','LOCAL_RTX3050_RUNBOOK.md'),
        ('Official confirmation','SEALED','locks/final_freeze.json')]]
    save(A/'CLAIM_EVIDENCE_MATRIX_V2_1.csv',matrix)
def main():
    collect()
    t,d=results();save(D/'summary.csv',t);save(D/'paired.csv',d);save(D/'latency.csv',latency())
    for name,rows in [('image',t),('paired',d),('latency',latency())]:latex(A/'paper_assets/tables'/('lean_'+name+'.tex'),rows)
    if (D/'ocr.csv').exists():
        z=grouped(read(D/'ocr.csv'),['arm','seed','reader','level'])
        save(D/'coverage_ocr.csv',[dict(arm=a,seed=s,reader=k,level=l,**summary(rs,k)) for (a,s,k,l),rs in sorted(z.items())])
    figures(A/'paper_assets/lean');ledger(t);text_report(t,d)
if __name__=='__main__':main()
