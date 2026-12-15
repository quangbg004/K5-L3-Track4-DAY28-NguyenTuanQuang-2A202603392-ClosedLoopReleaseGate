# Thí nghiệm mở rộng · Day 28

**Nguyễn Tuấn Quang · 2A202603392 · L3**

## ST1. Đơn vị lấy mẫu thay đổi khoảng tin cậy thế nào?

[Chương trình ST1](../stretch/cluster_bootstrap.py) chạy lại bốn cấu hình trên cùng 60 kịch bản của MSHV, dùng đúng cờ bỏ sót và trễ nhận diện của mỗi detector. Với mỗi cấu hình, cả hai phép bootstrap đều bắt đầu từ cùng một mảng kết quả nhị phân. Dùng seed 28, 10.000 mẫu có hoàn lại và phân vị 2,5% cùng 97,5%.

- **Theo lượt**, mỗi mẫu rút 60 kết quả độc lập từ 60 lượt.
- **Theo cảnh**, mỗi mẫu rút 15 mã `cluster_id` từ 15 cảnh. Mỗi lần một mã xuất hiện, cả bốn lượt của cảnh đó đi cùng nhau. Nếu một cảnh được rút hai lần thì cả cụm đóng góp hai lần.

| Cấu hình | Tỷ lệ đạt | CI 95% theo lượt | Rộng (điểm %) | CI 95% theo cảnh | Rộng (điểm %) | Tăng (điểm %) |
|---|---:|---:|---:|---:|---:|---:|
| `v1` | 85,00% | [75,00%, 93,33%] | 18,33 | [73,33%, 95,00%] | 21,67 | +3,33 |
| `v2_monolith` | 53,33% | [40,00%, 65,00%] | 25,00 | [35,00%, 70,00%] | 35,00 | +10,00 |
| `v2_dagger_only` | 60,00% | [46,67%, 71,67%] | 25,00 | [41,67%, 76,67%] | 35,00 | +10,00 |
| `v2_staged_patch` | 98,33% | [95,00%, 100,00%] | 5,00 | [95,00%, 100,00%] | 5,00 | 0,00 |

Các chênh lệch được tính trước khi làm tròn. Hai bản dùng detector chưa vá có khoảng theo cảnh rộng hơn **40% tương đối** (35/25 − 1). Khi nhiều lượt cùng cảnh có xu hướng trượt cùng nhau, việc rút cả cụm làm số lỗi trong từng mẫu biến động mạnh hơn.

Với bản vá, chỉ một lượt trượt. Xác suất không rút trúng lượt lỗi là `(59/60)^60 ≈ 36,5%`. Xác suất không rút trúng cảnh chứa lỗi là `(14/15)^15 ≈ 35,5%`. Hai phân phối đều có nhiều mẫu đạt 100%, và các đầu mút thực nghiệm trùng nhau. Không thể kết luận việc lấy mẫu theo cảnh luôn làm khoảng rộng hơn.

**Đối chứng tổng hợp tách riêng.** Giữ 15 mã cảnh, giả lập 12 cảnh đạt cả bốn lượt và 3 cảnh trượt cả bốn lượt. Cùng tỷ lệ đạt 80%, CI theo lượt là [70%, 90%] còn CI theo cảnh là [60%, 100%]. Khi kết quả trong cụm giống hệt nhau, 60 dòng chỉ cung cấp 15 kết quả cảnh khác nhau. Đối chứng này không tham gia quyết định phát hành.

## ST2. Tìm biên va chạm của PercMLP_plus

[Chương trình ST2](../stretch/cem_hunter.py) dùng **120 lần gọi `lib.sim.run_episode` cho toàn bộ phép so sánh**, chia đều cho ba phương pháp. Một ca nguy hiểm là ca va chạm hoặc có TTC nhỏ nhất dưới 0,4 s. Mỗi lượt chỉ được đếm một lần. Khi cùng va chạm, ưu tiên ca có tốc độ áp sát lúc chạm cao hơn.

