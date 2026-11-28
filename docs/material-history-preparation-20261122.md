# Chuẩn bị lịch sử nhập nguyên liệu và tồn kho — 22/11/2026

**Phạm vi thực hiện: chỉ đọc, tính toán và báo cáo.** Không import lại bán hàng, không sửa schema/source nghiệp vụ, không xóa hoặc tạo giao dịch. Không đọc/sử dụng file 23–30/11 để tính lịch sử đến 22/11. Các phép tính dùng snapshot DB đã import và ngưỡng tồn đã sao lưu.

Đủ dữ liệu để tính nhu cầu BOM; **chưa đủ căn cứ khẳng định một lịch sử sản xuất/nhập–xuất–tồn thực tế**. Các số mua/tồn được đề xuất dưới đây là kịch bản minh họa chưa được chọn và chưa sinh phiếu.

## 1. Kiểm tra sản phẩm, BOM và dữ liệu còn thiếu

| Phần kiểm tra | Kết quả thực tế | Thiếu hoặc cần xác nhận |
|---|---|---|
| Sản phẩm đã có đơn | Đủ SP0001–SP0007, đều đang kinh doanh; khối lượng 0.25 kg mỗi sản phẩm | Không thiếu khối lượng hoặc đơn vị |
| BOM đang dùng | Mỗi sản phẩm đúng 1 BOM, tổng cộng 7 BOM/13 dòng thành phần | Không thiếu tham chiếu; CT0008 ngừng dùng không được chọn |
| Phối trộn | Mọi tỷ lệ > 0, tổng mỗi BOM đúng 1; không trùng thành phần | Không thiếu tỷ lệ |
| Thu hồi/hao hụt | Thu hồi 0.85/0.86/0.88 tùy BOM; hao hụt tương ứng 0.15/0.14/0.12; tổng đúng 1 | Chưa có lịch sử hiệu lực BOM/hao hụt cho 2025–2026 |
| Nguyên liệu trong BOM | NL0001–NL0006 đều active, đơn vị kg | Không thiếu quy đổi cho phạm vi này; code hỗ trợ g↔kg, chưa có quy cách bao/thùng |
| Tính đầy đủ nghiệp vụ | SP0004 Hazelnut có BOM Arabica 100%; các BOM chỉ gồm nguyên liệu được khai báo | Cần xác nhận BOM là phạm vi kiểm thử, không tự suy thêm hương liệu/bao bì từ tên sản phẩm |
| Lịch sử sản xuất thực tế | Không có chứng từ xuất/giữ hoặc thời điểm sản xuất; chỉ có 6 kế hoạch chờ | Thiếu ngày/giờ sản xuất, cỡ lô, tiêu hao đo thực tế, tồn thành phẩm đầu kỳ |
| Lịch sử mua và đầu kỳ | Chưa có đơn mua/phiếu nhận/snapshot tồn mới | Thiếu tồn đầu kỳ, các lần mua/nhận thực tế, chính sách tồn theo thời gian, giá lịch sử và quy cách mua |

Quy đổi đang dùng: 1 kg = 1000 g. Danh mục sử dụng thực tế đều kg nên không cần tự đặt thêm hệ số. `NLTEST01` và `Test` không tham gia các BOM đang dùng; không cần tạo tồn hoặc mua cho hai nguyên liệu này trong phạm vi hiện tại.

## 2. Thời điểm tiêu hao theo code

- `StockProductionService.reserve` tăng số đã giữ, ghi GIU; **không giảm tồn thực tế**.
- `StockProductionService.issue` mới giảm tồn thực tế, đồng thời giảm phần giữ, tăng số đã xuất của kế hoạch và ghi XUAT. Vì vậy ngày tiêu hao phải gắn với **sự kiện xuất cho sản xuất**, không mặc định là ngày giao hàng.
- `StockAccountingService.record` dùng `ngay_kiem_ke = recorded or local_today()`. Luồng GIU/XUAT hiện không truyền ngày lịch sử; gọi API hôm nay cho kế hoạch cũ sẽ ghi ngày hôm nay. `thoi_gian` cũng mặc định thời điểm ghi hiện tại.
- `DeliveryService.receive` cộng số được chấp nhận nhập kho, tạo chi tiết phiếu và NHAP; ngày kiểm kê của NHAP được truyền từ ngày nhận thực tế. Cả nhận và xuất cập nhật snapshot mới nhất, không tự tạo snapshot cuối mỗi ngày.
- Import bán hàng gán cờ đã sản xuất cho đơn đã giao; đây không phải bằng chứng có xuất kho. 5099 đơn đã giao không có KHSX được sinh khi import.

