/**
 * Module M6 — Internal Operations Portal (/quan-tri & /quan-tri/*)
 * 100% Aligned with Mockup 05 (Mẫu 2):
 * - Night Blue Sidebar for 6 Departments / 9-Member Team
 * - Mandatory 2FA Guard for Admin, Legal, Finance
 * - POA 6-Criteria BLDS 2015 Legal Inspection + Guardrail 1 Hard Lock
 * - Leads Conversion, 5-Step Case Updates + Guardrail 4 Reminders
 * - Service Fee Invoices & Refund Processing (Finance/Sales)
 * - Dynamic Base Salary Version Management (Admin)
 * - Two-Signature DSAR Processing & Crypto-Shredding (Legal -> Admin)
 * - Internal Users Administration (Admin)
 * - Strictly Read-Only WORM Audit Logs + Cryptographic Chain Verification
 */

import { clear, el, icon } from "../dom.js";
import {
  AUDIT_ACTION_LABELS,
  CASE_STATUS_LABELS,
  DOC_TYPE_LABELS,
  DSAR_STATUS_LABELS,
  DSAR_TYPE_LABELS,
  INVOICE_STATUS_LABELS,
  PACKAGE_LABELS,
  POA_STATUS_LABELS,
  REFUND_TIER_LABELS,
  ROLE_LABELS,
  ROLE_SHORT,
  VALID_NEXT_STATUSES,
  VENUE_TYPE_LABELS,
  badgeClassForInvoice,
  badgeClassForPoa,
  formatDateTimeVi,
  formatDateVi,
  formatFileSize,
  formatTimeShort,
  formatVnd,
  humanizeText,
  labelOf,
  shortenHash,
} from "../labels.js";
import { api } from "../api.js";
import { getState, isInternalRole, requiresMfaVerification, setAuth } from "../state.js";
import { getRouteGeneration, isRouteActive, navigate } from "../router.js";
import {
  closeDialog,
  openDialog,
  renderFiveStepGrid,
  renderNotice,
  renderStagingBar,
  showToast,
} from "../components/layout.js";

const LEAD_READ_ROLES = new Set([
  "ADMIN_COORDINATOR",
  "SALES_ADVISOR",
  "LEGAL_RISK",
  "CUSTOMER_CARE",
  "CASE_OPERATOR",
]);
const LEAD_CONVERT_ROLES = new Set(["ADMIN_COORDINATOR", "SALES_ADVISOR"]);
const CASE_UPDATE_ROLES = new Set(["ADMIN_COORDINATOR", "CASE_OPERATOR"]);
const INVOICE_CREATE_ROLES = new Set(["FINANCE_ACCOUNTING", "SALES_ADVISOR"]);
const FINANCE_VIEW_ROLES = new Set(["FINANCE_ACCOUNTING", "SALES_ADVISOR", "ADMIN_COORDINATOR"]);
const DSAR_ROLES = new Set(["ADMIN_COORDINATOR", "LEGAL_RISK", "FINANCE_ACCOUNTING"]);
const AUDIT_ROLES = new Set(["ADMIN_COORDINATOR", "LEGAL_RISK", "FINANCE_ACCOUNTING"]);
const FINANCE_PAGE_SIZE = 8;
const FINANCE_CHUNK_CONCURRENCY = 3;

const DEFAULT_POA_CRITERIA = [
  { key: "authorized_signatory_match", label_vi: "Đúng người có thẩm quyền ký: Chủ hộ kinh doanh ký ủy quyền khớp đúng với Giấy đăng ký kinh doanh đính kèm." },
  { key: "clear_identity_unmodified", label_vi: "Thông tin định danh rõ nét: Đầy đủ thông tin hai bên, không mờ nhòe hay có dấu hiệu chỉnh sửa cắt ghép." },
  { key: "scope_matches_case", label_vi: "Phạm vi ủy quyền cụ thể: Liệt kê rõ việc nộp hồ sơ tại VCPMC và RIAV, không ủy quyền chung chung." },
  { key: "valid_dates_specified", label_vi: "Thời hạn cụ thể rõ ràng: Ghi rõ ngày bắt đầu và ngày hết hạn còn hiệu lực." },
  { key: "no_royalty_collection_clause", label_vi: "Không gài điều khoản thu hộ tiền bản quyền: Xác nhận rõ chủ quán tự thanh toán tiền bản quyền cho đơn vị quản lý quyền." },
  { key: "wet_signature_and_stamp_present", label_vi: "Chữ ký tươi và ngày tháng ký: Đối chiếu đầy đủ chữ ký trực tiếp của hai bên và con dấu nếu là doanh nghiệp." },
];

async function openAdminSignedDocument(docId) {
  try {
    const resp = await api.get(`/api/v1/admin/documents/${encodeURIComponent(docId)}/download-url`);
    showToast("Đã cấp đường dẫn 5 phút xem tài liệu gốc (đã ghi vào Nhật ký kiểm toán).", "ok");
    window.open(resp.download_url, "_blank", "noopener,noreferrer");
  } catch (err) {
    showToast(err.message || "Bộ phận của bạn không được phép mở tệp tài liệu này.", "err");
  }
}

async function handleAdminLogout() {
  try {
    await api.post("/api/v1/auth/logout");
  } catch {
    // ignore
  }
  setAuth(null);
  showToast("Đã đăng xuất khỏi Cổng Quản trị Nội bộ.", "ok");
  navigate("/quan-tri/dang-nhap");
}

function buildAdminShell({ section, title, subtitle, mainContent }) {
  const { user } = getState();
  const role = user.role;

  document.title = `${title} — Quản trị TuneRight`;
  const root = document.getElementById("app-root");
  clear(root);

  const stagingBar = renderStagingBar();
  if (stagingBar) root.appendChild(stagingBar);

  const navItems = [
    {
      id: "leads",
      href: "/quan-tri/leads",
      label: "Yêu cầu sàng lọc mới",
      iconName: "inbox",
      allowed: LEAD_READ_ROLES.has(role),
      tag: LEAD_READ_ROLES.has(role) ? "" : "Chặn",
    },
    {
      id: "cases",
      href: "/quan-tri/cases",
      label: "Hồ sơ đang theo dõi",
      iconName: "music",
      allowed: true,
      tag: role === "CASE_OPERATOR" ? "Được giao" : "",
    },
    {
      id: "poa",
      href: "/quan-tri/poa",
      label: "Duyệt Giấy ủy quyền",
      iconName: "shieldCheck",
      allowed: role === "LEGAL_RISK",
      tag: role === "LEGAL_RISK" ? "6 tiêu chí" : "Pháp lý",
    },
    {
      id: "tai-chinh",
      href: "/quan-tri/tai-chinh",
      label: "Thu phí & Hoàn tiền",
      iconName: "receipt",
      allowed: FINANCE_VIEW_ROLES.has(role),
      tag: role === "FINANCE_ACCOUNTING" ? "Kế toán" : role === "SALES_ADVISOR" ? "Lập phiếu" : role === "ADMIN_COORDINATOR" ? "Chỉ xem" : "Kế toán",
    },
    {
      id: "cau-hinh-luong",
      href: "/quan-tri/cau-hinh-luong",
      label: "Mức lương cơ sở",
      iconName: "sliders",
      allowed: true,
      tag: role === "ADMIN_COORDINATOR" ? "Cập nhật" : "Chỉ xem",
    },
    {
      id: "dsar",
      href: "/quan-tri/dsar",
      label: "Yêu cầu dữ liệu cá nhân",
      iconName: "users",
      allowed: DSAR_ROLES.has(role),
      tag: DSAR_ROLES.has(role) ? "2 chữ ký" : "Giới hạn",
    },
    {
      id: "thanh-vien",
      href: "/quan-tri/thanh-vien",
      label: "Thành viên nội bộ",
      iconName: "key",
      allowed: role === "ADMIN_COORDINATOR",
      tag: role === "ADMIN_COORDINATOR" ? "Quản trị" : "Quản trị",
    },
    {
      id: "audit-logs",
      href: "/quan-tri/audit-logs",
      label: "Nhật ký kiểm toán",
      iconName: "database",
      allowed: AUDIT_ROLES.has(role),
      tag: AUDIT_ROLES.has(role) ? "Chỉ đọc" : "Giới hạn",
    },
  ];

  const sidebar = el(
    "aside",
    { className: "admin-sidebar", id: "admin-sidebar", "aria-label": "Điều hướng Cổng Quản trị Nội bộ" },
    el(
      "div",
      {},
      el(
        "a",
        { href: "/quan-tri", className: "admin-brand" },
        el("img", {
          src: "/assets/images/tuneright-logo.jpg",
          alt: "TuneRight",
          className: "brand-logo-dark",
          width: "36",
          height: "36",
        }),
        el(
          "div",
          {},
          el("div", { className: "fw-700", style: "font-size:15px; color:#FFFFFF;", text: "TuneRight Nội bộ" }),
          el("div", { className: "text-xs", style: "color:#A4B3C9;", text: "Đội 9 thành viên · 6 bộ phận" })
        )
      ),
      el(
        "nav",
        { className: "admin-nav" },
        ...navItems.map((item) =>
          el(
            "a",
            {
              href: item.allowed ? item.href : "#",
              className: `admin-nav-link ${section === item.id ? "is-active" : ""} ${!item.allowed ? "is-locked" : ""}`.trim(),
              on: item.allowed
                ? undefined
                : {
                    click: (e) => {
                      e.preventDefault();
                      showToast(
                        `Mục "${item.label}" không thuộc phạm vi quyền của ${labelOf(ROLE_LABELS, role)}.`,
                        "info"
                      );
                    },
                  },
            },
            el("span", { className: "admin-nav-left" }, icon(item.iconName, 15), el("span", { text: item.label })),
            item.tag ? el("span", { className: "admin-nav-tag", text: item.tag }) : null
          )
        )
      ),
      el(
        "div",
        { className: "admin-rbac-note" },
        el("strong", { text: "Phân quyền chặt 6 bộ phận" }),
        document.createTextNode(
          "Kinh doanh, Kế toán và Chăm sóc khách hàng không được xem bản chụp CCCD hay Giấy ủy quyền. Quản trị, Pháp lý và Kế toán bắt buộc xác thực 2 lớp."
        )
      )
    ),
    el(
      "div",
      { className: "admin-user-foot" },
      el("div", { className: "fw-700", style: "color:#FFFFFF;", text: `${user.email_masked}` }),
      el("div", { className: "text-xs mt-1", style: "color:#A4B3C9;", text: labelOf(ROLE_LABELS, role) }),
      user.mfa_enforced && user.mfa_verified
        ? el("div", { className: "text-xs mt-1", style: "color:#6EE7B7;", text: "Đã xác thực mã 2 lớp" })
        : null,
      el(
        "div",
        { className: "flex gap-2 mt-3" },
        el("a", { href: "/", className: "btn btn-sm btn-outline-dark", style: "flex:1;", text: "Trang chủ" }),
        el(
          "button",
          {
            type: "button",
            className: "btn btn-sm btn-outline-dark",
            on: { click: handleAdminLogout },
          },
          icon("logout", 13),
          el("span", { text: "Thoát" })
        )
      )
    )
  );

  const mobileBar = el(
    "div",
    { className: "admin-mobile-bar" },
    el("span", { className: "fw-700 text-sm", text: `TuneRight Nội bộ · ${labelOf(ROLE_SHORT, role)}` }),
    el(
      "button",
      {
        type: "button",
        className: "btn btn-sm btn-outline-dark",
        on: { click: () => sidebar.classList.toggle("is-open") },
      },
      icon("menu", 16),
      el("span", { text: "Danh mục" })
    )
  );

  const topbar = el(
    "div",
    { className: "admin-topbar" },
    el(
      "div",
      {},
      el("div", { className: "text-xs text-muted", text: subtitle || "Cổng Quản trị Nội bộ TuneRight" }),
      el("h1", { style: "font-size:24px; margin-top:2px;", text: title })
    ),
    el(
      "div",
      { className: "flex items-center gap-2 flex-wrap" },
      user.mfa_enforced && user.mfa_verified
        ? el("span", { className: "badge badge-ok" }, icon("key", 13), el("span", { text: "Xác thực 2 lớp hợp lệ" }))
        : null,
      el("span", { className: "badge badge-neutral", text: labelOf(ROLE_LABELS, role) })
    )
  );

  const shell = el(
    "div",
    { className: "admin-shell" },
    sidebar,
    el("main", { id: "main-content", className: "admin-main" }, topbar, mainContent)
  );

  root.appendChild(mobileBar);
  root.appendChild(shell);
}

