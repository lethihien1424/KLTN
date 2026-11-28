# Kiểm tra tính sẵn sàng dữ liệu và hệ thống — 22/11/2026

**Cập nhật sau báo cáo:** theo ủy quyền mới đã sao lưu file, đổi đúng 6 đơn sang chờ giao, hỗ trợ ngày giao dự kiến và import đủ 5105 dòng. Xem [kết quả import](sales-import-result-20261122.md). Các nhận xét bên dưới là trạng thái trước khi sửa/import.

**Kết luận: chưa sẵn sàng import nguyên trạng file lịch sử và chưa đủ quyết định nghiệp vụ để tạo trọn bộ nhập–xuất–tồn.** Database sau dọn và dữ liệu sản phẩm/BOM/cung ứng đạt kiểm tra cấu trúc. File lịch sử có 6 dòng không qua quy tắc ngày giao của bộ import tại ngày 22/11/2026. Tham số tồn đầu kỳ, quy cách mua, chính sách áp dụng ngưỡng theo thời gian và phương pháp tái dựng kho lịch sử chưa được thống nhất.

Chỉ đọc database trong transaction READ ONLY, đọc source và file Excel; không gọi API import, service lưu dữ liệu, startup ứng dụng hoặc script xóa. Không thay đổi file Excel, database hoặc source nghiệp vụ. Chỉ tạo các file kiểm tra/báo cáo trong `backend/reports/readiness_20261122/` và tài liệu này. Kiểm định Excel/BOM bằng các hàm thuần của source trong container phân tích tạm: filesystem/source/data chỉ đọc, không có mạng, entrypoint Python, không chạy FastAPI. Không thay đổi trạng thái các dịch vụ dự án.

## Bảng kiểm tra theo yêu cầu

