/**
 * Core Layout Shell, Navigation, Footer, Toasts, Native Modal Dialog,
 * Zero-PII Zalo Handoff Modal & Reusable 5-Step Progress Grid.
 */

import { clear, el, icon } from "../dom.js";
import {
  FIVE_STEPS,
  LEGAL_PAGES_NAV,
  NATURAL_DISCLAIMERS,
  PRE_GOLIVE_NOTICE,
  ROLE_SHORT,
  labelOf,
} from "../labels.js";
import { getState, isInternalRole, isStagingMode, setAuth } from "../state.js";
import { api } from "../api.js";
import { navigate } from "../router.js";

let headerCleanupController = null;

/* ==========================================================================
 * Toast & Dialog Utilities
 * ========================================================================== */

export function showToast(message, variant = "info", durationMs = 4200) {
  const region = document.getElementById("toast-region");
  if (!region) return;
  const variantClass = variant === "ok" ? "is-ok" : variant === "err" ? "is-err" : "";
  const toast = el(
    "div",
    { className: `toast ${variantClass}`.trim(), role: "status" },
    el("span", { text: message }),
    el(
      "button",
      {
        type: "button",
        className: "toast-close",
        "aria-label": "Đóng thông báo",
        on: { click: () => toast.remove() },
      },
      icon("close", 15)
    )
  );
  region.appendChild(toast);
  window.setTimeout(() => {
    if (toast.isConnected) toast.remove();
  }, durationMs);
}

export function openDialog({ title, bodyNode, footerNodes = [] }) {
  const dlg = document.getElementById("app-dialog");
  if (!dlg) return;
  clear(dlg);

  const head = el(
    "div",
    { className: "dialog-head" },
    el("h3", { text: title }),
    el(
      "button",
      {
        type: "button",
        className: "icon-btn",
        "aria-label": "Đóng hộp thoại",
        on: { click: closeDialog },
      },
      icon("close", 16)
    )
  );

  const body = el("div", { className: "dialog-body" }, bodyNode);
  dlg.appendChild(head);
  dlg.appendChild(body);

  if (footerNodes.length > 0) {
    dlg.appendChild(el("div", { className: "dialog-foot" }, ...footerNodes));
  }

  // Light dismiss on backdrop click (strictly via addEventListener)
  if (!dlg.dataset.backdropBound) {
    dlg.addEventListener("click", (e) => {
      if (e.target === dlg) closeDialog();
    });
    dlg.dataset.backdropBound = "1";
  }

  if (typeof dlg.showModal === "function") {
    if (!dlg.open) dlg.showModal();
  } else {
    dlg.setAttribute("open", "true");
  }
}

export function closeDialog() {
  const dlg = document.getElementById("app-dialog");
  if (!dlg) return;
  if (typeof dlg.close === "function" && dlg.open) {
    dlg.close();
  } else {
    dlg.removeAttribute("open");
  }
}

export async function copyText(value) {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(value);
      return true;
    }
  } catch {
    // fallback below
  }
  const ta = el("textarea", { value, className: "sr-only" });
  document.body.appendChild(ta);
  ta.select();
  let ok = false;
  try {
    ok = document.execCommand("copy");
  } catch {
    ok = false;
  }
  ta.remove();
  return ok;
}

/* ==========================================================================
 * Zero-PII Zalo Handoff Modal (Strict Compliance — NEVER attach phone/email/name to URL)
 * ========================================================================== */

