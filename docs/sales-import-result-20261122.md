# Kết quả import bán hàng ngày 22/11/2026

Đã import thành công đủ **5105 dòng / 5105 đơn** vào `milano_coffee`, qua `ImportController.import_file` → `ImportService.import_file`, gồm kiểm tra quyền hiện có, template, làm sạch, validation, service lưu và transaction/nhật ký của dự án. Không chạy lại cleanup, không bỏ dòng, không tắt toàn bộ validation.

## Sao lưu và sửa file đúng phạm vi

Nguồn duy nhất được import: `backend/data/DonHang_Milano_Nen5000_DieuChinhMuaVu_01012025_22112026.xlsx`.

Đọc trực tiếp workbook gốc xác nhận cả 6 đơn thực sự là `DA_GIAO_HANG`. Trước khi sửa đã sao lưu nguyên file tại:

`backend/reports/sales_import_corrected_20261122_205858/DonHang_Milano_Nen5000_DieuChinhMuaVu_01012025_22112026.xlsx`.

Chỉ đổi 6 ô **E5099, E5102, E5103, E5104, E5105, E5106** sang `CHO_GIAO_HANG`. Mọi ô khác được đối chiếu nguyên vẹn; các phần khác của gói XLSX giữ nguyên nội dung byte sau giải nén. Ngày giao giữ nguyên và được hiểu là ngày giao dự kiến.

| Dòng Excel | Mã đơn | Ngày bán | Ngày giao dự kiến |
|---:|---|---|---|
| 5099 | MP50000005098 | 21/11/2026 | 24/11/2026 |
| 5102 | MP50000005101 | 21/11/2026 | 23/11/2026 |
| 5103 | MP50000005102 | 22/11/2026 | 23/11/2026 |
| 5104 | MP50000005103 | 22/11/2026 | 24/11/2026 |
| 5105 | MP50000005104 | 22/11/2026 | 24/11/2026 |
| 5106 | MP50000005105 | 22/11/2026 | 24/11/2026 |

SHA-256 gốc: `a179590dd3dbe272225e0060520b9c41f7bf51cb133e714b21ec2ec0112a8685`.

SHA-256 sau sửa: `88cd0f338fde5202350d70ce94ad396b0ab2907639a029e4fabc5e0f17438c5f`.

Manifest: `backend/reports/sales_import_corrected_20261122_205858/file_correction.json`.

## Code đã điều chỉnh

- Validation cho phép đơn chờ giao có ngày giao dự kiến, bao gồm tương lai; không tự chuyển trạng thái. Đơn đã giao vẫn không được có ngày bán/ngày giao thực tế tương lai. Cả hai trạng thái đều không cho ngày giao trước ngày bán. Các kiểm tra số lượng, giá, giảm giá, khuyến mãi giữ nguyên.
- Form bán hàng hiển thị ngày dự kiến cho đơn chờ giao, ngày thực tế cho đơn đã giao; giữ ngày dự kiến khi mở/chỉnh đơn chờ giao.
- Lần thử import đầu phát hiện lệch ORM/schema đã có sẵn: bảng KHSX thực tế có `ngay_don_hang`, không có `ngay_ban` hoặc `gia_goc`. Đã rollback và xác minh còn 0 dòng bán hàng/KHSX. Sửa thuộc tính ORM `ngay_ban` ánh xạ vào cột thật `ngay_don_hang`, bỏ ánh xạ cột giá không tồn tại; giá vẫn được lưu trong dòng bán hàng. SELECT thực tế qua ORM được kiểm chứng trước khi thử lại. **Không ALTER schema/database.**

## Hậu kiểm thực tế

Trước import đã xác minh đúng DB/cluster dự án, 0 dòng bán hàng/KHSX và tạo backup:

`backend/reports/sales_import_corrected_20261122_205858/database_before_import.dump` cùng sidecar checksum `.dump.json`.

Kiểm tra trước commit buộc toàn bộ trường của cả 5105 dòng khớp nguồn đã kiểm định, đúng trạng thái và liên kết KHSX; sau commit đối chiếu lại từng dòng và tổng hợp.

| Trạng thái | Dòng | Đơn riêng biệt | Tổng số lượng | Giá trị đơn, VND |
|---|---:|---:|---:|---:|
| DA_GIAO_HANG | 5099 | 5099 | 115029 | 12885669000 |
| CHO_GIAO_HANG | 6 | 6 | 221 | 24523000 |
| Tổng | **5105** | **5105** | **115250** | **12910192000** |

Khoảng ngày bán tổng: **01/01/2025–22/11/2026**, khớp nguồn sau sửa. Tổng giá trị bao gồm đơn chờ giao, không phải toàn bộ là doanh thu đã thực hiện.

Lần import hoàn tất: **thành công 5105, thất bại 0, bỏ qua 0**. Lần thử lỗi ORM trước đó rollback, không có import một phần.

Luồng gốc tự tạo **6 KHSX `CHO_SAN_XUAT`** cho 6 đơn chờ giao. Không tự tạo kế hoạch khác hoặc xuất kho. Các bảng mua hàng, nhận hàng, biến động kho, snapshot tồn kho, giữ/xuất nguyên liệu vẫn 0 dòng; không tạo tồn đầu kỳ hoặc tồn giả lập. Các bảng dự báo/đề xuất/xác nhận cung ứng giữ rỗng.

18 bảng danh mục/tài khoản/phân quyền khớp fingerprint trước/sau. Các truy vấn hậu kiểm 59 FK đạt. Danh sách qua service trả đúng 5105 dòng.

## File đối chiếu

`backend/data/DonHang_Milano_Nen5000_DieuChinhMuaVu_23112026_30112026.xlsx`: 60 dòng chờ giao, 1900 sản phẩm, giá trị đơn 207517000 VND. Chỉ kiểm tra; **không import, không huấn luyện, không sửa file**.

SHA-256 giữ nguyên: `8ed4be9270c889fd32e55cdd98b07fdb64823271e21a9cb57cc21ff36d07ac21`.

## Kiểm thử và màn hình

- 8 kiểm thử backend về ngày dự kiến/thực tế, ngày trước ngày bán, đơn chờ quá hạn, giá và số lượng: PASS.
- Đối chiếu cột ORM và SELECT trực tiếp model bán hàng/KHSX trên DB: PASS.
- `npm run build` frontend (TypeScript + Vite): PASS; còn các cảnh báo bundle/module có sẵn.
- Đã build và khởi động lại riêng frontend; backend đang chạy với source cập nhật. Không tái tạo DB.
- Playwright/Edge trên `http://localhost:5173/#/nhap-ban-hang`: tổng 5105; lọc chờ giao 6; đã giao 5099; mở sửa đơn MP50000005098 vẫn giữ ngày dự kiến 24/11/2026. Mở rồi hủy, chặn request ghi và xác minh DB không đổi: PASS.
- Lần test trình duyệt đầu dùng origin 127.0.0.1 bị CORS; chuyển test sang localhost đúng cấu hình rồi PASS. Không nới CORS hoặc quyền.

Ảnh: `backend/reports/sales_import_corrected_20261122_205858/pending_orders.png`.

Các bằng chứng trong cùng thư mục: `import_result.json`, `status_totals.json`, `database_before.json`, `database_after.json`, `foreign_key_verification.json`, `browser_result.json`, `browser.log`, file Excel gốc và backup DB.

Ràng buộc legacy KHSX hiện chỉ cho `CHO_SAN_XUAT`; import này tạo đúng trạng thái đó. Nếu bước sau cần chuyển kế hoạch sang trạng thái khác, cần rà ràng buộc trong thay đổi riêng; bước này không sửa schema.
