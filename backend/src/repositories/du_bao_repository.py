# # ##D:\KLTN\KLTN\backend\src\repositories\du_bao_repository.py
# # from sqlalchemy import select
# # from sqlalchemy.orm import Session

# # from src.models.chi_tiet_lich_su_du_bao import (
# #     ChiTietLichSuDuBao,
# # )
# # from src.models.danh_gia_mo_hinh import (
# #     DanhGiaMoHinh,
# # )
# # from src.models.lich_su_du_bao import (
# #     LichSuDuBao,
# # )
# # from src.models.san_pham_model import SanPham
# # from src.models.user_model import User


# # class DuBaoRepository:
# #     @staticmethod
# #     def lay_san_pham(
# #         db: Session,
# #         ma_san_pham: list[str] | None = None,
# #     ) -> list[SanPham]:
# #         statement = (
# #             select(SanPham)
# #             .where(
# #                 SanPham.trang_thai
# #                 == "DANG_KINH_DOANH"
# #             )
# #             .order_by(SanPham.ma_san_pham)
# #         )

# #         if ma_san_pham is not None:
# #             statement = statement.where(
# #                 SanPham.ma_san_pham.in_(ma_san_pham)
# #             )

# #         products = list(
# #             db.scalars(statement).all()
# #         )

# #         if ma_san_pham is not None:
# #             found_ids = {
# #                 product.ma_san_pham
# #                 for product in products
# #             }

# #             missing_ids = (
# #                 set(ma_san_pham) - found_ids
# #             )

# #             if missing_ids:
# #                 raise ValueError(
# #                     "Các sản phẩm không tồn tại hoặc "
# #                     "không còn kinh doanh: "
# #                     + ", ".join(sorted(missing_ids))
# #                 )

# #         return products

# #     @staticmethod
# #     def tao_lich_su(
# #         db: Session,
# #         lich_su: LichSuDuBao,
# #     ) -> LichSuDuBao:
# #         db.add(lich_su)
# #         db.flush()
# #         return lich_su

# #     @staticmethod
# #     def tao_chi_tiet(
# #         db: Session,
# #         chi_tiet: ChiTietLichSuDuBao,
# #     ) -> ChiTietLichSuDuBao:
# #         db.add(chi_tiet)
# #         return chi_tiet

# #     @staticmethod
# #     def cap_nhat_tham_so(
# #         lich_su: LichSuDuBao,
# #         tham_so: dict,
# #     ) -> None:
# #         lich_su.tham_so = tham_so

# #     @staticmethod
# #     def lay_danh_sach_lich_su(
# #         db: Session,
# #     ):
# #         return db.execute(
# #             select(
# #                 LichSuDuBao,
# #                 User.ho_ten.label(
# #                     "ho_ten_nguoi_thuc_hien"
# #                 ),
# #             )
# #             .outerjoin(
# #                 User,
# #                 User.ma_nguoi_dung
# #                 == LichSuDuBao.nguoi_thuc_hien,
# #             )
# #             .where(
# #                 LichSuDuBao.cau_hinh_mo_hinh
# #                 == "PROPHET",
# #                 LichSuDuBao.so_tuan_du_bao.between(
# #                     1, 8
# #                 ),
# #             )
# #             .order_by(
# #                 LichSuDuBao.thoi_gian_chay.desc(),
# #                 LichSuDuBao.ma_lich_su_du_bao.desc(),
# #             )
# #         ).all()

# #     @staticmethod
# #     def lay_lich_su_theo_ma(
# #         db: Session,
# #         ma_lich_su_du_bao: str,
# #     ) -> LichSuDuBao | None:
# #         return db.scalar(
# #             select(LichSuDuBao)
# #             .where(
# #                 LichSuDuBao.ma_lich_su_du_bao
# #                 == ma_lich_su_du_bao,
# #                 LichSuDuBao.cau_hinh_mo_hinh
# #                 == "PROPHET",
# #                 LichSuDuBao.so_tuan_du_bao.between(
# #                     1, 8
# #                 ),
# #             )
# #         )

