# DiWaM v2 · RG-DIPR

**Trạng thái phát triển. Chưa đủ bằng chứng xác nhận độc lập hoặc nộp SIViP.**

Mốc `6c600f6` trên nhánh `diwam-v2-rgdipr`. Đã đối chiếu 465 mục của v1 và chạy lại phần tổng hợp R4–R7. Kết quả cũ chỉ để kiểm tra hồi quy. Không dùng Reserve A/B hay 128 cặp cũ để lựa chọn phương pháp.

## Dữ liệu và trạng thái khóa

- DocHighlight TRAIN đã xác minh 1701/1701 cặp tại revision `94165eab2ea24bd9c4b533f1847c4450fc5ef378`. Kiểm CRC RAR5 cho phần tải mới và SHA-256 JPEG lẫn điểm ảnh đã giải mã. Gate 1 hiện là **PASS**.
- Chỉ dùng metadata cách ly đã lưu của 500 cặp TEST. Không tải ảnh TEST để tìm trùng. Các liên kết bố cục, pHash và SIFT không đủ để xác minh danh tính tài liệu vật lý.
- SynthText-Illum có 2.400 ô VAL và 2.600 ô TEST trên hai nhóm trang nguồn tách biệt. 5.000 chuỗi duy nhất, chia đều EN và ZH. Mỗi mức suy giảm dùng lại 120 trang VAL. TEST tổng hợp chỉ được lập danh mục.
- DocHighlight TEST 0/500, Synth TEST 0/2.600, SD7K và zero-shot chưa chấm. Trạng thái đóng băng là **HOLD**.

Chia theo thành phần liên thông. TRAIN 1242, VAL 311, cách ly thêm 20. Đã kiểm 1445850 cặp pHash và 22545 ứng viên SIFT. Số cạnh giao nhau phát hiện được là 0. Không đạt 1.500 cặp fit để kích hoạt kịch bản wrapper.

## Kiểm tra OCR đầu vào trên VAL

| Bộ đọc | Ngôn ngữ | Ô đúng / tổng | CER | Ô trống |
|---|---|---:|---:|---:|
| PP | EN | 874/1200 | 2.953% | 0 |
| PP | ZH | 1200/1200 | 0.000% | 0 |
| PP | all | 2074/2400 | 2.129% | 0 |
| Tess | EN | 1200/1200 | 0.000% | 0 |
| Tess | ZH | 1176/1200 | 2.000% | 24 |
| Tess | all | 2376/2400 | 0.558% | 24 |

PaddleOCR 3.7.0 dùng PP-OCRv5 mobile. Vì máy không có CUDA, bộ đọc độc lập là Tesseract 5.5.0. Các con số trên chỉ đánh giá đầu vào. Ngưỡng 95% áp cho độ chính xác ký tự mỗi ngôn ngữ, không áp cho tỷ lệ ô khớp toàn bộ.

Với mẫu số đủ điều kiện quan sát được, cận trên Clopper–Pearson 95% một phía chỉ cho phép tối đa 4 ô hỏng trên 2074 của PP, 6 ô hỏng trên 2376 của Tess. Đây là giới hạn thiết kế. Phải đo số ô hỏng sau phục hồi. Các ô cùng trang có thể phụ thuộc nhau.

### Tác động suy giảm quang học lên đầu vào

| Bộ đọc | Mức | CER gộp | Ô trống | Tăng CER theo trang, điểm % [KTC 95%] |
|---|---:|---:|---:|---:|
| PP | 0 | 2.129% | 0 | Đối chiếu |
| PP | 1 | 9.118% | 0 | 6.992 [6.022, 8.014] |
| PP | 2 | 13.656% | 0 | 11.536 [9.825, 13.232] |
| PP | 3 | 14.976% | 0 | 12.855 [11.132, 14.581] |
| PP | 4 | 33.336% | 146 | 31.207 [29.161, 33.312] |
| PP | 5 | 72.061% | 209 | 69.938 [68.263, 71.574] |
| Tess | 0 | 0.558% | 24 | Đối chiếu |
| Tess | 1 | 0.987% | 38 | 0.429 [0.231, 0.647] |
| Tess | 2 | 28.910% | 329 | 28.348 [24.423, 32.206] |
| Tess | 3 | 37.599% | 494 | 37.054 [33.304, 40.974] |
| Tess | 4 | 66.215% | 1116 | 65.654 [63.059, 68.303] |
| Tess | 5 | 92.609% | 1581 | 92.055 [91.101, 93.005] |

