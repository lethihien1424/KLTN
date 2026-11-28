# Kết quả dọn dữ liệu nghiệp vụ ngày 22/11/2026

Đã hoàn tất trên database dự án khóa luận `milano_coffee` lúc **20:15:35, giờ Việt Nam**. Phạm vi và số dòng trước khi dọn khớp tài liệu đã duyệt; không có chênh lệch. Chưa import, seed hoặc sinh dữ liệu mới.

## Xác minh và sao lưu

- Đối chiếu Docker Compose với đúng workspace `E:\KLTN\Lan2\KLTN`, kết nối hiệu lực của backend, tên database và PostgreSQL cluster ID. Backend/frontend được dừng trước backup; không còn kết nối client khác vào database nguồn.
- Backup PostgreSQL custom-format: `backend/reports/thesis_cleanup_20261122_run01/before.dump` (**154652 byte**).
- SHA-256: `c6f88570a479f0743bdfb34ecd954322b601c499f377b665e5c3c6c2e8a3519f`; metadata nguồn và checksum trong `before.dump.json` cùng thư mục.
- Baseline mới: `backend/reports/thesis_cleanup_20261122_run01/baseline.json`.
- Ngưỡng tồn kho lưu riêng: `backend/reports/thesis_cleanup_20261122_run01/stock_configuration.json`, **13 bản ghi lịch sử của 6 nguyên liệu**, giữ nguyên ngày, tồn an toàn, tồn tối đa và trạng thái. Database có 8 nguyên liệu; 2 nguyên liệu chưa có snapshot trong dữ liệu cũ, không tự bổ sung ngưỡng.
- Snapshot đối chiếu toàn bộ nội dung (chỉ lưu số dòng/hash, không xuất dữ liệu tài khoản), schema, constraints, trigger và sequence: `before_snapshot.json`.

## Thử nghiệm bản sao

Backup đã khôi phục thành công vào `milano_coffee_cleanup_trial_20261122_201358` và được giữ lại để kiểm tra.

Lần đối chiếu đầu tiên dừng trước khi xóa vì database tạm mặc định UTC trong khi nguồn dùng `Asia/Ho_Chi_Minh`; chuỗi JSON của timestamp có múi giờ khác nhau. Ngoài ra pg_dump/restore viết lại một số CHECK constraint bằng cách ép từng phần tử varchar sang text thay vì ép toàn bộ mảng; giá trị và thứ tự tập cho phép không đổi.

Đã đặt cùng timezone cho các phiên kiểm tra và chỉ chuẩn hóa đúng biểu diễn ép kiểu mảng literal nêu trên. Không thay đổi schema hoặc dữ liệu nguồn để xử lý khác biệt này. Metadata thô của hai bên vẫn lưu trong các snapshot.

Sau đó đối chiếu toàn bộ dữ liệu khôi phục, sequence, schema, trigger và ràng buộc đạt. Chạy **nguyên script SQL đã duyệt** trên bản sao và hậu kiểm đạt; xác minh database nguồn vẫn nguyên vẹn trước khi cho phép bước dọn thật. Bằng chứng trong `trial_restored_snapshot.json`, `trial_baseline.json`, `trial_clean.log`, `trial_result.json`.

## Kết quả thực tế trên database nguồn

Đã xóa **937 dòng trong 17 bảng giao dịch**, **77 dòng nhật ký giao dịch**, cập nhật 5 hồ sơ nhà cung cấp để 3 trường KPI đều NULL. Tổng số dòng xóa vật lý là **1014**.

| Bảng giao dịch | Trước | Sau |
|---|---:|---:|
| `lich_su_tieu_thu` | 604 | 0 |
| `ke_hoach_san_xuat` | 26 | 0 |
| `lich_su_du_bao` | 5 | 0 |
| `chi_tiet_lich_su_du_bao` | 148 | 0 |
| `danh_gia_mo_hinh` | 58 | 0 |
| `de_xuat_nhap_hang` | 7 | 0 |
| `chi_tiet_de_xuat_nhap_hang` | 7 | 0 |
| `xac_nhan_cung_ung` | 6 | 0 |
| `don_mua_nguyen_lieu` | 7 | 0 |
| `chi_tiet_don_mua` | 8 | 0 |
| `purchase_excel_import` | 0 | 0 |
| `phieu_nhan_nguyen_lieu` | 19 | 0 |
| `chi_tiet_phieu_nhan_nguyen_lieu` | 23 | 0 |
| `phieu_xuat_nguyen_lieu` | 0 | 0 |
| `giu_nguyen_lieu_san_xuat` | 0 | 0 |
| `giao_dich_ton_kho` | 6 | 0 |
| `ton_kho_nguyen_lieu` | 13 | 0 |

Hậu kiểm đạt:

- Cả 17 bảng giao dịch rỗng; không còn tồn đầu kỳ, snapshot, giữ/xuất kho hoặc biến động kho cũ trong các bảng doanh nghiệp.
- `nha_cung_cap`: còn đủ 5 dòng, các cột danh mục nguyên vẹn; `diem_dieu_kien_thuong_mai`, `ty_le_giao_dung_han_thuc_te`, `ty_le_giao_du_thuc_te` đều NULL.
- `nhat_ky_hoat_dong`: **207 → 130**, đúng 77 dòng thuộc phạm vi giao dịch bị xóa. Nội dung 130 dòng giữ lại khớp trước khi dọn.
- **18 bảng giữ nguyên** khớp fingerprint nội dung: tài khoản, RBAC, sản phẩm, nguyên liệu, BOM, thu hồi/hao hụt, ngày lễ, khuyến mãi, lý do và metadata migration. Còn 7 tài khoản, 7 sản phẩm, 8 nguyên liệu, 8 công thức, 15 chi tiết công thức.
- Cả 9 mapping `nguyen_lieu_nha_cung_cap` giữ nguyên toàn bộ nội dung, gồm dữ liệu cung ứng khai báo theo phạm vi đã duyệt.
- Kiểm tra **59 khóa ngoại** không có dữ liệu mồ côi.
- Schema, constraint và trigger của database nguồn không thay đổi; **20 sequence** giữ nguyên `last_value` và `is_called`. Không DROP/TRUNCATE/ALTER schema, không reset ID, không chạy seed.
- Transaction dọn database nguồn đã COMMIT. `live_result.json` ghi trạng thái `PASS`, chi tiết truy vấn hậu kiểm và snapshot sau dọn; `state.json` ghi cả thử nghiệm và dọn thật `PASS`.

## File và lệnh tái kiểm tra

Tất cả bằng chứng và backup nằm tại `backend/reports/thesis_cleanup_20261122_run01/`. Thư mục reports đang được Git bỏ qua theo cấu hình có sẵn; các file vẫn tồn tại trong workspace.

Lệnh chỉ đọc để kiểm tra lại:

```powershell
python backend/scripts/thesis_db_cli.py verify --docker --baseline backend/reports/thesis_cleanup_20261122_run01/baseline.json
```

Script điều phối có các giai đoạn độc lập: `backend/scripts/execute_thesis_cleanup.py`. Không chạy lại prepare/trial/live của lần thực hiện đã hoàn tất; guard từ chối dọn thật lần thứ hai và từ chối nếu nguồn khác baseline. Các hash của CLI và ba file SQL đã dùng lưu trong `state.json`.

Muốn khôi phục backup, tạo một database trống có tên khác và dùng lệnh restore trong tài liệu phạm vi với đường dẫn backup thực tế ở trên. Backup đã được chứng minh khôi phục được qua bản thử; chưa khôi phục đè database nguồn.

## Trạng thái sẵn sàng cho bước tiếp theo

Backend/frontend **đang dừng**, PostgreSQL vẫn chạy. Không tự khởi động lại backend hoặc chạy startup/seed; giữ nguyên trạng thái bảo trì để chuẩn bị import. Database tạm đã dọn được giữ lại, không tự xóa database.

Bước tiếp theo có thể import lịch sử bán hàng và thiết kế tồn đầu kỳ/nhập mua/xuất kho theo luồng code, áp dụng lại ngưỡng từ baseline sau khi chọn mốc lịch sử phù hợp. Chưa import bất kỳ file Excel nào. File 01/01/2025–22/11/2026 và file 23–30/11/2026 vẫn tách riêng; holdout không đưa vào huấn luyện đến ngày 22/11/2026.
