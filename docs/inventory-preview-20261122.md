# Bộ dữ liệu kho mô phỏng để xem trước — 22/11/2026

**Toàn bộ tồn đầu, đơn mua, nhận/nhập, lô sản xuất, giữ/xuất và sổ kho trong Excel là dữ liệu mô phỏng kiểm thử khóa luận. Chưa ghi database.** Không sửa schema, API, trạng thái KHSX hoặc dữ liệu bán hàng. Không đọc hoặc sử dụng file 23–30/11/2026.

File: [MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx](../backend/reports/inventory_preview_20261122_215037/MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx).

## Nguồn và lựa chọn lô

Snapshot READ ONLY của database `milano_coffee`: 5099 đơn đã giao, 115029 sản phẩm; 6 đơn chờ giao và 6 KHSX chờ; danh mục 7 sản phẩm, BOM và nhà cung cấp. Ngưỡng lấy từ `stock_configuration.json` đã lưu sau dọn. Snapshot, hash nguồn và code tính được lưu trong thư mục kết quả.

Giữ nguyên cả 7 BOM, gồm **Hazelnut = Arabica 100%**. Đây là giả định về phạm vi nguyên liệu kiểm thử, không khẳng định công thức đầy đủ ngoài phạm vi đó. Tất cả nguyên liệu sử dụng là kg. Hao hụt đã nằm trong phép chia cho hệ số thu hồi, không cộng hoặc xuất hao hụt lần nữa.

Code hiện không hỗ trợ trực tiếp một KHSX liên kết nhiều dòng đơn: kế hoạch có một mã đơn/sản phẩm, API giữ/xuất làm việc theo mã kế hoạch và DB có unique `ma_ke_hoach_nguon` trên bán hàng. Vì chưa sửa schema/API, chọn **một dòng đơn đã giao = một lô**, tổng **5099 lô**. Sheet `TongHop_Ngay_SP` tổng hợp thành **2527 nhóm ngày/sản phẩm** để xem, không giả vờ đó là lô gộp được code hỗ trợ.

## Giữ và thực xuất được tính riêng

Theo `QuyDoiBomService.calculate`, nguyên liệu i:

`Q × khối lượng thành phẩm kg / hệ số thu hồi × tỷ lệ phối trộn i`.

- Lượng giữ: **ROUND_UP 0.01 kg**, đúng `StockProductionService.reserve`.
- Lượng thực xuất mô phỏng: **ROUND_HALF_UP 0.01 kg**, là giả định số đo khi xuất. Code không tự quy định cách sinh số đo; chỉ chấp nhận số không âm, tối đa hai số lẻ và không vượt lượng còn giữ/tồn.
- Phần giữ dư = giữ − thực xuất, ghi `HUY_GIU` để giải phóng; không làm đổi tồn vật lý. Không mặc định xuất hết lượng giữ, không tạo điều chỉnh để bù chênh làm tròn.
- Lượng xuất là số đo mô phỏng theo độ phân giải 0.01 kg, có thể lệch lý thuyết tối đa 0.005 kg mỗi dòng nguyên liệu/lô. Sheet `DoiChieuLamTron` trình bày đầy đủ sai lệch; không gọi đó là hao hụt bổ sung.

Tính lại từ các lô:

| Chỉ tiêu | kg |
|---|---:|
| Nhu cầu lý thuyết | 33533.545346 |
| Tổng lượng giữ | 33577.55 |
| **Tổng thực xuất mô phỏng** | **33533.29** |
| Tổng giải phóng giữ dư | 44.26 |

33577.55 kg chỉ còn là **lượng giữ**, không dùng làm tổng tiêu hao. Trong bộ dữ liệu này không có dòng nguyên liệu thực xuất bằng 0; schema tính vẫn giữ đủ các thành phần.

## Quy tắc lịch mô phỏng