export function openZaloModal({ caseCode = "", copyMessage = "", contextNote = "" } = {}) {
  const { bootstrap } = getState();
  const safeCode = caseCode ? String(caseCode).replace(/[^A-Za-z0-9_-]/g, "").slice(0, 32) : "";
  const message =
    copyMessage ||
    (safeCode
      ? `Chào TuneRight, mình cần trao đổi tiếp về hồ sơ mã ${safeCode}.`
      : "Chào TuneRight, mình muốn hỏi nhanh về thủ tục bản quyền âm nhạc cho quán.");

  const rawPlaceholder = bootstrap?.owner_placeholders?.zalo_url || "";
  const hasRealZaloUrl = /^https:\/\/(zalo\.me|oa\.zalo\.me)\/[A-Za-z0-9._-]+$/i.test(rawPlaceholder);

  const copyBtn = el(
    "button",
    {
      type: "button",
      className: "btn btn-sm btn-outline",
      on: {
        click: async () => {
          const ok = await copyText(message);
          showToast(ok ? "Đã chép tin nhắn mẫu không chứa thông tin cá nhân." : "Hãy chọn và sao chép đoạn tin nhắn mẫu.", ok ? "ok" : "info");
        },
      },
    },
    icon("copy", 14),
    el("span", { text: "Chép tin nhắn" })
  );

  const body = el(
    "div",
    { className: "flex-col gap-3-5" },
    el("p", {
      className: "text-sm",
      text:
        contextNote ||
        "Để bảo vệ dữ liệu cá nhân theo Luật 2025, đường dẫn Zalo của TuneRight hoàn toàn không gắn số điện thoại, email hay địa chỉ quán của bạn.",
    }),
    el(
      "div",
      { className: "zalo-copy-row" },
      el("span", { className: "zalo-copy-text", text: message }),
      copyBtn
    ),
    hasRealZaloUrl
      ? el(
          "div",
          { className: "notice notice-info" },
          icon("info", 16, "notice-icon"),
          el("span", {
            text: "Bạn có thể mở ngay Zalo OA chính thức của TuneRight và dán đoạn tin nhắn trên. Vui lòng chỉ tải giấy tờ cá nhân trong Cổng Chủ quán có mã hóa riêng tư.",
          })
        )
      : el(
          "div",
          { className: "notice notice-warn" },
          icon("info", 16, "notice-icon"),
          el("span", {
            text:
              "Phiên bản chạy thử: Đường dẫn Zalo OA chính thức của TuneRight đang được hoàn thiện trước ngày mở vận hành thương mại. Bạn hãy chép sẵn tin nhắn mẫu ở trên hoặc dùng biểu mẫu Sàng lọc miễn phí ngay trên web.",
          })
        )
  );

  const footer = [
    el("button", { type: "button", className: "btn btn-outline", text: "Đóng", on: { click: closeDialog } }),
  ];

  if (hasRealZaloUrl) {
    footer.push(
      el(
        "a",
        {
          href: rawPlaceholder,
          target: "_blank",
          rel: "noopener noreferrer",
          className: "btn btn-zalo",
        },
        icon("chat", 15),
        el("span", { text: "Mở Zalo ngay" })
      )
    );
  } else {
    footer.push(
      el(
        "button",
        {
          type: "button",
          className: "btn btn-zalo",
          on: {
            click: async () => {
              await copyText(message);
              closeDialog();
              showToast("Đã chép tin nhắn mẫu! Bạn có thể tiếp tục sang mục Sàng lọc miễn phí.", "ok");
              if (!safeCode) navigate("/sang-loc");
            },
          },
        },
        icon("copy", 15),
        el("span", { text: safeCode ? "Chép mã & Đóng" : "Chép tin & Sàng lọc ngay" })
      )
    );
  }

  openDialog({
    title: safeCode ? `Trao đổi qua Zalo cho hồ sơ ${safeCode}` : "Tư vấn nhanh qua Zalo",
    bodyNode: body,
    footerNodes: footer,
  });
}

/* ==========================================================================
 * Notice & 5-Step Progress Components
 * ========================================================================== */

export function renderNotice(variant, bodyText, boldPrefix = "") {
  const iconName =
    variant === "err"
      ? "shieldAlert"
      : variant === "ok"
      ? "shieldCheck"
      : variant === "warn"
      ? "alert"
      : "info";

  const textWrap = el("div");
  if (boldPrefix) {
    textWrap.appendChild(el("strong", { text: `${boldPrefix} ` }));
  }
  textWrap.appendChild(document.createTextNode(bodyText));

  return el(
    "div",
    { className: `notice notice-${variant}` },
    icon(iconName, 17, "notice-icon"),
    textWrap
  );
}