| Hạng mục | Kết quả kiểm tra | Dữ liệu thiếu/lỗi | Ảnh hưởng | Cách xử lý đề xuất |
|---|---|---|---|---|
| Database sau dọn | 17 bảng giao dịch đều 0 dòng; 18 bảng giữ nguyên khớp fingerprint; 59 FK qua hậu kiểm. Có 7 tài khoản, 7 sản phẩm, 8 nguyên liệu, 8 BOM/15 chi tiết, 5 NCC/9 mapping. Các trường danh mục NCC và toàn bộ mapping khớp snapshot sau dọn. | Không phát hiện mất danh mục hoặc dữ liệu giao dịch còn sót. Nhật ký hiện 131, tăng 1 dòng `DANG_NHAP` so với 130 sau dọn. | Dòng đăng nhập mới không thuộc dữ liệu giao dịch phải sạch; không cần xóa. | Giữ nguyên DB; không chạy lại cleanup. |
| Trạng thái hệ thống | PostgreSQL và backend healthy; frontend đang running. Cluster/database khớp lần dọn. | Khác với thời điểm kết thúc dọn, backend/frontend hiện đã chạy. | Có thể có người dùng thao tác trong lúc chuẩn bị lần import sau. | Trước lần ghi tiếp theo cần kiểm tra lại trạng thái và kiểm kê; hiện không dừng/khởi động dịch vụ. |
| Cấu trúc hai file | Cùng đúng một sheet `DonHang`, đủ 14 cột đúng thứ tự template; 282510 byte và 8113 byte, dưới 10 MB. Không có ô công thức hoặc lỗi Excel. | Không có lỗi cấu trúc. | Phù hợp bộ đọc `.xlsx` hiện tại. | Giữ cấu trúc và thứ tự cột. |
| File 01/01/2025–22/11/2026 | 5105 dòng/5105 mã đơn; tổng 115250 sản phẩm; tổng giá trị theo giá sau giảm 12910192000 VND. Tất cả đang `DA_GIAO_HANG`. | **6 dòng có ngày giao 23–24/11/2026**, trong khi ngày kiểm tra là 22/11. Có 9 ngày lịch không phát sinh dòng bán. | Bộ kiểm tra chấp nhận 5099/5105 dòng; import hiện tại xử lý cả file trong transaction nên sẽ từ chối toàn bộ file nếu giữ nguyên lỗi. Ngày không có đơn chưa chứng minh là thiếu dữ liệu. | Bắt buộc xác minh 6 đơn theo thời điểm dữ liệu được chốt; sửa ngày/trạng thái theo bằng chứng hoặc thống nhất mốc mô phỏng. Xác nhận 9 ngày không có đơn là hợp lệ hay thiếu nguồn; không tự thêm dòng/điền 0. |
| File 23–30/11/2026 | 60 dòng/60 mã đơn, đủ 8 ngày; 1900 sản phẩm; giá trị đơn đặt hàng 207517000 VND. Tất cả `CHO_GIAO_HANG`, ngày giao trống. 60/60 qua kiểm định dòng. | Chưa phải bằng chứng doanh số đã giao. | Dùng được như kịch bản nhu cầu/đơn đặt hàng; không mặc định là doanh số thực hiện. Import sẽ tạo KHSX và có thể tác động luồng nhu cầu tương lai. | Giữ riêng; thống nhất mục tiêu đánh giá là nhu cầu đặt hàng hay bán hàng đã giao, không tự chuyển trạng thái. |
| Trùng lặp và tách giai đoạn | Không trùng mã đơn, không trùng cặp `(ma_don_hang,ma_san_pham)` trong từng file hoặc giữa hai file; giao tập ngày bán rỗng. | File lịch sử có ngày **giao** vượt 22/11, nhưng ngày **bán** vẫn đúng phạm vi. | Không có chồng lấn hai tập theo ngày bán; trạng thái tại cutoff của 6 đơn cần làm rõ. | Huấn luyện chỉ đến 22/11. Không gộp file sau 22/11 vào tập học hoặc dùng nó để chọn tham số tồn/mua trước cutoff. |
| Số lượng, giá, trường thiếu | Không có số lượng không nguyên/không dương hoặc giá âm; giá sau giảm đều khớp công thức. File lịch sử: lượng 1–218; file sau: 3–102. Giá gốc 80000–169000 VND. Không thiếu trường bắt buộc. | `chuong_trinh_km`, `ma_ctkm`, `ma_ngay_le` đều trống; giảm giá 0, cờ khuyến mãi FALSE. Ngày giao trống ở file chờ giao là đúng quy tắc. | Không chặn import do các trường tùy chọn. Không có bằng chứng để mô phỏng hiệu ứng khuyến mãi từ hai file này. | Giữ trống theo nguồn; không tự tạo CTKM/lễ. Giá trị file sau là giá trị đặt hàng dự kiến. |
| Sản phẩm và BOM | 7/7 mã SP0001–SP0007 tồn tại, đang kinh doanh, khối lượng 0.25 kg; mỗi sản phẩm đúng 1 BOM đang dùng. 7 BOM đang dùng có 13 thành phần tổng cộng; không thiếu tham chiếu nguyên liệu. | Không có lỗi kỹ thuật. SP0004 tên Hazelnut nhưng BOM hiện chỉ có Arabica 100%, không có hương liệu. | Công thức chạy được, nhưng không đủ cơ sở khẳng định công thức phản ánh đầy đủ thực tế sản xuất chỉ qua tên sản phẩm. | Coi BOM được cung cấp là phạm vi nguyên liệu kiểm thử hoặc xác nhận riêng tính đầy đủ nghiệp vụ; không tự thêm hương liệu/bao bì. |
| Phối trộn, thu hồi, hao hụt | Tất cả BOM có chi tiết, không trùng nguyên liệu, tổng phối trộn đúng 1; thu hồi trong (0,1], hao hụt trong [0,1), tổng bằng 1. Cả BOM ngừng dùng CT0008 cũng hợp lệ về số học nhưng không được chọn để tính. | Chưa có lịch sử hiệu lực BOM cho toàn bộ 2025–2026. | Dùng BOM hiện tại cho cả lịch sử là giả định, không phải lịch sử đã được chứng minh. | Có thể chấp thuận giả định BOM cố định; nếu cần tái hiện thay đổi công thức thì cần thêm bằng chứng/version lịch sử. |
| Nguyên liệu và NCC | 6 nguyên liệu dùng trong BOM đều active, đơn vị kg; có đủ 9 mapping tới 4 NCC active; giá mua dương, lead time 3–8 ngày, các tỷ lệ khai báo hợp lệ. NCC0005 ngừng hoạt động, không thuộc mapping dùng. | Không có MOQ/quy cách bao/lô/bội số mua hoặc bảng lịch sử giá. Hai nguyên liệu `NLTEST01`, `Test` không có mapping nhưng không tham gia BOM đang dùng. | Đủ chọn NCC và dùng giá/lead time tham chiếu; chưa đủ khẳng định lịch sử mua thực tế hoặc làm tròn theo bao/lô. | Chốt giả định quy cách mua, giá/lead time theo thời gian; chỉ dùng NCC active cho 6 nguyên liệu cần thiết. Không dùng tồn khai báo NCC làm tồn doanh nghiệp hoặc tỷ lệ khai báo làm KPI thực nhận. |
| Ngưỡng và đầu kỳ | File cấu hình còn đủ 13 bản ghi, khớp baseline; cả 6 nguyên liệu BOM có ngưỡng hợp lệ. Chi tiết bên dưới. | NL0001 có hai mức; ngưỡng chỉ có mốc 2026. Không có ngưỡng cho NLTEST01/Test. Không có số dư đầu kỳ mới hoặc chính sách mua bổ sung đã chốt. | Không tự chọn ngưỡng 2026 để áp dụng ngược năm 2025. Luồng nhận/giữ/xuất hiện yêu cầu snapshot trước; chưa có thì sẽ bị chặn. | Chốt mốc bắt đầu, số dư đầu kỳ và chính sách ngưỡng cho 6 nguyên liệu. Hai nguyên liệu ngoài BOM không cản bộ dữ liệu này, không cần tự thêm ngưỡng. |
| Import bán hàng và xuất kho | Import ghi dòng bán; đơn đã giao được đánh dấu đã sản xuất, **không tạo KHSX mới**, **không trừ kho**, không tạo biến động xuất. Đơn chờ giao tạo KHSX. | Không có dấu vết sản xuất/xuất cho 5105 đơn đã giao nếu chỉ import file. | Import thành công không đồng nghĩa lịch sử kho đã đầy đủ. Không thể đơn giản gọi xuất theo KHSX cho các đơn đã giao vốn không có KHSX. | Thiết kế riêng bước tái dựng sản xuất/xuất theo các bất biến của code; không tự coi trạng thái là chứng từ. |
| Nhận hàng, biến động và snapshot | Nhận thực tế qua `DeliveryService` tự tăng kho bằng số được chấp nhận, ghi NHAP/chi tiết phiếu và lũy kế đơn. Import nhận hàng `LICH_SU` chỉ lưu chứng từ đánh giá NCC, không cộng kho. Giữ/xuất có kiểm soát idempotency. | Nhận/xuất cập nhật snapshot mới nhất; không tự tạo snapshot từng ngày. GIU/XUAT lấy ngày hiện tại nếu không được truyền ngày kiểm kê; các API hiện tại không đủ để phát lại toàn bộ lịch sử chỉ bằng ngày trên đơn. | Dễ cộng/trừ hai lần hoặc để toàn bộ kho lịch sử dồn vào snapshot/ngày hiện tại. | Chốt một cơ chế tái dựng theo thứ tự sự kiện, cùng transaction cho chứng từ–ledger–số dư. Không vừa gọi nhận/xuất vừa cộng/trừ thủ công. Snapshot là số dư dẫn xuất; không cộng snapshot vào tổng ledger. |
| Mốc dự báo và tập đối chiếu | Code hiện luôn bắt đầu dự báo từ thứ Hai tuần kế tiếp ngày chạy, còn huấn luyện chỉ lấy tuần đã kết thúc. | Chạy 22/11: train hết 15/11, dự báo từ 23/11. Chạy 23/11: train hết 22/11, dự báo từ 30/11. Không có ngày chạy mặc định vừa train hết 22/11 vừa dự báo từ 23/11. | Không thể mặc định dùng tuần 23–29/11 để đánh giá mô hình đã học đến 22/11 theo cấu hình hiện tại. File đối chiếu còn có riêng ngày 30/11 thuộc tuần khác. | Bắt buộc thống nhất forecast origin/cutoff/khoảng dự báo trước đánh giá; đây là điểm thiết kế, không phải lỗi Excel và chưa sửa code. Không coi ngày 30/11 là tuần đầy đủ. |

