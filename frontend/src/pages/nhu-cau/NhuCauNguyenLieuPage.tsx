import { useEffect, useMemo, useRef, useState } from "react";
import { useAuth } from "../../auth/AuthContext";
import { navigate } from "../../routes/navigation";
import DataTable from "../../components/common/DataTable";
import {
  PageHeader, SummaryCard, SearchInput, FilterSelect, Field, LoadingState,
  ErrorState, EmptyState, Feedback, ConfirmDialog, useResource, useMutation,
  formatNumber, number, formatDate,
} from "../../components/common/PurchaseUI";
import { api, queryString } from "../../services/apiClient";
import type { LichSuDuBao } from "../../services/duBaoService";
import { createProposal, previewProposal } from "../../services/deXuatService";
import type { Demand, DemandLine, Suggestion, Suggestions } from "../../services/purchaseTypes";
import ForecastDetailDrawer from "./ForecastDetailDrawer";
import SupplyConfirmationDrawer from "../goi-y/SupplyConfirmationDrawer";
import SupplyConfirmationAction from "../goi-y/SupplyConfirmationAction";
import SupplyConfirmationNotice from "../goi-y/SupplyConfirmationNotice";
import StockProductionDrawer from "../ton-kho/StockProductionDrawer";
import SupplierAllocationEditor from "./SupplierAllocationEditor";
import DemandProgress, { purchaseStatus, purchaseStatusCode, purchaseLabels, processedSuppliers, demandQuantity } from "./DemandProgress";
import { allocatedCents, allocationErrors, canAllocateSupplier, confirmedAvailable, quantityCents, quantityText, type SupplierAllocation } from "../../services/purchaseAllocation";
import "./demandPurchase.css";
import { canDraftWithSupplier, confirmationAction, draftSupplyConsent, supplierSupplyStatus, supplyStatusText, SUPPLY_CONFIRMATION_REQUIRED, withSavedConfirmation } from "../../services/supplyStatus";

type PurchaseLine = DemandLine & {
  suppliers: Suggestion[];
  suggested: string;
  warning: string | null;
};
type PurchaseDemand = Omit<Demand, "chi_tiet"> & { chi_tiet: PurchaseLine[] };

