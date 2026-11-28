"""Offline synthetic inventory workbook. Only /preview files are written.

Actual issues are an explicit measurement simulation (nearest 0.01 kg), not
the code's reservation ceiling. Current code supports one sales line per plan.
"""
from collections import Counter,defaultdict
from datetime import date,datetime,timedelta
from decimal import Decimal,ROUND_UP,ROUND_HALF_UP,localcontext
import json
from pathlib import Path
from types import SimpleNamespace
import zipfile

from openpyxl import Workbook,load_workbook
from openpyxl.styles import Alignment,Font,PatternFill
from openpyxl.worksheet.table import Table,TableStyleInfo
from openpyxl.workbook.properties import CalcProperties
from src.services.quy_doi_bom_service import QuyDoiBomService

OUT=Path('/preview')
data=json.loads((OUT/'source_snapshot.json').read_text(encoding='utf-8'),parse_float=Decimal)
manifest=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))
RUN=manifest['run_id']
SIM='MO_PHONG_KIEM_THU_KHOA_LUAN'
START=date(2025,1,1)
END=date(2026,11,22)
CENT=Decimal('0.01')
ZERO=Decimal('0.00')
sales=sorted(data['lich_su_tieu_thu'],key=lambda r:(r['ngay_ban'],r['ma_don_hang'],r['ma_san_pham']))
done=[s for s in sales if s['trang_thai_don_hang']=='DA_GIAO_HANG']
pending=[s for s in sales if s['trang_thai_don_hang']=='CHO_GIAO_HANG']
assert len(done)==5099 and len(pending)==6
assert all(START.isoformat()<=s['ngay_ban']<=END.isoformat() for s in sales)
assert any('uq_lstt_ke_hoach_nguon' in x['indexname'] and 'UNIQUE' in x['indexdef'] for x in data['sales_plan_indexes'])
products={p['ma_san_pham']:p for p in data['san_pham']}
materials={m['ma_nguyen_lieu']:m for m in data['nguyen_lieu']}
suppliers={s['ma_ncc']:s for s in data['nha_cung_cap']}
boms={}
for p in products:
    active=[b for b in data['cong_thuc'] if b['ma_san_pham']==p and b['trang_thai']=='DANG_SU_DUNG']
    assert len(active)==1
    boms[p]=active[0]
bom_lines={b['ma_cong_thuc']:[l for l in data['chi_tiet_cong_thuc'] if l['ma_cong_thuc']==b['ma_cong_thuc']] for b in boms.values()}
required=sorted({l['ma_nguyen_lieu'] for lines in bom_lines.values() for l in lines})
assert required==[f'NL000{i}' for i in range(1,7)]
assert all(materials[m]['don_vi_do_luong']=='kg' and materials[m]['trang_thai']=='DANG_SU_DUNG' for m in required)


def bom_quantities(s):
    p=s['ma_san_pham']
    b=boms[p]
    return QuyDoiBomService.calculate({p:Decimal(s['so_luong_ban'])},[SimpleNamespace(**b)],
          [SimpleNamespace(**l) for l in bom_lines[b['ma_cong_thuc']]],{p:SimpleNamespace(**products[p])})


def rounded(raw):
    reserve=raw.quantize(CENT,rounding=ROUND_UP)
    actual=raw.quantize(CENT,rounding=ROUND_HALF_UP)
    assert ZERO<=actual<=reserve and abs(actual-raw)<=Decimal('0.005000000001')
    return reserve,actual,reserve-actual


saved=defaultdict(list)
for t in data['saved_thresholds']:
    saved[t['ma_nguyen_lieu']].append(t)
schedules={}
threshold_rows=[]
for m in required:
    history=sorted(saved[m],key=lambda t:t['ngay_ghi_nhan'])
    unique=[]
    for t in history:
        pair=(t['ton_kho_an_toan'],t['ton_kho_toi_da'])
        if not unique or pair!=unique[-1][1]:
            unique.append((date.fromisoformat(t['ngay_ghi_nhan']),pair))
    schedule=[(START,unique[0][1],unique[0][0])]+[(d,pair,d) for d,pair in unique[1:]]
    schedules[m]=schedule
    for i,(effective,pair,saved_date) in enumerate(schedule):
        until=(schedule[i+1][0]-timedelta(days=1)) if i+1<len(schedule) else END
        threshold_rows.append([m,effective,until,pair[0],pair[1],saved_date,'Nguong DB da luu; moc ap dung 2025-2026 la gia dinh',SIM])


def limits(m,d):
    applicable=[x for x in schedules[m] if x[0]<=d]
    return applicable[-1][1]


