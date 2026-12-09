import { test, expect, type Page } from "@playwright/test";

const admin = { ma_nguoi_dung: "admin-test", ho_ten: "Admin Test", vai_tro: "ADMIN", trang_thai: "HOAT_DONG" };
const member = { ma_nguoi_dung: "member-test", ho_ten: "Member Test", vai_tro: "TEST", trang_thai: "HOAT_DONG" };
const rights = [{ chuc_nang: "tai_khoan", thao_tac: "XEM" }, { chuc_nang: "san_pham", thao_tac: "XEM" }];
type Mode = number | "network" | "hang";

async function setup(page: Page, seed = true) {
  const state = {
    me: 200 as Mode, permissions: 200 as Mode, identity: admin,
    details: rights, meCalls: 0, permissionCalls: 0, logoutBlocked: false,
    release: () => {}, releaseLogout: () => {},
  };
  await page.clock.install();
  if (seed) await page.addInitScript(() => sessionStorage.setItem("access_token", "admin-token"));
  await page.route("**/api/**", async route => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/auth/login")) {
      const account = route.request().postDataJSON().ma_nguoi_dung;
      state.identity = account === "member-test" ? member : admin;
      return route.fulfill({ json: { access_token: `${account}-token`, user: state.identity } });
    }
    if (path.endsWith("/auth/logout")) {
      if (state.logoutBlocked) await new Promise<void>(resolve => { state.releaseLogout = resolve; });
      return route.fulfill({ json: { message: "Logged out" } });
    }
    const isMe = path.endsWith("/auth/me");
    if (isMe || path.endsWith("/phan-quyen/cua-toi")) {
      if (isMe) state.meCalls++; else state.permissionCalls++;
      const mode = isMe ? state.me : state.permissions;
      if (mode === "network") return route.abort("failed");
      if (mode === "hang") {
        // Used to deliver a response from an old session after another login.
        await new Promise<void>(resolve => { state.release = resolve; });
        return route.fulfill({ status: 401, json: { detail: "Old session expired" } }).catch(() => {});
      }
      return route.fulfill({ status: mode, json: mode !== 200 ? { detail: "Denied or temporary failure" }
        : isMe ? state.identity : { ...state.identity, chi_tiet: state.details } });
    }
    // Business requests are isolated too; these tests never access a real API.
    return route.fulfill({ status: 503, json: { detail: "Isolated business API" } });
  });
  await page.goto("/tests/fixtures/session.html");
  return state;
}

const layout = (page: Page) => page.locator(".dashboard-app");
const banner = (page: Page) => page.locator(".dashboard-session-error");
const products = (page: Page) => page.getByRole("button", { name: "Quản lý sản phẩm", exact: true });
async function refresh(page: Page) {
  await page.evaluate(() => window.dispatchEvent(new Event("auth-permissions-refresh")));
}
async function signIn(page: Page, account: string) {
  await page.getByLabel("Tên đăng nhập", { exact: true }).fill(account);
  await page.getByLabel("Mật khẩu", { exact: true }).fill("test-only-password");
  await page.getByRole("button", { name: /^đăng nhập$/i }).click();
}

test("normal ADMIN session uses only returned permissions", async ({ page }) => {
  const state = await setup(page);
  await expect(products(page)).toBeVisible();
  await expect(page.getByRole("button", { name: "Dự báo", exact: true })).toHaveCount(0);
  expect(state.permissionCalls).toBeGreaterThan(0);
  await expect(banner(page)).toHaveCount(0);
});

