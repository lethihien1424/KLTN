"""Runs via backend Python, writes ONLY a named temporary clone and rolls back.

No migration or monkey patch. Service commits use SQLAlchemy savepoints inside
an outer transaction. A failed probe also rolls back the outer transaction.
"""
import base64
from collections import Counter
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
import json
import sys
from types import SimpleNamespace
from uuid import uuid4
from openpyxl import Workbook, load_workbook
from sqlalchemy import create_engine, text, select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
import src.models
from src.core.database import engine
from src.models.ke_hoach_san_xuat_model import KeHoachSanXuat
from src.models.stock_movement_model import StockReservation
from src.services.stock_excel_service import StockExcelService, COLUMNS as STOCK_COLS
from src.services.delivery_excel_service import DeliveryExcelService, PRICED_COLUMNS
from src.services.purchase_excel_service import PurchaseExcelService, COLUMNS as PO_COLS
from src.services.don_mua_service import DonMuaService
from src.schemas.don_mua_schema import DonMuaCreate, DonMuaNhanHangRequest
from src.services.stock_production_service import StockProductionService, IssueRequest

args=json.load(sys.stdin)
clone=args['clone']
assert clone.startswith('milano_inventory_probe_') and clone!='milano_coffee'
raw=base64.b64decode(args['preview'])
book=load_workbook(BytesIO(raw),read_only=True,data_only=True)
def rows(sheet):
    return [tuple(r) for r in book[sheet].iter_rows(min_row=4,values_only=True) if r[0] is not None]
opening=rows('TonDauKy'); pos=rows('DonMua'); details=rows('CTDonMua'); receives=rows('NhanNhap')
lots=rows('LoSanXuat'); issues=rows('XuatSX')
def dt(value):
    if isinstance(value,datetime): return value.date()
    if isinstance(value,date): return value
    return date.fromisoformat(str(value)[:10])
def dec(v): return Decimal(str(v))
def xlsx(sheet,headers,data):
    wb=Workbook(); ws=wb.active; ws.title=sheet; ws.append(headers)
    for r in data: ws.append(r)
    buf=BytesIO(); wb.save(buf); wb.close(); return buf.getvalue()
stock_bytes=xlsx('TonKho',STOCK_COLS,[[r[1],r[4],r[6],r[7],dt(r[0]),r[8],r[9]] for r in opening])
po=pos[0]; pl=[r for r in details if r[0]==po[0]]; rl=[r for r in receives if r[1]==po[0]]
po_bytes=xlsx('DonMua',PO_COLS,[[r[0],po[1],r[1],r[3],r[4],r[5],dt(po[6]),'MO_PHONG; historical date must be retained'] for r in pl])
legacy_bytes=xlsx('LichSuGiaoHang',PRICED_COLUMNS,[[r[1],r[3],r[2],dt(r[4]),dt(r[5]),dt(r[6]),r[7],r[8],r[9],r[10],r[11],r[12],True,None,'MO_PHONG; KPI-only; does not stock',r[14]] for r in rl])
report={'scope':'REPRESENTATIVE_EXISTING_SERVICE_PROBE_ONLY_NOT_FULL_IMPORT',
        'files':{'TonDauKy_template_preview_ONLY.xlsx':base64.b64encode(stock_bytes).decode()},
        'template_mapping':{'original_workbook_has_warning_and_custom_headers':True,
          'opening_companion':{'sheet':'TonKho','headers':STOCK_COLS,'rows':len(opening)},
          'purchase':{'sheet':'DonMua','headers':PO_COLS},
          'legacy_receipts':{'sheet':'LichSuGiaoHang','headers':PRICED_COLUMNS}}}
