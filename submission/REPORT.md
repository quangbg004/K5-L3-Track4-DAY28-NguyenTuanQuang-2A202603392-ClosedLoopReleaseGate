# Báo cáo & Phiếu phát hành v2 · Lab Day 28 (Buổi 13)

- **MSHV:** 2A202603392
- **Họ và tên:** Nguyễn Tuấn Quang
- **Lớp (L3/L4):** L3

**Đề xuất chọn `v2_staged_patch` theo [phiếu phát hành](../results/release_sheet.json).** Bản vá qua cả sáu quy tắc và thành công 59/60 lượt. Cần kiểm tra lại ca góc khuất số 5 trước khi cho bản mới điều khiển robot thật.

## 1. Dự đoán

Các giả thuyết dưới đây được ghi trước lần chạy `python run.py all` đầu tiên, dựa trên mô tả bài và các ví dụ công khai.

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Bộ nhận thức `det-v2` có độ trễ trung bình ~27 ms (nhỏ hơn ngân sách 33,3 ms ở 30 Hz). Khi phát lại theo thời gian thực trên cảnh đông người, tỷ lệ rớt khung có bằng 0 % không? | Vẫn có khung bị rớt. Các khung đông người có thể vượt 33,3 ms dù trung bình toàn bộ log thấp hơn ngưỡng. |
| 2 | Planner `EgoMLP` chỉ đọc lịch sử tốc độ 1,5 s qua của chính robot (không nhìn vật cản) sẽ xếp hạng cao hay thấp trên sai số L2 vòng hở? Và chuyện gì xảy ra khi cho tự cầm lái vòng kín? | Dự kiến đứng đầu về ADE vì vận tốc trong log thay đổi chậm, nhưng rơi xuống nhóm cuối khi tự lái vì không quan sát người cắt ngang. |
| 3 | Nếu giữ nguyên chuyển động đã ghi của xe bám đuôi trong log (phát lại không phản ứng), planner an toàn phanh sớm trước người đi bộ sẽ gặp hiện tượng gì? | Xe sau tiếp tục chạy theo log dù robot phanh, nên mô phỏng có thể ghi nhận va chạm đuôi giả. |
| 4 | Chạy thử 30 lượt đêm mưa không xảy ra va chạm nào (`0/30`): có đủ bằng chứng kết luận xác suất va chạm dưới 1 % ở mức tin cậy 95 % không? | Chưa đủ. Quy tắc 3/N cho cận trên xấp xỉ 10%, cao hơn nhiều so với 1%. |
| 5 | Khi huấn luyện bù dữ liệu vòng kín bằng thuật toán DAgger (`PercMLP_plus`), sai số L2 vòng hở so với nhật ký người lái sẽ giảm (tốt hơn) hay tăng (kém hơn) so với `PercMLP`? | Dự kiến ADE tăng. DAgger học cách phanh mạnh trong tình huống hiếm, nên có thể lệch quỹ đạo của người lái trong log thông thường. |

## 2. Phát lại nhật ký và kiểm toán lát cắt (CP1 · Chặng 1)

Trong [kết quả replay](../results/cp1_replay.json), manifest đầy đủ hợp lệ. Bản lỗi thiếu `model_sha256` nên dù cùng log, mã nguồn và seed, vẫn không xác minh được lần chạy dùng đúng trọng số mô hình. Với dung sai tuyệt đối 0,0001, lần chạy lại trên GPU sai khác tối đa 0,00004 và không có khung vượt ngưỡng. Khi đảo thứ tự bản tin, 8/300 khung lệch quá ngưỡng, độ lệch lớn nhất là 0,22.

| Bộ nhận thức | Trễ trung bình | Khung vượt 33,3 ms | Tỷ lệ rớt |
|---|---:|---:|---:|
| `det-v1` | 18,301 ms | 0/300 | 0% |
| `det-v2` | 26,908 ms | 40/300 | 13,33% |

Ở 30 Hz, mỗi khung có thời hạn riêng. Một khung xử lý nhanh không bù được một khung đông người đã trễ hạn. Với 300 khung, R2 cho phép tối đa 6 khung rớt. Bản v2 chưa vá vượt 34 khung.

| Lát cắt | Recall v1 | Recall v2 | Thay đổi (điểm %) |
|---|---:|---:|---:|
| `day_clear` | 92,1% | 91,3% | −0,8 |
| `day_occluded` | 75,5% | 69,9% | **−5,6** |
| `night_clear` | 70,3% | 78,2% | +7,9 |
| `night_rain` | 36,1% | 83,3% | +47,2 |

