/**
 * Module M1 — Trang chủ (/) — R1/R2 Hero, 4-Pillar Floating Bar & Official 6-Color Composition.
 */

import { createZaloBadgeSvg, el, icon, svgEl } from "../dom.js";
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

let specialArcSeq = 0;
let heroBgWaveSeq = 0;
let heroCafeSeq = 0;

function createSpecialUnderlineSvg() {
  const gradId = `tr-special-arc-${++specialArcSeq}`;
  return svgEl(
    "svg",
    {
      viewBox: "0 0 184 18",
      class: "hero-special-underline",
      "aria-hidden": "true",
      preserveAspectRatio: "none",
    },
    svgEl(
      "defs",
      {},
      svgEl(
        "linearGradient",
        { id: gradId, x1: "0%", y1: "0%", x2: "100%", y2: "0%" },
        svgEl("stop", { offset: "0%", "stop-color": "#2563EB" }),
        svgEl("stop", { offset: "100%", "stop-color": "#6D28D9" })
      )
    ),
    svgEl("path", {
      d: "M4 13.5 Q 92 2.5 180 9.5",
      fill: "none",
      stroke: `url(#${gradId})`,
      "stroke-width": "4.2",
      "stroke-linecap": "round",
    })
  );
}

function createHeroBgWavesSvg() {
  const seq = ++heroBgWaveSeq;
  const wave1Id = `tr-hero-wave-1-${seq}`;
  const wave2Id = `tr-hero-wave-2-${seq}`;
  return svgEl(
    "svg",
    {
      viewBox: "0 0 1440 560",
      class: "hero-bg-waves",
      "aria-hidden": "true",
      preserveAspectRatio: "none",
    },
    svgEl(
      "defs",
      {},
      svgEl(
        "linearGradient",
        { id: wave1Id, x1: "0%", y1: "0%", x2: "100%", y2: "0%" },
        svgEl("stop", { offset: "0%", "stop-color": "#EDE9FE", "stop-opacity": "0.18" }),
        svgEl("stop", { offset: "45%", "stop-color": "#DDD6FE", "stop-opacity": "0.68" }),
        svgEl("stop", { offset: "100%", "stop-color": "#2563EB", "stop-opacity": "0.14" })
      ),
      svgEl(
        "linearGradient",
        { id: wave2Id, x1: "0%", y1: "0%", x2: "100%", y2: "0%" },
        svgEl("stop", { offset: "0%", "stop-color": "#C4B5FD", "stop-opacity": "0.24" }),
        svgEl("stop", { offset: "52%", "stop-color": "#6D28D9", "stop-opacity": "0.18" }),
        svgEl("stop", { offset: "100%", "stop-color": "#2563EB", "stop-opacity": "0.22" })
      )
    ),
    svgEl("path", {
      d: "M-40 430 C 260 510, 460 360, 760 405 C 1020 442, 1240 510, 1480 420 L 1480 560 L -40 560 Z",
      fill: `url(#${wave1Id})`,
    }),
    svgEl("path", {
      d: "M-40 485 C 240 435, 510 535, 810 470 C 1080 412, 1270 468, 1480 495 L 1480 560 L -40 560 Z",
      fill: `url(#${wave2Id})`,
    })
  );
}

