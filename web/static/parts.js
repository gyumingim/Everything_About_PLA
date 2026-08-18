/* 부품 생성기 UI — 부품 선택 → 입력 폼 → POST /api/part/<name> → 렌더.
   계산은 전부 서버(parts.py). 여기는 폼과 그리기만. */

const $ = id => document.getElementById(id);
const f = (x, n = 2) => (x === null || x === undefined || !isFinite(x)) ? "—" : Number(x).toFixed(n);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

/* 부품별 입력 폼 정의 — {key, label, unit, value, step} 또는 {select} */
const FORMS = {
  hub_coupler: {
    label: "휠 허브 커플러", fields: [
      { key: "shaft_d", label: "축 지름", unit: "mm", value: 8, step: 0.5 },
      { key: "torque", label: "전달 토크", unit: "N·mm", value: 1500, step: 100 },
      { key: "bolt", label: "볼트", select: ["M3", "M4", "M5", "M6"], value: "M5" },
      { key: "n_bolts", label: "볼트 수", unit: "개", value: 4, step: 1 },
      { key: "dcut_depth", label: "D컷 깊이(빈칸=자동)", unit: "mm", value: "", step: 0.1, opt: true },
    ],
  },
  bearing_housing: {
    label: "베어링 하우징", fields: [
      { key: "bearing", label: "베어링", select: ["608", "6000", "6001", "6002", "6003", "6004", "6201", "6202", "6203", "6204"], value: "608" },
      { key: "load", label: "반경 하중", unit: "N", value: 490.5, step: 10 },
      { key: "bolt", label: "마운트 볼트", select: ["M3", "M4", "M5", "M6"], value: "M5" },
      { key: "n_bolts", label: "볼트 수(짝수)", unit: "개", value: 2, step: 2 },
    ],
  },
  motor_mount: {
    label: "모터 마운트", fields: [
      { key: "motor", label: "모터", select: ["NEMA17", "NEMA23", "NEMA34"], value: "NEMA23" },
      { key: "torque", label: "모터 토크", unit: "N·mm", value: 2000, step: 100 },
      { key: "chain_tension", label: "체인 장력", unit: "N", value: 66.7, step: 10 },
      { key: "frame_bolt", label: "프레임 볼트", select: ["M4", "M5", "M6"], value: "M5" },
      { key: "slot_travel", label: "슬롯 이동량", unit: "mm", value: 10, step: 1 },
    ],
  },
  spur_gear: {
    label: "평기어 (인벌류트)", fields: [
      { key: "module", label: "모듈", unit: "mm", value: 2, step: 0.25 },
      { key: "z", label: "잇수", unit: "개", value: 20, step: 1 },
      { key: "torque", label: "전달 토크", unit: "N·mm", value: 1000, step: 100 },
      { key: "bore_d", label: "축 구멍", unit: "mm", value: 8, step: 0.5 },
      { key: "dcut_depth", label: "D컷 깊이(빈칸=원형)", unit: "mm", value: "", step: 0.1, opt: true },
    ],
  },
  steering_knuckle: {
    /* 포크 4피스(D-62): 레그×2 + 크라운 + 힐. 조향축(킹핀)⊥회전축(액슬). */
    label: "조향 너클 (포크 4피스)", fields: [
      { key: "load", label: "이 휠 수직하중(빈칸=지속최악)", unit: "N", value: "", step: 10, opt: true },
      { key: "wheel_od", label: "휠 외경(트레드 포함)", unit: "mm", value: 200, step: 10 },
      { key: "wheel_w", label: "휠 폭", unit: "mm", value: 40, step: 5 },
      { key: "steer_lever", label: "조향 레버(암 반경)", unit: "mm", value: 48, step: 2 },
      { key: "axle_bolt", label: "액슬 볼트", select: ["M12"], value: "M12" },
      { key: "kingpin_bolt", label: "킹핀 로드", select: ["M12"], value: "M12" },
      { key: "joint_bolt", label: "조인트 볼트", select: ["M5", "M6"], value: "M5" },
      { key: "arm_bolt", label: "암핀 볼트", select: ["M5", "M6"], value: "M5" },
      { key: "piece", label: "STL 피스 (leg×2·crown·heel)", select: ["leg", "crown", "heel"], value: "leg" },
    ],
  },
  gearbox: {
    /* 2단 고정 감속기(배치 64). 기어는 z17:z56 ×2 = 10.85:1 고정 — 모듈·잇수는
       베드·언더컷 제약의 유일 조합대라 폼에 노출하지 않는다. */
    label: "PLA 기어박스", fields: [
      { key: "motor_rpm", label: "모터 정격 회전수", unit: "rpm", value: 2750, step: 50 },
      { key: "motor_bore", label: "모터축 지름(실물 확인)", unit: "mm", value: 8, step: 0.5 },
      { key: "motor_dcut", label: "모터축 D컷 깊이", unit: "mm", value: 1, step: 0.25 },
      { key: "piece", label: "STL 피스", select: ["unit", "pinion", "outgear", "plate_motor", "plate_far"], value: "unit" },
    ],
  },
  steering_arm: {
    label: "스티어링 암", fields: [
      { key: "load", label: "휠 수직하중", unit: "N", value: 245.25, step: 10 },
      { key: "scrub", label: "스크럽 반경", unit: "mm", value: 20, step: 5 },
      { key: "arm_r", label: "너클 암 반경", unit: "mm", value: 40, step: 5 },
      { key: "length", label: "구멍 중심간", unit: "mm", value: 60, step: 5 },
      { key: "bolt", label: "볼트", select: ["M3", "M4", "M5"], value: "M5" },
    ],
  },
  handlebar_hub: {
    label: "핸들 허브", fields: [
      { key: "column_d", label: "칼럼 지름", unit: "mm", value: 12, step: 1 },
      { key: "hand_force", label: "한 손 힘", unit: "N", value: 50, step: 10 },
      { key: "half_width", label: "핸들 반폭", unit: "mm", value: 200, step: 10 },
      { key: "bolt", label: "볼트", select: ["M4", "M5", "M6"], value: "M5" },
    ],
  },
  disc_adapter: {
    label: "브레이크 디스크 어댑터", fields: [
      { key: "wheel_load", label: "휠 하중", unit: "N", value: 490.5, step: 10 },
      { key: "wheel_od", label: "휠 외경", unit: "mm", value: 200, step: 10 },
      { key: "hub_bolt", label: "허브 볼트", select: ["M4", "M5", "M6"], value: "M5" },
      { key: "n_hub_bolts", label: "허브 볼트 수", unit: "개", value: 4, step: 1 },
      { key: "bore_d", label: "축 구멍", unit: "mm", value: 20, step: 1 },
    ],
  },
};

