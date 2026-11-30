# Day 16 · Đề A · Tìm thêm ảnh có người nhỏ bị bỏ sót

Tìm thêm ảnh chứa người nhỏ mà mô hình đã bỏ sót. So sánh cách tìm của nhóm với chọn ngẫu nhiên. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề A. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Trong `protocol.target_failure`, định nghĩa người nhỏ và thế nào là một ca bỏ sót. Nếu dùng mô hình phát hiện, ghi phiên bản, ngưỡng tin cậy và ngưỡng IoU (độ chồng giữa hai khung bao) dùng để xác minh.
- Chọn cùng `K` ảnh từ cùng kho ứng viên cho hai cách. Dùng chọn ngẫu nhiên làm đối chứng. Tách tập dùng để phát triển phương pháp khỏi kho ứng viên. Nếu giả lập kho chưa gán nhãn, chỉ mở nhãn sau khi đã chốt danh sách.
- Điền `evidence/selected.csv`. Đặt `method=baseline` cho chọn ngẫu nhiên và `method=proposed` cho cách của nhóm. Đánh `rank` từ 1 đến `K` riêng cho mỗi cách. `verified=true` khi ảnh có lỗi mục tiêu đã xác minh, `false` khi đã kiểm và ảnh không có lỗi đó.
- Báo tỷ lệ ảnh có lỗi mục tiêu cho từng cách và mức chênh theo điểm phần trăm. Nếu đối chứng bằng 0, chỉ báo chênh lệch. Minh họa ít nhất **3 ảnh** đúng hoặc sai bằng tư liệu được phép chia sẻ.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "A",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "image",
    "baseline": {
      "name": "Lấy mẫu ngẫu nhiên",
      "seed": 16
    },
    "proposed": {
      "name": "Tìm ảnh tương tự",
      "seed": null
    },
    "split_rule": "Tách tập dev khỏi kho ứng viên theo cảnh.",
    "verification_rule": "Đối chiếu nhãn gốc và dự đoán sau khi khóa danh sách. Ngưỡng tin cậy 0,30 và IoU 0,50.",
    "k": 2,
    "target_failure": "Ảnh có ít nhất một người cao dưới 32 px mà detector bỏ sót."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference
