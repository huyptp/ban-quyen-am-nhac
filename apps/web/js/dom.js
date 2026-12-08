/**
 * Safe DOM Construction & Consistent Single-Stroke SVG Icon Library.
 * Pure DOM API construction using textContent and addEventListener (no HTML string injection, no inline handlers, no emoji).
 */

const SVG_NS = "http://www.w3.org/2000/svg";

/**
 * Create a DOM element safely using textContent and addEventListener.
 * @param {string} tag
 * @param {Record<string, any>} [props]
 * @param {...any} children
 * @returns {HTMLElement}
 */
export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  if (props) {
    for (const [key, val] of Object.entries(props)) {
      if (val === undefined || val === null || val === false) continue;
      if (key === "className") {
        node.className = String(val);
      } else if (key === "text") {
        node.textContent = String(val);
      } else if (key === "dataset" && typeof val === "object") {
        for (const [dk, dv] of Object.entries(val)) {
          if (dv !== undefined && dv !== null) {
            node.dataset[dk] = String(dv);
          }
        }
      } else if (key === "on" && typeof val === "object") {
        for (const [evName, handler] of Object.entries(val)) {
          if (typeof handler === "function") {
            node.addEventListener(evName, handler);
          }
        }
      } else if (key === "checked" || key === "disabled" || key === "required" || key === "selected" || key === "open" || key === "readOnly" || key === "multiple") {
        node[key] = Boolean(val);
      } else if (key === "value" && (tag === "input" || tag === "textarea" || tag === "select" || tag === "option")) {
        node.value = String(val);
      } else {
        const lowerKey = key.toLowerCase();
        if (lowerKey === "style" || lowerKey.startsWith("on")) continue;
        node.setAttribute(key, val === true ? "" : String(val));
      }
    }
  }
  appendChildren(node, children);
  return node;
}

export function appendChildren(parent, items) {
  for (const child of items) {
    if (child === null || child === undefined || child === false) continue;
    if (Array.isArray(child)) {
      appendChildren(parent, child);
    } else if (child instanceof Node) {
      parent.appendChild(child);
    } else {
      parent.appendChild(document.createTextNode(String(child)));
    }
  }
}

export function clear(node) {
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

export function svgEl(tag, attrs = {}, ...children) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v !== undefined && v !== null) {
      node.setAttribute(k, String(v));
    }
  }
  for (const ch of children) {
    if (ch instanceof Node) node.appendChild(ch);
  }
  return node;
}

/**
 * Authored 1.8px stroke SVG icons — consistent across every screen.
 */
