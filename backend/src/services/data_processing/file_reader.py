# ##D:\KLTN\KLTN\backend\src\services\data_processing\file_reader.py

# from io import BytesIO
# from pathlib import Path

# import pandas as pd
# from fastapi import HTTPException, UploadFile
# from openpyxl import load_workbook


# MAX_FILE_SIZE = 10 * 1024 * 1024

# ALLOWED_EXTENSIONS = {
#     ".xlsx",
#     ".csv",
# }


# async def read_upload_file(
#     file: UploadFile,
#     *,
#     allowed_extensions: set[str] | None = None,
# ) -> tuple[pd.DataFrame, list[str]]:

#     filename = (file.filename or "").strip()
#     extension = Path(filename).suffix.lower()

#     extensions = (
#         ALLOWED_EXTENSIONS
#         if allowed_extensions is None
#         else allowed_extensions
#     )

#     # Kiểm tra định dạng file.
#     if extension not in extensions:
#         raise HTTPException(
#             status_code=400,
#             detail=(
#                 "Chỉ cho phép upload file "
#                 + ", ".join(sorted(extensions))
#                 + "."
#             ),
#         )

#     # Giới hạn dung lượng đọc.
#     content = await file.read(MAX_FILE_SIZE + 1)

#     if not content:
#         raise HTTPException(
#             status_code=400,
#             detail="File không có dữ liệu.",
#         )

#     if len(content) > MAX_FILE_SIZE:
#         raise HTTPException(
#             status_code=400,
#             detail="Dung lượng file tối đa là 10 MB.",
#         )

#     try:
#         if extension == ".xlsx":
#             dataframe, sheet_names = read_excel(content)

#         elif extension == ".csv":
#             dataframe = read_csv(content)
#             sheet_names = []

#         else:
#             raise HTTPException(
#                 status_code=400,
#                 detail="Định dạng file không được hỗ trợ.",
#             )

#     except HTTPException:
#         raise

#     except Exception as exc:
#         raise HTTPException(
#             status_code=400,
#             detail="Không thể đọc nội dung file.",
#         ) from exc

#     if dataframe.empty:
#         raise HTTPException(
#             status_code=400,
#             detail="File không có dòng dữ liệu.",
#         )

#     return dataframe, sheet_names


# # =====================================================
# # ĐỌC FILE EXCEL
# # =====================================================

# def read_excel(
#     content: bytes,
# ) -> tuple[pd.DataFrame, list[str]]:

#     workbook = load_workbook(
#         BytesIO(content),
#         read_only=True,
#         data_only=False,
#     )

#     try:
#         sheet_names = workbook.sheetnames

#         if not sheet_names:
#             raise HTTPException(
#                 status_code=400,
#                 detail="File Excel không có sheet dữ liệu.",
#             )

#         sheet = workbook[sheet_names[0]]
#         iterator = sheet.iter_rows()

#         header = next(iterator, ())

#         headers = [
#             cell.value
#             for cell in header
#         ]

#         # Loại bỏ các cột trống ở cuối tiêu đề.
#         while headers and headers[-1] is None:
#             headers.pop()

#         if not headers:
#             raise HTTPException(
#                 status_code=400,
#                 detail="File không có tiêu đề cột.",
#             )

#         width = len(headers)
#         rows = []
#         row_numbers = []

#         for number, cells in enumerate(iterator, start=2):

#             values = [
#                 cell.value
#                 for cell in cells
#             ]

#             # Bỏ qua dòng hoàn toàn trống.
#             if all(
#                 value is None
#                 or (
#                     isinstance(value, str)
#                     and not value.strip()
#                 )
#                 for value in values
#             ):
#                 continue

#             # Không tự ý bỏ dữ liệu nằm ngoài tiêu đề.
#             if any(
#                 value is not None and value != ""
#                 for value in values[width:]
#             ):
#                 raise HTTPException(
#                     status_code=422,
#                     detail={
#                         "message": (
#                             f"Dòng {number} có dữ liệu "
#                             "nằm ngoài các cột tiêu đề."
#                         ),
#                         "row_errors": [{
#                             "row": number,
#                             "column": None,
#                             "message": (
#                                 "Dữ liệu nằm ngoài "
#                                 "các cột tiêu đề."
#                             ),
#                         }],
#                     },
#                 )

#             values = (
#                 values + [None] * width
#             )[:width]

#             rows.append(values)
#             row_numbers.append(number)

#         dataframe = pd.DataFrame(
#             rows,
#             columns=headers,
#             dtype=object,
#         )

#         dataframe["_row_number"] = row_numbers

#         return dataframe, sheet_names

#     finally:
#         workbook.close()


# # =====================================================
# # ĐỌC FILE CSV
# # =====================================================

