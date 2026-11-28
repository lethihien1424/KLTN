# Chuẩn bị thay dữ liệu nghiệp vụ kiểm thử khóa luận

Trạng thái khi lập tài liệu phạm vi: đã đọc source và kiểm tra database bằng transaction READ ONLY ngày 22/11/2026; lúc đó chưa xóa, seed, import, tạo dữ liệu mới, sao lưu hay khôi phục.

Cập nhật sau khi người dùng phê duyệt: đã backup, khôi phục và thử dọn trên bản sao, sau đó dọn database thật và hậu kiểm PASS ngày 22/11/2026. Xem [kết quả thực hiện](thesis-data-reset-result-20261122.md). Số liệu bên dưới là phạm vi trước khi dọn đã được duyệt, không phải số dư hiện tại.

## Database và môi trường đã xác minh

- PostgreSQL **16.15**, container `milano_postgres`, database `milano_coffee`, schema `public`; 38 bảng thường, không có view/materialized view trong schema đã kiểm tra.
- Backend FastAPI dùng SQLAlchemy ORM, driver thực tế `psycopg2` (`backend/src/core/database.py` chuyển URL psycopg sang psycopg2).
- Backend đang chạy kết nối `postgres:5432/milano_coffee`; Docker công bố cổng 5432 trên máy host. Đã đối chiếu **database + cluster ID** giữa kết nối thực tế của backend và container PostgreSQL.
- Đây là Docker Compose của workspace này, có `--reload`, volume source và các cổng local: dấu hiệu môi trường phát triển. **Không có nhãn môi trường đủ chắc chắn để kết luận development/test/production.**
- File `backend/.env` đã có thay đổi trước phiên làm việc. Không sửa file này. Kết nối psql từ host bằng cấu hình file hiện tại thất bại; vì vậy các lệnh đã chuẩn bị dùng `--docker`, lấy cấu hình hiệu lực bên trong container. Không in mật khẩu, token hoặc URL kết nối.
- Schema gốc: `database/init/01_milano_coffee_postgresql.sql`.
- Seed hiện có: `database/init/02_import_dl.sql` tạo tài khoản mẫu; `03_add_user_contact_fields.sql` bổ sung dữ liệu tài khoản. Không chạy lại các file này.
- Migration SQL viết tay trong `database/init/migrations/` và `database/migrations/`; bảng `schema_migrations` hiện có 5 dòng, không chứng minh tất cả migration trong repo đã được ghi nhận.
- Có `backend/alembic.ini` rỗng; không thấy chuỗi revision Alembic hoạt động. Startup trong `backend/src/main.py` gọi `Base.metadata.create_all` và các hàm nâng schema kho/nhận hàng/số phiếu. Script bảo trì không import startup, không chạy migration, không gọi seed.
- Các script `apply_delivery*_migration.py`, `export_*_migration.py`, `backup_inventory_migration_state.py` có thể ghi schema/metadata. Không sử dụng chúng để dọn dữ liệu. Các script test isolated có thể tạo dữ liệu kiểm thử; không chạy trong quy trình này.

Báo cáo metadata: `backend/reports/thesis_database_inspection.json` chứa bảng, cột, FK, trigger, nhóm audit và số dòng; không xuất bản ghi tài khoản hay thông tin đăng nhập.

## Phân loại toàn bộ 38 bảng

Số dòng dưới đây là ảnh chụp tại thời điểm kiểm tra; cần chạy counts mới khi thực sự dọn.

### Giữ nguyên nội dung: 18 bảng

| Nhóm | Tên bảng thực tế (số dòng) |
|---|---|
| Tài khoản, phiên đặt lại mật khẩu | `users` (7), `password_reset_requests` (0) |
| Vai trò, quyền | `roles` (9), `permissions` (61), `role_permissions` (121) |
| Nhóm phân quyền | `nhom_quyen` (1), `nhom_quyen_vai_tro` (1), `chi_tiet_nhom_quyen` (102) |
| Sản phẩm, nguyên liệu | `san_pham` (7), `nguyen_lieu` (8) |
| BOM, phối trộn, thu hồi, hao hụt | `cong_thuc` (8), `chi_tiet_cong_thuc` (15) |
| Lịch và khuyến mãi | `ngay_le` (6), `chuong_trinh_khuyen_mai` (0), `chi_tiet_ctkm` (0) |
| Lý do, cấu hình áp dụng | `ly_do` (9), `ly_do_chuc_nang` (21) |
| Lịch sử schema | `schema_migrations` (5) |

