/**
 * Safe Pure-DOM Markdown Renderer for M5 Knowledge Articles & 5 Public Legal Pages.
 * Parses headings, paragraphs, unordered/ordered lists, Markdown tables, bold, italic, and code
 * strictly into DOM nodes using textContent. Also cleans any [CHỜ CẬP NHẬT...] placeholders.
 * Guaranteed linear-time termination (zero infinite loop risk on malformed Markdown — EV-14).
 */

import { el } from "./dom.js";
import { humanizeText } from "./labels.js";

function renderInline(container, rawText) {
  const clean = humanizeText(rawText);
  const pattern = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g;
  let lastIdx = 0;
  let match;

  while ((match = pattern.exec(clean)) !== null) {
    if (match.index > lastIdx) {
      container.appendChild(document.createTextNode(clean.slice(lastIdx, match.index)));
    }
    const token = match[0];
    if (token.startsWith("**") && token.endsWith("**")) {
      container.appendChild(el("strong", { text: token.slice(2, -2) }));
    } else if (token.startsWith("*") && token.endsWith("*")) {
      container.appendChild(el("em", { text: token.slice(1, -1) }));
    } else if (token.startsWith("`") && token.endsWith("`")) {
      const inner = token.slice(1, -1);
      if (inner.includes("Đang hoàn thiện")) {
        container.appendChild(el("em", { text: inner }));
      } else {
        container.appendChild(el("code", { text: inner }));
      }
    }
    lastIdx = pattern.lastIndex;
  }

  if (lastIdx < clean.length) {
    container.appendChild(document.createTextNode(clean.slice(lastIdx)));
  }
}

function parseTableRow(line) {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

function isTableSeparator(line) {
  const trimmed = line.trim();
  return /^\|?[\s:-]+\|[\s|:-]+$/.test(trimmed);
}

function matchHeading(trimmed) {
  const m = /^(#{1,6})\s+(.*)$/.exec(trimmed);
  if (!m) return null;
  return { level: m[1].length, content: m[2] };
}

function isTableStart(lines, idx) {
  return (
    idx + 1 < lines.length &&
    lines[idx].trim().startsWith("|") &&
    isTableSeparator(lines[idx + 1])
  );
}

function isUnorderedListLine(trimmed) {
  return /^[-*]\s+/.test(trimmed);
}

function isOrderedListLine(trimmed) {
  return /^\d+\.\s+/.test(trimmed);
}

function startsBlock(lines, idx) {
  const trimmed = lines[idx].trim();
  if (!trimmed) return true;
  if (matchHeading(trimmed)) return true;
  if (isTableStart(lines, idx)) return true;
  if (isUnorderedListLine(trimmed)) return true;
  if (isOrderedListLine(trimmed)) return true;
  return false;
}

export function renderMarkdown(markdownText, { skipFirstH1 = false } = {}) {
  const root = el("div", { className: "prose" });
  const lines = String(markdownText || "").replace(/\r\n/g, "\n").split("\n");
  let i = 0;
  let skippedH1 = false;

  while (i < lines.length) {
    const startIdx = i;
    const trimmed = lines[i].trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    // Headings (# through ######)
    const heading = matchHeading(trimmed);
    if (heading) {
      if (heading.level === 1 && skipFirstH1 && !skippedH1) {
        skippedH1 = true;
        i += 1;
        continue;
      }
      const tag = heading.level <= 1 ? "h1" : heading.level === 2 ? "h2" : heading.level === 3 ? "h3" : "h4";
      const h = el(tag);
      renderInline(h, heading.content);
      root.appendChild(h);
      i += 1;
      continue;
    }

    // Markdown Table
    if (isTableStart(lines, i)) {
      const headerCells = parseTableRow(trimmed);
      i += 2;
      const bodyRows = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        bodyRows.push(parseTableRow(lines[i]));
        i += 1;
      }
      const thead = el("thead", {}, el("tr", {}, ...headerCells.map((cell) => {
        const th = el("th");
        renderInline(th, cell);
        return th;
      })));
      const tbody = el("tbody", {}, ...bodyRows.map((row) =>
        el("tr", {}, ...row.map((cell) => {
          const td = el("td");
          renderInline(td, cell);
          return td;
        }))
      ));
      root.appendChild(el("div", { className: "table-wrap" }, el("table", { className: "tr-table" }, thead, tbody)));
      continue;
    }

    // Unordered List
    if (isUnorderedListLine(trimmed)) {
      const ul = el("ul");
      while (i < lines.length && isUnorderedListLine(lines[i].trim())) {
        const li = el("li");
        renderInline(li, lines[i].trim().replace(/^[-*]\s+/, ""));
        ul.appendChild(li);
        i += 1;
      }
      root.appendChild(ul);
      continue;
    }

    // Ordered List
    if (isOrderedListLine(trimmed)) {
      const ol = el("ol");
      while (i < lines.length && isOrderedListLine(lines[i].trim())) {
        const li = el("li");
        renderInline(li, lines[i].trim().replace(/^\d+\.\s+/, ""));
        ol.appendChild(li);
        i += 1;
      }
      root.appendChild(ol);
      continue;
    }

    // Paragraph (always consumes at least the current line to guarantee forward progress)
    const paraLines = [trimmed];
    i += 1;
    while (i < lines.length && !startsBlock(lines, i)) {
      paraLines.push(lines[i].trim());
      i += 1;
    }
    const p = el("p");
    renderInline(p, paraLines.join(" "));
    root.appendChild(p);

    // Defensive progress invariant
    if (i <= startIdx) {
      i = startIdx + 1;
    }
  }

  return root;
}
