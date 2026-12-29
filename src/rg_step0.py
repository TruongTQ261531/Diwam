"""Read-only v1 replay in a verified disposable extraction, plus the local machine audit."""
from rg_base import *
import subprocess,shutil,platform
def replay():
    z=OLD.parent/'shared/downloads/DiWaM-advance-private.zip'
    check(sha(z)=='957d16d86ecc020f55365f388f8bb30de15ce87e01182620c53ecf3fd96490bb')
    if not (V/'v1').is_dir():
        subprocess.run([sys.executable,str(OLD/'src/advance_release.py'),'check',str(z),str(V/'v1')],check=True)
    f=G/'v1_replay.log'
    if not f.exists():
        with f.open('x') as out:subprocess.run(['bash','src/advance_replay.sh'],cwd=V/'v1',stdout=out,stderr=subprocess.STDOUT,check=True)
    check('checksums match' in f.read_text())
    subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=V/'v1',check=True)
    for path in ['src/advance_field.py','src/advance_model.py','LICENSE_REGISTER.md','advance/PROTOCOL.md','advance/metrics/cost.csv','real/logs/machine.txt','advance/metrics/summary.csv']:
        check(sha(OLD/path)==sha(V/'v1'/path))
    table={r['arm']:r for r in read(V/'v1/advance/metrics/summary.csv')}
    anchors=[]
    for a in ['plain_detail','context_detail','field','field_protect','field_guard','clahe']:
        r=table[a]
        anchors.append(dict(arm=a,psnr=r['psnr'],ssim=r['ssim'],diagnostic_cer_old=r['CER'],broken=r['control_broken']))
    save(T/'regression_only.csv',anchors)
    check(round(float(table['field']['psnr']),3)==23.116 and round(float(table['field_protect']['CER']),2)==23.90)
    if (G/'step0_audit.md').exists():return
    import torch
    venv=V/'ocr/bin/python'
    version=subprocess.check_output([str(venv),'-c','import importlib.metadata as m;print(m.version("paddleocr"),m.version("paddlepaddle"))']).decode().strip()
    check(version=='3.7.0 3.2.2')
    cost=read(OLD/'advance/metrics/cost.csv')
    check(len(cost)==32)
    (G/'step0_audit.md').write_text(f'''# Audit khởi tạo RG-DIPR

Mốc GitHub 6c600f6, nhánh diwam-v2-rgdipr. Gói nội bộ v1 có SHA-256 {sha(z)}. Kiểm lại 465 mục, chạy src/advance_replay.sh trên bản giải nén riêng và đối chiếu nội dung trước và sau. Tất cả khớp. Không chạy lại P0. Xem v1_replay.log và metrics/regression_only.csv. Các số OCR cũ chỉ dùng đối chiếu. Không gộp chúng vào Proxy-CER v2.

## Phương pháp cũ

Trong src/advance_field.py, lưới 8 px gộp tiếp khoảng 4 lần. Nền, mực, sắc độ, độ tương phản và phương sai ở cửa sổ 5, 19, 47 được chuẩn hóa và chiếu qua 384 ReLU ngẫu nhiên. Ridge điều chuẩn 0,004 khớp phần dư đầu vào trừ tham chiếu trên 448 ô suy giảm và 64 ô sạch mỗi trang. Dự đoán R6 bằng cách trừ offset dương giới hạn 0,50, Gaussian 5 x 5 rồi nội suy song tuyến tính. Biến thể kết hợp thêm giảm nhiễu vùng phẳng và tăng tương phản có chặn 0,30.

Trong src/advance_model.py, R4 gồm bốn lớp tích chập giãn 1, 2, 3, 1, 12 kênh ẩn, 4.360 tham số. Đầu ra 0,60 tanh cho phần dư màu và thay đổi tương phản. Mục tiêu là L1 + 2,5 MSE + 0,12 sai khác gradient + 0,22 sai khác dải sáng. Độ lợi nhánh nét tối đa 0,45.

advance/PROTOCOL.md khóa 48 fit, 24 dev, 39 ô chữ và 28 ô sạch. Không dùng lại chúng hoặc A/B cho v2. advance/metrics/cost.csv có {len(cost)} lượt, p50 phục hồi cũ nằm trong dải {min(float(r['restore_p50_s']) for r in cost):.3f} đến {max(float(r['restore_p50_s']) for r in cost):.3f} giây. Có thời gian xử lý chung giữa nhánh. Không dùng làm phép đo tốc độ v2.

## Quyền và phần cứng

LICENSE_REGISTER.md cùng advance/RELATED_WORK.md ghi nhận DocHighlight CC BY-NC-SA 4.0 cho nghiên cứu nội bộ. SHDocs/FUNSD, trọng số DocSHRNet bên ngoài tiếp tục giữ riêng. Không sử dụng chúng. Chỉ công bố mã v2 và thống kê không chứa nội dung ảnh. Xem RIGHTS.md.

real/logs/machine.txt ghi Debian 13, 4 lõi theo quota, 32 GiB, Tesseract 5.5.0. Hiện chạy Python {platform.python_version()}, torch {torch.__version__}, CUDA khả dụng {torch.cuda.is_available()}, không có GPU hoặc VRAM sử dụng được. Không chạy DeepSeek-OCR 2, vLLM hoặc flash-attention. Chuyển sang Tesseract LSTM cục bộ với eng và chi_sim. PaddleOCR 3.7.0 và PaddlePaddle 3.2.2 CPU đã kiểm nhập trong môi trường tách biệt. PP-OCRv5 mobile dùng Paddle Inference trực tiếp, CTC, không dịch vụ bên ngoài. Dung lượng trống khi khởi động khoảng 32 GiB, khi ghi biên bản {shutil.disk_usage(V).free/2**30:.1f} GiB. Chỉ giữ JPEG đã kiểm và băm vùng RAR mới. Không tải toàn bộ RAR chứa test.
''')
if __name__=='__main__':replay()
