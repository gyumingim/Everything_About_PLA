"""부품별 독립 생성기 — 조립은 사용자가 한다.

각 부품은 휠 생성기와 같은 3단 구조다:
    derive()  입력 몇 개 → 나머지 치수 자동 유도 + 근거 기록(basis)
    check()   구조 검사 — 통과/불합격과 이유
    build()   2.5D 메시 → 워터타이트 STL

공통 원칙
---------
· **2.5D** — 모든 부품은 2D 단면의 Z 압출이다. 서포트 0, 전 부품 flat 방향.
· **볼트축 ⊥ 층** — 구멍은 전부 Z 방향. 층에 평행한 볼트 구멍은 지압
  실측이 0건이라 만들지 않는다 (calc.py 볼트 절 참조).
· **지압형 조인트** — 마찰 전달은 불가능이 확정됐다(축력 상한 789 N).
  볼트 생크가 하중을 받는 배치로만 설계한다.
· 허용응력 10 MPa (data.CREEP["limit"]) + 동하중 배수는 calc.DYN_FACTOR.
"""
from __future__ import annotations

import math

import calc
import data
import mesh as M


# ═════════════════════════════════════════════════════════════════════════
# 부품 1 — 휠 허브 커플러
# ═════════════════════════════════════════════════════════════════════════
#
# 역할: 구동축의 토크를 휠 허브로 전달한다.
#
#   축 --(D컷 지압)--> 커플러 원판 --(볼트 n개, 전단)--> 휠 허브
#
# 형상: 원판. 중심에 D컷 구멍, 볼트원(bolt circle) 위에 관통 구멍 n개.
#       2.5D — 원판을 Z 로 압출. 축이 Z 방향.
#
# 하중 경로 2개를 다 검사한다:
#   ① D컷 평면의 지압 — 토크가 평면을 누른다
#   ② 볼트원의 볼트 전단/지압 — 토크가 볼트를 민다 (지압형)

def _note(basis, k, v, why, src):
    basis.append({"key": k, "value": v, "why": why, "src": src})

def _collect_warn(geom, *results):
    """생산자들이 낸 `warn` 을 부품의 `geometry_warn` 으로 **끌어올린다.**

    2026-08-16 이전에는 `hole_size`·`gear` 같은 함수가 경고를 만들어도
    호출부가 다른 키만 꺼내 써서 **어디에도 도달하지 않았다**(D-39).
    `hole_size` 는 `pass` 플래그조차 없어 경고가 **유일한 신호**였다."""
    for r in results:
        for w in (r or {}).get("warn", ()):
            if w not in geom:
                geom.append(w)
    return geom


# 하중방향 끝면거리 e/D 의 **하한**. `calc.LAYOUT_MIN` 이 ASTM D5961-13 §2.1 을
# 출처로 이미 선언한 값이라 **여기서 다시 적지 않고 읽어 온다.** 2026-08-15
# 이전에는 부품 6곳이 `3.0` 을 각자 박고 있었고, 규격을 바꿔도 부품이 따라오지
# 않는 상태였다 — D-26 의 구멍첨두 **전역 상한 논증이 바로 이 계약에 기대므로**
# 사본이 남아 있으면 그 논증이 성립하지 않는다. PDG G9 가 잡았다(D-28).
E_D_MIN = calc.LAYOUT_MIN["e1_D"]["min"]


def hub_coupler(shaft_d: float, torque: float,
                bolt: str = "M5", n_bolts: int = 4,
                dcut_depth: float = None,
                thickness: float = None,
                bolt_circle_d: float = None,
                od: float = None,
                layer_h: float = 0.2,
                dynamic: bool = True,
                hours: float = 3.0, aging_h: float = 5.0) -> dict:
    """휠 허브 커플러 치수 유도 + 구조 검사.

    shaft_d  : 축 지름 [mm]
    torque   : 전달 토크 [N·mm] — 휠 반경 × 구동력. 모르면 정지 마찰 토크 상한
               (휠하중 × μ × 휠반경)을 넣어라
    dcut_depth: D컷 깊이 [mm]. None → 축 지름의 15 % (관행. 모터 D컷 실측을 우선하라)
    """
    if shaft_d <= 0 or torque < 0:
        raise ValueError("축 지름은 양수, 토크는 0 이상이어야 한다")
    if bolt not in calc.BOLT:
        raise ValueError(f"모르는 볼트: {bolt}")
    if n_bolts < 2:
        raise ValueError("볼트는 2개 이상 — 1개면 볼트 자체가 회전축이 된다")

    b = calc.BOLT[bolt]
    D_hole = b["hole"]
    basis = []
    T = torque * (calc.DYN_FACTOR if dynamic else 1.0)

    # ── 치수 유도 ────────────────────────────────────────────────────────
    if dcut_depth is None:
        dcut_depth = round(shaft_d * 0.15, 1)
        _note(basis, "dcut_depth", dcut_depth, "축 지름의 15 %",
              "관행 — 모터 축 D컷 실측값이 있으면 그걸 써라")

    if bolt_circle_d is None:
        # 볼트원은 축과 볼트 구멍이 겹치지 않는 최소 + 여유.
        # e2/D ≥ 3 (배치 규칙)을 안쪽 가장자리(축 구멍)에도 적용한다.
        bolt_circle_d = round(2 * (shaft_d / 2 + E_D_MIN * D_hole), 0)
        _note(basis, "bolt_circle_d", bolt_circle_d,
              "축 반지름 + 3·구멍지름 의 2배",
              "배치 규칙 e/D ≥ 3 (ASTM D5961 §2.1) 을 안쪽에 적용")

    if od is None:
        # 바깥 가장자리도 e2/D ≥ 3
        od = round(bolt_circle_d + 2 * E_D_MIN * D_hole, 0)
        _note(basis, "od", od, "볼트원 + 2·(3·구멍지름)",
              "배치 규칙 e/D ≥ 3 — 바깥 가장자리")

    # D컷이 그 토크를 감당할 수 있는가 — 두께 상한(축 지름의 3배) 안에서.
    # 안 되면 정직하게 "강재 플랜지를 사라"고 낸다. 두께 60 mm 짜리 플라스틱
    # 덩어리를 내는 것은 답이 아니다.
    t_cap = max(10.0, shaft_d * 3.0)
    r_ = shaft_d / 2
    flat_h_ = r_ - dcut_depth
    w_flat_ = 2 * math.sqrt(max(0.0, r_ * r_ - flat_h_ * flat_h_))
    r_c_ = (r_ + flat_h_) / 2
    # σ = (T/r_c)/(w·t) ≤ 10  →  T_max = 10 · r_c · w · t
    T_dcut_cap = data.CREEP["limit"] * r_c_ * w_flat_ * t_cap
    dcut_feasible = T <= T_dcut_cap

    auto_t = thickness is None
    if auto_t:
        if dcut_feasible:
            thickness = _size_coupler_t(T, shaft_d, dcut_depth, bolt, n_bolts,
                                        bolt_circle_d, hours, aging_h, hi=t_cap)
            _note(basis, "thickness", thickness,
                  f"토크 {T:.0f} N·mm 에서 D컷 지압·볼트 지압 검사를 통과하는 최소 두께",
                  "calc — 허용 10 MPa (Dogan 2022)")
        else:
            # D컷 전달 불가 — 볼트원 지압만 만족하는 두께로 잡고 강재 플랜지 권고
            thickness = _size_coupler_t(T, shaft_d, dcut_depth, bolt, n_bolts,
                                        bolt_circle_d, hours, aging_h,
                                        hi=t_cap, bolts_only=True)
            _note(basis, "thickness", thickness,
                  f"볼트원 지압만 통과하는 최소 두께 — D컷 전달은 불가 판정",
                  "아래 mode 참조")

    chk = check_hub_coupler(shaft_d, dcut_depth, thickness, T, bolt,
                            n_bolts, bolt_circle_d, od, hours, aging_h)

    # 구성 모드 판정 — 이게 이 부품의 핵심 출력이다
    if dcut_feasible and chk["pass"]:
        mode = {"kind": "direct",
                "label": "PLA 직결 — D컷이 토크를 직접 받는다",
                "desc": f"D컷 지압 여유 안. 단 균일지압 가정이라 낙관적이다. "
                        f"첫 조립에서 D컷 자국을 확인하라"}
    else:
        T_static_cap = T_dcut_cap / calc.DYN_FACTOR
        mode = {"kind": "steel_flange",
                "label": "⚠️ 강재 플랜지 필수 — PLA D컷으로는 이 토크를 못 받는다",
                "desc": f"D컷 평면 {w_flat_:.1f} mm × 두께 {t_cap:.0f} mm(상한)로도 "
                        f"지압이 초과한다. PLA D컷 전달 상한은 정하중 "
                        f"{T_static_cap / 1000:.1f} N·m 뿐이다. "
                        f"**강재 플랜지 커플러(D보어)를 사서 축에 물리고, "
                        f"이 PLA 부품은 그 플랜지에 볼트로만 붙여라.** "
                        f"그러면 PLA 는 볼트 지압만 받고 그건 통과한다"}
        # 이 모드에선 D컷 실패가 곧 부품 실패가 아니다 — 판정을 볼트 기준으로
        chk["pass_as_flange_mount"] = all(
            t["pass"] for t in chk["tests"] if "볼트" in t["name"])

    # 형상 성립
    geom = []
    r_bc = bolt_circle_d / 2
    if r_bc - D_hole / 2 <= shaft_d / 2:
        geom.append(f"볼트 구멍이 축 구멍과 겹친다 — 볼트원을 "
                    f"{shaft_d + D_hole + 2:.0f} mm 이상으로")
    if od / 2 - r_bc <= D_hole / 2:
        geom.append("볼트 구멍이 바깥 가장자리를 뚫는다 — 외경을 키워라")
    pitch_c = math.pi * bolt_circle_d / n_bolts       # 볼트 간 원주 간격
    if pitch_c < 4.0 * D_hole:
        geom.append(f"볼트 원주간격 {pitch_c:.1f} mm < 4D = {4 * D_hole:.1f} mm "
                    f"(p/D ≥ 4, ⚠️비-PLA 대용 규칙) — 볼트 수를 줄이거나 볼트원을 키워라")

    hole = calc.hole_size(bolt, layer_h)
    return {
        "part": "hub_coupler",
        "input": {"shaft_d": shaft_d, "torque": torque, "bolt": bolt,
                  "n_bolts": n_bolts, "dynamic": dynamic,
                  "layer_h": layer_h, "hours": hours, "aging_h": aging_h},
        "dims": {"od": od, "thickness": thickness, "shaft_d": shaft_d,
                 "dcut_depth": dcut_depth, "dcut_flat": shaft_d - dcut_depth,
                 "bolt_circle_d": bolt_circle_d, "n_bolts": n_bolts,
                 "hole_model_d": hole["model"], "bolt_pitch_mm": pitch_c},
        "torque_eff": T,
        "check": chk,
        "mode": mode,
        "dcut_torque_cap_static_Nm": T_dcut_cap / calc.DYN_FACTOR / 1000,
        "geometry_warn": geom,
        "auto_thickness": auto_t,
        "basis": basis,
        "hole": hole,
        "nut": calc.nut_pocket(bolt),
        "torque_wrench": calc.torque_limit(bolt),
        "buy": ([f"강재 플랜지 커플러 — 보어 {shaft_d:g} mm D컷, "
                 f"볼트원 ≈ {bolt_circle_d:.0f} mm (로봇용 표준품)"]
                if mode["kind"] == "steel_flange" else []) +
               [f"{bolt} 볼트 ×{n_bolts} (길이 ≥ {thickness + calc.BOLT[bolt]['nut_m'] + 2:.0f} mm + 상대 부재)",
                f"{bolt} 너트 ×{n_bolts}", f"{bolt} 와셔 ×{2 * n_bolts} (양면)"],
        "print_note": "축이 Z 방향이 되게 눕혀 출력 — 볼트축 ⊥ 층, 오버행 0",
    }


def _size_coupler_t(T, shaft_d, dcut_depth, bolt, n_bolts, bc_d,
                    hours, aging_h, lo=2.0, hi=60.0,
                    bolts_only=False) -> float:
    """검사를 통과하는 최소 두께. 이분법.

    bolts_only=True 면 볼트원 지압만 본다 — D컷 전달이 불가 판정일 때
    (토크는 강재 플랜지가 받고 PLA 는 볼트로만 받는 구성).
    """
    def ok(t):
        c = check_hub_coupler(shaft_d, dcut_depth, t, T, bolt, n_bolts,
                              bc_d, hours, aging_h, sized=True)
        if bolts_only:
            # 여기도 **목표 안전율까지**. D-44 가 이 가지를 놓쳤고, 그래서
            # 강재 플랜지 모드 부품들만 SF 1.00 에 남아 있었다(D-45).
            bt = [x for x in c["tests"] if "볼트" in x["name"]]
            return all(x["pass"] for x in bt) and min(
                (x["sf"] for x in bt
                 if isinstance(x.get("sf"), (int, float))
                 and not x.get("higher_better")),
                default=float("inf")) >= calc.SIZING_SF_TARGET
        # 합격선이 아니라 **목표 안전율**까지 키운다(D-44).
        return c["pass"] and min(
            (t_["sf"] for t_ in c["tests"]
             if isinstance(t_.get("sf"), (int, float))
             and not t_.get("higher_better")),
            default=float("inf")) >= calc.SIZING_SF_TARGET
    if not ok(hi):
        return hi
    for _ in range(60):
        mid = (lo + hi) / 2
        if ok(mid):
            hi = mid
        else:
            lo = mid
        if hi - lo < 0.01:
            break
    return round(math.ceil(hi * 10) / 10, 1)


def check_hub_coupler(shaft_d: float, dcut_depth: float, thickness: float,
                      T: float, bolt: str, n_bolts: int, bc_d: float,
                      od: float = None, hours: float = 3.0,
                      aging_h: float = 5.0, sized: bool = False) -> dict:
    """커플러 구조 검사. T 는 이미 동하중 배수가 곱해진 유효 토크 [N·mm].

    ① D컷 지압
       토크가 D컷 평면을 누른다. 접촉 반경 ≈ 평면 중심 = (shaft_d − dcut_depth)/2.
       힘 F = T / r_c,  지압면적 = 평면 폭 w × 두께.
       평면 폭 w = 2·√(r² − (r − depth)²)  — 원과 현의 기하.
       ⚠️ 균일 지압 가정. 실제는 모서리에 몰린다 — 보수 방향이 아니다.
         이걸 상쇄하러 허용을 10 MPa 로 잡는다 (극한 지압 107 MPa 의 1/10).
    ② 볼트원 지압
       볼트 1개가 받는 접선력 = T / (r_bc · n).  지압응력 = F / (d_bolt · t).
       fastener() 의 지압(볼트 기준) 검사와 같은 식이다.
    """
    r = shaft_d / 2
    flat_h = r - dcut_depth                     # 중심에서 평면까지
    if not (-r < flat_h < r):
        raise ValueError(f"D컷 깊이 {dcut_depth} 가 축 지름과 안 맞는다")
    w_flat = 2 * math.sqrt(max(0.0, r * r - flat_h * flat_h))
    r_c = (r + flat_h) / 2                      # 지압 합력의 유효 반경(평면 중앙)

    sig_allow = data.CREEP["limit"]
    d_bolt = calc.BOLT[bolt]["d"]

    F_flat = T / r_c if r_c > 0 else float("inf")
    sig_dcut = F_flat / (w_flat * thickness) if w_flat * thickness > 0 else float("inf")

    r_bc = bc_d / 2
    F_bolt = T / (r_bc * n_bolts) if r_bc > 0 else float("inf")
    sig_bolt = F_bolt / (d_bolt * thickness) if thickness > 0 else float("inf")

    def item(key, value, lim, desc, higher=False):
        okv = value >= lim if higher else value <= lim
        sf = (value / lim) if higher else (lim / value if value else float("inf"))
        st = "ok" if okv else "bad"
        if st == "ok" and sf < calc.SIZING_SF_TARGET:
            st = "warn"
        return {"name": key, "value": value, "limit": lim, "unit": "MPa",
                "pass": okv, "state": st, "sf": sf, "desc": desc}

    tests = [
        item("D컷 지압", sig_dcut, sig_allow,
             f"F = T/r_c = {F_flat:.0f} N, 평면 {w_flat:.1f}×{thickness:.1f} mm. "
             f"균일 지압 가정 — 실제는 모서리 집중이라 낙관적이다. "
             f"그래서 허용을 극한(107 MPa)의 1/10 인 10 MPa 로 잡았다"),
        item("볼트원 지압", sig_bolt, sig_allow,
             f"볼트 1개 접선력 {F_bolt:.0f} N ÷ ({d_bolt:.0f}×{thickness:.1f}). "
             f"지압형 — 볼트 생크가 토크를 받는다. ASTM D5961 Eq4 형식"),
    ]

    out = {
        "pass": all(t["pass"] for t in tests),
        "tests": tests,
        "F_flat": F_flat, "F_bolt": F_bolt,
        "w_flat": w_flat, "r_contact": r_c,
        "sigma_dcut": sig_dcut, "sigma_bolt": sig_bolt,
        "caveat": "D컷 지압은 균일 분포 가정이다. 실제는 모서리에 몰린다. "
                  "토크 실측 없이 쓰지 말고, 첫 조립에서 D컷 자국을 확인하라",
    }
    if not sized:
        # 볼트 배치 규칙도 검사 (사이징 루프에서는 생략 — 두께와 무관)
        e_out = (od - bc_d) / 2 if od else None
        lay = calc.layout_check(bolt, calc.BOLT[bolt]["hole"],
                                e1=e_out if e_out else 99,
                                e2=(bc_d - shaft_d) / 2,
                                pitch=math.pi * bc_d / n_bolts,
                                width=(od - shaft_d) / 2 if od else 99)
        out["layout"] = lay
        out["pass"] = out["pass"] and lay["pass"]
    return out


