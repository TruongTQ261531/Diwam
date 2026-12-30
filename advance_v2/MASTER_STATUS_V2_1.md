# DiWaM 2.1 · Kết quả phát triển

Ảnh chụp tiến độ 2026-12-30T03:01:24.845555+00:00. Mã protocol SHA-256 `97325ee4d799b04d2817d661c93697c191887544755ec88cbc7115a297176886`.

**HOLD.** Chưa có bằng chứng để kết luận dương. DocHighlight TEST 0/500 cặp và SynthText-Illum TEST 0/2.600 ô. Chưa chọn τ. NAFNet CPU dừng ở bước 150/311. Smoke test chỉ dùng tensor ngẫu nhiên.

Huấn luyện đã ghi 4918.86/14.400 giây CPU. Còn 9481.14 giây trong ngân sách huấn luyện. Thời gian suy luận và OCR được theo dõi riêng. Mỗi seed có mô hình R4, hồi quy R6 và bốn bộ tham số tinh chỉnh. R6Combined dùng lại R6. M5 là cổng hậu xử lý.

## DocHighlight VAL · 1024 px

Trung bình đều theo 303 nhóm sau khi tính trung bình các trang cùng nhóm. Chỉ báo điểm nếu đủ 311 trang. Dấu gạch thể hiện công việc chưa hoàn tất.

| Phương pháp | Seed | Trang | PSNR (dB) | SSIM |
|---|---:|---:|---:|---:|
| Input | 20261228 | 311 | 22.420312 | 0.892520 |
| CLAHE | 20261228 | 311 | 20.174277 | 0.771274 |
| LocalContrast | 20261228 | 311 | 22.025158 | 0.870621 |
| BackgroundDivision | 20261228 | 311 | 9.746008 | 0.678102 |
| R4 | 20261228 | 311 | 23.824964 | 0.894305 |
| R6 | 20261228 | 311 | 24.971494 | 0.893863 |
| R6Combined | 20261228 | 311 | 25.047471 | 0.897776 |
| M1 | 20261228 | 311 | 24.956980 | 0.893156 |
| M2 | 20261228 | 311 | 25.035214 | 0.899658 |
| M3 | 20261228 | 311 | 25.039878 | 0.899571 |
| M4 | 20261228 | 311 | 24.737369 | 0.901026 |
| R4 | 20261229 | 311 | 23.808855 | 0.894940 |
| R6 | 20261229 | 311 | 24.974487 | 0.893879 |
| R6Combined | 20261229 | 311 | 25.051844 | 0.897818 |
| M1 | 20261229 | 311 | 24.965626 | 0.893253 |
| M2 | 20261229 | 311 | 25.046490 | 0.899826 |
| M3 | 20261229 | 311 | 25.051654 | 0.899747 |
| M4 | 20261229 | 311 | 24.816547 | 0.900365 |
| R4 | 20261230 | 106 | — | — |
| R6 | 20261230 | 106 | — | — |
| R6Combined | 20261230 | 311 | 25.076252 | 0.897938 |
| M1 | 20261230 | 106 | — | — |
| M2 | 20261230 | 106 | — | — |
| M3 | 20261230 | 106 | — | — |
| M4 | 20261230 | 311 | 24.834075 | 0.900710 |

## M4 trừ R6Combined

Bootstrap ghép cặp 10.000 lần theo nhóm. Dòng pooled lấy trung bình các seed trong cùng nhóm trước khi lấy mẫu lại.

| Seed | Chỉ số | Chênh lệch | KTC 95% |
|---|---|---:|---:|
| 20261228 | psnr | -0.310102 | [-0.409674, -0.208689] |
| 20261228 | ssim | +0.003251 | [+0.002181, +0.004336] |
| 20261229 | psnr | -0.235297 | [-0.324696, -0.142701] |
| 20261229 | ssim | +0.002547 | [+0.001443, +0.003642] |
| 20261230 | psnr | -0.242178 | [-0.339774, -0.139338] |
| 20261230 | ssim | +0.002772 | [+0.001585, +0.003960] |
| pooled | psnr | -0.262526 | [-0.356029, -0.164809] |
| pooled | ssim | +0.002856 | [+0.001794, +0.003935] |

Trung bình ba seed đạt 24.79600 dB, SSIM 0.900701 ở M4 và 25.05852 dB, SSIM 0.897844 ở R6Combined. M4 chưa đạt mục tiêu đồng thời. M5 vẫn cần hiệu chuẩn trên VAL trước khi có thể kết luận.

## Độ trễ CPU độc lập

Trung vị của 5 trang VAL cố định sau khởi động, 3 lần đo mỗi trang. Điểm κ=32 và τ=0,12 chỉ dùng đo tốc độ. Các phép đo CPU trước đây khác điều kiện tải.

| Luồng | Phương pháp | ms/trang |
|---:|---|---:|
| 1 | M4 | 183.95 |
| 1 | M5_32_0.12 | 251.61 |
| 1 | R6Combined | 197.21 |
| 4 | M4 | 272.37 |
| 4 | M5_32_0.12 | 340.34 |
| 4 | R6Combined | 249.23 |

## Bảo toàn ký tự và kiểm tra đối xứng

VAL tổng hợp có 120 trang, 2.400 ô ở mỗi mức L0–L5. Tại L3, mỗi trường có 60 bản gốc và 60 bản phản chiếu. Trung bình trái và phải bằng nhau trong sai số máy cho M (0,790587) và S (0,292673). Cân bằng vật lý chưa bảo đảm CER bằng nhau giữa EN và ZH.

L0 Input có 2.074 ô đúng với PP và 2.376 ô đúng với Tess. Giới hạn 4 và 6 lỗi mới tương ứng. Dữ liệu cũ bất đối xứng chỉ có giá trị chẩn đoán. Xem [bảng chẩn đoán](logs/task1_ocr_diagnosis.md).

LPIPS và chỉ số ảnh thật có 935 dòng trang × phương pháp × seed. Chỉ dùng làm bằng chứng về độ phủ khi còn thiếu trang.

Reference-Anchored Proxy-CER và Proxy Clean-Regression có 1284 dòng ô × phương pháp × seed × bộ đọc. Đây là thước đo dựa trên tham chiếu OCR.

Exact OCR tổng hợp có 2458 dòng trang × mức × phương pháp × seed × bộ đọc. M4 seed đầu có 20/120 trang L0 PP.

## Còn phải làm

Hoàn thành các hàng đợi VAL, kiểm định L0 và chọn điểm vận hành từ lưới cố định. Chạy NAFNet và xác minh lại trên Windows theo [runbook](LOCAL_RTX3050_RUNBOOK.md). Kiểm tra bất lợi PSNR của nhánh có điều chuẩn đồng nhất bằng M3 và M4 trên cùng nhóm. Nếu bất kỳ điều kiện nào không đạt, giữ TEST khóa. Chỉ đánh giá xác nhận một lần sau FROZEN.

Mọi ảnh, văn bản nhận dạng và trọng số vẫn nằm ngoài Git. Phân nhóm ảnh là biện pháp chống trùng gần, chưa chứng minh độc lập theo phiên chụp. Không có kết luận về tính mới, xếp hạng SOTA hay khả năng được nhận đăng.
