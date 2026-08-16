"use strict";

let D = null;              // 데이터셋
let DIMS = [11.4, 15.0];   // 현재 단면 치수
let busy = false, again = false;

const $ = id => document.getElementById(id);
const num = id => { const v = parseFloat($(id).value); return isFinite(v) ? v : 0; };
const esc = s => String(s).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
const f = (v, d = 2) => (isFinite(v) ? (Math.round(v * 10 ** d) / 10 ** d).toFixed(d) : "—");
const fx = v => !isFinite(v) ? "—" : Math.abs(v) >= 1e5 ? v.toExponential(2) : f(v, Math.abs(v) >= 100 ? 0 : 2);
const C = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

const card = (k, v, u, n, cls = "") =>
  `<div class="card ${cls}"><span class="k">${k}</span><span class="v">${v}${u ? ` <small>${u}</small>` : ""}</span>${n ? `<span class="n">${n}</span>` : ""}</div>`;

const rows = (id, html) => { const t = $(id); if (t) t.querySelector("tbody").innerHTML = html; };

/* ── 단면 치수 입력 동적 생성 ─────────────────────────────────── */
const DIM_DEFAULT = {
  rect: [11.4, 15], circle: [12], tube: [12, 8],
  box: [20, 30, 2], ibeam: [20, 30, 3, 4],
};

function buildDims(shape) {
  const spec = D.options.sections[shape];
  DIMS = DIM_DEFAULT[shape].slice();
  $("dimfields").innerHTML = spec.dims.map((lab, i) =>
    `<div class="fld"><label for="dim${i}">${esc(lab)} <span class="u">mm</span></label>` +
    `<input type="number" id="dim${i}" value="${DIMS[i]}" min="0.05" step="0.5"></div>`).join("");
  spec.dims.forEach((_, i) => $(`dim${i}`).addEventListener("input", schedule));
}

function readDims() {
  const shape = $("i-shape").value;
  const n = D.options.sections[shape].dims.length;
  const out = [];
  for (let i = 0; i < n; i++) { const el = $(`dim${i}`); out.push(el ? parseFloat(el.value) || 0 : 0); }
  return out;
}

/* ── 입력 수집 ─────────────────────────────────────────────── */
function payload() {
  return {
    infill: num("i-infill"), wall: num("i-wall"), nozzle: num("i-nozzle"),
    layer: num("i-layer"), line_w: num("i-line_w"), speed: num("i-speed"),
    shape: $("i-shape").value, dims: readDims(),
    beam_case: $("i-beam_case").value, load: num("i-load"), span: num("i-span"),
    end_cond: $("i-end_cond").value, col_len: num("i-col_len"),
    fillet_D: num("i-fillet_D"), fillet_d: num("i-fillet_d"),
    fillet_r: num("i-fillet_r"), fillet_mode: $("i-fillet_mode").value,
    gear_torque: num("i-gear_torque"), gear_z: num("i-gear_z"),
    gear_module: num("i-gear_module"), gear_face: num("i-gear_face"),
    gear_kind: $("i-gear_kind").value, gear_pitch_angle: num("i-gear_pitch_angle"),
    creep_hours: num("i-creep_hours"), creep_aging: num("i-creep_aging"),
    warp_len: num("i-warp_len"), warp_dT: num("i-warp_dT"),
  };
}

