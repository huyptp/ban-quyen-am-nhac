/**
 * Module M5 — Knowledge Base (/kien-thuc, /kien-thuc/:slug) & FAQ (/hoi-dap)
 * Reads live content from /api/v1/public/knowledge* and renders safely via markdown.js.
 */

import { clear, el, icon } from "../dom.js";
import { NATURAL_DISCLAIMERS, formatDateVi } from "../labels.js";
import { renderMarkdown } from "../markdown.js";
import { api } from "../api.js";
import { getRouteGeneration, isRouteActive } from "../router.js";
import { mountPublicPage, openZaloModal, renderNotice } from "../components/layout.js";

const TOPICS = [
  "Tất cả chủ đề",
  "Spotify/YouTube cá nhân vs thương mại",
  "Hai lớp quyền Tác giả & Liên quan",
  "Nhạc nền quán cà phê",
  "Live Acoustic",
  "Quy trình 5 bước",
];

export async function renderKnowledgeListPage({ generation } = {}) {
  const routeGen = generation ?? getRouteGeneration();
  let selectedTopic = "";
  let searchQuery = "";
  let reqSeq = 0;
  let activeController = null;
  const listHost = el("div", { "aria-live": "polite" });

  async function loadArticles() {
    reqSeq += 1;
    const seq = reqSeq;
    if (activeController) activeController.abort();
    activeController = new AbortController();
    clear(listHost);
    listHost.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải danh sách bài viết..." }));
    try {
      const qs = new URLSearchParams({ article_type: "ARTICLE" });
      if (selectedTopic) qs.set("topic", selectedTopic);
      if (searchQuery.trim()) qs.set("q", searchQuery.trim());
      const data = await api.get(`/api/v1/public/knowledge?${qs.toString()}`, { signal: activeController.signal });
      if (seq !== reqSeq || !isRouteActive(routeGen)) return;
      const articles = data.articles || [];
      clear(listHost);

      if (articles.length === 0) {
        const hasFilters = Boolean(selectedTopic || searchQuery.trim());
        listHost.appendChild(
          el(
            "div",
            { className: "panel-studio flex items-center justify-between gap-3 flex-wrap" },
            el("p", { className: "text-sm text-muted", text: "Chưa có bài viết khớp từ khóa hoặc chủ đề đang chọn." }),
            hasFilters
              ? el("button", {
                  type: "button",
                  className: "btn btn-sm btn-outline",
                  text: "Xóa bộ lọc",
                  on: {
                    click: () => {
                      selectedTopic = "";
                      searchQuery = "";
                      searchInput.value = "";
                      renderTopicChips();
                      loadArticles();
                    },
                  },
                })
              : null
          )
        );
        return;
      }

      const list = el("div", { className: "article-list" });
      articles.forEach((art) => {
        list.appendChild(
          el(
            "article",
            { className: "article-row" },
            el(
              "div",
              { className: "prose-68" },
              el("span", { className: "badge badge-neutral mb-2", text: art.topic }),
              el(
                "h2",
                { className: "text-19 mt-1-5" },
                el("a", { href: `/kien-thuc/${art.slug}`, className: "article-row-title", text: art.title_vi })
              ),
              el("p", { className: "text-sm text-muted mt-2", text: art.summary_vi }),
              el("div", {
                className: "text-xs text-subtle mt-2",
                text: `Cập nhật ngày ${formatDateVi(art.updated_at)}`,
              })
            ),
            el(
              "a",
              { href: `/kien-thuc/${art.slug}`, className: "btn btn-outline btn-sm shrink-0" },
              el("span", { text: "Đọc chi tiết" }),
              icon("arrowRight", 14)
            )
          )
        );
      });
      listHost.appendChild(list);
    } catch (err) {
      if (err?.aborted || seq !== reqSeq || !isRouteActive(routeGen)) return;
      clear(listHost);
      listHost.appendChild(renderNotice("err", err.message || "Không thể tải bài viết kiến thức."));
    }
  }

  const searchInput = el("input", {
    type: "search",
    className: "form-input",
    placeholder: "Tìm chủ đề như Spotify, VCPMC, RIAV, Acoustic, Nghị định 17...",
    "aria-label": "Tìm bài viết kiến thức âm nhạc",
  });

  const topicStrip = el("div", { className: "chip-group" });
  function renderTopicChips() {
    clear(topicStrip);
    TOPICS.forEach((t) => {
      const value = t === "Tất cả chủ đề" ? "" : t;
      const active = selectedTopic === value;
      topicStrip.appendChild(
        el("button", {
          type: "button",
          className: `toggle-chip ${active ? "is-selected" : ""}`.trim(),
          text: t,
          on: {
            click: () => {
              selectedTopic = value;
              renderTopicChips();
              loadArticles();
            },
          },
        })
      );
    });
  }
  renderTopicChips();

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
          el("h1", { text: "Kiến thức bản quyền âm nhạc cho quán" }),
          el("p", {
            className: "subpage-desc",
            text: "Giải thích dễ hiểu, trung tính và thực tế về cách phát nhạc nền, tổ chức đêm nhạc Acoustic và phân biệt hai lớp quyền tại Việt Nam.",
          })
        ),
        el(
          "div",
          { className: "flex gap-2" },
          el("a", { href: "/kien-thuc", className: "btn btn-night", text: "Bài viết hướng dẫn" }),
          el("a", { href: "/hoi-dap", className: "btn btn-outline", text: "Hỏi đáp thường gặp" })
        )
      )
    ),
    el(
      "section",
      { className: "section-pad" },
      el(
        "div",
        { className: "container" },
        el(
          "form",
          {
            className: "flex flex-wrap gap-2 mb-4",
            on: {
              submit: (e) => {
                e.preventDefault();
                searchQuery = searchInput.value;
                loadArticles();
              },
            },
          },
          el("div", { className: "flex-grow-280" }, searchInput),
          el("button", { type: "submit", className: "btn btn-primary", text: "Tìm bài viết" })
        ),
        el("div", { className: "mb-6" }, topicStrip),
        listHost,
        el("div", { className: "mt-6" }, renderNotice("warn", NATURAL_DISCLAIMERS.ARTICLE, "Lưu ý phạm vi bài viết:"))
      )
    )
  );

  mountPublicPage("/kien-thuc", page, "Kiến thức bản quyền âm nhạc");
  await loadArticles();
}

