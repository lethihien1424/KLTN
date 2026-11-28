"""Restore a fresh isolated clone and run the supplier API regression suite."""
from pathlib import Path
import subprocess,shutil,sys,json
from datetime import datetime
root=Path(__file__).resolve().parents[2]
out=Path(sys.argv[1]).resolve();assert out.is_relative_to(root/'backend/reports')
docker=shutil.which('docker')
database='milano_supplier_test_'+datetime.now().strftime('%Y%m%d_%H%M%S')
def run(args,**kwargs):
    r=subprocess.run(args,capture_output=True,timeout=300,**kwargs)
    if r.returncode:raise RuntimeError(r.stderr.decode(errors='replace'))
    return r.stdout
run([docker,'exec','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 "$1"','sh',database])
backup=json.loads((out/'preflight.json').read_text())['backup']
run([sys.executable,str(root/'backend/scripts/thesis_db_cli.py'),'restore','--docker','--database',database,'--confirm-database',database,'--file',backup])
run([docker,'exec','-i','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" psql -X -w -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$1"','sh',database],input=(root/'database/migrations/20261123_supplier_contact_details.sql').read_bytes())
r=subprocess.run([docker,'run','--rm','-i','--network','kltn_milano_network','--env-file',str(root/'backend/.env'),'-e','SUPPLIER_TEST_DATABASE='+database,'--mount','type=bind,source='+str(root/'backend/src')+',target=/app/src,readonly','--entrypoint','python','-w','/app','kltn-backend:latest','-'],input=(root/'backend/scripts/supplier_directory_backend_checks.py').read_bytes(),capture_output=True,timeout=300)
(out/'backend_checks.log').write_bytes(r.stdout+r.stderr)
(out/'backend_checks.json').write_text(json.dumps({'database':database,'passed':r.returncode==0}))
print((r.stdout+r.stderr).decode(errors='replace'));sys.exit(r.returncode)