for (const endpoint of ["me", "permissions"] as const) {
  test(`${endpoint}: network failure preserves menu and automatic retry recovers current data`, async ({ page }) => {
    const state = await setup(page);
    await expect(products(page)).toBeVisible();
    state[endpoint] = "network";
    await refresh(page);
    await expect(banner(page)).toBeVisible();
    await expect(products(page)).toBeVisible();
    state[endpoint] = 200;
    state.identity = { ...admin, ho_ten: "Updated Admin" };
    state.details = [{ chuc_nang: "san_pham", thao_tac: "XEM" }];
    await page.clock.fastForward(2100);
    await expect(banner(page)).toHaveCount(0);
    await expect(page.getByText("Updated Admin", { exact: true })).toBeVisible();
    await expect(products(page)).toBeVisible();
    await expect(page.getByRole("button", { name: "Quản lý tài khoản", exact: true })).toHaveCount(0);
  });

  test(`${endpoint}: timeout preserves rights and online event recovers`, async ({ page }) => {
    const state = await setup(page);
    await expect(products(page)).toBeVisible();
    state[endpoint] = "hang";
    const calls = endpoint === "me" ? state.meCalls : state.permissionCalls;
    await refresh(page);
    await expect.poll(() => endpoint === "me" ? state.meCalls : state.permissionCalls).toBeGreaterThan(calls);
    await page.clock.fastForward(15100);
    await expect(banner(page)).toBeVisible();
    await expect(products(page)).toBeVisible();
    state[endpoint] = 200;
    await page.evaluate(() => window.dispatchEvent(new Event("online")));
    await expect(banner(page)).toHaveCount(0);
    state.release();
    await expect(products(page)).toBeVisible();
  });

  test(`${endpoint}: 401 clears both token stores and shows login`, async ({ page }) => {
    const state = await setup(page);
    await expect(products(page)).toBeVisible();
    state[endpoint] = 401;
    await refresh(page);
    await expect(layout(page)).toHaveCount(0);
    await expect(page.getByRole("button", { name: /^đăng nhập$/i })).toBeVisible();
    await expect(page.getByRole("alert")).toContainText("hết hạn hoặc không hợp lệ");
    expect(await page.evaluate(() => [localStorage.getItem("access_token"), sessionStorage.getItem("access_token")])).toEqual([null, null]);
  });

  test(`${endpoint}: 403 discards verified rights; following outage cannot restore them`, async ({ page }) => {
    const state = await setup(page);
    await expect(products(page)).toBeVisible();
    state[endpoint] = 403;
    await refresh(page);
    await expect(layout(page)).toHaveCount(0);
    await expect(page.getByRole("alert")).toContainText("Quyền truy cập bị từ chối");
    state[endpoint] = "network";
    await page.getByRole("button", { name: "Thử lại", exact: true }).click();
    await expect(page.getByRole("alert")).toContainText("Hệ thống sẽ tự thử lại");
    await expect(products(page)).toHaveCount(0);
    state[endpoint] = 200;
    state.details = [];
    await page.clock.fastForward(2100);
    await expect(layout(page)).toBeVisible();
    await expect(products(page)).toHaveCount(0);
  });
}

test("retry backs off during repeated 503 and a successful response applies revocation", async ({ page }) => {
  const state = await setup(page);
  await expect(products(page)).toBeVisible();
  state.permissions = 503;
  await refresh(page);
  await expect(banner(page)).toBeVisible();
  const first = state.permissionCalls;
  await page.clock.fastForward(2100);
  await expect.poll(() => state.permissionCalls).toBe(first + 1);
  await page.clock.fastForward(2100);
  expect(state.permissionCalls).toBe(first + 1);
  state.permissions = 200;
  state.details = [];
  await page.clock.fastForward(2100);
  await expect(banner(page)).toHaveCount(0);
  await expect(products(page)).toHaveCount(0);
  await expect(page.getByText("Bạn chưa được cấp quyền xem dashboard tương ứng.")).toBeVisible();
});

test("first connection failure grants no ADMIN rights; manual retry recovers", async ({ page }) => {
  const state = await setup(page, false);
  state.permissions = "network";
  await signIn(page, "admin-test");
  await expect(page.getByRole("alert")).toContainText("Hệ thống sẽ tự thử lại");
  await expect(layout(page)).toHaveCount(0);
  state.permissions = 200;
  await page.getByRole("button", { name: "Thử lại", exact: true }).click();
  await expect(products(page)).toBeVisible();
});