Giả định nền đề xuất, **chưa áp dụng**: làm theo đơn; sản xuất 5099 đơn đã giao trong ngày bán, một dòng bán = một lô sản xuất; nhập đầu ngày, xuất sau đó. Ngày giao chỉ là mốc giao thành phẩm. Ví dụ MP50000000001 bán 01/01 nhưng giao 04/01: giả định xuất sản xuất 01/01, không dời xuất sang 04/01. Đây là quy ước mô phỏng do thiếu lịch sử, không suy ra được từ DB.

6 đơn chờ giao giữ nguyên, chưa mô phỏng sản xuất/tiêu hao trước 22/11. Nếu sau này cần giữ hàng cho chúng, GIU là nghiệp vụ riêng và không được ghi thành XUAT.

## 3. Phép tính BOM và các đơn đại diện thật

Đã gọi hàm thuần `QuyDoiBomService.per_product` trên danh mục đọc từ DB.

**Nhu cầu nguyên liệu i = Q × W / h × r_i**, trong đó Q là số sản phẩm, W là khối lượng thành phẩm kg, h là thu hồi và r_i là phối trộn. `h + hao_hut = 1`. Hao hụt đã nằm trong phép chia cho h, không nhân thêm `(1 + hao_hut)` hoặc ghi xuất hao hụt thêm lần nữa.

Code giữ nguyên liệu làm tròn **lên 0.01 theo nguyên liệu/kế hoạch**. Lượng xuất thực tế là đầu vào riêng và có thể ≤ lượng còn giữ. Cột làm tròn dưới đây chỉ là giả định xuất đủ phần giữ, không phải số xuất đã xảy ra.

| Đơn / sản phẩm | Phép tính tổng nguyên liệu kg | Chi tiết lý thuyết kg | Nếu giữ/xuất đủ làm tròn lên kg |
|---|---|---|---|
| MP50000000001, 16 × SP0001 | 16 × 0.25 / 0.85 = 4.705882353 | Robusta 85% = 4; Arabica 15% = 0.705882353 | Robusta 4.00; Arabica 0.71 |
| MP50000000004, 15 × SP0003 | 15 × 0.25 / 0.86 = 4.360465116 | Robusta 15% = 0.654069767; Arabica 85% = 3.706395349 | 0.66; 3.71 |
| MP50000000007, 25 × SP0005 | 25 × 0.25 / 0.85 = 7.352941176 | Robusta 100% | 7.36 |
| MP50000000010, 14 × SP0007 | 14 × 0.25 / 0.88 = 3.977272727 | Arabica 94% = 3.738636364; bơ 2% = 0.079545455; sữa 3% = 0.119318182; muối 1% = 0.039772727 | 3.74; 0.08; 0.12; 0.04 |
| MP50000000015, 9 × SP0002 | 9 × 0.25 / 0.85 = 2.647058824 | Robusta 20% = 0.529411765; Excelsa 80% = 2.117647059 | 0.53; 2.12 |

Với đơn 16 SP0001, thành phẩm 4 kg, nguyên liệu lý thuyết 4.705882353 kg, hao hụt quy đổi 0.705882353 kg đã được tính một lần. Nếu giữ đủ sau làm tròn, tổng giữ là 4.71 kg; phần chênh do làm tròn không được tự gọi là hao hụt vật lý bổ sung.

### Nhu cầu tổng hợp, chưa phải sổ kho

