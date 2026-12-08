/**
 * Module M3 — Free Licensing Triage Intake (/sang-loc)
 * 100% Aligned with Mockup 03 & Mockup 07 — Calls POST /api/v1/triage/submit.
 * Enforces:
 * - Anti-bot Honeypot + form_elapsed_ms tracking (>= 2500ms)
 * - Two PDPL 2025 opt-in checkboxes DEFAULT UNCHECKED (locks Submit until required box checked)
 * - 2-layer rights table (VCPMC & RIAV), tailored checklist, Zero-PII Zalo handoff, Print, Account Link
 */

import { clear, el, icon } from "../dom.js";
import {
  CHANNEL_LABELS,
  NATURAL_DISCLAIMERS,
  PACKAGE_LABELS,
  REGION_LABELS,
  VENUE_TYPE_LABELS,
  formatVnd,
  humanizeText,
  labelOf,
} from "../labels.js";
import { api } from "../api.js";
import { getState, isStagingMode, setLastTriage } from "../state.js";
import { isRouteActive, navigate } from "../router.js";
import { copyText, mountPublicPage, openZaloModal, renderNotice, showToast } from "../components/layout.js";

let turnstileScriptPromise = null;

function loadTurnstileScript() {
  if (typeof window !== "undefined" && window.turnstile) {
    return Promise.resolve(window.turnstile);
  }
  if (turnstileScriptPromise) return turnstileScriptPromise;
  turnstileScriptPromise = new Promise((resolve, reject) => {
    const existing = document.querySelector('script[data-tr-turnstile="1"]');
    if (existing) {
      existing.addEventListener("load", () => resolve(window.turnstile));
      existing.addEventListener("error", () => reject(new Error("Turnstile load failed")));
      return;
    }
    const script = document.createElement("script");
    script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    script.async = true;
    script.defer = true;
    script.setAttribute("data-tr-turnstile", "1");
    script.addEventListener("load", () => resolve(window.turnstile));
    script.addEventListener("error", () => {
      turnstileScriptPromise = null;
      reject(new Error("Không thể tải tiện ích xác minh bảo mật Cloudflare Turnstile."));
    });
    document.head.appendChild(script);
  });
  return turnstileScriptPromise;
}

const USAGE_CHIPS = [
  { code: "BGM_RECORDED", label: "Nhạc nền từ bản ghi âm" },
  { code: "LIVE_ACOUSTIC", label: "Đêm nhạc Acoustic trực tiếp" },
  { code: "COMMERCIAL_STOCK_CC", label: "Kho nhạc thương mại" },
];

const SOURCE_CHIPS = [
  { code: "SPOTIFY_PERSONAL", label: "Spotify gói cá nhân" },
  { code: "YOUTUBE_PERSONAL", label: "YouTube gói cá nhân" },
  { code: "APPLE_MUSIC_PERSONAL", label: "Apple Music cá nhân" },
  { code: "LIVE_BAND", label: "Ban nhạc biểu diễn trực tiếp" },
  { code: "COMMERCIAL_STOCK", label: "Kho nhạc thương mại" },
  { code: "CD_LOCAL_FILES", label: "Đĩa CD / Tệp tin tải về" },
];

