"""Read-only follow-up of outstanding proposals; never execute business writes."""
import json
from sqlalchemy import text
from sqlalchemy.orm import Session
from src.core.database import engine
from src.services.nhu_cau_nguyen_lieu_service import NhuCauNguyenLieuService


def snapshot(db):
    result = {}
    quote = db.bind.dialect.identifier_preparer.quote
    for table in db.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")):
        result[table] = list(db.execute(text("SELECT count(*),md5(coalesce(string_agg(row_to_json(t)::text,chr(10) ORDER BY row_to_json(t)::text),'')) FROM public." + quote(table) + " t")).one())
    for sequence in db.scalars(text("SELECT sequencename FROM pg_sequences WHERE schemaname='public'")):
        result['sequence:' + sequence] = list(db.execute(text('SELECT last_value,is_called FROM public.' + quote(sequence))).one())
    return result


def run():
    with Session(engine) as db:
        db.execute(text('SET TRANSACTION READ ONLY'))
        report = {'read_only': True, 'snapshot': snapshot(db)}
        report['preview'] = NhuCauNguyenLieuService().preview(db, 'LSDB0011')
        queries = {
            'proposal_columns': "SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name='de_xuat_nhap_hang' ORDER BY ordinal_position",
            'proposal_orders': "SELECT ma_don_mua,ma_de_xuat,ma_ncc,trang_thai FROM don_mua_nguyen_lieu WHERE ma_de_xuat IN ('DX0009','DX0010','DX0014','DX0011','DX0012','DX0015') ORDER BY ma_don_mua",
            'order_status_counts': "SELECT trang_thai,count(*) FROM don_mua_nguyen_lieu GROUP BY trang_thai ORDER BY trang_thai",
            'related_audit': "SELECT * FROM nhat_ky_hoat_dong WHERE row_to_json(nhat_ky_hoat_dong)::text ~ 'DX0009|DX0010|DX0014' ORDER BY 1",
            'relevant_movements': "SELECT * FROM giao_dich_ton_kho WHERE ma_nguyen_lieu IN ('NL0001','NL0002','NL0003') AND (tham_chieu IN ('KHSX0033','PN2773','PN2774','PN2775') OR thoi_gian >= '2026-11-27') ORDER BY thoi_gian,id",
            'plans': "SELECT ma_ke_hoach,ma_don_hang,ma_lich_su_du_bao,ma_san_pham,so_luong,trang_thai_san_xuat FROM ke_hoach_san_xuat ORDER BY ma_ke_hoach",
        }
        for name, query in queries.items():
            report[name] = [dict(row) for row in db.execute(text(query)).mappings()]
        db.rollback()
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2))


if __name__ == '__main__':
    run()
