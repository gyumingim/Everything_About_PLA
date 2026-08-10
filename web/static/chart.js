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

/* ── 무지개 컬러맵 (Google Turbo 근사, 11 스톱 보간) ───────────────── */
const TURBO = [
  [48, 18, 59], [70, 107, 227], [54, 166, 244], [26, 217, 190], [91, 245, 110],
  [162, 252, 60], [222, 224, 48], [252, 166, 53], [240, 100, 32], [198, 45, 14], [122, 4, 3],
];
function turbo(t) {
  t = Math.max(0, Math.min(1, t));
  const s = t * (TURBO.length - 1);
  const i = Math.min(Math.floor(s), TURBO.length - 2);
  const f = s - i, a = TURBO[i], b = TURBO[i + 1];
  return [Math.round(a[0] + (b[0] - a[0]) * f),
          Math.round(a[1] + (b[1] - a[1]) * f),
          Math.round(a[2] + (b[2] - a[2]) * f)];
}
/* 부호 있는 발산 컬러맵: 압축(−) 파랑 ← 0 회색 → 인장(+) 빨강 */
function diverge(t) {
  const u = Math.max(-1, Math.min(1, t));
  if (u < 0) { const k = -u; return [Math.round(150 - 120 * k), Math.round(150 - 40 * k), Math.round(150 + 90 * k)]; }
  const k = u; return [Math.round(150 + 100 * k), Math.round(150 - 110 * k), Math.round(150 - 110 * k)];
}

/**
 * 2D 히트맵.
 * spec = { x:[], y:[], z:[[...]], signed:bool, limit:number, limitLabel,
 *          xLabel, yLabel, unit }
 * z[j][i] 는 y[j], x[i] 에서의 값.
 */
