##D:\KLTN\KLTN\backend\src\repositories\import_repository.py
from sqlalchemy import select
from sqlalchemy.orm import Session
from src.models.san_pham_model import SanPham

class ImportRepository:
    @staticmethod
    def add(db: Session, model):
        db.add(model)
        return model

    @staticmethod
    def flush(db: Session):
        db.flush()

    @staticmethod
    def commit(db: Session):
        db.commit()

    @staticmethod
    def rollback(db: Session):
        db.rollback()

    @staticmethod
    def get_existing_products(db: Session, codes: set[str]) -> set[str]:
        if not codes:
            return set()
        return set(db.scalars(select(SanPham.ma_san_pham).where(SanPham.ma_san_pham.in_(codes))).all())
