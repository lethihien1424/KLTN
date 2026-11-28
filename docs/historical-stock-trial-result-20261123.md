# Kết quả nạp thử lịch sử kho mô phỏng — 23/11/2026

Báo cáo này ghi mốc thử trước triển khai. Sau khi người dùng cho phép, đã nạp vào DB dự án; xem [kết quả triển khai thật](historical-stock-live-result-20261123.md).

Đã nạp toàn bộ Excel trên DB tạm `milano_history_trial_20261123_131927`. **Chưa áp dụng migration hoặc nạp DB thật `milano_coffee`.** Fingerprint nội dung của cả 38 bảng DB thật trước/sau giống nhau. Giữ nguyên 5.105 dòng bán hàng và 6 KHSX chờ trên cả nguồn và clone; không tạo 5.099 KHSX. Không xử lý lỗi chuyển đơn chờ thành đã giao.

## Thiết kế và code/schema

Thiết kế đã được trình bày trước khi áp dụng migration trên clone: [historical-stock-import-design.md](historical-stock-import-design.md). Bản thiết kế và SQL tại thời điểm áp dụng cũng được lưu trong thư mục bằng chứng.

So sánh ba phương án: nới FK của phiếu thường làm đổi hợp đồng nghiệp vụ; chỉ ghi movement thiếu cấu trúc phiếu; chọn **hai bảng phiếu lịch sử riêng** để giữ nguyên luồng thường và tận dụng bảng kho/nhận hàng hiện có.

- `database/migrations/20261122_historical_stock_issues.sql`: thêm `phieu_xuat_lich_su` và `chi_tiet_phieu_xuat_lich_su`, index ngày và một dòng version. Đầu phiếu lưu bộ dữ liệu, SHA256, mã lô, FK bán hàng, ngày/giờ nghiệp vụ, người/thời điểm nạp. Mã đơn đọc qua FK bán hàng. Unique bộ dữ liệu–mã lô và bộ dữ liệu–dòng bán hàng; chi tiết có PK phiếu–nguyên liệu, số lượng dương và FK unique tới movement. Không ALTER bảng phiếu thường/KHSX; `phieu_xuat_nguyen_lieu.ma_ke_hoach` vẫn NOT NULL và FK bắt buộc.
- `backend/src/services/historical_stock_import.py`: kiểm tra hash và nguồn, nạp theo ngày, tồn đầu kỳ qua accounting, đơn mua/duyệt/nhận qua service, xuất thực tế và snapshot cuối ngày; kiểm tra đầy đủ trước commit. Chỉ nhận DB tên `milano_history_trial_*`, bắt buộc outer transaction và Session `create_savepoint` vì service đơn mua có commit nội bộ.
- `backend/scripts/run_historical_stock_trial.py`, `historical_stock_trial_worker.py`: backup mới, clone mới, so fingerprint, migration tường minh, thử rollback, nạp đủ và chạy lại. Worker chạy bằng container riêng với entrypoint Python; không khởi động ứng dụng hoặc startup migration.
- `backend/scripts/verify_historical_stock_trial_integrity.py`: chạy lại bằng code cuối cùng, từ chối Session không bảo đảm atomic, từ chối dữ liệu bị sửa, kiểm tra âm/trùng/liên kết và xuất CSV 4.146 dòng.
- `backend/src/services/historical_issue_reader.py`, GET `/api/ton-kho-nguyen-lieu/phieu-xuat-lich-su` trong `ton_kho_routes.py`: đọc phiếu lịch sử, tìm kiếm tham số hóa, phân trang 1–100 dòng, yêu cầu quyền Xem kho. Trước migration trả rỗng với `schema_ready=false`.
- `frontend/src/pages/ton-kho/HistoricalIssuesDrawer.tsx`, `TonKhoNguyenLieuPage.tsx`: nút và drawer chỉ xem mã lô/mã đơn, chi tiết xuất và tồn trước/sau. Lịch sử nhận và tồn kho dùng màn hình có sẵn.
- `backend/scripts/verify_historical_stock_trial_http.py`: máy chủ ASGI tạm dùng DB clone ở chế độ READ ONLY, không chạy lifespan ứng dụng; kiểm tra route và phát lại phản hồi API thật của clone trong trình duyệt. Chặn toàn bộ request ghi và các API chưa được capture.

