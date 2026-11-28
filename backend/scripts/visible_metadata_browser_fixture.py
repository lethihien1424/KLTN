"""Seed metadata cases only in the existing guarded disposable test database."""
import contextlib
from io import StringIO, BytesIO
import json
import sys
from pathlib import Path
from uuid import uuid4
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, '/app')
from sqlalchemy import select, text, func
from sqlalchemy.orm import Session
from openpyxl import Workbook
from demand_browser_fixture import seed as seed_demand, guard
from src.core.database import engine
from src.models.user_model import User
from src.models.note_provenance_model import NoteProvenance
from src.models.delivery_receipt_model import DeliveryReceipt
from src.models.purchase_excel_import import PurchaseExcelImport
from src.services.purchase_excel_service import PurchaseExcelService, COLUMNS
from src.services.don_mua_service import DonMuaService
from src.services.delivery_history_service import DeliveryHistoryService
from src.schemas.don_mua_schema import DonMuaNhanHangRequest
from src.services.stock_accounting_service import local_today

TAG = 'MO_PHONG PURCHASE_BATCH_V2 SHA256=' + 'a'*64


def seed():
    capture = StringIO()
    with contextlib.redirect_stdout(capture):
        seed_demand()
    session = json.loads(capture.getvalue())
    with Session(engine) as db:
        guard(db)
        user = db.get(User, 'U_BROWSER')
        db.info['audit_actor'] = {'ma_nguoi_dung':user.ma_nguoi_dung}
        today = local_today()
        # Exercise the actual Excel import path, not just an ORM insert.
        book = Workbook(); sheet = book.active; sheet.title = 'DonMua'; sheet.append(COLUMNS)
        sheet.append(['B2PO_ONLY', 'SUP1', 'M_B', 2, 'kg', 100000, today, TAG])
        sheet.append(['B2PO_MIXED', 'SUP1', 'M_B', 1, 'kg', 100000, today, 'Giao kho số 2, giữ nguyên PN0123; ' + TAG])
        buffer = BytesIO(); book.save(buffer)
        report = PurchaseExcelService().import_file(db, buffer.getvalue(), 'test-source.xlsx', True, user)
        assert report.get('imported', 0) == 2, report
        meta = db.get(PurchaseExcelImport, 'B2PO_MIXED')
        orders = DonMuaService()
        order = orders.approve(db, meta.ma_don_mua, user)
        orders.receive(db, order['ma_don_mua'], DonMuaNhanHangRequest(ngay_giao_thuc_te=today, request_id=uuid4().hex, hoan_tat=True,
            ghi_chu='Giao đủ một kg; MO_PHONG B2PN_META SHA256='+'a'*64,
            chi_tiet=[dict(ma_chi_tiet_don_mua=order['chi_tiet'][0]['ma_chi_tiet_don_mua'], so_luong_thuc_nhan=1)]))
        # Legacy representation: simulate an existing raw stored annotation in
        # the test DB only. New writes above already split it into provenance.
        db.execute(text("UPDATE purchase_excel_import SET ghi_chu=:note WHERE ma_tham_chieu='B2PO_ONLY'"), {'note':TAG})
        db.commit()
    print(json.dumps(session))


def verify():
    with Session(engine) as db:
        name = guard(db)
        only = db.get(PurchaseExcelImport, 'B2PO_ONLY')
        mixed = db.get(PurchaseExcelImport, 'B2PO_MIXED')
        assert only.ghi_chu == TAG, 'Legacy history must not be rewritten on read'
        assert mixed.ghi_chu == 'Giao kho số 2, giữ nguyên PN0123'
        assert DonMuaService().detail(db, only.ma_don_mua)['ghi_chu'] is None
        receipt = db.scalar(select(DeliveryReceipt).where(DeliveryReceipt.ma_don_mua == mixed.ma_don_mua))
        assert receipt.ghi_chu == 'Giao đủ một kg'
        assert TAG not in json.dumps(DeliveryHistoryService.detail(db, receipt.ma_phieu_nhan), default=str)
        assert db.scalar(select(func.count()).select_from(NoteProvenance)) >= 3
        print(json.dumps({'database':name,'passed':True,'legacy_note_unchanged':True,'business_note_preserved':True,'internal_provenance_retained':True}))


if __name__ == '__main__':
    {'seed':seed,'verify':verify}[sys.argv[1]]()