test("logout ends UI immediately; delayed logout cannot erase another account", async ({ page }) => {
  const state = await setup(page);
  await expect(products(page)).toBeVisible();
  state.logoutBlocked = true;
  await page.getByRole("button", { name: "Đăng xuất", exact: true }).click();
  await page.getByRole("alertdialog").getByRole("button", { name: "Đăng xuất", exact: true }).click();
  await expect(layout(page)).toHaveCount(0);
  state.details = [];
  state.permissions = "network";
  await signIn(page, "member-test");
  await expect(page.getByRole("alert")).toContainText("Hệ thống sẽ tự thử lại");
  await expect(products(page)).toHaveCount(0);
  state.permissions = 200;
  await page.clock.fastForward(2100);
  await expect(page.getByText("Member Test", { exact: true })).toBeVisible();
  const loggedOut = page.waitForResponse(response => response.url().endsWith("/api/auth/logout"));
  state.releaseLogout();
  await loggedOut;
  await expect.poll(() => page.evaluate(() => sessionStorage.getItem("access_token"))).toBe("member-test-token");
  await refresh(page);
  await expect(layout(page)).toBeVisible();
  await expect(products(page)).toHaveCount(0);
});

test("role change invalidates old rights even when the next permission request fails", async ({ page }) => {
  const state = await setup(page);
  await expect(products(page)).toBeVisible();
  state.identity = { ...admin, vai_tro: "TEST" };
  state.permissions = "network";
  await refresh(page);
  await expect(layout(page)).toHaveCount(0);
  state.identity = admin;
  state.me = "network";
  await page.getByRole("button", { name: "Thử lại", exact: true }).click();
  await expect(products(page)).toHaveCount(0);
});

test("old 401 response cannot expire a session introduced by storage change", async ({ page }) => {
  const state = await setup(page);
  await expect(products(page)).toBeVisible();
  state.me = "hang";
  const calls = state.meCalls;
  await refresh(page);
  await expect.poll(() => state.meCalls).toBeGreaterThan(calls);
  state.me = "network";
  await page.evaluate(() => {
    sessionStorage.removeItem("access_token");
    localStorage.setItem("access_token", "member-token");
    window.dispatchEvent(new StorageEvent("storage", { key: "access_token" }));
  });
  await expect(layout(page)).toHaveCount(0);
  state.release();
  state.identity = member;
  state.details = [];
  state.me = 200;
  await page.getByRole("button", { name: "Thử lại", exact: true }).click();
  await expect(page.getByText("Member Test", { exact: true })).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem("access_token"))).toBe("member-token");
  await expect(products(page)).toHaveCount(0);
});

for (const endpoint of ["me", "permissions"] as const) {
  test(`${endpoint}: stale 401 outside refresh does not clear a newer token`, async ({ page }) => {
    const state = await setup(page);
    await expect(products(page)).toBeVisible();
    state[endpoint] = "hang";
    const before = endpoint === "me" ? state.meCalls : state.permissionCalls;
    // Exercise shared service guards without App's AbortController cancelling the request.
    await page.evaluate(async target => {
      const sessionWindow = window as typeof window & { staleRequest?: Promise<unknown> };
      if (target === "me") {
        const { getMe } = await import("/src/services/authService.ts");
        sessionWindow.staleRequest = getMe().catch(() => null);
      } else {
        const { getMyPermissions } = await import("/src/services/phanQuyenService.ts");
        sessionWindow.staleRequest = getMyPermissions().catch(() => null);
      }
    }, endpoint);
    await expect.poll(() => endpoint === "me" ? state.meCalls : state.permissionCalls).toBeGreaterThan(before);
    await page.evaluate(() => {
      sessionStorage.setItem("access_token", "replacement-token");
    });
    state.release();
    await page.evaluate(async () => {
      await (window as typeof window & { staleRequest?: Promise<unknown> }).staleRequest;
    });
    expect(await page.evaluate(() => sessionStorage.getItem("access_token"))).toBe("replacement-token");
    state[endpoint] = "network";
    await refresh(page);
    await expect(layout(page)).toHaveCount(0);
  });
}
