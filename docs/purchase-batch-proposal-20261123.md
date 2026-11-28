# Phương án gom mua/nhập nguyên liệu mô phỏng — chờ duyệt

**Mốc sau đề xuất:** người dùng đã duyệt W7_L30 và cho phép thay DB dự án. Đã triển khai thành công; xem [kết quả DB thật](purchase-batch-live-result-20261123.md). Phần bên dưới giữ nguyên nội dung và số liệu tại thời điểm đề xuất/thử nghiệm.

**Chỉ tạo phương án và thử trên DB tạm. Chưa thay dữ liệu `milano_coffee`, chưa triển khai thay thế backend/frontend. Toàn bộ số liệu kho dưới đây là mô phỏng.**

Excel: [SoSanh_MuaNhap_MoPhong_TruocSau.xlsx](../backend/reports/purchase_batch_proposal_20261123_142426/SoSanh_MuaNhap_MoPhong_TruocSau.xlsx).

Đề xuất duyệt **W7_L30**: rà soát chung hằng tuần; nhắm lượng đủ khoảng 7 ngày cho cà phê và 30 ngày cho bơ/bột sữa/muối, nhưng luôn giới hạn bởi ngưỡng kho hiện có. Cà phê mua theo bội số **5 kg**, phụ liệu theo bội số **1 kg**. Đây là tham số mô phỏng đã kiểm tra khả thi, chưa phải MOQ/quy cách được NCC xác nhận.

## 1. Kiểm kê và phạm vi phụ thuộc

Đã đọc DB dự án trong transaction READ ONLY, kiểm kê 40 bảng, 64 FK và các cấu trúc tổng hợp. Không có SQL view hoặc materialized view. Tạo backup mới rồi restore ra các DB tạm; fingerprint ban đầu của từng clone khớp toàn bộ DB nguồn.

Phân loại theo metadata bộ dữ liệu `THESIS_SIM_20250101_20261122_V1`, mã SIMPO/SIMPN, request nhận, FK chi tiết nhận–movement và phiếu xuất lịch sử–movement; không chọn bằng lượng nhỏ hoặc chỉ dựa vào ghi chú.

| Đối tượng nguồn | Thuộc bộ mô phỏng | Cách xử lý trên clone |
|---|---:|---|
| Đơn mua / chi tiết | 2.445 / 2.835 | Thay cả tập đã kiểm chứng |
| Phiếu nhận / chi tiết | 2.445 / 2.835 | Thay đồng bộ đơn mua, chất lượng, nhận và movement |
| NHAP | 2.835 | Thay các movement liên kết phiếu nhận cũ |
| TON_DAU_KY | 6 | Giữ nguyên ID, lượng và thời gian |
| Phiếu xuất lịch sử / chi tiết | 5.099 / 9.654 | Giữ nguyên toàn bộ nội dung |
| XUAT | 9.654 | Giữ ID/lượng/ngày/giờ/tham chiếu; cập nhật duy nhất tồn trước/sau theo lịch nhập mới |
| Snapshot | 4.146 | Tái dựng đầy đủ 6 nguyên liệu × 691 ngày, giữ ngưỡng theo ngày |
| Giao dịch kho/đơn mua ngoài tập | 0 | Nếu xuất hiện khi chạy lại, script từ chối để đối soát riêng |

Giữ nguyên 5.105 dòng bán hàng, 6 KHSX chờ, sản phẩm, nguyên liệu, BOM, hao hụt và lượng tiêu hao đã xác minh. Không tạo KHSX/reservation/xuất mới. Tổng xuất vẫn **33.533,29 kg**, tồn đầu vẫn **93,06 kg**.

Nhật ký hệ thống hiện **134 dòng**, nhiều hơn mốc triển khai trước một dòng: đây là dữ liệu ngoài tập thay thế, được bảo toàn đầy đủ. Các bảng dự báo, đề xuất, xác nhận cung ứng hiện rỗng, vẫn giữ nguyên. Có 32 bảng được kiểm tra fingerprint không đổi trên mỗi clone. Danh mục NCC chỉ được cập nhật ba trường KPI dẫn xuất bởi service; tên, mapping, giá và lead time khai báo giữ nguyên.