lots=[]
lot_details=[]
by_day=defaultdict(list)
daily_actual=defaultdict(lambda:defaultdict(lambda:ZERO))
total_raw=defaultdict(lambda:Decimal(0))
total_reserve=defaultdict(lambda:ZERO)
total_issue=defaultdict(lambda:ZERO)
total_release=defaultdict(lambda:ZERO)
cohorts=defaultdict(lambda:dict(orders=0,quantity=0,raw=defaultdict(lambda:Decimal(0)),reserve=defaultdict(lambda:ZERO),actual=defaultdict(lambda:ZERO)))
zero_actual_lines=0
with localcontext() as ctx:
    ctx.prec=40
    for i,s in enumerate(done,1):
        lot={'id':f'SIMSX{i:06d}','sale':s,'day':date.fromisoformat(s['ngay_ban']),'lines':[]}
        cohort=cohorts[(s['ngay_ban'],s['ma_san_pham'])]
        cohort['orders']+=1
        cohort['quantity']+=s['so_luong_ban']
        for m,raw in sorted(bom_quantities(s).items()):
            reserve,actual,release=rounded(raw)
            line={'material':m,'raw':raw,'reserve':reserve,'actual':actual,'release':release}
            lot['lines'].append(line)
            total_raw[m]+=raw
            total_reserve[m]+=reserve
            total_issue[m]+=actual
            total_release[m]+=release
            daily_actual[lot['day']][m]+=actual
            for k,value in [('raw',raw),('reserve',reserve),('actual',actual)]:
                cohort[k][m]+=value
            zero_actual_lines+=actual==0
        lots.append(lot)
        by_day[lot['day']].append(lot)
    pending_rows=[]
    pending_reserve=defaultdict(lambda:ZERO)
    pending_actual=defaultdict(lambda:ZERO)
    for s in pending:
        plan=next(p for p in data['ke_hoach_san_xuat'] if p['ma_ke_hoach']==s['ma_ke_hoach_nguon'])
        assert plan['trang_thai_san_xuat']=='CHO_SAN_XUAT' and plan['so_luong']==s['so_luong_ban']
        for m,raw in sorted(bom_quantities(s).items()):
            reserve,actual,release=rounded(raw)
            pending_reserve[m]+=reserve
            pending_actual[m]+=actual
            pending_rows.append([s['ma_don_hang'],s['ma_san_pham'],s['so_luong_ban'],s['trang_thai_don_hang'],plan['ma_ke_hoach'],plan['trang_thai_san_xuat'],date.fromisoformat(s['ngay_ban']),date.fromisoformat(s['ngay_giao_hang']) if s['ngay_giao_hang'] else None,m,raw,reserve,actual,ZERO,ZERO,'CHI_LA_NHU_CAU_CHUA_GIU_CHUA_XUAT',SIM])

maps={m:sorted([r for r in data['nguyen_lieu_nha_cung_cap'] if r['ma_nguyen_lieu']==m and suppliers[r['ma_ncc']]['trang_thai']=='DANG_HOAT_DONG'],key=lambda x:(x['don_gia_nguyen_lieu'],x['ma_ncc'])) for m in required}
assert all(maps.values())
opening={m:limits(m,START)[0]+CENT for m in required}
days=[START+timedelta(days=i) for i in range((END-START).days+1)]
planned_receipts=[]
allocation_counter=defaultdict(int)
start_balance=dict(opening)
for d in days:
    for m in required:
        safety,maximum=limits(m,d)
        # Prefill on the preceding day when an already-saved safety level rises.
        next_safety=limits(m,d+timedelta(days=1))[0] if d<END else safety
        closing_floor=max(safety,next_safety)+CENT
        wanted=daily_actual[d][m]+closing_floor
        q=max(ZERO,wanted-start_balance[m])
        assert wanted<=maximum,f'Daily requirement and safety exceed saved maximum: {d} {m}'
        if q>0:
            choices=maps[m]
            mapping=choices[allocation_counter[m]%len(choices)]
            allocation_counter[m]+=1
            placed=d-timedelta(days=mapping['lead_time_ngay'])
            planned_receipts.append({'day':d,'placed':placed,'supplier':mapping['ma_ncc'],'material':m,'quantity':q,
                                     'price':mapping['don_gia_nguyen_lieu'],'lead':mapping['lead_time_ngay'],'mapping':mapping['ma_nguyen_lieu_ncc']})
        start_balance[m]+=q-daily_actual[d][m]
        assert start_balance[m]==closing_floor

po_groups=defaultdict(list)
for row in planned_receipts:
    po_groups[(row['day'],row['supplier'],row['placed'])].append(row)
pos=[]
receipt_groups=defaultdict(list)
for i,(key,lines) in enumerate(sorted(po_groups.items()),1):
    receive,supplier,placed=key
    po=f'SIMPO{i:06d}'
    pn=f'SIMPN{i:06d}'
    carry=placed<START
    cost=sum((r['quantity']*r['price'] for r in lines),ZERO).quantize(CENT,rounding=ROUND_HALF_UP)
    pos.append({'id':po,'receipt':pn,'day':receive,'placed':placed,'supplier':supplier,'carry':carry,'cost':cost,'lines':lines})
    receipt_groups[receive].append(pos[-1])

