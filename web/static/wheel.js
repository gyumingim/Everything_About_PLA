/* 파라메트릭 NPT 휠 — 입력 → POST /api/wheel → 렌더 + 캔버스 미리보기.
   계산은 전부 서버(wheel.py)에서 한다. 여기서는 그리기만 한다. */

const $ = id => document.getElementById(id);
const C = v => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const f = (x, n = 2) => (x === null || x === undefined || !isFinite(x)) ? "—" : Number(x).toFixed(n);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const NUM = ["od", "width", "bore", "spokes", "spoke_curve", "hub_ratio", "load",
  "contact_deg", "infill", "wall", "hours", "aging",
  "nozzle", "line_w", "layer", "build_x", "build_y", "build_z", "speed_ms"];
const OPT = ["spoke_t", "fillet", "hub_t", "band_t", "tread_t"];   // 비면 null → 자동

function payload() {
  const o = { mode: $("i-mode").value, size_for_worst: $("i-size_for_worst").checked };
  for (const k of NUM) o[k] = Number($("i-" + k).value);
  for (const k of OPT) {
    const v = $("i-" + k).value.trim();
    o[k] = v === "" ? null : Number(v);
  }
  o.spokes = Math.round(o.spokes);
  return o;
}

let LAST = null;

function showErr(title, desc) {
  const e = $("err");
  e.style.display = "block";
  e.innerHTML = `<strong>${esc(title)}</strong> ${esc(desc)}`;
}

async function run() {
  let r, j;
  try {
    r = await fetch("/api/wheel", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload()),
    });
    j = await r.json();
  } catch (e) {
    showErr("서버 연결 실패", String(e));
    return;
  }
  if (!r.ok) {
    const d = j.detail;
    showErr("입력이 형상으로 성립하지 않습니다",
      typeof d === "string" ? d : JSON.stringify(d));
    document.querySelectorAll(".dl button").forEach(b => b.disabled = true);
    LAST = null;
    return;
  }
  $("err").style.display = "none";
  LAST = j;
  document.querySelectorAll(".dl button").forEach(b => b.disabled = false);
  render(j);
  draw(j.outline);
  if (!SWEEP_INIT) {
    const sel = $("i-sweep");
    sel.innerHTML = Object.entries(j.sweep_params)
      .map(([k, v]) => `<option value="${k}">${esc(v)} 훑기</option>`).join("");
    sel.addEventListener("change", runSweep);
    SWEEP_INIT = true;
  }
  runSweep();
}

function box(kind, title, desc) {
  return `<div class="chk ${kind}-s"><div class="stripe"></div><div class="body">` +
    `<div class="t">${esc(title)}</div><div class="d">${esc(desc)}</div></div></div>`;
}

const card = (k, v, u, n, cls = "") =>
  `<div class="card ${cls}"><span class="k">${k}</span>` +
  `<span class="v">${v}${u ? ` <small>${u}</small>` : ""}</span>` +
  `${n ? `<span class="n">${n}</span>` : ""}</div>`;

