export default function SupplyConfirmationNotice({ material, supplier, reason }: {
  material: string; supplier: string; reason: string;
}) {
  return <><strong>{material} — {supplier}:</strong> {reason}</>;
}