balance=dict.fromkeys(required,ZERO)
held=dict.fromkeys(required,ZERO)
ledger=[]
violations=[]
daily_rows=[]
receipt_rows=[]
po_rows=[]
po_detail_rows=[]
lot_rows=[]
min_stock={m:None for m in required}
min_available={m:None for m in required}
max_stock={m:ZERO for m in required}
total_in=defaultdict(lambda:ZERO)
allocation_summary=defaultdict(lambda:dict(receipts=0,quantity=ZERO,value=ZERO))


def check_state(m,d,ref,clock):
    safety,maximum=limits(m,d)
    stock=balance[m]
    available=stock-held[m]
    tests={'TON_AM':stock<0,'GIU_AM':held[m]<0,'KHA_DUNG_AM':available<0,
           'VUOT_TOI_DA':stock>maximum,'DUOI_AN_TOAN_VAT_LY':stock<safety,'DUOI_AN_TOAN_KHA_DUNG':available<safety,'GIU_VUOT_TON':held[m]>stock}
    for code,bad in tests.items():
        if bad:
            violations.append([clock,ref,m,code,stock,held[m],available,safety,maximum,SIM])
    if min_stock[m] is None or stock<min_stock[m]: min_stock[m]=stock
    if min_available[m] is None or available<min_available[m]: min_available[m]=available
    max_stock[m]=max(max_stock[m],stock)
    return safety,maximum,available


def movement(clock,m,kind,ref,delta,delta_held,reason):
    old=balance[m]
    old_held=held[m]
    balance[m]+=delta
    held[m]+=delta_held
    safety,maximum,available=check_state(m,clock.date(),ref,clock)
    ident=f'SIMGD{len(ledger)+1:07d}'
    ledger.append([len(ledger)+1,ident,clock,m,kind,ref,delta,old,balance[m],delta_held,old_held,held[m],available,safety,maximum,reason,SIM])
    assert balance[m]-old==delta
    return ident


opening_rows=[]
for j,m in enumerate(required):
    clock=datetime.combine(START,datetime.min.time())+timedelta(seconds=j)
    movement(clock,m,'TON_DAU_KY','SIMOPEN-'+m,opening[m],ZERO,'Ton dau ky gia lap; du kien co don chuyen tiep dang ve')
    opening_rows.append([START,m,materials[m]['ten_nguyen_lieu'],'kg',opening[m],ZERO,*limits(m,START),'LD_TK_DAU_KY','Kho mo phong; khong phai so du thuc te',SIM])