| Nguyên liệu | 5099 đã giao: lý thuyết kg | 5099: cộng lượng làm tròn từng đơn kg | 6 chờ giao: nhu cầu làm tròn kg |
|---|---:|---:|---:|
| NL0001 Robusta | 14925.433995 | 14935.71 | 27.25 |
| NL0002 Excelsa | 3722.588235 | 3726.09 | 0.00 |
| NL0003 Arabica | 14448.358343 | 14466.96 | 36.10 |
| NL0004 Bơ | 145.721591 | 149.56 | 0.35 |
| NL0005 Bột sữa | 218.582386 | 222.70 | 0.52 |
| NL0006 Muối | 72.860795 | 76.53 | 0.18 |
| Tổng | **33533.545346** | **33577.55** | **64.40** |

Chênh 44.004654 kg giữa lý thuyết và phương án làm tròn từng đơn là hệ quả cỡ lô/làm tròn, không cộng thêm vào 33577.55 lần nữa. Nếu gom sản xuất theo ngày/sản phẩm, tổng làm tròn sẽ khác; cần chọn đơn vị lô trước khi sinh dữ liệu.

## 4. Tách đơn đã giao và đơn chờ giao

- Đã giao: **5099 đơn, 115029 sản phẩm**. Cần lịch sử sản xuất giả lập nếu muốn quy đổi thành xuất kho; không coi cờ đã sản xuất do import gán là chứng từ.
- Chờ giao: **6 đơn, 221 sản phẩm**. Cả 6 KHSX khớp mã đơn, sản phẩm, số lượng; đều `CHO_SAN_XUAT`.

| Đơn | KHSX hiện có | Sản phẩm / số lượng | Trạng thái |
|---|---|---|---|
| MP50000005098 | KHSX0027 | SP0001 / 109 | CHO_SAN_XUAT |
| MP50000005101 | KHSX0028 | SP0007 / 61 | CHO_SAN_XUAT |
| MP50000005102 | KHSX0029 | SP0004 / 3 | CHO_SAN_XUAT |
| MP50000005103 | KHSX0030 | SP0004 / 2 | CHO_SAN_XUAT |
| MP50000005104 | KHSX0031 | SP0004 / 4 | CHO_SAN_XUAT |
| MP50000005105 | KHSX0032 | SP0006 / 42 | CHO_SAN_XUAT |

DB hiện có **0 dòng giữ nguyên liệu, 0 phiếu xuất, 0 biến động kho, 0 snapshot tồn kho**. Chưa có bằng chứng xuất thực tế cho bất kỳ đơn nào. Không có snapshot không có nghĩa tồn kho vật lý thực tế bằng 0; số dư thực tế hiện chưa được cung cấp.

## 5. Nhà cung cấp, giá, lead time và ngưỡng lưu

Đủ 9 mapping cho 6 nguyên liệu tới 4 NCC active. Đơn vị giá là VND/kg theo luồng mua hiện tại. Lead time trong code là số ngày lịch, chưa có lịch làm việc riêng.

| Nguyên liệu | NCC: giá VND/kg; lead time ngày | Ngưỡng an toàn / tối đa kg đã lưu |
|---|---|---|
| Robusta | NCC0001: 78000; 5. NCC0003: 80000; 6 | 35/220 tại 01/08 và 01/09/2026; 120/900 tại 19/09/2026 |
| Excelsa | NCC0001: 92000; 6. NCC0003: 95000; 7 | 15/100 |
| Arabica | NCC0002: 118000; 7. NCC0003: 120000; 8 | 40/220 |
| Bơ | NCC0004: 135000; 4 | 1/8 |
| Bột sữa | NCC0004: 88000; 4 | 1/10 |
| Muối | NCC0004: 12000; 3 | 1/4 |

Ngoài Robusta, ngưỡng có hai mốc 01/08 và 01/09/2026 với cùng giá trị. Không có chứng cứ ngưỡng đó đã áp dụng năm 2025. Không có MOQ, kích thước bao/lô/bội số mua, lịch sử biến động giá, lead time thực nhận hoặc chứng từ chất lượng. Các tỷ lệ chất lượng/giao đủ/đúng hạn trong mapping là khai báo, không phải KPI thực tế từ phiếu nhận. Tồn/book/xuất trong mapping là cung ứng khai báo, không phải tồn doanh nghiệp hoặc tổng khả năng cung cấp cho cả 2025–2026.

