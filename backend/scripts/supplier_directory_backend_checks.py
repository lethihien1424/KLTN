"""Real PostgreSQL + FastAPI HTTP regression checks, isolated test DB only."""
from contextlib import contextmanager
from datetime import datetime
import json,os,threading,time,unittest,urllib.request,urllib.error
from uuid import uuid4
from decimal import Decimal
from fastapi import FastAPI
from sqlalchemy import create_engine,text,select
from sqlalchemy.orm import Session
import uvicorn
import src.models
from src.core.database import engine,get_db
from src.core.security import create_access_token
from src.models.user_model import User
from src.dependencies.permission_dependency import _get_selected_permissions
from src.routes.api_router import api_router
from src.services.stock_accounting_service import local_today

database=os.environ['SUPPLIER_TEST_DATABASE'];assert database.startswith('milano_supplier_test_')
target=create_engine(engine.url.set(database=database))
app=FastAPI();app.include_router(api_router)
def normal_db():
 with Session(target) as db:yield db
app.dependency_overrides[get_db]=normal_db
server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=18080,log_level='error',lifespan='off'))
thread=threading.Thread(target=server.run,daemon=True);thread.start()
for _ in range(200):
 if server.started:break
 time.sleep(.05)
assert server.started

class SupplierChecks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  with Session(target) as db:
   needed={('nha_cung_cap',x) for x in ['XEM','THEM','SUA','XAC_NHAN']}
   admin=next(u for u in db.scalars(select(User).where(User.trang_thai=='HOAT_DONG')) if needed.issubset(_get_selected_permissions(db,u)))
   cls.actor=admin.ma_nguoi_dung;cls.admin=create_access_token(admin.ma_nguoi_dung,admin.vai_tro)
   for suffix,view in [('READ',True),('NONE',False)]:
    role='SUP_TEST_'+suffix;user='U_SUP_'+suffix;group='NQ_SUP_'+suffix
    db.execute(text("INSERT INTO roles(ma_vai_tro,ten_vai_tro) VALUES (:r,'Supplier test role')"),{'r':role})
    db.execute(text("INSERT INTO users(ma_nguoi_dung,mat_khau,ho_ten,vai_tro,trang_thai) VALUES (:u,'unused-test-hash','Supplier test user',:r,'HOAT_DONG')"),{'u':user,'r':role})
    db.execute(text("INSERT INTO nhom_quyen(ma,ten_quyen) VALUES (:g,'Supplier test permissions')"),{'g':group})
    db.execute(text('INSERT INTO nhom_quyen_vai_tro(ma_nhom_quyen,vai_tro) VALUES (:g,:r)'),{'g':group,'r':role})
    if view:db.execute(text("INSERT INTO chi_tiet_nhom_quyen(ma_nhom_quyen,chuc_nang,thao_tac) VALUES (:g,'nha_cung_cap','XEM')"),{'g':group})
    setattr(cls,suffix.lower(),create_access_token(user,role))
   db.commit()
 @classmethod
 def request(cls,method,path,payload=None,token=None):
  req=urllib.request.Request('http://127.0.0.1:18080/api'+path,method=method,
   data=json.dumps(payload).encode() if payload is not None else None,
   headers={'Authorization':'Bearer '+(token or cls.admin),'Content-Type':'application/json'})
  try:r=urllib.request.urlopen(req,timeout=30)
  except urllib.error.HTTPError as e:r=e
  with r:
   raw=r.read()
   try:body=json.loads(raw) if raw else None
   except ValueError:body=raw.decode(errors='replace')
   return r.status,body
 def create(self,**values):
  status,body=self.request('POST','/nha-cung-cap',{'ten_ncc':'Supplier test '+uuid4().hex[:8],**values})
  self.assertEqual(status,201,body);return body
 def reason(self,status='DANG_SU_DUNG',function='DOI_TRANG_THAI_NHA_CUNG_CAP',name=None):
  payload={'ten_ly_do':name or 'Reason '+uuid4().hex[:8],'trang_thai':status,'ghi_chu':None,'chuc_nang_ap_dung':[function]}
  code,body=self.request('POST','/ly-do',payload);self.assertEqual(code,201,body);return body
 def test_create_update_validation_search(self):
  a=self.create(ma_so_thue='0123456789-001',email='contact@example.test',nguoi_lien_he='Test contact',so_dien_thoai='0901234567',dia_chi='Test address',ghi_chu='Test notes')
  self.assertEqual(a['ma_so_thue'],'0123456789001');self.assertEqual(a['trang_thai'],'DANG_HOAT_DONG');self.assertRegex(a['ma_ncc'],r'^NCC')
  for payload in [{'ten_ncc':'  '},{'ten_ncc':'X','ma_ncc':'NCC_FORGED'},{'ten_ncc':'X','trang_thai':'NGUNG_HOAT_DONG'},
    {'ten_ncc':'X','email':'bad@@email'}, {'ten_ncc':'X','email':'a..b@example.test'},{'ten_ncc':'X','ma_so_thue':'ABC'}, {'ten_ncc':'X','ma_so_thue':'12345678901'}]:
   self.assertEqual(self.request('POST','/nha-cung-cap',payload)[0],422,payload)
  self.assertEqual(self.request('POST','/nha-cung-cap',{'ten_ncc':'Duplicate','ma_so_thue':'0123456789001'})[0],409)
  b=self.create(ma_so_thue='9876543210')
  self.assertEqual(self.request('PUT','/nha-cung-cap/'+b['ma_ncc'],{'ten_ncc':'Duplicate','ma_so_thue':a['ma_so_thue']})[0],409)
  status,updated=self.request('PUT','/nha-cung-cap/'+a['ma_ncc'],{'ten_ncc':'Supplier updated','ma_so_thue':'0123456789001'})
  self.assertEqual(status,200);self.assertEqual(updated['email'],'contact@example.test')
  self.assertEqual(self.request('PUT','/nha-cung-cap/'+a['ma_ncc'],{'ten_ncc':'X','trang_thai':'NGUNG_HOAT_DONG'})[0],422)
  for search in [a['ma_ncc'],'Supplier updated','0123456789-001','0901234567']:
   code,items=self.request('GET','/nha-cung-cap?search='+urllib.parse.quote(search));self.assertEqual(code,200);self.assertIn(a['ma_ncc'],[r['ma_ncc'] for r in items])
  c=self.create(ma_so_thue=' ',email=' ');self.assertIsNone(c['ma_so_thue']);self.assertIsNone(c['email'])
 def test_unique_index_protects_tax_races(self):
  from sqlalchemy.exc import IntegrityError
  self.create(ma_so_thue='2222222222')
  with self.assertRaises(IntegrityError):
   with target.begin() as c:c.execute(text("INSERT INTO nha_cung_cap(ten_ncc,ma_so_thue) VALUES ('Direct duplicate','2222222222')"))
 def test_permissions(self):
  a=self.create()
  for token in [self.none]:
   self.assertEqual(self.request('GET','/nha-cung-cap',token=token)[0],403)
   self.assertEqual(self.request('GET','/nha-cung-cap/'+a['ma_ncc'],token=token)[0],403)
  self.assertEqual(self.request('GET','/nha-cung-cap',token=self.read)[0],200)
  for method,path,payload in [('POST','/nha-cung-cap',{'ten_ncc':'Forbidden'}),('PUT','/nha-cung-cap/'+a['ma_ncc'],{'ten_ncc':'Forbidden'}),
    ('PATCH','/nha-cung-cap/'+a['ma_ncc']+'/trang-thai',{'trang_thai':'DANG_HOAT_DONG'})]:
   self.assertEqual(self.request(method,path,payload,self.read)[0],403)
  self.assertEqual(self.request('GET','/nguyen-lieu-nha-cung-cap?ma_ncc='+a['ma_ncc'],token=self.read)[0],403)
  self.assertEqual(self.request('GET','/don-mua-nguyen-lieu?ma_ncc='+a['ma_ncc'],token=self.read)[0],403)
 def test_status_reason_audit_and_reactivation(self):
  a=self.create();code=a['ma_ncc'];url='/nha-cung-cap/'+code+'/trang-thai'
  good=self.reason(name='Original stop reason');wrong=self.reason(function='DIEU_CHINH_TON_KHO');inactive=self.reason(status='NGUNG_SU_DUNG')
  for reason in [None,'DOES_NOT_EXIST',wrong['id'],inactive['id']]:
   payload={'trang_thai':'NGUNG_HOAT_DONG'}
   if reason:payload['ly_do_id']=reason
   self.assertEqual(self.request('PATCH',url,payload)[0],422)
  self.assertEqual(self.request('PATCH',url,{'trang_thai':'NGUNG_HOAT_DONG','ly_do_id':good['id'],'trang_thai_hien_tai':'NGUNG_HOAT_DONG'})[0],409)
  self.assertEqual(self.request('PATCH',url,{'trang_thai':'NGUNG_HOAT_DONG','ly_do_id':good['id']})[0],200)
  _,detail=self.request('GET','/nha-cung-cap/'+code);stop=detail['lan_ngung_gan_nhat']
  self.assertEqual(stop['ly_do'],'Original stop reason');self.assertEqual(stop['ma_nguoi_dung'],self.actor);self.assertTrue(stop['thoi_gian'])
  self.assertEqual(len(detail['lich_su_trang_thai']),1)
  rename={'ten_ly_do':'Renamed reason','trang_thai':'NGUNG_SU_DUNG','chuc_nang_ap_dung':['DOI_TRANG_THAI_NHA_CUNG_CAP'],'ghi_chu':None}
  self.assertEqual(self.request('PUT','/ly-do/'+good['id'],rename)[0],200)
  self.assertEqual(self.request('DELETE','/ly-do/'+good['id'])[0],405)
  _,choices=self.request('GET','/ly-do/ap-dung?chuc_nang=DOI_TRANG_THAI_NHA_CUNG_CAP');self.assertNotIn(good['id'],[r['id'] for r in choices])
  self.assertEqual(self.request('PATCH',url,{'trang_thai':'DANG_HOAT_DONG','trang_thai_hien_tai':'NGUNG_HOAT_DONG'})[0],200)
  _,detail=self.request('GET','/nha-cung-cap/'+code);self.assertEqual(detail['lan_ngung_gan_nhat'],stop);self.assertEqual(len(detail['lich_su_trang_thai']),2)
  _,audit=self.request('GET','/nhat-ky-hoat-dong/doi-tuong/nha-cung-cap/'+code)
  self.assertTrue(any('Original stop reason' in row['mo_ta'] for row in audit['items']))
 def test_wrong_reason_other_requires_note(self):
  a=self.create();r=self.reason(name='Kh\u00e1c');url='/nha-cung-cap/'+a['ma_ncc']+'/trang-thai'
  self.assertEqual(r['ten_ly_do'],'Kh\u00e1c')
  response=self.request('PATCH',url,{'trang_thai':'NGUNG_HOAT_DONG','ly_do_id':r['id']})
  self.assertEqual(response[0],422,{'reason':r,'response':response})
  self.assertEqual(self.request('PATCH',url,{'trang_thai':'NGUNG_HOAT_DONG','ly_do_id':r['id'],'ghi_chu':'Specific stop reason'})[0],200)
 def test_existing_data_links_and_scores(self):
  code,detail=self.request('GET','/nha-cung-cap/NCC0001');self.assertEqual(code,200)
  self.assertIsNone(detail['ma_so_thue']);self.assertIsNone(detail['nguoi_lien_he'])
  self.assertEqual(Decimal(detail['diem_dieu_kien_thuong_mai']),Decimal('99.24'))
  code,mappings=self.request('GET','/nguyen-lieu-nha-cung-cap?ma_ncc=NCC0001');self.assertEqual(code,200);self.assertTrue(mappings)
  code,orders=self.request('GET','/don-mua-nguyen-lieu?ma_ncc=NCC0001');self.assertEqual(code,200);self.assertEqual(len(orders),87)
  self.assertTrue(all(r['ma_ncc']=='NCC0001' for r in orders));self.assertEqual(self.request('GET','/don-mua-nguyen-lieu/'+orders[0]['ma_don_mua'])[0],200)
 def test_inactive_supplier_open_order_rule_unchanged(self):
  c=target.connect();outer=c.begin()
  def transactional_db():
   with Session(c,join_transaction_mode='create_savepoint',expire_on_commit=False) as db:yield db
  app.dependency_overrides[get_db]=transactional_db
  try:
   supplier=self.create();code=supplier['ma_ncc'];reason=self.reason();today=str(local_today())
   mapping={'ma_ncc':code,'ma_nguyen_lieu':'NL0001','don_gia_nguyen_lieu':'78000','so_luong_ton_kho':'100','so_luong_book':'0','so_luong_xuat':'0',
    'lead_time_ngay':1,'ty_le_chat_luong_dat':'1','ty_le_giao_dung_han':'1','ty_le_giao_du':'1'}
   self.assertEqual(self.request('POST','/nguyen-lieu-nha-cung-cap',mapping)[0],201)
   payload={'ma_ncc':code,'ngay_dat_hang':today,'ngay_du_kien_giao':today,'chi_tiet':[{'ma_nguyen_lieu':'NL0001','so_luong_mua':'1'}]}
   status,order=self.request('POST','/don-mua-nguyen-lieu',payload);self.assertEqual(status,201,order);order_code=order['ma_don_mua']
   self.assertEqual(self.request('PATCH','/nha-cung-cap/'+code+'/trang-thai',{'trang_thai':'NGUNG_HOAT_DONG','ly_do_id':reason['id']})[0],200)
   self.assertEqual(self.request('POST','/don-mua-nguyen-lieu',payload)[0],422)
   self.assertEqual(self.request('PUT','/don-mua-nguyen-lieu/'+order_code,payload)[0],422)
   self.assertEqual(self.request('PATCH','/don-mua-nguyen-lieu/'+order_code+'/duyet')[0],200)
   receive={'ngay_giao_thuc_te':today,'request_id':uuid4().hex,'hoan_tat':True,'chi_tiet':[{'ma_chi_tiet_don_mua':order['chi_tiet'][0]['ma_chi_tiet_don_mua'],
    'so_luong_thuc_nhan':'1','so_luong_giao':'1','so_luong_dat_chat_luong':'1','so_luong_khong_dat':'0'}]}
   status,received=self.request('PATCH','/don-mua-nguyen-lieu/'+order_code+'/nhan-hang',receive);self.assertEqual(status,200,received)
   self.assertEqual(received['trang_thai'],'DA_NHAN_HANG')
   _,history=self.request('GET','/don-mua-nguyen-lieu/'+order_code+'/lich-su-nhan-hang');self.assertTrue(history)
  finally:app.dependency_overrides[get_db]=normal_db;outer.rollback();c.close()

try:
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(SupplierChecks)
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 print(json.dumps({'passed':result.wasSuccessful(),'tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors)}),flush=True)
 if not result.wasSuccessful():raise SystemExit(1)
finally:server.should_exit=True;thread.join(timeout=10)