/* ── 렌더 ──────────────────────────────────────────────────── */
function renderStatic() {
  $("disclaimer").innerHTML = "<strong>이건 검증된 강도 계산기가 아닙니다.</strong> " +
    esc(D.disclaimer).replace("이것은 검증된 강도 계산기가 아닙니다. ", "");

  const opt = (o) => Object.entries(o).map(([k, v]) =>
    `<option value="${k}">${esc(typeof v === "string" ? v : v.label)}</option>`).join("");
  $("i-shape").innerHTML = opt(D.options.sections);
  $("i-beam_case").innerHTML = opt(D.options.beam_cases);
  $("i-end_cond").innerHTML = opt(D.options.end_cond);
  buildDims($("i-shape").value);

  const ec = D.constants.e_compressive, ecr = D.constants.e_compressive_range;
  $("tag-ec").textContent = `E 압축 = ${ec} MPa (범위 ${ecr[0]}–${ecr[1]})`;
  $("eq-reg").textContent = D.regression.formula;
  $("eq-kt").textContent =
    "Kt = KtN · (보정계수)     KtN = (Kts−1)(Ktd−1) / [(Kts−1)^m + (Ktd−1)^m]^(1/m) + 1\n" +
    "Kts = KtF (식 5a/5b, 얕은 노치 극한)     Ktd = 식 9(인장) / 식 10(굽힘), 깊은 노치 극한\n" +
    "h = (D−d)/2,  a = d/2,  λ = 2h/D,  ε = 2ρ/D     m = 1.6(인장) / 1.4(굽힘)     공칭응력: 순단면(폭 d) 기준";

  rows("t-infill", D.infill.map(r =>
    `<tr class="${r.e_excluded ? "flag" : ""}" data-i="${r.infill}"><td>${r.infill} %</td>` +
    `<td>${f(r.ts)} ± ${f(r.ts_sd)}</td><td>${f(r.e)} ± ${f(r.e_sd)}</td><td>${f(r.strain)}</td></tr>`).join(""));

  const base = D.wall[0].ts;
  rows("t-wall", D.wall.map((r, i) =>
    `<tr data-w="${r.wall}"><td>${r.wall} 겹</td><td>${f(r.ts)}</td><td>${f(r.e)}</td>` +
    `<td>${i === 0 ? "—" : "+" + f((r.ts / base - 1) * 100, 1) + " %"}</td></tr>`).join(""));

  $("fn-src").innerHTML =
    `<strong style="color:var(--crit)">인필 80 % 행의 영률은 이상치</strong>라 보간에서 제외합니다(40 %보다 낮고 SD가 2배). ` +
    `<strong>벽 4겹 이상 데이터는 없습니다</strong> — 외삽하지 않고 3겹으로 고정 후 경고합니다. ` +
    `인필 출처 [1] ${esc(D.sources[1].cond)} · 벽 출처 [2] ${esc(D.sources[2].cond)}`;

  rows("t-mat", D.material.map(r =>
    `<tr class="${r.hi ? "act" : ""}"><td>${esc(r.k)}</td><td>${esc(r.v)} ${esc(r.u)}</td><td>${esc(r.cond)}</td><td>[${r.src}]</td></tr>`).join(""));
  rows("t-opt", D.optimum.map(r =>
    `<tr><td>${esc(r.factor)}</td><td>${esc(r.dir)}</td><td>${esc(r.evidence)}</td><td>[${r.src}]</td></tr>`).join(""));
  rows("t-src", Object.entries(D.sources).map(([k, s]) =>
    `<tr><td>[${k}]</td><td>${esc(s.id)} — ${esc(s.title)}</td><td>${esc(s.cond)}</td><td>${esc(s.grade)}</td></tr>`).join(""));
  $("l-gaps").innerHTML = D.gaps.map(g => `<li>${esc(g)}</li>`).join("");

  /* ANOVA 기여율 */
  const A = D.anova;
  $("note-anova").innerHTML =
    `<strong style="color:var(--crit)">${esc(A.warning)}</strong><br>` +
    `${esc(A.cond)} · 인장 실측 범위 ${A.range_ts[0]}–${A.range_ts[1]} MPa, 최적조합 검증치 ${A.optimum_ts} MPa(${esc(A.optimum_cond)})`;
  rows("t-anova", A.factors.map(f =>
    `<tr class="${f.ts_pct > 50 ? "flag" : ""}"><td>${esc(f.factor)}</td><td>${esc(f.levels)}</td>` +
    `<td><strong>${f.ts_pct.toFixed(1)} %</strong></td><td>${f.e_pct.toFixed(1)} %</td></tr>`).join(""));
  $("fn-anova").innerHTML =
    `상하 솔리드 층이 벽보다 <strong>${(A.factors[0].ts_pct / A.factors[1].ts_pct).toFixed(1)}배</strong> 큰 기여를 합니다. ` +
    `그런데 <strong>이 계산기에는 그 입력이 없습니다</strong> — 논문이 기여율만 주고 수준별 강도값을 주지 않았기 때문입니다. ` +
    `<a href="${A.url}">${esc(A.source)}</a>`;

  /* 인필 패턴 */
  const P = D.infill_pattern;
  const pmax = P.rows[0].ts;
  rows("t-pattern", P.rows.map(r =>
    `<tr class="${r.pattern === "Grid" ? "act" : ""}"><td>${esc(r.pattern)}</td>` +
    `<td>${f(r.ts)} ± ${f(r.sd)}</td><td>${(r.ts / pmax * 100).toFixed(0)} %</td></tr>`).join(""));

  /* 빌드 방향 */
  const DIR = D.direction;
  const fbase = DIR.rows[0].ts;
  rows("t-dir", DIR.rows.map(r =>
    `<tr class="${r.dir === "Upright" ? "flag" : ""}"><td>${esc(r.dir)}</td>` +
    `<td>${f(r.ts)} ± ${f(r.ts_sd)}</td><td>${f(r.fs)} ± ${f(r.fs_sd)}</td>` +
    `<td>${(r.ts / fbase * 100).toFixed(0)} %</td></tr>`).join(""));
  $("fn-dir").innerHTML =
    `${esc(DIR.note)} ILSS ${DIR.ilss.value} ± ${DIR.ilss.sd} MPa (${esc(DIR.ilss.cond)}). ` +
    `패턴 출처 <a href="${P.url}">${esc(P.source)}</a> · 방향 출처 <a href="${DIR.url}">${esc(DIR.source)}</a>`;

  /* 충돌 */
  const CC = D.color_conflict, IT = D.interaction;
  $("c-conflict").innerHTML =
    `<div class="chk bad-s"><div class="stripe"></div><div class="body">` +
    `<div class="t">필라멘트 색상 — 두 논문이 정반대</div><div class="d">` +
    CC.sources.map(s => `<a href="${s.url}">${esc(s.source)}</a>: ${esc(s.test)} → <strong>${esc(s.conclusion)}</strong>`).join("<br>") +
    `<br>${esc(CC.note)}</div></div><span class="pill">판단 보류</span></div>` +

    `<div class="chk warn-s"><div class="stripe"></div><div class="body">` +
    `<div class="t">벽 × 인필 교호작용 — 곱셈 가정이 틀렸을 수 있음</div><div class="d">` +
    `<a href="${IT.url}">${esc(IT.source)}</a> 회귀모델에 <strong>${esc(IT.term)} 계수 +${IT.coefficient}</strong> 가 실제로 존재합니다. ` +
    `주효과는 인필 F=${IT.anova_main["인필밀도"].F}, 셸 F=${IT.anova_main["셸수"].F} 로 둘 다 유의하지만 ` +
    `<strong>교호항 p값은 페이월로 확보 실패</strong>했습니다. ${esc(IT.note.split("계산기의")[1] ? "계산기의" + IT.note.split("계산기의")[1] : "")}` +
    `</div></div><span class="pill">유의성 미확인</span></div>` +

    `<div class="chk warn-s"><div class="stripe"></div><div class="body">` +
    `<div class="t">Upright 방향 강도 — Allum 2020 과 정면 배치</div><div class="d">` +
    `Allum: Z 59.1 vs F 63.9 MPa (거의 같음) ↔ Reverte: <strong>Upright 11.5 vs Flat 47.8 MPa (1/4)</strong>. ` +
    `Allum 은 단일 필라멘트 폭 커스텀 시편, Reverte 는 통상 슬라이서 시편입니다. ` +
    `<strong>일반 부품에는 Reverte 쪽이 가깝습니다.</strong>` +
    `</div></div><span class="pill">Reverte 채택</span></div>`;

  drawStaticCharts();
}