Các quan hệ phụ thuộc trực tiếp đã kiểm tra: đơn mua → chi tiết, metadata và phiếu nhận; chi tiết đơn mua → chi tiết nhận; phiếu nhận → chi tiết nhận; movement → chi tiết nhận và chi tiết phiếu xuất lịch sử. Script kiểm tra lại toàn bộ FK trỏ vào các bảng này, dừng nếu xuất hiện quan hệ chưa biết; không tắt FK hoặc trigger để xóa.

## 2. Quy tắc lập lịch và các phương án

- Dùng đúng từng movement XUAT đã xác minh; không tính lại thành lượng giữ làm tròn, không đổi BOM hoặc sinh lại bán hàng. Đây là lập lịch mô phỏng hồi cứu bằng nhu cầu đã biết, không phải bằng chứng chất lượng dự báo vận hành.
- Rà soát chung mỗi 7 ngày để tăng cơ hội gom NCC. Khi cần nhập, tính nhu cầu đến hết khoảng bao phủ, làm tròn lên bội số quy cách, rồi giới hạn theo headroom hợp lệ của mọi ngưỡng kho tương lai. Không tự nâng tồn tối đa.
- Gom các nguyên liệu cùng NCC/cùng ngày nhận vào một đơn; ngày đặt lùi theo **lead time lớn nhất** trong đơn. Nguyên liệu lead ngắn có thể được đặt sớm hơn yêu cầu, không coi đó là giao trễ.
- Giữ các NCC/mapping hiện có, luân phiên xác định theo **đợt mua** giữa các mapping hợp lệ. Không tạo tình huống giao trễ, thiếu, hàng kém hoặc điều chỉnh giá để làm khác điểm.
- Lead time tính theo ngày lịch như logic hiện có; chưa có lịch nghỉ riêng của NCC. Ba đơn đầu là đơn chuyển tiếp đặt cuối tháng 12/2024.
- Nhận đúng ngày dự kiến, đủ số lượng, chất lượng đạt; số bị từ chối bằng 0, đơn/phiếu đều hoàn tất. Cuối kỳ không còn hàng đang về. Không tự mua cho holdout hoặc xuất nhu cầu của 6 KHSX chờ.

| Phương án | Bao phủ cà phê / phụ liệu | Đơn = phiếu nhận | Chi tiết | Giá trị mua VND | Peak Robusta kg | Kết quả DB tạm |
|---|---|---:|---:|---:|---:|---|
| **W7_L30 — đề xuất** | 7 / 30 ngày | **306** | **417** | **3.292.625.000** | **309,47** | PASS |
| W14_L45 | 14 / 45 ngày | 271 | 364 | 3.293.255.000 | 467,63 | PASS |
| W21_L60 | 21 / 60 ngày | 272 | 363 | 3.293.050.000 | 589,47 | PASS |

Cả ba dùng bội số 5/1 kg và đều cho tồn cuối **188,77 kg** do tổng lượng mua theo quy cách và tiêu hao cố định. W7_L30 giảm **87,48%** số đơn so với 2.445, đồng thời giữ peak Robusta thấp hơn rõ so với hai phương án dài hơn. Đây là lựa chọn cân bằng, không khẳng định tối ưu toàn cục; chưa có tham số chi phí mỗi lần đặt/vận chuyển, chi phí giữ hàng hoặc hạn dùng để tối ưu kinh tế.

**Các trường hợp không đáp ứng mục tiêu lịch cứng:** cả ba cần 30 dòng nhận nguyên liệu giữa các kỳ rà soát do giới hạn sức chứa hoặc mốc đổi ngưỡng. Một số lần Robusta/Arabica cách nhau chỉ 1 ngày, dù đa số khoảng 6–7 ngày. Không thể khẳng định “chỉ nhận mỗi tuần một lần” mà vẫn giữ nguyên tất cả ngưỡng. Danh sách đầy đủ ở sheet `NhanGiuaKy`. Đây không phải vi phạm ngưỡng: các lần bổ sung đã được đặt đủ sớm và đối chiếu.