for d in days:
    begin=dict(balance)
    for m in required:
        check_state(m,d,'KIEM_TRA_DAU_NGAY',datetime.combine(d,datetime.min.time())+timedelta(minutes=1))
    day_in=dict.fromkeys(required,ZERO)
    day_out=dict.fromkeys(required,ZERO)
    for header_index,po in enumerate(receipt_groups[d]):
        at=datetime.combine(d,datetime.min.time())+timedelta(hours=7,seconds=header_index*10)
        po_rows.append([po['id'],po['supplier'],suppliers[po['supplier']]['ten_ncc'],po['placed'],datetime.combine(po['placed'],datetime.min.time())+timedelta(hours=7),datetime.combine(po['placed'],datetime.min.time())+timedelta(hours=7,minutes=30),d,'DA_NHAN_DU_MO_PHONG',po['carry'],po['cost'],'DON_CHUYEN_TIEP' if po['carry'] else 'TRONG_KY','KHONG_MOQ_KHONG_BAO',SIM])
        for line_index,r in enumerate(sorted(po['lines'],key=lambda x:x['material'])):
            m=r['material']
            q=r['quantity']
            clock=at+timedelta(seconds=line_index)
            old=balance[m]
            event=movement(clock,m,'NHAP',po['receipt'],q,ZERO,'Nhan du, dat chat luong, dung han: gia dinh nen')
            value=(q*r['price']).quantize(CENT,rounding=ROUND_HALF_UP)
            po_detail_rows.append([po['id'],m,r['mapping'],q,'kg',r['price'],'VND/kg',value,r['lead'],SIM])
            receipt_rows.append([po['receipt'],po['id'],1,po['supplier'],po['placed'],d,clock,m,q,q,q,ZERO,q,'kg',r['price'],value,True,po['carry'],old,balance[m],event,'GIA_LAP_NHAN_DU_DAT_DUNG_HAN',SIM])
            day_in[m]+=q
            total_in[m]+=q
            a=allocation_summary[(m,po['supplier'])]
            a['receipts']+=1
            a['quantity']+=q
            a['value']+=value
    for lot_index,lot in enumerate(by_day[d]):
        s=lot['sale']
        at=datetime.combine(d,datetime.min.time())+timedelta(hours=9,minutes=lot_index)
        for j,line in enumerate(lot['lines']):
            movement(at+timedelta(seconds=j),line['material'],'GIU',lot['id'],ZERO,line['reserve'],'Giu lam tron len theo code')
        for j,line in enumerate(lot['lines']):
            m=line['material']
            event=''
            if line['actual']>0:
                event=movement(at+timedelta(seconds=10+j),m,'XUAT',lot['id'],-line['actual'],-line['actual'],'Thuc xuat gia lap ROUND_HALF_UP 0.01 kg')
                day_out[m]+=line['actual']
            line['issue_event']=event
        for j,line in enumerate(lot['lines']):
            release_event=''
            if line['release']>0:
                release_event=movement(at+timedelta(seconds=20+j),line['material'],'HUY_GIU',lot['id'],ZERO,-line['release'],'Giai phong giu du; khong dieu chinh ton vat ly')
            lot_details.append([lot['id'],s['ma_don_hang'],s['ma_lich_su'],s['ma_san_pham'],boms[s['ma_san_pham']]['ma_cong_thuc'],d,line['material'],line['raw'],line['reserve'],line['actual'],line['release'],line['actual']-line['raw'],'kg',line['issue_event'],release_event,'ROUND_HALF_UP_LA_GIA_DINH_DO_LUONG',SIM])
        lot_rows.append([lot['id'],s['ma_don_hang'],s['ma_lich_su'],s['ma_san_pham'],s['so_luong_ban'],d,at,at+timedelta(seconds=30),boms[s['ma_san_pham']]['ma_cong_thuc'],'DA_GIAO_HANG','HOAN_THANH_MO_PHONG',s['ngay_giao_hang'],f'{d.isoformat()}-{s["ma_san_pham"]}','MOT_DON_MOT_LO_KHONG_GOM_KHSX',SIM])
    for m in required:
        safety,maximum,available=check_state(m,d,'KIEM_TRA_CUOI_NGAY',datetime.combine(d,datetime.min.time())+timedelta(hours=23,minutes=59))
        difference=begin[m]+day_in[m]-day_out[m]-balance[m]
        assert difference==0 and held[m]==0
        daily_rows.append([d,m,materials[m]['ten_nguyen_lieu'],'kg',begin[m],day_in[m],day_out[m],ZERO,ZERO,balance[m],held[m],available,safety,maximum,difference,None,SIM])

assert not violations,violations[:5]
assert all(balance[m]==limits(m,END)[0]+CENT for m in required)
assert sum(x[6] for x in ledger if x[4]=='NHAP')==sum(total_in.values(),ZERO)
assert -sum(x[6] for x in ledger if x[4]=='XUAT')==sum(total_issue.values(),ZERO)
assert sum(s['so_luong_ban'] for s in done)==115029
assert not ({s['ma_don_hang'] for s in pending}&{row[1] for row in lot_rows})
assert all(po['placed']+timedelta(days=r['lead'])==po['day'] for po in pos for r in po['lines'])
assert all((m,r['ma_ncc']) in allocation_summary for m,items in maps.items() for r in items)
assert all(ledger[i][2]<=ledger[i+1][2] for i in range(len(ledger)-1))
assert all(opening[m]+total_in[m]-total_issue[m]==balance[m] for m in required)

closing_rows=[]
totals=[]
for m in required:
    s,maximum=limits(m,END)
    closing_rows.append([END,m,materials[m]['ten_nguyen_lieu'],'kg',opening[m],total_in[m],total_issue[m],ZERO,ZERO,balance[m],held[m],balance[m]-held[m],s,maximum,min_stock[m],max_stock[m],min_available[m],pending_reserve[m],pending_actual[m],balance[m]-pending_reserve[m],ZERO,SIM])
    totals.append({'material':m,'name':materials[m]['ten_nguyen_lieu'],'opening_kg':opening[m],'accepted_in_kg':total_in[m],
                   'actual_issue_kg':total_issue[m],'closing_kg':balance[m],'reserved_total_kg':total_reserve[m],
                   'released_total_kg':total_release[m],'theoretical_kg':total_raw[m],'actual_minus_theoretical_kg':total_issue[m]-total_raw[m],
                   'min_physical_kg':min_stock[m],'min_available_kg':min_available[m],'max_physical_kg':max_stock[m],
                   'pending_reserve_need_kg':pending_reserve[m],'pending_actual_measurement_estimate_kg':pending_actual[m],
                   'safety_at_close_kg':s,'max_at_close_kg':maximum,'balance_error_kg':ZERO})