export default function NhuCauNguyenLieuPage({ forecast = "" }: { forecast?: string }) {
  const { can } = useAuth();
  const canCreate = can("DE_XUAT_NHAP_HANG_CREATE");
  const canSuggest = can("GOI_Y_NHA_CUNG_CAP_VIEW");
  const canConfirmSupply = can("goi_y_nha_cung_cap:XAC_NHAN");
  const [selected, setSelected] = useState(forecast);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("ALL");
  const [detailCode, setDetailCode] = useState("");
  const [suppliers, setSuppliers] = useState<Record<string, string>>({});
  const [allocations, setAllocations] = useState<Record<string, SupplierAllocation[]>>({});
  const [checked, setChecked] = useState<Set<string>>(new Set());
  const [expanded, setExpanded] = useState<Set<string>>(new Set());
  const [confirm, setConfirm] = useState(false);
  const [confirmingSupply, setConfirmingSupply] = useState<{
    row: PurchaseLine; supplier: Suggestion; forecast: string; qty: string;
  } | null>(null);
  const [supplyResult, setSupplyResult] = useState("");
  const [production, setProduction] = useState(false);
  const defaultApplied = useRef(false);
  const selectAllRef = useRef<HTMLInputElement>(null);
  const [clock, setClock] = useState(Date.now());
  useEffect(() => { const tick = setInterval(() => setClock(Date.now()), 1000); return () => clearInterval(tick); }, []);
  const mutation = useMutation();
  const history = useResource(() => api<LichSuDuBao[]>("/nhu-cau-nguyen-lieu/lich-su"), []);

  useEffect(() => {
    if (defaultApplied.current || history.loading || history.error) return;
    defaultApplied.current = true;
    if (selected) return;
    const latest = history.data?.find(run => run.trang_thai === "THANH_CONG");
    if (latest) setSelected(latest.ma_lich_su_du_bao);
  }, [history.data, history.loading, history.error, selected]);

  const resource = useResource<PurchaseDemand | null>(async () => {
    if (!selected) return null;
    if (canCreate) {
      // Demand and supplier quantities come from the same server calculation.
      const result = await previewProposal(selected, []);
      const demand = result.nhu_cau;
      if (result.ma_lich_su_du_bao !== selected || demand?.ma_lich_su_du_bao !== selected)
        throw new Error("Nhu cầu trả về không khớp lần dự báo đã chọn. Vui lòng tải lại.");
      const suggestions = new Map(result.chi_tiet.map(row => [row.ma_nguyen_lieu, row]));
      return { ...demand, chi_tiet: demand.chi_tiet.map(row => {
        const suggestion = suggestions.get(row.ma_nguyen_lieu);
        return { ...row, suppliers: suggestion?.nha_cung_cap ?? [],
          suggested: suggestion?.ma_ncc_de_xuat ?? "", warning: suggestion?.canh_bao ?? null };
      }) };
    }
    const demand = await api<Demand>(`/nhu-cau-nguyen-lieu/${encodeURIComponent(selected)}`);
    if (demand.ma_lich_su_du_bao !== selected)
      throw new Error("Nhu cầu trả về không khớp lần dự báo đã chọn.");
    const lines = await Promise.all(demand.chi_tiet.map(async row => {
      let choices: Suggestion[] = [];
      let warning: string | null = null;
      if (canSuggest && number(row.so_luong_can_mua_kg) > 0) {
        try {
          const result = await api<Suggestions>(`/goi-y-nha-cung-cap${queryString({
            ma_nguyen_lieu: row.ma_nguyen_lieu, so_luong_can_mua: row.so_luong_can_mua_kg,
            ma_lich_su_du_bao: selected,
          })}`);
          choices = result.nha_cung_cap;
        } catch {
          warning = "Không tải được gợi ý nhà cung cấp. Vui lòng tính lại.";
        }
      }
      return { ...row, suppliers: choices, suggested: choices.find(canDraftWithSupplier)?.ma_ncc ?? "", warning };
    }));
    return { ...demand, chi_tiet: lines };
  }, [selected, canCreate, canSuggest]);

  const ready = !!selected && !resource.loading && !resource.error && resource.data?.ma_lich_su_du_bao === selected;
  const allRows = ready ? resource.data?.chi_tiet ?? [] : [];
  const supplierFor = (row: PurchaseLine) => row.suppliers.find(item => item.ma_ncc === (suppliers[row.ma_nguyen_lieu] ?? row.suggested));
  const eligible = (row: PurchaseLine) => number(row.so_luong_can_mua_kg) > 0 && (
    allocations[row.ma_nguyen_lieu] !== undefined ? allocations[row.ma_nguyen_lieu].length > 0 : canDraftWithSupplier(supplierFor(row))
  );
  const errorsFor = (row: PurchaseLine) => allocations[row.ma_nguyen_lieu] !== undefined
    ? allocationErrors(allocations[row.ma_nguyen_lieu], row.suppliers, row.so_luong_can_mua_kg) : [];
  const detailsFor = (row: PurchaseLine) => allocations[row.ma_nguyen_lieu] ?? [{
    ma_ncc: supplierFor(row)?.ma_ncc ?? "", quantity: row.so_luong_can_mua_kg,
  }];
  const rows = useMemo(() => allRows.filter(row =>
    (filter === "ALL" || purchaseStatusCode(row) === filter) &&
    `${row.ma_nguyen_lieu} ${row.ten_nguyen_lieu}`.toLowerCase().includes(search.toLowerCase()),
  ), [resource.data, ready, filter, search]);
  // Select all applies to the filtered list, including its other pages.
  const eligibleRows = rows.filter(eligible);
  const selectedRows = allRows.filter(row => checked.has(row.ma_nguyen_lieu) && eligible(row));
  const selectedValid = selectedRows.every(row => errorsFor(row).length === 0);
  const selectedSuppliers = selectedRows.flatMap(row => detailsFor(row).map(line => row.suppliers.find(item => item.ma_ncc === line.ma_ncc)));
  useEffect(() => {
    const sync = () => resource.refetch();
    const visible = () => { if (document.visibilityState === "visible") sync(); };
    window.addEventListener("focus", sync); document.addEventListener("visibilitychange", visible);
    return () => { window.removeEventListener("focus", sync); document.removeEventListener("visibilitychange", visible); };
  }, [selected, canCreate, canSuggest]);
  const allChecked = eligibleRows.length > 0 && eligibleRows.every(row => checked.has(row.ma_nguyen_lieu));
  const someChecked = eligibleRows.some(row => checked.has(row.ma_nguyen_lieu));
  useEffect(() => {
    if (selectAllRef.current) selectAllRef.current.indeterminate = someChecked && !allChecked;
  }, [someChecked, allChecked, ready]);

  useEffect(() => {
    if (!ready) return;
    // A new confirmation can make a previously selected quantity insufficient.
    // Preserve valid selections and remove invalid ones rather than restoring them later.
    const validCodes = new Set(allRows.filter(eligible).map(row => row.ma_nguyen_lieu));
    setChecked(current => {
      const next = new Set([...current].filter(code => validCodes.has(code)));
      return next.size === current.size ? current : next;
    });
  }, [resource.data, ready, suppliers, allocations, clock]);

  const openSupplyConfirmation = (row: PurchaseLine, allocatedSupplier?: Suggestion, allocatedQty?: string) => {
    const supplier = allocatedSupplier ?? supplierFor(row);
    if (!ready || !supplier || (!canConfirmSupply && !confirmationAction(supplier, allocatedQty ?? row.so_luong_can_mua_kg, selected).view)) return;
    // Keep the user's supplier even if new evidence changes the ranking.
    setSuppliers(current => {
      const next = { ...current, [row.ma_nguyen_lieu]: supplier.ma_ncc };
      allRows.filter(item => checked.has(item.ma_nguyen_lieu)).forEach(item => {
        next[item.ma_nguyen_lieu] = current[item.ma_nguyen_lieu] ?? item.suggested;
      });
      return next;
    });
    setSupplyResult("");
    setConfirmingSupply({ row, supplier, forecast: selected, qty: allocatedQty ?? row.so_luong_can_mua_kg });
  };
  const clearSelection = () => {
    setChecked(new Set()); setSuppliers({}); setExpanded(new Set()); setConfirm(false);
    setConfirmingSupply(null); setSupplyResult(""); setAllocations({});
    mutation.setError(""); mutation.setSuccess("");
  };
  const changeForecast = (code: string) => {
    clearSelection(); setDetailCode(""); setSelected(code);
  };
  const refresh = () => { clearSelection(); resource.refetch(); };
  const toggle = (code: string, value: boolean) => setChecked(current => {
    const next = new Set(current);
    if (value) next.add(code); else next.delete(code);
    return next;
  });
  const changeSupplier = (row: PurchaseLine, code: string) => {
    setSuppliers(current => ({ ...current, [row.ma_nguyen_lieu]: code }));
    if (!canDraftWithSupplier(row.suppliers.find(item => item.ma_ncc === code)))
      toggle(row.ma_nguyen_lieu, false);
  };
  const startSplit = (row: PurchaseLine) => {
    const supplier = supplierFor(row) ?? row.suppliers.find(canAllocateSupplier) ?? row.suppliers[0];
    const available = confirmedAvailable(supplier);
    const quantity = Math.min(quantityCents(row.so_luong_can_mua_kg) ?? 0,
      available === null ? quantityCents(row.so_luong_can_mua_kg) ?? 0 : quantityCents(available) ?? 0);
    setAllocations(current => ({ ...current, [row.ma_nguyen_lieu]: [{ ma_ncc: supplier?.ma_ncc ?? "", quantity: quantity > 0 ? quantityText(quantity) : "" }] }));
    setExpanded(current => new Set([...current, row.ma_nguyen_lieu]));
  };
  const save = () => void mutation.run(async () => {
    if (!canCreate || !ready || !selectedRows.length)
      throw new Error("Chọn ít nhất một nguyên liệu có nhà cung cấp đáp ứng trước khi lập đề xuất.");
    if (!selectedValid) throw new Error("Kiểm tra số lượng và NCC của các dòng phân bổ trước khi lập đề xuất.");
    const latest = await previewProposal(selected, selectedRows.map(row => row.ma_nguyen_lieu));
    if (!latest.nhu_cau || latest.nhu_cau.ma_lich_su_du_bao !== selected)
      throw new Error("Không tải được nhu cầu đúng nguồn để kiểm tra trước khi lưu.");
    const limits = new Map(latest.nhu_cau.chi_tiet.map(row => [row.ma_nguyen_lieu, quantityCents(row.so_luong_can_mua_kg) ?? 0]));
    if (selectedRows.some(row => allocatedCents(detailsFor(row)) > (limits.get(row.ma_nguyen_lieu) ?? 0))) {
      resource.refetch();
      throw new Error("Nhu cầu đã thay đổi hoặc đã được xử lý. Kiểm tra lại số lượng trước khi lập đề xuất.");
    }
    const result = await createProposal({
      ma_lich_su_du_bao: selected, ghi_chu: "",
      ...draftSupplyConsent(selectedSuppliers),
      chi_tiet: selectedRows.flatMap(row => detailsFor(row).map(line => ({ ma_nguyen_lieu: row.ma_nguyen_lieu,
        ma_ncc: line.ma_ncc, so_luong_de_xuat_kg: line.quantity,
        don_gia_du_kien: row.suppliers.find(item => item.ma_ncc === line.ma_ncc)!.don_gia }))),
    });
    setConfirm(false); setChecked(new Set()); setSuppliers({}); setExpanded(new Set()); setAllocations({});
    resource.refetch();
    if (can("DE_XUAT_NHAP_HANG_VIEW")) navigate(`/de-xuat/${result.ma_de_xuat}`);
  }, "Đã tạo đề xuất nhập hàng chờ duyệt.");

  return <>
    <PageHeader title="Nhu cầu nguyên liệu"
      description="Kiểm tra nhu cầu, chọn nhà cung cấp và lập đề xuất ngay trong bảng."
      actions={<>{can("DU_BAO_VIEW") && <a className="pm-btn" href="#/du-bao">Xem dự báo</a>}
        {can("TON_KHO_VIEW") && can("TON_KHO_UPDATE") && <button className="pm-btn" disabled={!selected} onClick={() => setProduction(true)}>Lập kế hoạch sản xuất từ dự báo</button>}</>} />
    {production && <StockProductionDrawer forecast={selected} onClose={() => setProduction(false)} onChanged={resource.refetch} />}
    <section className="pm-panel">
      <div className="pm-toolbar">
        <Field label="Lần dự báo">
          <select disabled={history.loading || mutation.busy} value={selected} onChange={event => changeForecast(event.target.value)}>
            <option value="">{history.loading ? "Đang tải lần dự báo…" : "Chọn lần dự báo"}</option>
            {selected && !history.data?.some(run => run.ma_lich_su_du_bao === selected) && <option value={selected}>{selected}</option>}
            {history.data?.map(run => <option key={run.ma_lich_su_du_bao} value={run.ma_lich_su_du_bao} disabled={run.trang_thai !== "THANH_CONG"}>
              {run.ma_lich_su_du_bao} · {formatDate(run.thoi_gian_chay)} · {run.so_tuan_du_bao} tuần{run.trang_thai ? ` · ${run.trang_thai}` : ""}
            </option>)}
          </select>
        </Field>
        <button className="pm-btn" type="button" disabled={!selected || mutation.busy} onClick={() => setDetailCode(selected)}>Xem chi tiết</button>
        <button className="pm-btn" type="button" disabled={!selected || resource.loading || mutation.busy} onClick={refresh}>Tính lại</button>
      </div>
      {history.error && <ErrorState message={history.error} retry={history.refetch} />}
    </section>
    {detailCode && <ForecastDetailDrawer key={detailCode} code={detailCode} onClose={() => setDetailCode("")} />}
    {!confirm && <Feedback error={mutation.error} success={mutation.success} />}
    {supplyResult && <p role="status" className="pm-success">{supplyResult}</p>}
    {!selected ? <EmptyState title="Chọn một lần dự báo" description="Nhu cầu và nhà cung cấp sẽ tự tải khi chọn lần dự báo." />
      : resource.error ? <ErrorState message={resource.error} retry={refresh} />
      : !ready ? <LoadingState /> : <>
        <div className="pm-cards">
          <SummaryCard label="Nguyên liệu" value={allRows.length} />
          <SummaryCard label="Cần mua" value={allRows.filter(row => number(row.so_luong_can_mua_kg) > 0).length} />
          <SummaryCard label="Còn cần cấp nguyên liệu (kg)" value={formatNumber(allRows.reduce((sum, row) => sum + number(row.nhu_cau_con_lai_kg), 0))} />
          <SummaryCard label="Tổng cần mua (kg)" value={formatNumber(allRows.reduce((sum, row) => sum + number(row.so_luong_can_mua_kg), 0))} />
        </div>
        <section className="pm-panel demand-purchase">
          <div className="pm-toolbar">
            <SearchInput value={search} onChange={setSearch} />
            <FilterSelect label="Trạng thái mua" value={filter} onChange={setFilter} options={[
              { value: "ALL", label: "Tất cả" }, ...Object.entries(purchaseLabels).map(([value, label]) => ({ value, label })),
            ]} />
            <span role="status">Đã chọn <strong>{selectedRows.length}</strong> nguyên liệu</span>
            {canCreate && <button type="button" className="pm-btn primary" disabled={mutation.busy || !selectedRows.length || !selectedValid}
              onClick={() => { mutation.setError(""); setConfirm(true); }}>Lập đề xuất nhập hàng</button>}
          </div>
          <DataTable key={selected} rows={rows} rowKey={row => row.ma_nguyen_lieu} columns={[
            { key: "select", label: <label className="demand-select-all"><input ref={selectAllRef} type="checkbox"
              aria-label="Chọn tất cả dòng đủ điều kiện" checked={allChecked} disabled={!canCreate || !eligibleRows.length || mutation.busy}
              onChange={event => {
                const value = event.target.checked;
                setChecked(current => { const next = new Set(current); eligibleRows.forEach(row => {
                  if (value) next.add(row.ma_nguyen_lieu); else next.delete(row.ma_nguyen_lieu);
                }); return next; });
              }} /> Chọn</label>, render: row => <input type="checkbox" aria-label={`Chọn ${row.ten_nguyen_lieu}`}
                checked={checked.has(row.ma_nguyen_lieu) && eligible(row)} disabled={!canCreate || !eligible(row) || mutation.busy}
                onChange={event => toggle(row.ma_nguyen_lieu, event.target.checked)} /> },
            { key: "material", label: "Nguyên liệu", render: row => <button type="button" className="pm-link demand-expand"
              aria-label={`Chi tiết mua ${row.ten_nguyen_lieu}`} aria-expanded={expanded.has(row.ma_nguyen_lieu)}
              aria-controls={`demand-detail-${row.ma_nguyen_lieu}`} onClick={() => setExpanded(current => {
                const next = new Set(current); if (next.has(row.ma_nguyen_lieu)) next.delete(row.ma_nguyen_lieu); else next.add(row.ma_nguyen_lieu); return next;
              })}>
              <span aria-hidden="true">{expanded.has(row.ma_nguyen_lieu) ? "▾" : "▸"}</span><span><strong>{row.ten_nguyen_lieu}</strong><span className="pm-small demand-material-code">{row.ma_nguyen_lieu}</span></span>
            </button> },
            ...(["nhu_cau_con_lai_kg", "ton_kho_kha_dung", "so_luong_can_mua_kg"] as const).map((key, i) => ({
              key, label: ["Còn cần cấp cho sản xuất (kg)", "Có thể sử dụng (kg)", "Cần mua thêm (kg)"][i], numeric: true,
              render: (row: PurchaseLine) => <span className={key === "so_luong_can_mua_kg" && number(row[key]) > 0 ? "demand-shortage" : undefined}>{demandQuantity(row[key])}</span>,
            })),
            { key: "purchase-state", label: "Trạng thái mua", render: row => <span className={`demand-state ${purchaseStatusCode(row)}`}>{purchaseStatus(row)}</span> },
            { key: "supplier", label: "Nhà cung cấp", render: row => {
              const choices = row.suppliers;
              const split = allocations[row.ma_nguyen_lieu];
              const handled = processedSuppliers(row);
              if (number(row.so_luong_can_mua_kg) <= 0) return handled.length > 1
                ? <button type="button" className="pm-link" onClick={() => setExpanded(current => new Set([...current, row.ma_nguyen_lieu]))}>{handled.length} NCC</button>
                : handled[0]?.[1] ?? (purchaseStatusCode(row) === "DA_DAP_UNG" ? "Đáp ứng từ tồn kho" : "Chưa truy vết được NCC");
              if (split !== undefined) return <button className="pm-link" type="button" onClick={() => setExpanded(current => new Set([...current, row.ma_nguyen_lieu]))}>{split.filter(line => line.ma_ncc).length} NCC · Xem phân bổ</button>;
              return !choices.length ? <span className="pm-small">Chưa chọn NCC</span>
                : <select aria-label={`Nhà cung cấp cho ${row.ten_nguyen_lieu}`} value={suppliers[row.ma_nguyen_lieu] ?? row.suggested}
                    disabled={mutation.busy || !canCreate} onChange={event => changeSupplier(row, event.target.value)}>
                    {!canDraftWithSupplier(supplierFor(row)) && <option value="">Chọn NCC</option>}
                    {choices.map(item => <option key={item.ma_ncc} value={item.ma_ncc}>{item.ten_ncc}</option>)}
                  </select>;

            } },
          ]} renderExpanded={row => {
            if (!expanded.has(row.ma_nguyen_lieu)) return null;
            const supplier = supplierFor(row);
            if (allocations[row.ma_nguyen_lieu] !== undefined) return <tr className="demand-detail-row" id={`demand-detail-${row.ma_nguyen_lieu}`}><td colSpan={7}>
              <DemandProgress row={row} canViewProposal={can("DE_XUAT_NHAP_HANG_VIEW")} canViewOrder={can("DON_MUA_VIEW")} />
              <SupplierAllocationEditor material={row.ten_nguyen_lieu} required={row.so_luong_can_mua_kg} forecast={selected}
                suppliers={row.suppliers} lines={allocations[row.ma_nguyen_lieu]} disabled={mutation.busy || !canCreate} canConfirm={canConfirmSupply}
                onChange={lines => setAllocations(current => ({ ...current, [row.ma_nguyen_lieu]: lines }))}
                onConfirm={(supplier, qty) => openSupplyConfirmation(row, supplier, qty)}
                onSingle={() => setAllocations(current => { const next = { ...current }; delete next[row.ma_nguyen_lieu]; return next; })} />
            </td></tr>;
            return <tr className="demand-detail-row" id={`demand-detail-${row.ma_nguyen_lieu}`}><td colSpan={7}>
              <div role="region" aria-label={`Chi tiết mua ${row.ten_nguyen_lieu}`} className="demand-detail">
                <DemandProgress row={row} canViewProposal={can("DE_XUAT_NHAP_HANG_VIEW")} canViewOrder={can("DON_MUA_VIEW")} />
                {number(row.so_luong_can_mua_kg) > 0 && <>
                <dl><div><dt>Đơn giá tham khảo (VND/kg)</dt><dd>{supplier ? formatNumber(supplier.don_gia) : "Chưa chọn NCC"}</dd></div>
                  <div><dt>Thành tiền (VND)</dt><dd>{supplier ? formatNumber(number(row.so_luong_can_mua_kg) * number(supplier.don_gia)) : "Chưa có NCC phù hợp"}</dd></div></dl>
                <div><strong>Lý do gợi ý</strong><p>{supplier?.giai_thich_xep_hang?.so_sanh || row.warning || (supplier ? "Xếp hạng theo giá tham khảo và KPI hiện có." : number(row.so_luong_can_mua_kg) > 0 ? "Chưa có NCC phù hợp" : `${purchaseStatus(row)}. Xem căn cứ và chứng từ ở trên.`)}</p>
                  {supplier && <p className="pm-small">Điểm xếp hạng: {formatNumber(supplier.diem_xep_hang)} · Thời gian giao dự kiến: {supplier.lead_time_ngay} ngày · {supplyStatusText(supplierSupplyStatus(supplier))}</p>}</div>
                {supplier && <><p className="pm-small">{supplyStatusText(supplierSupplyStatus(supplier))}</p>
                  <SupplyConfirmationAction material={row.ten_nguyen_lieu} supplier={supplier} qty={row.so_luong_can_mua_kg} forecast={selected}
                    disabled={mutation.busy} canConfirm={canConfirmSupply} onOpen={() => openSupplyConfirmation(row)} /></>}
                {canCreate && <button type="button" className="pm-link demand-split-button" disabled={mutation.busy} onClick={() => startSplit(row)}>Chia cho nhiều NCC</button>}
                </>}
              </div>
            </td></tr>;
          }} />
          <p className="pm-small">Chọn tất cả áp dụng cho các dòng đủ điều kiện trong bộ lọc hiện tại, kể cả các trang khác. Nhấn tên nguyên liệu để xem tiến độ mua, giữ nguyên liệu, sản xuất và chứng từ liên quan.</p>
          <p className="pm-small">Nhu cầu đã trừ tồn khả dụng, hàng đang về và chứng từ đang xử lý. NCC chưa xác nhận vẫn có thể được đưa vào đề xuất chờ xác nhận; phải xác nhận cung ứng trước khi duyệt. Giá và thời gian giao đang hiển thị là dữ liệu tham khảo từ cấu hình cung ứng.</p>
          {resource.data?.canh_bao_tien_do && <p className="pm-help">{resource.data.canh_bao_tien_do}</p>}
        </section>
      </>}
    {confirmingSupply && confirmingSupply.forecast === selected && <SupplyConfirmationDrawer
      key={`${confirmingSupply.forecast}/${confirmingSupply.row.ma_nguyen_lieu}/${confirmingSupply.supplier.ma_nguyen_lieu_ncc}`}
      supplier={confirmingSupply.supplier}
      material={confirmingSupply.row.ten_nguyen_lieu}
      qty={confirmingSupply.qty} forecast={confirmingSupply.forecast}
      onClose={() => { setConfirmingSupply(null); resource.refetch(); }}
      onSaved={evidence => {
        resource.setData(current => current && current.ma_lich_su_du_bao === confirmingSupply.forecast ? {
          ...current, chi_tiet: current.chi_tiet.map(row => row.ma_nguyen_lieu === confirmingSupply.row.ma_nguyen_lieu ? {
            ...row, suppliers: row.suppliers.map(supplier => supplier.ma_nguyen_lieu_ncc === confirmingSupply.supplier.ma_nguyen_lieu_ncc
              ? withSavedConfirmation(supplier, evidence, row.so_luong_can_mua_kg) : supplier),
          } : row),
        } : current);
        setSupplyResult(`Đã lưu xác nhận cung ứng cho ${confirmingSupply.row.ten_nguyen_lieu} – ${confirmingSupply.supplier.ten_ncc}.`);
        setConfirmingSupply(null);
        resource.refetch();
      }} />}
    <ConfirmDialog open={confirm && ready && canCreate} title="Xác nhận lập đề xuất nhập hàng"
      busy={mutation.busy} confirmLabel="Xác nhận lập đề xuất" confirmDisabled={!selectedRows.length || !selectedValid}
      onClose={() => setConfirm(false)} onConfirm={save}>
      <p>Lập đề xuất cho <strong>{selectedRows.length} nguyên liệu</strong> từ lần dự báo <strong>{selected}</strong> với số lượng và nhà cung cấp đã chọn trong bảng?</p>
      <p className="pm-small">Đề xuất được gửi chờ duyệt sau khi xác nhận.</p>
      <ul>{selectedRows.flatMap(row => detailsFor(row).map(line => <li key={`${row.ma_nguyen_lieu}/${line.ma_ncc}`}>
        {row.ten_nguyen_lieu} · {row.suppliers.find(supplier => supplier.ma_ncc === line.ma_ncc)?.ten_ncc || line.ma_ncc} · {formatNumber(line.quantity)} kg
      </li>))}</ul>
      {selectedRows.filter(row => allocations[row.ma_nguyen_lieu] !== undefined).map(row => <p key={row.ma_nguyen_lieu}>
        {row.ten_nguyen_lieu}: lập đề xuất {formatNumber(quantityText(allocatedCents(detailsFor(row))))} kg;
        còn thiếu {formatNumber(quantityText(Math.max(0, (quantityCents(row.so_luong_can_mua_kg) ?? 0) - allocatedCents(detailsFor(row)))))} kg để xử lý tiếp.
      </p>)}
      <ul>{selectedRows.flatMap(row => detailsFor(row).map(line => {
        const supplier = row.suppliers.find(item => item.ma_ncc === line.ma_ncc);
        return supplier && supplierSupplyStatus(supplier) === "CHUA_XAC_NHAN" ? <li key={`${row.ma_nguyen_lieu}/${line.ma_ncc}`} role="status">
          <SupplyConfirmationNotice material={row.ten_nguyen_lieu} supplier={supplier.ten_ncc} reason={`${SUPPLY_CONFIRMATION_REQUIRED}. Cần xác nhận cung ứng còn hiệu lực và đủ số lượng trước khi duyệt.`} />
        </li> : null;
      }))}</ul>
      <Feedback error={mutation.error} success="" />
    </ConfirmDialog>
  </>;
}