Recall trung bình tăng 12,175 điểm %, chủ yếu nhờ đêm mưa. Riêng `day_occluded` giảm quá giới hạn 2 điểm % của R3. Dùng trung bình để xét duyệt sẽ bỏ qua rủi ro ở góc tường.

## 3. Vòng hở so với vòng kín (CP2 · Chặng 2)

Đo ADE trên 80 cửa sổ ở các mốc 1, 2 và 3 giây. Đo điểm vòng kín trên 60 lượt với xe sau có phản ứng. CP2 so sánh riêng planner, chưa áp dụng lỗi bỏ sót của từng detector như CP4.

| Planner | ADE (m) ↓ | Hạng vòng hở | Điểm vòng kín ↑ | Hạng vòng kín | Va chạm |
|---|---:|---:|---:|---:|---:|
| `EgoMLP` | **0,031875** | 1 | 0,705393 | 3 | 9/60 |
| `ConstVel` | 0,258740 | 2 | 0,000000 | 5 | 60/60 |
| `SafeRule` | 0,345541 | 3 | 0,981667 | 2 | 0/60 |
| `PercMLP_plus` | 0,572665 | 4 | **1,000000** | 1 | 0/60 |
| `PercMLP` | 0,852071 | 5 | 0,613333 | 4 | 14/60 |

[Hai bảng xếp hạng](../results/cp2_open_vs_closed.json) có Spearman **−0,20** khi cùng quy ước hạng 1 là tốt nhất. Có sự đảo ngôi giữa `EgoMLP` và `PercMLP_plus`. Với chỉ năm planner, hệ số này mô tả bộ thử hiện tại, chưa chứng minh quan hệ nghịch phổ quát.

- **Shortcut của EgoMLP.** Quỹ đạo tham chiếu được sinh từ lịch sử tốc độ và xu hướng giảm tốc nhẹ. `EgoMLP` dùng tín hiệu tương tự nên dự đoán sát log. Hai cảnh có cùng lịch sử nhưng khác vật cản vẫn nhận cùng lệnh. Khi tự lái, robot không điều chỉnh theo người vừa cắt ngang.
- **Lệch phân phối của PercMLP.** Trong cửa sổ có vật cản, log bắt đầu ở khoảng hở 2,5–4,6 m với vật cản chạy 0,6–1,2 m/s. Trong 60 lượt cá nhân, vận tốc vật cản chỉ khoảng 0,003–0,305 m/s. Robot áp sát nhanh, mỗi lệnh lại thay đổi quan sát kế tiếp. Mức phanh học bắt chước bị giới hạn ở 0,68 m/s². Với tốc độ áp sát 1,6 m/s, riêng quãng đường triệt tiêu vận tốc tương đối đã cần khoảng 1,88 m theo công thức `v²/(2b)`, chưa kể thời gian chờ lệnh.
- **Tác động của DAgger.** `PercMLP_plus` dùng khoảng cách mong muốn theo tốc độ và ước lượng lực phanh cần thiết, có thể phanh tới 2,35 m/s². Trong 60 cửa sổ có vật cản, gia tốc lệnh đầu trung bình giảm từ +0,801 xuống +0,665 m/s². Điều đó phù hợp với việc bám sát hơn các quỹ đạo giảm tốc nhẹ và phanh tốt hơn khi chạy kín.

![ADE và điểm lái của năm planner](../results/fig_cp2_open_vs_closed.png)

## 4. Kịch bản và tác nhân phản ứng (CP3 · Chặng 4–5)

**60 va chạm đuôi giả được loại bỏ.** Giữ nguyên `SafeRule` và cùng 60 kịch bản, xe sau chạy theo tốc độ cố định gây 60 va chạm đuôi. Khi xe sau điều chỉnh theo khoảng cách và tốc độ tương đối, số va chạm đuôi và tổng va chạm đều về 0. Replay cứng có thể loại nhầm cả planner phanh sớm vì xe sau vẫn chạy theo quỹ đạo cũ sau khi robot đã đổi hành vi.

Với tốc độ áp sát dương, TTC là khoảng hở chia tốc độ áp sát. Khi không tiến gần, TTC là vô cực. Khi đã chạm, TTC bằng 0. Phân vị 10% của TTC nhỏ nhất với `SafeRule` và xe sau phản ứng đạt **1,540 s**.

