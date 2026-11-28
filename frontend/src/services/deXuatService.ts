import { api, jsonBody } from "./apiClient";
import type { Proposal, Order } from "./purchaseTypes";
import type { ReasonSelection } from "./reasonService";
export type ProposalInput = {
  ma_lich_su_du_bao?: string | null;
  chap_nhan_chua_xac_nhan?: boolean;
  ly_do_chua_xac_nhan?: string | null;
  ghi_chu: string;
  chi_tiet: {
    ma_nguyen_lieu: string;
    ma_ncc: string;
    so_luong_de_xuat_kg: string;
    don_gia_du_kien?: string;
  }[];
};
export const listProposals = () => api<Proposal[]>("/de-xuat-nhap-hang");
export const getProposal = (id: string) =>
  api<Proposal>(`/de-xuat-nhap-hang/${encodeURIComponent(id)}`);
export const createProposal = (data: ProposalInput) =>
  api<Proposal>("/de-xuat-nhap-hang", { method: "POST", body: jsonBody(data) });
export const reviewProposal = (id: string, reason?: ReasonSelection) =>
  api<Proposal>(
    `/de-xuat-nhap-hang/${encodeURIComponent(id)}/${reason === undefined ? "duyet" : "tu-choi"}`,
    {
      method: "PATCH",
      ...(reason === undefined
        ? {}
        : { body: jsonBody(reason) }),
    },
  );
export const resubmitRejectedProposal = (id: string, data: Pick<ProposalInput, "chi_tiet" | "chap_nhan_chua_xac_nhan" | "ly_do_chua_xac_nhan">) =>
  api<Proposal>(`/de-xuat-nhap-hang/${encodeURIComponent(id)}/gui-duyet-lai`, {
    method: "PATCH", body: jsonBody(data),
  });
export const adjustApprovedProposal = (id: string, data: Pick<ProposalInput, "chi_tiet">) =>
  api<Proposal>(`/de-xuat-nhap-hang/${encodeURIComponent(id)}/dieu-chinh-gui-duyet`, { method: "PATCH", body: jsonBody(data) });
export const generateOrders = (id: string, ngay_du_kien_giao: string) =>
  api<{ ma_de_xuat: string; don_mua: Order[] }>(
    `/de-xuat-nhap-hang/${encodeURIComponent(id)}/tao-don-mua`,
    { method: "POST", body: jsonBody({ ngay_du_kien_giao }) },
  );

export type ProposalPreviewLine = {
  ma_nguyen_lieu: string;
  ten_nguyen_lieu: string;
  so_luong_can_mua_kg: string;
  nha_cung_cap: import("./purchaseTypes").Suggestion[];
  ma_ncc_de_xuat: string | null;
  canh_bao: string | null;
};
export type ProposalPreview = {
  nhu_cau?: import("./purchaseTypes").Demand;
  ma_lich_su_du_bao: string | null;
  chi_tiet: ProposalPreviewLine[];
};
export const previewProposal = (forecast: string, materials: string[]) =>
  api<ProposalPreview>("/de-xuat-nhap-hang/xem-truoc", {
    method: "POST", body: jsonBody({ ma_lich_su_du_bao: forecast || null, nguyen_lieu: materials }),
  });
