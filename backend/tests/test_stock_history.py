"""Run with unittest; all reads/writes use a fresh SQLite in-memory database."""
import os
import sys
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal as D
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'backend'))
# Set before importing application modules. Never use the configured database.
os.environ.update(DATABASE_URL='sqlite:///:memory:', DB_PASSWORD='test', JWT_SECRET_KEY='test',
                  SMTP_HOST='test', SMTP_USERNAME='test', SMTP_PASSWORD='test', SMTP_FROM_EMAIL='test@example.com')

from sqlalchemy import CheckConstraint, MetaData, create_engine, event, text
from sqlalchemy.orm import Session
from src.core.database import Base
from src.models import NguyenLieu, SanPham, User, TonKhoNguyenLieu, KeHoachSanXuat
from src.models.rbac_model import Role
from src.models.stock_movement_model import StockMovement, StockReservation
from src.services.stock_detail_service import stock_detail, reservation_history
from src.services.stock_production_service import StockProductionService, ReserveRequest, IssueRequest
from src.services.production_plan_service import ProductionPlanService
from src.repositories.nhu_cau_nguyen_lieu_repository import NhuCauNguyenLieuRepository


class StockHistoryTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite:///:memory:')
        @event.listens_for(self.engine, 'connect')
        def functions(connection, _):
            connection.create_function('to_regclass', 1, lambda name: name)
        metadata = MetaData()
        for table in Base.metadata.tables.values():
            table.to_metadata(metadata)
        # SQLite stores NUMERIC as floats; round only this test schema's
        # equality check to the same 2 decimal places as PostgreSQL NUMERIC.
        for constraint in metadata.tables['giao_dich_ton_kho'].constraints:
            if isinstance(constraint, CheckConstraint) and str(constraint.sqltext) == 'so_luong = ton_sau - ton_truoc':
                constraint.sqltext = text('round(so_luong, 2) = round(ton_sau - ton_truoc, 2)')
        tables = [metadata.tables[name] for name in (
            'nguyen_lieu', 'san_pham', 'roles', 'users', 'ton_kho_nguyen_lieu', 'ke_hoach_san_xuat',
            'giao_dich_ton_kho', 'giu_nguyen_lieu_san_xuat', 'phieu_xuat_nguyen_lieu',
            'note_provenance', 'don_mua_nguyen_lieu', 'chi_tiet_don_mua', 'nha_cung_cap')]
        metadata.create_all(self.engine, tables=tables)
        self.db = Session(self.engine, expire_on_commit=False)
        self.db.info['audit_actor'] = {'ma_nguoi_dung': 'tester'}
        for ddl in (
            'CREATE TABLE phieu_xuat_lich_su (id TEXT, ma_lo TEXT, ma_lich_su TEXT)',
            'CREATE TABLE chi_tiet_phieu_xuat_lich_su (ma_phieu_xuat TEXT, ma_nguyen_lieu TEXT, ma_giao_dich_kho TEXT)',
            'CREATE TABLE lich_su_tieu_thu (ma_lich_su TEXT, ma_don_hang TEXT)',
        ):
            self.db.execute(text(ddl))
        self.db.add_all([
            NguyenLieu(ma_nguyen_lieu='ARA', ten_nguyen_lieu='Arabica', don_vi_do_luong='kg'),
            SanPham(ma_san_pham='SP', ten_san_pham='Coffee', khoi_luong=D('1'), trang_thai='DANG_KINH_DOANH'),
            Role(ma_vai_tro='TEST', ten_vai_tro='Test role'),
            User(ma_nguoi_dung='tester', mat_khau='test', ho_ten='Người kiểm thử', vai_tro='TEST'),
            KeHoachSanXuat(ma_ke_hoach='KHSX0033', ma_san_pham='SP', ma_don_hang='SALE',
                          ngay_ban=date(2026, 11, 1), so_luong=100),
            TonKhoNguyenLieu(ma_nguyen_lieu='ARA', ngay_ghi_nhan=date(2026, 11, 1),
                            ton_kho_thuc_te=D('666.49'), so_luong_book=D('36.48'),
                            ton_kho_toi_da=0, trang_thai='DANG_SU_DUNG'),
            StockReservation(ma_ke_hoach='KHSX0033', ma_nguyen_lieu='ARA', ma_cong_thuc='BOM',
                             so_luong_ke_hoach=100, so_luong_can=D('53.34'),
                             so_luong_giu=D('36.48'), so_luong_xuat=0, da_huy='N'),
        ])
        self.db.commit()
        self.incoming = patch.object(NhuCauNguyenLieuRepository, 'incoming_quantities', return_value={})
        self.incoming.start()

    def tearDown(self):
        self.incoming.stop()
        self.db.close()
        self.engine.dispose()

    def movement(self, ident, kind='XUAT', reference=None, actor='tester', quantity='-10'):
        row = StockMovement(id=ident, ma_nguyen_lieu='ARA', thoi_gian=datetime(2026, 11, 1, tzinfo=timezone.utc),
                            ngay_kiem_ke=date(2026, 11, 1), loai=kind, so_luong=D(quantity),
                            ton_truoc=D('666.49') - D(quantity), ton_sau=D('666.49'),
                            giu_truoc=0, giu_sau=0, tham_chieu=reference, nguoi_thuc_hien=actor,
                            ly_do='Test', ghi_chu=None)
        self.db.add(row)
        return row

    def test_reserve_issue_and_cancel_preserve_accounting(self):
        service = StockProductionService()
        requirements = [{'ma_nguyen_lieu': 'ARA', 'ma_cong_thuc': 'BOM', 'so_luong_can': D('53.34')}]
        with patch.object(ProductionPlanService, 'requirements', return_value=requirements), \
             patch.object(ProductionPlanService, 'describe', return_value={'chi_tiet': []}):
            service.reserve(self.db, 'KHSX0033', ReserveRequest(chi_tiet=[{'ma_nguyen_lieu': 'ARA', 'so_luong': '16.86'}]))
        detail = stock_detail(self.db, 'ARA')
        self.assertEqual(detail['giu_theo_ke_hoach'][0]['so_luong_giu'], D('53.34'))
        self.assertEqual(detail['ton_kho']['ton_kho_thuc_te'], D('666.49'))
        self.assertEqual(detail['ton_kho']['ton_kho_kha_dung'], D('613.15'))
        self.assertEqual([r for r in detail['giao_dich'] if r['loai'] in ('NHAP', 'XUAT')], [])
        holds = reservation_history(self.db, 'KHSX0033')
        self.assertEqual(holds[0]['giu_sau'] - holds[0]['giu_truoc'], D('16.86'))
        service.issue(self.db, 'KHSX0033', IssueRequest(request_id='isolated-issue-0001', chi_tiet=[{'ma_nguyen_lieu': 'ARA', 'so_luong': '10'}]))
        detail = stock_detail(self.db, 'ARA')
        issue = next(r for r in detail['giao_dich'] if r['loai'] == 'XUAT')
        self.assertEqual((issue['so_luong'], issue['ton_truoc'], issue['ton_sau']), (D('-10'), D('666.49'), D('656.49')))
        self.assertEqual((issue['ma_lien_quan'], issue['ten_nguoi_thuc_hien']), ('KHSX0033', 'Người kiểm thử'))
        self.assertEqual(detail['ton_kho']['so_luong_book'], D('43.34'))
        service.cancel(self.db, 'KHSX0033')
        self.assertEqual({r['loai'] for r in reservation_history(self.db, 'KHSX0033')}, {'GIU', 'HUY_GIU'})
        self.assertEqual(stock_detail(self.db, 'ARA')['ton_kho']['ton_kho_thuc_te'], D('656.49'))

    def test_historical_codes_are_linked_to_exact_material_movement(self):
        self.movement('historic-ara', reference='internal-header-id')
        self.db.add(NguyenLieu(ma_nguyen_lieu='ROB', ten_nguyen_lieu='Robusta', don_vi_do_luong='kg'))
        other_material = self.movement('historic-rob', reference='internal-header-id')
        other_material.ma_nguyen_lieu = 'ROB'
        self.db.execute(text("INSERT INTO phieu_xuat_lich_su VALUES ('internal-header-id','SIMSX004178','sale-history')"))
        self.db.execute(text("INSERT INTO lich_su_tieu_thu VALUES ('sale-history','MP50000004178')"))
        self.db.execute(text("INSERT INTO chi_tiet_phieu_xuat_lich_su VALUES ('internal-header-id','ARA','historic-ara'), ('internal-header-id','ROB','historic-rob')"))
        self.db.commit()
        rows = stock_detail(self.db, 'ARA')['giao_dich']
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row['id'], row['ma_lien_quan'], row['ma_don_ban_lien_quan']),
                         ('historic-ara', 'SIMSX004178', 'MP50000004178'))

    def test_missing_codes_and_actor_do_not_hide_legacy_movement(self):
        self.movement('legacy', reference='a' * 32, actor='missing-user')
        self.db.commit()
        row = stock_detail(self.db, 'ARA')['giao_dich'][0]
        self.assertIsNone(row['ma_lien_quan'])
        self.assertIsNone(row['ten_nguoi_thuc_hien'])

    def test_before_historical_schema_is_installed(self):
        self.db.connection().connection.driver_connection.create_function('to_regclass', 1, lambda name: None)
        self.movement('legacy-no-schema', reference='a' * 32)
        self.db.commit()
        row = stock_detail(self.db, 'ARA')['giao_dich'][0]
        self.assertEqual(row['id'], 'legacy-no-schema')
        self.assertIsNone(row['ma_lien_quan'])

    def test_purchase_code_and_initial_balance(self):
        # Build just the fields required by the existing order/material query.
        from src.models.don_mua_nguyen_lieu import DonMuaNguyenLieu
        from src.models.chi_tiet_don_mua import ChiTietDonMua
        from src.models.nha_cung_cap_model import NhaCungCap
        self.db.add(NhaCungCap(ma_ncc='NCC', ten_ncc='Supplier'))
        self.db.add(DonMuaNguyenLieu(ma_don_mua='DM2766', ma_ncc='NCC', nguoi_tao='tester', ngay_dat_hang=date(2026, 11, 1),
                                   ngay_du_kien_giao=date(2026, 11, 2), trang_thai='DA_NHAN_HANG'))
        self.db.add(ChiTietDonMua(ma_chi_tiet_don_mua='LINE', ma_don_mua='DM2766', ma_nguyen_lieu='ARA',
                                so_luong_mua=D('4.81'), so_luong_thuc_nhan=D('4.81'), don_gia_vnd_kg=100))
        self.movement('receipt', 'NHAP', 'DM2766', quantity='4.81')
        self.movement('opening', 'TON_DAU_KY', 'ARA/2026-11-01', quantity='666.49')
        self.db.commit()
        rows = {r['id']: r for r in stock_detail(self.db, 'ARA')['giao_dich']}
        self.assertEqual((rows['receipt']['ma_lien_quan'], rows['receipt']['so_luong'], rows['receipt']['ton_sau']),
                         ('DM2766', D('4.81'), D('666.49')))
        self.assertEqual(rows['opening']['loai'], 'TON_DAU_KY')
        self.assertIsNone(rows['opening']['ma_lien_quan'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
