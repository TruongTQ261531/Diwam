# Windows 11 · RTX 3050 Laptop 6 GB

1. Trong bản clone DiWaM sạch, mở PowerShell. Cần Git for Windows có Bash, Python 3.12 x64 có lệnh `py`, driver NVIDIA hỗ trợ CUDA 12.8 và ít nhất 40 GiB trống. Đặt gói riêng `DiWaM-v21-private.zip` nguyên vẹn vào Downloads. SHA-256 nằm ở `locks/private21.json`. Gói này chỉ dùng cho nghiên cứu nội bộ phi thương mại, không đưa lên GitHub.
2. Chạy đúng ba dòng dưới đây. Lệnh cuối tạo hai môi trường Python trong `%LOCALAPPDATA%\DiWaM21`, lấy bộ công cụ đã ghim, kiểm tra GPU, tải từng cặp TRAIN và VAL thiếu bằng byte range rồi xác minh SHA-256. Dùng mạng, nguồn điện và tắt chế độ ngủ trong lúc chạy.

   ```powershell
   git switch diwam-v2-rgdipr
   git pull --ff-only origin diwam-v2-rgdipr
   powershell -NoProfile -ExecutionPolicy Bypass -File .\run_local_rtx3050.ps1
   ```

3. Xem `advance_v2/locks/final_freeze.json` và `advance_v2/metrics/lean/local-val`. Trước TEST có thể chạy lại dòng cuối để tiếp tục từ epoch và trang đã lưu. NAFNet bắt đầu lại từ seed đã khóa vì lịch GPU khác bản CPU. Nếu thiếu bằng chứng hay trượt tiêu chí, TEST giữ khóa. Sau khi `lean/ONCE.json` được tạo, không xóa hoặc chạy lại TEST, kể cả khi lỗi. Giữ nguyên thư mục riêng để kiểm toán. Xem bảng chính thức ở `advance_v2/metrics/lean/official` nếu hoàn tất và hình trong `paper_assets/lean`. Không tự đẩy kết quả lên mạng.

## Phạm vi kiểm tra

Đã thử một bước NAFNet CPU, khôi phục trạng thái và từ chối hồ sơ thiếu trên Linux. Chưa xác minh Windows, thời lượng, VRAM, môi trường Paddle, trích xuất RAR hay tốc độ GPU. Tải TRAIN và VAL khoảng 10,63 GiB, TEST chỉ thêm khoảng 3,14 GiB sau khi đủ điều kiện. Các bộ đọc chạy CPU. Cách xử lý không phụ thuộc GPU được báo thời gian CPU. Nếu không đủ VRAM ở batch 2, runner tính lại toàn bộ batch hiệu dụng với batch 1. Lỗi tiếp theo giữ checkpoint gần nhất.
