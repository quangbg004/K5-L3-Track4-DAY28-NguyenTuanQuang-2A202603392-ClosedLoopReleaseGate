# Phản tư và khai báo sử dụng AI · Day 28

**Nguyễn Tuấn Quang · 2A202603392 · L3**

## 1. Khai báo sử dụng công cụ AI

OpenAI Codex hỗ trợ đọc hiểu đề bài, viết và kiểm thử mã nguồn, đồng thời soạn bản nháp báo cáo.

## 2. Kiểm chứng độc lập

**Đếm trực tiếp thay cho suy luận từ trung bình.** [Mã đối chiếu](../stretch/audit.py) dùng vòng lặp đếm từng phần tử lớn hơn 33,3 ms trong `latencies_v2_ms`, độc lập với hàm tính tỷ lệ rớt khung ở CP1. Có 40/300 khung quá hạn, tương đương 13,33%. Ngưỡng 2% chỉ cho phép 6 khung. Bởi vậy R2 trượt dù trung bình 26,908 ms.

**Kiểm tra ngược cận rủi ro.** Nếu xác suất va chạm đúng bằng 1%, xác suất quan sát 30 lượt sạch liên tiếp vẫn là `0,99^30 ≈ 73,97%`. Xác suất đó chỉ giảm xuống dưới 5% ở lượt 299. [Bộ test bổ sung](../stretch/test_checks.py) đối chiếu trực tiếp `0,99^298 > 0,05 ≥ 0,99^299` với kết quả hàm cận trên, đồng thời so bootstrap dùng tổng theo cụm với phép nối lại từng cụm có kích thước khác nhau.

**Một lỗi phát hiện khi kiểm chứng.** Bản cài đầu tiên đánh dấu Recall từ 0,90 xuống 0,88 là giảm quá 2 điểm %. Phép trừ số thực cho −0,020000000000000018. Làm tròn delta đến 15 chữ số thập phân trước khi so sánh giữ được trường hợp đúng ngưỡng. Test vẫn bắt được mức giảm 2,1 điểm %.

## 3. Điều rút ra từ kết quả

Dự đoán thứ năm cho rằng DAgger phanh mạnh hơn nên ADE sẽ tăng. Trên dữ liệu cá nhân, ADE giảm từ 0,852071 xuống 0,572665 m. Dự đoán bỏ qua tác động của thay đổi lệnh tăng tốc khi vật cản còn xa. Cần xét cả chuỗi lệnh chứ chỉ nhìn mức phanh cực đại thì chưa đủ.

Một quyết định `PROMOTE` vẫn có thể đi kèm suy giảm cục bộ. Bản vá cứu chín ca đêm mưa nhưng trượt một ca góc khuất mà v1 xử lý được. Vì vậy, ca số 5 cần được đưa vào bộ kiểm thử hồi quy trước lần triển khai tiếp theo.
