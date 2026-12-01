import { useEffect, useState } from "react";
import { useAuth } from "../../auth/AuthContext";
import DataTable from "../../components/common/DataTable";
import { FormDrawer, Field, Feedback, LoadingState, ErrorState, useResource, useMutation, formatNumber, ConfirmDialog } from "../../components/common/PurchaseUI";
import { createForecastPlan, listProductionForecasts, listStockPlans, stockPlanAction, getReservationHistory, type StockPlan } from "../../services/tonKhoService";
import { productStatusLabels } from "../../services/sanPhamService";

export default function StockProductionDrawer({ forecast = "", onClose, onChanged = () => {} }: { forecast?: string; onClose: () => void; onChanged?: () => void }) {
  const { can } = useAuth();
  const plans = useResource(listStockPlans);
  const mutation = useMutation();
  const [selected, setSelected] = useState<StockPlan | null>(null);
  const [quantities, setQuantities] = useState<Record<string, string>>({});
  const [requestId, setRequestId] = useState("");
  const [note, setNote] = useState("");
  const [pending, setPending] = useState<{ plan: StockPlan; action: "giu" | "huy" } | null>(null);
  const [reserveQuantities, setReserveQuantities] = useState<Record<string, string>>({});
  const [expanded, setExpanded] = useState("");
  const [creating, setCreating] = useState(!!forecast);
  const [source, setSource] = useState(forecast);
  const [product, setProduct] = useState("");
  const [quantity, setQuantity] = useState("");
  const [notice, setNotice] = useState("");
  const forecasts = useResource(() => creating ? listProductionForecasts() : Promise.resolve([]), [creating]);
  const sourceProducts = forecasts.data?.find(run => run.ma_lich_su_du_bao === source)?.san_pham ?? [];
  const selectedProduct = sourceProducts.find(row => row.ma_san_pham === product);
  const refresh = () => { plans.refetch(); onChanged(); };
  useEffect(() => { const focused = () => { plans.refetch(); if (creating) forecasts.refetch(); onChanged(); }; window.addEventListener("focus", focused); return () => window.removeEventListener("focus", focused); }, [creating]);
  const shortage = (line: StockPlan["chi_tiet"][number]) => Number(line.so_luong_con_thieu ?? 0);
  const physicalShortage = (line: StockPlan["chi_tiet"][number]) => Number(line.so_luong_thieu_thuc_te ?? Math.max(0, shortage(line) - Number(line.ton_kha_dung ?? 0)));
  const materialState = (plan: StockPlan) => {
    if (plan.loi_bom) return plan.loi_bom;
    if (plan.chi_tiet.some(line => line.da_huy === "Y")) return "Đã hủy phần giữ";
    const missing = plan.chi_tiet.filter(line => physicalShortage(line) > 0);
    if (missing.length) return `Thiếu thực tế: ${missing.map(line => `${line.ten_nguyen_lieu} ${formatNumber(physicalShortage(line))} ${line.don_vi_do_luong}`).join("; ")}`;
    if (plan.chi_tiet.some(line => shortage(line) > 0)) return plan.chi_tiet.some(line => Number(line.so_luong_giu) > 0) ? "Kho đủ · Chưa giữ đủ" : "Kho đủ · Chưa giữ";
    return plan.chi_tiet.length && plan.chi_tiet.every(line => Number(line.so_luong_xuat) >= Number(line.so_luong_can ?? line.so_luong_giu)) ? "Đã xuất đủ nguyên liệu" : "Đã giữ đủ";
  };
  const openReserve = (plan: StockPlan) => {
    setReserveQuantities(Object.fromEntries(plan.chi_tiet.map(line => [line.ma_nguyen_lieu, line.co_the_giu ?? "0"])));
    mutation.setError(""); setPending({ plan, action: "giu" });
  };
  return <>
    <FormDrawer open title="Nguyên liệu cho sản xuất" onClose={onClose} busy={mutation.busy}>
      <p className="pm-help">Giữ nguyên liệu theo phần kế hoạch còn thiếu và tồn khả dụng. Có thể giữ một phần, sau khi nhận hàng quay lại giữ tiếp. Nhận hàng không tự giữ nguyên liệu; giữ chưa làm giảm tồn thực tế.</p>
      <div className="pm-actions"><button className="pm-btn" disabled={mutation.busy} onClick={refresh}>Làm mới kế hoạch và tồn kho</button>
        {can("TON_KHO_UPDATE") && <button className="pm-btn primary" disabled={mutation.busy} onClick={() => setCreating(value => !value)}>{creating ? "Đóng lập kế hoạch" : "+ Lập kế hoạch từ dự báo"}</button>}</div>
      {creating && <form className="pm-form" onSubmit={event => { event.preventDefault(); void mutation.run(async () => {
        if (!can("TON_KHO_UPDATE")) throw new Error("Bạn chưa có quyền lập kế hoạch và giữ nguyên liệu.");
        if (!selectedProduct || selectedProduct.trang_thai !== "DANG_KINH_DOANH" || !selectedProduct.co_the_lap_ke_hoach)
          throw new Error(selectedProduct?.ly_do_khong_the_lap || "Chọn sản phẩm đang kinh doanh và chưa có kế hoạch trong lần dự báo này.");
        const result = await createForecastPlan({ ma_lich_su_du_bao: source, ma_san_pham: product, so_luong: Number(quantity) });
        setCreating(false); setProduct(""); setQuantity(""); setExpanded(result.ma_ke_hoach);
        setNotice(`Đã lập kế hoạch ${result.ma_ke_hoach} cho ${result.ten_san_pham}. Chưa giữ hoặc xuất nguyên liệu.`); refresh();
      }); }}>
        <h3>Lập kế hoạch từ dự báo</h3>
        {forecasts.loading ? <LoadingState /> : forecasts.error ? <ErrorState message={forecasts.error} retry={forecasts.refetch} /> : <>
          <Field label="Lần dự báo nguồn"><select required value={source} onChange={event => { setSource(event.target.value); setProduct(""); setQuantity(""); }}>
            <option value="">Chọn lần dự báo</option>{forecasts.data?.map(run => <option key={run.ma_lich_su_du_bao} value={run.ma_lich_su_du_bao}>{run.ma_lich_su_du_bao} · {new Date(run.thoi_gian_chay).toLocaleString("vi-VN")}</option>)}
          </select></Field>
          <Field label="Sản phẩm cần sản xuất"><select required value={product} onChange={event => { setProduct(event.target.value); setQuantity(String(sourceProducts.find(row => row.ma_san_pham === event.target.value)?.so_luong_du_bao ?? "")); }}>
            <option value="">Chọn sản phẩm</option>{sourceProducts.map(row => <option key={row.ma_san_pham} value={row.ma_san_pham}
              disabled={row.trang_thai !== "DANG_KINH_DOANH" || !row.co_the_lap_ke_hoach || !!row.ma_ke_hoach}>
              {row.ten_san_pham} · {productStatusLabels[row.trang_thai] ?? "Trạng thái không hợp lệ"} · Dự báo {formatNumber(row.so_luong_du_bao)}{row.ma_ke_hoach ? ` · Đã có kế hoạch ${row.ma_ke_hoach}` : ""}{row.ly_do_khong_the_lap ? ` · ${row.ly_do_khong_the_lap}` : ""}
            </option>)}
          </select></Field>
          {selectedProduct?.ly_do_khong_the_lap && <p role="status" className="pm-help">{selectedProduct.ly_do_khong_the_lap}</p>}
          <Field label="Số lượng cần sản xuất"><input required type="number" min="1" max="2147483647" step="1" value={quantity} onChange={event => setQuantity(event.target.value)} /></Field>
          <p className="pm-small">Mỗi sản phẩm chỉ lập một kế hoạch trong cùng lần dự báo. Lượng nguyên liệu theo BOM được chốt khi lập kế hoạch.</p>
          {!forecasts.data?.length && <p role="status">Chưa có kết quả dự báo thành công để lập kế hoạch.</p>}
        </>}
        <button className="pm-btn primary" disabled={mutation.busy || forecasts.loading || !!forecasts.error || !source || !product || !quantity || selectedProduct?.trang_thai !== "DANG_KINH_DOANH" || !selectedProduct.co_the_lap_ke_hoach}>Lưu kế hoạch sản xuất</button>
      </form>}
      <Feedback error={selected || pending ? "" : mutation.error} success={notice || mutation.success} />
      {plans.loading ? <LoadingState /> : plans.error ? <ErrorState message={plans.error} retry={plans.refetch} /> : <DataTable rows={plans.data ?? []} rowKey={(r) => r.ma_ke_hoach} columns={[
        { key: "plan", label: "Kế hoạch", render: (r) => r.ma_ke_hoach },
        { key: "product", label: "Sản phẩm", render: (r) => `${r.ten_san_pham} · ${r.so_luong}` },
        { key: "source", label: "Nguồn", render: r => r.ma_lich_su_du_bao ? `Dự báo ${r.ma_lich_su_du_bao}` : r.ma_don_hang ? `Đơn hàng ${r.ma_don_hang}` : "Đơn hàng" },
        { key: "state", label: "Nguyên liệu", render: materialState },
        { key: "actions", label: "Thao tác", render: (r) => <div className="pm-actions">
          <button className="pm-btn" onClick={() => setExpanded(value => value === r.ma_ke_hoach ? "" : r.ma_ke_hoach)}>Chi tiết nguyên liệu</button>
          {!r.loi_bom && !r.chi_tiet.some(line => line.da_huy === "Y") && (!r.chi_tiet.length || r.chi_tiet.some(line => shortage(line) > 0)) && r.trang_thai === "CHO_SAN_XUAT" && <button className="pm-btn" disabled={mutation.busy || !can("TON_KHO_UPDATE")} onClick={() => openReserve(r)}>{r.chi_tiet.some(line => Number(line.so_luong_giu) > 0) ? "Giữ tiếp phần còn thiếu" : "Giữ theo BOM"}</button>}
          {r.chi_tiet.some((l) => l.da_huy !== "Y" && Number(l.so_luong_giu) > Number(l.so_luong_xuat)) && <>
            <button className="pm-btn" disabled={mutation.busy || !can("TON_KHO_UPDATE")} onClick={() => { setSelected(r); setRequestId(crypto.randomUUID()); setNote(""); setQuantities(Object.fromEntries(r.chi_tiet.map((l) => [l.ma_nguyen_lieu, String(Number(l.so_luong_giu) - Number(l.so_luong_xuat))]))); mutation.setError(""); }}>Xuất nguyên liệu</button>
            <button className="pm-btn" disabled={mutation.busy || !can("TON_KHO_UPDATE")} onClick={() => setPending({ plan: r, action: "huy" })}>Hủy giữ còn lại</button>
          </>}
        </div> },
      ]} renderExpanded={r => expanded === r.ma_ke_hoach ? <tr><td colSpan={5}>
        <h3>Nguyên liệu cho {r.ma_ke_hoach} · {r.ten_san_pham}</h3>
        <DataTable rows={r.chi_tiet} rowKey={line => line.ma_nguyen_lieu} columns={[
          { key: "material", label: "Nguyên liệu", render: line => `${line.ten_nguyen_lieu} (${line.don_vi_do_luong})` },
          { key: "need", label: "Cần theo BOM", render: line => formatNumber(line.so_luong_can ?? line.so_luong_giu) },
          { key: "held", label: "Tổng đã giữ", render: line => formatNumber(line.so_luong_giu) },
          { key: "issued", label: "Đã xuất", render: line => formatNumber(line.so_luong_xuat) },
          { key: "current", label: "Đang giữ", render: line => formatNumber(line.da_huy === "Y" ? 0 : Number(line.so_luong_giu) - Number(line.so_luong_xuat)) },
          { key: "missing", label: "Chưa giữ", render: line => formatNumber(shortage(line)) },
          { key: "physical-missing", label: "Thiếu thực tế", render: line => formatNumber(physicalShortage(line)) },
          { key: "available", label: "Kho khả dụng", render: line => formatNumber(line.ton_kha_dung ?? 0) },
        ]} />
        <ReservationHistory key={r.ma_ke_hoach} plan={r} revision={plans.data} />
      </td></tr> : null} />}
    </FormDrawer>
    <ConfirmDialog open={Boolean(pending)} title={pending?.action === "giu" ? "Xác nhận giữ nguyên liệu" : "Xác nhận hủy phần giữ"} busy={mutation.busy} onClose={() => setPending(null)} onConfirm={() => void mutation.run(async () => {
      if (!pending) return;
      const result = await stockPlanAction(pending.plan.ma_ke_hoach, pending.action,
        pending.action === "giu" && pending.plan.chi_tiet.length ? { chi_tiet: pending.plan.chi_tiet.map(line => ({ ma_nguyen_lieu: line.ma_nguyen_lieu, so_luong: reserveQuantities[line.ma_nguyen_lieu] || "0" })) } : undefined);
      setNotice(result.message); setPending(null); refresh();
    })} confirmDisabled={pending?.action === "giu" && !!pending.plan.chi_tiet.length && !Object.values(reserveQuantities).some(value => Number(value) > 0)}>
      <p>Kế hoạch {pending?.plan.ma_ke_hoach} · {pending?.plan.ten_san_pham}.</p>
      <p>{pending?.action === "giu" ? "Chọn lượng giữ thêm, không vượt phần còn thiếu và tồn khả dụng. Có thể giữ một phần; tồn thực tế chưa giảm." : "Giải phóng toàn bộ phần chưa xuất của kế hoạch. Phần đã xuất vẫn được lưu trong lịch sử."}</p>
      {pending?.action === "giu" && pending.plan.chi_tiet.map(line => <Field key={line.ma_nguyen_lieu} label={`Giữ thêm ${line.ten_nguyen_lieu} (${line.don_vi_do_luong})`}>
        <p className="pm-small">Cần {formatNumber(line.so_luong_can ?? line.so_luong_giu)} · Đã giữ {formatNumber(line.so_luong_giu)} · Còn thiếu {formatNumber(shortage(line))} · Kho khả dụng {formatNumber(line.ton_kha_dung ?? 0)}</p>
        <input aria-label={`Giữ thêm ${line.ten_nguyen_lieu} (${line.don_vi_do_luong})`} type="number" min="0" max={line.co_the_giu ?? "0"} step="0.01" value={reserveQuantities[line.ma_nguyen_lieu] ?? "0"}
          onChange={event => setReserveQuantities(current => ({ ...current, [line.ma_nguyen_lieu]: event.target.value }))} />
      </Field>)}
      <Feedback error={mutation.error} success="" />
    </ConfirmDialog>
    <FormDrawer open={Boolean(selected)} title={`Xuất nguyên liệu · ${selected?.ma_ke_hoach ?? ""}`} busy={mutation.busy} onClose={() => setSelected(null)} footer={<button className="pm-btn primary" form="stock-issue-form" type="submit" disabled={mutation.busy || !can("TON_KHO_UPDATE")}>Xác nhận xuất kho</button>}>
      <form id="stock-issue-form" className="pm-form" onSubmit={(event) => { event.preventDefault(); void mutation.run(async () => {
        if (!selected) return;
        await stockPlanAction(selected.ma_ke_hoach, "xuat", { request_id: requestId, ghi_chu: note || null,
          chi_tiet: selected.chi_tiet.map((l) => ({ ma_nguyen_lieu: l.ma_nguyen_lieu, so_luong: quantities[l.ma_nguyen_lieu] })) });
        setSelected(null); refresh();
      }, "Đã xuất nguyên liệu sản xuất."); }}>
        <p>Tồn thực tế chỉ giảm khi xác nhận. Nhập 0 cho nguyên liệu chưa xuất trong đợt này.</p>
        {selected?.chi_tiet.map((l) => <Field key={l.ma_nguyen_lieu} label={`${l.ten_nguyen_lieu} · còn giữ ${formatNumber(Number(l.so_luong_giu) - Number(l.so_luong_xuat))} ${l.don_vi_do_luong}`}>
          <input aria-label={`Thực xuất ${l.ma_nguyen_lieu}`} type="number" min="0" max={Number(l.so_luong_giu) - Number(l.so_luong_xuat)} step="0.01" required value={quantities[l.ma_nguyen_lieu] ?? "0"} onChange={(e) => { setQuantities({ ...quantities, [l.ma_nguyen_lieu]: e.target.value }); setRequestId(crypto.randomUUID()); }} />
        </Field>)}
        <Field label="Ghi chú"><textarea maxLength={2000} value={note} onChange={(e) => { setNote(e.target.value); setRequestId(crypto.randomUUID()); }} /></Field>
        <Feedback error={mutation.error} success="" />
      </form>
    </FormDrawer>
  </>;
}