let CUR = "hub_coupler";

function showErr(t, d) {
  const e = $("err");
  e.style.display = "block";
  e.innerHTML = `<strong>${esc(t)}</strong> ${esc(d)}`;
}

function box(kind, title, desc) {
  return `<div class="chk ${kind}-s"><div class="stripe"></div><div class="body">` +
    `<div class="t">${esc(title)}</div><div class="d">${esc(desc)}</div></div></div>`;
}

const card = (k, v, u, n, cls = "") =>
  `<div class="card ${cls}"><span class="k">${k}</span>` +
  `<span class="v">${v}${u ? ` <small>${u}</small>` : ""}</span>` +
  `${n ? `<span class="n">${n}</span>` : ""}</div>`;

function buildSelector() {
  $("psel").innerHTML = Object.entries(FORMS).map(([k, v]) =>
    `<button data-p="${k}" class="${k === CUR ? "on" : ""}">${esc(v.label)}</button>`).join("");
  document.querySelectorAll("#psel button").forEach(b =>
    b.addEventListener("click", () => { CUR = b.dataset.p; buildSelector(); buildForm(); run(); }));
}

function buildForm() {
  const fm = FORMS[CUR];
  $("f-title").textContent = fm.label + " — 입력";
  $("fields").innerHTML = fm.fields.map(fd => {
    if (fd.select) {
      return `<div class="fld full"><label>${esc(fd.label)}</label>` +
        `<select data-k="${fd.key}">` +
        fd.select.map(o => `<option ${o == fd.value ? "selected" : ""}>${o}</option>`).join("") +
        `</select></div>`;
    }
    return `<div class="fld"><label>${esc(fd.label)} <span class="u">${esc(fd.unit || "")}</span></label>` +
      `<input type="number" data-k="${fd.key}" value="${fd.value}" step="${fd.step || 1}"` +
      `${fd.opt ? ' placeholder="자동"' : ""}></div>`;
  }).join("");
  document.querySelectorAll("#fields input, #fields select").forEach(el =>
    el.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 250); }));
}

function payload() {
  const o = {};
  document.querySelectorAll("#fields [data-k]").forEach(el => {
    const v = el.value.trim ? el.value.trim() : el.value;
    if (v === "") return;                      // 빈칸 = 자동
    o[el.dataset.k] = el.tagName === "SELECT" && isNaN(Number(v)) ? v :
      (el.tagName === "SELECT" ? v : Number(v));
  });
  return o;
}

