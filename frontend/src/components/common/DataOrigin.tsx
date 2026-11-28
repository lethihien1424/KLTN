export type DataOriginValue = { du_lieu_mo_phong?: boolean; tham_chieu_nguon?: string[] };

export default function DataOrigin({ value }: { value: DataOriginValue }) {
  return <>{value.du_lieu_mo_phong && <div className="pm-small">Dữ liệu mô phỏng</div>}
    {!!value.tham_chieu_nguon?.length && <div className="pm-small">Tham chiếu nguồn: {value.tham_chieu_nguon.join(", ")}</div>}</>;
}
