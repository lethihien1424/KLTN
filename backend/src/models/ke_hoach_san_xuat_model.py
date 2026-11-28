###D:\KLTN\KLTN\backend\src\models\ke_hoach_san_xuat_model.py

from sqlalchemy import (
    Column,
    Date,
    FetchedValue,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    CheckConstraint,
)

from src.core.database import Base


class KeHoachSanXuat(Base):
    __tablename__ = "ke_hoach_san_xuat"

    ma_ke_hoach = Column(
        String(20),
        primary_key=True,
        server_default=FetchedValue(),
    )

    ma_don_hang = Column(
        String(50),
        nullable=True,
    )

    ngay_ban = Column(
        "ngay_don_hang",
        Date,
        nullable=False,
    )

    ma_san_pham = Column(
        String(20),
        ForeignKey("san_pham.ma_san_pham"),
        nullable=False,
    )

    so_luong = Column(
        Integer,
        nullable=False,
    )

    ma_lich_su_du_bao = Column(String(20), ForeignKey("lich_su_du_bao.ma_lich_su_du_bao"), nullable=True)

    trang_thai_san_xuat = Column(
        String(30),
        nullable=False,
        default="CHO_SAN_XUAT",
        server_default="CHO_SAN_XUAT",
    )

    __table_args__ = (
        UniqueConstraint(
            "ma_don_hang",
            "ma_san_pham",
        ),
        UniqueConstraint("ma_lich_su_du_bao", "ma_san_pham", name="uq_ke_hoach_du_bao_san_pham"),
        CheckConstraint("(ma_lich_su_du_bao IS NULL AND ma_don_hang IS NOT NULL) OR (ma_lich_su_du_bao IS NOT NULL AND ma_don_hang IS NULL)", name="ck_ke_hoach_nguon"),
    )
