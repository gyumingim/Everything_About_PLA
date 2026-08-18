/* 자족 STL 뷰어 — 외부 라이브러리 0. 원시 WebGL 만 쓴다.
 *
 * 왜 three.js 를 안 쓰는가: CDN 금지(자족 원칙)이고, 번들을 저장소에 넣으면
 * 이 저장소가 검증하지 않는 수만 줄이 들어온다. 필요한 것은 삼각형 메시 하나를
 * 돌려 보는 것뿐이라 그만큼만 만든다.
 *
 * 왜 뷰어가 필요한가: STL 이 나왔다고 사용자가 그것을 본 것은 아니다. 슬라이서를
 * 열지 않고도 형상이 의도대로인지 확인할 수 있어야 한다.
 *
 * ⚠️ **이 뷰어는 판정 도구가 아니다.** 이 저장소의 규칙은 "3D 인식은 사진 금지,
 * 기하로만"이다 — 워터타이트·베드핏·부피는 `parts_export.py` 가 숫자로 검사하고,
 * 이 화면은 **사람이 보는 산출물**일 뿐이다. 화면이 멀쩡해 보이는 것은 근거가 아니다.
 */
"use strict";

/* ── 바이너리 STL 파서 ────────────────────────────────────────────────
 * 파이썬 쪽 `stlcheck.parse_stl` 과 **같은 포맷을 독립으로** 읽는다.
 * 헤더 80B + 삼각형 수 4B + (법선 12B + 정점 36B + 속성 2B) × n = 50B/삼각형.
 */
function parseSTL(buf) {
  const dv = new DataView(buf);
  if (buf.byteLength < 84) throw new Error("STL 이 84바이트보다 짧다");
  const n = dv.getUint32(80, true);
  const need = 84 + n * 50;
  if (buf.byteLength < need) {
    throw new Error(`STL 길이 불일치: 선언 ${n}개면 ${need}B 인데 ${buf.byteLength}B`);
  }
  const pos = new Float32Array(n * 9);
  const nrm = new Float32Array(n * 9);
  let o = 84;
  const lo = [Infinity, Infinity, Infinity];
  const hi = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < n; i++) {
    const nx = dv.getFloat32(o, true), ny = dv.getFloat32(o + 4, true),
          nz = dv.getFloat32(o + 8, true);
    o += 12;
    for (let v = 0; v < 3; v++) {
      const x = dv.getFloat32(o, true), y = dv.getFloat32(o + 4, true),
            z = dv.getFloat32(o + 8, true);
      o += 12;
      const k = i * 9 + v * 3;
      pos[k] = x; pos[k + 1] = y; pos[k + 2] = z;
      nrm[k] = nx; nrm[k + 1] = ny; nrm[k + 2] = nz;
      if (x < lo[0]) lo[0] = x; if (x > hi[0]) hi[0] = x;
      if (y < lo[1]) lo[1] = y; if (y > hi[1]) hi[1] = y;
      if (z < lo[2]) lo[2] = z; if (z > hi[2]) hi[2] = z;
    }
    o += 2;
  }
  return { pos, nrm, count: n, lo, hi };
}

/* ── 4×4 행렬 (열 우선) ──────────────────────────────────────────────── */
const M4 = {
  ident: () => new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]),
  mul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
      let s = 0;
      for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k];
      o[c * 4 + r] = s;
    }
    return o;
  },
  persp(fovy, asp, near, far) {
    const f = 1 / Math.tan(fovy / 2), o = new Float32Array(16);
    o[0] = f / asp; o[5] = f; o[11] = -1;
    o[10] = (far + near) / (near - far);
    o[14] = 2 * far * near / (near - far);
    return o;
  },
  lookAt(eye, at, up) {
    const sub = (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
    const norm = v => { const l = Math.hypot(...v) || 1; return [v[0]/l, v[1]/l, v[2]/l]; };
    const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
    const z = norm(sub(eye, at)), x = norm(cross(up, z)), y = cross(z, x);
    return new Float32Array([
      x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0,
      -(x[0]*eye[0]+x[1]*eye[1]+x[2]*eye[2]),
      -(y[0]*eye[0]+y[1]*eye[1]+y[2]*eye[2]),
      -(z[0]*eye[0]+z[1]*eye[1]+z[2]*eye[2]), 1]);
  },
};