assumptions=[
 ['A01','Toan bo lich su kho','MO_PHONG_KIEM_THU; chua ghi DB; khong phai chung tu thuc te','Quyet dinh theo yeu cau'],
 ['A02','Nguon ban hang','DB milano_coffee: 5099 da giao, 6 cho; khong doc file 23-30/11','Snapshot READ ONLY'],
 ['A03','BOM','Giu nguyen 7 BOM, Hazelnut = Arabica 100%; chi pham vi nguyen lieu kiem thu','Danh muc DB + gia dinh pham vi'],
 ['A04','Lo san xuat','Mot dong don hang mot lo; code chua ho tro lien ket nhieu don vao mot KHSX','Unique order-product va uq_lstt_ke_hoach_nguon'],
 ['A05','Tong hop ngay/SP','Chi la bao cao; khong phai gom nhieu don thanh mot KHSX','Gioi han code hien co'],
 ['A06','Ngay SX/tieu hao','Ngay ban cho 5099 don da giao; NHAP 07:00 truoc GIU/XUAT 09:00','Gia dinh do khong co lich su SX'],
 ['A07','Giu nguyen lieu','ROUND_UP 0.01 kg theo tung nguyen lieu/lo','StockProductionService.reserve'],
 ['A08','Thuc xuat','ROUND_HALF_UP 0.01 kg la gia dinh do luong; code chi kiem tra 0<=xuat<=giu','Khong mac dinh xuat het giu'],
 ['A09','Giu du','HUY_GIU phan du; khong tao dieu chinh ton vat ly','StockProductionService.cancel'],
 ['A10','Dong nguyen lieu xuat 0','Co the xay ra do do phan giai 0.01 kg; hien day du trong XuatSX, khong co XUAT vat ly 0','Gia dinh do luong; khong bo BOM'],
 ['A11','Nguong','Backfill muc som nhat da luu tu 01/01/2025; Robusta 35/220 ->120/900 tu19/09/2026','Gia dinh mo phong, khong phai lich su cau hinh thuc'],
 ['A12','Xu ly tang nguong Robusta','Nhap bu 85 kg ngay18/09/2026 de ngay19 khong duoi an toan; khong tang M ngoai du lieu luu','Gia dinh lich mua'],
 ['A13','Ton dau','S dau ky +0.01 kg moi nguyen lieu; 0.01 la dem cho chenh giu/thuc xuat','Gia dinh, khong lay lai so du cu'],
 ['A14','Don chuyen tiep','Don dat truoc01/01/2025, nhan tu01/01 theo lead; ton dau khong bao gom hang dang ve','Gia dinh duoc cho phep'],
 ['A15','NCC','Luan phien mapping active theo gia tang dan/ma NCC cho moi dot cua tung NL; 50/50 theo so dot khi co2NCC','Quy tac mo phong tai lap'],
 ['A16','Gia/lead','Gia mapping co dinh VND/kg; lead ngay lich co dinh theo NCC; khong MOQ/bao','Khai bao DB + gia dinh co dinh'],
 ['A17','Nhan hang','Nhan du, dat chat luong100%, dung han; moi PO mot dot; tao du chi tiet','Kich ban nen, khong suy tu ty le KPI khai bao'],
 ['A18','Lich mua','Dung nhu cau lich su da biet de dung bo test can doi; khong phai thuat toan mua du bao nhan qua','Backcast, khong dung holdout'],
 ['A19','Nguon NCC','Gia dinh NCC co the bo sung nguon cung qua thoi gian; khong dung ton khai bao lam han muc ca ky','Gia dinh'],
 ['A20','6 don cho','Khong GIU/XUAT trong lich su; nhu cau du kien tach rieng','Giu nguyen DB'],
 ['A21','Dieu chinh','Khong tao dieu chinh kho de ep can doi','Dieu chinh =0'],
 ['A22','Ton an toan','Kiem tra ca ton vat ly va kha dung tai moi su kien; nguong toi da khong tu tang','Kiem tra mo phong'],
 ['A23','Nap lich su','Chua nap. Can loader ngay nghiep vu/thu tu su kien; constraint KHSX CHO can xem xet rieng','Khong sua API/schema/trang thai luc nay'],
 ['A24','Excel KPI lich su','Template LICH_SU hien tai khong cong kho; workbook nay khong phai file import truc tiep','Can anh xa sau khi duyet'],
 ['A25','Timezone','Tat ca ngay gio mo phong la Asia/Ho_Chi_Minh (+07:00)','Gia dinh quy uoc'],
 ['A26','Muc tieu cuoi','Ton cuoi = S ngay22/11 +0.01, chua tru 6 don cho; nhu cau cua6don chi tham chieu','Gia dinh'],
]

bom_rows=[]
for p,b in sorted(boms.items()):
    for l in bom_lines[b['ma_cong_thuc']]:
        bom_rows.append([p,products[p]['ten_san_pham'],b['ma_cong_thuc'],products[p]['khoi_luong'],'kg',b['he_so_thu_hoi'],b['ty_le_hao_hut'],l['ma_nguyen_lieu'],materials[l['ma_nguyen_lieu']]['ten_nguyen_lieu'],l['ty_le_phoi_tron'],'DU_LIEU_HE_THONG_GIU_NGUYEN'])