**90 đoạn log chỉ phủ 9/20 ô (45%)**. Các sự kiện nằm trong khoảng hở 3,45–7,85 m và tốc độ 0,55–1,95 m/s, nên tập trung vào 3 cột × 3 hàng. Có 11 ô trống, gồm cả hai dải khoảng hở dưới 3,4 m và các ô tốc độ từ 2 m/s trở lên. Ghi thêm nhiều lần cùng điều kiện không làm tăng số ô được phủ.

Trên [lưới 30 ca cắt ngang](../results/cp3_scenarios.json), sáu khoảng hở 1,4–3,4 m được thử tại 0, 75, 150, 225 và 300 ms trễ cộng thêm. `PercMLP` va chạm **30/30** nên không tìm được khoảng hở an toàn trên lưới. Số `1e9` trong JSON là cách bộ ghi biểu diễn vô cực. `PercMLP_plus` va chạm **0/30**, biên nhỏ nhất đã thử là 1,4 m ở cả năm mức trễ. Chưa thể suy rộng xuống khoảng hở nhỏ hơn.

![Kết quả 30 ô cho từng planner](../results/fig_cp3_cutin_grid.png)

## 5. Thống kê, chẩn đoán và cổng phát hành (CP4–CP5 · Chặng 3, 6 và 7)

### 5.1. Độ tin cậy và các cặp bất đồng

Trong [CP4](../results/cp4_diagnosis.json), một lượt thành công khi robot không va chạm và hoàn thành ít nhất 78% hành trình.

| Cấu hình | Thành công | Tỷ lệ | Wilson 95% |
|---|---:|---:|---:|
| `v1` | 51/60 | 85,00% | [73,89%, 91,90%] |
| `v2_monolith` | 32/60 | 53,33% | [40,89%, 65,37%] |
| `v2_staged_patch` | 59/60 | 98,33% | [91,14%, 99,71%] |

Cận dưới của bản vá vượt ngưỡng R4 là 80%. Khi lấy mẫu lại 15 cụm cảnh, mỗi cụm bốn lượt, khoảng bootstrap 95% của bản vá là **[95%, 100%]** với 400 mẫu và seed 13. Bootstrap ở đây chỉ tái sử dụng các cảnh đã thấy. Một lỗi duy nhất khiến nhiều mẫu không chứa lỗi nào. Phần [ST1](STRETCH.md) so sánh trực tiếp hai cách lấy mẫu lại.

| 60 kịch bản ghép cặp | Bản vá đạt | Bản vá trượt |
|---|---:|---:|
| v1 đạt | 50 | 1 |
| v1 trượt | 9 | 0 |

Trong **10 cặp bất đồng**, 9 ca được cứu thuộc nhóm đêm mưa, còn ca số 5 (đếm từ 1) là góc khuất mà bản vá bỏ sót. Mức tăng ròng là (9 − 1)/60 = **13,33 điểm %**. Nếu chỉ xem tổng số lượt thành công tăng 8, nhóm kiểm định dễ bỏ qua ca suy giảm mới.

Với 0 va chạm trong 30 lượt độc lập, giải `(1 − p)^30 = 0,05` cho cận trên một phía 95% được **9,5034%**. Quy tắc 3/N cho xấp xỉ 10%. Muốn cận chính xác thấp hơn 1% khi chưa thấy lỗi phải có tối thiểu 299 lượt độc lập trong cùng điều kiện lấy mẫu. Các khung liền nhau trong cùng một cảnh không đáp ứng giả định này.

### 5.2. Thay riêng từng khối trên v2_monolith

| Thay đổi trên cùng 60 ca | Số lượt đạt | Chênh so với gốc |
|---|---:|---:|
| Cấu hình gốc | 32 | — |
| Khắc phục các ca bỏ sót, giữ trễ phát hiện và planner | 48 | **+26,67 điểm %** |
| Thay `PercMLP` bằng `SafeRule` | 36 | +6,67 điểm % |
| Đưa trễ phát hiện về 0, giữ nguyên các ca bỏ sót | 30 | −3,33 điểm % |

**Nút thắt số 1 là nhận thức (`perception`).** Khắc phục các ca bỏ sót cứu thêm 16 lượt. Chỉ đổi planner cứu thêm 4 lượt vì planner vẫn không quan sát được vật cản bị bỏ sót. Mức tăng của các phép thay riêng không cộng trực tiếp với nhau.

