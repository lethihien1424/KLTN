"""Project audit snapshots are the single source for supplier status history."""
import json
from sqlalchemy import select,or_,and_
from src.models.nhat_ky_hoat_dong_model import NhatKyHoatDong
from src.models.user_model import User


def status_history(db,code):
    # Include legacy reason logs that predate the structured object audit.
    literal=code.replace('/','//').replace('%','/%').replace('_','/_')
    rows=db.execute(select(NhatKyHoatDong,User.ho_ten).outerjoin(User,User.ma_nguoi_dung==NhatKyHoatDong.ma_nguoi_dung).where(
        NhatKyHoatDong.ket_qua=='THANH_CONG',or_(
            and_(NhatKyHoatDong.ma_doi_tuong==code,NhatKyHoatDong.chuc_nang=='Nhà cung cấp'),
            and_(NhatKyHoatDong.hanh_dong=='DOI_TRANG_THAI_NHA_CUNG_CAP',NhatKyHoatDong.mo_ta.like('%'+literal+'%',escape='/'))
        )).order_by(NhatKyHoatDong.thoi_gian.desc(),NhatKyHoatDong.ma_nhat_ky.desc())).all()
    result=[]
    for row,name in rows:
        try:entry=json.loads(row.mo_ta or '{}')
        except (TypeError,ValueError):continue
        if not isinstance(entry,dict) or entry.get('doi_tuong')!=code:continue
        old=entry.get('trang_thai_cu');new=entry.get('trang_thai_moi')
        if old==new or new not in ['DANG_HOAT_DONG','NGUNG_HOAT_DONG']:continue
        result.append({'ma_nhat_ky':row.ma_nhat_ky,'thoi_gian':row.thoi_gian,'ma_nguoi_dung':row.ma_nguoi_dung,
            'nguoi_thuc_hien':row.ten_nguoi_thao_tac or name,'trang_thai_cu':old,'trang_thai_moi':new,
            'ly_do_id':entry.get('ly_do_id'),'ly_do':entry.get('ly_do'),'ghi_chu':entry.get('ghi_chu')})
    return result
