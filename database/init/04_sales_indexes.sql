--D:\KLTN_final1\KLTN\database\init\04_sales_indexes.sql
-- Run outside a transaction on existing PostgreSQL databases.
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_lstt_sale_date_order_product
ON lich_su_tieu_thu (ngay_ban DESC, ma_don_hang, ma_san_pham, ma_lich_su);
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_lstt_status_sale_date_order
ON lich_su_tieu_thu (trang_thai_don_hang, ngay_ban DESC, ma_don_hang, ma_san_pham, ma_lich_su);
-- Candidate for per-product historical demand queries; verify EXPLAIN first.
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_lstt_product_sale_date
ON lich_su_tieu_thu (ma_san_pham, ngay_ban);
ANALYZE lich_su_tieu_thu;
