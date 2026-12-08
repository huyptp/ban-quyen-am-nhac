/**
 * Module M2 — Reference Cost Estimator (/du-toan-chi-phi)
 * 100% Aligned with Mockup 02 & Mockup 06 — Calls POST /api/v1/estimator/calculate.
 * Guardrail 2: Strictly separated Black/White comparative blocks, NO combined total.
 */

import { clear, el, icon } from "../dom.js";
import {
  NATURAL_DISCLAIMERS,
  REGION_LABELS,
  formatDateVi,
  formatNumberVi,
  formatVnd,
  labelOf,
} from "../labels.js";
import { getActiveBaseSalary, getState } from "../state.js";
import { api } from "../api.js";
import { getRouteGeneration, isRouteActive, navigate } from "../router.js";
import { mountPublicPage, openZaloModal, renderNotice } from "../components/layout.js";

const REGION_SHORT = {
  HN_HCMC: "TP.HCM / Hà Nội",
  URBAN_1: "Đô thị loại I",
  URBAN_2: "Đô thị loại II",
  URBAN_3: "Đô thị loại III",
  REMOTE: "Vùng sâu vùng xa",
};

export function renderEstimatorPage({ generation } = {}) {
  const routeGen = generation ?? getRouteGeneration();
  const { bootstrap } = getState();
  const activeSalary = getActiveBaseSalary();

  const formState = {
    venue_type: "CAFE_BEVERAGE",
    usage_mode: "BGM_ONLY",
    region_code: "HN_HCMC",
    area_sqm: 40,
  };

  let latestResult = null;
  let isLoading = false;
  let errorMsg = "";
  let calcSeq = 0;
  let activeController = null;

  const resultHost = el("div", { className: "estimator-result-host", "aria-live": "polite" });

  function parseValidArea(rawValue) {
    const trimmed = String(rawValue ?? "").trim();
    if (!trimmed) return null;
    const num = Number(trimmed);
    if (!Number.isFinite(num) || num < 1 || num > 10000) return null;
    return num;
  }

  async function runCalculation() {
    const validArea = parseValidArea(areaInput ? areaInput.value : formState.area_sqm);
    if (validArea === null) {
      if (activeController) activeController.abort();
      calcSeq += 1;
      isLoading = false;
      errorMsg = "Vui lòng nhập diện tích kinh doanh hợp lệ từ 1 đến 10.000 m².";
      renderResult();
      return;
    }
    formState.area_sqm = validArea;

    calcSeq += 1;
    const seq = calcSeq;
    if (activeController) {
      activeController.abort();
    }
    activeController = new AbortController();
    isLoading = true;
    errorMsg = "";
    renderResult();
    try {
      const data = await api.post(
        "/api/v1/estimator/calculate",
        {
          venue_type: formState.venue_type,
          region_code: formState.region_code,
          area_sqm: Number(formState.area_sqm),
          usage_mode: formState.usage_mode,
        },
        { signal: activeController.signal }
      );
      if (seq !== calcSeq || !isRouteActive(routeGen)) return;
      latestResult = data;
    } catch (err) {
      if (err?.aborted || seq !== calcSeq || !isRouteActive(routeGen)) return;
      errorMsg = err.message || "Không thể tính ước tính chi phí. Vui lòng kiểm tra thông số.";
    } finally {
      if (seq === calcSeq && isRouteActive(routeGen)) {
        isLoading = false;
        renderResult();
      }
    }
  }

  function renderResult() {
    clear(resultHost);

    if (errorMsg) {
      resultHost.appendChild(renderNotice("err", errorMsg));
      return;
    }

    if (isLoading && !latestResult) {
      resultHost.appendChild(
        el("div", { className: "panel text-muted text-sm", text: "Đang tính toán mức dự kiến tham khảo..." })
      );
      return;
    }

    if (!latestResult) return;

    const rr = latestResult.reference_royalty;
    const fee = latestResult.tuneright_service_fee;
    const isAcousticOnly = !rr.applicable;
    const monthlyEst = rr.applicable && rr.estimated_annual_vnd ? Math.round(rr.estimated_annual_vnd / 12) : null;
    const feeUnit = fee.package_code === "PKG_ACOUSTIC_SHOW" ? "Mỗi đêm nhạc Acoustic" : "Mỗi quán một năm";
    const feeRangeText = `${new Intl.NumberFormat("vi-VN").format(fee.fee_min_vnd)} – ${new Intl.NumberFormat("vi-VN").format(fee.fee_max_vnd)} đ`;

    /* 1. Strictly Separated Black & White Comparative Block (Guardrail 2) */
    const royaltyCol = el(
      "div",
      { className: "cost-col-royalty" },
      el(
        "div",
        {},
        el(
          "div",
          { className: "cost-kicker-row" },
          el("span", { className: "cost-kicker-dark", text: "KHOẢN 1 · DỰ KIẾN THAM KHẢO" }),
          el("span", {
            className: "text-xs text-on-dark-muted",
            text: rr.applicable
              ? `Hệ số ${formatNumberVi(rr.capped_coeff, 2)} / trần 8,00`
              : "Tính theo danh mục bài hát",
          })
        ),
        el("div", { className: "cost-title-dark", text: "Tiền bản quyền âm nhạc" }),
        rr.applicable
          ? el(
              "div",
              {},
              el(
                "div",
                { className: "cost-big-dark tabular" },
                document.createTextNode(formatVnd(rr.estimated_annual_vnd)),
                el("span", { className: "cost-big-unit", text: " / năm" })
              ),
              el("p", {
                className: "text-xs text-on-dark-soft mt-2",
                text: `Khoảng ${formatVnd(monthlyEst)} mỗi tháng cho diện tích phát nhạc nền.`,
              })
            )
          : el(
              "div",
              {},
              el("div", { className: "cost-big-dark text-22", text: "Xác nhận theo Setlist" }),
              el("p", {
                className: "text-xs text-on-dark-soft mt-2",
                text: "Biểu diễn Acoustic trực tiếp không áp cố định theo bảng m² nhạc nền.",
              })
            )
      ),
      el(
        "div",
        { className: "cost-foot-dark" },
        el("strong", { className: "text-on-dark", text: "Đơn vị tiếp nhận: " }),
        document.createTextNode(
          "Chủ quán thanh toán trực tiếp cho VCPMC, RIAV hoặc tác giả theo thông báo chính thức. Khoản này không thuộc doanh thu của TuneRight."
        )
      )
    );

    const feeCol = el(
      "div",
      { className: "cost-col-fee" },
      el(
        "div",
        {},
        el(
          "div",
          { className: "cost-kicker-row" },
          el("span", { className: "cost-kicker-light", text: "KHOẢN 2 · TÙY CHỌN DỊCH VỤ" })
        ),
        el("div", { className: "cost-title-light", text: "Phí hỗ trợ TuneRight" }),
        el("div", { className: "cost-big-cobalt tabular", text: feeRangeText }),
        el("p", {
          className: "text-xs text-muted mt-2",
          text: `${feeUnit} · Sàng lọc hồ sơ, kết nối đầu mối, hướng dẫn nộp và theo dõi tiến độ.`,
        })
      ),
      el(
        "div",
        { className: "cost-foot-light" },
        el("strong", { className: "text-night", text: "Tách riêng hoàn toàn: " }),
        document.createTextNode(
          "Không gộp với tiền bản quyền. Hủy trước bước kết nối đầu mối được hoàn đủ 100% phí dịch vụ."
        )
      )
    );

    resultHost.appendChild(el("div", { className: "split-cost-box" }, royaltyCol, feeCol));

    /* 2. Flat Red Anti-Bundling Assertion Banner */
    const antiBundle = renderNotice(
      "err",
      "Tiền bản quyền do chủ quán trả thẳng cho tổ chức quản lý quyền có thẩm quyền.",
      "Hai khoản trên không cộng gộp thành một gói thanh toán."
    );
    antiBundle.classList.add("mt-4");
    resultHost.appendChild(antiBundle);

    /* 3. Transparent 4-Step Breakdown (Decree 17/2023 Appendix II) */
    const breakdownWrap = el("div", { className: "breakdown-block" });
    if (rr.applicable) {
      breakdownWrap.appendChild(
        el(
          "div",
          { className: "breakdown-head" },
          el("h3", { text: "Diễn giải từng bước tính theo Phụ lục II Nghị định 17/2023" }),
          el("span", {
            className: rr.is_capped_at_8x ? "badge badge-warn" : "badge badge-ok",
            text: rr.is_capped_at_8x
              ? "Đã áp mức trần 8 lần lương cơ sở"
              : "Dưới mức trần 8 lần lương cơ sở",
          })
        )
      );
      const list = el("ul", { className: "breakdown-rows" });
      (rr.formula_steps || []).forEach((stepLine) => {
        const sepIdx = stepLine.indexOf(":");
        if (sepIdx > 0) {
          list.appendChild(
            el(
              "li",
              { className: "breakdown-row" },
              el("span", { text: stepLine.slice(0, sepIdx).trim() }),
              el("span", { className: "mono fw-600 text-night", text: stepLine.slice(sepIdx + 1).trim() })
            )
          );
        } else {
          list.appendChild(el("li", { className: "breakdown-row" }, el("span", { text: stepLine })));
        }
      });
      breakdownWrap.appendChild(list);
    }

    if (rr.live_acoustic_note) {
      const acousticNotice = renderNotice("info", rr.live_acoustic_note, "Lưu ý phần đêm nhạc Acoustic:");
      acousticNotice.classList.add("mt-4");
      breakdownWrap.appendChild(acousticNotice);
    }
    resultHost.appendChild(breakdownWrap);

    /* 4. Locked Estimator Legal Disclaimer (Natural Vietnamese — zero raw codes) */
    const discBox = renderNotice("warn", NATURAL_DISCLAIMERS.ESTIMATOR, "Lưu ý quan trọng về mức tham khảo:");
    discBox.classList.add("mt-4");
    resultHost.appendChild(discBox);

    /* 5. Prefill Handoff Strip to M3 Triage + Zero-PII Zalo */
    const venueLabel = formState.venue_type === "CAFE_BEVERAGE" ? "quán cà phê" : "nhà hàng / lounge";
    const regShort = REGION_SHORT[formState.region_code] || "khu vực đã chọn";
    const handoffQuery = new URLSearchParams({
      venue_type: formState.venue_type,
      region_code: formState.region_code,
      area_sqm: String(formState.area_sqm),
      usage_mode: formState.usage_mode,
    }).toString();

    resultHost.appendChild(
      el(
        "div",
        { className: "handoff-strip" },
        el(
          "div",
          {},
          el("div", {
            className: "fw-700 text-night",
            text: `Mang sẵn thông số ${venueLabel} ${formState.area_sqm} m² tại ${regShort} sang sàng lọc miễn phí?`,
          }),
          el("div", {
            className: "text-sm text-muted mt-1",
            text: "Nhận ngay bản tóm tắt 2 lớp quyền, danh sách giấy tờ cần chuẩn bị và kết nối nhanh qua Zalo.",
          })
        ),
        el(
          "div",
          { className: "flex flex-wrap gap-2" },
          el(
            "button",
            {
              type: "button",
              className: "btn btn-night",
              on: { click: () => navigate(`/sang-loc?${handoffQuery}`) },
            },
            el("span", { text: "Gửi sàng lọc miễn phí" }),
            icon("arrowRight", 15)
          ),
          el(
            "button",
            {
              type: "button",
              className: "btn btn-zalo",
              on: {
                click: () =>
                  openZaloModal({
                    copyMessage: `Chào TuneRight, mình vừa xem ước tính chi phí tham khảo cho ${venueLabel} ${formState.area_sqm} m² và muốn hỏi thêm quy trình.`,
                  }),
              },
            },
            icon("chat", 15),
            el("span", { text: "Hỏi qua Zalo" })
          )
        )
      )
    );
  }

  /* Build Left Form Controls */
  const cafeBtn = el("button", { type: "button", className: "seg-btn is-selected", text: "Quán cà phê / Trà sữa" });
  const restBtn = el("button", { type: "button", className: "seg-btn", text: "Nhà hàng / Pub–Lounge" });

  function syncVenueButtons() {
    cafeBtn.classList.toggle("is-selected", formState.venue_type === "CAFE_BEVERAGE");
    restBtn.classList.toggle("is-selected", formState.venue_type === "RESTAURANT_LOUNGE");
  }
  cafeBtn.addEventListener("click", () => {
    formState.venue_type = "CAFE_BEVERAGE";
    syncVenueButtons();
    runCalculation();
  });
  restBtn.addEventListener("click", () => {
    formState.venue_type = "RESTAURANT_LOUNGE";
    syncVenueButtons();
    runCalculation();
  });

  const usageOptions = [
    { code: "BGM_ONLY", label: "Phát nhạc nền từ bản ghi âm" },
    { code: "LIVE_ACOUSTIC", label: "Tổ chức đêm nhạc Acoustic trực tiếp" },
    { code: "BOTH", label: "Kết hợp cả nhạc nền và đêm nhạc Acoustic" },
  ];
  const usageButtons = [];
  function syncUsageButtons() {
    usageButtons.forEach(({ code, btn, checkSlot }) => {
      const selected = formState.usage_mode === code;
      btn.classList.toggle("is-selected", selected);
      btn.setAttribute("aria-pressed", selected ? "true" : "false");
      clear(checkSlot);
      if (selected) checkSlot.appendChild(icon("check", 15));
    });
  }
  const usageStack = el("div", { className: "choice-stack" });
  usageOptions.forEach((opt) => {
    const checkSlot = el("span", { className: "flex items-center" });
    const btn = el(
      "button",
      {
        type: "button",
        className: "choice-row",
        on: {
          click: () => {
            formState.usage_mode = opt.code;
            syncUsageButtons();
            runCalculation();
          },
        },
      },
      checkSlot,
      el("span", { text: opt.label })
    );
    usageButtons.push({ code: opt.code, btn, checkSlot });
    usageStack.appendChild(btn);
  });
  syncUsageButtons();

  const regionOptions =
    bootstrap?.region_options?.length > 0
      ? bootstrap.region_options
      : Object.entries(REGION_LABELS).map(([code, label_vi]) => ({ code, label_vi }));

  const regionSelect = el(
    "select",
    {
      id: "est-region",
      className: "form-select",
      on: {
        change: (e) => {
          formState.region_code = e.target.value;
          runCalculation();
        },
      },
    },
    ...regionOptions.map((r) =>
      el("option", {
        value: r.code,
        text: labelOf(REGION_LABELS, r.code, r.label_vi),
        selected: r.code === formState.region_code,
      })
    )
  );

  const areaInput = el("input", {
    id: "est-area",
    type: "number",
    className: "form-input mono",
    min: "1",
    max: "10000",
    step: "any",
    value: String(formState.area_sqm),
    required: true,
    on: {
      input: (e) => {
        const v = parseValidArea(e.target.value);
        if (v === null) {
          errorMsg = "Vui lòng nhập diện tích kinh doanh hợp lệ từ 1 đến 10.000 m².";
          renderResult();
        } else {
          formState.area_sqm = v;
          if (errorMsg) {
            errorMsg = "";
            renderResult();
          }
        }
      },
    },
  });

  const formEl = el(
    "form",
    {
      className: "panel-studio flex-col gap-5",
      novalidate: true,
      on: {
        submit: (e) => {
          e.preventDefault();
          const v = parseValidArea(areaInput.value);
          if (v === null) {
            errorMsg = "Vui lòng nhập diện tích kinh doanh hợp lệ từ 1 đến 10.000 m².";
            renderResult();
            return;
          }
          formState.area_sqm = v;
          runCalculation();
        },
      },
    },
    el(
      "div",
      { className: "flex items-center justify-between gap-2" },
      el("h2", { className: "text-18", text: "Thông số quán của bạn" }),
      el("button", {
        type: "button",
        className: "badge badge-neutral cursor-pointer",
        text: "Tình huống minh họa",
        on: {
          click: () => {
            formState.venue_type = "CAFE_BEVERAGE";
            formState.usage_mode = "BGM_ONLY";
            formState.region_code = "HN_HCMC";
            formState.area_sqm = 40;
            regionSelect.value = "HN_HCMC";
            areaInput.value = "40";
            syncVenueButtons();
            syncUsageButtons();
            runCalculation();
          },
        },
      })
    ),
    el(
      "div",
      { className: "form-group" },
      el("span", { className: "form-label", text: "1. Loại hình cơ sở" }),
      el("div", { className: "seg-grid-2" }, cafeBtn, restBtn)
    ),
    el(
      "div",
      { className: "form-group" },
      el("span", { className: "form-label", text: "2. Hình thức mở nhạc tại quán" }),
      usageStack
    ),
    el(
      "div",
      { className: "form-group" },
      el("label", { for: "est-region", className: "form-label", text: "3. Khu vực kinh doanh" }),
      regionSelect
    ),
    el(
      "div",
      { className: "form-group" },
      el("label", { for: "est-area", className: "form-label", text: "4. Diện tích kinh doanh ước tính" }),
      el(
        "div",
        { className: "input-with-suffix" },
        areaInput,
        el("span", { className: "input-suffix", text: "m²" })
      ),
      el("span", {
        className: "form-hint",
        text: "Khung tính theo Phụ lục II Nghị định 17/2023. Mức trần tối đa không vượt quá 8 lần lương cơ sở mỗi năm.",
      })
    ),
    el(
      "button",
      { type: "submit", className: "btn btn-primary btn-full btn-lg" },
      el("span", { text: "Cập nhật ước tính" }),
      icon("arrowRight", 16)
    )
  );

  const page = el(
    "div",
    {},
    el(
      "section",
      { className: "subpage-header" },
      el(
        "div",
        { className: "container subpage-header-inner" },
        el(
          "div",
          {},
          el("h1", { text: "Ước tính chi phí bản quyền âm nhạc tham khảo" }),
          el("p", {
            className: "subpage-desc",
            text: "Nhập loại hình quán, khu vực và diện tích để xem riêng hai khoản chi phí trước khi bắt đầu làm thủ tục. Kết quả phản hồi tức thì, không cần đăng nhập.",
          })
        ),
        el(
          "div",
          { className: "salary-box" },
          el("div", { className: "salary-box-label", text: "Mức lương cơ sở đang áp dụng" }),
          el("div", { className: "salary-box-val tabular", text: `${formatVnd(activeSalary.amount_vnd)} / tháng` }),
          el("div", {
            className: "salary-box-sub",
            text: `${activeSalary.decree_ref} · Từ ${formatDateVi(activeSalary.effective_from)}`,
          })
        )
      )
    ),
    el(
      "section",
      { className: "estimator-section" },
      el("div", { className: "container estimator-grid" }, formEl, resultHost)
    )
  );

  mountPublicPage("/du-toan-chi-phi", page, "Ước tính chi phí tham khảo");
  runCalculation();
}
