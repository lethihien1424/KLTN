import type { Suggestion } from "../../services/purchaseTypes";
import { formatNumber, number } from "../../components/common/PurchaseUI";
import { allocatedCents, allocationErrors, confirmedAvailable, canAllocateSupplier, quantityText, type SupplierAllocation } from "../../services/purchaseAllocation";
import { SUPPLY_CONFIRMATION_REQUIRED } from "../../services/supplyStatus";
import SupplyConfirmationAction from "../goi-y/SupplyConfirmationAction";

export default function SupplierAllocationEditor({ material, required, forecast, suppliers, lines, disabled, canConfirm,
  onChange, onConfirm, onSingle }: {
  material: string; required: string; forecast: string; suppliers: Suggestion[]; lines: SupplierAllocation[];
  disabled: boolean; canConfirm: boolean;
  onChange: (lines: SupplierAllocation[]) => void;
  onConfirm: (supplier: Suggestion, qty: string) => void;
  onSingle: () => void;
}) {
  const total = allocatedCents(lines);
  const missing = Math.max(0, Math.round(number(required) * 100) - total);
  const errors = allocationErrors(lines, suppliers, required);
  const update = (index: number, patch: Partial<SupplierAllocation>) => onChange(lines.map((line, i) => i === index ? { ...line, ...patch } : line));
  return <section className="demand-allocation" aria-label={`Phân bổ NCC cho ${material}`}>
    <h3>Phân bổ mua {material}</h3>
    <div className="pm-table-scroll"><table className="pm-table demand-allocation-table">
      <thead><tr><th>Nhà cung cấp</th><th>Có thể giao đã xác nhận (kg)</th><th>Số lượng chọn mua (kg)</th><th>Đơn giá (VND/kg)</th><th>Thành tiền (VND)</th><th>Thao tác</th></tr></thead>
      <tbody>{lines.map((line, index) => {
        const supplier = suppliers.find(item => item.ma_ncc === line.ma_ncc);
        const capacity = confirmedAvailable(supplier);
        return <tr key={index}>
          <td><select aria-label={`NCC phân bổ ${index + 1} cho ${material}`} value={line.ma_ncc} disabled={disabled} onChange={event => update(index, { ma_ncc: event.target.value })}>
            <option value="">Chọn NCC</option>
            {suppliers.map(item => <option key={item.ma_ncc} value={item.ma_ncc}
              disabled={lines.some((other, i) => i !== index && other.ma_ncc === item.ma_ncc)}>{item.ten_ncc}</option>)}
          </select>{supplier && capacity === null && <p className="pm-small">{SUPPLY_CONFIRMATION_REQUIRED}</p>}</td>
          <td>{supplier ? capacity === null ? "Chưa xác nhận" : formatNumber(capacity) : "—"}</td>
          <td><input type="number" min="0.01" step="0.01" max={capacity ?? required} disabled={disabled}
            aria-label={`Số lượng phân bổ ${index + 1} cho ${material}`} value={line.quantity} onChange={event => update(index, { quantity: event.target.value })} /></td>
          <td>{supplier ? formatNumber(supplier.don_gia) : "—"}</td>
          <td>{supplier && number(line.quantity) > 0 ? formatNumber(number(line.quantity) * number(supplier.don_gia)) : "—"}</td>
          <td><div className="pm-actions">
            {supplier && <SupplyConfirmationAction material={material} supplier={supplier} qty={number(line.quantity) > 0 ? line.quantity : required} forecast={forecast}
              disabled={disabled} canConfirm={canConfirm} onOpen={() => onConfirm(supplier, number(line.quantity) > 0 ? line.quantity : required)} />}
            <button className="pm-link" type="button" disabled={disabled} aria-label={`Bỏ NCC phân bổ ${index + 1} cho ${material}`} onClick={() => onChange(lines.filter((_, i) => i !== index))}>Bỏ dòng</button>
          </div></td>
        </tr>;
      })}</tbody>
    </table></div>
    <div className="pm-actions">
      <button type="button" className="pm-btn" disabled={disabled || lines.length >= suppliers.length} onClick={() => onChange([...lines, { ma_ncc: "", quantity: "" }])}>+ Thêm NCC</button>
      <button type="button" className="pm-link" disabled={disabled} onClick={onSingle}>Dùng một NCC</button>
    </div>
    <p><strong>Tổng đã phân bổ: {formatNumber(quantityText(total))} kg</strong> · <strong>Còn thiếu: {formatNumber(quantityText(missing))} kg</strong></p>
    {missing > 0 && <p className="pm-help">Có thể lập đề xuất phần đã chọn; còn thiếu {formatNumber(quantityText(missing))} kg để xử lý tiếp.</p>}
    {lines.some(line => confirmedAvailable(suppliers.find(item => item.ma_ncc === line.ma_ncc)) === null) && <p className="pm-small">Phân bổ dự kiến chưa phải xác nhận đủ cung ứng. Các NCC chưa xác nhận phải được xác nhận trước khi duyệt.</p>}
    {errors.length > 0 && <div className="pm-error" role="alert">{errors.map(error => <p key={error}>{error}</p>)}</div>}
  </section>;
}