def build_hub_coupler(spec: dict) -> dict:
    """커플러 메시. 원판 + D컷 축 구멍 + 볼트 구멍 n개. 전부 Z 관통."""
    d = spec["dims"]
    r_out = d["od"] / 2
    r_shaft = d["shaft_d"] / 2
    flat_h = r_shaft - d["dcut_depth"]
    t = d["thickness"]

    # D컷 구멍 다각형 — 원에서 평면 위쪽을 잘라낸다 (구멍이므로 시계방향으로)
    n_arc = max(24, int(math.ceil(math.pi * math.sqrt(r_shaft / 0.05))))
    n_arc += n_arc % 2
    # 평면은 y = flat_h. 호는 각도 asin(flat_h/r) 에서 시작해 한 바퀴
    a0 = math.asin(max(-1.0, min(1.0, flat_h / r_shaft)))
    a1 = math.pi - a0
    pts = []
    # 호: a1 → a0 (시계방향으로 아래쪽 큰 호를 돈다)
    span = 2 * math.pi - (a1 - a0)
    for i in range(n_arc + 1):
        a = a1 + span * i / n_arc
        pts.append((r_shaft * math.cos(a), r_shaft * math.sin(a)))
    hole_shaft = pts                            # 시계방향(위 평면에서 시작해 아래로)
    if M.signed_area(hole_shaft) > 0:
        hole_shaft = hole_shaft[::-1]

    holes = [hole_shaft]
    r_bc = d["bolt_circle_d"] / 2
    hole_r = d["hole_model_d"] / 2
    for i in range(int(d["n_bolts"])):
        a = 2 * math.pi * i / d["n_bolts"]
        holes.append(M.circle_poly(r_bc * math.cos(a), r_bc * math.sin(a),
                                   hole_r, ccw=False))

    m = M.Mesh()
    outer = M.circle_poly(0, 0, r_out)
    M.plate(m, outer, holes, 0, t)

    c = m.check()
    rho = data.RHO_PLA
    return {"mesh": m,
            "report": {"tri": len(m.f), "vert": len(m.v),
                       "volume_mm3": c["volume"], "mass_g": calc.mass_g(c["volume"], rho),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"]},
            "bbox": {"x": d["od"], "y": d["od"], "z": t}}


def hub_coupler_stl(spec: dict) -> bytes:
    built = build_hub_coupler(spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    d = spec["dims"]
    return built["mesh"].to_stl_binary(
        f"hub coupler shaft{d['shaft_d']:g} {spec['input']['bolt']}x{d['n_bolts']}")


# ═════════════════════════════════════════════════════════════════════════
# 부품 2 — 베어링 하우징 (필로우 블록)
# ═════════════════════════════════════════════════════════════════════════
#
# 역할: 표준 볼베어링을 물고, 반경 하중을 사용자 프레임의 볼트로 전달한다.
#
#   축 → 베어링 → PLA 시트(자리) → 마운트 볼트 → 프레임
#
# 형상: 2.5D 판 2장 겹침 (같은 외곽, 같은 볼트 구멍 — 볼트가 둘을 관통)
#   시트판  두께 = 베어링 폭 + 여유. 구멍 = 베어링 외경 + 끼움 여유
#   립판    두께 3 mm. 구멍 = 축 여유 구멍. 베어링이 축방향으로 빠지지 않게 막는다
#   반대쪽 축방향 고정은 **마운트 면(프레임)이 맡는다** — 조립 시 확인 사항.
#
# ⚠️ 압입(press-fit) 금지
#   PLA 는 크리프로 조임이 풀린다 — 볼트 이완과 같은 물리로, 24 h 에 절반
#   수준까지 빠진다(calc.preload_relaxation 참조). 억지끼움은 시간이 지나면
#   헐거워진 채 남는다. **클리어런스 끼움 + 립 기하 고정**이 옳다.

# 표준 딥그루브 볼베어링 (호칭: 내경 × 외경 × 폭)
BEARINGS = {
    "608":  {"id": 8.0,  "od": 22.0, "w": 7.0},
    "6000": {"id": 10.0, "od": 26.0, "w": 8.0},
    "6001": {"id": 12.0, "od": 28.0, "w": 8.0},
    "6002": {"id": 15.0, "od": 32.0, "w": 9.0},
    "6003": {"id": 17.0, "od": 35.0, "w": 10.0},
    "6004": {"id": 20.0, "od": 42.0, "w": 12.0},
    "6201": {"id": 12.0, "od": 32.0, "w": 10.0},
    "6202": {"id": 15.0, "od": 35.0, "w": 11.0},
    "6203": {"id": 17.0, "od": 40.0, "w": 12.0},
    "6204": {"id": 20.0, "od": 47.0, "w": 14.0},
}
BEARING_FIT = 0.15      # 시트 구멍 = 외경 + 이 값. ⚠️근거없음(클리어런스 끼움 관행)
                        # 여기에 hole_size 의 레이어 보정이 또 더해진다


def bearing_housing(bearing: str, load: float,
                    bolt: str = "M5", n_bolts: int = 2,
                    seat_wall: float = None,
                    lip_t: float = 3.0,
                    layer_h: float = 0.2,
                    dynamic: bool = True,
                    hours: float = 3.0, aging_h: float = 5.0) -> dict:
    """베어링 하우징 치수 유도 + 구조 검사.

    bearing : 베어링 호칭 ("608", "6001", ...)
    load    : 이 하우징이 받는 반경 하중 [N] — 휠이면 휠하중
    n_bolts : 마운트 볼트 수 (좌우 대칭 배치, 짝수)
    """
    if bearing not in BEARINGS:
        raise ValueError(f"모르는 베어링: {bearing}. 가능: {', '.join(sorted(BEARINGS))}")
    if load < 0:
        raise ValueError("하중은 0 이상이어야 한다")
    if bolt not in calc.BOLT:
        raise ValueError(f"모르는 볼트: {bolt}")
    if n_bolts < 2 or n_bolts % 2:
        raise ValueError("마운트 볼트는 짝수 2개 이상 (좌우 대칭)")

    brg = BEARINGS[bearing]
    b = calc.BOLT[bolt]
    D_hole = b["hole"]
    basis = []
    P = load * (calc.DYN_FACTOR if dynamic else 1.0)

    # 시트 구멍 — 클리어런스 + 레이어 보정
    hole_corr = calc.HOLE_A + calc.HOLE_B * layer_h
    seat_bore = brg["od"] + BEARING_FIT + hole_corr
    _note(basis, "seat_bore", round(seat_bore, 2),
          f"베어링 외경 {brg['od']:g} + 끼움 {BEARING_FIT} + 레이어 보정 {hole_corr:.2f}",
          "끼움 여유는 ⚠️근거없음(관행). 압입은 크리프로 풀리므로 금지. "
          "보정은 Zhu 2017 (⌀10 단일지름 외삽)")

    # 시트 두께 = 베어링 폭 + 0.4 (베어링이 립까지 완전히 앉게)
    seat_t = brg["w"] + 0.4
    _note(basis, "seat_t", seat_t, "베어링 폭 + 0.4", "베어링이 립까지 완전히 앉게")

    auto_wall = seat_wall is None
    if auto_wall:
        seat_wall = _size_housing_wall(P, brg, seat_bore, seat_t)
        _note(basis, "seat_wall", seat_wall,
              f"하중 {P:.0f} N 에서 시트 지압·순단면 검사를 통과하는 최소 살",
              "허용 10 MPa (Dogan 2022)")

    # 몸통 폭(하중 직각) = 구멍 + 양쪽 살
    body_w = seat_bore + 2 * seat_wall
    # 마운트 귀: 볼트 구멍이 몸통 양옆. e/D >= 3 을 사방에 적용
    ear = E_D_MIN * D_hole
    mount_span = body_w + 2 * ear               # 볼트 중심 간 거리
    total_w = mount_span + 2 * ear
    total_h = max(body_w, 6.0 * D_hole)         # 세로도 e/D 만족


    # 마운트 볼트 지압은 σ = F/(d·(seat_t+lip_t)) 다. `seat_t` 는 베어링 폭이
    # 정하므로 못 움직인다 — **립이 유일한 레버**다. 목표 안전율에 못 미치면
    # 립을 키운다(D-45). 초판은 립을 3.0 으로 고정해 SF 1.162 에 머물렀다.
    _c0 = check_bearing_housing(brg, seat_bore, seat_t, seat_wall, P,
                                bolt, n_bolts, mount_span, total_h, lip_t,
                                sized=True)
    _mb = next((t for t in _c0["tests"] if "마운트 볼트" in t["name"]), None)
    if _mb and _mb.get("sf") and _mb["sf"] < calc.SIZING_SF_TARGET:
        _need = (seat_t + lip_t) * calc.SIZING_SF_TARGET / _mb["sf"] - seat_t
        lip_t = math.ceil(max(lip_t, _need) * 10) / 10
    chk = check_bearing_housing(brg, seat_bore, seat_t, seat_wall, P,
                                bolt, n_bolts, mount_span, total_h, lip_t)

    geom = []
    if lip_t < 2 * 0.42:
        geom.append(f"립 두께 {lip_t} mm 가 벽 2겹(0.84 mm)보다 얇다 — 출력 불가")
    shaft_clear = brg["id"] + 4.0
    if shaft_clear >= seat_bore:
        geom.append("축 여유 구멍이 시트 구멍보다 크다 — 베어링 규격 확인")

    hole = calc.hole_size(bolt, layer_h)
    return {
        "part": "bearing_housing",
        "input": {"bearing": bearing, "load": load, "bolt": bolt,
                  "n_bolts": n_bolts, "dynamic": dynamic, "layer_h": layer_h},
        "bearing": {**brg, "name": bearing},
        "dims": {"seat_bore": seat_bore, "seat_t": seat_t, "seat_wall": seat_wall,
                 "lip_t": lip_t, "lip_bore": shaft_clear,
                 "body_w": body_w, "total_w": total_w, "total_h": total_h,
                 "mount_span": mount_span, "n_bolts": n_bolts,
                 "hole_model_d": hole["model"],
                 "thickness_total": seat_t + lip_t},
        "load_eff": P,
        "check": chk,
        "geometry_warn": geom,
        "auto_wall": auto_wall,
        "basis": basis,
        "hole": hole,
        "nut": calc.nut_pocket(bolt),
        "buy": [f"베어링 {bearing} ({brg['id']:g}x{brg['od']:g}x{brg['w']:g}) x1",
                f"{bolt} 볼트 x{n_bolts} (길이 >= {seat_t + lip_t + b['nut_m'] + 2:.0f} mm + 프레임 두께)",
                f"{bolt} 너트 x{n_bolts}", f"{bolt} 와셔 x{2 * n_bolts}"],
        "print_note": "립판이 베드에 닿게 출력 — 시트 구멍이 위로 열려 브리지가 없다. "
                      "볼트축 ⊥ 층, 오버행 0",
        "assembly_note": "베어링은 시트에 손으로 밀어 넣는다(클리어런스). "
                         "축방향 고정: 한쪽은 립, 반대쪽은 마운트 면이 막는다 — "
                         "프레임에 붙일 때 베어링 외륜이 면에 닿는지 확인하라",
    }


def _size_housing_wall(P, brg, seat_bore, seat_t, lo=1.5, hi=40.0) -> float:
    """시트 지압·순단면을 통과하는 최소 살 두께. 이분법."""
    def ok(w):
        c = check_bearing_housing(brg, seat_bore, seat_t, w, P,
                                  "M5", 2, 0, 0, 3.0, sized=True)
        # 합격선이 아니라 **목표 안전율**까지(D-44).
        sz = [t for t in c["tests"] if t.get("sizing")]
        return all(t["pass"] for t in sz) and min(
            (t["sf"] for t in sz
             if isinstance(t.get("sf"), (int, float))
             and not t.get("higher_better")),
            default=float("inf")) >= calc.SIZING_SF_TARGET
    if not ok(hi):
        return hi
    for _ in range(60):
        mid = (lo + hi) / 2
        if ok(mid):
            hi = mid
        else:
            lo = mid
        if hi - lo < 0.01:
            break
    return round(math.ceil(hi * 10) / 10, 1)


def check_bearing_housing(brg, seat_bore, seat_t, seat_wall, P,
                          bolt, n_bolts, mount_span, total_h, lip_t,
                          sized=False) -> dict:
    """하우징 구조 검사. P 는 동하중 배수가 곱해진 유효 하중.

    ① 시트 지압 — 베어링 외륜이 시트를 누른다.
       투영 면적 = 외경 × 시트두께 (원통 접촉의 표준 투영).
    ② 순단면 — 구멍 옆 살이 하중을 받는다. σ = P/(2·살·t) (양쪽)
    ③ 마운트 볼트 지압 — 볼트 1개 = P/n. σ = F/(d·총두께)
    """
    sig_allow = data.CREEP["limit"]
    d_bolt = calc.BOLT[bolt]["d"]
    t_total = seat_t + lip_t

    sig_seat = P / (brg["od"] * seat_t) if seat_t else float("inf")
    sig_net = P / (2 * seat_wall * seat_t) if seat_wall * seat_t else float("inf")
    F_bolt = P / n_bolts if n_bolts else float("inf")
    sig_bolt = F_bolt / (d_bolt * t_total) if t_total else float("inf")

    def item(key, value, lim, desc, sizing=False):
        okv = value <= lim
        sf = lim / value if value else float("inf")
        st = "ok" if okv else "bad"
        if st == "ok" and sf < calc.SIZING_SF_TARGET:
            st = "warn"
        return {"name": key, "value": value, "limit": lim, "unit": "MPa",
                "pass": okv, "state": st, "sf": sf, "desc": desc, "sizing": sizing}

    tests = [
        item("시트 지압", sig_seat, sig_allow,
             f"P {P:.0f} N ÷ (외경 {brg['od']:g} × 시트 {seat_t:.1f}). "
             f"원통 접촉 투영면적 — 균일 가정이라 낙관적. "
             f"허용을 극한의 1/10 로 잡아 상쇄한다", sizing=True),
        item("순단면 (구멍 옆 살)", sig_net, sig_allow,
             f"P ÷ (2 × 살 {seat_wall:.1f} × 시트 {seat_t:.1f}) — 양쪽 살이 나눠 받는다",
             sizing=True),
        item("마운트 볼트 지압", sig_bolt, sig_allow,
             f"볼트 1개 {F_bolt:.0f} N ÷ ({d_bolt:g} × 총두께 {t_total:.1f}). "
             f"지압형 — 생크가 하중 전달"),
    ]
    return {"pass": all(t["pass"] for t in tests), "tests": tests,
            "sigma_seat": sig_seat, "sigma_net": sig_net, "sigma_bolt": sig_bolt,
            "F_bolt": F_bolt,
            "caveat": "시트 지압은 투영면적 균일 가정이다. 압입 금지 — "
                      "클리어런스 + 립 기하 고정. 축방향 반대쪽은 마운트 면이 막아야 한다"}


def build_bearing_housing(spec: dict) -> dict:
    """하우징 메시 — 같은 외곽의 판 2장 (시트판 + 립판) concat."""
    d = spec["dims"]
    w2, h2 = d["total_w"] / 2, d["total_h"] / 2
    span2 = d["mount_span"] / 2
    hole_r = d["hole_model_d"] / 2

    outer = [(-w2, -h2), (w2, -h2), (w2, h2), (-w2, h2)]

    def mount_holes():
        out = []
        n_side = int(d["n_bolts"]) // 2
        for side in (-1, 1):
            for i in range(n_side):
                y = 0.0 if n_side == 1 else (-h2 / 2 + h2 * i / max(1, n_side - 1))
                out.append(M.circle_poly(side * span2, y, hole_r, ccw=False))
        return out

    # **진짜 합집합** — 옛 코드는 같은 외곽의 판 2장을 concat 해 접촉면이
    # 양쪽에 다 남았다(에지 234개가 4배수, 전부 z=lip_t 평면). 각 판이 자체로는
    # 닫혀 있어 watertight_self 는 통과했고, 독립 게이트는 bool(dict) 결함으로
    # 죽어 있어 아무도 못 봤다(D-47). 이제:
    #   립 층: 아래 뚜껑 + 벽만 (위 뚜껑 억제)
    #   시트 층: 위 뚜껑 + 벽만 (아래 뚜껑 억제)
    #   접촉면에서 노출되는 것은 선반 고리(립보어→시트보어)뿐 — face() 로 낸다
    # 세 호출이 **같은 슬랩 경계**(extra_xs)를 쓰지 않으면 접촉 링이 서로 다른
    # x 에서 잘려 T-접합이 난다 — plate() 독스트링의 전쟁사 그대로다.
    seat_hole = M.circle_poly(0, 0, d["seat_bore"] / 2, ccw=False)
    lip_hole = M.circle_poly(0, 0, d["lip_bore"] / 2, ccw=False)
    shared_xs = tuple(pt[0] for poly in ([outer, seat_hole, lip_hole]
                                         + mount_holes()) for pt in poly)

    whole = M.Mesh()
    M.plate(whole, outer, mount_holes() + [lip_hole],       # 립 층 (바닥)
            0, d["lip_t"], cap_top=False, extra_xs=shared_xs)
    M.plate(whole, outer, mount_holes() + [seat_hole],      # 시트 층 (위)
            d["lip_t"], d["lip_t"] + d["seat_t"],
            cap_bottom=False, extra_xs=shared_xs)
    M.face(whole, M.circle_poly(0, 0, d["seat_bore"] / 2), [lip_hole],
           d["lip_t"], up=True, extra_xs=shared_xs)         # 선반 고리

    c = whole.check()
    rho = data.RHO_PLA
    rep = {"tri": len(whole.f), "vert": len(whole.v),
           "volume_mm3": c["volume"], "mass_g": calc.mass_g(c["volume"], rho),
           "watertight": c["watertight"], "problems": c["problems"],
           "genus": c["genus"]}
    return {"mesh": whole, "report": rep,
            "bbox": {"x": d["total_w"], "y": d["total_h"],
                     "z": d["seat_t"] + d["lip_t"]}}


def bearing_housing_stl(spec: dict) -> bytes:
    built = build_bearing_housing(spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    return built["mesh"].to_stl_binary(
        f"bearing housing {spec['bearing']['name']} "
        f"{spec['input']['bolt']}x{spec['dims']['n_bolts']}")


# ═════════════════════════════════════════════════════════════════════════
# 부품 3 — 모터 마운트
# ═════════════════════════════════════════════════════════════════════════
#
# 역할: 모터를 프레임에 고정하고, 두 하중을 받는다.
#   ① 토크 반력 — 모터가 도는 반대 방향으로 마운트를 비튼다
#   ② 체인/벨트 장력 — 마운트를 스프로킷 쪽으로 당긴다
#
# 형상: 평판 1장 (2.5D).
#   중앙: 파일럿 보스 구멍(모터 목이 앉는 자리) + 모터 볼트 구멍 n개
#   양옆 귀: **장공(슬롯)** — 체인 장력 조절용. 슬롯 방향 = 장력 방향
#
# 모터 축이 Z(층에 수직) 방향. 볼트도 전부 Z — 지압 실측이 있는 배치.

# NEMA 표준 마운트 패턴 (정사각 볼트 배치, 대변 s / 파일럿 ⌀ / 볼트)
NEMA = {
    "NEMA17": {"square": 31.0, "pilot": 22.0, "bolt": "M3", "n": 4},
    "NEMA23": {"square": 47.14, "pilot": 38.1, "bolt": "M5", "n": 4},
    "NEMA34": {"square": 69.6, "pilot": 73.0, "bolt": "M6", "n": 4},
}


def motor_mount(motor: str = None,
                pattern_square: float = None, pilot_d: float = None,
                motor_bolt: str = "M3", n_motor_bolts: int = 4,
                torque: float = None,
                chain_tension: float = 0.0,
                frame_bolt: str = "M5", slot_travel: float = 10.0,
                thickness: float = None,
                layer_h: float = 0.2,
                dynamic: bool = True) -> dict:
    """모터 마운트 치수 유도 + 구조 검사.

    motor         : "NEMA17"/"NEMA23"/"NEMA34" — 주면 패턴 자동.
                    다른 모터면 pattern_square·pilot_d 를 직접 넣어라
    torque        : 모터 정격(또는 스톨) 토크 [N·mm] — 반력이 마운트에 걸린다
    chain_tension : 체인/벨트 장력 [N] = 2·T_모터 / d_스프로킷.
                    0 이면 다이렉트 드라이브로 본다
    slot_travel   : 장력 조절 슬롯의 이동량 [mm]
    """
    # 토크 기본값 = **트랙션 캡**(마찰이 허용하는 최대 구동토크). 2026-08-15 이전에는
    # 1000 N·mm 가 주석 없이 박혀 있었고 그것은 캡의 1/11.8 이었다 — D-2026-0815-17.
    if torque is None:
        torque = calc.traction_torque_cap()["T_motor"]

    if motor is not None:
        if motor not in NEMA:
            raise ValueError(f"모르는 모터: {motor}. 가능: {', '.join(NEMA)} "
                             f"또는 pattern_square 직접 입력")
        nm = NEMA[motor]
        pattern_square = nm["square"]
        pilot_d = nm["pilot"]
        motor_bolt = nm["bolt"]
        n_motor_bolts = nm["n"]
    if pattern_square is None or pilot_d is None:
        raise ValueError("motor 를 주거나 pattern_square·pilot_d 를 직접 넣어라")
    if motor_bolt not in calc.BOLT or frame_bolt not in calc.BOLT:
        raise ValueError("모르는 볼트 규격")
    if torque < 0 or chain_tension < 0:
        raise ValueError("토크·장력은 0 이상")

    mb = calc.BOLT[motor_bolt]
    fb = calc.BOLT[frame_bolt]
    basis = []
    dyn = calc.DYN_FACTOR if dynamic else 1.0
    T = torque * dyn
    F_chain = chain_tension * dyn

    # 모터 볼트가 토크 반력을 받는다 — 패턴 대각 반경에서 접선력으로
    r_pat = pattern_square / 2 * math.sqrt(2.0)      # 정사각 대각선의 반
    F_mbolt = T / (r_pat * n_motor_bolts) if r_pat else float("inf")

    auto_t = thickness is None
    if auto_t:
        # 지압 σ = F/(d·t) ≤ 10  →  t ≥ F/(10·d). 모터볼트·프레임볼트 중 큰 쪽
        # 목표 안전율까지 — 지압은 t 에 반비례한다(D-45).
        t_motor = (F_mbolt / (data.CREEP["limit"] * mb["d"])
                   * calc.SIZING_SF_TARGET)
        F_fbolt = F_chain / 2 if F_chain else 0.0     # 프레임 볼트 2개 가정
        t_frame = (F_fbolt / (data.CREEP["limit"] * fb["d"])
                   * calc.SIZING_SF_TARGET) if F_fbolt else 0.0
        thickness = max(4.0, math.ceil(max(t_motor, t_frame) * 10) / 10)
        _note(basis, "thickness", thickness,
              f"모터볼트 지압 필요 {t_motor:.1f} / 프레임볼트 {t_frame:.1f} mm 중 "
              f"큰 쪽, 최소 4 mm",
              "σ = F/(d·t) ≤ 10 MPa. 최소 4 mm 는 ⚠️관행")

    # 판 크기 — 패턴 + e/D 여유, 귀에 슬롯
    Dm = mb["hole"]
    Df = fb["hole"]
    core_w = pattern_square + 2 * E_D_MIN * Dm        # 모터 영역
    ear_w = slot_travel + 6.0 * Df                    # 슬롯 길이 + 양끝 e/D
    total_w = core_w + 2 * ear_w
    total_h = max(pattern_square + 2 * E_D_MIN * Dm, pilot_d + 2 * 4.0)
    slot_cx = core_w / 2 + ear_w / 2                  # 슬롯 중심 x (±)

    _note(basis, "total", f"{total_w:.0f}×{total_h:.0f}×{thickness:g}",
          "패턴 + e/D≥3 여유 + 슬롯 귀", "배치 규칙 (ASTM D5961 §2.1)")

    chk = check_motor_mount(pattern_square, pilot_d, motor_bolt, n_motor_bolts,
                            T, F_chain, frame_bolt, thickness, total_h)

    geom = []
    if pilot_d >= pattern_square:
        geom.append("파일럿이 볼트 패턴보다 크다 — 볼트 구멍이 파일럿에 먹힌다. "
                    "pattern_square 확인")

    hole_m = calc.hole_size(motor_bolt, layer_h)
    hole_f = calc.hole_size(frame_bolt, layer_h)
    _collect_warn(geom, hole_m, hole_f)
    return {
        "part": "motor_mount",
        "input": {"motor": motor, "pattern_square": pattern_square,
                  "pilot_d": pilot_d, "torque": torque,
                  "chain_tension": chain_tension, "dynamic": dynamic,
                  "motor_bolt": motor_bolt, "frame_bolt": frame_bolt},
        "dims": {"total_w": total_w, "total_h": total_h, "thickness": thickness,
                 "pattern_square": pattern_square, "pattern_r": r_pat,
                 "pilot_hole_d": pilot_d + 0.3 + calc.HOLE_A + calc.HOLE_B * layer_h,
                 "slot_cx": slot_cx, "slot_len": slot_travel + hole_f["model"],
                 "slot_w": hole_f["model"],
                 "n_motor_bolts": n_motor_bolts,
                 "motor_hole_d": hole_m["model"]},
        "loads": {"torque_eff": T, "F_motor_bolt": F_mbolt,
                  "chain_eff": F_chain},
        "check": chk,
        "geometry_warn": geom,
        "auto_thickness": auto_t,
        "basis": basis,
        "buy": [f"{motor_bolt} 볼트 ×{n_motor_bolts} (모터 체결)",
                f"{frame_bolt} 볼트 ×2 + 너트 ×2 + 와셔 ×4 (프레임, 슬롯)"],
        "print_note": "판을 그대로 눕혀 출력. 모터축 ⊥ 층, 오버행 0. "
                      "슬롯 방향 = 체인 장력 방향으로 조립하라",
    }


def check_motor_mount(pattern_square, pilot_d, motor_bolt, n_motor_bolts,
                      T, F_chain, frame_bolt, thickness, total_h) -> dict:
    """마운트 구조 검사.

    ① 모터 볼트 지압 — 토크 반력의 접선력
    ② 프레임 슬롯 지압 — 체인 장력 (슬롯은 선접촉이라 원형 구멍보다 불리:
       같은 식을 쓰되 이 사실을 명시한다 ⚠️)
    ③ 파일럿 순단면 — 파일럿 구멍 옆 살이 체인 장력을 받는다
    """
    sig_allow = data.CREEP["limit"]
    mb_d = calc.BOLT[motor_bolt]["d"]
    fb_d = calc.BOLT[frame_bolt]["d"]

    r_pat = pattern_square / 2 * math.sqrt(2.0)
    F_mbolt = T / (r_pat * n_motor_bolts) if r_pat else float("inf")
    sig_motor = F_mbolt / (mb_d * thickness) if thickness else float("inf")

    F_fbolt = F_chain / 2                      # 프레임 볼트 2개
    sig_frame = F_fbolt / (fb_d * thickness) if thickness else 0.0

    net = total_h - pilot_d
    sig_net = F_chain / (net * thickness) if net > 0 and thickness else 0.0

    def item(key, value, lim, desc):
        okv = value <= lim
        sf = lim / value if value else float("inf")
        st = "ok" if okv else "bad"
        if st == "ok" and sf < calc.SIZING_SF_TARGET:
            st = "warn"
        return {"name": key, "value": value, "limit": lim, "unit": "MPa",
                "pass": okv, "state": st, "sf": sf, "desc": desc}

    tests = [
        item("모터볼트 지압 (토크 반력)", sig_motor, sig_allow,
             f"접선력 {F_mbolt:.0f} N = T/(r_패턴 {r_pat:.1f} × {n_motor_bolts}개), "
             f"÷ ({mb_d:g} × {thickness:g})"),
        item("프레임볼트 지압 (체인 장력)", sig_frame, sig_allow,
             f"볼트 1개 {F_fbolt:.0f} N ÷ ({fb_d:g} × {thickness:g}). "
             f"⚠️ 슬롯은 원형 구멍보다 접촉이 나쁘다 — 같은 식을 썼지만 "
             f"낙관적일 수 있다. 와셔 필수"),
        item("파일럿 순단면 (체인 장력)", sig_net, sig_allow,
             f"장력 {F_chain:.0f} N ÷ (순폭 {net:.1f} × {thickness:g})"),
    ]
    return {"pass": all(t["pass"] for t in tests), "tests": tests,
            "F_motor_bolt": F_mbolt, "F_frame_bolt": F_fbolt,
            "caveat": "토크 반력을 볼트 접선력 균등 분배로 봤다. "
                      "슬롯 지압은 원형 구멍 식의 전용이라 낙관적일 수 있다"}


def build_motor_mount(spec: dict) -> dict:
    d = spec["dims"]
    w2, h2 = d["total_w"] / 2, d["total_h"] / 2
    outer = [(-w2, -h2), (w2, -h2), (w2, h2), (-w2, h2)]

    holes = [M.circle_poly(0, 0, d["pilot_hole_d"] / 2, ccw=False)]
    half = d["pattern_square"] / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            holes.append(M.circle_poly(sx * half, sy * half,
                                       d["motor_hole_d"] / 2, ccw=False))
    for side in (-1, 1):
        holes.append(M.slot_poly(side * d["slot_cx"], 0.0,
                                 d["slot_len"], d["slot_w"], ccw=False))

    m = M.Mesh()
    M.plate(m, outer, holes, 0, d["thickness"])
    c = m.check()
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"]},
            "bbox": {"x": d["total_w"], "y": d["total_h"], "z": d["thickness"]}}


def motor_mount_stl(spec: dict) -> bytes:
    built = build_motor_mount(spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    tag = spec["input"]["motor"] or f"sq{spec['dims']['pattern_square']:g}"
    return built["mesh"].to_stl_binary(f"motor mount {tag}")


# ═════════════════════════════════════════════════════════════════════════
# 부품 4 — 인벌류트 평기어
# ═════════════════════════════════════════════════════════════════════════
#
# ⚠️ 체인 스프로킷은 만들지 않는다 — 이빨 프로파일이 ASA 규격품이고
#    PLA 는 마모가 빠르다. 스프로킷·체인은 구매하라.
#    기어는 Lewis 굽힘 검사(calc.gear, Shigley Table 14-2)가 있으므로
#    감속·조향 등 저속 용도로 생성한다. 마모 수명은 검사하지 못한다.
#
# 프로파일: 표준 인벌류트, 압력각 20°, 어덴덤 m / 디덴덤 1.25 m.
#   인벌류트:  P(t) = r_b · (cos t + t·sin t,  sin t − t·cos t)
#   반각:      ψ(r) = s_p/(2 r_p) + inv(α) − inv(α_r),  inv(x) = tan x − x
#              cos(α_r) = r_b / r
# 언더컷(z < 17)은 프로파일을 보정하지 않는다 — 경고만 낸다.

PRESSURE_ANGLE = 20.0       # 도. 표준


def _inv(a):
    return math.tan(a) - a


def involute_gear_poly(module: float, z: int, points_per_flank: int = 12
                       ) -> list:
    """기어 바깥 윤곽 다각형 (반시계).

    이빨 하나 = 오른쪽 플랭크(뿌리→끝) + 이끝 호 + 왼쪽 플랭크(끝→뿌리)
              + 이뿌리 호. 이것을 z 번 회전 복제한다.
    """
    if z < 4:
        raise ValueError("잇수는 4 이상")
    if module <= 0:
        raise ValueError("모듈은 양수")
    a = math.radians(PRESSURE_ANGLE)
    r_p = module * z / 2.0
    r_b = r_p * math.cos(a)
    r_add = r_p + module
    r_ded = max(r_p - 1.25 * module, 0.2 * module)

    # 피치원에서 이빨 반각 (백래시 0 의 이론값)
    half_p = math.pi * module / (2 * 2 * r_p) * 2      # = π·m/(2·2r_p)·2
    psi_p = (math.pi * module / 2) / (2 * r_p)          # s/(2 r_p), s = πm/2

    def psi(r):
        """반지름 r 에서의 이빨 중심선 기준 반각."""
        if r <= r_b:
            return psi_p + _inv(a)                      # 베이스 아래는 방사선
        ar = math.acos(r_b / r)
        return psi_p + _inv(a) - _inv(ar)

    r_lo = max(r_ded, r_b)
    flank = []                                          # (r, ψ) 뿌리→끝
    if r_ded < r_b:
        flank.append((r_ded, psi(r_b)))                 # 방사선 구간
    for i in range(points_per_flank + 1):
        r = r_lo + (r_add - r_lo) * i / points_per_flank
        flank.append((r, psi(r)))

    psi_tip = psi(r_add)
    pitch_ang = 2 * math.pi / z

    poly = []
    for k in range(z):
        c = k * pitch_ang                               # 이빨 중심각
        # 오른쪽 플랭크: 뿌리 → 끝 (각도 c − ψ)
        for r, p_ in flank:
            poly.append((r * math.cos(c - p_), r * math.sin(c - p_)))
        # 이끝 호: c − ψ_tip → c + ψ_tip
        n_tip = 4
        for i in range(1, n_tip):
            ang = c - psi_tip + 2 * psi_tip * i / n_tip
            poly.append((r_add * math.cos(ang), r_add * math.sin(ang)))
        # 왼쪽 플랭크: 끝 → 뿌리 (각도 c + ψ)
        for r, p_ in reversed(flank):
            poly.append((r * math.cos(c + p_), r * math.sin(c + p_)))
        # 이뿌리 호: c + ψ_root → (c + pitch) − ψ_root
        psi_root = flank[0][1]
        a0 = c + psi_root
        a1 = c + pitch_ang - psi_root
        n_root = 4
        for i in range(1, n_root):
            ang = a0 + (a1 - a0) * i / n_root
            poly.append((r_ded * math.cos(ang), r_ded * math.sin(ang)))
    return poly


def spur_gear(module: float, z: int, face_w: float = None,
              torque: float = None,
              bore_d: float = 8.0, dcut_depth: float = None,
              layer_h: float = 0.2, dynamic: bool = True) -> dict:
    """평기어 치수 유도 + Lewis 굽힘 검사.

    module : 모듈 [mm] — 물리는 기어와 반드시 같아야 한다
    z      : 잇수
    torque : 전달 토크 [N·mm]
    face_w : 치폭 [mm]. None → Lewis 검사를 통과하는 최소값
    bore_d : 축 구멍 [mm]. dcut_depth 주면 D컷
    """
    # 토크 기본값 = **트랙션 캡**(구동계 부재가 받을 수 있는 물리적 상한). D-17.
    if torque is None:
        torque = calc.traction_torque_cap()["T_motor"]

    if z < 4:
        raise ValueError("잇수는 4 이상")
    T = torque * (calc.DYN_FACTOR if dynamic else 1.0)
    basis = []

    d_pitch = module * z
    Wt = 2 * T / d_pitch                    # 접선력 = T / (d/2)

    # 언더컷 등 calc.gear 경고 수집 — 명시 치폭 경로에서도 최종 g 에서
    # 끌어올린다(초판은 자동 경로에서만 채워 명시 경로가 UnboundLocal 이었다
    # — 그 경로가 한 번도 실행된 적 없던 잠복 버그, 배치 65 에서 발견).
    _gear_warn = []
    auto_w = face_w is None
    if auto_w:
        # Lewis: σ = Wt/(b·m·Y) ≤ 10  →  b ≥ Wt/(10·m·Y)
        g0 = calc.gear(T, z, module, 1.0, "spur", 45.0)
        _gear_warn = list(g0.get("warn", ()))
        Y = g0["Y"]
        # **목표 안전율까지** — 합격선(10 MPa)에 딱 붙이지 않는다(D-44/D-45).
        # σ = Wt/(b·m·Y) 라 b 에 반비례하므로 목표 배수를 그대로 곱한다.
        face_w = max(4.0, math.ceil(
            Wt / (data.CREEP["limit"] * module * Y)
            * calc.SIZING_SF_TARGET * 10) / 10)
        _note(basis, "face_w", face_w,
              f"Lewis σ = Wt/(b·m·Y) ≤ 10 MPa 를 만족하는 최소 치폭",
              "Shigley Table 14-2 · 허용 Dogan 2022")

    g = calc.gear(T, z, module, face_w, "spur", 45.0)
    for _w in g.get("warn", ()):
        if _w not in _gear_warn:
            _gear_warn.append(_w)

    warn = []
    if z < 17:
        warn.append(f"잇수 {z} < 17 — 표준 인벌류트에 언더컷이 생긴다. "
                    f"프로파일 보정을 안 했으므로 뿌리가 약하다. 잇수를 늘려라")
    warn.append("PLA 기어의 마모 수명은 검사하지 못한다 — 실사용 데이터 없음. "
                "고속·연속 구동은 금속 기어를 사라")
    # `calc.gear` 의 언더컷 경고를 **끌어올린다.** 사이징에 쓰는 g0 에서
    # Y 만 꺼내 쓰고 버리고 있었다(D-39). 이 경고는 다른 신호가 없다.
    for _w in _gear_warn:
        if _w not in warn:
            warn.append(_w)

    hole_corr = calc.HOLE_A + calc.HOLE_B * layer_h
    return {
        "part": "spur_gear",
        "input": {"module": module, "z": z, "torque": torque,
                  "bore_d": bore_d, "dcut_depth": dcut_depth,
                  "dynamic": dynamic},
        "dims": {"d_pitch": d_pitch, "d_tip": module * (z + 2),
                 "d_root": module * (z - 2.5), "face_w": face_w,
                 "bore_hole_d": bore_d + hole_corr,
                 "dcut_depth": dcut_depth},
        "loads": {"torque_eff": T, "Wt": Wt},
        "check": {"pass": g["sigma"] <= data.CREEP["limit"],
                  "tests": [{"name": "Lewis 이뿌리 굽힘", "value": g["sigma"],
                             "limit": data.CREEP["limit"], "unit": "MPa",
                             "pass": g["sigma"] <= data.CREEP["limit"],
                             "sf": data.CREEP["limit"] / g["sigma"] if g["sigma"] else float("inf"),
                             "desc": f"σ = Wt/(b·m·Y) = {Wt:.0f}/({face_w:g}·{module:g}·"
                                     f"{g['Y']:.3f}). Shigley Table 14-2"}],
                  "gear": g},
        "geometry_warn": warn,
        "auto_face": auto_w,
        "basis": basis,
        "buy": ["상대 기어(동일 모듈)는 금속품 구매를 권장 — PLA-PLA 는 마모 가속"],
        "print_note": "그대로 눕혀 출력. 이빨이 XY 평면(최강 방향). 오버행 0",
    }


def build_spur_gear(spec: dict) -> dict:
    d = spec["dims"]
    inp = spec["input"]
    outer = involute_gear_poly(inp["module"], inp["z"])

    r_bore = d["bore_hole_d"] / 2
    if inp["dcut_depth"]:
        # D컷 구멍 — hub_coupler 와 같은 방식
        r_sh = r_bore
        flat_h = r_sh - inp["dcut_depth"]
        n_arc = 40
        a0 = math.asin(max(-1.0, min(1.0, flat_h / r_sh)))
        a1 = math.pi - a0
        span = 2 * math.pi - (a1 - a0)
        hole = [(r_sh * math.cos(a1 + span * i / n_arc),
                 r_sh * math.sin(a1 + span * i / n_arc)) for i in range(n_arc + 1)]
        if M.signed_area(hole) > 0:
            hole = hole[::-1]
    else:
        hole = M.circle_poly(0, 0, r_bore, ccw=False)

    m = M.Mesh()
    M.plate(m, outer, [hole], 0, d["face_w"])
    c = m.check()
    # bbox 는 팁지름이 아니라 **다각형 실좌표**로 선언한다 — 홀수 잇수는
    # 이빨이 대척점에 없어 실측 폭 < d_tip 이다(z17 피니언에서 실제로 걸렸다).
    # +WELD: 정점 병합 격자(1e-3)가 좌표를 반올림해 실측이 선언을 반 격자
    # 넘을 수 있다 — 격자 하나만큼 선언을 올려 둔다(외피 판정은 보수 유지).
    xs = [p[0] for p in outer]
    ys = [p[1] for p in outer]
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"]},
            "bbox": {"x": max(xs) - min(xs) + M.WELD,
                     "y": max(ys) - min(ys) + M.WELD, "z": d["face_w"]}}


def spur_gear_stl(spec: dict) -> bytes:
    built = build_spur_gear(spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    return built["mesh"].to_stl_binary(
        f"spur gear m{spec['input']['module']:g} z{spec['input']['z']}")


# ═════════════════════════════════════════════════════════════════════════
# 부품 4b — PLA 기어박스 (2단 고정 감속기, 2026-08-18 사용자 확정)
# ═════════════════════════════════════════════════════════════════════════
#
# 무엇인가: 변속기가 아니라 **고정 감속기**다. DC 250W급(고RPM)을 구동축
# 속도로 내리는 2단 평기어열 + 측판 케이스. 카트 관례는 체인 1단이지만
# 사용자가 PLA 기어박스를 확정했다(2026-08-18, 단수는 위임 → 2단).
#
# 왜 2단인가: 표준 인벌류트 피니언은 언더컷 때문에 z ≥ 17 이 하한(자체
# 검사 존재)이라, 1단으로 ~10:1 을 만들려면 대기어가 베드(256)를 넘는다.
# z17:z56 × 2단 = (56/17)² = **10.85:1**.
#
# 토크 기준(D-17 논리 그대로): 어떤 단도 **트랙션 캡**(바퀴가 미끄러지기
# 전 상한)을 역산한 값보다 큰 토크를 받을 수 없다 — 모터 스톨이 더 세도
# 바퀴가 먼저 미끄러진다. 단별 설계 토크 = 캡 / (그 단 하류 감속비).
#
# 아키텍처 — 검증된 계면만 재사용한다:
#   · 중간 기어유닛 = s1 대기어(z56 m3) + s2 피니언(z17 m4)을 **한 부품
#     2단 압출**(다층 합집합, D-47)로 — 결합 볼트 자체가 없다. 회전은
#     **전륜 휠과 동일 계면**: 관통 보어에 6001 ×2 + 내륜 간격튜브 +
#     M12 고정축(스터브축 패턴, D-61).
#   · 출력 대기어(z56 m4) = 구동축에 **강재 플랜지 커플러**(D보어 12,
#     볼트원 45 — hub_coupler 와 같은 구매품) + M5 ×4. PLA D컷 상한
#     (2.3 N·m ≪ 11.8)을 넘으므로 D컷 직결 금지.
#   · 모터 피니언(z17 m3) = 모터축 ⌀8 D컷 직결. 정상 최대 토크(캡 역산
#     1.09 N·m)는 D컷 상한 안이고, **잼 상황에선 이 D컷이 먼저 미끄러져
#     상류를 보호한다 — 의도된 최약 링크(기계 퓨즈)**.
#   · 측판 ×2 = 케이스 + 구동축 하우징 겸용(6001 시트 내장 — 기존
#     bearing_housing 스펙을 내부 파생해 시트 기하·검사를 **그대로** 쓴다).
#     모터도 측판에 붙는다 → 부품 감축: motor_mount 소멸 · 하우징 4→2.
#
# ⚠️ 정직한 한계:
#   · PLA 기어 마모 수명은 검사하지 못한다(실사용 데이터 0) — 단발성
#     사용(대회·시연 몇 시간)이 전제다. 그리스 도포 필수.
#   · 모터 실물 미확정: 축 ⌀8 D컷 · 장착 볼트원은 **가정**이다. 구매 후
#     실측으로 이 두 파라미터를 확정하고 재생성하라.

GB_Z_PINION = 17          # 언더컷 하한(z<17 경고와 같은 근거 — Shigley §13)
GB_Z_GEAR = 56            # (56/17)² = 10.85:1 · m4 z56 팁 232 < 베드 256
GB_M1, GB_M2 = 3.0, 4.0   # 단별 모듈 — Lewis(치폭 자동)가 유효성을 정한다
GB_CD_EXTRA = 0.3         # 중심거리 가산 [mm]. 인벌류트는 중심거리가 늘어도
#                           물림이 성립(압력각·백래시만 변함 — 인벌류트 기하
#                           성질). 값 자체는 FDM 외형 공차 여유 ⚠️근거:
#                           구멍 보정 회귀(Δ≈0.35 @0.2)와 같은 자릿수 판단값
GB_MOTOR_RPM = 2750.0     # DC 250W급 공칭(정격). ⚠️구매 실물로 확정하라
GB_MOTOR_W = 250.0        # 정격 출력 [W] — 토크는 P=Tω 로 유도(물리 정의)
GB_UNIT_BORE = 28.0       # 6001 외경 — 전륜 휠 보어와 동일 계면(D-61)
GB_FLANGE_BC = 45.0       # 강재 플랜지 볼트원 ⚠️구매품 공칭(로봇용 표준)
GB_FLANGE_PILOT = 22.0    # 플랜지 파일럿 보어 ⚠️구매품 공칭
GB_MOTOR_BC = 60.0        # 모터 장착 볼트원 ⚠️가정 — 실물 확인 필수
GB_MOTOR_PASS = 25.0      # 모터 축 보스 통과 구멍 ⚠️가정 — 실물 확인 필수
GB_WALL_MIN = 6.0         # 시트 바깥 살 최소 (KP_WALL_MIN 과 같은 관행 계열)


def _gb_contact_ratio(m, z1, z2, a):
    """표준 20° 인벌류트 외접 물림률 ε (기계요소 표준식).

    ε = [√(ra1²−rb1²) + √(ra2²−rb2²) − a·sinα'] / (π·m·cosα)
    cosα' = a0·cosα / a  (a0 = 표준 중심거리). ε < 1 이면 물림이 끊긴다.
    """
    alpha = math.radians(20.0)
    a0 = m * (z1 + z2) / 2.0
    ra1, ra2 = m * (z1 + 2) / 2.0, m * (z2 + 2) / 2.0
    rb1, rb2 = m * z1 * math.cos(alpha) / 2.0, m * z2 * math.cos(alpha) / 2.0
    cos_aw = a0 * math.cos(alpha) / a
    if not (0.0 < cos_aw < 1.0):
        return 0.0
    sin_aw = math.sqrt(1.0 - cos_aw ** 2)
    num = (math.sqrt(ra1 ** 2 - rb1 ** 2) + math.sqrt(ra2 ** 2 - rb2 ** 2)
           - a * sin_aw)
    return num / (math.pi * m * math.cos(alpha))


def gearbox(motor_rpm: float = GB_MOTOR_RPM,
            motor_bore: float = 8.0, motor_dcut: float = 1.0,
            wheel_od: float = 200.0,
            layer_h: float = 0.2) -> dict:
    """2단 PLA 감속기 — 기어 4장 스펙 + 측판 기하 + 종합 검사.

    기어 자체는 `spur_gear`(Lewis 사이징·언더컷·D컷 검사 포함)를 파생해
    쓴다 — 기어박스 모듈은 **조율 계층**이다. 새 지오메트리는 측판뿐.

    motor_bore/motor_dcut : 모터축 ⌀·D컷 깊이 ⚠️실물 확인 후 확정
    """
    import tpu as _tpu   # noqa: F401  (μ 는 트랙션 캡 안에서 쓰인다)
    # 트랙션 캡은 **휠 1개** 기준(load_n = 헌법값/휠)이다. 구동축엔 후륜
    # **2륜**이 걸리므로 축 상한 = 2×캡 — 배치 64 초판이 1×로 설계해 DYN 이
    # 우연히 메꾸고 있었다(D-66, D-48 과 같은 '상쇄가 숨김' 부류).
    N_DRIVEN = 2                                         # 후륜 2륜 (bom QTY 정합)
    cap1 = calc.traction_torque_cap()["T_wheel"]         # N·mm — 휠 1개 상한
    cap = cap1 * N_DRIVEN                                # 구동축 합계 상한
    r1 = GB_Z_GEAR / GB_Z_PINION
    ratio = r1 * r1
    T_out = cap                                          # 출력(구동축) 단
    T_mid = cap / r1                                     # 중간축 단
    T_in = cap / ratio                                   # 모터축 단 (리미터 기준)
    P_rated = GB_MOTOR_W
    w_rated = motor_rpm * 2 * math.pi / 60.0
    T_motor_rated = P_rated / w_rated * 1000.0           # N·mm — P = Tω
    v_ground = (motor_rpm / ratio) / 60.0 * math.pi * wheel_od / 1000.0

    basis = []
    _note(basis, "ratio", round(ratio, 2), "(56/17)² 2단",
          "피니언 z≥17(언더컷 하한) + 베드 256 제약의 유일 조합대")
    _note(basis, "T_design", round(cap / 1000, 2),
          "전 단 설계 토크 기준 = 트랙션 캡 역산(단별 감속비 나눔)",
          "D-17 — 모터가 세도 바퀴가 먼저 미끄러진다")
    _note(basis, "v_ground", round(v_ground, 2), "지면 속도 [m/s] @정격",
          f"모터 공칭 {motor_rpm:g} rpm ⚠️구매 실물로 확정")

    # ── 기어 4장 — spur_gear 가 치폭을 Lewis 목표 SF 로 사이징한다 ──────
    g_p1 = spur_gear(GB_M1, GB_Z_PINION, torque=T_in,
                     bore_d=motor_bore, dcut_depth=motor_dcut,
                     layer_h=layer_h)
    # 모터 피니언 D컷 전달 용량 — hub_coupler 와 같은 지압 모델. Lewis 치폭
    # 으로 모자라면 **D컷이 치폭을 지배**한다(치폭 ∝ 용량이라 키우면 된다).
    def _dcut_cap(face):
        r_ = motor_bore / 2.0
        flat_h = r_ - motor_dcut
        w_flat = 2.0 * math.sqrt(max(r_ ** 2 - flat_h ** 2, 0.0))
        r_c = r_ - motor_dcut / 2.0
        return data.CREEP["limit"] * r_c * w_flat * face
    T_in_eff = T_in * calc.DYN_FACTOR
    need = T_in_eff * calc.SIZING_SF_TARGET
    if _dcut_cap(g_p1["dims"]["face_w"]) < need:
        f_req = math.ceil(need / _dcut_cap(1.0) * 10) / 10
        g_p1 = spur_gear(GB_M1, GB_Z_PINION, torque=T_in, face_w=f_req,
                         bore_d=motor_bore, dcut_depth=motor_dcut,
                         layer_h=layer_h)
    g_g1 = spur_gear(GB_M1, GB_Z_GEAR, torque=T_mid, bore_d=GB_UNIT_BORE,
                     layer_h=layer_h)
    g_p2 = spur_gear(GB_M2, GB_Z_PINION, torque=T_mid, bore_d=GB_UNIT_BORE,
                     layer_h=layer_h)
    g_g2 = spur_gear(GB_M2, GB_Z_GEAR, torque=T_out, bore_d=GB_FLANGE_PILOT,
                     layer_h=layer_h)

    a1 = GB_M1 * (GB_Z_PINION + GB_Z_GEAR) / 2.0 + GB_CD_EXTRA
    a2 = GB_M2 * (GB_Z_PINION + GB_Z_GEAR) / 2.0 + GB_CD_EXTRA

    # ── 측판 — 구동축 하우징 겸용. 시트 기하·검사는 housing 스펙 재파생 ──
    worst = calc.load_cases()["worst"]["N"]
    bh = bearing_housing("6001", load=worst, bolt="M5", n_bolts=4,
                         layer_h=layer_h)
    seat_bore = bh["dims"]["seat_bore"]
    seat_t = bh["dims"]["seat_t"]
    lip_t = bh["dims"]["lip_t"] if "lip_t" in bh["dims"] else 3.0
    t_plate = seat_t + lip_t                              # 시트가 판두께를 정함
    hole12 = calc.hole_size("M12", layer_h)
    hole5 = calc.hole_size("M5", layer_h)

    F_unit = g_g1["dims"]["face_w"] + g_p2["dims"]["face_w"]
    # 케이스 내폭 = 유닛 + 출력기어 치폭 + 회전 여유(양측 1.5)
    inner_w = F_unit + 3.0
    # 좌표(측판 평면): 출력축 (0,0) · 중간축 (0,a2) · 모터축 (a1,a2)
    r_seat_boss = seat_bore / 2.0 + GB_WALL_MIN + 2.0
    margin = 10.0
    px0 = -(r_seat_boss + margin)
    px1 = a1 + GB_MOTOR_BC / 2.0 + hole5["model"] + margin
    py0 = -(r_seat_boss + margin)
    py1 = a2 + GB_MOTOR_BC / 2.0 + hole5["model"] + margin
    case_bolts = [(px0 + 6.0, py0 + 6.0), (px1 - 6.0, py0 + 6.0),
                  (px1 - 6.0, py1 - 6.0), (px0 + 6.0, py1 - 6.0)]

    # ── 검사 ─────────────────────────────────────────────────────────────
    sig_allow = data.CREEP["limit"]

    def item(key, value, lim, desc, sizing=True, higher_better=False):
        okv = value >= lim if higher_better else value <= lim
        sf = (value / lim if higher_better else
              (lim / value if value else float("inf")))
        st = "ok" if okv else "bad"
        if st == "ok" and sizing and sf < calc.SIZING_SF_TARGET:
            st = "warn"
        return {"name": key, "value": value, "limit": lim, "pass": okv,
                "state": st, "sf": sf, "desc": desc, "sizing": sizing,
                "higher_better": higher_better}

    tests = []
    for tag, gs in (("s1 피니언", g_p1), ("s1 대기어", g_g1),
                    ("s2 피니언", g_p2), ("s2 대기어", g_g2)):
        ok_all = gs["check"]["pass"]
        tests.append({"name": f"{tag} 기어 검사 (Lewis·언더컷·D컷)",
                      "value": 0.0 if ok_all else 1.0, "limit": 0.0,
                      "pass": ok_all, "state": "ok" if ok_all else "bad",
                      "sf": float("inf") if ok_all else 0.0, "sizing": False,
                      "desc": f"치폭 {gs['dims']['face_w']:g} — spur_gear "
                              f"자체 검사 편입"})

    e1 = _gb_contact_ratio(GB_M1, GB_Z_PINION, GB_Z_GEAR, a1)
    e2 = _gb_contact_ratio(GB_M2, GB_Z_PINION, GB_Z_GEAR, a2)
    tests.append(item("s1 물림률 ε", e1, 1.1,
                      f"중심거리 {a1:.1f}(+{GB_CD_EXTRA:g}) — ε<1 이면 물림이 "
                      f"끊긴다. 1.1 은 연속 물림 여유", higher_better=True,
                      sizing=False))
    tests.append(item("s2 물림률 ε", e2, 1.1,
                      f"중심거리 {a2:.1f}(+{GB_CD_EXTRA:g})",
                      higher_better=True, sizing=False))

    # 비물림 쌍 간섭 — 모터 피니언 팁 vs 출력 대기어 팁 (같은 평면 아님이
    # 원칙이나 축방향 겹침 여유가 작아 **보수적으로 평면 간섭도 금지**)
    d_mo = math.hypot(a1, a2)
    gap = d_mo - (g_p1["dims"]["d_tip"] + g_g2["dims"]["d_tip"]) / 2.0
    tests.append(item("모터피니언↔출력기어 간극", gap, 2.0,
                      f"축간 {d_mo:.1f} − 팁반경 합", higher_better=True,
                      sizing=False))

    # 중간 기어유닛 시트 살
    wall_unit = g_p2["dims"]["d_root"] / 2.0 - seat_bore / 2.0
    tests.append(item("유닛 시트 살 (피니언 루트까지)", wall_unit, GB_WALL_MIN,
                      f"루트 {g_p2['dims']['d_root']:g}/2 − 시트 "
                      f"{seat_bore:.1f}/2", higher_better=True))

    # 측판 — M12 이중전단 지압(중간축 반력) + 시트 지압(housing 검사 편입)
    Wt1 = 2 * T_mid * calc.DYN_FACTOR / (GB_M1 * GB_Z_GEAR)
    Wt2 = 2 * T_mid * calc.DYN_FACTOR / (GB_M2 * GB_Z_PINION)
    F_shaft = (Wt1 + Wt2) * 1.1        # 접선력 합 ×1.1(반경분 보수 가산)
    tests.append(item("측판 M12 구멍 지압 (이중전단)",
                      F_shaft / 2.0 / (12.0 * t_plate), sig_allow,
                      f"기어 반력 {F_shaft:.0f} N ÷ 2판 ÷ (12×{t_plate:g}) — "
                      f"너클 액슬과 같은 수식"))
    seat_row = next(t for t in bh["check"]["tests"] if "시트" in t["name"])
    tests.append({**seat_row,
                  "name": "측판 6001 시트 지압 (하우징 검사 편입)",
                  "desc": seat_row["desc"] + " — bearing_housing 스펙 재파생"})

    # 케이스 볼트 — 기어 반력 전단을 4개가 나눔
    sig_case = F_shaft / 4.0 / (5.0 * t_plate)
    tests.append(item("케이스 볼트 지압 (M5×4)", sig_case, sig_allow,
                      f"{F_shaft:.0f}/4 ÷ (5×{t_plate:g})", sizing=False))

    # 모터 D컷 — **실계산 지압 용량 대조**(초판은 pass 가 하드코딩된 공회전
    # 검사였다, D-66). 정상 최대(축 슬립 상한 역산)에 SF 1.2 를 요구하고,
    # 잼(비정상 록)에선 모터 스톨이 이걸 넘으며 미끄러진다 — 상류 보호 퓨즈.
    T_dcap = _dcut_cap(g_p1["dims"]["face_w"])
    tests.append(item("모터 D컷 지압 (전달 용량·리미터)",
                      T_in_eff / 1000.0, T_dcap / 1000.0,
                      f"수요 {T_in_eff / 1000:.2f} vs 용량 "
                      f"{T_dcap / 1000:.2f} N·m (⌀{motor_bore:g} D컷 "
                      f"{motor_dcut:g} × 치폭 {g_p1['dims']['face_w']:g}) — "
                      f"잼 시 먼저 미끄러지는 의도된 최약 링크. 스톨 공칭 미상⚠️",
                      higher_better=False))

    chk = {"pass": all(t["pass"] for t in tests), "tests": tests,
           "caveat": "PLA 기어 마모 수명 미검증(실사용 데이터 0) — 단발성 "
                     "전제, 그리스 도포 필수. 모터 축·장착 치수는 가정 — "
                     "구매 실물 실측 후 재생성하라."}

    spec = {
        "part": "gearbox",
        "input": {"motor_rpm": motor_rpm, "motor_bore": motor_bore,
                  "motor_dcut": motor_dcut, "wheel_od": wheel_od},
        "dims": {"m1": GB_M1, "m2": GB_M2, "z_p": GB_Z_PINION,
                 "z_g": GB_Z_GEAR, "ratio": round(ratio, 3),
                 "a1": round(a1, 2), "a2": round(a2, 2),
                 "t_plate": round(t_plate, 2), "seat_bore": round(seat_bore, 2),
                 "seat_t": seat_t, "lip_t": lip_t,
                 "unit_bore": GB_UNIT_BORE,
                 "F_p1": g_p1["dims"]["face_w"], "F_g1": g_g1["dims"]["face_w"],
                 "F_p2": g_p2["dims"]["face_w"], "F_g2": g_g2["dims"]["face_w"],
                 "F_unit": round(F_unit, 1), "inner_w": round(inner_w, 1),
                 "plate_x": (round(px0, 1), round(px1, 1)),
                 "plate_y": (round(py0, 1), round(py1, 1)),
                 "case_bolts": [(round(x, 1), round(y, 1))
                                for x, y in case_bolts],
                 "hole12": hole12["model"], "hole5": hole5["model"],
                 "v_ground": round(v_ground, 2),
                 "flange_dbore": calc.BOLT["M12"]["d"],   # 구동축경 — 계약 대조
                 "rpm_wheel": round(motor_rpm / ratio, 1),
                 "T_out_Nm": round(T_out / 1000, 2),
                 "T_motor_rated_Nm": round(T_motor_rated / 1000, 3)},
        "gears": {"p1": g_p1, "g1": g_g1, "p2": g_p2, "g2": g_g2},
        "housing_ref": {"seat_desc": "bearing_housing('6001') 재파생 — "
                                     "시트 기하 단일 선언"},
        "check": chk,
        "geometry_warn": _collect_warn(
            [], hole12, hole5,
            {"warn": g_p1.get("geometry_warn", [])},
            {"warn": g_g2.get("geometry_warn", [])}),
        "basis": basis,
        "pieces": {"pinion": 1, "unit": 1, "outgear": 1,
                   "plate_motor": 1, "plate_far": 1},
        "buy": [
            "DC 모터 250W급 ×1 — ⚠️축 ⌀8 D컷·장착 볼트원은 가정. 실물 실측 "
            "후 gearbox(motor_bore=…, motor_dcut=…) 로 재생성",
            f"M12 장볼트 또는 전산봉 ×1 — 중간 고정축. 길이 ≥ 유닛 "
            f"{F_unit:.0f} + 판 2×{t_plate:.0f} + 너트·와셔 ≈ "
            f"**{F_unit + 2 * t_plate + 20:.0f} mm** (스터브축과 같은 규격, "
            f"D-61)",
            "베어링 6001 ×2 (중간 기어유닛 — 전륜 휠과 동일 계면)",
            f"내륜 간격튜브 강재 ⌀12(내) × **{F_unit - 16:.0f} mm** ×1 — "
            "없으면 조이는 순간 유닛이 브레이크가 된다(전륜과 동일)",
            f"강재 플랜지 커플러 ×1 — D보어 12 · 볼트원 ⌀{GB_FLANGE_BC:g} "
            "(로봇용 표준품, hub_coupler 와 같은 품목) — 출력 기어는 D컷 "
            "직결 금지(토크 11.8 ≫ PLA D컷 상한 2.3)",
            f"M5 볼트 ×4 + 너트 ×4 + 와셔 ×8 (플랜지↔출력 기어)",
            f"M5 볼트 ×4 + 너트 ×8 + 와셔 ×8 + 간격튜브(M5용, 내폭 "
            f"{inner_w:.0f}) ×4 — 케이스 스탠드오프",
            "M5 볼트 ×4 (모터 장착 — ⚠️모터 실물 종속)",
            "M12 너트 ×2 + 표준와셔 ×4 (중간 고정축 양단)"],
        "print_note": "전 피스 눕혀 출력(2.5D). 기어유닛은 대기어 면이 베드 "
                      "— 위층 피니언이 안쪽으로 좁아져 서포트 0. 🚫 기어 4장은 "
                      "**인필 100% 필수** — 치 부분 채움은 마모 +70% "
                      "(docs/10 §1, Polymers 2025 실측)",
        "assembly_note": "①유닛에 6001×2 압입 + 간격튜브 ②측판(모터측)에 "
                         "M12 축 가조립 ③유닛 끼우고 반대 측판 — 케이스 "
                         "볼트+간격튜브 4개 ④모터 피니언을 모터축 D컷에 "
                         "⑤모터를 측판에 ⑥출력 기어+플랜지를 구동축에. "
                         "치면 그리스: **실리콘 또는 PTFE/PAO 합성계만** — "
                         "🚫 석유(미네랄)계·리튬(미네랄 기유)·에스터·흑연/MoS₂ "
                         "금지(미네랄 오일 접촉 시 PLA 피로수명 −76% 실측, "
                         "docs/10 §2). 시연 중 **온도·소음 급상승 = 파손 "
                         "전조**(docs/10 §1) — 즉시 정지",
    }
    return spec


def build_gearbox_unit(spec: dict) -> dict:
    """중간 기어유닛 — s1 대기어 + s2 피니언 동심 2단 압출(D-47 다층)."""
    d = spec["dims"]
    g1 = involute_gear_poly(d["m1"], d["z_g"])
    g2 = involute_gear_poly(d["m2"], d["z_p"])
    if M.signed_area(g2) > 0:
        g2h = g2[::-1]
    else:
        g2h = g2
    bore = M.circle_poly(0.0, 0.0, d["seat_bore"] / 2.0, ccw=False)
    F1, F2 = d["F_g1"], d["F_p2"]
    m = M.Mesh()
    xs = tuple(sorted({p[0] for p in g1} | {p[0] for p in g2}
                      | {p[0] for p in bore}))
    M.plate(m, g1, [bore], 0.0, F1, cap_top=False, extra_xs=xs)
    M.plate(m, g2, [bore], F1, F1 + F2, cap_bottom=False, extra_xs=xs)
    M.face(m, g1, [g2h], F1, up=True, extra_xs=xs)
    c = m.check()
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"], "piece": "unit"},
            "bbox": {"x": d["m1"] * (d["z_g"] + 2), "y": d["m1"] * (d["z_g"] + 2),
                     "z": F1 + F2}}


def build_gearbox_outgear(spec: dict) -> dict:
    """출력 대기어 — 파일럿 보어 + 플랜지 볼트원(M5×4). D컷 없음(플랜지 결합)."""
    d = spec["dims"]
    outer = involute_gear_poly(d["m2"], d["z_g"])
    holes = [M.circle_poly(0.0, 0.0, GB_FLANGE_PILOT / 2.0, ccw=False)]
    r_bc = GB_FLANGE_BC / 2.0
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        holes.append(M.circle_poly(r_bc * math.cos(a), r_bc * math.sin(a),
                                   d["hole5"] / 2.0, ccw=False))
    m = M.Mesh()
    M.plate(m, outer, holes, 0.0, d["F_g2"])
    c = m.check()
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"], "piece": "outgear"},
            "bbox": {"x": d["m2"] * (d["z_g"] + 2), "y": d["m2"] * (d["z_g"] + 2),
                     "z": d["F_g2"]}}


def build_gearbox_plate(spec: dict, side: str = "motor") -> dict:
    """측판 — 케이스 + 구동축 하우징 겸용. 시트는 립(3)+시트(8.4) 2단 압출.

    바깥면(z0)이 베드: 립 구멍(⌀20)이 1층, 시트 보어가 2층 — 위로 넓어지지
    않는 형상이라 서포트 0. 모터 구멍은 motor 측판에만 뚫린다.
    """
    d = spec["dims"]
    (px0, px1), (py0, py1) = d["plate_x"], d["plate_y"]
    outer = _rect(px0, py0, px1, py1)
    lip = d["lip_t"]
    t = d["t_plate"]
    common = [M.circle_poly(0.0, d["a2"], d["hole12"] / 2.0, ccw=False)]
    for cx, cy in d["case_bolts"]:
        common.append(M.circle_poly(cx, cy, d["hole5"] / 2.0, ccw=False))
    if side == "motor":
        common.append(M.circle_poly(d["a1"], d["a2"], GB_MOTOR_PASS / 2.0,
                                    ccw=False))
        r_bc = GB_MOTOR_BC / 2.0
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            common.append(M.circle_poly(d["a1"] + r_bc * math.cos(a),
                                        d["a2"] + r_bc * math.sin(a),
                                        d["hole5"] / 2.0, ccw=False))
    lip_hole = M.circle_poly(0.0, 0.0, 10.0, ccw=False)       # 축·내륜 회피 ⌀20
    seat_hole = M.circle_poly(0.0, 0.0, d["seat_bore"] / 2.0, ccw=False)
    seat_ring_outer = M.circle_poly(0.0, 0.0, d["seat_bore"] / 2.0, ccw=True)
    m = M.Mesh()
    xs = tuple(sorted({p[0] for h in (common + [lip_hole, seat_hole])
                       for p in h} | {px0, px1}))
    M.plate(m, outer, common + [lip_hole], 0.0, lip, cap_top=False,
            extra_xs=xs)
    M.plate(m, outer, common + [seat_hole], lip, t, cap_bottom=False,
            extra_xs=xs)
    M.face(m, seat_ring_outer, [lip_hole], lip, up=True, extra_xs=xs)
    c = m.check()
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"], "piece": f"plate_{side}"},
            "bbox": {"x": px1 - px0, "y": py1 - py0, "z": t}}


