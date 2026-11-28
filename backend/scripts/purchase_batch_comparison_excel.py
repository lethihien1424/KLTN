"""Read completed clones and export a review workbook with real code KPI results."""
from collections import defaultdict
from datetime import date,timedelta
from decimal import Decimal,ROUND_HALF_UP
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
from sqlalchemy import create_engine,text
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.cell import WriteOnlyCell
from src.core.database import engine

OUT=Path('/proposal');D=lambda x:Decimal(str(x));Z=D(0)
source=json.loads((OUT/'source_snapshot.json').read_text(encoding='utf-8'))
inventory=json.loads((OUT/'source_inventory.json').read_text(encoding='utf-8'))
plan=json.loads((OUT/'selected_plan.json').read_text(encoding='utf-8'))
alternatives=json.loads((OUT/'alternatives.json').read_text())
reports={r['name']:json.loads((OUT/(r['name']+'_trial_result.json')).read_text(encoding='utf-8'))
    for r in alternatives if r['violation_count']==0}
assert all(r['passed'] for r in reports.values())
selected=reports[plan['name']]
assert selected['result']['plan_sha256']==plan['plan_sha256']
with create_engine(engine.url.set(database=selected['clone'])).connect() as c,c.begin():
    c.execute(text('SET TRANSACTION READ ONLY'));c.execute(text("SET LOCAL timezone='UTC'"))
    after={t:list(c.scalars(text(f'SELECT to_jsonb(t) FROM {t} t'))) for t in source}
(OUT/'selected_database_rows.json').write_text(json.dumps(after,ensure_ascii=False),encoding='utf-8')

def day(v):return date.fromisoformat(str(v)[:10])
materials={r['ma_nguyen_lieu']:r['ten_nguyen_lieu'] for r in source['nguyen_lieu']}
def material_stats(data):
    receipts={r['ma_phieu_nhan']:r for r in data['phieu_nhan_nguyen_lieu']}
    result=[]
    for m in sorted(plan['stats'][i]['material'] for i in range(6)):
        lines=[r for r in data['chi_tiet_phieu_nhan_nguyen_lieu'] if r['ma_nguyen_lieu']==m]
        days=sorted({day(receipts[r['ma_phieu_nhan']]['ngay_giao_thuc_te']) for r in lines})
        gaps=[(b-a).days for a,b in zip(days,days[1:])]
        moves=[r for r in data['giao_dich_ton_kho'] if r['ma_nguyen_lieu']==m]
        last=max((r for r in data['ton_kho_nguyen_lieu'] if r['ma_nguyen_lieu']==m),key=lambda r:r['ngay_ghi_nhan'])
        result.append({'material':m,'name':materials[m],'purchases':len(lines),'min_purchase':min(D(r['so_luong_nhap_kho']) for r in lines),
          'mean_gap':D(str(mean(gaps))).quantize(D('.01')) if gaps else None,'min_gap':min(gaps) if gaps else None,
          'max_gap':max(gaps) if gaps else None,'total_in':sum((D(r['so_luong_nhap_kho']) for r in lines),Z),
          'total_value':sum((D(r['so_luong_nhap_kho'])*D(r['don_gia_mua']) for r in lines),Z),
          'peak':max(D(r['ton_sau']) for r in moves),'closing':D(last['ton_kho_thuc_te']),
          'out':-sum((D(r['so_luong']) for r in moves if r['loai']=='XUAT'),Z),
          'opening':sum((D(r['so_luong']) for r in moves if r['loai']=='TON_DAU_KY'),Z)})
    return result
oldstats=material_stats(source);newstats=material_stats(after)
summary={'simulation':True,'recommended':plan['name'],'plan_sha256':plan['plan_sha256'],
    'old_orders':len(source['don_mua_nguyen_lieu']),'new_orders':len(after['don_mua_nguyen_lieu']),
    'old_receipts':len(source['phieu_nhan_nguyen_lieu']),'new_receipts':len(after['phieu_nhan_nguyen_lieu']),
    'old_lines':len(source['chi_tiet_phieu_nhan_nguyen_lieu']),'new_lines':len(after['chi_tiet_phieu_nhan_nguyen_lieu']),
    'old_min_purchase':min(r['min_purchase'] for r in oldstats),'new_min_purchase':min(r['min_purchase'] for r in newstats),
    'old_value':sum((r['total_value'] for r in oldstats),Z),'new_value':sum((r['total_value'] for r in newstats),Z),
    'old_closing':sum((r['closing'] for r in oldstats),Z),'new_closing':sum((r['closing'] for r in newstats),Z),
    'old_stats':oldstats,'new_stats':newstats,'old_kpis':selected['before']['kpis'],'new_kpis':selected['after']['kpis'],
    'old_carryover_orders':sum(day(r['ngay_dat_hang'])<date(2025,1,1) for r in source['don_mua_nguyen_lieu']),
    'new_carryover_orders':sum(day(r['ngay_dat_hang'])<date(2025,1,1) for r in after['don_mua_nguyen_lieu']),
    'live_replacement_performed':False}
