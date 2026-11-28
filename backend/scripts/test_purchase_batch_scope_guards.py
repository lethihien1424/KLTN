"""Prove out-of-scope rows and new dependency relationships block replacement."""
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable
ROOT=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve()
assert out.is_relative_to(ROOT/'reports') and out.name.startswith('purchase_batch_proposal_')
manifest=json.loads((out/'manifest.json').read_text());clone=manifest['clone']+'_guards';docker=executable('docker')
create=subprocess.run([docker,'exec','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 "$1"','sh',clone],capture_output=True)
assert create.returncode==0
restore=subprocess.run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'restore','--docker','--database',clone,
 '--confirm-database',clone,'--file',manifest['backup']],capture_output=True)
assert restore.returncode==0
code=r'''
import json,sys
from pathlib import Path
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
import src.models
from src.core.database import engine
from src.services.purchase_batch_replacement import PurchaseBatchReplacement
out=Path('/proposal');args=json.load(sys.stdin)
assert args['clone'].startswith('milano_purchase_batch_trial_')
plan=json.loads((out/'selected_plan.json').read_text());source=json.loads((out/'source_snapshot.json').read_text())
replace=PurchaseBatchReplacement(plan,source)
target=create_engine(engine.url.set(database=args['clone']))
def fp(c):
 names=list(c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1")))
 return {n:c.scalar(text(f"SELECT md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text) FROM {n} x")) for n in names}
with target.connect() as c:
 c.execute(text("SET TIME ZONE 'UTC'"));c.commit();before=fp(c);c.rollback()
 outer=c.begin();db=Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False)
 try:
  db.execute(text("""INSERT INTO giao_dich_ton_kho(id,ma_nguyen_lieu,ngay_kiem_ke,loai,so_luong,ton_truoc,ton_sau,giu_truoc,giu_sau,nguoi_thuc_hien,ly_do)
   SELECT 'EXTERNAL_SCOPE_TEST','NL0001',DATE '2026-11-22','KIEM_KE',0,120.01,120.01,0,0,ma_nguoi_dung,'External test only' FROM users LIMIT 1"""))
  try:replace.replace(db)
  except ValueError as exc:assert 'External or changed stock movements' in str(exc)
  else:raise AssertionError('External movement was not blocked')
  assert db.scalar(text("SELECT count(*) FROM giao_dich_ton_kho WHERE id='EXTERNAL_SCOPE_TEST'"))==1
 finally:db.close();outer.rollback()
 assert fp(c)==before;c.rollback()
 outer=c.begin();db=Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False)
 try:
  db.execute(text('CREATE TABLE external_purchase_reference(id int PRIMARY KEY,ma_don_mua varchar(20) REFERENCES don_mua_nguyen_lieu(ma_don_mua))'))
  db.execute(text('INSERT INTO external_purchase_reference SELECT 1,min(ma_don_mua) FROM don_mua_nguyen_lieu'))
  try:replace.replace(db)
  except ValueError as exc:assert 'Unknown dependent relationship' in str(exc)
  else:raise AssertionError('Unknown dependency was not blocked')
  assert db.scalar(text('SELECT count(*) FROM external_purchase_reference'))==1
 finally:db.close();outer.rollback()
 assert fp(c)==before;c.rollback()
print(json.dumps({'passed':True,'external_stock_blocked_and_preserved':True,'unknown_fk_dependency_blocked_and_preserved':True,
 'both_tests_fully_rolled_back':True,'clone':args['clone']}))
'''
run=subprocess.run([docker,'run','--rm','-i','--network','kltn_milano_network','--env-file',str(ROOT/'.env'),
 '--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly','--mount',f'type=bind,source={out},target=/proposal,readonly',
 '--entrypoint','python','-w','/app','kltn-backend:latest','-c',code],input=json.dumps({'clone':clone}),capture_output=True,text=True,encoding='utf-8',timeout=180)
(out/'scope_guards_stderr.log').write_text(run.stderr,encoding='utf-8');assert run.returncode==0,'Scope guard tests failed'
(out/'scope_guards_result.json').write_text(run.stdout,encoding='utf-8');print(run.stdout)
