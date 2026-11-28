"""Offline deterministic alternatives from verified consumption, never regenerate sales/BOM."""
from collections import defaultdict
from datetime import date,datetime,timedelta
from decimal import Decimal,ROUND_CEILING,ROUND_FLOOR
from hashlib import sha256
import json
from pathlib import Path

OUT=Path('/proposal'); SOURCE=json.loads((OUT/'source_snapshot.json').read_text(encoding='utf-8'))
D=lambda x:Decimal(str(x))
Z=D(0); C=D('.01'); START=date(2025,1,1);END=date(2026,11,22)
DAYS=[START+timedelta(days=i) for i in range((END-START).days+1)]
MATS=[f'NL000{i}' for i in range(1,7)]
def day(x):return date.fromisoformat(str(x)[:10])
def dump(path,data):path.write_text(json.dumps(data,default=str,ensure_ascii=False,indent=2),encoding='utf-8')

stocks={(day(r['ngay_ghi_nhan']),r['ma_nguyen_lieu']):r for r in SOURCE['ton_kho_nguyen_lieu']}
opening={r['ma_nguyen_lieu']:D(r['so_luong']) for r in SOURCE['giao_dich_ton_kho'] if r['loai']=='TON_DAU_KY'}
issues=sorted([r for r in SOURCE['giao_dich_ton_kho'] if r['loai']=='XUAT'],key=lambda r:(r['thoi_gian'],r['id']))
assert len(issues)==9654 and len(stocks)==4146
demand=defaultdict(lambda:Z)
for r in issues:demand[(day(r['ngay_kiem_ke']),r['ma_nguyen_lieu'])]-=D(r['so_luong'])
suppliers={r['ma_ncc']:r for r in SOURCE['nha_cung_cap']}
maps={m:sorted([r for r in SOURCE['nguyen_lieu_nha_cung_cap'] if r['ma_nguyen_lieu']==m and
    suppliers[r['ma_ncc']]['trang_thai']=='DANG_HOAT_DONG'],key=lambda r:(r['don_gia_nguyen_lieu'],r['ma_ncc'])) for m in MATS}

def floor(m,i):
    return max(D(stocks[(DAYS[i],m)]['ton_kho_an_toan']),D(stocks[(DAYS[min(i+1,len(DAYS)-1)],m)]['ton_kho_an_toan']))+C