function createHeroCafeScene() {
  const seq = ++heroCafeSeq;
  const lampId = `tr-lamp-aura-${seq}`;
  const noteGlowId = `tr-neon-note-glow-${seq}`;
  const cafeSvg = svgEl(
    "svg",
    {
      viewBox: "0 0 720 620",
      class: "hero-cafe-svg",
      "aria-hidden": "true",
      preserveAspectRatio: "xMidYMid slice",
    },
    svgEl(
      "defs",
      {},
      svgEl(
        "radialGradient",
        { id: lampId, cx: "50%", cy: "50%", r: "50%" },
        svgEl("stop", { offset: "0%", "stop-color": "#FDE68A", "stop-opacity": "0.62" }),
        svgEl("stop", { offset: "45%", "stop-color": "#F59E0B", "stop-opacity": "0.20" }),
        svgEl("stop", { offset: "100%", "stop-color": "#111936", "stop-opacity": "0" })
      ),
      svgEl(
        "filter",
        { id: noteGlowId, x: "-30%", y: "-30%", width: "160%", height: "160%" },
        svgEl("feGaussianBlur", { stdDeviation: "6", result: "blur" }),
        svgEl(
          "feMerge",
          {},
          svgEl("feMergeNode", { in: "blur" }),
          svgEl("feMergeNode", { in: "SourceGraphic" })
        )
      )
    ),
    // Subtle dark wall acoustic panels & hanging foliage silhouettes
    svgEl("rect", { x: "60", y: "34", width: "170", height: "230", rx: "10", fill: "#1B254B", opacity: "0.45" }),
    svgEl("rect", { x: "252", y: "48", width: "145", height: "190", rx: "10", fill: "#1B254B", opacity: "0.35" }),
    svgEl("path", { d: "M580 0 C570 42, 608 70, 594 114 C625 94, 646 58, 636 0 Z", fill: "#0F172A", opacity: "0.75" }),
    svgEl("path", { d: "M640 0 C635 36, 668 64, 654 96 C684 82, 696 46, 690 0 Z", fill: "#0F172A", opacity: "0.65" }),
    // Warm pendant ceiling lamp & glow
    svgEl("circle", { cx: "330", cy: "118", r: "140", fill: `url(#${lampId})` }),
    svgEl("path", { d: "M330 0 L330 62", stroke: "#090E22", "stroke-width": "3" }),
    svgEl("path", { d: "M286 88 C286 60, 374 60, 374 88 Z", fill: "#0F172A" }),
    svgEl("ellipse", { cx: "330", cy: "90", rx: "28", ry: "7", fill: "#FDE68A", opacity: "0.88" }),
    // Glowing purple neon music note on right wall
    svgEl(
      "g",
      { filter: `url(#${noteGlowId})` },
      svgEl("path", {
        d: "M628 288 L628 206 L681 192 L681 274",
        fill: "none",
        stroke: "#7C3AED",
        "stroke-width": "10",
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
        opacity: "0.74",
      }),
      svgEl("path", {
        d: "M628 220 L681 206",
        fill: "none",
        stroke: "#7C3AED",
        "stroke-width": "10",
        "stroke-linecap": "round",
        opacity: "0.74",
      }),
      svgEl("ellipse", {
        cx: "615",
        cy: "292",
        rx: "15",
        ry: "11",
        transform: "rotate(-20 615 292)",
        fill: "#7C3AED",
        opacity: "0.8",
      }),
      svgEl("ellipse", {
        cx: "668",
        cy: "278",
        rx: "15",
        ry: "11",
        transform: "rotate(-20 668 278)",
        fill: "#7C3AED",
        opacity: "0.8",
      }),
      svgEl("path", {
        d: "M628 288 L628 206 L681 192 L681 274",
        fill: "none",
        stroke: "#EDE9FE",
        "stroke-width": "4",
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
      }),
      svgEl("path", {
        d: "M628 220 L681 206",
        fill: "none",
        stroke: "#EDE9FE",
        "stroke-width": "4",
        "stroke-linecap": "round",
      }),
      svgEl("ellipse", {
        cx: "615",
        cy: "292",
        rx: "12",
        ry: "8.5",
        transform: "rotate(-20 615 292)",
        fill: "#EDE9FE",
      }),
      svgEl("ellipse", {
        cx: "668",
        cy: "278",
        rx: "12",
        ry: "8.5",
        transform: "rotate(-20 668 278)",
        fill: "#EDE9FE",
      })
    ),
    // Bistro cafe table & chair silhouettes
    svgEl("path", { d: "M420 430 L432 548 L484 548 L490 620 L424 620 Z", fill: "#090E22", opacity: "0.88" }),
    svgEl("path", { d: "M635 450 L692 450 L698 620 L640 620 Z", fill: "#090E22", opacity: "0.84" }),
    svgEl("rect", { x: "558", y: "476", width: "14", height: "144", fill: "#090E22", opacity: "0.94" }),
    svgEl("ellipse", { cx: "565", cy: "468", rx: "78", ry: "14", fill: "#0F172A" }),
    svgEl("ellipse", {
      cx: "565",
      cy: "466",
      rx: "76",
      ry: "11",
      fill: "none",
      stroke: "#F59E0B",
      "stroke-width": "1.2",
      opacity: "0.24",
    }),
    svgEl("rect", { x: "548", y: "442", width: "18", height: "20", rx: "3", fill: "#1B254B" })
  );

  return el(
    "div",
    { className: "hero-cafe-scene", "aria-hidden": "true" },
    el("div", { className: "cafe-glow-orb cafe-bokeh-1" }),
    el("div", { className: "cafe-glow-orb cafe-bokeh-2" }),
    el("div", { className: "cafe-glow-orb cafe-bokeh-3" }),
    cafeSvg
  );
}