Không sửa `.env`, trạng thái bán hàng/KHSX hay các thay đổi bán hàng đã có sẵn trong workspace trong công việc này. Không có migration tự động khi startup.

## Một đường cộng kho và chống trùng

Chỉ `DonMuaService.receive()` cộng NHAP và tạo movement liên kết dòng nhận; không import thêm `LICH_SU` và không cộng tay từ sheet `SoKho`. Nguồn phiếu nhận theo hợp đồng service là `THUC_TE`, ghi chú đánh dấu `MO_PHONG`; đây vẫn là dữ liệu mô phỏng, không chứng từ thực ngoài đời. Service tự tính lại ba trường KPI NCC (điểm điều kiện thương mại, tỷ lệ đúng hạn, tỷ lệ giao đủ); các trường danh mục NCC khác được đối chiếu giữ nguyên.

Không tạo GIU/HUY_GIU, reservation hoặc KIEM_KE bù. Snapshot chuyển tiếp tồn ngày trước rồi cập nhật trong ngày, không sinh giao dịch vật lý để tạo snapshot. Dùng thực xuất trong Excel, không trừ lượng giữ làm tròn lên.

Request nhận hàng và mã phiếu/lô/movement xuất xác định theo UUID từ bộ dữ liệu + mã ngoài. Metadata đơn mua unique lưu SIMPO; PK snapshot là nguyên liệu–ngày. Advisory lock khóa toàn bộ lượt nạp. Tất cả nằm trong một outer transaction. Lần chạy lại phải đối chiếu đủ dữ liệu rồi trả `NOOP_VERIFIED`; dữ liệu khác bị từ chối, không cộng/trừ tiếp.

## Tổng bản ghi

| Bảng/nhóm | Số dòng mới trên clone |
|---|---:|
| Đơn mua | 2.445 |
| Chi tiết đơn mua | 2.835 |
| Phiếu nhận | 2.445 |
| Chi tiết phiếu nhận | 2.835 |
| Phiếu xuất lịch sử | 5.099 |
| Chi tiết phiếu xuất lịch sử | 9.654 |
| Biến động kho | 12.495 |
| Snapshot tồn kho | 4.146 |
| **Tổng dòng nghiệp vụ** | **41.954** |
| Metadata ánh xạ mã đơn mua | 2.445 |
| **Tổng dữ liệu nạp, gồm metadata** | **44.399** |

Migration thêm riêng 1 dòng `schema_migrations`: tổng mới gồm version là 44.400. Sáu tồn đầu kỳ đã nằm trong 12.495 movement và 4.146 snapshot, không tính thêm. Movement gồm 6 TON_DAU_KY + 2.835 NHAP + 9.654 XUAT. Excel có 26.575 sự kiện gồm giữ/giải phóng; chỉ nạp phần vật lý cần thiết. Số bán hàng/KHSX thêm mới: 0/0.

## Đối chiếu toàn kỳ, kg

| Nguyên liệu | Đầu kỳ | Nhập | Xuất | Cuối kỳ |
|---|---:|---:|---:|---:|
| NL0001 Robusta | 35,01 | 15.010,58 | 14.925,58 | 120,01 |
| NL0002 Excelsa | 15,01 | 3.722,44 | 3.722,44 | 15,01 |
| NL0003 Arabica | 40,01 | 14.447,84 | 14.447,84 | 40,01 |
| NL0004 Bơ động vật | 1,01 | 145,96 | 145,96 | 1,01 |
| NL0005 Bột sữa | 1,01 | 218,40 | 218,40 | 1,01 |
| NL0006 Muối | 1,01 | 73,07 | 73,07 | 1,01 |
| **Tổng** | **93,06** | **33.618,29** | **33.533,29** | **178,06** |

Mỗi dòng và từng ngày đều thỏa đầu + nhập − xuất = cuối. Book cuối bằng 0. Đối chiếu chi tiết: [daily_reconciliation.csv](../backend/reports/historical_stock_trial_20261123_131927/daily_reconciliation.csv), đủ 6 nguyên liệu × 691 ngày, 01/01/2025–22/11/2026, sai lệch bằng 0.

## Kiểm thử và bằng chứng

Thư mục: `backend/reports/historical_stock_trial_20261123_131927/`.

