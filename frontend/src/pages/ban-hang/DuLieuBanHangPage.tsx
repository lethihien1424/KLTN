// /// D:\KLTN_final1\KLTN\frontend\src\pages\ban-hang\DuLieuBanHangPage.tsx

// import { useEffect, useRef, useState, type ChangeEvent } from "react";
// import { DeleteOutlined, DownloadOutlined, EditOutlined, EyeOutlined, FileTextOutlined, LockOutlined, ReloadOutlined, UploadOutlined } from "@ant-design/icons";
// import { useDashboardPermissions } from "../../components/dashboard/DashboardBase";
// import { exportSalesData, exportSalesTemplate, importSalesFile } from "../../services/salesFileService";
// import { formatSalesMoney, formatSalesDate, getSalesData, getSalesDetail, deleteSalesOrder,
//   type SalesList, type SalesOrderStatus, type SalesRow } from "../../services/duLieuBanHangService";
// import SharedDataTable from "../../components/common/SharedDataTable";
// import ThemMoiBanHangButton, { SalesOrderModal } from "./ThemMoiBanHangButton";

// function editBlockReason(row: SalesRow): string {
//   if (row.trang_thai_don_hang !== "CHO_GIAO_HANG") return "Đơn đã giao hàng nên không thể chỉnh sửa";
//   if (row.trang_thai_san_xuat !== "CHO_SAN_XUAT") return "Đơn đã đưa vào sản xuất nên không thể chỉnh sửa";
//   return "";
// }
// function message(cause: unknown): string { return cause instanceof Error ? cause.message : "Không thể thực hiện thao tác."; }