/* ==========================================================================
 * Shared Reusable Admin Widgets: Base Salary Card & Read-Only WORM Audit Table
 * ========================================================================== */

function renderSalarySummaryCard(versions, canEdit, onAdded) {
  const card = el("div", { className: "panel flex", style: "flex-direction:column; gap:12px;" });
  card.appendChild(
    el(
      "div",
      {},
      el("h3", { text: "Mức lương cơ sở đang áp dụng" }),
      el("span", {
        className: "badge badge-neutral mt-2",
        text: canEdit ? "Quản trị viên có thể cập nhật" : "Chỉ Quản trị viên được cập nhật",
      })
    )
  );

  versions.forEach((v) => {
    card.appendChild(
      el(
        "div",
        {
          style: v.is_active
            ? "padding:12px 14px; background:var(--info-bg); border:1px solid var(--info-line); border-radius:4px;"
            : "padding:12px 14px; background:var(--bg-studio); border:1px solid var(--line); border-radius:4px;",
        },
        el(
          "div",
          { className: "flex items-center justify-between gap-2" },
          el("strong", {
            className: `mono ${v.is_active ? "text-cobalt" : "text-night"}`,
            style: "font-size:17px;",
            text: formatVnd(v.amount_vnd),
          }),
          el("span", {
            className: v.is_active ? "badge badge-ok" : "text-xs text-muted",
            text: v.is_active ? "Hiện hành" : "Mức trước đó",
          })
        ),
        el("div", {
          className: "text-xs text-muted mt-1",
          text: `${v.decree_ref} · ${v.is_active ? `Áp dụng từ ${formatDateVi(v.effective_from)}` : `Đến hết ${formatDateVi(v.effective_to)}`}`,
        })
      )
    );
  });

  if (canEdit && onAdded) {
    const amountInput = el("input", { type: "number", className: "form-input mono", placeholder: "2530000", min: "100000", required: true });
    const decreeInput = el("input", { type: "text", className: "form-input", placeholder: "Ví dụ: Nghị định .../2027/NĐ-CP", required: true });
    const dateInput = el("input", { type: "date", className: "form-input", required: true });
    const btn = el("button", { type: "submit", className: "btn btn-primary btn-full", text: "Thêm phiên bản lương cơ sở mới" });

    card.appendChild(
      el(
        "form",
        {
          className: "flex mt-2",
          style: "flex-direction:column; gap:10px; padding-top:14px; border-top:1px solid var(--line);",
          on: {
            submit: async (e) => {
              e.preventDefault();
              btn.disabled = true;
              try {
                await api.post("/api/v1/admin/config/base-salary", {
                  amount_vnd: Number(amountInput.value),
                  decree_ref: decreeInput.value.trim(),
                  effective_from: dateInput.value,
                });
                showToast("Đã cập nhật mức lương cơ sở mới (lịch sử cũ được bảo toàn).", "ok");
                onAdded();
              } catch (err) {
                showToast(err.message || "Không thể cập nhật mức lương cơ sở.", "err");
                btn.disabled = false;
              }
            },
          },
        },
        el("div", { className: "fw-700 text-sm text-night", text: "Cập nhật mức lương cơ sở mới (giữ lịch sử)" }),
        el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Số tiền (VNĐ / tháng)" }), amountInput),
        el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Căn cứ Nghị định" }), decreeInput),
        el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ngày bắt đầu hiệu lực" }), dateInput),
        btn
      )
    );
  }
  return card;
}

function renderAuditLogPanel(entries, { canVerify = false } = {}) {
  const verifyBadgeSlot = el("div", { className: "flex items-center gap-2 flex-wrap" });
  const verifyStatus = el("span", { className: "badge badge-ok" }, icon("shieldCheck", 13), el("span", { text: "Chỉ đọc · Bất biến" }));
  verifyBadgeSlot.appendChild(verifyStatus);

  if (canVerify) {
    const verifyBtn = el("button", {
      type: "button",
      className: "btn btn-sm btn-outline",
      text: "Xác minh chuỗi toàn vẹn",
      on: {
        click: async () => {
          verifyBtn.disabled = true;
          verifyBtn.textContent = "Đang xác minh...";
          try {
            const res = await api.get("/api/v1/admin/audit-logs/verify-chain");
            clear(verifyStatus);
            if (res.chain_valid) {
              verifyStatus.className = "badge badge-ok";
              verifyStatus.appendChild(icon("shieldCheck", 13));
              verifyStatus.appendChild(
                el("span", { text: `Chuỗi xác thực toàn vẹn 100% (${res.total_entries} bản ghi)` })
              );
              showToast(`Xác minh thành công: toàn bộ ${res.total_entries} bản ghi nhật ký nguyên vẹn 100%.`, "ok");
            } else {
              verifyStatus.className = "badge badge-err";
              verifyStatus.appendChild(icon("shieldAlert", 13));
              verifyStatus.appendChild(
                el("span", { text: `Phát hiện sai lệch tại bản ghi #${res.first_broken_seq_no}` })
              );
            }
          } catch (err) {
            showToast(err.message || "Không thể xác minh chuỗi nhật ký.", "err");
          } finally {
            verifyBtn.disabled = false;
            verifyBtn.textContent = "Xác minh chuỗi toàn vẹn";
          }
        },
      },
    });
    verifyBadgeSlot.appendChild(verifyBtn);
  }

  return el(
    "div",
    { className: "panel" },
    el(
      "div",
      { className: "flex items-start justify-between gap-3 flex-wrap mb-4" },
      el(
        "div",
        {},
        el("h3", { text: "Nhật ký kiểm toán chỉ đọc" }),
        el("p", {
          className: "text-xs text-muted mt-1",
          text: "Lưu giữ tối thiểu 24 tháng · Tuyệt đối không có nút sửa hoặc xóa bản ghi",
        })
      ),
      verifyBadgeSlot
    ),
    entries.length === 0
      ? el("p", { className: "text-sm text-muted", text: "Chưa có bản ghi nhật ký nào khớp bộ lọc." })
      : el(
          "div",
          { className: "table-wrap" },
          el(
            "table",
            { className: "tr-table" },
            el(
              "thead",
              {},
              el(
                "tr",
                {},
                el("th", { text: "Số" }),
                el("th", { text: "Thời điểm" }),
                el("th", { text: "Bộ phận" }),
                el("th", { text: "Sự kiện hệ thống" }),
                el("th", { text: "Kết quả" }),
                el("th", { text: "Mã toàn vẹn" })
              )
            ),
            el(
              "tbody",
              {},
              ...entries.map((entry) => {
                const isDenied = entry.outcome === "DENIED";
                return el(
                  "tr",
                  {},
                  el("td", { className: "mono text-xs text-muted", text: `#${entry.seq_no}` }),
                  el("td", { className: "mono text-xs", text: formatTimeShort(entry.occurred_at) }),
                  el("td", { className: "text-sm", text: labelOf(ROLE_SHORT, entry.actor_role) }),
                  el("td", {
                    className: isDenied ? "fw-700 text-err text-sm" : "fw-600 text-night text-sm",
                    text: labelOf(AUDIT_ACTION_LABELS, entry.action),
                  }),
                  el(
                    "td",
                    {},
                    el("span", {
                      className: isDenied ? "badge badge-err" : "badge badge-ok",
                      text: isDenied ? "Bị chặn" : "Thành công",
                    })
                  ),
                  el("td", { className: "mono text-xs text-ok", text: shortenHash(entry.entry_hash) })
                );
              })
            )
          )
        )
  );
}

/* ==========================================================================
 * 1. POA Legal Review Workspace (/quan-tri/poa) — 100% Mockup 05
 * ========================================================================== */