(OUT/'comparison_summary.json').write_text(json.dumps(summary,default=str,ensure_ascii=False,indent=2),encoding='utf-8')

wb=Workbook(write_only=True)
def clean(v):
    if isinstance(v,Decimal):return float(v)
    if isinstance(v,(dict,list)):return json.dumps(v,ensure_ascii=False,default=str)
    if isinstance(v,str) and v.startswith(('=','+','-','@')):return "'"+v
    return v
def sheet(name,headers,rows):
    ws=wb.create_sheet(name);ws.freeze_panes='A2'
    cells=[]
    for h in headers:
        c=WriteOnlyCell(ws,value=h);c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor='25486A');cells.append(c)
    ws.append(cells)
    count=1
    for row in rows:ws.append([clean(x) for x in row]);count+=1
    ws.auto_filter.ref=f'A1:{__import__("openpyxl").utils.get_column_letter(len(headers))}{count}'
    return ws
sheet('HuongDan',['Mục','Nội dung'],[
 ['Trạng thái','PHƯƠNG ÁN MÔ PHỎNG; CHỈ ĐÃ THỬ TRÊN DB TẠM; CHƯA THAY DB THẬT'],
 ['Phương án đề xuất',plan['name']],['Mã kiểm tra kế hoạch',plan['plan_sha256']],
 ['Quy cách thử','Cà phê bội số 5 kg; bơ/bột sữa/muối bội số 1 kg. Tham số mô phỏng, không phải xác nhận MOQ của NCC.'],
 ['Chu kỳ','Rà soát chung 7 ngày; cà phê nhắm 7 ngày, phụ liệu nhắm 30 ngày; giới hạn theo ngưỡng kho hiện có.'],
 ['NCC','Luân phiên xác định theo từng đợt giữa mapping hiện có, không tạo NCC/giá/điểm mới.'],
 ['Gom đơn','Cùng NCC, cùng ngày nhận; ngày đặt lùi theo lead lớn nhất các nguyên liệu trong đơn.'],
 ['Thời gian','Lead time là ngày lịch theo logic hiện có; chưa mô phỏng lịch nghỉ riêng của NCC.'],
 ['Cuối kỳ','Kết thúc 22/11/2026, không mua cho holdout hoặc tự tiêu hao 6 KHSX chờ. Không ép tồn cuối cũ.'],
 ['Chất lượng','Nhận đủ, đúng hạn, đạt chất lượng; từ chối 0. Không thêm tình huống xấu để làm khác điểm.'],
 ['Phiếu xuất','Giữ nguyên ID phiếu/chi tiết, movement ID, lượng và ngày giờ xuất; chỉ cập nhật tồn trước/sau theo lịch nhập mới.'],
 ['KPI','Code supplier_scoring: 35% chất lượng + 30% đúng hạn + 20% giao đủ + 15% min(1,lead khai báo/lead thực tế trung bình); trung bình mapping; chuẩn hóa theo coverage.'],
 ['Giới hạn','Không tối ưu chi phí đặt hàng/vận chuyển/hạn dùng vì chưa có tham số; phương án 7 ngày ưu tiên giảm mức tồn so với 14/21 ngày.'],
 ['Hàng đang về','HangDangVeNgay là tái dựng cuối ngày từ ngày đặt/nhận, không phải snapshot vật lý. Cuối kỳ không còn hàng đang về.'],
 ['Dữ liệu ngoài bộ','Nhật ký hệ thống và mọi bảng bảo toàn không bị sửa; script từ chối nếu có giao dịch kho/đơn mua ngoài phạm vi chưa đối soát.']])
