import React from "react";
import { createRoot } from "react-dom/client";
import { AuthContext } from "../../src/auth/AuthContext";
import StockDetailDrawer from "../../src/pages/ton-kho/StockDetailDrawer";
import StockProductionDrawer from "../../src/pages/ton-kho/StockProductionDrawer";
import "../../src/pages/ton-kho/stock.css";
import "../../src/styles/purchase.css";

localStorage.setItem("access_token", "isolated-test");
const production = new URLSearchParams(location.search).has("production");
createRoot(document.getElementById("root")!).render(<AuthContext.Provider value={{
  user: { ma_nguoi_dung: "tester", ho_ten: "Người kiểm thử", vai_tro: "TEST", trang_thai: "HOAT_DONG", permissions: ["TON_KHO_UPDATE"] },
  refreshPermissions: async () => {},
}}>{production ? <StockProductionDrawer onClose={() => {}} /> : <StockDetailDrawer code="ARA" onClose={() => {}} />}</AuthContext.Provider>);