# #     @staticmethod
# #     def lay_lich_su_moi_nhat(
# #         db: Session,
# #     ) -> LichSuDuBao | None:
# #         return db.scalar(
# #             select(LichSuDuBao)
# #             .where(
# #                 LichSuDuBao.trang_thai
# #                 == "THANH_CONG",
# #                 LichSuDuBao.cau_hinh_mo_hinh
# #                 == "PROPHET",
# #                 LichSuDuBao.so_tuan_du_bao.between(
# #                     1, 8
# #                 ),
# #             )
# #             .order_by(
# #                 LichSuDuBao.thoi_gian_chay.desc(),
# #                 LichSuDuBao.ma_lich_su_du_bao.desc(),
# #             )
# #             .limit(1)
# #         )

# #     @staticmethod
# #     def lay_chi_tiet_da_luu(
# #         db: Session,
# #         ma_lich_su_du_bao: str,
# #     ) -> list[ChiTietLichSuDuBao]:
# #         return list(
# #             db.scalars(
# #                 select(ChiTietLichSuDuBao)
# #                 .where(
# #                     ChiTietLichSuDuBao.ma_lich_su_du_bao
# #                     == ma_lich_su_du_bao,
# #                     ChiTietLichSuDuBao.ma_nguyen_lieu.is_(
# #                         None
# #                     ),
# #                 )
# #                 .order_by(
# #                     ChiTietLichSuDuBao.ma_san_pham,
# #                     ChiTietLichSuDuBao.tu_ngay,
# #                 )
# #             ).all()
# #         )

# #     @staticmethod
# #     def lay_danh_gia_da_luu(
# #         db: Session,
# #         ma_lich_su_du_bao: str,
# #     ) -> list[DanhGiaMoHinh]:
# #         return list(
# #             db.scalars(
# #                 select(DanhGiaMoHinh)
# #                 .where(
# #                     DanhGiaMoHinh.ma_lich_su_du_bao
# #                     == ma_lich_su_du_bao
# #                 )
# #                 .order_by(
# #                     DanhGiaMoHinh.ma_san_pham,
# #                     DanhGiaMoHinh.mo_hinh,
# #                 )
# #             ).all()
# #         )

# #     @staticmethod
# #     def lay_ten_san_pham(
# #         db: Session,
# #     ) -> dict[str, str]:
# #         return {
# #             row.ma_san_pham: row.ten_san_pham
# #             for row in db.execute(
# #                 select(
# #                     SanPham.ma_san_pham,
# #                     SanPham.ten_san_pham,
# #                 )
# #             ).all()
# #         }

# from sqlalchemy import select
# from sqlalchemy.orm import Session
# from src.models.san_pham_model import SanPham
# from src.models.user_model import User
# from src.models.lich_su_du_bao import LichSuDuBao
# from src.models.chi_tiet_lich_su_du_bao import ChiTietLichSuDuBao
# from src.models.danh_gia_mo_hinh import DanhGiaMoHinh

# class DuBaoRepository:
#     @staticmethod
#     def lay_san_pham(db: Session, ma_san_pham: list[str] | None = None):
#         stmt = select(SanPham).where(SanPham.trang_thai == 'DANG_KINH_DOANH')
#         if ma_san_pham is not None:
#             stmt = stmt.where(SanPham.ma_san_pham.in_(ma_san_pham))
#         rows = db.scalars(stmt.order_by(SanPham.ma_san_pham)).all()
#         if ma_san_pham is not None:
#             missing = set(ma_san_pham) - {p.ma_san_pham for p in rows}
#             if missing:
#                 raise ValueError('Sản phẩm không tồn tại hoặc đã ngừng bán: ' + ', '.join(sorted(missing)))
#         return rows

