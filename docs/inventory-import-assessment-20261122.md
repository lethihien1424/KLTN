# Kiểm tra trước khi nạp lịch sử kho mô phỏng — 22/11/2026

**Chưa nạp DB dự án. Cần thay đổi schema và bổ sung luồng nạp lịch sử trước khi thử nạp toàn bộ.** Không sửa schema, API hoặc logic nghiệp vụ trong bước này. Đã sao lưu DB hiện tại, khôi phục và thử các service hiện có trên DB tạm. Đây là thử nghiệm đại diện, không phải kết quả nạp đủ 5.099 lô.

## Nguồn và bảo toàn

- DB backend thực sự kết nối: PostgreSQL `milano_coffee`, cluster `7690187069159739426`.
- Excel được kiểm tra: `backend/reports/inventory_preview_20261122_215037/MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx`.
- SHA256 Excel: `507f61230f74f7f336df982693e30c89ff56aead1b0021d51dcb0320a5bb3dc5`.
- Toàn bộ lịch sử kho trong Excel là **mô phỏng**. Không mở hoặc sử dụng file bán hàng 23–30/11/2026.
- Đối chiếu fingerprint nội dung **cả 38 bảng** trước/sau: DB dự án không thay đổi. Vẫn 5.105 đơn bán hàng và 6 KHSX chờ; không xóa hoặc import lại bán hàng.

## Hai câu hỏi nghiệp vụ

| Điểm kiểm tra | Kết quả thực tế | Kết luận |
|---|---|---|
| Làm tròn giữ | `StockProductionService.reserve()` tính BOM rồi `ROUND_UP` đến 0,01 theo đơn vị kho. | Excel dùng đúng quy tắc giữ. |
| Làm tròn thực xuất | `IssueRequest` cho số không âm, tối đa hai chữ số lẻ. `issue()` kiểm tra lượng xuất không vượt phần còn giữ, tồn thực tế và số book. Không tự làm tròn lượng giữ thành lượng xuất. | `ROUND_HALF_UP` đến 0,01 là giả định đo lường của mô phỏng, được service chấp nhận. |
| Giải phóng giữ dư | `cancel()` trừ `so_luong_book` bằng giữ trừ đã xuất; chỉ ghi `HUY_GIU` khi còn dư, lượng biến động vật lý bằng 0. | Hỗ trợ đúng về lượng; đánh dấu reservation `da_huy='Y'`, không phải trạng thái hoàn thành sản xuất. |
| Chống xuất lại | Cùng `request_id` và payload trả kết quả cũ; sau hủy giữ, mã yêu cầu mới bị từ chối 409. Giữ lại cùng KHSX cũng bị từ chối 409. | Có bảo vệ thao tác trùng, nhưng không thay thế trạng thái hoàn thành của lô. |
| Ghi 5.099 lô đã hoàn thành | CHECK `ke_hoach_san_xuat_trang_thai_san_xuat_check` chỉ cho `CHO_SAN_XUAT`. Thử `DA_SAN_XUAT` bị PostgreSQL từ chối, SQLSTATE `23514`. Sau xuất/hủy, plan vẫn `CHO_SAN_XUAT`. | **Chặn nạp.** Không tạo 5.099 kế hoạch chờ giả để lách ràng buộc. |
| Ngày nghiệp vụ giữ/xuất/hủy | Các lệnh production gọi `accounting.record()` mà không truyền `recorded`, nên dùng ngày chạy. | **Chặn nạp lịch sử.** Lô 01/01/2025 đã thử bị ghi ngày 22/11/2026. |
| Snapshot | Nhận/xuất sửa tồn mới nhất. Sau thử nhập và xuất vẫn chỉ có 6 snapshot ngày 01/01/2025. | Không tự sinh 4.146 bản ghi đối chiếu ngày; cần quy tắc nạp snapshot lịch sử. |