async function renderPoaReviewSection(gen = getRouteGeneration()) {
  const { bootstrap } = getState();
  const host = el("div");
  host.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải hàng đợi thẩm định Giấy ủy quyền..." }));

  buildAdminShell({
    section: "poa",
    title: "Thẩm định Giấy ủy quyền",
    subtitle: "Cổng Quản trị Nội bộ · Kiểm tra Giấy ủy quyền trước khi mở quyền nộp thay",
    mainContent: host,
  });

  const [poaRes, salaryRes, auditRes] = await Promise.allSettled([
    api.get("/api/v1/admin/poa/pending"),
    api.get("/api/v1/admin/config/base-salary"),
    api.get("/api/v1/admin/audit-logs?limit=8"),
  ]);
  if (!isRouteActive(gen)) return;

  clear(host);

  if (poaRes.status === "rejected") {
    host.appendChild(renderNotice("err", poaRes.reason?.message || "Chỉ Bộ phận Pháp lý mới có quyền truy cập hàng đợi thẩm định Giấy ủy quyền."));
    return;
  }

  const pendingPoas = poaRes.value.pending_poas || [];
  const salaryVersions = salaryRes.status === "fulfilled" ? salaryRes.value.versions || [] : [];
  const auditEntries = auditRes.status === "fulfilled" ? auditRes.value.entries || [] : [];
  const criteriaDefs =
    bootstrap?.poa_checklist_6_criteria?.length === 6
      ? bootstrap.poa_checklist_6_criteria
      : DEFAULT_POA_CRITERIA;

  if (pendingPoas.length === 0) {
    host.appendChild(
      el(
        "div",
        { className: "panel mb-6" },
        el("h2", { style: "font-size:20px;", text: "Hàng đợi thẩm định Giấy ủy quyền đang trống" }),
        el("p", {
          className: "text-sm text-muted mt-2",
          text: "Hiện không còn Giấy ủy quyền nào ở trạng thái chờ Bộ phận Pháp lý kiểm tra.",
        })
      )
    );
  } else {
    let activeIdx = 0;
    const poaWorkspace = el("div");

    function renderActivePoa() {
      clear(poaWorkspace);
      const poa = pendingPoas[activeIdx];
      const checks = {};
      criteriaDefs.forEach((c) => {
        checks[c.key] = false;
      });

      const validFromInput = el("input", {
        type: "date",
        className: "form-input mono",
        value: poa.valid_from || "",
      });
      const validUntilInput = el("input", {
        type: "date",
        className: "form-input mono",
        value: poa.valid_until || "",
      });
      const scopeInput = el("textarea", {
        className: "form-textarea",
        value: humanizeText(poa.scope_summary || ""),
        placeholder: "Tóm tắt phạm vi ủy quyền hợp lệ...",
      });
      const noteInput = el("textarea", {
        className: "form-textarea",
        placeholder: "Ghi chú thẩm định của Bộ phận Pháp lý...",
      });

      const counterSpan = el("span", { className: "text-xs text-muted", text: `${poa.case_code || ""} · Đã kiểm tra 0 trên 6 tiêu chí` });
      const approveBtn = el("button", {
        type: "button",
        className: "btn btn-locked",
        disabled: true,
        text: "Phê duyệt ủy quyền — Cần đủ 6 tiêu chí",
      });
      const reviseBtn = el("button", { type: "button", className: "btn btn-outline", text: "Yêu cầu bổ sung" });
      const revokeBtn = el("button", { type: "button", className: "btn btn-danger-outline", text: "Thu hồi" });

      function syncCriteriaCount() {
        const count = Object.values(checks).filter(Boolean).length;
        counterSpan.textContent = `${poa.case_code || ""} · Đã kiểm tra ${count} trên 6 tiêu chí`;
        const allSix = count === 6;
        approveBtn.disabled = !allSix;
        approveBtn.className = allSix ? "btn btn-primary" : "btn btn-locked";
        approveBtn.textContent = allSix
          ? "Phê duyệt ủy quyền (Đủ 6/6 tiêu chí)"
          : "Phê duyệt ủy quyền — Cần đủ 6 tiêu chí";
      }

      const criteriaList = el("div", { className: "flex", style: "flex-direction:column; gap:10px;" });
      criteriaDefs.forEach((crit, idx) => {
        const cb = el("input", { type: "checkbox", checked: false });
        const row = el(
          "label",
          { className: "poa-criterion is-unchecked" },
          cb,
          el(
            "span",
            {},
            el("strong", { text: `${idx + 1}. ` }),
            document.createTextNode(humanizeText(crit.label_vi))
          )
        );
        cb.addEventListener("change", () => {
          checks[crit.key] = cb.checked;
          row.className = `poa-criterion ${cb.checked ? "is-checked" : "is-unchecked"}`;
          syncCriteriaCount();
        });
        criteriaList.appendChild(row);
      });

      async function submitDecision(decision) {
        approveBtn.disabled = true;
        reviseBtn.disabled = true;
        revokeBtn.disabled = true;
        try {
          await api.post(`/api/v1/admin/poa/${encodeURIComponent(poa.id)}/review`, {
            decision,
            legal_checklist_6: checks,
            valid_from: validFromInput.value || null,
            valid_until: validUntilInput.value || null,
            scope_summary: scopeInput.value.trim() || null,
            includes_royalty_payment: false,
            review_note: noteInput.value.trim() || null,
          });
          showToast(
            decision === "POA_APPROVED"
              ? `Đã phê duyệt Giấy ủy quyền hồ sơ ${poa.case_code}. Bộ phận Vận hành đã được mở khóa nộp thay.`
              : `Đã cập nhật kết quả thẩm định hồ sơ ${poa.case_code}.`,
            "ok"
          );
          await renderPoaReviewSection();
        } catch (err) {
          showToast(err.message || "Không thể lưu kết quả thẩm định Giấy ủy quyền.", "err");
          syncCriteriaCount();
          reviseBtn.disabled = false;
          revokeBtn.disabled = false;
        }
      }

      approveBtn.addEventListener("click", () => submitDecision("POA_APPROVED"));
      reviseBtn.addEventListener("click", () => submitDecision("POA_REVISION_REQUIRED"));
      revokeBtn.addEventListener("click", () => submitDecision("POA_REVOKED"));

      if (pendingPoas.length > 1) {
        poaWorkspace.appendChild(
          el(
            "div",
            { className: "flex flex-wrap gap-2 mb-4" },
            ...pendingPoas.map((p, i) =>
              el("button", {
                type: "button",
                className: `btn btn-sm ${i === activeIdx ? "btn-night" : "btn-outline"}`,
                text: `${p.case_code || "Hồ sơ"} · Gửi ${formatDateVi(p.created_at)}`,
                on: {
                  click: () => {
                    activeIdx = i;
                    renderActivePoa();
                  },
                },
              })
            )
          )
        );
      }

      const leftInspection = el(
        "div",
        { className: "panel flex", style: "flex-direction:column; gap:14px;" },
        el(
          "div",
          { className: "flex items-start justify-between gap-2 flex-wrap" },
          el(
            "div",
            {},
            el("h2", { style: "font-size:19px;", text: "Sáu tiêu chí kiểm tra bắt buộc theo Bộ luật Dân sự 2015" }),
            counterSpan
          ),
          el("span", { className: "badge badge-warn", text: "Đang chờ duyệt" })
        ),
        criteriaList,
        el(
          "div",
          { className: "form-group" },
          el("label", { className: "form-label", text: "Ghi chú thẩm định Pháp lý" }),
          noteInput
        ),
        renderNotice(
          "err",
          "Bộ phận Vận hành chưa thể chuyển hồ sơ sang diện đại diện nộp thay cho tới khi đủ cả 6 tiêu chí và được Bộ phận Pháp lý bấm phê duyệt.",
          "Đang khóa nút nộp thay:"
        ),
        el("div", { className: "flex flex-wrap gap-2" }, approveBtn, reviseBtn, revokeBtn)
      );

      const rightDocCard = el(
        "div",
        { className: "panel flex", style: "flex-direction:column; gap:14px;" },
        el(
          "div",
          { className: "flex items-center justify-between gap-2 flex-wrap" },
          el("h3", { text: "Tài liệu gốc đối chiếu" }),
          el("span", { className: "badge badge-err", text: "Kho mã hóa · Có ghi nhật ký" })
        ),
        el(
          "div",
          { className: "panel-dark flex", style: "flex-direction:column; gap:12px; padding:16px;" },
          el(
            "div",
            { className: "flex items-center justify-between gap-2" },
            el("span", { className: "mono fw-700 text-sm", style: "color:#FFFFFF;", text: `Giấy ủy quyền ${poa.case_code || ""}` }),
            el("span", { className: "text-xs", style: "color:#7DD3FC;", text: "Đã kiểm tra tệp gốc" })
          ),
          el("p", {
            className: "text-xs",
            style: "color:#A4B3C9;",
            text: "Lưu trữ mã hóa riêng tư · Không có đường dẫn công khai",
          }),
          el(
            "div",
            { className: "flex flex-wrap gap-2" },
            el(
              "button",
              {
                type: "button",
                className: "btn btn-primary btn-sm",
                on: { click: () => openAdminSignedDocument(poa.document_id) },
              },
              icon("eye", 14),
              el("span", { text: "Mở tệp trong 5 phút" })
            ),
            el(
              "a",
              {
                href: `/quan-tri/cases/${poa.case_id}`,
                className: "btn btn-outline-dark btn-sm",
              },
              icon("file", 14),
              el("span", { text: "Xem hồ sơ đính kèm" })
            )
          ),
          el("div", {
            className: "text-xs",
            style: "color:#FCD34D;",
            text: "Mọi lượt mở xem tệp đều tự động lưu vào Nhật ký kiểm toán chỉ đọc.",
          })
        ),
        el(
          "div",
          { className: "form-grid-2" },
          el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ngày bắt đầu hiệu lực" }), validFromInput),
          el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ngày hết hạn ủy quyền" }), validUntilInput)
        ),
        el(
          "div",
          { className: "form-group" },
          el("label", { className: "form-label", text: "Tóm tắt phạm vi ủy quyền" }),
          scopeInput
        )
      );

      poaWorkspace.appendChild(el("div", { className: "admin-grid-poa" }, leftInspection, rightDocCard));
    }

    renderActivePoa();
    host.appendChild(poaWorkspace);
  }

  // Bottom 2-column strip matching Mockup 05 exactly (Base Salary + Read-Only WORM Audit Log)
  host.appendChild(
    el(
      "div",
      { className: "admin-grid-bottom" },
      renderSalarySummaryCard(salaryVersions, false),
      renderAuditLogPanel(auditEntries, { canVerify: true })
    )
  );
}

/* ==========================================================================
 * 2. Leads Management (/quan-tri/leads)
 * ========================================================================== */

