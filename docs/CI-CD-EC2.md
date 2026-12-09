# CI/CD cho EC2

GitHub Actions giữ nguyên CI hiện tại cho pull request và nhánh main. Job EC2 chạy
sau ba job kiểm thử khi `EC2_DEPLOY_ENABLED=true` ở cấp repository. Các biến
`EC2_INSTANCE_ID`, `EC2_SITE_URL` và `EC2_DEPLOY_ROLE_ARN` nằm trong environment
`ec2-production`. Giới hạn environment này cho nhánh `main`.

AWS role tin cậy GitHub OIDC với audience `sts.amazonaws.com` và subject
`repo:lethihien1424/KLTN:environment:ec2-production`. Role được cấp quyền
`ssm:SendCommand` cho tài liệu `MilanoDeployCommit` và đúng instance EC2,
cùng quyền đọc kết quả qua `ssm:GetCommandInvocation`.

Cài `deployment/deploy_ec2.sh` tại `/usr/local/sbin/milano-deploy-commit`
với quyền sở hữu root. Tài liệu SSM `MilanoDeployCommit` nhận một tham số
`commit` gồm 40 ký tự hex và gọi script này. EC2 cần SSM Agent cùng instance
profile có quyền quản lý node. Script đọc hostname và Compose đang chạy tại
`/home/ubuntu/milano-ec2`, lấy source theo SHA đã qua CI, build lại hai image,
kiểm tra trang đăng nhập và API kết nối PostgreSQL, rồi phục hồi image cũ nếu lỗi.
Volume PostgreSQL không nằm trong thao tác triển khai. Migration cơ sở dữ liệu
được xử lý riêng trước khi deploy phiên bản cần thay đổi schema.

Chỉ bật biến repository sau khi nhánh main đã chứa phiên bản ứng dụng cần chạy
trên EC2 và AWS Systems Manager báo instance online.