Ví dụ thực tế trên bản sao: lô `SIMSX000002`, đơn `MP50000000002`, ngày mô phỏng 01/01/2025. NL0001 giữ 5,00 kg, xuất 5,00 kg. NL0003 giữ 0,89 kg, xuất 0,88 kg, giải phóng 0,01 kg. Sau giải phóng số book của cả hai bằng 0; tồn vật lý không bị trừ thêm 0,01 kg. Gọi lại phiếu xuất cùng mã không phát sinh giao dịch mới.

Nguồn code: `backend/src/services/stock_production_service.py`, `stock_accounting_service.py`, `delivery_service.py`, `stock_detail_service.py`; schema quantity tại `backend/src/schemas/ton_kho_schema.py`. Ràng buộc nêu trên được lấy trực tiếp từ PostgreSQL trong `clone_probe.json`, không suy ra từ model ORM.

## Tương thích template

| Dữ liệu | Template thực tế | Kết quả |
|---|---|---|
| Workbook mô phỏng 20 sheet | Dòng 1 cảnh báo, dòng 3 tiêu đề riêng. | Không nhập trực tiếp; thử service tồn kho trả 422 “Thiếu sheet TonKho trong template”. |
| Tồn đầu kỳ | Sheet `TonKho`, đúng 7 cột tiếng Việt từ `StockExcelService.COLUMNS`. | Đã xuất file riêng 6 dòng, thử import thành công trên clone. Chỉ là file xem trước; chưa nhập DB dự án. |
| Đơn mua | Sheet `DonMua`, 8 cột của `PurchaseExcelService.COLUMNS`. | Không có ngày đặt lịch sử; service luôn dùng hôm nay làm ngày đặt. File đợt đầu nhận 01/01/2025 bị từ chối vì ngày dự kiến trước ngày đặt. Không dùng template này để nạp lịch mua 2024–2026. |
| Nhận hàng quá khứ | Sheet `LichSuGiaoHang`, 16 cột khi có giá. | Service chấp nhận dữ liệu mẫu nhưng chỉ ghi `nguon='LICH_SU'`, **không cộng kho, không ghi NHAP**. |
| Nhận kho theo đơn mua | `DonMuaService.create/approve/receive` với ngày đặt/nhận được truyền cụ thể. | Hỗ trợ ngày quá khứ ở tầng service; tạo `THUC_TE`, dòng nhận liên kết movement, cộng kho một lần. Cần chương trình điều phối lịch sử, không phải import Excel đơn mua hiện tại. |
| Lô hoàn thành, giữ/xuất/hủy, snapshot | Chưa có template nhập bao trùm toàn bộ các đối tượng này. | Cần hợp đồng nạp riêng sau khi duyệt thay đổi bên dưới. |

File tồn đầu kỳ: `backend/reports/inventory_import_assessment_20261122_221907/TonDauKy_template_preview_ONLY.xlsx`. Sheet `TonKho`, cột: Mã nguyên liệu; Tồn thực tế; Mức tồn an toàn; Mức tồn tối đa; Ngày kiểm kê; Lý do; Ghi chú. Không phát hành file đơn mua giả tương thích để tránh mất ngày đặt lịch sử. Không nhập riêng file đầu kỳ khi chưa duyệt toàn bộ quy trình.

## Sao lưu, khôi phục và thử nghiệm