baseline,1,img-02,false,README.md
baseline,2,img-03,false,README.md
proposed,1,img-01,true,README.md
proposed,2,img-02,false,README.md
```

Kết quả ví dụ: đối chứng 0/2, cách của nhóm 1/2, chênh lệch **+50 điểm phần trăm**.

## Khung báo cáo nộp bài


### Vấn đề và nghiên cứu

**Phạm vi.** Mô hình cần kiểm là detector người YOLOv8n đã huấn luyện sẵn trên COCO, chạy cả ảnh ở `imgsz=640` với ngưỡng tin cậy 0,25. Lỗi mục tiêu là **bỏ sót người nhỏ**: ảnh có ít nhất một người trong nhãn gốc (`iscrowd=0`) cao dưới 32 px mà không có dự đoán `person` nào đạt IoU ≥ 0,50. Đơn vị đánh giá là **ảnh**.

**Giả thuyết.** Khi ảnh bị thu về 640 px, người ở xa chỉ còn vài pixel nên detector bỏ qua. Nếu cắt ảnh thành các lát nhỏ rồi chạy lại cùng mô hình (SAHI), người nhỏ được phóng to tương đối và thường được phát hiện. Vì vậy, **chỗ nào SAHI thấy người nhỏ mà lần chạy cả ảnh không thấy thì nhiều khả năng là ca bỏ sót**. Tín hiệu này không cần nhãn, nên dùng được để lọc kho ảnh chưa gán nhãn.

**Tài liệu đã đọc.**
- F. C. Akyon, S. O. Altinuc, A. Temizel, *Slicing Aided Hyper Inference and Fine-tuning for Small Object Detection*, ICIP 2022 ([arXiv:2202.06934](https://arxiv.org/abs/2202.06934)). Bài báo cho thấy suy luận cắt lát tăng AP cho vật thể nhỏ. Nhóm dùng ý tưởng này **làm bộ dò lỗi** thay vì dùng để cải thiện mô hình.
- T.-Y. Lin et al., *Microsoft COCO: Common Objects in Context*, ECCV 2014 ([arXiv:1405.0312](https://arxiv.org/abs/1405.0312)). Bài báo mô tả cách gán nhãn, cờ `iscrowd` và định nghĩa vật thể "small" (diện tích < 32²). Nhóm dùng ngưỡng **chiều cao < 32 px** vì dễ kiểm bằng mắt hơn.
- Tài liệu Ultralytics YOLOv8 (https://docs.ultralytics.com) cho tham số suy luận.

**Lý do chọn phương pháp.** Phương pháp không cần huấn luyện thêm và dùng chính mô hình đang kiểm. Kết quả giải thích được: có thể chỉ ra từng khung "SAHI thấy, YOLO không thấy". Chi phí chạy khoảng 65 ms/ảnh trên RTX 4050 Laptop.

### Dữ liệu và quyền sử dụng

**Dữ liệu.** COCO 2017 val (`val2017`, 5.000 ảnh), tải từ https://cocodataset.org/#download (`val2017.zip`, `annotations_trainval2017.zip`). Nhóm chọn bộ này vì:
- có nhãn người đầy đủ để xác minh tự động;
- có nhiều người nhỏ: 2.332 người cao < 32 px trong 711 ảnh;
- ảnh val2017 **không nằm trong tập huấn luyện** của YOLOv8n;
- có **giấy phép riêng cho từng ảnh**, nên điền cột quyền và chọn ảnh minh họa được chính xác.

**Chia tập.** Trộn 5.000 `image_id` với seed 16:

| Tập | Số ảnh | Dùng để |
| --- | ---: | --- |
| `dev` | 1.000 | Chọn tham số cho cách đề xuất (được đọc nhãn dev) |
| `pool` | 4.000 | Kho ứng viên. Cả hai cách chọn K = 50 ảnh từ đây. Nhãn pool chỉ được đọc sau khi khóa danh sách |

Danh sách đầy đủ ở [evidence/split.csv](evidence/split.csv). COCO không có mã cảnh hay chuyến chụp nên `group_id = unknown`. Mỗi ảnh là một bức Flickr độc lập.

**Quyền sử dụng.**
- *Ảnh:* mỗi ảnh mang một giấy phép Creative Commons do người chụp trên Flickr chọn. Giấy phép được ghi trong trường `license` của `instances_val2017.json` và chép vào cột `license_ref` của [data_manifest.csv](data_manifest.csv). Theo điều khoản của COCO (https://cocodataset.org/#termsofuse), người dùng phải tuân thủ giấy phép Flickr của từng ảnh.
- *Nhãn:* CC BY 4.0.
- *Mô hình:* YOLOv8n của Ultralytics, giấy phép AGPL-3.0, chỉ dùng cho mục đích học tập.
- `share_allowed = yes` chỉ áp dụng cho ảnh CC BY, CC BY-SA hoặc "No known copyright restrictions", vì các giấy phép này cho phép chia sẻ bản đã chỉnh sửa (phóng to, vẽ khung). Ảnh NC hoặc ND để `review`. Bốn ảnh minh họa đều thuộc nhóm `yes`; nguồn và giấy phép ghi trong [evidence/figures/CREDITS.md](evidence/figures/CREDITS.md).
- Ảnh gốc **không** được đẩy lên repo (`data/` nằm trong `.gitignore`). Manifest ghi URL gốc và checksum SHA-256 để kiểm tra lại.

**Giới hạn.**
1. COCO chỉ gán nhãn riêng **tối đa khoảng 13 người mỗi ảnh**: trong val2017 không ảnh nào có quá 13 khung person `iscrowd=0`, và 243 ảnh chạm đúng mức 13. Ảnh đông người vì vậy thường thiếu nhãn cho người nhỏ phía sau.
2. Dữ liệu là ảnh Flickr đa dạng, không phải camera giám sát hay camera hành trình. Tỷ lệ người nhỏ sẽ khác khi áp dụng vào miền khác.

### Cài đặt và chạy lại

**Môi trường.** Windows 11, Python 3.13.5, GPU NVIDIA RTX 4050 Laptop 6 GB. Phiên bản thư viện ghi trong [requirements.txt](requirements.txt): torch 2.14.1+cu126, ultralytics 8.4.223, sahi 0.14.1, pycocotools 2.0.11, numpy 2.5.4, pandas 3.1.1, opencv-python 5.1.0.95.

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install torch==2.14.1 torchvision==0.29.1 --index-url https://download.pytorch.org/whl/cu126
.venv\Scripts\python.exe -m pip install -r requirements.txt
# Đặt dữ liệu: data/coco/val2017/*.jpg và data/coco/annotations/instances_val2017.json
.venv\Scripts\python.exe run_experiment.py all
```

