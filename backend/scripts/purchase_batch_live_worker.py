"""Approved replacement with complete pre-commit checks; callable on backup clone first."""
from collections import defaultdict
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import sys
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
import src.models
from src.core.database import engine
from src.services.purchase_batch_replacement import PurchaseBatchReplacement,APPROVED_W7_SHA
from src.services.supplier_scoring import evaluate
from src.services.nha_cung_cap_service import NhaCungCapService
from src.services.dashboard_service import DashboardService
from src.services.dashboard_tieu_thu_service import DashboardTieuThuService
from src.services.nhu_cau_nguyen_lieu_service import NhuCauNguyenLieuService
from src.services.delivery_history_service import DeliveryHistoryService

args=json.load(sys.stdin);database=args['database'];rollback_trial=args.get('rollback_trial',False)
assert (rollback_trial and database.startswith('milano_purchase_batch_trial_')) or (database=='milano_coffee' and args.get('confirmed_database')=='milano_coffee')
proposal=Path('/proposal');deployment=Path('/deployment')
plan=json.loads((proposal/'selected_plan.json').read_text(encoding='utf-8'))
source=json.loads((proposal/'source_snapshot.json').read_text(encoding='utf-8'))
replacement=PurchaseBatchReplacement(plan,source)
assert replacement.sha==APPROVED_W7_SHA and plan['name']=='W7_L30'
expected=json.loads((proposal/'W7_L30_trial_result.json').read_text(encoding='utf-8'))
baseline={r['table']:r for r in map(json.loads,(deployment/'before.jsonl').read_text(encoding='utf-8').splitlines())}
target=create_engine(engine.url.set(database=database))
D=lambda x:Decimal(str(x));Z=D(0)
canon=lambda rows:sorted(json.dumps(r,sort_keys=True) for r in rows)
mutable={'don_mua_nguyen_lieu','chi_tiet_don_mua','purchase_excel_import','phieu_nhan_nguyen_lieu',
    'chi_tiet_phieu_nhan_nguyen_lieu','giao_dich_ton_kho','ton_kho_nguyen_lieu','nha_cung_cap'}