Đơn vị tính là cột `don_vi_do_luong` của sản phẩm/nguyên liệu, không có bảng đơn vị tính riêng. Tỷ lệ phối trộn nằm trong `chi_tiet_cong_thuc.ty_le_phoi_tron`; thu hồi và hao hụt trong `cong_thuc.he_so_thu_hoi`, `cong_thuc.ty_le_hao_hut`.

Giữ chương trình khuyến mãi vì là cấu hình lịch và biến giải thích của mô hình; hiện hai bảng đều trống. Không tự tạo lịch khuyến mãi từ file holdout.

### Xóa toàn bộ: 17 bảng

| Bảng thực tế | Số dòng | Vai trò |
|---|---:|---|
| `lich_su_tieu_thu` | 604 | Dòng bán hàng, đồng thời chứa mã đơn và chi tiết sản phẩm |
| `ke_hoach_san_xuat` | 26 | Kế hoạch sản xuất gắn với dòng bán hàng |
| `lich_su_du_bao` | 5 | Lần chạy và metadata dự báo |
| `chi_tiet_lich_su_du_bao` | 148 | Chi tiết dự báo sản phẩm/nguyên liệu |
| `danh_gia_mo_hinh` | 58 | Kết quả đánh giá mô hình phụ thuộc dữ liệu cũ |
| `de_xuat_nhap_hang` | 7 | Đề xuất và thông tin phê duyệt |
| `chi_tiet_de_xuat_nhap_hang` | 7 | Chi tiết đề xuất, tham chiếu xác nhận cung ứng |
| `xac_nhan_cung_ung` | 6 | Xác nhận cung ứng theo nhu cầu/lần dự báo |
| `don_mua_nguyen_lieu` | 7 | Đơn mua, trạng thái, người và thời điểm duyệt |
| `chi_tiet_don_mua` | 8 | Chi tiết đặt mua và lũy kế thực nhận |
| `purchase_excel_import` | 0 | Metadata import và chống import lặp theo đơn mua |
| `phieu_nhan_nguyen_lieu` | 19 | Phiếu nhận/nhập, gồm cả lịch sử import |
| `chi_tiet_phieu_nhan_nguyen_lieu` | 23 | Chi tiết nhận, chất lượng, giá, liên kết giao dịch kho |
| `phieu_xuat_nguyen_lieu` | 0 | Yêu cầu xuất kho, payload chống ghi lặp |
| `giu_nguyen_lieu_san_xuat` | 0 | Giữ, xuất và hủy giữ nguyên liệu theo kế hoạch |
| `giao_dich_ton_kho` | 6 | Sổ kho: đầu kỳ, kiểm kê, nhập, giữ, xuất, hủy giữ |
| `ton_kho_nguyen_lieu` | 13 | Toàn bộ snapshot, số dư thực tế/đã giữ/khả dụng |

Không có bảng riêng tên “nhu cầu nguyên liệu”, “kế hoạch mua”, “phê duyệt”, “tồn đầu kỳ”, “điều chỉnh kho” hay “chi tiết phiếu nhập” ngoài các bảng đã liệt kê. Nhu cầu và nhiều chỉ tiêu dashboard được tính khi truy vấn. Phiếu nhập có số nghiệp vụ `ma_phieu_nhap` ngay trên `phieu_nhan_nguyen_lieu`; tồn đầu kỳ và kiểm kê là loại giao dịch trong sổ kho. Không suy tên bảng từ tên file Python: một số file chỉ là placeholder.

### Bảng có dữ liệu lẫn nhau: 3 bảng và trường hợp snapshot kho

| Bảng | Xử lý đã đưa vào script |
|---|---|
| `nha_cung_cap` (5 dòng) | Giữ mã, tên, trạng thái. Đặt `diem_dieu_kien_thuong_mai`, `ty_le_giao_dung_han_thuc_te`, `ty_le_giao_du_thuc_te` về **NULL**. Code ghi các trường này khi tính điểm/nhận hàng; NULL thể hiện chưa có bằng chứng, không giả định 0% hay 100%. Cả 3 cột thực tế đều nullable. |
| `nguyen_lieu_nha_cung_cap` (9 dòng) | Giữ nguyên liên kết, giá khai báo, lead time, tỷ lệ khai báo và `so_luong_ton_kho`, `so_luong_book`, `so_luong_xuat`. Source hiện tại coi chúng là dữ liệu cung ứng khai báo; luồng mua/nhận không cập nhật chúng thành số dư kho doanh nghiệp. Chưa chứng minh được nguồn gốc số liệu khai báo là thực hay mẫu, nên không tự đặt lại. Khi dựng dữ liệu mới cần rà riêng các khai báo này; không dùng chúng thay cho tồn kho doanh nghiệp hoặc KPI thực nhận. |
| `nhat_ky_hoat_dong` (207 dòng) | Xóa **77 dòng đã phân loại giao dịch**, giữ **130 dòng** đăng nhập/đăng xuất và lịch sử danh mục. Bộ lọc gồm nhãn chức năng giao dịch được đối chiếu code, import bán hàng/import tồn kho, sửa giá nhập, tính lại điểm, và snapshot NCC chỉ thay đổi 3 trường KPI nêu trên. Log vừa thay danh mục vừa đổi KPI hoặc log không nhận diện rõ sẽ được giữ, không đoán từ mô tả tự do. |