**Các bước trong [run_experiment.py](run_experiment.py)** (có thể chạy từng bước):

| Bước | Việc làm | Có đọc nhãn? | Thời gian |
| --- | --- | --- | ---: |
| `split` | Chia dev/pool, seed 16 | Không | 1 s |
| `full` | Chạy YOLOv8n trên cả ảnh cho 5.000 ảnh, lưu dự đoán từ conf 0,10 | Không | 64 s |
| `sahi` | Chạy SAHI trên dev với lát 256 và 320 px, chồng lấn 0,2, gộp bằng NMS IoU 0,5 | Không | 140 s |
| `tune` | Thử lưới 16 cấu hình trên dev, chọn theo precision@50 → [evidence/dev_tuning.csv](evidence/dev_tuning.csv) | **Chỉ nhãn dev** | 1 s |
| `select` | Chạy SAHI trên pool, chọn 50 ảnh cho mỗi cách, **khóa danh sách** bằng sha256 → [evidence/locked_selection.json](evidence/locked_selection.json) | Không | khoảng 6 phút |
| `verify` | Kiểm lại sha256, rồi mới đọc nhãn pool để xác minh → `selected.csv`, `verification_details.csv`, `results.csv` | Nhãn pool | 1 s |
| `report` | Ghi `data_manifest.csv` và vẽ ảnh minh họa | Nhãn của ảnh minh họa | 2 s |

**Cấu hình đã chốt** (chọn trên dev): lát 320 px, giữ ứng viên SAHI có conf ≥ 0,10 và cao < 32 px, coi là "mới" nếu IoU < 0,50 với mọi dự đoán chạy cả ảnh, điểm = số ứng viên mới (`count`). Khi điểm bằng nhau, xếp theo `image_id` tăng dần, nên kết quả tất định (`seed = null`).

**Bước chạy lại khi demo.** Lệnh `.venv\Scripts\python.exe run_experiment.py verify` chạy trong khoảng 1 giây nhờ dùng cache trong `outputs/cache/`. Lệnh này kiểm lại sha256 của danh sách đã khóa (`395e5467…aed56`), rồi in ra `baseline 13/50 | proposed 42/50 | chênh +58 điểm %`.

### Đối chứng và kết quả

**Điều kiện so sánh.** Hai cách cùng chọn K = 50 ảnh từ **cùng pool 4.000 ảnh**, dùng cùng detector và cùng quy tắc xác minh. Đơn vị đếm là **ảnh**: một ảnh tính là đúng (`verified=true`) nếu có ít nhất một người cao < 32 px bị bỏ sót. Danh sách được khóa lúc 2026-11-30 17:52:23, trước khi đọc nhãn pool.