const ICON_SHAPES = {
  chat: [
    ["path", { d: "M21 11.5a8.5 8.5 0 0 1-8.5 8.5 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8A8.5 8.5 0 0 1 12.5 3 8.5 8.5 0 0 1 21 11.5Z" }],
  ],
  headphones: [
    ["path", { d: "M4 14v-2a8 8 0 0 1 16 0v2" }],
    ["rect", { x: "3", y: "13", width: "4", height: "7", rx: "2" }],
    ["rect", { x: "17", y: "13", width: "4", height: "7", rx: "2" }],
  ],
  calculator: [
    ["rect", { x: "5", y: "3", width: "14", height: "18", rx: "2" }],
    ["rect", { x: "8", y: "6", width: "8", height: "3", rx: "0.5" }],
    ["circle", { cx: "8.5", cy: "12.5", r: "0.8", fill: "currentColor", stroke: "none" }],
    ["circle", { cx: "12", cy: "12.5", r: "0.8", fill: "currentColor", stroke: "none" }],
    ["circle", { cx: "15.5", cy: "12.5", r: "0.8", fill: "currentColor", stroke: "none" }],
    ["circle", { cx: "8.5", cy: "16.5", r: "0.8", fill: "currentColor", stroke: "none" }],
    ["circle", { cx: "12", cy: "16.5", r: "0.8", fill: "currentColor", stroke: "none" }],
    ["circle", { cx: "15.5", cy: "16.5", r: "0.8", fill: "currentColor", stroke: "none" }],
  ],
  zap: [
    ["path", { d: "M13 2 4 14h7l-1 8 9-12h-7l1-8Z" }],
  ],
  layers: [
    ["path", { d: "m12 3 9 4.5-9 4.5-9-4.5L12 3Z" }],
    ["path", { d: "m3 12 9 4.5 9-4.5" }],
    ["path", { d: "m3 16.5 9 4.5 9-4.5" }],
  ],
  chartUp: [
    ["rect", { x: "4", y: "14", width: "3.5", height: "6", rx: "0.8" }],
    ["rect", { x: "10.25", y: "10.5", width: "3.5", height: "9.5", rx: "0.8" }],
    ["rect", { x: "16.5", y: "7", width: "3.5", height: "13", rx: "0.8" }],
    ["path", { d: "M4 9.5 11.5 4l3.5 2.5L20 3" }],
    ["path", { d: "M16.5 3H20v3.5" }],
  ],
  tag: [
    ["path", { d: "M20.5 13.4 13.4 20.5a2 2 0 0 1-2.8 0L3.5 13.4V4.5a1 1 0 0 1 1-1h8.9l7.1 7.1a2 2 0 0 1 0 2.8Z" }],
    ["circle", { cx: "8.5", cy: "8.5", r: "1.2", fill: "currentColor", stroke: "none" }],
  ],
  arrowRight: [
    ["path", { d: "M5 12h14" }],
    ["path", { d: "m13 6 6 6-6 6" }],
  ],
  arrowLeft: [
    ["path", { d: "M19 12H5" }],
    ["path", { d: "m11 6-6 6 6 6" }],
  ],
  search: [
    ["circle", { cx: "11", cy: "11", r: "7" }],
    ["path", { d: "m20 20-3.5-3.5" }],
  ],
  menu: [
    ["path", { d: "M4 7h16" }],
    ["path", { d: "M4 12h16" }],
    ["path", { d: "M4 17h16" }],
  ],
  close: [
    ["path", { d: "M6 6l12 12" }],
    ["path", { d: "M18 6 6 18" }],
  ],
  check: [
    ["path", { d: "m5 12 4.5 4.5L19 7" }],
  ],
  shieldCheck: [
    ["path", { d: "M12 3 5 6v6c0 4.5 3 7.8 7 9 4-1.2 7-4.5 7-9V6l-7-3Z" }],
    ["path", { d: "m9 12 2 2 4-4" }],
  ],
  shieldAlert: [
    ["path", { d: "M12 3 5 6v6c0 4.5 3 7.8 7 9 4-1.2 7-4.5 7-9V6l-7-3Z" }],
    ["path", { d: "M12 8v4" }],
    ["circle", { cx: "12", cy: "15.5", r: "0.8", fill: "currentColor", stroke: "none" }],
  ],
  lock: [
    ["rect", { x: "5", y: "11", width: "14", height: "10", rx: "2" }],
    ["path", { d: "M8 11V7a4 4 0 0 1 8 0v4" }],
  ],
  key: [
    ["circle", { cx: "8.5", cy: "14.5", r: "3.5" }],
    ["path", { d: "M11.2 12 19 4.2" }],
    ["path", { d: "M16 7.2 18.5 9.7" }],
  ],
  file: [
    ["path", { d: "M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z" }],
    ["path", { d: "M14 3v5h5" }],
  ],
  music: [
    ["path", { d: "M9 18V6l11-2v12" }],
    ["circle", { cx: "6.5", cy: "18", r: "2.5" }],
    ["circle", { cx: "17.5", cy: "16", r: "2.5" }],
  ],
  upload: [
    ["path", { d: "M12 15V4" }],
    ["path", { d: "m7.5 8.5 4.5-4.5 4.5 4.5" }],
    ["path", { d: "M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" }],
  ],
  download: [
    ["path", { d: "M12 4v11" }],
    ["path", { d: "m7.5 10.5 4.5 4.5 4.5-4.5" }],
    ["path", { d: "M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" }],
  ],
  copy: [
    ["rect", { x: "9", y: "9", width: "11", height: "11", rx: "2" }],
    ["path", { d: "M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1" }],
  ],
  print: [
    ["path", { d: "M6 9V4h12v5" }],
    ["rect", { x: "4", y: "9", width: "16", height: "8", rx: "1.5" }],
    ["path", { d: "M7 14h10v6H7v-6Z" }],
  ],
  qr: [
    ["rect", { x: "4", y: "4", width: "6", height: "6", rx: "1" }],
    ["rect", { x: "14", y: "4", width: "6", height: "6", rx: "1" }],
    ["rect", { x: "4", y: "14", width: "6", height: "6", rx: "1" }],
    ["path", { d: "M14 14h2v2h-2zM18 14h2v2h-2zM14 18h6v2h-6z" }],
  ],
  sliders: [
    ["path", { d: "M4 7h16" }],
    ["path", { d: "M4 17h16" }],
    ["circle", { cx: "9", cy: "7", r: "2" }],
    ["circle", { cx: "15", cy: "17", r: "2" }],
  ],
  users: [
    ["circle", { cx: "9", cy: "8", r: "3" }],
    ["path", { d: "M3.5 19a5.5 5.5 0 0 1 11 0" }],
    ["circle", { cx: "16.5", cy: "9", r: "2.5" }],
    ["path", { d: "M16 14.5a4.5 4.5 0 0 1 4.5 4.5" }],
  ],
  database: [
    ["ellipse", { cx: "12", cy: "6", rx: "7", ry: "3" }],
    ["path", { d: "M5 6v6c0 1.7 3.1 3 7 3s7-1.3 7-3V6" }],
    ["path", { d: "M5 12v6c0 1.7 3.1 3 7 3s7-1.3 7-3v-6" }],
  ],
  receipt: [
    ["path", { d: "M6 3h12v18l-3-2-3 2-3-2-3 2V3Z" }],
    ["path", { d: "M9 8h6M9 12h6M9 16h4" }],
  ],
  eye: [
    ["path", { d: "M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6Z" }],
    ["circle", { cx: "12", cy: "12", r: "2.5" }],
  ],
  chevronDown: [
    ["path", { d: "m6 9 6 6 6-6" }],
  ],
  external: [
    ["path", { d: "M14 4h6v6" }],
    ["path", { d: "M10 14 20 4" }],
    ["path", { d: "M19 13v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h6" }],
  ],
  info: [
    ["circle", { cx: "12", cy: "12", r: "9" }],
    ["path", { d: "M12 11v5" }],
    ["circle", { cx: "12", cy: "8", r: "0.8", fill: "currentColor", stroke: "none" }],
  ],
  alert: [
    ["path", { d: "M12 3 2.5 19.5h19L12 3Z" }],
    ["path", { d: "M12 9.5v4.5" }],
    ["circle", { cx: "12", cy: "16.8", r: "0.8", fill: "currentColor", stroke: "none" }],
  ],
  inbox: [
    ["path", { d: "M4 5h16l1 9v5H3v-5l1-9Z" }],
    ["path", { d: "M3 14h5l2 2h4l2-2h5" }],
  ],
  logout: [
    ["path", { d: "M9 20H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h4" }],
    ["path", { d: "M16 16l4-4-4-4" }],
    ["path", { d: "M20 12H9" }],
  ],
};