// export default function DuLieuBanHangPage() {
//   const { loading: permissionsLoading, can } = useDashboardPermissions();
//   const canView = can("du_lieu_ban_hang", "XEM"), canEdit = can("du_lieu_ban_hang", "SUA"),
//     canImport = can("du_lieu_ban_hang", "NHAP_FILE"), canExport = can("du_lieu_ban_hang", "XUAT_EXCEL");
//   const canDelete = can("du_lieu_ban_hang", "XOA");
//   const [detail, setDetail] = useState<SalesRow[] | null>(null);
//   const fileRef = useRef<HTMLInputElement>(null), busyRef = useRef(false);
//   const [search, setSearch] = useState(""), [query, setQuery] = useState("");
//   const [status, setStatus] = useState<SalesOrderStatus | "">("");
//   const [tuNgay, setTuNgay] = useState(""), [denNgay, setDenNgay] = useState("");
//   const invalidRange = Boolean(tuNgay && denNgay && tuNgay > denNgay);
//   const [page, setPage] = useState(1), [pageSize, setPageSize] = useState(7), [version, setVersion] = useState(0);
//   const [data, setData] = useState<SalesList>({ items: [], total: 0, page: 1, page_size: 7 });
//   const [loading, setLoading] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState(""), [notice, setNotice] = useState("");
//   const [modal, setModal] = useState<{ row: SalesRow; readOnly: boolean } | null>(null);
//   useEffect(() => {
//     const timer = window.setTimeout(() => { setQuery(search.trim()); setPage(1); }, 300);
//     return () => window.clearTimeout(timer);
//   }, [search]);
//   useEffect(() => {
//     if (permissionsLoading || !canView) return;
//     if (invalidRange) { setLoading(false); setError("Từ ngày không được sau đến ngày."); return; }
//     const controller = new AbortController(); setLoading(true); setError("");
//     getSalesData({ search: query, trangThai: status, tuNgay, denNgay }, page, pageSize, controller.signal).then(result => {
//       if (controller.signal.aborted) return;
//       if (!Array.isArray(result.items) || !Number.isInteger(result.total)) throw new Error("Danh sách trả về không hợp lệ.");
//       const lastPage = Math.max(1, Math.ceil(result.total / pageSize));
//       if (page > lastPage) { setPage(lastPage); return; }
//       setData(result);
//     }).catch(cause => { if (!controller.signal.aborted) setError(message(cause)); })
//       .finally(() => { if (!controller.signal.aborted) setLoading(false); });
//     return () => controller.abort();
//   }, [permissionsLoading, canView, query, status, tuNgay, denNgay, invalidRange, page, pageSize, version]);
//   useEffect(() => { if (!notice) return; const timer = window.setTimeout(() => setNotice(""), 6000); return () => window.clearTimeout(timer); }, [notice]);
//   useEffect(() => { if (modal && (!canView || (!modal.readOnly && !canEdit))) setModal(null); }, [canView, canEdit, modal]);
//   async function run(action: () => Promise<void>) {
//     if (busyRef.current) return;
//     busyRef.current = true; setBusy(true); setError(""); setNotice("");
//     try { await action(); } catch (cause) { setError(message(cause)); }
//     finally { busyRef.current = false; setBusy(false); }
//   }
//   function upload(event: ChangeEvent<HTMLInputElement>) {
//     const file = event.target.files?.[0]; event.target.value = "";
//     if (!file) return;
//     if (!/\.xlsx$/i.test(file.name)) { setError("Chỉ nhận file .xlsx theo template bán hàng."); return; }
//     if (!file.size || file.size > 10 * 1024 * 1024) { setError("File phải có dữ liệu và không vượt quá 10 MB."); return; }
//     void run(async () => {
//       const result = await importSalesFile(file);
//       if (!result.success) throw new Error(result.message);
//       setPage(1); setVersion(v => v + 1); setNotice(`Đã nhập ${result.imported_rows}/${result.total_rows} dòng dữ liệu.`);
//     });
//   }
//   if (permissionsLoading) return <section className="dashboard-panel bh-page">Đang kiểm tra quyền...</section>;
//   if (!canView) return <section className="dashboard-panel bh-page">Bạn chưa có quyền xem dữ liệu bán hàng.</section>;
//   return <section className="bh-page bh-card">
//     <div className="bh-page-header"><div className="bh-header-main"><span className="bh-header-icon" aria-hidden="true"><FileTextOutlined /></span><div className="bh-header-text"><h2>Dữ liệu bán hàng</h2><p>Quản lý đơn hàng và dữ liệu tiêu thụ sản phẩm.</p></div></div></div>
//     <div className="bh-card-body">
//     <div className="bh-section-head">
//       <div className="bh-section-title"><h3>Danh sách đơn hàng</h3><p>Mỗi dòng là một sản phẩm. Tổng tiền đơn hàng có thể lặp lại ở các dòng cùng mã đơn.</p></div>
//       <div className="bh-toolbar">
//         {canImport && <><button type="button" className="bh-btn" disabled={busy} onClick={() => fileRef.current?.click()}><UploadOutlined /> Upload file</button><input ref={fileRef} type="file" accept=".xlsx" hidden onChange={upload} /></>}
//         {canExport && <button type="button" className="bh-btn" disabled={busy || loading || invalidRange} onClick={() => void run(async () => { await exportSalesData({ search: query, trangThai: status, tuNgay, denNgay }); setNotice("Đã xuất Excel."); })}><DownloadOutlined /> Xuất Excel</button>}
//         <ThemMoiBanHangButton disabled={busy} onCreated={result => { setPage(1); setVersion(v => v + 1); setNotice(`Đã thêm đơn ${result.ma_don_hang}.`); }} />
//         {canImport && <button type="button" className="bh-btn" disabled={busy} onClick={() => void run(async () => { await exportSalesTemplate(); setNotice("Đã xuất template."); })}><DownloadOutlined /> Xuất template</button>}
//       </div>
//     </div>
//     <div className="bh-filters">
//       <input aria-label="Tìm kiếm đơn hàng" placeholder="Tìm mã đơn, mã SP, tên sản phẩm..." value={search} onChange={e => setSearch(e.target.value)} />
//       <select aria-label="Lọc trạng thái" value={status} onChange={e => { setStatus(e.target.value as SalesOrderStatus | ""); setPage(1); }}><option value="">Tất cả trạng thái</option><option value="CHO_GIAO_HANG">Chờ giao hàng</option><option value="DA_GIAO_HANG">Đã giao hàng</option></select>
//       <button type="button" className="bh-btn" disabled={loading || busy} onClick={() => setVersion(v => v + 1)}><ReloadOutlined /> Tải lại</button>
//     </div>
//     <div className="bh-filters" style={{flexWrap: "wrap"}}>
//       <label>Từ ngày <input type="date" aria-label="Từ ngày bán" value={tuNgay} onChange={e => { setTuNgay(e.target.value); setPage(1); }} /></label>
//       <label>Đến ngày <input type="date" aria-label="Đến ngày bán" value={denNgay} onChange={e => { setDenNgay(e.target.value); setPage(1); }} /></label>
//       <button type="button" className="bh-btn" onClick={() => { setTuNgay(""); setDenNgay(""); setStatus(""); setSearch(""); setQuery(""); setPage(1); }}>Xóa bộ lọc</button>
//     </div>
//     {notice && <div className="bh-alert success" role="status">{notice}</div>}
//     {error && <div className="bh-alert error" role="alert">{error}</div>}
//     <SharedDataTable rows={invalidRange ? [] : data.items} columns={[
//       { key: "order", title: "Mã đơn hàng", render: row => row.ma_don_hang },
//       { key: "product", title: "Sản phẩm", render: row => <><strong>{row.ten_san_pham}</strong><div className="bh-muted">{row.ma_san_pham}</div></> },
//       { key: "sale-date", title: "Ngày bán", render: row => formatSalesDate(row.ngay_ban) || "—" },
//       { key: "delivery-date", title: "Ngày giao", render: row => formatSalesDate(row.ngay_giao_hang) || "—" },
//       { key: "quantity", title: "Số lượng", align: "right", className: "bh-number", render: row => formatSalesMoney(row.so_luong) },
//       { key: "price", title: "Đơn giá", align: "right", className: "bh-number", render: row => formatSalesMoney(row.don_gia) },
//       { key: "amount", title: "Tổng tiền đơn", align: "right", className: "bh-number bh-amount", render: row => formatSalesMoney(row.thanh_tien) },
//       { key: "status", title: "Trạng thái", render: row => <span className={row.trang_thai_don_hang === "CHO_GIAO_HANG" ? "bh-status pending" : "bh-status delivered"}>{row.trang_thai_don_hang === "CHO_GIAO_HANG" ? "Chờ giao hàng" : "Đã giao hàng"}</span> },
//       { key: "actions", title: "Thao tác", align: "center", className: "bh-action-cell", render: row => <div className="bh-actions">
//         <button type="button" className="bh-icon-btn" title="Xem đơn" aria-label={`Xem đơn ${row.ma_don_hang}`} onClick={() => void run(async () => setDetail(await getSalesDetail(row.ma_don_hang)))}><EyeOutlined /></button>
//         {canEdit && (editBlockReason(row) ? <button type="button" className="bh-icon-btn locked" title={editBlockReason(row)} aria-label={editBlockReason(row)} disabled><LockOutlined /></button> : <button type="button" className="bh-icon-btn edit" title="Chỉnh sửa đơn giá" aria-label={`Chỉnh sửa đơn ${row.ma_don_hang}`} onClick={() => setModal({ row, readOnly: false })}><EditOutlined /></button>)}
//         {canDelete && <button type="button" className="bh-icon-btn" title="Xóa đơn hàng" disabled={busy} onClick={() => { if (window.confirm(`Xóa toàn bộ đơn ${row.ma_don_hang}?`)) void run(async () => { await deleteSalesOrder(row.ma_don_hang); setVersion(v => v + 1); setNotice("Đã xóa đơn hàng."); }); }}><DeleteOutlined /></button>}
//       </div> },
//     ]} rowKey={row => row.ma} total={invalidRange ? 0 : data.total} page={page} pageSize={pageSize} onPageChange={setPage} onPageSizeChange={size => { setPageSize(size); setPage(1); }} serverSide loading={loading} loadingMessage="Đang tải dữ liệu..." emptyMessage="Không có dữ liệu phù hợp." />
//     </div>
//     {detail && canView && <dialog open className="bh-dialog"><header className="bh-dialog-head"><h2>Đơn hàng {detail[0]?.ma_don_hang}</h2><button onClick={() => setDetail(null)}>Đóng</button></header><div className="bh-dialog-body"><table><thead><tr><th>Sản phẩm</th><th>Ngày bán</th><th>Ngày giao</th><th>Số lượng</th><th>Đơn giá</th><th>Trạng thái</th></tr></thead><tbody>{detail.map(row => <tr key={row.ma}><td>{row.ten_san_pham}</td><td>{formatSalesDate(row.ngay_ban)}</td><td>{formatSalesDate(row.ngay_giao_hang)}</td><td>{row.so_luong}</td><td>{formatSalesMoney(row.don_gia)}</td><td>{row.trang_thai_don_hang === "DA_GIAO_HANG" ? "Đã giao" : "Chờ giao"}</td></tr>)}</tbody></table><p>Tổng tiền đơn: {formatSalesMoney(detail[0]?.thanh_tien)}</p></div></dialog>}
//     {modal && <SalesOrderModal key={`${modal.row.ma}-${modal.readOnly}`} initial={modal.row} readOnly={modal.readOnly} onClose={() => setModal(null)} onSaved={result => { setModal(null); setVersion(v => v + 1); setNotice(`Đã cập nhật đơn ${result.ma_don_hang}.`); }} />}
//   </section>;
// }