const VS = `
attribute vec3 aPos; attribute vec3 aNrm;
uniform mat4 uMVP; uniform mat4 uMV;
varying vec3 vN; varying vec3 vP;
void main() {
  vN = mat3(uMV) * aNrm;
  vP = (uMV * vec4(aPos, 1.0)).xyz;
  gl_Position = uMVP * vec4(aPos, 1.0);
}`;

/* 두 방향 조명 + 약한 환경광. 면이 평평해 보이면 형상 판단이 어려워지므로
 * 반대편에서 약한 필 라이트를 준다. */
const FS = `
precision mediump float;
varying vec3 vN; varying vec3 vP;
uniform vec3 uColor;
void main() {
  vec3 n = normalize(vN);
  if (!gl_FrontFacing) n = -n;
  vec3 key = normalize(vec3(0.4, 0.7, 1.0));
  vec3 fill = normalize(vec3(-0.6, -0.3, 0.5));
  float d = max(dot(n, key), 0.0) * 0.75 + max(dot(n, fill), 0.0) * 0.25;
  vec3 e = normalize(-vP);
  float spec = pow(max(dot(reflect(-key, n), e), 0.0), 24.0) * 0.25;
  gl_FragColor = vec4(uColor * (0.22 + d) + spec, 1.0);
}`;

function compile(gl, src, type) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
    throw new Error("셰이더 컴파일 실패: " + gl.getShaderInfoLog(sh));
  }
  return sh;
}

class Viewer {
  constructor(canvas) {
    const gl = canvas.getContext("webgl", { antialias: true, depth: true });
    if (!gl) throw new Error("WebGL 을 쓸 수 없다");
    this.gl = gl; this.canvas = canvas;
    const p = gl.createProgram();
    gl.attachShader(p, compile(gl, VS, gl.VERTEX_SHADER));
    gl.attachShader(p, compile(gl, FS, gl.FRAGMENT_SHADER));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
      throw new Error("셰이더 링크 실패: " + gl.getProgramInfoLog(p));
    }
    this.prog = p;
    this.loc = {
      pos: gl.getAttribLocation(p, "aPos"),
      nrm: gl.getAttribLocation(p, "aNrm"),
      mvp: gl.getUniformLocation(p, "uMVP"),
      mv: gl.getUniformLocation(p, "uMV"),
      col: gl.getUniformLocation(p, "uColor"),
    };
    this.bufPos = gl.createBuffer();
    this.bufNrm = gl.createBuffer();
    this.count = 0;
    this.yaw = 0.7; this.pitch = 0.5; this.dist = 3;
    this.color = [0.62, 0.68, 0.78];
    gl.enable(gl.DEPTH_TEST);
    this._bindInput();
  }

  _bindInput() {
    const c = this.canvas;
    let drag = false, lx = 0, ly = 0;
    const down = e => { drag = true; lx = e.clientX; ly = e.clientY; };
    const move = e => {
      if (!drag) return;
      this.yaw += (e.clientX - lx) * 0.01;
      this.pitch += (e.clientY - ly) * 0.01;
      this.pitch = Math.max(-1.55, Math.min(1.55, this.pitch));
      lx = e.clientX; ly = e.clientY;
      this.draw();
    };
    const up = () => { drag = false; };
    c.addEventListener("mousedown", down);
    window.addEventListener("mousemove", move);
    window.addEventListener("mouseup", up);
    c.addEventListener("wheel", e => {
      e.preventDefault();
      this.dist *= e.deltaY > 0 ? 1.1 : 0.9;
      this.dist = Math.max(1.2, Math.min(20, this.dist));
      this.draw();
    }, { passive: false });
  }

  /* 모델을 원점 중심 · 단위 크기로 정규화해 올린다. 제원이 제각각이라
   * 그렇게 해야 같은 카메라로 전부 볼 수 있다. */
  load(mesh) {
    const gl = this.gl;
    const c = [0, 1, 2].map(i => (mesh.lo[i] + mesh.hi[i]) / 2);
    const span = Math.max(...[0, 1, 2].map(i => mesh.hi[i] - mesh.lo[i])) || 1;
    const p = new Float32Array(mesh.pos.length);
    for (let i = 0; i < mesh.pos.length; i += 3) {
      p[i] = (mesh.pos[i] - c[0]) / span;
      p[i + 1] = (mesh.pos[i + 1] - c[1]) / span;
      p[i + 2] = (mesh.pos[i + 2] - c[2]) / span;
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, this.bufPos);
    gl.bufferData(gl.ARRAY_BUFFER, p, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.bufNrm);
    gl.bufferData(gl.ARRAY_BUFFER, mesh.nrm, gl.STATIC_DRAW);
    this.count = mesh.count * 3;
    this.draw();
  }

  draw() {
    const gl = this.gl, c = this.canvas;
    const w = c.clientWidth, h = c.clientHeight;
    if (c.width !== w || c.height !== h) { c.width = w; c.height = h; }
    gl.viewport(0, 0, c.width, c.height);
    // /\\d+/ 는 리터럴 '\d' 를 찾는 정규식이라 항상 null 이었다(배경이 테마와
    // 무관하게 흰색으로 떨어지던 잠복 버그, 2026-08-18 도면집 작업에서 발견).
    const bg = getComputedStyle(document.body).backgroundColor.match(/\d+/g);
    gl.clearColor(bg ? bg[0] / 255 : 1, bg ? bg[1] / 255 : 1, bg ? bg[2] / 255 : 1, 1);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    if (!this.count) return;
    const eye = [
      this.dist * Math.cos(this.pitch) * Math.sin(this.yaw),
      this.dist * Math.sin(this.pitch),
      this.dist * Math.cos(this.pitch) * Math.cos(this.yaw)];
    const view = M4.lookAt(eye, [0, 0, 0], [0, 1, 0]);
    const proj = M4.persp(0.9, c.width / Math.max(1, c.height), 0.05, 100);
    gl.useProgram(this.prog);
    gl.uniformMatrix4fv(this.loc.mvp, false, M4.mul(proj, view));
    gl.uniformMatrix4fv(this.loc.mv, false, view);
    gl.uniform3fv(this.loc.col, this.color);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.bufPos);
    gl.enableVertexAttribArray(this.loc.pos);
    gl.vertexAttribPointer(this.loc.pos, 3, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.bufNrm);
    gl.enableVertexAttribArray(this.loc.nrm);
    gl.vertexAttribPointer(this.loc.nrm, 3, gl.FLOAT, false, 0, 0);
    gl.drawArrays(gl.TRIANGLES, 0, this.count);
  }
}

