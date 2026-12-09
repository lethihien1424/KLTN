# Quy trình CI/CD và nghiệm thu MILANO COFFEE

MILANO COFFEE dùng GitHub Actions để kiểm tra mã nguồn trên `main` và điều phối hai dịch vụ Render. Trạng thái ở bảng nghiệm thu ghi rõ môi trường, bằng chứng và các mục còn cần xác nhận sau lần triển khai đầu tiên.

## 1. Kiến trúc và luồng triển khai

[Sơ đồ kiến trúc có thể chỉnh sửa bằng draw.io](CI-CD-MILANO.drawio). Dùng **File → Export as** trong draw.io để đưa sơ đồ vào bản thuyết trình hoặc báo cáo.

1. Lập trình viên đẩy nhánh làm việc lên GitHub và mở pull request vào `main`. GitHub Actions chạy ba nhóm kiểm tra song song. Pull request kết thúc sau CI.
2. Khi một commit được push hoặc merge vào `main`, CI chạy lại trên SHA của lần push. Job production yêu cầu cả ba nhóm kiểm tra thành công và xác nhận SHA vẫn ở đầu `main` trước khi tiếp tục.
3. Nhóm concurrency `milano-render-production` chỉ cho một job triển khai chạy tại một thời điểm. Job đang chạy được tiếp tục. Khi có nhiều job chờ, GitHub có thể thay job đang chờ bằng job mới hơn. Trước khi gửi lệnh triển khai, script cũng kiểm tra cả hai dịch vụ Render và phát hiện lượt triển khai còn chạy từ trước.
4. Script gửi SHA đã qua CI qua Render API cho `milano-coffee-api`. Khi deploy báo `live` và đúng SHA, script kiểm tra `/api/v1/health` và CORS. Sau đó script triển khai `milano-coffee` với cùng SHA, kiểm tra `/` và `/dashboard/ton-kho`, rồi đối chiếu lại SHA đang `live` ở cả hai dịch vụ.
5. Trình duyệt tải React từ Static Site và gọi FastAPI qua HTTPS. FastAPI kết nối Neon PostgreSQL. Playwright dùng mock API, unittest dùng SQLite bộ nhớ, và kiểm tra Docker dùng PostgreSQL 16 tạm trên runner.

| Công nghệ | Vai trò |
|---|---|
| Git và GitHub | Quản lý phiên bản, pull request và SHA của bản phát hành |
| GitHub Actions | Chạy CI, cấp biến môi trường production cho job CD và tuần tự hóa job triển khai |
| Node 22, React, TypeScript, Vite | Kiểm tra kiểu và tạo bản build SPA từ lockfile npm |
| Playwright Chromium | Kiểm tra giao diện lịch sử kho và thao tác giữ nguyên liệu bằng fixture |
| Python 3.11, FastAPI, Uvicorn | API và endpoint health |
| SQLAlchemy, psycopg2 | Truy vấn PostgreSQL và kết nối Neon |
| Prophet, pandas, scikit-learn | Dự báo và xử lý dữ liệu phục vụ tính nhu cầu nguyên liệu |
| unittest, SQLite | Kiểm tra logic lịch sử và hạch toán kho trong bộ nhớ |
| Docker và Docker Compose | Đóng gói backend, kiểm tra cấu hình phát triển và kết nối PostgreSQL tạm |
| Render Blueprint, API và Static Site | Khai báo dịch vụ, triển khai theo SHA và phục vụ SPA |
| Neon PostgreSQL | Lưu dữ liệu nghiệp vụ production và hỗ trợ tạo nhánh khôi phục khi cần |

## 2. Cấu hình GitHub và Render

### Trên Render

