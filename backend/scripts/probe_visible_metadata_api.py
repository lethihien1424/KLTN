"""Exercise real application routes against current data in READ ONLY sessions.

No lifespan/startup, import, account creation or writer endpoint is executed.
The token is process-local and is never included in the report.
"""
import json
import re
from io import BytesIO
from urllib.parse import quote
from openpyxl import load_workbook
from asgi_client import ASGIClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from src.core.database import engine, get_db
from src.core.security import create_access_token
from src.main import app

PATTERN = re.compile(r'\bMO_PHONG\b|\bPURCHASE_BATCH_V\d+\b|\bSHA256\s*[=:]|\bTHESIS_SIM_', re.I)
PREFIXES = ('/api/don-mua-nguyen-lieu', '/api/giao-nguyen-lieu', '/api/de-xuat-nhap-hang',
    '/api/ton-kho-nguyen-lieu', '/api/nhu-cau-nguyen-lieu', '/api/goi-y-nha-cung-cap', '/api/dashboard',
    '/api/nha-cung-cap', '/api/nguyen-lieu', '/api/cong-thuc', '/api/san-pham', '/api/ly-do',
    '/api/lich-su-du-bao', '/api/du-bao', '/api/danh-gia', '/api/du-lieu-ban-hang', '/api/nhat-ky', '/api/audit')


def readonly_db():
    with Session(engine) as db:
        db.execute(text('SET TRANSACTION READ ONLY'))
        yield db
        db.rollback()


def leaks(value, path='$'):
    result = []
    if isinstance(value, str) and PATTERN.search(value):
        result.append(path)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            result.extend(leaks(item, f'{path}[{index}]'))
    elif isinstance(value, dict):
        for key, item in value.items():
            result.extend(leaks(item, f'{path}.{key}'))
    return result


