import { test, expect, type Page } from "@playwright/test";

const identity = { ma_nguoi_dung: "tester", ho_ten: "Tester", vai_tro: "TEST", trang_thai: "HOAT_DONG" };
const initial = [{ chuc_nang: "du_bao_nhu_cau", thao_tac: "XEM" }];
async function setup(page: Page, options: { firstFailure?: boolean } = {}) {
  let status = options.firstFailure ? 502 : 200;
  let details = initial;
  let meStatus = 200;
  let historyStatus = 200;
  let requests = 0;
  await page.addInitScript(() => localStorage.setItem("access_token", "isolated-session"));
  await page.route("**/api/**", async route => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/auth/me")) return route.fulfill({ status: meStatus, json: identity });
    if (path.endsWith("/phan-quyen/cua-toi")) {
      requests++;
      return route.fulfill({ status, json: status === 200 ? { ...identity, chi_tiet: details } : { detail: "Temporary API failure" } });
    }
    if (path.endsWith("/du-bao/lich-su")) return route.fulfill({ status: historyStatus, json: [] });
    if (path.endsWith("/du-bao/san-pham")) return route.fulfill({ json: [{ ma: "SP1", ten: "Coffee", khoi_luong: 1 }] });
    return route.fulfill({ json: [] });
  });
  await page.goto("/tests/fixtures/session.html#/du-bao");
  return {
    change: (next: number, nextDetails = details) => { status = next; details = nextDetails; },
    me: (next: number) => { meStatus = next; },
    history: (next: number) => { historyStatus = next; },
    refresh: async () => {
      const before = requests;
      await page.evaluate(() => window.dispatchEvent(new Event("auth-permissions-refresh")));
      await expect.poll(() => requests).toBeGreaterThan(before);
    },
  };
}

test("502 refresh preserves verified menu and forecast page; successful revocation takes effect", async ({ page }) => {
  const state = await setup(page);
  const layout = page.locator(".dashboard-app");
  await expect(layout).toBeVisible();
  const menu = page.getByRole('button', { name: 'Dự báo', exact: true });
  await expect(menu).toBeVisible();
  state.change(502);
  await state.refresh();
  await expect(page.locator(".dashboard-session-error")).toContainText("Hệ thống sẽ tự thử lại");
  await expect(layout).toBeVisible();
  await expect(menu).toBeVisible();
  await expect(page.getByText("Bạn chưa có quyền", { exact: false })).toHaveCount(0);
  state.change(200, []);
  await state.refresh();
  await expect(page.locator(".dashboard-session-error")).toHaveCount(0);
  await expect(menu).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Chạy dự báo', exact: true })).toHaveCount(0);
});

test("initial failure grants no permissions and exposes retry", async ({ page }) => {
  const state = await setup(page, { firstFailure: true });
  await expect(page.locator(".dashboard-app")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Thử lại", exact: true })).toBeVisible();
  state.change(200);
  await page.getByRole("button", { name: "Thử lại", exact: true }).click();
  await expect(page.locator(".dashboard-app")).toBeVisible();
});

test("403 or 401 never preserves authenticated UI permissions", async ({ page }) => {
  const state = await setup(page);
  await expect(page.locator(".dashboard-app")).toBeVisible();
  state.change(403);
  await state.refresh();
  await expect(page.locator(".dashboard-app")).toHaveCount(0);
  state.change(200);
  await page.getByRole("button", { name: "Thử lại", exact: true }).click();
  await expect(page.locator(".dashboard-app")).toBeVisible();
  state.change(401);
  await state.refresh();
  await expect(page.locator(".dashboard-app")).toHaveCount(0);
  await expect.poll(() => page.evaluate(() => localStorage.getItem("access_token"))).toBeNull();
});

test("transient /me failure preserves this session; explicit /me 403 removes it", async ({ page }) => {
  const state = await setup(page);
  await expect(page.locator(".dashboard-app")).toBeVisible();
  state.me(502);
  await page.evaluate(() => window.dispatchEvent(new Event("auth-permissions-refresh")));
  await expect(page.locator(".dashboard-session-error")).toBeVisible();
  await expect(page.locator(".dashboard-app")).toBeVisible();
  state.me(403);
  await page.getByRole("button", { name: "Thử lại", exact: true }).click();
  await expect(page.locator(".dashboard-app")).toHaveCount(0);
});