export async function renderKnowledgeDetailPage({ params, generation }) {
  const routeGen = generation ?? getRouteGeneration();
  const host = el("div", { className: "container section-pad-lg" });
  host.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải nội dung bài viết..." }));
  mountPublicPage("/kien-thuc", host, "Bài viết kiến thức");

  try {
    const art = await api.get(`/api/v1/public/knowledge/${encodeURIComponent(params.slug)}`);
    if (!isRouteActive(routeGen)) return;
    document.title = `${art.title_vi} — TuneRight`;
    clear(host);

    host.appendChild(
      el(
        "div",
        { className: "print-only-header" },
        el(
          "div",
          { className: "flex items-center gap-3" },
          el("img", { src: "/assets/images/tuneright-logo.jpg", alt: "TuneRight", width: "36", height: "36" }),
          el("div", { className: "fw-700", text: "TuneRight Việt Nam — Kiến thức bản quyền âm nhạc" })
        )
      )
    );

    host.appendChild(
      el(
        "div",
        { className: "flex items-center justify-between gap-3 flex-wrap mb-4 no-print" },
        el(
          "a",
          { href: "/kien-thuc", className: "btn btn-sm btn-outline" },
          icon("arrowLeft", 14),
          el("span", { text: "Về danh sách kiến thức" })
        ),
        el(
          "button",
          { type: "button", className: "btn btn-sm btn-outline", on: { click: () => window.print() } },
          icon("print", 14),
          el("span", { text: "In bài viết" })
        )
      )
    );

    host.appendChild(
      el(
        "div",
        { className: "prose-78" },
        el(
          "div",
          { className: "flex items-center gap-3 flex-wrap mb-3" },
          el("span", { className: "badge badge-info", text: art.topic }),
          el("span", { className: "text-xs text-muted", text: `Cập nhật ngày ${formatDateVi(art.updated_at)}` })
        ),
        el("h1", { text: art.title_vi }),
        el("p", { className: "subpage-desc mt-3 mb-6", text: art.summary_vi }),
        renderMarkdown(art.content_md),
        el("div", { className: "mt-6" }, renderNotice("warn", NATURAL_DISCLAIMERS.ARTICLE, "Lưu ý phạm vi bài viết:")),
        el(
          "div",
          { className: "handoff-strip no-print" },
          el(
            "div",
            {},
            el("div", { className: "fw-700 text-night", text: "Cần xem nhanh chi phí hoặc kiểm tra trường hợp quán của bạn?" }),
            el("div", { className: "text-sm text-muted", text: "Ước tính chi phí tách bạch 2 khoản hoặc nhận checklist giấy tờ miễn phí." })
          ),
          el(
            "div",
            { className: "flex flex-wrap gap-2" },
            el("a", { href: "/du-toan-chi-phi", className: "btn btn-primary", text: "Ước tính chi phí" }),
            el("a", { href: "/sang-loc", className: "btn btn-night", text: "Sàng lọc miễn phí" }),
            el(
              "button",
              { type: "button", className: "btn btn-zalo", on: { click: () => openZaloModal() } },
              icon("chat", 15),
              el("span", { text: "Hỏi Zalo" })
            )
          )
        )
      )
    );
  } catch (err) {
    if (!isRouteActive(routeGen)) return;
    clear(host);
    host.appendChild(renderNotice("err", err.message || "Không tìm thấy bài viết kiến thức yêu cầu."));
    host.appendChild(el("a", { href: "/kien-thuc", className: "btn btn-outline mt-4", text: "Quay lại Kiến thức" }));
  }
}

