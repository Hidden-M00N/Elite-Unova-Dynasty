/**
 * Lightweight zero-dependency SVG charts for Placement Pulse.
 */

export function renderReadinessGauge(score, label = "Readiness") {
  const s = Math.max(0, Math.min(100, Number(score) || 0));
  const r = 54;
  const c = 2 * Math.PI * r;
  const offset = c - (s / 100) * c;
  const color = s >= 75 ? "#0d9488" : s >= 55 ? "#4f46e5" : "#d97706";

  return `<svg width="144" height="144" viewBox="0 0 144 144" role="img" aria-label="${label} ${s} out of 100">
    <circle cx="72" cy="72" r="${r}" fill="none" stroke="var(--border)" stroke-width="11" />
    <circle cx="72" cy="72" r="${r}" fill="none" stroke="${color}" stroke-width="11"
      stroke-linecap="round" stroke-dasharray="${c.toFixed(1)}" stroke-dashoffset="${offset.toFixed(1)}"
      transform="rotate(-90 72 72)" />
    <text x="72" y="69" text-anchor="middle" fill="var(--text-main)" font-size="28" font-weight="800">${s}</text>
    <text x="72" y="89" text-anchor="middle" fill="var(--text-soft)" font-size="11" font-weight="600">/ 100 ${label}</text>
  </svg>`;
}

export function renderLineTrendChart(points, seriesKeys = [{ key: "score", label: "Readiness", color: "#4f46e5" }], height = 210) {
  if (!points || points.length === 0) {
    return `<div style="padding:28px;text-align:center;color:var(--text-soft);">No trend points available yet.</div>`;
  }
  const width = 560;
  const padL = 36;
  const padR = 16;
  const padT = 18;
  const padB = 30;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const gridLines = [0, 25, 50, 75, 100].map((v) => {
    const y = padT + plotH - (v / 100) * plotH;
    return `<line x1="${padL}" y1="${y}" x2="${width - padR}" y2="${y}" stroke="var(--border)" stroke-dasharray="3 3"/>
      <text x="${padL - 8}" y="${y + 4}" text-anchor="end" fill="var(--text-soft)" font-size="10">${v}</text>`;
  }).join("");

  const n = points.length;
  const getX = (idx) => padL + (n === 1 ? plotW / 2 : (idx / (n - 1)) * plotW);
  const getY = (val) => padT + plotH - (Math.max(0, Math.min(100, Number(val) || 0)) / 100) * plotH;

  const paths = seriesKeys.map((s) => {
    const coords = points.map((p, i) => [getX(i), getY(p[s.key])]);
    const d = coords.map((pt, i) => `${i === 0 ? "M" : "L"}${pt[0].toFixed(1)},${pt[1].toFixed(1)}`).join(" ");
    const dots = coords.map((pt, i) => `<circle cx="${pt[0].toFixed(1)}" cy="${pt[1].toFixed(1)}" r="3.5" fill="${s.color}"><title>${points[i].label}: ${points[i][s.key]}</title></circle>`).join("");
    return `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="2.5" stroke-linejoin="round" />${dots}`;
  }).join("");

  const xLabels = points.map((p, i) => {
    if (n > 8 && i % 2 !== 0 && i !== n - 1) return "";
    return `<text x="${getX(i).toFixed(1)}" y="${height - 8}" text-anchor="middle" fill="var(--text-soft)" font-size="10">${p.label}</text>`;
  }).join("");

  const legend = seriesKeys.map((s) => `<span class="row-wrap" style="gap:5px;font-size:0.78rem;"><span style="width:10px;height:10px;border-radius:3px;background:${s.color};display:inline-block;"></span>${s.label}</span>`).join("");

  return `<div>
    <svg viewBox="0 0 ${width} ${height}" style="width:100%;height:auto;display:block;">${gridLines}${paths}${xLabels}</svg>
    <div class="row-wrap" style="justify-content:center;gap:14px;margin-top:6px;">${legend}</div>
  </div>`;
}

export function renderHorizontalBars(items, maxVal = 100) {
  if (!items || !items.length) {
    return `<div style="padding:18px;color:var(--text-soft);font-size:0.86rem;">No data available yet.</div>`;
  }
  return `<div class="stack-sm">
    ${items.map((it) => {
      const pct = Math.max(0, Math.min(100, (Number(it.value || 0) / Math.max(1, maxVal)) * 100));
      const color = it.color || (pct >= 70 ? "#0d9488" : pct >= 50 ? "#4f46e5" : "#e11d48");
      return `<div>
        <div style="display:flex;justify-content:space-between;font-size:0.82rem;margin-bottom:3px;">
          <span style="font-weight:600;">${it.label}</span>
          <span style="color:var(--text-muted);font-weight:600;">${it.displayValue ?? `${it.value}%`}</span>
        </div>
        <div class="progress-track"><div class="progress-fill" style="width:${pct.toFixed(1)}%;background:${color};"></div></div>
      </div>`;
    }).join("")}
  </div>`;
}

export function renderDailyActivityBars(days) {
  if (!days || !days.length) return "";
  const maxC = Math.max(1, ...days.map((d) => d.count || 0));
  return `<div style="display:flex;align-items:flex-end;gap:6px;height:110px;padding-top:12px;">
    ${days.map((d) => {
      const h = Math.max(6, Math.round(((d.count || 0) / maxC) * 78));
      const bg = d.count > 0 ? "var(--primary)" : "var(--border)";
      return `<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px;" title="${d.date}: ${d.count} problem(s)">
        <span style="font-size:0.68rem;color:var(--text-soft);">${d.count || ""}</span>
        <div style="width:100%;max-width:22px;height:${h}px;background:${bg};border-radius:5px 5px 2px 2px;"></div>
        <span style="font-size:0.65rem;color:var(--text-soft);">${d.label.slice(3)}</span>
      </div>`;
    }).join("")}
  </div>`;
}
