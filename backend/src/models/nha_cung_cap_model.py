from sqlalchemy import (
    Column,
    FetchedValue,
    Numeric,
    String,
)

from src.core.database import Base


class NhaCungCap(Base):
    __tablename__ = "nha_cung_cap"

    ma_ncc = Column(
        String(20),
        primary_key=True,
        server_default=FetchedValue(),
    )

    ten_ncc = Column(
        String(150),
        nullable=False,
    )

    ma_so_thue = Column(String(13), nullable=True)
    nguoi_lien_he = Column(String(150), nullable=True)
    so_dien_thoai = Column(String(30), nullable=True)
    email = Column(String(254), nullable=True)
    dia_chi = Column(String(500), nullable=True)
    ghi_chu = Column(String(2000), nullable=True)

    trang_thai = Column(
        String(30),
        nullable=False,
        default="DANG_HOAT_DONG",
        server_default="DANG_HOAT_DONG",
    )

    diem_dieu_kien_thuong_mai = Column(
        Numeric(5, 2),
        nullable=True,
        default=0,
        server_default="0",
    )

    ty_le_giao_dung_han_thuc_te = Column(Numeric(5, 2), nullable=True)
    ty_le_giao_du_thuc_te = Column(Numeric(5, 2), nullable=True)
