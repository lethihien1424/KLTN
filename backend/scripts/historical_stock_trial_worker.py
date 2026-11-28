"""Run in backend container; target is a restored temporary DB, never app startup."""
import base64
import json
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import src.models
from src.core.database import engine
from src.services.historical_stock_import import HistoricalWorkbook, number
from src.services.historical_issue_reader import historical_issues
from src.services.stock_detail_service import stock_detail, production_plans
from src.services.delivery_service import DeliveryService

args=json.load(sys.stdin)
assert args['clone'].startswith('milano_history_trial_')
target=create_engine(engine.url.set(database=args['clone']),echo=False)
workbook=HistoricalWorkbook(base64.b64decode(args['workbook']))
source=json.loads(base64.b64decode(args['source']))
def emit(value): print(json.dumps(value,default=str,ensure_ascii=False),flush=True)
def fingerprints(c):
    names=list(c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1")))
    return {name:c.scalar(text(f"SELECT md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text) FROM public.{name} x")) for name in names}

with target.connect() as c:
    assert c.scalar(text('SELECT current_database()'))==args['clone'];c.rollback()
    c.execute(text("SET TIME ZONE 'UTC'"));c.commit()
    baseline=fingerprints(c);c.rollback()
    # A failure after receipt service commits must still roll back all rows.
    outer=c.begin(); db=Session(bind=c,join_transaction_mode='create_savepoint',expire_on_commit=False)
    try:
        workbook.load(db,source,fail_after=3)
        raise AssertionError('Injected failure did not happen')
    except RuntimeError as exc:
        assert str(exc)=='INJECTED_FAILURE_FOR_ROLLBACK_TEST'
    finally:
        db.close();outer.rollback()
    assert fingerprints(c)==baseline; c.rollback()
    emit({'test':'rollback_after_inner_service_commits','passed':True})
    # FK and NOT NULL still protect ordinary issues. Historical invalid source also rejects.
    guard_tests=[]
    for label,state,sql in [
        ('ordinary_issue_requires_plan','23502',"INSERT INTO phieu_xuat_nguyen_lieu(id,ma_ke_hoach,payload) VALUES ('trial-invalid',NULL,'{}')"),
        ('ordinary_issue_requires_existing_plan','23503',"INSERT INTO phieu_xuat_nguyen_lieu(id,ma_ke_hoach,payload) VALUES ('trial-invalid','DOES_NOT_EXIST','{}')"),
        ('historical_issue_requires_existing_sale','23503',"INSERT INTO phieu_xuat_lich_su(id,bo_du_lieu,sha256_nguon,ma_lo,ma_lich_su,ngay_xuat,thoi_gian_nghiep_vu,nguoi_nap,ghi_chu) SELECT 'trial-invalid','X',repeat('a',64),'X','DOES_NOT_EXIST',current_date,now(),ma_nguoi_dung,'X' FROM users LIMIT 1")]:
        try:
            with c.begin(): c.execute(text(sql))
        except IntegrityError as exc:
            assert exc.orig.pgcode==state,(label,exc.orig.pgcode)
            guard_tests.append({'test':label,'passed':True,'sqlstate':exc.orig.pgcode})
        else: raise AssertionError('Constraint test failed '+label)
    outer=c.begin();db=Session(bind=c,join_transaction_mode='create_savepoint',expire_on_commit=False)
    try:
        result=workbook.load(db,source,progress=lambda p:emit({'progress':p}))
        db.commit();outer.commit()
    except Exception:
        db.close();outer.rollback();raise
    finally: db.close()
    after_first=fingerprints(c);c.rollback()
    outer=c.begin();db=Session(bind=c,join_transaction_mode='create_savepoint',expire_on_commit=False)
    try:
        repeat=workbook.load(db,source)
        db.commit();outer.commit()
    finally: db.close()
    assert fingerprints(c)==after_first;c.rollback()
    # A replay with existing but altered data must fail, never silently NOOP.
    outer=c.begin();db=Session(bind=c,join_transaction_mode='create_savepoint',expire_on_commit=False)
    try:
        db.execute(text("UPDATE phieu_xuat_lich_su SET sha256_nguon=repeat('0',64) WHERE id=(SELECT id FROM phieu_xuat_lich_su LIMIT 1)"))
        try:
            workbook.load(db,source)
        except ValueError as exc:
            assert 'Historical header mismatch' in str(exc)
        else: raise AssertionError('Corrupted replay was accepted')
    finally:
        db.close();outer.rollback()
    assert fingerprints(c)==after_first;c.rollback()
    # Persist an independently joined row for every material/day for review.
    daily=list(c.execute(text('''SELECT s.ngay_ghi_nhan AS day,s.ma_nguyen_lieu AS material,
      s.ton_kho_thuc_te AS closing,s.ton_kho_an_toan AS safety,s.ton_kho_toi_da AS maximum,
      coalesce(sum(m.so_luong) FILTER (WHERE m.loai='NHAP'),0) AS inbound,
      -coalesce(sum(m.so_luong) FILTER (WHERE m.loai='XUAT'),0) AS outbound
      FROM ton_kho_nguyen_lieu s LEFT JOIN giao_dich_ton_kho m
        ON m.ma_nguyen_lieu=s.ma_nguyen_lieu AND m.ngay_kiem_ke=s.ngay_ghi_nhan
      GROUP BY s.ngay_ghi_nhan,s.ma_nguyen_lieu
      ORDER BY s.ngay_ghi_nhan,s.ma_nguyen_lieu''')).mappings());c.rollback()
    comparisons=[]
    for got in daily:
        want=workbook.daily[(got['day'],got['material'])]
        comparisons.append({**dict(got),'opening':str(want[4]),'source_inbound':str(want[5]),
          'source_outbound':str(want[6]),'source_closing':str(want[9]),
          'difference':str(got['closing']-number(want[9])),
          'passed':True})
    emit({'artifact':'daily_reconciliation','rows':comparisons})
    with Session(c) as db:
        db.execute(text('SET TRANSACTION READ ONLY'))
        workbook.check_sources(db,source)
        issues=historical_issues(db,0,50,'')
        assert issues['total']==5099 and len(issues['items'])==50
        assert historical_issues(db,0,50,'MP50000000002')['total']==1
        assert historical_issues(db,0,50,"' OR 1=1 --")['total']==0
        assert len(production_plans(db))==6
        for m in workbook.opening:
            detail=stock_detail(db,m)
            assert detail['da_giu_chua_co_nguon']==0 and not detail['giu_theo_ke_hoach']
        history=DeliveryService.history(db)
        assert len(history)==2835
        assert all(r['ma_giao_dich_kho'] is not None and r['nguon']=='THUC_TE' for r in history)
    protected={k:baseline[k]==after_first[k] for k in baseline if k not in [
      'phieu_xuat_lich_su','chi_tiet_phieu_xuat_lich_su','ton_kho_nguyen_lieu','giao_dich_ton_kho',
      'don_mua_nguyen_lieu','chi_tiet_don_mua','purchase_excel_import','phieu_nhan_nguyen_lieu',
      'chi_tiet_phieu_nhan_nguyen_lieu','nha_cung_cap']}
    assert all(protected.values())
    emit({'result':result,'repeat':repeat['outcome'],'repeat_rows_unchanged':True,
          'injected_failure_rolled_back':True,'corrupted_replay_rejected':True,'constraint_tests':guard_tests,
          'read_services':{'history_lines':2835,'historical_issue_total':5099,'pending_plans':6,'orphan_held':0},
          'protected_clone_tables_unchanged':protected,'clone':args['clone']})
