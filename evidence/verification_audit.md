# Biên bản xác minh kết quả và kiểm tra ảnh minh họa

**Người thực hiện:** Dương Quốc Huy · **Ngày:** 2026-11-30 · **Phiên bản kiểm:** commit `2ac07ff`, danh sách khóa sha256 `395e5467…aed56`

## 1. Phạm vi và cách làm

| Việc | Cách làm |
| --- | --- |
| Đối chiếu số liệu | Viết [verify_evidence.py](../verify_evidence.py) để kiểm chéo `locked_selection.json`, `selected.csv`, `verification_details.csv`, `results.csv`, `dev_tuning.csv`, `split.csv`, `data_manifest.csv`, `figures/CREDITS.md` với các con số trong README. Script chỉ dùng thư viện chuẩn Python, không cần dữ liệu COCO hay GPU. |
| Kiểm 8 ca sai | Đọc từng dòng `verified=false` của cách đề xuất trong `verification_details.csv` và so với nhóm ca đúng. |
| Kiểm ảnh minh họa | Xem bằng mắt cả 4 ảnh trong `evidence/figures/`, đếm khung và so với số liệu, mô tả trong README. |

Máy kiểm **không có** dữ liệu COCO gốc (`data/` không nằm trong repo), nên không chạy lại suy luận YOLO/SAHI. Các mục cần dữ liệu gốc được liệt kê riêng ở mục 6.

Chạy lại: `python verify_evidence.py`. Script trả mã thoát 1 nếu có mục FAIL. Đã thử sửa sai một cờ `verified` trên bản sao: script báo 5 FAIL (lệch kết quả, chênh lệch, khoảng tin cậy, p-value), tức là nó phát hiện được chỉnh sửa.

## 2. Kết quả kiểm tự động: 48/48 PASS

| Nhóm kiểm | Kết luận |
| --- | --- |
| Danh sách đã khóa | sha256 tính lại khớp `395e5467…aed56`; README ghi đúng sha256 và thời điểm khóa 2026-11-30 17:52:23 |
| Chia tập | 5.000 ảnh không trùng, dev 1.000 / pool 4.000; cả 100 ảnh được chọn đều thuộc pool; hai cách không trùng ảnh nào |
| Bảng chọn | Thứ tự `sample_id` và `rank` 1–50 của mỗi cách khớp danh sách đã khóa; `verified` của `selected.csv` và `verification_details.csv` trùng nhau; `verified=true` đúng khi và chỉ khi `n_small_missed > 0` |
| Xếp hạng đề xuất | Điểm trùng điểm lúc khóa; sắp đúng theo (điểm giảm dần, `image_id` tăng dần). Ngưỡng điểm top-50 là 15 (5 ảnh đồng điểm). 3 ảnh baseline cũng có điểm 15 (`421060`, `356387`, `463849`) nhưng có `image_id` lớn hơn `218439` nên bị loại đúng quy tắc |
| Kết quả | baseline 13/50 = 26%, proposed 42/50 = 84%, chênh **+58 điểm %**, cả pool 510/4.000 = 12,75% |
| Thống kê | Wilson 95%: 15,9%–39,6% và 71,5%–91,7%; Fisher một phía p = 3,31 × 10⁻⁹. Theo hạng: 10/10, 12/15, 20/25. Hạng các ca sai: 11, 17, 18, 27, 31, 40, 44, 47. Tất cả khớp README |
| Chọn tham số | Cấu hình tốt nhất trên dev (lát 320, conf 0,10, cao < 32, `count`, 37/50) trùng cấu hình đã khóa |
| Manifest | 100 dòng đúng 100 ảnh đã chọn; `role=pool`; checksum đúng định dạng; `share_allowed=yes` đúng và chỉ đúng với 32 ảnh CC BY / CC BY-SA / No known copyright |
| Ảnh minh họa | 4 ảnh (≥ 3 theo yêu cầu); nhãn TP/FP trong tên tệp khớp `verified`; cả 4 được phép chia sẻ, có trong CREDITS.md với đúng giấy phép; cột `transformations` chỉ ghi cho đúng 4 ảnh này |

## 3. Phát hiện thêm từ số liệu

**Baseline may mắn bất thường.** Với tỷ lệ cả pool 12,75%, lấy ngẫu nhiên 50 ảnh chỉ kỳ vọng khoảng 6,4 ảnh lỗi. Xác suất được từ 13 ảnh trở lên chỉ là **0,81%**. Mức chênh +58 điểm % vì vậy là ước lượng *thận trọng*; so với cả pool thì là +71 điểm % như README đã ghi.