async function renderLeadsSection(gen = getRouteGeneration()) {
  const { user } = getState();
  const canConvert = LEAD_CONVERT_ROLES.has(user.role);
  const host = el("div");
  host.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải danh sách yêu cầu sàng lọc..." }));

  buildAdminShell({
    section: "leads",
    title: "Yêu cầu sàng lọc mới",
    subtitle: "Tiếp nhận nhu cầu dùng nhạc từ chủ quán & chuyển đổi thành hồ sơ dịch vụ",
    mainContent: host,
  });

  try {
    const data = await api.get("/api/v1/admin/leads");
    if (!isRouteActive(gen)) return;
    const leads = data.leads || [];
    clear(host);

    if (data.pii_masked) {
      const m = renderNotice("info", "Thông tin liên hệ được che mờ một phần theo quyền bộ phận Chăm sóc khách hàng.");
      m.classList.add("mb-4");
      host.appendChild(m);
    }

    function openConvertModal(lead) {
      const pkgSelect = el(
        "select",
        { className: "form-select" },
        el("option", { value: "PKG_BGM_YEARLY", text: "Hỗ trợ quán mở nhạc nền (300k–500k đ/năm)", selected: lead.recommended_package_code === "PKG_BGM_YEARLY" }),
        el("option", { value: "PKG_ACOUSTIC_SHOW", text: "Hỗ trợ đêm nhạc Acoustic nhỏ (500k–1,5tr đ/đêm)", selected: lead.recommended_package_code === "PKG_ACOUSTIC_SHOW" })
      );
      const noteInput = el("textarea", {
        className: "form-textarea",
        placeholder: "Ghi chú công khai hiển thị cho chủ quán ở Bước 1...",
      });
      const confirmBtn = el("button", { type: "button", className: "btn btn-primary", text: "Xác nhận chuyển thành Hồ sơ" });
      confirmBtn.addEventListener("click", async () => {
        confirmBtn.disabled = true;
        try {
          const res = await api.post(`/api/v1/admin/leads/${encodeURIComponent(lead.id)}/convert-to-case`, {
            package_code: pkgSelect.value,
            public_note: noteInput.value.trim() || null,
          });
          closeDialog();
          showToast(`Đã chuyển yêu cầu ${res.case_code} thành Hồ sơ chính thức ở Bước 1.`, "ok");
          navigate(`/quan-tri/cases/${res.case_id}`);
        } catch (err) {
          showToast(err.message || "Không thể chuyển đổi yêu cầu sàng lọc.", "err");
          confirmBtn.disabled = false;
        }
      });

      openDialog({
        title: `Chuyển yêu cầu ${lead.case_code} thành Hồ sơ dịch vụ`,
        bodyNode: el(
          "div",
          { className: "flex", style: "flex-direction:column; gap:12px;" },
          el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Chọn gói dịch vụ hỗ trợ" }), pkgSelect),
          el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ghi chú Bước 1 cho chủ quán" }), noteInput)
        ),
        footerNodes: [
          el("button", { type: "button", className: "btn btn-outline", text: "Hủy", on: { click: closeDialog } }),
          confirmBtn,
        ],
      });
    }

    host.appendChild(
      el(
        "div",
        { className: "panel" },
        leads.length === 0
          ? el("p", { className: "text-sm text-muted", text: "Chưa có yêu cầu sàng lọc nào." })
          : el(
              "div",
              { className: "table-wrap" },
              el(
                "table",
                { className: "tr-table" },
                el(
                  "thead",
                  {},
                  el(
                    "tr",
                    {},
                    el("th", { text: "Mã hồ sơ" }),
                    el("th", { text: "Cơ sở & Khu vực" }),
                    el("th", { text: "Người liên hệ" }),
                    el("th", { text: "Gói đề xuất" }),
                    el("th", { text: "Trạng thái" }),
                    el("th", { className: "col-right", text: "Thao tác" })
                  )
                ),
                el(
                  "tbody",
                  {},
                  ...leads.map((ld) => {
                    const prof = ld.contact_profile || {};
                    const isOpen = ld.status === "SCREENING_SUBMITTED";
                    return el(
                      "tr",
                      {},
                      el("td", { className: "mono fw-700 text-night", text: ld.case_code }),
                      el(
                        "td",
                        {},
                        el("div", { className: "fw-600 text-night", text: humanizeText(prof.venue_name || labelOf(VENUE_TYPE_LABELS, ld.venue_type)) }),
                        el("div", { className: "text-xs text-muted", text: `${ld.district_city} · ${ld.area_sqm} m²` })
                      ),
                      el(
                        "td",
                        {},
                        el("div", { className: "text-sm", text: humanizeText(prof.full_name || "—") }),
                        el("div", { className: "text-xs text-muted mono", text: `${prof.phone || "—"}` })
                      ),
                      el("td", { className: "text-sm", text: labelOf(PACKAGE_LABELS, ld.recommended_package_code) }),
                      el(
                        "td",
                        {},
                        el("span", {
                          className: isOpen ? "badge badge-info" : "badge badge-ok",
                          text: isOpen ? "Chờ chuyển hồ sơ" : "Đã tạo hồ sơ",
                        })
                      ),
                      el(
                        "td",
                        { className: "col-right" },
                        isOpen && canConvert
                          ? el("button", {
                              type: "button",
                              className: "btn btn-sm btn-primary",
                              text: "Chuyển thành Hồ sơ",
                              on: { click: () => openConvertModal(ld) },
                            })
                          : el("span", { className: "text-xs text-muted", text: "—" })
                      )
                    );
                  })
                )
              )
            )
      )
    );
  } catch (err) {
    clear(host);
    host.appendChild(renderNotice("err", err.message || "Không thể tải danh sách yêu cầu sàng lọc."));
  }
}

/* ==========================================================================
 * 3. Cases List & Detail (/quan-tri/cases & /quan-tri/cases/:id)
 * ========================================================================== */

async function renderCasesListSection(gen = getRouteGeneration()) {
  const { user } = getState();
  const host = el("div");
  host.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải danh sách hồ sơ..." }));

  buildAdminShell({
    section: "cases",
    title: "Hồ sơ đang theo dõi",
    subtitle:
      user.role === "CASE_OPERATOR"
        ? "Chỉ hiển thị các hồ sơ được phân công trực tiếp cho bạn"
        : "Danh sách toàn bộ hồ sơ dịch vụ theo quy trình 5 bước",
    mainContent: host,
  });

  try {
    const data = await api.get("/api/v1/admin/cases");
    if (!isRouteActive(gen)) return;
    const cases = data.cases || [];
    clear(host);

    host.appendChild(
      el(
        "div",
        { className: "panel" },
        cases.length === 0
          ? el("p", { className: "text-sm text-muted", text: "Chưa có hồ sơ nào trong phạm vi hiển thị." })
          : el(
              "div",
              { className: "table-wrap" },
              el(
                "table",
                { className: "tr-table" },
                el(
                  "thead",
                  {},
                  el(
                    "tr",
                    {},
                    el("th", { text: "Mã hồ sơ" }),
                    el("th", { text: "Gói hỗ trợ" }),
                    el("th", { text: "Tiến độ 5 bước" }),
                    el("th", { text: "Nộp thay (Ủy quyền)" }),
                    el("th", { text: "Cập nhật" }),
                    el("th", { className: "col-right", text: "Chi tiết" })
                  )
                ),
                el(
                  "tbody",
                  {},
                  ...cases.map((c) =>
                    el(
                      "tr",
                      {},
                      el("td", { className: "mono fw-700 text-night", text: c.case_code }),
                      el("td", { className: "text-sm", text: labelOf(PACKAGE_LABELS, c.package_code, c.package_name) }),
                      el(
                        "td",
                        {},
                        el("span", { className: "badge badge-info", text: labelOf(CASE_STATUS_LABELS, c.current_status) })
                      ),
                      el(
                        "td",
                        {},
                        el("span", {
                          className: c.is_representative_submission ? "badge badge-ok" : "badge badge-neutral",
                          text: c.is_representative_submission ? "Đang đại diện nộp thay" : "Tự nộp có hướng dẫn",
                        })
                      ),
                      el("td", { className: "mono text-xs text-muted", text: formatDateVi(c.updated_at) }),
                      el(
                        "td",
                        { className: "col-right" },
                        el("a", {
                          href: `/quan-tri/cases/${c.id}`,
                          className: "btn btn-sm btn-outline",
                          text: "Mở hồ sơ",
                        })
                      )
                    )
                  )
                )
              )
            )
      )
    );
  } catch (err) {
    clear(host);
    host.appendChild(renderNotice("err", err.message || "Không thể tải danh sách hồ sơ."));
  }
}