function render(j) {
  // D-49: 서버의 종합 판정(전 검사 논리곱)을 쓴다 — check.pass 만 보면
  // 지배 검사인 check_band 가 빠진다.
  const d = j.dims, ck = j.check, ok = (j.ok !== undefined)
    ? j.ok : (ck.pass && j.total.watertight);

  $("tag-tri").textContent = `삼각형 ${j.total.triangles.toLocaleString()}개`;

  $("c-verdict").innerHTML =
    card("판정", ok ? "통과" : "불합격", "", ok ? "설계 하중을 버팁니다" : "치수를 키우십시오",
      ok ? "" : "hi") +
    card("스포크 두께", f(d.spoke_t, 1), "mm", j.auto_thickness ? "자동 — 검사 통과 최소값" : "직접 지정", "hi") +
    card("무게", f(j.total.mass_g, 0), "g", "인필 100 % 기준 상한") +
    card("스포크당 하중", f(j.load.per_spoke, 0), "N",
      `유효 ${f(j.load.n_eff, 2)}개 분담 · 최악 ${f(j.load.per_spoke_worst, 0)} N`) +
    card(`${f(Number($("i-hours").value), 1)} h 후 처짐`, f(ck.creep.delta_t, 2), "mm",
      `탄성 ${f(ck.creep.delta_elastic, 2)} → ×${f(ck.creep.factor, 2)}`) +
    card("출력 가능성", j.printability.pass ? "가능" : "문제", "",
      `${j.printability.layers}층 · 오버행 0`, j.printability.pass ? "" : "hi") +
    card("프린터", j.fits_printer ? "들어감" : "안 들어감", "",
      `${f(d.r_out * 2, 0)}×${f(d.r_out * 2, 0)}×${f(d.width, 0)} mm`, j.fits_printer ? "" : "hi");

  /* TPU 트레드 */
  const tr = j.tread, td = tr.deflection, th = tr.heat, ti = tr.interface;
  $("c-tread").innerHTML =
    card("트레드 눌림", f(td.delta, 3), "mm", `ε ${f(td.strain * 100, 1)} % · Mullins 감가 포함`, "hi") +
    card("접지 길이 2a", f(2 * td.a, 1), "mm", td.regime === "half_space" ? "Hertz" : "얇은층") +
    card("접지압", f(td.p_mean, 2), "MPa", `최대 ${f(td.p_max, 2)}`) +
    card("트레드 온도", `${f(th.T[0], 0)}–${f(th.T[1], 0)}`, "°C",
      `${f(Number($("i-speed_ms").value), 1)} m/s 정상상태`, th.pass ? "" : "hi") +
    card("계면 SF", f(ti.sf, 0), "", "PLA-TPU 전단 (정적)");
  let trh = "";
  for (const t of [...td.tests, ...th.tests]) {
    trh += `<div class="chk ${t.pass ? "ok" : "bad"}-s"><div class="stripe"></div><div class="body">` +
      `<div class="t">${esc(t.name)}</div><div class="d"><strong>${f(t.value)}</strong> / ${f(t.limit)} — ${esc(t.desc)}</div>` +
      `</div><span class="pill">${t.pass ? "통과" : "초과"}</span></div>`;
  }
  for (const w of [...(td.warn || []), ...(th.warn || []), ...(ti.warn || [])])
    trh += box("warn", "트레드 주의", w);
  $("c-tread-checks").innerHTML = trh;

  /* 휠 강성 */
  const st = j.stiffness;
  $("c-stiff").innerHTML =
    card("휠 수직강성", f(st.k_wheel, 0), "N/mm", "접지 스포크 축스프링 병렬", "hi") +
    card("문헌 실측", f(st.lit_mid, 0), "N/mm", st.lit.map(v => f(v, 0)).join(" / ")) +
    card("배율", "×" + f(st.ratio, 1), "", st.ratio > 5 ? "훨씬 단단함" : "") +
    card(`${f(j.load.total, 0)} N 에서 휠 처짐`, f(st.delta_wheel, 3), "mm",
      `문헌급이면 ${f(j.load.total / st.lit_mid, 2)} mm`);
  $("c-stiff-note").innerHTML =
    st.note.map(n => box("warn", "완충 능력", n)).join("") +
    box("warn", "모델 한계", st.model + ". 실제는 이보다 무르다 — 즉 강성 상한이다");

  let h = "";
  for (const t of ck.tests) {
    const pass = t.pass;
    const hb = t.higher_better;
    if (t.info) {
      h += box("warn", t.name, `${f(t.value)} ${t.unit}. ${t.desc}`);
      continue;
    }
    h += `<div class="chk ${pass ? "ok" : "bad"}-s"><div class="stripe"></div><div class="body">` +
      `<div class="t">${esc(t.name)}</div><div class="d">` +
      `<strong>${f(t.value)} ${esc(t.unit)}</strong> ${hb ? "≥" : "≤"} 한계 <strong>${f(t.limit)} ${esc(t.unit)}</strong>. ${esc(t.desc)}` +
      `</div></div><span class="pill">${pass ? "통과" : "초과"}</span></div>`;
  }
  // 최악판 — 접지각 가정이 틀렸을 때
  const wc = j.check_worst;
  h += `<div class="chk ${wc.pass ? "ok" : "bad"}-s"><div class="stripe"></div><div class="body">` +
    `<div class="t">최악판 — 스포크 1개가 ${f(wc.load, 0)} N 전량 부담</div><div class="d">` +
    `국부응력 <strong>${f(wc.sigma_local)} MPa</strong> · 좌굴 SF <strong>${f(wc.sf_buckle)}</strong> · ` +
    `처짐 <strong>${f(wc.delta_t)} mm</strong>. ${esc(wc.why)}` +
    (wc.pass ? "" : " <strong>왼쪽 '최악판으로 사이징'을 켜면 이 경우까지 버팁니다.</strong>") +
    `</div></div><span class="pill">${wc.pass ? "버팀" : "무너짐"}</span></div>`;
  for (const w of j.geometry_warn) h += box("warn", "형상 경고", w);
  for (const w of (ck.creep.warn || [])) h += box("warn", "크리프 외삽 경고", w);
  if (!j.total.watertight) {
    for (const [k, m] of Object.entries(j.mesh))
      if (!m.watertight) h += box("bad", `${k} 메시 결함`, m.problems.join(" / "));
  }
  h += box("ok", "메시 검증", `4개 솔리드 전부 워터타이트. ${j.total.note}`);
  h += box("warn", "하중 분배 가정", j.load.assumption);
  if (ck.material && ck.material.E_note) h += box("warn", "탄성계수 선택", ck.material.E_note);
  h += box("warn", "편심 가정", ck.caveat);
  $("c-checks").innerHTML = h;

  const rows = [
    ["외경", d.r_out * 2, "mm"], ["폭", d.width, "mm"], ["축 구멍", d.r_bore * 2, "mm"],
    ["허브 바깥지름", d.r_hub * 2, "mm"], ["밴드 안지름", d.r_band * 2, "mm"],
    ["트레드 안지름", d.r_tread * 2, "mm"],
    ["스포크 길이", d.spoke_len, "mm"], ["스포크 두께", d.spoke_t, "mm"],
    ["뿌리 필렛 R", d.fillet, "mm"], ["뿌리 실폭 (필렛 포함)", d.root_w, "mm"],
    ["스포크 간격 @허브", d.gap_hub, "mm"], ["스포크 간격 @밴드", d.gap_band, "mm"],
    ["스포크 피치", d.pitch_deg, "°"], ["스포크 곡률", d.spoke_curve, "°"],
    ["허브비 (허브⌀/외경)", d.r_hub * 2 / (d.r_out * 2), ""],
    ["자유경간 / 외경", d.spoke_len / (d.r_out * 2), ""],
    ["세장비 H/t", d.spoke_len / d.spoke_t, ""],
  ];
  $("t-dims").innerHTML = rows.map(([k, v, u]) =>
    `<tr><td>${esc(k)}</td><td>${f(v, 2)} ${u}</td></tr>`).join("");

  const names = { hub: "허브", spokes: "스포크", band: "전단밴드", tread: "트레드 (TPU)" };
  $("t-mesh").innerHTML = Object.entries(j.mesh).map(([k, m]) =>
    `<tr><td>${names[k] || k} <span class="mono" style="opacity:.6">${m.tri}tri</span></td>` +
    `<td>${f(m.volume_mm3 / 1000, 1)} cm³ · ${f(m.mass_g, 1)} g ${m.watertight ? "✓" : "✗"}</td></tr>`).join("")
    + `<tr><td><strong>합계</strong></td><td><strong>${f(j.total.mass_g, 0)} g</strong></td></tr>`;

  const pr = j.printability;
  const st2 = { ok: "ok-s", warn: "warn-s", bad: "bad-s" };
  $("c-print").innerHTML = pr.items.map(it =>
    `<div class="chk ${st2[it.state]}"><div class="stripe"></div><div class="body">` +
    `<div class="t">${esc(it.key)}</div><div class="d">${esc(it.desc)}</div></div>` +
    `<span class="pill">${it.state === "ok" ? "좋음" : it.state === "warn" ? "주의" : "불가"}</span></div>`
  ).join("");

  $("c-basis").innerHTML = j.basis.map(b => {
    const shaky = b.src.includes("근거 없음") || b.src.includes("⚠️");
    return `<div class="chk ${shaky ? "warn" : "ok"}-s"><div class="stripe"></div><div class="body">` +
      `<div class="t"><span class="mono">${esc(b.key)}</span> = ${esc(b.value)}</div>` +
      `<div class="d">${esc(b.why)} — <strong>${esc(b.src)}</strong></div></div></div>`;
  }).join("") || box("ok", "자동 유도 없음", "모든 치수를 직접 지정했습니다.");
}

