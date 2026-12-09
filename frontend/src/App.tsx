// //D:\KLTN\KLTN\frontend\src\App.tsx
// // import { useEffect, useRef, useState } from "react";
// // import Login from "./pages/auth/Login";
// // import {
// //   clearAuth,
// //   getMe,
// //   getToken,
// //   logout,
// //   type User,
// // } from "./services/authService";
// // import { AuthContext } from "./auth/AuthContext";
// // import MainLayout from "./components/layout/MainLayout";
// // import { ErrorState, LoadingState } from "./components/common/PurchaseUI";
// // export default function App() {
// //   const [user, setUser] = useState<User | null>(null);
// //   const [checking, setChecking] = useState(Boolean(getToken()));
// //   const [error, setError] = useState("");
// //   const requestVersion = useRef(0);
// //   const endSession = () => {
// //     clearAuth();
// //     setUser(null);
// //     setError("");
// //     setChecking(false);
// //   };
// //   async function refreshPermissions() {
// //     const token = getToken();
// //     if (!token) return;
// //     const version = ++requestVersion.current;
// //     try {
// //       const current = await getMe();
// //       if (getToken() !== token || requestVersion.current !== version) return;
// //       if (current.trang_thai !== "HOAT_DONG") {
// //         endSession();
// //         return;
// //       }
// //       setUser(current);
// //       setError("");
// //     } catch (cause) {
// //       if (getToken() === token && requestVersion.current === version)
// //         setError(
// //           cause instanceof Error
// //             ? cause.message
// //             : "Không thể kiểm tra phiên đăng nhập.",
// //         );
// //     } finally {
// //       setChecking(false);
// //     }
// //   }
// //   useEffect(() => {
// //     void refreshPermissions();
// //     const refresh = () => {
// //       if (document.visibilityState === "visible") void refreshPermissions();
// //     };
// //     window.addEventListener("focus", refresh);
// //     window.addEventListener("auth-permissions-refresh", refresh);
// //     window.addEventListener("auth-session-expired", endSession);
// //     const timer = window.setInterval(refresh, 60000);
// //     return () => {
// //       clearInterval(timer);
// //       window.removeEventListener("focus", refresh);
// //       window.removeEventListener("auth-permissions-refresh", refresh);
// //       window.removeEventListener("auth-session-expired", endSession);
// //     };
// //   }, []);
// //   if (checking) return <main style={{ padding: 40, textAlign: 'center' }}><p role="status">Đang kiểm tra phiên đăng nhập...</p></main>;
// //   if (!user && error && getToken())
// //     return (
// //       <main className="pm-session">
// //         <ErrorState message={error} retry={() => void refreshPermissions()} />
// //         <button className="pm-btn" onClick={endSession}>
// //           Đăng nhập lại
// //         </button>
// //       </main>
// //     );
// //   if (!user) return <Login onLoginSuccess={setUser} />;
// //   return (
// //     <AuthContext.Provider value={{ user, refreshPermissions }}>
// //       <MainLayout
// //         onLogout={() => {
// //           void logout().finally(endSession);
// //         }}
// //       />
// //     </AuthContext.Provider>
// //   );
// // }


// //D:\KLTN\KLTN\frontend\src\App.tsx
// import { useCallback, useEffect, useRef, useState } from "react";
// import Login from "./pages/auth/Login";
// import { clearAuth, getMe, getToken, logout, type User } from "./services/authService";
// import { getMyPermissions } from "./services/phanQuyenService";
// import { permissionDetailsToKeys } from "./auth/permissions";
// import { AuthContext } from "./auth/AuthContext";
// import MainLayout from "./components/layout/MainLayout";

// export default function App() {
//   const [user, setUser] = useState<User | null>(null);
//   const [checking, setChecking] = useState(Boolean(getToken()));
//   const [error, setError] = useState("");
//   const version = useRef(0);
//   const pending = useRef<{ token: string; promise: Promise<void> } | null>(null);

//   const endSession = useCallback(() => {
//     version.current += 1;
//     pending.current = null;
//     clearAuth();
//     setUser(null);
//     setError("");
//     setChecking(false);
//   }, []);

