"""Explicit, atomic historical replay. No application startup hook or HTTP writer.

Trial databases are the default. The deployment CLI must explicitly confirm the
project database and cluster. Ordinary production services and their mandatory
KHSX links are not modified. No historical reservation is made.
"""
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from src.services.note_provenance import preserve_sql_note
from io import BytesIO
import json
from types import SimpleNamespace
from uuid import uuid5, NAMESPACE_URL
from zoneinfo import ZoneInfo

from openpyxl import load_workbook
from sqlalchemy import text, select
from src.models.ton_kho_nguyen_lieu_model import TonKhoNguyenLieu
from src.models.stock_movement_model import StockMovement
from src.models.delivery_receipt_model import DeliveryReceipt, DeliveryReceiptLine
from src.models.don_mua_nguyen_lieu import DonMuaNguyenLieu
from src.models.purchase_excel_import import PurchaseExcelImport
from src.schemas.don_mua_schema import DonMuaCreate, DonMuaNhanHangRequest
from src.schemas.ton_kho_schema import TonKhoCreate
from src.services.don_mua_service import DonMuaService
from src.services.stock_accounting_service import StockAccountingService

SOURCE_SHA='507f61230f74f7f336df982693e30c89ff56aead1b0021d51dcb0320a5bb3dc5'
DATASET='THESIS_SIM_20250101_20261122_V1'
TZ=ZoneInfo('Asia/Ho_Chi_Minh')
ZERO=Decimal('0.00')
def number(value): return Decimal(str(value)).quantize(Decimal('0.01'))
def day(value):
    if isinstance(value,datetime): return value.date()
    if isinstance(value,date): return value
    return date.fromisoformat(str(value)[:10])
def clock(value):
    if not isinstance(value,datetime): value=datetime.fromisoformat(str(value))
    return value.replace(tzinfo=TZ) if value.tzinfo is None else value.astimezone(TZ)
def stable(kind,code): return uuid5(NAMESPACE_URL,DATASET+'/'+kind+'/'+code).hex
def require(condition,message):
    if not condition: raise ValueError(message)