import { useEffect, useId, useRef, useState, type ChangeEvent } from "react";
import { CloseOutlined, DownloadOutlined, FileTextOutlined, ReloadOutlined, UploadOutlined } from "@ant-design/icons";
import { useDashboardPermissions } from "../../components/dashboard/DashboardBase";
import { exportSalesData, exportSalesTemplate, importSalesFile } from "../../services/salesFileService";
import { formatSalesMoney, formatSalesDate, getSalesData, getSalesDetail, deleteSalesOrder,
  type SalesList, type SalesOrderStatus, type SalesRow } from "../../services/duLieuBanHangService";
import ActionIconButton from "../../components/common/ActionIconButton";
import SharedDataTable from "../../components/common/SharedDataTable";
import ThemMoiBanHangButton, { SalesOrderModal } from "./ThemMoiBanHangButton";

function editBlockReason(row: SalesRow): string {
  if (row.trang_thai_don_hang !== "CHO_GIAO_HANG") return "Đơn đã giao hàng nên không thể chỉnh sửa";
  if (row.trang_thai_san_xuat !== "CHO_SAN_XUAT") return "Đơn đã đưa vào sản xuất nên không thể chỉnh sửa";
  return "";
}
function message(cause: unknown): string { return cause instanceof Error ? cause.message : "Không thể thực hiện thao tác."; }

