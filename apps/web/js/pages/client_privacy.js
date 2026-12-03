/**
 * Module M4 — Client Privacy Center & DSAR (/khach-hang/quyen-du-lieu)
 * Enforces 6 Rights under PDPL Law 91/2025/QH15:
 * - View stored PII profiles & retention durations
 * - Immediate Marketing Consent withdrawal toggle (POST /api/v1/client/privacy/consents/withdraw)
 * - Submit DSAR requests (ACCESS_EXPORT, RECTIFY, RESTRICT, DELETE_ERASE) with 72h SLA
 */

import { clear, el, icon } from "../dom.js";
import {
  CONSENT_ACTION_LABELS,
  CONSENT_PURPOSE_LABELS,
  DSAR_STATUS_LABELS,
  DSAR_TYPE_LABELS,
  formatDateTimeVi,
  formatDateVi,
  humanizeText,
  labelOf,
} from "../labels.js";
import { api } from "../api.js";
import { getState, isInternalRole } from "../state.js";
import { getRouteGeneration, isRouteActive, navigate } from "../router.js";
import {
  closeDialog,
  mountPublicPage,
  openDialog,
  renderNotice,
  showToast,
} from "../components/layout.js";
import { renderClientSubnav } from "./client_portal.js";

export async function renderClientPrivacyPage({ generation } = {}) {
  const routeGen = generation ?? getRouteGeneration();
  const { user } = getState();
  if (!user) {
    navigate("/khach-hang/dang-nhap", { replace: true });
    return;
  }
  if (isInternalRole(user.role)) {
    navigate("/quan-tri/dsar", { replace: true });
    return;
  }

  const container = el("div", { className: "container", style: "padding-block:32px 56px;" });
  const page = el("div", {}, renderClientSubnav("privacy"), container);
  mountPublicPage("/khach-hang/quyen-du-lieu", page, "Quản lý quyền dữ liệu cá nhân");

  let withdrawing = false;

  async function loadOverview() {
    if (!isRouteActive(routeGen)) return;
    clear(container);
    container.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải bảng điều khiển quyền dữ liệu cá nhân..." }));

    let data;
    try {
      data = await api.get("/api/v1/client/privacy/overview");
      if (!isRouteActive(routeGen)) return;
    } catch (err) {
      if (!isRouteActive(routeGen)) return;
      clear(container);
      container.appendChild(renderNotice("err", err.message || "Không thể tải thông tin quyền dữ liệu cá nhân."));
      return;
    }

    const activeConsents = data.active_consents || {};
    const marketingGranted = activeConsents.MARKETING_UPDATES === "GRANTED";
    const history = data.consent_history || [];
    const dsars = data.dsar_requests || [];
    const profiles = data.pii_profiles || [];
    const retention = data.retention_rules || {};

    function openDsarModal(reqType) {
      const errBox = el("div");
      const reasonInput = el("textarea", {
        className: "form-textarea",
        placeholder: "Mô tả ngắn yêu cầu của bạn (ví dụ: nội dung cần chỉnh sửa hoặc lý do yêu cầu xóa dữ liệu)...",
      });
      const submitBtn = el("button", {
        type: "button",
        className: reqType === "DELETE_ERASE" ? "btn btn-danger" : "btn btn-primary",
        text: "Gửi yêu cầu quyền dữ liệu",
      });

      submitBtn.addEventListener("click", async () => {
        clear(errBox);
        submitBtn.disabled = true;
        try {
          await api.post("/api/v1/client/privacy/dsar", {
            request_type: reqType,
            reason_text: reasonInput.value.trim() || null,
          });
          closeDialog();
          showToast("Đã tiếp nhận yêu cầu quyền dữ liệu cá nhân. Thời hạn phản hồi dự kiến trong 72 giờ.", "ok");
          await loadOverview();
        } catch (err) {
          errBox.appendChild(renderNotice("err", err.message || "Không thể gửi yêu cầu lúc này."));
          submitBtn.disabled = false;
        }
      });

      openDialog({
        title: labelOf(DSAR_TYPE_LABELS, reqType),
        bodyNode: el(
          "div",
          { className: "flex", style: "flex-direction:column; gap:12px;" },
          errBox,
          reqType === "DELETE_ERASE"
            ? renderNotice(
                "warn",
                "Toàn bộ dữ liệu cá nhân không thuộc nghĩa vụ lưu giữ luật định sẽ được xóa hoặc ẩn danh hóa an toàn. Chứng từ kế toán phí dịch vụ (5–10 năm) và nhật ký kiểm toán hệ thống (tối thiểu 24 tháng) được bảo lưu tách biệt theo quy định pháp luật."
              )
            : renderNotice("info", "Yêu cầu của bạn sẽ được Bộ phận Pháp lý và Quản trị tiếp nhận, phản hồi trong vòng 72 giờ."),
          el(
            "div",
            { className: "form-group" },
            el("label", { className: "form-label", text: "Ghi chú chi tiết (tùy chọn)" }),
            reasonInput
          )
        ),
        footerNodes: [
          el("button", { type: "button", className: "btn btn-outline", text: "Hủy", on: { click: closeDialog } }),
          submitBtn,
        ],
      });
    }

    async function withdrawMarketing() {
      if (withdrawing) return;
      if (!marketingGranted) {
        showToast("Bạn đã tắt nhận bản tin cập nhật trước đó.", "info");
        return;
      }
      withdrawing = true;
      marketSwitch.disabled = true;
      try {
        const resp = await api.post("/api/v1/client/privacy/consents/withdraw", {
          purpose_code: "MARKETING_UPDATES",
          policy_version: "v1.0",
        });
        if (!isRouteActive(routeGen)) return;
        showToast(resp.message_vi || "Đã rút lại đồng ý nhận bản tin, có hiệu lực ngay lập tức.", "ok");
        await loadOverview();
      } catch (err) {
        if (isRouteActive(routeGen)) {
          showToast(err.message || "Không thể cập nhật trạng thái nhận bản tin.", "err");
          marketSwitch.disabled = false;
        }
      } finally {
        withdrawing = false;
      }
    }

    clear(container);

    container.appendChild(
      el(
        "div",
        { className: "flex items-start justify-between gap-4 flex-wrap mb-6" },
        el(
          "div",
          {},
          el("h1", { style: "font-size:28px;", text: "Quản lý quyền dữ liệu cá nhân" }),
          el("p", {
            className: "text-sm text-muted mt-2",
            text: "Thực thi đầy đủ 6 nhóm quyền của chủ thể dữ liệu theo Luật Bảo vệ dữ liệu cá nhân 2025 · Phản hồi trong 72 giờ.",
          })
        ),
        el(
          "span",
          { className: "badge badge-ok" },
          icon("shieldCheck", 14),
          el("span", { text: "Kho dữ liệu mã hóa riêng biệt" })
        )
      )
    );

    /* Consent Management Card */
    const marketSwitch = el("button", {
      type: "button",
      role: "switch",
      className: "switch-btn",
      "aria-checked": marketingGranted ? "true" : "false",
      "aria-label": "Bật hoặc tắt nhận bản tin cập nhật qua Zalo và Email",
      disabled: !marketingGranted,
      on: { click: withdrawMarketing },
    });

    container.appendChild(
      el(
        "div",
        { className: "panel mb-6 flex", style: "flex-direction:column; gap:14px;" },
        el("h2", { style: "font-size:19px;", text: "Trạng thái đồng ý xử lý dữ liệu" }),
        el(
          "div",
          { className: "privacy-row" },
          el(
            "div",
            {},
            el("div", { className: "fw-700 text-night text-sm", text: "Dữ liệu phục vụ tư vấn & làm hồ sơ" }),
            el("div", {
              className: "text-xs text-muted mt-1",
              text: "Họ tên, số Zalo, email, địa chỉ quán và tài liệu tải lên để thực hiện quy trình 5 bước.",
            })
          ),
          el("span", { className: "badge badge-info", text: "Đang hiệu lực" })
        ),
        el(
          "div",
          { className: "privacy-row" },
          el(
            "div",
            {},
            el("div", { className: "fw-700 text-night text-sm", text: "Nhận bản tin cập nhật quy định qua Zalo và Email" }),
            el("div", {
              className: "text-xs text-muted mt-1",
              text: marketingGranted
                ? "Bấm nút gạt bên phải để rút lại sự đồng ý nhận bản tin ngay lập tức."
                : "Đang tắt — bạn sẽ không nhận tin nhắn bản tin cập nhật.",
            })
          ),
          el(
            "div",
            { className: "flex items-center gap-3" },
            el("span", { className: "text-xs fw-600 text-muted", text: marketingGranted ? "Đang bật" : "Đang tắt" }),
            marketSwitch
          )
        ),
        el(
          "div",
          { className: "flex flex-wrap gap-2 mt-2" },
          el("button", {
            type: "button",
            className: "btn btn-outline",
            text: "Tải bản sao dữ liệu",
            on: { click: () => openDsarModal("ACCESS_EXPORT") },
          }),
          el("button", {
            type: "button",
            className: "btn btn-outline",
            text: "Yêu cầu chỉnh sửa",
            on: { click: () => openDsarModal("RECTIFY") },
          }),
          el("button", {
            type: "button",
            className: "btn btn-outline",
            text: "Hạn chế xử lý dữ liệu",
            on: { click: () => openDsarModal("RESTRICT") },
          }),
          el("button", {
            type: "button",
            className: "btn btn-danger-outline",
            text: "Yêu cầu xóa dữ liệu cá nhân",
            on: { click: () => openDsarModal("DELETE_ERASE") },
          })
        ),
        renderNotice("neutral", humanizeText(data.legal_hold_notice_vi))
      )
    );

    /* Stored Profiles & Retention Summary */
    container.appendChild(
      el(
        "div",
        { className: "portal-grid-2 mb-6" },
        el(
          "div",
          { className: "panel" },
          el("h3", { className: "mb-3", text: "Thông tin cá nhân hiện đang lưu cho tài khoản" }),
          el("p", { className: "text-xs text-muted mb-3", text: `Email tài khoản: ${data.account_email}` }),
          profiles.length === 0
            ? el("p", { className: "text-sm text-muted", text: "Chưa có hồ sơ thông tin liên hệ nào được lưu." })
            : el(
                "div",
                { className: "flex", style: "flex-direction:column; gap:10px;" },
                ...profiles.map((p) =>
                  el(
                    "div",
                    { className: "panel-studio", style: "padding:12px 14px;" },
                    el("div", { className: "fw-700 text-sm text-night", text: humanizeText(p.venue_name || p.full_name || "Hồ sơ chủ quán") }),
                    el("div", {
                      className: "text-xs text-muted mt-1",
                      text: p.anonymized
                        ? "Thông tin định danh đã được ẩn danh hóa an toàn."
                        : `${p.full_name || "—"} · ${p.phone || "—"} · ${p.venue_address || "—"}`,
                    })
                  )
                )
              )
        ),
        el(
          "div",
          { className: "panel" },
          el("h3", { className: "mb-3", text: "Thời hạn lưu giữ theo quy định pháp luật" }),
          el(
            "ul",
            { className: "checklist-list" },
            el("li", { className: "checklist-item" }, icon("file", 15), el("span", { text: `Bản chụp giấy tờ pháp lý (ĐKKD, Giấy ủy quyền): lưu tối đa ${retention.c4_legal_docs_months || 12} tháng sau khi bàn giao.` })),
            el("li", { className: "checklist-item" }, icon("database", 15), el("span", { text: `Nhật ký an toàn hệ thống: lưu tối thiểu ${retention.worm_audit_min_months || 24} tháng theo Nghị định 53/2022.` })),
            el("li", { className: "checklist-item" }, icon("receipt", 15), el("span", { text: `Chứng từ kế toán phí dịch vụ: lưu ${retention.accounting_invoice_years_min || 5}–${retention.accounting_invoice_years_max || 10} năm theo Luật Kế toán.` })),
            el("li", { className: "checklist-item" }, icon("shieldCheck", 15), el("span", { text: `Thời hạn phản hồi yêu cầu quyền dữ liệu: trong vòng ${retention.dsar_sla_hours || 72} giờ.` }))
          )
        )
      )
    );

    /* Submitted DSAR Requests Table */
    container.appendChild(
      el(
        "div",
        { className: "panel mb-6" },
        el("h3", { className: "mb-3", text: "Yêu cầu quyền dữ liệu đã gửi" }),
        dsars.length === 0
          ? el("p", { className: "text-sm text-muted", text: "Bạn chưa gửi yêu cầu trích xuất, chỉnh sửa hay xóa dữ liệu nào." })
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
                    el("th", { text: "Ngày gửi" }),
                    el("th", { text: "Hạn phản hồi (72h)" }),
                    el("th", { text: "Ghi chú xử lý" })
                  )
                ),
                el(
                  "tbody",
                  {},
                  ...dsars.map((d) =>
                    el(
                      "tr",
                      {},
                      el("td", { className: "fw-600 text-night", text: labelOf(DSAR_TYPE_LABELS, d.request_type) }),
                      el("td", {}, el("span", { className: d.status === "COMPLETED" ? "badge badge-ok" : "badge badge-info", text: labelOf(DSAR_STATUS_LABELS, d.status) })),
                      el("td", { className: "mono text-xs", text: formatDateVi(d.created_at) }),
                      el("td", { className: "mono text-xs", text: formatDateTimeVi(d.due_at) }),
                      el("td", { className: "text-sm", text: humanizeText(d.resolution_note || d.reason_text || "—") })
                    )
                  )
                )
              )
            )
      )
    );

    /* Consent Audit History (Append-Only) */
    container.appendChild(
      el(
        "div",
        { className: "panel" },
        el("h3", { className: "mb-3", text: "Lịch sử xác nhận đồng ý (lưu nối tiếp, không ghi đè)" }),
        history.length === 0
          ? el("p", { className: "text-sm text-muted", text: "Chưa có bản ghi lịch sử đồng ý." })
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
                    el("th", { text: "Mục đích xử lý" }),
                    el("th", { text: "Trạng thái" }),
                    el("th", { text: "Phiên bản chính sách" }),
                    el("th", { text: "Thời điểm ghi nhận" })
                  )
                ),
                el(
                  "tbody",
                  {},
                  ...history.map((h) =>
                    el(
                      "tr",
                      {},
                      el("td", { className: "fw-600 text-night", text: labelOf(CONSENT_PURPOSE_LABELS, h.purpose_code) }),
                      el("td", {}, el("span", { className: h.action === "GRANTED" ? "badge badge-ok" : "badge badge-warn", text: labelOf(CONSENT_ACTION_LABELS, h.action) })),
                      el("td", { className: "mono text-xs", text: h.policy_version }),
                      el("td", { className: "mono text-xs", text: formatDateTimeVi(h.recorded_at) })
                    )
                  )
                )
              )
            )
      )
    );
  }

  await loadOverview();
}