export function icon(name, size = 16, className = "") {
  const shapes = ICON_SHAPES[name] || ICON_SHAPES.info;
  const svg = svgEl("svg", {
    width: size,
    height: size,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    "stroke-width": "1.8",
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    "aria-hidden": "true",
    class: className ? `tr-icon ${className}` : "tr-icon",
  });
  for (const [shapeTag, attrs] of shapes) {
    svg.appendChild(svgEl(shapeTag, attrs));
  }
  return svg;
}

export function createZaloBadgeSvg(size = 20, className = "") {
  return svgEl(
    "svg",
    {
      width: size,
      height: size,
      viewBox: "0 0 24 24",
      "aria-hidden": "true",
      class: className ? `tr-icon zalo-badge-svg ${className}` : "tr-icon zalo-badge-svg",
    },
    svgEl("path", {
      class: "zalo-badge-bg",
      d: "M12 2C6.48 2 2 6.08 2 11.1c0 2.77 1.37 5.25 3.53 6.91L4.6 21.6l3.9-1.56c1.09.36 2.28.56 3.5.56 5.52 0 10-4.08 10-9.5C22 6.08 17.52 2 12 2Z",
    }),
    svgEl(
      "text",
      {
        x: "12",
        y: "13.6",
        "text-anchor": "middle",
        class: "zalo-badge-label",
      },
      document.createTextNode("Zalo")
    )
  );
}
