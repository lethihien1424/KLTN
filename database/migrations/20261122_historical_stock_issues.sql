-- Explicit migration only. Never called by application startup.
-- Existing phieu_xuat_nguyen_lieu and its mandatory production-plan FK stay intact.
BEGIN;
SELECT pg_advisory_xact_lock(20261122, 21);
CREATE TABLE phieu_xuat_lich_su (
    id varchar(32) PRIMARY KEY,
    bo_du_lieu varchar(80) NOT NULL,
    sha256_nguon varchar(64) NOT NULL CHECK (sha256_nguon ~ '^[0-9a-f]{64}$'),
    ma_lo varchar(40) NOT NULL,
    ma_lich_su varchar(20) NOT NULL REFERENCES lich_su_tieu_thu(ma_lich_su),
    ngay_xuat date NOT NULL,
    thoi_gian_nghiep_vu timestamptz NOT NULL,
    nguoi_nap varchar(20) NOT NULL REFERENCES users(ma_nguoi_dung),
    thoi_gian_nap timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ghi_chu varchar(2000) NOT NULL,
    UNIQUE(bo_du_lieu, ma_lo),
    UNIQUE(bo_du_lieu, ma_lich_su)
);
CREATE TABLE chi_tiet_phieu_xuat_lich_su (
    ma_phieu_xuat varchar(32) NOT NULL REFERENCES phieu_xuat_lich_su(id),
    ma_nguyen_lieu varchar(20) NOT NULL REFERENCES nguyen_lieu(ma_nguyen_lieu),
    ma_giao_dich_kho varchar(32) NOT NULL UNIQUE REFERENCES giao_dich_ton_kho(id),
    so_luong numeric(14,2) NOT NULL CHECK (so_luong > 0),
    PRIMARY KEY(ma_phieu_xuat, ma_nguyen_lieu)
);
CREATE INDEX ix_phieu_xuat_lich_su_ngay ON phieu_xuat_lich_su(ngay_xuat,ma_lo);
INSERT INTO schema_migrations(version) VALUES ('20261122_historical_stock_issues');
COMMIT;
