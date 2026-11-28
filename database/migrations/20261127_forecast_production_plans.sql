-- Add source linkage and required-quantity snapshots without rewriting old plans or stock.
BEGIN;
SELECT pg_advisory_xact_lock(20261127, 2);
ALTER TABLE ke_hoach_san_xuat
    ADD COLUMN IF NOT EXISTS ma_lich_su_du_bao varchar(20) REFERENCES lich_su_du_bao(ma_lich_su_du_bao),
    ALTER COLUMN ma_don_hang DROP NOT NULL;
ALTER TABLE giu_nguyen_lieu_san_xuat ADD COLUMN IF NOT EXISTS so_luong_can numeric(14,2);
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='ke_hoach_san_xuat'::regclass AND conname='uq_ke_hoach_du_bao_san_pham') THEN
        ALTER TABLE ke_hoach_san_xuat ADD CONSTRAINT uq_ke_hoach_du_bao_san_pham UNIQUE(ma_lich_su_du_bao, ma_san_pham);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='ke_hoach_san_xuat'::regclass AND conname='ck_ke_hoach_nguon') THEN
        ALTER TABLE ke_hoach_san_xuat ADD CONSTRAINT ck_ke_hoach_nguon CHECK (
            (ma_lich_su_du_bao IS NULL AND ma_don_hang IS NOT NULL) OR
            (ma_lich_su_du_bao IS NOT NULL AND ma_don_hang IS NULL));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid='giu_nguyen_lieu_san_xuat'::regclass AND conname='ck_giu_khong_vuot_nhu_cau') THEN
        ALTER TABLE giu_nguyen_lieu_san_xuat ADD CONSTRAINT ck_giu_khong_vuot_nhu_cau
            CHECK (so_luong_can IS NULL OR so_luong_can >= so_luong_giu);
    END IF;
END $$;
INSERT INTO schema_migrations(version) VALUES ('20261127_forecast_production_plans') ON CONFLICT DO NOTHING;
COMMIT;