export default function DuLieuBanHangPage() {
  const { loading: permissionsLoading, can } = useDashboardPermissions();
  const canView = can("du_lieu_ban_hang", "XEM"), canEdit = can("du_lieu_ban_hang", "SUA"),
    canImport = can("du_lieu_ban_hang", "NHAP_FILE"), canExport = can("du_lieu_ban_hang", "XUAT_EXCEL");
  const canDelete = can("du_lieu_ban_hang", "XOA");
  const [detailOrderId, setDetailOrderId] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null), busyRef = useRef(false);
  const [search, setSearch] = useState(""), [query, setQuery] = useState("");
  const [status, setStatus] = useState<SalesOrderStatus | "">("");
  const [tuNgay, setTuNgay] = useState(""), [denNgay, setDenNgay] = useState("");
  const invalidRange = Boolean(tuNgay && denNgay && tuNgay > denNgay);
  const [page, setPage] = useState(1), [pageSize, setPageSize] = useState(7), [version, setVersion] = useState(0);
  const [data, setData] = useState<SalesList>({ items: [], total: 0, page: 1, page_size: 7 });
  const [loading, setLoading] = useState(false), [busy, setBusy] = useState(false), [error, setError] = useState(""), [notice, setNotice] = useState("");
  const [modal, setModal] = useState<{ row: SalesRow; readOnly: boolean } | null>(null);
  useEffect(() => {
    const timer = window.setTimeout(() => { setQuery(search.trim()); setPage(1); }, 300);
    return () => window.clearTimeout(timer);
  }, [search]);
  useEffect(() => {
    if (permissionsLoading || !canView) return;
    if (invalidRange) { setLoading(false); setError("Từ ngày không được sau đến ngày."); return; }
    const controller = new AbortController(); setLoading(true); setError("");
    getSalesData({ search: query, trangThai: status, tuNgay, denNgay }, page, pageSize, controller.signal).then(result => {
      if (controller.signal.aborted) return;
      if (!Array.isArray(result.items) || !Number.isInteger(result.total)) throw new Error("Danh sách trả về không hợp lệ.");
      const lastPage = Math.max(1, Math.ceil(result.total / pageSize));
      if (page > lastPage) { setPage(lastPage); return; }
      setData(result);
    }).catch(cause => { if (!controller.signal.aborted) setError(message(cause)); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [permissionsLoading, canView, query, status, tuNgay, denNgay, invalidRange, page, pageSize, version]);
  useEffect(() => { if (!notice) return; const timer = window.setTimeout(() => setNotice(""), 6000); return () => window.clearTimeout(timer); }, [notice]);
  useEffect(() => { if (modal && (!canView || (!modal.readOnly && !canEdit))) setModal(null); }, [canView, canEdit, modal]);
  useEffect(() => { if (!canView) setDetailOrderId(null); }, [canView]);
  async function run(action: () => Promise<void>) {
    if (busyRef.current) return;
    busyRef.current = true; setBusy(true); setError(""); setNotice("");
    try { await action(); } catch (cause) { setError(message(cause)); }
    finally { busyRef.current = false; setBusy(false); }
  }
  function upload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]; event.target.value = "";
    if (!file) return;
    if (!/\.xlsx$/i.test(file.name)) { setError("Chỉ nhận file .xlsx theo template bán hàng."); return; }
    if (!file.size || file.size > 10 * 1024 * 1024) { setError("File phải có dữ liệu và không vượt quá 10 MB."); return; }
    void run(async () => {
      const result = await importSalesFile(file);
      if (!result.success) throw new Error(result.message);
      setPage(1); setVersion(v => v + 1); setNotice(`Đã nhập ${result.imported_rows}/${result.total_rows} dòng dữ liệu.`);
    });
  }
  if (permissionsLoading) return <section className="dashboard-panel bh-page">Đang kiểm tra quyền...</section>;
  if (!canView) return <section className="dashboard-panel bh-page">Bạn chưa có quyền xem dữ liệu bán hàng.</section>;
  return <section className="bh-page bh-card">
    <div className="bh-page-header"><div className="bh-header-main"><span className="bh-header-icon" aria-hidden="true"><FileTextOutlined /></span><div className="bh-header-text"><h2>Dữ liệu bán hàng</h2><p>Quản lý đơn hàng và dữ liệu tiêu thụ sản phẩm.</p></div></div></div>
    <div className="bh-card-body">
    <div className="bh-section-head">
      <div className="bh-section-title"><h3>Danh sách đơn hàng</h3><p>Mỗi dòng là một sản phẩm. Tổng tiền đơn hàng có thể lặp lại ở các dòng cùng mã đơn.</p></div>
      <div className="bh-toolbar">
        {canImport && <><button type="button" className="bh-btn" disabled={busy} onClick={() => fileRef.current?.click()}><UploadOutlined /> Upload file</button><input ref={fileRef} type="file" accept=".xlsx" hidden onChange={upload} /></>}
        {canExport && <button type="button" className="bh-btn" disabled={busy || loading || invalidRange} onClick={() => void run(async () => { await exportSalesData({ search: query, trangThai: status, tuNgay, denNgay }); setNotice("Đã xuất Excel."); })}><DownloadOutlined /> Xuất Excel</button>}
        <ThemMoiBanHangButton disabled={busy} onCreated={result => { setPage(1); setVersion(v => v + 1); setNotice(`Đã thêm đơn ${result.ma_don_hang}.`); }} />
        {canImport && <button type="button" className="bh-btn" disabled={busy} onClick={() => void run(async () => { await exportSalesTemplate(); setNotice("Đã xuất template."); })}><DownloadOutlined /> Xuất template</button>}
      </div>
    </div>
    <div className="bh-filters">
      <input aria-label="Tìm kiếm đơn hàng" placeholder="Tìm mã đơn, mã SP, tên sản phẩm..." value={search} onChange={e => setSearch(e.target.value)} />
      <select aria-label="Lọc trạng thái" value={status} onChange={e => { setStatus(e.target.value as SalesOrderStatus | ""); setPage(1); }}><option value="">Tất cả trạng thái</option><option value="CHO_GIAO_HANG">Chờ giao hàng</option><option value="DA_GIAO_HANG">Đã giao hàng</option></select>
      <button type="button" className="bh-btn" disabled={loading || busy} onClick={() => setVersion(v => v + 1)}><ReloadOutlined /> Tải lại</button>
    </div>
    <div className="bh-filters" style={{flexWrap: "wrap"}}>
      <label>Từ ngày <input type="date" aria-label="Từ ngày bán" value={tuNgay} onChange={e => { setTuNgay(e.target.value); setPage(1); }} /></label>
      <label>Đến ngày <input type="date" aria-label="Đến ngày bán" value={denNgay} onChange={e => { setDenNgay(e.target.value); setPage(1); }} /></label>
      <button type="button" className="bh-btn" onClick={() => { setTuNgay(""); setDenNgay(""); setStatus(""); setSearch(""); setQuery(""); setPage(1); }}>Xóa bộ lọc</button>
    </div>
    {notice && <div className="bh-alert success" role="status">{notice}</div>}
    {error && <div className="bh-alert error" role="alert">{error}</div>}
    <SharedDataTable rows={invalidRange ? [] : data.items} columns={[
      { key: "order", title: "Mã đơn hàng", render: row => row.ma_don_hang },
      { key: "product", title: "Sản phẩm", render: row => <><strong>{row.ten_san_pham}</strong><div className="bh-muted">{row.ma_san_pham}</div></> },
      { key: "sale-date", title: "Ngày bán", render: row => formatSalesDate(row.ngay_ban) || "—" },
      { key: "delivery-date", title: "Ngày giao", render: row => formatSalesDate(row.ngay_giao_hang) || "—" },
      { key: "quantity", title: "Số lượng", align: "right", className: "bh-number", render: row => formatSalesMoney(row.so_luong) },
      { key: "price", title: "Đơn giá", align: "right", className: "bh-number", render: row => formatSalesMoney(row.don_gia) },
      { key: "amount", title: "Tổng tiền đơn", align: "right", className: "bh-number bh-amount", render: row => formatSalesMoney(row.thanh_tien) },
      { key: "status", title: "Trạng thái", render: row => <span className={row.trang_thai_don_hang === "CHO_GIAO_HANG" ? "bh-status pending" : "bh-status delivered"}>{row.trang_thai_don_hang === "CHO_GIAO_HANG" ? "Chờ giao hàng" : "Đã giao hàng"}</span> },
      { key: "actions", title: "Thao tác", align: "center", className: "bh-action-cell", render: row => {
        const blocked = editBlockReason(row);
        return <div className="bh-actions">
          <ActionIconButton
            action="view"
            label="Xem"
            aria-label={`Xem đơn ${row.ma_don_hang}`}
            disabled={busy}
            onClick={() => setDetailOrderId(row.ma_don_hang)}
          />
          {canEdit && (
            <ActionIconButton
              action={blocked ? "lock" : "edit"}
              label={blocked || "Sửa"}
              aria-label={blocked || `Sửa đơn ${row.ma_don_hang}`}
              disabled={busy || Boolean(blocked)}
              onClick={() => setModal({ row, readOnly: false })}
            />
          )}
          {canDelete && (
            <ActionIconButton
              action="delete"
              label="Xóa"
              aria-label={`Xóa đơn ${row.ma_don_hang}`}
              disabled={busy}
              onClick={() => {
                if (!window.confirm(`Xóa toàn bộ đơn ${row.ma_don_hang}?`)) return;
                void run(async () => {
                  await deleteSalesOrder(row.ma_don_hang);
                  setVersion(value => value + 1);
                  setNotice("Đã xóa đơn hàng.");
                });
              }}
            />
          )}
        </div>;
      } },
    ]} rowKey={row => row.ma} total={invalidRange ? 0 : data.total} page={page} pageSize={pageSize} onPageChange={setPage} onPageSizeChange={size => { setPageSize(size); setPage(1); }} serverSide loading={loading} loadingMessage="Đang tải dữ liệu..." emptyMessage="Không có dữ liệu phù hợp." />
    </div>
    {detailOrderId && (
      <SalesOrderDetail
        key={detailOrderId}
        orderId={detailOrderId}
        onClose={() => setDetailOrderId(null)}
      />
    )}
    {modal && <SalesOrderModal key={`${modal.row.ma}-${modal.readOnly}`} initial={modal.row} readOnly={modal.readOnly} onClose={() => setModal(null)} onSaved={result => { setModal(null); setVersion(v => v + 1); setNotice(`Đã cập nhật đơn ${result.ma_don_hang}.`); }} />}
  </section>;
}