async function run() {
  let r, j;
  try {
    r = await fetch(`/api/part/${CUR}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload()),
    });
    j = await r.json();
  } catch (e) { showErr("서버 연결 실패", String(e)); return; }
  if (!r.ok) {
    showErr("입력이 성립하지 않습니다", typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail));
    $("dl-stl").disabled = true;
    return;
  }
  $("err").style.display = "none";
  $("dl-stl").disabled = false;
  render(j);
}

function render(j) {
  const sp = j.spec, ck = sp.check, mesh = j.mesh;
  const ok = (ck.pass || ck.pass_as_flange_mount) && mesh.watertight;

  $("tag-mesh").textContent = `삼각형 ${mesh.tri.toLocaleString()} · ${f(mesh.mass_g, 0)} g`;

  let vd =
    card("판정", ok ? "통과" : "불합격", "",
      ck.pass_as_flange_mount && !ck.pass ? "강재 플랜지 결합 기준" : "", ok ? "" : "hi") +
    card("무게", f(mesh.mass_g, 0), "g", "인필 100 % 상한") +
    card("크기", `${f(j.bbox.x, 0)}×${f(j.bbox.y, 0)}×${f(j.bbox.z, 1)}`, "mm", "바운딩 박스");
  if (sp.mode) vd += card("구성", sp.mode.kind === "direct" ? "PLA 직결" : "강재 필요", "",
    sp.mode.label.slice(0, 40), sp.mode.kind === "direct" ? "" : "hi");
  $("c-verdict").innerHTML = vd;

  let h = "";
  if (sp.mode && sp.mode.kind !== "direct") h += box("warn", sp.mode.label, sp.mode.desc);
  for (const t of ck.tests || []) {
    h += `<div class="chk ${t.pass ? "ok" : "bad"}-s"><div class="stripe"></div><div class="body">` +
      `<div class="t">${esc(t.name)}</div><div class="d"><strong>${f(t.value)} ${esc(t.unit || "MPa")}</strong>` +
      ` / 한계 ${f(t.limit)} · SF ${f(t.sf)} — ${esc(t.desc || "")}</div></div>` +
      `<span class="pill">${t.pass ? "통과" : "초과"}</span></div>`;
  }
  if (ck.layout) for (const rrow of ck.layout.rows)
    h += box(rrow.pass ? "ok" : "bad", `배치 ${rrow.label} = ${f(rrow.value)}`,
      `최소 ${rrow.min} · ${rrow.grade}`);
  for (const w of sp.geometry_warn || []) h += box("warn", "형상 경고", w);
  if (ck.caveat) h += box("warn", "가정", ck.caveat);
  if (sp.print_note) h += box("ok", "출력", sp.print_note);
  if (sp.assembly_note) h += box("ok", "조립", sp.assembly_note);
  $("c-checks").innerHTML = h;

  $("t-dims").innerHTML = Object.entries(sp.dims || {}).map(([k, v]) =>
    `<tr><td class="mono">${esc(k)}</td><td>${typeof v === "number" ? f(v, 2) : esc(String(v))}</td></tr>`).join("");

  $("c-buy").innerHTML = (sp.buy || []).map(b => `<li>${esc(b)}</li>`).join("") ||
    "<li>구매품 없음</li>";

  $("c-basis").innerHTML = (sp.basis || []).map(b => {
    const shaky = (b.src || "").includes("근거없음") || (b.src || "").includes("⚠️");
    return box(shaky ? "warn" : "ok", `${b.key} = ${b.value}`, `${b.why} — ${b.src}`);
  }).join("") || box("ok", "자동 유도 없음", "전부 직접 입력했습니다.");
}

$("dl-stl").addEventListener("click", async () => {
  const btn = $("dl-stl");
  btn.disabled = true;
  const t = btn.textContent;
  btn.textContent = "생성 중…";
  try {
    const r = await fetch(`/api/part/${CUR}/stl`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload()),
    });
    if (!r.ok) { const j = await r.json().catch(() => ({})); showErr("STL 실패", j.detail || r.status); return; }
    const blob = await r.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    const pc = payload().piece;
    a.download = pc ? `${CUR}_${pc}.stl` : `${CUR}.stl`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  } finally { btn.disabled = false; btn.textContent = t; }
});

let timer = null;
buildSelector();
buildForm();
run();