//   const refreshPermissions = useCallback(async (): Promise<void> => {
//     const token = getToken();
//     if (!token) { endSession(); return; }
//     if (pending.current?.token === token) return pending.current.promise;
//     const requestVersion = ++version.current;
//     const promise = (async () => {
//       try {
//         const current = await getMe();
//         if (getToken() !== token || requestVersion !== version.current) return;
//         if (current.trang_thai !== "HOAT_DONG") { endSession(); return; }
//         const result = await getMyPermissions();
//         if (getToken() !== token || requestVersion !== version.current) return;
//         if (result.ma_nguoi_dung !== current.ma_nguoi_dung || result.vai_tro !== current.vai_tro ||
//             !Array.isArray(result.chi_tiet) || !result.chi_tiet.every(item => item != null &&
//               typeof item.chuc_nang === "string" && typeof item.thao_tac === "string")) {
//           throw new Error("Thông tin quyền truy cập không hợp lệ.");
//         }
//         setUser({ ...current, permissions: permissionDetailsToKeys(result.chi_tiet) });
//         setError("");
//       } catch (cause) {
//         if (getToken() !== token || requestVersion !== version.current) return;
//         setError(cause instanceof Error ? cause.message : "Không tải được quyền truy cập.");
//         // Không giữ quyền cũ khi không kiểm tra được quyền hiện tại.
//         setUser(previous => previous ? { ...previous, permissions: [] } : null);
//       } finally {
//         if (requestVersion === version.current) setChecking(false);
//       }
//     })();
//     pending.current = { token, promise };
//     try { await promise; }
//     finally { if (pending.current?.promise === promise) pending.current = null; }
//   }, [endSession]);

//   useEffect(() => {
//     void refreshPermissions();
//     const refresh = () => {
//       if (document.visibilityState === "visible" && getToken()) void refreshPermissions();
//     };
//     window.addEventListener("focus", refresh);
//     window.addEventListener("auth-permissions-refresh", refresh);
//     window.addEventListener("milano:permissions-changed", refresh);
//     window.addEventListener("auth-session-expired", endSession);
//     const timer = window.setInterval(refresh, 60000);
//     return () => {
//       window.clearInterval(timer);
//       window.removeEventListener("focus", refresh);
//       window.removeEventListener("auth-permissions-refresh", refresh);
//       window.removeEventListener("milano:permissions-changed", refresh);
//       window.removeEventListener("auth-session-expired", endSession);
//     };
//   }, [refreshPermissions, endSession]);

//   if (checking) return <main style={{ padding: 40 }} role="status">Đang kiểm tra phiên đăng nhập...</main>;
//   if (!user && error && getToken()) return (
//     <main className="pm-session">
//       <p role="alert">{error}</p>
//       <button type="button" onClick={() => void refreshPermissions()}>Thử lại</button>
//       <button type="button" onClick={endSession}>Đăng nhập lại</button>
//     </main>
//   );
//   if (!user) return <Login onLoginSuccess={() => {
//     setChecking(true);
//     void refreshPermissions();
//   }} />;
//   return (
//     <AuthContext.Provider value={{ user, refreshPermissions }}>
//       {error && <div className="dashboard-session-error" role="alert">
//         {error} <button type="button" onClick={() => void refreshPermissions()}>Thử lại</button>
//       </div>}
//       <MainLayout onLogout={async () => { try { await logout(); } finally { endSession(); } }} />
//     </AuthContext.Provider>
//   );
// }

//D:\KLTN_511\KLTN\frontend\src\App.tsx
import { useCallback, useEffect, useRef, useState } from "react";
import Login from "./pages/auth/Login";
import { clearAuth, getMe, getToken, logout, type User } from "./services/authService";
import { getMyPermissions } from "./services/phanQuyenService";
import { permissionDetailsToKeys } from "./auth/permissions";
import { AuthContext } from "./auth/AuthContext";
import MainLayout from "./components/layout/MainLayout";

