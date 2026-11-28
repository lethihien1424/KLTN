"""Independent replay of the exported simulation XLSX; no DB access."""
from collections import defaultdict
from datetime import date,datetime,timedelta
from decimal import Decimal,ROUND_UP,ROUND_HALF_UP
import json
from pathlib import Path
from types import SimpleNamespace

from openpyxl import load_workbook
from src.services.quy_doi_bom_service import QuyDoiBomService

P=Path('/preview')
source=json.loads((P/'source_snapshot.json').read_text(encoding='utf-8'),parse_float=Decimal)
summary=json.loads((P/'summary.json').read_text(encoding='utf-8'))
wb=load_workbook(P/Path(summary['workbook'].replace('\\','/')).name,read_only=True,data_only=True)
Z=Decimal('0.00')
C=Decimal('0.01')


def num(v): return Decimal(str(v)).quantize(C)
def day(v): return v.date() if isinstance(v,datetime) else v
def rows(name): return wb[name].iter_rows(min_row=4,values_only=True)


def source_limits(m,d):
    history=sorted([r for r in source['saved_thresholds'] if r['ma_nguyen_lieu']==m],key=lambda r:r['ngay_ghi_nhan'])
    applicable=[r for r in history if date.fromisoformat(r['ngay_ghi_nhan'])<=d]
    chosen=applicable[-1] if applicable else history[0]
    return chosen['ton_kho_an_toan'],chosen['ton_kho_toi_da']


stock=defaultdict(lambda:Z)
held=defaultdict(lambda:Z)
opening=defaultdict(lambda:Z)
inbound=defaultdict(lambda:Z)
issued=defaultdict(lambda:Z)
daily_in=defaultdict(lambda:Z)
daily_out=defaultdict(lambda:Z)
event_ids=set()
last_time=None
events=0
event_totals=defaultdict(lambda:Z)
for r in rows('SoKho'):
    seq,ident,clock,m,kind,ref,delta,before,after,dh,h_before,h_after,available,safe,maximum=r[:15]
    assert seq==events+1 and ident not in event_ids
    assert last_time is None or clock>=last_time
    assert num(before)==stock[m] and num(h_before)==held[m]
    stock[m]+=num(delta)
    held[m]+=num(dh)
    assert stock[m]==num(after) and held[m]==num(h_after)
    assert num(available)==stock[m]-held[m]
    assert (num(safe),num(maximum))==source_limits(m,day(clock))
    assert Z<=held[m]<=stock[m]<=num(maximum)
    assert stock[m]>=num(safe) and stock[m]-held[m]>=num(safe)
    assert kind in ['TON_DAU_KY','NHAP','GIU','XUAT','HUY_GIU']
    if kind=='TON_DAU_KY':
        assert num(before)==0 and num(delta)>0
        opening[m]+=num(delta)
    elif kind=='NHAP':
        assert num(delta)>0 and num(dh)==0
        inbound[m]+=num(delta)
        daily_in[(day(clock),m)]+=num(delta)
    elif kind=='XUAT':
        assert num(delta)<0 and num(dh)==num(delta)
        issued[m]-=num(delta)
        daily_out[(day(clock),m)]-=num(delta)
    elif kind=='GIU':
        assert num(delta)==0 and num(dh)>0
    elif kind=='HUY_GIU':
        assert num(delta)==0 and num(dh)<0
    event_totals[(ref,m,kind)]+=num(delta) if kind in ['NHAP','XUAT'] else num(dh)
    event_ids.add(ident)
    last_time=clock
    events+=1
assert events==summary['stock_events']

po={r[0]:r for r in rows('DonMua')}
assert len(po)==summary['purchase_orders']
assert sum(bool(r[8]) for r in po.values())==26
mapping={r['ma_nguyen_lieu_ncc']:r for r in source['nguyen_lieu_nha_cung_cap']}
active_ncc={r['ma_ncc'] for r in source['nha_cung_cap'] if r['trang_thai']=='DANG_HOAT_DONG'}
order_lines={}
header_cost=defaultdict(lambda:Z)
for r in rows('CTDonMua'):
    ident,m,map_id,quantity,unit,price,price_unit,value,lead=r[:9]
    row=mapping[map_id]
    assert (ident,m) not in order_lines
    assert po[ident][1]==row['ma_ncc'] and m==row['ma_nguyen_lieu']
    assert row['ma_ncc'] in active_ncc
    assert num(price)==row['don_gia_nguyen_lieu'] and lead==row['lead_time_ngay']
    assert day(po[ident][3])+timedelta(days=lead)==day(po[ident][6])
    assert bool(po[ident][8])==(day(po[ident][3])<date(2025,1,1))
    assert unit=='kg' and num(quantity)>0
    assert (num(quantity)*num(price)).quantize(C)==num(value)
    header_cost[ident]+=num(value)
    order_lines[(ident,m)]=r
assert all(header_cost[p]==num(r[9]) for p,r in po.items())
received=set()
receipt_headers=set()
allocation_count=defaultdict(int)
for r in rows('NhanNhap'):
    pn,order,dot,ncc,placed,due,clock,m,ordered,delivered,good,bad,accepted,unit,price,value,closed,carry,old,new,event=r[:21]
    assert (order,m) not in received
    choices=sorted([x for x in mapping.values() if x['ma_nguyen_lieu']==m and x['ma_ncc'] in active_ncc],key=lambda x:(x['don_gia_nguyen_lieu'],x['ma_ncc']))
    assert ncc==choices[allocation_count[m]%len(choices)]['ma_ncc']
    allocation_count[m]+=1
    line=order_lines[(order,m)]
    assert ncc==po[order][1] and day(placed)==day(po[order][3]) and day(due)==day(po[order][6])
    assert date(2025,1,1)<=day(clock)<=date(2026,11,22)
    assert num(ordered)==num(delivered)==num(good)==num(accepted)==num(line[3])
    assert num(bad)==0 and closed and unit=='kg' and dot==1
    assert num(price)==num(line[5]) and num(value)==num(line[7])
    assert event in event_ids and num(new)-num(old)==num(accepted)
    assert event_totals[(pn,m,'NHAP')]==num(accepted)
    received.add((order,m))
    receipt_headers.add(pn)