async function renderAdminCaseDetailSection(caseId, gen = getRouteGeneration()) {
  const { user } = getState();
  const canStep = CASE_UPDATE_ROLES.has(user.role);
  const canCreateInv = INVOICE_CREATE_ROLES.has(user.role);
  const host = el("div");
  host.appendChild(el("p", { className: "text-sm text-muted", text: "Đang mở chi tiết hồ sơ..." }));

  buildAdminShell({
    section: "cases",
    title: "Chi tiết hồ sơ dịch vụ",
    subtitle: "Cập nhật 5 bước, kiểm tra trạng thái ủy quyền và quản lý tài liệu theo phân quyền",
    mainContent: host,
  });

  try {
    const detail = await api.get(`/api/v1/admin/cases/${encodeURIComponent(caseId)}`);
    if (!isRouteActive(gen)) return;
    const c = detail.case;
    const prof = detail.contact_profile || {};
    const docs = detail.documents || [];
    const poas = detail.power_of_attorneys || [];
    const invoices = detail.service_fee_invoices || [];
    const events = detail.step_events || [];

    clear(host);
    host.appendChild(
      el(
        "div",
        { className: "flex items-center justify-between gap-3 flex-wrap mb-4" },
        el(
          "a",
          { href: "/quan-tri/cases", className: "btn btn-sm btn-outline" },
          icon("arrowLeft", 14),
          el("span", { text: "Về danh sách hồ sơ" })
        ),
        el("span", { className: "mono fw-700 text-night", text: `${c.case_code} · ${labelOf(PACKAGE_LABELS, c.package_code)}` })
      )
    );

    host.appendChild(renderFiveStepGrid(c.step_number));

    const leftCol = el("div", { className: "flex", style: "flex-direction:column; gap:16px;" });

    /* Step Update Panel (Guardrail 1 + Guardrail 4) */
    if (canStep) {
      const nextOpts = VALID_NEXT_STATUSES[c.current_status] || [];
      const statusSelect = el(
        "select",
        { className: "form-select" },
        el("option", { value: "", text: `Giữ nguyên (${labelOf(CASE_STATUS_LABELS, c.current_status)})` }),
        ...nextOpts.map((st) => el("option", { value: st, text: labelOf(CASE_STATUS_LABELS, st) }))
      );
      const repCb = el("input", { type: "checkbox", checked: Boolean(c.is_representative_submission) });
      const expiryInput = el("input", {
        type: "date",
        className: "form-input mono",
        value: c.license_expiry_date || "",
      });
      const pubNoteInput = el("textarea", { className: "form-textarea", placeholder: "Ghi chú công khai hiển thị cho chủ quán..." });
      const intNoteInput = el("textarea", { className: "form-textarea", placeholder: "Ghi chú nội bộ (chủ quán không nhìn thấy)..." });
      const stepErr = el("div");
      const saveBtn = el("button", { type: "submit", className: "btn btn-primary", text: "Cập nhật tiến độ hồ sơ" });

      leftCol.appendChild(
        el(
          "form",
          {
            className: "panel flex",
            style: "flex-direction:column; gap:14px;",
            on: {
              submit: async (e) => {
                e.preventDefault();
                clear(stepErr);
                saveBtn.disabled = true;
                try {
                  const res = await api.patch(`/api/v1/admin/cases/${encodeURIComponent(c.id)}/step`, {
                    to_status: statusSelect.value || null,
                    is_representative_submission: repCb.checked,
                    license_expiry_date: expiryInput.value || null,
                    public_note: pubNoteInput.value.trim() || null,
                    internal_note: intNoteInput.value.trim() || null,
                  });
                  const remCount = (res.renewal_reminders_created || []).length;
                  showToast(
                    remCount > 0
                      ? `Đã cập nhật tiến độ và tự động tạo ${remCount} lịch nhắc gia hạn (trước 30 ngày & 7 ngày).`
                      : "Đã cập nhật tiến độ hồ sơ thành công.",
                    "ok"
                  );
                  await renderAdminCaseDetailSection(caseId);
                } catch (err) {
                  stepErr.appendChild(renderNotice("err", err.message || "Không thể cập nhật bước hồ sơ."));
                  saveBtn.disabled = false;
                }
              },
            },
          },
          el("h3", { text: "Cập nhật bước xử lý & chế độ đại diện nộp thay" }),
          stepErr,
          !c.representative_submission_unlocked
            ? renderNotice(
                "err",
                "Hồ sơ chưa có Giấy ủy quyền còn hiệu lực được Bộ phận Pháp lý phê duyệt. Hệ thống sẽ chặn nếu bật đại diện nộp thay.",
                "Khóa cứng bảo vệ BLDS 2015:"
              )
            : renderNotice("ok", "Giấy ủy quyền hợp lệ đã được Pháp lý phê duyệt — được phép đại diện nộp thay trong đúng phạm vi."),
          el(
            "div",
            { className: "form-grid-2" },
            el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Chuyển sang trạng thái mới" }), statusSelect),
            el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ngày hết hạn xác nhận (để nhắc 30/7 ngày)" }), expiryInput)
          ),
          el(
            "label",
            { className: "consent-check-label" },
            repCb,
            el("span", { text: "Kích hoạt chế độ đại diện nộp hồ sơ thay chủ quán" })
          ),
          el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ghi chú công khai cho chủ quán" }), pubNoteInput),
          el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ghi chú nội bộ" }), intNoteInput),
          el("div", {}, saveBtn)
        )
      );
    }

    /* Documents & POAs Panel */
    leftCol.appendChild(
      el(
        "div",
        { className: "panel" },
        el("h3", { className: "mb-3", text: "Tài liệu hồ sơ (lọc tự động theo quyền bộ phận)" }),
        docs.length === 0
          ? el("p", {
              className: "text-sm text-muted",
              text: "Không có tài liệu nào thuộc phạm vi quyền xem của bộ phận bạn.",
            })
          : el(
              "div",
              {},
              ...docs.map((d) =>
                el(
                  "div",
                  { className: "doc-row" },
                  el(
                    "div",
                    {},
                    el("div", { className: "fw-700 text-sm text-night", text: labelOf(DOC_TYPE_LABELS, d.doc_type) }),
                    el("div", { className: "text-xs text-muted", text: `${formatFileSize(d.size_bytes)} · Tải lên ${formatDateVi(d.created_at)}` })
                  ),
                  el(
                    "button",
                    {
                      type: "button",
                      className: "btn btn-sm btn-outline",
                      on: { click: () => openAdminSignedDocument(d.id) },
                    },
                    icon("eye", 14),
                    el("span", { text: "Mở 5 phút" })
                  )
                )
              )
            )
      )
    );

    /* Right Column: Contact Profile + Invoices + POA Status */
    const rightCol = el("div", { className: "flex", style: "flex-direction:column; gap:16px;" });
    rightCol.appendChild(
      el(
        "div",
        { className: "panel" },
        el("h3", { className: "mb-3", text: "Thông tin cơ sở & Liên hệ" }),
        el("div", { className: "text-sm fw-700 text-night", text: humanizeText(prof.venue_name || "—") }),
        el("div", { className: "text-sm text-muted mt-1", text: `Người liên hệ: ${humanizeText(prof.full_name || "—")}` }),
        el("div", { className: "text-sm text-muted mono mt-1", text: `SĐT: ${prof.phone || "—"}` }),
        el("div", { className: "text-sm text-muted mt-1", text: `Email: ${prof.email || "—"}` }),
        el("div", { className: "text-xs text-muted mt-1", text: `Địa chỉ: ${humanizeText(prof.venue_address || "—")}` })
      )
    );

    rightCol.appendChild(
      el(
        "div",
        { className: "panel" },
        el("h3", { className: "mb-3", text: "Trạng thái Giấy ủy quyền" }),
        poas.length === 0
          ? el("p", { className: "text-sm text-muted", text: "Hồ sơ chưa tải lên Giấy ủy quyền." })
          : el(
              "div",
              { className: "flex", style: "flex-direction:column; gap:10px;" },
              ...poas.map((p) =>
                el(
                  "div",
                  { className: "panel-studio", style: "padding:12px;" },
                  el("span", { className: badgeClassForPoa(p.status), text: labelOf(POA_STATUS_LABELS, p.status) }),
                  el("p", { className: "text-xs text-muted mt-2", text: humanizeText(p.scope_summary || "—") }),
                  el("div", {
                    className: "mono text-xs text-muted mt-1",
                    text: `Hiệu lực: ${formatDateVi(p.valid_from)} → ${formatDateVi(p.valid_until)}`,
                  })
                )
              )
            )
      )
    );

    rightCol.appendChild(
      el(
        "div",
        { className: "panel" },
        el("h3", { className: "mb-3", text: "Phiếu phí dịch vụ TuneRight" }),
        invoices.length === 0
          ? el("p", { className: "text-sm text-muted", text: "Chưa phát hành phiếu phí dịch vụ." })
          : el(
              "div",
              { className: "flex", style: "flex-direction:column; gap:10px;" },
              ...invoices.map((inv) =>
                el(
                  "div",
                  { className: "privacy-row" },
                  el(
                    "div",
                    {},
                    el("div", { className: "mono fw-700 text-xs text-night", text: inv.invoice_code }),
                    el("div", { className: "mono fw-700 text-cobalt", text: formatVnd(inv.amount_vnd) })
                  ),
                  el("span", { className: badgeClassForInvoice(inv.status), text: labelOf(INVOICE_STATUS_LABELS, inv.status) })
                )
              )
            ),
        canCreateInv
          ? el("a", { href: "/quan-tri/tai-chinh", className: "btn btn-sm btn-outline mt-3", text: "Quản lý thu phí & hoàn tiền →" })
          : null
      )
    );

    host.appendChild(el("div", { className: "portal-grid-2 mt-6" }, leftCol, rightCol));

    if (events.length > 0) {
      host.appendChild(
        el(
          "div",
          { className: "panel mt-6" },
          el("h3", { className: "mb-3", text: "Lịch sử xử lý (bao gồm ghi chú nội bộ)" }),
          el(
            "div",
            { className: "table-wrap" },
            el(
              "table",
              { className: "tr-table" },
              el("thead", {}, el("tr", {}, el("th", { text: "Thời điểm" }), el("th", { text: "Bộ phận" }), el("th", { text: "Trạng thái" }), el("th", { text: "Ghi chú công khai" }), el("th", { text: "Ghi chú nội bộ" }))),
              el(
                "tbody",
                {},
                ...events.map((ev) =>
                  el(
                    "tr",
                    {},
                    el("td", { className: "mono text-xs", text: formatTimeShort(ev.created_at) }),
                    el("td", { className: "text-xs", text: labelOf(ROLE_SHORT, ev.actor_role) }),
                    el("td", { className: "text-sm fw-600", text: labelOf(CASE_STATUS_LABELS, ev.to_status) }),
                    el("td", { className: "text-sm", text: humanizeText(ev.public_note || "—") }),
                    el("td", { className: "text-xs text-muted", text: humanizeText(ev.internal_note || "—") })
                  )
                )
              )
            )
          )
        )
      );
    }
  } catch (err) {
    clear(host);
    host.appendChild(renderNotice("err", err.message || "Không thể mở chi tiết hồ sơ này."));
  }
}

/* ==========================================================================
 * 4. Finance & Refunds (/quan-tri/tai-chinh)
 * ========================================================================== */

async function fetchCaseDetailsBounded(targetCases, gen, signal) {
  const invoices = [];
  const failures = [];

  for (let i = 0; i < targetCases.length; i += FINANCE_CHUNK_CONCURRENCY) {
    if (!isRouteActive(gen) || signal?.aborted) {
      return { invoices: [], failures: [], aborted: true };
    }
    const batch = targetCases.slice(i, i + FINANCE_CHUNK_CONCURRENCY);
    const settled = await Promise.allSettled(
      batch.map((c) => api.get(`/api/v1/admin/cases/${encodeURIComponent(c.id)}`, { signal }))
    );
    if (!isRouteActive(gen) || signal?.aborted) {
      return { invoices: [], failures: [], aborted: true };
    }
    settled.forEach((res, idx) => {
      const c = batch[idx];
      if (res.status === "fulfilled") {
        const d = res.value;
        (d.service_fee_invoices || []).forEach((inv) => {
          invoices.push({
            ...inv,
            case_id: d.case.id,
            case_code: d.case.case_code,
            step_number: d.case.step_number,
            package_code: d.case.package_code,
          });
        });
      } else if (!res.reason?.aborted) {
        failures.push({
          case_code: c.case_code,
          message: res.reason?.message || "Không tải được phiếu phí của hồ sơ này.",
        });
      }
    });
  }

  return { invoices, failures, aborted: false };
}