export function renderFiveStepGrid(currentStepNumber = 0, stepNotes = {}) {
  const step = Number(currentStepNumber || 0);
  const grid = el("div", { className: "step-grid-5", role: "list", "aria-label": "Tiến độ 5 bước xử lý hồ sơ" });

  FIVE_STEPS.forEach((item) => {
    const isDone = step > item.num || (step === 5 && item.num === 5 && stepNotes.completedAll);
    const isCurrent = step === item.num && !stepNotes.completedAll;
    const cellClass = isCurrent
      ? "step-cell is-current"
      : isDone
      ? "step-cell is-done"
      : "step-cell is-upcoming";

    let statusBadge;
    if (isDone) {
      statusBadge = el("span", { className: "badge badge-ok", text: "Đã xong" });
    } else if (isCurrent) {
      statusBadge = el("span", { className: "badge badge-dark", text: "Đang xử lý" });
    } else if (item.num === step + 1) {
      statusBadge = el("span", { className: "text-xs text-muted", text: "Tiếp theo" });
    } else {
      statusBadge = el("span", { className: "text-xs text-subtle", text: "Chờ" });
    }

    grid.appendChild(
      el(
        "div",
        { className: cellClass, role: "listitem" },
        el(
          "div",
          { className: "step-cell-top" },
          el("span", { className: "step-kicker", text: `BƯỚC ${item.num}` }),
          statusBadge
        ),
        el("div", { className: "step-title", text: item.shortTitle }),
        el("div", { className: "step-desc", text: stepNotes[item.num] || item.shortDesc })
      )
    );
  });

  return grid;
}

/* ==========================================================================
 * Staging Bar, Header & Footer
 * ========================================================================== */

export function renderStagingBar() {
  if (!isStagingMode()) return null;
  return el(
    "div",
    { className: "staging-bar", role: "region", "aria-label": "Thông báo phiên bản chạy thử" },
    el(
      "div",
      { className: "container staging-bar-inner" },
      el(
        "div",
        { className: "staging-bar-left" },
        icon("headphones", 15, "staging-bar-icon"),
        el("span", { className: "staging-bar-note", text: NATURAL_DISCLAIMERS.STAGING })
      ),
      el("span", { className: "staging-bar-sep", "aria-hidden": "true", text: "|" }),
      el("span", { className: "staging-bar-loc", text: "Từ giai điệu đến giá trị kinh doanh – TP. Hồ Chí Minh" })
    )
  );
}

async function handleLogout() {
  try {
    await api.post("/api/v1/auth/logout");
  } catch {
    // Clear local state regardless
  }
  setAuth(null);
  showToast("Bạn đã đăng xuất an toàn.", "ok");
  navigate("/");
}