target=create_engine(engine.url.set(database=clone),echo=False)
with target.connect() as connection:
    outer=connection.begin()
    db=Session(bind=connection,join_transaction_mode='create_savepoint')
    try:
        assert db.scalar(text('SELECT current_database()'))==clone
        actor=db.execute(text("SELECT ma_nguoi_dung FROM users WHERE trang_thai='HOAT_DONG' ORDER BY ma_nguoi_dung LIMIT 1")).scalar_one()
        db.info['audit_actor']={'ma_nguoi_dung':actor}
        def state():
            return {r['ma_nguyen_lieu']:{k:str(v) for k,v in r.items() if k!='ma_nguyen_lieu'} for r in db.execute(text('SELECT ma_nguyen_lieu,ngay_ghi_nhan,ton_kho_thuc_te,so_luong_book,ton_kho_an_toan,ton_kho_toi_da FROM ton_kho_nguyen_lieu ORDER BY ma_nguyen_lieu,ngay_ghi_nhan')).mappings()}
        def moves():
            return [dict(r) for r in db.execute(text('SELECT ma_nguyen_lieu,loai,ngay_kiem_ke,so_luong,ton_truoc,ton_sau,giu_truoc,giu_sau,tham_chieu FROM giao_dich_ton_kho ORDER BY thoi_gian,id')).mappings()]
        def reject(call):
            try: call()
            except HTTPException as exc: return {'status':exc.status_code,'detail':exc.detail}
            raise AssertionError('Expected validation rejection')
        stocksvc=StockExcelService()
        report['original_workbook_native_stock_rejection']=reject(lambda: stocksvc.import_file(db,raw,'preview.xlsx',True))
        report['opening_import']=stocksvc.import_file(db,stock_bytes,'opening.xlsx',True)
        s0=state(); assert len(s0)==6
        report['opening_snapshot']=s0
        # Native purchase workbook cannot backdate placement or due date.
        report['native_purchase_historical_preview']=PurchaseExcelService().preview(db,po_bytes,'historical_po.xlsx')
        assert not report['native_purchase_historical_preview']['valid']
        # Current non-Excel service supports historical purchase/receipt dates.
        svc=DonMuaService()
        made=svc.create(db,DonMuaCreate(ma_ncc=po[1],ngay_dat_hang=dt(po[3]),ngay_du_kien_giao=dt(po[6]),
             chi_tiet=[{'ma_nguyen_lieu':r[1],'so_luong_mua':dec(r[3])} for r in pl]),SimpleNamespace(ma_nguoi_dung=actor))
        code=made['ma_don_mua']; svc.approve(db,code,SimpleNamespace(ma_nguoi_dung=actor))
        receipt=DonMuaNhanHangRequest(ngay_giao_thuc_te=dt(rl[0][6]),request_id=uuid4().hex,hoan_tat=True,
            chi_tiet=[{'ma_chi_tiet_don_mua':r['ma_chi_tiet_don_mua'],'so_luong_thuc_nhan':r['so_luong_mua'],
                       'so_luong_giao':r['so_luong_mua'],'so_luong_dat_chat_luong':r['so_luong_mua'],'so_luong_khong_dat':0} for r in made['chi_tiet']])
        svc.receive(db,code,receipt)
        s1=state(); m1=moves()
        # Idempotency may return original response or reject, but never stock twice.
        try: repeat=svc.receive(db,code,receipt)
        except HTTPException as exc: repeat={'status':exc.status_code,'detail':exc.detail}
        assert state()==s1 and len(moves())==len(m1)
        report['normal_receipt']={'source_po':po[0],'date':str(receipt.ngay_giao_thuc_te),
           'received_quantities':{r[7]:str(r[12]) for r in rl},'repeat_no_double_stock':True,'repeat_response':repeat}
        for r in rl:
            assert dec(s1[r[7]]['ton_kho_thuc_te'])-dec(s0[r[7]]['ton_kho_thuc_te'])==dec(r[12])
        report['legacy_receipt']=DeliveryExcelService().import_file(db,legacy_bytes,'legacy.xlsx',True)
        assert state()==s1 and len(moves())==len(m1)
        report['legacy_receipt_no_stock_and_no_movement']=True
        # Select a real historical lot with surplus reservation and enough stock.
        chosen=None
        bylot={}
        for r in issues: bylot.setdefault(r[0],[]).append(r)
        for lot in lots:
            lines=bylot[lot[0]]
            if any(dec(r[10])>0 for r in lines) and all(dec(r[8])<=dec(s1[r[6]]['ton_kho_thuc_te']) for r in lines):
                chosen=lot; break
        assert chosen
        lines=bylot[chosen[0]]
        plan=KeHoachSanXuat(ma_don_hang=chosen[1],ngay_ban=dt(chosen[5]),ma_san_pham=chosen[3],so_luong=int(chosen[4]),trang_thai_san_xuat='CHO_SAN_XUAT')
        db.add(plan); db.flush(); plan_code=plan.ma_ke_hoach; db.commit()
        prod=StockProductionService(); prod.reserve(db,plan_code)
        reserved={r.ma_nguyen_lieu:dec(r.so_luong_giu) for r in db.scalars(select(StockReservation).where(StockReservation.ma_ke_hoach==plan_code))}
        assert reserved=={r[6]:dec(r[8]) for r in lines}
        payload=IssueRequest(request_id=uuid4().hex,chi_tiet=[{'ma_nguyen_lieu':r[6],'so_luong':dec(r[9])} for r in lines])
        prod.issue(db,plan_code,payload); s2=state()
        for r in lines:
            assert dec(s1[r[6]]['ton_kho_thuc_te'])-dec(s2[r[6]]['ton_kho_thuc_te'])==dec(r[9])
            assert dec(s2[r[6]]['so_luong_book'])==dec(r[10])
        prod.cancel(db,plan_code); s3=state()
        assert all(dec(s3[c]['so_luong_book'])==0 for c in s3)
        assert all(s2[c]['ton_kho_thuc_te']==s3[c]['ton_kho_thuc_te'] for c in s3)
        movement_count=len(moves()); prod.issue(db,plan_code,payload)
        assert state()==s3 and len(moves())==movement_count
        fresh=payload.model_copy(update={'request_id':uuid4().hex})
        report['issue_new_request_after_release']=reject(lambda:prod.issue(db,plan_code,fresh))
        report['reserve_again_after_release']=reject(lambda:prod.reserve(db,plan_code))
        try:
            with db.begin_nested():
                db.execute(text("UPDATE ke_hoach_san_xuat SET trang_thai_san_xuat='DA_SAN_XUAT' WHERE ma_ke_hoach=:code"),{'code':plan_code})
                db.flush()
        except IntegrityError as exc:
            report['completed_status_rejected']={'sqlstate':exc.orig.pgcode,'constraint':exc.orig.diag.constraint_name}
        else: raise AssertionError('Expected completed-status CHECK failure')
        report['production_probe']={'source_lot':chosen[0],'sales_order':chosen[1],'historical_date':str(dt(chosen[5])),
            'reserved':{k:str(v) for k,v in reserved.items()},'issued':{r[6]:str(r[9]) for r in lines},
            'released':{r[6]:str(r[10]) for r in lines},'actual_rounding_accepted':True,
            'release_changes_only_held':True,'same_request_no_reissue':True,
            'plan_status_after_release':db.scalar(text('SELECT trang_thai_san_xuat FROM ke_hoach_san_xuat WHERE ma_ke_hoach=:code'),{'code':plan_code})}
        report['movements']=moves(); report['ending_snapshot']=state()
        report['receipt_sources']=[dict(r) for r in db.execute(text('SELECT nguon,count(*) AS headers FROM phieu_nhan_nguyen_lieu GROUP BY nguon')).mappings()]
        report['snapshot_rows']=db.scalar(text('SELECT count(*) FROM ton_kho_nguyen_lieu'))
        # Current services mutate latest opening snapshot; they do not build 691 daily snapshots.
        report['snapshot_dates']=[str(r[0]) for r in db.execute(text('SELECT DISTINCT ngay_ghi_nhan FROM ton_kho_nguyen_lieu ORDER BY 1'))]
        recon=[]
        for c in s0:
            incoming=sum((dec(r[12]) for r in rl if r[7]==c),Decimal(0))
            outgoing=sum((dec(r[9]) for r in lines if r[6]==c),Decimal(0))
            actual=dec(s3[c]['ton_kho_thuc_te']); expected=dec(s0[c]['ton_kho_thuc_te'])+incoming-outgoing
            assert actual==expected
            recon.append({'material':c,'opening':s0[c]['ton_kho_thuc_te'],'in':str(incoming),'out':str(outgoing),'end':str(actual),'balanced':True})
        report['sample_reconciliation']=recon
        report['check_constraints']=[dict(r) for r in db.execute(text("SELECT conname,pg_get_constraintdef(oid) AS definition FROM pg_constraint WHERE conrelid='ke_hoach_san_xuat'::regclass AND contype='c'" )).mappings()]
        report['full_import_ready']=False
    finally:
        db.close()
        outer.rollback()
        book.close()
print(json.dumps(report,ensure_ascii=False,default=str))
