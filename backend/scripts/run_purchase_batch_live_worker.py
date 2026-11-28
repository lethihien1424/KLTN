"""Execute the pre-commit checked worker, first as rollback trial, then via confirmed CLI."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable,file_digest

ROOT=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]).resolve();mode=sys.argv[2]
assert out.is_relative_to(ROOT/'reports') and out.name.startswith('purchase_batch_live_') and mode in ['trial','live']
preflight=json.loads((out/'preflight.json').read_text(encoding='utf-8'))
assert preflight['passed'] and preflight['backup_restoration_verified']
assert file_digest(Path(preflight['backup']))==preflight['backup_sha256']
proposal=Path(preflight['proposal_dir'])
assert file_digest(proposal/'selected_plan.json')==preflight['plan_file_sha256']
assert file_digest(proposal/'source_snapshot.json')==preflight['source_file_sha256']
loader=ROOT/'src/services/purchase_batch_replacement.py'
worker=ROOT/'scripts/purchase_batch_live_worker.py'
executed_worker=worker.read_text(encoding='utf-8')
executed_worker_sha=file_digest(worker)
executed_loader_sha=file_digest(loader)
if mode=='live':
    authorized=json.loads((out/'authorization.json').read_text(encoding='utf-8'))
    assert authorized['loader_sha256']==file_digest(loader) and authorized['worker_sha256']==file_digest(worker)
    assert json.loads((out/'rollback_trial_result.json').read_text(encoding='utf-8'))['all_precommit_checks_passed']
    for service in ['milano_backend','milano_frontend']:
        running=subprocess.check_output([executable('docker'),'inspect',service,'--format','{{.State.Running}}'],text=True).strip()
        # A verified retry is read-only; initial replacement requires maintenance.
        if not (out/'live_result.json').is_file():assert running=='false',service+' must be stopped before initial replacement'
database=preflight['backup_restore_database'] if mode=='trial' else 'milano_coffee'
payload={'database':database,'rollback_trial':mode=='trial','confirmed_database':'milano_coffee' if mode=='live' else None}
run_label='live_retry' if mode=='live' and (out/'live_result.json').is_file() else mode
with (out/(run_label+'_worker_stderr.log')).open('w',encoding='utf-8') as err:
    process=subprocess.Popen([executable('docker'),'run','--rm','-i','--network','kltn_milano_network','--env-file',str(ROOT/'.env'),
        '--mount',f'type=bind,source={ROOT/"src"},target=/app/src,readonly',
        '--mount',f'type=bind,source={proposal},target=/proposal,readonly',
        '--mount',f'type=bind,source={out},target=/deployment,readonly',
        '-e','PYTHONDONTWRITEBYTECODE=1','--entrypoint','python','-w','/app','kltn-backend:latest','-c',executed_worker],
        stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err,text=True,encoding='utf-8')
    process.stdin.write(json.dumps(payload));process.stdin.close()
    with (out/(run_label+'_worker_stdout.jsonl')).open('w',encoding='utf-8') as log:
        for line in process.stdout:
            log.write(line);log.flush();message=json.loads(line)
            if message.get('artifact')=='daily_reconciliation':
                with (out/'daily_reconciliation.csv').open('w',encoding='utf-8-sig',newline='') as stream:
                    writer=csv.DictWriter(stream,fieldnames=list(message['rows'][0]));writer.writeheader();writer.writerows(message['rows'])
            elif message.get('passed'):
                result_name='rollback_trial_result.json' if mode=='trial' else (
                    'live_retry_result.json' if message.get('replacement_performed') is False else 'live_result.json')
                (out/result_name).write_text(json.dumps(message,ensure_ascii=False,indent=2),encoding='utf-8')
                print(json.dumps({'passed':True,'mode':mode,'result':str(out/result_name)}),flush=True)
            else:print(line.strip(),flush=True)
    process.wait()
    if process.returncode:raise RuntimeError('Worker did not return success; inspect '+mode+'_worker_stderr.log before retrying')
if mode=='trial':
    record={'database':'milano_coffee','approved_variant':'W7_L30','approved_sha256':preflight['approved_plan_sha256'],
        'loader_sha256':executed_loader_sha,'worker_sha256':executed_worker_sha,'fresh_backup_rollback_trial_passed':True}
    (out/'authorization.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
