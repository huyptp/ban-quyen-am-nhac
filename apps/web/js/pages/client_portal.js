/**
 * Module M4 — Client Owner Portal (/khach-hang, /khach-hang/ho-so, /khach-hang/ho-so/:caseUuid)
 * 100% Aligned with Mockup 04:
 * - Strict ownership (404 anti-IDOR enforced by backend)
 * - 5-step flat progress grid + public timeline (zero internal_note leaked)
 * - C4 Encrypted Document Upload & 5-minute Signed URL Download
 * - Power of Attorney BLDS 2015 scope disclaimer + Unilateral Revocation (Art. 569)
 * - Acoustic Setlist management
 * - Strictly separated Service Fee Invoice disclaimer + Simulated VietQR + 3-tier Refund Request
 * - Embedded Zero-PII Quick Lookup + Privacy Center summary
 */

import { clear, el, icon } from "../dom.js";
import {
  CASE_STATUS_LABELS,
  CHECKLIST_STATUS_LABELS,
  DOC_TYPE_LABELS,
  INVOICE_STATUS_LABELS,
  NATURAL_DISCLAIMERS,
  PACKAGE_LABELS,
  POA_STATUS_LABELS,
  REFUND_TIER_LABELS,
  badgeClassForInvoice,
  badgeClassForPoa,
  formatDateTimeVi,
  formatDateVi,
  formatDuration,
  formatFileSize,
  formatVnd,
  getRefundHintForStep,
  humanizeText,
  labelOf,
} from "../labels.js";
import { api } from "../api.js";
import { getState, isInternalRole } from "../state.js";
import { getRouteGeneration, isRouteActive, navigate } from "../router.js";
import {
  closeDialog,
  copyText,
  mountPublicPage,
  openDialog,
  openZaloModal,
  renderFiveStepGrid,
  renderNotice,
  showToast,
} from "../components/layout.js";
import { createQuickLookupCard } from "./quick_lookup.js";

export function renderClientSubnav(activeTab) {
  return el(
    "div",
    { className: "portal-subnav no-print" },
    el(
      "div",
      { className: "container portal-subnav-inner" },
      el(
        "nav",
        { className: "portal-tabs", "aria-label": "Mục trong Cổng Chủ quán" },
        el("a", {
          href: "/khach-hang/ho-so",
          className: `portal-tab ${activeTab === "cases" ? "is-active" : ""}`.trim(),
          text: "Tiến độ 5 bước & Hồ sơ",
        }),
        el("a", {
          href: "/khach-hang/quyen-du-lieu",
          className: `portal-tab ${activeTab === "privacy" ? "is-active" : ""}`.trim(),
          text: "Quyền dữ liệu cá nhân",
        }),
        el("a", {
          href: "/tra-cuu-ho-so",
          className: "portal-tab",
          text: "Tra cứu nhanh không đăng nhập",
        })
      ),
      el(
        "span",
        { className: "flex items-center gap-2 text-xs text-muted" },
        icon("lock", 13),
        el("span", { text: "Chỉ riêng tài khoản chủ quán này mới xem được hồ sơ" })
      )
    )
  );
}

export async function renderClientPortalPage({ params, generation }) {
  const gen = generation ?? getRouteGeneration();
  const { user, bootstrap } = getState();
  if (!user) {
    navigate("/khach-hang/dang-nhap", { replace: true });
    return;
  }
  if (isInternalRole(user.role)) {
    navigate("/quan-tri", { replace: true });
    return;
  }

  const host = el("div", { className: "portal-workspace" });
  const container = el("div", { className: "container" });
  container.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải hồ sơ của quán..." }));
  host.appendChild(container);

  const page = el("div", {}, renderClientSubnav("cases"), host);
  mountPublicPage("/khach-hang/ho-so", page, "Cổng Chủ quán");

  let casesPayload;
  try {
    casesPayload = await api.get("/api/v1/client/cases");
    if (!isRouteActive(gen)) return;
  } catch (err) {
    if (!isRouteActive(gen)) return;
    clear(container);
    container.appendChild(renderNotice("err", err.message || "Không thể tải danh sách hồ sơ của bạn."));
    return;
  }

  const cases = casesPayload.cases || [];
  const leads = casesPayload.screening_leads || [];

  if (cases.length === 0) {
    clear(container);
    container.appendChild(
      el(
        "div",
        { className: "panel" },
        el("h1", { style: "font-size:24px;", text: "Chưa có hồ sơ dịch vụ đang xử lý" }),
        el("p", {
          className: "text-sm text-muted mt-2 mb-4",
          text:
            leads.length > 0
              ? "Yêu cầu sàng lọc ban đầu của bạn đã được ghi nhận. Sau khi chuyên viên trao đổi và xác nhận gói hỗ trợ, hồ sơ 5 bước sẽ hiển thị đầy đủ tại đây."
              : "Bạn hãy bắt đầu bằng bước Sàng lọc nhu cầu dùng nhạc miễn phí để nhận mã hồ sơ và danh sách giấy tờ phù hợp.",
        }),
        leads.length > 0
          ? el(
              "div",
              { className: "mb-4" },
              el("h3", { className: "mb-2", text: "Yêu cầu sàng lọc đã gửi" }),
              ...leads.map((ld) =>
                el(
                  "div",
                  { className: "privacy-row mb-2" },
                  el(
                    "div",
                    {},
                    el("div", { className: "mono fw-700 text-night", text: ld.case_code }),
                    el("div", {
                      className: "text-xs text-muted",
                      text: `${labelOf(PACKAGE_LABELS, ld.recommended_package_code)} · Gửi ngày ${formatDateVi(ld.created_at)}`,
                    })
                  ),
                  el("span", { className: "badge badge-info", text: "Chờ trao đổi xác nhận" })
                )
              )
            )
          : null,
        el(
          "div",
          { className: "flex flex-wrap gap-2" },
          el("a", { href: "/sang-loc", className: "btn btn-primary", text: "Gửi sàng lọc miễn phí" }),
          el("a", { href: "/du-toan-chi-phi", className: "btn btn-outline", text: "Ước tính chi phí tham khảo" }),
          el("a", { href: "/khach-hang/quyen-du-lieu", className: "btn btn-outline", text: "Quản lý quyền dữ liệu cá nhân" })
        )
      )
    );
    return;
  }

  const selectedCaseId = params?.caseUuid && cases.some((c) => c.id === params.caseUuid)
    ? params.caseUuid
    : cases[0].id;

  await renderSelectedCase(container, cases, leads, selectedCaseId, bootstrap, gen);
}