`ton_kho_nguyen_lieu` cũng chứa cấu hình `ton_kho_an_toan`, `ton_kho_toi_da`. Lệnh **counts lưu toàn bộ ngưỡng theo nguyên liệu/ngày/trạng thái vào JSON baseline** trước khi dọn; không giữ snapshot cũ hoặc tạo snapshot bằng 0 mang ngày cũ, vì sẽ cản tái tạo lịch sử từ năm 2025. Sau khi dọn, cấu hình này còn trong baseline và backup, **không còn trong DB**; bước tạo tồn đầu kỳ sau đó phải tái áp dụng ngưỡng phù hợp từ baseline. Script không tự chọn một ngưỡng khi lịch sử có nhiều mức. Đây là quyết định phạm vi cần xem kỹ trước khi chạy.

## Luồng và cách tính cần tuân thủ khi tạo dữ liệu sau này

1. `du_lieu_ban_hang_service.py` lưu dòng bán hàng và đồng bộ kế hoạch sản xuất; `ma_ke_hoach_nguon` là liên kết logic, không phải FK DB. Không coi cập nhật trạng thái bán hàng là đã có đầy đủ chứng từ nhập/xuất kho.
2. `tieu_thu_repository.py` lấy ngày bán **nhỏ hơn ngày chạy**, trạng thái `DA_GIAO_HANG` hoặc `CHO_GIAO_HANG`. `chuan_bi_du_lieu.py` tổng hợp thứ Hai–Chủ nhật, chỉ huấn luyện tuần đã kết thúc, tối thiểu 8 tuần và 2 tuần có nhu cầu; tuần trống ở giữa tạm điền 0, cần đối chiếu dữ liệu thật.
3. `QuyDoiBomService`: mỗi sản phẩm có đúng một BOM đang dùng; tổng tỷ lệ phối trộn = 1; thu hồi + hao hụt = 1. Nhu cầu nguyên liệu kg = số sản phẩm × khối lượng thành phẩm kg ÷ hệ số thu hồi × tỷ lệ phối trộn. Không cộng thêm hao hụt lần nữa và không làm tròn sớm.
4. `NhuCauNguyenLieuService`: tồn khả dụng = thực tế − đã giữ; hàng về chỉ tính đơn `DA_DUYET`, phần đặt − thực nhận. Thiếu = nhu cầu + an toàn − khả dụng − hàng về. Cần mua = min(max(thiếu,0), max(tối đa − khả dụng − hàng về,0)); làm tròn hiển thị 2 chữ số. Nhu cầu/đơn mua dùng kg, snapshot theo đơn vị nguyên liệu (g cần chia/nhân 1000).
5. `DeXuatNhapHangService` kiểm tra mapping, xác nhận cung ứng còn hiệu lực, khả năng cung ứng và giới hạn nhu cầu. Phê duyệt đề xuất và đơn mua được lưu ngay trong header, không có bảng phê duyệt riêng. Đơn mua từ đề xuất phân theo NCC; nhập Excel trực tiếp có metadata riêng.
6. `DeliveryService`: chỉ nhận đơn đã duyệt; cho phép nhiều đợt; không vượt lượng còn chờ; có lý do nhận thiếu/từ chối; ghi header, chi tiết, số thực nhận, giao dịch NHAP và số dư trong cùng transaction. Hàng được chấp nhận mới làm tăng kho; số giao, số đạt chất lượng và số nhập kho là những chỉ tiêu khác nhau.
7. `StockAccountingService`/`StockProductionService`: đầu kỳ và kiểm kê có lý do/người thao tác; giữ theo BOM, quy đổi đơn vị và làm tròn lên 0.01; xuất giảm đồng thời tồn thực tế và phần giữ; hủy chỉ giải phóng phần chưa xuất. Không tự sửa `so_luong_book` để mô phỏng giữ hàng.
8. KPI NCC từ `DeliveryKpiService` dùng phiếu nhận và bằng chứng đơn cũ. Tỷ lệ giao đủ trung bình theo dòng rồi theo đơn; giao đúng hạn xét đơn đã đóng; chất lượng nhóm theo đơn vị trước khi tổng hợp. `NhaCungCapService` lưu điểm và KPI thực tế; không dùng tỷ lệ khai báo trong mapping làm bằng chứng chất lượng thực tế.

