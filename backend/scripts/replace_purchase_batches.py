"""Apply a reviewed plan idempotently; project use requires explicit confirmation and fresh verified backup."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable,file_digest

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--database',required=True)
parser.add_argument('--proposal-dir',required=True,type=Path)
parser.add_argument('--variant',default='W7_L30',choices=['W7_L30','W14_L45','W21_L60'])
parser.add_argument('--confirm-database',choices=['milano_coffee'])
parser.add_argument('--deployment-dir',type=Path)
args=parser.parse_args()
if not args.database.startswith('milano_purchase_batch_trial_'):
    if args.database!='milano_coffee' or args.confirm_database!='milano_coffee' or args.variant!='W7_L30' or not args.deployment_dir:
        parser.error('Project replacement requires milano_coffee, explicit confirmation, W7_L30 and a verified deployment directory')
out=args.proposal_dir.resolve()
assert out.is_relative_to(ROOT/'reports') and out.name.startswith('purchase_batch_proposal_')
manifest=json.loads((out/'manifest.json').read_text())
assert file_digest(Path(manifest['backup']))==manifest['backup_sha256'],'Backup checksum differs'
if args.database=='milano_coffee':
    deployment=args.deployment_dir.resolve()
    assert deployment.is_relative_to(ROOT/'reports') and deployment.name.startswith('purchase_batch_live_')
    checked=json.loads((deployment/'preflight.json').read_text())
    assert Path(checked['proposal_dir']).resolve()==out
    assert checked['approved_variant']=='W7_L30' and checked['passed'] and not checked['conflicts']
    status=subprocess.run([sys.executable,str(ROOT/'scripts/run_purchase_batch_live_worker.py'),str(deployment),'live'])
    raise SystemExit(status.returncode)
code=r'''
import json,sys
from hashlib import sha256
from pathlib import Path
from sqlalchemy import create_engine,text
from sqlalchemy.orm import Session
import src.models
from src.core.database import engine
from src.services.purchase_batch_replacement import PurchaseBatchReplacement
args=json.load(sys.stdin)
assert args['database'].startswith('milano_purchase_batch_trial_')
out=Path('/proposal');plan=json.loads((out/(args['variant']+'.json')).read_text(encoding='utf-8'))
plan['plan_sha256']=sha256(json.dumps(plan,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
replacement=PurchaseBatchReplacement(plan,json.loads((out/'source_snapshot.json').read_text(encoding='utf-8')))
target=create_engine(engine.url.set(database=args['database']))
with target.connect() as c:
 c.execute(text("SET TIME ZONE 'UTC'"));c.commit()
 outer=c.begin();db=Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False)
 try:
  tables=list(c.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1")))
  c.execute(text('LOCK TABLE '+','.join('public.'+t for t in tables)+' IN SHARE ROW EXCLUSIVE MODE'))
  result=replacement.replace(db)
  db.commit();outer.commit()
 except Exception:
  db.close();outer.rollback();raise
 finally:db.close()
 print(json.dumps(result,ensure_ascii=False,default=str))
'''
run=subprocess.run([executable('docker'),'run','--rm','-i','--network','kltn_milano_network','--env-file',str(ROOT/'.env'),
    '--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly','--mount',f'type=bind,source={out},target=/proposal,readonly',
    '-e','PYTHONDONTWRITEBYTECODE=1','--entrypoint','python','-w','/app','kltn-backend:latest','-c',code],
    input=json.dumps({'database':args.database,'variant':args.variant}),capture_output=True,text=True,encoding='utf-8',timeout=900)
if run.returncode:
    (out/'replacement_cli_error.log').write_text(run.stderr,encoding='utf-8')
    raise RuntimeError('Replacement did not return success; inspect replacement_cli_error.log and verify target state before retrying')
result=json.loads(run.stdout)
(out/(args.variant+'_cli_result.json')).write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