def emit(value):print(json.dumps(value,default=str,ensure_ascii=False),flush=True)
def fingerprints(c):
    names=list(c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1")))
    return {n:{'table':n,'count':c.scalar(text(f'SELECT count(*) FROM {n}')),
        'fingerprint':c.scalar(text(f"SELECT md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text) FROM {n} x"))} for n in names}
def dependents(db):
    ncc=NhaCungCapService();dash=DashboardService();kpis=[]
    for code in sorted(r['ma_ncc'] for r in source['nha_cung_cap']):
        score,coverage,metrics=evaluate(db,code,ncc.repository)
        assert ncc.detail(db,code).diem_dieu_kien_thuong_mai==score
        kpis.append({'supplier':code,'score':score,'coverage':coverage,
            **{k:metrics[k] for k in ['so_don','so_phieu','ty_le_giao_dung_han_thuc_te','ty_le_giao_du_thuc_te',
                'ty_le_chat_luong_dat_thuc_te','thoi_gian_giao_tb_ngay']}})
    forecasts=list(db.scalars(text('SELECT ma_lich_su_du_bao FROM lich_su_du_bao ORDER BY 1')))
    return {'kpis':kpis,'overview':dash.overview(db),'purchase_stats':dash.purchase_order_stats(db),
        'inventory_stats':dash.inventory_stock_stats(db),'supplier_dashboard':dash.supplier_performance(db),
        'material_demand_stats':dash.material_demand_stats(db),
        'forecast_demand_previews':{code:NhuCauNguyenLieuService().preview(db,code) for code in forecasts},
        'consumption_2025':DashboardTieuThuService.consumption(db,'nam',year=2025),
        'consumption_2026':DashboardTieuThuService.consumption(db,'nam',year=2026)}

def postconditions(db):
    verified=replacement.verify(db)
    assert verified['orders']==verified['receipt_headers']==306 and verified['receipt_lines']==417
    assert verified['daily_rows']==4146 and verified['movements']==10077 and verified['closing_total']=='188.77'
    assert verified['closing']==expected['result']['closing']
    counts={t:db.scalar(text(f'SELECT count(*) FROM {t}')) for t in [
        'don_mua_nguyen_lieu','chi_tiet_don_mua','phieu_nhan_nguyen_lieu','chi_tiet_phieu_nhan_nguyen_lieu','purchase_excel_import']}
    assert counts=={'don_mua_nguyen_lieu':306,'chi_tiet_don_mua':417,'phieu_nhan_nguyen_lieu':306,
        'chi_tiet_phieu_nhan_nguyen_lieu':417,'purchase_excel_import':306}
    value=db.scalar(text('SELECT sum(tong_tien) FROM don_mua_nguyen_lieu'));assert value==D('3292625000')
    actual=db.execute(text("SELECT ma_nguyen_lieu,ton_kho_thuc_te,so_luong_book FROM ton_kho_nguyen_lieu WHERE ngay_ghi_nhan=DATE '2026-11-22' ORDER BY 1")).all()
    assert len(actual)==6 and {m:str(q) for m,q,h in actual}==expected['result']['closing'] and all(h==0 for m,q,h in actual)
    queries={
        'old_orders_remaining':('SELECT count(*) FROM don_mua_nguyen_lieu WHERE ma_don_mua=ANY(:ids)',[r['ma_don_mua'] for r in source['don_mua_nguyen_lieu']]),
        'old_receipts_remaining':('SELECT count(*) FROM phieu_nhan_nguyen_lieu WHERE ma_phieu_nhan=ANY(:ids)',[r['ma_phieu_nhan'] for r in source['phieu_nhan_nguyen_lieu']]),
        'old_inbound_remaining':('SELECT count(*) FROM giao_dich_ton_kho WHERE id=ANY(:ids)',[r['ma_giao_dich_kho'] for r in source['chi_tiet_phieu_nhan_nguyen_lieu']])}
    checks={k:db.scalar(text(sql),{'ids':ids}) for k,(sql,ids) in queries.items()}
    for name,sql in {
        'old_SIMPO_metadata_remaining':"SELECT count(*) FROM purchase_excel_import WHERE ma_tham_chieu LIKE 'SIMPO%'",
        'purchase_lines_below_1kg':"SELECT count(*) FROM chi_tiet_don_mua WHERE so_luong_mua<1",
        'unlinked_inbound':"SELECT count(*) FROM giao_dich_ton_kho m LEFT JOIN chi_tiet_phieu_nhan_nguyen_lieu l ON l.ma_giao_dich_kho=m.id WHERE m.loai='NHAP' AND l.id IS NULL",
        'unlinked_outbound':"SELECT count(*) FROM giao_dich_ton_kho m LEFT JOIN chi_tiet_phieu_xuat_lich_su l ON l.ma_giao_dich_kho=m.id WHERE m.loai='XUAT' AND l.ma_phieu_xuat IS NULL",
        'duplicate_receipt_movement':"SELECT count(*) FROM (SELECT ma_giao_dich_kho FROM chi_tiet_phieu_nhan_nguyen_lieu GROUP BY 1 HAVING count(*)>1) x",
        'unvalidated_fk':"SELECT count(*) FROM pg_constraint WHERE contype='f' AND connamespace='public'::regnamespace AND NOT convalidated",
        'negative_stock':"SELECT count(*) FROM giao_dich_ton_kho WHERE ton_truoc<0 OR ton_sau<0",
    }.items():checks[name]=db.scalar(text(sql))
    assert not any(checks.values()),checks
    assert db.scalar(text('SELECT min(so_luong_mua) FROM chi_tiet_don_mua'))==D(2)
    actual_out={r['id']:r for r in db.scalars(text("SELECT to_jsonb(t) FROM giao_dich_ton_kho t WHERE loai='XUAT'"))}
    for old in replacement.issues:
        assert {k:v for k,v in old.items() if k not in ['ton_truoc','ton_sau']}=={
            k:v for k,v in actual_out[old['id']].items() if k not in ['ton_truoc','ton_sau']}
    opening=list(db.scalars(text("SELECT to_jsonb(t) FROM giao_dich_ton_kho t WHERE loai='TON_DAU_KY'")))
    canon=lambda rows:sorted(json.dumps(r,sort_keys=True) for r in rows)
    assert canon(opening)==canon([r for r in source['giao_dich_ton_kho'] if r['loai']=='TON_DAU_KY'])
    derived=dependents(db)
    assert derived['overview']['don_mua']['DA_NHAN_HANG']==306
    assert derived['overview']['mua_hang']['gia_tri_da_nhan_hang']==value
    assert derived['purchase_stats']['tong_so_don_mua']==306 and D(derived['purchase_stats']['tong_gia_tri_mua'])==value
    expected_kpi={r['supplier']:r for r in expected['after']['kpis']}
    for r in derived['kpis']:
        e=expected_kpi[r['supplier']]
        for key in r:
            if key=='supplier':continue
            assert r[key]==(D(e[key]) if e[key] is not None else None),(r['supplier'],key,r[key],e[key])
    history=DeliveryHistoryService.read(db);assert len(history)==306 and sum(len(r['chi_tiet']) for r in history)==417
    return {'verified':verified,'counts':counts,'purchase_value':value,'checks':checks,'dependent_reports':derived}

with target.connect() as c:
    c.execute(text("SET TIME ZONE 'UTC'"));c.commit()
    retry=c.scalar(text("SELECT count(*) FROM purchase_excel_import WHERE ma_tham_chieu LIKE 'B2PO%'"))>0;c.rollback()
    outer=c.begin();db=Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False)
    try:
        if retry:c.execute(text('SET TRANSACTION READ ONLY'))
        c.execute(text("SET LOCAL lock_timeout='20s'"))
        names=list(c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1")))
        if not retry:c.execute(text('LOCK TABLE '+','.join('public.'+n for n in names)+' IN SHARE ROW EXCLUSIVE MODE'))
        before=fingerprints(c)
        if retry:assert all(before[n]==baseline[n] for n in baseline if n not in mutable),'Protected data differs from deployment baseline'
        else:assert before==baseline,'Project changed after backup/preflight; no replacement allowed'
        before_reports=dependents(db)
        result=replacement.replace(db,confirmed_database=args.get('confirmed_database'),progress=lambda value:emit({'progress':value}))
        assert result['outcome'] in (['NOOP_VERIFIED'] if retry else ['REPLACED_ON_TRIAL','REPLACED_ON_PROJECT'])
        checks=postconditions(db)
        after=fingerprints(c)
        protected={n:before[n]==after[n] for n in before if n not in mutable};assert all(protected.values()),protected
        for key in ['consumption_2025','consumption_2026']:
            assert before_reports[key]==checks['dependent_reports'][key]
        for code,preview in before_reports['forecast_demand_previews'].items():
            latest=checks['dependent_reports']['forecast_demand_previews'][code]
            assert {r['ma_nguyen_lieu']:r['nhu_cau_du_bao_kg'] for r in preview['chi_tiet']}=={
                r['ma_nguyen_lieu']:r['nhu_cau_du_bao_kg'] for r in latest['chi_tiet']}
        # Explicitly verify supplier master fields outside the three derived KPIs.
        supplier_columns={'diem_dieu_kien_thuong_mai','ty_le_giao_dung_han_thuc_te','ty_le_giao_du_thuc_te'}
        current_suppliers=list(db.scalars(text('SELECT to_jsonb(t) FROM nha_cung_cap t')))
        scrub=lambda rows:canon([{k:v for k,v in r.items() if k not in supplier_columns} for r in rows])
        assert scrub(current_suppliers)==scrub(source['nha_cung_cap'])
        emit({'pre_commit_checks_passed':True,'daily_rows':4146,'orders':306,'receipt_lines':417,'purchase_value':str(checks['purchase_value']),
            'closing':result['closing'],'protected_tables':len(protected)})
        db.commit()
        if rollback_trial:outer.rollback()
        else:outer.commit()
    except Exception:
        db.close();outer.rollback();raise
    finally:db.close()
    if rollback_trial:
        assert fingerprints(c)==baseline;c.rollback()
        emit({'passed':True,'rollback_trial':True,'database':database,'all_precommit_checks_passed':True,
            'all_rows_restored':True,'result':result,'checks':checks,'protected_tables':protected})
    else:
        committed=fingerprints(c);c.rollback()
        outer=c.begin();c.execute(text('SET TRANSACTION READ ONLY'));db=Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False)
        try:
            repeat=replacement.replace(db,confirmed_database='milano_coffee');assert repeat['outcome']=='NOOP_VERIFIED'
            verified=postconditions(db);db.commit();outer.commit()
        finally:db.close()
        assert fingerprints(c)==committed;c.rollback()
        daily=[]
        with Session(c) as db:
            db.execute(text('SET TRANSACTION READ ONLY'))
            for r in db.execute(text('''SELECT s.ngay_ghi_nhan AS day,s.ma_nguyen_lieu AS material,s.ton_kho_thuc_te AS closing,
              coalesce(sum(m.so_luong) FILTER (WHERE m.loai='NHAP'),0) AS inbound,
              -coalesce(sum(m.so_luong) FILTER (WHERE m.loai='XUAT'),0) AS outbound
              FROM ton_kho_nguyen_lieu s LEFT JOIN giao_dich_ton_kho m ON m.ma_nguyen_lieu=s.ma_nguyen_lieu AND m.ngay_kiem_ke=s.ngay_ghi_nhan
              GROUP BY s.ngay_ghi_nhan,s.ma_nguyen_lieu ORDER BY 1,2''')).mappings():
                want=replacement.daily[(r['day'],r['material'])]
                assert r['closing']==D(want['closing']) and r['inbound']==D(want['in']) and r['outbound']==D(want['out'])
                daily.append({**dict(r),'opening':want['opening'],'plan_closing':want['closing'],'difference':0})
        emit({'artifact':'daily_reconciliation','rows':daily})
        emit({'passed':True,'database':database,'simulation':True,'committed':True,'replacement_performed':not retry,'result':result,'post_commit':verified,
            'repeat':repeat['outcome'],'repeat_unchanged':True,'protected_tables':protected,'before_reports':before_reports,
            'row_counts':{n:r['count'] for n,r in committed.items()}})
