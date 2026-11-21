###D:\KLTN_511\KLTN\backend\src\controllers\dashboard_tieu_thu_controller.py
from src.services.dashboard_tieu_thu_service import DashboardTieuThuService

class DashboardTieuThuController:
    consumption = staticmethod(DashboardTieuThuService.consumption)
    weeks = staticmethod(DashboardTieuThuService.weeks)
    catalog = staticmethod(DashboardTieuThuService.catalog)