class HistoricalWorkbook:
    def __init__(self, content):
        require(sha256(content).hexdigest()==SOURCE_SHA,'Workbook hash differs; review a new source explicitly')
        wb=load_workbook(BytesIO(content),read_only=True,data_only=True)
        self.data={name:[tuple(row) for row in wb[name].iter_rows(min_row=4,values_only=True) if row[0] is not None]
                   for name in ['TonDauKy','DonMua','CTDonMua','NhanNhap','LoSanXuat','XuatSX','SoKho','DoiChieuNgay','TonCuoi22_11']}
        wb.close()
        self.opening={r[1]:r for r in self.data['TonDauKy']}
        self.orders={r[0]:r for r in self.data['DonMua']}
        self.lots={r[0]:r for r in self.data['LoSanXuat']}
        self.lines=defaultdict(list)
        self.receipts=defaultdict(list)
        self.issues=defaultdict(list)
        self.events=defaultdict(list)
        self.daily={(day(r[0]),r[1]):r for r in self.data['DoiChieuNgay']}
        for r in self.data['CTDonMua']: self.lines[r[0]].append(r)
        for r in self.data['NhanNhap']: self.receipts[r[0]].append(r)
        for r in self.data['XuatSX']: self.issues[r[0]].append(r)
        for r in self.data['SoKho']:
            if r[4] in ('NHAP','XUAT'): self.events[day(r[2])].append(r)
        require(len(self.lots)==5099 and len(self.orders)==2445 and len(self.daily)==4146,'Unexpected source counts')

    def check_sources(self,db,source):
        # Read JSON through PostgreSQL so date/numeric representation matches saved export.
        # The saved source snapshot was exported in Asia/Ho_Chi_Minh, while
        # cross-database fingerprints use UTC. SET LOCAL changes this transaction only.
        db.execute(text("SET LOCAL timezone='Asia/Ho_Chi_Minh'"))
        for name in ['lich_su_tieu_thu','ke_hoach_san_xuat','san_pham','nguyen_lieu','cong_thuc','chi_tiet_cong_thuc','nguyen_lieu_nha_cung_cap']:
            actual=list(db.scalars(text(f'SELECT to_jsonb(t) FROM public.{name} t')))
            canonical=lambda rows: sorted(json.dumps(r,sort_keys=True,ensure_ascii=False) for r in rows)
            require(canonical(actual)==canonical(source[name]),'Source changed: '+name)
        kpis={'diem_dieu_kien_thuong_mai','ty_le_giao_dung_han_thuc_te','ty_le_giao_du_thuc_te'}
        scrub=lambda rows:[{k:v for k,v in r.items() if k not in kpis} for r in rows]
        actual=list(db.scalars(text('SELECT to_jsonb(t) FROM nha_cung_cap t')))
        require(canonical(scrub(actual))==canonical(scrub(source['nha_cung_cap'])),'Supplier master changed')

    def verify(self,db):
        """Independent DB joins and daily/event replay, also used for NOOP validation."""
        require(db.scalar(text('SELECT count(*) FROM phieu_xuat_lich_su'))==5099,'Historical header count')
        require(db.scalar(text('SELECT count(*) FROM chi_tiet_phieu_xuat_lich_su'))==9654,'Historical detail count')
        headers={r['ma_lo']:r for r in db.execute(text('SELECT * FROM phieu_xuat_lich_su')).mappings()}
        material_lines={(r['ma_lo'],r['ma_nguyen_lieu']):r for r in db.execute(text('''
          SELECT h.ma_lo,d.*,m.loai,m.so_luong AS delta,m.ngay_kiem_ke,m.thoi_gian,m.tham_chieu
          FROM chi_tiet_phieu_xuat_lich_su d JOIN phieu_xuat_lich_su h ON h.id=d.ma_phieu_xuat
          JOIN giao_dich_ton_kho m ON m.id=d.ma_giao_dich_kho''')).mappings()}
        for code,lot in self.lots.items():
            h=headers[code]
            require(h['bo_du_lieu']==DATASET and h['sha256_nguon']==SOURCE_SHA and h['ma_lich_su']==lot[2]
                    and h['ngay_xuat']==day(lot[5]) and h['thoi_gian_nghiep_vu']==clock(lot[7]),'Historical header mismatch '+code)
            for line in self.issues[code]:
                row=material_lines[(code,line[6])]
                require(row['so_luong']==number(line[9]) and row['delta']==-number(line[9])
                        and row['loai']=='XUAT' and row['ngay_kiem_ke']==day(line[5]),'Issue mismatch '+code)
        po_map={r['ma_tham_chieu']:r for r in db.execute(text('''SELECT x.ma_tham_chieu,o.* FROM purchase_excel_import x
          JOIN don_mua_nguyen_lieu o ON o.ma_don_mua=x.ma_don_mua''')).mappings()}
        require(len(po_map)==2445,'PO count mismatch')
        for code,po in self.orders.items():
            r=po_map[code]
            require(r['ma_ncc']==po[1] and r['ngay_dat_hang']==day(po[3]) and r['ngay_du_kien_giao']==day(po[6])
                    and r['tong_tien']==number(po[9]) and r['trang_thai']=='DA_NHAN_HANG','PO mismatch '+code)
        purchase_lines=list(db.execute(text('''SELECT x.ma_tham_chieu,d.ma_nguyen_lieu,d.so_luong_mua,
            d.so_luong_thuc_nhan,d.don_gia_vnd_kg FROM chi_tiet_don_mua d
            JOIN purchase_excel_import x ON x.ma_don_mua=d.ma_don_mua''')).mappings())
        require(len(purchase_lines)==2835,'Purchase detail count mismatch')
        by_purchase={(r['ma_tham_chieu'],r['ma_nguyen_lieu']):r for r in purchase_lines}
        for r in self.data['CTDonMua']:
            got=by_purchase[(r[0],r[1])]
            require(got['so_luong_mua']==got['so_luong_thuc_nhan']==number(r[3]) and got['don_gia_vnd_kg']==number(r[5]),'Purchase line mismatch '+r[0])
        receipts=list(db.execute(text('''SELECT x.ma_tham_chieu,h.nguon,h.ngay_giao_thuc_te,h.request_id,
          l.ma_nguyen_lieu,l.so_luong_dat,l.so_luong_giao,l.so_luong_dat_chat_luong,l.so_luong_khong_dat,l.so_luong_nhap_kho,l.don_gia_mua,
          m.loai,m.so_luong,m.ngay_kiem_ke,m.id AS movement_id
          FROM phieu_nhan_nguyen_lieu h JOIN purchase_excel_import x ON x.ma_don_mua=h.ma_don_mua
          JOIN chi_tiet_phieu_nhan_nguyen_lieu l ON l.ma_phieu_nhan=h.ma_phieu_nhan
          JOIN giao_dich_ton_kho m ON m.id=l.ma_giao_dich_kho''')).mappings())
        require(len(receipts)==2835,'Receipt detail or movement linkage mismatch')
        by_receipt={(r['ma_tham_chieu'],r['ma_nguyen_lieu']):r for r in receipts}
        for r in self.data['NhanNhap']:
            got=by_receipt[(r[1],r[7])]
            require(got['nguon']=='THUC_TE' and got['ngay_giao_thuc_te']==day(r[6]) and got['ngay_kiem_ke']==day(r[6])
               and got['request_id']==stable('receipt',r[0]) and got['loai']=='NHAP'
               and got['so_luong']==number(r[12]) and got['don_gia_mua']==number(r[14])
               and [got[k] for k in ['so_luong_dat','so_luong_giao','so_luong_dat_chat_luong','so_luong_khong_dat','so_luong_nhap_kho']]
                 ==[number(r[i]) for i in [8,9,10,11,12]],'Receipt mismatch '+r[0])
        moves=list(db.execute(text('SELECT * FROM giao_dich_ton_kho ORDER BY thoi_gian,id')).mappings())
        expected=[r for r in self.data['SoKho'] if r[4] in ('TON_DAU_KY','NHAP','XUAT')]
        require(len(moves)==len(expected)==12495,'Physical movement count mismatch')
        balance={m:ZERO for m in self.opening}; ins=defaultdict(lambda:ZERO); outs=defaultdict(lambda:ZERO)
        for got,want in zip(moves,expected):
            m=want[3]; d=day(want[2]); delta=number(want[6])
            require(got['ma_nguyen_lieu']==m and got['loai']==want[4] and got['thoi_gian']==clock(want[2])
                and got['ngay_kiem_ke']==d and got['so_luong']==delta and got['ton_truoc']==number(want[7])
                and got['ton_sau']==number(want[8]) and got['giu_truoc']==got['giu_sau']==0,'Physical event mismatch '+want[1])
            require(balance[m]==got['ton_truoc'],'Discontinuous event '+want[1]); balance[m]+=delta
            require(number(want[13])<=balance[m]<=number(want[14]),'Event outside saved thresholds '+want[1])
            if want[4]=='NHAP': ins[(d,m)]+=delta
            if want[4]=='XUAT': outs[(d,m)]-=delta
        stocks=list(db.execute(text('SELECT * FROM ton_kho_nguyen_lieu ORDER BY ngay_ghi_nhan,ma_nguyen_lieu')).mappings())
        require(len(stocks)==4146,'Snapshot count mismatch')
        previous={m:number(r[4]) for m,r in self.opening.items()}
        for got in stocks:
            d,m=got['ngay_ghi_nhan'],got['ma_nguyen_lieu']; want=self.daily[(d,m)]
            require(previous[m]==number(want[4]) and ins[(d,m)]==number(want[5]) and outs[(d,m)]==number(want[6]),'Daily flow mismatch '+str((d,m)))
            require(got['ton_kho_thuc_te']==number(want[9])==previous[m]+ins[(d,m)]-outs[(d,m)]
                 and got['so_luong_book']==0 and got['ton_kho_kha_dung']==number(want[11])
                 and got['ton_kho_an_toan']==number(want[12]) and got['ton_kho_toi_da']==number(want[13]),'Daily snapshot mismatch '+str((d,m)))
            previous[m]=got['ton_kho_thuc_te']
        totals=[]
        for r in self.data['TonCuoi22_11']:
            m=r[1]
            require(sum((v for (d,code),v in ins.items() if code==m),ZERO)==number(r[5])
                    and sum((v for (d,code),v in outs.items() if code==m),ZERO)==number(r[6]),
                    'Period flow mismatch '+m)
            require(balance[m]==number(r[9])==previous[m],'Closing balance mismatch '+m)
            totals.append({'material':m,'name':r[2],'opening':str(number(r[4])),'in':str(number(r[5])),
                           'out':str(number(r[6])),'closing':str(balance[m])})
        require(db.scalar(text('SELECT count(*) FROM giu_nguyen_lieu_san_xuat'))==0,'Unexpected reservation')
        require(db.scalar(text('SELECT count(*) FROM phieu_xuat_nguyen_lieu'))==0,'Unexpected ordinary issue')
        require(db.scalar(text('SELECT count(*) FROM phieu_nhan_nguyen_lieu'))==2445,'Receipt headers mismatch')
        return {'daily_material_rows_verified':4146,'physical_events_verified':12495,'threshold_violations':0,
                'historical_issue_headers':5099,'historical_issue_lines':9654,'purchase_orders':2445,
                'purchase_lines':2835,'receipt_headers':2445,'receipt_lines':2835,'snapshots':4146,
                'opening_movements':6,'receipt_movements':2835,'issue_movements':9654,'reservations':0,
                'ordinary_issues':0,'adjustments':0,'totals':totals}

    def load(self,db,source,progress=lambda value:None,fail_after=None,confirmed_database=None):
        # Purchase services commit their Session. Only an externally owned
        # transaction with savepoint joining can make the full replay atomic.
        require(db.join_transaction_mode=='create_savepoint'
                and hasattr(db.bind,'in_transaction') and db.bind.in_transaction(),
                'Historical replay requires an outer transaction and create_savepoint Session')
        database=db.scalar(text('SELECT current_database()'))
        if not database.startswith('milano_history_trial_'):
            require(database==confirmed_database=='milano_coffee','Explicit project database confirmation required')
            require(db.scalar(text('SELECT system_identifier::text FROM pg_control_system()'))
                    =='7690187069159739426','Project cluster differs from successful trial')
            require(fail_after is None,'Failure injection is only permitted on trial databases')
        db.execute(text('SELECT pg_advisory_xact_lock(20261122,22)'))
        self.check_sources(db,source)
        existing=db.scalar(text('SELECT count(*) FROM phieu_xuat_lich_su'))
        if existing:
            result=self.verify(db); result['outcome']='NOOP_VERIFIED'; return result
        for table in ['ton_kho_nguyen_lieu','giao_dich_ton_kho','don_mua_nguyen_lieu','chi_tiet_don_mua',
                      'phieu_nhan_nguyen_lieu','chi_tiet_phieu_nhan_nguyen_lieu','purchase_excel_import',
                      'giu_nguyen_lieu_san_xuat','phieu_xuat_nguyen_lieu','chi_tiet_phieu_xuat_lich_su']:
            require(db.scalar(text(f'SELECT count(*) FROM {table}'))==0,'Target contains data: '+table)
        actor=db.scalar(text("SELECT ma_nguoi_dung FROM users WHERE trang_thai='HOAT_DONG' ORDER BY ma_nguoi_dung LIMIT 1"))
        require(actor is not None,'No active actor'); db.info['audit_actor']={'ma_nguoi_dung':actor}
        accounting=StockAccountingService(); orders=DonMuaService(); stock={}; seen_receipts=set(); seen_lots=set()
        for m,r in self.opening.items():
            payload=TonKhoCreate(ma_nguyen_lieu=m,ngay_ghi_nhan=day(r[0]),ton_kho_thuc_te=number(r[4]),
                ton_kho_an_toan=number(r[6]),ton_kho_toi_da=number(r[7]),trang_thai='DANG_SU_DUNG',ly_do_id=r[8],ghi_chu='MO_PHONG '+DATASET)
            stock[m],_=accounting.count(db,payload,m,day(r[0]))
            event=next(e for e in self.data['SoKho'] if e[4]=='TON_DAU_KY' and e[3]==m)
            movement=db.scalar(select(StockMovement).where(StockMovement.ma_nguyen_lieu==m))
            movement.thoi_gian=clock(event[2]); movement.ghi_chu='MO_PHONG '+event[1]
        db.flush()
        done=0
        for d in sorted({k[0] for k in self.daily}):
            for m in stock:
                target=self.daily[(d,m)]
                if d>day(self.opening[m][0]):
                    old=stock[m]
                    stock[m]=TonKhoNguyenLieu(ma_nguyen_lieu=m,ngay_ghi_nhan=d,ton_kho_thuc_te=old.ton_kho_thuc_te,
                        so_luong_book=0,ton_kho_an_toan=number(target[12]),ton_kho_toi_da=number(target[13]),trang_thai='DANG_SU_DUNG')
                    db.add(stock[m])
            db.flush()
            for event in self.events[d]:
                kind,ref=event[4],event[5]
                if kind=='NHAP':
                    if ref in seen_receipts: continue
                    lines=self.receipts[ref]; po=self.orders[lines[0][1]]
                    made=orders.create(db,DonMuaCreate(ma_ncc=po[1],ngay_dat_hang=day(po[3]),ngay_du_kien_giao=day(po[6]),
                        chi_tiet=[{'ma_nguyen_lieu':r[1],'so_luong_mua':number(r[3])} for r in self.lines[po[0]]]),SimpleNamespace(ma_nguoi_dung=actor))
                    code=made['ma_don_mua']; orders.approve(db,code,SimpleNamespace(ma_nguoi_dung=actor))
                    model=db.get(DonMuaNguyenLieu,code); model.thoi_gian_duyet=clock(po[5])
                    db.add(PurchaseExcelImport(ma_tham_chieu=po[0],ma_don_mua=code,ghi_chu='MO_PHONG '+DATASET+' SHA256='+SOURCE_SHA))
                    db.flush()
                    payload=DonMuaNhanHangRequest(ngay_giao_thuc_te=d,request_id=stable('receipt',ref),hoan_tat=True,ghi_chu='MO_PHONG '+ref,
                        chi_tiet=[{'ma_chi_tiet_don_mua':r['ma_chi_tiet_don_mua'],'so_luong_thuc_nhan':r['so_luong_mua'],
                            'so_luong_giao':r['so_luong_mua'],'so_luong_dat_chat_luong':r['so_luong_mua'],'so_luong_khong_dat':0} for r in made['chi_tiet']])
                    orders.receive(db,code,payload)  # The ONLY inbound stock write.
                    header=db.scalar(select(DeliveryReceipt).where(DeliveryReceipt.request_id==payload.request_id))
                    header.thoi_gian=clock(lines[0][6])
                    received={r.ma_nguyen_lieu:r for r in db.scalars(select(DeliveryReceiptLine).where(DeliveryReceiptLine.ma_phieu_nhan==header.ma_phieu_nhan))}
                    for r in lines:
                        movement=db.get(StockMovement,received[r[7]].ma_giao_dich_kho)
                        require(movement.ton_truoc==number(r[18]) and movement.ton_sau==number(r[19]),'Receipt physical balance mismatch')
                        movement.thoi_gian=clock(r[6]);movement.ghi_chu='MO_PHONG '+r[20]
                        db.refresh(stock[r[7]])
                    seen_receipts.add(ref)
                else:
                    m=event[3]; lot=self.lots[ref]; ident=stable('issue',ref)
                    if ref not in seen_lots:
                        business_note = preserve_sql_note(db, 'phieu_xuat_lich_su', ident,
                            'MO_PHONG; da hoan thanh; khong tao KHSX/giu nguyen lieu')
                        db.execute(text('''INSERT INTO phieu_xuat_lich_su
                            (id,bo_du_lieu,sha256_nguon,ma_lo,ma_lich_su,ngay_xuat,thoi_gian_nghiep_vu,nguoi_nap,ghi_chu)
                            VALUES (:id,:dataset,:sha,:lot,:sale,:day,:clock,:actor,:note)'''),
                            {'id':ident,'dataset':DATASET,'sha':SOURCE_SHA,'lot':ref,'sale':lot[2],
                             'day':d,'clock':clock(lot[7]),'actor':actor,'note':business_note})
                        seen_lots.add(ref)
                    require(stock[m].ton_kho_thuc_te==number(event[7]),'Issue before balance mismatch')
                    stock[m].ton_kho_thuc_te+=number(event[6])
                    require(stock[m].ton_kho_thuc_te==number(event[8])>=0,'Issue balance mismatch')
                    movement=StockMovement(id=stable('movement',event[1]),ma_nguyen_lieu=m,thoi_gian=clock(event[2]),
                        ngay_kiem_ke=d,loai='XUAT',so_luong=number(event[6]),ton_truoc=number(event[7]),ton_sau=number(event[8]),
                        giu_truoc=0,giu_sau=0,tham_chieu=ident,nguoi_thuc_hien=actor,ly_do='Xuat san xuat lich su MO_PHONG',ghi_chu=ref+' '+lot[1])
                    db.add(movement);db.flush()
                    db.execute(text('''INSERT INTO chi_tiet_phieu_xuat_lich_su
                        (ma_phieu_xuat,ma_nguyen_lieu,ma_giao_dich_kho,so_luong) VALUES (:issue,:material,:movement,:quantity)'''),
                        {'issue':ident,'material':m,'movement':movement.id,'quantity':-number(event[6])})
                done+=1
                if fail_after is not None and done>=fail_after: raise RuntimeError('INJECTED_FAILURE_FOR_ROLLBACK_TEST')
            db.flush()
            for m in stock:
                require(stock[m].ton_kho_thuc_te==number(self.daily[(d,m)][9]),'End-of-day mismatch')
            if d.day==1: progress({'day':str(d),'events_processed':done})
        result=self.verify(db); result['outcome']='IMPORTED';return result