const HERO_PILLARS = [
  { iconName: "shieldCheck", title: "Đúng pháp lý", desc: "Tuân thủ NĐ 17/2023" },
  { iconName: "zap", title: "Nhanh & Đơn giản", desc: "Quy trình gọn, hỗ trợ tận tình" },
  { iconName: "layers", title: "Minh bạch chi phí", desc: "Ước tính rõ ràng, không phát sinh" },
  { iconName: "chartUp", title: "Tăng giá trị kinh doanh", desc: "Không gian âm nhạc chuyên nghiệp, thu hút khách" },
];

export function renderHomePage() {
  const { bootstrap } = getState();
  const activeSalary = getActiveBaseSalary();
  const baseVnd = Number(activeSalary.amount_vnd || 2530000);
  // Illustrative 40 m² cafe in HCMC: 0.35 + (40 - 15) * 0.04 = 1.35 * base_salary * 1.0
  const illustrativeRoyalty = Math.round(1.35 * baseVnd);
  const salaryMillions = (baseVnd / 1_000_000).toFixed(2).replace(".", ",");

  const page = el("div", { className: "home-page" });

  /* 1. Asymmetric Hero Split (Soft Lavender Wave Left vs Pure CSS/SVG Cafe & Glass Card Right — Navy #111936) */
  const hero = el(
    "section",
    { className: "hero-section" },
    createHeroBgWavesSvg(),
    createHeroCafeScene(),
    el(
      "div",
      { className: "container hero-container" },
      el(
        "div",
        { className: "hero-grid" },
        el(
          "div",
          { className: "hero-left" },
          el(
            "h1",
            { className: "hero-h1" },
            el("span", { className: "hero-h1-line", text: "Rights Made Simple," }),
            el(
              "span",
              { className: "hero-h1-line" },
              document.createTextNode("Music Made "),
              el(
                "span",
                { className: "hero-h1-special-wrap" },
                el("span", { className: "hero-h1-special", text: "Special" }),
                createSpecialUnderlineSvg()
              )
            )
          ),
          el(
            "p",
            { className: "hero-subtitle-block" },
            el("strong", {
              className: "hero-subtitle-lead",
              text: "Từ Giai Điệu Âm Nhạc Đến Giá Trị Kinh Doanh – ",
            }),
            el("span", {
              text: "Giải pháp bản quyền âm nhạc trọn gói, đơn giản, nhanh chóng và minh bạch dành cho quán.",
            })
          ),
          el("p", {
            className: "hero-lead",
            text: "TuneRight đồng hành cùng chủ quán cà phê, trà sữa, pub nhỏ và phòng trà Acoustic tại Việt Nam. Chúng tôi giúp bạn sàng lọc nhu cầu dùng nhạc, ước tính trước chi phí tham khảo và nối thẳng tới đúng đơn vị quản lý bản quyền.",
          }),
          el(
            "div",
            { className: "hero-cta-cluster" },
            el(
              "div",
              { className: "hero-cta-row" },
              el(
                "a",
                { href: "/du-toan-chi-phi", className: "btn btn-gradient-purple btn-lg" },
                icon("calculator", 17),
                el("span", { text: "Ước tính chi phí quán bạn" }),
                icon("arrowRight", 16)
              ),
              el(
                "a",
                { href: "/sang-loc", className: "btn btn-outline-soft btn-lg" },
                icon("music", 16),
                el("span", { text: "Sàng lọc nhu cầu miễn phí" })
              )
            ),
            el(
              "div",
              { className: "hero-cta-row-secondary" },
              el(
                "button",
                {
                  type: "button",
                  className: "btn btn-zalo-soft btn-lg",
                  on: { click: () => openZaloModal() },
                },
                createZaloBadgeSvg(20),
                el("span", { text: "Nhắn Zalo hỏi nhanh" })
              )
            )
          )
        ),
        el(
          "div",
          { className: "hero-right-wrap" },
          el(
            "aside",
            { className: "hero-right hero-glass-card", "aria-label": "Tình huống minh họa chi phí quán 40 m²" },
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
                { className: "hero-split-col" },
                el(
                  "div",
                  { className: "hero-num-label" },
                  icon("layers", 15, "hero-num-icon is-purple"),
                  el("span", { text: "Tiền bản quyền tham khảo" })
                ),
                el("div", { className: "hero-num-val is-royalty tabular", text: formatVnd(illustrativeRoyalty) }),
                el("p", {
                  className: "hero-num-desc",
                  text: "Mỗi năm. Trả thẳng cho VCPMC, RIAV hoặc tác giả theo xác nhận thực tế.",
                })
              ),
              el(
                "div",
                { className: "hero-split-col" },
                el(
                  "div",
                  { className: "hero-num-label" },
                  icon("tag", 15, "hero-num-icon is-cyan"),
                  el("span", { text: "Phí hỗ trợ TuneRight" })
                ),
                el("div", { className: "hero-num-val is-fee tabular", text: "300k – 500k đ" }),
                el("p", {
                  className: "hero-num-desc",
                  text: "Mỗi quán một năm. Khoản riêng, hoàn toàn không gồm tiền bản quyền.",
                })
              )
            ),
            el("p", {
              className: "hero-demo-foot",
              text: `Tính tham khảo theo mức lương cơ sở ${salaryMillions} triệu đồng áp dụng từ tháng 7 năm 2026 (NĐ 161/2026). Mức chính thức và văn bản xác nhận quyền do đơn vị có thẩm quyền quyết định.`,
            })
          )
        )
      ),
      el(
        "div",
        { className: "hero-pillars-bar", "aria-label": "Bốn giá trị cốt lõi TuneRight" },
        ...HERO_PILLARS.map((p) =>
          el(
            "div",
            { className: "hero-pillar-item" },
            el("span", { className: "hero-pillar-icon" }, icon(p.iconName, 22)),
            el(
              "div",
              { className: "hero-pillar-copy" },
              el("div", { className: "hero-pillar-title", text: p.title }),
              el("div", { className: "hero-pillar-desc", text: p.desc })
            )
          )
        )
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
              className: "btn btn-zalo-soft",
              on: { click: () => openZaloModal() },
            },
            createZaloBadgeSvg(18),
            el("span", { text: "Nhắn Zalo trao đổi ngay" })
          ),
          el(
            "a",
            { href: "/tra-cuu-ho-so", className: "btn btn-outline-soft" },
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
        ),
        el(
          "div",
          { className: "home-guardrail-strip", "aria-label": "Nguyên tắc minh bạch của TuneRight" },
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
          el("a", { href: "/du-toan-chi-phi", className: "btn btn-gradient-purple", text: "Ước tính chi phí tham khảo" }),
          el("a", { href: "/sang-loc", className: "btn btn-outline-soft", text: "Gửi sàng lọc miễn phí" })
        )
      )
    )
  );
  page.appendChild(feesSection);

  mountPublicPage("/", page, "Hỗ trợ Quy trình Bản quyền Âm nhạc cho F&B & Acoustic");
}