Chỉ tổng hợp mức đã có đủ 2.400 ô. CER gộp lấy tổng lỗi chia tổng ký tự. Khoảng tin cậy lấy trung bình chênh lệch từng trang rồi bootstrap ghép cặp 10.000 lần. Bảng này chưa đo mức phục hồi. Tỷ lệ rỗng theo độ tương phản nằm ở `metrics/contrast.csv`.

Ở f13 cũ, MSE giảm từ 108,83 xuống 83,41 nhưng bộ đọc trả rỗng cả 9 ký tự. Lỗi bình phương trên nền có thể giảm khi giảm nhiễu trong khi biên nét yếu đi. Bão hòa còn có thể triệt tiêu thông tin không khôi phục được. Đây là giả thuyết cơ chế. Một ô và tương quan trên ảnh suy giảm không chứng minh quan hệ nhân quả.

Tesseract ở mức 3 cho thấy EN có 448/1200 ô rỗng, ZH có 46/1200 ô rỗng. EN luôn ở trái và ZH ở phải. Mức bão hòa, bóng đổ, phông và ngôn ngữ thay đổi cùng nhau. Không quy chênh lệch này chỉ cho bộ đọc hoặc ngôn ngữ.

### Phép kiểm tra bổ sung sau khi thấy kết quả mức 3

Phản chiếu trường suy giảm, giữ nguyên chữ trên toàn bộ 120 trang. Giá trị dương nghĩa là tăng lỗi so với hướng chiếu sáng gốc. Không sử dụng phép kiểm tra này để hiệu chuẩn hay chọn mô hình.

| Ngôn ngữ | Chỉ số | Chênh lệch điểm % | KTC 95% |
|---|---|---:|---:|
| EN | blank_pp | -35.000 | [-40.500, -29.583] |
| EN | cer_pp | -46.503 | [-53.228, -39.896] |
| ZH | blank_pp | 26.833 | [21.750, 32.083] |
| ZH | cer_pp | 42.792 | [36.292, 49.375] |

## Sàng lọc một seed

Quyết định hiện tại là `HOLD_MISSING_COMPARATORS`. Hoàn tất 6 lượt fit seed đầu. Số điểm M5 đầy đủ là 0/10. Chưa xác nhận chế độ an toàn.

RG-DIPR có 40.843 tham số. Bốn lượt chạy trước với tensor hằng chỉ kiểm tra được cấu trúc và chi phí. Không dùng các lần này làm điểm chất lượng, tốc độ trang hay bằng chứng vượt đối chứng.

Dự báo chi phí trước huấn luyện, dùng số đo một lượt truyền xuôi và tỷ lệ diện tích. Đây là phép ngoại suy sơ bộ, không phải thời gian huấn luyện thực đo. Ngân sách chung là 14400 giây CPU.

| Đối chứng | Dự báo truyền xuôi một epoch (giây CPU) |
|---|---:|
| NAFNet | 1870.23 |
| Restormer | 26333.75 |
| ShadowRefiner | 80373.76 |

Đồng hồ CPU của các lượt huấn luyện ghi nhận 2455.22/14.400 giây tại thời điểm lấy bản ghi. Không tính giải mã, đo VAL hay OCR vào hạn mức huấn luyện. Xem `logs/model_cpu.csv` để phân biệt lượt đã kết thúc và lượt đang dở.

| Mô hình | Seed | Trạng thái | Bước | CPU giây | Dự báo giây |
|---|---:|---|---:|---:|---:|
| M1 | 20261228 | COMPLETE | 311 | 165.833 | -- |
| M2 | 20261228 | COMPLETE | 311 | 231.778 | -- |
| M3 | 20261228 | COMPLETE | 311 | 307.179 | -- |
| M4 | 20261228 | COMPLETE | 311 | 378.246 | -- |
| R4 | 20261228 | COMPLETE | 311 | 41.007 | -- |
| R6 | 20261228 | COMPLETE | 1242 | 74.630 | -- |
| Restormer | 20261228 | FORWARD_ESTIMATE_EXCEEDS_CAP | 0 | 0.055 | 26333.745 |
| ShadowRefiner | 20261228 | FORWARD_ESTIMATE_EXCEEDS_CAP | 0 | 0.079 | 80373.758 |