function drawStaticCharts() {
  const s = D.series.infill;
  const keep = s.x.filter((_, i) => !s.e_excluded[i]);
  const keepE = s.e.filter((_, i) => !s.e_excluded[i]);

  chart("ch-infill-ts", {
    series: [{ x: s.x, y: s.ts, type: "area", color: C("--accent"), label: "실측" }],
    markers: s.x.map((x, i) => ({ x, y: s.ts[i] })),
    xLabel: "인필 %", yLabel: "인장강도 MPa", yZero: true,
  });

  chart("ch-infill-e", {
    series: [
      { x: keep, y: keepE, color: C("--cool"), label: "보간에 사용" },
      { x: s.x, y: s.e, color: C("--crit"), dash: [3, 3], width: 1.2, label: "표값 전체" },
    ],
    markers: s.x.map((x, i) => ({ x, y: s.e[i], color: s.e_excluded[i] ? C("--crit") : C("--cool"), label: s.e_excluded[i] ? "이상치" : "" })),
    xLabel: "인필 %", yLabel: "영률 MPa", yZero: true,
  });

  const sn = D.series.sn;
  const cols = { "Smooth": C("--cool"), "Edge-notched": C("--crit"), "Center-hole": C("--warn") };
  chart("ch-sn", {
    series: Object.entries(sn).map(([k, v]) => ({ x: v.n, y: v.amp, type: "scatter", color: cols[k], label: k, r: 3.5 })),
    xLabel: "사이클 N_f", yLabel: "응력진폭 MPa", xLog: true,
  });

  const P2 = D.infill_pattern.rows;
  chart("ch-pattern", {
    series: [{ x: P2.map((_, i) => i), y: P2.map(r => r.ts), type: "area", color: C("--accent"), label: "인장 MPa" }],
    markers: P2.map((r, i) => ({ x: i, y: r.ts, label: r.pattern })),
    xLabel: "Grid → Honeycomb → Rectilinear → Adaptive cubic", yLabel: "인장강도 MPa", yZero: true,
  });

  const DR = D.direction.rows;
  chart("ch-dir", {
    series: [
      { x: DR.map((_, i) => i), y: DR.map(r => r.ts), color: C("--accent"), label: "인장" },
      { x: DR.map((_, i) => i), y: DR.map(r => r.fs), color: C("--cool"), label: "굴곡" },
    ],
    markers: DR.map((r, i) => ({ x: i, y: r.ts, label: r.dir })),
    xLabel: "Flat → On-edge → Upright", yLabel: "강도 MPa", yZero: true,
  });

  const nl = D.series.nl;
  chart("ch-nl", {
    series: [
      { x: nl.curve_x, y: nl.curve_y, color: C("--accent"), label: "58.19 / r^1.5" },
      { x: nl.points.filter(p => p.mode === "A").map(p => p.r), y: nl.points.filter(p => p.mode === "A").map(() => 0), type: "scatter", color: C("--crit"), r: 0 },
    ],
    xLabel: "r = 노즐/레이어", yLabel: "강도 페널티 MPa",
    vlines: [{ x: 1.6, label: "계면/벌크 경계", color: C("--crit") }, { x: 2, label: "최적 시작", color: C("--cool") }],
    yZero: true,
  });
}