async function renderFinanceSection(gen = getRouteGeneration()) {
  const { user } = getState();
  const isFinance = user.role === "FINANCE_ACCOUNTING";
  const canCreateInvoice = INVOICE_CREATE_ROLES.has(user.role);
  const host = el("div");

  buildAdminShell({
    section: "tai-chinh",
    title: "Thu phí dịch vụ & Hoàn tiền",
    subtitle: "Chỉ quản lý phí dịch vụ hỗ trợ TuneRight — tách riêng hoàn toàn với tiền bản quyền âm nhạc",
    mainContent: host,
  });

  // Client-side defense-in-depth RBAC guard (RBAC-02)
  if (!FINANCE_VIEW_ROLES.has(user.role)) {
    host.appendChild(
      renderNotice(
        "err",
        `Mục Thu phí & Hoàn tiền chỉ dành cho Kế toán, Kinh doanh hoặc Quản trị viên. Bộ phận ${labelOf(ROLE_LABELS, user.role)} không có quyền truy cập.`
      )
    );
    return;
  }

  host.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải sổ phiếu phí dịch vụ TuneRight..." }));

  let cases = [];
  try {
    const casesData = await api.get("/api/v1/admin/cases");
    if (!isRouteActive(gen)) return;
    cases = casesData.cases || [];
  } catch (err) {
    if (!isRouteActive(gen)) return;
    clear(host);
    host.appendChild(renderNotice("err", err.message || "Không thể tải danh sách hồ sơ tài chính."));
    return;
  }

  clear(host);

  const createNotice = renderNotice(
    "warn",
    "Phiếu thu chỉ được lập cho phí dịch vụ hỗ trợ quy trình TuneRight, nghiêm cấm cộng gộp tiền bản quyền âm nhạc.",
    "Nguyên tắc tách bạch dòng tiền:"
  );
  createNotice.classList.add("mb-6");
  host.appendChild(createNotice);

  let currentPage = 0;
  let filterCaseId = "";
  let ledgerSeq = 0;
  let activeController = null;
  const ledgerSlot = el("div", { "aria-live": "polite" });

  /* Create New Invoice Form — Strictly shown ONLY for FINANCE_ACCOUNTING & SALES_ADVISOR (RBAC-02) */
  if (canCreateInvoice && cases.length > 0) {
    const caseSelect = el(
      "select",
      { className: "form-select" },
      ...cases.map((c) => el("option", { value: c.id, text: `${c.case_code} · ${labelOf(PACKAGE_LABELS, c.package_code)}` }))
    );
    const pkgSelect = el(
      "select",
      { className: "form-select" },
      el("option", { value: "PKG_BGM_YEARLY", text: "Hỗ trợ quán mở nhạc nền (300k–500k đ)" }),
      el("option", { value: "PKG_ACOUSTIC_SHOW", text: "Hỗ trợ đêm nhạc Acoustic nhỏ (500k–1,5tr đ)" })
    );
    const amtInput = el("input", { type: "number", className: "form-input mono", value: "400000", min: "10000", max: "50000000", required: true });
    const createBtn = el("button", { type: "submit", className: "btn btn-primary", text: "Phát hành phiếu phí dịch vụ" });

    host.appendChild(
      el(
        "form",
        {
          className: "panel mb-6",
          on: {
            submit: async (e) => {
              e.preventDefault();
              createBtn.disabled = true;
              try {
                await api.post(`/api/v1/admin/cases/${encodeURIComponent(caseSelect.value)}/invoices`, {
                  package_code: pkgSelect.value,
                  amount_vnd: Number(amtInput.value),
                });
                if (!isRouteActive(gen)) return;
                showToast("Đã phát hành phiếu phí dịch vụ TuneRight thành công.", "ok");
                createBtn.disabled = false;
                await loadLedgerPage();
              } catch (err) {
                if (isRouteActive(gen)) {
                  showToast(err.message || "Không thể phát hành phiếu phí.", "err");
                  createBtn.disabled = false;
                }
              }
            },
          },
        },
        el("h3", { className: "mb-3", text: "Lập phiếu phí dịch vụ mới" }),
        el(
          "div",
          { className: "flex flex-wrap gap-3 items-end" },
          el("div", { className: "form-group", style: "flex:1 1 200px;" }, el("label", { className: "form-label", text: "Chọn hồ sơ" }), caseSelect),
          el("div", { className: "form-group", style: "flex:1 1 220px;" }, el("label", { className: "form-label", text: "Gói hỗ trợ" }), pkgSelect),
          el("div", { className: "form-group", style: "flex:0 1 180px;" }, el("label", { className: "form-label", text: "Phí dịch vụ (VNĐ)" }), amtInput),
          createBtn
        )
      )
    );
  }

  function openConfirmPayModal(inv) {
    const methodSelect = el(
      "select",
      { className: "form-select" },
      el("option", { value: "BANK_TRANSFER_MANUAL", text: "Chuyển khoản ngân hàng (đối soát biên lai)" }),
      el("option", { value: "VIETQR", text: "Chuyển khoản VietQR" }),
      el("option", { value: "VNPAY", text: "Cổng thanh toán VNPay" })
    );
    const noteInput = el("input", { className: "form-input", placeholder: "Ghi chú đối soát kế toán..." });
    const btn = el("button", { type: "button", className: "btn btn-primary", text: "Xác nhận đã nhận phí dịch vụ" });
    btn.addEventListener("click", async () => {
      btn.disabled = true;
      try {
        await api.post(`/api/v1/admin/invoices/${encodeURIComponent(inv.id)}/confirm-payment`, {
          payment_method: methodSelect.value,
          finance_note: noteInput.value.trim() || null,
        });
        closeDialog();
        showToast(`Đã xác nhận thanh toán phiếu ${inv.invoice_code}.`, "ok");
        await loadLedgerPage();
      } catch (err) {
        showToast(err.message || "Không thể xác nhận thanh toán.", "err");
        btn.disabled = false;
      }
    });

    openDialog({
      title: `Xác nhận thanh toán — ${inv.invoice_code}`,
      bodyNode: el(
        "div",
        { className: "flex", style: "flex-direction:column; gap:12px;" },
        el("p", { className: "text-sm", text: `Số tiền phí dịch vụ: ${formatVnd(inv.amount_vnd)} (không gồm tiền bản quyền).` }),
        el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Phương thức thanh toán" }), methodSelect),
        el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ghi chú đối soát" }), noteInput)
      ),
      footerNodes: [
        el("button", { type: "button", className: "btn btn-outline", text: "Hủy", on: { click: closeDialog } }),
        btn,
      ],
    });
  }

  function openRefundProcessModal(inv) {
    const decSelect = el(
      "select",
      { className: "form-select" },
      el("option", { value: "REFUNDED_100", text: "Hoàn đủ 100% phí dịch vụ" }),
      el("option", { value: "REFUNDED_PARTIAL", text: "Hoàn một phần (50% hoặc đối trừ)" }),
      el("option", { value: "REJECTED", text: "Từ chối hoàn phí (giữ nguyên đã thanh toán)" })
    );
    const amtInput = el("input", { type: "number", className: "form-input mono", value: String(Math.floor(inv.amount_vnd / 2)), min: "0", max: String(inv.amount_vnd) });
    const reasonInput = el("textarea", { className: "form-textarea", placeholder: "Biên bản đối chiếu khối lượng / lý do xử lý hoàn tiền..." });
    const btn = el("button", { type: "button", className: "btn btn-primary", text: "Xác nhận xử lý hoàn phí" });
    btn.addEventListener("click", async () => {
      if (reasonInput.value.trim().length < 5) {
        showToast("Vui lòng nhập lý do đối chiếu tối thiểu 5 ký tự.", "err");
        return;
      }
      btn.disabled = true;
      try {
        await api.post(`/api/v1/admin/invoices/${encodeURIComponent(inv.id)}/process-refund`, {
          decision: decSelect.value,
          refund_amount_vnd: decSelect.value === "REFUNDED_PARTIAL" ? Number(amtInput.value) : null,
          refund_reason: reasonInput.value.trim(),
        });
        closeDialog();
        showToast(`Đã xử lý hoàn phí cho phiếu ${inv.invoice_code}.`, "ok");
        await loadLedgerPage();
      } catch (err) {
        showToast(err.message || "Không thể xử lý hoàn phí.", "err");
        btn.disabled = false;
      }
    });

    openDialog({
      title: `Xử lý hoàn phí — ${inv.invoice_code}`,
      bodyNode: el(
        "div",
        { className: "flex", style: "flex-direction:column; gap:12px;" },
        el("p", { className: "text-sm text-muted", text: `Hồ sơ ${inv.case_code} đang ở Bước ${inv.step_number}/5 · Giá trị phiếu: ${formatVnd(inv.amount_vnd)}.` }),
        el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Quyết định kế toán" }), decSelect),
        el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Số tiền hoàn nếu chọn hoàn một phần (VNĐ)" }), amtInput),
        el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ghi chú đối chiếu *" }), reasonInput)
      ),
      footerNodes: [
        el("button", { type: "button", className: "btn btn-outline", text: "Đóng", on: { click: closeDialog } }),
        btn,
      ],
    });
  }

  /* Filter by single case or browse paginated batches (prevents N+1 rate-limit storm — IF-11) */
  const filterSelect = el(
    "select",
    {
      className: "form-select",
      on: {
        change: () => {
          filterCaseId = filterSelect.value;
          currentPage = 0;
          loadLedgerPage();
        },
      },
    },
    el("option", { value: "", text: `Tất cả hồ sơ (phân trang ${FINANCE_PAGE_SIZE} hồ sơ/lần)` }),
    ...cases.map((c) => el("option", { value: c.id, text: `${c.case_code} · ${labelOf(PACKAGE_LABELS, c.package_code)}` }))
  );

  host.appendChild(
    el(
      "div",
      { className: "panel mb-4 flex flex-wrap gap-3 items-end justify-between" },
      el("div", { className: "form-group", style: "flex:1 1 280px;" }, el("label", { className: "form-label", text: "Lọc phiếu phí theo hồ sơ" }), filterSelect),
      el("button", {
        type: "button",
        className: "btn btn-outline",
        text: "Tải lại sổ phiếu",
        on: { click: () => loadLedgerPage() },
      })
    )
  );
  host.appendChild(ledgerSlot);

  async function loadLedgerPage() {
    ledgerSeq += 1;
    const seq = ledgerSeq;
    if (activeController) activeController.abort();
    activeController = new AbortController();

    const filteredCases = filterCaseId ? cases.filter((c) => c.id === filterCaseId) : cases;
    const totalPages = Math.max(1, Math.ceil(filteredCases.length / FINANCE_PAGE_SIZE));
    if (currentPage >= totalPages) currentPage = totalPages - 1;
    const pageSlice = filteredCases.slice(
      currentPage * FINANCE_PAGE_SIZE,
      (currentPage + 1) * FINANCE_PAGE_SIZE
    );

    clear(ledgerSlot);
    ledgerSlot.appendChild(
      el("div", { className: "panel text-sm text-muted", text: `Đang tải phiếu phí của ${pageSlice.length} hồ sơ...` })
    );

    const { invoices: allInvoices, failures, aborted } = await fetchCaseDetailsBounded(
      pageSlice,
      gen,
      activeController.signal
    );
    if (aborted || seq !== ledgerSeq || !isRouteActive(gen)) return;

    clear(ledgerSlot);

    // Surface partial/rate-limit errors visibly instead of silently swallowing (IF-11)
    if (failures.length > 0) {
      const codes = failures.map((f) => f.case_code).join(", ");
      const warn = renderNotice(
        "warn",
        `Không thể tải chi tiết phiếu phí cho ${failures.length} hồ sơ (${codes}): ${failures[0].message}. Vui lòng bấm "Tải lại sổ phiếu" sau giây lát.`,
        "Cảnh báo tải dữ liệu chưa đầy đủ:"
      );
      warn.classList.add("mb-4");
      ledgerSlot.appendChild(warn);
    }

    const pager =
      totalPages > 1
        ? el(
            "div",
            { className: "flex items-center justify-between gap-3 flex-wrap mt-4", style: "padding-top:12px; border-top:1px solid var(--line);" },
            el("span", {
              className: "text-xs text-muted",
              text: `Trang ${currentPage + 1} / ${totalPages} (đang xem ${pageSlice.length} trên tổng ${filteredCases.length} hồ sơ)`,
            }),
            el(
              "div",
              { className: "flex gap-2" },
              el("button", {
                type: "button",
                className: "btn btn-sm btn-outline",
                disabled: currentPage === 0,
                text: "← Trang trước",
                on: {
                  click: () => {
                    currentPage = Math.max(0, currentPage - 1);
                    loadLedgerPage();
                  },
                },
              }),
              el("button", {
                type: "button",
                className: "btn btn-sm btn-outline",
                disabled: currentPage >= totalPages - 1,
                text: "Trang sau →",
                on: {
                  click: () => {
                    currentPage = Math.min(totalPages - 1, currentPage + 1);
                    loadLedgerPage();
                  },
                },
              })
            )
          )
        : null;

    ledgerSlot.appendChild(
      el(
        "div",
        { className: "panel" },
        el("h3", { className: "mb-3", text: "Danh sách phiếu phí dịch vụ" }),
        allInvoices.length === 0
          ? el("p", { className: "text-sm text-muted", text: "Chưa có phiếu phí dịch vụ nào trong nhóm hồ sơ đang xem." })
          : el(
              "div",
              { className: "table-wrap" },
              el(
                "table",
                { className: "tr-table" },
                el(
                  "thead",
                  {},
                  el(
                    "tr",
                    {},
                    el("th", { text: "Mã phiếu" }),
                    el("th", { text: "Hồ sơ" }),
                    el("th", { text: "Phí dịch vụ" }),
                    el("th", { text: "Trạng thái" }),
                    el("th", { text: "Mốc hoàn phí" }),
                    el("th", { className: "col-right", text: "Thao tác Kế toán" })
                  )
                ),
                el(
                  "tbody",
                  {},
                  ...allInvoices.map((inv) =>
                    el(
                      "tr",
                      {},
                      el("td", { className: "mono fw-700 text-night", text: inv.invoice_code }),
                      el("td", {}, el("a", { href: `/quan-tri/cases/${inv.case_id}`, className: "mono fw-600", text: inv.case_code })),
                      el("td", { className: "mono fw-700 text-cobalt", text: formatVnd(inv.amount_vnd) }),
                      el("td", {}, el("span", { className: badgeClassForInvoice(inv.status), text: labelOf(INVOICE_STATUS_LABELS, inv.status) })),
                      el("td", { className: "text-xs text-muted", text: inv.refund_policy_tier ? labelOf(REFUND_TIER_LABELS, inv.refund_policy_tier) : `Bước ${inv.step_number}/5` }),
                      el(
                        "td",
                        { className: "col-right" },
                        isFinance
                          ? el(
                              "div",
                              { className: "flex gap-2", style: "justify-content:flex-end;" },
                              inv.status === "UNPAID" || inv.status === "PENDING_VERIFICATION"
                                ? el("button", {
                                    type: "button",
                                    className: "btn btn-sm btn-primary",
                                    text: "Xác nhận thu",
                                    on: { click: () => openConfirmPayModal(inv) },
                                  })
                                : null,
                              inv.status === "PAID" || inv.status === "REFUND_PENDING"
                                ? el("button", {
                                    type: "button",
                                    className: "btn btn-sm btn-outline",
                                    text: "Xử lý hoàn phí",
                                    on: { click: () => openRefundProcessModal(inv) },
                                  })
                                : null
                            )
                          : el("span", { className: "text-xs text-muted", text: "Chỉ Kế toán xác nhận" })
                      )
                    )
                  )
                )
              )
            ),
        pager
      )
    );
  }

  await loadLedgerPage();
}

