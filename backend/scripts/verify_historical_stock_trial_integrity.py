"""Recheck a completed clone with current code; no application startup or live writer."""
import base64
import csv
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable, config, psql

ROOT = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve()
assert out.is_relative_to(ROOT/'reports') and out.name.startswith('historical_stock_trial_')
clone = json.loads((out/'trial_result.json').read_text(encoding='utf-8'))['clone']
assert clone.startswith('milano_history_trial_')
preview = ROOT/'reports/inventory_preview_20261122_215037'
code = r"""
import base64,json,sys
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
import src.models
from src.core.database import engine
from src.services.historical_stock_import import HistoricalWorkbook,number
args=json.load(sys.stdin)
assert args['clone'].startswith('milano_history_trial_')
target=create_engine(engine.url.set(database=args['clone']))
book=HistoricalWorkbook(base64.b64decode(args['workbook']))
source=json.loads(base64.b64decode(args['source']))
def fingerprints(c):
 names=list(c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1")))
 return {n:c.scalar(text(f"SELECT md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text) FROM {n} x")) for n in names}
with target.connect() as c:
 c.execute(text("SET TIME ZONE 'UTC'"));c.commit()
 before=fingerprints(c);c.rollback()
 with Session(c) as unsafe:
  try: book.load(unsafe,source)
  except ValueError as exc: assert 'outer transaction' in str(exc)
  else: raise AssertionError('Unsafe transaction accepted')
 outer=c.begin()
 db=Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False)
 result=book.load(db,source)
 assert result['outcome']=='NOOP_VERIFIED'
 db.commit();db.close();outer.commit()
 assert fingerprints(c)==before;c.rollback()
 outer=c.begin();db=Session(c,join_transaction_mode='create_savepoint')
 try:
  db.execute(text("UPDATE phieu_xuat_lich_su SET sha256_nguon=repeat('0',64) WHERE id=(SELECT id FROM phieu_xuat_lich_su LIMIT 1)"))
  try: book.load(db,source)
  except ValueError as exc: assert 'Historical header mismatch' in str(exc)
  else: raise AssertionError('Corrupted replay accepted')
 finally: db.close();outer.rollback()
 assert fingerprints(c)==before;c.rollback()
 with Session(c) as db:
  db.execute(text('SET TRANSACTION READ ONLY'))
  daily=[]
  for r in db.execute(text('''SELECT s.ngay_ghi_nhan AS day,s.ma_nguyen_lieu AS material,
   s.ton_kho_thuc_te AS closing,s.so_luong_book AS held,s.ton_kho_an_toan AS safety,
   s.ton_kho_toi_da AS maximum,
   coalesce(sum(m.so_luong) FILTER (WHERE m.loai='NHAP'),0) AS inbound,
   -coalesce(sum(m.so_luong) FILTER (WHERE m.loai='XUAT'),0) AS outbound
   FROM ton_kho_nguyen_lieu s LEFT JOIN giao_dich_ton_kho m
    ON m.ma_nguyen_lieu=s.ma_nguyen_lieu AND m.ngay_kiem_ke=s.ngay_ghi_nhan
   GROUP BY s.ngay_ghi_nhan,s.ma_nguyen_lieu ORDER BY 1,2''')).mappings():
   want=book.daily[(r['day'],r['material'])]
   assert r['inbound']==number(want[5]) and r['outbound']==number(want[6]) and r['closing']==number(want[9])
   assert number(want[4])+r['inbound']-r['outbound']==r['closing'] and r['closing']>=0 and r['held']==0
   daily.append({**dict(r),'opening':number(want[4]),'source_inbound':number(want[5]),
    'source_outbound':number(want[6]),'source_closing':number(want[9]),'difference':0,'passed':True})
  assert len(daily)==4146
  checks={
   'negative_movements':"SELECT count(*) FROM giao_dich_ton_kho WHERE ton_truoc<0 OR ton_sau<0",
   'duplicate_receipt_requests':"SELECT count(*) FROM (SELECT request_id FROM phieu_nhan_nguyen_lieu GROUP BY request_id HAVING count(*)>1) x",
   'duplicate_lots':"SELECT count(*) FROM (SELECT bo_du_lieu,ma_lo FROM phieu_xuat_lich_su GROUP BY 1,2 HAVING count(*)>1) x",
   'duplicate_receipt_movements':"SELECT count(*) FROM (SELECT ma_giao_dich_kho FROM chi_tiet_phieu_nhan_nguyen_lieu GROUP BY 1 HAVING count(*)>1) x",
   'unlinked_inbound_movements':"SELECT count(*) FROM giao_dich_ton_kho m LEFT JOIN chi_tiet_phieu_nhan_nguyen_lieu l ON l.ma_giao_dich_kho=m.id WHERE m.loai='NHAP' AND l.id IS NULL",
   'unlinked_issue_movements':"SELECT count(*) FROM giao_dich_ton_kho m LEFT JOIN chi_tiet_phieu_xuat_lich_su l ON l.ma_giao_dich_kho=m.id WHERE m.loai='XUAT' AND l.ma_phieu_xuat IS NULL",
  }
  values={name:db.scalar(text(sql)) for name,sql in checks.items()}
  assert not any(values.values()),values
 print(json.dumps({'passed':True,'clone':args['clone'],'current_code_noop_verified':True,
  'unsafe_transaction_rejected':True,'corrupted_replay_rejected':True,'fingerprints_unchanged':True,
  'checks':values,'result':result,'daily':daily},default=str,ensure_ascii=False))
"""
env,_ = config(); env['THESIS_DOCKER']='1'
tables=psql(env,"BEGIN READ ONLY; SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1; COMMIT;").split()
query="BEGIN READ ONLY; SET LOCAL timezone='UTC';\n"+'\n'.join(
 f"SELECT md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text) FROM {t} x;" for t in tables)+'\nCOMMIT;'
before=psql(env,query)
payload={'clone':clone,'workbook':base64.b64encode((preview/'MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx').read_bytes()).decode(),
 'source':base64.b64encode((preview/'source_snapshot.json').read_bytes()).decode()}
try:
 run=subprocess.run([executable('docker'),'run','--rm','-i','--network','kltn_milano_network',
  '--env-file',str(ROOT/'.env'),'--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly',
  '-e','PYTHONDONTWRITEBYTECODE=1','--entrypoint','python','-w','/app','kltn-backend:latest','-c',code],
  input=json.dumps(payload),capture_output=True,text=True,encoding='utf-8',timeout=300)
 (out/'integrity_stderr.log').write_text(run.stderr,encoding='utf-8')
 assert run.returncode==0,'Integrity checks failed; inspect integrity_stderr.log'
 result=json.loads(run.stdout);daily=result.pop('daily')
 with (out/'daily_reconciliation.csv').open('w',encoding='utf-8-sig',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=list(daily[0]));writer.writeheader();writer.writerows(daily)
 result['daily_rows_exported']=len(daily)
 (out/'integrity_result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
 print(json.dumps({'passed':True,'daily_rows':len(daily),'clone':clone}))
finally:
 unchanged=before==psql(env,query)
 (out/'integrity_source_unchanged.json').write_text(json.dumps({'all_source_tables_unchanged':unchanged}),encoding='utf-8')
 assert unchanged