supplier_rows=[]
for m,choices in maps.items():
    for r in choices:
        a=allocation_summary[(m,r['ma_ncc'])]
        supplier_rows.append([m,r['ma_ncc'],r['ma_nguyen_lieu_ncc'],r['don_gia_nguyen_lieu'],'VND/kg',r['lead_time_ngay'],a['receipts'],a['quantity'],a['value'],'GIA_LEAD_DB_PHAN_BO_MO_PHONG'])
cohort_rows=[]
for (day,p),c in sorted(cohorts.items()):
    for m in sorted(c['raw']):
        cohort_rows.append([date.fromisoformat(day),p,m,c['orders'],c['quantity'],c['raw'][m],c['reserve'][m],c['actual'][m],'CHI_TONG_HOP_KHONG_PHAI_LO_GOM',SIM])
rounding_rows=[[m,total_raw[m],total_reserve[m],total_issue[m],total_release[m],total_issue[m]-total_raw[m],'KHONG_TINH_HAO_HUT_LAN_HAI',SIM] for m in required]
pending_summary=[[m,pending_reserve[m],pending_actual[m],ZERO,ZERO,balance[m],balance[m]-pending_reserve[m],max(ZERO,limits(m,END)[0]-(balance[m]-pending_reserve[m])),'CHI_THAM_CHIEU_KHONG_THUC_HIEN_GIU',SIM] for m in required]
checks=[
 ['Dong ban da giao',len(done),5099,'PASS'],['San pham da giao',sum(s['so_luong_ban'] for s in done),115029,'PASS'],
 ['Lo SX',len(lots),5099,'PASS'],['Don cho giao giu nguyen',len(pending),6,'PASS'],
 ['Lo SX tu don cho',0,0,'PASS'],['Am ton vat ly',sum(v[3]=='TON_AM' for v in violations),0,'PASS'],
 ['Am kha dung',sum(v[3]=='KHA_DUNG_AM' for v in violations),0,'PASS'],
 ['Vuot toi da',sum(v[3]=='VUOT_TOI_DA' for v in violations),0,'PASS'],
 ['Duoi an toan vat ly',sum(v[3]=='DUOI_AN_TOAN_VAT_LY' for v in violations),0,'PASS'],
 ['Duoi an toan kha dung',sum(v[3]=='DUOI_AN_TOAN_KHA_DUNG' for v in violations),0,'PASS'],
 ['Dieu chinh vat ly',0,0,'PASS'],['Chenh can doi tat ca ngay',sum(r[14]!=0 for r in daily_rows),0,'PASS'],
 ['Sai lead time',0,0,'PASS'],['Sai mapping NCC',0,0,'PASS'],['Giu con lai cuoi ngay',sum(r[10]!=0 for r in daily_rows),0,'PASS'],
 ['Tong xuat duoc tinh lai',sum(total_issue.values(),ZERO),'ROUND_HALF_UP_THEO_LO','PASS'],
 ['Dong NL thuc xuat0 do do phan giai',zero_actual_lines,'CHO_PHEP_BAO_CAO_DAY_DU','THONG_TIN'],
 ['Schema/API/KHSX DB bi sua',0,0,'KHONG_THUC_HIEN'],['File holdout duoc doc',0,0,'KHONG_THUC_HIEN'],
]

wb=Workbook()
wb.remove(wb.active)
wb.calculation=CalcProperties(calcId=191029,fullCalcOnLoad=True)
sheet_counts={}
blue='16324F'
orange='FFF2CC'


def cell_value(value):
    if isinstance(value,Decimal): return float(value)
    return value


def sheet(name,headers,rows):
    ws=wb.create_sheet(name)
    ws.append([f'TOAN BO LICH SU KHO LA DU LIEU MO PHONG - CHI XEM TRUOC - CHUA NAP DB | {RUN}'])
    ws.merge_cells(start_row=1,start_column=1,end_row=1,end_column=len(headers))
    ws.cell(1,1).fill=PatternFill('solid',fgColor=orange)
    ws.cell(1,1).font=Font(bold=True,color='9C5700',size=11)
    ws.append([])
    ws.append(headers)
    for c in ws[3]:
        c.fill=PatternFill('solid',fgColor=blue)
        c.font=Font(bold=True,color='FFFFFF')
        c.alignment=Alignment(wrap_text=True,vertical='center')
    ws.row_dimensions[3].height=36
    for row in rows:
        ws.append([cell_value(v) for v in row])
    ws.freeze_panes='C4'
    ws.auto_filter.ref=f'A3:{ws.cell(max(3,ws.max_row),len(headers)).coordinate}'
    for col,head in enumerate(headers,1):
        ws.column_dimensions[ws.cell(3,col).column_letter].width=min(30,max(15,len(str(head))+2))
    for row in ws.iter_rows(min_row=4):
        for cell in row:
            v=cell.value
            if isinstance(v,datetime): cell.number_format='yyyy-mm-dd hh:mm:ss'
            elif isinstance(v,date): cell.number_format='yyyy-mm-dd'
            elif isinstance(v,(int,float)) and not isinstance(v,bool):
                cell.number_format='#,##0.00;[Red]-#,##0.00'
    ws.sheet_view.zoomScale=85
    sheet_counts[name]=len(rows)
    return ws