const REFRESH_TIMEOUT_MS = 15000;
const RETRY_DELAYS_MS = [2000, 4000, 8000, 16000, 30000];

function isTemporaryFailure(cause: unknown): boolean {
  if (!(cause instanceof Error)) return false;
  if ("status" in cause && typeof cause.status === "number") {
    return cause.status === 408 || cause.status === 429 || cause.status >= 500;
  }
  return cause instanceof TypeError || cause.name === "AbortError" || cause.name === "TimeoutError";
}

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [checking, setChecking] = useState(Boolean(getToken()));
  const [error, setError] = useState("");
  const [sessionNotice, setSessionNotice] = useState("");
  const version = useRef(0);
  const pending = useRef<{ token: string; promise: Promise<void> } | null>(null);
  const queued = useRef(false);
  const verified = useRef<{ token: string; user: User } | null>(null);
  const refreshToken = useRef<string | null>(null);
  const controller = useRef<AbortController | null>(null);
  const retryTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const retryAttempt = useRef(0);
  const cancelRetry = useCallback(() => {
    if (retryTimer.current !== null) clearTimeout(retryTimer.current);
    retryTimer.current = null;
  }, []);
  const endSession = useCallback(() => {
    version.current += 1;
    pending.current = null;
    queued.current = false;
    controller.current?.abort();
    controller.current = null;
    cancelRetry();
    retryAttempt.current = 0;
    verified.current = null;
    refreshToken.current = null;
    setSessionNotice("");
    clearAuth(); setUser(null); setError(""); setChecking(false);
  }, [cancelRetry]);
  const expireSession = useCallback(() => {
    endSession();
    setSessionNotice("Phiên đăng nhập đã hết hạn hoặc không hợp lệ. Vui lòng đăng nhập lại.");
  }, [endSession]);

  const refreshPermissions = useCallback(async function refresh(): Promise<void> {
    const token = getToken();
    if (!token) { endSession(); return; }
    if (pending.current?.token === token) {
      // A save event may arrive during an older request. Fetch again after it,
      // rather than treating the pre-save response as the latest permissions.
      queued.current = true;
      return pending.current.promise;
    }
    cancelRetry();
    controller.current?.abort();
    if (refreshToken.current !== token) {
      refreshToken.current = token;
      verified.current = null;
      retryAttempt.current = 0;
      setUser(null);
    }
    const requestVersion = ++version.current;
    const requestController = new AbortController();
    controller.current = requestController;
    const timeout = setTimeout(() => requestController.abort(), REFRESH_TIMEOUT_MS);
    let retry = false;
    const promise = (async () => {
      try {
        const current = await getMe(requestController.signal);
        if (getToken() !== token || requestVersion !== version.current) return;
        if (current.trang_thai !== "HOAT_DONG") { endSession(); return; }
        // Never carry permissions into a different account, role or session.
        if (verified.current && (verified.current.user.ma_nguoi_dung !== current.ma_nguoi_dung ||
            verified.current.user.vai_tro !== current.vai_tro)) {
          verified.current = null;
          setUser(null);
        }
        const result = await getMyPermissions(requestController.signal);
        if (getToken() !== token || requestVersion !== version.current) return;
        if (result.ma_nguoi_dung !== current.ma_nguoi_dung || result.vai_tro !== current.vai_tro ||
          !Array.isArray(result.chi_tiet) || !result.chi_tiet.every(item => item != null &&
            typeof item.chuc_nang === "string" && typeof item.thao_tac === "string")) {
          throw new Error("Thông tin quyền truy cập không hợp lệ.");
        }
        // Do not synthesize permissions from a role or username here.
        const nextUser = { ...current, permissions: permissionDetailsToKeys(result.chi_tiet) };
        verified.current = { token, user: nextUser };
        setUser(nextUser);
        retryAttempt.current = 0;
        setError("");
        setSessionNotice("");
      } catch (cause) {
        if (getToken() !== token || requestVersion !== version.current) return;
        const status = cause instanceof Error && "status" in cause ? cause.status : undefined;
        if (status === 401) { expireSession(); return; }
        retry = isTemporaryFailure(cause);
        setError(status === 403
          ? "Quyền truy cập bị từ chối. Vui lòng liên hệ quản trị viên hoặc thử lại sau khi quyền được cập nhật."
          : retry ? "Không thể kết nối hoặc máy chủ tạm thời gián đoạn. Hệ thống sẽ tự thử lại."
          : cause instanceof Error ? cause.message : "Không tải được quyền truy cập.");
        // Transient failures do not revoke previously verified UI permissions.
        // Every protected API continues to enforce current server permissions.
        if (!retry || verified.current?.token !== token) {
          verified.current = null;
          setUser(null);
        }
      } finally {
        clearTimeout(timeout);
        if (controller.current === requestController) controller.current = null;
        if (requestVersion === version.current) setChecking(false);
      }
    })();
    pending.current = { token, promise };
    try { await promise; }
    finally {
      if (pending.current?.promise === promise) {
        pending.current = null;
        if (queued.current && getToken() === token) {
          queued.current = false;
          void refresh();
        } else if (retry && getToken() === token && requestVersion === version.current) {
          const delay = RETRY_DELAYS_MS[Math.min(retryAttempt.current++, RETRY_DELAYS_MS.length - 1)];
          retryTimer.current = setTimeout(() => {
            retryTimer.current = null;
            if (getToken() === token) void refresh();
          }, delay);
        }
      }
    }
  }, [cancelRetry, endSession, expireSession]);

  useEffect(() => {
    void refreshPermissions();
    const refresh = () => {
      if (document.visibilityState === "visible" && getToken()) void refreshPermissions();
    };
    window.addEventListener("focus", refresh);
    window.addEventListener("online", refresh);
    const storageChanged = (event: StorageEvent) => {
      if (event.key === "access_token" || event.key === null) void refreshPermissions();
    };
    window.addEventListener("storage", storageChanged);
    document.addEventListener("visibilitychange", refresh);
    window.addEventListener("auth-permissions-refresh", refresh);
    window.addEventListener("milano:permissions-changed", refresh);
    window.addEventListener("auth-session-expired", expireSession);
    const timer = window.setInterval(refresh, 60000);
    return () => {
      window.clearInterval(timer);
      cancelRetry();
      version.current += 1;
      controller.current?.abort();
      pending.current = null;
      queued.current = false;
      window.removeEventListener("focus", refresh);
      window.removeEventListener("online", refresh);
      window.removeEventListener("storage", storageChanged);
      document.removeEventListener("visibilitychange", refresh);
      window.removeEventListener("auth-permissions-refresh", refresh);
      window.removeEventListener("milano:permissions-changed", refresh);
      window.removeEventListener("auth-session-expired", expireSession);
    };
  }, [refreshPermissions, expireSession, cancelRetry]);

  if (checking) return <main className="pm-session" role="status">Đang kiểm tra phiên đăng nhập...</main>;
  if (!user && error && getToken()) return (
    <main className="pm-session">
      <p role="alert">{error}</p>
      <button type="button" onClick={() => void refreshPermissions()}>Thử lại</button>
      <button type="button" onClick={endSession}>Đăng nhập lại</button>
    </main>
  );
  if (!user) return <>
    {sessionNotice && <p role="alert">{sessionNotice}</p>}
    <Login onLoginSuccess={() => {
      verified.current = null;
      setUser(null);
      setSessionNotice("");
      setChecking(true);
      void refreshPermissions();
    }} />
  </>;
  return (
    <AuthContext.Provider value={{ user, refreshPermissions }}>
      <div className="dashboard-app">
        {error && <div className="dashboard-session-error" role="alert">
          {error} <button type="button" onClick={() => void refreshPermissions()}>Thử lại</button>
        </div>}
        <MainLayout onLogout={async () => {
          const request = logout();
          endSession();
          // Local logout is immediate, including when the API is unreachable.
          try { await request; } catch { /* The local session has already ended. */ }
        }} />
      </div>
    </AuthContext.Provider>
  );
}