Giữ xe sau ở chế độ phản ứng, thời điểm cắt ngang 2 s và vận tốc vật cản 0,05 m/s. Tìm kiếm trên ba trục gồm `v_init` từ 1,4 đến 2,0 m/s, `gap_cut` từ 1,4 đến 6,4 m và `extra_delay_s` từ 0 đến 0,8 s. Trễ này cộng thêm vào trễ cơ sở.

1. **CEM và chia đôi.** Dùng 3 vòng × 10 lượt. Khởi tạo bằng phân phối đều. Sau mỗi vòng, giữ ba điểm nguy hiểm nhất đã gặp rồi lấy mẫu từ hỗn hợp Gaussian quanh ba tâm này. Độ lệch chuẩn từng trục lần lượt bằng 12% và 6% bề rộng miền. Các tọa độ ngoài biên được lấy mẫu lại. Giữ nhiều tâm giúp bảo toàn vùng có va chạm khi một vùng khác cũng có TTC thấp. Dành 10 lượt cuối để kiểm tra đầu mút khoảng hở lớn và chia đôi tại cùng vận tốc, cùng độ trễ.
2. **Monte Carlo.** Rút đều 40 bộ tham số độc lập. Dùng chung seed 28 với CEM để 10 điểm khởi đầu giống nhau. Hai phương pháp đều tính đủ chi phí của 10 điểm này.
3. **Lưới đều.** Lấy 2 tâm ô vận tốc × 4 tâm ô khoảng hở × 5 mức trễ từ 0 đến 800 ms, cách nhau 200 ms. Mỗi mức trễ xét lại đúng tám cặp vận tốc và khoảng hở.

| Phương pháp | Lượt | Va chạm | TTC < 0,4 s nhưng chưa chạm | Tổng ca nguy hiểm | Lượt gặp va chạm đầu |
|---|---:|---:|---:|---:|---:|
| CEM và chia đôi | 40 | **13** | 17 | **30 (75%)** | 5 |
| Monte Carlo | 40 | 2 | 12 | 14 (35%) | 5 |
| Lưới đều | 40 | 2 | 11 | 13 (32,5%) | 5 |

![Phân bố các ca nguy hiểm theo khoảng hở và trễ truyền lệnh](../stretch/cem_trials.png)

Hình chiếu bỏ trục vận tốc nên các điểm cùng khoảng hở và độ trễ có thể chồng lên nhau. Bảng đếm đủ 40 tổ hợp khác nhau ở mỗi phương pháp.

**Ca nguy hiểm nhất CEM tìm thấy** có `v_init = 1,631398 m/s`, `gap_cut = 1,615428 m`, `extra_delay_s = 0,729002 s`. Robot va chạm, TTC về 0 và tốc độ áp sát lúc chạm là 1,334251 m/s. Khi chỉ thay khoảng hở, tại **2,288258 m** vẫn va chạm còn **2,297603 m** đã tránh được va chạm. Độ rộng khoảng kẹp biên là **9,345 mm**. Đây là một chuyển tiếp cục bộ. Không suy ra mọi khoảng hở lớn hơn đều an toàn hoặc đều đạt TTC 0,4 s.

**Hiệu suất phát hiện.** CEM và chia đôi thu được 6,5 lần số va chạm của từng đối chứng trong cùng ngân sách. Xét cả ca TTC thấp, các hệ số lần lượt là 2,14 so với Monte Carlo và 2,31 so với lưới. Cả ba cùng gặp va chạm đầu ở lượt 5 nên không có bằng chứng thời gian đến lỗi đầu tiên nhanh hơn 5 lần.