**Tín hiệu SAHI được xác nhận độc lập trên mẫu ngẫu nhiên.** Trong 50 ảnh baseline (không chọn theo điểm), ảnh có điểm đề xuất > 0 có lỗi ở **10/19 (53%)**, còn ảnh điểm 0 chỉ **3/31 (10%)**. Như vậy tín hiệu có tác dụng cả ngoài danh sách top-50.

**Phân tích 8 ca sai của cách đề xuất:**

| Hạng | sample_id | Điểm | YOLO thấy | Người có nhãn | Người nhỏ có nhãn | Bỏ sót |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 11 | coco-000000036494 | 29 | 15 | 13 | 0 | 0 |
| 17 | coco-000000163057 | 24 | 16 | 13 | 3 | 0 |
| 18 | coco-000000274460 | 24 | 15 | 13 | 0 | 0 |
| 27 | coco-000000057672 | 20 | 15 | 11 | 1 | 0 |
| 31 | coco-000000060886 | 19 | 16 | 13 | 2 | 0 |
| 40 | coco-000000097988 | 16 | 17 | 12 | 0 | 0 |
| 44 | coco-000000448410 | 16 | 13 | 11 | 0 | 0 |
| 47 | coco-000000133244 | 15 | 21 | 13 | 0 | 0 |

- Cả 8 ảnh có 11–13 người được gán nhãn, đúng như README nói (chạm mức tối đa khoảng 13 người/ảnh của COCO).
- **Bằng chứng mới, không phụ thuộc SAHI:** ở **8/8** ca sai, chính YOLO chạy cả ảnh (conf 0,25) đã phát hiện *nhiều người hơn* số người có nhãn (13–21 so với 11–13). Ở 42 ca đúng tỷ lệ này chỉ là 5/42, ở baseline là 1/50. Điều này củng cố kết luận "ca sai chủ yếu do nhãn thiếu", không chỉ dựa vào khung SAHI.
- 5/8 ảnh không có người nhỏ nào trong nhãn. 3/8 ảnh còn lại (hạng 17, 27, 31) có người nhỏ trong nhãn nhưng YOLO đã bắt đủ, nên các ứng viên SAHI ở đó là người không có nhãn hoặc lỗi cắt lát. README nên nói rõ hai nhóm này.

## 4. Kiểm bằng mắt từng ảnh minh họa

Màu khung: đỏ = người nhỏ có nhãn bị bỏ sót; xanh lá = người nhỏ có nhãn đã phát hiện; xanh dương = YOLO chạy cả ảnh; vàng = ứng viên mới của SAHI.

| Ảnh | Số liệu | Quan sát | Kết luận |
| --- | --- | --- | --- |
| [01](figures/01_proposed_TP_coco-000000077460.jpg) proposed #7 | 10 người nhỏ có nhãn, bỏ sót 10; 31 ứng viên SAHI; YOLO thấy 6 | Đếm được 10 khung đỏ dọc đường chân trời, không có khung xanh lá. Có khung vàng trùm lên đầu/thân trên của 3 người lớn (áo đỏ, quần trắng, người bên phải): đúng lỗi cắt lát README mô tả. Nhiều khung vàng ở rìa trái và phải là người nhỏ không có nhãn | **Đúng.** Riêng câu "SAHI bắt được gần hết" **không kiểm được bằng mắt**: khung đỏ vẽ đè lên khung vàng, nhiều khung đỏ không thấy khung vàng nào bao quanh, và script không tính khớp giữa SAHI với nhãn |
| [02](figures/02_proposed_TP_coco-000000007511.jpg) proposed #14 | 11 người nhỏ có nhãn, bỏ sót 10; 25 ứng viên SAHI | Đếm được 10 khung đỏ ở cụm người bên phải và 1 khung xanh lá gần mép nước: khớp "10/11". Có khoảng 10 khung vàng ở bãi cát giữa ảnh không có khung đỏ/xanh lá, tức là người không có nhãn (ảnh có đúng 13 người được gán nhãn) | **Đúng.** Ảnh còn là ví dụ tốt cho giới hạn khoảng 13 người/ảnh |
| [03](figures/03_proposed_FP_coco-000000274460.jpg) proposed #18 | 0 người nhỏ có nhãn; 24 ứng viên SAHI; YOLO thấy 15, nhãn 13 | Không có khung đỏ/xanh lá. Đếm được khoảng 22 khung vàng là người nhỏ dọc bờ kè và 2 khung vàng trùm đầu hai bạn ngồi ôm ván (lỗi cắt lát), tổng 24 khớp số liệu | **Khớp README** ("khoảng 20 người nhỏ", "khung vàng trùm đầu hai người ngồi"). Góp ý chữ: "13 khung person đều là người lớn ở tiền cảnh" dễ hiểu nhầm là người trưởng thành, trong khi trong số đó có cả trẻ em; nên viết "người có khung lớn ở tiền cảnh" |
| [04](figures/04_baseline_TP_coco-000000567197.jpg) baseline #24 | 2 người nhỏ có nhãn, bỏ sót 2; YOLO thấy 0; 5 ứng viên SAHI | 2 khung đỏ: một trên mái hiên, một trong cabin xe tải; không có khung xanh dương nào. Mỗi khung đỏ có một khung vàng chồng lên. 3 khung vàng còn lại ở người cạnh dãy ô tô bên trái, người đứng trước đầu xe tải và cabin xe tải thứ hai, nhiều khả năng là người không có nhãn | **Đúng** với mô tả README |