sheet('TongQuan',['Chỉ tiêu','Trước','Sau','Chênh lệch'],[
 ['Đơn mua',summary['old_orders'],summary['new_orders'],summary['new_orders']-summary['old_orders']],
 ['Phiếu nhận',summary['old_receipts'],summary['new_receipts'],summary['new_receipts']-summary['old_receipts']],
 ['Chi tiết nhận',summary['old_lines'],summary['new_lines'],summary['new_lines']-summary['old_lines']],
 ['Lượng mua nhỏ nhất kg',summary['old_min_purchase'],summary['new_min_purchase'],summary['new_min_purchase']-summary['old_min_purchase']],
 ['Giá trị mua VND',summary['old_value'],summary['new_value'],summary['new_value']-summary['old_value']],
 ['Tồn cuối kg',summary['old_closing'],summary['new_closing'],summary['new_closing']-summary['old_closing']],
 ['Đơn chuyển tiếp',summary['old_carryover_orders'],summary['new_carryover_orders'],None],
 ['Phiếu xuất lịch sử',5099,5099,0],['Chi tiết xuất',9654,9654,0],['Bán hàng',5105,5105,0],['KHSX chờ',6,6,0]])
sheet('NguyenLieu',['Mã','Tên','Số lần mua cũ','Mới','Mua nhỏ nhất cũ kg','Mới kg','Giãn cách TB cũ ngày','Mới ngày',
 'Giãn cách min mới','Max mới','Tổng nhập cũ kg','Mới kg','Tổng xuất giữ nguyên kg','Giá trị cũ VND','Mới VND','Tồn cao nhất cũ kg','Mới kg','Đầu kỳ kg','Cuối cũ kg','Cuối mới kg'],
 [[a['material'],a['name'],a['purchases'],b['purchases'],a['min_purchase'],b['min_purchase'],a['mean_gap'],b['mean_gap'],b['min_gap'],b['max_gap'],
   a['total_in'],b['total_in'],a['out'],a['total_value'],b['total_value'],a['peak'],b['peak'],a['opening'],a['closing'],b['closing']] for a,b in zip(oldstats,newstats)])
keys=['so_don','so_phieu','ty_le_giao_dung_han_thuc_te','ty_le_giao_du_thuc_te','ty_le_chat_luong_dat_thuc_te','thoi_gian_giao_tb_ngay','score','coverage']
sheet('NCC_KPI',['Mã NCC','Tên','Số đơn cũ','Mới','Số phiếu cũ','Mới','Đúng hạn cũ %','Mới %','Giao đủ cũ %','Mới %','Chất lượng cũ %','Mới %',
 'Lead TB cũ ngày','Mới ngày','Điểm cũ','Mới','Coverage cũ','Mới'],
 [[a['supplier'],a['name']]+[v for k in keys for v in [a[k],b[k]]] for a,b in zip(summary['old_kpis'],summary['new_kpis'])])
sheet('PhuongAn',['Tên','Mục tiêu cà phê ngày','Phụ liệu ngày','Quy cách cà phê kg','Phụ liệu kg','Đơn','Chi tiết','Tồn cuối kg','Giá trị VND','Vi phạm','Lần nhận giữa kỳ','DB thử','Kết quả'],
 [[r['name'],r['coffee_horizon'],r['minor_horizon'],r['coffee_pack'],r['minor_pack'],r['order_count'],r['line_count'],D(r['closing_total']),D(r['total_value']),
   r['violation_count'],r['interim_count'],reports.get(r['name'],{}).get('clone'), 'PASS DB tạm' if r['name'] in reports else 'LOẠI trước ghi DB'] for r in alternatives])
sheet('PhuongAn_NL',['Phương án','Mã NL','Số lần','Mua min kg','Giãn cách TB ngày','Tổng nhập kg','Giá trị VND','Tồn cao nhất kg','Cuối kg'],
 [[r['name'],s['material'],s['purchases'],D(s['minimum_purchase']),D(s['mean_gap_days']) if s['mean_gap_days'] else None,D(s['total_in']),D(s['value']),D(s['max_stock']),D(s['closing'])] for r in alternatives for s in r['stats']])
sheet('NhanGiuaKy',['Phương án','Ngày','NL','Lý do'],[[r['name'],x['day'],x['material'],x['reason']]
 for r in alternatives if r['violation_count']==0
 for x in json.loads((OUT/(r['name']+'.json')).read_text())['interim_receipts']])
sheet('KiemThu',['Phương án','Hạng mục','Kết quả'],[[name,key,value] for name,r in reports.items() for key,value in [
 ('Thay thế đầy đủ',r['passed']),('Số dòng ngày',r['result']['daily_rows']),('Giữ movement xuất',r['result']['issue_movements_preserved']),
 ('Chạy lại',r['repeat']),('Không đổi sau chạy lại',r['repeat_unchanged']),('Rollback thử','PASS' if r['rollback_test'] else 'Thử đại diện trên W7_L30'),
 ('Bảng bảo toàn',all(r['protected_tables'].values())),('Dashboard/đọc/xuất Excel',r['read_services_and_receipt_export_passed'])]])