Đã kiểm băm checkpoint. Với seed 20261228, M4 nhận 198/1242 cặp đồng nhất (15.94%) khi đặt xác suất 18%. M5 dùng lại trọng số này. Chưa suy ra độ an toàn từ tần suất lấy mẫu.

### Đo độ trễ CPU trên năm trang VAL cố định

| Phương pháp | Seed | Cạnh dài (px) | Trung vị ms/trang |
|---|---:|---:|---:|
| BackgroundDivision | 20261228 | 1024 | 225.995 |
| BackgroundDivision | 20261228 | 2048 | 1363.423 |
| CLAHE | 20261228 | 1024 | 71.242 |
| CLAHE | 20261228 | 2048 | 303.650 |
| Input | 20261228 | 1024 | 3.394 |
| Input | 20261228 | 2048 | 6.052 |
| LocalContrast | 20261228 | 1024 | 138.273 |
| LocalContrast | 20261228 | 2048 | 458.554 |
| M1 | 20261228 | 1024 | 995.552 |
| M1 | 20261228 | 2048 | 5470.955 |
| M2 | 20261228 | 1024 | 3352.090 |
| M2 | 20261228 | 2048 | 8326.875 |
| M3 | 20261228 | 1024 | 3210.266 |
| M3 | 20261228 | 2048 | 23496.859 |
| R4 | 20261228 | 1024 | 496.370 |
| R4 | 20261228 | 2048 | 2093.862 |
| R6Combined | 20261228 | 1024 | 1043.918 |
| R6Combined | 20261228 | 2048 | 5823.330 |
| R6 | 20261228 | 1024 | 471.307 |
| R6 | 20261228 | 2048 | 1525.411 |

Đã làm nóng một lần, loại giải mã ảnh và OCR khỏi thời gian. Máy chạy chung với tác vụ CPU khác. Không có số đo GPU hay VRAM.

### Kiểm tra ảnh toàn bộ VAL theo nhóm, cạnh dài 1.024 px

| Phương pháp | Seed | Trang | Nhóm | PSNR (dB) | SSIM |
|---|---:|---:|---:|---:|---:|
| BackgroundDivision | 20261228 | 311 | 303 | 9.746 | 0.67810 |
| CLAHE | 20261228 | 311 | 303 | 20.174 | 0.77127 |
| Input | 20261228 | 311 | 303 | 22.420 | 0.89252 |
| LocalContrast | 20261228 | 311 | 303 | 22.025 | 0.87062 |
| M1 | 20261228 | 311 | 303 | 23.837 | 0.88252 |
| M2 | 20261228 | 311 | 303 | 23.824 | 0.89400 |
| M3 | 20261228 | 311 | 303 | 23.842 | 0.89157 |
| M4 | 20261228 | 311 | 303 | 23.272 | 0.89711 |
| R4 | 20261228 | 311 | 303 | 23.825 | 0.89430 |
| R6Combined | 20261228 | 311 | 303 | 25.047 | 0.89778 |
| R6 | 20261228 | 311 | 303 | 24.971 | 0.89386 |

Chẩn đoán ảnh riêng. Xem `metrics/vision_ci.csv` khi có các cặp so sánh. Không đủ để chọn ngưỡng hay khẳng định cải thiện OCR.

| Phương pháp | Mốc | Chỉ số | Chênh lệch | KTC 95% | Thắng / hòa / thua |
|---|---|---|---:|---:|---:|
| BackgroundDivision | Input | psnr | -12.674 | [-13.181, -12.179] | 0 / 0 / 303 |
| BackgroundDivision | Input | ssim | -0.21442 | [-0.23214, -0.19719] | 0 / 0 / 303 |
| CLAHE | Input | psnr | -2.246 | [-2.571, -1.930] | 58 / 0 / 245 |
| CLAHE | Input | ssim | -0.12125 | [-0.12760, -0.11490] | 1 / 0 / 302 |
| LocalContrast | Input | psnr | -0.395 | [-0.464, -0.332] | 48 / 0 / 255 |
| LocalContrast | Input | ssim | -0.02190 | [-0.02339, -0.02035] | 12 / 0 / 291 |
| M1 | Input | psnr | 1.416 | [1.289, 1.542] | 286 / 0 / 17 |
| M1 | Input | ssim | -0.01000 | [-0.01333, -0.00693] | 146 / 0 / 157 |
| M2 | Input | psnr | 1.403 | [1.291, 1.515] | 291 / 0 / 12 |
| M2 | Input | ssim | 0.00148 | [-0.00050, 0.00332] | 223 / 0 / 80 |
| M3 | Input | psnr | 1.421 | [1.304, 1.539] | 289 / 0 / 14 |
| M3 | Input | ssim | -0.00095 | [-0.00328, 0.00120] | 207 / 0 / 96 |
| M4 | Input | psnr | 0.852 | [0.776, 0.934] | 301 / 0 / 2 |
| M4 | Input | ssim | 0.00459 | [0.00416, 0.00505] | 299 / 0 / 4 |
| R4 | Input | psnr | 1.405 | [1.251, 1.556] | 275 / 0 / 28 |
| R4 | Input | ssim | 0.00178 | [0.00068, 0.00289] | 191 / 0 / 112 |
| R6 | Input | psnr | 2.551 | [2.330, 2.760] | 283 / 0 / 20 |
| R6 | Input | ssim | 0.00134 | [-0.00043, 0.00312] | 193 / 0 / 110 |
| R6Combined | Input | psnr | 2.627 | [2.406, 2.834] | 284 / 0 / 19 |
| R6Combined | Input | ssim | 0.00526 | [0.00347, 0.00702] | 244 / 0 / 59 |

Trung bình các trang trong từng nhóm rồi lấy mẫu lại theo nhóm 10.000 lần. Chênh lệch dương nghĩa là phương pháp đạt điểm cao hơn Input. Tất cả đối chiếu là thăm dò trên VAL.

### Đối chiếu trực tiếp với R6 Combined

| Hiệu số | Chỉ số | Trung bình | KTC 95% |
|---|---|---:|---:|
| M1 − R6Combined | psnr | -1.211 | [-1.390, -1.028] |
| M1 − R6Combined | ssim | -0.01526 | [-0.01844, -0.01237] |
| M2 − R6Combined | psnr | -1.224 | [-1.412, -1.033] |
| M2 − R6Combined | ssim | -0.00378 | [-0.00573, -0.00192] |
| M3 − R6Combined | psnr | -1.206 | [-1.396, -1.014] |
| M3 − R6Combined | ssim | -0.00620 | [-0.00847, -0.00412] |
| M4 − R6Combined | psnr | -1.775 | [-1.994, -1.546] |
| M4 − R6Combined | ssim | -0.00067 | [-0.00237, 0.00105] |
| R6Combined − R4 | psnr | 1.223 | [1.049, 1.396] |
| R6Combined − R4 | ssim | 0.00347 | [0.00202, 0.00487] |
| R6Combined − R6 | psnr | 0.076 | [0.063, 0.089] |
| R6Combined − R6 | ssim | 0.00391 | [0.00343, 0.00439] |

R6 dùng hồi quy ridge trên 448 vị trí ảnh suy giảm và 64 vị trí ảnh sạch mỗi trang. Các CNN dùng một crop mỗi trang trong một epoch. Chung tài liệu và seed, chi phí tối ưu và số quan sát khác nhau. Bảng này chỉ đo độ trung thực hình ảnh.

### Đóng góp từng thành phần trên cùng nhóm

| So sánh | Chỉ số | Chênh lệch | KTC ghép cặp 95% | Nhóm tăng / hòa / giảm |
|---|---|---:|---:|---:|
| M2 − M1 | psnr | -0.013 | [-0.037, 0.013] | 109 / 0 / 194 |
| M2 − M1 | ssim | 0.01148 | [0.00991, 0.01317] | 294 / 0 / 9 |
| M3 − M2 | psnr | 0.018 | [0.002, 0.035] | 139 / 0 / 164 |
| M3 − M2 | ssim | -0.00242 | [-0.00295, -0.00192] | 91 / 0 / 212 |
| M4 − M3 | psnr | -0.569 | [-0.654, -0.480] | 38 / 0 / 265 |
| M4 − M3 | ssim | 0.00553 | [0.00344, 0.00783] | 143 / 0 / 160 |

M2 thêm nhánh thị giác và nhánh nét chữ. M3 thêm sàn tương phản nét. M4 thêm cặp đồng nhất và phạt sai lệch. Đây là khác biệt trên VAL với nguyên tắc giữ nguyên thứ tự lấy mẫu. Chưa xác nhận độ bền qua các seed.

### Tách biệt giữa PSNR và SSIM