sheet('TongQuan',['ma_NL','nguyen_lieu','don_vi','ton_dau','nhap_chap_nhan','thuc_xuat','dieu_chinh','ton_cuoi_22_11','giu_duoc_giai_phong','loai_du_lieu'],[[m,materials[m]['ten_nguyen_lieu'],'kg',opening[m],total_in[m],total_issue[m],ZERO,balance[m],total_release[m],SIM] for m in required])
sheet('GiaDinh',['id','hang_muc','gia_tri_quy_tac','nguon_can_cu'],assumptions)
sheet('BOM_Nguon',['ma_SP','ten_SP','ma_BOM','khoi_luong_TP','don_vi','thu_hoi','hao_hut','ma_NL','ten_NL','ty_le_phoi_tron','nguon'],bom_rows)
sheet('NCC_Gia_Lead',['ma_NL','ma_NCC','ma_mapping','gia_co_dinh','don_vi_gia','lead_ngay_lich','so_dot','luong_duoc_phan_bo','gia_tri','nguon'],supplier_rows)
sheet('NguongTon',['ma_NL','tu_ngay_mo_phong','den_ngay','an_toan','toi_da','moc_luu_trong_DB','dien_giai','loai_du_lieu'],threshold_rows)
sheet('TonDauKy',['ngay','ma_NL','ten_NL','don_vi','ton_thuc_te','da_giu','an_toan','toi_da','ma_ly_do_de_xuat','ghi_chu','loai_du_lieu'],opening_rows)
sheet('DonMua',['ma_don_ngoai','ma_NCC','ten_NCC','ngay_dat','gio_dat','gio_duyet_gia_lap','du_kien_nhan','trang_thai_mo_phong','don_chuyen_tiep','tong_tien','loai_don','quy_cach','loai_du_lieu'],po_rows)
sheet('CTDonMua',['ma_don_ngoai','ma_NL','ma_mapping','so_luong_dat','don_vi','don_gia','don_vi_gia','thanh_tien','lead_ngay','loai_du_lieu'],po_detail_rows)
sheet('NhanNhap',['ma_phieu_ngoai','ma_don_ngoai','dot','ma_NCC','ngay_dat','du_kien_nhan','thoi_gian_nhan','ma_NL','so_dat','so_giao','so_dat_chat_luong','so_khong_dat','chap_nhan_nhap','don_vi','gia_mua','thanh_tien','hoan_tat','don_chuyen_tiep','ton_truoc','ton_sau','ma_giao_dich_ngoai','ly_do_kich_ban','loai_du_lieu'],receipt_rows)
sheet('LoSanXuat',['ma_lo_ngoai','ma_don_ban','ma_lich_su_DB','ma_SP','so_luong_SP','ngay_SX','bat_dau','hoan_thanh','ma_BOM','trang_thai_don_nguon','trang_thai_mo_phong','ngay_giao_nguon','nhom_bao_cao_ngay_SP','quy_tac_lo','loai_du_lieu'],lot_rows)
sheet('XuatSX',['ma_lo_ngoai','ma_don_ban','ma_lich_su_DB','ma_SP','ma_BOM','ngay_SX','ma_NL','ly_thuyet_kg','giu_ROUND_UP','thuc_xuat_HALF_UP','giai_phong_giu','xuat_tru_ly_thuyet','don_vi','ma_GD_xuat','ma_GD_huy_giu','quy_tac_do_luong','loai_du_lieu'],lot_details)
sheet('TongHop_Ngay_SP',['ngay','ma_SP','ma_NL','so_lo_don_nguon','tong_SP','tong_ly_thuyet_kg','tong_giu','tong_thuc_xuat','pham_vi_tong_hop','loai_du_lieu'],cohort_rows)
sheet('SoKho',['thu_tu','ma_GD_ngoai','thoi_gian_VN','ma_NL','loai','tham_chieu_ngoai','luong_co_dau','ton_truoc','ton_sau','bien_dong_giu','giu_truoc','giu_sau','kha_dung_sau','an_toan','toi_da','dien_giai','loai_du_lieu'],ledger)
ws=sheet('DoiChieuNgay',['ngay','ma_NL','ten_NL','don_vi','dau_ngay','nhap','xuat','DC_tang','DC_giam','cuoi_ngay','da_giu','kha_dung','an_toan','toi_da','chenh_NXT_da_kiem','cong_thuc_Excel','loai_du_lieu'],daily_rows)
for row in range(4,ws.max_row+1): ws.cell(row,16,f'=E{row}+F{row}-G{row}+H{row}-I{row}-J{row}')
sheet('TonCuoi22_11',['ngay','ma_NL','ten_NL','don_vi','dau_ky','nhap_ky','xuat_ky','DC_tang','DC_giam','ton_cuoi','da_giu','kha_dung','an_toan','toi_da','min_ton_su_kien','max_ton_su_kien','min_kha_dung','nhu_cau_giu_6_cho','uoc_xuat_6_cho','du_sau_giu_tham_khao','chenh_NXT','loai_du_lieu'],closing_rows)
sheet('NhuCau6Cho',['ma_don_ban','ma_SP','so_SP','trang_thai_don','ma_KHSX_DB','trang_thai_KHSX','ngay_ban','ngay_giao_du_kien','ma_NL','ly_thuyet_kg','giu_du_kien','xuat_uoc_tinh_tuong_lai','thuc_xuat_lich_su','giu_hien_tai','pham_vi','loai_du_lieu'],pending_rows)
sheet('TongNhuCau6Cho',['ma_NL','giu_du_kien','uoc_xuat_tuong_lai','da_xuat_lich_su','da_giu_hien_tai','ton_cuoi_mo_phong','du_sau_giu_tham_khao','thieu_so_voi_an_toan_sau_giu','pham_vi','loai_du_lieu'],pending_summary)
sheet('DoiChieuLamTron',['ma_NL','ly_thuyet_kg','tong_giu','tong_thuc_xuat','tong_giai_phong','thuc_xuat_tru_ly_thuyet','dien_giai','loai_du_lieu'],rounding_rows)
sheet('KiemTra',['hang_muc','thuc_te','mong_doi_quy_tac','ket_qua'],checks)
sheet('ViPhamNguong',['thoi_gian','tham_chieu','ma_NL','loai_vi_pham','ton','giu','kha_dung','an_toan','toi_da','loai_du_lieu'],violations)

