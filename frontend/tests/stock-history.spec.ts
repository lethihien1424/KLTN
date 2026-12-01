import { test, expect, type Page } from "@playwright/test";

const movement = (id: string, overrides = {}) => ({
  id, ma_nguyen_lieu: "ARA", thoi_gian: "2026-11-28T09:00:00+07:00", ngay_kiem_ke: "2026-11-28",
  loai: "XUAT", so_luong: "-10", ton_truoc: "666.49", ton_sau: "656.49", giu_truoc: "53.34", giu_sau: "43.34",
  tham_chieu: "internal-id-must-never-be-visible", ma_lien_quan: "KHSX0033", ma_don_ban_lien_quan: null,
  nguoi_thuc_hien: "tester", ten_nguoi_thuc_hien: "Người kiểm thử", ly_do: "Xuất nguyên liệu sản xuất", ghi_chu: "Ghi chú kiểm thử", ...overrides,
});
const stock = { ma_nguyen_lieu: "ARA", ten_nguyen_lieu: "Arabica", don_vi_do_luong: "kg", ngay_ghi_nhan: "2026-11-28", ton_kho_thuc_te: "666.49", so_luong_book: "36.48", ton_kho_kha_dung: "630.01" };
const detail = () => ({
  ton_kho: stock, hang_dang_ve: "0", da_giu_chua_co_nguon: "0", giu_theo_ke_hoach: [], don_mua: [],
  giao_dich: [
    movement("hold", { loai: "GIU", so_luong: "0", giu_truoc: "36.48", giu_sau: "53.34" }),
    movement("cancel", { loai: "HUY_GIU", so_luong: "0" }),
    movement("receipt", { loai: "NHAP", so_luong: "4.81", ton_truoc: "661.68", ton_sau: "666.49", ma_lien_quan: "DM2766" }),
    movement("plan-issue"),
    ...Array.from({ length: 12 }, (_, i) => movement(`filler-${i}`, { ma_lien_quan: `KHSX${1000 + i}` })),
    movement("historic", { ma_lien_quan: "SIMSX004178", ma_don_ban_lien_quan: "MP50000004178" }),
    movement("legacy", { ma_lien_quan: null, ten_nguoi_thuc_hien: null }),
    movement("initial", { loai: "TON_DAU_KY", so_luong: "100", ton_sau: "100", ma_lien_quan: null }),
  ],
});
async function mockDetail(page: Page) {
  await page.route("**/api/**", async route => {
    const url = new URL(route.request().url());
    if (url.pathname.endsWith("/ARA/chi-tiet")) return route.fulfill({ json: detail() });
    throw new Error(`Unexpected API request: ${url.pathname}`);
  });
  await page.goto("/tests/fixtures/stock-history.html");
  await page.getByRole("tab", { name: "Lịch sử nhập–xuất", exact: true }).click();
  await expect(page.getByPlaceholder("Tìm theo mã liên quan")).toBeVisible();
}

test("six columns, signed quantities, row details and legacy fallbacks", async ({ page }) => {
  await mockDetail(page);
  await expect(page.locator("thead th")).toHaveText(["Ngày giờ", "Loại giao dịch", "Số lượng nhập/xuất", "Tồn thực tế sau giao dịch", "Mã liên quan", "Người thực hiện"]);
  await expect(page.getByText("Hiển thị các lần nhập, xuất đã được ghi vào sổ kho.", { exact: true })).toBeVisible();
  const receipt = page.locator("tbody tr").filter({ has: page.getByText("DM2766", { exact: true }) });
  await expect(receipt).toContainText("+4,81 kg");
  await expect(receipt).toContainText("666,49 kg");
  await expect(receipt).toContainText("Người kiểm thử");
  const issue = page.locator("tbody tr").filter({ has: page.getByText("KHSX0033", { exact: true }) });
  await expect(issue).toContainText("−10 kg");
  await expect(issue).toContainText("656,49 kg");
  await issue.getByRole("button").click();
  await expect(page.getByText("Tồn trước", { exact: true })).toBeVisible();
  await expect(page.getByText("Ghi chú kiểm thử", { exact: true })).toBeVisible();
  await expect(page.getByText("internal-id-must-never-be-visible", { exact: false })).toHaveCount(0);
  await page.getByRole("button", { name: "Sau", exact: true }).click();
  const legacy = page.locator("tbody tr").filter({ has: page.getByRole("cell", { name: "—", exact: true }) });
  await expect(legacy).toHaveCount(2); // legacy issue + opening balance
  await expect(legacy.first().locator("td").nth(4)).toHaveText("—");
  await expect(legacy.first().locator("td").nth(5)).toHaveText("—");
  await expect(page.getByText("Số dư ban đầu của sổ kho", { exact: true })).toBeVisible();
  await expect(page.getByText("Giữ nguyên liệu", { exact: true })).toHaveCount(0);
  await expect(page.getByText("Hủy giữ", { exact: true })).toHaveCount(0);
});

