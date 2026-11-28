# Kết quả thay bộ mua/nhập mô phỏng bằng W7_L30 — 23/11/2026

Đã thay bộ cũ trên **database dự án `milano_coffee`**, cluster `7690187069159739426`, bằng đúng **W7_L30 đã được duyệt**. Đây là **dữ liệu mô phỏng**, không phải chứng từ thực ngoài đời. Không sinh lại kế hoạch, sửa Excel hoặc thay số liệu phương án.

Phương án giữ nguyên SHA256 logic `7d1c9070fc533f4056ca3926d236b71bae49ee66c43fc6555ae3fd4f8c687745`; file `selected_plan.json` giữ nguyên SHA256 `932c07f11113f1ed4a0ec69522094192e8f9ee541316738be25f7790f623471d`.

## Dữ liệu phát sinh và phạm vi bảo toàn

Trước khi thay đã kiểm kê lại 40 bảng, schema/FK và bộ dữ liệu có thể thay. Có phát sinh ngoài bộ mô phỏng sau lần thử:

| Bảng | Mốc thử | Trước triển khai | Xử lý |
|---|---:|---:|---|
| lich_su_du_bao | 0 | 1 | Giữ nguyên toàn bộ |
| chi_tiet_lich_su_du_bao | 0 | 28 | Giữ nguyên toàn bộ |
| danh_gia_mo_hinh | 0 | 14 | Giữ nguyên toàn bộ |

Đã báo rõ các phát sinh này trước khi thay. Chúng không tham chiếu các phiếu mua/nhận cũ và không cố định số dư kho. Code dự báo lưu dự báo sản phẩm/đánh giá; nhu cầu mua lấy tồn hiện tại khi đọc. Đã thử W7_L30 trên bản restore backup mới có đủ các bản ghi này, kiểm tra nhu cầu dự báo giữ nguyên và phần tồn/thiếu cập nhật từ tồn mới.

Không có giao dịch mua/nhập/kho hoặc snapshot ngoài bộ cần thay; bán hàng, BOM, hao hụt và phiếu xuất chưa thay đổi so với lúc thử. 32 bảng ngoài phạm vi ghi giữ nguyên fingerprint **so với baseline mới**, bao gồm ba bảng dự báo trên, nhật ký, tài khoản và phân quyền. Sáu tồn đầu kỳ giữ nguyên toàn bộ ID/lượng/thời gian. Danh mục NCC chỉ đổi ba trường KPI dẫn xuất, các trường còn lại giữ nguyên.

## Backup mới và kiểm tra trước thực thi

- Backup: [milano_coffee_before_W7_L30.dump](../backend/reports/purchase_batch_live_20261123_151234/milano_coffee_before_W7_L30.dump).
- Đường dẫn tuyệt đối: `E:\KLTN\Lan2\KLTN\backend\reports\purchase_batch_live_20261123_151234\milano_coffee_before_W7_L30.dump`.
- SHA256: `0b28bf3571a48c2a97d86218f74f5c8fc7dc56a3a2dbaddb431357884153a048`.
- Đã restore vào `milano_purchase_batch_trial_backup_20261123_151234`, đối chiếu đủ 40 bảng và schema với nguồn mới. Backup bao gồm cả dữ liệu dự báo phát sinh.
- Schema tương đương clone đã thử; không áp dụng migration/schema mới. FK/trigger không bị tắt. Chỉ chuẩn hóa khác biệt biểu diễn cast mảng của pg_restore khi so schema.
- Backend/frontend được dừng trong lúc thay để tránh ghi đồng thời; PostgreSQL/volume giữ nguyên.

## Cách thực thi và chốt trước commit

Service `PurchaseBatchReplacement.replace()` giữ nguyên thuật toán đã thử. Bổ sung tham số `confirmed_database`; DB dự án phải đúng tên, đúng cluster, đúng W7_L30 và đúng hash đã duyệt; không cho fault injection trên DB thật. CLI `replace_purchase_batches.py` yêu cầu thêm `--confirm-database milano_coffee` và `--deployment-dir` chứa backup/preflight/dry run đã đạt.