Phụ liệu mục tiêu 30/45/60 ngày bị giới hạn bởi kho, nên không kéo giãn vô hạn: muối thực tế 14–28 ngày/lần, bình quân 18,86 ngày; bơ 21–35 ngày, bình quân 27,16; bột sữa 21–28 ngày, bình quân 22,93. Việc ngưỡng muối chỉ cho phép tồn tối đa 4 kg khiến muối không mua thưa hơn bơ trong phương án này.

**Kiểm thử quy cách quá lớn — loại trước ghi DB:** cà phê 250 kg/phụ liệu 10 kg không phù hợp với ngưỡng đã lưu. Ví dụ 01/01/2025 Robusta chỉ có headroom 184,99 kg nhưng phải mua nguyên 250 kg; muối chỉ có headroom 2,99 kg nhưng quy cách thử 10 kg. Toàn bộ 8.459 dòng cảnh báo kiểm tra được xuất vào `KhongDat` (có kiểm tra cả ngày và sự kiện; không phải 8.459 chứng từ). Phương án này không được nạp, không dùng số tồn của nó làm phương án hợp lệ.

## 3. So sánh cụ thể W7_L30

| Chỉ tiêu | Trước | Đề xuất |
|---|---:|---:|
| Đơn mua / phiếu nhận | 2.445 / 2.445 | 306 / 306 |
| Chi tiết nhận | 2.835 | 417 |
| Mua nhỏ nhất trong toàn tập, kg | 0,06 | 2,00 |
| Tổng nhập, kg | 33.618,29 | 33.629,00 |
| Giá trị mua, VND | 3.293.563.740 | 3.292.625.000 |
| Tồn cuối, kg | 178,06 | 188,77 |
| Hàng đang về cuối kỳ, kg | 0 | 0 |

Giá trị giảm 938.740 VND không phải giả định giảm giá: giá mapping giữ nguyên, nhưng luân phiên theo **đợt** thay vì ngày làm thay đổi phân bổ khối lượng giữa các NCC cà phê có giá khác nhau. Không suy ra tiết kiệm vận hành ròng khi chưa tính phí đặt/giao/lưu kho.

| NL | Số lần mua cũ → mới | Nhỏ nhất mới kg | Giãn cách TB mới ngày | Peak cũ → mới kg | Cuối cũ → mới kg |
|---|---:|---:|---:|---:|---:|
| Robusta | 650 → 115 | 10 | 6,02 | 191,42 → 309,47 | 120,01 → 124,43 |
| Excelsa | 351 → 98 | 10 | 7,07 | 48,66 → 92,51 | 15,01 → 17,57 |
| Arabica | 664 → 111 | 20 | 6,24 | 116,50 → 219,95 | 40,01 → 42,17 |
| Bơ | 390 → 26 | 2 | 27,16 | 2,01 → 7,91 | 1,01 → 1,05 |
| Bột sữa | 390 → 30 | 6 | 22,93 | 2,49 → 9,98 | 1,01 → 1,61 |
| Muối | 390 → 37 | 2 | 18,86 | 1,50 → 3,91 | 1,01 → 1,94 |

Các lượng nhỏ nhất trên là lượng thực mua của đợt; “bội số 5/1” không có nghĩa mỗi đợt chỉ mua 5/1 kg. Số dư thỏa **93,06 + 33.629,00 − 33.533,29 = 188,77 kg**. Không có điều chỉnh/ghi hao hụt thêm để ép tồn cuối.

## 4. KPI/điểm NCC theo code

Đã gọi `DeliveryKpiService.summarize`, `supplier_scoring.evaluate` và `NhaCungCapService.recalculate_all_in_transaction` trên từng DB tạm, đồng thời so điểm lưu với điểm tính lại. Không ghi điểm thủ công.

| NCC | Số đơn mới | Đúng hạn / đủ / chất lượng | Lead TB mới ngày | Điểm cũ → mới |
|---|---:|---|---:|---:|
| NCC0001 Tây Nguyên | 87 | 100% / 100% / 100% | 5,56 | 99,51 → 99,24 |
| NCC0002 Lâm Đồng | 56 | 100% / 100% / 100% | 7,00 | 100,00 → 100,00 |
| NCC0003 Cao Nguyên | 97 | 100% / 100% / 100% | 7,35 | 99,27 → 98,84 |
| NCC0004 Thực phẩm | 66 | 100% / 100% / 100% | 3,71 | 99,29 → 99,04 |
| NCC0005 | 0 | Chưa có mẫu | — | NULL → NULL |

