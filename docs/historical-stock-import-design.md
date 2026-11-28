# Thiết kế nạp lịch sử kho mô phỏng — phạm vi thử DB tạm

Đây là thiết kế tại mốc thử DB tạm. Sau khi người dùng cho phép triển khai, đã dùng cùng migration/thuật toán với chốt xác nhận DB dự án tường minh; xem `docs/historical-stock-live-result-20261123.md` cho kết quả thực tế và backup mới.

## Quyết định trước khi áp dụng migration

Không tạo 5.099 KHSX; không thay đổi CHECK trạng thái KHSX và không sửa 5.105 dòng bán hàng hoặc 6 KHSX chờ. Lỗi chuyển đơn chờ thành đã giao nằm ngoài phạm vi.

Đã so sánh ba phương án:

1. Nới FK KHSX của bảng phiếu xuất hiện tại, thêm nguồn và CHECK phân nhánh: ít bảng mới nhưng thay đổi hợp đồng dữ liệu của phiếu thông thường và tất cả nơi sử dụng model đó.
2. Chỉ ghi movement XUAT với tham chiếu dạng chuỗi: không đổi schema nhưng thiếu đầu phiếu, chi tiết phiếu và ràng buộc liên kết.
3. **Chọn hai bảng lịch sử độc lập**, đầu phiếu + chi tiết; không thay đổi bảng/model phiếu xuất hiện tại. Đây là phạm vi thay đổi nhỏ nhất giữ nguyên hợp đồng của luồng thông thường và vẫn có FK từ phiếu lịch sử đến bán hàng, nguyên liệu, movement.

Migration được chuẩn bị tại `database/migrations/20261122_historical_stock_issues.sql`, chỉ tạo `phieu_xuat_lich_su`, `chi_tiet_phieu_xuat_lich_su`, một index ngày và đăng ký version. Không tự chạy khi startup. Chỉ chạy migration này trên database tạm trong bước được phép.

Đầu phiếu lịch sử lưu mã bộ dữ liệu, SHA256 Excel, mã lô, FK dòng bán hàng, ngày/giờ nghiệp vụ, người nạp và thời điểm nạp thực tế. Mã đơn và sản phẩm lấy từ dòng bán hàng liên kết, không sao chép thành một bản lịch sử bán hàng thứ hai. Unique theo bộ dữ liệu + mã lô và bộ dữ liệu + dòng bán hàng bảo vệ chính sách một đơn/dòng một lô của file này. Chi tiết lưu nguyên liệu, lượng thực xuất và FK unique tới movement. `phieu_xuat_nguyen_lieu.ma_ke_hoach` vẫn NOT NULL và FK KHSX như cũ.

## Hợp đồng nạp

