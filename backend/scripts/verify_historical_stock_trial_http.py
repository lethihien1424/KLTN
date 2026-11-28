"""Exercise real HTTP routes against clone (no startup), then browser with those responses.

The browser uses clone API response captures for warehouse paths. Other requests
are GET-only against the existing local app; no live inventory is written.
"""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
from thesis_db_cli import executable,config,psql

ROOT=Path(__file__).resolve().parents[2]
out=Path(sys.argv[1]).resolve()
assert out.is_relative_to(ROOT/'backend/reports')
result=json.loads((out/'trial_result.json').read_text(encoding='utf-8'))
clone=result['clone'];assert clone.startswith('milano_history_trial_')
code=r'''
import json,sys
from fastapi import FastAPI
from contextlib import contextmanager
import threading,time,urllib.request,urllib.error
from types import SimpleNamespace
import uvicorn
from sqlalchemy import create_engine,text,select
from sqlalchemy.orm import Session
import src.models
from src.core.database import engine,get_db
from src.core.security import create_access_token
from src.models.user_model import User
from src.dependencies.permission_dependency import _get_selected_permissions
from src.routes.api_router import api_router
from src.services.historical_stock_import import HistoricalWorkbook
args=json.load(sys.stdin)
assert args['clone'].startswith('milano_history_trial_')
target=create_engine(engine.url.set(database=args['clone']))
def clone_db():
 with Session(target) as db:
  db.execute(text('SET TRANSACTION READ ONLY'))
  yield db
app=FastAPI();app.include_router(api_router);app.dependency_overrides[get_db]=clone_db
@contextmanager
def http_client(app):
 server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=18080,log_level='critical',lifespan='off'))
 thread=threading.Thread(target=server.run,daemon=True);thread.start()
 deadline=time.monotonic()+20
 while not server.started:
  assert thread.is_alive() and time.monotonic()<deadline,'Temporary ASGI server did not start'
  time.sleep(0.05)
 class Client:
  def __init__(self): self.headers={}
  def get(self,path):
   req=urllib.request.Request('http://127.0.0.1:18080'+path,headers=self.headers)
   try: response=urllib.request.urlopen(req,timeout=60)
   except urllib.error.HTTPError as exc: response=exc
   with response:
    body=response.read().decode('utf-8');status=response.status
   return SimpleNamespace(status_code=status,text=body,json=lambda:json.loads(body))
 try: yield Client()
 finally:
  server.should_exit=True;thread.join(timeout=15)
with Session(target) as db:
 db.execute(text('SET TRANSACTION READ ONLY'))
 needed={(f,'XEM') for f in ['ton_kho_nguyen_lieu','don_mua_nguyen_lieu','nha_cung_cap','nguyen_lieu']}
 users=list(db.scalars(select(User).where(User.trang_thai=='HOAT_DONG').order_by(User.ma_nguoi_dung)))
 user=next((u for u in users if needed.issubset(_get_selected_permissions(db,u))),None)
 assert user is not None,'No existing active user has the required warehouse read permissions'
 token=create_access_token(user.ma_nguoi_dung,user.vai_tro)
with http_client(app) as client:
 client.headers['Authorization']='Bearer '+token
 payloads={}
 paths=['/api/ton-kho-nguyen-lieu?latest_only=true','/api/giao-nguyen-lieu/lich-su',
  '/api/ton-kho-nguyen-lieu/phieu-xuat-lich-su?offset=0&limit=50&search=',
  '/api/ton-kho-nguyen-lieu/phieu-xuat-lich-su?offset=50&limit=50&search=',
  '/api/ton-kho-nguyen-lieu/phieu-xuat-lich-su?offset=0&limit=50&search=MP50000000002',
  '/api/ton-kho-nguyen-lieu/san-xuat/ke-hoach','/api/ton-kho-nguyen-lieu/NL0001/chi-tiet',
  '/api/auth/me','/api/phan-quyen/cua-toi','/api/nha-cung-cap','/api/nguyen-lieu']
 for path in paths:
  response=client.get(path)
  assert response.status_code==200,(path,response.status_code,response.text[:200])
  payloads[path]=response.json()
 assert len(payloads[paths[0]])==6
 assert len(payloads[paths[1]])==2445
 assert payloads[paths[2]]['total']==5099 and len(payloads[paths[2]]['items'])==50
 assert len(payloads[paths[3]]['items'])==50
 assert payloads[paths[4]]['total']==1
 assert len(payloads[paths[5]])==6
 assert client.get('/api/ton-kho-nguyen-lieu/phieu-xuat-lich-su?offset=-1').status_code==422
 assert client.get('/api/ton-kho-nguyen-lieu/phieu-xuat-lich-su?limit=1000').status_code==422
 client.headers.pop('Authorization')
 assert client.get('/api/ton-kho-nguyen-lieu/phieu-xuat-lich-su').status_code==401
print(json.dumps({'token':token,'payloads':payloads,'passed':True,'clone':args['clone']},ensure_ascii=False))
'''
env,_=config();env['THESIS_DOCKER']='1'
counts=(ROOT/'database/maintenance/01_counts.sql').read_text(encoding='utf-8');before=psql(env,counts)
r=subprocess.run([executable('docker'),'run','--rm','-i','--network','kltn_milano_network',
    '--env-file',str(ROOT/'backend/.env'),'--mount',f'type=bind,source={ROOT/"backend/src"},target=/app/src,readonly',
    '-e','PYTHONDONTWRITEBYTECODE=1','--entrypoint','python','-w','/app','kltn-backend:latest','-c',code],
    input=json.dumps({'clone':clone}),capture_output=True,text=True,encoding='utf-8',timeout=180)