# def read_csv(content: bytes) -> pd.DataFrame:

#     try:
#         dataframe = pd.read_csv(
#             BytesIO(content),
#             encoding="utf-8-sig",
#             dtype=object,
#             keep_default_na=False,
#             skip_blank_lines=False,
#         )

#     except UnicodeDecodeError:
#         dataframe = pd.read_csv(
#             BytesIO(content),
#             encoding="utf-8",
#             dtype=object,
#             keep_default_na=False,
#             skip_blank_lines=False,
#         )

#     dataframe.columns = [
#         str(column).strip()
#         for column in dataframe.columns
#     ]

#     # Xác định các dòng có dữ liệu.
#     valid_rows = dataframe.apply(
#         lambda row: any(
#             value is not None
#             and str(value).strip() != ""
#             for value in row
#         ),
#         axis=1,
#     )

#     dataframe = dataframe.loc[valid_rows].copy()

#     dataframe["_row_number"] = (
#         dataframe.index + 2
#     )

#     return dataframe

###D:\KLTN_final1\KLTN\backend\src\services\data_processing\file_reader.py
from io import BytesIO
from pathlib import Path

import pandas as pd
from fastapi import HTTPException, UploadFile
from openpyxl import load_workbook

MAX_FILE_SIZE = 10 * 1024 * 1024


async def read_upload_file(file: UploadFile, *, allowed_extensions: set[str] | None = None, raw_excel: bool = False) -> tuple[pd.DataFrame, list[str]]:
    filename = (file.filename or "").strip()
    extension = Path(filename).suffix.lower()
    extensions = {".xlsx", ".csv"} if allowed_extensions is None else allowed_extensions
    if extension not in extensions:
        raise HTTPException(400, "Chỉ cho phép upload file " + ", ".join(sorted(extensions)) + ".")
    content = await file.read(MAX_FILE_SIZE + 1)
    if not content:
        raise HTTPException(400, "File không có dữ liệu.")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "Dung lượng file tối đa là 10 MB.")

    if extension == ".xlsx" and raw_excel:
        return read_raw_excel(content)

    # Existing general import flow (not sales).
    try:
        if extension == ".xlsx":
            with pd.ExcelFile(BytesIO(content), engine="openpyxl") as excel:
                sheet_names = excel.sheet_names
                dataframe = pd.read_excel(excel, sheet_name=sheet_names[0], dtype=object)
        else:
            sheet_names = []
            dataframe = pd.read_csv(BytesIO(content), encoding="utf-8-sig", dtype=object)
    except UnicodeDecodeError:
        try:
            dataframe = pd.read_csv(BytesIO(content), encoding="utf-8", dtype=object)
            sheet_names = []
        except Exception as exc:
            raise HTTPException(400, "Không thể đọc file CSV.") from exc
    except Exception as exc:
        raise HTTPException(400, "Không thể đọc file Excel hoặc CSV.") from exc
    if dataframe.empty:
        raise HTTPException(400, "File không có dòng dữ liệu.")
    dataframe.columns = [str(column).strip() for column in dataframe.columns]
    dataframe = dataframe.dropna(how="all")
    if dataframe.empty:
        raise HTTPException(400, "File không có dòng dữ liệu.")
    dataframe["_row_number"] = dataframe.index + 2
    return dataframe, sheet_names


def read_raw_excel(content: bytes) -> tuple[pd.DataFrame, list[str]]:
    """Read raw cell types and physical row numbers without business rules."""
    workbook = None
    try:
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=False)
        names = workbook.sheetnames
        sheet = workbook[names[0]]
        iterator = sheet.iter_rows()
        header = next(iterator, ())
        headers = [cell.value for cell in header]
        while headers and headers[-1] is None:
            headers.pop()
        width = len(headers)
        rows, numbers, issues = [], [], []
        for number, cells in enumerate(iterator, 2):
            values = [cell.value for cell in cells]
            if all(v is None or (isinstance(v, str) and not v.strip()) for v in values):
                continue
            for index, cell in enumerate(cells, 1):
                if cell.data_type in ("f", "e"):
                    issues.append((number, index, cell.data_type))
                if index > width and cell.value is not None and cell.value != "":
                    issues.append((number, index, "outside"))
            rows.append((values + [None] * width)[:width])
            numbers.append(number)
        frame = pd.DataFrame(rows, columns=headers, dtype=object)
        # Preserve original headers even if a malformed file uses the reserved name.
        frame.attrs["raw_headers"] = headers
        frame.attrs["cell_issues"] = issues
        if "_row_number" not in headers:
            frame["_row_number"] = numbers
        return frame, names
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400, "Không thể đọc file Excel hợp lệ.") from exc
    finally:
        if workbook is not None:
            workbook.close()