function SalesOrderDetail({ orderId, onClose }: { orderId: string; onClose: () => void }) {
  const dialogRef = useRef<HTMLDialogElement>(null);
  const headingId = useId();
  const [rows, setRows] = useState<SalesRow[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const dialog = dialogRef.current;
    if (dialog && !dialog.open) dialog.showModal();
    return () => {
      if (dialog?.open) dialog.close();
    };
  }, []);

  useEffect(() => {
    let active = true;
    getSalesDetail(orderId)
      .then(result => {
        if (!Array.isArray(result)) throw new Error("Chi tiết đơn trả về không hợp lệ.");
        if (active) setRows(result);
      })
      .catch(cause => {
        if (active) setError(message(cause));
      });
    return () => { active = false; };
  }, [orderId]);

  return (
    <dialog
      ref={dialogRef}
      className="bh-dialog"
      aria-labelledby={headingId}
      onCancel={event => { event.preventDefault(); onClose(); }}
    >
      <header className="bh-dialog-head">
        <div>
          <h2 id={headingId}>Thông tin đơn hàng</h2>
          <p>{orderId}</p>
        </div>
        <button type="button" className="bh-close" aria-label="Đóng" onClick={onClose}>
          <CloseOutlined aria-hidden="true" />
        </button>
      </header>
      <div className="bh-dialog-body" aria-busy={!rows && !error}>
        {error ? (
          <p className="bh-alert error" role="alert">{error}</p>
        ) : rows === null ? (
          <p role="status">Đang tải chi tiết đơn hàng...</p>
        ) : rows.length === 0 ? (
          <p>Không tìm thấy sản phẩm trong đơn hàng này.</p>
        ) : (
          <>
            <div className="shared-table-card">
              <div className="shared-table-scroll">
                <table className="shared-table">
                  <thead>
                    <tr>
                      <th scope="col">Sản phẩm</th>
                      <th scope="col">Ngày bán</th>
                      <th scope="col">Ngày giao</th>
                      <th scope="col">Số lượng</th>
                      <th scope="col">Đơn giá</th>
                      <th scope="col">Trạng thái</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map(row => (
                      <tr key={row.ma}>
                        <td>
                          <strong>{row.ten_san_pham}</strong>
                          <div className="bh-muted">{row.ma_san_pham}</div>
                        </td>
                        <td>{formatSalesDate(row.ngay_ban) || "—"}</td>
                        <td>{formatSalesDate(row.ngay_giao_hang) || "—"}</td>
                        <td>{formatSalesMoney(row.so_luong)}</td>
                        <td>{formatSalesMoney(row.don_gia)}</td>
                        <td>{row.trang_thai_don_hang === "DA_GIAO_HANG" ? "Đã giao hàng" : "Chờ giao hàng"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
            <p>Tổng tiền đơn <strong className="bh-amount">{formatSalesMoney(rows[0].thanh_tien)} ₫</strong></p>
          </>
        )}
      </div>
      <footer className="bh-dialog-foot">
        <button type="button" className="bh-btn" onClick={onClose}>Đóng</button>
      </footer>
    </dialog>
  );
}
