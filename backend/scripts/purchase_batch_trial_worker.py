"""Run scoped replacement, rollback/idempotency tests and dependent read services on clones."""
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import sys
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
import src.models
from src.core.database import engine
from src.services.purchase_batch_replacement import PurchaseBatchReplacement,fingerprint
from src.services.delivery_kpi_service import DeliveryKpiService
from src.services.nha_cung_cap_service import NhaCungCapService
from src.services.supplier_scoring import evaluate
from src.services.dashboard_service import DashboardService
from src.services.dashboard_tieu_thu_service import DashboardTieuThuService
from src.services.delivery_history_service import DeliveryHistoryService
from src.services.don_mua_service import DonMuaService
from src.services.stock_detail_service import filtered_stocks,stock_detail
from src.services.historical_issue_reader import historical_issues

OUT=Path('/proposal');args=json.load(sys.stdin)
assert args['clone'].startswith('milano_purchase_batch_trial_')
source=json.loads((OUT/'source_snapshot.json').read_text(encoding='utf-8'))
plan=json.loads((OUT/(args['variant']+'.json')).read_text(encoding='utf-8'))
from hashlib import sha256
plan['plan_sha256']=sha256(json.dumps(plan,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
replacement=PurchaseBatchReplacement(plan,source)
if args.get('test_rollback',False):
    bad=json.loads((OUT/'STRESS_PACK_250_10.json').read_text(encoding='utf-8'))
    bad['plan_sha256']=sha256(json.dumps(bad,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
    try:PurchaseBatchReplacement(bad,source)
    except ValueError as exc:assert 'infeasible' in str(exc)
    else:raise AssertionError('Infeasible pack sizes were accepted')
target=create_engine(engine.url.set(database=args['clone']))
def emit(v):print(json.dumps(v,default=str,ensure_ascii=False),flush=True)
def fingerprints(c):
    return {n:c.scalar(text(f"SELECT md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text) FROM public.{n} x"))
        for n in c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1")).all()}
def dependents(db):
    dashboard=DashboardService();ncc=NhaCungCapService()
    kpis=[]
    for code in sorted(r['ma_ncc'] for r in source['nha_cung_cap']):
        score,coverage,metrics=evaluate(db,code,ncc.repository)
        stored=ncc.detail(db,code).diem_dieu_kien_thuong_mai
        assert stored==score
        kpis.append({'supplier':code,'name':ncc.detail(db,code).ten_ncc,'score':score,'coverage':coverage,
            **{k:metrics[k] for k in ['so_don','so_don_da_nhan','so_don_dang_giao','so_phieu','ty_le_giao_dung_han_thuc_te',
               'ty_le_giao_du_thuc_te','ty_le_chat_luong_dat_thuc_te','thoi_gian_giao_tb_ngay']}})
    return {'kpis':kpis,'overview':dashboard.overview(db),'purchase_stats':dashboard.purchase_order_stats(db),
        'inventory_stats':dashboard.inventory_stock_stats(db),'supplier_dashboard':dashboard.supplier_performance(db),
        'consumption_2025':DashboardTieuThuService.consumption(db,'nam',year=2025),
        'consumption_2026':DashboardTieuThuService.consumption(db,'nam',year=2026)}

with target.connect() as c:
    c.execute(text("SET TIME ZONE 'UTC'"));c.commit()
    baseline=fingerprints(c);c.rollback()
    assert baseline==json.loads((OUT/'source_inventory.json').read_text(encoding='utf-8'))['fingerprints'],'Backup clone differs from source'
    with Session(c) as db:
        db.execute(text('SET TRANSACTION READ ONLY'));before=dependents(db);scope=replacement.audit_scope(db)
    c.rollback()
    if args.get('test_rollback',False):
        outer=c.begin();db=Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False)
        try:
            replacement.replace(db,fail_after_receipts=2)
            raise AssertionError('Failure injection did not occur')
        except RuntimeError as exc:assert str(exc)=='INJECTED_REPLACEMENT_FAILURE'
        finally:db.close();outer.rollback()
        assert fingerprints(c)==baseline;c.rollback();emit({'test':'atomic_rollback_after_receipt_commits','passed':True})
    outer=c.begin();db=Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False)
    try:
        result=replacement.replace(db,progress=lambda value:emit({'progress':value}))
        db.commit();outer.commit()
    except Exception:
        db.close();outer.rollback();raise
    finally:db.close()
    after_first=fingerprints(c);c.rollback()
    outer=c.begin();c.execute(text('SET TRANSACTION READ ONLY'));db=Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False)
    try:
        repeat=replacement.replace(db);db.commit();outer.commit()
    finally:db.close()
    assert repeat['outcome']=='NOOP_VERIFIED' and fingerprints(c)==after_first;c.rollback()
    mutable={'don_mua_nguyen_lieu','chi_tiet_don_mua','purchase_excel_import','phieu_nhan_nguyen_lieu',
        'chi_tiet_phieu_nhan_nguyen_lieu','ton_kho_nguyen_lieu','giao_dich_ton_kho','nha_cung_cap'}
    preserved={n:baseline[n]==after_first[n] for n in baseline if n not in mutable}
    assert all(preserved.values()),preserved
    with Session(c) as db:
        db.execute(text('SET TRANSACTION READ ONLY'));verified=replacement.verify(db);after=dependents(db)
        assert after['overview']['don_mua']['DA_NHAN_HANG']==plan['order_count']
        assert after['overview']['mua_hang']['gia_tri_da_nhan_hang']==Decimal(plan['total_value'])
        assert after['purchase_stats']['tong_so_don_mua']==plan['order_count']
        assert Decimal(str(after['purchase_stats']['tong_gia_tri_mua']))==Decimal(plan['total_value'])
        assert before['consumption_2025']==after['consumption_2025'] and before['consumption_2026']==after['consumption_2026']
        history=DeliveryHistoryService.read(db)
        assert len(history)==plan['receipt_count'] and sum(len(r['chi_tiet']) for r in history)==plan['line_count']
        receipt=DeliveryHistoryService.detail(db,history[0]['ma_phieu_nhan']);assert receipt['chi_tiet']
        assert len(DonMuaService().list(db))==plan['order_count']
        assert historical_issues(db,0,50,'')['total']==5099
        assert historical_issues(db,0,50,'MP50000000002')['total']==1
        latest=filtered_stocks(db)
        assert len(latest)==6 and all(r['hang_dang_ve']==0 for r in latest)
        for r in latest:assert not stock_detail(db,r['ma_nguyen_lieu'])['giu_theo_ke_hoach']
        receipt_export=DeliveryHistoryService.export(db)
        (OUT/(args['variant']+'_receipt_export.xlsx')).write_bytes(receipt_export)
        # FK definitions are still enabled/validated; no constraints were disabled.
        assert db.scalar(text("SELECT count(*) FROM pg_constraint WHERE contype='f' AND connamespace='public'::regnamespace AND NOT convalidated"))==0
    if args.get('test_rollback',False):
        outer=c.begin();db=Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False)
        try:
            db.execute(text("UPDATE purchase_excel_import SET ghi_chu='CORRUPTED' WHERE ma_tham_chieu=(SELECT min(ma_tham_chieu) FROM purchase_excel_import)"))
            try:replacement.replace(db)
            except ValueError as exc:assert 'Order mismatch' in str(exc)
            else:raise AssertionError('Changed replacement accepted as NOOP')
        finally:db.close();outer.rollback()
        assert fingerprints(c)==after_first;c.rollback()
    report={'passed':True,'variant':args['variant'],'clone':args['clone'],'simulation':True,'scope':scope,'result':result,
        'post_commit_verification':verified,'repeat':repeat['outcome'],'repeat_unchanged':True,
        'rollback_test':args.get('test_rollback',False),'corrupted_repeat_rejected':args.get('test_rollback',False),
        'infeasible_candidate_rejected_before_writes':args.get('test_rollback',False),
        'protected_tables':preserved,'before':before,'after':after,'read_services_and_receipt_export_passed':True}
    (OUT/(args['variant']+'_trial_result.json')).write_text(json.dumps(report,default=str,ensure_ascii=False,indent=2),encoding='utf-8')
    emit({'passed':True,'variant':args['variant'],'orders':plan['order_count'],'closing':result['closing_total']})
