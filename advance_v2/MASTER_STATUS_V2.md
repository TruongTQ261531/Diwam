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

Quyết định hiện tại là `HOLD_MISSING_COMPARATORS`. Hoàn tất 1 lượt fit seed đầu. Số điểm M5 đầy đủ là 0/10. Chưa xác nhận chế độ an toàn.

RG-DIPR có 40.843 tham số. Bốn lượt chạy trước với tensor hằng chỉ kiểm tra được cấu trúc và chi phí. Không dùng các lần này làm điểm chất lượng, tốc độ trang hay bằng chứng vượt đối chứng.

Dự báo chi phí trước huấn luyện, dùng số đo một lượt truyền xuôi và tỷ lệ diện tích. Đây là phép ngoại suy sơ bộ, không phải thời gian huấn luyện thực đo. Ngân sách chung là 14400 giây CPU.

| Đối chứng | Dự báo truyền xuôi một epoch (giây CPU) |
|---|---:|
| NAFNet | 1870.23 |
| Restormer | 26333.75 |
| ShadowRefiner | 80373.76 |

| Mô hình | Seed | Trạng thái | Bước | CPU giây | Dự báo giây |
|---|---:|---|---:|---:|---:|
| M1 | 20261228 | COMPLETE | 311 | 165.833 | -- |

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

Đã làm nóng một lần, loại giải mã ảnh và OCR khỏi thời gian. Máy chạy chung với tác vụ CPU khác. Không có số đo GPU hay VRAM.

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
