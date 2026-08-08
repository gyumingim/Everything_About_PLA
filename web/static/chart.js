/* 최소 캔버스 차트. 외부 의존 없음.
   CSS 변수에서 색을 읽어 라이트/다크 테마를 따라간다. */
"use strict";

function cssVar(name, fallback) {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return v || fallback;
}

function niceTicks(lo, hi, want) {
  if (!isFinite(lo) || !isFinite(hi) || lo === hi) return [lo];
  const raw = (hi - lo) / want;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const norm = raw / mag;
  const step = (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10) * mag;
  const out = [];
  for (let t = Math.ceil(lo / step) * step; t <= hi + step * 1e-9; t += step) out.push(t);
  return out;
}

function logTicks(lo, hi) {
  const out = [];
  const a = Math.floor(Math.log10(lo)), b = Math.ceil(Math.log10(hi));
  for (let e = a; e <= b; e++) {
    for (const m of [1, 2, 5]) {
      const v = m * 10 ** e;
      if (v >= lo * 0.95 && v <= hi * 1.05) out.push(v);
    }
  }
  return out;
}

function fmtTick(v) {
  const a = Math.abs(v);
  if (a === 0) return "0";
  if (a >= 1e6) return (v / 1e6).toFixed(a >= 1e7 ? 0 : 1) + "M";
  if (a >= 1e3) return (v / 1e3).toFixed(a >= 1e4 ? 0 : 1) + "k";
  if (a >= 100) return v.toFixed(0);
  if (a >= 10) return v.toFixed(1);
  if (a >= 1) return v.toFixed(2);
  return v.toPrecision(2);
}

/**
 * spec = {
 *   series: [{x:[], y:[], type:"line"|"scatter"|"area", color, label, dash, width, r}],
 *   markers: [{x, y, label, color}],
 *   vlines: [{x, label, color, dash}],
 *   hlines: [{y, label, color, dash}],
 *   xLabel, yLabel, xLog, yLog, yZero
 * }
 */