def plan(name,coffee_horizon,minor_horizon,coffee_pack=5,minor_pack=1):
    balances=dict(opening);counter=defaultdict(int);lines=[];violations=[];exceptions=[]
    for i,d in enumerate(DAYS):
        for m in MATS:
            pack=D(coffee_pack if m in MATS[:3] else minor_pack)
            horizon=coffee_horizon if m in MATS[:3] else minor_horizon
            # Common weekly reviews consolidate suppliers. Capacity-driven
            # interim receipts are explicitly allowed and counted.
            review_end=min(i+(7 if i%7==0 else 1),len(DAYS))
            running=Z;trigger=Z
            for j in range(i,review_end):
                running+=demand[(DAYS[j],m)];trigger=max(trigger,running+floor(m,j)-balances[m])
            if trigger<=0:continue
            running=Z;needed=Z
            for j in range(i,min(i+horizon,len(DAYS))):
                running+=demand[(DAYS[j],m)];needed=max(needed,running+floor(m,j)-balances[m])
            # The largest safe receipt respects every later maximum, including
            # a threshold decrease. No saved maximum is raised.
            running=Z;headroom=None
            for j in range(i,len(DAYS)):
                cap=D(stocks[(DAYS[j],m)]['ton_kho_toi_da'])+running-balances[m]
                headroom=cap if headroom is None else min(headroom,cap)
                running+=demand[(DAYS[j],m)]
            cap=(headroom/pack).to_integral_value(rounding=ROUND_FLOOR)*pack
            q=min((needed/pack).to_integral_value(rounding=ROUND_CEILING)*pack,cap)
            today=max(Z,demand[(d,m)]+floor(m,i)-balances[m])
            if q<=0 or q<today:
                violations.append({'day':d,'material':m,'code':'PACK_CAPACITY_INFEASIBLE','required_today':today,'pack':pack,'headroom':headroom})
                continue
            if i%7!=0:exceptions.append({'day':d,'material':m,'reason':'INTERIM_RECEIPT_FOR_CAPACITY_OR_THRESHOLD'})
            mapping=maps[m][counter[m]%len(maps[m])];counter[m]+=1
            lines.append({'day':str(d),'material':m,'quantity':str(q),'pack':str(pack),
                'supplier':mapping['ma_ncc'],'mapping':mapping['ma_nguyen_lieu_ncc'],
                'lead':mapping['lead_time_ngay'],'price':str(D(mapping['don_gia_nguyen_lieu']))})
            balances[m]+=q
        for m in MATS:
            maximum=D(stocks[(d,m)]['ton_kho_toi_da']);safe=D(stocks[(d,m)]['ton_kho_an_toan'])
            if balances[m]>maximum:violations.append({'day':d,'material':m,'code':'ABOVE_MAXIMUM','quantity':balances[m],'maximum':maximum})
            balances[m]-=demand[(d,m)]
            if balances[m]<safe:violations.append({'day':d,'material':m,'code':'BELOW_SAFETY','quantity':balances[m],'safety':safe})
            if balances[m]<0:violations.append({'day':d,'material':m,'code':'NEGATIVE','quantity':balances[m]})
    grouped=defaultdict(list)
    for line in lines:grouped[(line['day'],line['supplier'])].append(line)
    orders=[]
    for i,((d,ncc),items) in enumerate(sorted(grouped.items()),1):
        # One common placement date at max lead time, not an artificially late
        # delivery for a line with a shorter supplier lead time.
        lead=max(r['lead'] for r in items)
        orders.append({'external_id':f'B2PO{i:06d}','receipt_id':f'B2PN{i:06d}','day':d,'supplier':ncc,
            'placed':str(day(d)-timedelta(days=lead)),'lead':lead,'lines':sorted(items,key=lambda r:r['material'])})
    # Independent event replay using the exact immutable outgoing event order.
    by_day=defaultdict(list)
    for r in issues:by_day[day(r['ngay_kiem_ke'])].append(r)
    receipts=defaultdict(list)
    for order in orders:receipts[day(order['day'])].append(order)
    balance=dict(opening);peaks=dict(opening);daily=[];mins=dict(opening)
    for d in DAYS:
        begin=dict(balance);inbound=defaultdict(lambda:Z);outbound=defaultdict(lambda:Z)
        for order in receipts[d]:
            for line in order['lines']:
                m=line['material'];q=D(line['quantity']);balance[m]+=q;inbound[m]+=q;peaks[m]=max(peaks[m],balance[m])
                if balance[m]>D(stocks[(d,m)]['ton_kho_toi_da']):violations.append({'day':d,'material':m,'code':'EVENT_ABOVE_MAXIMUM'})
        for event in by_day[d]:
            m=event['ma_nguyen_lieu'];balance[m]+=D(event['so_luong']);outbound[m]-=D(event['so_luong']);mins[m]=min(mins[m],balance[m])
            if balance[m]<D(stocks[(d,m)]['ton_kho_an_toan']):violations.append({'day':d,'material':m,'code':'EVENT_BELOW_SAFETY'})
        for m in MATS:daily.append({'day':str(d),'material':m,'opening':str(begin[m]),'in':str(inbound[m]),'out':str(outbound[m]),
            'closing':str(balance[m]),'safety':str(stocks[(d,m)]['ton_kho_an_toan']),'maximum':str(stocks[(d,m)]['ton_kho_toi_da'])})
    stats=[]
    for m in MATS:
        ml=[r for r in lines if r['material']==m];dates=sorted(day(r['day']) for r in ml)
        gaps=[(b-a).days for a,b in zip(dates,dates[1:])]
        stats.append({'material':m,'purchases':len(ml),'minimum_purchase':str(min((D(r['quantity']) for r in ml),default=Z)),
            'total_in':str(sum((D(r['quantity']) for r in ml),Z)),'value':str(sum((D(r['quantity'])*D(r['price']) for r in ml),Z)),
            'mean_gap_days':str(D(sum(gaps))/len(gaps)) if gaps else None,'max_stock':str(peaks[m]),'min_stock':str(mins[m]),'closing':str(balance[m])})
    return {'name':name,'simulation':True,'coffee_horizon':coffee_horizon,'minor_horizon':minor_horizon,
        'coffee_pack':coffee_pack,'minor_pack':minor_pack,'supplier_policy':'DETERMINISTIC_ALTERNATION_BY_BATCH_EXISTING_MAPPINGS',
        'receipt_policy':'FULL_ON_TIME_GOOD_ONLY','consolidation':'SAME_SUPPLIER_AND_RECEIPT_DAY_PLACED_AT_MAX_LINE_LEAD',
        'orders':orders,'daily':daily,'stats':stats,'violations':violations,'interim_receipts':exceptions,
        'order_count':len(orders),'receipt_count':len(orders),'line_count':len(lines),'closing_total':str(sum(balance.values(),Z)),
        'total_value':str(sum((D(r['quantity'])*D(r['price']) for r in lines),Z))}

alternatives=[]
for settings in [('W7_L30',7,30),('W14_L45',14,45),('W21_L60',21,60),('STRESS_PACK_250_10',7,30,250,10)]:
    result=plan(*settings);dump(OUT/(result['name']+'.json'),result)
    alternatives.append({k:result[k] for k in ['name','coffee_horizon','minor_horizon','coffee_pack','minor_pack','order_count',
        'line_count','closing_total','total_value','stats']}|{'violation_count':len(result['violations']),'interim_count':len(result['interim_receipts'])})
    print(json.dumps({k:alternatives[-1][k] for k in ['name','order_count','closing_total','violation_count']},ensure_ascii=False))
valid=[a for a in alternatives if a['violation_count']==0]
assert valid,'No feasible packing plan'
# Balanced review: prefer the shortest coffee coverage that eliminates tiny
# orders; longer candidates remain explicit alternatives for user review.
chosen=next(a for a in valid if a['name']=='W7_L30')
selected=json.loads((OUT/(chosen['name']+'.json')).read_text(encoding='utf-8'))
canonical=json.dumps(selected,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
selected['plan_sha256']=sha256(canonical).hexdigest()
dump(OUT/'selected_plan.json',selected);dump(OUT/'alternatives.json',alternatives)