def build_gearbox(spec: dict) -> dict:
    """전 피스 빌드 + 종합 리포트 (API 게이트용 — build_knuckle 과 같은 꼴)."""
    pieces = {"pinion": build_spur_gear(spec["gears"]["p1"]),
              "unit": build_gearbox_unit(spec),
              "outgear": build_gearbox_outgear(spec),
              "plate_motor": build_gearbox_plate(spec, "motor"),
              "plate_far": build_gearbox_plate(spec, "far")}
    rep = dict(pieces["unit"]["report"])
    rep["watertight"] = all(p["report"]["watertight"] for p in pieces.values())
    rep["problems"] = sum((p["report"]["problems"] for p in pieces.values()),
                          [])
    rep["mass_g"] = round(sum(p["report"]["mass_g"] for p in pieces.values()),
                          1)
    rep["tri"] = sum(p["report"]["tri"] for p in pieces.values())
    rep["piece"] = "all(pinion+unit+outgear+plate×2)"
    return {"mesh": pieces["unit"]["mesh"], "report": rep,
            "bbox": pieces["unit"]["bbox"], "pieces": pieces}


def gearbox_stl(spec: dict, piece: str = "unit") -> bytes:
    builders = {"pinion": lambda s: build_spur_gear(s["gears"]["p1"]),
                "unit": build_gearbox_unit,
                "outgear": build_gearbox_outgear,
                "plate_motor": lambda s: build_gearbox_plate(s, "motor"),
                "plate_far": lambda s: build_gearbox_plate(s, "far")}
    if piece not in builders:
        raise ValueError(f"모르는 피스: {piece} ({'/'.join(builders)})")
    built = builders[piece](spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    return built["mesh"].to_stl_binary(f"gearbox {piece}")


# ═════════════════════════════════════════════════════════════════════════
# 부품 5 — 조향 너클 (포크형 4피스, 2026-08-16 전면 재설계 D-62/D-63)
# ═════════════════════════════════════════════════════════════════════════
#
# 왜 재설계인가 (D-62)
# --------------------
# 구 설계는 **단판 하나에 킹핀 구멍과 액슬 구멍을 같은 Z 압출로** 뚫었다.
# 두 볼트축이 평행하다 — 킹핀을 세우면 휠이 수직축으로 돌고, 액슬을 눕히면
# 조향축이 눕는다. **57배치의 검사가 전부 통과한 채로, 부품은 기하학적으로
# 조립이 불가능했다.** 개별 부품 검사의 합은 조립 가능성을 말하지 않는다.
#
# 재설계 중 발견한 구 설계의 두 번째 결함 (D-63)
# ----------------------------------------------
# 구 설계의 캔틸레버 모멘트 W·arm = 76 N·m 는 킹핀 **조인트**를 건너야 하는데,
# 단판 킹핀이 그것을 전달하는 경로는 와셔 좌면 커플(실측 49.9 MPa) 또는 구멍
# 두께 커플(39.5 MPa)뿐이다 — 허용 10 의 4~5배. `check_knuckle` 는 "외팔보
# 뿌리 = 킹핀 순단면" 이라며 **뿌리 단면은 검사하고 뿌리 조인트는 검사하지
# 않았다.** 조인트도 부재다.
#
# 새 아키텍처: 포크(fork) + 상하 킹핀 눈(clevis)
# ----------------------------------------------
#
#        (조립 좌표: x 주행 · y 바깥(+휠쪽) · z 위)
#
#            크라운(수평판) ── 상부 킹핀 눈 + 스러스트 와셔
#           ┌──┬────────┬───┬──┐   z = 크라운
#     킹핀●│   │T슬롯 장부│   │      (휠 위를 가로지른다)
#      로드║   레그(안)   레그(밖)
#      M12║   │  ┌휠┐   │        z = 액슬: M12 축볼트 **이중전단**
#           │   │==●==│──axle
#      ●─┴─┐ │      │
#      힐(수평판)└─────┘          z = 힐: 하부 킹핀 눈
#     ────────────────────────  지면
#
# 구조 논리 — 각 판이 강한 방향으로만 일한다:
#   · 수직 W·제동 F 는 레그 **면내**(강)로 오르내린다. 액슬은 두 레그 사이
#     이중전단 — 구 설계의 캔틸레버 모멘트(와셔 좌면을 죽이던)가 **소멸**한다.
#   · 가로 L 은 크라운 **면내**(강)를 타고 킹핀 눈으로 간다.
#   · 킹핀을 건너는 모멘트는 상하 눈의 **커플**(간격 ~190 mm)이 받는다 —
#     구 단판 두께 커플(43.9)의 약 4배 레버다. 이것이 D-63 의 해법이다.
#   · 조인트는 장부(mortise)+T슬롯 볼트: 전단·모멘트는 **장부 지압**이,
#     인장만 볼트가 받는다. 관통볼트+너트+와셔 규칙(§13-4) 그대로다.
#
# 하중 분배는 손으로 고르지 않는다 — 이 구조는 부정정이라 분배가 강성비를
# 따르므로 `calc.plane_frame` (YZ 평면 프레임)으로 **유도**한다. 코너링은
# 방향이 둘이므로 L=±μW 두 케이스를 풀어 부재력 포락을 쓴다.
#
# 인쇄: 세 피스 전부 눕혀 한 번 압출(2.5D). 레그 하부 장부만 두께 방향
# **2단**(D-47 다층 합집합)이다 — 장부가 얇아야 힐 슬롯 바깥벽이 휠 여유
# 안에서 살아남는다. 단차면이 베드에 닿는 방향이라 서포트는 0 이다.

E_STEEL = 200000.0        # MPa — 강재 볼트/로드 (일반 구조강)
KP_TAB_LEN = 24.0         # mm — 장부 x 길이
KP_TAB_X = (-20.0, 20.0)  # 장부 중심 x — 레그·크라운·힐이 같은 값(단일 선언)
KP_BOLT_X = (-42.0, 42.0)  # T슬롯 조인트 볼트 x
KP_TAB_CLEAR = 0.25       # 장부-슬롯 편측 유격 [mm] — INTERLOCK_CLEAR 계열
KP_POCKET_Z0 = 8.0        # 판 가장자리 → 너트 포켓까지 깊이
KP_SLOT_EXTRA = 6.0       # 포켓 위 볼트 끝 여유
KP_WALL_MIN = 6.0         # 슬롯 바깥벽 최소 두께
KP_PRY = 1.5              # 조인트 볼트 프라잉 계수 (VDI 2230 간이 — ⚠️근거얇음:
#                           지레비 미산정. 장부가 모멘트를 받아 볼트는 인장
#                           전용이므로 1.5 는 보수 방향이다)


def _knuckle_geom(wheel_od, wheel_w, t_leg, t_crown, t_heel, w_leg, w_plate,
                  axle_bolt, kingpin_bolt, joint_bolt, arm_bolt,
                  ground_clear, layer_h):
    """전 좌표를 한 곳에서 유도한다 — 세 피스와 검증기가 **같은 값**을 쓴다."""
    ab = calc.BOLT[axle_bolt]
    kb = calc.BOLT[kingpin_bolt]
    jb = calc.BOLT[joint_bolt]
    hole_a = calc.hole_size(axle_bolt, layer_h)
    hole_k = calc.hole_size(kingpin_bolt, layer_h)
    hole_j = calc.hole_size(joint_bolt, layer_h)
    hole_m = calc.hole_size(arm_bolt, layer_h)

    R_w = wheel_od / 2.0
    side_clear = ab["w_t"] + 1.5          # 와셔 두께 + 조립 유격 (편측)
    y_in = wheel_w / 2.0 + side_clear     # 레그 안쪽면 |y|
    z_a = R_w                             # 액슬 높이 = 휠 반지름
    crown_clear = 5.0                     # 휠 꼭대기 ↔ 크라운 밑면 (트레드 눌림
    #                                       최대 수 mm + 여유 — 휠 처짐검사 참조)
    z_c0 = wheel_od + crown_clear         # 크라운 밑면
    z_h1 = ground_clear + t_heel          # 힐 윗면 = 레그 아랫변
    kp_gap = 2.0                          # 킹핀 로드 ↔ 레그 안쪽판 면 유격
    y_k = -(y_in + t_leg + kp_gap + kb["hole"] / 2.0)   # 킹핀 축 (안쪽)
    e_kp = E_D_MIN * kb["hole"]           # 눈 판 가장자리 여유 (e/D ≥ 3)
    heel_y_out = -(wheel_w / 2.0 + 2.0)   # 힐 바깥끝 — 휠 측면 여유 2
    # 하부 장부 두께(단차): 힐 슬롯 바깥벽이 KP_WALL_MIN 을 확보하는 최대값.
    #   벽 = (y_in + t_leg) − |heel_y_out| − tab_y  ≥ KP_WALL_MIN
    tab_y = t_leg + y_in - abs(heel_y_out) - KP_WALL_MIN
    if tab_y < 8.0:
        raise ValueError(f"하부 장부 {tab_y:.1f} mm — 레그가 얇아 장부가 성립"
                         f"하지 않는다 (t_leg {t_leg:g})")
    tab_y = min(tab_y, t_leg)
    slot_depth = KP_POCKET_Z0 + (jb["nut_m"] + 0.6) + KP_SLOT_EXTRA
    return {
        "R_w": R_w, "y_in": y_in, "z_a": z_a, "z_c0": z_c0, "z_h0": ground_clear,
        "z_h1": z_h1, "y_k": y_k, "e_kp": e_kp, "heel_y_out": heel_y_out,
        "tab_y": tab_y, "slot_depth": slot_depth, "side_clear": side_clear,
        "crown_clear": crown_clear, "kp_gap": kp_gap,
        "hole_a": hole_a, "hole_k": hole_k, "hole_j": hole_j, "hole_m": hole_m,
        "ab": ab, "kb": kb, "jb": jb, "mb": calc.BOLT[arm_bolt],
        "pocket_w": jb["nut_s"] + 0.5, "pocket_h": jb["nut_m"] + 0.6,
        "y_leg_in": (-(y_in + t_leg), -y_in),     # 안쪽 레그 y 범위
        "y_leg_out": (y_in, y_in + t_leg),
        "z_cm": z_c0 + t_crown / 2.0, "z_hm": ground_clear + t_heel / 2.0,
    }


def _knuckle_frame(g, t_leg, t_crown, t_heel, w_leg, w_plate, W, L_lat):
    """YZ 평면 프레임 — 수직 W + 가로 ±L 의 부재력 **포락**.

    절점: 0 힐눈 · 1 힐-레그 조인트 · 2 안레그@액슬 · 3 안레그 상단 ·
          4 밖레그@액슬 · 5 밖레그 상단 · 6 크라운눈
    지지: 힐눈 y(가로) · 크라운눈 y+z(가로+스러스트). 회전은 자유 —
          킹핀 로드의 자체 굽힘강성을 무시하는 쪽이 PLA 부재에 보수적이다.
    하중: 액슬 절점에 W/2 + L/2, 그리고 접지점 이격의 커플 L·R_w 를
          절점모멘트로 반씩. 제동 F 경로는 면외(XZ)라 폐형식으로 따로 본다.
    """
    E_pla = calc.material(100, 3)["E"]
    y_li = -(g["y_in"] + t_leg / 2.0)
    y_lo = +(g["y_in"] + t_leg / 2.0)
    nodes = [(g["y_k"], g["z_hm"]), (y_li, g["z_hm"]), (y_li, g["z_a"]),
             (y_li, g["z_cm"]), (y_lo, g["z_a"]), (y_lo, g["z_cm"]),
             (g["y_k"], g["z_cm"])]
    A_l, I_l = w_leg * t_leg, w_leg * t_leg ** 3 / 12.0
    A_c, I_c = w_plate * t_crown, w_plate * t_crown ** 3 / 12.0
    A_h, I_h = w_plate * t_heel, w_plate * t_heel ** 3 / 12.0
    d_ax = g["ab"]["d"]
    members = [
        {"n": (0, 1), "E": E_pla, "A": A_h, "I": I_h},              # 0 힐
        {"n": (1, 2), "E": E_pla, "A": A_l, "I": I_l},              # 1 안레그 하
        {"n": (2, 3), "E": E_pla, "A": A_l, "I": I_l},              # 2 안레그 상
        {"n": (4, 5), "E": E_pla, "A": A_l, "I": I_l},              # 3 밖레그
        {"n": (6, 3), "E": E_pla, "A": A_c, "I": I_c},              # 4 크라운 안
        {"n": (3, 5), "E": E_pla, "A": A_c, "I": I_c},              # 5 크라운 중
        {"n": (2, 4), "E": E_STEEL, "A": math.pi / 4 * d_ax ** 2,   # 6 축볼트
         "I": math.pi * d_ax ** 4 / 64.0},
    ]
    supports = {0: (True, False, False), 6: (True, True, False)}
    env = None
    cases = []
    case_loads = []
    for sgn in (+1.0, -1.0):
        M_half = sgn * L_lat * g["R_w"] / 2.0
        loads = {2: (sgn * L_lat / 2.0, W / 2.0, M_half),
                 4: (sgn * L_lat / 2.0, W / 2.0, M_half)}
        case_loads.append(loads)
        r = calc.plane_frame(nodes, members, loads, supports)
        cases.append(r)
        if env is None:
            env = {"m": [f["m_max"] for f in r["forces"]],
                   "shear": [f["shear"] for f in r["forces"]],
                   "ax_min": [min(f["axial"], 0.0) for f in r["forces"]],
                   "ax_max": [max(f["axial"], 0.0) for f in r["forces"]],
                   "R0": [abs(v) for v in r["reactions"][0]],
                   "R6": [abs(v) for v in r["reactions"][6]],
                   "disp": max(math.hypot(d[0], d[1]) for d in r["disp"]),
                   "residual": r["residual"]}
        else:
            for k, f in zip(range(7), r["forces"]):
                env["m"][k] = max(env["m"][k], f["m_max"])
                env["shear"][k] = max(env["shear"][k], f["shear"])
                env["ax_min"][k] = min(env["ax_min"][k], f["axial"])
                env["ax_max"][k] = max(env["ax_max"][k], f["axial"])
            env["R0"] = [max(a, abs(b)) for a, b in zip(env["R0"], r["reactions"][0])]
            env["R6"] = [max(a, abs(b)) for a, b in zip(env["R6"], r["reactions"][6])]
            env["disp"] = max(env["disp"], max(math.hypot(d[0], d[1]) for d in r["disp"]))
            env["residual"] = max(env["residual"], r["residual"])
    env["nodes"] = nodes
    # 모델 자체를 노출한다 — test_fea 가 **같은 모델**을 fea.Frame(numpy 독립
    # 구현)으로 다시 풀어 두 솔버를 교차검증한다. 모델을 두 곳에서 두 번
    # 만들면 그때부터는 솔버가 아니라 모델 차이를 재게 된다.
    env["model"] = {"members": members, "supports": supports,
                    "case_loads": case_loads}
    return env, cases


def check_knuckle(W, F_brake, L_lat, t_leg, t_crown, t_heel, w_leg, w_plate,
                  g, hours, aging_h, steer_lever=48.0, sized=False) -> dict:
    """포크 너클 구조 검사. W·F·L 은 동하중 배수 포함 [N].

    프레임(YZ)이 가로·수직 경로를, 폐형식(XZ)이 제동 경로를 담당한다.
    각 검사행에 `piece` 를 달아 사이저가 **자기 판만** 키우게 한다.
    """
    sig_allow = data.CREEP["limit"]
    E_pla = calc.material(100, 3)["E"]
    env, _cases = _knuckle_frame(g, t_leg, t_crown, t_heel, w_leg, w_plate,
                                 W, L_lat)

    # 순단면 폭 — 조인트 선(슬롯·포켓 관통)과 구멍 단면
    net_leg_axle = w_leg - g["hole_a"]["model"]
    net_leg_joint = w_leg - 2 * g["pocket_w"]
    net_pl_joint = w_plate - 2 * (KP_TAB_LEN + 2 * KP_TAB_CLEAR) \
        - 2 * g["hole_j"]["model"]
    net_pl_eye = w_plate - g["hole_k"]["model"]
    if min(net_leg_axle, net_leg_joint, net_pl_joint, net_pl_eye) <= 0:
        raise ValueError("순단면이 남지 않는다 — 폭이 특징부보다 좁다")

    span_leg = g["z_cm"] - g["z_a"]
    span_in = g["z_cm"] - g["z_hm"]

    def item(key, piece, value, lim, desc, sizing=True):
        okv = value <= lim
        sf = lim / value if value else float("inf")
        st = "ok" if okv else "bad"
        if st == "ok" and sf < calc.SIZING_SF_TARGET:
            st = "warn"
        return {"name": key, "piece": piece, "value": value, "limit": lim,
                "unit": "MPa", "pass": okv, "state": st, "sf": sf,
                "desc": desc, "sizing": sizing}

    tests = []

    # ── 레그 (면외 = 프레임 포락 · 면내 = 제동 폐형식) ────────────────────
    m_leg = max(env["m"][1], env["m"][2], env["m"][3])
    f_deep_l = calc.deep_beam_factor(span_leg, t_leg)
    sig_op = 6.0 * m_leg / (net_leg_joint * t_leg ** 2) * f_deep_l
    sig_ip = 6.0 * (F_brake / 2.0 * span_leg) / (t_leg * net_leg_joint ** 2)
    P_comp = -min(env["ax_min"][1], env["ax_min"][2], env["ax_min"][3])
    sig_ax = P_comp / (w_leg * t_leg)
    tests.append(item(
        "레그 결합응력 (면외+면내+축)", "leg", sig_op + sig_ip + sig_ax, sig_allow,
        f"면외 {sig_op:.2f}(프레임 M {m_leg / 1000:.1f} N·m × 깊은부재 "
        f"{f_deep_l:.3f}) + 면내 {sig_ip:.2f}(제동 F/2 × {span_leg:.0f}) + "
        f"축 {sig_ax:.2f}. 순폭 {net_leg_joint:.0f}(포켓 관통 단면)"))

    # 액슬 핀 지압 — 이중전단이라 레그당 절반. 수직에는 접지 커플의 차동분
    # ΔV = L·R_w/Δy 를 더한다(프레임이 축볼트로 흘리는 몫의 보수 상한).
    dV = L_lat * g["R_w"] / (2.0 * (g["y_in"] + t_leg / 2.0))
    R_pin = math.hypot(W / 2.0 + dV, F_brake / 2.0)
    tests.append(item(
        "액슬 구멍 지압 (이중전단)", "leg", R_pin / (g["ab"]["d"] * t_leg),
        sig_allow,
        f"√((W/2+ΔV)²+(F/2)²) = {R_pin:.0f} N ÷ ({g['ab']['d']:g}×{t_leg:g}). "
        f"ΔV {dV:.0f} = 접지 커플 L·R_w 의 차동분. 구 설계의 캔틸레버 모멘트는 "
        f"이중전단이 소멸시켰다(D-61/62)"))

    pk_a = calc.hole_peak(R_pin, 6.0 * env["m"][2] / (net_leg_axle * t_leg ** 2),
                          g["hole_a"]["model"], w_leg, t_leg,
                          min(g["z_a"] - g["z_h1"], g["z_c0"] - g["z_a"]))
    tests.append(item(
        "액슬 구멍 첨두", "leg", pk_a["peak"], pk_a["limit"],
        f"Kt_pin {pk_a['kt_pin']:.2f} × 지압 {pk_a['sigma_bearing']:.2f} + "
        f"바이패스(면외 굽힘을 면내로 보수 산입). 파단 기준 "
        f"{pk_a['limit']:g} MPa. e/D {pk_a['e_over_D']:.1f}"))

    il_l = calc.interlaminar(max(env["shear"][1], env["shear"][2], env["shear"][3]),
                             net_leg_joint, t_leg)
    tests.append({**item("레그 층간전단 (면외)", "leg", il_l["tau_max"],
                         il_l["allow"],
                         f"프레임 면외 전단 포락 ÷ ({net_leg_joint:.0f}×{t_leg:g})"
                         f" × 1.5. ILSS {il_l['allow']:g}"),
                  "sf": il_l["sf"]})

    col = calc.column_critical(E_pla, w_leg * t_leg ** 3 / 12.0, span_in,
                               "pinned", w_leg * t_leg)
    sig_col = P_comp / (w_leg * t_leg)
    sf_col = col["sigma_cr"] / sig_col if sig_col else float("inf")
    tests.append({"name": "레그 좌굴 (Johnson/오일러)", "piece": "leg",
                  "value": sig_col, "limit": col["sigma_cr"], "unit": "MPa",
                  "pass": sf_col >= 1.0, "sf": sf_col,
                  "state": "ok" if sf_col >= calc.SIZING_SF_TARGET
                           else ("warn" if sf_col >= 1.0 else "bad"),
                  "sizing": True,
                  "desc": f"압축 {P_comp:.0f} N · {col['mode']} 영역 "
                          f"(세장비 {col['slenderness']:.1f})"})

    # 액슬 와셔 좌면 — 가로 L 은 클램프로 두 레그가 나눈다(축볼트가 묶는다).
    wb = calc.washer_bearing("M12", L_lat / 2.0)
    tests.append(item(
        "액슬 와셔 좌면 (가로하중)", "leg", wb["pressure"], sig_allow,
        f"L/2 {L_lat / 2:.0f} N ÷ 좌면 {wb['A_P']:.0f} mm² (표준 ⌀24 — "
        f"M12 는 좌면이 넓어 펜더 불요, D-61)", sizing=False))

    # ── 크라운 ────────────────────────────────────────────────────────────
    m_crown = max(env["m"][4], env["m"][5])
    lever_c = abs(g["y_k"]) - (g["y_in"] + t_leg / 2.0)
    f_deep_c = calc.deep_beam_factor(max(lever_c, 1.0), t_crown)
    sig_cw = 6.0 * m_crown / (net_pl_joint * t_crown ** 2) * f_deep_c
    # 제동 경로(면내): 눈 x반력이 조인트까지 면내로 흐른다
    Rx_top = F_brake * (g["z_a"] - g["z_hm"]) / (g["z_cm"] - g["z_hm"])
    Rx_bot = F_brake - Rx_top
    sig_cip = 6.0 * (Rx_top * lever_c) / (t_crown * net_pl_joint ** 2)
    tests.append(item(
        "크라운 결합응력 (약축+면내)", "crown", sig_cw + sig_cip, sig_allow,
        f"약축 {sig_cw:.2f}(프레임 M {m_crown / 1000:.1f} N·m × 깊은부재 "
        f"{f_deep_c:.3f}, 조인트 순폭 {net_pl_joint:.0f}) + 면내 {sig_cip:.2f}"
        f"(제동 눈반력 {Rx_top:.0f} N × 레버 {lever_c:.1f})"))

    R_eye_t = math.hypot(env["R6"][0], Rx_top)
    tests.append(item(
        "크라운 눈 지압 (킹핀)", "crown", R_eye_t / (g["kb"]["d"] * t_crown),
        sig_allow,
        f"√(가로² + 제동²) = {R_eye_t:.0f} N ÷ ({g['kb']['d']:g}×{t_crown:g}). "
        f"상하 눈 커플이 킹핀 모멘트를 받는다 — D-63 해법"))

    pk_ct = calc.hole_peak(R_eye_t, env["ax_max"][4] / (w_plate * t_crown),
                           g["hole_k"]["model"], w_plate, t_crown, g["e_kp"])
    tests.append(item(
        "크라운 눈 첨두", "crown", pk_ct["peak"], pk_ct["limit"],
        f"Kt_pin {pk_ct['kt_pin']:.2f} × 지압 + 면내 바이패스. e/D 3.0"))

    thr = calc.washer_bearing("M12", env["R6"][1])
    tests.append(item(
        "킹핀 스러스트 와셔 좌면", "crown", thr["pressure"], sig_allow,
        f"수직 {env['R6'][1]:.0f} N ÷ {thr['A_P']:.0f} mm². 차체 무게가 "
        f"프레임 귀 → 스러스트 와셔 → 크라운 윗면으로 내려온다. 조향 회전면"
        f"이므로 **그리스 도포**(조립서)"))

    il_c = calc.interlaminar(max(env["shear"][4], env["shear"][5]),
                             net_pl_joint, t_crown)
    tests.append({**item("크라운 층간전단", "crown", il_c["tau_max"],
                         il_c["allow"], "레그가 밀어올리는 면외 전단 포락"),
                  "sf": il_c["sf"]})

    # ── 힐 ────────────────────────────────────────────────────────────────
    f_deep_h = calc.deep_beam_factor(max(lever_c, 1.0), t_heel)
    sig_hw = 6.0 * env["m"][0] / (net_pl_joint * t_heel ** 2) * f_deep_h
    sig_hip = 6.0 * (Rx_bot * lever_c) / (t_heel * net_pl_joint ** 2)
    tests.append(item(
        "힐 결합응력 (약축+면내)", "heel", sig_hw + sig_hip, sig_allow,
        f"약축 {sig_hw:.2f}(프레임 M {env['m'][0] / 1000:.1f} N·m × "
        f"{f_deep_h:.3f}) + 면내 {sig_hip:.2f}(제동 눈반력 {Rx_bot:.0f} N)"))

    R_eye_b = math.hypot(env["R0"][0], Rx_bot)
    tests.append(item(
        "힐 눈 지압 (킹핀)", "heel", R_eye_b / (g["kb"]["d"] * t_heel), sig_allow,
        f"√(가로² + 제동²) = {R_eye_b:.0f} N ÷ ({g['kb']['d']:g}×{t_heel:g})"))

    pk_hb = calc.hole_peak(R_eye_b, abs(env["ax_min"][0]) / (w_plate * t_heel),
                           g["hole_k"]["model"], w_plate, t_heel, g["e_kp"])
    tests.append(item(
        "힐 눈 첨두", "heel", pk_hb["peak"], pk_hb["limit"],
        f"Kt_pin {pk_hb['kt_pin']:.2f} × 지압 + 바이패스"))

    il_h = calc.interlaminar(env["shear"][0], net_pl_joint, t_heel)
    tests.append({**item("힐 층간전단", "heel", il_h["tau_max"], il_h["allow"],
                         "눈 가로반력이 만드는 면외 전단"),
                  "sf": il_h["sf"]})

    # ── 조인트 (장부 + T슬롯 볼트) ────────────────────────────────────────
    # 장부 모멘트: 레그 면외 M 이 크라운 두께를 지나는 지압 커플로 건넌다.
    m_joint = max(env["m"][2], env["m"][3])          # 상단 조인트 도달 모멘트
    F_mort = m_joint / t_crown
    sig_mort = F_mort / (2 * KP_TAB_LEN * t_crown / 2.0)
    tests.append(item(
        "상부 장부 모멘트 지압", "crown", sig_mort, sig_allow,
        f"커플 {F_mort:.0f} N (M {m_joint / 1000:.1f} ÷ t_c {t_crown:g}) ÷ "
        f"장부 2×{KP_TAB_LEN:g}×t_c/2. 모멘트는 볼트가 아니라 **장부**가 "
        f"받는다 — 볼트는 인장 전용"))

    m_joint_b = env["m"][1]                           # 하부(힐) 조인트
    sig_mort_b = (m_joint_b / t_heel) / (2 * KP_TAB_LEN * t_heel / 2.0)
    tests.append(item(
        "하부 장부 모멘트 지압", "heel", sig_mort_b, sig_allow,
        f"커플 {m_joint_b / t_heel:.0f} N ÷ 장부 2×{KP_TAB_LEN:g}×t_h/2"))

    # 조인트 볼트 인장 → 너트 포켓 어깨 지압 (PLA 쪽이 항상 약하다)
    T_up = max(env["ax_max"][2], env["ax_max"][3], 0.0)   # 레그 인장 = 들림
    shoulder = (g["jb"]["nut_s"] - g["hole_j"]["model"]) * t_leg
    sig_pock = (T_up / 2.0) * KP_PRY / shoulder if shoulder > 0 else float("inf")
    tests.append(item(
        "T슬롯 너트 포켓 지압 (상부)", "leg", sig_pock, sig_allow,
        f"들림 {T_up:.0f} N ÷ 볼트 2 × 프라잉 {KP_PRY:g} ÷ 어깨 "
        f"({g['jb']['nut_s']:g}−{g['hole_j']['model']:g})×{t_leg:g}. "
        f"볼트 자체(강재)는 수백 N 에 자명하다", sizing=False))

    T_dn = max(abs(env["shear"][0]), env["ax_max"][1])    # 힐 매달림
    sig_pock_b = (T_dn / 2.0) * KP_PRY / shoulder if shoulder > 0 else float("inf")
    tests.append(item(
        "T슬롯 너트 포켓 지압 (하부)", "leg", sig_pock_b, sig_allow,
        f"힐 매달림 {T_dn:.0f} N ÷ 볼트 2 × 프라잉 ÷ 같은 어깨", sizing=False))

    # 스티어링 암 핀 — 조향 토크 F·scrub 을 레버 하나로 받는 2력 링크 핀.
    # 구 설계는 이 경로를 **한 번도 검사하지 않았고**, 암의 기본 기하(스크럽
    # 20·레버 40)는 실기하의 타이로드 힘을 ~2.7배 과소평가했다(D-65).
    scrub_ = abs(g["y_k"])
    F_tie = F_brake * scrub_ / steer_lever
    ah = g["mb"]
    tests.append(item(
        "암핀 지압 (조향 커플)", "crown", F_tie / (ah["d"] * t_crown), sig_allow,
        f"타이로드 {F_tie:.0f} N (토크 {F_brake * scrub_ / 1000:.1f} N·m ÷ "
        f"레버 {steer_lever:g}) ÷ ({ah['d']:g}×{t_crown:g})"))

    # ── 전역 ──────────────────────────────────────────────────────────────
    sig_max = max(sig_op + sig_ip + sig_ax, sig_cw + sig_cip, sig_hw + sig_hip)
    out = {"pass": all(t["pass"] for t in tests), "tests": tests,
           "frame": {"m_env_Nm": [round(m / 1000, 2) for m in env["m"]],
                     "member_names": ["힐", "안레그하", "안레그상", "밖레그",
                                      "크라운안", "크라운중", "축볼트"],
                     "eye_top_N": {"lateral": round(env["R6"][0], 1),
                                   "thrust": round(env["R6"][1], 1),
                                   "brake_x": round(Rx_top, 1)},
                     "eye_bot_N": {"lateral": round(env["R0"][0], 1),
                                   "brake_x": round(Rx_bot, 1)},
                     "disp_max": round(env["disp"], 3),
                     "residual": env["residual"]},
           "sigma_max": sig_max,
           "caveat": "프레임은 소변위 선형(YZ) — 제동 경로는 폐형식(XZ) 중첩. "
                     "제동력은 액슬 높이 진입으로 모델링했다: 전륜 캘리퍼 "
                     "마운트가 아직 없어 제동 토크 경로가 미정이다(D-64). "
                     "킹핀 로드 자체 강성은 무시(PLA 보수측)."}
    if not sized:
        cr = calc.creep_deflection(env["disp"], hours, aging_h, sigma=sig_max)
        out["creep"] = cr
        lim_t = min(t_leg, t_crown, t_heel)
        out["tests"].append(item(
            "크리프 변위 ≤ 최소 판두께", "global", cr["delta_t"], lim_t,
            f"{hours:g} h 후 최대 절점변위 {cr['delta_t']:.2f} mm — "
            f"소변위 모델 성립 조건", sizing=False))
        out["pass"] = all(t["pass"] for t in out["tests"])
    return out


def _size_knuckle(W, F_brake, L_lat, w_leg, w_plate, geom_kw,
                  lo=8.0, hi=45.0):
    """세 판두께를 라운드로빈 이분탐색 — 각 판은 **자기 piece 검사만** 본다.

    기하가 두께에 되먹임되므로(킹핀 위치·눈 커플 레버) 3라운드 고정점 반복.
    """
    t = {"leg": 18.0, "crown": 24.0, "heel": 20.0}

    def ok(piece, tv):
        tt = dict(t, **{piece: tv})
        try:
            g = _knuckle_geom(t_leg=tt["leg"], t_crown=tt["crown"],
                              t_heel=tt["heel"], w_leg=w_leg, w_plate=w_plate,
                              **{k: v for k, v in geom_kw.items()
                                 if not k.startswith("_")})
            c = check_knuckle(W, F_brake, L_lat, tt["leg"], tt["crown"],
                              tt["heel"], w_leg, w_plate, g, 3.0, 5.0,
                              steer_lever=geom_kw.get("_steer_lever", 48.0),
                              sized=True)
        except ValueError:
            return False
        mine = [x for x in c["tests"] if x["piece"] == piece]
        return all(x["pass"] for x in mine) and \
            min((x["sf"] for x in mine if x.get("sizing")),
                default=float("inf")) >= calc.SIZING_SF_TARGET

    for _round in range(3):
        for piece in ("leg", "crown", "heel"):
            a, b = lo, hi
            if not ok(piece, b):
                t[piece] = b
                continue
            for _ in range(40):
                mid = (a + b) / 2.0
                if ok(piece, mid):
                    b = mid
                else:
                    a = mid
                if b - a < 0.05:
                    break
            t[piece] = round(math.ceil(b * 10) / 10, 1)
    return t


def steering_knuckle(load: float = None,
                     wheel_od: float = 200.0, wheel_w: float = 40.0,
                     axle_bolt: str = "M12", kingpin_bolt: str = "M12",
                     joint_bolt: str = "M5", arm_bolt: str = "M5",
                     w_leg: float = 140.0, w_plate: float = 114.0,
                     steer_lever: float = 48.0,
                     mu_brake: float = None,
                     t_leg: float = None, t_crown: float = None,
                     t_heel: float = None,
                     layer_h: float = 0.2, dynamic: bool = True,
                     hours: float = 3.0, aging_h: float = 5.0,
                     ground_clear: float = 15.0) -> dict:
    """포크형 조향 너클 — 레그 ×2 · 크라운 · 힐 의 4피스 유도 + 구조 검사.

    load : 이 휠 1개의 수직 하중 [N]. None → `calc.load_cases()` 지속 최악.
    wheel_od/wheel_w : 휠 외피 — **휠 스펙과 계약으로 대조된다**(interfaces).
    w_leg/w_plate : 판 폭 [mm]. 두께처럼 자동 사이징하지 않는다(폭은 조인트
                    기하를 함께 움직여 탐색이 불안정하다). 기본값 근거(배치 62
                    스윕 실측, A8):
                    · w_leg 140 유지 — 레그는 굽힘 지배(w·t² 일정)라 좁히면
                      t 가 상쇄해 질량이 오히려 는다(110 에서 +2 %).
                    · w_plate 114 — 크라운 두께는 암핀 지압(t 만 관여)이,
                      힐 두께는 장부 지압이 정하므로 폭은 특징부 하한까지
                      자유다(질량 ∝ 폭, 130→114 에서 1조 −153 g). 하한은
                      조향 레버 기하 111.6(steer_lever 48 + e/D 3) + 여유.
    ground_clear : 힐 밑면 지상고 [mm]. ⚠️근거없음 — 실내 강당 평지(문지방·
                   케이블 덮개 상정)의 판단값.
    kingpin_bolt : 킹핀 로드 규격. M12 전산봉/장볼트 — 액슬과 같은 규격으로
                   구매 품목을 합친다(D-61).
    """
    import tpu as _tpu
    if load is None:
        load = calc.load_cases()["worst_sustained"]["N"]
    if load <= 0:
        raise ValueError("하중은 양수")
    if wheel_od <= 0 or wheel_w <= 0:
        raise ValueError("휠 외피는 양수")
    for b_ in (axle_bolt, kingpin_bolt, joint_bolt, arm_bolt):
        if b_ not in calc.BOLT:
            raise ValueError(f"모르는 볼트: {b_}")

    mu = _tpu.MU_DEMAND if mu_brake is None else mu_brake
    dyn = calc.DYN_FACTOR if dynamic else 1.0
    W = load * dyn
    F_brake = mu * W          # 제동 수요 상한 (구 설계와 같은 기저)
    L_lat = mu * W            # 코너링 가로 수요 — **신설**: 구 설계는 가로를
    #                           아예 안 봤다. 마찰 상한이 바닥이 줄 수 있는
    #                           최대 가로력이다 (F 와 같은 논리)

    basis = []
    _note(basis, "mu", mu, "제동·코너링 수요 산정용 마찰 상한",
          "⚠️ 40A 캐스팅 PU 실측 이식 — tpu.MU_DEMAND")
    _note(basis, "ground_clear", ground_clear, "힐 지상고",
          "⚠️근거없음 — 실내 평지 판단값")

    geom_kw = dict(wheel_od=wheel_od, wheel_w=wheel_w, axle_bolt=axle_bolt,
                   kingpin_bolt=kingpin_bolt, joint_bolt=joint_bolt,
                   arm_bolt=arm_bolt, ground_clear=ground_clear,
                   layer_h=layer_h)
    geom_kw_sz = dict(geom_kw, _steer_lever=steer_lever)
    auto = t_leg is None and t_crown is None and t_heel is None
    if auto:
        t = _size_knuckle(W, F_brake, L_lat, w_leg, w_plate, geom_kw_sz)
        t_leg, t_crown, t_heel = t["leg"], t["crown"], t["heel"]
        _note(basis, "t_leg", t_leg, "레그 두께 — 면외 굽힘(가로 L)이 정한다",
              "프레임 포락 이분탐색, 목표 SF 1.2")
        _note(basis, "t_crown", t_crown, "크라운 두께 — 약축 W 이송이 정한다",
              "같은 방법")
        _note(basis, "t_heel", t_heel, "힐 두께 — 눈 지압이 정한다", "같은 방법")
    elif None in (t_leg, t_crown, t_heel):
        raise ValueError("두께는 셋 다 주거나 셋 다 자동이어야 한다")

    g = _knuckle_geom(t_leg=t_leg, t_crown=t_crown, t_heel=t_heel,
                      w_leg=w_leg, w_plate=w_plate, **geom_kw)
    chk = check_knuckle(W, F_brake, L_lat, t_leg, t_crown, t_heel,
                        w_leg, w_plate, g, hours, aging_h,
                        steer_lever=steer_lever)

    scrub = abs(g["y_k"])
    steer_torque = F_brake * scrub / 1000.0      # N·m
    tie_force = F_brake * scrub / steer_lever    # N — 타이로드/암이 받는다
    if steer_lever + E_D_MIN * calc.BOLT[arm_bolt]["hole"] > w_plate / 2.0 + 12.0:
        raise ValueError("조향 레버가 크라운 폭을 벗어난다 (e/D ≥ 3)")

    spec = {
        "part": "steering_knuckle",
        "input": {"load": load, "wheel_od": wheel_od, "wheel_w": wheel_w,
                  "axle_bolt": axle_bolt, "kingpin_bolt": kingpin_bolt,
                  "joint_bolt": joint_bolt, "arm_bolt": arm_bolt,
                  "mu": mu, "dynamic": dynamic},
        "dims": {"t_leg": t_leg, "t_crown": t_crown, "t_heel": t_heel,
                 "w_leg": w_leg, "w_plate": w_plate,
                 "scrub": scrub, "y_kingpin": g["y_k"],
                 "eye_span": g["z_cm"] - g["z_hm"],
                 "leg_h": g["z_c0"] - g["z_h1"],
                 "crown_len": g["e_kp"] + abs(g["y_k"]) + g["y_in"] + t_leg + 10.0,
                 "heel_len": g["e_kp"] + abs(g["y_k"]) + abs(g["heel_y_out"]),
                 "tab_y": g["tab_y"], "z_axle": g["z_a"],
                 "steer_lever": steer_lever,
                 "axle_hole_d": g["hole_a"]["model"],
                 "kingpin_hole_d": g["hole_k"]["model"],
                 "arm_hole_d": g["hole_m"]["model"]},
        "geom": g,
        # 구멍 보정(hole_size)의 경고를 끌어올린다 — pass 플래그가 없어
        # 경고가 유일한 신호다(D-39/G10). 버리면 조용히 외삽하게 된다.
        "geometry_warn": _collect_warn(
            [], g["hole_a"], g["hole_k"], g["hole_j"], g["hole_m"]),
        "loads": {"W_eff": W, "F_brake": F_brake, "L_lat": L_lat,
                  "steer_torque_Nm": round(steer_torque, 1),
                  "tie_rod_force": round(tie_force, 1)},
        "check": chk,
        "auto_thickness": auto,
        "basis": basis,
        "pieces": {"leg": 2, "crown": 1, "heel": 1},   # 너클 1조당
        "buy": [
            f"{axle_bolt} 스터브 축볼트 ×1 — **강재 8.8급 필수, PLA 축 금지**. "
            f"생크 ⌀12, 길이 ≥ 레그 {t_leg:.0f}×2 + 휠폭 {wheel_w:.0f} + "
            f"와셔 4장·너트 ~16 ≈ **{2 * t_leg + wheel_w + 16:.0f} mm** "
            f"부분나사(이중전단 구간은 생크). 6001 내륜이 생크에 직결(D-61)",
            "베어링 6001 ×2 (전륜 휠 보어 28 압입)",
            f"내륜 간격튜브 강재 ⌀12(내) × **{wheel_w - 16:.0f} mm** ×1 — "
            "내륜끼리만 눌리게(없으면 조이는 순간 베어링이 브레이크가 된다)",
            f"{kingpin_bolt} 킹핀 **전산봉 또는 장볼트** ×1 — 길이 ≥ 눈 간격 "
            f"{g['z_cm'] - g['z_hm']:.0f} + 크라운·힐 반두께 + 프레임 귀 2장 + "
            f"너트·와셔 ≈ **{g['z_c0'] + t_crown - g['z_h0'] + 60:.0f} mm**. "
            "상하 눈 커플이 킹핀 모멘트를 받는다(D-63) — 로드 하나가 두 눈을 "
            "꿰어야 동축이 보장된다",
            f"{axle_bolt} 표준와셔 ×6 (액슬 4 + 킹핀 스러스트 2 — M12 는 "
            "표준 ⌀24 로 좌면압 충분, D-61)",
            f"{joint_bolt} 볼트 ×8 + 너트 ×8 + 와셔 ×8 — T슬롯 조인트 "
            f"(상부 2×2 + 하부 2×2). 길이 ≈ 판두께 + {KP_POCKET_Z0:.0f} + "
            f"너트 ≈ **{t_crown + KP_POCKET_Z0 + 8:.0f} mm** "
            f"({joint_bolt} 표준 길이 중 이 값 이상)",
            f"{arm_bolt} 볼트 ×1 + 나일론 록너트 (스티어링 암 핀 — 2력 "
            f"링크라 핀 하나가 맞다. 회전 유격 없게)"],
        "print_note": "세 피스 전부 눕혀 출력(2.5D). 레그는 **하부 장부 단차면이 "
                      "베드**에 닿는 방향 — 그래야 서포트 0. 볼트축 전부 층에 "
                      "수직",
        "assembly_note": "좌우 대칭 — 반대쪽은 크라운·힐·레그를 **뒤집으면** 된다. "
                         "순서: ①레그 장부를 크라운 슬롯에 ②T슬롯 너트 삽입·"
                         "볼트 체결 ③휠(베어링·간격튜브 내장)을 레그 사이에 "
                         "넣고 축볼트 관통 ④힐을 안쪽 레그 하부에 체결 "
                         "⑤킹핀 로드를 프레임 귀-크라운 눈-힐 눈에 꿰고 "
                         "스러스트 와셔+그리스. 킹핀 너트는 회전이 부드럽되 "
                         "유격 없게(나일론 록너트)",
    }
    return spec


def _edge_feats(x0, x1, y_edge, into, feats):
    """가장자리(y_edge, x0→x1 진행)를 특징부와 함께 걷는다.

    into : 재료가 있는 쪽 부호 (+1 = +y 쪽이 재료). 장부는 −into 로 돌출,
           T슬롯은 +into 로 파인다. x0>x1 이면 역순 진행(위쪽 변).
    feats: [("tab", cx, half_w, depth) | ("tslot", cx, sw, pw, p0, ph, D)]
    돌려주는 점열은 시작점 **제외**, 끝점 포함 — 호출자가 이어붙인다.
    """
    fwd = 1.0 if x1 > x0 else -1.0
    fs = sorted(feats, key=lambda f: fwd * f[1])
    pts = []
    for f in fs:
        if f[0] == "tab":
            _, cx, hw, dp = f
            a, b = cx - fwd * hw, cx + fwd * hw
            pts += [(a, y_edge), (a, y_edge - into * dp),
                    (b, y_edge - into * dp), (b, y_edge)]
        else:
            _, cx, sw, pw, p0, ph, D = f
            s, p = sw / 2.0, pw / 2.0
            a, b = cx - fwd * s, cx + fwd * s
            pa, pb = cx - fwd * p, cx + fwd * p
            yp0, yp1 = y_edge + into * p0, y_edge + into * (p0 + ph)
            yD = y_edge + into * D
            pts += [(a, y_edge), (a, yp0), (pa, yp0), (pa, yp1), (a, yp1),
                    (a, yD), (b, yD), (b, yp1), (pb, yp1), (pb, yp0),
                    (b, yp0), (b, y_edge)]
    pts.append((x1, y_edge))
    return pts


def _rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _leg_profiles(spec):
    """레그 프로파일 (인쇄 좌표: X=조립 x, Y=조립 z) — 장부 층/본체 층 2종.

    반환: (본체+장부 프로파일, 장부 없는 프로파일, 장부 사각들, 구멍들)
    두 프로파일의 차 = 하부 장부 → 두께 방향 2단(D-47 다층 합집합).
    """
    d, g = spec["dims"], spec["geom"]
    w2 = d["w_leg"] / 2.0
    yB, yT = g["z_h1"], g["z_c0"]
    tabs_dn, tabs_up, tsl_dn, tsl_up = [], [], [], []
    for cx in KP_TAB_X:
        tabs_dn.append(("tab", cx, KP_TAB_LEN / 2.0, d["t_heel"]))
        tabs_up.append(("tab", cx, KP_TAB_LEN / 2.0, d["t_crown"]))
    for cx in KP_BOLT_X:
        f = ("tslot", cx, g["hole_j"]["model"], g["pocket_w"],
             KP_POCKET_Z0, g["pocket_h"], g["slot_depth"])
        tsl_dn.append(f)
        tsl_up.append(f)

    def outline(with_bottom_tabs):
        feats_b = (tabs_dn if with_bottom_tabs else []) + tsl_dn
        pts = [(-w2, yB)]
        pts += _edge_feats(-w2, w2, yB, +1, feats_b)      # 아랫변 →
        pts += [(w2, yT)]                                  # 오른변 ↑
        pts += _edge_feats(w2, -w2, yT, -1, tabs_up + tsl_up)  # 윗변 ←
        return pts                                         # 왼변은 폐합으로

    holes = [M.circle_poly(0.0, g["z_a"], d["axle_hole_d"] / 2.0, ccw=False)]
    tab_rects = [_rect(cx - KP_TAB_LEN / 2.0, yB - d["t_heel"],
                       cx + KP_TAB_LEN / 2.0, yB) for cx in KP_TAB_X]
    return outline(True), outline(False), tab_rects, holes


def build_knuckle_leg(spec: dict) -> dict:
    """레그 — 하부 장부가 두께의 일부(tab_y)만 차지하는 2단 압출.

    단차면(장부 쪽)이 인쇄 베드다: 1층(0..tab_y)이 장부 포함 프로파일,
    2층(tab_y..t_leg)이 장부 없는 프로파일 — 위로 갈수록 줄어드는 형상이라
    서포트 0. 접촉면 뚜껑 억제 + 노출 링 face() 는 D-47 규율 그대로다.
    """
    d, g = spec["dims"], spec["geom"]
    t, ty = d["t_leg"], g["tab_y"]
    prof_tab, prof_plain, tab_rects, holes = _leg_profiles(spec)
    m = M.Mesh()
    if ty >= t - 1e-9:
        M.plate(m, prof_tab, holes, 0, t)
    else:
        xs = tuple(sorted({p[0] for p in prof_tab} | {p[0] for p in prof_plain}
                          | {p[0] for h in holes for p in h}))
        M.plate(m, prof_tab, holes, 0, ty, cap_top=False, extra_xs=xs)
        M.plate(m, prof_plain, holes, ty, t, cap_bottom=False, extra_xs=xs)
        for r in tab_rects:
            M.face(m, r, [], ty, up=True, extra_xs=xs)
    c = m.check()
    yB = g["z_h1"] - d["t_heel"]
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"], "piece": "leg"},
            "bbox": {"x": d["w_leg"], "y": (g["z_c0"] + d["t_crown"]) - yB,
                     "z": t}}