## Cấu trúc cột chính xác

`ma_don_hang`, `ma_san_pham`, `ngay_ban`, `so_luong`, `trang_thai_don_hang`, `gia_goc`, `muc_giam_gia`, `gia_ban_sau_giam`, `co_khuyen_mai`, `chuong_trinh_km`, `ma_ctkm`, `kenh_ban_hang`, `ma_ngay_le`, `ngay_giao_hang`.

Hai file được đọc nguyên trạng. File có chữ Nen5000 nhưng thực tế có 5105 dòng lịch sử, không giả định số dòng theo tên file.

## Sáu dòng bắt buộc xác minh trước khi import nguyên file lịch sử

Số dòng là số dòng Excel, bao gồm dòng tiêu đề. Cả 6 dòng đều ghi `DA_GIAO_HANG`.

| Dòng Excel | Mã đơn | Sản phẩm | Ngày bán | Ngày giao |
|---:|---|---|---|---|
| 5099 | MP50000005098 | SP0001 | 21/11/2026 | 24/11/2026 |
| 5102 | MP50000005101 | SP0007 | 21/11/2026 | 23/11/2026 |
| 5103 | MP50000005102 | SP0004 | 22/11/2026 | 23/11/2026 |
| 5104 | MP50000005103 | SP0004 | 22/11/2026 | 24/11/2026 |
| 5105 | MP50000005104 | SP0004 | 22/11/2026 | 24/11/2026 |
| 5106 | MP50000005105 | SP0006 | 22/11/2026 | 24/11/2026 |

