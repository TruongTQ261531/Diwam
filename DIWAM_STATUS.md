# DiWaM-DocSHR

**29/12/2026 UTC · EXPLORATORY_ONLY · P2 vẫn khóa**

Đã hoàn thành thử nghiệm trên ảnh thật từ phần TRAIN của DocHighlight. CNN có cổng vòng 3 cải thiện cả PSNR, SSIM và tỷ lệ lỗi ký tự chẩn đoán so với bản có cổng vòng 2. Chưa có ứng viên đạt đồng thời các điều kiện phát triển đã khóa.

| Giai đoạn | Tình trạng |
|---|---|
| P0 | Giữ nguyên kết quả và danh sách dev đã khóa trước đó. Không chạy lại P0. |
| P1, vòng 1 | Giữ kết quả thử nghiệm CPU trên dữ liệu tổng hợp, tách riêng khỏi kết quả ảnh thật. |
| P1, vòng 2 và 3 | Đã khôi phục và xác minh 72 cặp TRAIN ở revision `94165eab2ea24bd9c4b533f1847c4450fc5ef378`. Dùng 48 cặp để huấn luyện và giữ đủ 24 cặp dev cho cả sáu phương án. Bốn lần huấn luyện CPU đều hoàn thành 600 bước. |
| P2 | Đã dùng đủ ba vòng dev. Không chọn ứng viên, không tải ảnh hay chấm điểm test chính thức trong đợt này. |

So với CNN phần dư cùng vòng 3, bản có cổng tăng PSNR **0,111 dB**, dưới mốc 0,20 dB. SSIM giảm 0,002872 và tỷ lệ lỗi ký tự trung bình theo trang tăng 3,49 điểm phần trăm. So với đối chứng có PSNR cao nhất, mức tăng PSNR là 0,109 dB. Các số đo OCR chỉ dùng để phân tích 39 ô trên 20 trang, với nhãn do AI đọc và chưa được người kiểm chứng độc lập.

Đã tái tạo các bảng kết quả và biểu đồ từ gói số liệu riêng tư. Tất cả kết quả bất lợi được giữ lại. Ảnh, bản chép, đầu ra OCR, trọng số và gói nghiên cứu không được đưa lên GitHub. Việc xác nhận còn phụ thuộc vào kết quả dev, nhãn đã kiểm chứng, thông tin nguồn vật lý, quyền dùng đối chứng và tài nguyên để đánh giá ba seed.