- `trial_result.json`: nạp toàn bộ PASS, 12.495 sự kiện vật lý khớp thời gian/thứ tự/số dư với Excel; 4.146 snapshot khớp; 0 vi phạm ngưỡng, 0 giữ mồ côi, 0 điều chỉnh. Kiểm tra đơn mua/ngày/giá/lượng nhận và liên kết receipt–NHAP, phiếu lịch sử–XUAT đều PASS.
- Chạy lại `NOOP_VERIFIED`, fingerprint mọi bảng clone không đổi. Tiêm lỗi sau khi service nội bộ đã commit: outer rollback khôi phục fingerprint dữ liệu. PostgreSQL sequence có thể tăng sau rollback, không reset ID.
- NOT NULL/FK phiếu thường được kiểm tra bằng INSERT sai: SQLSTATE 23502/23503. Phiếu lịch sử tham chiếu bán hàng không tồn tại bị FK từ chối, SQLSTATE 23503.
- `integrity_result.json`: code cuối cùng kiểm tra lại PASS; từ chối transaction không an toàn và bản nạp bị sửa SHA; 0 âm kho, 0 trùng request/lô/movement nhận; 0 movement nhập/xuất thiếu liên kết phiếu; CSV 4.146 dòng.
- `source_before.jsonl`, `source_after.jsonl`, `source_verification.json`, `integrity_source_unchanged.json`: toàn bộ 38 bảng DB thật không đổi; chưa migrate/nạp thật.
- Frontend `npm run build`: PASS (TypeScript + Vite), còn cảnh báo bundle/directive có sẵn.
- `http_clone_responses.json`, `browser_clone_verification.json`, `http_browser_source_unchanged.json`: HTTP và trình duyệt PASS. API thực chạy với dependency DB clone READ ONLY, chọn tài khoản hiện có đủ quyền, không sửa quyền. Kiểm tra 6 tồn mới nhất, 2.445 phiếu nhận, 5.099 phiếu xuất, tìm mã đơn, phân trang, giới hạn tham số 422 và thiếu token 401. Trình duyệt phát lại phản hồi clone, không có request ghi; ảnh `ui_clone_inventory.png`, `ui_clone_historical_issues.png`, `ui_clone_issue_sample.png`, `ui_clone_receipt_history.png`.
- Image thiếu thư viện TestClient nên bài HTTP cuối dùng uvicorn + HTTP chuẩn trong container tạm. Lần đầu chọn user thiếu quyền đã trả 403 đúng; bài cuối chọn user đủ quyền từ dữ liệu phân quyền hiện có. Các lỗi thử trung gian lưu tại `http_error.log`; kết quả cuối ở các file PASS nêu trên.

## Backup và rollback

Backup trước thử: `milano_coffee_before_historical_trial.dump` trong cùng thư mục bằng chứng, SHA256 `602b7ea660edfea2e579d296423c38478d855316cff9b521b119cdb3505e0296`. Restore clone được đối chiếu trùng nguồn trước migration.

DB thật không có thay đổi cần rollback. Giữ clone để xem/đối chiếu. Muốn quay về trước thử nghiệm, restore backup vào DB tạm mới, kiểm tra fingerprint rồi dùng DB tạm đó; không xóa bán hàng/KHSX và không reset sequence để hoàn tác. Migration SQL có BEGIN/COMMIT; nạp dữ liệu atomic, lỗi trước commit rollback toàn bộ.

Nếu sau này được phép nạp thật, cần backup mới và kế hoạch khôi phục đầy đủ. Ưu tiên restore vào DB khác để xác minh trước khi quyết định đổi kết nối; không tự phục hồi đè lên DB đang dùng. Không chạy DROP schema trong công cụ nạp. CLI hiện không cung cấp nhánh nạp DB thật.

## Chạy lại kiểm thử

```powershell
python backend/scripts/run_historical_stock_trial.py
python backend/scripts/verify_historical_stock_trial_integrity.py backend/reports/historical_stock_trial_<timestamp>
python backend/scripts/verify_historical_stock_trial_http.py backend/reports/historical_stock_trial_<timestamp>
```

Yêu cầu PostgreSQL container đang chạy và image backend hiện có; runner không khởi động backend hay thay đổi kết nối DB ứng dụng. Mỗi lượt đầy đủ tạo clone/backup mới, giữ các báo cáo cũ.