assert received==set(order_lines) and len(receipt_headers)==len(po)

sale={(r['ma_don_hang'],r['ma_san_pham']):r for r in source['lich_su_tieu_thu']}
products={r['ma_san_pham']:SimpleNamespace(**r) for r in source['san_pham']}
boms={r['ma_san_pham']:r for r in source['cong_thuc'] if r['trang_thai']=='DANG_SU_DUNG'}
lots={}
lot_quantities={}
done_keys=set()
for r in rows('LoSanXuat'):
    ident,order,sale_id,p,q,d,start,end,bom,status=r[:10]
    assert ident not in lots and (order,p) not in done_keys
    s=sale[(order,p)]
    assert s['trang_thai_don_hang']==status=='DA_GIAO_HANG'
    assert s['ma_lich_su']==sale_id and s['so_luong_ban']==q
    assert day(d)==date.fromisoformat(s['ngay_ban']) and day(start)==day(d)==day(end)
    b=boms[p]
    lines=[SimpleNamespace(**line) for line in source['chi_tiet_cong_thuc'] if line['ma_cong_thuc']==bom]
    assert bom==b['ma_cong_thuc']
    lot_quantities[ident]=QuyDoiBomService.calculate({p:Decimal(q)},[SimpleNamespace(**b)],lines,products)
    lots[ident]=r
    done_keys.add((order,p))
assert len(lots)==5099 and done_keys=={k for k,r in sale.items() if r['trang_thai_don_hang']=='DA_GIAO_HANG'}
detail_keys=set()
issue_from_lots=defaultdict(lambda:Z)
reserve_from_lots=defaultdict(lambda:Z)
release_from_lots=defaultdict(lambda:Z)
for r in rows('XuatSX'):
    lot,order,sale_id,p,bom,d,m,theory,reserve,actual,release,error,unit,issue_id,release_id=r[:15]
    assert (lot,m) not in detail_keys and lot in lots
    raw=lot_quantities[lot][m]
    assert abs(Decimal(str(theory))-raw)<Decimal('0.00000001')
    assert num(reserve)==raw.quantize(C,rounding=ROUND_UP)
    assert num(actual)==raw.quantize(C,rounding=ROUND_HALF_UP)
    assert num(release)==num(reserve)-num(actual)
    assert event_totals[(lot,m,'GIU')]==num(reserve)
    assert -event_totals[(lot,m,'XUAT')]==num(actual)
    assert -event_totals[(lot,m,'HUY_GIU')]==num(release)
    assert issue_id in event_ids if num(actual)>0 else not issue_id
    assert release_id in event_ids if num(release)>0 else not release_id
    issue_from_lots[m]+=num(actual)
    reserve_from_lots[m]+=num(reserve)
    release_from_lots[m]+=num(release)
    detail_keys.add((lot,m))
assert detail_keys=={(lot,m) for lot,q in lot_quantities.items() for m in q}
assert dict(issue_from_lots)==dict(issued)
current=dict(opening)
seen_daily=set()
for r in rows('DoiChieuNgay'):
    d,m,_,unit,begin,inc,out,up,down,end,h,a,safe,maximum,diff=r[:15]
    d=day(d)
    assert (d,m) not in seen_daily
    assert num(begin)==current[m] and num(inc)==daily_in[(d,m)] and num(out)==daily_out[(d,m)]
    assert num(up)==num(down)==num(diff)==0 and num(h)==0
    current[m]+=num(inc)-num(out)
    assert current[m]==num(end)==num(a)
    assert num(safe)<=current[m]<=num(maximum)
    seen_daily.add((d,m))
assert len(seen_daily)==4146 and current==dict(stock)
for r in rows('TongQuan'):
    m,_,unit,o,inc,out,adjust,end,released=r[:9]
    assert (num(o),num(inc),num(out),num(end))==(opening[m],inbound[m],issued[m],stock[m])
    assert num(o)+num(inc)-num(out)+num(adjust)==num(end)
    assert num(released)==release_from_lots[m]
assert all(v==0 for v in held.values())
pending_orders=set()
for r in rows('NhuCau6Cho'):
    assert r[3]=='CHO_GIAO_HANG' and r[5]=='CHO_SAN_XUAT' and num(r[12])==num(r[13])==0
    assert sale[(r[0],r[1])]['trang_thai_don_hang']=='CHO_GIAO_HANG'
    pending_orders.add(r[0])
assert len(pending_orders)==6
assert wb['ViPhamNguong'].max_row==3
wb.close()
print(json.dumps({'status':'PASS','independent_xlsx_replay':True,'stock_events_checked':events,'production_lots_checked':len(lots),
                  'receipt_lines_checked':len(received),'purchase_headers_checked':len(po),'carryover_orders':26,
                  'daily_balances_checked':len(seen_daily),'pending_orders_excluded':len(pending_orders),
                  'stock_threshold_violations':0,'actual_issue_total_kg':str(sum(issued.values(),Z)),
                  'checks':['event continuity and thresholds','threshold schedule matches saved source without maximum inflation','all source order fields and complete BOM lines','reservation ceiling versus actual measurement rounding','PO supplier/price/lead and receipt joins','alternating active supplier allocation','daily and end balances','pending isolation']},ensure_ascii=False))