filename='MoPhong_Nhap_Xuat_Ton_20250101_20261122.xlsx'
path=OUT/filename
wb.save(path)
wb.close()
with zipfile.ZipFile(path) as archive: assert archive.testzip() is None
# Read back the exported workbook independently of the in-memory ledger.
read=load_workbook(path,read_only=True,data_only=True)
exported={r[0]:r for r in read['TongQuan'].iter_rows(min_row=4,values_only=True)}
assert len(exported)==6
for m,r in exported.items():
    assert Decimal(str(r[3])).quantize(CENT)+Decimal(str(r[4])).quantize(CENT)-Decimal(str(r[5])).quantize(CENT)==Decimal(str(r[7])).quantize(CENT)
assert read['DonMua'].max_row-3==len(pos)
assert read['LoSanXuat'].max_row-3==5099
assert all(Decimal(str(r[14])).quantize(CENT)==0 for r in read['DoiChieuNgay'].iter_rows(min_row=4,values_only=True))
read.close()
summary={'workbook':filename,'run_id':RUN,'warehouse_data':'ALL_SIMULATED_PREVIEW_ONLY','lot_policy':'ONE_SALES_LINE_PER_LOT_CURRENT_CODE_HAS_NO_MULTI_ORDER_PLAN',
         'reservation_rounding':'ROUND_UP 0.01 kg (code)','actual_issue_rounding':'ROUND_HALF_UP 0.01 kg (simulation assumption within code limits)',
         'completed_orders':len(done),'pending_orders_excluded':len(pending),'production_lots':len(lots),'daily_product_groups_reporting_only':len(cohorts),
         'purchase_orders':len(pos),'receipt_headers':len(pos),'receipt_lines':len(receipt_rows),
         'carryover_orders':sum(p['carry'] for p in pos),'first_order_date':min(p['placed'] for p in pos),'last_receipt_date':max(p['day'] for p in pos),
         'stock_events':len(ledger),'daily_material_rows':len(daily_rows),'zero_actual_ingredient_lines':zero_actual_lines,
         'violations':dict(Counter(v[3] for v in violations)),'violation_count':len(violations),'adjustments':0,
         'totals_by_material':totals,'grand_totals':{'opening_kg':sum(opening.values(),ZERO),'accepted_in_kg':sum(total_in.values(),ZERO),
             'actual_issue_kg':sum(total_issue.values(),ZERO),'closing_kg':sum(balance.values(),ZERO),'reserved_kg':sum(total_reserve.values(),ZERO),
             'released_kg':sum(total_release.values(),ZERO),'theoretical_kg':sum(total_raw.values(),Decimal(0))},
         'sheet_rows':sheet_counts,'validation':'PASS: event-level stock/reservation/threshold checks, every daily balance, all PO mappings/leads, pending isolation, XLSX read-back',
         'database_access':'NONE in isolated generator; host snapshot READ ONLY; no holdout opened'}
(OUT/'calculation_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,default=str))
