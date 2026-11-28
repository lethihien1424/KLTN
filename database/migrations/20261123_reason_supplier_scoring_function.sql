-- Align the live check constraint with FunctionCode and LyDoChucNang model.
BEGIN;
SELECT pg_advisory_xact_lock(20261123, 52);
ALTER TABLE ly_do_chuc_nang
    DROP CONSTRAINT IF EXISTS ck_ly_do_chuc_nang_inventory;
ALTER TABLE ly_do_chuc_nang
    ADD CONSTRAINT ck_ly_do_chuc_nang_inventory
    CHECK (chuc_nang IN (
        'DOI_TRANG_THAI_NGUYEN_LIEU',
        'DOI_TRANG_THAI_CONG_THUC',
        'DOI_TRANG_THAI_NHA_CUNG_CAP',
        'DIEU_CHINH_TON_KHO',
        'TINH_LAI_DIEM_NCC'
    ));
INSERT INTO schema_migrations(version)
VALUES ('20261123_reason_supplier_scoring_function')
ON CONFLICT DO NOTHING;
COMMIT;