async function renderSelectedCase(container, cases, leads, caseId, bootstrap, gen) {
  if (!isRouteActive(gen)) return;
  clear(container);
  container.appendChild(el("p", { className: "text-sm text-muted", text: "Đang mở chi tiết hồ sơ..." }));

  let detail;
  try {
    detail = await api.get(`/api/v1/client/cases/${encodeURIComponent(caseId)}`);
    if (!isRouteActive(gen)) return;
  } catch (err) {
    if (!isRouteActive(gen)) return;
    clear(container);
    container.appendChild(renderNotice("err", err.message || "Không tìm thấy hồ sơ yêu cầu."));
    return;
  }

  const c = detail.case;
  const prof = detail.venue_contact_profile || {};
  const docs = detail.documents || [];
  const poas = detail.power_of_attorneys || [];
  const setlist = detail.acoustic_setlist || [];
  const invoices = detail.service_fee_invoices || [];
  const estimates = detail.reference_royalty_estimates || [];
  const checklists = detail.checklists || [];
  const events = detail.step_events || [];
  const reminders = detail.renewal_reminders || [];

  const reloadCase = () => renderSelectedCase(container, cases, leads, caseId, bootstrap, gen);

  /* --- Modal: Upload C4 Document / POA / Receipt --- */
  function openUploadModal(defaultDocType = "BUSINESS_LICENSE") {
    const errBox = el("div", { className: "mb-3" });
    const docTypeSelect = el(
      "select",
      { id: "up-doc-type", className: "form-select" },
      ...Object.entries(DOC_TYPE_LABELS).map(([code, label]) =>
        el("option", { value: code, text: label, selected: code === defaultDocType })
      )
    );
    const fileInput = el("input", {
      id: "up-file",
      type: "file",
      className: "form-input",
      accept: ".pdf,.jpg,.jpeg,.png,.docx,.csv",
      required: true,
    });
    const scopeInput = el("textarea", {
      id: "up-scope",
      className: "form-textarea",
      placeholder: "Ví dụ: Đại diện nộp hồ sơ nhạc nền tại VCPMC và RIAV — không ký thay hợp đồng, không nộp hộ tiền bản quyền.",
    });
    const validFromInput = el("input", { id: "up-from", type: "date", className: "form-input" });
    const validUntilInput = el("input", { id: "up-until", type: "date", className: "form-input" });
    const poaConfirmCb = el("input", { id: "up-poa-ok", type: "checkbox", checked: false });

    const poaExtra = el(
      "div",
      { className: "flex", style: "flex-direction:column; gap:12px;" },
      el(
        "div",
        { className: "form-group" },
        el("label", { for: "up-scope", className: "form-label", text: "Tóm tắt phạm vi ủy quyền" }),
        scopeInput
      ),
      el(
        "div",
        { className: "form-grid-2" },
        el("div", { className: "form-group" }, el("label", { for: "up-from", className: "form-label", text: "Ngày bắt đầu hiệu lực" }), validFromInput),
        el("div", { className: "form-group" }, el("label", { for: "up-until", className: "form-label", text: "Ngày hết hạn ủy quyền" }), validUntilInput)
      ),
      renderNotice("warn", NATURAL_DISCLAIMERS.POA, "Phạm vi ủy quyền:"),
      el(
        "label",
        { className: "consent-check-label", for: "up-poa-ok" },
        poaConfirmCb,
        el("span", {
          text: "Tôi xác nhận đã đọc rõ phạm vi, thời hạn ủy quyền và biết quyền đơn phương thu hồi theo Bộ luật Dân sự 2015.",
        })
      )
    );

    function syncPoaFields() {
      poaExtra.style.display = docTypeSelect.value === "POWER_OF_ATTORNEY" ? "flex" : "none";
    }
    docTypeSelect.addEventListener("change", syncPoaFields);
    syncPoaFields();

    const uploadBtn = el("button", { type: "button", className: "btn btn-primary", text: "Tải lên kho mã hóa" });

    uploadBtn.addEventListener("click", async () => {
      clear(errBox);
      const selectedFile = fileInput.files && fileInput.files[0];
      if (!selectedFile) {
        errBox.appendChild(renderNotice("err", "Vui lòng chọn tệp tài liệu trước khi tải lên."));
        return;
      }
      if (selectedFile.size > 10 * 1024 * 1024) {
        errBox.appendChild(renderNotice("err", "Tệp vượt quá giới hạn tối đa 10 MB."));
        return;
      }
      if (docTypeSelect.value === "POWER_OF_ATTORNEY" && !poaConfirmCb.checked) {
        errBox.appendChild(renderNotice("err", "Vui lòng đánh dấu xác nhận phạm vi ủy quyền trước khi tải lên Giấy ủy quyền."));
        return;
      }

      const fd = new FormData();
      fd.append("file", selectedFile);
      fd.append("doc_type", docTypeSelect.value);
      if (docTypeSelect.value === "POWER_OF_ATTORNEY") {
        fd.append("poa_disclaimer_accepted", "true");
        if (scopeInput.value.trim()) fd.append("scope_summary", scopeInput.value.trim());
        if (validFromInput.value) fd.append("valid_from", validFromInput.value);
        if (validUntilInput.value) fd.append("valid_until", validUntilInput.value);
      }

      uploadBtn.disabled = true;
      uploadBtn.textContent = "Đang mã hóa & tải lên...";
      try {
        await api.upload(`/api/v1/client/cases/${encodeURIComponent(c.id)}/documents`, fd);
        closeDialog();
        showToast("Đã mã hóa và lưu tài liệu an toàn vào kho riêng tư.", "ok");
        await reloadCase();
      } catch (err) {
        errBox.appendChild(renderNotice("err", err.message || "Không thể tải lên tệp tài liệu."));
      } finally {
        uploadBtn.disabled = false;
        uploadBtn.textContent = "Tải lên kho mã hóa";
      }
    });

    openDialog({
      title: "Tải giấy tờ lên kho lưu trữ mã hóa",
      bodyNode: el(
        "div",
        { className: "flex", style: "flex-direction:column; gap:14px;" },
        errBox,
        el(
          "div",
          { className: "form-group" },
          el("label", { for: "up-doc-type", className: "form-label", text: "Loại giấy tờ" }),
          docTypeSelect
        ),
        el(
          "div",
          { className: "form-group" },
          el("label", { for: "up-file", className: "form-label", text: "Chọn tệp (PDF, JPG, PNG, DOCX, CSV — tối đa 10 MB)" }),
          fileInput
        ),
        poaExtra
      ),
      footerNodes: [
        el("button", { type: "button", className: "btn btn-outline", text: "Hủy", on: { click: closeDialog } }),
        uploadBtn,
      ],
    });
  }

  /* --- Download Document via 5-minute Signed URL --- */
  async function handleDownloadDoc(docId) {
    try {
      const resp = await api.get(`/api/v1/client/documents/${encodeURIComponent(docId)}/download-url`);
      showToast("Đã cấp đường dẫn tải tạm hiệu lực trong 5 phút.", "ok");
      window.open(resp.download_url, "_blank", "noopener,noreferrer");
    } catch (err) {
      showToast(err.message || "Không thể tạo liên kết tải tài liệu.", "err");
    }
  }

  /* --- Revoke POA Modal (Art. 569 BLDS 2015) --- */
  function openRevokePoaModal() {
    const confirmBtn = el("button", {
      type: "button",
      className: "btn btn-danger",
      text: "Xác nhận thu hồi ủy quyền ngay",
    });
    confirmBtn.addEventListener("click", async () => {
      confirmBtn.disabled = true;
      confirmBtn.textContent = "Đang thu hồi...";
      try {
        await api.post(`/api/v1/client/cases/${encodeURIComponent(c.id)}/poa/revoke`);
        closeDialog();
        showToast("Đã thu hồi Giấy ủy quyền. Chế độ đại diện nộp thay đã tự động khóa ngay lập tức.", "ok");
        await reloadCase();
      } catch (err) {
        showToast(err.message || "Không thể thu hồi Giấy ủy quyền.", "err");
        confirmBtn.disabled = false;
        confirmBtn.textContent = "Xác nhận thu hồi ủy quyền ngay";
      }
    });

    openDialog({
      title: "Thu hồi Giấy ủy quyền (Điều 569 Bộ luật Dân sự 2015)",
      bodyNode: el(
        "div",
        { className: "flex", style: "flex-direction:column; gap:12px;" },
        renderNotice(
          "err",
          "Ngay khi bạn xác nhận, Giấy ủy quyền của hồ sơ này sẽ chuyển sang trạng thái đã thu hồi và TuneRight sẽ dừng toàn bộ quyền đại diện nộp hồ sơ thay bạn.",
          "Hiệu lực tức thì:"
        ),
        el("p", {
          className: "text-sm text-muted",
          text: "Bạn vẫn có thể tiếp tục theo dõi hồ sơ theo phương án tự nộp có hướng dẫn hoặc tải lên Giấy ủy quyền mới nếu có nhu cầu sau này.",
        })
      ),
      footerNodes: [
        el("button", { type: "button", className: "btn btn-outline", text: "Giữ nguyên", on: { click: closeDialog } }),
        confirmBtn,
      ],
    });
  }

  /* --- Add Acoustic Setlist Song Modal --- */
  function openSetlistModal() {
    const errBox = el("div");
    const songInput = el("input", { className: "form-input", placeholder: "Tên tác phẩm / bài hát", required: true });
    const authorInput = el("input", { className: "form-input", placeholder: "Tên nhạc sĩ / tác giả", required: true });
    const durInput = el("input", { type: "number", className: "form-input mono", placeholder: "240", min: "10", max: "7200" });
    const dateInput = el("input", { type: "date", className: "form-input" });

    const saveBtn = el("button", { type: "button", className: "btn btn-primary", text: "Lưu bài hát vào danh sách" });
    saveBtn.addEventListener("click", async () => {
      clear(errBox);
      if (!songInput.value.trim() || !authorInput.value.trim()) {
        errBox.appendChild(renderNotice("err", "Vui lòng nhập đầy đủ tên bài hát và tên tác giả."));
        return;
      }
      saveBtn.disabled = true;
      try {
        await api.post(`/api/v1/client/cases/${encodeURIComponent(c.id)}/setlist`, {
          song_title: songInput.value.trim(),
          composer_author: authorInput.value.trim(),
          duration_seconds: durInput.value ? Number(durInput.value) : null,
          performance_date: dateInput.value || null,
        });
        closeDialog();
        showToast("Đã thêm bài hát vào danh sách đêm nhạc Acoustic.", "ok");
        await reloadCase();
      } catch (err) {
        errBox.appendChild(renderNotice("err", err.message || "Không thể thêm bài hát."));
      } finally {
        saveBtn.disabled = false;
      }
    });

    openDialog({
      title: "Thêm bài hát vào danh sách đêm nhạc Acoustic",
      bodyNode: el(
        "div",
        { className: "flex", style: "flex-direction:column; gap:12px;" },
        errBox,
        el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Tên bài hát *" }), songInput),
        el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Nhạc sĩ / Tác giả *" }), authorInput),
        el(
          "div",
          { className: "form-grid-2" },
          el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Thời lượng (giây)" }), durInput),
          el("div", { className: "form-group" }, el("label", { className: "form-label", text: "Ngày dự kiến diễn" }), dateInput)
        )
      ),
      footerNodes: [
        el("button", { type: "button", className: "btn btn-outline", text: "Đóng", on: { click: closeDialog } }),
        saveBtn,
      ],
    });
  }

  /* --- Simulated VietQR Payment Modal --- */
  async function openVietQrModal(inv) {
    let bankInfo = null;
    try {
      const invResp = await api.get(`/api/v1/client/cases/${encodeURIComponent(c.id)}/invoices`);
      const match = (invResp.invoices || []).find((x) => x.id === inv.id);
      bankInfo = match ? match.bank_transfer_instructions : null;
    } catch {
      bankInfo = null;
    }

    const payBtn = el("button", {
      type: "button",
      className: "btn btn-primary",
      text: "Xác nhận giao dịch VietQR thử nghiệm",
    });
    payBtn.addEventListener("click", async () => {
      payBtn.disabled = true;
      payBtn.textContent = "Đang xử lý giao dịch thử nghiệm...";
      try {
        await api.post(`/api/v1/client/invoices/${encodeURIComponent(inv.id)}/pay-simulate`, {
          provider: "vietqr",
        });
        closeDialog();
        showToast("Đã ghi nhận thanh toán phí dịch vụ thử nghiệm thành công!", "ok");
        await reloadCase();
      } catch (err) {
        showToast(err.message || "Không thể xử lý thanh toán thử nghiệm.", "err");
        payBtn.disabled = false;
        payBtn.textContent = "Xác nhận giao dịch VietQR thử nghiệm";
      }
    });

    const transferMemo = bankInfo?.transfer_memo || `TR PHI DICH VU ${inv.invoice_code}`;
    const transferAmount = bankInfo?.amount_vnd ?? inv.amount_vnd;
    const bankAccountDisplay = bankInfo?.bank_account_placeholder
      ? humanizeText(bankInfo.bank_account_placeholder)
      : "Thông tin tài khoản ngân hàng thương mại sẽ hiển thị đầy đủ khi mở vận hành chính thức.";

    openDialog({
      title: `Thanh toán phí dịch vụ — ${inv.invoice_code}`,
      bodyNode: el(
        "div",
        { className: "flex", style: "flex-direction:column; gap:14px;" },
        renderNotice("warn", NATURAL_DISCLAIMERS.INVOICE, "Tách bạch chi phí:"),
        el(
          "div",
          { className: "panel-studio flex", style: "flex-direction:column; gap:8px;" },
          el(
            "div",
            { className: "flex justify-between" },
            el("span", { className: "text-sm text-muted", text: "Số tiền phí dịch vụ TuneRight" }),
            el("strong", { className: "mono text-night", text: formatVnd(transferAmount) })
          ),
          el(
            "div",
            { className: "flex justify-between items-center gap-2 flex-wrap" },
            el("span", { className: "text-sm text-muted", text: "Nội dung chuyển khoản" }),
            el(
              "div",
              { className: "flex items-center gap-2" },
              el("strong", { className: "mono text-cobalt", text: transferMemo }),
              el(
                "button",
                {
                  type: "button",
                  className: "btn btn-sm btn-outline",
                  on: {
                    click: async () => {
                      await copyText(transferMemo);
                      showToast("Đã chép nội dung chuyển khoản.", "ok");
                    },
                  },
                },
                icon("copy", 13),
                el("span", { text: "Chép" })
              )
            )
          ),
          el(
            "div",
            { className: "text-xs text-muted mt-1" },
            document.createTextNode(`Tài khoản tiếp nhận: ${bankAccountDisplay}`)
          )
        ),
        el("p", {
          className: "text-xs text-muted",
          text:
            bootstrap?.payment_adapter_mode === "simulated"
              ? "Phiên bản chạy thử: Nút bên dưới chạy mô phỏng luồng xác nhận thanh toán qua chữ ký webhook an toàn, hoàn toàn không trừ tiền thật."
              : "Sau khi chuyển khoản đúng nội dung trên, bạn có thể tải ảnh biên lai để Kế toán đối soát nhanh.",
        })
      ),
      footerNodes: [
        el("button", { type: "button", className: "btn btn-outline", text: "Đóng", on: { click: closeDialog } }),
        bootstrap?.payment_adapter_mode === "simulated" ? payBtn : null,
      ].filter(Boolean),
    });
  }

  /* --- Refund Request Modal (3-tier policy: 100% / 50% / 0%) --- */
  function openRefundModal(inv) {
    const errBox = el("div");
    const reasonInput = el("textarea", {
      className: "form-textarea",
      placeholder: "Nêu ngắn gọn lý do bạn muốn hủy dịch vụ và đề nghị hoàn phí...",
      required: true,
    });
    const sendBtn = el("button", { type: "button", className: "btn btn-danger", text: "Gửi yêu cầu hoàn phí" });
    sendBtn.addEventListener("click", async () => {
      clear(errBox);
      if (reasonInput.value.trim().length < 5) {
        errBox.appendChild(renderNotice("err", "Vui lòng nhập lý do hoàn phí ít nhất 5 ký tự."));
        return;
      }
      sendBtn.disabled = true;
      try {
        const resp = await api.post(`/api/v1/client/invoices/${encodeURIComponent(inv.id)}/refund-request`, {
          reason: reasonInput.value.trim(),
        });
        closeDialog();
        showToast(
          `Đã tiếp nhận yêu cầu hoàn phí (${labelOf(REFUND_TIER_LABELS, resp.refund_policy_tier)} — dự kiến ${formatVnd(resp.suggested_refund_amount_vnd)}).`,
          "ok"
        );
        await reloadCase();
      } catch (err) {
        errBox.appendChild(renderNotice("err", err.message || "Không thể gửi yêu cầu hoàn phí."));
        sendBtn.disabled = false;
      }
    });

    openDialog({
      title: `Yêu cầu hoàn phí dịch vụ — ${inv.invoice_code}`,
      bodyNode: el(
        "div",
        { className: "flex", style: "flex-direction:column; gap:12px;" },
        errBox,
        renderNotice(
          "info",
          `Hồ sơ hiện ở Bước ${c.step_number}/5 — Mốc áp dụng: ${getRefundHintForStep(c.step_number)}. (Hủy trước bước 3 hoàn 100% · Bước 3–4 hoàn 50% hoặc đối trừ · Sau bước 5 không hoàn phí.)`
        ),
        el(
          "div",
          { className: "form-group" },
          el("label", { className: "form-label", text: "Lý do yêu cầu hủy & hoàn phí *" }),
          reasonInput
        )
      ),
      footerNodes: [
        el("button", { type: "button", className: "btn btn-outline", text: "Đóng", on: { click: closeDialog } }),
        sendBtn,
      ],
    });
  }

  /* ========================================================================
   * RENDER MAIN CLIENT PORTAL PAGE (100% Mockup 04)
   * ======================================================================== */
  clear(container);

  // Print header
  container.appendChild(
    el(
      "div",
      { className: "print-only-header" },
      el(
        "div",
        { className: "flex items-center gap-3" },
        el("img", { src: "/assets/images/tuneright-logo.jpg", alt: "TuneRight", width: "36", height: "36" }),
        el(
          "div",
          {},
          el("div", { className: "fw-700", text: `TuneRight Việt Nam — Tóm tắt Tiến độ & Phiếu phí Hồ sơ ${c.case_code}` }),
          el("div", { className: "text-xs", text: `${prof.venue_name || "Cơ sở kinh doanh"} · In ngày ${formatDateVi(new Date().toISOString())}` })
        )
      )
    )
  );

  // Case Switcher (if multiple cases)
  if (cases.length > 1) {
    container.appendChild(
      el(
        "div",
        { className: "flex flex-wrap gap-2 mb-4 no-print" },
        ...cases.map((item) =>
          el("a", {
            href: `/khach-hang/ho-so/${item.id}`,
            className: `btn btn-sm ${item.id === c.id ? "btn-night" : "btn-outline"}`,
            text: `${item.case_code} · ${labelOf(PACKAGE_LABELS, item.package_code)}`,
          })
        )
      )
    );
  }

  // Case Header Row
  const venueDisplay = prof.venue_name || labelOf(PACKAGE_LABELS, c.package_code);
  container.appendChild(
    el(
      "div",
      { className: "flex items-start justify-between gap-4 flex-wrap mb-5" },
      el(
        "div",
        {},
        el(
          "div",
          { className: "flex items-center gap-3 flex-wrap" },
          el("h1", { style: "font-size:28px;", text: `Hồ sơ ${c.case_code} — ${venueDisplay}` }),
          el("span", { className: "badge badge-info", text: labelOf(PACKAGE_LABELS, c.package_code, c.package_name) })
        ),
        el("p", {
          className: "text-sm text-muted mt-2",
          text: `Cập nhật lúc ${formatDateTimeVi(c.updated_at)} · Mốc hoàn phí hiện tại: ${getRefundHintForStep(c.step_number)}`,
        })
      ),
      el(
        "div",
        { className: "flex flex-wrap gap-2 no-print" },
        el(
          "button",
          {
            type: "button",
            className: "btn btn-zalo",
            on: {
              click: () =>
                openZaloModal({
                  caseCode: c.case_code,
                  copyMessage: `Chào TuneRight, mình cần trao đổi với chuyên viên phụ trách hồ sơ ${c.case_code}.`,
                }),
            },
          },
          icon("chat", 15),
          el("span", { text: "Nhắn Zalo chuyên viên" })
        ),
        el(
          "button",
          { type: "button", className: "btn btn-outline", on: { click: () => window.print() } },
          icon("print", 15),
          el("span", { text: "In tiến độ" })
        )
      )
    )
  );

  // 5-Step Progress Grid
  const latestPoa = poas[0] || null;
  const stepNotes = {
    completedAll: c.current_status === "RENEWAL_TRACKING",
    3:
      c.step_number === 3 && latestPoa?.status === "POA_PENDING_REVIEW"
        ? "Chốt VCPMC & RIAV · Chờ duyệt ủy quyền"
        : undefined,
  };
  container.appendChild(renderFiveStepGrid(c.step_number, stepNotes));

  if (c.current_status !== `STEP_${c.step_number}_RECEIVED` && (c.current_status.startsWith("CANCELLED") || c.current_status === "ON_HOLD_MISSING_DOCS")) {
    const stNotice = renderNotice("warn", labelOf(CASE_STATUS_LABELS, c.current_status), "Trạng thái hiện tại:");
    stNotice.classList.add("mt-4");
    container.appendChild(stNotice);
  }

  /* 2-Column Main Workspace: Left = Documents & POA & Setlist | Right = Separated Service Fee Invoices */
  const leftCol = el("div", { className: "panel flex", style: "flex-direction:column; gap:16px;" });
  leftCol.appendChild(
    el(
      "div",
      { className: "flex items-start justify-between gap-3 flex-wrap" },
      el(
        "div",
        {},
        el("h2", { style: "font-size:19px;", text: "Giấy tờ hồ sơ & Giấy ủy quyền" }),
        el("p", {
          className: "text-xs text-muted mt-1",
          text: "Nhận tệp PDF, ảnh JPG/PNG, Word hoặc CSV tối đa 10 MB · Lưu mã hóa riêng tư",
        })
      ),
      el(
        "button",
        {
          type: "button",
          className: "btn btn-primary btn-sm no-print",
          on: { click: () => openUploadModal("BUSINESS_LICENSE") },
        },
        icon("upload", 14),
        el("span", { text: "Tải giấy tờ lên" })
      )
    )
  );

  const docListEl = el("div");
  // Render uploaded documents
  if (docs.length === 0) {
    docListEl.appendChild(
      el("p", {
        className: "text-sm text-muted",
        style: "padding:10px 0;",
        text: "Chưa có giấy tờ nào được tải lên. Bạn có thể bấm \"Tải giấy tờ lên\" để bổ sung ĐKKD hoặc Giấy ủy quyền.",
      })
    );
  } else {
    docs.forEach((doc) => {
      const linkedPoa = doc.doc_type === "POWER_OF_ATTORNEY" ? poas.find((p) => p.document_id === doc.id) : null;
      const canRevoke =
        linkedPoa &&
        (linkedPoa.status === "POA_APPROVED" ||
          linkedPoa.status === "POA_PENDING_REVIEW" ||
          linkedPoa.status === "POA_REVISION_REQUIRED");

      docListEl.appendChild(
        el(
          "div",
          { className: "doc-row" },
          el(
            "div",
            {},
            el(
              "div",
              { className: "flex items-center gap-2 flex-wrap" },
              icon(doc.doc_type === "POWER_OF_ATTORNEY" ? "shieldCheck" : "file", 16),
              el("strong", { className: "text-night text-sm", text: labelOf(DOC_TYPE_LABELS, doc.doc_type) }),
              linkedPoa
                ? el("span", { className: badgeClassForPoa(linkedPoa.status), text: labelOf(POA_STATUS_LABELS, linkedPoa.status) })
                : el("span", { className: "badge badge-ok", text: "Đã mã hóa" })
            ),
            el("div", {
              className: "text-xs text-muted mt-1",
              text: `${doc.original_filename} · ${formatFileSize(doc.size_bytes)} · Đường dẫn tải xuống có hiệu lực trong 5 phút · Lưu tối đa 12 tháng sau bàn giao`,
            }),
            linkedPoa?.scope_summary
              ? el("div", { className: "text-xs text-muted mt-1", text: humanizeText(linkedPoa.scope_summary) })
              : null
          ),
          el(
            "div",
            { className: "flex flex-wrap gap-2 no-print", style: "flex-shrink:0;" },
            el(
              "button",
              {
                type: "button",
                className: "btn btn-sm btn-outline",
                on: { click: () => handleDownloadDoc(doc.id) },
              },
              icon("download", 14),
              el("span", { text: "Tải về" })
            ),
            canRevoke
              ? el("button", {
                  type: "button",
                  className: "btn btn-sm btn-danger-outline",
                  text: "Thu hồi ủy quyền",
                  on: { click: openRevokePoaModal },
                })
              : null
          )
        )
      );
    });
  }

  // Acoustic Setlist Row & Table
  docListEl.appendChild(
    el(
      "div",
      { className: "doc-row" },
      el(
        "div",
        {},
        el(
          "div",
          { className: "flex items-center gap-2 flex-wrap" },
          icon("music", 16),
          el("strong", { className: "text-night text-sm", text: `Danh sách ${setlist.length} bài hát đêm nhạc Acoustic` }),
          el("span", { className: setlist.length > 0 ? "badge badge-info" : "badge badge-neutral", text: setlist.length > 0 ? "Đã lưu" : "Chưa thêm" })
        ),
        el("div", {
          className: "text-xs text-muted mt-1",
          text: "Kê khai tên tác phẩm, nhạc sĩ, thời lượng và ngày diễn dự kiến để hỗ trợ hồ sơ biểu diễn trực tiếp.",
        })
      ),
      el(
        "button",
        {
          type: "button",
          className: "btn btn-sm btn-outline no-print",
          text: "Thêm bài hát",
          on: { click: openSetlistModal },
        }
      )
    )
  );
  leftCol.appendChild(docListEl);

  if (setlist.length > 0) {
    leftCol.appendChild(
      el(
        "div",
        { className: "table-wrap", style: "border:1px solid var(--line); border-radius:4px;" },
        el(
          "table",
          { className: "tr-table" },
          el(
            "thead",
            {},
            el(
              "tr",
              {},
              el("th", { text: "Tên bài hát" }),
              el("th", { text: "Tác giả" }),
              el("th", { text: "Thời lượng" }),
              el("th", { text: "Ngày diễn" })
            )
          ),
          el(
            "tbody",
            {},
            ...setlist.map((s) =>
              el(
                "tr",
                {},
                el("td", { className: "fw-600 text-night", text: s.song_title }),
                el("td", { text: s.composer_author }),
                el("td", { className: "mono", text: formatDuration(s.duration_seconds) }),
                el("td", { className: "mono", text: formatDateVi(s.performance_date) })
              )
            )
          )
        )
      )
    );
  }

  // Checklist summary
  if (checklists.length > 0) {
    leftCol.appendChild(
      el(
        "div",
        { className: "panel-studio", style: "padding:14px 16px;" },
        el("div", { className: "fw-700 text-sm text-night mb-2", text: "Danh mục giấy tờ theo dõi" }),
        el(
          "div",
          { className: "flex", style: "flex-direction:column; gap:8px;" },
          ...checklists.map((ch) =>
            el(
              "div",
              { className: "flex items-center justify-between gap-2 text-sm" },
              el("span", { text: humanizeText(ch.title_vi) }),
              el("span", {
                className: ch.status === "VERIFIED" ? "badge badge-ok" : ch.status === "UPLOADED" ? "badge badge-info" : "badge badge-neutral",
                text: labelOf(CHECKLIST_STATUS_LABELS, ch.status),
              })
            )
          )
        )
      )
    );
  }

  // Locked POA Disclaimer (Natural Vietnamese)
  leftCol.appendChild(renderNotice("neutral", NATURAL_DISCLAIMERS.POA, "Phạm vi ủy quyền rõ ràng:"));

  /* Right Column: Service Fee Invoice (Strictly Separated from Royalty!) */
  const rightCol = el("div", { className: "flex", style: "flex-direction:column; gap:16px;" });

  if (invoices.length === 0) {
    rightCol.appendChild(
      el(
        "div",
        { className: "panel" },
        el("h2", { style: "font-size:19px;", text: "Phiếu phí dịch vụ TuneRight" }),
        el("p", {
          className: "text-sm text-muted mt-2 mb-4",
          text: "Hồ sơ này chưa phát sinh phiếu phí dịch vụ. Sau khi chốt gói hỗ trợ, phiếu phí sẽ xuất hiện tại đây.",
        }),
        renderNotice("warn", NATURAL_DISCLAIMERS.INVOICE)
      )
    );
  } else {
    invoices.forEach((inv) => {
      const canPay = inv.status === "UNPAID" || inv.status === "PENDING_VERIFICATION";
      const canRefund = inv.status === "PAID" && c.step_number < 5;
      rightCol.appendChild(
        el(
          "div",
          { className: "panel flex", style: "flex-direction:column; gap:14px;" },
          el(
            "div",
            { className: "flex items-start justify-between gap-2" },
            el(
              "div",
              {},
              el("div", { className: "mono text-xs text-muted", text: `PHIẾU SỐ ${inv.invoice_code}` }),
              el("h2", { style: "font-size:19px; margin-top:2px;", text: "Phiếu phí dịch vụ TuneRight" })
            ),
            el("span", { className: badgeClassForInvoice(inv.status), text: labelOf(INVOICE_STATUS_LABELS, inv.status) })
          ),
          el(
            "div",
            { className: "invoice-amount-box" },
            el(
              "div",
              {},
              el("div", { className: "fw-700 text-night text-sm", text: labelOf(PACKAGE_LABELS, inv.package_code) }),
              el("div", {
                className: "text-xs text-muted mt-1",
                text: inv.paid_at ? `Đã xác nhận ngày ${formatDateVi(inv.paid_at)}` : "Thuế GTGT hiển thị rõ khi mở bản chính thức",
              })
            ),
            el("div", { className: "invoice-big-amount tabular", text: formatVnd(inv.amount_vnd) })
          ),
          renderNotice("warn", NATURAL_DISCLAIMERS.INVOICE),
          canPay
            ? el(
                "div",
                { className: "invoice-action-grid no-print" },
                el(
                  "button",
                  {
                    type: "button",
                    className: "btn btn-primary",
                    on: { click: () => openVietQrModal(inv) },
                  },
                  icon("qr", 15),
                  el("span", { text: "Quét VietQR thử nghiệm" })
                ),
                el(
                  "button",
                  {
                    type: "button",
                    className: "btn btn-outline",
                    on: { click: () => openUploadModal("PAYMENT_RECEIPT") },
                  },
                  icon("upload", 15),
                  el("span", { text: "Tải ảnh biên lai" })
                )
              )
            : null,
          el(
            "div",
            { className: "flex items-center justify-between gap-3 flex-wrap", style: "padding-top:10px; border-top:1px solid var(--line);" },
            el("span", {
              className: "text-xs text-muted",
              text: "Hủy trước bước 3 hoàn 100% · Bước 3–4 hoàn 50% hoặc đối trừ · Sau bước 5 không hoàn phí.",
            }),
            canRefund
              ? el("button", {
                  type: "button",
                  className: "btn btn-sm btn-danger-outline no-print",
                  text: "Yêu cầu hoàn phí",
                  on: { click: () => openRefundModal(inv) },
                })
              : inv.status === "PAID"
              ? el("button", {
                  type: "button",
                  className: "btn btn-sm btn-outline no-print",
                  text: "In biên nhận",
                  on: { click: () => window.print() },
                })
              : null
          )
        )
      );
    });
  }

  // Strictly separated Reference Royalty snapshot (if present)
  if (estimates.length > 0) {
    const est = estimates[0];
    rightCol.appendChild(
      el(
        "div",
        { className: "panel-dark", style: "padding:18px 20px;" },
        el("div", { className: "text-xs", style: "color:#7DD3FC; font-family:var(--font-mono);", text: "KHOẢN RIÊNG · DỰ KIẾN TIỀN BẢN QUYỀN" }),
        el("div", { className: "fw-700 mt-1", style: "color:#FFFFFF; font-size:20px; font-family:var(--font-mono);", text: `${formatVnd(est.estimated_annual_vnd)} / năm` }),
        el("p", {
          className: "text-xs mt-2",
          style: "color:#A4B3C9;",
          text: `Tham khảo cho diện tích ${est.area_sqm} m² (hệ số ${est.capped_coeff}). Chủ quán trả trực tiếp cho VCPMC, RIAV hoặc tác giả theo xác nhận thực tế — không cộng vào phiếu phí TuneRight.`,
        })
      )
    );
  }

  // Renewal Reminders (if Step 5 completed)
  if (reminders.length > 0) {
    rightCol.appendChild(
      el(
        "div",
        { className: "panel" },
        el("h3", { className: "mb-2", text: "Lịch nhắc gia hạn hằng năm" }),
        ...reminders.map((r) =>
          el(
            "div",
            { className: "flex justify-between text-sm py-1" },
            el("span", { text: `Nhắc trước ${r.remind_before_days} ngày` }),
            el("span", { className: "mono fw-600", text: formatDateVi(r.remind_on_date) })
          )
        )
      )
    );
  }

  container.appendChild(el("div", { className: "portal-grid-2 mt-6" }, leftCol, rightCol));

  // Public Step Timeline History
  if (events.length > 0) {
    container.appendChild(
      el(
        "div",
        { className: "panel mt-6" },
        el("h3", { className: "mb-3", text: "Nhật ký cập nhật tiến độ hồ sơ" }),
        el(
          "div",
          { className: "ruled-steps" },
          ...events.map((ev) =>
            el(
              "div",
              { className: "ruled-step-row", style: "grid-template-columns: 150px 230px 1fr;" },
              el("span", { className: "mono text-xs text-muted", text: formatDateTimeVi(ev.created_at) }),
              el("span", { className: "fw-700 text-sm text-night", text: labelOf(CASE_STATUS_LABELS, ev.to_status) }),
              el("span", { className: "text-sm", text: humanizeText(ev.public_note || "Cập nhật trạng thái xử lý.") })
            )
          )
        )
      )
    );
  }

  // Bottom 2-Column Strip Matching Mockup 04: Quick Lookup + Privacy Center Shortcut
  container.appendChild(
    el(
      "div",
      { className: "portal-bottom-grid no-print" },
      createQuickLookupCard({ compact: true }),
      el(
        "div",
        { className: "panel flex", style: "flex-direction:column; justify-content:space-between; gap:14px;" },
        el(
          "div",
          {},
          el(
            "div",
            { className: "flex items-center justify-between gap-2 flex-wrap mb-2" },
            el("h3", { text: "Quản lý quyền dữ liệu cá nhân" }),
            el("span", { className: "badge badge-ok", text: "Lưu trữ mã hóa riêng" })
          ),
          el("p", {
            className: "text-sm text-muted mb-3",
            text: "Đủ 6 nhóm quyền theo Luật Bảo vệ dữ liệu cá nhân 2025 · Phản hồi trong 72 giờ.",
          }),
          el(
            "div",
            { className: "flex flex-wrap gap-2" },
            el("a", { href: "/khach-hang/quyen-du-lieu", className: "btn btn-sm btn-outline", text: "Tải bản sao dữ liệu" }),
            el("a", { href: "/khach-hang/quyen-du-lieu", className: "btn btn-sm btn-outline", text: "Yêu cầu chỉnh sửa" }),
            el("a", { href: "/khach-hang/quyen-du-lieu", className: "btn btn-sm btn-danger-outline", text: "Yêu cầu xóa dữ liệu cá nhân" })
          )
        ),
        el("p", {
          className: "text-xs text-muted",
          text: "Khi bạn yêu cầu xóa dữ liệu, các chứng từ kế toán và nhật ký hệ thống bắt buộc giữ theo luật sẽ được ẩn danh thông tin cá nhân đúng quy định.",
        })
      )
    )
  );
}
