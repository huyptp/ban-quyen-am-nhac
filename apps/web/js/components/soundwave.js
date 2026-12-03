/**
 * Minimalist Editorial Soundwave SVG (Mẫu 2 — Hãng thu âm & Phòng trà Acoustic).
 * Crisp straight vertical bars aligned with the 4 soundwave bars in TuneRight's original logo.
 * Strictly flat — ZERO glow, ZERO blur, ZERO neon gradient.
 */

import { svgEl } from "../dom.js";

const BAR_HEIGHTS = [
  10, 16, 12, 22, 18, 28, 20, 34, 24, 38, 30, 42, 34, 40,
  28, 36, 22, 30, 18, 24, 14, 20, 12, 16, 10, 14,
];

export function createSoundwaveSvg() {
  const barWidth = 4;
  const gap = 5;
  const totalWidth = BAR_HEIGHTS.length * (barWidth + gap) - gap;
  const viewH = 46;

  const svg = svgEl("svg", {
    viewBox: `0 0 ${totalWidth} ${viewH}`,
    class: "soundwave-svg",
    role: "img",
    "aria-label": "Biểu đồ sóng âm tối giản TuneRight",
  });

  BAR_HEIGHTS.forEach((h, idx) => {
    const x = idx * (barWidth + gap);
    const y = Math.round((viewH - h) / 2);
    // Highlight center peak bars in clean Cobalt #3B82F6 on dark surface, side bars in muted slate
    const isPeak = idx >= 7 && idx <= 13;
    const fill = isPeak ? "#3B82F6" : "#3E4E68";
    svg.appendChild(
      svgEl("rect", {
        x,
        y,
        width: barWidth,
        height: h,
        rx: 1.5,
        fill,
      })
    );
  });

  return svg;
}