Worker `purchase_batch_live_worker.py` dùng outer transaction + `create_savepoint`, advisory lock và khóa bảng. Trước khi thay kiểm lại fingerprint với backup mới; xóa đúng tập đơn/nhận/nhập cũ theo liên kết đã kiểm chứng và thay đồng bộ trong **cùng transaction**. Chỉ `DonMuaService.receive()` cộng NHAP; không import thêm LICH_SU hoặc cộng tay. Không giữ hai bộ song song.

**Trước outer commit**, chương trình bắt buộc đạt:

- 306 đơn mua, 306 phiếu nhận, 417 chi tiết đơn mua/nhận và 306 ánh xạ B2PO.
- Tổng mua 3.292.625.000 VND; đủ 4.146 snapshot/ngày khớp kế hoạch; tồn cuối từng nguyên liệu và tổng 188,77 kg.
- Chuỗi movement liên tục, không âm, không vi phạm ngưỡng; ngày đặt/nhận, lead, quy cách, lượng nhận/đạt/từ chối và giá khớp kế hoạch.
- Không còn ID đơn/phiếu nhận/movement NHAP cũ; không có nhập thiếu liên kết, movement nhận dùng trùng hoặc phiếu nhận lẻ dưới 1 kg.
- Giữ nguyên toàn bộ 5.099 phiếu xuất lịch sử/9.654 chi tiết. 9.654 movement XUAT giữ mọi trường trừ `ton_truoc`/`ton_sau` phải cập nhật theo lịch nhập mới; không tạo lại xuất.
- Bán hàng, BOM, hao hụt, 6 KHSX chờ và 32 bảng bảo toàn không đổi; sáu movement đầu kỳ giữ nguyên.
- KPI lưu khớp công thức trong code và kết quả W7_L30 đã thử; dashboard/giá trị mua khớp; dự báo/tiêu thụ sản phẩm giữ nguyên, nhu cầu hiện tại tính từ tồn mới.

Tất cả điều kiện trên đã PASS trong dry run (rollback hoàn toàn trên clone) và trong transaction DB thật. Chỉ sau đó mới commit. Đã kiểm tra lại sau commit và chạy lại trong transaction READ ONLY: `NOOP_VERIFIED`, fingerprint không đổi. CLI độc lập có nhánh retry chỉ đọc, không xóa/nạp lại bộ đã hoàn tất.

Lệnh đã sử dụng:

```powershell
python backend/scripts/replace_purchase_batches.py --database milano_coffee --confirm-database milano_coffee --proposal-dir backend/reports/purchase_batch_proposal_20261123_142426 --variant W7_L30 --deployment-dir backend/reports/purchase_batch_live_20261123_151234
```

## Kết quả DB thật

| Chỉ tiêu | Trước | Sau |
|---|---:|---:|
| Đơn mua / phiếu nhận | 2.445 / 2.445 | **306 / 306** |
| Chi tiết đơn mua / nhận | 2.835 / 2.835 | **417 / 417** |
| Movement NHAP | 2.835 | **417** |
| Tổng movement | 12.495 | **10.077** |
| Snapshot | 4.146 | **4.146** |
| Tổng giá trị mua, VND | 3.293.563.740 | **3.292.625.000** |
| Lượng mua nhỏ nhất, kg | 0,06 | **2,00** |
| SIMPO / ID đơn cũ / ID phiếu cũ còn lại | Bộ cũ đang có | **0 / 0 / 0** |
| Bán hàng / KHSX chờ | 5.105 / 6 | **5.105 / 6**, nội dung không đổi |

Đầu kỳ 93,06 kg và tổng xuất 33.533,29 kg giữ nguyên; nhập mới 33.629,00 kg. Số dư từng nguyên liệu tại **22/11/2026**:

| Nguyên liệu | Đầu kỳ kg | Nhập kg | Xuất kg | Cuối kỳ kg |
|---|---:|---:|---:|---:|
| NL0001 Robusta | 35,01 | 15.015,00 | 14.925,58 | **124,43** |
| NL0002 Excelsa | 15,01 | 3.725,00 | 3.722,44 | **17,57** |
| NL0003 Arabica | 40,01 | 14.450,00 | 14.447,84 | **42,17** |
| NL0004 Bơ | 1,01 | 146,00 | 145,96 | **1,05** |
| NL0005 Bột sữa | 1,01 | 219,00 | 218,40 | **1,61** |
| NL0006 Muối | 1,01 | 74,00 | 73,07 | **1,94** |
| **Tổng** | **93,06** | **33.629,00** | **33.533,29** | **188,77** |

