# Đã triển khai lịch sử kho mô phỏng vào milano_coffee — 23/11/2026

Đã áp dụng migration và nạp đầy đủ bộ lịch sử đã thử thành công vào **DB dự án `milano_coffee`**, cluster `7690187069159739426`. **Toàn bộ lịch sử kho nạp trong lần này là dữ liệu mô phỏng**, không phải chứng từ thực ngoài đời. Nguồn nghiệp vụ: 01/01/2025–22/11/2026; giữ nguyên workbook, không tạo lại mô phỏng.

Giữ nguyên nội dung/fingerprint **5.105 dòng bán hàng và 6 KHSX `CHO_SAN_XUAT`**. Không import lại bán hàng, không tạo KHSX khác, không chạy bước xóa/reset, không xử lý lỗi chuyển đơn chờ thành đã giao. Tất cả bảng bảo toàn khác trong `live_result.json` cũng giữ nguyên. Service nhận hàng tính lại ba trường KPI NCC theo các phiếu mô phỏng, đúng như thử nghiệm; các trường danh mục NCC còn lại được so nguồn và không đổi.

## Trước triển khai và backup

- Cả 38 bảng nguồn khớp từng fingerprint với `historical_stock_trial_20261123_131927/source_before.jsonl`, không có thay đổi dữ liệu xung đột.
- So sánh toàn bộ `pg_dump --schema-only --no-owner --no-privileges` với clone thử nghiệm, loại đúng hai bảng lịch sử mới. Khớp sau khi bỏ token ngẫu nhiên `\restrict` và chuẩn hóa duy nhất hai cách ép kiểu tương đương `varchar[] → text[]` do pg_restore biểu diễn lại; giữ nguyên toàn bộ giá trị/thứ tự của các mảng CHECK. Không bỏ qua constraint hoặc thay giá trị hợp lệ.
- Migration có cùng nội dung SQL đã thử (chỉ chuẩn hóa LF/CRLF khi so văn bản), SHA256 file áp dụng `55dba0b65de1d1d9e7dc4e93945bac13b62f282d8a1eabe4b0ec896080143717`.
- Workbook duy nhất: `backend/reports/inventory_preview_20261122_215037/MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx`; SHA256 trước/sau `507f61230f74f7f336df982693e30c89ff56aead1b0021d51dcb0320a5bb3dc5`. Không dùng file bán hàng holdout.
- **Backup mới:** [milano_coffee_before_historical_load.dump](../backend/reports/historical_stock_live_20261123_134043/milano_coffee_before_historical_load.dump).
- SHA256 backup: `9905d37b6160e0fac16d8796aa3a9c4f92c869c3b8c671f589ab7d7e3fb7b971`.
- Đã restore thật vào `milano_history_backup_check_20261123_134043`: đủ 38 bảng khớp fingerprint và schema tương đương trước migration. Không chỉ kiểm tra định dạng backup.

## Thực thi

Áp dụng đúng `database/migrations/20261122_historical_stock_issues.sql`: thêm hai bảng đầu/chi tiết phiếu xuất lịch sử, FK/unique/index và một dòng version. Không sửa schema phiếu xuất thường hoặc CHECK trạng thái KHSX; phiếu xuất thường vẫn bắt buộc liên kết KHSX.

Dùng `HistoricalWorkbook.load()` đã kiểm thử, giữ nguyên thuật toán, thứ tự sự kiện, lượng nhập/xuất và snapshot. Thay đổi duy nhất để cho phép chạy thật ở service là tham số `confirmed_database`: mặc định vẫn chỉ DB trial; DB thật bắt buộc xác nhận đúng `milano_coffee` và cluster đã kiểm thử, không cho failure injection. Chốt transaction `create_savepoint` vẫn bắt buộc. Sau thay đổi chốt này đã chạy lại integrity test trên clone và PASS.