- Sản xuất trong ngày bán cho 5099 đơn đã giao. Nhận trong giờ 07, trước giữ/xuất từ 09:00; có thứ tự chi tiết cho từng lô. Ngày giao hàng không quyết định ngày tiêu hao.
- Tồn đầu 01/01/2025 = ngưỡng an toàn đầu kỳ + **0.01 kg** mỗi nguyên liệu. Phần 0.01 là đệm để khả dụng không thấp hơn an toàn khi lượng giữ làm tròn lên lớn hơn thực xuất.
- Ngưỡng mô phỏng: dùng mức sớm nhất đã lưu để áp dụng từ 01/01/2025. Robusta 35/220 đến 18/09/2026, 120/900 từ 19/09/2026; các nguyên liệu khác cố định theo dữ liệu lưu. **Đây không phải lịch sử cấu hình thực tế của 2025–2026.** Không tạo giá trị tối đa mới ngoài các mức đã lưu.
- Nhập trước mỗi ngày có sản xuất, lượng đủ cho thực xuất ngày đó và mức tồn mục tiêu cuối ngày. Trước ngày tăng ngưỡng Robusta, nhập bổ sung **85 kg ngày 18/09/2026** để tồn sau ngày đó đạt 120.01 kg; tối đa ngày 18 vẫn là 220 kg và không bị vượt.
- Giá và lead time cố định theo mapping hiện tại; lead theo ngày lịch, không MOQ/quy cách bao. Chọn NCC active đúng mapping, **luân phiên theo từng đợt/nguyên liệu**, danh sách sắp giá tăng rồi mã NCC. Khi có 2 NCC, chia gần 50/50 theo số đợt, không cam kết 50/50 theo khối lượng. Sheet `NCC_Gia_Lead` ghi phân bổ thực tế.
- Nhóm các dòng cùng NCC, ngày đặt và ngày nhận thành một đơn. Mỗi đơn nhận một đợt, đủ lượng, đạt chất lượng 100%, đúng hạn; đây là kịch bản nền, không suy KPI thực tế từ tỷ lệ khai báo.
- Ngày đặt = ngày nhận − lead của NCC. Có **26 đơn chuyển tiếp** đặt trước 01/01/2025; ngày đặt sớm nhất **25/12/2024**. Hàng đang về không cộng vào tồn đầu và chỉ tăng tồn khi nhận.
- Lịch có **2445 đơn mua/2445 phiếu nhận**, **2835 dòng nhận nguyên liệu**; đợt nhận cuối 21/11/2026. Ngày 22/11 có bảng đối chiếu và tồn cuối dù không có sản xuất đã hoàn thành ngày đó.
- Đây là lịch dựng ngược từ nhu cầu lịch sử đã biết để tạo bộ test cân đối; không được dùng làm bằng chứng thuật toán mua đã dự báo đúng tại ngày đặt. Không dùng holdout hoặc dữ liệu bên ngoài giai đoạn đã cho phép.

## Tổng nhập–xuất–tồn trong file

Đơn vị kg; không có điều chỉnh vật lý.

| Nguyên liệu | Đầu kỳ | Nhập chấp nhận | Thực xuất | Cuối 22/11 |
|---|---:|---:|---:|---:|
| NL0001 — Robusta | 35.01 | 15010.58 | 14925.58 | 120.01 |
| NL0002 — Excelsa | 15.01 | 3722.44 | 3722.44 | 15.01 |
| NL0003 — Arabica | 40.01 | 14447.84 | 14447.84 | 40.01 |
| NL0004 — Bơ động vật | 1.01 | 145.96 | 145.96 | 1.01 |
| NL0005 — Bột sữa | 1.01 | 218.40 | 218.40 | 1.01 |
| NL0006 — Muối | 1.01 | 73.07 | 73.07 | 1.01 |
| **Tổng** | **93.06** | **33618.29** | **33533.29** | **178.06** |

Từng nguyên liệu đều thỏa `đầu + nhập − xuất + 0 = cuối`; ví dụ Robusta `35.01 + 15010.58 − 14925.58 = 120.01`. Khi tổng hợp từ sổ có TON_DAU_KY, không cộng đầu kỳ lần thứ hai. GIU/HUY_GIU không đi vào tổng nhập/xuất vật lý.

## Ngưỡng và cách xử lý mâu thuẫn

Kiểm tra cả tồn vật lý và khả dụng tại **26575 sự kiện**, đồng thời đầu/cuối mỗi ngày:

| Kiểm tra | Số vi phạm |
|---|---:|
| Tồn vật lý âm / khả dụng âm / giữ âm hoặc vượt tồn | 0 |
| Tồn vượt mức tối đa có hiệu lực tại sự kiện | 0 |
| Tồn vật lý dưới an toàn | 0 |
| Tồn khả dụng dưới an toàn | 0 |
| Chênh cân đối từng nguyên liệu/ngày | 0 |
| Điều chỉnh vật lý để ép cân đối | 0 |

Mâu thuẫn trước đây của Arabica (đầu kỳ bao phủ 8 ngày + an toàn vượt 220 kg) được xử lý bằng **đầu kỳ 40.01 kg và hàng chuyển tiếp nhận theo từng ngày**, không giữ toàn bộ nhu cầu nhiều ngày trong kho từ đầu và không nâng tối đa 220 kg. Tồn Arabica cao nhất mô phỏng là 116.50 kg.

Robusta có mức an toàn thay đổi: số tồn thấp nhất toàn kỳ 35.01 kg phải so với an toàn 35 kg ở giai đoạn cũ, không so với 120 kg cuối kỳ. Khả dụng thấp nhất đúng 35 kg, không dưới ngưỡng thời điểm đó. Tất cả kiểm tra dùng đúng lịch ngưỡng, không dùng mức cuối kỳ cho cả kỳ.

## Sáu đơn chờ giao

Giữ nguyên trạng thái và KHSX DB hiện có; **không tạo lô SX, GIU hoặc XUAT cho 6 đơn** trong dữ liệu kho mô phỏng. Sheet `NhuCau6Cho` và `TongNhuCau6Cho` trình bày riêng:

| Nguyên liệu | Giữ dự kiến ROUND_UP kg | Số đo thực xuất giả định nếu SX sau này kg | Đã giữ/đã xuất lịch sử |
|---|---:|---:|---:|
| Robusta | 27.25 | 27.25 | 0 / 0 |
| Excelsa | 0.00 | 0.00 | 0 / 0 |
| Arabica | 36.10 | 36.06 | 0 / 0 |
| Bơ | 0.35 | 0.35 | 0 / 0 |
| Bột sữa | 0.52 | 0.52 | 0 / 0 |
| Muối | 0.18 | 0.17 | 0 / 0 |
| Tổng | **64.40** | **64.35** | **0 / 0** |

Nếu sau 22/11 quyết định giữ nguyên liệu cho các đơn này, khả dụng có thể xuống dưới an toàn và cần kế hoạch mua mới. Các cột thiếu so với an toàn sau giữ chỉ là kiểm tra tương lai, không tính thành vi phạm của lịch hiện tại vì chưa thực hiện giữ.

## Nội dung Excel

20 sheet, có cảnh báo dữ liệu mô phỏng trên mỗi sheet:

- `TongQuan`, `GiaDinh`, `BOM_Nguon`, `NCC_Gia_Lead`, `NguongTon`.
- `TonDauKy`, `DonMua`, `CTDonMua`, `NhanNhap`.
- `LoSanXuat`, `XuatSX`, `TongHop_Ngay_SP`.
- `SoKho` — 26575 sự kiện có tồn/giữ trước và sau, ngưỡng tại thời điểm đó, tham chiếu.
- `DoiChieuNgay` — **4146 dòng**, đủ 691 ngày × 6 nguyên liệu; có chênh đã tính bằng 0 và cột công thức Excel để kiểm lại.
- `TonCuoi22_11`, `NhuCau6Cho`, `TongNhuCau6Cho`, `DoiChieuLamTron`, `KiemTra`, `ViPhamNguong`.

Các mã SIMPO/SIMPN/SIMSX/SIMGD là mã tham chiếu ngoài trong file, không phải PK đã cấp trong DB. File dành để duyệt, không phải template import trực tiếp của API hiện có.

## Phương án nạp sau khi duyệt — chưa triển khai

1. Nạp bằng loader có ngày nghiệp vụ và thứ tự sự kiện, kiểm tra trùng theo run_id/mã tham chiếu; ánh xạ mã ngoài sang ID DB, không reset sequence.
2. Giữ nguyên 6 KHSX chờ. Nếu cần tái hiện luồng giữ/xuất cho 5099 đơn đã giao, tạo KHSX lịch sử và liên kết có kiểm soát; trước khi ghi trạng thái hoàn thành phải xem xét constraint legacy hiện chỉ cho CHO_SAN_XUAT.
3. Tách ngày nghiệp vụ mô phỏng khỏi thời điểm nạp thật; API xuất hiện dùng ngày hiện tại nên không gọi nguyên trạng để kỳ vọng nhận được ngày năm 2025. Không đổi đồng hồ/tắt validation để lách.
4. NHAP, GIU, XUAT, HUY_GIU và số dư phải cùng bất biến/transaction; thực xuất lấy từ cột riêng, không lấy lượng giữ. Sau xuất giải phóng giữ dư rồi hoàn thành kế hoạch theo phương án được duyệt.
5. Không nhập sheet này qua luồng nhận LICH_SU chỉ phục vụ KPI rồi cộng kho lần nữa; chọn một đường ghi chứng từ doanh nghiệp đầy đủ. Trước nạp cần kiểm lại snapshot và quyền, sau nạp đối chiếu từng sự kiện/ngày/file.

## Tái lập và bằng chứng

- `backend/scripts/build_inventory_preview.py`: snapshot READ ONLY, chạy tính/xuất trong container không mạng, không có quyền truy cập DB, chỉ ghi thư mục kết quả.
- `backend/scripts/inventory_preview_generator.py`: mô phỏng và xuất Excel, không import module kết nối DB.
- `backend/scripts/verify_inventory_preview.py`: đọc lại chính workbook và phát lại độc lập sổ kho, đối chiếu PO/giá/lead/NCC, BOM, lượng giữ/thực xuất, cân đối ngày và cô lập 6 đơn chờ.
- Thư mục kết quả: `backend/reports/inventory_preview_20261122_215037/`, gồm `summary.json`, `manifest.json`, `source_snapshot.json`, `database_unchanged.json` và bằng chứng kiểm định độc lập.

Snapshot DB và fingerprint trước/sau tạo file khớp; dữ liệu nguồn xuất ra không đổi. Workbook đã được kiểm tra ZIP, đọc lại bảng tổng và cân đối ngày; kiểm tra độc lập phát lại toàn bộ sự kiện. Không ghi database, không sửa schema/API/trạng thái KHSX.