def _crown_outline(spec):
    d, g = spec["dims"], spec["geom"]
    w2 = d["w_plate"] / 2.0
    y0 = g["y_k"] - g["e_kp"]
    y1 = g["y_in"] + d["t_leg"] + 10.0        # 밖레그 슬롯 너머 벽 10
    outer = _rect(-w2, y0, w2, y1)
    holes = [M.circle_poly(0.0, g["y_k"], d["kingpin_hole_d"] / 2.0, ccw=False)]
    # 스티어링 암 핀 — **단일** 구멍. 암은 2력 링크라 모멘트가 없어 핀 하나가
    # 맞다(D-65). 구 설계는 구멍 2개를 뚫었는데 간격 61.5 vs 암 60 으로
    # **볼트가 물리적으로 안 들어갔다** — 간격 계약이 없었다.
    holes.append(M.circle_poly(d["steer_lever"], g["y_k"],
                               d["arm_hole_d"] / 2.0, ccw=False))
    for ya, yb in (g["y_leg_in"], g["y_leg_out"]):
        for cx in KP_TAB_X:
            holes.append(list(reversed(_rect(
                cx - KP_TAB_LEN / 2.0 - KP_TAB_CLEAR, ya - KP_TAB_CLEAR,
                cx + KP_TAB_LEN / 2.0 + KP_TAB_CLEAR, yb + KP_TAB_CLEAR))))
        ym = (ya + yb) / 2.0
        for cx in KP_BOLT_X:
            holes.append(M.circle_poly(cx, ym, g["hole_j"]["model"] / 2.0,
                                       ccw=False))
    return outer, holes