Đây là lỗi với quy tắc tại ngày 22/11/2026, không phải lỗi cú pháp ngày. Không tự dời ngày giao, xóa ngày giao, bỏ dòng hoặc đổi trạng thái. Nếu các ngày này là ngày giao dự kiến, trạng thái/ngày giao thực tế phải được xác nhận lại. Nếu là dữ liệu mô phỏng nhìn từ mốc 24/11 trở đi, cần thống nhất rõ mốc kiểm thử và vẫn giữ cutoff huấn luyện 22/11, không thay đổi đồng hồ hệ thống để né kiểm tra.

9 ngày không có dòng bán trong khoảng lịch sử: 07/06/2025, 15/06/2025, 14/11/2025, 12/02/2026, 10/05/2026, 28/06/2026, 13/08/2026, 01/11/2026, 08/11/2026. Chưa đủ chứng cứ kết luận đó là dữ liệu thiếu; cần đối chiếu nguồn hoặc chấp thuận là ngày không có đơn.

## BOM và phép tính thực tế

Đã gọi trực tiếp hàm thuần `QuyDoiBomService.per_product` trên bản đọc danh mục, không ghi DB.

| Sản phẩm / BOM đang dùng | Thành phần | Thu hồi | Hao hụt | Tổng tỷ lệ |
|---|---|---:|---:|---:|
| SP0001 / CT0001 | Robusta 85%, Arabica 15% | 0.85 | 0.15 | 1 |
| SP0002 / CT0002 | Excelsa 80%, Robusta 20% | 0.85 | 0.15 | 1 |
| SP0003 / CT0003 | Arabica 85%, Robusta 15% | 0.86 | 0.14 | 1 |
| SP0004 / CT0004 | Arabica 100% | 0.86 | 0.14 | 1 |
| SP0005 / CT0005 | Robusta 100% | 0.85 | 0.15 | 1 |
| SP0006 / CT0006 | Arabica 100% | 0.85 | 0.15 | 1 |
| SP0007 / CT0007 | Arabica 94%, bơ 2%, bột sữa 3%, muối 1% | 0.88 | 0.12 | 1 |

Nhu cầu nguyên liệu i (kg) = số sản phẩm × khối lượng thành phẩm (kg) ÷ hệ số thu hồi × tỷ lệ phối trộn i.