guards=json.loads((OUT/'scope_guards_result.json').read_text())
sheet('BaoVePhamVi',['Kiểm thử','Kết quả'],[[k,v] for k,v in guards.items()])
sheet('KiemKeBang',['Bảng','Số dòng nguồn','Phân loại'],[[t,n,'Giữ nguyên ngoài phạm vi' if t not in ['don_mua_nguyen_lieu','chi_tiet_don_mua','purchase_excel_import',
 'phieu_nhan_nguyen_lieu','chi_tiet_phieu_nhan_nguyen_lieu','ton_kho_nguyen_lieu','giao_dich_ton_kho','nha_cung_cap'] else 'Đối soát/thay phần mô phỏng trên clone'] for t,n in inventory['counts'].items()])
sheet('LienKetFK',['Tên FK','Bảng con','Bảng cha','Ràng buộc'],[[r['conname'],r['child'],r['parent'],r['definition']] for r in inventory['foreign_keys']])

def table_sheet(name,data,table,columns):sheet(name,columns,[[r.get(k) for k in columns] for r in data[table]])
po_cols=['ma_don_mua','ma_ncc','ngay_dat_hang','ngay_du_kien_giao','ngay_giao_thuc_te','tong_tien','trang_thai']
line_cols=['ma_chi_tiet_don_mua','ma_don_mua','ma_nguyen_lieu','so_luong_mua','so_luong_thuc_nhan','don_gia_vnd_kg']
receipt_cols=['ma_phieu_nhap','ma_phieu_nhan','ma_don_mua','ma_ncc','ngay_dat_hang','ngay_du_kien_giao','ngay_giao_thuc_te','hoan_tat','nguon','ghi_chu']
receipt_line_cols=['id','ma_phieu_nhan','ma_chi_tiet_don_mua','ma_nguyen_lieu','so_luong_dat','so_luong_giao','so_luong_dat_chat_luong',
 'so_luong_khong_dat','so_luong_nhap_kho','don_gia_mua','thanh_tien','ma_giao_dich_kho']
move_cols=['id','ma_nguyen_lieu','ngay_kiem_ke','thoi_gian','loai','so_luong','ton_truoc','ton_sau','tham_chieu','ghi_chu']
for suffix,data in [('Cu',source),('Moi',after)]:
    for title,table,cols in [('DonMua','don_mua_nguyen_lieu',po_cols),('CTDonMua','chi_tiet_don_mua',line_cols),
        ('PhieuNhan','phieu_nhan_nguyen_lieu',receipt_cols),('CTNhan','chi_tiet_phieu_nhan_nguyen_lieu',receipt_line_cols),('SoKho','giao_dich_ton_kho',move_cols)]:
        table_sheet(title+'_'+suffix,data,table,cols)
table_sheet('AnhXa_Moi',after,'purchase_excel_import',['ma_tham_chieu','ma_don_mua','ghi_chu'])
oldout={r['id']:r for r in source['giao_dich_ton_kho'] if r['loai']=='XUAT'}
newout={r['id']:r for r in after['giao_dich_ton_kho'] if r['loai']=='XUAT'}
assert oldout.keys()==newout.keys()
sheet('Xuat_GiuNguyen',['Movement ID','Mã NL','Ngày','Tham chiếu phiếu','Lượng cũ','Lượng mới','Tồn trước cũ','Mới','Tồn sau cũ','Mới','Giữ ID/lượng/ngày'],
 [[i,a['ma_nguyen_lieu'],a['ngay_kiem_ke'],a['tham_chieu'],D(a['so_luong']),D(newout[i]['so_luong']),D(a['ton_truoc']),D(newout[i]['ton_truoc']),
    D(a['ton_sau']),D(newout[i]['ton_sau']),a['so_luong']==newout[i]['so_luong'] and a['thoi_gian']==newout[i]['thoi_gian']] for i,a in oldout.items()])

def flow(data):
    ins=defaultdict(lambda:Z);outs=defaultdict(lambda:Z)
    for r in data['giao_dich_ton_kho']:
        key=(day(r['ngay_kiem_ke']),r['ma_nguyen_lieu'])
        if r['loai']=='NHAP':ins[key]+=D(r['so_luong'])
        if r['loai']=='XUAT':outs[key]-=D(r['so_luong'])
    return ins,outs