/* ==========================================================================
 * 5. Dynamic Base Salary (/quan-tri/cau-hinh-luong)
 * ========================================================================== */

async function renderBaseSalarySection(gen = getRouteGeneration()) {
  const { user } = getState();
  const canEdit = user.role === "ADMIN_COORDINATOR";
  const host = el("div");
  host.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải lịch sử mức lương cơ sở..." }));

  buildAdminShell({
    section: "cau-hinh-luong",
    title: "Cấu hình Mức lương cơ sở động",
    subtitle: "Dùng làm cơ sở tính tham khảo Phụ lục II Nghị định 17/2023 · Bảo toàn đầy đủ phiên bản lịch sử",
    mainContent: host,
  });

  try {
    const data = await api.get("/api/v1/admin/config/base-salary");
    if (!isRouteActive(gen)) return;
    clear(host);
    host.appendChild(
      el("div", { style: "max-width:640px;" }, renderSalarySummaryCard(data.versions || [], canEdit, () => renderBaseSalarySection(gen)))
    );
  } catch (err) {
    if (!isRouteActive(gen)) return;
    clear(host);
    host.appendChild(renderNotice("err", err.message || "Không thể tải cấu hình mức lương cơ sở."));
  }
}

/* ==========================================================================
 * 6. Two-Signature DSAR Queue (/quan-tri/dsar)
 * ========================================================================== */

async function renderDsarSection(gen = getRouteGeneration()) {
  const { user } = getState();
  const host = el("div");
  host.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải danh sách yêu cầu quyền dữ liệu..." }));

  buildAdminShell({
    section: "dsar",
    title: "Xử lý yêu cầu quyền dữ liệu cá nhân",
    subtitle: "Quy trình 2 chữ ký theo Luật Bảo vệ dữ liệu cá nhân 2025: Pháp lý duyệt trước → Quản trị viên thực thi",
    mainContent: host,
  });

  try {
    const data = await api.get("/api/v1/admin/dsar");
    if (!isRouteActive(gen)) return;
    const list = data.requests || [];
    clear(host);

    function openActionModal(reqObj, stage, label) {
      const noteInput = el("textarea", { className: "form-textarea", placeholder: "Ghi chú thẩm định / lý do thực thi..." });
      const btn = el("button", { type: "button", className: stage === "REJECT" ? "btn btn-danger" : "btn btn-primary", text: label });
      btn.addEventListener("click", async () => {
        if (noteInput.value.trim().length < 3) {
          showToast("Vui lòng nhập ghi chú xử lý tối thiểu 3 ký tự.", "err");
          return;
        }
        btn.disabled = true;
        try {
          await api.post(`/api/v1/admin/dsar/${encodeURIComponent(reqObj.id)}/process`, {
            stage,
            note: noteInput.value.trim(),
          });
          closeDialog();
          showToast("Đã cập nhật bước xử lý yêu cầu dữ liệu cá nhân.", "ok");
          await renderDsarSection();
        } catch (err) {
          showToast(err.message || "Không thể xử lý yêu cầu.", "err");
          btn.disabled = false;
        }
      });

      openDialog({
        title: `${label} — ${labelOf(DSAR_TYPE_LABELS, reqObj.request_type)}`,
        bodyNode: el(
          "div",
          { className: "flex", style: "flex-direction:column; gap:12px;" },
          el("p", { className: "text-sm text-muted", text: `Lý do chủ quán gửi: ${reqObj.reason_text || "Không ghi chú thêm"}` }),
          el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ghi chú xử lý *" }), noteInput)
        ),
        footerNodes: [
          el("button", { type: "button", className: "btn btn-outline", text: "Hủy", on: { click: closeDialog } }),
          btn,
        ],
      });
    }

    host.appendChild(
      el(
        "div",
        { className: "panel" },
        list.length === 0
          ? el("p", { className: "text-sm text-muted", text: "Hiện không có yêu cầu quyền dữ liệu cá nhân nào." })
          : el(
              "div",
              { className: "table-wrap" },
              el(
                "table",
                { className: "tr-table" },
                el(
                  "thead",
                  {},
                  el(
                    "tr",
                    {},
                    el("th", { text: "Loại yêu cầu" }),
                    el("th", { text: "Trạng thái" }),
                    el("th", { text: "Hạn xử lý 72h" }),
                    el("th", { text: "Bảo lưu kế toán" }),
                    el("th", { className: "col-right", text: "Thao tác theo bộ phận" })
                  )
                ),
                el(
                  "tbody",
                  {},
                  ...list.map((r) => {
                    const actions = el("div", { className: "flex gap-2", style: "justify-content:flex-end;" });
                    if (user.role === "LEGAL_RISK" && r.status === "SUBMITTED") {
                      actions.appendChild(
                        el("button", {
                          type: "button",
                          className: "btn btn-sm btn-primary",
                          text: "Pháp lý phê duyệt",
                          on: { click: () => openActionModal(r, "LEGAL_APPROVE", "Pháp lý phê duyệt") },
                        })
                      );
                    }
                    if (user.role === "FINANCE_ACCOUNTING" && !r.completed_at) {
                      actions.appendChild(
                        el("button", {
                          type: "button",
                          className: "btn btn-sm btn-outline",
                          text: "Kiểm tra chứng từ",
                          on: { click: () => openActionModal(r, "FINANCE_CHECK", "Kiểm tra chứng từ kế toán") },
                        })
                      );
                    }
                    if (user.role === "ADMIN_COORDINATOR" && r.status === "LEGAL_APPROVED") {
                      actions.appendChild(
                        el("button", {
                          type: "button",
                          className: "btn btn-sm btn-primary",
                          text: "Thực thi xử lý",
                          on: { click: () => openActionModal(r, "EXECUTE", "Thực thi xử lý yêu cầu") },
                        })
                      );
                    }
                    if ((user.role === "LEGAL_RISK" || user.role === "ADMIN_COORDINATOR") && !r.completed_at) {
                      actions.appendChild(
                        el("button", {
                          type: "button",
                          className: "btn btn-sm btn-danger-outline",
                          text: "Từ chối",
                          on: { click: () => openActionModal(r, "REJECT", "Từ chối yêu cầu") },
                        })
                      );
                    }

                    return el(
                      "tr",
                      {},
                      el(
                        "td",
                        {},
                        el("div", { className: "fw-600 text-night", text: labelOf(DSAR_TYPE_LABELS, r.request_type) }),
                        r.reason_text ? el("div", { className: "text-xs text-muted", text: r.reason_text }) : null
                      ),
                      el("td", {}, el("span", { className: r.completed_at ? "badge badge-ok" : "badge badge-warn", text: labelOf(DSAR_STATUS_LABELS, r.status) })),
                      el("td", { className: "mono text-xs", text: formatDateTimeVi(r.due_at) }),
                      el("td", { className: "text-xs text-muted", text: r.finance_has_accounting_hold ? "Có chứng từ kế toán bảo lưu" : "Không" }),
                      el("td", { className: "col-right" }, actions)
                    );
                  })
                )
              )
            )
      )
    );
  } catch (err) {
    clear(host);
    host.appendChild(renderNotice("err", err.message || "Không thể tải danh sách yêu cầu quyền dữ liệu."));
  }
}

/* ==========================================================================
 * 7. Internal Team Users Administration (/quan-tri/thanh-vien — Admin Only)
 * ========================================================================== */

