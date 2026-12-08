/**
 * TuneRight Gradient Soundwave SVG (R2 Hero Glass Card).
 * 27 pill-capped vertical bars swept with userSpaceOnUse Cyan -> Blue -> Purple gradient.
 */

import { svgEl } from "../dom.js";

const BAR_HEIGHTS = [
  10, 16, 12, 22, 18, 28, 20, 34, 24, 38, 30, 42, 34, 40,
  28, 36, 22, 30, 18, 24, 14, 20, 12, 16, 10, 14, 10,
];

let waveGradSeq = 0;

export function createSoundwaveSvg() {
  const barWidth = 4;
  const gap = 4.5;
  const totalWidth = Math.round(BAR_HEIGHTS.length * (barWidth + gap) - gap);
  const viewH = 46;
  const gradId = `tr-wave-grad-${++waveGradSeq}`;

  const defs = svgEl(
    "defs",
    {},
    svgEl(
      "linearGradient",
      {
        id: gradId,
        gradientUnits: "userSpaceOnUse",
        x1: "0",
        y1: "0",
        x2: String(totalWidth),
        y2: "0",
      },
      svgEl("stop", { offset: "0%", "stop-color": "#22D3EE" }),
      svgEl("stop", { offset: "42%", "stop-color": "#2563EB" }),
      svgEl("stop", { offset: "78%", "stop-color": "#6D28D9" }),
      svgEl("stop", { offset: "100%", "stop-color": "#A855F7" })
    )
  );

  const svg = svgEl(
    "svg",
    {
      viewBox: `0 0 ${totalWidth} ${viewH}`,
      class: "soundwave-svg",
      role: "img",
      "aria-label": "Biểu đồ sóng âm gradient TuneRight",
    },
    defs
  );

  BAR_HEIGHTS.forEach((h, idx) => {
    const x = +(idx * (barWidth + gap)).toFixed(1);
    const y = Math.round((viewH - h) / 2);
    svg.appendChild(
      svgEl("rect", {
        x,
        y,
        width: barWidth,
        height: h,
        rx: 2,
        fill: `url(#${gradId})`,
      })
    );
  });

  return svg;
}
