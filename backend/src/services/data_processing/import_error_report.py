##D:\KLTN_final1\KLTN\backend\src\services\data_processing\import_error_report.py
from io import BytesIO
from collections import defaultdict
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.comments import Comment
from fastapi.responses import Response

MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

def excel_response(content: bytes, filename: str, status_code: int = 200):
    return Response(content=content, media_type=MIME, status_code=status_code,
                    headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store"})

def build_error_report(content: bytes, errors: list[dict]) -> bytes:
    try:
        wb = load_workbook(BytesIO(content))
        ws = wb["DonHang"] if "DonHang" in wb.sheetnames else wb.worksheets[0]
    except Exception:
        wb = Workbook()
        ws = wb.active
        ws.title = "Loi"
        ws.append(["dong", "cot", "loi"])
        for error in errors:
            ws.append([error.get("row", 1), error.get("column") or "", error["message"]])
        ws.column_dimensions["C"].width = 85
    else:
        headers = {c.value: c.column for c in ws[1] if isinstance(c.value, str)}
        error_col = headers.get("loi", ws.max_column + 1)
        ws.cell(1, error_col, "loi")
        ws.column_dimensions[ws.cell(1, error_col).column_letter].width = 80
        by_row = defaultdict(list)
        by_cell = defaultdict(list)
        for error in errors:
            row = max(1, int(error.get("row", 1)))
            col = error.get("column_index") or headers.get(error.get("column")) or 1
            message = str(error["message"])
            by_row[row].append(message)
            by_cell[(row, col)].append(message)
        for (row, col), messages in by_cell.items():
            cell = ws.cell(row, col)
            cell.fill = PatternFill("solid", fgColor="FFC7CE")
            cell.font = Font(color="9C0006", bold=True)
            cell.comment = Comment("\n".join(dict.fromkeys(messages)), "Milano")
        for row, messages in by_row.items():
            if row == 1:
                ws.cell(1, error_col).comment = Comment("\n".join(messages), "Milano")
                continue
            cell = ws.cell(row, error_col, "; ".join(dict.fromkeys(messages)))
            cell.fill = PatternFill("solid", fgColor="FFC7CE")
            cell.font = Font(color="9C0006", bold=True)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        # Do not return active formulas from an untrusted upload.
        for sheet in wb.worksheets:
            for cells in sheet.iter_rows():
                for cell in cells:
                    if cell.data_type == "f":
                        cell.data_type = "s"
    out = BytesIO()
    wb.save(out)
    wb.close()
    return out.getvalue()