Chưa thiết kế lịch mua/số lượng đầu kỳ ở bước này. Khi làm bước sau phải xử lý theo thứ tự thời gian; code nhận hàng cộng vào snapshot mới nhất nên chỉ gán ngày lịch sử cho một phiếu không tự dựng được chuỗi tồn kho lịch sử.

## Ranh giới hai giai đoạn bán hàng

- **Huấn luyện/lịch sử:** 01/01/2025–22/11/2026, file `backend/data/DonHang_Milano_Nen5000_DieuChinhMuaVu_01012025_22112026.xlsx`.
- **Holdout/đối chiếu:** 23/11/2026–30/11/2026, file `backend/data/DonHang_Milano_Nen5000_DieuChinhMuaVu_23112026_30112026.xlsx`.
- Để dùng trọn tuần 16–22/11/2026 theo code hiện tại, ngày chạy mô phỏng cần là **23/11/2026**. Chạy ngay ngày 22/11 sẽ chưa được coi tuần đó đã kết thúc.
- Lưu dự báo và metadata cutoff trước khi đưa holdout vào đối chiếu; không dùng holdout chọn mô hình, tham số, lịch khuyến mãi suy từ kết quả, tồn đầu kỳ hay kế hoạch mua giả định đã biết trước.
- Holdout có 8 ngày, gồm tuần 23–29/11 và ngày 30/11 thuộc tuần kế tiếp. Không coi riêng 30/11 là toàn bộ tuần 30/11–06/12; báo cáo phải tách tuần đầy đủ và ngày/tuần chưa đủ.
- Bộ đọc lịch sử hiện dùng ngày chạy, chưa có cờ train/holdout trong bảng. Cần giữ file đối chiếu riêng hoặc khóa phạm vi truy vấn; không import chung rồi chạy dự báo với ngày hiện tại trễ hơn cutoff.

## Các script và lệnh PowerShell

Chạy từ `E:\KLTN\Lan2\KLTN`. Python CLI chỉ dùng thư viện chuẩn và PostgreSQL CLI trong container; không cần cài SQLAlchemy ở host.

```powershell
Set-Location E:\KLTN\Lan2\KLTN
python backend/scripts/thesis_db_cli.py inspect --docker
```

Các thao tác dưới đây **chỉ là lệnh đã chuẩn bị, chưa thực thi**. Chỉ chạy clean sau khi duyệt phạm vi trên. Khi thực hiện cần ngừng backend và mọi tiến trình ghi DB trước backup/counts, giữ PostgreSQL chạy; tránh người dùng đăng nhập làm thay đổi audit giữa kiểm kê và dọn.

```powershell
docker compose stop backend frontend
python backend/scripts/thesis_db_cli.py backup --docker --file backend/reports/thesis_before_cleanup.dump
python backend/scripts/thesis_db_cli.py counts --docker --baseline backend/reports/thesis_before_cleanup.json
```

Backup dùng `pg_dump -Fc` PostgreSQL 16 trong container, không chuyển binary qua pipeline PowerShell. CLI tạo thêm `.dump.json` ghi database/cluster và SHA-256. Giữ cả dump, sidecar và baseline. Đường dẫn backup/baseline phải chưa tồn tại; nếu chạy lại hãy chọn tên mới.

SQL cần duyệt:
- `database/maintenance/01_counts.sql`: đếm 38 bảng, nhóm audit, lưu ngưỡng tồn và fingerprint 18 bảng giữ.
- `database/maintenance/02_clean.sql`: DELETE chi tiết trước header, xóa số dư/sổ kho và đặt lại KPI.
- `database/maintenance/03_verify.sql`: giao dịch phải bằng 0, KPI NULL, kiểm tra mọi FK thực tế và fingerprint danh mục.

Lệnh dọn **có ghi dữ liệu**, dành cho sau khi đã duyệt:

```powershell
python backend/scripts/thesis_db_cli.py clean --docker --confirm-database milano_coffee --file backend/reports/thesis_before_cleanup.dump --baseline backend/reports/thesis_before_cleanup.json
python backend/scripts/thesis_db_cli.py verify --docker --baseline backend/reports/thesis_before_cleanup.json
```

CLI kiểm tra xác nhận tên DB, định dạng backup, nguồn cluster và checksum; so lại counts/hash/cấu hình với baseline trước clean. SQL tự kiểm tra bảng/view chưa phân loại, FK từ bảng giữ vào bảng xóa, trigger UPDATE/DELETE ngoài dự kiến; khóa các bảng và kiểm tra nội dung giữ **trong cùng transaction**. Lỗi hoặc timeout làm rollback toàn bộ thao tác dọn. Không DROP, TRUNCATE, CASCADE chủ động, tắt FK/trigger, ALTER schema hoặc reset sequence. Các FK CASCADE có sẵn chỉ trỏ đến chi tiết cùng phạm vi xóa; script đã xóa chi tiết trước.

Không cần reset ID: giữ sequence để tránh tái sử dụng mã đang tồn tại trong danh mục hoặc dấu vết bên ngoài. Vì không gọi nextval/setval/reset sequence, không có thao tác sequence không thể rollback trong script dọn đã chuẩn bị. Việc tạo file backup/baseline nằm ngoài transaction DB và không bị rollback.

Muốn chạy bằng psql trực tiếp: dùng SQL counts/verify với `-X -v ON_ERROR_STOP=1 -f ...`. SQL clean cố ý yêu cầu GUC xác nhận do CLI đặt; ưu tiên lệnh CLI nêu trên để không bỏ qua backup/baseline.

### Khôi phục

Khôi phục sang **database trống có tên khác**, không đè database nguồn. Lệnh tạo DB dưới đây chỉ chạy ở giai đoạn khôi phục sau này:

```powershell
docker exec milano_postgres sh -c 'PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 milano_coffee_restore_review'
python backend/scripts/thesis_db_cli.py restore --docker --database milano_coffee_restore_review --confirm-database milano_coffee_restore_review --file backend/reports/thesis_before_cleanup.dump
```

Restore dùng `pg_restore --single-transaction --exit-on-error --no-owner --no-privileges`, giữ FK/schema/dữ liệu và sequence từ dump; role và grant cần quản lý riêng nếu đổi môi trường. Tạo database bằng createdb là thao tác ngoài transaction restore; nếu restore thất bại, database trống mới tạo vẫn còn. CLI từ chối restore đè tên database đang được chọn. Sau khi đối chiếu bản phục hồi mới đổi cấu hình backend sang DB khôi phục; không tự đổi cấu hình trong bước này.

Sau dọn, không chạy lại seed hay init SQL tạo giao dịch. Chỉ khởi động backend khi đã sẵn sàng bước tạo dữ liệu; các chức năng cần tồn kho sẽ báo thiếu snapshot cho đến khi tạo tồn đầu kỳ.

## Kiểm chứng đã làm và giới hạn

- Đọc metadata/schema, 38 counts, FK, trigger và nhóm audit trong READ ONLY; đối chiếu backend và PostgreSQL cùng cluster/database.
- Kiểm tra cú pháp Python, toàn bộ 38 bảng thuộc đúng phạm vi và thứ tự DELETE thỏa mọi FK thực tế; không có FK từ bảng giữ trỏ vào bảng xóa.
- Đã chạy counts và lưu `backend/reports/thesis_before_review_final.json`; phạm vi audit dự kiến xóa 77, giữ 130.
- Đã chạy truy vấn verify ở READ ONLY trên dữ liệu hiện tại: truy vấn/FK chạy được; kết quả **cố ý chưa PASS** vì giao dịch và KPI cũ vẫn còn.
- **Chưa thực thi SQL clean, chưa thử rollback DELETE, chưa thử backup/restore.** Kiểm tra cú pháp Python và metadata không thay thế thử nghiệm script dọn trên bản clone sau khi bạn duyệt.
- Không thấy bảng chưa phân loại trong DB hiện tại. Những phần nguồn gốc còn chưa xác minh: các số cung ứng khai báo trong mapping, mức ngưỡng tồn nào cần áp dụng cho bộ dữ liệu mới, log không có nhãn chức năng đủ rõ. Giữ chúng/ghi vào baseline thay vì tự suy đoán xóa.