Công thức hiện tại: trọng số chất lượng 0,35; đúng hạn 0,30; giao đủ 0,20; lead 0,15; thành phần lead của mỗi mapping = `min(1, lead khai báo / lead thực tế trung bình NCC)`, sau đó lấy trung bình mapping. Vì ghép đơn dùng lead lớn nhất, điểm một số NCC dưới 100 dù tất cả đơn đúng hạn. Đây là kết quả công thức và cơ cấu đơn, không phải đã mô phỏng giao trễ. NCC0005 không có mapping/mẫu, không gán điểm giả.

## 5. Đồng bộ dữ liệu và kiểm thử DB tạm

Đã thay thế đầy đủ trên ba clone riêng:

- `milano_purchase_batch_trial_20261123_142426` — W7_L30.
- `milano_purchase_batch_trial_20261123_142426_w14_l45` — W14_L45.
- `milano_purchase_batch_trial_20261123_142426_w21_l60` — W21_L60.

Mỗi clone PASS: 4.146 dòng nguyên liệu/ngày; ledger liên tục, không âm, không dưới an toàn/vượt tối đa tại từng sự kiện; ngày đặt đủ lead, ngày nhận khớp dự kiến; lượng đặt/giao/đạt/chấp nhận đúng kế hoạch, từ chối 0; chứng từ liên kết movement đầy đủ; 5.099 phiếu xuất và 9.654 chi tiết không đổi; lượng/ngày/giờ/ID movement xuất không đổi; không thêm giữ hoặc KHSX. W7_L30 còn **10.077 movement** = 6 đầu kỳ + 417 NHAP + 9.654 XUAT.

Dashboard overview, thống kê mua hàng, tồn kho, hiệu suất NCC, dịch vụ lịch sử nhận/chi tiết, tồn hiện tại và xuất Excel nhận hàng được kiểm tra trên clone bằng service thật. Tổng đơn/giá trị dashboard khớp bảng mới; báo cáo tiêu thụ 2025/2026 giữ nguyên. Các tổng hợp này đọc trực tiếp DB, không có materialized view/cache DB cần xóa thủ công. Sheet `HangDangVeNgay` tái dựng hàng đang về cuối từng ngày theo ngày đặt/nhận; hiện tại cuối kỳ 0.

Kiểm thử chống lỗi:

- Lỗi sau hai phiếu nhận đã được service commit nội bộ: outer transaction rollback khôi phục fingerprint đủ 40 bảng.
- Chạy lại cả ba: `NOOP_VERIFIED`, fingerprint không đổi; thử lại bằng CLI độc lập cũng NOOP.
- Cố tình sửa metadata phiên thay thế: bị từ chối, không âm thầm nạp tiếp.
- Chèn giao dịch ngoài phạm vi vào clone kiểm tra: bị chặn trước khi xóa, dòng ngoài vẫn còn; rollback toàn bộ bài thử.
- Thêm bảng/FK phụ thuộc đơn mua chưa biết: bị chặn trước khi xóa, không làm mất tham chiếu; rollback cả DDL thử.
- Quy cách không khả thi bị từ chối trước ghi DB.
- CLI từ chối tên DB thật, không có cờ ghi `milano_coffee` trong bước này.

## 6. Script, Excel, backup và khôi phục

Service: `backend/src/services/purchase_batch_replacement.py`. CLI: `backend/scripts/replace_purchase_batches.py`. Không cần migration/schema mới. Script chỉ chạy trên `milano_purchase_batch_trial_*`, bắt buộc outer transaction + savepoint vì service nhận hàng có commit nội bộ; advisory lock và khóa bảng khi gọi bằng CLI. Chỉ `DonMuaService.receive()` cộng kho NHAP; không import thêm `LICH_SU` hoặc cộng tay lần hai.