export function renderTriagePage({ query, generation }) {
  const formOpenedAt = Date.now();
  const { lastTriageResult, bootstrap } = getState();
  const turnstileSiteKey = bootstrap?.turnstile_site_key || "";
  const turnstileEnabled = Boolean(bootstrap?.turnstile_enabled && turnstileSiteKey);
  let turnstileToken = "";
  let turnstileWidgetId = null;

  // Read optional prefill params passed from M2 Estimator (zero PII)
  const qVenue = query.get("venue_type");
  const qRegion = query.get("region_code");
  const qArea = query.get("area_sqm");
  const qUsage = query.get("usage_mode");

  const selectedUsageModes = new Set();
  if (qUsage === "LIVE_ACOUSTIC") {
    selectedUsageModes.add("LIVE_ACOUSTIC");
  } else if (qUsage === "BOTH") {
    selectedUsageModes.add("BGM_RECORDED");
    selectedUsageModes.add("LIVE_ACOUSTIC");
  } else {
    selectedUsageModes.add("BGM_RECORDED");
  }

  const selectedSources = new Set(["SPOTIFY_PERSONAL"]);
  let supportPref = "GUIDED_SELF_SUBMIT";
  let currentResult = lastTriageResult;
  let lastPhoneLast4 = getState().lastTriagePhoneLast4 || "";
  let submitting = false;

  const errorSlot = el("div", { className: "mb-4" });
  const resultHost = el("div", { className: "triage-result-host", "aria-live": "polite" });

  /* Form Fields */
  const venueNameInput = el("input", {
    id: "tr-venue-name",
    type: "text",
    className: "form-input",
    placeholder: "Ví dụ: Cà phê Giai Điệu Phố Nhỏ",
    required: true,
    maxLength: "200",
  });

  const venueTypeSelect = el(
    "select",
    { id: "tr-venue-type", className: "form-select" },
    ...Object.entries(VENUE_TYPE_LABELS).map(([code, label]) =>
      el("option", { value: code, text: label, selected: code === (qVenue || "CAFE_BEVERAGE") })
    )
  );

  const regionSelect = el(
    "select",
    { id: "tr-region", className: "form-select" },
    ...Object.entries(REGION_LABELS).map(([code, label]) =>
      el("option", { value: code, text: label, selected: code === (qRegion || "HN_HCMC") })
    )
  );

  const districtInput = el("input", {
    id: "tr-district",
    type: "text",
    className: "form-input",
    placeholder: "Ví dụ: Quận 3, TP. Hồ Chí Minh",
    required: true,
    maxLength: "120",
  });

  const areaInput = el("input", {
    id: "tr-area",
    type: "number",
    className: "form-input mono",
    min: "1",
    max: "10000",
    step: "any",
    value: qArea && Number(qArea) >= 1 ? qArea : "45",
    required: true,
  });

  const acousticFreqWrap = el("div", { className: "form-group" });
  const acousticFreqInput = el("input", {
    id: "tr-acoustic-freq",
    type: "text",
    className: "form-input",
    placeholder: "Ví dụ: 2 đêm mỗi tháng vào tối thứ Bảy",
    maxLength: "120",
  });
  acousticFreqWrap.appendChild(
    el("label", { for: "tr-acoustic-freq", className: "form-label", text: "Tần suất tổ chức đêm nhạc Acoustic" })
  );
  acousticFreqWrap.appendChild(acousticFreqInput);

  function syncAcousticVisibility() {
    acousticFreqWrap.classList.toggle("is-hidden", !selectedUsageModes.has("LIVE_ACOUSTIC"));
  }

  const usageChipContainer = el("div", { className: "chip-group" });
  function renderUsageChips() {
    clear(usageChipContainer);
    USAGE_CHIPS.forEach((chip) => {
      const active = selectedUsageModes.has(chip.code);
      usageChipContainer.appendChild(
        el(
          "button",
          {
            type: "button",
            className: `toggle-chip ${active ? "is-selected" : ""}`.trim(),
            "aria-pressed": active ? "true" : "false",
            on: {
              click: () => {
                if (active && selectedUsageModes.size === 1) {
                  showToast("Vui lòng chọn ít nhất một hình thức sử dụng âm nhạc.", "info");
                  return;
                }
                if (active) selectedUsageModes.delete(chip.code);
                else selectedUsageModes.add(chip.code);
                renderUsageChips();
                syncAcousticVisibility();
              },
            },
          },
          active ? icon("check", 14) : null,
          el("span", { text: chip.label })
        )
      );
    });
  }
  renderUsageChips();
  syncAcousticVisibility();

  const sourceChipContainer = el("div", { className: "chip-group" });
  function renderSourceChips() {
    clear(sourceChipContainer);
    SOURCE_CHIPS.forEach((chip) => {
      const active = selectedSources.has(chip.code);
      sourceChipContainer.appendChild(
        el(
          "button",
          {
            type: "button",
            className: `toggle-chip ${active ? "is-selected" : ""}`.trim(),
            "aria-pressed": active ? "true" : "false",
            on: {
              click: () => {
                if (active) selectedSources.delete(chip.code);
                else selectedSources.add(chip.code);
                renderSourceChips();
              },
            },
          },
          active ? icon("check", 14) : null,
          el("span", { text: chip.label })
        )
      );
    });
  }
  renderSourceChips();

  const selfSubmitBtn = el("button", {
    type: "button",
    className: "seg-btn is-selected",
    text: "Tự nộp hồ sơ theo hướng dẫn",
  });
  const poaExploreBtn = el("button", {
    type: "button",
    className: "seg-btn",
    text: "Tìm hiểu ủy quyền nộp thay",
  });
  function syncSupportBtns() {
    selfSubmitBtn.classList.toggle("is-selected", supportPref === "GUIDED_SELF_SUBMIT");
    poaExploreBtn.classList.toggle("is-selected", supportPref === "EXPLORE_POA_REPRESENTATIVE");
  }
  selfSubmitBtn.addEventListener("click", () => {
    supportPref = "GUIDED_SELF_SUBMIT";
    syncSupportBtns();
  });
  poaExploreBtn.addEventListener("click", () => {
    supportPref = "EXPLORE_POA_REPRESENTATIVE";
    syncSupportBtns();
  });

  const contactNameInput = el("input", {
    id: "tr-contact-name",
    type: "text",
    className: "form-input",
    placeholder: "Ví dụ: Nguyễn Minh Khang",
    required: true,
    maxLength: "120",
  });

  const contactPhoneInput = el("input", {
    id: "tr-contact-phone",
    type: "tel",
    className: "form-input mono",
    placeholder: "Ví dụ: 0909 123 456",
    required: true,
    maxLength: "24",
  });

  const contactEmailInput = el("input", {
    id: "tr-contact-email",
    type: "email",
    className: "form-input",
    placeholder: "tenban@quancafe.vn",
    required: true,
    maxLength: "160",
  });

  const channelSelect = el(
    "select",
    { id: "tr-channel", className: "form-select" },
    ...Object.entries(CHANNEL_LABELS).map(([code, label]) =>
      el("option", { value: code, text: label, selected: code === "ZALO" })
    )
  );

  // Anti-bot Honeypot (invisible to real users, NEVER autofilled)
  const honeypotInput = el("input", {
    type: "text",
    name: "website_company_fax",
    className: "hp-field",
    tabindex: "-1",
    autocomplete: "off",
    "aria-hidden": "true",
    value: "",
  });

  /* PDPL 2025 Consent Opt-in Checkboxes — STRICTLY UNCHECKED BY DEFAULT */
  const consentConsultCb = el("input", {
    id: "tr-consent-consultation",
    type: "checkbox",
    checked: false,
  });
  const consentMarketCb = el("input", {
    id: "tr-consent-marketing",
    type: "checkbox",
    checked: false,
  });

  const submitBtn = el("button", {
    type: "submit",
    className: "btn btn-locked btn-full btn-lg mt-4",
    disabled: true,
    text: "Nhận bản tóm tắt miễn phí — Cần đánh dấu đồng ý",
  });

  const turnstileSlot = el("div", { className: "mt-3" });

  function resetTurnstileWidget() {
    turnstileToken = "";
    if (turnstileWidgetId !== null && window.turnstile && typeof window.turnstile.reset === "function") {
      try {
        window.turnstile.reset(turnstileWidgetId);
      } catch {
        // Ignore reset error if unmounted
      }
    }
    syncSubmitLock();
  }

  function syncSubmitLock() {
    const turnstileReady = !turnstileEnabled || Boolean(turnstileToken);
    const allowed = consentConsultCb.checked && turnstileReady && !submitting;
    submitBtn.disabled = !allowed;
    submitBtn.className = allowed
      ? "btn btn-primary btn-full btn-lg mt-4"
      : "btn btn-locked btn-full btn-lg mt-4";
    if (submitting) {
      submitBtn.textContent = "Đang lập bản tóm tắt nhu cầu...";
    } else if (!consentConsultCb.checked) {
      submitBtn.textContent = "Nhận bản tóm tắt miễn phí — Cần đánh dấu đồng ý";
    } else if (!turnstileReady) {
      submitBtn.textContent = "Nhận bản tóm tắt miễn phí — Cần xác minh bảo mật";
    } else {
      submitBtn.textContent = "Nhận bản tóm tắt miễn phí →";
    }
  }

  consentConsultCb.addEventListener("change", syncSubmitLock);

  const consentBox = el(
    "div",
    { className: "consent-box" },
    el(
      "div",
      { className: "consent-box-head" },
      el(
        "span",
        { className: "flex items-center gap-2 fw-700 text-night text-sm" },
        icon("lock", 15),
        el("span", { text: "Xác nhận đồng ý xử lý thông tin cá nhân" })
      ),
      el("span", { className: "badge badge-err", text: "Mặc định không đánh dấu sẵn" })
    ),
    el(
      "label",
      { className: "consent-check-label", for: "tr-consent-consultation" },
      consentConsultCb,
      el(
        "span",
        {},
        el("strong", { className: "text-err", text: "Bắt buộc: " }),
        document.createTextNode(
          "Tôi đã đọc và đồng ý để TuneRight dùng thông tin liên hệ và thông tin quán nhằm lập bản tóm tắt nhu cầu và liên hệ tư vấn theo "
        ),
        el("a", { href: "/phap-ly/chinh-sach-bao-ve-du-lieu", text: "Chính sách bảo vệ dữ liệu cá nhân" }),
        document.createTextNode(".")
      )
    ),
    el(
      "label",
      { className: "consent-check-label", for: "tr-consent-marketing" },
      consentMarketCb,
      el(
        "span",
        {},
        el("strong", { className: "text-night", text: "Tùy chọn riêng: " }),
        document.createTextNode(
          "Tôi muốn nhận bản tin cập nhật quy định bản quyền âm nhạc và nhắc lịch hữu ích qua Zalo hoặc Email. Có thể tắt bất cứ lúc nào."
        )
      )
    ),
    el("p", {
      className: "form-hint mt-2",
      text: "Không đánh dấu sẽ không được coi là đồng ý. Nút gửi bên dưới chỉ mở khi bạn chủ động chọn ô bắt buộc.",
    })
  );

  function renderResultPanel() {
    clear(resultHost);

    if (!currentResult) {
      resultHost.appendChild(
        el(
          "div",
          { className: "flex items-center justify-between gap-2 mb-4" },
          el("h2", { className: "text-18", text: "Phần 2 · Tờ kết quả tóm tắt ngay sau khi gửi" }),
          el("span", { className: "badge badge-neutral", text: "Phản hồi tức thì" })
        )
      );
      resultHost.appendChild(
        el(
          "div",
          { className: "panel-studio flex-col gap-4" },
          el("p", {
            className: "text-sm",
            text: "Ngay khi bạn hoàn tất biểu mẫu bên trái và chủ động đánh dấu đồng ý xử lý dữ liệu, hệ thống sẽ trả về ngay tại đây:",
          }),
          el(
            "ul",
            { className: "checklist-list" },
            el(
              "li",
              { className: "checklist-item" },
              icon("shieldCheck", 16),
              el("span", { text: "Mã hồ sơ theo dõi riêng dạng TR-YYYYMM-XXXX để bạn tra cứu tiến độ 5 bước." })
            ),
            el(
              "li",
              { className: "checklist-item" },
              icon("music", 16),
              el("span", { text: "Bảng phân tách hai lớp quyền cần làm rõ: Quyền tác giả (VCPMC) và Quyền liên quan (RIAV / Hãng thu âm)." })
            ),
            el(
              "li",
              { className: "checklist-item" },
              icon("file", 16),
              el("span", { text: "Danh sách giấy tờ quán nên chuẩn bị sẵn theo đúng mô hình nhạc nền hay đêm nhạc Acoustic." })
            ),
            el(
              "li",
              { className: "checklist-item" },
              icon("chat", 16),
              el("span", { text: "Tin nhắn mẫu mở Zalo chỉ gắn Mã hồ sơ, hoàn toàn không gắn số điện thoại hay email." })
            )
          ),
          renderNotice("neutral", NATURAL_DISCLAIMERS.TRIAGE, "Phạm vi bản tóm tắt:")
        )
      );
      return;
    }

    const res = currentResult;
    const summary = res.triage_summary || {};
    const pkg = res.recommended_package || {};
    const pkgLabel = labelOf(PACKAGE_LABELS, pkg.package_code, pkg.package_name);
    const zaloMsg = res.zalo_handoff?.copy_message || `Chào TuneRight, mình cần trao đổi tiếp về hồ sơ mã ${res.case_code}.`;

    const printHeader = el(
      "div",
      { className: "print-only-header" },
      el(
        "div",
        { className: "flex items-center gap-3" },
        el("img", { src: "/assets/images/tuneright-logo.jpg", alt: "TuneRight", width: "36", height: "36" }),
        el(
          "div",
          {},
          el("div", { className: "fw-700", text: "TuneRight Việt Nam — Tờ kết quả sàng lọc nhu cầu âm nhạc" }),
          el("div", { className: "text-xs", text: `Mã hồ sơ: ${res.case_code} · Tài liệu tham khảo chuẩn bị hồ sơ` })
        )
      )
    );
    resultHost.appendChild(printHeader);

    resultHost.appendChild(
      el(
        "div",
        { className: "flex items-center justify-between gap-2 mb-4" },
        el("h2", { className: "text-18", text: "Phần 2 · Tờ kết quả tóm tắt ngay sau khi gửi" }),
        el("span", { className: "badge badge-ok", text: "Đã lưu đồng ý hợp lệ" })
      )
    );

    resultHost.appendChild(
      el(
        "div",
        { className: "triage-case-banner" },
        el(
          "div",
          {},
          el("div", { className: "text-xs text-on-dark-muted", text: "Mã hồ sơ theo dõi của quán" }),
          el("div", { className: "triage-case-code", text: res.case_code })
        ),
        el(
          "div",
          { className: "text-right" },
          el("div", { className: "text-xs text-on-dark-muted", text: "Đề xuất hỗ trợ phù hợp" }),
          el("div", { className: "fw-700 text-md text-on-dark-link", text: pkgLabel })
        )
      )
    );

    if (summary.personal_account_notice_vi) {
      const pNote = renderNotice("info", humanizeText(summary.personal_account_notice_vi), "Ghi chú nhẹ nhàng về tài khoản cá nhân:");
      pNote.classList.add("mt-4");
      resultHost.appendChild(pNote);
    }

    if (summary.commercial_stock_notice_vi) {
      const cNote = renderNotice("info", humanizeText(summary.commercial_stock_notice_vi), "Rà soát kho nhạc thương mại:");
      cNote.classList.add("mt-3");
      resultHost.appendChild(cNote);
    }

    /* 2-Layer Rights Table */
    const authorities = res.recommended_authorities || [];
    const layers = summary.rights_layers || [];
    const findAuthorityForLayer = (layerCode) => {
      if (layerCode === "RELATED_RIGHTS") {
        const riav = authorities.find((a) => a.code === "RIAV");
        return riav ? riav.name_vi : "RIAV hoặc Hãng thu âm";
      }
      if (layerCode === "COMMERCIAL_LICENSE_REVIEW") {
        const sp = authorities.find((a) => a.code === "STOCK_PROVIDER");
        return sp ? sp.name_vi : "Nhà cung cấp kho nhạc thương mại";
      }
      const vcpmc = authorities.find((a) => a.code === "VCPMC");
      return vcpmc ? vcpmc.name_vi : "VCPMC hoặc Tác giả";
    };

    if (layers.length > 0) {
      resultHost.appendChild(
        el(
          "div",
          { className: "table-wrap table-box mt-4" },
          el(
            "table",
            { className: "tr-table" },
            el(
              "thead",
              {},
              el(
                "tr",
                {},
                el("th", { text: "LỚP QUYỀN LIÊN QUAN" }),
                el("th", { text: "ÁP DỤNG CHO QUÁN BẠN" }),
                el("th", { text: "ĐẦU MỐI CẦN LÀM VIỆC" })
              )
            ),
            el(
              "tbody",
              {},
              ...layers.map((ly) =>
                el(
                  "tr",
                  {},
                  el("td", { className: "fw-700 text-night", text: humanizeText(ly.layer_name_vi) }),
                  el("td", { text: humanizeText(ly.explanation_vi) }),
                  el("td", { className: "fw-700 text-cobalt", text: findAuthorityForLayer(ly.layer_code) })
                )
              )
            )
          )
        )
      );
    }

    /* Checklist Box */
    const checklistItems = res.checklist || [];
    if (checklistItems.length > 0) {
      resultHost.appendChild(
        el(
          "div",
          { className: "panel-studio mt-4" },
          el("h3", { className: "mb-3", text: "Giấy tờ quán nên chuẩn bị sẵn" }),
          el(
            "ul",
            { className: "checklist-list" },
            ...checklistItems.map((item) =>
              el(
                "li",
                { className: "checklist-item" },
                icon(item.item_code === "DOC_SETLIST" ? "music" : item.item_code === "DOC_POA" ? "shieldCheck" : "file", 16),
                el(
                  "div",
                  {},
                  el("div", { className: "fw-600 text-night", text: humanizeText(item.title_vi) }),
                  item.note_vi ? el("div", { className: "text-xs text-muted", text: humanizeText(item.note_vi) }) : null
                )
              )
            )
          )
        )
      );
    }

    if (summary.support_mode_note_vi) {
      const sNote = renderNotice("neutral", humanizeText(summary.support_mode_note_vi));
      sNote.classList.add("mt-4");
      resultHost.appendChild(sNote);
    }

    if (pkg.fee_max_vnd > 0) {
      resultHost.appendChild(
        el(
          "div",
          { className: "panel mt-4 flex items-center justify-between gap-3 flex-wrap" },
          el(
            "div",
            {},
            el("div", { className: "text-xs text-muted", text: "Khung phí hỗ trợ TuneRight tham khảo (tách riêng tiền bản quyền)" }),
            el("div", { className: "fw-700 text-night", text: pkgLabel })
          ),
          el("div", {
            className: "mono fw-700 text-cobalt",
            text: `${formatVnd(pkg.fee_min_vnd)} – ${formatVnd(pkg.fee_max_vnd)}`,
          })
        )
      );
    }

    /* Zero-PII Zalo Handoff Box */
    const copyBtn = el(
      "button",
      {
        type: "button",
        className: "btn btn-sm btn-outline",
        on: {
          click: async () => {
            const ok = await copyText(zaloMsg);
            showToast(ok ? "Đã chép tin nhắn Zalo không chứa thông tin cá nhân." : "Không thể chép tự động.", ok ? "ok" : "info");
          },
        },
      },
      icon("copy", 14),
      el("span", { text: "Chép" })
    );

    resultHost.appendChild(
      el(
        "div",
        { className: "zalo-handoff-box mt-4 no-print" },
        el(
          "div",
          { className: "flex items-center justify-between gap-3 flex-wrap" },
          el(
            "div",
            {},
            el("div", { className: "fw-700 text-night", text: "Trao đổi tiếp qua Zalo chỉ bằng Mã hồ sơ" }),
            el("div", {
              className: "text-xs text-muted mt-1",
              text: "Đường dẫn Zalo không gắn số điện thoại hay email của bạn để giữ kín thông tin cá nhân.",
            })
          ),
          el(
            "button",
            {
              type: "button",
              className: "btn btn-zalo",
              on: { click: () => openZaloModal({ caseCode: res.case_code, copyMessage: zaloMsg }) },
            },
            icon("chat", 15),
            el("span", { text: "Mở Zalo ngay" })
          )
        ),
        el("div", { className: "zalo-copy-row" }, el("span", { className: "zalo-copy-text", text: zaloMsg }), copyBtn)
      )
    );

    /* Locked Triage Disclaimer */
    const discBox = renderNotice("neutral", NATURAL_DISCLAIMERS.TRIAGE, "Phạm vi bản tóm tắt:");
    discBox.classList.add("mt-4");
    resultHost.appendChild(discBox);

    /* Action Buttons: Register Account linked with case_code ONLY — ZERO phone_last4 in URL (AUTH-06) */
    const regParams = new URLSearchParams({ case_code: res.case_code });

    resultHost.appendChild(
      el(
        "div",
        { className: "flex flex-wrap gap-3 mt-4 no-print" },
        el(
          "a",
          {
            href: `/khach-hang/dang-ky?${regParams.toString()}`,
            className: "btn btn-night flex-grow-240",
          },
          el("span", { text: "Tạo tài khoản Chủ quán theo dõi 5 bước" }),
          icon("arrowRight", 15)
        ),
        el(
          "button",
          {
            type: "button",
            className: "btn btn-outline",
            on: { click: () => window.print() },
          },
          icon("print", 15),
          el("span", { text: "In bản tóm tắt" })
        )
      )
    );
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (submitting) return;
    clear(errorSlot);

    const venueNameClean = venueNameInput.value.trim();
    const districtClean = districtInput.value.trim();
    const contactNameClean = contactNameInput.value.trim();
    const contactEmailClean = contactEmailInput.value.trim();
    const areaNum = Number(String(areaInput.value ?? "").trim());

    if (!venueNameClean) {
      errorSlot.appendChild(renderNotice("err", "Vui lòng nhập tên quán hoặc cơ sở kinh doanh."));
      venueNameInput.focus();
      return;
    }
    if (!districtClean) {
      errorSlot.appendChild(renderNotice("err", "Vui lòng nhập quận, huyện và tỉnh thành của quán."));
      districtInput.focus();
      return;
    }
    if (!Number.isFinite(areaNum) || areaNum < 1 || areaNum > 10000) {
      errorSlot.appendChild(renderNotice("err", "Vui lòng nhập diện tích ước tính hợp lệ từ 1 đến 10.000 m²."));
      areaInput.focus();
      return;
    }
    if (!contactNameClean) {
      errorSlot.appendChild(renderNotice("err", "Vui lòng nhập họ tên người liên hệ."));
      contactNameInput.focus();
      return;
    }

    const phoneClean = contactPhoneInput.value.trim();
    const digitsOnly = phoneClean.replace(/\D/g, "");
    if (digitsOnly.length < 8 || digitsOnly.length > 15) {
      errorSlot.appendChild(
        renderNotice("err", "Số điện thoại hoặc Zalo cần có từ 8 đến 15 chữ số hợp lệ.")
      );
      contactPhoneInput.focus();
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(contactEmailClean)) {
      errorSlot.appendChild(renderNotice("err", "Vui lòng nhập địa chỉ email nhận bản tóm tắt hợp lệ."));
      contactEmailInput.focus();
      return;
    }

    if (!consentConsultCb.checked) {
      errorSlot.appendChild(
        renderNotice("err", "Bạn cần chủ động đánh dấu ô đồng ý bắt buộc trước khi gửi thông tin sàng lọc.")
      );
      return;
    }

    if (turnstileEnabled && !turnstileToken) {
      errorSlot.appendChild(
        renderNotice("err", "Vui lòng hoàn tất bước xác minh bảo mật Cloudflare Turnstile trước khi gửi.")
      );
      return;
    }

    // Lock synchronously BEFORE any await to close the double-submit window (IF-12)
    submitting = true;
    syncSubmitLock();

    try {
      const elapsedMs = Date.now() - formOpenedAt;
      if (elapsedMs < 2500) {
        await new Promise((r) => window.setTimeout(r, 2600 - elapsedMs));
      }
      if (generation !== undefined && !isRouteActive(generation)) return;

      lastPhoneLast4 = digitsOnly.slice(-4);
      const resp = await api.post("/api/v1/triage/submit", {
        venue_name: venueNameClean,
        venue_type: venueTypeSelect.value,
        region_code: regionSelect.value,
        district_city: districtClean,
        area_sqm: areaNum,
        usage_modes: Array.from(selectedUsageModes),
        music_sources: Array.from(selectedSources),
        acoustic_frequency: selectedUsageModes.has("LIVE_ACOUSTIC")
          ? acousticFreqInput.value.trim() || null
          : null,
        support_preference: supportPref,
        contact_name: contactNameClean,
        contact_phone: phoneClean,
        contact_email: contactEmailClean,
        preferred_channel: channelSelect.value,
        consent_consultation: consentConsultCb.checked,
        consent_marketing: consentMarketCb.checked,
        policy_version: "v1.0",
        bot_honeypot: honeypotInput.value,
        form_elapsed_ms: Date.now() - formOpenedAt,
        turnstile_token: turnstileEnabled ? turnstileToken : null,
      });
      if (generation !== undefined && !isRouteActive(generation)) return;
      currentResult = resp;
      setLastTriage(resp, lastPhoneLast4);
      renderResultPanel();
      showToast(`Đã lập bản tóm tắt thành công — Mã hồ sơ ${resp.case_code}.`, "ok");
      resultHost.scrollIntoView({ behavior: "smooth", block: "start" });
      if (turnstileEnabled) resetTurnstileWidget();
    } catch (err) {
      if (generation === undefined || isRouteActive(generation)) {
        errorSlot.appendChild(renderNotice("err", err.message || "Không thể gửi biểu mẫu sàng lọc."));
        if (turnstileEnabled) resetTurnstileWidget();
      }
    } finally {
      submitting = false;
      if (generation === undefined || isRouteActive(generation)) {
        syncSubmitLock();
      }
    }
  }

  /* Optional staging sample filler (leaves consent checkboxes strictly UNCHECKED!) */
  const demoFillBtn = isStagingMode()
    ? el("button", {
        type: "button",
        className: "badge badge-neutral cursor-pointer",
        text: "Điền tình huống minh họa",
        on: {
          click: () => {
            venueNameInput.value = "Cà phê Giai Điệu Minh Họa";
            venueTypeSelect.value = "CAFE_BEVERAGE";
            regionSelect.value = "HN_HCMC";
            districtInput.value = "Quận 3, TP. Hồ Chí Minh";
            areaInput.value = "45";
            selectedUsageModes.clear();
            selectedUsageModes.add("BGM_RECORDED");
            selectedUsageModes.add("LIVE_ACOUSTIC");
            acousticFreqInput.value = "2 đêm mỗi tháng";
            selectedSources.clear();
            selectedSources.add("SPOTIFY_PERSONAL");
            selectedSources.add("LIVE_BAND");
            contactNameInput.value = "Nguyễn Minh Khang (Demo)";
            contactPhoneInput.value = "0909123456";
            contactEmailInput.value = "minhkhang.demo@quancafe.local";
            renderUsageChips();
            renderSourceChips();
            syncAcousticVisibility();
            showToast("Đã điền dữ liệu minh họa. Bạn vẫn cần chủ động đánh dấu ô đồng ý bên dưới.", "info");
          },
        },
      })
    : null;

  const formEl = el(
    "form",
    { className: "flex-col gap-4", novalidate: true, on: { submit: handleSubmit } },
    el(
      "div",
      { className: "flex items-center justify-between gap-2 flex-wrap" },
      el("h2", { className: "text-18", text: "Phần 1 · Thông tin quán của bạn" }),
      demoFillBtn
    ),
    errorSlot,
    el(
      "div",
      { className: "form-grid-2" },
      el(
        "div",
        { className: "form-group" },
        el("label", { for: "tr-venue-name", className: "form-label" }, "Tên quán hoặc cơ sở", el("span", { className: "form-req", text: "*" })),
        venueNameInput
      ),
      el(
        "div",
        { className: "form-group" },
        el("label", { for: "tr-venue-type", className: "form-label" }, "Loại hình kinh doanh", el("span", { className: "form-req", text: "*" })),
        venueTypeSelect
      )
    ),
    el(
      "div",
      { className: "form-grid-2" },
      el(
        "div",
        { className: "form-group" },
        el("label", { for: "tr-district", className: "form-label" }, "Quận, Huyện và Tỉnh thành", el("span", { className: "form-req", text: "*" })),
        districtInput
      ),
      el(
        "div",
        { className: "form-group" },
        el("label", { for: "tr-area", className: "form-label" }, "Diện tích ước tính (m²)", el("span", { className: "form-req", text: "*" })),
        areaInput
      )
    ),
    el(
      "div",
      { className: "form-group" },
      el("label", { for: "tr-region", className: "form-label", text: "Khu vực áp dụng khung Nghị định 17/2023" }),
      regionSelect
    ),
    el(
      "div",
      { className: "form-group" },
      el("span", { className: "form-label" }, "Hình thức sử dụng âm nhạc tại quán", el("span", { className: "form-req", text: "*" })),
      usageChipContainer
    ),
    acousticFreqWrap,
    el(
      "div",
      { className: "form-group" },
      el("span", { className: "form-label", text: "Nguồn nhạc quán đang mở hiện tại" }),
      sourceChipContainer
    ),
    el(
      "div",
      { className: "form-group" },
      el("span", { className: "form-label", text: "Cách bạn dự kiến hoàn thiện hồ sơ ở Bước 4" }),
      el("div", { className: "seg-grid-2" }, selfSubmitBtn, poaExploreBtn)
    ),
    el(
      "div",
      { className: "form-grid-2" },
      el(
        "div",
        { className: "form-group" },
        el("label", { for: "tr-contact-name", className: "form-label" }, "Họ tên người liên hệ", el("span", { className: "form-req", text: "*" })),
        contactNameInput
      ),
      el(
        "div",
        { className: "form-group" },
        el("label", { for: "tr-contact-phone", className: "form-label" }, "Số điện thoại hoặc Zalo", el("span", { className: "form-req", text: "*" })),
        contactPhoneInput
      )
    ),
    el(
      "div",
      { className: "form-grid-2" },
      el(
        "div",
        { className: "form-group" },
        el("label", { for: "tr-contact-email", className: "form-label" }, "Email nhận bản tóm tắt", el("span", { className: "form-req", text: "*" })),
        contactEmailInput
      ),
      el(
        "div",
        { className: "form-group" },
        el("label", { for: "tr-channel", className: "form-label", text: "Kênh trao đổi mong muốn" }),
        channelSelect
      )
    ),
    honeypotInput,
    consentBox,
    turnstileEnabled ? turnstileSlot : null,
    submitBtn
  );

  renderResultPanel();

  const page = el(
    "div",
    {},
    el(
      "section",
      { className: "subpage-header no-print" },
      el(
        "div",
        { className: "container subpage-header-inner" },
        el(
          "div",
          {},
          el("h1", { text: "Sàng lọc nhu cầu dùng nhạc miễn phí" }),
          el("p", {
            className: "subpage-desc",
            text: "Điền thông tin quán trong 2 phút để nhận ngay bản tóm tắt 2 lớp quyền, danh sách giấy tờ cần chuẩn bị và tin nhắn sẵn để trao đổi nhanh qua Zalo.",
          })
        ),
        el(
          "span",
          { className: "badge badge-ok" },
          icon("shieldCheck", 14),
          el("span", { text: "Bảo vệ dữ liệu cá nhân theo Luật 2025" })
        )
      )
    ),
    el(
      "section",
      { className: "triage-section" },
      el(
        "div",
        { className: "container triage-split" },
        el("div", { className: "triage-col-left no-print" }, formEl),
        el("div", { className: "triage-col-right" }, resultHost)
      )
    )
  );

  mountPublicPage("/sang-loc", page, "Sàng lọc nhu cầu dùng nhạc miễn phí");

  if (turnstileEnabled) {
    const widgetBox = el("div", { className: "turnstile-widget-box" });
    turnstileSlot.appendChild(
      el(
        "div",
        { className: "panel-studio p-3-sm" },
        el("div", { className: "text-xs fw-700 text-night mb-2", text: "Xác minh bảo mật chống gửi tự động" }),
        widgetBox
      )
    );
    loadTurnstileScript()
      .then((ts) => {
        if ((generation !== undefined && !isRouteActive(generation)) || !ts || !widgetBox.isConnected) return;
        turnstileWidgetId = ts.render(widgetBox, {
          sitekey: turnstileSiteKey,
          theme: "light",
          language: "vi",
          callback: (token) => {
            turnstileToken = token || "";
            syncSubmitLock();
          },
          "expired-callback": () => {
            turnstileToken = "";
            syncSubmitLock();
          },
          "error-callback": () => {
            turnstileToken = "";
            syncSubmitLock();
          },
        });
      })
      .catch((err) => {
        if (generation !== undefined && !isRouteActive(generation)) return;
        clear(turnstileSlot);
        turnstileSlot.appendChild(
          renderNotice("err", err.message || "Không thể nạp tiện ích xác minh bảo mật. Vui lòng tải lại trang.")
        );
      });
  }
}