- Backup mới: `backend/reports/inventory_import_assessment_20261122_221907/milano_coffee_before_inventory_probe.dump`, PostgreSQL custom format, 187.661 byte.
- SHA256: `a5c64ef4a1a55ca91bd07e10405f1a607f471b05fbd09a1583f9ab9315261351`.
- Đã khôi phục vào DB mới `milano_inventory_probe_20261122_221907`; đủ 38 bảng và fingerprint nội dung trùng DB nguồn, sau khi chuẩn hóa múi giờ phiên kiểm tra về UTC.
- Thử nghiệm: 6 tồn đầu kỳ; 1 đơn mua và 1 lần nhận `THUC_TE`; 1 lần import `LICH_SU` cùng dữ liệu mẫu để chứng minh sự khác biệt; 1 lô sản xuất có giữ dư; thử gửi trùng, hủy giữ và thử trạng thái hoàn thành.
- Lần nhận thực tế cộng NL0001 đúng 25,16 kg, có một NHAP và liên kết dòng nhận; gửi lại cùng mã nhận không cộng thêm.
- Import `LICH_SU` không làm đổi tồn và không thêm NHAP. Trong bài thử có cả hai nguồn để so sánh hành vi, **không phải phương án nạp hai lần cùng lịch sử**; không được làm như vậy trên DB dự án vì sẽ nhân đôi lịch sử nhận/KPI NCC.
- Tổng 12 movement trong bài thử: 6 TON_DAU_KY, 1 NHAP, 2 GIU, 2 XUAT, 1 HUY_GIU. Một phiếu xuất, hai reservation. Không có điều chỉnh kho.
- Các service có commit được chạy trong savepoint nằm trong outer transaction trên clone; kết thúc rollback toàn bộ bản ghi thử. Clone sau thử trở lại nội dung ban đầu; sequence của **clone** có thể tăng vì PostgreSQL không rollback `nextval`, không reset ID.
- Bản sao lần đầu `milano_inventory_probe_20261122_221711` và backup tương ứng được giữ lại. Lần đầu chỉ dừng ở đối chiếu fingerprint do múi giờ source/clone khác nhau; chưa chạy nghiệp vụ. Lần chính thức chuẩn hóa UTC cho phép kiểm tra.

Đối chiếu cuối **bài thử đại diện**, kg; không phải tồn cuối toàn bộ ngày 22/11/2026:

| Nguyên liệu | Đầu bài thử | Nhập | Xuất | Cuối bài thử | Book cuối |
|---|---:|---:|---:|---:|---:|
| NL0001 Robusta | 35,01 | 25,16 | 5,00 | 55,17 | 0 |
| NL0002 Excelsa | 15,01 | 0 | 0 | 15,01 | 0 |
| NL0003 Arabica | 40,01 | 0 | 0,88 | 39,13 | 0 |
| NL0004 Bơ | 1,01 | 0 | 0 | 1,01 | 0 |
| NL0005 Bột sữa | 1,01 | 0 | 0 | 1,01 | 0 |
| NL0006 Muối | 1,01 | 0 | 0 | 1,01 | 0 |

Cả 6 dòng đều thỏa đầu + nhập − xuất = cuối. Bài thử chỉ nhập một đợt Robusta để kiểm tra cơ chế, không tái hiện đầy đủ lịch nhập của Excel; Arabica 39,13 thấp hơn ngưỡng 40 trong bài thử này. Không dùng kết quả mẫu để kết luận toàn bộ lịch sử đạt ngưỡng.

Đối chiếu toàn bộ Excel trước đó đã PASS: 26.575 sự kiện, 2.835 dòng nhận, 5.099 lô, 4.146 dòng ngày, 0 vi phạm ngưỡng; đó là kiểm tra **file mô phỏng**, chưa phải hậu kiểm nạp DB. Chưa có kết quả đối chiếu DB cho tồn cuối 178,06 kg hoặc tổng xuất 33.533,29 kg vì chưa nạp toàn bộ.

## Thay đổi cần được duyệt trước khi triển khai