async function renderUsersSection(gen = getRouteGeneration()) {
  const { user: currentAdmin } = getState();
  const host = el("div");
  host.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải danh sách thành viên..." }));

  buildAdminShell({
    section: "thanh-vien",
    title: "Quản trị thành viên nội bộ",
    subtitle: "Phân vai trò 6 bộ phận và bật/tắt trạng thái hoạt động tài khoản",
    mainContent: host,
  });

  try {
    const data = await api.get("/api/v1/admin/users");
    if (!isRouteActive(gen)) return;
    const users = data.users || [];
    clear(host);

    const emailInput = el("input", { type: "email", className: "form-input", placeholder: "thanhvien@tuneright.local", required: true });
    const pwdInput = el("input", { type: "password", className: "form-input", placeholder: "Ít nhất 10 ký tự gồm chữ hoa, thường và số", required: true, minLength: "10", maxLength: "128" });
    const roleSelect = el(
      "select",
      { className: "form-select" },
      ...["ADMIN_COORDINATOR", "SALES_ADVISOR", "LEGAL_RISK", "FINANCE_ACCOUNTING", "CUSTOMER_CARE", "CASE_OPERATOR"].map((r) =>
        el("option", { value: r, text: labelOf(ROLE_LABELS, r) })
      )
    );
    const createBtn = el("button", { type: "submit", className: "btn btn-primary", text: "Tạo tài khoản nhân sự" });

    host.appendChild(
      el(
        "form",
        {
          className: "panel mb-6",
          on: {
            submit: async (e) => {
              e.preventDefault();
              createBtn.disabled = true;
              try {
                await api.post("/api/v1/admin/users", {
                  email: emailInput.value.trim(),
                  password: pwdInput.value,
                  role: roleSelect.value,
                });
                showToast("Đã tạo tài khoản thành viên nội bộ mới.", "ok");
                await renderUsersSection();
              } catch (err) {
                showToast(err.message || "Không thể tạo tài khoản.", "err");
                createBtn.disabled = false;
              }
            },
          },
        },
        el("h3", { className: "mb-3", text: "Thêm thành viên nội bộ mới" }),
        el(
          "div",
          { className: "flex flex-wrap gap-3 items-end" },
          el("div", { className: "form-group", style: "flex:1 1 200px;" }, el("label", { className: "form-label", text: "Email nhân sự" }), emailInput),
          el("div", { className: "form-group", style: "flex:1 1 220px;" }, el("label", { className: "form-label", text: "Mật khẩu khởi tạo" }), pwdInput),
          el("div", { className: "form-group", style: "flex:1 1 180px;" }, el("label", { className: "form-label", text: "Bộ phận" }), roleSelect),
          createBtn
        )
      )
    );

    host.appendChild(
      el(
        "div",
        { className: "panel" },
        el("h3", { className: "mb-3", text: `Danh sách tài khoản (${users.length})` }),
        el(
          "div",
          { className: "table-wrap" },
          el(
            "table",
            { className: "tr-table" },
            el(
              "thead",
              {},
              el("tr", {}, el("th", { text: "Email (đã ẩn một phần)" }), el("th", { text: "Vai trò / Bộ phận" }), el("th", { text: "Xác thực 2 lớp" }), el("th", { text: "Trạng thái" }), el("th", { className: "col-right", text: "Thao tác" }))
            ),
            el(
              "tbody",
              {},
              ...users.map((u) =>
                el(
                  "tr",
                  {},
                  el("td", { className: "mono text-sm text-night", text: u.email_masked }),
                  el("td", { className: "text-sm fw-600", text: labelOf(ROLE_LABELS, u.role) }),
                  el(
                    "td",
                    {},
                    u.mfa_enforced
                      ? el("span", { className: u.mfa_enabled ? "badge badge-ok" : "badge badge-warn", text: u.mfa_enabled ? "Bắt buộc · Đã bật" : "Bắt buộc · Chưa bật" })
                      : el("span", { className: "text-xs text-muted", text: "Không bắt buộc" })
                  ),
                  el("td", {}, el("span", { className: u.is_active ? "badge badge-ok" : "badge badge-err", text: u.is_active ? "Đang hoạt động" : "Đã khóa" })),
                  el(
                    "td",
                    { className: "col-right" },
                    u.role === "CLIENT_OWNER"
                      ? el("span", { className: "text-xs text-muted", text: "Tài khoản khách" })
                      : u.id === currentAdmin.user_id
                      ? el("span", { className: "text-xs text-muted", text: "Phiên hiện tại" })
                      : (() => {
                          const toggleBtn = el("button", {
                            type: "button",
                            className: "btn btn-sm btn-outline",
                            text: u.is_active ? "Tạm khóa" : "Mở khóa",
                          });
                          toggleBtn.addEventListener("click", async () => {
                            if (toggleBtn.disabled) return;
                            toggleBtn.disabled = true;
                            toggleBtn.textContent = "Đang lưu...";
                            try {
                              await api.patch(`/api/v1/admin/users/${encodeURIComponent(u.id)}`, {
                                is_active: !u.is_active,
                              });
                              if (!isRouteActive(gen)) return;
                              showToast("Đã cập nhật trạng thái tài khoản.", "ok");
                              await renderUsersSection(gen);
                            } catch (err) {
                              if (isRouteActive(gen)) {
                                showToast(err.message || "Không thể cập nhật tài khoản.", "err");
                                toggleBtn.disabled = false;
                                toggleBtn.textContent = u.is_active ? "Tạm khóa" : "Mở khóa";
                              }
                            }
                          });
                          return toggleBtn;
                        })()
                  )
                )
              )
            )
          )
        )
      )
    );
  } catch (err) {
    clear(host);
    host.appendChild(renderNotice("err", err.message || "Chỉ Quản trị viên mới có quyền quản lý thành viên."));
  }
}

/* ==========================================================================
 * 8. Read-Only WORM Audit Logs (/quan-tri/audit-logs)
 * ========================================================================== */

async function renderAuditSection(gen = getRouteGeneration()) {
  const { user } = getState();
  const canVerify = user.role === "ADMIN_COORDINATOR" || user.role === "LEGAL_RISK";
  const host = el("div");
  const tableSlot = el("div");
  let auditSeq = 0;
  let activeController = null;

  const actionSelect = el(
    "select",
    { className: "form-select" },
    el("option", { value: "", text: "Tất cả sự kiện hệ thống" }),
    ...Object.entries(AUDIT_ACTION_LABELS).map(([code, label]) => el("option", { value: code, text: label }))
  );

  async function loadLogs() {
    auditSeq += 1;
    const seq = auditSeq;
    if (activeController) activeController.abort();
    activeController = new AbortController();
    clear(tableSlot);
    tableSlot.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải nhật ký kiểm toán..." }));
    try {
      const qs = new URLSearchParams({ limit: "100" });
      if (actionSelect.value) qs.set("action", actionSelect.value);
      const data = await api.get(`/api/v1/admin/audit-logs?${qs.toString()}`, { signal: activeController.signal });
      if (seq !== auditSeq || !isRouteActive(gen)) return;
      clear(tableSlot);
      tableSlot.appendChild(renderAuditLogPanel(data.entries || [], { canVerify }));
    } catch (err) {
      if (err?.aborted || seq !== auditSeq || !isRouteActive(gen)) return;
      clear(tableSlot);
      tableSlot.appendChild(renderNotice("err", err.message || "Không thể tải nhật ký kiểm toán."));
    }
  }

  host.appendChild(
    el(
      "div",
      { className: "panel mb-4 flex flex-wrap gap-3 items-end" },
      el("div", { className: "form-group", style: "flex:1 1 280px;" }, el("label", { className: "form-label", text: "Lọc theo loại sự kiện" }), actionSelect),
      el("button", { type: "button", className: "btn btn-primary", text: "Lọc nhật ký", on: { click: loadLogs } })
    )
  );
  host.appendChild(tableSlot);

  buildAdminShell({
    section: "audit-logs",
    title: "Nhật ký kiểm toán bất biến",
    subtitle: "Chỉ đọc — tuyệt đối không sửa, không xóa · Bảo vệ bằng chuỗi băm toàn vẹn",
    mainContent: host,
  });

  await loadLogs();
}

function renderAdminAccessDenied(section, title, role) {
  buildAdminShell({
    section,
    title,
    subtitle: "Phân quyền chặt 6 bộ phận · Cổng Quản trị Nội bộ",
    mainContent: el(
      "div",
      { className: "panel" },
      renderNotice(
        "err",
        `Vai trò ${labelOf(ROLE_LABELS, role)} không có quyền truy cập khu vực "${title}".`
      ),
      el("a", { href: "/quan-tri", className: "btn btn-outline mt-4", text: "Quay lại không gian làm việc của bạn" })
    ),
  });
}

/* ==========================================================================
 * Entry Dispatcher for /quan-tri & /quan-tri/*
 * ========================================================================== */

export async function renderAdminRoute({ params, generation }) {
  const gen = generation ?? getRouteGeneration();
  const { user } = getState();
  if (!user || !isInternalRole(user.role)) {
    navigate("/quan-tri/dang-nhap", { replace: true });
    return;
  }
  if (requiresMfaVerification(user)) {
    navigate("/quan-tri/mfa", { replace: true });
    return;
  }

  const section = params?.section || "";
  const itemId = params?.itemId || "";
  const role = user.role;

  if (!section) {
    if (role === "LEGAL_RISK") {
      await renderPoaReviewSection(gen);
      return;
    }
    if (role === "FINANCE_ACCOUNTING") {
      await renderFinanceSection(gen);
      return;
    }
    if (role === "SALES_ADVISOR" || role === "CUSTOMER_CARE") {
      await renderLeadsSection(gen);
      return;
    }
    await renderCasesListSection(gen);
    return;
  }

  if (section === "poa") {
    if (role !== "LEGAL_RISK") {
      renderAdminAccessDenied("poa", "Duyệt Giấy ủy quyền", role);
      return;
    }
    await renderPoaReviewSection(gen);
  } else if (section === "leads") {
    if (!LEAD_READ_ROLES.has(role)) {
      renderAdminAccessDenied("leads", "Yêu cầu sàng lọc mới", role);
      return;
    }
    await renderLeadsSection(gen);
  } else if (section === "cases" && itemId) {
    await renderAdminCaseDetailSection(itemId, gen);
  } else if (section === "cases") {
    await renderCasesListSection(gen);
  } else if (section === "tai-chinh") {
    if (!FINANCE_VIEW_ROLES.has(role)) {
      renderAdminAccessDenied("tai-chinh", "Thu phí dịch vụ & Hoàn tiền", role);
      return;
    }
    await renderFinanceSection(gen);
  } else if (section === "cau-hinh-luong") {
    await renderBaseSalarySection(gen);
  } else if (section === "dsar") {
    if (!DSAR_ROLES.has(role)) {
      renderAdminAccessDenied("dsar", "Yêu cầu dữ liệu cá nhân", role);
      return;
    }
    await renderDsarSection(gen);
  } else if (section === "thanh-vien") {
    if (role !== "ADMIN_COORDINATOR") {
      renderAdminAccessDenied("thanh-vien", "Thành viên nội bộ", role);
      return;
    }
    await renderUsersSection(gen);
  } else if (section === "audit-logs") {
    if (!AUDIT_ROLES.has(role)) {
      renderAdminAccessDenied("audit-logs", "Nhật ký kiểm toán", role);
      return;
    }
    await renderAuditSection(gen);
  } else {
    await renderCasesListSection(gen);
  }
}
