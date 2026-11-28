from contextlib import contextmanager
from collections import defaultdict
from decimal import Decimal
from datetime import datetime, timezone
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from src.repositories.de_xuat_repository import DeXuatRepository
from src.repositories.don_mua_repository import DonMuaRepository
from src.services.don_mua_service import DonMuaService, line_total
from src.services.supply_confirmation_service import SupplyConfirmationService, ENOUGH, UNKNOWN
from src.services.nhu_cau_nguyen_lieu_service import NhuCauNguyenLieuService
from src.services.ly_do_service import record_status_change


class DeXuatNhapHangService:
    def __init__(self):
        self.repository = DeXuatRepository()
        self.order_repository = DonMuaRepository()
        self.order_service = DonMuaService()

    def list(self, db, **filters):
        return self.repository.list(db, **filters)

    def detail(self, db, code):
        model = self.repository.get(db, code)
        if model is None:
            raise HTTPException(404, "Không tìm thấy đề xuất nhập hàng.")
        return self._detail(db, model)

    def _detail(self, db, model):
        limits = {}
        if model.ma_lich_su_du_bao:
            current = NhuCauNguyenLieuService().preview(db, model.ma_lich_su_du_bao, exclude_proposal=model.ma_de_xuat)
            limits = {row["ma_nguyen_lieu"]: row["so_luong_can_mua_kg"] for row in current["chi_tiet"]}
        return {
            "don_mua": [{"ma_don_mua": order.ma_don_mua, "ma_ncc": order.ma_ncc,
                         "trang_thai": order.trang_thai}
                        for order in self.order_repository.orders_for_proposal(db, model.ma_de_xuat)],
            **{key: getattr(model, key) for key in (
                "ma_de_xuat", "ngay_de_xuat_nhap_hang", "ngay_tao_de_xuat",
                "ghi_chu", "trang_thai", "nguoi_tao", "nguoi_duyet",
                "thoi_gian_duyet", "ly_do_tu_choi", "ly_do_tu_choi_id", "ghi_chu_tu_choi",
                "ma_lich_su_du_bao", "yeu_cau_xac_nhan", "ly_do_chua_xac_nhan",
            )},
            "chi_tiet": [{
                "ma_chi_tiet": row.ma_chi_tiet,
                "ma_nguyen_lieu": row.ma_nguyen_lieu,
                "ten_nguyen_lieu": material.ten_nguyen_lieu,
                "ma_ncc": row.ma_ncc,
                "ten_ncc": supplier.ten_ncc,
                "so_luong_de_xuat_kg": row.so_luong_de_xuat_kg,
                "don_gia_du_kien": row.don_gia_du_kien,
                "so_luong_toi_da_hien_tai_kg": limits.get(row.ma_nguyen_lieu),
                "ma_xac_nhan": row.ma_xac_nhan,
                "trang_thai_cung_ung": row.trang_thai_cung_ung,
                "kiem_tra_cung_ung": self._current_supply(db, model, row, supplier),
            } for row, material, supplier in self.repository.details(db, model.ma_de_xuat)],
        }

    def _current_supply(self, db, proposal, row, supplier):
        mapping = self.repository.mapping(db, row.ma_nguyen_lieu, row.ma_ncc)
        if mapping is None:
            return None
        service = SupplyConfirmationService()
        now = service.now(db)
        status, confirmation, allocated_other = service.evaluate_details(
            db, mapping, row.so_luong_de_xuat_kg, proposal.ma_lich_su_du_bao,
            exclude_proposal=proposal.ma_de_xuat, now=now)
        return {
            "ma_de_xuat": proposal.ma_de_xuat,
            "ma_nguyen_lieu_ncc": mapping.ma_nguyen_lieu_ncc,
            "ma_ncc": row.ma_ncc, "ten_ncc": supplier.ten_ncc,
            "trang_thai_cung_ung": status,
            "xac_nhan": service.response(confirmation) if confirmation else None,
            "so_luong_cung_ung_con_lai": (
                max(Decimal("0"), confirmation.so_luong_xac_nhan - allocated_other)
                if confirmation is not None and status != UNKNOWN else None),
            "so_luong_da_phan_bo_khac": allocated_other,
            "kiem_tra_luc": now,
        }

    def _validate_details(self, db, items, forecast=None, allow_unknown=False, exclude_proposal=None, check_price=False, action="duyệt"):
        result = []
        supply_errors = []
        for item in sorted(items, key=lambda row: (row.ma_nguyen_lieu, row.ma_ncc)):
            material = self.repository.material(db, item.ma_nguyen_lieu, lock=True)
            if material is None:
                raise HTTPException(422, "Nguyên liệu cần xác nhận không còn tồn tại.")
            supplier = self.repository.supplier(db, item.ma_ncc, lock=True)
            if supplier is None:
                raise HTTPException(422, f"{material.ten_nguyen_lieu}: nhà cung cấp cần xác nhận không còn tồn tại.")
            if supplier.trang_thai != "DANG_HOAT_DONG":
                raise HTTPException(422, f"{material.ten_nguyen_lieu} — {supplier.ten_ncc}: nhà cung cấp đã ngừng hoạt động.")
            mapping = self.repository.mapping(
                db, item.ma_nguyen_lieu, item.ma_ncc, lock=True
            )
            if mapping is None:
                raise HTTPException(
                    422,
                    f"{material.ten_nguyen_lieu} — {supplier.ten_ncc}: nhà cung cấp không cung cấp nguyên liệu này.",
                )
            status, confirmation = SupplyConfirmationService().evaluate(
                db, mapping, item.so_luong_de_xuat_kg, forecast, exclude_proposal)
            if status != ENOUGH and not (status == UNKNOWN and allow_unknown):
                supply_errors.append(f"{material.ten_nguyen_lieu} — {supplier.ten_ncc}: cần xác nhận cung ứng còn hiệu lực và đủ số lượng trước khi {action}.")
                continue
            price = mapping.don_gia_nguyen_lieu
            if price is None or not price.is_finite() or price < 0:
                raise HTTPException(422, "Đơn giá mapping không hợp lệ.")
            expected_price = getattr(item, "don_gia_du_kien", None)
            if check_price and expected_price is not None and expected_price != price:
                raise HTTPException(409, "Đơn giá đã thay đổi. Tải lại gợi ý và xác nhận trước khi lập đề xuất.")
            result.append({
                "ma_nguyen_lieu": item.ma_nguyen_lieu,
                "ma_ncc": item.ma_ncc,
                "so_luong_de_xuat_kg": item.so_luong_de_xuat_kg,
                "don_gia_du_kien": price,
                "ma_xac_nhan": confirmation.id if status == ENOUGH else None,
                "trang_thai_cung_ung": status,
            })
        if supply_errors:
            raise HTTPException(422, "\n".join(supply_errors))
        return result

    @staticmethod
    def validate_demand(db, items, forecast, exclude_proposal=None, exclude_order=None):
        demand = NhuCauNguyenLieuService().preview(db, forecast, exclude_proposal, exclude_order)
        limits = {row["ma_nguyen_lieu"]: row["so_luong_can_mua_kg"] for row in demand["chi_tiet"]}
        requested = defaultdict(lambda: Decimal("0"))
        for item in items:
            requested[item.ma_nguyen_lieu] += item.so_luong_de_xuat_kg
        exceeded = {code: amount - limits.get(code, Decimal("0")) for code, amount in requested.items() if amount > limits.get(code, Decimal("0"))}
        if exceeded:
            evidence = NhuCauNguyenLieuService().preview(db, forecast, exclude_proposal=exclude_proposal)
            by_code = {row["ma_nguyen_lieu"]: row for row in evidence["chi_tiet"]}
            reasons = []
            for code, extra in exceeded.items():
                row = by_code.get(code, {})
                blockers = [f'{doc["ma_chung_tu"]} ({doc["dang_xu_ly_kg"]} kg đang xử lý)' for doc in row.get("chung_tu_mua_hang", []) if doc["loai"] == "DE_XUAT" and doc["dang_xu_ly_kg"] > 0]
                reasons.append(f'{row.get("ten_nguyen_lieu", code)}: vượt nhu cầu còn mua {extra} kg' + (f'; chứng từ đang bù: {", ".join(blockers)}' if blockers else ''))
            raise HTTPException(409, "Không thể gửi đề xuất vì có thể mua trùng. " + "; ".join(reasons))

    def preview(self, db, payload):
        from src.services.goi_y_nha_cung_cap_service import GoiYNhaCungCapService
        from src.services.supplier_score_preview_service import serial

        demand = NhuCauNguyenLieuService().preview(db, payload.ma_lich_su_du_bao)
        by_code = {row["ma_nguyen_lieu"]: row for row in demand["chi_tiet"]}
        codes = payload.nguyen_lieu or sorted(code for code, row in by_code.items() if row["so_luong_can_mua_kg"] > 0)
        suggestions = GoiYNhaCungCapService()
        result = []
        for code in codes:
            material = self.repository.material(db, code)
            if material is None:
                raise HTTPException(422, f"Nguyên liệu {code} không tồn tại.")
            quantity = by_code.get(code, {}).get("so_luong_can_mua_kg", Decimal("0"))
            report = suggestions.suggest(db, code, quantity, payload.ma_lich_su_du_bao) if quantity > 0 else None
            suppliers = report["nha_cung_cap"] if report else []
            selected = next((row for row in suppliers if row["trang_thai_cung_ung"] in (ENOUGH, UNKNOWN)), None)
            result.append({
                "ma_nguyen_lieu": code, "ten_nguyen_lieu": material.ten_nguyen_lieu,
                "so_luong_can_mua_kg": quantity, "nha_cung_cap": suppliers,
                "ma_ncc_de_xuat": selected["ma_ncc"] if selected else None,
                "canh_bao": ("Không còn nhu cầu cần mua sau khi trừ tồn kho và chứng từ mua hiện có." if quantity <= 0 else
                    "Chưa có NCC đang hoạt động cung cấp nguyên liệu này." if not suppliers else
                    "Các NCC hiện đã xác nhận không đủ số lượng; cần cập nhật xác nhận cung ứng." if selected is None else
                    "Cần xác nhận số lượng từ nhà cung cấp" if selected["trang_thai_cung_ung"] == UNKNOWN else None),
            })
        return serial({"ma_lich_su_du_bao": payload.ma_lich_su_du_bao, "nhu_cau": demand, "chi_tiet": result})

    def create(self, db, payload, current_user):
        with self._write(db):
            allow_unknown = payload.chap_nhan_chua_xac_nhan and bool((payload.ly_do_chua_xac_nhan or "").strip())
            if payload.chap_nhan_chua_xac_nhan and not allow_unknown:
                raise HTTPException(422, "Phải ghi lý do lập đề xuất khi NCC chưa xác nhận.")
            # Lock material/mapping first; stock writers and confirmation writers use these locks too.
            details = self._validate_details(db, payload.chi_tiet, payload.ma_lich_su_du_bao, allow_unknown, check_price=True, action="lập đề xuất")
            self.validate_demand(db, payload.chi_tiet, payload.ma_lich_su_du_bao)
            model = self.repository.create(db, {
                "ma_lich_su_du_bao": payload.ma_lich_su_du_bao,
                "yeu_cau_xac_nhan": True,
                "ly_do_chua_xac_nhan": payload.ly_do_chua_xac_nhan.strip() if allow_unknown else None,
                "ghi_chu": payload.ghi_chu,
                "trang_thai": "CHO_DUYET",
                "nguoi_tao": current_user.ma_nguoi_dung,
                "nguoi_duyet": None,
                "thoi_gian_duyet": None,
                "ly_do_tu_choi": None,
            })
            self.repository.add_details(db, model.ma_de_xuat, details)
            response = self._detail(db, model)
        return response

    def _process(self, db, code, current_user, target_status, rejection=None):
        with self._write(db):
            model = self.repository.get(db, code, lock=True)
            if model is None:
                raise HTTPException(404, "Không tìm thấy đề xuất nhập hàng.")
            if model.trang_thai != "CHO_DUYET":
                raise HTTPException(409, "Chỉ được xử lý đề xuất đang CHO_DUYET.")
            rejection_snapshot = None
            if target_status == "TU_CHOI":
                rejection_snapshot = record_status_change(db, model,
                    SimpleNamespace(**rejection.model_dump(), trang_thai="TU_CHOI"),
                    current_user.ma_nguoi_dung, "TU_CHOI_DE_XUAT_NHAP_HANG", code)
            if target_status == "DA_DUYET":
                rows = self.repository.raw_details(db, code)
                for material in sorted({row.ma_nguyen_lieu for row in rows}):
                    self.repository.material(db, material, lock=True)
                self.validate_demand(db, rows, model.ma_lich_su_du_bao, exclude_proposal=code)
            if target_status == "DA_DUYET" and model.yeu_cau_xac_nhan:
                rows = self.repository.raw_details(db, code)
                validated = self._validate_details(db, rows, model.ma_lich_su_du_bao, exclude_proposal=code)
                by_pair = {(item["ma_nguyen_lieu"], item["ma_ncc"]): item for item in validated}
                for row in rows:
                    item = by_pair[(row.ma_nguyen_lieu, row.ma_ncc)]
                    row.ma_xac_nhan = item["ma_xac_nhan"]
                    row.trang_thai_cung_ung = item["trang_thai_cung_ung"]
            self.repository.update_workflow(db, model, {
                "trang_thai": target_status,
                "nguoi_duyet": current_user.ma_nguoi_dung,
                "thoi_gian_duyet": datetime.now(timezone.utc),
                "ly_do_tu_choi": rejection_snapshot["ly_do"] if rejection_snapshot else None,
                "ly_do_tu_choi_id": rejection_snapshot["ly_do_id"] if rejection_snapshot else None,
                "ghi_chu_tu_choi": rejection_snapshot["ghi_chu"] if rejection_snapshot else None,
            })
            response = self._detail(db, model)
        return response

    def approve(self, db, code, current_user):
        return self._process(db, code, current_user, "DA_DUYET")

    def reject(self, db, code, payload, current_user):
        return self._process(
            db, code, current_user, "TU_CHOI", rejection=payload
        )

    def resubmit_rejected(self, db, code, payload, current_user):
        with self._write(db):
            model = self.repository.get(db, code, lock=True)
            if model is None:
                raise HTTPException(404, "Không tìm thấy đề xuất nhập hàng.")
            if model.trang_thai != "TU_CHOI":
                raise HTTPException(409, "Chỉ có thể gửi duyệt lại đề xuất đang bị từ chối.")
            old_rows = self.repository.raw_details(db, code)
            if self.order_repository.orders_for_proposal(db, code):
                raise HTTPException(409, "Đề xuất đã có đơn mua liên kết; không thể mở lại.")
            forecast = model.ma_lich_su_du_bao
            for material in sorted({row.ma_nguyen_lieu for row in payload.chi_tiet} | {row.ma_nguyen_lieu for row in old_rows}):
                if self.repository.material(db, material, lock=True) is None:
                    raise HTTPException(409, f"Nguyên liệu {material} không còn tồn tại.")
            allow_unknown = payload.chap_nhan_chua_xac_nhan and bool((payload.ly_do_chua_xac_nhan or "").strip())
            if payload.chap_nhan_chua_xac_nhan and not allow_unknown:
                raise HTTPException(422, "Phải ghi lý do khi chưa có xác nhận cung ứng.")
            self.validate_demand(db, payload.chi_tiet, forecast, exclude_proposal=code)
            validated = self._validate_details(db, payload.chi_tiet, forecast, allow_unknown,
                                               exclude_proposal=code, check_price=True,
                                               action="gửi duyệt lại")
            by_pair = {(item["ma_nguyen_lieu"], item["ma_ncc"]): item for item in validated}
            from src.models.chi_tiet_de_xuat import ChiTietDeXuatNhapHang
            for row in old_rows:
                db.delete(row)
            db.flush()
            self.repository.add_details(db, code, [
                {**item, "ma_xac_nhan": by_pair[(item["ma_nguyen_lieu"], item["ma_ncc"])]["ma_xac_nhan"],
                 "trang_thai_cung_ung": by_pair[(item["ma_nguyen_lieu"], item["ma_ncc"])]["trang_thai_cung_ung"]}
                for item in validated])
            from src.models.nhat_ky_hoat_dong_model import NhatKyHoatDong
            db.add(NhatKyHoatDong(ma_nhat_ky="NK" + __import__("uuid").uuid4().hex[:18],
                ma_nguoi_dung=current_user.ma_nguoi_dung, hanh_dong="GUI_DUYET_LAI",
                ket_qua="THANH_CONG", module="Mua hàng", chuc_nang="Đề xuất nhập hàng",
                ma_doi_tuong=code, mo_ta=__import__("json").dumps({"ma_de_xuat": code,
                    "trang_thai_cu": "TU_CHOI", "trang_thai_moi": "CHO_DUYET",
                    "chi_tiet": [{"ma_nguyen_lieu": item["ma_nguyen_lieu"], "ma_ncc": item["ma_ncc"],
                                  "so_luong_de_xuat_kg": str(item["so_luong_de_xuat_kg"])} for item in validated]}, ensure_ascii=False)))
            self.repository.update_workflow(db, model, {"trang_thai": "CHO_DUYET",
                "yeu_cau_xac_nhan": True,
                "ly_do_chua_xac_nhan": payload.ly_do_chua_xac_nhan if allow_unknown else None,
                "nguoi_duyet": None, "thoi_gian_duyet": None})
            return self._detail(db, model)

    def generate_orders(self, db, code, payload, current_user):
        with self._write(db):
            proposal = self.repository.get(db, code, lock=True)
            if proposal is None:
                raise HTTPException(404, "Không tìm thấy đề xuất nhập hàng.")
            if proposal.trang_thai != "DA_DUYET":
                raise HTTPException(409, "Chỉ được tạo đơn mua từ đề xuất DA_DUYET.")

            order_date = self.order_repository.current_date(db)
            if payload.ngay_du_kien_giao < order_date:
                raise HTTPException(422, "Ngày dự kiến giao phải từ ngày tạo đơn trở đi.")

            details = self.repository.raw_details(db, code)
            if not details:
                raise HTTPException(422, "Đề xuất đã duyệt không có chi tiết.")
            existing = self.order_repository.orders_for_proposal(db, code)
            if existing:
                raise HTTPException(409, "Đề xuất đã sinh đơn mua. Xem các đơn mua liên kết.")
            for material in sorted({row.ma_nguyen_lieu for row in details}):
                self.repository.material(db, material, lock=True)
            self.validate_demand(db, details, proposal.ma_lich_su_du_bao, exclude_proposal=code)
            if proposal.yeu_cau_xac_nhan:
                self._validate_details(db, details, proposal.ma_lich_su_du_bao, exclude_proposal=code, action="tạo đơn mua")

            groups = defaultdict(list)
            totals = defaultdict(lambda: Decimal("0.00"))
            for row in details:
                if not row.ma_ncc:
                    raise HTTPException(422, f"Chi tiết {row.ma_chi_tiet} chưa có nhà cung cấp.")
                quantity = row.so_luong_de_xuat_kg
                price = row.don_gia_du_kien
                if quantity is None or not quantity.is_finite() or quantity <= 0:
                    raise HTTPException(422, f"Chi tiết {row.ma_chi_tiet} có số lượng không hợp lệ.")
                if price is None or not price.is_finite() or price < 0:
                    raise HTTPException(422, f"Chi tiết {row.ma_chi_tiet} có giá snapshot không hợp lệ.")
                item = {
                    "ma_nguyen_lieu": row.ma_nguyen_lieu,
                    "so_luong_mua": quantity,
                    "don_gia_vnd_kg": price,
                }
                groups[row.ma_ncc].append(item)
                totals[row.ma_ncc] += line_total(quantity, price)
                if totals[row.ma_ncc] > Decimal("9999999999999999.99"):
                    raise HTTPException(422, f"Tổng tiền đơn của {row.ma_ncc} vượt giới hạn.")

            orders = []
            for supplier_code in sorted(groups):
                model = self.order_repository.create(db, {
                    "ma_ncc": supplier_code,
                    "ma_de_xuat": code,
                    "nguoi_tao": current_user.ma_nguoi_dung,
                    "ngay_dat_hang": order_date,
                    "ngay_du_kien_giao": payload.ngay_du_kien_giao,
                    "ngay_giao_thuc_te": None,
                    "tong_tien": totals[supplier_code],
                    "trang_thai": "CHUA_DUYET",
                    "nguoi_duyet": None,
                    "thoi_gian_duyet": None,
                    "ly_do_tu_choi": None,
                })
                self.order_repository.replace_details(
                    db, model.ma_don_mua, groups[supplier_code]
                )
                orders.append(model)
            response = {
                "ma_de_xuat": code,
                "don_mua": [self.order_service._detail(db, model) for model in orders],
            }
        return response

    def adjust_approved(self, db, code, payload, current_user):
        with self._write(db):
            proposal = self.repository.get(db, code, lock=True)
            if proposal is None:
                raise HTTPException(404, "Không tìm thấy đề xuất nhập hàng.")
            if proposal.trang_thai != "DA_DUYET":
                raise HTTPException(409, "Chỉ được điều chỉnh đề xuất đã duyệt.")
            if self.order_repository.orders_for_proposal(db, code):
                raise HTTPException(409, "Đề xuất đã có đơn mua liên kết; không thể điều chỉnh số lượng.")
            old_rows = self.repository.raw_details(db, code)
            for material in sorted({r.ma_nguyen_lieu for r in old_rows} | {r.ma_nguyen_lieu for r in payload.chi_tiet}):
                self.repository.material(db, material, lock=True)
            self.validate_demand(db, payload.chi_tiet, proposal.ma_lich_su_du_bao, exclude_proposal=code)
            validated = self._validate_details(db, payload.chi_tiet, proposal.ma_lich_su_du_bao,
                exclude_proposal=code, check_price=True, action="điều chỉnh đề xuất")
            for row in old_rows:
                db.delete(row)
            db.flush()
            self.repository.add_details(db, code, [{**item, "ma_xac_nhan": item["ma_xac_nhan"],
                "trang_thai_cung_ung": item["trang_thai_cung_ung"]} for item in validated])
            from src.models.nhat_ky_hoat_dong_model import NhatKyHoatDong
            import json
            from uuid import uuid4
            db.add(NhatKyHoatDong(ma_nhat_ky="NK"+uuid4().hex[:18], ma_nguoi_dung=current_user.ma_nguoi_dung,
                hanh_dong="DIEU_CHINH_GUI_DUYET", ket_qua="THANH_CONG", module="Mua hàng",
                chuc_nang="Đề xuất nhập hàng", ma_doi_tuong=code,
                mo_ta=json.dumps({"trang_thai_cu":"DA_DUYET","trang_thai_moi":"CHO_DUYET",
                    "chi_tiet":[{"ma_nguyen_lieu":x["ma_nguyen_lieu"],"ma_ncc":x["ma_ncc"],"so_luong_de_xuat_kg":str(x["so_luong_de_xuat_kg"])} for x in validated]},ensure_ascii=False)))
            self.repository.update_workflow(db, proposal, {"trang_thai":"CHO_DUYET","nguoi_duyet":None,
                "thoi_gian_duyet":None,"ly_do_tu_choi":None,"ly_do_tu_choi_id":None,"ghi_chu_tu_choi":None})
            return self._detail(db, proposal)

    @staticmethod
    @contextmanager
    def _write(db):
        try:
            yield
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            if getattr(getattr(exc.orig, "diag", None), "constraint_name", None) == "uq_don_mua_de_xuat_ncc":
                raise HTTPException(409, "Đề xuất đã sinh đơn mua cho nhà cung cấp này.") from exc
            raise HTTPException(422, "Dữ liệu đề xuất vi phạm ràng buộc cơ sở dữ liệu.") from exc
        except SQLAlchemyError as exc:
            db.rollback()
            raise HTTPException(500, "Không thể lưu đề xuất nhập hàng.") from exc
        except Exception:
            db.rollback()
            raise