def build_knuckle_crown(spec: dict) -> dict:
    d = spec["dims"]
    outer, holes = _crown_outline(spec)
    m = M.Mesh()
    M.plate(m, outer, holes, 0, d["t_crown"])
    c = m.check()
    xs = [p[0] for p in outer]
    ys = [p[1] for p in outer]
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"], "piece": "crown"},
            "bbox": {"x": max(xs) - min(xs), "y": max(ys) - min(ys),
                     "z": d["t_crown"]}}


def _heel_outline(spec):
    d, g = spec["dims"], spec["geom"]
    w2 = d["w_plate"] / 2.0
    outer = _rect(-w2, g["y_k"] - g["e_kp"], w2, g["heel_y_out"])
    holes = [M.circle_poly(0.0, g["y_k"], d["kingpin_hole_d"] / 2.0, ccw=False)]
    ya = g["y_leg_in"][0]                      # 안레그 안쪽면 (장부 시작)
    for cx in KP_TAB_X:
        holes.append(list(reversed(_rect(
            cx - KP_TAB_LEN / 2.0 - KP_TAB_CLEAR, ya - KP_TAB_CLEAR,
            cx + KP_TAB_LEN / 2.0 + KP_TAB_CLEAR,
            ya + g["tab_y"] + KP_TAB_CLEAR))))
    ym = ya + spec["dims"]["t_leg"] / 2.0
    for cx in KP_BOLT_X:
        holes.append(M.circle_poly(cx, ym, g["hole_j"]["model"] / 2.0,
                                   ccw=False))
    return outer, holes


