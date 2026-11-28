"""Token remains in subprocess memory; live mode blocks API mutations."""
from pathlib import Path
import os,subprocess,shutil,sys
sys.stdout.reconfigure(encoding='utf-8')
root=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve()
assert out.is_relative_to(root/'backend/reports')
live='--live' in sys.argv
code="""
from sqlalchemy import select,text
from sqlalchemy.orm import Session
import src.models,json
from src.core.database import engine
from src.core.security import create_access_token
from src.models.user_model import User
from src.dependencies.permission_dependency import _get_selected_permissions
with Session(engine) as db:
 db.execute(text('SET TRANSACTION READ ONLY'))
 needed={('nha_cung_cap',x) for x in ['XEM','THEM','SUA','XAC_NHAN']}
 user=next(u for u in db.scalars(select(User).where(User.trang_thai=='HOAT_DONG')) if needed.issubset(_get_selected_permissions(db,u)))
 print(json.dumps({'admin':create_access_token(user.ma_nguoi_dung,user.vai_tro),'read':create_access_token('U_SUP_READ','SUP_TEST_READ')}))
"""
r=subprocess.run([shutil.which('docker'),'exec','-i','-w','/app','milano_backend','python','-c',code],capture_output=True,text=True,encoding='utf-8',timeout=120)
if r.returncode:raise RuntimeError('Cannot create verification session; credentials suppressed')
import json
tokens=json.loads(r.stdout)
env=os.environ.copy();env.update(SUPPLIER_UI_TOKEN=tokens['admin'],SUPPLIER_UI_READ_TOKEN=tokens['read'],SUPPLIER_UI_OUTPUT=str(out),SUPPLIER_UI_LIVE='1' if live else '0')
r=subprocess.run([shutil.which('node'),str(root/'backend/scripts/verify_supplier_directory_ui.cjs')],cwd=root,env=env,capture_output=True,text=True,encoding='utf-8',timeout=300)
(out/('live_ui_run.log' if live else 'clone_ui_run.log')).write_text(r.stdout+r.stderr,encoding='utf-8')
print(r.stdout+r.stderr);sys.exit(r.returncode)
