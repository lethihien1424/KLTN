-- Preserve the selected reason text and note independently of the reason catalog.
BEGIN;
SELECT pg_advisory_xact_lock(20261127, 1);

ALTER TABLE de_xuat_nhap_hang
    ADD COLUMN IF NOT EXISTS ly_do_tu_choi_id varchar(40) REFERENCES ly_do(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS ghi_chu_tu_choi text;

DO $$
DECLARE constraint_name text;
BEGIN
    FOR constraint_name IN
        SELECT conname FROM pg_constraint
        WHERE conrelid = 'ly_do_chuc_nang'::regclass AND contype = 'c'
          AND pg_get_constraintdef(oid) LIKE '%chuc_nang%'
    LOOP
        EXECUTE format('ALTER TABLE ly_do_chuc_nang DROP CONSTRAINT %I', constraint_name);
    END LOOP;
END $$;
ALTER TABLE ly_do_chuc_nang ADD CONSTRAINT ck_ly_do_chuc_nang_supported
    CHECK (chuc_nang IN ('DOI_TRANG_THAI_NGUYEN_LIEU', 'DOI_TRANG_THAI_CONG_THUC',
        'DOI_TRANG_THAI_NHA_CUNG_CAP', 'DIEU_CHINH_TON_KHO', 'TINH_LAI_DIEM_NCC', 'TU_CHOI_DE_XUAT_NHAP_HANG'));

INSERT INTO schema_migrations(version) VALUES ('20261127_proposal_rejection_reasons') ON CONFLICT DO NOTHING;
COMMIT;
