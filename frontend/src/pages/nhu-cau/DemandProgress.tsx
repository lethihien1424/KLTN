import { useState } from "react";
import type { DemandLine } from "../../services/purchaseTypes";
import { formatNumber, number, formatDate } from "../../components/common/PurchaseUI";
import { ReceiptDetail } from "../don-mua/LichSuNhapNguyenLieuPage";

export const purchaseLabels = {
  CAN_MUA_THEM: "Cần mua thêm", DANG_XU_LY_MUA: "Đang xử lý mua",
  CHO_NHAN_HANG: "Chờ nhận hàng", DA_DAP_UNG: "Đã đáp ứng",
};
export function purchaseStatusCode(row: DemandLine): keyof typeof purchaseLabels {
  if (row.trang_thai_mua_hang) return row.trang_thai_mua_hang;
  if (number(row.so_luong_can_mua_kg) > 0) return "CAN_MUA_THEM";
  if (number(row.ton_kho_kha_dung) >= number(row.nhu_cau_con_lai_kg)) return "DA_DAP_UNG";
  return number(row.ton_kho_kha_dung) + number(row.so_luong_dang_ve) >= number(row.nhu_cau_con_lai_kg)
    ? "CHO_NHAN_HANG" : "DANG_XU_LY_MUA";
}
export const purchaseStatus = (row: DemandLine) => purchaseLabels[purchaseStatusCode(row)];
export const demandQuantity = (value: string | number) => new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 5 }).format(number(value));
export function processedSuppliers(row: DemandLine) {
  return Array.from(new Map((row.chung_tu_mua_hang ?? []).filter(doc =>
    number(doc.dang_xu_ly_kg) > 0 || number(doc.cho_nhan_kg) > 0 || number(doc.so_luong_nhan_kg) > 0,
  ).filter(doc => doc.ma_ncc).map(doc => [doc.ma_ncc!, doc.ten_ncc || doc.ma_ncc!])));
}
const documentLabels: Record<string, string> = {
  CHO_DUYET: "Chờ duyệt đề xuất", DA_DUYET: "Đã duyệt", CHUA_DUYET: "Chờ duyệt đơn",
  TU_CHOI: "Từ chối", DA_NHAN_HANG: "Đã chốt nhận", DA_HUY: "Đã hủy", HUY: "Đã hủy",
};