def build_knuckle_heel(spec: dict) -> dict:
    d = spec["dims"]
    outer, holes = _heel_outline(spec)
    m = M.Mesh()
    M.plate(m, outer, holes, 0, d["t_heel"])
    c = m.check()
    ys = [p[1] for p in outer]
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"], "piece": "heel"},
            "bbox": {"x": d["w_plate"], "y": max(ys) - min(ys),
                     "z": d["t_heel"]}}


def verify_knuckle_joints(spec: dict) -> dict:
    """조인트 물림 **기하 검증** — 상수가 아니라 실제 프로파일로.

    D-56 의 교훈: "상수 검사는 기하 검사를 대신하지 못한다." 스플라인 위상
    반피치 오류는 상수가 전부 맞는 채로 리브를 크레스트에 박았다. 그래서
    여기서는 빌더가 **실제로 쓰는** 윤곽에서 장부·슬롯·포켓을 다시 읽어
    포함 관계를 판정한다. 검사 항목:
      ① 크라운 슬롯 ⊇ 레그 장부 단면(t_leg × 장부길이) + 유격
      ② 힐 슬롯 ⊇ 하부 장부 단면(tab_y × 장부길이) + 유격
      ③ 볼트 구멍 x — 크라운·힐 구멍 vs 레그 T슬롯 중심
      ④ 너트 포켓 ⊇ 너트 s + 유격
      ⑤ 킹핀 눈 동축 — 크라운·힐 구멍 중심 일치
      ⑥ 외피 간섭 — 크라운 밑면 > 휠 위 · 힐 바깥끝 < 휠 옆 · 레그 안면 > 휠 옆
    """
    d, g = spec["dims"], spec["geom"]
    problems = []

    prof_tab, prof_plain, tab_rects, _holes = _leg_profiles(spec)
    yB, yT = g["z_h1"], g["z_c0"]

    def clusters(pts, axis_val, cmp_):
        """가장자리 밖 점들을 **다각형 순회 순서**로 묶는다.

        x-정렬 군집은 초판이 그랬는데, 장부 내부 폭(24)이 장부 사이 간격
        (16)보다 넓어 두 장부가 하나로 합쳐졌다 — 검증기부터 반증하라(D-39).
        윤곽에서 연속으로 경계 밖에 있는 정점 구간 하나 = 특징부 하나다."""
        runs, cur = [], []
        for pt in pts:
            if cmp_(pt[1], axis_val):
                cur.append(pt[0])
            elif cur:
                runs.append((min(cur), max(cur)))
                cur = []
        if cur:
            runs.append((min(cur), max(cur)))
        return [(a, b) for a, b in runs if b > a]

    up_tabs = clusters(prof_tab, yT + 1e-6, lambda y, v: y >= v)
    dn_tabs = clusters(prof_tab, yB - 1e-6, lambda y, v: y <= v)
    if len(up_tabs) != 2 or len(dn_tabs) != 2:
        problems.append(f"레그 장부 개수 이상: 상 {len(up_tabs)} 하 {len(dn_tabs)}")

    _co, crown_holes = _crown_outline(spec)
    _ho, heel_holes = _heel_outline(spec)

    def rect_holes(holes):
        return [h for h in holes if len(h) == 4]

    def circ_centers(holes, r_expect):
        out = []
        for h in holes:
            if len(h) > 4:
                cx = sum(p[0] for p in h) / len(h)
                cy = sum(p[1] for p in h) / len(h)
                r = math.hypot(h[0][0] - cx, h[0][1] - cy)
                if abs(r - r_expect) < 0.3:
                    out.append((cx, cy))
        return out

    # ① 크라운 슬롯 x-폭 ⊇ 장부 x-폭 + 유격 (y 는 레그 두께 슬래브)
    cr_slots = rect_holes(crown_holes)
    for x0, x1 in up_tabs:
        hit = [s for s in cr_slots
               if min(p[0] for p in s) <= x0 + 1e-6
               and max(p[0] for p in s) >= x1 - 1e-6]
        good = False
        for s in hit:
            sx0, sx1 = min(p[0] for p in s), max(p[0] for p in s)
            sy0, sy1 = min(p[1] for p in s), max(p[1] for p in s)
            for ya, yb in (g["y_leg_in"], g["y_leg_out"]):
                if (sx0 <= x0 - KP_TAB_CLEAR + 1e-6
                        and sx1 >= x1 + KP_TAB_CLEAR - 1e-6
                        and sy0 <= ya - KP_TAB_CLEAR + 1e-6
                        and sy1 >= yb + KP_TAB_CLEAR - 1e-6):
                    good = True
        if not good:
            problems.append(f"크라운 슬롯이 장부 [{x0:.1f},{x1:.1f}] 를 "
                            f"유격 {KP_TAB_CLEAR:g} 로 못 삼킨다")

    # ② 힐 슬롯 ⊇ 하부 장부 (두께 tab_y 슬래브)
    he_slots = rect_holes(heel_holes)
    ya = g["y_leg_in"][0]
    for x0, x1 in dn_tabs:
        good = any(min(p[0] for p in s) <= x0 - KP_TAB_CLEAR + 1e-6
                   and max(p[0] for p in s) >= x1 + KP_TAB_CLEAR - 1e-6
                   and min(p[1] for p in s) <= ya - KP_TAB_CLEAR + 1e-6
                   and max(p[1] for p in s) >= ya + g["tab_y"] + KP_TAB_CLEAR - 1e-6
                   for s in he_slots)
        if not good:
            problems.append(f"힐 슬롯이 하부 장부 [{x0:.1f},{x1:.1f}] "
                            f"(두께 {g['tab_y']:.1f}) 를 못 삼킨다")

    # ③ 볼트 x 정렬 — 판 구멍 vs 레그 T슬롯 중심 (윤곽에서 슬롯 중심 재추출)
    rj = g["hole_j"]["model"] / 2.0
    # 사전 필터로 점열을 뽑으면 순회 인접성이 사라져 두 슬롯이 한 구간으로
    # 붙는다(위 군집 수정과 같은 부류) — 밴드 술어를 통째로 넘긴다.
    slot_cx = sorted(set(round((a + b) / 2.0, 3) for a, b in
                         clusters(prof_tab, None,
                                  lambda y, _v: yT - g["slot_depth"] - 1e-6
                                  <= y < yT - 1e-6)))
    # 암핀(M6)이 조인트 볼트와 같은 지름이라 **y 로 구분한다** — 조인트
    # 볼트는 레그 두께 슬래브 안에만 있다. 초판은 이 구분이 없어 암핀을
    # 조인트 볼트로 오인했다(검증기 반증 규율, D-39).
    leg_bands = [g["y_leg_in"], g["y_leg_out"],
                 (g["y_leg_in"][0], g["y_leg_in"][0] + d["t_leg"])]
    for holes_, nm in ((crown_holes, "크라운"), (heel_holes, "힐")):
        for cx, cy in circ_centers(holes_, rj):
            if not any(a - 1e-6 <= cy <= b + 1e-6 for a, b in leg_bands):
                continue                          # 암핀 등 조인트 외 구멍
            if not any(abs(cx - bx) < 0.01 for bx in KP_BOLT_X):
                problems.append(f"{nm} 조인트 볼트 x {cx:.2f} 가 선언 "
                                f"{KP_BOLT_X} 에 없다")
    for bx in KP_BOLT_X:
        if not any(abs(bx - sx) <= rj + g["pocket_w"] for sx in slot_cx):
            problems.append(f"레그 T슬롯에 볼트 x {bx:g} 자리가 없다")

    # ④ 너트 포켓 폭 ⊇ 너트 s + 유격 (윤곽 실측)
    for cx in KP_BOLT_X:
        near = [p[0] for p in prof_tab
                if abs(p[0] - cx) <= g["pocket_w"] / 2.0 + 1e-6
                and yT - KP_POCKET_Z0 - g["pocket_h"] - 1e-6 <= p[1]
                <= yT - KP_POCKET_Z0 + 1e-6]
        if near and (max(near) - min(near)) < g["jb"]["nut_s"] + 0.4 - 1e-6:
            problems.append(f"포켓 실측폭 {max(near) - min(near):.2f} < "
                            f"너트 {g['jb']['nut_s']:g}+0.4")

    # ④-2 독립 기대치 — geom 이 아니라 **dims/input 에서 재유도**한 값과
    # 대조한다. geom 하나만 보면 조작·회귀가 양쪽을 함께 움직여 검증이
    # 공회전한다(반증 시험이 실제로 통과해버렸다 — D-39 부류).
    t_leg_d = d["t_leg"]
    tab_y_expect = t_leg_d + g["ab"]["w_t"] + 1.5 - 8.0   # = t_leg + y_in − |힐끝| − 벽6
    for sset, nm, want in ((cr_slots, "크라운", t_leg_d + 2 * KP_TAB_CLEAR),
                           (he_slots, "힐",
                            min(tab_y_expect, t_leg_d) + 2 * KP_TAB_CLEAR)):
        for r_ in sset:
            wy = max(pp[1] for pp in r_) - min(pp[1] for pp in r_)
            if abs(wy - want) > 0.02:
                problems.append(f"{nm} 슬롯 y폭 {wy:.2f} ≠ 기대 {want:.2f} "
                                f"(dims 재유도)")
    for x0_, x1_ in dn_tabs:
        run_y = [pp[1] for pp in prof_tab if x0_ - 1e-6 <= pp[0] <= x1_ + 1e-6
                 and pp[1] < yB - 1e-6]
        # 기대치는 dims 가 아니라 **geom 의 z 좌표 차**다 — 윤곽이 dims 에서
        # 나오므로 dims 와 대조하면 순환이다(반증 시험이 실제로 그걸 잡았다).
        t_h_geom = g["z_h1"] - g["z_h0"]
        if run_y and abs((yB - min(run_y)) - t_h_geom) > 0.02:
            problems.append(f"하부 장부 깊이 {yB - min(run_y):.2f} ≠ 힐 두께 "
                            f"{t_h_geom:g} (geom 재유도)")
    for x0_, x1_ in up_tabs:
        run_y = [pp[1] for pp in prof_tab if x0_ - 1e-6 <= pp[0] <= x1_ + 1e-6
                 and pp[1] > yT + 1e-6]
        t_c_geom = 2.0 * (g["z_cm"] - g["z_c0"])
        if run_y and abs((max(run_y) - yT) - t_c_geom) > 0.02:
            problems.append(f"상부 장부 깊이 {max(run_y) - yT:.2f} ≠ 크라운 두께 "
                            f"{t_c_geom:g} (geom 재유도)")

    # ⑤ 킹핀 눈 동축
    rk = d["kingpin_hole_d"] / 2.0
    ck = circ_centers(crown_holes, rk)
    hk = circ_centers(heel_holes, rk)
    if not (len(ck) == len(hk) == 1
            and math.hypot(ck[0][0] - hk[0][0], ck[0][1] - hk[0][1]) < 0.01):
        problems.append(f"킹핀 눈 비동축: 크라운 {ck} vs 힐 {hk}")

    # ⑥ 외피 간섭
    if g["z_c0"] < spec["input"]["wheel_od"] + 3.0:
        problems.append("크라운이 휠 꼭대기에 너무 가깝다")
    if g["heel_y_out"] > -(spec["input"]["wheel_w"] / 2.0 + 1.5):
        problems.append("힐이 휠 측면을 침범한다")
    if g["y_in"] < spec["input"]["wheel_w"] / 2.0 + g["ab"]["w_t"]:
        problems.append("레그 안면이 휠+와셔를 침범한다")

    return {"ok": not problems, "problems": problems,
            "tabs_up": up_tabs, "tabs_dn": dn_tabs}