| Phương pháp | Seed | Cùng tăng | PSNR tăng, SSIM giảm | PSNR giảm, SSIM tăng | Cùng giảm | Hòa ít nhất một chỉ số |
|---|---:|---:|---:|---:|---:|---:|
| BackgroundDivision | 20261228 | 0 | 0 | 0 | 303 | 0 |
| CLAHE | 20261228 | 1 | 57 | 0 | 245 | 0 |
| LocalContrast | 20261228 | 12 | 36 | 0 | 255 | 0 |
| M1 | 20261228 | 146 | 140 | 0 | 17 | 0 |
| M2 | 20261228 | 216 | 75 | 7 | 5 | 0 |
| M3 | 20261228 | 200 | 89 | 7 | 7 | 0 |
| M4 | 20261228 | 297 | 4 | 2 | 0 | 0 |
| R4 | 20261228 | 187 | 88 | 4 | 24 | 0 |
| R6 | 20261228 | 191 | 92 | 2 | 18 | 0 |
| R6Combined | 20261228 | 234 | 50 | 10 | 9 | 0 |

Số nhóm so với Input. Đây là phân tích mô tả sau khi quan sát kết quả. Không loại nhóm và không lựa chọn mô hình bằng bảng này. Không suy diễn khả năng nhận dạng từ hai chỉ số ảnh.

Kiểm tra nhạy cảm căn chỉnh. 0/311 trang đạt PSNR cao hơn khi thử một trong bốn dịch chuyển 1 pixel. Điểm chính giữ nguyên vị trí, không loại trang.

Ở độ phân giải VAL, 310/311 trang có ít nhất 40 điểm theo dõi hai chiều. Độ dịch trung vị trong nhóm này là 0.077 pixel. Không coi các trường hợp thiếu điểm là dịch bằng 0.

## Bảy tiêu chí xác nhận

| Tiêu chí | Trạng thái | Bằng chứng còn thiếu |
|---|---|---|
| PSNR | Chưa xác nhận | Hai tập thật, R4 và các SOTA đủ ngân sách |
| SSIM và LPIPS | Chưa xác nhận | Chênh lệch và khoảng tin cậy trên TEST |
| Exact CER | Chưa xác nhận | Đồng thuận hai bộ đọc mức 3–5 |
| Reference-Anchored Proxy-CER và ô trống | Chưa xác nhận | Cùng neo, đủ cả hai bộ đọc |
| Exact Clean Break | Chưa xác nhận | KTC một phía trên ít nhất 2.000 ô đủ điều kiện mỗi bộ đọc |
| Proxy Clean-Regression | Chưa xác nhận | Đối chiếu R6 Combined, CLAHE, Input |
| Chi phí | Chưa xác nhận | Đo cùng trang, cả GPU và CPU |

## Giới hạn và khôi phục

OpenXLab và OneDrive trả CONNECT 403. Không xác định được quyền sử dụng ảnh SD7K từ giấy phép MIT của mã nguồn. Các bộ ngoài còn lại được ghi trong [sổ quyền](RIGHTS.md). Đã thử tra cứu bằng `python src/rg_rights.py`. Không tự cấp quyền sử dụng qua mirror.

Máy CPU 4 lõi theo quota, không có VRAM. Ngân sách huấn luyện 14.400 giây CPU. Xem `logs/compute_policy.md`. Checkpoint riêng nằm ở `$RG_PRIVATE/fit`, `checked`, `optics_*`, `image_pass`, `real_scores` và `exact`. Nhật ký tại `$RG_PRIVATE/queue.log` và `runlogs`. Chạy tiếp bằng `bash src/queue_rgdipr.sh` trong môi trường DiWaM. Khóa tiến trình ngăn hai hàng đợi chạy đồng thời.

Gói công khai chỉ tái lập phần phân tích từ số liệu đã xuất. Lệnh `bash src/advance_v2_replay.sh` kiểm SHA trước và sau, tính lại thống kê, KTC, bảng và hình. Các hình 3–4 chỉ trình bày giới hạn hiệu chuẩn và chi phí thử khi chưa có đủ số đo phục hồi.

SHA-256 protocol `6eccbd7e115830b4d7568093d3f9db10acab2b7e6f390eae9d248db5d068de0c`. Xem [nhật ký kết quả](ALL_DEV_RUNS.csv) và [ma trận bằng chứng](CLAIM_EVIDENCE_MATRIX_V2.csv).