Ví dụ một SP0001 dùng tổng 0.25/0.85 ≈ 0.294117647 kg, gồm 0.25 kg Robusta và 0.044117647 kg Arabica. Không nhân thêm `(1 + hao hụt)` hoặc cộng hao hụt một lần nữa. Giữ Decimal khi tính, chỉ làm tròn ở điểm mà code quy định. Giữ nguyên liệu sản xuất làm tròn lên 0.01 theo từng nguyên liệu/kế hoạch; đơn mua dùng tối đa 2 chữ số thập phân.

Code hỗ trợ sản phẩm/nguyên liệu kg hoặc g, quy đổi 1 kg = 1000 g khi cần. Toàn bộ danh mục đang dùng ở đây đều là kg, nên không có thiếu hệ số quy đổi hiện tại. Code không có quy đổi bao/thùng/lít sang kg cho luồng này.

## Giá, lead time và ngưỡng có thể áp dụng lại

Các giá dưới đây là giá khai báo hiện tại, chưa có bằng chứng đó là giá cho mọi ngày trong giai đoạn 2025–2026.

| Nguyên liệu | NCC active: giá VND/kg; lead time ngày | Các ngưỡng an toàn / tối đa đã lưu (kg) |
|---|---|---|
| NL0001 — Robusta | NCC0001: 78000; 5 ngày. NCC0003: 80000; 6 ngày | 35 / 220 tại 01/08 và 01/09/2026; **120 / 900** tại 19/09/2026 |
| NL0002 — Excelsa | NCC0001: 92000; 6 ngày. NCC0003: 95000; 7 ngày | 15 / 100 tại 01/08 và 01/09/2026 |
| NL0003 — Arabica | NCC0002: 118000; 7 ngày. NCC0003: 120000; 8 ngày | 40 / 220 tại 01/08 và 01/09/2026 |
| NL0004 — Bơ động vật | NCC0004: 135000; 4 ngày | 1 / 8 tại 01/08 và 01/09/2026 |
| NL0005 — Bột sữa | NCC0004: 88000; 4 ngày | 1 / 10 tại 01/08 và 01/09/2026 |
| NL0006 — Muối | NCC0004: 12000; 3 ngày | 1 / 4 tại 01/08 và 01/09/2026 |

Tất cả ngưỡng không âm và tối đa ≥ an toàn. Không tự chọn giá rẻ nhất, NCC ưu tiên hoặc ngưỡng mới nhất để sinh lịch sử. Ngưỡng không phải số dư đầu kỳ. Trạng thái snapshot cũ như THIEU_HANG/CAP_NHAT không phải cấu hình mới cần khôi phục nguyên xi sau khi tạo dữ liệu mới.

Chưa có ngưỡng/mapping cho `NLTEST01` (active) và `Test` (ngừng dùng). Cả hai ngoài BOM của 7 sản phẩm trong file, nên không bắt buộc bổ sung cho phạm vi hiện tại.

## Các bất biến để tránh tính tồn hai lần

1. Import bán hàng không thay kho. Không coi `DA_SAN_XUAT` do import gán là chứng từ xuất nguyên liệu.
2. Đơn mua, duyệt đơn hoặc import Excel đơn mua chưa làm tăng tồn. Chỉ nhận hàng thực tế được chấp nhận mới cộng tồn và tạo NHAP. Không ghi bù NHAP/số dư lần nữa sau khi `DeliveryService.receive` đã thực hiện.
3. Import lịch sử nhận `nguon=LICH_SU` không cộng kho, không tự tạo giao dịch kho. Không dùng chức năng này như nhập kho lịch sử doanh nghiệp rồi kỳ vọng số dư tự tăng.
4. GIU tăng phần giữ, không giảm tồn thực tế; XUAT giảm tồn thực tế và giảm phần giữ; hủy chỉ trả lại phần chưa xuất. Tồn khả dụng = thực tế − đã giữ.
5. Tồn đầu kỳ và kiểm kê đi qua `StockAccountingService.count`, có lý do/người thao tác. Nếu tổng sổ bắt đầu từ 0 và đã bao gồm TON_DAU_KY thì không cộng thêm số đầu kỳ một lần nữa. Nếu chọn công thức đầu kỳ + phát sinh thì loại dòng đầu kỳ khỏi phần phát sinh.
6. Nhận/xuất hiện cập nhật snapshot mới nhất, không tự tạo snapshot cuối ngày. Lịch sử 2025–2026 phải được tái dựng theo thứ tự sự kiện và ngày nghiệp vụ; ngày tạo kế hoạch không tự truyền vào ngày xuất. Không tạo snapshot cuối kỳ trước rồi cộng lại toàn bộ phiếu quá khứ vào đó.

