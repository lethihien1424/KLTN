"""Snapshot/backup live read-only, create a new replacement trial; never replace live."""
from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable,config,psql,file_digest

ROOT=Path(__file__).resolve().parents[1]
docker=executable('docker')
env,_=config();env['THESIS_DOCKER']='1'
stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
out=ROOT/'reports'/('purchase_batch_proposal_'+stamp);out.mkdir()
clone='milano_purchase_batch_trial_'+stamp

def run(command,**kwargs):
    result=subprocess.run(command,capture_output=True,timeout=300,**kwargs)
    if result.returncode:
        (out/'error.log').write_bytes(result.stderr if isinstance(result.stderr,bytes) else result.stderr.encode())
        raise RuntimeError('Command failed; inspect '+str(out/'error.log'))
    return result.stdout

def worker(script,network='kltn_milano_network',payload=None):
    return run([docker,'run','--rm','-i','--network',network,'--env-file',str(ROOT/'.env'),
        '--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly',
        '--mount',f'type=bind,source={out},target=/proposal',
        '--mount',f'type=bind,source={ROOT/"reports/inventory_preview_20261122_215037"},target=/original,readonly',
        '-e','PYTHONDONTWRITEBYTECODE=1','--entrypoint','python','-w','/app','kltn-backend:latest','-c',
        (ROOT/'scripts'/script).read_text(encoding='utf-8')],input=json.dumps(payload or {}),text=True,encoding='utf-8')

print(worker('purchase_batch_snapshot.py'),flush=True)
backup=out/'milano_coffee_before_purchase_batch_proposal.dump'
run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'backup','--docker','--file',str(backup)])
run([docker,'exec','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 "$1"','sh',clone])
run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'restore','--docker','--database',clone,'--confirm-database',clone,'--file',str(backup)])
(out/'manifest.json').write_text(json.dumps({'directory':str(out),'clone':clone,'backup':str(backup),'backup_sha256':file_digest(backup),
    'source_workbook_sha256':file_digest(ROOT/'reports/inventory_preview_20261122_215037/MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx'),
    'live_replacement_performed':False},indent=2),encoding='utf-8')
print(json.dumps({'directory':str(out),'clone':clone,'backup':str(backup)}),flush=True)
