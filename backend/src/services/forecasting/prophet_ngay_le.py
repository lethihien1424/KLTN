###D:\KLTN\KLTN\backend\src\services\forecasting\prophet_ngay_le.py
"""Tạo đặc trưng ngày lễ cho Prophet huấn luyện theo tuần."""
import pandas as pd


class ProphetNgayLe:
    SO_TUAN_TRUOC_LE = 3

    @staticmethod
    def tao_dataframe_ngay_le(danh_sach_ngay_le) -> pd.DataFrame:
        """Mỗi dịp lễ có 3 đặc trưng trước lễ và đặc trưng tuần lễ.

        Các tuần trước lễ tính từ thứ Hai của tuần bắt đầu dịp lễ.
        Các tuần diễn ra lễ giữ nguyên tên chuẩn của dịp lễ.
        Không mở rộng thêm sau tuần kết thúc lễ.
        """
        # Dùng chung cách chuẩn hóa tên với mô hình hiện tại.
        # Import trong hàm để không tạo phụ thuộc vòng khi import module.
        from src.services.forecasting.prophet_co_ban import ProphetCoBan

        # Khóa: (tên dịp lễ đã chuẩn hóa, thứ Hai của tuần).
        # Giá trị: 0 nếu đang diễn ra lễ, 1..3 nếu trước lễ.
        effects: dict[tuple[str, pd.Timestamp], int] = {}

        for item in danh_sach_ngay_le or []:
            if isinstance(item, dict):
                ten = item.get("ten_ngay_le")
                bat_dau = item.get("ngay_bat_dau")
                ket_thuc = item.get("ngay_ket_thuc")
            else:
                ten = getattr(item, "ten_ngay_le", None)
                bat_dau = getattr(item, "ngay_bat_dau", None)
                ket_thuc = getattr(item, "ngay_ket_thuc", None)

            if not ten or bat_dau is None or ket_thuc is None:
                continue

            ten = ProphetCoBan.ten_ngay_le_chuan(str(ten))
            if not ten:
                continue

            bat_dau = pd.Timestamp(bat_dau).normalize()
            ket_thuc = pd.Timestamp(ket_thuc).normalize()
            if pd.isna(bat_dau) or pd.isna(ket_thuc) or ket_thuc < bat_dau:
                raise ValueError(f"Ngày lễ '{ten}' có khoảng ngày không hợp lệ.")

            dau_tuan = bat_dau - pd.Timedelta(days=bat_dau.weekday())
            cuoi_tuan = ket_thuc - pd.Timedelta(days=ket_thuc.weekday())

            # Ba tuần trước tuần bắt đầu lễ: mỗi tuần một hệ số riêng.
            for n in range(1, ProphetNgayLe.SO_TUAN_TRUOC_LE + 1):
                ngay = dau_tuan - pd.Timedelta(weeks=n)
                key = (ten, ngay)
                # Nếu các đợt cùng tên giao nhau, ưu tiên tuần lễ hoặc
                # tuần gần dịp lễ hơn để tránh cộng trùng cùng một dịp.
                effects[key] = min(effects.get(key, n), n)

            # Giữ nguyên tất cả tuần thực sự có ngày lễ.
            for ngay in pd.date_range(dau_tuan, cuoi_tuan, freq="W-MON"):
                effects[(ten, ngay)] = 0

        if not effects:
            return pd.DataFrame({
                "holiday": pd.Series(dtype="str"),
                "ds": pd.Series(dtype="datetime64[ns]"),
            })

        records = [
            {
                "holiday": ten if n == 0 else f"{ten} (trước {n} tuần)",
                "ds": ngay,
            }
            for (ten, ngay), n in effects.items()
        ]
        return (
            pd.DataFrame(records, columns=["holiday", "ds"])
            .drop_duplicates()
            .sort_values(["ds", "holiday"])
            .reset_index(drop=True)
        )