export default function DemandProgress({ row, canViewProposal, canViewOrder }: {
  row: DemandLine; canViewProposal: boolean; canViewOrder: boolean;
}) {
  const [receipt, setReceipt] = useState("");
  const docs = row.chung_tu_mua_hang ?? [];
  const excess = Math.max(0, Number((number(row.ton_kho_kha_dung) + number(row.so_luong_dang_ve)
    + number(row.so_luong_dang_xu_ly) - number(row.nhu_cau_con_lai_kg)).toFixed(5)));
  const displayDocs = docs.filter(doc => doc.loai !== "DE_XUAT" || !doc.da_chuyen_don);
  const link = (code: string, type: "de-xuat" | "don-mua") => (type === "de-xuat" ? canViewProposal : canViewOrder)
    ? <a className="pm-link" href={`#/${type}/${encodeURIComponent(code)}`}>{code}</a> : code;
  return <div className="demand-progress" aria-label={`Tiến độ ${row.ten_nguyen_lieu}`}>
    <h3>Tiến độ mua · {purchaseStatus(row)}</h3>
    <div className="demand-progress-table"><table>
      <thead><tr>{["Nhà cung cấp", "Đề xuất/Đơn mua", "SL đề xuất", "Đã đặt", "Đã nhận", "Còn chờ nhận", "Trạng thái"].map(label => <th key={label}>{label}</th>)}</tr></thead>
      <tbody>{displayDocs.map((doc, i) => <tr key={`${doc.loai}/${doc.ma_chung_tu}/${i}`}>
        <td>{doc.ten_ncc || doc.ma_ncc || "Chưa truy vết được NCC"}</td>
        <td>{doc.ma_de_xuat && <>{link(doc.ma_de_xuat, "de-xuat")} / </>}{link(doc.ma_chung_tu, doc.loai === "DE_XUAT" ? "de-xuat" : "don-mua")}
          <div className="pm-small">Giá chứng từ: {doc.don_gia == null ? "Chưa có giá" : `${formatNumber(doc.don_gia)} VND/kg`} · Thành tiền: {doc.thanh_tien == null ? "Chưa có giá" : `${formatNumber(doc.thanh_tien)} VND`}</div>
          {doc.lan_nhan?.map(received => <div className="pm-small" key={received.ma_phieu_nhan}>
            {canViewOrder ? <button className="pm-link" onClick={() => setReceipt(received.ma_phieu_nhan)}>{received.ma_phieu_nhap}</button> : received.ma_phieu_nhap}
            <> · {formatDate(received.ngay_nhan)} · nhập {formatNumber(received.so_luong_kg)} kg · giá {received.don_gia == null ? "chưa có" : `${formatNumber(received.don_gia)} VND/${received.don_vi}`} · thành tiền {received.thanh_tien == null ? "chưa có" : `${formatNumber(received.thanh_tien)} VND`}</>
          </div>)}
        </td>
        <td>{formatNumber(doc.loai === "DE_XUAT" ? doc.so_luong_de_xuat_kg : docs.find(p => p.loai === "DE_XUAT" && p.ma_chung_tu === doc.ma_de_xuat && p.ma_ncc === doc.ma_ncc)?.so_luong_de_xuat_kg ?? "0")}</td>
        <td>{formatNumber(doc.so_luong_dat_kg)}</td><td>{formatNumber(doc.so_luong_nhan_kg)}</td><td>{formatNumber(doc.cho_nhan_kg)}</td>
        <td>{documentLabels[doc.trang_thai] ?? doc.trang_thai}{number(doc.dang_xu_ly_kg) > 0 && <div className="pm-small">Đang xử lý {formatNumber(doc.dang_xu_ly_kg)} kg</div>}</td>
      </tr>)}
      {!displayDocs.length && <tr><td colSpan={7}>{purchaseStatusCode(row) === "DA_DAP_UNG" ? "Đáp ứng từ tồn kho" : "Chưa truy vết được chứng từ mua cho nguồn nhu cầu này."}</td></tr>}
      </tbody>
    </table></div>
    {row.da_mua_va_nhan_du && <p>Đã mua và nhận đủ theo chứng từ liên kết.</p>}
    {excess > 0 && number(row.so_luong_dang_ve) + number(row.so_luong_dang_xu_ly) > 0 &&
      <p className="pm-help">Chứng từ đang xử lý/chờ nhận vượt phần còn cần {demandQuantity(excess)} kg. Kiểm tra phân bổ trước khi tiếp tục mua.</p>}
    <p><strong>Giữ nguyên liệu:</strong> {demandQuantity(row.so_luong_dang_giu_kg ?? "0")} kg đang giữ. <strong>Sản xuất:</strong> {demandQuantity(row.so_luong_da_xuat_san_xuat_kg ?? "0")} kg đã xuất. Đã đáp ứng không có nghĩa đã sản xuất xong.</p>
    {!!row.ke_hoach_lien_quan?.length && <p className="pm-small">{row.ke_hoach_lien_quan.map(plan => `${plan.ma_ke_hoach}: cần ${formatNumber(plan.nhu_cau_kg)}, đang giữ ${formatNumber(plan.dang_giu_kg)}, đã xuất ${formatNumber(plan.da_xuat_kg)} kg${plan.da_huy === "Y" ? " (đã hủy phần chưa xuất)" : ""}`).join(" · ")}</p>}
    <details><summary>Giải thích cách tính</summary>
      <p>Nhu cầu đã chốt: {demandQuantity(row.nhu_cau_da_chot_kg ?? row.nhu_cau_con_lai_kg)} kg. Còn cần cấp: {demandQuantity(row.nhu_cau_con_lai_kg)} kg.</p>
      <p>Cần mua thêm = còn cần cấp − có thể sử dụng − hàng chờ nhận − đang xử lý mua, tối thiểu 0.</p>
      <p>Tồn tự do toàn kho: {demandQuantity(row.ton_kho_kha_dung_toan_kho_kg ?? row.ton_kho_kha_dung)} kg; đang tính cho các nhu cầu độc lập khác: {demandQuantity(row.ton_phan_bo_nguon_khac_kg ?? "0")} kg; có thể dùng cho nguồn này: {demandQuantity(row.ton_kho_kha_dung)} kg.</p>
      <p>{row.cach_tinh}</p>
      {!!row.phan_bo_ton_kho?.length && <p>Phân bổ tồn hiện tại: {row.phan_bo_ton_kho.map(item => `${item.nguon.replace("PLAN:", "Kế hoạch ")}: ${demandQuantity(item.so_luong_kg)} kg`).join(" · ")}. Đây là đối soát lượng có thể sử dụng, không tự tạo giao dịch giữ kho.</p>}
      {!docs.some(doc => number(doc.so_luong_nhan_kg) > 0) && <p>Phần tồn hiện có: chưa truy vết được phiếu nhập riêng cho nguồn nhu cầu này. Không gán NCC từ nguồn nhập khác.</p>}
      <p>Chứng từ từ chối/đóng thiếu chỉ giải phóng phần chưa thực hiện. Không cộng lượng đề xuất đã chuyển đơn lần nữa; không cộng lượng đã nhận vào hàng đang về.</p>
    </details>
    {receipt && <ReceiptDetail code={receipt} onClose={() => setReceipt("")} />}
  </div>;
}