CLI mới `backend/scripts/deploy_historical_stock.py` gồm `prepare`/`apply`; worker `historical_stock_live_worker.py` dùng cùng loader. Kiểm tra lại baseline ngay trước migration và trong transaction nạp, khóa bảng để ngăn ghi đồng thời, chỉ commit sau khi đối chiếu đủ và xác nhận bảng bảo toàn không đổi. Code/SQL thực thi được lưu trong thư mục bằng chứng.

Chỉ `DonMuaService.receive()` cộng NHAP và tạo movement liên kết phiếu nhận. Không import thêm bản `LICH_SU`, không cộng tay từ SoKho. Nhận hàng giữ nguồn kỹ thuật `THUC_TE` theo hợp đồng service nhưng **mọi phiếu đều có ghi chú `MO_PHONG SIMPN...`**; không diễn giải nguồn kỹ thuật này thành chứng từ thực ngoài đời. Phiếu xuất lịch sử ghi rõ `MO_PHONG` và gắn mã lô/mã đơn bán hàng.

Không nạp GIU/HUY_GIU, reservation hoặc KIEM_KE bù. Snapshot chuyển tiếp theo ngày, không sinh nghiệp vụ để tạo snapshot. Chạy lại trên DB thật trong **transaction READ ONLY** trả `NOOP_VERIFIED`, fingerprint mọi bảng không đổi: không cộng/trừ lần hai.

## Số bản ghi thực tế

| Nhóm | Đầu phiếu/đơn | Chi tiết |
|---|---:|---:|
| Đơn mua | 2.445 | 2.835 |
| Phiếu nhận | 2.445 | 2.835 |
| Phiếu xuất lịch sử | 5.099 | 9.654 |

- 12.495 movement: 6 TON_DAU_KY, 2.835 NHAP, 9.654 XUAT.
- 4.146 snapshot = 6 nguyên liệu × 691 ngày.
- 2.445 dòng ánh xạ mã đơn mua Excel.
- Tổng dữ liệu mới **44.399 dòng**, gồm 41.954 dòng nghiệp vụ và 2.445 metadata. Thêm riêng một dòng `schema_migrations`: **44.400 dòng** nếu tính version.
- Không tính lại sáu tồn đầu kỳ vì đã nằm trong movement/snapshot. Số dòng bán hàng/KHSX thêm mới: **0/0**.

## Đối chiếu DB thật với Excel, kg

| Mã | Nguyên liệu | Đầu kỳ | Nhập | Xuất | Cuối 22/11/2026 |
|---|---|---:|---:|---:|---:|
| NL0001 | Robusta | 35,01 | 15.010,58 | 14.925,58 | 120,01 |
| NL0002 | Excelsa | 15,01 | 3.722,44 | 3.722,44 | 15,01 |
| NL0003 | Arabica | 40,01 | 14.447,84 | 14.447,84 | 40,01 |
| NL0004 | Bơ động vật | 1,01 | 145,96 | 145,96 | 1,01 |
| NL0005 | Bột sữa | 1,01 | 218,40 | 218,40 | 1,01 |
| NL0006 | Muối | 1,01 | 73,07 | 73,07 | 1,01 |
| **Tổng** | | **93,06** | **33.618,29** | **33.533,29** | **178,06** |

Đã đối chiếu trước commit và sau commit, không suy từ tổng 178,06. Mỗi nguyên liệu/ngày đều thỏa đầu + nhập − xuất = cuối. Từng movement khớp ngày/giờ, lượng và tồn trước/sau với nguồn. Ngưỡng an toàn/tối đa đúng ngày hiệu lực; **0 vi phạm ngưỡng, 0 tồn âm, book cuối 0**.

Chi tiết từng dòng: [daily_reconciliation.csv](../backend/reports/historical_stock_live_20261123_134043/daily_reconciliation.csv), đủ 4.146 dòng, sai lệch 0. `live_result.json` ghi đầy đủ số lượng/giá/ngày mua/nhận, mã chống trùng, chứng từ–movement và bảng bảo toàn.

## Triển khai ứng dụng

Đã build image `kltn-backend:latest` và `kltn-frontend:latest`, tạo lại riêng backend/frontend bằng:

```powershell
docker.exe compose -f docker-compose.yml -f docker-compose.history-deploy.yml up -d --no-deps backend frontend
```

Không tạo lại PostgreSQL, không chạm volume, không chạy seed/xóa. Override `docker-compose.history-deploy.yml` dùng `uvicorn src.main:app --lifespan off` để bỏ DDL/seed startup cũ vì schema đã được kiểm tra và migrate tường minh. Cấu hình kết nối vẫn là DB dự án, không chuyển sang clone. Backend health và frontend đều trả HTTP 200. Fingerprint 38 bảng sau khởi động ứng dụng giống ngay sau nạp.

Màn hình dùng API thật ở `http://localhost:8000`, frontend `http://localhost:5173`. Chương trình kiểm tra `verify_historical_stock_live.py` không phát lại phản hồi clone; chỉ GET, chặn request ghi trong trình duyệt và so fingerprint toàn bộ 40 bảng trước/sau bài thử.

**Kiểm thử thực tế PASS:** danh sách 2.445 phiếu nhận/2.835 chi tiết, chi tiết phiếu nhận với movement và ghi chú MO_PHONG, 5.099 phiếu xuất lịch sử, tìm mã đơn `MP50000000002` ra đúng `SIMSX000002` (Robusta 5,00 kg; Arabica 0,88 kg), chi tiết kho của cả sáu nguyên liệu và sáu KHSX chờ. Trình duyệt đọc API thật có 17 phản hồi thành công, 0 request ghi, 0 lỗi JavaScript; đã mở tồn kho, lịch sử nhập–xuất, danh sách/chi tiết phiếu xuất và danh sách/chi tiết phiếu nhận. Fingerprint đủ 40 bảng không đổi sau bài thử.

Kiểm tra schema sau triển khai: đúng 40 bảng; 64 FK đã validate, 0 FK chưa validate; FK KHSX và NOT NULL của phiếu xuất thường giữ nguyên; migration lịch sử có đúng một version. Schema không đổi so với ngay sau migration/nạp. Sáu ảnh giao diện thật được lưu; ảnh tồn kho xác nhận từng số dư như bảng đối chiếu.

## Bằng chứng và khôi phục

Tất cả tại `backend/reports/historical_stock_live_20261123_134043/`:

- `preflight.json`, `before.jsonl`, `schema_before.sql`, `schema_trial_without_history.sql`, `backup_restored.jsonl`: baseline/schema/backup đã kiểm tra.
- `migration_applied.sql`, `migration_output.log`, bản code loader/CLI/worker, `worker_stdout.jsonl`, `worker_stderr.log`: thực thi trên DB dự án.
- `live_result.json`, `after.jsonl`, `schema_after.sql`, `daily_reconciliation.csv`: kết quả đã commit và hậu kiểm.
- `build.log`, `built_images.json`, `deployment.log`: build và triển khai backend/frontend.
- `final_schema_checks.json`, `http_live_responses.json`, `browser_live_result.json`, `http_database_unchanged.json`, `before_http.jsonl`, `after_http.jsonl`: schema/API/trình duyệt thật và bằng chứng bài thử không đổi dữ liệu. `ui_live_inventory.png`, `ui_live_stock_movements.png`, `ui_live_historical_issues.png`, `ui_live_issue_sample.png`, `ui_live_receipt_history.png`, `ui_live_receipt_detail.png`: ảnh kiểm thử thực tế.
- [restore-instructions.md](../backend/reports/historical_stock_live_20261123_134043/restore-instructions.md): lệnh cụ thể dừng ứng dụng, kiểm checksum, tạo DB mới và restore backup; cách kiểm tra trước khi quyết định đổi kết nối.

Nếu có sự cố, dừng luồng ghi, restore backup vào DB mới, đối chiếu với baseline rồi quyết định chuyển kết nối. Giữ DB đang có để điều tra và xem xét dữ liệu phát sinh sau triển khai; không tự restore đè, DROP, xóa bán hàng/KHSX hoặc reset sequence. DB backup-check đã chứng minh backup có thể khôi phục.
