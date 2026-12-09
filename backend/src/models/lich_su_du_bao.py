####D:\KLTN\KLTN\backend\src\models\lich_su_du_bao.py
from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    FetchedValue,
    ForeignKey,
    Integer,
    JSON,
    String,
    text,
)


from src.core.database import Base


class LichSuDuBao(Base):
    __tablename__ = "lich_su_du_bao"
    __table_args__ = (
        CheckConstraint(
            "so_tuan_du_bao BETWEEN 1 AND 54",
            name="lich_su_du_bao_so_tuan_du_bao_check",
        ),
    )

    ma_lich_su_du_bao = Column(
        String(20),
        primary_key=True,
        server_default=FetchedValue(),
    )

    ngay_bat_dau_huan_luyen = Column(
        Date,
        nullable=False,
    )

    ngay_ket_thuc_huan_luyen = Column(
        Date,
        nullable=False,
    )

    so_tuan_du_bao = Column(
        Integer,
        nullable=False,
    )

    cau_hinh_mo_hinh = Column(
        String(50),
        nullable=False,
    )

    thoi_gian_chay = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )

    tham_so = Column(
        JSON,
        nullable=True,
    )

    trang_thai = Column(
        String(30),
        nullable=False,
        default="THANH_CONG",
        server_default="THANH_CONG",
    )

    nguoi_thuc_hien = Column(
        String(20),
        ForeignKey(
            "users.ma_nguoi_dung",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    thoi_gian_tao = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP"),
    )