| Cách | Ảnh có lỗi mục tiêu | Tỷ lệ | Khoảng tin cậy 95% (Wilson) |
| --- | ---: | ---: | --- |
| Baseline: chọn ngẫu nhiên, seed 16 | **13 / 50** | **26%** | 15,9% – 39,6% |
| Proposed: SAHI-disagreement | **42 / 50** | **84%** | 71,5% – 91,7% |
| *Tham chiếu: toàn bộ pool (tính sau khi khóa)* | *510 / 4.000* | *12,75%* | |

**Chênh lệch: +58 điểm phần trăm** (84% − 26%). Kiểm định Fisher một phía cho p ≈ 3,3 × 10⁻⁹.

Baseline lần này may mắn hơn kỳ vọng: 26%, trong khi tỷ lệ của cả pool là 12,75%, nghĩa là trung bình chỉ khoảng 6/50 ảnh. Nếu so với tỷ lệ của cả pool, cách đề xuất tăng **+71 điểm phần trăm**. Kết luận không đổi trong cả hai cách so.

**Theo thứ hạng của cách đề xuất:** top 10 đúng 10/10, hạng 11–25 đúng 12/15, hạng 26–50 đúng 20/25. Điểm càng cao thì càng chắc chắn là ảnh lỗi. Trên dev, cấu hình này đạt 37/50 (74%), nên kết quả trên pool không phải do chọn quá khớp tham số với dev.

**Bằng chứng:**
- [evidence/selected.csv](evidence/selected.csv): 100 dòng, cột `method`, `rank`, `sample_id`, `verified`
- [evidence/verification_details.csv](evidence/verification_details.csv): điểm, số người nhỏ trong nhãn, số người bỏ sót của từng ảnh
- [evidence/results.csv](evidence/results.csv): bảng tổng hợp
- [evidence/dev_tuning.csv](evidence/dev_tuning.csv): 16 cấu hình đã thử trên dev
- [evidence/locked_selection.json](evidence/locked_selection.json): danh sách đã khóa kèm sha256
- [data_manifest.csv](data_manifest.csv): 100 ảnh đã chọn
- [evidence/verification_audit.md](evidence/verification_audit.md): biên bản kiểm chéo số liệu, 8 ca sai và 4 ảnh minh họa. Chạy lại bằng `python verify_evidence.py` (48 mục, chỉ cần Python, không cần dữ liệu COCO)

**Ảnh minh họa** (trong [evidence/figures/](evidence/figures/)). Màu khung: đỏ = người nhỏ trong nhãn bị bỏ sót; xanh lá = người nhỏ đã được phát hiện; xanh dương = YOLO chạy cả ảnh; vàng = người mới do SAHI tìm thêm.

| Ảnh | Cách / hạng | Kết quả | Ghi chú |
| --- | --- | --- | --- |
| [01](evidence/figures/01_proposed_TP_coco-000000077460.jpg) | proposed #7 | Đúng | Đồi thả diều, 10/10 người nhỏ ở đường chân trời bị bỏ sót, SAHI bắt được gần hết |
| [02](evidence/figures/02_proposed_TP_coco-000000007511.jpg) | proposed #14 | Đúng | Bãi biển, 10/11 người nhỏ ở xa bị bỏ sót |
| [03](evidence/figures/03_proposed_FP_coco-000000274460.jpg) | proposed #18 | **Sai** | Xem phân tích lỗi bên dưới |
| [04](evidence/figures/04_baseline_TP_coco-000000567197.jpg) | baseline #24 | Đúng | Ảnh đen trắng, 2 người nhỏ (trên mái hiên, trong cabin xe tải) bị bỏ sót |

### Phân tích lỗi và bước tiếp theo

Cách đề xuất có **8/50 ca sai** (hạng 11, 17, 18, 27, 31, 40, 44, 47). Nguyên nhân thuộc hai nhóm.