Kết quả âm của phép thay trễ xuất hiện ở hai ca 26 và 36. Khi nhìn thấy vật cản từ xa, thành phần `0,55 × (gap − 1,45)` trong lệnh `PercMLP` có thể lấn át thành phần phanh theo tốc độ áp sát. Robot tăng tốc trước khi phanh và bị giới hạn lực phanh ở cuối. Kết quả phụ thuộc vào luật điều khiển và kịch bản, chưa đủ cơ sở để chủ động tăng trễ.

### 5.3. Lá chắn TTC và chính sách điều khiển mở

Quét 15 cặp tham số trên 24 ca đầu, ưu tiên ít va chạm rồi mới so điểm lái. Cặp được chọn là **`shield_ttc_s = 1.1` và `shield_brake = 1.6` m/s²**. Trên tập tinh chỉnh, tỷ lệ va chạm bằng 0 và điểm trung bình bằng 1,000. Trên 36 ca giữ riêng, tỷ lệ va chạm **0/36** và điểm trung bình **1,000**. Bài thử lá chắn chỉ chạy khi nhìn thấy vật cản nên không giải quyết được lỗi bỏ sót của detector.

Hàm `safe_policy_action` giảm tốc độ hành trình dự kiến khi trễ tăng hoặc đường ướt. Hàm trừ quãng đường có thể đã đi trong thời gian mất khung và chờ lệnh, rồi giới hạn tốc độ áp sát theo thời gian bám và quãng đường phanh. Khi khoảng hở dự kiến không đủ, lệnh khẩn là −2,4 m/s². Hệ số phanh ướt 0,65 là giả định thiết kế vì quan sát chỉ có cờ `road_wet`. [Các phép thử bổ sung](STRETCH.md) cho thấy vẫn có tình huống suýt va khi trễ và nhiễu tăng.

### 5.4. Quyết định theo sáu quy tắc

R1 yêu cầu manifest hợp lệ và replay trong dung sai. R2 giới hạn tỷ lệ rớt khung ở 2%. R3 cho phép giảm Recall tối đa 2 điểm % ở lát cắt tệ nhất. R4 yêu cầu cận dưới Wilson đạt 80%. R5 giới hạn tỷ lệ ô va chạm ở 12%. R6 yêu cầu ít nhất 72% lượt thành công khi cộng 200 ms.

| Ứng viên | R1 | R2 | R3 (điểm %) | R4 | R5 | R6 | Quyết định và quy tắc trượt |
|---|---|---:|---:|---:|---:|---:|---|
| `v2_monolith` | Đạt | 13,33% | −5,6 | 40,89% | 100% | 25% | **ROLLBACK** · R2, R3, R4, R5, R6 |
| `v2_dagger_only` | Đạt | 13,33% | −5,6 | 47,37% | 0% | 60% | **HOLD** · R2, R3, R4, R6 |
| `v2_staged_patch` | Đạt | 0,50% | −0,5 | 91,14% | 0% | 98,33% | **PROMOTE** · không trượt quy tắc nào |

Bản nguyên khối vượt ngưỡng chặn khẩn cấp 40% ô va chạm. Bản chỉ đổi planner giải quyết được bài thử lưới nhưng vẫn dùng `det-v2` cũ. Đối với bản vá, R2 và R3 dùng giá trị giả định trong `candidates.json` của gói dữ liệu. Cần đo lại hai giá trị này trên thiết bị thật.

[Phiếu phát hành](../results/release_sheet.json) ghi **`selected_candidate = v2_staged_patch`, `action = PROMOTE`**. Đây là ứng viên duy nhất qua cổng.

![Các quy tắc đạt và trượt của ba ứng viên](../results/fig_cp5_release_gate.png)

### 5.5. Ảnh hưởng của trễ truyền lệnh

| Cấu hình | +0 ms | +100 ms | +200 ms |
|---|---:|---:|---:|
| `v1` · SafeRule | 85,00% | 85,00% | 85,00% |
| `v2_unpatched_det` · PercMLP_plus | 60,00% | 60,00% | 60,00% |
| `v2_patched` · PercMLP_plus | 98,33% | 98,33% | 98,33% |

Ba đường trong [`latency_stress_curve`](../results/cp5_release_gate.json) đều phẳng. Mức giảm `v2_unpatched_drop_0_to_200ms` bằng 0. **Không có đảo chiều ở 200 ms**, dù tiêu đề biểu đồ có sẵn gợi ý điều đó. Cùng dùng `PercMLP_plus`, detector chưa vá bỏ sót 24/60 ca còn bản vá chỉ bỏ sót 1/60. Chênh lệch đã xuất hiện ở 0 ms trễ cộng thêm.

![Mức tăng khi thay từng khối và đường thành công theo độ trễ](../results/fig_cp4_oracle_latency.png)

