# DiWaM-DocSHR

**29/12/2026 UTC · EXPLORATORY_ONLY · Test chính thức vẫn khóa, 0/500 cặp đã chấm**

DiWaM đã hoàn tất giai đoạn phát triển bổ sung R4–R7 trên DocHighlight TRAIN. Hồi quy ánh sáng R6 tăng PSNR trên dev. Chưa xác nhận được đồng thời chất lượng cấu trúc ảnh, khả năng bảo toàn chữ và an toàn trên vùng sạch. Chưa có ứng viên đủ điều kiện mở test hoặc gửi bài SIViP.

## Kết quả trên ảnh thật

Giữ đủ 48 cặp huấn luyện và 24 cặp dev ở revision `94165eab2ea24bd9c4b533f1847c4450fc5ef378`. R6 đạt trung bình **23,116 dB**, **SSIM 0,826127** và **CER chẩn đoán 25,94%** trên ba seed. CER dựa trên 39 ô ở 20 trang, với nhãn do AI đọc. Bản chép chưa được người kiểm chứng độc lập.

| Hiệu ứng của R6 | CNN thuần R4 có tăng nét, đối chứng đã khóa | CNN ngữ cảnh R4 có tăng nét, PSNR cao nhất trong các CNN ba seed |
|---|---|---|
| Tăng PSNR, dB | +1,201 [0,658 đến 1,741] | +1,095 [0,556 đến 1,624] |
| Thay đổi SSIM | +0,004975 [−0,000043 đến 0,013054] | +0,000965 [−0,002416 đến 0,004790] |
| Giảm CER chẩn đoán, điểm phần trăm | +3,26 [−0,71 đến 8,47] | +3,70 [−0,16 đến 8,15] |

Khoảng 95% được tính bằng 10.000 lần bootstrap ghép cặp theo nhóm tài liệu tạm thời, sau khi lấy trung bình ba seed trong từng nhóm. Đây là các khoảng mô tả trên dev đã dùng nhiều lần.

So với CNN có PSNR cao nhất, R6 tăng PSNR trên 18/24 trang. Cận dưới SSIM thấp hơn mốc −0,002 và khoảng giảm CER chứa 0. Chỉ 3/20 trang có nhãn cải thiện cả ba chỉ số. So với ảnh đầu vào, cận trên tăng hư hại ô sạch là 3,85 điểm phần trăm, vượt giới hạn 0,5. CLAHE có CER chẩn đoán thấp hơn R6 trung bình 4,29 điểm phần trăm.

## Tiến độ và kết quả bất lợi

- P0 và P1 các vòng 1–3 được giữ nguyên theo mốc [fdea0cc](https://github.com/TruongTQ261531/Diwam/commit/fdea0cc98833d2e62df013dc44cacb5abfa8eb4c). Bản có cổng R3 tăng 0,111 dB, giảm SSIM 0,002872 và tăng CER 3,49 điểm phần trăm so với CNN phần dư cùng vòng. Ba ô mới bị OCR trả rỗng góp phần chính vào mức tăng lỗi.
- Vòng 4–7 dùng CPU với sáu cấu hình, 13 lượt CNN đủ 600 bước và ba lượt hồi quy. Đã đánh giá 32 tổ hợp phương pháp và seed trên cùng 24 trang, gồm các phép tách thành phần. R5 và R7 không qua sàng lọc ban đầu. Bản R6 kết hợp giảm nhiễu và tăng nét cải thiện SSIM nhưng làm tăng hư hại ô sạch. Áp dụng chọn lọc giảm bớt hư hại so với bản kết hợp, kèm giảm PSNR và tăng CER.
- Chỉ căn chỉnh tham chiếu ở 17 cặp huấn luyện. Đã xác minh 128 cặp TRAIN theo ID và băm ảnh. Cách ly cả đợt dự phòng A gồm 24 trang sau khi phát hiện liên hệ với tập huấn luyện. Đợt B gồm 32 trang chưa có bằng chứng về nguồn vật lý. Cả hai đợt chưa được chấm.
- Đã tái tạo bảng và báo cáo từ gói số liệu riêng, đối chiếu 256 trung bình và khoảng tin cậy ghép cặp. Lưu cả kết quả âm. GitHub chỉ cập nhật tình trạng. Ảnh, bản chép, đầu ra OCR, trọng số và gói nghiên cứu được giữ riêng.

## Điều kiện còn thiếu

Cần bằng chứng về tài liệu gốc và phiên chụp, bản chép được kiểm chứng, đủ mẫu đánh giá hư hại và đối chứng mạnh đã xác minh quyền sử dụng. Đã chuẩn bị bộ thu ảnh riêng DW26B với 24 trang in, chưa có ảnh chụp thật. Chưa xác lập tính mới. Giữ nguyên ngưỡng, phạm vi nghiên cứu phi thương mại và khóa đánh giá chính thức.

Nguồn ảnh thật là [DocHighlight](https://huggingface.co/datasets/shallwei/DocHighlight/tree/94165eab2ea24bd9c4b533f1847c4450fc5ef378) của Xu và cộng sự, PRCV 2025, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