**1. Nhãn COCO thiếu người, không phải phương pháp sai (nguyên nhân chính).** Ví dụ [ảnh 03](evidence/figures/03_proposed_FP_coco-000000274460.jpg) (`coco-000000274460`, hạng 18): ảnh có 13 khung person, đều là người lớn ở tiền cảnh (người thấp nhất cao 90,7 px) và **không có khung `iscrowd`**. Thế nhưng nhìn bằng mắt thấy rõ khoảng 20 người nhỏ đứng dọc bờ kè phía sau. SAHI khoanh được họ (khung vàng), còn YOLO chạy cả ảnh bỏ qua toàn bộ. Theo quy tắc xác minh chỉ dựa vào nhãn thì ảnh này là `false`, nhưng thực tế đây **đúng là ca detector bỏ sót người nhỏ**.

Cả 8 ảnh sai đều có 11–13 người được gán nhãn riêng, tức đã chạm mức tối đa khoảng 13 người mỗi ảnh của COCO, và 5/8 ảnh có khung `iscrowd`. Như vậy tỷ lệ 84% có thể đang **thấp hơn thực tế**. Ngược lại, đây cũng là tác dụng phụ có ích: phương pháp tìm ra được **ảnh có nhãn thiếu**.

**2. Lỗi do cắt lát của SAHI.** Ở rìa lát cắt, một người lớn bị cắt đôi và SAHI nhận phần đầu hoặc thân trên thành một "người nhỏ". Có thể thấy ở các khung vàng trùm lên đầu hai người ngồi trong ảnh 03, hoặc trên thân người lớn ở ảnh 01. Những khung này làm điểm bị thổi phồng.

**Hướng xử lý và kiểm chứng tiếp:**
- Bỏ ứng viên SAHI nằm phần lớn bên trong một khung YOLO lớn (IoA > 0,5) để giảm lỗi do cắt lát. Thử lại trên dev trước khi áp dụng cho pool.
- Gán nhãn lại bằng tay 8 ảnh sai để tách "thiếu nhãn" khỏi "báo nhầm", rồi báo thêm tỷ lệ đã hiệu chỉnh nhãn.
- Kiểm độ nhạy với IoU 0,3. Với người chỉ cao vài pixel, lệch 2–3 px đã làm IoU tụt dưới 0,5, nên một số ca "bỏ sót" có thể thực chất là khung đặt chưa chuẩn.
- Thử trên miền khác có nhiều người nhỏ hơn, như BDD100K hoặc VisDrone, để kiểm khả năng tổng quát.

**Giới hạn khác:** baseline chỉ có một lần lấy mẫu (một seed). Muốn ước lượng chắc hơn thì nên lặp nhiều seed, hoặc so với tỷ lệ của cả pool như đã làm ở trên.

### Demo và đóng góp

**Nhóm 248**

| Thành viên | Đóng góp |
| --- | --- |
| Đặng Trung Hiếu | Thiết kế thí nghiệm, viết `run_experiment.py`, chạy suy luận YOLO và SAHI |
| Lê Quang Khải | Chuẩn bị dữ liệu COCO, kiểm giấy phép và điền `data_manifest.csv` |
| Dương Quốc Huy | Xác minh kết quả, kiểm bằng mắt các ca sai và ảnh minh họa |
| Nguyễn Đức Anh | Đọc tài liệu (SAHI, COCO), viết báo cáo README và chuẩn bị demo |

**Bước demo.** Chạy `.venv\Scripts\python.exe run_experiment.py verify`. Lệnh kiểm sha256 của danh sách đã khóa, xác minh lại 100 ảnh và in ra kết quả 13/50 so với 42/50. Sau đó mở [ảnh 01](evidence/figures/01_proposed_TP_coco-000000077460.jpg) để chỉ các khung đỏ là người nhỏ bị bỏ sót.

**Giải thích một ca sai.** [Ảnh 03](evidence/figures/03_proposed_FP_coco-000000274460.jpg) bị tính là sai vì nhãn COCO chỉ gán 13 người lớn ở tiền cảnh. Khoảng 20 người nhỏ phía sau không có nhãn nên không thể được tính là "bỏ sót", dù SAHI đã tìm ra họ. Đây là lỗi của nhãn chứ không phải của phương pháp. Chi tiết ở mục Phân tích lỗi.