function renderPublicHeader(activePath) {
  if (headerCleanupController) {
    headerCleanupController.abort();
  }
  headerCleanupController = new AbortController();
  const { signal } = headerCleanupController;

  const { user } = getState();
  const isStaff = user && isInternalRole(user.role);

  const navItems = [
    { href: "/", label: "Trang chủ", match: (p) => p === "/" },
    { href: "/du-toan-chi-phi", label: "Ước tính chi phí", match: (p) => p === "/du-toan-chi-phi" },
    { href: "/sang-loc", label: "Sàng lọc miễn phí", match: (p) => p === "/sang-loc" },
    {
      href: "/kien-thuc",
      label: "Kiến thức âm nhạc",
      match: (p) => p.startsWith("/kien-thuc") || p === "/hoi-dap",
    },
    {
      href: isStaff ? "/quan-tri" : user ? "/khach-hang/ho-so" : "/khach-hang/dang-nhap",
      label: isStaff ? "Cổng Quản trị" : "Cổng Chủ quán",
      match: (p) => p.startsWith("/khach-hang") || p.startsWith("/tra-cuu-ho-so") || p.startsWith("/quan-tri"),
    },
  ];

  const drawer = el("div", { className: "mobile-drawer", id: "mobile-nav-drawer" });
  const menuBtn = el(
    "button",
    {
      type: "button",
      className: "mobile-menu-btn",
      "aria-label": "Mở danh mục điều hướng",
      "aria-expanded": "false",
      "aria-controls": "mobile-nav-drawer",
    },
    icon("menu", 20)
  );

  function closeDrawer(returnFocus = false) {
    drawer.classList.remove("is-open");
    menuBtn.setAttribute("aria-expanded", "false");
    if (returnFocus) menuBtn.focus();
  }

  menuBtn.addEventListener("click", () => {
    const opened = drawer.classList.toggle("is-open");
    menuBtn.setAttribute("aria-expanded", opened ? "true" : "false");
  });

  document.addEventListener(
    "keydown",
    (e) => {
      if (e.key === "Escape" && drawer.classList.contains("is-open")) {
        closeDrawer(true);
      }
    },
    { signal }
  );

  window.addEventListener(
    "resize",
    () => {
      if (window.innerWidth > 980 && drawer.classList.contains("is-open")) {
        closeDrawer(false);
      }
    },
    { signal }
  );

  const drawerLinks = el("div", { className: "mobile-drawer-links" });
  navItems.forEach((item) => {
    drawerLinks.appendChild(
      el(
        "a",
        {
          href: item.href,
          className: `mobile-drawer-link ${item.match(activePath) ? "is-active" : ""}`.trim(),
          on: { click: () => closeDrawer(false) },
        },
        el("span", { text: item.label }),
        icon("arrowRight", 14)
      )
    );
  });
  drawerLinks.appendChild(
    el(
      "a",
      {
        href: "/tra-cuu-ho-so",
        className: `mobile-drawer-link ${activePath === "/tra-cuu-ho-so" ? "is-active" : ""}`.trim(),
        on: { click: () => closeDrawer(false) },
      },
      el("span", { text: "Tra cứu nhanh hồ sơ" }),
      icon("search", 14)
    )
  );
  if (user) {
    drawerLinks.appendChild(
      el(
        "button",
        {
          type: "button",
          className: "btn btn-outline btn-full mt-2",
          on: {
            click: () => {
              closeDrawer(false);
              handleLogout();
            },
          },
        },
        icon("logout", 15),
        el("span", { text: "Đăng xuất" })
      )
    );
  } else {
    drawerLinks.appendChild(
      el(
        "a",
        {
          href: "/khach-hang/dang-nhap",
          className: "btn btn-gradient-purple btn-full mt-2",
          on: { click: () => closeDrawer(false) },
        },
        el("span", { text: "Đăng nhập Cổng Chủ quán" })
      )
    );
  }
  drawer.appendChild(drawerLinks);

  let authSlot;
  if (user) {
    const initials = (user.email_masked || "TR").slice(0, 2).toUpperCase();
    const targetHref = isStaff ? "/quan-tri" : "/khach-hang/ho-so";
    const subLabel = isStaff ? labelOf(ROLE_SHORT, user.role) : "Tài khoản Chủ quán";
    authSlot = el(
      "div",
      { className: "header-desktop-only flex items-center gap-2" },
      el(
        "a",
        { href: targetHref, className: "account-chip" },
        el("span", { className: "account-initials", text: initials }),
        el(
          "span",
          {},
          el("div", { className: "fw-700 text-xs", text: user.email_masked }),
          el("div", { className: "text-xs text-muted", text: subLabel })
        )
      ),
      el(
        "button",
        {
          type: "button",
          className: "btn btn-sm btn-outline",
          "aria-label": "Đăng xuất",
          on: { click: handleLogout },
        },
        icon("logout", 14)
      )
    );
  } else {
    authSlot = el(
      "a",
      {
        href: "/khach-hang/dang-nhap",
        className: "btn btn-gradient-purple header-desktop-only",
        text: "Đăng nhập",
      }
    );
  }

  return el(
    "header",
    { className: "site-header" },
    el(
      "div",
      { className: "container header-inner" },
      el(
        "a",
        { href: "/", className: "brand-link", "aria-label": "TuneRight — Về trang chủ" },
        el(
          "span",
          { className: "brand-logo-box" },
          el("img", { src: "/assets/images/tuneright-logo.jpg", alt: "Logo TuneRight", width: "40", height: "40" })
        ),
        el("span", { className: "brand-wordmark", text: "TuneRight" })
      ),
      el(
        "nav",
        { className: "main-nav", "aria-label": "Điều hướng chính" },
        ...navItems.map((item) =>
          el("a", {
            href: item.href,
            className: `nav-link ${item.match(activePath) ? "is-active" : ""}`.trim(),
            text: item.label,
          })
        )
      ),
      el(
        "div",
        { className: "header-actions" },
        el(
          "button",
          {
            type: "button",
            className: "btn btn-zalo-outline",
            on: { click: () => openZaloModal() },
          },
          icon("chat", 15),
          el("span", { text: "Tư vấn Zalo" })
        ),
        authSlot,
        menuBtn
      )
    ),
    drawer
  );
}

