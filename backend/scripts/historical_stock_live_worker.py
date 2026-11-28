"""Confirmed project replay; exact trial loader with an externally owned transaction."""
import base64
import json
import sys
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
import src.models
from src.core.database import engine
from src.services.historical_stock_import import HistoricalWorkbook,number

args=json.load(sys.stdin)
assert args['confirmed_database']=='milano_coffee'
target=create_engine(engine.url.set(database='milano_coffee'),echo=False)
book=HistoricalWorkbook(base64.b64decode(args['workbook']))
source=json.loads(base64.b64decode(args['source']))
baseline={r['table']:r for r in args['baseline']}

def emit(value): print(json.dumps(value,default=str,ensure_ascii=False),flush=True)

def fingerprints(c):
    names=list(c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1")))
    return {n:{'table':n,'count':c.scalar(text(f'SELECT count(*) FROM public.{n}')),
        'fingerprint':c.scalar(text(f"SELECT md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text) FROM public.{n} x"))}
        for n in names}

mutable={'phieu_xuat_lich_su','chi_tiet_phieu_xuat_lich_su','ton_kho_nguyen_lieu','giao_dich_ton_kho',
    'don_mua_nguyen_lieu','chi_tiet_don_mua','purchase_excel_import','phieu_nhan_nguyen_lieu',
    'chi_tiet_phieu_nhan_nguyen_lieu','nha_cung_cap'}

with target.connect() as c:
    c.execute(text("SET TIME ZONE 'UTC'"));c.commit()
    outer=c.begin()
    db=Session(bind=c,join_transaction_mode='create_savepoint',expire_on_commit=False)
    try:
        c.execute(text("SET LOCAL lock_timeout='20s'"))
        names=list(c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1")))
        # Retained until the outer commit even when purchase services release savepoints.
        c.execute(text('LOCK TABLE '+','.join('public.'+n for n in names)+' IN SHARE ROW EXCLUSIVE MODE'))
        before=fingerprints(c)
        for name,row in baseline.items():
            if name!='schema_migrations': assert before[name]==row,'Live source changed: '+name
        assert before['lich_su_tieu_thu']['count']==5105 and before['ke_hoach_san_xuat']['count']==6
        result=book.load(db,source,confirmed_database=args['confirmed_database'],
            progress=lambda value:emit({'progress':value}))
        assert result['outcome']=='IMPORTED'
        book.check_sources(db,source)
        db.flush()
        # Compare JSON timestamps in the same timezone as preflight fingerprints.
        c.execute(text("SET LOCAL timezone='UTC'"))
        after=fingerprints(c)
        protected={n:before[n]==after[n] for n in before if n not in mutable}
        assert all(protected.values()),protected
        db.commit();outer.commit()
        emit({'committed':True,'database':'milano_coffee'})
    except Exception:
        db.close();outer.rollback();raise
    finally: db.close()

    committed=fingerprints(c);c.rollback()
    # Only a read-only replay is allowed on the live DB for the idempotency check.
    outer=c.begin();c.execute(text('SET TRANSACTION READ ONLY'))
    db=Session(bind=c,join_transaction_mode='create_savepoint',expire_on_commit=False)
    try:
        repeat=book.load(db,source,confirmed_database=args['confirmed_database'])
        assert repeat['outcome']=='NOOP_VERIFIED'
        db.commit();outer.commit()
    finally: db.close()
    assert fingerprints(c)==committed,'Read-only repeat changed data';c.rollback()

    with Session(c) as db:
        db.execute(text('SET TRANSACTION READ ONLY'))
        book.check_sources(db,source)
        verified=book.verify(db)
        daily=[]
        for got in db.execute(text('''SELECT s.ngay_ghi_nhan AS day,s.ma_nguyen_lieu AS material,
          s.ton_kho_thuc_te AS closing,s.so_luong_book AS held,s.ton_kho_an_toan AS safety,
          s.ton_kho_toi_da AS maximum,
          coalesce(sum(m.so_luong) FILTER (WHERE m.loai='NHAP'),0) AS inbound,
          -coalesce(sum(m.so_luong) FILTER (WHERE m.loai='XUAT'),0) AS outbound
          FROM ton_kho_nguyen_lieu s LEFT JOIN giao_dich_ton_kho m
           ON m.ma_nguyen_lieu=s.ma_nguyen_lieu AND m.ngay_kiem_ke=s.ngay_ghi_nhan
          GROUP BY s.ngay_ghi_nhan,s.ma_nguyen_lieu ORDER BY 1,2''')).mappings():
            want=book.daily[(got['day'],got['material'])]
            assert got['inbound']==number(want[5]) and got['outbound']==number(want[6]) and got['closing']==number(want[9])
            assert number(want[4])+got['inbound']-got['outbound']==got['closing'] and got['held']==0
            daily.append({**dict(got),'opening':number(want[4]),'source_inbound':number(want[5]),
                'source_outbound':number(want[6]),'source_closing':number(want[9]),'difference':0,'passed':True})
        assert len(daily)==4146
        queries={
          'negative_movements':"SELECT count(*) FROM giao_dich_ton_kho WHERE ton_truoc<0 OR ton_sau<0",
          'duplicate_receipt_requests':"SELECT count(*) FROM (SELECT request_id FROM phieu_nhan_nguyen_lieu GROUP BY 1 HAVING count(*)>1) x",
          'duplicate_lots':"SELECT count(*) FROM (SELECT bo_du_lieu,ma_lo FROM phieu_xuat_lich_su GROUP BY 1,2 HAVING count(*)>1) x",
          'duplicate_receipt_movements':"SELECT count(*) FROM (SELECT ma_giao_dich_kho FROM chi_tiet_phieu_nhan_nguyen_lieu GROUP BY 1 HAVING count(*)>1) x",
          'unlinked_inbound_movements':"SELECT count(*) FROM giao_dich_ton_kho m LEFT JOIN chi_tiet_phieu_nhan_nguyen_lieu l ON l.ma_giao_dich_kho=m.id WHERE m.loai='NHAP' AND l.id IS NULL",
          'unlinked_issue_movements':"SELECT count(*) FROM giao_dich_ton_kho m LEFT JOIN chi_tiet_phieu_xuat_lich_su l ON l.ma_giao_dich_kho=m.id WHERE m.loai='XUAT' AND l.ma_phieu_xuat IS NULL",
          'ordinary_issues_without_plans':"SELECT count(*) FROM phieu_xuat_nguyen_lieu i LEFT JOIN ke_hoach_san_xuat p ON p.ma_ke_hoach=i.ma_ke_hoach WHERE p.ma_ke_hoach IS NULL",
          'non_simulated_receipts':"SELECT count(*) FROM phieu_nhan_nguyen_lieu WHERE ghi_chu NOT LIKE 'MO_PHONG %' OR ghi_chu IS NULL",
        }
        checks={name:db.scalar(text(sql)) for name,sql in queries.items()}
        assert not any(checks.values()),checks
        assert db.scalar(text("SELECT count(*) FROM ke_hoach_san_xuat WHERE trang_thai_san_xuat='CHO_SAN_XUAT'"))==6
        assert db.scalar(text("SELECT sum(ton_kho_thuc_te) FROM ton_kho_nguyen_lieu WHERE ngay_ghi_nhan=DATE '2026-11-22'"))==number('178.06')
    emit({'artifact':'daily_reconciliation','rows':daily})
    emit({'passed':True,'database':'milano_coffee','simulation':True,'result':result,
        'post_commit_verified':verified,'repeat':repeat['outcome'],'repeat_rows_unchanged':True,
        'protected_tables_unchanged':protected,'checks':checks,'daily_rows_exported':len(daily),
        'sales_preserved':5105,'pending_plans_preserved':6,'additional_plans':0,
        'row_counts_after':{n:r['count'] for n,r in committed.items()}})
