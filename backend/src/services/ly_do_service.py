##D:\KLTN\KLTN\backend\src\services\ly_do_service.py
import json
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select, delete
from src.models.ly_do_model import LyDo, LyDoChucNang
from src.models.nhat_ky_hoat_dong_model import NhatKyHoatDong


def reason_response(db, reason):
    created_at_val = reason.created_at
    if created_at_val and hasattr(created_at_val, "isoformat"):
        created_at_val = created_at_val.isoformat()
    updated_at_val = reason.updated_at
    if updated_at_val and hasattr(updated_at_val, "isoformat"):
        updated_at_val = updated_at_val.isoformat()

    return {
        "id": reason.id,
        "ma_ly_do": reason.ma_ly_do,
        "ten_ly_do": reason.ten_ly_do,
        "ghi_chu": reason.ghi_chu,
        "trang_thai": reason.trang_thai,
        "created_at": created_at_val,
        "updated_at": updated_at_val,
        "created_by": reason.created_by,
        "updated_by": reason.updated_by,
        "chuc_nang_ap_dung": list(
            db.scalars(
                select(LyDoChucNang.chuc_nang).where(
                    LyDoChucNang.ly_do_id == reason.id
                )
            )
        ),
    }


def record_status_change(db, model, payload, actor, function, code, allow_no_reason=False):
    # Lock the reason until the status change and audit snapshot commit together.
    reason = None
    if payload.ly_do_id:
        reason = db.scalar(select(LyDo).where(LyDo.id == payload.ly_do_id).with_for_update())
        if reason is None or reason.trang_thai != 'DANG_SU_DUNG':
            raise HTTPException(422, 'Lý do không tồn tại hoặc đã ngừng sử dụng.')
        applicable = db.scalar(select(LyDoChucNang.id).where(LyDoChucNang.ly_do_id == reason.id, LyDoChucNang.chuc_nang == function))
        if not applicable:
            raise HTTPException(422, 'Lý do không áp dụng cho chức năng này.')
    elif not (allow_no_reason and function=='DOI_TRANG_THAI_NHA_CUNG_CAP' and payload.trang_thai=='DANG_HOAT_DONG'):
        raise HTTPException(422,'Vui lòng chọn lý do.')
    note = (payload.ghi_chu or '').strip()
    if reason is not None and reason.ten_ly_do.strip().casefold() == 'khác' and not note:
        raise HTTPException(422, 'Vui lòng nhập ghi chú khi chọn lý do "Khác".')
    if not actor:
        raise HTTPException(401, 'Chưa xác định người thực hiện.')
    snapshot = {'doi_tuong': code, 'trang_thai_cu': model.trang_thai, 'trang_thai_moi': payload.trang_thai,
                'ly_do_id': reason.id if reason else None, 'ly_do': reason.ten_ly_do if reason else None, 'ghi_chu': note or None}
    if db.info.get('audit_actor') and db.info.get('audit_request',{}).get('method') in ('POST','PUT','PATCH','DELETE'):
        db.info.setdefault('audit_reason', {})[code] = snapshot
    else:
        fields = {'module':'Nhà cung cấp','chuc_nang':'Nhà cung cấp','ma_doi_tuong':code} if function=='DOI_TRANG_THAI_NHA_CUNG_CAP' else {}
        if function == 'TU_CHOI_DE_XUAT_NHAP_HANG':
            fields = {'module': 'Duyệt kế hoạch mua hàng', 'chuc_nang': 'Đề xuất nhập hàng', 'ma_doi_tuong': code,
                      'thoi_gian': datetime.now(timezone.utc)}
        db.add(NhatKyHoatDong(ma_nhat_ky='NK' + uuid4().hex[:18], ma_nguoi_dung=actor,
                             hanh_dong='TU_CHOI' if function == 'TU_CHOI_DE_XUAT_NHAP_HANG' else function,
                             ket_qua='THANH_CONG', mo_ta=json.dumps(snapshot, ensure_ascii=False),**fields))
    return snapshot


def write_reason(db, payload, actor, code=None, can_change_status=False):
    try:
        model = db.scalar(select(LyDo).where(LyDo.id == code).with_for_update()) if code else None
        if code and model is None:
            raise HTTPException(404, 'Không tìm thấy lý do.')
        if model is not None and model.trang_thai != payload.trang_thai and not can_change_status:
            raise HTTPException(403, 'Bạn chưa có quyền đổi trạng thái lý do.')
        if model is None:
            code = 'LD' + uuid4().hex[:18]
            model = LyDo(id=code, ma_ly_do=code, created_by=actor)
            db.add(model)
        model.ten_ly_do = payload.ten_ly_do
        model.ghi_chu = payload.ghi_chu
        model.trang_thai = payload.trang_thai
        model.updated_by = actor
        model.updated_at = datetime.now(timezone.utc)
        db.flush()
        db.execute(delete(LyDoChucNang).where(LyDoChucNang.ly_do_id == model.id))
        for function in set(payload.chuc_nang_ap_dung):
            db.add(LyDoChucNang(id=uuid4().hex, ly_do_id=model.id, chuc_nang=function))
        db.flush()
        result = reason_response(db, model)
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise
