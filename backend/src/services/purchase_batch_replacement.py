"""Atomic purchase-only replacement for a verified simulation.

No startup hook or HTTP writer. Sales/BOM/issue documents and outgoing quantities
are retained; outgoing running balances must change with the receipt schedule.
"""
from collections import defaultdict
from datetime import date,datetime,timedelta
from decimal import Decimal
from hashlib import sha256
import json
from types import SimpleNamespace
from uuid import uuid5,NAMESPACE_URL
from zoneinfo import ZoneInfo
from sqlalchemy import text,select
from src.models.ton_kho_nguyen_lieu_model import TonKhoNguyenLieu
from src.models.stock_movement_model import StockMovement
from src.models.don_mua_nguyen_lieu import DonMuaNguyenLieu
from src.models.purchase_excel_import import PurchaseExcelImport
from src.models.delivery_receipt_model import DeliveryReceipt,DeliveryReceiptLine
from src.schemas.don_mua_schema import DonMuaCreate,DonMuaNhanHangRequest
from src.services.don_mua_service import DonMuaService
from src.services.nha_cung_cap_service import NhaCungCapService
from src.services.note_provenance import internal_note_sql

DATASET='THESIS_SIM_20250101_20261122_V1'
APPROVED_W7_SHA='7d1c9070fc533f4056ca3926d236b71bae49ee66c43fc6555ae3fd4f8c687745'
TZ=ZoneInfo('Asia/Ho_Chi_Minh');D=lambda v:Decimal(str(v));Z=D(0)
def day(v):return date.fromisoformat(str(v)[:10])
def require(ok,message):
    if not ok:raise ValueError(message)
def fingerprint(db,table):
    return db.scalar(text(f"SELECT md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text),'[]'::jsonb)::text) FROM public.{table} x"))