function renderResult(R) {
  const m = R.material, sec = R.section;

  /* 한계 검증 */
  $("sig-chain").textContent = `공칭 ${f(R.sigma_nominal)} × Kt ${f(R.kt.kt)} = 국부 ${f(R.sigma_local)} MPa`;
  const map = { ok: "ok-s", warn: "warn-s", bad: "bad-s" };
  let checks = R.limits.map(l =>
    `<div class="chk ${map[l.state]}"><div class="stripe"></div><div class="body">` +
    `<div class="t">${esc(l.key)}</div><div class="d">국부 응력 <strong>${f(l.value)} MPa</strong> vs 한계 <strong>${f(l.limit)} MPa</strong>. ${esc(l.desc)}</div>` +
    `</div><span class="pill">${esc(l.pill)}</span></div>`).join("");

  const sf = (R.buckling_sf === null || R.buckling_sf === undefined) ? null : R.buckling_sf;
  const noLoad = sf === null;
  const bs = noLoad ? "ok" : sf >= 2 ? "ok" : sf >= 1 ? "warn" : "bad";
  checks += `<div class="chk ${map[bs]}"><div class="stripe"></div><div class="body">` +
    `<div class="t">좌굴</div><div class="d">P_cr <strong>${fx(R.buckling.P_cr)} N</strong>` +
    (noLoad ? " · 하중이 0이라 안전율을 계산하지 않았습니다."
            : ` vs 하중 <strong>${f(num("i-load"))} N</strong> → 안전율 <strong>${f(sf)}</strong>.`) +
    ` 세장비 ${f(R.buckling.slenderness, 1)}, ${esc(R.buckling.label)} (k=${R.buckling.k}). 약축 I_min 기준.` +
    // D-49 가 API 에 Johnson/오일러 모드를 실었는데 UI 가 안 보여줬다(배치 56).
    // 짧은 기둥에서 "오일러 SF" 로 읽으면 6배 낙관이던 그 맥락이 화면에서 사라진다.
    (R.buckling.mode ? ` <strong>${R.buckling.mode === "johnson"
      ? "Johnson 영역(짧은 기둥 — 압괴 지배)" : "오일러 영역(탄성좌굴)"}</strong>` +
      (R.buckling.mode === "johnson"
        ? ` — 순수 오일러는 σ_cr 을 ${f(R.buckling.sigma_cr_euler / R.buckling.sigma_cr, 1)}배 부풀립니다.`
        : "") : "") +
    `</div>` +
    `</div><span class="pill">${noLoad ? "하중 0" : sf >= 2 ? "여유" : sf >= 1 ? "경계" : "좌굴"}</span></div>`;

  const z = R.nozzle_layer.zone;
  checks += `<div class="chk ${map[z.state]}"><div class="stripe"></div><div class="body">` +
    `<div class="t">노즐 / 레이어 비</div><div class="d">r = <strong>${f(R.nozzle_layer.r)}</strong>. ${esc(z.desc)}. 강도 페널티 −${f(R.nozzle_layer.penalty, 1)} MPa. r ≥ 2 하려면 레이어 ${f(R.nozzle_layer.layer_for_r2)} mm 이하.</div>` +
    `</div><span class="pill">${esc(z.label)}</span></div>`;
  $("c-checks").innerHTML = checks;

  /* 재료·단면 */
  $("c-mat").innerHTML =
    card("인장강도 (추정)", f(m.ts, 1), "MPa", `인필 ${$("i-infill").value} % · 벽 ${Math.min(num("i-wall"), m.max_wall)}겹`, "hi") +
    card("영률 E", f(m.E, 0), "MPa", `인필 데이터셋[1] · 재료표[7]는 ${f(m.E_alt, 0)} (×${f(m.E_ratio)})`) +
    card("벽 배율", "×" + f(m.wall_factor), "", "2겹 기준") +
    card("단면적 A", f(sec.A, 1), "mm²", "") +
    card("I (강축)", fx(sec.I), "mm⁴", "") +
    card("I_min (약축)", fx(sec.I_min), "mm⁴", "좌굴용") +
    card("단면계수 S", fx(sec.S), "mm³", "") +
    card("회전반경 k", f(sec.k), "mm", "");
  let mn = [`<strong>${esc(m.assumption)}</strong>`];
  if (m.clamped_wall) mn.push(`<span style="color:var(--warn)">벽 개수가 문헌 범위(최대 ${m.max_wall}겹) 밖이라 ${m.max_wall}겹 값으로 고정했습니다.</span>`);
  if (m.clamped_infill) mn.push(`<span style="color:var(--warn)">인필이 문헌 범위(40–100 %) 밖이라 끝값으로 고정했습니다.</span>`);
  if (m.E_note) mn.push(`<span style="color:var(--warn)">${esc(m.E_note)}</span>`);
  $("fn-mat").innerHTML = mn.join(" ");

  /* 보 */
  const b = R.beam;
  $("c-beam").innerHTML =
    card("최대 모멘트", fx(b.M), "N·mm", esc(b.label)) +
    card("굽힘응력 σ", f(b.sigma), "MPa", "공칭") +
    card("최대 처짐 δ", f(b.delta, 3), "mm", "순간 탄성값") +
    card("처짐 / 스팬", "1/" + f(num("i-span") / b.delta, 0), "", "L/δ");

  /* 크리프 */
  const cp = R.creep, cc = R.charts.creep;
  const sev = cp.factor >= 1.5 ? "bad" : cp.factor >= 1.2 ? "warn" : "ok";
  $("c-creep").innerHTML =
    card("탄성 처짐 (t=0)", f(cp.delta_elastic, 3), "mm", "순간값") +
    card(`${f(cp.hours, 2)} h 후 처짐`, f(cp.delta_t, 3), "mm", "크리프 포함", "hi") +
    card("증가분", "+" + f(cp.increase, 3), "mm", `배율 ×${f(cp.factor, 3)}`, sev === "ok" ? "" : "hi") +
    card("m (늘어진 지수)", f(cp.m, 3), "", "Kohlrausch") +
    card("τ (특성시간)", fx(cp.tau / 3600), "h", `방치 ${f(cp.aging_h, 1)} h 기준`);

  $("creep-warn").innerHTML = cp.warn.length
    ? cp.warn.map(w => `<div class="chk warn-s"><div class="stripe"></div><div class="body">` +
        `<div class="t">외삽 경고</div><div class="d">${esc(w)}</div></div></div>`).join("")
    : `<div class="chk ok-s"><div class="stripe"></div><div class="body"><div class="t">측정 범위 안</div>` +
      `<div class="d">시간·숙성·응력 모두 논문 측정 범위 안입니다.</div></div></div>`;

  chart("ch-creep", {
    series: [{ x: cc.x, y: cc.y, type: "area", color: C("--crit"), label: "δ(t)" }],
    xLabel: "하중 유지 시간 h (로그)", yLabel: "처짐 mm", xLog: true,
    hlines: [{ y: cp.delta_elastic, label: "탄성 처짐", color: C("--cool") }],
    vlines: [{ x: Math.max(cp.hours, 1 / 60), label: "설정 시간", color: C("--accent") }],
  });

  chart("ch-moment", {
    series: [{ x: R.charts.beam.x, y: R.charts.beam.M, type: "area", color: C("--accent") }],
    xLabel: "x mm", yLabel: "M N·mm", yZero: true,
  });
  chart("ch-defl", {
    series: [{ x: R.charts.beam.x, y: R.charts.beam.y, type: "area", color: C("--violet") }],
    xLabel: "x mm", yLabel: "δ mm", yZero: true,
  });

  /* 응력 분포 히트맵 */
  const sfld = R.stress_field, prof = R.stress_profile;
  const signed = $("i-hm-mode").value === "signed";
  const climit = R.limits[0].limit;
  heatmap("hm-stress", {
    x: sfld.x, y: sfld.y, z: sfld.sigma, signed, limit: climit,
    xLabel: "x mm", yLabel: "y (중립축 기준) mm", unit: "MPa",
  });
  chart("ch-profile", {
    series: [{ x: prof.sigma, y: prof.y, color: C("--accent"), label: "σ" }],
    vlines: [{ x: 0, label: "", color: C("--ink-3"), dash: [2, 3] },
             { x: climit, label: `크리프 ${climit}`, color: C("--crit") },
             { x: -climit, label: "", color: C("--crit") }],
    xLabel: "σ MPa", yLabel: "y mm",
  });
  const over = sfld.sigma.flat().filter(v => Math.abs(v) > climit).length;
  const total = sfld.sigma.length * sfld.sigma[0].length;
  $("c-stress").innerHTML =
    card("최대 인장", f(sfld.max), "MPa", "하부 최외단(부호 +)", sfld.max > climit ? "bad" : "ok") +
    card("최대 압축", f(sfld.min), "MPa", "상부 최외단(부호 −)") +
    card("한계 초과 면적", f(100 * over / total, 1), "%", `|σ| > ${climit} MPa`, over ? "bad" : "ok") +
    card("중립축 응력", "0.00", "MPa", "y = 0");

  /* 모서리 처리 */
  const ideal = R.corners.find(c => c.key === "ideal");
  rows("t-corner", R.corners.map(c => {
    const same = c.load_lo === c.load_hi;
    const rel = ideal && ideal.load_lo ? c.load_lo / ideal.load_lo : 0;
    return `<tr class="${c.key === "fillet" ? "act" : c.verified ? "" : "conflict"}">` +
      `<td>${esc(c.label)}</td>` +
      `<td>${same ? f(c.kt_lo, 3) : f(c.kt_lo, 2) + " – " + f(c.kt_hi, 2)}</td>` +
      `<td>${same ? f(c.load_lo, 1) : f(c.load_lo, 1) + " – " + f(c.load_hi, 1)} ${esc(c.unit)}</td>` +
      `<td>${same ? f(rel * 100, 1) + " %" : f(rel * 100, 0) + " – " + f((ideal.load_lo ? c.load_hi / ideal.load_lo : 0) * 100, 0) + " %"}</td>` +
      `<td>${esc(c.grade)}</td></tr>`;
  }).join(""));
  $("fn-corner").innerHTML =
    `<strong style="color:var(--crit)">필렛만 검증된 값입니다.</strong> 각진 모서리(Kt 3–4)와 챔퍼(Kt 1.5–2.0)는 ` +
    `CNC 설계 블로그에서 온 <strong>[커뮤니티-검증안됨]</strong> 등급이고, 형상 정의(D/d 비, 공칭응력 기준)가 명시돼 있지 않습니다. ` +
    `<strong>범위로만 읽으시고 단일값으로 신뢰하지 마십시오.</strong> ` +
    `확실한 것은 <strong>필렛 &gt; 챔퍼 &gt; 각진 모서리</strong> 순서와, 하중이 필렛은 매끄러운 곡선을 따라 흐르지만 ` +
    `챔퍼는 베벨 양끝에서 방향이 급변한다는 물리적 이유뿐입니다.`;

  /* 최적 조합 */
  const O = R.optimize;
  const g2 = (key) => O.walls.map(w => O.infills.map(i => {
    const r = O.rows.find(r => r.wall === w && r.infill === i);
    return r ? r[key] : 0;
  }));
  heatmap("hm-eff", {
    x: O.infills, y: O.walls, z: g2("ts_per_mass"),
    xLabel: "인필 %", yLabel: "벽 개수", unit: "MPa/체적비",
  });
  heatmap("hm-sf", {
    x: O.infills, y: O.walls, z: g2("sf"), limit: 2.0,
    xLabel: "인필 %", yLabel: "벽 개수", unit: "안전율",
  });
  const bs2 = O.best_strength, be = O.best_efficiency, ls = O.lightest_safe;
  $("c-opt").innerHTML =
    card("최대 강도", `벽${bs2.wall} · ${bs2.infill}%`, "", `${f(bs2.ts, 1)} MPa`, "hi") +
    card("최고 질량효율", `벽${be.wall} · ${be.infill}%`, "", `${f(be.ts_per_mass, 1)} MPa/체적비`, "ok") +
    (ls ? card("SF≥2 최경량", `벽${ls.wall} · ${ls.infill}%`, "", `체적비 ${f(ls.frac * 100, 1)} %`, "ok")
        : card("SF≥2 최경량", "없음", "", "어떤 조합도 안전율 2를 못 넘음", "bad")) +
    card("현재 체적비", f(R.solid_fraction.fraction * 100, 1), "%", `벽 두께 ${f(R.solid_fraction.wall_t)} mm`);
  $("fn-opt").innerHTML = `<strong>${esc(O.note)}</strong> 벽 4겹 이상은 문헌이 없어 탐색 범위에서 제외했습니다.`;

  /* 좌굴 */
  const bk = R.buckling;
  $("c-buck").innerHTML =
    card("임계하중 P_cr", fx(bk.P_cr), "N", `${esc(bk.label)}, 설계 k=${bk.k}`, bs === "bad" ? "bad" : bs === "ok" ? "ok" : "") +
    card("안전율", noLoad ? "—" : f(sf), "", "P_cr / 하중") +
    card("세장비 Le/r", f(bk.slenderness, 1), "", "장주 판단") +
    card("임계응력", f(bk.sigma_cr), "MPa", "P_cr / A") +
    /* 이론 K 로 계산하면 P_cr 이 최대 69 % 높게 나온다. 그 차이를 숨기면
       사용자는 자기가 무엇을 가정했는지 모른 채 낙관값을 본다. */
    (bk.note
      ? `<div class="note">⚠️ ${esc(bk.note)}. 이론 K=${bk.k_theory} 기준 P_cr 은 ` +
        `<strong>${fx(bk.P_cr_theory)} N</strong> 이다 — 접합이 실제로 이상적일 때만 유효하다.</div>`
      : "");
  chart("ch-buck", {
    series: [{ x: R.charts.buckling.x, y: R.charts.buckling.y, color: C("--accent"), label: "P_cr" }],
    markers: [{ x: num("i-col_len"), y: bk.P_cr, label: "현재" }],
    hlines: [{ y: num("i-load"), label: `하중 ${f(num("i-load"), 0)} N`, color: C("--crit") }],
    xLabel: "기둥 길이 mm", yLabel: "P_cr N", yLog: true,
  });

  /* 필렛 */
  const k = R.kt;
  $("c-kt").innerHTML =
    card("Kt", f(k.kt, 3), "", k.corr_valid ? "보정계수 적용" : "KtN 단계", "hi") +
    card("Kts (얕은 극한)", f(k.Kts, 3), "", "식 5a/5b") +
    card("Ktd (깊은 극한)", f(k.Ktd, 3), "", k.mode === "tension" ? "식 9" : "식 10") +
    card("KtN (Neuber)", f(k.KtN, 3), "", `m = ${k.m}`) +
    card("λ = 2h/D", f(k["lambda"], 3), "", "") +
    card("ε = 2ρ/D", f(k.eps, 3), "", "") +
    card("R / d", f(num("i-fillet_r") / num("i-fillet_d"), 3), "", "권장 ≥ 0.5") +
    card("보정계수", f(k.corr, 4), "", k.corr_valid ? "유효범위 내" : "미적용");
  $("fn-kt").innerHTML =
    `<strong>${esc(k.note)}</strong> 공칭응력 기준: ${esc(k.nominal)}. ` +
    `PLA는 취성이라 노치 민감도 q ≈ 1 → <strong>K<sub>f</sub> ≈ K<sub>t</sub></strong>. 연성 금속과 달리 정적하중에서도 Kt를 그대로 적용해야 합니다. ` +
    `⚠️ 이 공식은 <strong>계단형 평판의 어깨 필렛</strong> 전용입니다 — 벽-바닥 코너 필렛이나 거싯과는 형상이 다릅니다.`;
  chart("ch-kt", {
    series: [{ x: R.charts.kt.x, y: R.charts.kt.y, color: C("--accent"), label: "Kt" }],
    markers: [{ x: num("i-fillet_r") / num("i-fillet_d"), y: k.kt, label: `Kt ${f(k.kt, 2)}` }],
    vlines: [{ x: 0.5, label: "R/d = 0.5", color: C("--cool") }],
    xLabel: "ρ / d", yLabel: "Kt",
  });

  /* 기어 */
  const g = R.gear;
  $("c-gear").innerHTML =
    card("피치원 지름", f(g.d_pitch, 1), "mm", "m × z") +
    card("접선하중 Wt", f(g.Wt, 1), "N", "2T / d") +
    card("상당잇수 zv", f(g.zv, 1), "", $("i-gear_kind").value === "bevel" ? "z / cos δ" : "= z") +
    card("Lewis Y", f(g.Y, 4), "", "Table 14-2 보간") +
    card("이뿌리 응력", f(g.sigma), "MPa", "σ = Wt/(bmY)", g.sigma > g.allow ? "bad" : "ok") +
    card("안전율", f(g.sf), "", `허용 ${f(g.allow, 0)} MPa (크리프)`) +
    card("b / m", f(g.b_over_m, 1), "", "권장 6–8, 상한 12");
  const bmin = D.options.bevel_min_teeth;
  $("fn-gear").innerHTML =
    `허용응력은 <strong>크리프 한계 10 MPa</strong>를 씁니다 — PLA 기어는 정적 강도가 아니라 크리프·발열이 먼저 한계입니다. ` +
    `치폭은 <strong>b = 6–8 m</strong> 권장, VDI 2736 간략식 상한 <span class="mono">b/m ≤ 12</span>. ` +
    `Gleason 최소 피니언 잇수(축각 90°, 압력각 20°): 직선베벨 1:1에서 <strong>16개</strong>, 스파이럴 <strong>17개</strong>, 기어비 2.31에서 13개.`;

  const gy = R.charts.gear_y;
  chart("ch-gear-y", {
    series: [{ x: gy.z, y: gy.Y, type: "area", color: C("--cool"), label: "Lewis Y" }],
    markers: [{ x: Math.min(Math.max(g.zv, 12), 60), y: g.Y, label: `zv ${f(g.zv, 1)}` }],
    xLabel: "잇수 z", yLabel: "Y",
  });
  chart("ch-gear-s", {
    series: [{ x: gy.z, y: gy.rel_stress, type: "area", color: C("--crit"), label: "상대 σ ∝ z/Y" }],
    xLabel: "잇수 z (지름 고정)", yLabel: "상대 이뿌리응력", yZero: true,
  });

  /* 열수축 */
  const t = R.thermal;
  $("c-warp").innerHTML =
    card("수축량 ΔL", f(t.dL, 3), "mm", `${$("i-warp_len").value} mm · ΔT ${$("i-warp_dT").value} K`, "hi") +
    card("변형률", (t.strain * 100).toFixed(3), "%", "α · ΔT") +
    card("구속응력", f(t.sigma), "MPa", "E · ε (상한)") +
    card("구속력", fx(t.force), "N", "σ · A (상한)");

  /* 공정 */
  const rg = R.regression, nl = R.nozzle_layer;
  $("c-proc").innerHTML =
    card("회귀 예측 TS", f(rg.ts, 1), "MPa", rg.out_of_range.length ? "" : "전 인자 유효범위 내", rg.out_of_range.length ? "" : "ok") +
    card("범위 이탈", rg.out_of_range.length ? rg.out_of_range.join(" · ") : "없음", "",
      rg.out_of_range.length ? "이 인자는 외삽이라 신뢰 불가" : "저자 명시 범위 내",
      rg.out_of_range.length ? "bad" : "") +
    card("r = N / L", f(nl.r), "", esc(nl.zone.label)) +
    card("권장 레이어", "≤ " + f(nl.layer_for_r2), "mm", "r ≥ 2");

  document.querySelectorAll("#t-infill tbody tr").forEach(tr =>
    tr.classList.toggle("act", Math.abs(+tr.dataset.i - num("i-infill")) < 10));
  document.querySelectorAll("#t-wall tbody tr").forEach(tr =>
    tr.classList.toggle("act", +tr.dataset.w === Math.min(num("i-wall"), m.max_wall)));
}

