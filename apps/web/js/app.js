/**
 * TuneRight SPA Entrypoint (apps/web/js/app.js)
 * - Loads public bootstrap config (/api/v1/public/bootstrap)
 * - Restores active session & in-memory CSRF token (/api/v1/auth/me) using RAM-only state
 * - Registers all 6 MVP modules & routes aligned 100% with vercel.json
 */

import { el } from "./dom.js";
import { api } from "./api.js";
import { setAuth, setBootstrap } from "./state.js";
import { initRouterListeners, registerRoute, resolveCurrentRoute, setNotFound } from "./router.js";
import { mountPublicPage } from "./components/layout.js";

import { renderHomePage } from "./pages/home.js";
import { renderEstimatorPage } from "./pages/estimator.js";
import { renderTriagePage } from "./pages/triage.js";
import { renderQuickLookupPage } from "./pages/quick_lookup.js";
import { renderFaqPage, renderKnowledgeDetailPage, renderKnowledgeListPage } from "./pages/knowledge.js";
import { renderLegalPage } from "./pages/legal.js";
import {
  renderAdminLoginPage,
  renderAdminMfaPage,
  renderClientLoginPage,
  renderClientRegisterPage,
} from "./pages/auth.js";
import { renderClientPortalPage } from "./pages/client_portal.js";
import { renderClientPrivacyPage } from "./pages/client_privacy.js";
import { renderAdminRoute } from "./pages/admin_ops.js";

function renderNotFoundPage() {
  const node = el(
    "section",
    { style: "padding-block: 72px;" },
    el(
      "div",
      { className: "container", style: "max-width:600px;" },
      el(
        "div",
        { className: "panel" },
        el("h1", { style: "font-size:28px;", text: "Không tìm thấy trang yêu cầu" }),
        el("p", {
          className: "text-sm text-muted mt-3 mb-5",
          text: "Đường dẫn bạn vừa mở không tồn tại hoặc đã được chuyển vị trí. Bạn có thể quay về Trang chủ hoặc dùng công cụ Ước tính chi phí tham khảo.",
        }),
        el(
          "div",
          { className: "flex flex-wrap gap-2" },
          el("a", { href: "/", className: "btn btn-night", text: "Về Trang chủ" }),
          el("a", { href: "/du-toan-chi-phi", className: "btn btn-primary", text: "Ước tính chi phí" }),
          el("a", { href: "/sang-loc", className: "btn btn-outline", text: "Sàng lọc miễn phí" })
        )
      )
    )
  );
  mountPublicPage("/404", node, "Không tìm thấy trang");
}

function setupRoutes() {
  // M1, M2, M3, M4 Public Quick Lookup
  registerRoute("/", renderHomePage);
  registerRoute("/du-toan-chi-phi", renderEstimatorPage);
  registerRoute("/sang-loc", renderTriagePage);
  registerRoute("/tra-cuu-ho-so", renderQuickLookupPage);

  // M5 Knowledge, FAQ & 5 Mandatory Legal Pages
  registerRoute("/kien-thuc", renderKnowledgeListPage);
  registerRoute("/kien-thuc/:slug", renderKnowledgeDetailPage);
  registerRoute("/hoi-dap", renderFaqPage);
  registerRoute("/phap-ly/:slug", renderLegalPage);

  // M4 Client Portal Auth & Workspace
  registerRoute("/khach-hang/dang-nhap", renderClientLoginPage);
  registerRoute("/khach-hang/dang-ky", renderClientRegisterPage);
  registerRoute("/khach-hang/quyen-du-lieu", renderClientPrivacyPage);
  registerRoute("/khach-hang/ho-so/:caseUuid", renderClientPortalPage);
  registerRoute("/khach-hang/ho-so", renderClientPortalPage);
  registerRoute("/khach-hang", renderClientPortalPage);

  // M6 Internal Ops Portal Auth, 2FA & Sub-routes
  registerRoute("/quan-tri/dang-nhap", renderAdminLoginPage);
  registerRoute("/quan-tri/mfa", renderAdminMfaPage);
  registerRoute("/quan-tri/:section/:itemId", renderAdminRoute);
  registerRoute("/quan-tri/:section", renderAdminRoute);
  registerRoute("/quan-tri", renderAdminRoute);

  setNotFound(renderNotFoundPage);
}

async function boot() {
  // Load public bootstrap and active auth session in parallel
  const [bootRes, meRes] = await Promise.allSettled([
    api.get("/api/v1/public/bootstrap"),
    api.get("/api/v1/auth/me"),
  ]);

  if (bootRes.status === "fulfilled" && bootRes.value) {
    setBootstrap(bootRes.value);
  }
  if (meRes.status === "fulfilled" && meRes.value) {
    setAuth(meRes.value);
  } else {
    setAuth(null);
  }

  setupRoutes();
  initRouterListeners();
  await resolveCurrentRoute();
}

boot();