Giả định nền có thể chọn: mua kg với bước 0.01, không MOQ; dùng giá và lead time khai báo cố định; nhận đủ/đạt chất lượng/đúng hạn 100%; không điều chỉnh kho. Sau khi kịch bản nền cân đối mới thêm kịch bản trễ/thiếu/lỗi và nguồn dự phòng. Chưa chọn NCC hoặc điền giả định nào vào DB.

## 6. Đề xuất tồn đầu, mua/nhập, xuất và tồn cuối

### Cách triển khai về nghiệp vụ

1. Chốt giả định lịch/cỡ lô sản xuất; chỉ đưa 5099 đơn đã giao vào tiêu hao quá khứ. 6 đơn chờ chỉ là nhu cầu chưa tiêu hao. Không đọc file holdout.
2. Ghi nhận đầu kỳ trước lần xuất đầu tiên ngày 01/01/2025. Chốt số dư và ngưỡng theo nguyên liệu, lý do/người thao tác; không cộng lại đầu kỳ khi tổng ledger đã gồm TON_DAU_KY.
3. Lập đơn mua có ngày đặt, lead time và lịch nhận rõ ràng. Mỗi đợt nhập chỉ cộng **số được chấp nhận**, không cộng toàn bộ số đặt/số giao nếu có từ chối.
4. Xuất gắn lô/KHSX và đơn nguồn; kiểm tra tồn khả dụng trước giữ, tồn/giữ trước xuất. NHAP, GIU, XUAT và số dư ghi một lần trong transaction; không cộng/trừ thủ công lần nữa sau service.
5. Đóng ngày theo thứ tự sự kiện. Không tạo snapshot cuối kỳ rồi cộng lại phiếu quá khứ. Kiểm tra `ton_truoc`, `ton_sau`, số giữ và số dư chuyển ngày, không chỉ tổng cuối kỳ.
6. Đối chiếu từng nguyên liệu và ngày: **đầu ngày + nhập chấp nhận − xuất + điều chỉnh tăng − điều chỉnh giảm = cuối ngày**; cuối ngày trước = đầu ngày sau. GIU/hủy giữ chỉ tác động khả dụng, không đi vào nhập/xuất vật lý.

### Một phép cân đối thử — chưa phải dữ liệu được chọn

Để có số tham chiếu kiểm tra, giả sử dùng ngưỡng mới nhất cho toàn kỳ, mỗi đơn đã giao là một lô, xuất đủ lượng giữ làm tròn lên, không điều chỉnh. Chọn tồn cuối mục tiêu **an toàn + nhu cầu 6 đơn chờ** nhưng không ghi xuất/giữ cho 6 đơn này. Các đơn chờ đã nằm trong dữ liệu đến 22/11, không phải file holdout.

Đầu kỳ thử = min(tối đa, nhu cầu trong L ngày đầu + an toàn), với L là lead time lớn nhất của mapping đang dùng. Tổng nhập được suy ra từ cân đối, chưa có đợt mua/phiếu nào được sinh.

| Nguyên liệu | Đầu kỳ thử kg | Tổng nhập chấp nhận suy ra kg | Tổng xuất giả định kg | Cuối 22/11 mục tiêu kg |
|---|---:|---:|---:|---:|
| Robusta | 276.13 | 14806.83 | 14935.71 | 147.25 |
| Excelsa | 55.28 | 3685.81 | 3726.09 | 15.00 |
| Arabica | 220.00 | 14323.06 | 14466.96 | 76.10 |
| Bơ | 1.87 | 149.04 | 149.56 | 1.35 |
| Bột sữa | 2.29 | 221.93 | 222.70 | 1.52 |
| Muối | 1.32 | 76.39 | 76.53 | 1.18 |
| Tổng | **556.89** | **33263.06** | **33577.55** | **242.40** |

Ví dụ Robusta: `276.13 + 14806.83 − 14935.71 + 0 = 147.25 kg`. Cả 6 dòng cân đối đúng. Không thể suy một tồn cuối duy nhất từ bán hàng khi thiếu tồn đầu và nhập thực tế; 242.40 kg chỉ là mục tiêu trong kịch bản này.