class PurchaseBatchReplacement:
    def __init__(self,plan,source):
        self.plan=plan;self.source=source
        plain={k:v for k,v in plan.items() if k!='plan_sha256'}
        self.sha=sha256(json.dumps(plain,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
        require(self.sha==plan.get('plan_sha256'),'Plan hash mismatch')
        require(not plan['violations'],'Plan contains infeasible quantities/thresholds')
        self.daily={(day(r['day']),r['material']):r for r in plan['daily']}
        self.materials=sorted({m for d,m in self.daily});self.days=sorted({d for d,m in self.daily})
        self.opening={r['ma_nguyen_lieu']:D(r['so_luong']) for r in source['giao_dich_ton_kho'] if r['loai']=='TON_DAU_KY'}
        self.issues=sorted([r for r in source['giao_dich_ton_kho'] if r['loai']=='XUAT'],key=lambda r:(r['thoi_gian'],r['id']))
        require(len(self.issues)==9654 and len(self.daily)==4146,'Unexpected fixed scope')

    def stable(self,kind,external):return uuid5(NAMESPACE_URL,'PURCHASE_BATCH_V2/'+self.sha+'/'+kind+'/'+external).hex

    def audit_scope(self,db):
        # This proposal is deliberately strict: mixed external stock transactions
        # require a separate reconciliation, rather than deleting or absorbing them.
        source_note = internal_note_sql('x', 'purchase_excel_import', 'ma_tham_chieu')
        meta=list(db.execute(text(f'SELECT x.*, {source_note} AS source_note FROM purchase_excel_import x')).mappings())
        require(len(meta)==2445 and all(DATASET in (r['source_note'] or '') and r['ma_tham_chieu'].startswith('SIMPO') for r in meta),
                'Purchase scope contains external or changed orders')
        require(db.scalar(text('SELECT count(*) FROM don_mua_nguyen_lieu'))==len(meta),'External purchase orders present')
        require(db.scalar(text('SELECT count(*) FROM phieu_nhan_nguyen_lieu'))==2445,'External or changed receipts present')
        require(db.scalar(text('SELECT count(*) FROM giao_dich_ton_kho'))==12495,'External or changed stock movements present')
        require(db.scalar(text('SELECT count(*) FROM ton_kho_nguyen_lieu'))==4146,'External snapshots present')
        for table in ['don_mua_nguyen_lieu','chi_tiet_don_mua','phieu_nhan_nguyen_lieu','chi_tiet_phieu_nhan_nguyen_lieu',
                      'purchase_excel_import','giao_dich_ton_kho','ton_kho_nguyen_lieu','phieu_xuat_lich_su','chi_tiet_phieu_xuat_lich_su',
                      'lich_su_tieu_thu','ke_hoach_san_xuat','cong_thuc','chi_tiet_cong_thuc','nguyen_lieu_nha_cung_cap']:
            actual=list(db.scalars(text(f'SELECT to_jsonb(t) FROM {table} t')))
            canon=lambda rows:sorted(json.dumps(r,sort_keys=True,ensure_ascii=False) for r in rows)
            require(canon(actual)==canon(self.source[table]),'Source changed: '+table)
        # Discover all inbound FKs, including schema additions since this code was prepared.
        allowed={('chi_tiet_don_mua','don_mua_nguyen_lieu'),('purchase_excel_import','don_mua_nguyen_lieu'),
            ('phieu_nhan_nguyen_lieu','don_mua_nguyen_lieu'),('chi_tiet_phieu_nhan_nguyen_lieu','chi_tiet_don_mua'),
            ('chi_tiet_phieu_nhan_nguyen_lieu','phieu_nhan_nguyen_lieu'),
            ('chi_tiet_phieu_nhan_nguyen_lieu','giao_dich_ton_kho'),('chi_tiet_phieu_xuat_lich_su','giao_dich_ton_kho')}
        for child,parent in db.execute(text("""SELECT conrelid::regclass::text,confrelid::regclass::text FROM pg_constraint
          WHERE contype='f' AND confrelid IN ('don_mua_nguyen_lieu'::regclass,'chi_tiet_don_mua'::regclass,
          'phieu_nhan_nguyen_lieu'::regclass,'chi_tiet_phieu_nhan_nguyen_lieu'::regclass,
          'giao_dich_ton_kho'::regclass,'ton_kho_nguyen_lieu'::regclass)""")):
            require((child,parent) in allowed,'Unknown dependent relationship: '+child+' -> '+parent)
        return {'old_orders':2445,'old_receipts':2445,'old_receipt_lines':2835,'old_inbound_movements':2835,
            'fixed_issue_headers':5099,'fixed_issue_lines':9654,'fixed_outbound_movements':9654,
            'external_stock_transactions':0,'external_snapshots':0,'external_purchase_orders':0}

    def verify(self,db):
        source_note = internal_note_sql('x', 'purchase_excel_import', 'ma_tham_chieu')
        orders={r['ma_tham_chieu']:r for r in db.execute(text(f'''SELECT x.ma_tham_chieu,{source_note} AS ghi_chu,o.* FROM purchase_excel_import x
          JOIN don_mua_nguyen_lieu o ON o.ma_don_mua=x.ma_don_mua''')).mappings()}
        require(len(orders)==self.plan['order_count'],'Order count mismatch')
        receipts=list(db.execute(text('''SELECT x.ma_tham_chieu,h.request_id,h.ngay_dat_hang,h.ngay_du_kien_giao,
          h.ngay_giao_thuc_te,h.hoan_tat,h.nguon,l.*,m.so_luong AS delta,m.ton_truoc,m.ton_sau,m.loai,m.ngay_kiem_ke
          FROM purchase_excel_import x JOIN phieu_nhan_nguyen_lieu h ON h.ma_don_mua=x.ma_don_mua
          JOIN chi_tiet_phieu_nhan_nguyen_lieu l ON l.ma_phieu_nhan=h.ma_phieu_nhan
          JOIN giao_dich_ton_kho m ON m.id=l.ma_giao_dich_kho''')).mappings())
        require(len(receipts)==self.plan['line_count'],'Receipt/movement line count mismatch')
        lookup={(r['ma_tham_chieu'],r['ma_nguyen_lieu']):r for r in receipts}
        receipt_ids=set()
        for order in self.plan['orders']:
            o=orders[order['external_id']]
            require(o['ma_ncc']==order['supplier'] and o['ngay_dat_hang']==day(order['placed'])
                and o['ngay_du_kien_giao']==day(order['day']) and o['ngay_giao_thuc_te']==day(order['day'])
                and o['trang_thai']=='DA_NHAN_HANG' and self.sha in o['ghi_chu'],'Order mismatch')
            require(o['tong_tien']==sum((D(l['quantity'])*D(l['price']) for l in order['lines']),Z),'Order price mismatch')
            for line in order['lines']:
                r=lookup[(order['external_id'],line['material'])];q=D(line['quantity'])
                receipt_ids.add(r['ma_phieu_nhan'])
                require(q%D(line['pack'])==0 and q>0,'Not a pack multiple')
                require(r['nguon']=='THUC_TE' and r['hoan_tat'] and r['request_id']==self.stable('receipt',order['receipt_id']),
                    'Receipt status/request mismatch')
                require(r['ngay_giao_thuc_te']==r['ngay_du_kien_giao']==r['ngay_kiem_ke']==day(order['day'])
                    and r['ngay_dat_hang']==day(order['placed']) and (r['ngay_giao_thuc_te']-r['ngay_dat_hang']).days>=line['lead'],
                    'Receipt timing mismatch')
                require(all(r[k]==q for k in ['so_luong_dat','so_luong_giao','so_luong_dat_chat_luong','so_luong_nhap_kho','delta'])
                    and r['so_luong_khong_dat']==0 and r['loai']=='NHAP' and r['don_gia_mua']==D(line['price']),
                    'Receipt quantities/quality/price mismatch')
        require(len(receipt_ids)==self.plan['receipt_count'],'Header count mismatch')
        rows=list(db.execute(text('SELECT * FROM ton_kho_nguyen_lieu ORDER BY ngay_ghi_nhan,ma_nguyen_lieu')).mappings())
        require(len(rows)==4146,'Snapshot count mismatch')
        for r in rows:
            want=self.daily[(r['ngay_ghi_nhan'],r['ma_nguyen_lieu'])]
            require(r['ton_kho_thuc_te']==r['ton_kho_kha_dung']==D(want['closing']) and r['so_luong_book']==0
                and r['ton_kho_an_toan']==D(want['safety']) and r['ton_kho_toi_da']==D(want['maximum']),'Snapshot mismatch')
        moves=list(db.execute(text('SELECT * FROM giao_dich_ton_kho ORDER BY thoi_gian,id')).mappings())
        require(len(moves)==6+9654+self.plan['line_count'],'Movement count mismatch')
        balance={m:Z for m in self.materials};daily_in=defaultdict(lambda:Z);daily_out=defaultdict(lambda:Z)
        fixed={r['id']:r for r in self.issues}
        for r in moves:
            m=r['ma_nguyen_lieu'];d=r['ngay_kiem_ke'];want=self.daily[(d,m)]
            require(balance[m]==r['ton_truoc'] and r['ton_sau']==r['ton_truoc']+r['so_luong'],'Discontinuous ledger')
            balance[m]=r['ton_sau']
            require(D(want['safety'])<=balance[m]<=D(want['maximum']) and r['giu_truoc']==r['giu_sau']==0,'Event threshold/hold violation')
            if r['loai']=='NHAP':daily_in[(d,m)]+=r['so_luong']
            elif r['loai']=='XUAT':
                daily_out[(d,m)]-=r['so_luong'];old=fixed[r['id']]
                require(r['so_luong']==D(old['so_luong']) and r['tham_chieu']==old['tham_chieu']
                    and r['thoi_gian']==datetime.fromisoformat(old['thoi_gian']) and d==day(old['ngay_kiem_ke']),
                    'Outgoing evidence changed')
            else:require(r['loai']=='TON_DAU_KY','Unexpected movement kind')
        for (d,m),r in self.daily.items():
            require(daily_in[(d,m)]==D(r['in']) and daily_out[(d,m)]==D(r['out'])
                and D(r['opening'])+daily_in[(d,m)]-daily_out[(d,m)]==D(r['closing']),'Daily flow mismatch')
        for table in ['phieu_xuat_lich_su','chi_tiet_phieu_xuat_lich_su','lich_su_tieu_thu','ke_hoach_san_xuat',
                      'cong_thuc','chi_tiet_cong_thuc','nguyen_lieu_nha_cung_cap']:
            canon=lambda rows:sorted(json.dumps(r,sort_keys=True,ensure_ascii=False) for r in rows)
            require(canon(list(db.scalars(text(f'SELECT to_jsonb(t) FROM {table} t'))))==canon(self.source[table]),'Protected data changed '+table)
        from src.services.stock_detail_service import filtered_stocks
        require(all(r['hang_dang_ve']==0 for r in filtered_stocks(db)),'Unexpected closing in-transit')
        return {'passed':True,'daily_rows':4146,'movements':len(moves),'issue_movements_preserved':9654,
            'orders':len(orders),'receipt_headers':len(receipt_ids),'receipt_lines':len(receipts),
            'violations':0,'closing':{m:str(v) for m,v in balance.items()},'closing_total':str(sum(balance.values(),Z)),
            'closing_in_transit':0,'plan_sha256':self.sha}

    def replace(self,db,fail_after_receipts=None,progress=lambda v:None,confirmed_database=None):
        require(db.join_transaction_mode=='create_savepoint' and hasattr(db.bind,'in_transaction') and db.bind.in_transaction(),
                'An outer transaction with create_savepoint Session is mandatory')
        database=db.scalar(text('SELECT current_database()'))
        live=not database.startswith('milano_purchase_batch_trial_')
        if live:
            require(database==confirmed_database=='milano_coffee','Explicit project database confirmation required')
            require(db.scalar(text('SELECT system_identifier::text FROM pg_control_system()'))=='7690187069159739426',
                    'Project cluster differs from approved trial')
            require(self.plan['name']=='W7_L30' and self.sha==APPROVED_W7_SHA,'Only the approved W7_L30 dataset may replace project data')
            require(fail_after_receipts is None,'Failure injection is only allowed on trial databases')
        db.execute(text('SELECT pg_advisory_xact_lock(20261123,31)'))
        db.execute(text("SET LOCAL timezone='UTC'"))
        existing=db.scalar(text("SELECT count(*) FROM purchase_excel_import WHERE ma_tham_chieu LIKE 'B2PO%'"))
        if existing:
            result=self.verify(db);result['outcome']='NOOP_VERIFIED';return result
        self.audit_scope(db)
        # Exact scoped keys are taken from the validated dependency graph.
        source_note = internal_note_sql('x', 'purchase_excel_import', 'ma_tham_chieu')
        db.execute(text(f'''DELETE FROM chi_tiet_phieu_nhan_nguyen_lieu WHERE ma_phieu_nhan IN
          (SELECT h.ma_phieu_nhan FROM phieu_nhan_nguyen_lieu h JOIN purchase_excel_import x ON x.ma_don_mua=h.ma_don_mua
           WHERE {source_note} LIKE :tag)'''),{'tag':'%'+DATASET+'%'})
        db.execute(text(f'''DELETE FROM phieu_nhan_nguyen_lieu WHERE ma_don_mua IN
          (SELECT x.ma_don_mua FROM purchase_excel_import x WHERE {source_note} LIKE :tag)'''),{'tag':'%'+DATASET+'%'})
        db.execute(text(f'''DELETE FROM chi_tiet_don_mua WHERE ma_don_mua IN
          (SELECT x.ma_don_mua FROM purchase_excel_import x WHERE {source_note} LIKE :tag)'''),{'tag':'%'+DATASET+'%'})
        old_codes=[r['ma_don_mua'] for r in self.source['purchase_excel_import']]
        for table in ['purchase_excel_import','don_mua_nguyen_lieu']:
            db.execute(text(f'DELETE FROM {table} WHERE ma_don_mua=ANY(:codes)'),{'codes':old_codes})
        inbound=[r['ma_giao_dich_kho'] for r in self.source['chi_tiet_phieu_nhan_nguyen_lieu']]
        db.execute(text('DELETE FROM giao_dich_ton_kho WHERE id=ANY(:ids)'),{'ids':inbound})
        db.execute(text('DELETE FROM ton_kho_nguyen_lieu WHERE ma_nguyen_lieu=ANY(:materials) AND ngay_ghi_nhan BETWEEN :start AND :end'),
            {'materials':self.materials,'start':self.days[0],'end':self.days[-1]})
        db.expire_all()
        actor=db.scalar(text("SELECT ma_nguoi_dung FROM users WHERE trang_thai='HOAT_DONG' ORDER BY ma_nguoi_dung LIMIT 1"))
        db.info['audit_actor']={'ma_nguoi_dung':actor}
        service=DonMuaService();stocks={};by_day=defaultdict(list);issues=defaultdict(list)
        for o in self.plan['orders']:by_day[day(o['day'])].append(o)
        for r in self.issues:issues[day(r['ngay_kiem_ke'])].append(r)
        receipt_count=0
        for d in self.days:
            for m in self.materials:
                want=self.daily[(d,m)]
                stocks[m]=TonKhoNguyenLieu(ma_nguyen_lieu=m,ngay_ghi_nhan=d,ton_kho_thuc_te=D(want['opening']),
                    so_luong_book=0,ton_kho_an_toan=D(want['safety']),ton_kho_toi_da=D(want['maximum']),trang_thai='DANG_SU_DUNG')
                db.add(stocks[m])
            db.flush()
            for index,order in enumerate(by_day[d]):
                made=service.create(db,DonMuaCreate(ma_ncc=order['supplier'],ngay_dat_hang=day(order['placed']),
                    ngay_du_kien_giao=d,chi_tiet=[{'ma_nguyen_lieu':l['material'],'so_luong_mua':D(l['quantity'])} for l in order['lines']]),
                    SimpleNamespace(ma_nguoi_dung=actor))
                code=made['ma_don_mua'];service.approve(db,code,SimpleNamespace(ma_nguoi_dung=actor))
                db.get(DonMuaNguyenLieu,code).thoi_gian_duyet=datetime.combine(day(order['placed']),datetime.min.time(),tzinfo=TZ)+timedelta(hours=7,minutes=30)
                db.add(PurchaseExcelImport(ma_tham_chieu=order['external_id'],ma_don_mua=code,ghi_chu='MO_PHONG PURCHASE_BATCH_V2 SHA256='+self.sha))
                payload=DonMuaNhanHangRequest(ngay_giao_thuc_te=d,request_id=self.stable('receipt',order['receipt_id']),hoan_tat=True,
                    ghi_chu='MO_PHONG '+order['receipt_id']+' SHA256='+self.sha,
                    chi_tiet=[{'ma_chi_tiet_don_mua':l['ma_chi_tiet_don_mua'],'so_luong_thuc_nhan':l['so_luong_mua'],
                        'so_luong_giao':l['so_luong_mua'],'so_luong_dat_chat_luong':l['so_luong_mua'],'so_luong_khong_dat':0} for l in made['chi_tiet']])
                service.receive(db,code,payload)  # Sole inbound stock write, exactly once.
                header=db.scalar(select(DeliveryReceipt).where(DeliveryReceipt.request_id==payload.request_id))
                at=datetime.combine(d,datetime.min.time(),tzinfo=TZ)+timedelta(hours=7,seconds=index*10);header.thoi_gian=at
                lines=list(db.scalars(select(DeliveryReceiptLine).where(DeliveryReceiptLine.ma_phieu_nhan==header.ma_phieu_nhan).order_by(DeliveryReceiptLine.ma_nguyen_lieu)))
                for j,line in enumerate(lines):
                    movement=db.get(StockMovement,line.ma_giao_dich_kho);movement.thoi_gian=at+timedelta(seconds=j)
                    movement.ghi_chu='MO_PHONG '+order['receipt_id']+' SHA256='+self.sha
                    db.refresh(stocks[line.ma_nguyen_lieu])
                receipt_count+=1
                if fail_after_receipts is not None and receipt_count>=fail_after_receipts:raise RuntimeError('INJECTED_REPLACEMENT_FAILURE')
            for event in issues[d]:
                m=event['ma_nguyen_lieu'];movement=db.get(StockMovement,event['id']);movement.ton_truoc=stocks[m].ton_kho_thuc_te
                stocks[m].ton_kho_thuc_te+=D(event['so_luong']);movement.ton_sau=stocks[m].ton_kho_thuc_te
                require(movement.ton_sau>=D(self.daily[(d,m)]['safety']),'Issue would violate safety')
            db.flush()
            for m in self.materials:require(stocks[m].ton_kho_thuc_te==D(self.daily[(d,m)]['closing']),'Daily close differs from plan')
            if d.day==1:progress({'day':str(d),'receipts':receipt_count})
        NhaCungCapService().recalculate_all_in_transaction(db);db.flush()
        result=self.verify(db);result['outcome']='REPLACED_ON_PROJECT' if live else 'REPLACED_ON_TRIAL';return result