def build_knuckle(spec: dict) -> dict:
    """세 피스를 전부 빌드해 **종합** 리포트를 낸다(API 게이트용).

    mesh/bbox 는 레그(대표 피스) — 개별 STL 은 `knuckle_stl(spec, piece=…)`
    또는 `parts_export` 의 knuckle_leg/crown/heel 산출물을 쓴다.
    """
    pieces = {"leg": build_knuckle_leg(spec), "crown": build_knuckle_crown(spec),
              "heel": build_knuckle_heel(spec)}
    mate = verify_knuckle_joints(spec)
    rep = dict(pieces["leg"]["report"])
    rep["watertight"] = all(p["report"]["watertight"] for p in pieces.values())
    rep["problems"] = sum((p["report"]["problems"] for p in pieces.values()), []) \
        + mate["problems"]
    rep["mass_g"] = round(sum(p["report"]["mass_g"] for p in pieces.values())
                          + pieces["leg"]["report"]["mass_g"], 1)   # 레그 ×2
    rep["tri"] = sum(p["report"]["tri"] for p in pieces.values())
    rep["mate_ok"] = mate["ok"]
    rep["piece"] = "all(leg×2+crown+heel)"
    return {"mesh": pieces["leg"]["mesh"], "report": rep,
            "bbox": pieces["leg"]["bbox"], "pieces": pieces, "mate": mate}