function renderPublicFooter() {
  return el(
    "footer",
    { className: "site-footer" },
    el(
      "div",
      { className: "container" },
      el(
        "div",
        { className: "footer-grid" },
        el(
          "div",
          {},
          el(
            "div",
            { className: "footer-brand-row" },
            el("img", {
              src: "/assets/images/tuneright-logo.jpg",
              alt: "TuneRight Việt Nam",
              className: "brand-logo-dark",
              width: "38",
              height: "38",
            }),
            el(
              "div",
              {},
              el("div", { className: "footer-brand-name", text: "TuneRight Việt Nam" }),
              el("div", { className: "footer-brand-sub", text: "Rights Made Simple, Music Made Special" })
            )
          ),
          el("p", { className: "footer-text", text: NATURAL_DISCLAIMERS.FOOTER })
        ),
        el(
          "div",
          {},
          el("div", { className: "footer-col-title", text: "Năm trang chính sách công khai" }),
          el(
            "ul",
            { className: "footer-links" },
            ...LEGAL_PAGES_NAV.map((item) =>
              el("li", {}, el("a", { href: `/phap-ly/${item.slug}`, text: item.label }))
            )
          )
        ),
        el(
          "div",
          {},
          el("div", { className: "footer-col-title", text: "Thông tin vận hành & Liên hệ" }),
          el("p", { className: "footer-text", text: PRE_GOLIVE_NOTICE }),
          el("div", {
            className: "moit-slot",
            text: "Vị trí gắn biểu trưng Đã Thông Báo Bộ Công Thương trước ngày vận hành chính thức.",
          })
        )
      ),
      el(
        "div",
        { className: "footer-bottom" },
        el("span", { text: "© 2026 TuneRight Việt Nam — Dự án hỗ trợ quy trình bản quyền âm nhạc cho quán F&B và không gian Acoustic." }),
        el(
          "div",
          { className: "footer-bottom-links" },
          el("a", { href: "/hoi-dap", text: "Hỏi đáp" }),
          el("a", { href: "/tra-cuu-ho-so", text: "Tra cứu nhanh" }),
          el("a", { href: "/quan-tri/dang-nhap", text: "Cổng nội bộ" }),
          el("span", { text: "Tuân thủ Luật Bảo vệ dữ liệu cá nhân 2025 · Hỗ trợ in ấn rõ nét" })
        )
      )
    )
  );
}

export function mountPublicPage(activePath, contentNode, pageTitle) {
  if (pageTitle) {
    document.title = `${pageTitle} — TuneRight`;
  }
  const root = document.getElementById("app-root");
  if (!root) return;
  clear(root);

  const stagingBar = renderStagingBar();
  if (stagingBar) root.appendChild(stagingBar);
  root.appendChild(renderPublicHeader(activePath));
  root.appendChild(el("main", { id: "main-content", className: "main-content" }, contentNode));
  root.appendChild(renderPublicFooter());
}
