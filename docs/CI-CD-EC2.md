# CI/CD cho hai EC2

Các job CI hiện tại chạy trên pull request và main. Sau khi kiểm thử thành công
trên main, job EC2 deploy backend trước, frontend sau, rồi kiểm tra trang đăng
nhập và API trên tên miền frontend. Bật `EC2_DEPLOY_ENABLED=true` ở cấp
repository khi main đã chứa bản ứng dụng cần triển khai.

Environment `ec2-production` chỉ nhận nhánh main và dùng bốn biến
`EC2_DEPLOY_ROLE_ARN`, `EC2_INSTANCE_ID` (backend),
`EC2_FRONTEND_INSTANCE_ID` và `EC2_SITE_URL` (frontend). IAM role dùng OIDC
với audience `sts.amazonaws.com` và subject
`repo:lethihien1424/KLTN:environment:ec2-production`. Role được phép gọi riêng
tài liệu SSM `MilanoDeployCommit` trên hai instance và đọc kết quả lệnh.

Cài `deployment/deploy_ec2.sh` trên máy backend và
`deployment/deploy_ec2_frontend.sh` trên máy frontend tại cùng đường dẫn
`/usr/local/sbin/milano-deploy-commit` với quyền sở hữu root. Tài liệu SSM
nhận SHA 40 ký tự và gọi script tương ứng trên mỗi máy. Backend cập nhật image
FastAPI. Frontend chuyển phiên bản bằng symlink và dùng Caddy để chuyển tiếp
`/api` qua HTTPS trên IP riêng đến backend. Mỗi máy phục hồi phiên bản ứng dụng
trước nếu bước kiểm tra của máy đó lỗi.

PostgreSQL chạy trên máy backend và dùng volume riêng. Các bước deploy không
thay volume hoặc áp migration. Thực hiện migration tương thích trước khi
triển khai phiên bản cần thay đổi schema.
