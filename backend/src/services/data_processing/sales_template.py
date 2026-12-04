###D:\KLTN_final1\KLTN\backend\src\services\data_processing\sales_template.py
SALES_SHEET_NAME = "DonHang"
SALES_IMPORT_COLUMNS = [
    "ma_don_hang", "ma_san_pham", "ngay_ban", "ngay_giao_hang",
    "so_luong", "don_gia", "trang_thai_don_hang",
]
SALES_REQUIRED_COLUMNS = set(SALES_IMPORT_COLUMNS) - {"ngay_giao_hang"}
SALES_OPTIONAL_COLUMNS = {"ngay_giao_hang"}
SALES_ORDER_STATUSES = {"CHO_GIAO_HANG", "DA_GIAO_HANG"}


from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter


def build_sales_workbook(rows=()) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = SALES_SHEET_NAME
    ws.append(SALES_IMPORT_COLUMNS)
    for row in rows:
        ws.append([row.get(c) for c in SALES_IMPORT_COLUMNS])
        for col in (1, 2, 7):
            ws.cell(ws.max_row, col).data_type = "s"
        for col in (3, 4):
            ws.cell(ws.max_row, col).number_format = "dd/mm/yyyy"
        ws.cell(ws.max_row, 6).number_format = "#,##0.00"
    for i in range(1, 8):
        dim = ws.column_dimensions[get_column_letter(i)]
        dim.width = 28
        dim.number_format = {1: "@", 2: "@", 3: "dd/mm/yyyy", 4: "dd/mm/yyyy", 5: "0", 6: "#,##0.00", 7: "@"}[i]
        cell = ws.cell(1, i)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2563EB")
        cell.alignment = Alignment(horizontal="center")
    # Preformat input rows so Excel preserves codes such as 001.
    if ws.max_row == 1:
        for r in range(2, 1002):
            for col in (1, 2, 3, 4, 5, 6, 7):
                ws.cell(r, col).number_format = ws.column_dimensions[get_column_letter(col)].number_format
    status = DataValidation(type="list", formula1='"CHO_GIAO_HANG,DA_GIAO_HANG"', allow_blank=False)
    status.showErrorMessage = True
    status.error = "Chọn trạng thái trong danh sách."
    ws.add_data_validation(status)
    status.add("G2:G1048576")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:G{max(1, ws.max_row)}"
    out = BytesIO()
    wb.save(out)
    wb.close()
    return out.getvalue()


def export_sales_workbook(db, search=None, trang_thai=None, tu_ngay=None, den_ngay=None) -> bytes:
    from fastapi import HTTPException
    from src.repositories.danh_sach_ban_hang_repository import DanhSachBanHangRepository
    if tu_ngay and den_ngay and tu_ngay > den_ngay:
        raise HTTPException(422, "Từ ngày không được sau đến ngày.")
    rows, total = DanhSachBanHangRepository.get_list(db, search, trang_thai, 1, 1048575, tu_ngay, den_ngay)
    if total > 1048575 or len(rows) != total:
        raise HTTPException(422, "Dữ liệu quá lớn hoặc đã thay đổi. Vui lòng lọc lại trước khi xuất.")
    return build_sales_workbook(rows)