oi,oo=flow(source);ni,no=flow(after)
snap={(day(r['ngay_ghi_nhan']),r['ma_nguyen_lieu']):r for r in after['ton_kho_nguyen_lieu']}
oldsnap={(day(r['ngay_ghi_nhan']),r['ma_nguyen_lieu']):r for r in source['ton_kho_nguyen_lieu']}
daily_rows=[]
for r in plan['daily']:
    d=day(r['day']);m=r['material'];key=(d,m);b=snap[key];a=oldsnap[key]
    oldclose=D(a['ton_kho_thuc_te']);newclose=D(b['ton_kho_thuc_te'])
    difference=newclose-D(r['closing']);assert difference==0 and oo[key]==no[key]
    daily_rows.append([d,m,oldclose-oi[key]+oo[key],oi[key],oo[key],oldclose,D(r['opening']),ni[key],no[key],newclose,D(r['safety']),D(r['maximum']),difference])
sheet('DoiChieuNgay',['Ngày','NL','Đầu cũ','Nhập cũ','Xuất cũ','Cuối cũ','Đầu mới','Nhập mới','Xuất mới','Cuối mới','An toàn','Tối đa','Lệch DB mới-kế hoạch'],daily_rows)

def in_transit(data):
    result=defaultdict(lambda:Z);orders={r['ma_don_mua']:r for r in data['don_mua_nguyen_lieu']}
    for line in data['chi_tiet_don_mua']:
        o=orders[line['ma_don_mua']];start=max(day(o['ngay_dat_hang']),date(2025,1,1));end=day(o['ngay_giao_thuc_te'])
        while start<end:
            result[(start,line['ma_nguyen_lieu'])]+=D(line['so_luong_mua']);start+=timedelta(days=1)
    return result
ot=in_transit(source);nt=in_transit(after)
sheet('HangDangVeNgay',['Ngày','NL','Đang về cũ kg','Đang về mới kg'],[[r[0],r[1],ot[(r[0],r[1])],nt[(r[0],r[1])]] for r in daily_rows])
monthly=[]
for label,data in [('Cu',source),('Moi',after)]:
    headers={r['ma_phieu_nhan']:r for r in data['phieu_nhan_nguyen_lieu']};groups=defaultdict(list)
    for r in data['chi_tiet_phieu_nhan_nguyen_lieu']:groups[(headers[r['ma_phieu_nhan']]['ngay_giao_thuc_te'][:7],r['ma_nguyen_lieu'])].append(r)
    for (month,m),lines in sorted(groups.items()):monthly.append([label,month,m,len(lines),sum((D(r['so_luong_nhap_kho']) for r in lines),Z),
        sum((D(r['so_luong_nhap_kho'])*D(r['don_gia_mua']) for r in lines),Z)])
sheet('TanSuatThang',['Bộ','Tháng nhận','NL','Số lần','Kg','VND'],monthly)
stress=json.loads((OUT/'STRESS_PACK_250_10.json').read_text())
sheet('KhongDat',['Phương án','Ngày','NL','Vi phạm','Chi tiết'],[[stress['name'],r['day'],r['material'],r['code'],r] for r in stress['violations']])
sheet('Dashboard',['Chỉ tiêu','Trước','Sau'],[[k,selected['before'][k],selected['after'][k]] for k in ['overview','purchase_stats','inventory_stats','supplier_dashboard','consumption_2025','consumption_2026']])
path=OUT/'SoSanh_MuaNhap_MoPhong_TruocSau.xlsx';wb.save(path)
read=load_workbook(path,read_only=True,data_only=True)
assert sum(1 for _ in read['DoiChieuNgay'].iter_rows(min_row=2))==4146
assert all(r[-1]==0 for r in read['DoiChieuNgay'].iter_rows(min_row=2,values_only=True))
assert sum(1 for _ in read['Xuat_GiuNguyen'].iter_rows(min_row=2))==9654
assert all(r[-1] is True for r in read['Xuat_GiuNguyen'].iter_rows(min_row=2,values_only=True))
read.close()
proof={'passed':True,'workbook':str(path),'sha256':sha256(path.read_bytes()).hexdigest(),'daily_rows_read_back':4146,'outgoing_rows_read_back':9654,
    'all_daily_differences_zero':True,'all_outgoing_ids_quantities_times_preserved':True,'simulation':True,'live_replacement_performed':False}
(OUT/'excel_verification.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
print(json.dumps(proof))