- Chỉ nhận đúng workbook đã kiểm tra, SHA256 `507f61230f74f7f336df982693e30c89ff56aead1b0021d51dcb0320a5bb3dc5`. Đọc header, kiểu ô, nguồn bán hàng/BOM/NCC/giá/lead time và đối chiếu toàn bộ trước khi ghi; không dùng holdout 23–30/11.
- Chỉ ghi dữ liệu mô phỏng; 5.099 đầu phiếu lịch sử, 9.654 dòng thực xuất. Không gọi reserve/issue/cancel của luồng KHSX.
- **Không nạp GIU/HUY_GIU**: lịch sử đã hoàn tất, không có giữ đang mở. Book bằng 0. Dữ liệu giữ/làm tròn trong Excel chỉ là bằng chứng tính toán. Physical ledger giữ đúng TON_DAU_KY/NHAP/XUAT: 12.495 movement thay vì toàn bộ 26.575 sự kiện có giữ của Excel.
- Đơn mua tạo/duyệt và nhận qua service hiện có trong savepoint thuộc outer transaction. Chỉ `receive()` cộng kho và ghi NHAP. Không gọi import LICH_SU và không cộng thêm NHAP từ sheet SoKho. Mã ngoài ánh xạ qua metadata đơn mua và mã yêu cầu nhận ổn định.
- Tồn đầu kỳ và XUAT có một đường ghi movement/cập nhật tồn trong chương trình lịch sử. Dùng lượng thực xuất của file, không xuất lượng giữ làm tròn lên; không thêm hao hụt.
- Chuyển tiếp snapshot đầu mỗi ngày rồi cập nhật theo sự kiện; bản ghi ngày kết thúc là cuối ngày. Không sinh KIEM_KE để tạo snapshot. Ngưỡng lấy từ sheet nguồn theo ngày hiệu lực; không tự nâng tối đa.
- UUID xác định theo namespace/bộ dữ liệu/loại/mã ngoài/nguyên liệu; khóa advisory khi nạp. Toàn bộ lô nạp nằm trong một transaction; mọi lỗi rollback toàn bộ. Lần chạy lại cùng nguồn phải kiểm tra tất cả phiếu, movement và snapshot, rồi trả NOOP; nguồn khác hoặc dữ liệu hiện có không khớp bị từ chối.
- Chương trình chạy thử có chốt cứng chỉ nhận database tạm tên `milano_history_trial_*`. Không có cờ ghi DB dự án trong lần triển khai này.
- Tầng nạp kiểm tra bắt buộc Session nối qua `create_savepoint` vào transaction ngoài đang mở; từ chối cách gọi có thể làm service mua hàng commit từng phần. Worker chạy bằng entrypoint Python của container tạm, không khởi động ứng dụng/backend startup.

## Màn hình và đọc dữ liệu

Bổ sung API GET phiếu xuất lịch sử và drawer chỉ xem tại màn hình tồn kho. Khi database chưa có migration, API trả danh sách rỗng để code có thể được chuẩn bị mà không ép migrate DB thật. API không có thao tác sản xuất hoặc xuất lại cho phiếu lịch sử. Lịch sử nhận và tồn kho dùng màn hình/API sẵn có.

## Kiểm thử bắt buộc

Khôi phục backup mới vào clone, xác nhận fingerprint nội dung bằng nguồn; trình bày thiết kế này trước khi chạy migration trên clone. Nạp đủ workbook, so từng ngày/nguyên liệu với 4.146 dòng DoiChieuNgay, đối chiếu giá/quantity/receipt ↔ NHAP, phiếu lịch sử ↔ XUAT, thứ tự vật lý từ SoKho sau khi bỏ GIU/HUY_GIU, ngưỡng sự kiện và tồn cuối. Chạy lại phải không thay đổi bất kỳ dòng nào. Kiểm tra constraint FK thông thường còn bắt buộc; phiếu lịch sử sai nguồn bị FK từ chối. Kiểm tra rollback lỗi giữa chừng; các sequence trên clone có thể tăng dù rollback vì PostgreSQL không rollback nextval.

## Rollback

Kết quả thử đầy đủ ngày 23/11/2026: xem `docs/historical-stock-trial-result-20261123.md`; clone đã nạp đủ, chạy lại NOOP, 4.146 dòng ngày và 12.495 movement khớp. DB thật chưa áp dụng migration hoặc nạp lịch sử.

Chưa có thao tác lên DB thật. Clone có thể giữ lại để xem; muốn quay về trước thử nghiệm, khôi phục backup vào một database tạm mới. Không rollback bằng cách xóa bán hàng hoặc xóa KHSX. Migration nằm trong transaction; nạp cũng atomic. Nếu sau này được phép nạp thật và cần khôi phục, ưu tiên restore backup đầy đủ vào DB khác để xác minh rồi mới quyết định chuyển kết nối; không tự phục hồi đè lên DB đang sử dụng. Muốn gỡ schema lịch sử, phải xử lý dữ liệu/FK theo kế hoạch riêng; không chạy DROP trong công cụ nạp.