**Điểm cần chọn:** Arabica cần 210.31 kg cho 8 ngày đầu. Cộng an toàn 40 thành 250.31, vượt mức tối đa 220. Phương án thử giới hạn đầu kỳ ở 220 nên vẫn không âm nhưng có thể dưới mức an toàn trong giai đoạn khởi động. Nếu bắt buộc luôn giữ an toàn 40 thì cần đơn đặt trước kỳ đang về hoặc chính sách khác; không tự nâng tối đa.

### Điều kiện đủ để không âm theo thời gian

Đã tính nhu cầu từng ngày theo giả định sản xuất ngày bán và kiểm tra các điều kiện đủ sau, **chưa sinh lịch giao dịch**:

- Đầu kỳ thử bao phủ tổng nhu cầu L ngày đầu, không vượt tối đa.
- Sau giai đoạn đó, trước xuất ngày t, nhập `Q_t = max(0, D_t + S − B_trước_nhập)`, trong đó D_t là nhu cầu đã làm tròn của 5099 đơn đã giao ngày t. Xuất chỉ sau nhập; ngày đặt = ngày nhận − lead time NCC. Có thể nhóm các dòng cùng NCC/ngày thành một đơn/đợt.
- Sau xuất, tồn ≥ S. Trong ngày, tồn sau nhập đủ cho toàn bộ D_t nên từng lần xuất không âm. Điều kiện `D_t + S ≤ M` đạt cho cả 6 nguyên liệu trên toàn lịch tính.
- Cuối 22/11 chỉ tăng mục tiêu tồn thêm nhu cầu 6 đơn chờ; không xuất cho chúng. Các mục tiêu cuối bảng đều ≤ M. Ngày 22/11 không có đơn đã giao sau lần sửa trạng thái, nên trong giả định này không có xuất hoàn thành ngày đó.

| Nguyên liệu | L ngày | Nhu cầu L ngày đầu kg | Nhu cầu ngày cao nhất kg | S + nhu cầu ngày cao nhất kg | M tham chiếu kg |
|---|---:|---:|---:|---:|---:|
| Robusta | 6 | 156.13 | 75.01 | 195.01 | 900 |
| Excelsa | 7 | 40.28 | 33.66 | 48.66 | 100 |
| Arabica | 8 | 210.31 | 76.52 | 116.52 | 220 |
| Bơ | 4 | 0.87 | 1.00 | 2.00 | 8 |
| Bột sữa | 4 | 1.29 | 1.51 | 2.51 | 10 |
| Muối | 3 | 0.32 | 0.51 | 1.51 | 4 |

Đây là cách dựng **bộ test cân đối từ nhu cầu lịch sử đã biết**. Lên lịch ngược theo D_t và cả mục tiêu cuối kỳ có sử dụng thông tin nhìn lại trong tập 01/01/2025–22/11/2026; không được trình bày như thành tích của thuật toán mua dự báo không biết tương lai. Nếu kiểm thử chính sách mua có tính nhân quả, phải dùng tín hiệu có tại ngày đặt, bổ sung cách xử lý đột biến và kiểm lại không âm; không dùng holdout hoặc điều chỉnh kho tùy ý để che thiếu hàng.

Mức mua trên chỉ là tổng lượng chấp nhận. Nếu có hàng không đạt, tổng giao/đặt có thể lớn hơn; chỉ phần chấp nhận làm tăng tồn. Nếu có MOQ/bội số bao thì phải làm lại cân đối và lịch, không dùng nguyên bảng trên.

## 7. Giới hạn code cần xử lý trước khi ghi lịch sử

