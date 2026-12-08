/**
 * Module M4 (Public Zero-PII) — Quick Case Status Lookup (/tra-cuu-ho-so)
 * Calls POST /api/v1/cases/quick-lookup and displays ONLY non-PII step status.
 * Also exports `createQuickLookupCard()` embedded on Client Portal (Mockup 04).
 */

import { clear, el, icon } from "../dom.js";
import { CASE_STATUS_LABELS, PACKAGE_LABELS, formatDateVi, labelOf } from "../labels.js";
import { api } from "../api.js";
import { isStagingMode } from "../state.js";
import {
  mountPublicPage,
  openZaloModal,
  renderFiveStepGrid,
  renderNotice,
} from "../components/layout.js";

export function createQuickLookupCard({ compact = false } = {}) {
  const codeInput = el("input", {
    type: "text",
    className: compact ? "form-input form-input-dark mono" : "form-input mono",
    placeholder: "TR-202612-0001",
    "aria-label": "Mã hồ sơ",
    required: true,
    maxLength: "32",
  });

  const verifInput = el("input", {
    type: "text",
    className: compact ? "form-input form-input-dark mono" : "form-input mono",
    placeholder: "4 số cuối ĐT hoặc email",
    "aria-label": "4 số cuối điện thoại hoặc email xác nhận",
    required: true,
    maxLength: "160",
  });

  const submitBtn = el("button", {
    type: "submit",
    className: "btn btn-primary",
    text: compact ? "Xem bước" : "Tra cứu tiến độ",
  });

  const resultSlot = el("div", { className: "mt-4", "aria-live": "polite" });
  let lookingUp = false;

  async function doLookup(e) {
    e.preventDefault();
    if (lookingUp) return;
    clear(resultSlot);

    const caseCode = codeInput.value.trim();
    const verificationValue = verifInput.value.trim();
    if (!caseCode || !verificationValue) {
      resultSlot.appendChild(
        renderNotice("err", "Vui lòng nhập đầy đủ Mã hồ sơ và 4 số cuối điện thoại hoặc email xác nhận.")
      );
      return;
    }

    lookingUp = true;
    submitBtn.disabled = true;
    submitBtn.textContent = "Đang kiểm tra...";

    try {
      const data = await api.post("/api/v1/cases/quick-lookup", {
        case_code: caseCode,
        verification_value: verificationValue,
      });

      const stepNum = Number(data.current_step_number || 0);
      const statusText = labelOf(CASE_STATUS_LABELS, data.current_status, data.current_status_label);
      const pkgText = labelOf(PACKAGE_LABELS, data.package_name, data.package_name);

      if (compact) {
        resultSlot.appendChild(
          el(
            "div",
            { className: "quick-lookup-result-dark" },
            el(
              "div",
              {},
              el("div", {
                className: "fw-700 text-base text-on-dark",
                text: stepNum > 0 ? `Đang ở Bước ${stepNum} trên 5 · ${statusText}` : statusText,
              }),
              el("div", {
                className: "text-xs text-on-dark-muted mt-1",
                text: `${pkgText} · Hoàn toàn không hiển thị dữ liệu cá nhân.`,
              })
            ),
            el("span", {
              className: "mono text-xs text-on-dark-muted whitespace-nowrap",
              text: formatDateVi(data.last_updated_at),
            })
          )
        );
      } else {
        resultSlot.appendChild(
          el(
            "div",
            { className: "flex-col gap-4" },
            el(
              "div",
              { className: "panel-dark" },
              el(
                "div",
                { className: "flex items-center justify-between gap-3 flex-wrap" },
                el(
                  "div",
                  {},
                  el("div", { className: "text-xs text-on-dark-muted", text: "Mã hồ sơ đang xem" }),
                  el("div", { className: "triage-case-code", text: data.case_code })
                ),
                el("span", {
                  className: "badge badge-dark",
                  text: stepNum > 0 ? `Bước ${stepNum} / 5` : "Đã tiếp nhận",
                })
              ),
              el("p", {
                className: "text-sm text-on-dark-soft mt-3",
                text: `${pkgText} · Cập nhật ngày ${formatDateVi(data.last_updated_at)} · Không hiển thị tên, số điện thoại hay giấy tờ.`,
              })
            ),
            renderFiveStepGrid(stepNum),
            el(
              "div",
              { className: "flex flex-wrap gap-3" },
              el(
                "button",
                {
                  type: "button",
                  className: "btn btn-zalo",
                  on: {
                    click: () =>
                      openZaloModal({
                        caseCode: data.case_code,
                        copyMessage: `Chào TuneRight, mình cần hỏi về tiến độ hồ sơ mã ${data.case_code}.`,
                      }),
                  },
                },
                icon("chat", 15),
                el("span", { text: "Nhắn Zalo hỏi về hồ sơ này" })
              ),
              el("a", {
                href: "/khach-hang/dang-nhap",
                className: "btn btn-night",
                text: "Đăng nhập Cổng Chủ quán xem giấy tờ",
              })
            )
          )
        );
      }
    } catch (err) {
      resultSlot.appendChild(
        renderNotice("err", err.message || "Không tìm thấy hồ sơ khớp mã hồ sơ và thông tin xác nhận.")
      );
    } finally {
      lookingUp = false;
      submitBtn.disabled = false;
      submitBtn.textContent = compact ? "Xem bước" : "Tra cứu tiến độ";
    }
  }

  const demoFillBtn = isStagingMode()
    ? el("button", {
        type: "button",
        className: compact ? "btn btn-sm btn-outline-dark" : "btn btn-sm btn-outline",
        text: "Thử hồ sơ minh họa",
        on: {
          click: () => {
            codeInput.value = "TR-202612-0001";
            verifInput.value = "3456";
          },
        },
      })
    : null;

  if (compact) {
    return el(
      "div",
      { className: "panel-dark flex-col justify-between" },
      el(
        "div",
        {},
        el(
          "div",
          { className: "flex items-center justify-between gap-2 flex-wrap mb-2" },
          el("h3", { className: "text-on-dark", text: "Tra cứu nhanh không cần đăng nhập" }),
          el("span", { className: "badge badge-dark", text: "Không lộ thông tin cá nhân" })
        ),
        el("p", {
          className: "text-sm text-on-dark-muted",
          text: "Chủ quán chỉ cần nhập Mã hồ sơ và 4 số cuối điện thoại để xem hồ sơ đang tới bước mấy. Hệ thống tuyệt đối không hiện tên, số điện thoại hay giấy tờ ở màn hình này.",
        }),
        el(
          "form",
          {
            className: "flex flex-wrap gap-2 mt-4",
            novalidate: true,
            on: { submit: doLookup },
          },
          el("div", { className: "flex-grow-150" }, codeInput),
          el("div", { className: "flex-grow-140" }, verifInput),
          submitBtn
        ),
        resultSlot
      ),
      demoFillBtn ? el("div", { className: "mt-3" }, demoFillBtn) : null
    );
  }

  return el(
    "div",
    { className: "panel" },
    el(
      "div",
      { className: "flex items-center justify-between gap-3 flex-wrap mb-4" },
      el("h2", { className: "text-20", text: "Kiểm tra bước xử lý hồ sơ" }),
      demoFillBtn
    ),
    el(
      "form",
      {
        className: "flex-col gap-4",
        novalidate: true,
        on: { submit: doLookup },
      },
      el(
        "div",
        { className: "form-grid-2" },
        el(
          "div",
          { className: "form-group" },
          el("label", { className: "form-label", text: "Mã hồ sơ" }),
          codeInput,
          el("span", { className: "form-hint", text: "Định dạng TR-YYYYMM-XXXX nhận được sau khi gửi sàng lọc." })
        ),
        el(
          "div",
          { className: "form-group" },
          el("label", { className: "form-label", text: "4 số cuối điện thoại hoặc Email" }),
          verifInput,
          el("span", { className: "form-hint", text: "Đối chiếu bằng chỉ mục bảo mật, không giải mã thông tin cá nhân." })
        )
      ),
      el("div", {}, submitBtn)
    ),
    resultSlot
  );
}

export function renderQuickLookupPage() {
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
          el("h1", { text: "Tra cứu tiến độ hồ sơ không cần đăng nhập" }),
          el("p", {
            className: "subpage-desc",
            text: "Xem nhanh hồ sơ quán của bạn đang ở bước nào trong quy trình 5 bước. Màn hình này chỉ hiện trạng thái tiến độ, hoàn toàn không hiển thị thông tin cá nhân hay giấy tờ.",
          })
        ),
        el(
          "span",
          { className: "badge badge-ok" },
          icon("shieldCheck", 14),
          el("span", { text: "Không lộ thông tin cá nhân" })
        )
      )
    ),
    el(
      "section",
      { className: "section-pad-lg" },
      el(
        "div",
        { className: "container max-w-860" },
        createQuickLookupCard({ compact: false })
      )
    )
  );

  mountPublicPage("/tra-cuu-ho-so", page, "Tra cứu nhanh hồ sơ");
}
