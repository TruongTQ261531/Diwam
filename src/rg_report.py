"""Generate the public Vietnamese status and English LaTeX exhibits from numerical receipts."""
from rg_base import *
import statistics

def get_csv(p):return read(p) if p.is_file() else []
def optional(p):return obj(p) if p.is_file() else {}
def fmt(x,n=3):return f'{float(x):.{n}f}' if x not in ('',None) else '--'
def cells(row):
    return ' & '.join(str(x).replace('_',r'\_') for x in row)+r' \\'
def table(name,caption,head,rows,note):
    d=A/'paper_assets/tables';d.mkdir(parents=True,exist_ok=True)
    body=[r'\begin{table*}[tbp]',r'\centering',r'\caption{'+caption+'}',r'\label{tab:'+name+'}',r'\small',
          r'\begin{tabular}{@{}l'+'r'*(len(head)-1)+'@{}}',r'\toprule',cells(head),r'\midrule']
    body.extend(cells(r) for r in rows)
    body += [r'\bottomrule',r'\end{tabular}',r'\par\smallskip',r'\begin{minipage}{0.97\linewidth}\footnotesize '+note+r'\end{minipage}',r'\end{table*}']
    (d/(name+'.tex')).write_text('\n'.join(body)+'\n')
def generate():
    split=optional(L/'split_lock_v2.json');sizes=split.get('sizes',{})
    gate=optional(L/'gate1.json').get('status','PENDING')
    decision=optional(L/'pivot_decision.json') or optional(L/'pivot_progress.json')
    clean=get_csv(T/'clean_quality.csv')
    controls=[r for r in clean if r['language']=='all']
    verified=G/('verified.csv' if (G/'verified.csv').exists() else 'verified_partial.csv')
    verified_count=len(get_csv(verified))
    imgs=get_csv(T/'vision.csv')
    costs=get_csv(G/'fixture_cost.csv')
    real=get_csv(T/'real_summary.csv')
    ci=get_csv(T/'severity_ci.csv')
    latency=get_csv(T/'latency.csv')
    exact=get_csv(T/'exact_summary.csv')
    calibration=decision.get('calibration')
    tlog=G/'training.jsonl'
    fits=[json.loads(r) for r in tlog.read_text().splitlines()] if tlog.exists() else []
    fitted={r['arm']:r for r in fits if r['status']=='COMPLETE' and r['seed']==SEEDS[0]}
    quality={q['arm']:q for q in imgs+real if q['seed']==str(SEEDS[0])}
    if calibration:
        quality['M5']=quality.get('M5_{kappa}_{tau}'.format(**calibration),{})
    def imgrow(a):
        q=quality.get(a,{})
        return (fmt(q.get('psnr')),fmt(q.get('ssim'),5),fmt(q.get('lpips'),5))
    table('datasets','Coverage of the locked panels. Only development data can be scored.',
        ['Panel','Unit','Fit','Validation','Test','Test scored'],
        [['DocHighlight','pairs',sizes.get('TRAIN','--'),sizes.get('VAL','--'),500,0],
        ['SD7K','pairs','--','--','--',0],['SynthText-Illum','fields',0,2400,2600,0]],
        'The 128 legacy pairs are excluded from model selection. Additional linked groups are quarantined. Synthetic levels share the same fields. A dash denotes unavailable evidence.')
    table('ablation','Ablation on DocHighlight validation, first seed. Higher PSNR and SSIM are better.',
        ['Arm','Addition','Fit','PSNR (dB)','SSIM','LPIPS'],
        [[a,l,'shared' if a=='M5' else ('done' if a in fitted else '--'),*imgrow(a)] for a,l in
          [('M1','Fields'),('M2','Dual path'),('M3','Contrast floor'),('M4','Identity pairs'),('M5','Risk gate')]],
        'M5 requires a single calibrated operating point on the M4 checkpoint. No risk or quality is inferred from architecture tests. Dashes denote unmeasured values.')
    table('transfer','Cross-domain evaluation eligibility.',
        ['Data','Asset status','Evaluation','PSNR','Proxy-CER'],
        [['RealDAE','Missing terms','Sealed','--','--'],['Jung','Portal unavailable','Sealed','--','--'],['Kligler','Portal unavailable','Sealed','--','--']],
        'No images from the three releases entered training or tuning. Real-image recognition would require fixed reference anchors.')
    table('readers','Reader qualification on untreated synthetic validation controls.',
        ['Reader','Exact / total','CER (\\%)','EN WER (\\%)','Blanks','Upper (\\%)','Max. breaks'],
        [[q['engine'],q['exact']+' / '+q['n'],fmt(100*float(q['CER'])),fmt(100*float(q['WER'])),q['empty'],fmt(100*float(q['identity_upper']),4),q['max_breaks']] for q in controls],
        r'Upper denotes the one-sided 95\% Clopper--Pearson bound under identity (zero new failures). The last column gives the maximum admissible number of new failures at the 0.5\% limit. These are design checks. Model safety remains unconfirmed.')
    if latency:
        lookup={(q['arm'],q['long_edge']):q for q in latency if q['seed']==str(SEEDS[0])}
        measured=[]
        for a in sorted({k for k,l in lookup}):
            if not all((a,j) in lookup for j in ('1024','2048')):continue
            values=[fmt(lookup[a,j]['cpu_ms_p50'],2) for j in ('1024','2048')]
            measured.append([a,lookup[a,'1024']['params'],*values,'--','--'])
        table('cost','Measured CPU page latency on fixed validation pages, first seed.',
            ['Method','Parameters','1024 px (ms)','2048 px (ms)','GPU','VRAM'],measured,
            'Median of five pages after warm-up. Timing excludes decoding and recognition. Other jobs shared the CPU. Input measures the copy operation. Separate numerical receipts give the untrained convolution and linear costs of the heavy networks. No GPU was available.')
    else:
        table('cost','CPU preflight with untrained forward passes.',
            ['Network','Parameters','Side (px)','GFLOPs$^*$','CPU (s)','GPU'],
            [[q['arm'],q['params'],q['fixture_side'],fmt(q['conv_linear_gflops']),fmt(q['fixture_cpu']),'--'] for q in costs],
            r'$^*$Executed convolution and linear layers only, counting a multiply and an addition separately. Shapes differ. Timings cover a single constant tensor and exclude initialization. Page latency cannot be inferred from these checks.')
    info=[]
    def evidence(id,claim,status,p):
        check(p.exists(),str(p))
        info.append(dict(id=id,claim=claim,status=status,file=str(p.relative_to(A)),sha256=sha(p)))
    for key,desc,path in [('R','V1 replay matches archived numerical records',G/'v1_replay.log'),
         ('S','Synthetic role assignment and source provenance',L/'synthetic.json'),
         ('Q','Both readers pass clean qualification',L/'readers.json'),
         ('F','Network construction and fixture complexity',G/'fixture_cost.csv'),
         ('O','Historical f13 counterexample',G/'historical_f13.csv'),
         ('M','Optical degradation versus clean control',T/'severity_ci.csv'),
         ('B','Reader blanks by local input contrast',T/'contrast.csv')]:
        if path.exists():evidence(key,desc,'DEV_ONLY',path)
    if verified.exists():evidence('D',f'{verified_count} TRAIN pairs verified','COMPLETE' if verified_count==1701 else 'PARTIAL',verified)
    if split:evidence('G','Zero detected cross-split edges within scope',gate,L/'split_lock_v2.json')
    for code,title,path in [('A','Matched training attempts',tlog),('I','Validation image diagnostics',T/'vision.csv'),
         ('P','Paired group comparisons',T/'vision_ci.csv'),('C','Dual reader calibration points',T/'pareto_curve.csv'),
         ('V','Page-level validation',T/'real_summary.csv'),('E','Exact recognition',T/'exact_summary.csv'),
         ('T','Measured CPU latency',T/'latency.csv')]:
        if path.exists():evidence(code,title,'DEV_ONLY',path)
    for code,title,source in [('D1','Paired fidelity discordance','tradeoffs.csv'),('L','Language and column confounding','language_position.csv'),('H3','Reflected illumination on the full L3 roster','reflection_ci.csv'),('DM','Pixel error versus recognition discordance','mse_ocr_discordance.csv')]:
        if (T/source).exists():evidence(code,title,'DIAGNOSTIC_ONLY',T/source)
    if (G/'fit_audit.csv').exists():evidence('F2','Fit schedules and private model digests','VERIFIED_AT_EXPORT',G/'fit_audit.csv')
    evidence('X','External image permissions still unresolved','BLOCKED',A/'RIGHTS.md')
    evidence('H','Official tests sealed','HOLD',L/'official_status.json')
    evidence('Z','No confirmatory release','HOLD',L/'final_freeze.json')
    save(A/'CLAIM_EVIDENCE_MATRIX_V2.csv',info)
    z=['# DiWaM v2 · RG-DIPR','', '**Trạng thái phát triển. Chưa đủ bằng chứng xác nhận độc lập hoặc nộp SIViP.**',
       '',f'Mốc `6c600f6` trên nhánh `diwam-v2-rgdipr`. Đã đối chiếu 465 mục của v1 và chạy lại phần tổng hợp R4–R7. Kết quả cũ chỉ để kiểm tra hồi quy. Không dùng Reserve A/B hay 128 cặp cũ để lựa chọn phương pháp.',
       '', '## Dữ liệu và trạng thái khóa','',
       f'- DocHighlight TRAIN đã xác minh {verified_count}/1701 cặp tại revision `{REV}`. Kiểm CRC RAR5 cho phần tải mới và SHA-256 JPEG lẫn điểm ảnh đã giải mã. Gate 1 hiện là **{gate}**.',
       '- Chỉ dùng metadata cách ly đã lưu của 500 cặp TEST. Không tải ảnh TEST để tìm trùng. Các liên kết bố cục, pHash và SIFT không đủ để xác minh danh tính tài liệu vật lý.',
       '- SynthText-Illum có 2.400 ô VAL và 2.600 ô TEST trên hai nhóm trang nguồn tách biệt. 5.000 chuỗi duy nhất, chia đều EN và ZH. Mỗi mức suy giảm dùng lại 120 trang VAL. TEST tổng hợp chỉ được lập danh mục.',
       '- DocHighlight TEST 0/500, Synth TEST 0/2.600, SD7K và zero-shot chưa chấm. Trạng thái đóng băng là **HOLD**.']
    if split:
        z+=['',f"Chia theo thành phần liên thông. TRAIN {sizes['TRAIN']}, VAL {sizes['VAL']}, cách ly thêm {sizes.get('QUARANTINE',0)}. Đã kiểm {split['phash_pairs']} cặp pHash và {split['sift_candidates']} ứng viên SIFT. Số cạnh giao nhau phát hiện được là {split['detected_cross_edges']}. Không đạt 1.500 cặp fit để kích hoạt kịch bản wrapper."]
    z+=['','## Kiểm tra OCR đầu vào trên VAL','','| Bộ đọc | Ngôn ngữ | Ô đúng / tổng | CER | Ô trống |','|---|---|---:|---:|---:|']
    for r in clean:z.append(f"| {r['engine']} | {r['language']} | {r['exact']}/{r['n']} | {100*float(r['CER']):.3f}% | {r['empty']} |")
    z+=['','PaddleOCR 3.7.0 dùng PP-OCRv5 mobile. Vì máy không có CUDA, bộ đọc độc lập là Tesseract 5.5.0. Các con số trên chỉ đánh giá đầu vào. Ngưỡng 95% áp cho độ chính xác ký tự mỗi ngôn ngữ, không áp cho tỷ lệ ô khớp toàn bộ.',
        '', 'Với mẫu số đủ điều kiện quan sát được, cận trên Clopper–Pearson 95% một phía chỉ cho phép tối đa '+', '.join(f"{r['max_breaks']} ô hỏng trên {r['exact']} của {r['engine']}" for r in controls)+'. Đây là giới hạn thiết kế. Phải đo số ô hỏng sau phục hồi. Các ô cùng trang có thể phụ thuộc nhau.',
        '', '### Tác động suy giảm quang học lên đầu vào','', '| Bộ đọc | Mức | CER gộp | Ô trống | Tăng CER theo trang, điểm % [KTC 95%] |','|---|---:|---:|---:|---:|']
    for q in get_csv(T/'severity.csv'):
        row=next((r for r in ci if (r['engine'],r['level'])==(q['reader'],q['level'])),None)
        diff='Đối chiếu' if not row else f"{fmt(row['mean'])} [{fmt(row['lo'])}, {fmt(row['hi'])}]"
        z.append(f"| {q['reader']} | {q['level']} | {fmt(q['cer'])}% | {q['empty']} | {diff} |")
    z+=['','Chỉ tổng hợp mức đã có đủ 2.400 ô. CER gộp lấy tổng lỗi chia tổng ký tự. Khoảng tin cậy lấy trung bình chênh lệch từng trang rồi bootstrap ghép cặp 10.000 lần. Bảng này chưa đo mức phục hồi. Tỷ lệ rỗng theo độ tương phản nằm ở `metrics/contrast.csv`.',
        '', 'Ở f13 cũ, MSE giảm từ 108,83 xuống 83,41 nhưng bộ đọc trả rỗng cả 9 ký tự. Lỗi bình phương trên nền có thể giảm khi giảm nhiễu trong khi biên nét yếu đi. Bão hòa còn có thể triệt tiêu thông tin không khôi phục được. Đây là giả thuyết cơ chế. Một ô và tương quan trên ảnh suy giảm không chứng minh quan hệ nhân quả.',
        '', '## Sàng lọc một seed','',f"Quyết định hiện tại là `{decision.get('decision','PENDING')}`. Hoàn tất {len(fitted)} lượt fit seed đầu. Số điểm M5 đầy đủ là {decision.get('grid_points',0)}/10. Chưa xác nhận chế độ an toàn.",
        '', 'RG-DIPR có 40.843 tham số. Bốn lượt chạy trước với tensor hằng chỉ kiểm tra được cấu trúc và chi phí. Không dùng các lần này làm điểm chất lượng, tốc độ trang hay bằng chứng vượt đối chứng.']
    language=get_csv(T/'language_position.csv')
    contrast=[q for q in language if q['mode']=='optics' and q['reader']=='Tess' and q['level']=='3']
    if contrast:
        desc=', '.join(f"{q['lang']} có {q['blanks']}/{q['n']} ô rỗng" for q in contrast)
        z.insert(z.index('## Sàng lọc một seed')-1,'\nTesseract ở mức 3 cho thấy '+desc+'. EN luôn ở trái và ZH ở phải. Mức bão hòa, bóng đổ, phông và ngôn ngữ thay đổi cùng nhau. Không quy chênh lệch này chỉ cho bộ đọc hoặc ngôn ngữ.')
        reflected=get_csv(T/'reflection_ci.csv')
        if reflected:
            txt=['','### Phép kiểm tra bổ sung sau khi thấy kết quả mức 3','',
                'Phản chiếu trường suy giảm, giữ nguyên chữ trên toàn bộ 120 trang. Giá trị dương nghĩa là tăng lỗi so với hướng chiếu sáng gốc. Không sử dụng phép kiểm tra này để hiệu chuẩn hay chọn mô hình.','',
                '| Ngôn ngữ | Chỉ số | Chênh lệch điểm % | KTC 95% |','|---|---|---:|---:|']
            for q in reflected:txt.append(f"| {q['lang']} | {q['metric']} | {fmt(q['mean'])} | [{fmt(q['lo'])}, {fmt(q['hi'])}] |")
            i=z.index('## Sàng lọc một seed')-1
            z[i:i]=txt
    if split:
        limit=obj(L/'protocol_v2.json')['cpu_plan']['model_meter_cap_s']
        z+=['','Dự báo chi phí trước huấn luyện, dùng số đo một lượt truyền xuôi và tỷ lệ diện tích. Đây là phép ngoại suy sơ bộ, không phải thời gian huấn luyện thực đo. Ngân sách chung là '+str(limit)+' giây CPU.',
            '','| Đối chứng | Dự báo truyền xuôi một epoch (giây CPU) |','|---|---:|']
        for c in costs:
            if c['arm']=='M5':continue
            z.append(f"| {c['arm']} | {float(c['fixture_cpu'])*sizes['TRAIN']*(128/int(c['fixture_side']))**2:.2f} |")
    meters=get_csv(G/'model_cpu.csv')
    if meters:
        total=sum(float(r['core_seconds']) for r in meters)
        z+=['',f"Đồng hồ CPU của các lượt huấn luyện ghi nhận {total:.2f}/14.400 giây tại thời điểm lấy bản ghi. Không tính giải mã, đo VAL hay OCR vào hạn mức huấn luyện. Xem `logs/model_cpu.csv` để phân biệt lượt đã kết thúc và lượt đang dở."]
    if fits:
        z+=['','| Mô hình | Seed | Trạng thái | Bước | CPU giây | Dự báo giây |','|---|---:|---|---:|---:|---:|']
        for r in fits:z.append(f"| {r['arm']} | {r['seed']} | {r['status']} | {r.get('steps','')} | {fmt(r.get('cpu_s'))} | {fmt(r.get('projected_s'))} |")
    audits=get_csv(G/'fit_audit.csv')
    for r in audits:
        if r['arm']=='M4':
            z+=['',f"Đã kiểm băm checkpoint. Với seed {r['seed']}, M4 nhận {r['identity_draws']}/{r['n']} cặp đồng nhất ({100*int(r['identity_draws'])/int(r['n']):.2f}%) khi đặt xác suất 18%. M5 dùng lại trọng số này. Chưa suy ra độ an toàn từ tần suất lấy mẫu."]
    if latency:
        z+=['','### Đo độ trễ CPU trên năm trang VAL cố định','','| Phương pháp | Seed | Cạnh dài (px) | Trung vị ms/trang |','|---|---:|---:|---:|']
        for row in latency:z.append(f"| {row['arm']} | {row['seed']} | {row['long_edge']} | {fmt(row['cpu_ms_p50'])} |")
        z+=['','Đã làm nóng một lần, loại giải mã ảnh và OCR khỏi thời gian. Máy chạy chung với tác vụ CPU khác. Không có số đo GPU hay VRAM.']
    if imgs:
        z+=['','### Kiểm tra ảnh toàn bộ VAL theo nhóm, cạnh dài 1.024 px','', '| Phương pháp | Seed | Trang | Nhóm | PSNR (dB) | SSIM |','|---|---:|---:|---:|---:|---:|']
        for q in imgs:z.append(f"| {q['arm']} | {q['seed']} | {q['n']} | {q['groups']} | {fmt(q['psnr'])} | {fmt(q['ssim'],5)} |")
        z+=['','Chẩn đoán ảnh riêng. Xem `metrics/vision_ci.csv` khi có các cặp so sánh. Không đủ để chọn ngưỡng hay khẳng định cải thiện OCR.']
        pairs=get_csv(T/'vision_ci.csv')
        if pairs:
            z+=['','| Phương pháp | Mốc | Chỉ số | Chênh lệch | KTC 95% | Thắng / hòa / thua |','|---|---|---|---:|---:|---:|']
            for v in pairs:
                if v['baseline']!='Input':continue
                decimals=5 if v['metric']=='ssim' else 3
                z.append(f"| {v['arm']} | Input | {v['metric']} | {fmt(v['mean'],decimals)} | [{fmt(v['lo'],decimals)}, {fmt(v['hi'],decimals)}] | {v['wins']} / {v['ties']} / {v['losses']} |")
            z+=['','Trung bình các trang trong từng nhóm rồi lấy mẫu lại theo nhóm 10.000 lần. Chênh lệch dương nghĩa là phương pháp đạt điểm cao hơn Input. Tất cả đối chiếu là thăm dò trên VAL.']
        strong=[v for v in pairs if (v['baseline']=='R6Combined' and v['arm'] in ['M1','M2','M3','M4']) or
                 (v['arm']=='R6Combined' and v['baseline'] in ['R4','R6'])]
        if strong:
            z+=['','### Đối chiếu trực tiếp với R6 Combined','','| Hiệu số | Chỉ số | Trung bình | KTC 95% |','|---|---|---:|---:|']
            for q in strong:
                d=5 if q['metric']=='ssim' else 3
                z.append(f"| {q['arm']} − {q['baseline']} | {q['metric']} | {fmt(q['mean'],d)} | [{fmt(q['lo'],d)}, {fmt(q['hi'],d)}] |")
            z+=['','R6 dùng hồi quy ridge trên 448 vị trí ảnh suy giảm và 64 vị trí ảnh sạch mỗi trang. Các CNN dùng một crop mỗi trang trong một epoch. Chung tài liệu và seed, chi phí tối ưu và số quan sát khác nhau. Bảng này chỉ đo độ trung thực hình ảnh.']
        increments=get_csv(T/'ablation_ci.csv')
        if increments:
            z+=['','### Đóng góp từng thành phần trên cùng nhóm','', '| So sánh | Chỉ số | Chênh lệch | KTC ghép cặp 95% | Nhóm tăng / hòa / giảm |','|---|---|---:|---:|---:|']
            for v in increments:
                d=5 if v['metric']=='ssim' else 3
                z.append(f"| {v['arm']} − {v['baseline']} | {v['metric']} | {fmt(v['mean'],d)} | [{fmt(v['lo'],d)}, {fmt(v['hi'],d)}] | {v['wins']} / {v['ties']} / {v['losses']} |")
            z+=['','M2 thêm nhánh thị giác và nhánh nét chữ. M3 thêm sàn tương phản nét. M4 thêm cặp đồng nhất và phạt sai lệch. Đây là khác biệt trên VAL với nguyên tắc giữ nguyên thứ tự lấy mẫu. Chưa xác nhận độ bền qua các seed.']
        trade=get_csv(T/'tradeoffs.csv')
        if trade:
            z+=['','### Tách biệt giữa PSNR và SSIM','', '| Phương pháp | Seed | Cùng tăng | PSNR tăng, SSIM giảm | PSNR giảm, SSIM tăng | Cùng giảm | Hòa ít nhất một chỉ số |','|---|---:|---:|---:|---:|---:|---:|']
            for q in trade:z.append(f"| {q['arm']} | {q['seed']} | {q['both_gain']} | {q['psnr_gain_ssim_loss']} | {q['psnr_loss_ssim_gain']} | {q['both_loss']} | {q['ties']} |")
            z+=['','Số nhóm so với Input. Đây là phân tích mô tả sau khi quan sát kết quả. Không loại nhóm và không lựa chọn mô hình bằng bảng này. Không suy diễn khả năng nhận dạng từ hai chỉ số ảnh.']
        alignment=get_csv(T/'alignment.csv')
        if alignment:z+=['',f"Kiểm tra nhạy cảm căn chỉnh. {sum(float(q['gain_db'])>0 for q in alignment)}/{len(alignment)} trang đạt PSNR cao hơn khi thử một trong bốn dịch chuyển 1 pixel. Điểm chính giữ nguyên vị trí, không loại trang."]
        tracked=[float(q['shift']) for q in alignment if q['shift'] and int(q['tracks'])>=40]
        if tracked:z+=['',f"Ở độ phân giải VAL, {len(tracked)}/{len(alignment)} trang có ít nhất 40 điểm theo dõi hai chiều. Độ dịch trung vị trong nhóm này là {statistics.median(tracked):.3f} pixel. Không coi các trường hợp thiếu điểm là dịch bằng 0."]
    grid=[r for r in imgs if r['arm'].startswith('M5_') and r['seed']==str(SEEDS[0])]
    if grid:
        z+=['','### Lưới cổng M5 chưa hiệu chuẩn','',f"Đã tính chỉ số ảnh cho {len(grid)}/10 cấu hình. Chỉ số ảnh không xác định được điểm vận hành an toàn. Chưa có đủ dữ liệu về ô sạch bị hỏng và mức phục hồi CER trên cả hai bộ đọc. Không khóa ngưỡng từ riêng PSNR hoặc SSIM."]
    z+=['', '## Bảy tiêu chí xác nhận', '', '| Tiêu chí | Trạng thái | Bằng chứng còn thiếu |','|---|---|---|']
    for name,need in [('PSNR','Hai tập thật, R4 và các SOTA đủ ngân sách'),('SSIM và LPIPS','Chênh lệch và khoảng tin cậy trên TEST'),
        ('Exact CER','Đồng thuận hai bộ đọc mức 3–5'),('Reference-Anchored Proxy-CER và ô trống','Cùng neo, đủ cả hai bộ đọc'),
        ('Exact Clean Break','KTC một phía trên ít nhất 2.000 ô đủ điều kiện mỗi bộ đọc'),
        ('Proxy Clean-Regression','Đối chiếu R6 Combined, CLAHE, Input'),('Chi phí','Đo cùng trang, cả GPU và CPU')]:
        z.append(f'| {name} | Chưa xác nhận | {need} |')
    z+=['','## Giới hạn và khôi phục','',
        'OpenXLab và OneDrive trả CONNECT 403. Không xác định được quyền sử dụng ảnh SD7K từ giấy phép MIT của mã nguồn. Các bộ ngoài còn lại được ghi trong [sổ quyền](RIGHTS.md). Đã thử tra cứu bằng `python src/rg_rights.py`. Không tự cấp quyền sử dụng qua mirror.',
        '', 'Máy CPU 4 lõi theo quota, không có VRAM. Ngân sách huấn luyện 14.400 giây CPU. Xem `logs/compute_policy.md`. Checkpoint riêng nằm ở `$RG_PRIVATE/fit`, `checked`, `optics_*`, `image_pass`, `real_scores` và `exact`. Nhật ký tại `$RG_PRIVATE/queue.log` và `runlogs`. Chạy tiếp bằng `bash src/queue_rgdipr.sh` trong môi trường DiWaM. Khóa tiến trình ngăn hai hàng đợi chạy đồng thời.',
        '', 'Gói công khai chỉ tái lập phần phân tích từ số liệu đã xuất. Lệnh `bash src/advance_v2_replay.sh` kiểm SHA trước và sau, tính lại thống kê, KTC, bảng và hình. Các hình 3–4 chỉ trình bày giới hạn hiệu chuẩn và chi phí thử khi chưa có đủ số đo phục hồi.',
        '',f"SHA-256 protocol `{sha(L/'protocol_v2.json')}`. Xem [nhật ký kết quả](ALL_DEV_RUNS.csv) và [ma trận bằng chứng](CLAIM_EVIDENCE_MATRIX_V2.csv)."]
    (A/'MASTER_STATUS_V2.md').write_text('\n'.join(z)+'\n')
if __name__=='__main__':generate()