def knuckle_stl(spec: dict, piece: str = "leg") -> bytes:
    builders = {"leg": build_knuckle_leg, "crown": build_knuckle_crown,
                "heel": build_knuckle_heel}
    if piece not in builders:
        raise ValueError(f"모르는 피스: {piece} (leg/crown/heel)")
    mate = verify_knuckle_joints(spec)
    if not mate["ok"]:
        raise ValueError(f"조인트 물림 실패: {mate['problems']}")
    built = builders[piece](spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    return built["mesh"].to_stl_binary(f"steering knuckle {piece}")



# 펜더와셔 외경 [mm] — M6 좌면이 모자랄 때의 처방(D-31). 구 너클 킹핀이 썼고,
# 새 너클은 M12 표준와셔로 충분하지만 상수는 다른 부품 처방을 위해 남긴다.
WASHER_FENDER_OD = 25.0


# ═════════════════════════════════════════════════════════════════════════
# 부품 6 — 스티어링 암 (타이로드 링크) + 애커먼 기하
# ═════════════════════════════════════════════════════════════════════════
#
# 역할: 핸들 쪽 힘을 타이로드로 너클에 전달하는 **축력 링크**.
#   인장일 땐 순단면·지압, 압축일 땐 **좌굴**이 지배한다.
#
# ⚠️ 타이로드 자체(긴 봉)는 강재 로드엔드+봉을 사라. 이 부품은
#   너클/핸들에 볼트로 붙는 짧은 암 판이다.

def ackermann(wheelbase: float, track: float, steer_outer_deg: float) -> dict:
    """애커먼 조향 기하.

    이상 조건: 두 앞바퀴 축 연장선이 뒷축 위 한 점에서 만난다.
        cot(δ_내) = cot(δ_외) − track/wheelbase
    반환: 내측 바퀴 각도, 회전 반경(뒷축 중심 기준).
    """
    if wheelbase <= 0 or track < 0:
        raise ValueError("휠베이스는 양수, 트랙은 0 이상")
    if not (0 < steer_outer_deg < 60):
        raise ValueError("외측 조향각은 0–60°")
    do = math.radians(steer_outer_deg)
    cot_i = 1.0 / math.tan(do) - track / wheelbase
    if cot_i <= 0:
        raise ValueError("조향각이 너무 크다 — 이 트랙/휠베이스로는 기하가 안 나온다")
    di = math.atan(1.0 / cot_i)
    # 회전 반경: 뒷축 중심에서 외측 전륜까지
    R_center = wheelbase / math.tan(do) + track / 2.0
    return {"inner_deg": math.degrees(di), "outer_deg": steer_outer_deg,
            "turn_radius": R_center,
            "note": "이상 애커먼. 실차는 60–80 % 애커먼을 쓰기도 하나 "
                    "저속 차량은 100 % 가 타이어 끌림이 없다"}


def steering_arm(force: float = None,
                 load: float = None, scrub: float = 20.0, arm_r: float = 40.0,
                 length: float = 60.0, bolt: str = "M5",
                 thickness: float = None, width: float = None,
                 layer_h: float = 0.2, dynamic: bool = True) -> dict:
    """스티어링 암 치수 유도 + 구조 검사.

    force : 타이로드 축력 [N]. None → 킹핀 모멘트에서 유도:
            F = μ·W·scrub / arm_r  (정지 조향이 최악 — 구르면 훨씬 작다)
    load  : **이 휠 1개가 받는 수직 하중** [N]. None → `calc.load_cases()` 최악.
            ⚠️ 이전 기본값 245.25 = 490.5÷2 는 헌법값을 차량 총하중으로 오해한 것이다
            (`DEFECTS_LOG` D-16).
    length: 볼트 구멍 중심간 거리 [mm]
    """
    import tpu as _tpu
    if bolt not in calc.BOLT:
        raise ValueError(f"모르는 볼트: {bolt}")
    if length <= 0:
        raise ValueError("길이는 양수")

    dyn = calc.DYN_FACTOR if dynamic else 1.0
    basis = []
    if load is None:
        # **지속 최악**을 받는다. `worst` 는 bump(= 정적 × DYN)라 아래에서
        # DYN 을 또 곱하면 정적의 4배가 된다 — 실제로 그랬다(D-48).
        load = calc.load_cases()["worst_sustained"]["N"]
    if force is None:
        force = _tpu.MU_DEMAND * load * scrub / arm_r
        _note(basis, "force", round(force, 1),
              f"정지 조향 킹핀 모멘트 μ{_tpu.MU_DEMAND}·W{load:g}·scrub{scrub:g} "
              f"÷ 암반경 {arm_r:g}",
              "⚠️ 정지 풀조향 최악 가정. μ 는 캐스팅 PU 이식")
    F = force * dyn

    b = calc.BOLT[bolt]
    D = b["hole"]
    auto_w = width is None
    if auto_w:
        width = math.ceil(6.0 * D)
        _note(basis, "width", width, "구멍의 6배", "W/D ≥ 6")

    auto_t = thickness is None
    if auto_t:
        # 지압과 좌굴 중 큰 쪽. 좌굴: P_cr = π²·E_c·(w·t³/12)/L² ≥ 2F
        # **목표 안전율까지** 키운다 — 합격선에 딱 붙이지 않는다(D-44).
        # 지압은 t 에 반비례하므로 목표 배수를 그대로 곱하면 된다.
        t_bear = (F / (data.CREEP["limit"] * b["d"])) * calc.SIZING_SF_TARGET
        # 좌굴은 P_cr ∝ t³ 이라 세제곱근으로 들어간다.
        t_buck = (2.0 * F * length ** 2 * 12.0 /
                  (math.pi ** 2 * data.E_COMPRESSIVE * width)) ** (1.0 / 3.0)
        thickness = max(3.0, math.ceil(max(t_bear, t_buck) * 10) / 10)
        _note(basis, "thickness", thickness,
              f"지압 필요 {t_bear:.1f}(목표 SF {calc.SIZING_SF_TARGET:g} 포함) / "
              f"좌굴 필요 {t_buck:.1f} mm 중 큰 쪽 (최소 3)",
              "좌굴은 압축 E 1370.2 · 양단 핀 · SF 2")

    chk = check_steering_arm(F, length, width, thickness, bolt)
    hole = calc.hole_size(bolt, layer_h)
    # 이 부품에는 geom 채널이 없어서 여기서 만든다 — 경고를 버리지 않는다(D-39).
    geom_arm = _collect_warn([], hole)
    total_l = length + 6.0 * D

    return {
        "part": "steering_arm",
        "geometry_warn": geom_arm,
        "input": {"force": force, "length": length, "bolt": bolt,
                  "scrub": scrub, "arm_r": arm_r,   # 조향 기하 — 너클과 계약 대조
                  "dynamic": dynamic},
        "dims": {"total_l": total_l, "width": width, "thickness": thickness,
                 "hole_span": length, "hole_model_d": hole["model"]},
        "loads": {"F_eff": F},
        "check": chk,
        "auto_thickness": auto_t,
        "basis": basis,
        "buy": [f"{bolt} 볼트 ×2 + 나일론 록너트 ×2 (회전 조인트 — 꽉 조이지 마라)",
                f"타이로드: {bolt} 로드엔드 ×2 + 강봉 — 구매. PLA 긴 봉 금지"],
        "print_note": "눕혀 출력. 볼트축 ⊥ 층",
    }


def check_steering_arm(F, length, width, thickness, bolt, edge=None) -> dict:
    """암 검사 — 순단면 · 지압 · **구멍 첨두** · 좌굴(압축 대비).

    이 부품은 **순수 축력 링크**라 하중 전부가 두 핀을 통해 들어오고 나간다 —
    바이패스가 0 인 **교과서적 러그**다. 그래서 구멍 첨두는 지압항만 받는다."""
    sig_allow = data.CREEP["limit"]
    b = calc.BOLT[bolt]
    net = (width - b["hole"]) * thickness
    sig_net = F / net if net > 0 else float("inf")
    sig_bear = F / (b["d"] * thickness) if thickness else float("inf")
    I_weak = width * thickness ** 3 / 12.0
    # 순수 오일러가 아니라 **세장비를 보고 고른다.** 짧은 기둥에서 오일러는
    # 도달 불가능한 임계응력을 낸다 — 휠 스포크에서 5배 과대였다(D-36).
    _col = calc.column_critical(data.E_COMPRESSIVE, I_weak, length, "pinned",
                                width * thickness)
    P_cr = _col["P_cr"]
    sf_buck = P_cr / F if F else float("inf")

    def item(key, value, lim, desc, higher=False):
        okv = value >= lim if higher else value <= lim
        sf = (value / lim) if higher else (lim / value if value else float("inf"))
        st = "ok" if okv else "bad"
        if st == "ok" and sf < calc.SIZING_SF_TARGET:
            st = "warn"
        return {"name": key, "value": value, "limit": lim,
                "unit": "배" if higher else "MPa",
                "pass": okv, "state": st, "sf": sf, "desc": desc}

    tests = [
        item("순단면", sig_net, sig_allow, f"F {F:.0f} ÷ 순단면 {net:.0f} mm²"),
        item("볼트 지압", sig_bear, sig_allow, f"F ÷ ({b['d']:g}×{thickness:g})"),
        item("좌굴 안전율 (압축 방향)", sf_buck, 2.0,
             f"P_cr {P_cr:.0f} N — 타이로드는 밀 때도 있다. 약축 좌굴, 압축 E",
             higher=True),
    ]

    edge = E_D_MIN * b["hole"] if edge is None else edge
    pk = calc.hole_peak(F, 0.0, b["hole"], width, thickness, edge)
    st = "ok" if pk["pass"] else "bad"
    if st == "ok" and pk["sf"] < 1.2:
        st = "warn"
    tests.append({
        "name": "구멍 첨두 (지압)", "value": pk["peak"], "limit": pk["limit"],
        "unit": "MPa", "pass": pk["pass"], "state": st, "sf": pk["sf"],
        "desc": f"Kt_pin {pk['kt_pin']:.2f} × 지압 {pk['sigma_bearing']:.2f}. "
                f"e/D {pk['e_over_D']:.2f} · d/W {pk['d_over_W']:.3f}. "
                f"바이패스 0 — 축력 링크라 하중이 전부 핀을 지난다. "
                f"첨두는 파단 기준({calc.YIELD_MIN:g})"})
    return {"pass": all(t["pass"] for t in tests), "tests": tests,
            "P_cr": P_cr, "sigma_net": sig_net, "sigma_bear": sig_bear,
            "hole_peak": pk}


def build_steering_arm(spec: dict) -> dict:
    d = spec["dims"]
    L, Wd, t = d["total_l"], d["width"], d["thickness"]
    e = (L - d["hole_span"]) / 2
    outer = [(0, -Wd / 2), (L, -Wd / 2), (L, Wd / 2), (0, Wd / 2)]
    holes = [M.circle_poly(e, 0, d["hole_model_d"] / 2, ccw=False),
             M.circle_poly(e + d["hole_span"], 0, d["hole_model_d"] / 2, ccw=False)]
    m = M.Mesh()
    M.plate(m, outer, holes, 0, t)
    c = m.check()
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"]},
            "bbox": {"x": L, "y": Wd, "z": t}}


def steering_arm_stl(spec: dict) -> bytes:
    built = build_steering_arm(spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    return built["mesh"].to_stl_binary(f"steering arm L{spec['dims']['hole_span']:g}")


# ═════════════════════════════════════════════════════════════════════════
# 부품 7 — 핸들 허브
# ═════════════════════════════════════════════════════════════════════════
#
# 핸들 토크는 사람 팔힘이다: 양손 50 N × 핸들 반폭 200 mm ≈ 20 N·m.
# **PLA D컷 상한(수 N·m)을 한참 넘는다** — hub_coupler 가 자동으로
# 강재 플랜지 모드를 처방한다. 이 함수는 그 래퍼 + 핸들 전용 안내다.

def handlebar_hub(column_d: float = 12.0,
                  hand_force: float = 50.0, half_width: float = 200.0,
                  bolt: str = "M5", n_bolts: int = 4,
                  layer_h: float = 0.2) -> dict:
    """핸들 허브 — 조향 칼럼에 핸들바를 붙인다.

    hand_force : 한 손 힘 [N]. ⚠️근거없음(관행 50 N)
    half_width : 핸들 반폭 [mm]
    """
    torque = hand_force * half_width * 2         # 양손 짝힘
    spec = hub_coupler(shaft_d=column_d, torque=torque, bolt=bolt,
                       n_bolts=n_bolts, layer_h=layer_h)
    spec["part"] = "handlebar_hub"
    spec["input"]["hand_force"] = hand_force
    spec["input"]["half_width"] = half_width
    spec["basis"].append({"key": "torque", "value": torque,
                          "why": f"양손 {hand_force:g} N × 반폭 {half_width:g} mm × 2",
                          "src": "⚠️ 손힘 50 N 은 관행 — 근거없음"})
    if spec["mode"]["kind"] == "steel_flange":
        spec["buy"].insert(0, "권장: 자전거/킥보드용 강재 스템 클램프를 사서 "
                              "칼럼에 물리고, 이 PLA 판은 스템에 볼트로")
    return spec


# ═════════════════════════════════════════════════════════════════════════
# 부품 8 — 브레이크: 자전거 디스크 어댑터
# ═════════════════════════════════════════════════════════════════════════
#
# 판단: **브레이크 시스템 전체(디스크 로터 + 캘리퍼 + 레버 + 케이블)는
#       자전거용을 사서 쓴다.** 검증된 양산품이고, 마찰재를 PLA 근처에서
#       자작하는 것은 발열·마모 데이터가 전무해 정당화가 안 된다.
#       PLA 가 맡는 것은 **로터를 휠 허브에 붙이는 어댑터 판** 하나다.
#
#   자전거 로터 규격 (ISO 6볼트): BCD 44 mm, M5 ×6 — 국제 표준.
#
# 하중 경로:  캘리퍼 → 로터 → (6×M5, BCD44) → PLA 어댑터 → (n볼트) → 휠 허브
#
# 브레이크 토크 상한 = 바퀴가 잠기는 토크 = μ_타이어·W·R_휠.
# 그 이상은 어차피 못 쓴다 — 이걸 설계 토크로 잡는 게 물리적 상한이다.

ISO_ROTOR_BCD = 44.0        # mm — 국제 표준 6볼트
ISO_ROTOR_BOLT = "M5"
ISO_ROTOR_N = 6

# 정지 에너지 검토용
PLA_CP = 1800.0             # J/(kg·K) — PLA 비열(문헌 통상값 1200–2100의 중간)
                            # ⚠️근거 등급 낮음. 단발 정지 검토에만 쓴다


def disc_adapter(wheel_load: float = calc.DESIGN_LOAD_N, wheel_od: float = 200.0,
                 hub_bolt: str = "M5", n_hub_bolts: int = 4,
                 hub_bcd: float = None,
                 thickness: float = None,
                 bore_d: float = 20.0,
                 mu_tire: float = None,
                 layer_h: float = 0.2, dynamic: bool = True) -> dict:
    """자전거 디스크 로터(ISO 6볼트)를 휠 허브에 붙이는 어댑터.

    설계 토크 = 바퀴 잠김 토크 μ·W·R — 물리적 상한이라 이보다 센 제동은 없다.
    mu_tire : None → tpu.MU_DEMAND(0.57, 보수 상한)
    """
    import tpu as _tpu
    if hub_bolt not in calc.BOLT:
        raise ValueError(f"모르는 볼트: {hub_bolt}")
    if wheel_load <= 0 or wheel_od <= 0:
        raise ValueError("하중·외경은 양수")

    mu = _tpu.MU_DEMAND if mu_tire is None else mu_tire
    dyn = calc.DYN_FACTOR if dynamic else 1.0
    T = mu * wheel_load * (wheel_od / 2.0) * dyn      # N·mm
    basis = []
    _note(basis, "torque", round(T, 0),
          f"바퀴 잠김 토크 μ{mu:g}·W{wheel_load:g}·R{wheel_od / 2:g} × 동하중 {dyn:g}",
          "물리적 상한 — 이보다 센 제동은 바퀴가 잠겨서 불가능")

    rb = calc.BOLT[ISO_ROTOR_BOLT]
    hb = calc.BOLT[hub_bolt]

    if hub_bcd is None:
        hub_bcd = round(ISO_ROTOR_BCD + 6.0 * max(rb["hole"], hb["hole"]) * 2, 0)
        _note(basis, "hub_bcd", hub_bcd, "로터 BCD + 양쪽 e/D 여유",
              "배치 규칙 e/D ≥ 3")

    # 두께 — 로터 볼트 지압이 지배 (BCD 가 작아서 힘이 세다)
    F_rotor = T / (ISO_ROTOR_BCD / 2.0 * ISO_ROTOR_N)
    F_hub = T / (hub_bcd / 2.0 * n_hub_bolts)
    auto_t = thickness is None
    if auto_t:
        t_r = F_rotor / (data.CREEP["limit"] * rb["d"])
        t_h = F_hub / (data.CREEP["limit"] * hb["d"])
        # 목표 안전율까지 키운다 — 지압은 t 에 반비례한다(D-44).
        t_r *= calc.SIZING_SF_TARGET
        t_h *= calc.SIZING_SF_TARGET
        thickness = max(4.0, math.ceil(max(t_r, t_h) * 10) / 10)
        _note(basis, "thickness", thickness,
              f"로터볼트 지압 필요 {t_r:.1f} / 허브볼트 {t_h:.1f} mm 중 큰 쪽 (최소 4)",
              "σ = F/(d·t) ≤ 10 MPa")

    od = hub_bcd + 6.0 * hb["hole"]

    chk = check_disc_adapter(T, thickness, hub_bolt, n_hub_bolts, hub_bcd)

    hole_r = calc.hole_size(ISO_ROTOR_BOLT, layer_h)
    hole_h = calc.hole_size(hub_bolt, layer_h)
    geom = []
    _collect_warn(geom, hole_r, hole_h)
    if bore_d / 2 + 3 * rb["hole"] > ISO_ROTOR_BCD / 2:
        geom.append(f"축 구멍 {bore_d:g} 가 로터 BCD 44 에 너무 가깝다 — "
                    f"e/D ≥ 3 이 안 나온다. 축 {ISO_ROTOR_BCD - 6 * rb['hole']:.0f} mm 이하 권장")

    return {
        "part": "disc_adapter",
        "input": {"wheel_load": wheel_load, "wheel_od": wheel_od,
                  "hub_bolt": hub_bolt, "n_hub_bolts": n_hub_bolts,
                  "mu": mu, "dynamic": dynamic},
        "dims": {"od": od, "thickness": thickness, "bore_d": bore_d,
                 "rotor_bcd": ISO_ROTOR_BCD, "rotor_hole_d": hole_r["model"],
                 "hub_bcd": hub_bcd, "hub_hole_d": hole_h["model"],
                 "n_hub_bolts": n_hub_bolts},
        "loads": {"torque_eff": T, "F_rotor_bolt": F_rotor, "F_hub_bolt": F_hub},
        "check": chk,
        "geometry_warn": geom,
        "auto_thickness": auto_t,
        "basis": basis,
        "buy": ["자전거 디스크 로터 160 mm (ISO 6볼트) ×1",
                "자전거 기계식 캘리퍼 + 레버 + 케이블 세트 ×1 — **마운트는 프레임 쪽**",
                f"M5 ×{ISO_ROTOR_N} (로터, 로터 부속 볼트 사용 가능)",
                f"{hub_bolt} ×{n_hub_bolts} + 너트 + 와셔 (허브 쪽)"],
        "print_note": "눕혀 출력. 볼트축 ⊥ 층. "
                      "⚠️ 로터 발열이 어댑터로 전도된다 — 아래 brake_energy 참조",
    }


def check_disc_adapter(T, thickness, hub_bolt, n_hub_bolts, hub_bcd) -> dict:
    sig_allow = data.CREEP["limit"]
    rb = calc.BOLT[ISO_ROTOR_BOLT]
    hb = calc.BOLT[hub_bolt]
    F_rotor = T / (ISO_ROTOR_BCD / 2.0 * ISO_ROTOR_N)
    F_hub = T / (hub_bcd / 2.0 * n_hub_bolts)
    sig_r = F_rotor / (rb["d"] * thickness) if thickness else float("inf")
    sig_h = F_hub / (hb["d"] * thickness) if thickness else float("inf")

    def item(key, value, lim, desc):
        okv = value <= lim
        sf = lim / value if value else float("inf")
        st = "ok" if okv else "bad"
        if st == "ok" and sf < calc.SIZING_SF_TARGET:
            st = "warn"
        return {"name": key, "value": value, "limit": lim, "unit": "MPa",
                "pass": okv, "state": st, "sf": sf, "desc": desc}

    tests = [
        item("로터볼트 지압 (BCD44)", sig_r, sig_allow,
             f"볼트 1개 {F_rotor:.0f} N ÷ ({rb['d']:g}×{thickness:g}). "
             f"BCD 가 작아 힘이 세다 — 이게 두께를 정한다"),
        item("허브볼트 지압", sig_h, sig_allow,
             f"볼트 1개 {F_hub:.0f} N ÷ ({hb['d']:g}×{thickness:g})"),
    ]
    return {"pass": all(t["pass"] for t in tests), "tests": tests,
            "F_rotor": F_rotor, "F_hub": F_hub}


def brake_energy(mass_kg: float = 100.0, v: float = 4.0,
                 n_wheels_braked: int = 2,
                 adapter_mass_g: float = 60.0) -> dict:
    """단발 정지 에너지 검토 — 어댑터가 녹는가.

    운동에너지가 전부 로터 마찰열이 된다. 로터(강재)가 대부분 흡수하지만
    **연속 끌기 제동(내리막)은 로터가 200 °C 를 넘고 그 열이 볼트를 타고
    PLA 어댑터로 온다** — 이건 계산으로 못 막는다. 운용 규칙으로 막아라.
    """
    if mass_kg <= 0 or v < 0 or n_wheels_braked < 1:
        raise ValueError("질량·속도·바퀴 수 확인")
    E = 0.5 * mass_kg * v * v / n_wheels_braked      # J/바퀴
    # 최악: 에너지의 20 % 가 어댑터로 전도된다고 가정 (⚠️완전 임의 —
    # 실제 로터/패드가 대부분 흡수. 상한 검토용)
    frac = 0.20
    dT = E * frac / (adapter_mass_g / 1000.0 * PLA_CP)
    return {"E_per_wheel": E, "dT_adapter_worst": dT,
            "assumed_fraction": frac,
            "pass_single": dT < 20.0,
            "warn": ["전도 분율 20 % 는 ⚠️완전 임의(상한 검토용). "
                     "실제 단발 정지는 로터가 흡수한다",
                     "**연속 끌기 제동 금지** — 내리막에서 잡고 내려오면 "
                     "로터 수백 °C, PLA Tg 60 °C. 짧게 끊어 잡아라",
                     "PLA 비열 1800 J/kgK 는 통상값(근거 등급 낮음)"],
            "note": f"단발 {v:g} m/s 정지: 바퀴당 {E:.0f} J, "
                    f"최악 가정에도 어댑터 +{dT:.1f} K"}


def build_disc_adapter(spec: dict) -> dict:
    d = spec["dims"]
    outer = M.circle_poly(0, 0, d["od"] / 2)
    holes = [M.circle_poly(0, 0, d["bore_d"] / 2, ccw=False)]
    for i in range(ISO_ROTOR_N):
        a = 2 * math.pi * i / ISO_ROTOR_N
        holes.append(M.circle_poly(ISO_ROTOR_BCD / 2 * math.cos(a),
                                   ISO_ROTOR_BCD / 2 * math.sin(a),
                                   d["rotor_hole_d"] / 2, ccw=False))
    for i in range(int(d["n_hub_bolts"])):
        a = 2 * math.pi * (i + 0.5) / d["n_hub_bolts"]     # 로터 볼트와 엇갈리게
        holes.append(M.circle_poly(d["hub_bcd"] / 2 * math.cos(a),
                                   d["hub_bcd"] / 2 * math.sin(a),
                                   d["hub_hole_d"] / 2, ccw=False))
    m = M.Mesh()
    M.plate(m, outer, holes, 0, d["thickness"])
    c = m.check()
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"]},
            "bbox": {"x": d["od"], "y": d["od"], "z": d["thickness"]}}


def disc_adapter_stl(spec: dict) -> bytes:
    built = build_disc_adapter(spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    return built["mesh"].to_stl_binary("disc adapter ISO6 BCD44")
