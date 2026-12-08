"""Phạm vi kỳ hiển thị và các tuần đầy đủ đưa vào Prophet.

TUAN: từ thứ Hai tuần hiện tại, tối đa 52 tuần.
THANG: tháng hiện tại đến tháng chứa ngày tròn 1 năm kể từ ngày chạy.
NAM: năm dương lịch kế tiếp. Mỗi tuần gốc chỉ được dự báo/lưu một lần.
"""
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

MAX_TUAN_GOC = 54  # Năm nhuận có thể giao với 54 tuần ISO thứ Hai–Chủ nhật.


def thu_hai(day: date) -> date:
    return day - timedelta(days=day.weekday())


def cuoi_thang(day: date) -> date:
    return date(day.year, day.month, monthrange(day.year, day.month)[1])


def mot_nam_sau(day: date) -> date:
    return date(day.year + 1, day.month, min(day.day, monthrange(day.year + 1, day.month)[1]))


@dataclass(frozen=True)
class KyDuBao:
    hinh_thuc: str
    tu_ngay: date
    den_ngay: date
    tuan_dau: date
    so_tuan: int

    @property
    def tuan_cuoi(self) -> date:
        return self.tuan_dau + timedelta(weeks=self.so_tuan - 1)


def xac_dinh_ky(ngay_chay: date, hinh_thuc: str, so_tuan: int = 4,
                thang: str | None = None, nam: int | None = None, thang_den: str | None = None) -> KyDuBao:
    current = thu_hai(ngay_chay)
    if hinh_thuc == 'TUAN':
        if not 1 <= so_tuan <= 52:
            raise ValueError('Số tuần dự báo phải từ 1 đến 52.')
        start, end = current, current + timedelta(days=so_tuan * 7 - 1)
    elif hinh_thuc == 'THANG':
        if not thang:
            raise ValueError('Cần chọn tháng dự báo.')
        try:
            selected = date.fromisoformat(thang + '-01')
            selected_end = date.fromisoformat((thang_den or thang) + '-01')
        except (TypeError, ValueError) as exc:
            raise ValueError('Tháng dự báo phải theo định dạng YYYY-MM.') from exc
        limit = mot_nam_sau(ngay_chay)
        if not ngay_chay.replace(day=1) <= selected <= selected_end <= limit.replace(day=1):
            raise ValueError('Tháng dự báo phải nằm trong danh sách tháng được hỗ trợ.')
        start, end = max(selected, current), min(cuoi_thang(selected_end), limit)
    elif hinh_thuc == 'NAM':
        if nam != ngay_chay.year + 1:
            raise ValueError('Chỉ hỗ trợ dự báo năm dương lịch kế tiếp.')
        start, end = date(nam, 1, 1), date(nam, 12, 31)
    else:
        raise ValueError('Hình thức dự báo không hợp lệ.')
    if start > end:
        raise ValueError('Khoảng thời gian dự báo không hợp lệ.')
    first = thu_hai(start)
    last = thu_hai(end)
    if hinh_thuc != 'TUAN' and last + timedelta(days=6) > end:
        last -= timedelta(weeks=1)
    count = (last - first).days // 7 + 1
    if count < 1:
        raise ValueError('Kỳ đã chọn không có tuần trọn vẹn phù hợp. Hãy chọn tháng khác.')
    if count > MAX_TUAN_GOC:
        raise ValueError('Kỳ vượt giới hạn số tuần gốc.')
    return KyDuBao(hinh_thuc, start, end, first, count)


def phan_bo_tuan(ky: KyDuBao, monday: date, qty: int, weight: Decimal) -> list[dict]:
    """Gom nguyên tuần vào tháng chứa Chủ nhật; không chia số gói theo ngày."""
    if monday.weekday() != 0 or qty < 0 or not ky.tuan_dau <= monday <= ky.tuan_cuoi:
        raise ValueError('Tuần gốc hoặc số lượng không hợp lệ.')
    sunday = monday + timedelta(days=6)
    return [dict(thang=sunday.strftime('%Y-%m'), tu_ngay=monday, den_ngay=sunday,
                 so_ngay=7, so_luong_du_bao=qty,
                 so_luong_du_bao_kg=float((weight * qty).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)))]