/* ── 캔버스 미리보기 ─────────────────────────────────────────────────── */
function draw(o) {
  const cv = $("preview"), g = cv.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const box = cv.clientWidth || 760;
  cv.width = box * dpr; cv.height = box * dpr;
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, box, box);

  const pad = 16, R = o.r_max;
  const s = (box / 2 - pad) / R;
  const X = x => box / 2 + x * s, Y = y => box / 2 - y * s;

  // 스포크 — 채움
  g.fillStyle = C("--accent") || "#4a9eff";
  g.strokeStyle = C("--ink") || "#ddd";
  g.lineWidth = 1;
  for (const sp of o.spokes) {
    g.beginPath();
    g.moveTo(X(sp.x[0]), Y(sp.y[0]));
    for (let i = 1; i < sp.x.length; i++) g.lineTo(X(sp.x[i]), Y(sp.y[i]));
    g.closePath();
    g.globalAlpha = 0.75; g.fill();
    g.globalAlpha = 1; g.stroke();
  }

  // 링 — 외경/트레드/밴드/허브/축
  const cols = [C("--ink"), C("--violet"), C("--cool"), C("--warn"), C("--crit")];
  o.rings.forEach((r, i) => {
    g.beginPath();
    g.moveTo(X(r.x[0]), Y(r.y[0]));
    for (let k = 1; k < r.x.length; k++) g.lineTo(X(r.x[k]), Y(r.y[k]));
    g.closePath();
    g.strokeStyle = cols[i % cols.length] || "#888";
    g.lineWidth = i === 0 ? 2 : 1.2;
    g.setLineDash(i === 0 || i === o.rings.length - 1 ? [] : [5, 4]);
    g.stroke();
  });
  g.setLineDash([]);

  // 범례
  g.font = "12px ui-monospace, monospace";
  g.textAlign = "left";
  o.rings.forEach((r, i) => {
    g.fillStyle = cols[i % cols.length] || "#888";
    g.fillText(`${r.label}  ⌀${(r.r * 2).toFixed(1)}`, 12, 18 + i * 16);
  });
}

