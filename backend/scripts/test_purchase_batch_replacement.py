"""Full replacement trials for every feasible alternative; no project DB writes."""
from concurrent.futures import ThreadPoolExecutor,as_completed
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable,config,psql,file_digest

ROOT=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve()
assert out.is_relative_to(ROOT/'reports') and out.name.startswith('purchase_batch_proposal_')
manifest=json.loads((out/'manifest.json').read_text())
docker=executable('docker');env,_=config();env['THESIS_DOCKER']='1'
backup=Path(manifest['backup']);assert file_digest(backup)==manifest['backup_sha256']
inventory=json.loads((out/'source_inventory.json').read_text(encoding='utf-8'))
names=sorted(inventory['counts'])
sql="BEGIN READ ONLY; SET LOCAL timezone='UTC';\n"+'\n'.join(
 f"SELECT jsonb_build_object('table','{t}','fingerprint',md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text)) FROM public.{t} x;" for t in names)+'\nCOMMIT;'
before=psql(env,sql)
assert {r['table']:r['fingerprint'] for r in map(json.loads,before.splitlines())}==inventory['fingerprints']
variants=[r['name'] for r in json.loads((out/'alternatives.json').read_text()) if r['violation_count']==0]

def run_variant(variant):
    clone=manifest['clone'] if variant=='W7_L30' else manifest['clone']+'_'+variant.lower()
    if variant!='W7_L30':
        create=subprocess.run([docker,'exec','milano_postgres','sh','-c','PGPASSWORD="$POSTGRES_PASSWORD" createdb -U "$POSTGRES_USER" --template=template0 "$1"','sh',clone],capture_output=True)
        assert create.returncode==0,'Cannot create '+clone
        restore=subprocess.run([sys.executable,str(ROOT/'scripts/thesis_db_cli.py'),'restore','--docker','--database',clone,
            '--confirm-database',clone,'--file',str(backup)],capture_output=True)
        assert restore.returncode==0,'Cannot restore '+clone
    payload={'clone':clone,'variant':variant,'test_rollback':variant=='W7_L30'}
    with (out/(variant+'_trial_stderr.log')).open('w',encoding='utf-8') as err:
        process=subprocess.Popen([docker,'run','--rm','-i','--network','kltn_milano_network','--env-file',str(ROOT/'.env'),
            '--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly','--mount',f'type=bind,source={out},target=/proposal',
            '-e','PYTHONDONTWRITEBYTECODE=1','--entrypoint','python','-w','/app','kltn-backend:latest','-c',
            (ROOT/'scripts/purchase_batch_trial_worker.py').read_text(encoding='utf-8')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=err,text=True,encoding='utf-8')
        process.stdin.write(json.dumps(payload));process.stdin.close()
        with (out/(variant+'_trial_stdout.jsonl')).open('w',encoding='utf-8') as log:
            for line in process.stdout:
                log.write(line);log.flush();print(variant+' '+line.strip(),flush=True)
        process.wait();assert process.returncode==0,'Trial failed: '+variant+'; inspect its stderr log'
    return variant

try:
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures=[pool.submit(run_variant,v) for v in variants]
        for f in as_completed(futures):print('COMPLETE '+f.result(),flush=True)
finally:
    after=psql(env,sql)
    (out/'live_after_trials.jsonl').write_text(after,encoding='utf-8')
    check={'source_database':'milano_coffee','all_40_tables_unchanged':before==after,'live_replacement_performed':False,
        'fingerprints_match_initial_snapshot':{r['table']:r['fingerprint'] for r in map(json.loads,after.splitlines())}==inventory['fingerprints']}
    (out/'live_unchanged.json').write_text(json.dumps(check,indent=2),encoding='utf-8')
    assert before==after,'Source drifted during clone trials'
