-- Additive only. Existing suppliers deliberately retain NULL contact fields.
BEGIN;
SELECT pg_advisory_xact_lock(20261123, 51);
ALTER TABLE nha_cung_cap
    ADD COLUMN IF NOT EXISTS ma_so_thue varchar(13),
    ADD COLUMN IF NOT EXISTS nguoi_lien_he varchar(150),
    ADD COLUMN IF NOT EXISTS so_dien_thoai varchar(30),
    ADD COLUMN IF NOT EXISTS email varchar(254),
    ADD COLUMN IF NOT EXISTS dia_chi varchar(500),
    ADD COLUMN IF NOT EXISTS ghi_chu varchar(2000);
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='nha_cung_cap'::regclass
                   AND conname='ck_nha_cung_cap_ma_so_thue') THEN
        ALTER TABLE nha_cung_cap ADD CONSTRAINT ck_nha_cung_cap_ma_so_thue
            CHECK (ma_so_thue IS NULL OR ma_so_thue ~ '^([0-9]{10}|[0-9]{13})$');
    END IF;
END $$;
CREATE UNIQUE INDEX IF NOT EXISTS uq_nha_cung_cap_ma_so_thue
    ON nha_cung_cap(ma_so_thue) WHERE ma_so_thue IS NOT NULL;
INSERT INTO schema_migrations(version) VALUES ('20261123_supplier_contact_details') ON CONFLICT DO NOTHING;
COMMIT;