def run():
    with engine.connect() as db:
        db.execute(text('SET TRANSACTION READ ONLY'))
        user = db.execute(text("SELECT ma_nguoi_dung,vai_tro FROM users WHERE trang_thai='HOAT_DONG' AND (lower(ma_nguoi_dung)='admin' OR vai_tro='ADMIN') ORDER BY ma_nguoi_dung LIMIT 1")).one()
        samples = {}
        for name, table, column in [('material','nguyen_lieu','ma_nguyen_lieu'), ('supplier','nha_cung_cap','ma_ncc'),
            ('product','san_pham','ma_san_pham'), ('bom','cong_thuc','ma_cong_thuc'), ('proposal','de_xuat_nhap_hang','ma_de_xuat'),
            ('forecast','lich_su_du_bao','ma_lich_su_du_bao'), ('mapping','nguyen_lieu_nha_cung_cap','ma_nguyen_lieu_ncc')]:
            samples[name] = db.scalar(text(f'SELECT {column} FROM {table} ORDER BY {column} DESC LIMIT 1'))
        samples['order'] = db.scalar(text("SELECT ma_don_mua FROM purchase_excel_import WHERE ghi_chu LIKE 'MO_PHONG%' ORDER BY ma_don_mua LIMIT 1"))
        samples['receipt'] = db.scalar(text("SELECT ma_phieu_nhap FROM phieu_nhan_nguyen_lieu WHERE ghi_chu LIKE 'MO_PHONG%' ORDER BY ma_phieu_nhap LIMIT 1"))
        mapping = db.execute(text('SELECT ma_nguyen_lieu_ncc,ma_nguyen_lieu FROM nguyen_lieu_nha_cung_cap ORDER BY ma_nguyen_lieu_ncc LIMIT 1')).one()
        samples['mapping'], samples['suggestion_material'] = mapping
        samples['stock_date'] = str(db.scalar(text('SELECT max(ngay_ghi_nhan) FROM ton_kho_nguyen_lieu WHERE ma_nguyen_lieu=:material'), {'material':samples['material']}))
        expected = dict(db.execute(text('SELECT ma_don_mua,tong_tien FROM don_mua_nguyen_lieu WHERE ma_don_mua=:code'), {'code':samples['order']}).mappings().one())
    token = create_access_token(user.ma_nguoi_dung, user.vai_tro)
    app.dependency_overrides[get_db] = readonly_db
    client = ASGIClient(app)
    client.headers['Authorization'] = 'Bearer ' + token
    report = {'read_only': True, 'routes': [], 'skipped': [], 'leaks': [], 'exports': [], 'samples': samples}
    seen = set()
    for route_path, operations in app.openapi()['paths'].items():
        if 'get' not in operations or not route_path.startswith(PREFIXES):
            continue
        path = route_path
        sample = None
        for prefix, key in [('/api/ton-kho-nguyen-lieu','material'), ('/api/nguyen-lieu-nha-cung-cap','mapping'),
            ('/api/nguyen-lieu','material'), ('/api/nha-cung-cap','supplier'), ('/api/san-pham','product'),
            ('/api/cong-thuc','bom'), ('/api/de-xuat-nhap-hang','proposal'), ('/api/don-mua-nguyen-lieu','order'),
            ('/api/giao-nguyen-lieu','receipt'), ('/api/nhu-cau-nguyen-lieu','forecast'), ('/api/lich-su-du-bao','forecast')]:
            if path.startswith(prefix):
                sample = samples[key]; break
        if '{' in path:
            known = {'ma_nguyen_lieu':samples['material'], 'ma_san_pham':samples['product'], 'ma_cong_thuc':samples['bom'],
                'ma_ncc':samples['supplier'], 'ma_lich_su_du_bao':samples['forecast'], 'ma_lich_su':samples['forecast'],
                'mapping_id':samples['mapping'], 'ma_nguyen_lieu_ncc':samples['mapping'], 'ngay_ghi_nhan':samples['stock_date'],
                'entity':'don-mua-nguyen-lieu', 'code':samples['order'] if '/nhat-ky' in path else sample}
            if any(not known.get(name, sample) for name in re.findall(r'\{([^}]+)\}', path)):
                report['skipped'].append({'path':path,'reason':'Needs a specific record/parameter'}); continue
            path = re.sub(r'\{([^}]+)\}', lambda match: quote(str(known.get(match.group(1), sample))), path)
        required = [param['name'] for param in operations['get'].get('parameters', []) if param.get('in') == 'query' and param.get('required')]
        params = {'year':2026, 'month':11} if path.startswith('/api/dashboard') else {}
        for key in required:
            if key in ('ma_nguyen_lieu','ma_lich_su_du_bao','ma_ncc'):
                params[key] = samples['suggestion_material'] if key == 'ma_nguyen_lieu' and '/goi-y-' in path else samples[{'ma_nguyen_lieu':'material','ma_lich_su_du_bao':'forecast','ma_ncc':'supplier'}[key]]
            elif key in ('so_luong_can_mua','so_luong'):
                params[key] = '1'
            elif key == 'chuc_nang':
                params[key] = 'DIEU_CHINH_TON_KHO'
            elif key in ('tu_ngay','den_ngay'):
                params[key] = '2026-11-02' if key == 'tu_ngay' else '2026-11-27'
            else:
                report['skipped'].append({'path':path,'reason':f'Requires {key}'}); break
        else:
            if path in seen: continue
            seen.add(path)
            response = client.get(path, params=params)
            entry = {'path':path, 'status':response.status_code}
            if 'spreadsheetml' in response.headers.get('content-type','') and response.status_code == 200:
                book = load_workbook(BytesIO(response.content), read_only=True, data_only=False)
                found = []
                cells = 0
                for sheet in book:
                    for row in sheet:
                        for cell in row:
                            cells += 1
                            if isinstance(cell.value,str) and PATTERN.search(cell.value): found.append(f'{sheet.title}!{cell.coordinate}')
                report['exports'].append({**entry, 'cells':cells, 'leaks':found})
                book.close()
            elif response.headers.get('content-type','').startswith('application/json'):
                payload = response.json()
                found = leaks(payload)
                entry['leaks'] = found
                if found: report['leaks'].append(entry)
                if path == '/api/don-mua-nguyen-lieu/' + str(samples['order']) and response.status_code == 200:
                    assert str(payload['ma_don_mua']) == expected['ma_don_mua']
                    assert float(payload['tong_tien']) == float(expected['tong_tien'])
                    assert payload['ghi_chu'] is None and payload['du_lieu_mo_phong'] is True
                    entry['verified_order'] = {key: payload.get(key) for key in ('ma_don_mua','ghi_chu','du_lieu_mo_phong','ma_tham_chieu','nguon')}
                if path.endswith('/phieu/' + str(samples['receipt'])) and response.status_code == 200:
                    entry['verified_receipt'] = {key: payload.get(key) for key in ('ma_phieu_nhap','ghi_chu','du_lieu_mo_phong','tham_chieu_nguon','nguon')}
            report['routes'].append(entry)
    report['errors'] = [item for item in report['routes'] if item['status'] >= 500]
    report['passed'] = bool(report['routes']) and not report['errors'] and not report['leaks'] and all(not item['leaks'] for item in report['exports'])
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    run()