Book và hàng đang về cuối kỳ đều 0. Không tạo thêm giữ/giải phóng/KIEM_KE để bù. Đối chiếu chi tiết [daily_reconciliation.csv](../backend/reports/purchase_batch_live_20261123_151234/daily_reconciliation.csv): đủ 4.146 dòng, sai lệch DB–kế hoạch bằng 0.

Điểm NCC theo service và số lưu DB: NCC0001 **99,24**, NCC0002 **100,00**, NCC0003 **98,84**, NCC0004 **99,04**, NCC0005 **NULL**. Đúng hạn/đủ/chất lượng của NCC có giao hàng đều 100%. Không thêm tình huống bất lợi; chênh điểm là thành phần lead time theo công thức hiện có.

## Ứng dụng, bằng chứng và khôi phục

Backend/frontend được mở lại bằng `docker-compose.history-deploy.yml` với lifespan off để không chạy DDL/seed startup cũ; không cần sửa giao diện hoặc công thức báo cáo. API đọc dữ liệu mới trực tiếp trên `milano_coffee`; không chuyển kết nối sang clone.

**Giao diện/API thật PASS:** danh sách 306 đơn mua và tổng giá trị 3.292.625.000 VND; chi tiết đơn có mã B2PO và ghi chú MO_PHONG; danh sách 306 phiếu nhận/417 chi tiết, ghi chú B2PN; lượng nhỏ nhất 2 kg; tồn cả sáu nguyên liệu khớp bảng trên; phiếu xuất mẫu giữ 5 kg Robusta và 0,88 kg Arabica; màn hình điểm NCC khớp 99,24 / 100,00 / 98,84 / 99,04. Dashboard mua hàng và API nhu cầu của lần dự báo mới khớp tồn sau thay. Trình duyệt có 21 phản hồi API thành công, 0 request ghi và 0 lỗi JavaScript. Toàn bộ 40 bảng không đổi sau bài thử chỉ đọc.

CLI độc lập đã chạy lại trên DB thật, trả `NOOP_VERIFIED`, `replacement_performed=false`; không thực hiện lại thay thế hoặc cộng/trừ kho. Schema sau mở ứng dụng không đổi so với trước thay; 64 FK đều validate, phiếu xuất thông thường vẫn bắt buộc KHSX. Backend, frontend và PostgreSQL đều đang chạy.

Thư mục bằng chứng: `backend/reports/purchase_batch_live_20261123_151234/`:

- `preflight.json`, `drift.json`, `before.jsonl`, `schema_before.sql`, `backup_restored.jsonl`: dữ liệu phát sinh, baseline, schema, backup.
- `rollback_trial_result.json`, `trial_worker_stdout.jsonl`, `authorization.json`: dry run với dữ liệu mới và hash code đã kiểm thử.
- `live_result.json`, `live_worker_stdout.jsonl`, `daily_reconciliation.csv`: kiểm tra trước commit và hậu kiểm sau commit, bảng bảo toàn, KPI/báo cáo phụ thuộc.
- `live_retry_result.json`, `live_retry_worker_stdout.jsonl`: CLI chạy lại không ghi dữ liệu.
- `http_responses.json`, `browser_result.json`, `http_unchanged.json`, `final_verification.json`, `final_fingerprints.jsonl`, `schema_after.sql`: đối chiếu cuối, schema, các bản ghi dự báo được bảo toàn và API/UI thật. Các ảnh `ui_W7_orders.png`, `ui_W7_order_detail.png`, `ui_W7_receipts.png`, `ui_W7_receipt_detail.png`, `ui_W7_inventory.png`, `ui_W7_preserved_issue.png`, `ui_W7_supplier_scores.png` ghi lại giao diện thực tế.
- [restore-instructions.md](../backend/reports/purchase_batch_live_20261123_151234/restore-instructions.md): lệnh khôi phục cụ thể.

Nếu cần khôi phục sau commit: dừng luồng ghi, restore backup mới vào DB khác, đối chiếu fingerprint/schema và dữ liệu phát sinh rồi quyết định chuyển kết nối. Không restore đè tự động, không xóa riêng phiếu nhận, không nhập lại bán hàng/KHSX hoặc reset sequence. Backup đã được chứng minh khôi phục được.