if r.returncode:
    (out/'http_error.log').write_text(r.stderr,encoding='utf-8');raise RuntimeError('Clone HTTP tests failed; inspect http_error.log')
data=json.loads(r.stdout)
env['MILANO_LIVE_TEST_TOKEN']=data.pop('token')
(out/'http_clone_responses.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
env['HISTORY_TRIAL_OUTPUT']=str(out)
browser=r'''
const {chromium}=require('@playwright/test');const fs=require('fs');const path=require('path');
(async()=>{
 const out=process.env.HISTORY_TRIAL_OUTPUT;
 const captures=JSON.parse(fs.readFileSync(path.join(out,'http_clone_responses.json'),'utf8')).payloads;
 const browser=await chromium.launch({channel:'msedge',headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:1000}});const writes=[];
 await page.addInitScript(token=>sessionStorage.setItem('access_token',token),process.env.MILANO_LIVE_TEST_TOKEN);
 await page.route('**/api/**',async route=>{
  const req=route.request();const u=new URL(req.url());
  if(!['GET','HEAD','OPTIONS'].includes(req.method())){writes.push(req.method()+' '+u.pathname);return route.abort();}
  let key=Object.keys(captures).find(k=>k===u.pathname+u.search);
  if(!key && u.pathname==='/api/giao-nguyen-lieu/lich-su')key='/api/giao-nguyen-lieu/lich-su';
  if(!key && u.pathname==='/api/ton-kho-nguyen-lieu')key='/api/ton-kho-nguyen-lieu?latest_only=true';
  if(key)return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(captures[key])});
  if(u.pathname.startsWith('/api/ton-kho-nguyen-lieu'))throw Error('Uncaptured clone route '+u.pathname+u.search);
  throw Error('Uncaptured API request '+u.pathname+u.search);
 });
 try{
  await page.goto('http://localhost:5174/#/ton-kho');
  await page.getByText(/^NL0001 ·/).first().waitFor();
  await page.screenshot({path:path.join(out,'ui_clone_inventory.png'),fullPage:true});
  await page.getByRole('button',{name:'Phiếu xuất lịch sử',exact:true}).click();
  await page.getByText('5099 phiếu xuất lịch sử',{exact:true}).waitFor();
  await page.screenshot({path:path.join(out,'ui_clone_historical_issues.png'),fullPage:true});
  await page.getByLabel('Tìm phiếu xuất lịch sử').fill('MP50000000002');
  await page.getByText('1 phiếu xuất lịch sử',{exact:true}).waitFor();
  await page.getByRole('heading',{name:'SIMSX000002 · MP50000000002',exact:true}).waitFor();
  await page.screenshot({path:path.join(out,'ui_clone_issue_sample.png'),fullPage:true});
  await page.goto('http://localhost:5174/#/lich-su-nhap-nguyen-lieu');
  await page.getByRole('heading',{name:'Lịch sử nhập nguyên liệu',exact:true}).waitFor();
  await page.getByRole('cell').filter({hasText:/PN[0-9]+/}).first().waitFor();
  await page.screenshot({path:path.join(out,'ui_clone_receipt_history.png'),fullPage:true});
  if(writes.length)throw Error('Unexpected write');
  const report={passed:true,mode:'REAL_CLONE_HTTP_RESPONSES_REPLAYED_IN_BROWSER',blocked_writes:writes};
  fs.writeFileSync(path.join(out,'browser_clone_verification.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
 }finally{await browser.close();}
})().catch(e=>{console.error(e.message);process.exit(1)});
'''
server=subprocess.Popen([executable('node'),str(ROOT/'frontend/node_modules/vite/bin/vite.js'),
    '--host','127.0.0.1','--port','5174','--strictPort'],cwd=ROOT/'frontend',
    stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    ui=subprocess.run([executable('node'),'-e',browser],cwd=ROOT/'frontend',env=env,capture_output=True,text=True,encoding='utf-8',timeout=150)
    (out/'browser_clone_run.log').write_text(ui.stdout+ui.stderr,encoding='utf-8')
finally:
    server.terminate();server.wait(timeout=15)
    env.pop('MILANO_LIVE_TEST_TOKEN',None)
    after=psql(env,counts)
    (out/'http_browser_source_unchanged.json').write_text(json.dumps({'unchanged':before==after}),encoding='utf-8')
    assert before==after
assert ui.returncode==0,'Browser check failed; inspect browser_clone_run.log'
print(json.dumps({'http_passed':True,'browser_passed':True,'source_unchanged':True,'clone':clone}))
