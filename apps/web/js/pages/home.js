/**
 * Module M1 — Trang chủ (/) — 100% Aligned with Mockup 01 & Mockup 06 (Mẫu 2).
 */

import { el, icon } from "../dom.js";
import {
  FIVE_STEPS,
  PACKAGE_LABELS,
  SURVEY_CITATION_NATURAL,
  formatVnd,
  labelOf,
} from "../labels.js";
import { getActiveBaseSalary, getState } from "../state.js";
import { mountPublicPage, openZaloModal } from "../components/layout.js";
import { createSoundwaveSvg } from "../components/soundwave.js";

export function renderHomePage() {
  const { bootstrap } = getState();
  const activeSalary = getActiveBaseSalary();
  const baseVnd = Number(activeSalary.amount_vnd || 2530000);
  // Illustrative 40 m² cafe in HCMC: 0.35 + (40 - 15) * 0.04 = 1.35 * base_salary * 1.0
  const illustrativeRoyalty = Math.round(1.35 * baseVnd);
  const salaryMillions = (baseVnd / 1_000_000).toFixed(2).replace(".", ",");

  const page = el("div", { className: "home-page" });

  /* 1. Asymmetric Hero Split (White Left vs Flat Night Blue #0E1726 Right) */
  const hero = el(
    "section",
    { className: "hero-section" },
    el(
      "div",
      { className: "container hero-grid" },
      el(
        "div",
        { className: "hero-left" },
        el(
          "div",
          {},
          el("h1", { className: "hero-h1", text: "Giữ giai điệu hay cho quán. Để thủ tục gọn lại." }),
          el("p", {
            className: "hero-tagline",
            text: "Rights Made Simple, Music Made Special — Đơn giản hóa bản quyền, thăng hoa trải nghiệm âm nhạc.",
          }),
          el("p", {
            className: "hero-lead",
            text: "TuneRight đồng hành cùng chủ quán cà phê, trà sữa, pub nhỏ và phòng trà Acoustic tại Việt Nam. Chúng tôi giúp bạn sàng lọc nhu cầu dùng nhạc, ước tính trước chi phí tham khảo và nối thẳng tới đúng đơn vị quản lý bản quyền.",
          }),
          el(
            "div",
            { className: "hero-cta-row" },
            el(
              "a",
              { href: "/du-toan-chi-phi", className: "btn btn-primary btn-lg" },
              el("span", { text: "Ước tính chi phí quán bạn" }),
              icon("arrowRight", 16)
            ),
            el("a", {
              href: "/sang-loc",
              className: "btn btn-outline btn-lg",
              text: "Sàng lọc nhu cầu miễn phí",
            }),
            el(
              "button",
              {
                type: "button",
                className: "btn btn-zalo btn-lg",
                on: { click: () => openZaloModal() },
              },
              icon("chat", 16),
              el("span", { text: "Nhắn Zalo hỏi nhanh" })
            )
          )
        ),
        el(
          "div",
          { className: "hero-trust-strip" },
          el(
            "div",
            {},
            el("strong", { text: "Không bán nhạc" }),
            document.createTextNode(" — chỉ hỗ trợ thủ tục & kết nối")
          ),
          el(
            "div",
            {},
            el("strong", { text: "Tách bạch 2 khoản phí" }),
            document.createTextNode(" — không thu gộp")
          ),
          el(
            "div",
            {},
            el("strong", { text: "Minh bạch 5 bước" }),
            document.createTextNode(" — tra cứu trực tuyến")
          )
        )
      ),
      el(
        "aside",
        { className: "hero-right", "aria-label": "Tình huống minh họa chi phí quán 40 m²" },
        el(
          "div",
          { className: "hero-demo-top" },
          el(
            "div",
            { className: "hero-demo-title-wrap" },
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
              el("div", { className: "hero-demo-title", text: "Tình huống minh họa" }),
              el("div", { className: "hero-demo-sub", text: "Quán cà phê 40 m² tại TP.HCM · Phát nhạc nền" })
            )
          ),
          el("span", { className: "hero-demo-ref", text: "NĐ 17/2023" })
        ),
        el(
          "div",
          { className: "hero-wave-row" },
          createSoundwaveSvg(),
          el(
            "div",
            { className: "hero-wave-meta" },
            el("div", { className: "hero-wave-meta-label", text: "Hai lớp quyền cần rõ" }),
            el("div", { className: "hero-wave-meta-val", text: "Tác giả · Bản ghi âm" })
          )
        ),
        el(
          "div",
          { className: "hero-split-nums" },
          el(
            "div",
            {},
            el("div", { className: "hero-num-label", text: "Tiền bản quyền tham khảo" }),
            el("div", { className: "hero-num-val tabular", text: formatVnd(illustrativeRoyalty) }),
            el("p", {
              className: "hero-num-desc",
              text: "Mỗi năm. Trả thẳng cho VCPMC, RIAV hoặc tác giả theo xác nhận thực tế.",
            })
          ),
          el(
            "div",
            {},
            el("div", { className: "hero-num-label", text: "Phí hỗ trợ TuneRight" }),
            el("div", { className: "hero-num-val tabular", text: "300k – 500k đ" }),
            el("p", {
              className: "hero-num-desc",
              text: "Mỗi quán một năm. Khoản riêng, hoàn toàn không gồm tiền bản quyền.",
            })
          )
        ),
        el("p", {
          className: "hero-demo-foot",
          text: `Tính tham khảo theo mức lương cơ sở ${salaryMillions} triệu đồng áp dụng từ tháng 7 năm 2026. Mức chính thức và văn bản xác nhận quyền do đơn vị có thẩm quyền quyết định.`,
        })
      )
    )
  );
  page.appendChild(hero);

  /* 2. 3+1 Hairline Fact Strip + Transparent Nov 2026 Survey Source */
  const facts = el(
    "section",
    { className: "fact-strip", "aria-label": "Ghi nhận thực tế từ chủ quán" },
    el(
      "div",
      { className: "container fact-grid" },
      el(
        "div",
        { className: "fact-col" },
        el("div", { className: "fact-figure tabular", text: "90%" }),
        el("p", {
          className: "fact-text",
          text: "khách đến quán thích không gian có nhạc nền liền mạch; 83% ngồi lâu hoặc quay lại.",
        })
      ),
      el(
        "div",
        { className: "fact-col" },
        el("div", { className: "fact-figure tabular", text: "55,6%" }),
        el("p", {
          className: "fact-text",
          text: "chủ quán vẫn đang bỏ qua thủ tục vì chưa rõ cách tính tiền và nơi liên hệ.",
        })
      ),
      el(
        "div",
        { className: "fact-col" },
        el("div", { className: "fact-figure is-zalo", text: "Zalo" }),
        el("p", {
          className: "fact-text",
          text: "là kênh được nhiều chủ quán chọn nhất để trao đổi nhanh từng bước hồ sơ.",
        })
      ),
      el(
        "div",
        { className: "fact-col" },
        el("p", { className: "fact-source", text: SURVEY_CITATION_NATURAL })
      )
    )
  );
  page.appendChild(facts);

  /* 3. 5-Step Process (Ruled Horizontal List) & Responsibility Split */
  const processSection = el(
    "section",
    { className: "process-section" },
    el(
      "div",
      { className: "container process-grid" },
      el(
        "div",
        { className: "process-sticky" },
        el("h2", { text: "Năm bước đi thẳng vào việc." }),
        el("p", {
          text: "Không dùng lời hù dọa phạt tiền. Chúng tôi cùng bạn kiểm tra hiện trạng dùng nhạc của quán, chuẩn bị giấy tờ gọn gàng và theo dõi đến khi nhận đủ phản hồi.",
        }),
        el(
          "div",
          { className: "process-cta-stack" },
          el(
            "button",
            {
              type: "button",
              className: "btn btn-zalo",
              on: { click: () => openZaloModal() },
            },
            icon("chat", 15),
            el("span", { text: "Nhắn Zalo trao đổi ngay" })
          ),
          el(
            "a",
            { href: "/tra-cuu-ho-so", className: "btn btn-outline" },
            icon("search", 15),
            el("span", { text: "Tra cứu tiến độ hồ sơ hiện có" })
          )
        )
      ),
      el(
        "div",
        {},
        el(
          "div",
          { className: "ruled-steps" },
          ...FIVE_STEPS.map((st) =>
            el(
              "div",
              { className: "ruled-step-row" },
              el("span", { className: "ruled-step-num", text: `0${st.num}` }),
              el("span", { className: "ruled-step-title", text: st.shortTitle }),
              el("span", { className: "ruled-step-desc", text: st.homeDesc })
            )
          )
        ),
        el(
          "div",
          { className: "resp-grid" },
          el(
            "div",
            {},
            el("div", { className: "resp-col-head", text: "TUNERIGHT PHỤ TRÁCH" }),
            el(
              "ul",
              { className: "resp-list" },
              el("li", { text: "Sàng lọc nhu cầu miễn phí và lập danh mục giấy tờ cho từng quán." }),
              el("li", { text: "Cung cấp công cụ ước tính tham khảo tách bạch 2 khoản chi phí." }),
              el("li", { text: "Kết nối đầu mối, hỗ trợ hồ sơ và nhắc lịch gia hạn hằng năm." }),
              el("li", { text: "Chỉ nộp thay khi có giấy ủy quyền hợp lệ theo Bộ luật Dân sự." })
            )
          ),
          el(
            "div",
            {},
            el("div", { className: "resp-col-head is-muted", text: "VCPMC, RIAV & TÁC GIẢ PHỤ TRÁCH" }),
            el(
              "ul",
              { className: "resp-list" },
              el("li", { text: "Nắm giữ hoặc đại diện tập thể hợp pháp đối với bài hát và bản ghi âm." }),
              el("li", { text: "Thẩm định thực tế và quyết định mức tiền bản quyền chính thức." }),
              el("li", { text: "Ký thỏa thuận và cấp văn bản xác nhận quyền sử dụng âm nhạc." }),
              el("li", { text: "Trực tiếp tiếp nhận khoản tiền bản quyền từ chủ cơ sở kinh doanh." })
            )
          )
        )
      )
    )
  );
  page.appendChild(processSection);

  /* 4. Editorial Directory Service Fee Schedule */
  const defaultRows = [
    {
      code: "PKG_SCREENING",
      name: "Sàng lọc nhu cầu ban đầu",
      desc: "Bản tóm tắt 2 lớp quyền, danh sách giấy tờ cần chuẩn bị và gợi ý nơi liên hệ phù hợp ngay trên web.",
      feeLabel: "Miễn phí",
      isFree: true,
    },
    {
      code: "PKG_BGM_YEARLY",
      name: "Hỗ trợ quán mở nhạc nền",
      desc: "Rà soát nguồn nhạc nền, chuẩn hóa hồ sơ, hướng dẫn tự nộp hoặc nộp thay theo ủy quyền và nhắc gia hạn cả năm.",
      feeLabel: "300.000 – 500.000 đ / năm",
      isFree: false,
    },
    {
      code: "PKG_ACOUSTIC_SHOW",
      name: "Hỗ trợ đêm nhạc Acoustic nhỏ",
      desc: "Tổng hợp danh mục bài hát biểu diễn trực tiếp, lập hồ sơ kê khai và theo dõi phản hồi trước, sau chương trình.",
      feeLabel: "500.000 – 1.500.000 đ / đêm",
      isFree: false,
    },
  ];

  const apiPackages = bootstrap?.service_packages || [];
  const feeRows =
    apiPackages.length > 0
      ? defaultRows.map((row) => {
          const found = apiPackages.find((p) => p.code === row.code);
          if (!found) return row;
          const isFree = Number(found.fee_max_vnd) === 0;
          const unitClean = found.code === "PKG_BGM_YEARLY" ? "năm" : found.code === "PKG_ACOUSTIC_SHOW" ? "đêm" : "";
          const feeLabel = isFree
            ? "Miễn phí"
            : `${new Intl.NumberFormat("vi-VN").format(found.fee_min_vnd)} – ${new Intl.NumberFormat("vi-VN").format(found.fee_max_vnd)} đ / ${unitClean}`;
          return {
            code: found.code,
            name: labelOf(PACKAGE_LABELS, found.code, found.name_vi),
            desc: row.desc,
            feeLabel,
            isFree,
          };
        })
      : defaultRows;

  const feesSection = el(
    "section",
    { className: "fees-section" },
    el(
      "div",
      { className: "container" },
      el(
        "div",
        { className: "fees-head" },
        el("h2", { text: "Khung phí hỗ trợ thủ tục của TuneRight" }),
        el("span", {
          className: "fees-note",
          text: "Tách riêng hoàn toàn với tiền bản quyền · Hủy trước bước 3 hoàn đủ 100% · Bước 3–4 hoàn 50%",
        })
      ),
      el(
        "div",
        { className: "fees-directory table-wrap" },
        el(
          "table",
          { className: "tr-table" },
          el(
            "thead",
            {},
            el(
              "tr",
              {},
              el("th", { text: "HẠNG MỤC HỖ TRỢ" }),
              el("th", { text: "NHỮNG GÌ CHỦ QUÁN NHẬN ĐƯỢC" }),
              el("th", { className: "col-right", text: "PHÍ DỊCH VỤ TUNERIGHT" })
            )
          ),
          el(
            "tbody",
            {},
            ...feeRows.map((row) =>
              el(
                "tr",
                {},
                el("td", { className: "fw-700 text-night", text: row.name }),
                el("td", { text: row.desc }),
                el("td", {
                  className: `col-right fee-amount-cell ${row.isFree ? "is-free" : ""}`.trim(),
                  text: row.feeLabel,
                })
              )
            )
          )
        )
      ),
      el(
        "div",
        { className: "flex flex-wrap items-center justify-between gap-3 mt-6" },
        el("span", {
          className: "text-sm text-muted",
          text: "Cần xem nhanh chi phí dự kiến trước khi quyết định? Thử ngay công cụ ước tính không cần đăng nhập.",
        }),
        el(
          "div",
          { className: "flex flex-wrap gap-2" },
          el("a", { href: "/du-toan-chi-phi", className: "btn btn-primary", text: "Ước tính chi phí tham khảo" }),
          el("a", { href: "/sang-loc", className: "btn btn-outline", text: "Gửi sàng lọc miễn phí" })
        )
      )
    )
  );
  page.appendChild(feesSection);

  mountPublicPage("/", page, "Hỗ trợ Quy trình Bản quyền Âm nhạc cho F&B & Acoustic");
}