test("search both historical codes across pages; reset filters even with equal result counts", async ({ page }) => {
  await mockDetail(page);
  await expect(page.getByText("SIMSX004178", { exact: true })).toHaveCount(0);
  await page.getByRole("button", { name: "Sau", exact: true }).click();
  const search = page.getByPlaceholder("Tìm theo mã liên quan");
  for (const keyword of ["SIMSX004178", "MP50000004178", "  simsx004178  "]) {
    await search.fill(keyword);
    await expect(page.getByText("1 bản ghi · Trang 1/1", { exact: true })).toBeVisible();
    await expect(page.getByRole("cell", { name: "SIMSX004178", exact: true })).toBeVisible();
  }
  await page.locator("tbody tr").getByRole("button").click();
  await expect(page.getByText("MP50000004178", { exact: true })).toBeVisible();
  await search.fill("");
  await page.getByRole("button", { name: "Sau", exact: true }).click();
  await search.fill("KHSX"); // 13 matches, still 2 pages; must return to page 1.
  await expect(page.getByText("13 bản ghi · Trang 1/2", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Sau", exact: true }).click();
  await page.getByLabel("Loại giao dịch").selectOption("XUAT"); // same rows count
  await expect(page.getByText("13 bản ghi · Trang 1/2", { exact: true })).toBeVisible();
  await search.fill("");
  await page.getByLabel("Loại giao dịch").selectOption("NHAP");
  await expect(page.getByRole("cell", { name: "DM2766", exact: true })).toBeVisible();
  await expect(page.getByText("1 bản ghi · Trang 1/1", { exact: true })).toBeVisible();
  await search.fill("does-not-exist");
  await expect(page.getByText("0 bản ghi · Trang 1/1", { exact: true })).toBeVisible();
  await page.getByLabel("Số dòng mỗi trang").selectOption("30");
  await search.fill("");
  await page.getByLabel("Loại giao dịch").selectOption("");
  await expect(page.getByLabel("Số dòng mỗi trang")).toHaveValue("30");
});

test("reserve another 16.86 kg updates the plan and exposes reservation history", async ({ page }) => {
  let held = "36.48";
  const plan = () => ({ ma_ke_hoach: "KHSX0033", ten_san_pham: "Coffee", so_luong: 100, trang_thai: "CHO_SAN_XUAT", chi_tiet: [
    { ...stock, so_luong_can: "53.34", so_luong_giu: held, so_luong_xuat: "0", da_huy: "N", so_luong_con_thieu: held === "36.48" ? "16.86" : "0", co_the_giu: "16.86", ton_kha_dung: "630.01" },
  ] });
  await page.route("**/api/**", async route => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/san-xuat/ke-hoach")) return route.fulfill({ json: [plan()] });
    if (path.endsWith("/KHSX0033/lich-su-giu")) return route.fulfill({ json: held === "36.48" ? [] : [movement("hold", { loai: "GIU", giu_truoc: "36.48", giu_sau: "53.34" })] });
    if (path.endsWith("/KHSX0033/giu")) {
      expect(route.request().postDataJSON().chi_tiet).toEqual([{ ma_nguyen_lieu: "ARA", so_luong: "16.86" }]);
      held = "53.34";
      return route.fulfill({ json: { ...plan(), message: "Đã giữ đủ nguyên liệu cho kế hoạch." } });
    }
    throw new Error(`Unexpected API request: ${path}`);
  });
  await page.goto("/tests/fixtures/stock-history.html?production");
  await page.getByRole("button", { name: "Chi tiết nguyên liệu", exact: true }).click();
  await expect(page.getByRole("cell", { name: "36,48", exact: true })).toHaveCount(2);
  await page.getByRole("button", { name: "Giữ tiếp phần còn thiếu", exact: true }).click();
  await page.getByLabel("Giữ thêm Arabica (kg)", { exact: true }).fill("16.86");
  await page.getByRole("button", { name: "Xác nhận", exact: true }).click();
  await expect(page.getByText("Đã giữ đủ nguyên liệu cho kế hoạch.", { exact: true })).toBeVisible();
  await expect(page.getByRole("cell", { name: "53,34", exact: true })).toHaveCount(3);
  await expect(page.getByRole("cell", { name: "+16,86 kg", exact: true })).toBeVisible();
});