function ReservationHistory({ plan, revision }: { plan: StockPlan; revision: unknown }) {
  const history = useResource(() => getReservationHistory(plan.ma_ke_hoach), [plan.ma_ke_hoach, revision]);
  return <>
    <h4>Lịch sử giữ nguyên liệu</h4>
    {history.loading ? <LoadingState /> : history.error ? <ErrorState message={history.error} retry={history.refetch} /> : <DataTable rows={history.data ?? []} rowKey={r => r.id} columns={[
      { key: "time", label: "Ngày giờ", render: r => new Date(r.thoi_gian).toLocaleString("vi-VN") },
      { key: "material", label: "Nguyên liệu", render: r => plan.chi_tiet.find(line => line.ma_nguyen_lieu === r.ma_nguyen_lieu)?.ten_nguyen_lieu ?? r.ma_nguyen_lieu },
      { key: "kind", label: "Thao tác", render: r => r.loai === "HUY_GIU" ? "Hủy giữ" : "Giữ / Giữ thêm" },
      { key: "quantity", label: "Thay đổi đã giữ", render: r => {
        const delta = Number(r.giu_sau) - Number(r.giu_truoc);
        const unit = plan.chi_tiet.find(line => line.ma_nguyen_lieu === r.ma_nguyen_lieu)?.don_vi_do_luong ?? "";
        return `${delta > 0 ? "+" : delta < 0 ? "−" : ""}${formatNumber(Math.abs(delta))} ${unit}`;
      } },
      { key: "held", label: "Đã giữ trong kho trước → sau", render: r => `${formatNumber(r.giu_truoc)} → ${formatNumber(r.giu_sau)}` },
      { key: "actor", label: "Người thực hiện", render: r => r.ten_nguoi_thuc_hien?.trim() || "—" },
      { key: "note", label: "Ghi chú", render: r => r.ghi_chu || r.ly_do || "—" },
    ]} />}
  </>;
}