function drawHeatmap(canvas, spec) {
  const dpr = window.devicePixelRatio || 1;
  const W = canvas.clientWidth, H = canvas.clientHeight;
  if (!W || !H) return;
  canvas.width = W * dpr; canvas.height = H * dpr;
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, W, H);

  const ink3 = cssVar("--ink-3", "#888"), line = cssVar("--line", "#ddd");
  const nx = spec.x.length, ny = spec.y.length;
  if (!nx || !ny) return;

  const pad = { l: 50, r: 62, t: 10, b: 32 };
  const pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;
  if (pw <= 0 || ph <= 0) return;

  let vmax = 0;
  spec.z.forEach(row => row.forEach(v => { if (isFinite(v)) vmax = Math.max(vmax, Math.abs(v)); }));
  if (vmax === 0) vmax = 1;

  // 셀 렌더 (오프스크린 후 확대)
  const off = document.createElement("canvas");
  off.width = nx; off.height = ny;
  const og = off.getContext("2d");
  const img = og.createImageData(nx, ny);
  for (let j = 0; j < ny; j++) {
    for (let i = 0; i < nx; i++) {
      const v = spec.z[j][i];
      const c = spec.signed ? diverge(v / vmax) : turbo(Math.abs(v) / vmax);
      const p = ((ny - 1 - j) * nx + i) * 4;
      img.data[p] = c[0]; img.data[p + 1] = c[1]; img.data[p + 2] = c[2]; img.data[p + 3] = 255;
    }
  }
  og.putImageData(img, 0, 0);
  g.imageSmoothingEnabled = true;
  g.drawImage(off, pad.l, pad.t, pw, ph);

  // 한계 초과 영역 윤곽
  if (spec.limit) {
    g.save();
    g.strokeStyle = "#fff"; g.lineWidth = 1.4; g.setLineDash([3, 2]);
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx - 1; i++) {
        const a = Math.abs(spec.z[j][i]), b = Math.abs(spec.z[j][i + 1]);
        if ((a - spec.limit) * (b - spec.limit) < 0) {
          const x = pad.l + (i + 0.5) / (nx - 1) * pw;
          const y = pad.t + (1 - j / (ny - 1)) * ph;
          g.beginPath(); g.moveTo(x, y - ph / ny / 2); g.lineTo(x, y + ph / ny / 2); g.stroke();
        }
      }
    }
    g.restore();
  }

  // 중립축
  const zeroIdx = spec.y.findIndex(v => Math.abs(v) < 1e-9);
  if (zeroIdx >= 0) {
    const y = pad.t + (1 - zeroIdx / (ny - 1)) * ph;
    g.save(); g.strokeStyle = "rgba(255,255,255,.75)"; g.lineWidth = 1; g.setLineDash([5, 4]);
    g.beginPath(); g.moveTo(pad.l, y); g.lineTo(pad.l + pw, y); g.stroke(); g.restore();
    g.fillStyle = "rgba(255,255,255,.9)"; g.font = "9px ui-monospace, Consolas, monospace";
    g.textAlign = "left"; g.textBaseline = "bottom"; g.fillText(" 중립축", pad.l + 2, y - 2);
  }

  g.strokeStyle = line; g.lineWidth = 1; g.strokeRect(pad.l, pad.t, pw, ph);

  // 축
  g.fillStyle = ink3; g.font = "10px ui-monospace, Consolas, monospace";
  g.textAlign = "center"; g.textBaseline = "top";
  [0, 0.25, 0.5, 0.75, 1].forEach(t => {
    const v = spec.x[0] + (spec.x[nx - 1] - spec.x[0]) * t;
    g.fillText(fmtTick(v), pad.l + t * pw, H - pad.b + 6);
  });
  g.textAlign = "right"; g.textBaseline = "middle";
  [0, 0.5, 1].forEach(t => {
    const v = spec.y[0] + (spec.y[ny - 1] - spec.y[0]) * t;
    g.fillText(fmtTick(v), pad.l - 6, pad.t + (1 - t) * ph);
  });
  if (spec.xLabel) { g.textAlign = "right"; g.textBaseline = "bottom"; g.fillText(spec.xLabel, pad.l + pw, H - 1); }
  if (spec.yLabel) {
    g.save(); g.translate(10, pad.t); g.rotate(-Math.PI / 2);
    g.textAlign = "right"; g.textBaseline = "top"; g.fillText(spec.yLabel, 0, 0); g.restore();
  }

  // 컬러바
  const cbx = pad.l + pw + 14, cbw = 12, cbh = ph;
  for (let k = 0; k < cbh; k++) {
    const t = 1 - k / (cbh - 1);
    const c = spec.signed ? diverge(t * 2 - 1) : turbo(t);
    g.fillStyle = `rgb(${c[0]},${c[1]},${c[2]})`;
    g.fillRect(cbx, pad.t + k, cbw, 1);
  }
  g.strokeStyle = line; g.strokeRect(cbx, pad.t, cbw, cbh);
  g.fillStyle = ink3; g.font = "9px ui-monospace, Consolas, monospace";
  g.textAlign = "left"; g.textBaseline = "middle";
  const labs = spec.signed
    ? [[0, "+" + fmtTick(vmax)], [0.5, "0"], [1, "−" + fmtTick(vmax)]]
    : [[0, fmtTick(vmax)], [0.5, fmtTick(vmax / 2)], [1, "0"]];
  labs.forEach(([t, s]) => g.fillText(s, cbx + cbw + 3, pad.t + t * cbh));
  if (spec.unit) { g.textBaseline = "bottom"; g.fillText(spec.unit, cbx, pad.t - 2); }

  if (spec.limit) {
    const t = spec.signed ? 0.5 - (spec.limit / vmax) / 2 : 1 - spec.limit / vmax;
    if (t >= 0 && t <= 1) {
      const y = pad.t + t * cbh;
      g.save(); g.strokeStyle = "#fff"; g.lineWidth = 1.6; g.setLineDash([3, 2]);
      g.beginPath(); g.moveTo(cbx - 2, y); g.lineTo(cbx + cbw + 2, y); g.stroke(); g.restore();
    }
  }
}

const _heatRegistry = new Map();
function heatmap(id, spec) {
  const el = document.getElementById(id);
  if (!el) return;
  _heatRegistry.set(id, spec);
  drawHeatmap(el, spec);
}

const _registry = new Map();
function chart(id, spec) {
  const el = document.getElementById(id);
  if (!el) return;
  _registry.set(id, spec);
  drawChart(el, spec);
}
function redrawAll() {
  _registry.forEach((spec, id) => { const el = document.getElementById(id); if (el) drawChart(el, spec); });
  _heatRegistry.forEach((spec, id) => { const el = document.getElementById(id); if (el) drawHeatmap(el, spec); });
}
window.addEventListener("resize", () => { clearTimeout(window.__rt); window.__rt = setTimeout(redrawAll, 120); });