1. **Migration trạng thái KHSX:** thay CHECK chỉ cho `CHO_SAN_XUAT` bằng tập gồm `CHO_SAN_XUAT` và `DA_SAN_XUAT` (giữ default hiện tại). Không đổi 6 kế hoạch đang chờ. Trạng thái hoàn thành phải được các service/UI nhận diện; không dùng cờ hủy giữ làm thay thế. Với 5.099 lô lịch sử, hoàn thành chỉ được ghi sau khi xuất đúng lượng, giữ dư đã giải phóng và đối chiếu đạt. Giao dịch/giữ mới đối với lô hoàn thành phải bị chặn; gửi lại đúng mã đã có chỉ trả kết quả cũ.
2. **Luồng nạp ngày nghiệp vụ riêng:** chương trình nạp lịch sử có kiểm tra quyền, ngày trong khoảng dữ liệu, thứ tự sự kiện, khóa chống trùng; truyền ngày nghiệp vụ cho GIU/XUAT/HUY_GIU. Không sửa ngày hệ thống, không tắt validation của API thường. Cần thống nhất cách giữ giờ mô phỏng của sự kiện trong `thoi_gian` hiện có và phân biệt với thời điểm chạy import/audit. Chỉ có `ngay_kiem_ke` và timestamp mặc định sẽ không bảo toàn thứ tự nhiều sự kiện cùng ngày; `now()` của PostgreSQL giống nhau trong một transaction.
3. **Snapshot ngày:** tạo/chuyển tiếp đúng 6 bản ghi mỗi ngày rồi cập nhật theo sự kiện của ngày, kiểm tra số dư cuối ngày và ngưỡng theo ngày hiệu lực. Không tạo KIEM_KE/điều chỉnh vật lý để bù số liệu hoặc để sinh snapshot. Xem xét khả năng dùng các cột hiện có; chưa đề xuất thêm bảng/cột khi chưa cần.
4. **Một đường cộng kho duy nhất:** ưu tiên tạo đơn mua đúng ngày lịch sử và nhận qua service `THUC_TE` đúng một lần, ghi chú rõ `MO_PHONG`, để mỗi chi tiết nhận có một movement NHAP. Không nhập thêm bản sao `LICH_SU` của cùng phiếu, không cộng tay sau `receive()`. Nếu chọn LICH_SU thì cần thiết kế liên kết kho riêng trước; hiện chưa có luồng đó.
5. **Đóng gói file/hợp đồng import:** ánh xạ ID ngoài SIMPO/SIMPN/SIMSX sang ID thực, giữ giá/lead/nguồn giả định, request ID ổn định và kiểm tra nguồn trước/sau. Giữ nguyên dữ liệu của 5.105 đơn bán hàng, không tự cập nhật `ma_ke_hoach_nguon`; liên hệ lô lịch sử bằng mã đơn + mã sản phẩm đã có. Không đụng 6 KHSX chờ, không giữ hoặc xuất nhu cầu của chúng. Nếu sau này cần sửa liên kết trên dòng bán hàng phải nêu riêng để duyệt.

Chưa thực hiện các thay đổi trên. Sau khi được duyệt: triển khai thay đổi có giới hạn, thử nạp **toàn bộ** vào clone mới, đối chiếu receipt ↔ NHAP, phiếu xuất ↔ XUAT, giữ/giải phóng, 4.146 snapshot, tồn cuối từng nguyên liệu và fingerprint phạm vi giữ lại. Chỉ khi tất cả đạt mới xét nạp DB dự án theo phép của người dùng.

## Bằng chứng và công cụ

Trong `backend/reports/inventory_import_assessment_20261122_221907/`:

- `source_before.jsonl`, `source_after.jsonl`: số dòng và fingerprint 38 bảng.
- `clone_before.jsonl`, `clone_after.jsonl`: khôi phục trùng nguồn, rollback dữ liệu thử.
- `clone_probe.json`: từng kiểm tra service, lỗi CHECK, lỗi template, movement, snapshot và đối chiếu mẫu.
- `verification.json`: SHA256 backup/file, danh tính DB, các kiểm tra bảo toàn.
- `ui_verification.json`, `ui_run.log`, `ui_database_unchanged.json`: kiểm tra trình duyệt PASS; hai API lịch sử nhập và tồn kho trả HTTP 200, mỗi API 0 dòng; không có yêu cầu ghi, số dòng/fingerprint danh mục không đổi. Hai ảnh `ui_receipt_history.png`, `ui_inventory.png` ghi lại giao diện hiện tại. Không có dữ liệu kho mới trên giao diện vì chưa nạp DB thật.

Script đã tạo: `backend/scripts/assess_inventory_import.py`, `inventory_import_clone_probe.py`, `verify_inventory_assessment_ui.py`. Đây là công cụ backup/thử clone/đọc UI; không chứa nhánh nạp DB thật. Mỗi lần chạy assessment tạo backup và database tạm mới, không xóa database cũ.
