import { useState } from "react";
import DataTable from "../../components/common/DataTable";
import DataOrigin from "../../components/common/DataOrigin";
import { FormDrawer, LoadingState, ErrorState, useResource, formatNumber, formatDate, SearchInput, FilterSelect } from "../../components/common/PurchaseUI";
import { getStockDetail, stockLevelLabel } from "../../services/tonKhoService";

const movementNames: Record<string, string> = { NHAP: "Nhập", XUAT: "Xuất", KIEM_KE: "Kiểm kê/Điều chỉnh", TON_DAU_KY: "Số dư ban đầu của sổ kho" };
export default function StockDetailDrawer({ code, onClose }: { code: string; onClose: () => void }) {
  const [tab, setTab] = useState(0);
  const [search, setSearch] = useState("");
  const [kind, setKind] = useState("");
  const [expanded, setExpanded] = useState("");
  const resource = useResource(() => getStockDetail(code), [code]);
  const detail = resource.data;
  const stock = detail?.ton_kho;
  const movements = (detail?.giao_dich ?? []).filter(row =>
    ["NHAP", "XUAT", "TON_DAU_KY", "KIEM_KE"].includes(row.loai) &&
    (!kind || row.loai === kind) &&
    [row.ma_lien_quan, row.ma_don_ban_lien_quan].some(value =>
      (value ?? "").toLocaleLowerCase("vi").includes(search.trim().toLocaleLowerCase("vi"))));
  const quantity = (value: string) => `${formatNumber(value)} ${stock?.don_vi_do_luong ?? ""}`;
  const signedQuantity = (value: string) => `${Number(value) > 0 ? "+" : Number(value) < 0 ? "−" : ""}${quantity(String(Math.abs(Number(value))))}`;
  return <FormDrawer open title={`Chi tiết tồn kho · ${stock?.ten_nguyen_lieu ?? code}`} onClose={onClose}>
    <div className="pm-actions" role="tablist" aria-label="Chi tiết tồn kho">
      {["Thông tin tồn kho", "Lịch sử nhập–xuất", "Đơn mua liên quan"].map((label, index) =>
        <button key={label} id={`stock-tab-${index}`} role="tab" aria-selected={tab === index} aria-controls="stock-tab-panel" className={`pm-btn ${tab === index ? "primary" : ""}`} onClick={() => setTab(index)}>{label}</button>)}
    </div>
    {resource.loading ? <LoadingState /> : resource.error ? <ErrorState message={resource.error} retry={resource.refetch} /> : detail && stock && <div id="stock-tab-panel" role="tabpanel" aria-labelledby={`stock-tab-${tab}`}>
      {tab === 0 && <>
        <dl className="stock-details">
          <dt>Nguyên liệu</dt><dd>{stock.ten_nguyen_lieu} · {stock.ma_nguyen_lieu}</dd>
          <dt>Đơn vị tính</dt><dd>{stock.don_vi_do_luong}</dd>
          {([ ["Tồn hiện tại", stock.ton_kho_thuc_te], ["Đã giữ", stock.so_luong_book], ["Có thể sử dụng", stock.ton_kho_kha_dung], ["Hàng đang về", detail.hang_dang_ve] ] as const).map(([label, value]) => <div key={label} style={{ display: "contents" }}><dt>{label}</dt><dd>{formatNumber(value)} {stock.don_vi_do_luong}</dd></div>)}
          <dt>Ngày ghi nhận gần nhất</dt><dd>{formatDate(stock.ngay_ghi_nhan)}</dd>
          {detail.ngay_cap_nhat_gan_nhat && <><dt>Cập nhật gần nhất</dt><dd>{new Date(detail.ngay_cap_nhat_gan_nhat).toLocaleString("vi-VN")}</dd></>}
          <dt>Tình trạng</dt><dd>{stockLevelLabel(stock)}</dd>
        </dl>
        {Number(detail.da_giu_chua_co_nguon) !== 0 && <p className="stock-warning" role="alert">Đã giữ chưa đối soát nguồn: {formatNumber(detail.da_giu_chua_co_nguon)} {stock.don_vi_do_luong}. Số liệu cũ được giữ nguyên để kiểm tra.</p>}
        <h3>Nguyên liệu giữ theo kế hoạch</h3>
        <DataTable rows={detail.giu_theo_ke_hoach} rowKey={(r) => r.ma_ke_hoach} columns={[
          { key: "plan", label: "Kế hoạch/BOM", render: (r) => `${r.ma_ke_hoach} / ${r.ma_cong_thuc}` },
          { key: "product", label: "Sản phẩm", render: (r) => r.ten_san_pham ? `${r.ten_san_pham} · ${formatNumber(r.so_luong_san_xuat ?? 0)} sản phẩm` : "Kế hoạch cũ" },
          { key: "source", label: "Nguồn kế hoạch", render: (r) => r.ma_lich_su_du_bao ? `Dự báo ${r.ma_lich_su_du_bao}` : r.ma_don_hang ? `Đơn hàng ${r.ma_don_hang}` : "Đơn hàng" },
          { key: "required", label: "Cần theo kế hoạch", render: (r) => `${formatNumber(r.so_luong_can ?? r.so_luong_giu)} ${stock.don_vi_do_luong}` },
          { key: "held", label: "Tổng đã giữ", render: (r) => `${formatNumber(r.so_luong_giu)} ${stock.don_vi_do_luong}` },
          { key: "issued", label: "Đã xuất", render: (r) => formatNumber(r.so_luong_xuat) },
          { key: "remaining", label: "Còn giữ", render: (r) => r.da_huy === "Y" ? "Đã hủy giữ" : formatNumber(Number(r.so_luong_giu) - Number(r.so_luong_xuat)) },
          { key: "shortage", label: "Còn thiếu", render: (r) => `${formatNumber(r.so_luong_con_thieu ?? 0)} ${stock.don_vi_do_luong}` },
        ]} />
      </>}
      {tab === 1 && <>
        <p className="pm-help">Hiển thị các lần nhập, xuất đã được ghi vào sổ kho.</p>
        <div className="pm-toolbar">
          <SearchInput value={search} onChange={value => { setSearch(value); setExpanded(""); }} placeholder="Tìm theo mã liên quan" />
          <FilterSelect label="Loại giao dịch" value={kind} onChange={value => { setKind(value); setExpanded(""); }} options={[
            { value: "", label: "Tất cả" }, { value: "NHAP", label: "Nhập" }, { value: "XUAT", label: "Xuất" },
          ]} />
        </div>
        <DataTable resetPageKey={JSON.stringify([code, search, kind])} rows={movements} rowKey={(r) => r.id} columns={[
          { key: "time", label: "Ngày giờ", render: (r) => <button type="button" className="pm-link" aria-expanded={expanded === r.id} onClick={() => setExpanded(expanded === r.id ? "" : r.id)}>{new Date(r.thoi_gian).toLocaleString("vi-VN")}<div className="pm-small">{expanded === r.id ? "Ẩn chi tiết" : "Xem chi tiết"}</div></button> },
          { key: "kind", label: "Loại giao dịch", render: (r) => movementNames[r.loai] ?? r.loai },
          { key: "quantity", label: "Số lượng nhập/xuất", numeric: true, render: (r) => signedQuantity(r.so_luong) },
          { key: "after", label: "Tồn thực tế sau giao dịch", numeric: true, render: (r) => quantity(r.ton_sau) },
          { key: "ref", label: "Mã liên quan", render: (r) => r.ma_lien_quan?.trim() || "—" },
          { key: "actor", label: "Người thực hiện", render: (r) => r.ten_nguoi_thuc_hien?.trim() || "—" },
        ]} renderExpanded={r => expanded === r.id ? <tr><td colSpan={6}>
          <dl className="stock-details">
            <dt>Ngày thực tế</dt><dd>{formatDate(r.ngay_kiem_ke)}</dd>
            <dt>Tồn trước</dt><dd>{quantity(r.ton_truoc)}</dd>
            <dt>Tồn sau</dt><dd>{quantity(r.ton_sau)}</dd>
            <dt>Mã đơn bán liên quan</dt><dd>{r.ma_don_ban_lien_quan?.trim() || "—"}</dd>
            <dt>Lý do</dt><dd>{r.ly_do || "—"}</dd>
            <dt>Ghi chú</dt><dd>{r.ghi_chu || "—"}<DataOrigin value={r} /></dd>
          </dl>
        </td></tr> : null} />
      </>}
      {tab === 2 && <><p>{stock.ten_nguyen_lieu} · {stock.don_vi_do_luong}. Hàng đang về là phần chưa được chấp nhận của đơn còn mở. Đơn đã chốt không còn tính hàng chờ giao.</p><DataTable rows={detail.don_mua} rowKey={(r) => r.ma_don_mua} columns={[
        { key: "code", label: "Đơn mua", render: (r) => r.ma_don_mua },
        { key: "supplier", label: "Nhà cung cấp", render: (r) => r.ten_ncc },
        { key: "ordered", label: "Đặt", render: (r) => formatNumber(r.so_luong_mua) },
        { key: "received", label: "Thực nhận", render: (r) => formatNumber(r.so_luong_thuc_nhan) },
        { key: "pending", label: "Còn chờ giao", render: (r) => formatNumber(r.con_cho_giao) },
        { key: "date", label: "Dự kiến giao", render: (r) => formatDate(r.ngay_du_kien_giao) },
        { key: "status", label: "Trạng thái", render: (r) => ({ DA_DUYET: "Đã duyệt", DA_NHAN_HANG: "Đã nhận hàng", CHUA_DUYET: "Chưa duyệt", TU_CHOI: "Từ chối" })[r.trang_thai] ?? r.trang_thai },
      ]} /></>}
    </div>}
  </FormDrawer>;
}