/* ── 페이지 ─────────────────────────────────────────────────────────── */
const $ = id => document.getElementById(id);

async function boot() {
  let viewer;
  try {
    viewer = new Viewer($("gl"));
  } catch (e) {
    $("err").textContent = "뷰어를 띄울 수 없다: " + e.message;
    $("err").hidden = false;
    return;
  }
  let parts = [];
  try {
    const r = await fetch("/api/parts-export");
    if (!r.ok) throw new Error("HTTP " + r.status);
    parts = (await r.json()).parts.filter(p => p.file);
  } catch (e) {
    $("err").textContent =
      "부품 목록을 못 읽었다 (" + e.message + "). `python parts_export.py` 를 먼저 돌려라.";
    $("err").hidden = false;
    return;
  }
  const sel = $("part");
  parts.forEach((p, i) => {
    const o = document.createElement("option");
    o.value = i;
    o.textContent = `${p.label} — ${p.mass_g.toFixed(0)} g`;
    sel.appendChild(o);
  });

  async function show(i) {
    const p = parts[i];
    $("err").hidden = true;
    $("meta").innerHTML =
      `<b>${p.label}</b> · ${p.size.map(v => v.toFixed(1)).join(" × ")} mm · ` +
      `${p.triangles.toLocaleString()} 삼각형 · ${p.mass_g.toFixed(0)} g · ` +
      `${p.hours.toFixed(2)} h<br><span class="note">${p.why}</span>`;
    $("checks").innerHTML = [
      ["워터타이트", p.watertight_indep],
      ["베드핏", p.bed_fit],
      ["구조검사", p.structural_pass],
    ].map(([k, v]) =>
      `<span class="chip ${v ? "ok" : "bad"}">${k} ${v ? "OK" : "NG"}</span>`).join(" ");
    viewer.color = p.key.includes("tread") ? [0.85, 0.55, 0.35] : [0.62, 0.68, 0.78];
    try {
      const r = await fetch("/" + p.file);
      if (!r.ok) throw new Error("HTTP " + r.status);
      viewer.load(parseSTL(await r.arrayBuffer()));
    } catch (e) {
      $("err").textContent = "STL 을 못 읽었다: " + e.message;
      $("err").hidden = false;
    }
  }
  sel.addEventListener("change", () => show(+sel.value));
  window.addEventListener("resize", () => viewer.draw());
  if (parts.length) show(0);
}

boot();