`v2_monolith` dùng `PercMLP`, khác với đường đỏ trong hình. Khi đo riêng, số lượt thành công giảm **32 → 22 → 15** ở 0/100/200 ms. Vì vậy R6 của bản nguyên khối chỉ đạt 25%.

Phép [quét bổ sung](../stretch/audit.py) theo bước 100 ms cho thấy bản vá vẫn đạt 59/60 tới 700 ms. Tuy vậy, số lần suýt va tăng từ 1 ở 400 ms lên 6, 30 và 51 ở 500, 600 và 700 ms. Ở 800 ms chỉ còn 58/60 lượt đạt. R6 là một phép thử dự phòng tại một mức trễ. Cần theo dõi cả TTC và số lần suýt va để nhận ra rủi ro sớm hơn.

### 5.6. Bốn lỗi đã sửa

| Lỗi | Hàm | Cách sửa và tác động nếu bỏ sót |
|---|---|---|
| B1 | `replay.realtime_drop_rate` | Đếm từng khung vượt 33,3 ms. So với trung bình sẽ báo 0% thay vì 13,33% và cho R2 qua nhầm. |
| B2 | `open_vs_closed.closed_loop_score` | Va chạm nhận 0 điểm. Nếu chỉ trừ 0,25 thì lượt đạt 90% tiến độ rồi đâm vẫn được 0,65 điểm. |
| B3 | `diagnosis.rule_of_three_upper_bound` | Dùng `1 − α^(1/N)`. Trả về 0 sẽ che mất cận rủi ro 9,50% sau 30 lượt sạch. |
| B4 | `release_gate.stress_degradation_drop` | Lấy thành công ở 0 ms trừ thành công ở 200 ms. Test 0,90 → 0,58 phải ra +0,32. Đường phẳng trên dữ liệu cá nhân không tự bộc lộ lỗi dấu này. |

## 6. Đối chiếu dự đoán và lộ trình khắc phục

| # | Kết luận sau khi đo |
|---|---|
| 1 | Đúng. Có 40 khung trễ hạn dù trung bình chỉ 26,908 ms. |
| 2 | Đúng một phần. `EgoMLP` đứng đầu ADE nhưng chỉ tụt xuống hạng 3/5, vẫn hơn hai planner khác. Việc giảm tốc theo quán tính giúp tránh một số ca, song còn 9 va chạm. |
| 3 | Đúng. Cho xe sau phản ứng loại bỏ cả 60 va chạm đuôi ghi nhận ở replay cứng. |
| 4 | Đúng. Cận chính xác 9,5034% vẫn cao hơn mục tiêu 1%. |
| 5 | Sai. ADE của `PercMLP_plus` giảm 0,279406 m so với `PercMLP`. Dự đoán chỉ xét khả năng phanh mạnh, bỏ qua việc planner mới cũng giảm xu hướng tăng tốc quá mức ở khoảng hở thường gặp. |

**Kế hoạch trước đợt triển khai 20 robot**

1. Mở lại ca 5 với khoảng hở 2,886 m và tốc độ ban đầu 1,942 m/s. Thu thêm cảnh người đi bộ ra khỏi góc tường vào ban ngày, thay đổi góc che, hướng đi và tốc độ. Giữ riêng các cảnh kiểm tra, bổ sung 11 ô còn trống và chạy lại 9 ca đêm mưa đã cải thiện.
2. Cho `v1` tiếp tục điều khiển. Chạy bản vá song song ở chế độ bóng, ghi cùng mốc thời gian cho ảnh, nhận diện, lệnh phanh đề xuất, TTC và độ trễ từng khung. Kiểm tra thủ công các ca mà hai phiên bản bất đồng. Đo lại R2 và R3 trên phần cứng, đặc biệt ở cảnh đông người.
3. Phát lại các ca bất đồng trong mô phỏng có tác nhân phản ứng. Kiểm tra riêng trễ nhận diện, rớt khung và trễ truyền lệnh. Mở rộng thử nghiệm quanh 400–800 ms, nơi các chỉ số suýt va bắt đầu thay đổi trên dữ liệu này. Chỉ thử có giám sát trên phạm vi nhỏ sau khi xác nhận bản vá qua đủ sáu quy tắc với số đo thực.

Các phép kiểm chứng độc lập và khai báo AI được ghi trong [REFLECTION.md](REFLECTION.md). Xem [STRETCH.md](STRETCH.md) để tái lập các thí nghiệm mở rộng.