export async function renderFaqPage({ generation } = {}) {
  const routeGen = generation ?? getRouteGeneration();
  let selectedTopic = "";
  let searchQuery = "";
  let reqSeq = 0;
  let activeController = null;
  const listHost = el("div", { "aria-live": "polite" });

  async function loadFaqs() {
    reqSeq += 1;
    const seq = reqSeq;
    if (activeController) activeController.abort();
    activeController = new AbortController();
    clear(listHost);
    listHost.appendChild(el("p", { className: "text-sm text-muted", text: "Đang tải danh sách câu hỏi thường gặp..." }));
    try {
      const qs = new URLSearchParams({ article_type: "FAQ" });
      if (selectedTopic) qs.set("topic", selectedTopic);
      if (searchQuery.trim()) qs.set("q", searchQuery.trim());
      const data = await api.get(`/api/v1/public/knowledge?${qs.toString()}`, { signal: activeController.signal });
      if (seq !== reqSeq || !isRouteActive(routeGen)) return;
      const faqs = data.faqs || [];
      clear(listHost);

      if (faqs.length === 0) {
        const hasFilters = Boolean(selectedTopic || searchQuery.trim());
        listHost.appendChild(
          el(
            "div",
            { className: "panel-studio flex items-center justify-between gap-3 flex-wrap" },
            el("p", { className: "text-sm text-muted", text: "Không tìm thấy câu hỏi phù hợp với từ khóa hoặc chủ đề đang chọn." }),
            hasFilters
              ? el("button", {
                  type: "button",
                  className: "btn btn-sm btn-outline",
                  text: "Xóa bộ lọc",
                  on: {
                    click: () => {
                      selectedTopic = "";
                      searchQuery = "";
                      searchInput.value = "";
                      renderTopicChips();
                      loadFaqs();
                    },
                  },
                })
              : null
          )
        );
        return;
      }

      const wrap = el("div", { className: "border-t-line" });
      faqs.forEach((fq, idx) => {
        wrap.appendChild(
          el(
            "details",
            { className: "faq-item", open: idx === 0 },
            el(
              "summary",
              {},
              el("span", { text: fq.title_vi }),
              icon("chevronDown", 16)
            ),
            el(
              "div",
              { className: "faq-answer" },
              el("p", { text: fq.content_md || fq.summary_vi }),
              el("span", { className: "badge badge-neutral mt-2", text: fq.topic })
            )
          )
        );
      });
      listHost.appendChild(wrap);
    } catch (err) {
      if (err?.aborted || seq !== reqSeq || !isRouteActive(routeGen)) return;
      clear(listHost);
      listHost.appendChild(renderNotice("err", err.message || "Không thể tải mục Hỏi đáp."));
    }
  }

  const searchInput = el("input", {
    type: "search",
    className: "form-input",
    placeholder: "Tìm câu hỏi về hoàn phí, giấy ủy quyền, Spotify, bảo mật giấy tờ...",
    "aria-label": "Tìm câu hỏi thường gặp",
  });

  const topicStrip = el("div", { className: "chip-group" });
  function renderTopicChips() {
    clear(topicStrip);
    TOPICS.forEach((t) => {
      const value = t === "Tất cả chủ đề" ? "" : t;
      const active = selectedTopic === value;
      topicStrip.appendChild(
        el("button", {
          type: "button",
          className: `toggle-chip ${active ? "is-selected" : ""}`.trim(),
          text: t,
          on: {
            click: () => {
              selectedTopic = value;
              renderTopicChips();
              loadFaqs();
            },
          },
        })
      );
    });
  }
  renderTopicChips();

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
          el("h1", { text: "Câu hỏi thường gặp" }),
          el("p", {
            className: "subpage-desc",
            text: "Giải đáp rõ ràng về vai trò trung gian, tách bạch phí dịch vụ với tiền bản quyền, Giấy ủy quyền và quyền dữ liệu cá nhân.",
          })
        ),
        el(
          "div",
          { className: "flex gap-2" },
          el("a", { href: "/kien-thuc", className: "btn btn-outline", text: "Bài viết hướng dẫn" }),
          el("a", { href: "/hoi-dap", className: "btn btn-night", text: "Hỏi đáp thường gặp" })
        )
      )
    ),
    el(
      "section",
      { className: "section-pad" },
      el(
        "div",
        { className: "container" },
        el(
          "form",
          {
            className: "flex flex-wrap gap-2 mb-4",
            on: {
              submit: (e) => {
                e.preventDefault();
                searchQuery = searchInput.value;
                loadFaqs();
              },
            },
          },
          el("div", { className: "flex-grow-280" }, searchInput),
          el("button", { type: "submit", className: "btn btn-primary", text: "Tìm câu hỏi" })
        ),
        el("div", { className: "mb-6" }, topicStrip),
        listHost,
        el("div", { className: "mt-6" }, renderNotice("warn", NATURAL_DISCLAIMERS.ARTICLE, "Lưu ý phạm vi thông tin:"))
      )
    )
  );

  mountPublicPage("/hoi-dap", page, "Hỏi đáp thường gặp");
  await loadFaqs();
}