#     @staticmethod
#     def tao_lich_su(db: Session, lich_su: LichSuDuBao):
#         db.add(lich_su)
#         db.flush()
#         return lich_su

#     @staticmethod
#     def tao_chi_tiet(db: Session, chi_tiet: ChiTietLichSuDuBao):
#         db.add(chi_tiet)
#         return chi_tiet

#     @staticmethod
#     def cap_nhat_tham_so(lich_su, tham_so):
#         lich_su.tham_so = tham_so
#         return lich_su

#     @staticmethod
#     def _dieu_kien():
#         return (LichSuDuBao.cau_hinh_mo_hinh == 'PROPHET',
#                 LichSuDuBao.so_tuan_du_bao.between(1, 52),
#                 LichSuDuBao.trang_thai == 'THANH_CONG')

#     @staticmethod
#     def lay_danh_sach_lich_su(db: Session):
#         return db.execute(select(LichSuDuBao, User.ho_ten).outerjoin(User, User.ma_nguoi_dung == LichSuDuBao.nguoi_thuc_hien)
#                           .where(*DuBaoRepository._dieu_kien()).order_by(LichSuDuBao.thoi_gian_chay.desc())).all()

#     @staticmethod
#     def lay_lich_su_moi_nhat(db: Session):
#         return db.scalar(select(LichSuDuBao).where(*DuBaoRepository._dieu_kien()).order_by(LichSuDuBao.thoi_gian_chay.desc()).limit(1))

#     @staticmethod
#     def lay_lich_su_theo_ma(db: Session, ma_lich_su_du_bao: str):
#         return db.scalar(select(LichSuDuBao).where(*DuBaoRepository._dieu_kien(), LichSuDuBao.ma_lich_su_du_bao == ma_lich_su_du_bao))

#     @staticmethod
#     def lay_chi_tiet_da_luu(db: Session, ma_lich_su_du_bao: str):
#         return db.scalars(select(ChiTietLichSuDuBao).where(ChiTietLichSuDuBao.ma_lich_su_du_bao == ma_lich_su_du_bao,
#                          ChiTietLichSuDuBao.ma_nguyen_lieu.is_(None)).order_by(ChiTietLichSuDuBao.ma_san_pham, ChiTietLichSuDuBao.tu_ngay)).all()

#     @staticmethod
#     def lay_danh_gia_da_luu(db: Session, ma_lich_su_du_bao: str):
#         return db.scalars(select(DanhGiaMoHinh).where(DanhGiaMoHinh.ma_lich_su_du_bao == ma_lich_su_du_bao,
#                          DanhGiaMoHinh.mo_hinh == 'PROPHET')).all()

#     @staticmethod
#     def lay_ten_san_pham(db: Session):
#         return dict(db.execute(select(SanPham.ma_san_pham, SanPham.ten_san_pham)).all())


from sqlalchemy import JSON, cast, func, literal, select
from sqlalchemy.orm import Session
from src.models.san_pham_model import SanPham
from src.models.user_model import User
from src.models.lich_su_du_bao import LichSuDuBao
from src.models.chi_tiet_lich_su_du_bao import ChiTietLichSuDuBao
from src.models.danh_gia_mo_hinh import DanhGiaMoHinh

