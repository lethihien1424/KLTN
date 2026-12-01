"""Read-only historical issues, safe before explicit migration is applied."""
from sqlalchemy import text


def historical_movement_codes(db, material):
    """Resolve by the exact ledger link, never by notes or header IDs."""
    if db.scalar(text("SELECT to_regclass('public.phieu_xuat_lich_su')")) is None:
        return {}
    return {row['ma_giao_dich_kho']: dict(row) for row in db.execute(text('''
        SELECT d.ma_giao_dich_kho, h.ma_lo AS ma_lien_quan,
               s.ma_don_hang AS ma_don_ban_lien_quan
        FROM chi_tiet_phieu_xuat_lich_su d
        JOIN phieu_xuat_lich_su h ON h.id = d.ma_phieu_xuat
        LEFT JOIN lich_su_tieu_thu s ON s.ma_lich_su = h.ma_lich_su
        WHERE d.ma_nguyen_lieu = :material
    '''), {'material': material}).mappings()}


def historical_issues(db,offset=0,limit=50,search=''):
    if db.scalar(text("SELECT to_regclass('public.phieu_xuat_lich_su')")) is None:
        return {'total':0,'items':[],'schema_ready':False}
    # Literal substring search; no user value is interpolated into SQL.
    where="""WHERE (:search='' OR position(lower(:search) in lower(h.ma_lo||' '||s.ma_don_hang||' '||s.ma_san_pham))>0)"""
    params={'search':search.strip(),'offset':offset,'limit':limit}
    total=db.scalar(text('SELECT count(*) FROM phieu_xuat_lich_su h JOIN lich_su_tieu_thu s ON s.ma_lich_su=h.ma_lich_su '+where),params)
    items=[dict(r) for r in db.execute(text('''SELECT h.id,h.ma_lo,h.ma_lich_su,h.ngay_xuat,h.thoi_gian_nghiep_vu,
      h.bo_du_lieu,h.ghi_chu,s.ma_don_hang,s.ma_san_pham,p.ten_san_pham
      FROM phieu_xuat_lich_su h JOIN lich_su_tieu_thu s ON s.ma_lich_su=h.ma_lich_su
      JOIN san_pham p ON p.ma_san_pham=s.ma_san_pham '''+where+'''
      ORDER BY h.thoi_gian_nghiep_vu DESC,h.ma_lo LIMIT :limit OFFSET :offset'''),params).mappings()]
    for r in items:
        r['chi_tiet']=[dict(d) for d in db.execute(text('''SELECT d.ma_nguyen_lieu,n.ten_nguyen_lieu,n.don_vi_do_luong,
           d.so_luong,d.ma_giao_dich_kho,m.ton_truoc,m.ton_sau
           FROM chi_tiet_phieu_xuat_lich_su d JOIN nguyen_lieu n ON n.ma_nguyen_lieu=d.ma_nguyen_lieu
           JOIN giao_dich_ton_kho m ON m.id=d.ma_giao_dich_kho
           WHERE d.ma_phieu_xuat=:id ORDER BY d.ma_nguyen_lieu'''),{'id':r['id']}).mappings()]
    return {'total':total,'items':items,'schema_ready':True}