1. Luồng xuất hiện chưa nhận ngày lịch sử; phải thiết kế cơ chế nạp có ngày nghiệp vụ và thứ tự sự kiện, giữ các bất biến/idempotency, không tắt kiểm tra hoặc đổi đồng hồ hệ thống. Phải thống nhất `ngay_kiem_ke` và `thoi_gian` để UI không sắp lịch sử theo UUID/thời điểm tạo hàng loạt.
2. 5099 đơn đã giao chưa có KHSX. Nếu tái hiện đầy đủ luồng giữ/xuất theo kế hoạch, cần tạo kế hoạch lịch sử và có thể bổ sung liên kết `ma_ke_hoach_nguon`; không import lại hoặc đổi trạng thái/ngày/giá bán. Giữ nguyên 6 kế hoạch chờ hiện có.
3. DB hiện có CHECK KHSX chỉ cho `CHO_SAN_XUAT`. Muốn ghi trạng thái kế hoạch lịch sử đã hoàn thành phải xử lý constraint/code bằng thay đổi riêng được duyệt; không đánh dấu kế hoạch chờ là đã tiêu hao để lách.
4. Excel đơn mua hiện ép ngày đặt bằng ngày chạy (`order_date = today()`). Không dùng nguyên chức năng đó để kỳ vọng nhận được ngày đặt năm 2025. Service đơn mua có trường ngày đặt; cần chọn loader/lối vào có hỗ trợ lịch sử và đúng snapshot giá.
5. Excel nhận hàng `LICH_SU` hiện **chỉ phục vụ đánh giá NCC**, không tạo kho. Không dùng nó rồi cộng kho lần hai như cùng một phiếu. Nếu cần chuỗi doanh nghiệp, phải có đơn mua/nhận thực tế/liên kết NHAP đầy đủ.
6. Nhu cầu nguyên liệu từ dự báo hiện trừ toàn bộ hàng đang về của đơn DA_DUYET, chưa lọc ngày về. Nếu sau này buộc đi qua luồng dự báo→đề xuất, cần kiểm lại điều kiện hàng về/tối đa cho nhiều đợt gối đầu. Kịch bản cân đối vật lý ở trên không chứng minh mọi đề xuất mua trong luồng đó tự động được chấp nhận.

## 8. Dữ liệu hệ thống và dữ liệu phải giả lập

| Lấy từ hệ thống | Phải giả lập/chốt hoặc cung cấp thêm |
|---|---|
| Mã đơn, sản phẩm, số lượng, ngày bán, trạng thái; 6 KHSX chờ | Ngày/giờ sản xuất, lô sản xuất và thực xuất của 5099 đơn |
| Khối lượng, BOM, phối trộn, thu hồi/hao hụt hiện tại | BOM hiện tại có áp dụng cố định cho cả 2025–2026 không |
| Mã nguyên liệu/NCC active, mapping, giá và lead time khai báo | Lịch sử giá/lead time; phân bổ NCC, MOQ/quy cách mua, năng lực bổ sung nguồn cung theo thời gian |
| 13 bản ghi ngưỡng tồn đã lưu | Mốc áp dụng ngưỡng từ năm 2025, tồn đầu kỳ, hàng đặt trước kỳ đang về, tồn cuối mục tiêu |
| Luồng tính và bất biến kho của code | Lịch đặt/duyệt/nhận, số giao/đạt/lỗi/chấp nhận, sự kiện thiếu/trễ và lý do |

Kịch bản nền đề xuất không điều chỉnh kho. Kiểm kê/điều chỉnh chỉ có khi có lý do kịch bản riêng; không dùng điều chỉnh để sửa lỗi tổng hợp, làm tròn hoặc tính hao hụt hai lần.

## 9. Đề xuất cấu trúc Excel

Chỉ đề xuất schema bên dưới; **chưa tạo workbook chứa giao dịch**. Nên dùng mã tham chiếu ngoài và `run_id`, để loader ánh xạ sang PK thực tế, không tự đoán mã đơn mua/phiếu/KHSX hoặc reset sequence.