/* ── 통신 ──────────────────────────────────────────────────── */
async function run() {
  if (busy) { again = true; return; }
  busy = true;
  try {
    const res = await fetch("/api/calc", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload()),
    });
    if (res.ok) {
      $("err").style.display = "none";
      renderResult(await res.json());
    } else {
      const j = await res.json().catch(() => ({}));
      $("err").style.display = "block";
      $("err").innerHTML = `<strong>입력 오류.</strong> ${esc(j.detail || res.status)}`;
    }
  } catch (e) {
    $("err").style.display = "block";
    $("err").innerHTML = "<strong>서버에 연결하지 못했습니다.</strong> <code>uvicorn main:app --reload</code> 확인.";
  }
  busy = false;
  if (again) { again = false; run(); }
}

let timer = null;
function schedule() { clearTimeout(timer); timer = setTimeout(run, 90); }

/* ── 부팅 ──────────────────────────────────────────────────── */
function syncLoadUnit() {
  // 등분포하중 케이스는 단위가 N/mm 다
  const dist = $("i-beam_case").value.endsWith("udl");
  $("load-u").textContent = dist ? "N/mm" : "N";
}

function bind() {
  document.querySelectorAll("input, select").forEach(el => {
    el.addEventListener("input", schedule);
    el.addEventListener("change", schedule);
  });
  $("i-shape").addEventListener("change", () => { buildDims($("i-shape").value); schedule(); });
  $("i-beam_case").addEventListener("change", syncLoadUnit);
  syncLoadUnit();
}

$("tgl").addEventListener("click", () => {
  const r = document.documentElement;
  const cur = r.getAttribute("data-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
  r.setAttribute("data-theme", cur === "dark" ? "light" : "dark");
  drawStaticCharts(); run();
});

fetch("/api/dataset")
  .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .then(d => { D = d; renderStatic(); bind(); run(); })
  .catch(() => { $("err").style.display = "block"; });
