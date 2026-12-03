/**
 * Module M5 — 5 Mandatory Public Legal Pages (/phap-ly/:slug)
 * Compliant with Decree 52/2013 & 85/2021 Art. 28-34 and PDPL Law 91/2025/QH15.
 * Includes clean @media print header/footer & humanizes any pre-Go-Live placeholders cleanly.
 */

import { clear, el, icon } from "../dom.js";
import { LEGAL_PAGES_NAV, NATURAL_DISCLAIMERS, formatDateVi } from "../labels.js";
import { renderMarkdown } from "../markdown.js";
import { api } from "../api.js";
import { getRouteGeneration, isRouteActive } from "../router.js";
import { mountPublicPage, renderNotice } from "../components/layout.js";

export async function renderLegalPage({ params, generation }) {
  const routeGen = generation ?? getRouteGeneration();
  const slug = params.slug || "gioi-han-vai-tro";
  const bodyHost = el("div", { "aria-live": "polite" });
  bodyHost.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải văn bản chính sách..." }));

  const navStrip = el(
    "nav",
    { className: "legal-nav-strip no-print", "aria-label": "Danh mục 5 trang chính sách công khai" },
    ...LEGAL_PAGES_NAV.map((item) =>
      el("a", {
        href: `/phap-ly/${item.slug}`,
        className: `btn btn-sm ${item.slug === slug ? "btn-night" : "btn-outline"}`,
        text: item.label,
      })
    )
  );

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
          el("h1", { text: "Trung tâm Chính sách & Công bố Công khai" }),
          el("p", {
            className: "subpage-desc",
            text: "Đầy đủ 5 trang thông tin công khai theo Nghị định 52/2013, Nghị định 85/2021 và Luật Bảo vệ dữ liệu cá nhân 2025. Hỗ trợ in hoặc lưu PDF rõ nét.",
          })
        ),
        el(
          "button",
          {
            type: "button",
            className: "btn btn-night",
            on: { click: () => window.print() },
          },
          icon("print", 16),
          el("span", { text: "In / Lưu bản PDF" })
        )
      )
    ),
    el(
      "section",
      { style: "padding-block: 32px 56px;" },
      el("div", { className: "container" }, navStrip, bodyHost)
    )
  );

  mountPublicPage(`/phap-ly/${slug}`, page, "Chính sách công khai");

  try {
    const data = await api.get(`/api/v1/public/legal/${encodeURIComponent(slug)}`);
    if (!isRouteActive(routeGen)) return;
    document.title = `${data.title_vi} — TuneRight`;
    clear(bodyHost);

    bodyHost.appendChild(
      el(
        "div",
        { className: "print-only-header" },
        el(
          "div",
          { className: "flex items-center gap-3" },
          el("img", { src: "/assets/images/tuneright-logo.jpg", alt: "TuneRight", width: "38", height: "38" }),
          el(
            "div",
            {},
            el("div", { className: "fw-700", text: "TuneRight Việt Nam — Văn bản Chính sách Công khai" }),
            el("div", {
              className: "text-xs",
              text: `${data.title_vi} · Phiên bản ${data.version} · Hiệu lực từ ${formatDateVi(data.effective_date)}`,
            })
          )
        )
      )
    );

    bodyHost.appendChild(
      el(
        "article",
        { className: "panel" },
        el(
          "div",
          { className: "flex items-center justify-between gap-3 flex-wrap mb-4", style: "padding-bottom:14px; border-bottom:1px solid var(--line);" },
          el(
            "div",
            {},
            el("h2", { style: "font-size:24px;", text: data.title_vi }),
            el("div", {
              className: "text-xs text-muted mt-2",
              text: `Phiên bản ${data.version} · Hiệu lực từ ngày ${formatDateVi(data.effective_date)} · Cập nhật ngày ${formatDateVi(data.updated_at)}`,
            })
          ),
          el(
            "button",
            {
              type: "button",
              className: "btn btn-sm btn-outline no-print",
              on: { click: () => window.print() },
            },
            icon("print", 14),
            el("span", { text: "In văn bản này" })
          )
        ),
        renderMarkdown(data.content_md, { skipFirstH1: true }),
        el(
          "div",
          { className: "mt-6" },
          renderNotice("neutral", NATURAL_DISCLAIMERS.FOOTER, "Tuyên bố vai trò trung gian:")
        ),
        el("div", { className: "print-only-footer", text: NATURAL_DISCLAIMERS.FOOTER })
      )
    );
  } catch (err) {
    if (!isRouteActive(routeGen)) return;
    clear(bodyHost);
    bodyHost.appendChild(renderNotice("err", err.message || "Không tìm thấy trang chính sách yêu cầu."));
  }
}