| Sheet | Mỗi dòng và các cột chính đề xuất |
|---|---|
| `GiaDinh` | `run_id`, cutoff, nguồn dữ liệu, phiên bản BOM, quy tắc ngày SX/lô/làm tròn/giá/lead/MOQ, chính sách ngưỡng; phân biệt nguồn DB với giả lập |
| `TonDauKy` | Một dòng/nguyên liệu: mốc đầu kỳ, mã NL, đơn vị, tồn thực tế, đã giữ ban đầu, an toàn, tối đa, lý do, ghi chú nguồn/giả định |
| `DonMua` | Header: mã đơn tham chiếu, NCC, ngày đặt, dự kiến nhận, trạng thái/phê duyệt, người thao tác; tách ngày nghiệp vụ với thời điểm nạp dữ liệu |
| `ChiTietDonMua` | Mã đơn tham chiếu + NL, lượng đặt, đơn vị mua, giá VND/đơn vị và thành tiền; khóa không trùng dòng NL trong đơn |
| `NhanHang` | Mã phiếu tham chiếu, mã đơn, đợt, NCC, ngày/giờ nhận, NL, lượng đặt/giao/đạt/không đạt/chấp nhận, đơn vị, giá snapshot, hoàn tất, lý do/ghi chú, `request_id` |
| `SanXuat_XuatKho` | Mã lô/KHSX tham chiếu, mã đơn bán + SP, BOM, số SP, ngày/giờ SX/xuất, NL, lượng BOM chưa làm tròn, lượng giữ/lượng xuất theo đơn vị, chênh làm tròn, trạng thái, `request_id` |
| `SoKho` | Từng sự kiện theo thứ tự: NL, ngày/giờ, loại, tham chiếu chứng từ, tăng/giảm hoặc lượng có dấu, tồn trước/sau, giữ trước/sau, lý do, người thao tác, cờ giả lập |
| `DoiChieu_NXT` | Theo ngày/NL: đầu, nhập chấp nhận, xuất SX, điều chỉnh ±, cuối, đã giữ/khả dụng, chênh phương trình; thêm tổng kỳ và dòng chốt 22/11 |
| `KiemTra` | Tổng dòng/đơn, tham chiếu lỗi, tồn âm theo sự kiện, vượt giữ/tối đa, chênh ngày liền kề, trùng request, lệch BOM, 6 đơn chờ có phát sinh xuất sai không |

Nếu cần tương thích báo cáo NCC hiện có, có thể xuất thêm sheet riêng `LichSuGiaoHang` đúng 16 cột:

`ma_don_cu, ma_ncc, lan_giao, ngay_dat, ngay_du_kien, ngay_nhan, ma_nguyen_lieu, so_luong_dat, so_luong_giao, so_luong_dat_chat_luong, so_luong_khong_dat, so_luong_chap_nhan, hoan_tat, ly_do, ghi_chu, don_gia_mua`.

Sheet tương thích đó chỉ nhập bằng luồng KPI lịch sử, không làm tồn kho tăng. Cần chọn rõ đường nhập để một bộ phiếu không bị nạp hai lần thành hai nguồn bằng chứng.

## 10. Kết luận và bằng chứng

Trước khi sinh bộ dữ liệu cần chốt: phạm vi BOM và lịch hiệu lực; ngày/cỡ lô sản xuất; cách làm tròn/thực xuất; tồn đầu và chính sách ngưỡng (đặc biệt Arabica); MOQ/giá/lead/NCC; kịch bản nhận đủ hay thiếu/trễ; mục tiêu cuối 22/11; cách xử lý loader ngày lịch sử và constraint KHSX. Không có lý do tạo xuất cho 6 đơn chờ ở bước này.

Đã đủ để tính nhu cầu và xây dựng phương án mô phỏng có kiểm soát; **chưa sinh hoặc nhập lịch sử mua/nhập/xuất/tồn**. Phương trình tổng và điều kiện đủ không âm trong kịch bản thử đều được tính kiểm tra, không thay cho việc kiểm từng phiếu khi triển khai sau này.

Bằng chứng: `backend/reports/material_history_analysis_20261122_213012/` gồm `source_snapshot.json`, `result.json`, `calculations.json`, `illustrative_balance.json`, `conditional_feasibility_checks.json`, `database_before.json`, `database_after.json`, `database_content_unchanged.json`.

Mọi truy vấn DB chạy READ ONLY. Nội dung 14 bảng dùng trong phân tích, gồm toàn bộ bán hàng/KHSX/BOM/NCC/kho, được đọc lại so với snapshot và khớp; kiểm kê/fingerprint danh mục trước/sau cũng khớp. Không có giao dịch mới hoặc thay đổi dữ liệu trong lần làm việc này.