function drawChart(canvas, spec) {
  const dpr = window.devicePixelRatio || 1;
  const W = canvas.clientWidth, H = canvas.clientHeight;
  if (!W || !H) return;
  canvas.width = W * dpr; canvas.height = H * dpr;
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, W, H);

  const ink = cssVar("--ink", "#000"), ink3 = cssVar("--ink-3", "#888");
  const line = cssVar("--line", "#ddd"), accent = cssVar("--accent", "#c2571b");

  const S = spec.series.filter(s => s.x && s.x.length);
  const pad = { l: 56, r: 14, t: 12, b: 36 };

  let xs = [], ys = [];
  S.forEach(s => { xs = xs.concat(s.x); ys = ys.concat(s.y); });
  (spec.markers || []).forEach(m => { xs.push(m.x); ys.push(m.y); });
  (spec.vlines || []).forEach(v => xs.push(v.x));
  (spec.hlines || []).forEach(h => ys.push(h.y));
  xs = xs.filter(isFinite); ys = ys.filter(isFinite);
  if (!xs.length) return;

  let x0 = Math.min(...xs), x1 = Math.max(...xs);
  let y0 = Math.min(...ys), y1 = Math.max(...ys);
  if (spec.yZero && !spec.yLog) y0 = Math.min(0, y0);
  if (x0 === x1) { x0 -= 1; x1 += 1; }
  if (y0 === y1) { y0 -= 1; y1 += 1; }
  if (!spec.yLog) { const p = (y1 - y0) * 0.08; y0 -= p; y1 += p; }
  if (spec.yLog) { y0 = Math.max(y0 * 0.7, 1e-9); y1 *= 1.4; }
  if (spec.xLog) { x0 = Math.max(x0 * 0.7, 1e-9); x1 *= 1.4; }

  const PX = v => {
    const t = spec.xLog ? (Math.log10(v) - Math.log10(x0)) / (Math.log10(x1) - Math.log10(x0))
                        : (v - x0) / (x1 - x0);
    return pad.l + t * (W - pad.l - pad.r);
  };
  const PY = v => {
    const t = spec.yLog ? (Math.log10(v) - Math.log10(y0)) / (Math.log10(y1) - Math.log10(y0))
                        : (v - y0) / (y1 - y0);
    return H - pad.b - t * (H - pad.t - pad.b);
  };

  // 격자 + 눈금
  g.font = "10px ui-monospace, Consolas, monospace";
  g.lineWidth = 1;
  const xt = spec.xLog ? logTicks(x0, x1) : niceTicks(x0, x1, 6);
  const yt = spec.yLog ? logTicks(y0, y1) : niceTicks(y0, y1, 5);

  g.strokeStyle = line; g.fillStyle = ink3;
  yt.forEach(t => {
    const y = PY(t);
    if (y < pad.t - 1 || y > H - pad.b + 1) return;
    g.beginPath(); g.moveTo(pad.l, y); g.lineTo(W - pad.r, y); g.stroke();
    g.textAlign = "right"; g.textBaseline = "middle";
    g.fillText(fmtTick(t), pad.l - 7, y);
  });
  xt.forEach(t => {
    const x = PX(t);
    if (x < pad.l - 1 || x > W - pad.r + 1) return;
    g.beginPath(); g.moveTo(x, pad.t); g.lineTo(x, H - pad.b); g.stroke();
    g.textAlign = "center"; g.textBaseline = "top";
    g.fillText(fmtTick(t), x, H - pad.b + 7);
  });

  // 축 라벨
  g.fillStyle = ink3; g.font = "10px ui-monospace, Consolas, monospace";
  if (spec.xLabel) { g.textAlign = "right"; g.textBaseline = "bottom"; g.fillText(spec.xLabel, W - pad.r, H - 2); }
  if (spec.yLabel) {
    g.save(); g.translate(11, pad.t); g.rotate(-Math.PI / 2);
    g.textAlign = "right"; g.textBaseline = "top"; g.fillText(spec.yLabel, 0, 0); g.restore();
  }

  // 기준선
  (spec.hlines || []).forEach(h => {
    const y = PY(h.y);
    g.save(); g.strokeStyle = h.color || accent; g.setLineDash(h.dash || [4, 3]); g.lineWidth = 1.2;
    g.beginPath(); g.moveTo(pad.l, y); g.lineTo(W - pad.r, y); g.stroke(); g.restore();
    if (h.label) {
      g.fillStyle = h.color || accent; g.font = "10px ui-monospace, Consolas, monospace";
      g.textAlign = "left"; g.textBaseline = "bottom"; g.fillText(h.label, pad.l + 4, y - 3);
    }
  });
  (spec.vlines || []).forEach(v => {
    const x = PX(v.x);
    g.save(); g.strokeStyle = v.color || accent; g.setLineDash(v.dash || [4, 3]); g.lineWidth = 1.2;
    g.beginPath(); g.moveTo(x, pad.t); g.lineTo(x, H - pad.b); g.stroke(); g.restore();
    if (v.label) {
      g.fillStyle = v.color || accent; g.font = "10px ui-monospace, Consolas, monospace";
      g.textAlign = "left"; g.textBaseline = "top"; g.fillText(" " + v.label, x, pad.t);
    }
  });

  // 시리즈
  S.forEach(s => {
    const col = s.color || accent;
    if (s.type === "scatter") {
      g.fillStyle = col;
      s.x.forEach((xv, i) => {
        const yv = s.y[i];
        if (!isFinite(xv) || !isFinite(yv)) return;
        g.beginPath(); g.arc(PX(xv), PY(yv), s.r || 3, 0, 6.2832); g.fill();
      });
      return;
    }
    if (s.type === "area") {
      g.fillStyle = col; g.globalAlpha = 0.13;
      g.beginPath();
      let started = false;
      s.x.forEach((xv, i) => {
        const yv = s.y[i];
        if (!isFinite(xv) || !isFinite(yv)) return;
        if (!started) { g.moveTo(PX(xv), PY(yv)); started = true; } else g.lineTo(PX(xv), PY(yv));
      });
      const lastX = s.x[s.x.length - 1];
      g.lineTo(PX(lastX), PY(spec.yLog ? y0 : Math.max(0, y0)));
      g.lineTo(PX(s.x[0]), PY(spec.yLog ? y0 : Math.max(0, y0)));
      g.closePath(); g.fill(); g.globalAlpha = 1;
    }
    g.strokeStyle = col; g.lineWidth = s.width || 1.8;
    g.setLineDash(s.dash || []);
    g.beginPath();
    let started = false;
    s.x.forEach((xv, i) => {
      const yv = s.y[i];
      if (!isFinite(xv) || !isFinite(yv)) return;
      if (!started) { g.moveTo(PX(xv), PY(yv)); started = true; } else g.lineTo(PX(xv), PY(yv));
    });
    g.stroke(); g.setLineDash([]);
  });

  // 현재 동작점
  (spec.markers || []).forEach(m => {
    if (!isFinite(m.x) || !isFinite(m.y)) return;
    const x = PX(m.x), y = PY(m.y), col = m.color || accent;
    g.strokeStyle = col; g.lineWidth = 2; g.fillStyle = cssVar("--surface", "#fff");
    g.beginPath(); g.arc(x, y, 4.5, 0, 6.2832); g.fill(); g.stroke();
    if (m.label) {
      g.fillStyle = col; g.font = "600 10px ui-monospace, Consolas, monospace";
      g.textAlign = x > W * 0.65 ? "right" : "left"; g.textBaseline = "bottom";
      g.fillText(m.label, x + (x > W * 0.65 ? -8 : 8), y - 6);
    }
  });

  // 범례
  const leg = S.filter(s => s.label);
  if (leg.length > 1) {
    g.font = "10px ui-monospace, Consolas, monospace"; g.textBaseline = "middle";
    let lx = pad.l + 6;
    leg.forEach(s => {
      const w = g.measureText(s.label).width;
      g.strokeStyle = s.color || accent; g.lineWidth = 2;
      g.setLineDash(s.dash || []);
      g.beginPath(); g.moveTo(lx, pad.t + 6); g.lineTo(lx + 14, pad.t + 6); g.stroke();
      g.setLineDash([]);
      g.fillStyle = ink; g.textAlign = "left";
      g.fillText(s.label, lx + 18, pad.t + 6);
      lx += 18 + w + 14;
    });
  }
}

const _registry = new Map();
function chart(id, spec) {
  const el = document.getElementById(id);
  if (!el) return;
  _registry.set(id, spec);
  drawChart(el, spec);
}
function redrawAll() { _registry.forEach((spec, id) => { const el = document.getElementById(id); if (el) drawChart(el, spec); }); }
window.addEventListener("resize", () => { clearTimeout(window.__rt); window.__rt = setTimeout(redrawAll, 120); });
