import { useEffect, useState } from "react";
import type { SupplyCandidate } from "../../services/purchaseTypes";
import { confirmationAction } from "../../services/supplyStatus";
import SupplyConfirmationNotice from "./SupplyConfirmationNotice";

export default function SupplyConfirmationAction({ material, supplier, qty, forecast, canConfirm, disabled = false, onOpen }: {
  material: string; supplier: SupplyCandidate; qty: string; forecast: string; canConfirm: boolean; disabled?: boolean; onOpen: () => void;
}) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => { const tick = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(tick); }, []);
  const action = confirmationAction(supplier, qty, forecast, now);
  return <div className="demand-supply-action">
    <button type="button" className="pm-btn" disabled={disabled || (!action.view && !canConfirm)} onClick={onOpen}>{action.label}</button>
    {action.reason && <p className="pm-small"><SupplyConfirmationNotice material={material} supplier={supplier.ten_ncc} reason={action.reason} /></p>}
  </div>;
}