Các nguồn code chính: `backend/src/services/du_lieu_ban_hang_service.py:245`, `:380`; `data_processing/import_service.py:937`; `delivery_service.py:13`; `delivery_excel_service.py:279`; `stock_accounting_service.py:50`; `stock_production_service.py:55`; `quy_doi_bom_service.py:23`.

## Phân biệt việc bắt buộc và giả định có thể chấp thuận

**Bắt buộc giải quyết trước khi import nguyên file lịch sử:** 6 đơn có trạng thái/ngày giao không hợp lệ tại thời điểm 22/11. Đây là lỗi đang chặn bộ import, không thể bỏ qua bằng việc danh mục đã đầy đủ.

**Bắt buộc chốt trước khi tạo nhập–xuất–tồn:** luồng tái dựng cho đơn đã giao không có KHSX; ngày xuất/snapshot đúng lịch sử; cách bảo đảm chứng từ–ledger–số dư ghi một lần; tồn đầu kỳ và chính sách ngưỡng theo thời gian; xử lý số dư không âm và giới hạn kho. Chốt phương án không đồng nghĩa mọi điểm đều cần sửa schema; bước này chưa triển khai phương án nào.

**Có thể bổ sung bằng giả định kiểm thử được phê duyệt:** BOM hiện tại áp dụng cố định cho toàn giai đoạn; giá mua/lead time cố định; lô tối thiểu/bội số mua hoặc cho phép mua tới 0.01 kg; tồn đầu kỳ, tần suất đặt hàng, phân bổ NCC, tỷ lệ giao thiếu/lỗi/trễ và thời điểm áp dụng ngưỡng. Không giả định các tỷ lệ khai báo là kết quả thực nhận, hoặc dùng file sau 22/11 để chọn các tham số trước cutoff.

**Không bắt buộc bổ sung cho phạm vi hiện tại:** ngưỡng/mapping của nguyên liệu ngoài BOM; CTKM trống khi mọi đơn không khuyến mãi; mã lễ trống là hợp lệ. Tuy nhiên danh mục ngày lễ hiện chỉ có 2026, chưa có 2025; nếu so sánh mô hình có biến ngày lễ cho hai năm thì cần lịch 2025 được xác minh. Code không tự sinh lịch năm trước từ lịch 2026.

**Trước đối chiếu dự báo:** phải xử lý lệch mốc forecast origin/cutoff nêu trong bảng; chọn rõ target đặt hàng hay đã giao; tuần 23–29/11 và riêng ngày 30/11 không được gộp thành một tuần chuẩn.

## Bằng chứng kiểm tra

Thư mục `backend/reports/readiness_20261122/` chứa `current_counts.json`, `database_verification.json`, `catalog.json`, `excel.json`, `details.json`, `input_sha256.json`, `mixed_retained_verification.json` và `services.json`.

18 bảng giữ nguyên và NCC/mapping khớp dữ liệu sau dọn. Nhật ký tăng từ 130 lên 131 do thêm đúng 1 DANG_NHAP (112 → 113), không phát sinh nhật ký giao dịch thuộc bộ lọc cần sạch. Số liệu DB kiểm kê lúc đầu và cuối đợt kiểm tra này khớp nhau; SHA-256 của hai file Excel không thay đổi. Các phép kiểm tra thuần không gọi service import/save, không tạo hoặc rollback giao dịch ghi thử.

Đã đủ nền tảng để tính nhu cầu nguyên liệu lý thuyết từ BOM và chuẩn bị phương án dữ liệu. **Chưa đủ điều kiện import nguyên trạng toàn bộ lịch sử và chạy sinh bộ nhập–xuất–tồn ngay.** File sau 22/11 hợp lệ về kỹ thuật dưới dạng đơn chờ giao nhưng phải tiếp tục giữ riêng khỏi huấn luyện đến 22/11.