1. Mở Render Dashboard và chọn đúng workspace. Chọn `milano-coffee-api` (Web Service Docker) và `milano-coffee` (Static Site). Kiểm tra cả hai liên kết repo `lethihien1424/KLTN`, nhánh `main`. Sao chép Service ID `srv-…` ở đầu trang Settings của từng dịch vụ hoặc từ URL trang quản trị tương ứng.
2. Tại mỗi dịch vụ, mở **Settings → Auto-Deploy**, chọn **Off** và lưu. Thực hiện trước khi merge workflow. Blueprint khai báo `autoDeployTrigger: 'off'`. Hạn chế thao tác deploy thủ công hoặc đồng bộ thay đổi Blueprint trong khi job production đang chạy. [Tài liệu Render Deploys](https://render.com/docs/deploys)
3. Tại backend, kiểm tra `/api/v1/health`, `APP_LIFESPAN=off` và `CORS_ORIGINS=https://milano-coffee.onrender.com`. `DATABASE_URL` và `JWT_SECRET_KEY` được lưu trong Environment của backend. Tại frontend, đặt `VITE_API_URL=https://milano-coffee-api.onrender.com` và giữ rewrite `/* → /index.html`. Dùng URL gốc HTTPS, bỏ đường dẫn `/api` và dấu `/` cuối.
4. Vào **Account Settings → API Keys**, bắt đầu tạo key và đặt tên `milano-github-production`. Chọn workspace, cấp **Services → Web and private services, static sites, background workers, and cron jobs → Read** và **Deploys → Run** để job đọc cấu hình dịch vụ, đọc trạng thái và tạo deploy. Chọn **Generate API key** rồi dán giá trị vào ô Environment secret trên GitHub. Key kiểm tra riêng với `--verify-only` chỉ cần quyền Services Read và Deploys Read. [Tài liệu Render API Keys](https://render.com/docs/api-keys)

### Trên GitHub

1. Mở repo `lethihien1424/KLTN` bằng tài khoản có quyền quản trị. Vào **Settings → Environments → New environment**, nhập `production`, chọn **Configure environment**.
2. Trong **Deployment branches and tags**, chọn **Selected branches and tags**, thêm quy tắc loại **Branch** với mẫu `main` nếu repo cung cấp tùy chọn này. Khi dùng branch protection, ba check cần chọn là **Frontend build and tests**, **Backend tests** và **Compose and backend image**.
3. Thêm đúng các tên dưới đây trong trang environment `production`. **Add secret** dành cho key. **Add variable** dùng cho các giá trị công khai và ID.

| Vị trí | Tên | Giá trị |
|---|---|---|
| Environment secrets | `RENDER_API_KEY` | Key từ Render Account Settings |
| Environment variables | `RENDER_BACKEND_SERVICE_ID` | ID `srv-…` của `milano-coffee-api` |
| Environment variables | `RENDER_FRONTEND_SERVICE_ID` | ID `srv-…` của `milano-coffee` |
| Environment variables | `RENDER_BACKEND_URL` | `https://milano-coffee-api.onrender.com` |
| Environment variables | `RENDER_FRONTEND_URL` | `https://milano-coffee.onrender.com` |

4. Mở pull request chứa các file CI/CD và tài liệu thuộc đợt này. Trong tab Actions, xác nhận ba check CI đạt và job Render bị bỏ qua. Khi đủ điều kiện phát hành, merge vào `main`. Mở run do push, ghi Run ID, SHA đầy đủ và link job Deploy. Tại Render, mở **Deploys** của từng dịch vụ, đối chiếu deploy ID và SHA `live` với log của job. [Tài liệu GitHub Environments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)

Nếu có key đọc Render trong biến tiến trình bảo mật, đặt `GITHUB_SHA` bằng SHA cần đối chiếu và nạp bốn biến service/URL ở trên, rồi chạy `python deployment/deploy_render.py --verify-only`. Chế độ này chỉ gọi API GET của Render và kiểm tra HTTP GET/OPTIONS trên URL ứng dụng. Bản triển khai thật được nghiệm thu bằng SHA, deploy ID và kết quả smoke check của đúng lượt đó.

## 3. Dữ liệu, sao lưu và phục hồi

- Giữ `APP_LIFESPAN=off` ở production. Workflow dùng dữ liệu kiểm thử riêng, còn job CD triển khai code và kiểm tra health/CORS/SPA. Mọi thao tác reset, seed, migration hoặc sửa dữ liệu sản xuất cần quy trình vận hành riêng.
- Lấy baseline ngay trước phát hành với endpoint trực tiếp Neon có TLS và tài khoản đã được cấp quyền đọc các bảng, sequence và catalog cần kiểm tra. Nạp `DATABASE_URL_UNPOOLED` qua cơ chế lưu bí mật của máy vận hành. Chạy audit trong transaction `READ ONLY`, `REPEATABLE READ`. Chọn đúng project, branch và database trong Neon Console trước khi chạy.

```powershell
python deployment/audit_database.py --neon --fingerprint-business-rows --output deployment/reports/cicd-before.json
# Sau khi cả hai dịch vụ báo live ở cùng SHA
python deployment/audit_database.py --neon --fingerprint-business-rows --compare deployment/reports/cicd-before.json --output deployment/reports/cicd-after.json
```

- Đối chiếu số dòng từng bảng, ledger migration, schema, sequence, ID lớn nhất và SHA-256 nội dung các bảng nghiệp vụ trọng yếu. Báo cáo chỉ xuất digest và metadata, còn dữ liệu từng dòng ở lại Neon. Dùng một khoảng kiểm tra ít giao dịch, ghi giờ UTC và đối chiếu nhật ký khi có hoạt động hợp lệ giữa hai snapshot. Chỉ công bố số liệu tổng hợp từ thư mục reports cục bộ.
- Trước phát hành có thay đổi rủi ro, tạo backup mới bằng `pg_dump -Fc --no-owner --no-acl` qua kết nối trực tiếp. Truyền thông tin kết nối qua cấu hình tiến trình, giữ TLS, lưu file ngoài Git và ghi SHA-256 của file. Kiểm tra `pg_restore --list` và chạy thử `pg_restore --single-transaction --exit-on-error --no-owner --no-privileges` vào database trống, tách biệt. Dùng `pg_restore` tương thích với phiên bản tạo dump. Kiểm tra báo cáo đối chiếu của bản phục hồi trước khi coi backup dùng được. [Hướng dẫn pg_dump và pg_restore của Neon](https://neon.com/docs/import/migrate-from-postgres)
- Nếu lỗi phần mềm, ghi lại hai deploy đang live và SHA tốt gần nhất, để lượt triển khai đang chạy kết thúc, rồi dùng **Deploys → Rollback** ở dịch vụ đã cập nhật. Nếu cả hai đã cập nhật, đưa cả hai về cặp bản phát hành tốt cùng SHA. Kiểm tra lại health, CORS, SPA. Giữ Auto-Deploy ở Off và sửa hoặc revert commit trên `main` bằng pull request. Rollback Render khôi phục bản ứng dụng, còn dữ liệu Neon được giữ riêng. [Hướng dẫn Rollbacks của Render](https://render.com/docs/rollbacks)
- Nếu sự cố liên quan dữ liệu, giữ nguyên nhánh production để điều tra. Khôi phục bản backup hoặc tạo nhánh Neon tại thời điểm trước sự cố, đối chiếu schema và dữ liệu trên nhánh phục hồi. Việc chuyển ứng dụng sang dữ liệu phục hồi cần quyết định riêng của người quản trị. [Tài liệu phân nhánh và khôi phục Neon](https://neon.com/docs/introduction/branching)

## 4. Kịch bản kiểm thử nghiệp vụ

Chạy ca ghi dữ liệu trên backend nối database cô lập được restore từ backup. Với URL của bản sao đã xác minh, chạy `deployment/smoke_demo.py` cùng `--create-proposal`, `--report` và, nếu chọn tập sản phẩm có lịch sử hợp lệ, lặp lại `--product <MÃ_SẢN_PHẨM>`. Nạp mật khẩu demo vào biến tiến trình `DEMO_PASSWORD`, giữ token trong bộ nhớ và lưu báo cáo cục bộ. Trên production, dùng các endpoint đọc với phiên hợp lệ đã có và xem lại bản ghi có sẵn khi cần kiểm tra dữ liệu hiển thị.

| Ca kiểm thử | Điều kiện đạt |
|---|---|
| Đăng nhập | Tài khoản demo hợp lệ nhận token và đọc được hồ sơ |
| Phân quyền | Tài khoản được cấp quyền đọc chức năng thành công. Tài khoản thiếu quyền nhận `403` và phiên vắng hoặc hết hạn nhận `401` |
| Dashboard | API trả `200` và biểu đồ/bảng hiển thị dữ liệu theo quyền của vai trò |
| Dự báo Prophet | Chạy dự báo tuần, ghi số sản phẩm và kỳ dự báo, mở lại lịch sử và đối chiếu kết quả |
| Nhu cầu nguyên liệu | Từ mã lịch sử dự báo, kiểm tra danh sách nguyên liệu, tồn khả dụng và lượng cần mua |
| Gợi ý nhà cung cấp | Nguyên liệu thiếu có danh sách nhà cung cấp, giá và lượng gợi ý theo quyền |
| Đề xuất mua hàng | Tạo đề xuất trên bản sao, mở lại đúng mã và xác nhận lượng đã đề xuất cập nhật trên nhu cầu |

## 5. Bảng nghiệm thu ngày 09/12/2026

| Hạng mục | Kết quả | Bằng chứng và phạm vi |
|---|---|---|
| Ràng buộc sự kiện, `needs`, concurrency | Đạt khi rà soát cấu hình | `actionlint` đạt. Mock Render kiểm tra đúng SHA, từ chối sai SHA, Auto-Deploy On và deploy chồng lấn |
| CI frontend, backend và Docker | Đạt cục bộ | 3 Playwright, 5 unittest, build, kiểm tra Compose và health với PostgreSQL 16 |
| Workflow GitHub Actions thật | Chờ đưa workflow lên GitHub | Public API trả 0 lượt chạy `main`, chưa có workflow Milano. `origin/main` là `c9a9bb31d1fca0a711133befeb0f5d18a8fffdc6` |
| Hai dịch vụ hiện tại | Đang phản hồi từ Render | Health `200` và `database=connected`. CORS `200`, đúng origin frontend. Trang gốc và đường dẫn con `200`, cùng HTML SPA |
| Auto-Deploy Off, service ID và SHA live | Chờ quyền xem workspace Render | Xác nhận tại Settings và Deploys sau khi cấu hình key. Cấu hình repo đã khai báo Off, script kiểm tra trước khi deploy |
| Đăng nhập, phân quyền và Dashboard | Đạt mức API trên bản sao | Đăng nhập, hồ sơ và Dashboard `200`. API phân quyền trả `200` cho admin, `403` cho vai trò thiếu quyền và hồ sơ trả `401` khi thiếu phiên. Kiểm thử UI trên production cần phiên hợp lệ |
| Prophet, nhu cầu, nhà cung cấp và đề xuất | Đạt trên bản sao với tập dữ liệu hợp lệ | 13 bước, dự báo 5 tuần cho 7 sản phẩm, đọc lại lịch sử, tính nhu cầu, gợi ý và tạo đề xuất thành công |
| Dự báo toàn danh mục | Cảnh báo dữ liệu trên bản sao | 7 sản phẩm có kết quả. `SP0008` thiếu đơn hàng hợp lệ trong cửa sổ lịch sử nên lượt kiểm tra đủ toàn danh mục dừng ở bước dự báo |
| Bảo toàn Neon trong thời gian nghiệm thu cục bộ | Đạt bằng audit chỉ đọc | Hai snapshot khớp số dòng, migration, sequence, ID tối đa, schema và SHA-256 nội dung bảng nghiệp vụ. Baseline có 41 bảng, 20 sequence, 12 migration và TLS |
| Đối chiếu Neon trước và sau deploy production | Chờ lần deploy đầu | Chạy lại cặp lệnh ở mục 3 trong cửa sổ của SHA được phát hành |

Bằng chứng chỉ lưu cục bộ trong `deployment/reports`. Báo cáo nghiệp vụ bản sao là `milano-acceptance-d820481c-functional.json`. Cặp đối chiếu Neon trong đợt kiểm thử là `cicd-neon-before-20261209T062916Z.json` và `cicd-neon-after-local-validation-20261209.json`.

## 6. Danh sách ảnh minh chứng cho khóa luận

| Nguồn | Ảnh cần chụp | Chi tiết phải nhìn thấy |
|---|---|---|
| GitHub Actions | Run pull request | Ba job CI đạt, job production bị bỏ qua, loại sự kiện là pull request |
| GitHub Actions | Run push main | SHA, Run ID, ba check CI và job Render thành công |
| GitHub Actions | Log triển khai | Backend và frontend cùng SHA, deploy ID, trạng thái `live`, dòng xác nhận smoke |
| GitHub Settings | Environment production | Quy tắc `main` và tên secret/variables. Che giá trị credential và dữ liệu nhạy cảm |
| Render | Settings của cả hai dịch vụ | Tên, nhánh `main`, Auto-Deploy Off. Không mở trang hiển thị giá trị biến bí mật |
| Render | Deploys của cả hai dịch vụ | Trạng thái Live, cùng SHA với push GitHub, thời điểm và deploy ID |
| Trình duyệt | Health, CORS, trang SPA | HTTP 200, origin khớp frontend, truy cập trực tiếp đường dẫn con. Che mọi header Authorization, cookie và token |
| Neon | Branch và kết quả đối chiếu | Tên nhánh được phép công bố, giờ chụp, số bảng và các cờ so sánh. Che connection string, hostname riêng và thông tin người dùng |
| Môi trường thử nghiệm | Màn hình nghiệp vụ | Login, vai trò, Dashboard, kết quả Prophet, nhu cầu, gợi ý và mã đề xuất thử nghiệm |