**Chi phí xác định biên.** Với cùng một cặp vận tốc và độ trễ, quét đều cả đoạn 1,4–6,4 m để bảo đảm bước lưới không quá 9,345 mm cần ít nhất 537 điểm kể cả hai đầu. Đó là hơn 13 lần ngân sách 40 lượt của phương pháp thích nghi. Đây là so sánh độ phân giải theo tính toán, không phải phép đo thời gian chạy. Lưới phủ cả đoạn còn chia đôi chỉ tinh chỉnh một biên.

| Trễ cộng thêm | Ca nguy hiểm trên lưới | Va chạm | TTC nhỏ nhất |
|---:|---:|---:|---:|
| 0 ms | 0/8 | 0 | 1,0744 s |
| 200 ms | 0/8 | 0 | 0,8557 s |
| 400 ms | 0/8 | 0 | 0,5836 s |
| 600 ms | 6/8 | 0 | 0,2669 s |
| 800 ms | 7/8 | 2 | 0 s |

Từ 0 tới 200 ms chưa có ô đổi trạng thái lỗi nhưng TTC nhỏ nhất đã giảm. Ở 600 ms, sáu ô vượt ngưỡng nguy hiểm trước khi xuất hiện va chạm tại 800 ms. Đây là quan sát trên tám cặp cố định. Tỷ lệ 75% của CEM phản ánh cách tìm kiếm tập trung vào tình huống nguy hiểm, không ước lượng được tỷ lệ rủi ro ngoài thực tế. Kết quả hiệu suất gắn với miền tìm kiếm và seed đã nêu.

## Thử thêm chính sách điều khiển mở

[Phép thử bổ sung](../stretch/policy_stress.py) dùng 60 ca P2 ở mỗi cấu hình với seed `2800 + i`. Bài thử giữ nguyên khoảng hở và tốc độ của từng ca khi thay đổi điều kiện. Đây là dữ liệu phát triển dùng để điều chỉnh bộ điều khiển, tách biệt với gói E1–E5 của giảng viên.

| Điều kiện | Va chạm | Lần suýt va | Lần phanh gắt | Tiến độ TB | Điểm TB |
|---|---:|---:|---:|---:|---:|
| P2 ban đầu | 0 | 0 | 0 | 100% | 1,0000 |
| Đường ướt, hiệu lực phanh 65% | 0 | 0 | 0 | 100% | 1,0000 |
| Trễ cơ sở 350 ms | 0 | 5 | 8 | 98,92% | 0,9621 |
| Nhiễu σ = 0,12 m, rớt 25% khung | 0 | 0 | 5 | 100% | 0,9917 |
| Đích 15,5 m, vận tốc mục tiêu 1,85 m/s | 0 | 5 | 0 | 98,44% | 0,9686 |
| Đường ướt, trễ 300 ms, nhiễu và rớt khung như trên, vật cản dừng sau 0,4 s | 0 | 5 | 0 | 96,08% | 0,9452 |

Tất cả các lượt đều đạt yêu cầu tiến độ tối thiểu 80%. Trễ cao làm tăng số lần phanh gắt. Khi nhiều yếu tố bất lợi cùng xuất hiện, điểm trung bình giảm còn 0,9452 dù chưa có va chạm. Các biến thể này cùng xuất phát từ P2, nên không thể xem là 360 kịch bản độc lập.

## Tái lập từ thư mục gốc

Sau khi cài môi trường và chạy `python run.py gen-data` theo MSHV, kích hoạt môi trường ảo rồi chạy các lệnh sau.

```powershell
python -m stretch.cluster_bootstrap
python -m stretch.cem_hunter
python -m stretch.policy_stress
python -m stretch.audit
python -m pytest -q stretch
```

ST2 tạo lại hình `stretch/cem_trials.png`. Tệp [matplotlibrc](../stretch/matplotlibrc) điều chỉnh cỡ chữ và lề của biểu đồ. Để dùng cùng cách trình bày khi chạy lại phần cơ bản trên PowerShell, đặt `$env:MATPLOTLIBRC = (Resolve-Path .\stretch\matplotlibrc).Path` trước `python run.py all`.
