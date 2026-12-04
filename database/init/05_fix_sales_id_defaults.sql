-- Run only if the current defaults still use LPAD(...,4,...). Back up first.
-- Keep existing sequence values; do not reset or renumber records.
---D:\KLTN_final1\KLTN\database\init\05_fix_sales_id_defaults.sql
BEGIN;
ALTER TABLE lich_su_tieu_thu ALTER COLUMN ma_lich_su SET DEFAULT
    ('LSTT' || to_char(nextval('lich_su_tieu_thu_seq'), 'FM9999999999990000'));
ALTER TABLE ke_hoach_san_xuat ALTER COLUMN ma_ke_hoach SET DEFAULT
    ('KHSX' || to_char(nextval('ke_hoach_san_xuat_seq'), 'FM9999999999990000'));
COMMIT;