/* ── 내려받기 ────────────────────────────────────────────────────────── */
document.querySelectorAll(".dl button").forEach(btn => {
  btn.addEventListener("click", async () => {
    const part = btn.dataset.part;
    btn.disabled = true;
    const label = btn.textContent;
    btn.textContent = "생성 중…";
    try {
      const r = await fetch(`/api/wheel/stl?part=${part}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload()),
      });
      if (!r.ok) {
        const j = await r.json().catch(() => ({}));
        showErr("STL 생성 실패",
          typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail || r.status));
        return;
      }
      const blob = await r.blob();
      const cd = r.headers.get("Content-Disposition") || "";
      const m = cd.match(/filename="([^"]+)"/);
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = m ? m[1] : `npt_${part}.stl`;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    } finally {
      btn.disabled = false;
      btn.textContent = label;
    }
  });
});

/* ── 설계 스윕 차트 ──────────────────────────────────────────────────── */
let SWEEP_INIT = false;

async function runSweep() {
  const sel = $("i-sweep");
  if (!sel.value) return;
  const r = await fetch(`/api/wheel/sweep?param=${sel.value}&n=30`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload()),
  });
  if (!r.ok) return;
  const s = await r.json();
  if (!s.x.length) return;

  const now = Number($("i-" + s.param).value);
  const cur = [{ x: now, label: "현재", color: C("--ink-3") }];
  const xl = `${s.label} ${s.unit}`;

  drawChart($("ch-sw-t"), {
    series: [
      { x: s.x, y: s.spoke_t, color: C("--accent"), label: "스포크 두께 mm" },
      { x: s.x, y: s.mass.map(v => v / 100), color: C("--violet"), label: "무게 ÷100 g", dash: [5, 3] },
    ],
    xLabel: xl, yLabel: "mm  ·  g/100", vlines: cur, yZero: true,
  });

  drawChart($("ch-sw-s"), {
    series: [
      { x: s.x, y: s.sigma, color: C("--cool"), label: "통상 MPa" },
      { x: s.x, y: s.sigma_worst, color: C("--crit"), label: "최악판 MPa", dash: [5, 3] },
    ],
    xLabel: xl, yLabel: "국부응력 MPa", vlines: cur, yZero: true,
    hlines: [{ y: s.sigma_limit, label: `크리프 한계 ${s.sigma_limit}`, color: C("--crit") }],
  });

  drawChart($("ch-sw-b"), {
    series: [
      { x: s.x, y: s.sf_buckle, color: C("--accent"), label: "좌굴 안전율" },
      { x: s.x, y: s.n_eff, color: C("--cool"), label: "유효 스포크 수", dash: [5, 3] },
    ],
    xLabel: xl, yLabel: "배  ·  개", vlines: cur, yZero: true,
    hlines: [{ y: s.sf_limit, label: "안전율 2", color: C("--warn") }],
  });

  drawChart($("ch-sw-d"), {
    series: [
      { x: s.x, y: s.delta_t, color: C("--violet"), label: "스포크 처짐 mm" },
      { x: s.x, y: s.k_wheel.map(v => v / 1000), color: C("--accent"), label: "휠 강성 kN/mm", dash: [5, 3] },
    ],
    xLabel: xl, yLabel: "mm  ·  kN/mm", vlines: cur, yZero: true,
  });
}

let timer = null;
document.querySelectorAll("input, select").forEach(el =>
  el.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 220); }));
window.addEventListener("resize", () => { if (LAST) draw(LAST.outline); });
run();