class DuBaoRepository:
    @staticmethod
    def lay_san_pham(db: Session, ma_san_pham: list[str] | None = None):
        stmt = select(SanPham).where(SanPham.trang_thai == 'DANG_KINH_DOANH')
        if ma_san_pham is not None:
            stmt = stmt.where(SanPham.ma_san_pham.in_(ma_san_pham))
        rows = db.scalars(stmt.order_by(SanPham.ma_san_pham)).all()
        if ma_san_pham is not None:
            missing = set(ma_san_pham) - {p.ma_san_pham for p in rows}
            if missing:
                raise ValueError('Sản phẩm không tồn tại hoặc đã ngừng bán: ' + ', '.join(sorted(missing)))
        return rows

    @staticmethod
    def tao_lich_su(db: Session, lich_su: LichSuDuBao):
        db.add(lich_su)
        db.flush()
        return lich_su

    @staticmethod
    def tao_chi_tiet(db: Session, chi_tiet: ChiTietLichSuDuBao):
        db.add(chi_tiet)
        return chi_tiet

    @staticmethod
    def cap_nhat_tham_so(lich_su, tham_so):
        lich_su.tham_so = tham_so
        return lich_su

    @staticmethod
    def _dieu_kien():
        return (LichSuDuBao.cau_hinh_mo_hinh == 'PROPHET',
                LichSuDuBao.so_tuan_du_bao.between(1, 54),
                LichSuDuBao.trang_thai == 'THANH_CONG')

    @staticmethod
    def lay_danh_sach_lich_su(db: Session):
        # Extract only list metadata in PostgreSQL. A run's snapshot can be
        # tens of MB and belongs exclusively to the detail endpoint.
        # JSON null remains null; defaults apply only to missing keys.
        defaults = {
            'so_san_pham': '0', 'hinh_thuc': '"TUAN"',
            'ky_tu_ngay': 'null', 'ky_den_ngay': 'null', 'kieu_du_bao': '""',
        }
        metadata = func.json_build_object(*[
            expression
            for key, default in defaults.items()
            for expression in (
                literal(key),
                func.coalesce(cast(LichSuDuBao.tham_so[key], JSON), cast(literal(default), JSON)),
            )
        ]).label('tham_so')
        statement = (
            select(
                LichSuDuBao.ma_lich_su_du_bao, LichSuDuBao.thoi_gian_chay,
                LichSuDuBao.ngay_bat_dau_huan_luyen, LichSuDuBao.ngay_ket_thuc_huan_luyen,
                LichSuDuBao.so_tuan_du_bao, LichSuDuBao.nguoi_thuc_hien,
                LichSuDuBao.trang_thai, User.ho_ten.label('ho_ten_nguoi_thuc_hien'), metadata,
            )
            .outerjoin(User, User.ma_nguoi_dung == LichSuDuBao.nguoi_thuc_hien)
            .where(*DuBaoRepository._dieu_kien())
            .order_by(LichSuDuBao.thoi_gian_chay.desc())
        )
        return db.execute(statement).all()

    @staticmethod
    def lay_lich_su_moi_nhat(db: Session):
        return db.scalar(select(LichSuDuBao).where(*DuBaoRepository._dieu_kien()).order_by(LichSuDuBao.thoi_gian_chay.desc()).limit(1))

    @staticmethod
    def lay_lich_su_theo_ma(db: Session, ma_lich_su_du_bao: str):
        return db.scalar(select(LichSuDuBao).where(*DuBaoRepository._dieu_kien(), LichSuDuBao.ma_lich_su_du_bao == ma_lich_su_du_bao))

    @staticmethod
    def lay_chi_tiet_da_luu(db: Session, ma_lich_su_du_bao: str):
        return db.scalars(select(ChiTietLichSuDuBao).where(ChiTietLichSuDuBao.ma_lich_su_du_bao == ma_lich_su_du_bao,
                         ChiTietLichSuDuBao.ma_nguyen_lieu.is_(None)).order_by(ChiTietLichSuDuBao.ma_san_pham, ChiTietLichSuDuBao.tu_ngay)).all()

    @staticmethod
    def lay_danh_gia_da_luu(db: Session, ma_lich_su_du_bao: str):
        return db.scalars(select(DanhGiaMoHinh).where(DanhGiaMoHinh.ma_lich_su_du_bao == ma_lich_su_du_bao,
                         DanhGiaMoHinh.mo_hinh == 'PROPHET')).all()

    @staticmethod
    def lay_ten_san_pham(db: Session):
        return dict(db.execute(select(SanPham.ma_san_pham, SanPham.ten_san_pham)).all())