Mã chống trùng: SHA256 kế hoạch `7d1c9070fc533f4056ca3926d236b71bae49ee66c43fc6555ae3fd4f8c687745`, mã ngoài B2PO/B2PN, request nhận UUID xác định theo hash/mã ngoài; metadata unique lưu phiên thay thế. Lần chạy lại đối chiếu đủ chứng từ, lượng, ngày, ledger, snapshot và phiếu xuất rồi NOOP. Nếu nguồn/phiên đang có không khớp, từ chối. Không tự gỡ dữ liệu một phần để chạy tiếp.

Ví dụ chạy lại an toàn trên clone đã thử:

```powershell
python backend/scripts/replace_purchase_batches.py --database milano_purchase_batch_trial_20261123_142426 --proposal-dir backend/reports/purchase_batch_proposal_20261123_142426 --variant W7_L30
```

Thư mục bằng chứng: `backend/reports/purchase_batch_proposal_20261123_142426/`. Excel gồm tổng quan, so sánh nguyên liệu/tần suất theo tháng, KPI từng NCC, các phương án, lần nhận giữa kỳ, kiểm kê/FK, đơn/nhận/ledger trước-sau, 9.654 dòng xuất giữ nguyên, đối chiếu 4.146 dòng ngày, hàng đang về từng ngày, dashboard và toàn bộ cảnh báo phương án bị loại. Đã đọc lại XLSX kiểm tra đủ dòng và sai lệch 0. Các file `*_receipt_export.xlsx` là báo cáo xuất từ service thật của mỗi clone.

Backup mới: `milano_coffee_before_purchase_batch_proposal.dump` trong thư mục trên; SHA256 lưu tại `manifest.json` và sidecar `.dump.json`. Backup đã restore thành công và đối chiếu toàn bộ fingerprint trước mỗi lượt thay thế. Các clone thử được giữ lại để kiểm tra; không đổi kết nối ứng dụng sang clone.

SHA256 backup: `d8fcb8c705fe7cbcc6f589af20921e774e15f26cc86fc71a6ae388efbd6fd5e6`. SHA256 Excel so sánh: `fc02c7ea45a73e49ffac0a7c97e46aa31baff01b5f6f5adbfea995580c64aa13`. `final_verification.json` xác nhận toàn bộ 40 bảng DB thật không đổi sau tất cả thử nghiệm; chương trình kiểm tra lại workbook mô phỏng gốc với DB thật vẫn PASS, gồm lượng tiêu hao đã xác minh. `scope_guards_result.json` lưu kiểm thử bảo toàn giao dịch ngoài bộ/FK mới; `*_trial_result.json` lưu kết quả ba phương án; `W7_L30_cli_result.json` chứng minh CLI độc lập chạy lại NOOP.

Khôi phục trên DB tạm: restore backup vào DB mới rồi đối chiếu `source_inventory.json`/`source_snapshot.json`; không xóa bán hàng/KHSX hay reset sequence. Lỗi trước commit tự rollback dữ liệu (sequence có thể tăng, không reset). Nếu sau này được phép triển khai thật, phải kiểm kê drift/FK lại, tạo backup mới, mở chốt DB thật tường minh và dùng cùng thuật toán đã thử. Nếu cần phục hồi sau commit, dừng luồng ghi, restore vào DB khác, kiểm tra rồi quyết định chuyển kết nối; không tự restore đè hoặc xóa riêng phiếu nhập nhỏ.

Ví dụ khôi phục một DB tạm mới, từ thư mục dự án:

```powershell
docker.exe exec milano_postgres sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 milano_purchase_batch_trial_restore_20261123'
python backend/scripts/thesis_db_cli.py restore --docker --database milano_purchase_batch_trial_restore_20261123 --confirm-database milano_purchase_batch_trial_restore_20261123 --file backend/reports/purchase_batch_proposal_20261123_142426/milano_coffee_before_purchase_batch_proposal.dump
```

Chọn tên mới nếu tên DB khôi phục đã tồn tại. Không chạy restore lên `milano_coffee` trong bước đề xuất này.

Các tham số đề nghị duyệt: bội số 5/1 kg, W7_L30 với các lần nhận bổ sung đã liệt kê, chính sách gom theo NCC/ngày nhận và ngày đặt theo max lead. DB thật hiện vẫn giữ bộ cũ, tồn cuối **178,06 kg**; **188,77 kg chỉ là kết quả phương án trên clone**.