Nhận xét chung về hình: chữ chú thích ghi đúng hạng, TP/FP và số người bỏ sót; ảnh đã phóng to ×2 đúng như CREDITS.md ghi. Vì khung đỏ vẽ sau và cùng độ dày với khung vàng, khi SAHI khoanh trùng một người bị bỏ sót thì khung vàng bị che mất. Người xem không phân biệt được "SAHI cũng thấy" với "SAHI không thấy".

## 5. Vấn đề cần nhóm xử lý

| # | Mức độ | Vấn đề | Đề xuất |
| --- | --- | --- | --- |
| 1 | Trung bình | `step_report` chọn ảnh TP bằng `sort_values("n_small_missed", ascending=False)` với kiểu sắp mặc định **không ổn định**. Có 3 ảnh TP được chia sẻ đồng hạng 10 người bỏ sót (hạng 7 `077460`, hạng 8 `364884`, hạng 14 `007511`). Ảnh 02 lấy hạng 14 thay vì hạng 8, nên chạy lại `report` có thể cho ảnh 02 khác | Thêm khóa phụ và `kind="stable"`, ví dụ `sort_values(["n_small_missed", "rank"], ascending=[False, True], kind="stable")`, rồi vẽ lại hình và cập nhật README/CREDITS |
| 2 | Trung bình | Ảnh 02 là bản phái sinh (phóng to, vẽ khung) của ảnh **CC BY-SA 2.0**, nên bản phái sinh phải phát hành theo CC BY-SA 2.0. CREDITS.md chưa ghi điều này. Cả 3 ảnh CC BY/BY-SA cũng chưa ghi tên tác giả (metadata COCO không có), và link đang trỏ tới tệp ảnh tĩnh `staticflickr` chứ không phải trang ảnh | Thêm vào CREDITS.md (và vào chuỗi sinh trong `step_report`) câu "Ảnh 02 được chia sẻ theo CC BY-SA 2.0", kèm tên tác giả/trang ảnh nếu tra được |
| 3 | Thấp | `data_manifest.csv` ghi `rights_checked_by = Đặng Trung Hiếu` cho cả 100 dòng (gán cứng trong script), trong khi bảng đóng góp ghi Lê Quang Khải kiểm giấy phép | Thống nhất người kiểm quyền thực tế |
| 4 | Thấp | Câu "SAHI bắt được gần hết" ở ảnh 01 chưa có số liệu hỗ trợ | Hoặc bỏ câu này, hoặc tính số người nhỏ bị bỏ sót có ứng viên SAHI IoU ≥ 0,5 rồi ghi số cụ thể |
| 5 | Thấp | Khung vàng bị khung đỏ che khi trùng nhau | Vẽ khung vàng sau, hoặc nét đứt/mỏng hơn |
| 6 | Thấp | Phân tích lỗi chưa tách hai nhóm ca sai (5 ảnh không có người nhỏ trong nhãn, 3 ảnh có nhưng YOLO bắt đủ) và chưa dùng bằng chứng "YOLO thấy nhiều người hơn nhãn ở 8/8 ca sai" | Bổ sung vào mục Phân tích lỗi |

Không có vấn đề nào ở trên làm thay đổi kết quả 13/50 so với 42/50 hay kết luận chính.

## 6. Chưa kiểm được (cần dữ liệu COCO gốc)

Các khẳng định sau cần `instances_val2017.json` và ảnh gốc, nên chưa được đối chiếu trong lần kiểm này:

- "2.332 người cao < 32 px trong 711 ảnh"; "không ảnh nào có quá 13 khung person, 243 ảnh chạm mức 13";
- "5/8 ảnh sai có khung `iscrowd`"; "người thấp nhất trong ảnh 03 cao 90,7 px";
- checksum SHA-256 của 100 ảnh trong manifest, và việc chạy lại `run_experiment.py verify` ra đúng 13/50 và 42/50.

Khi có dữ liệu, chạy `.venv\Scripts\python.exe run_experiment.py verify` rồi `python verify_evidence.py` để khép lại các mục này.
