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
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"]},
            "bbox": {"x": d["d_tip"], "y": d["d_tip"], "z": d["face_w"]}}


def spur_gear_stl(spec: dict) -> bytes:
    built = build_spur_gear(spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    return built["mesh"].to_stl_binary(
        f"spur gear m{spec['input']['module']:g} z{spec['input']['z']}")


# ═════════════════════════════════════════════════════════════════════════
# 부품 5 — 조향 너클  ⚠️ 이 차에서 가장 위험한 부품
# ═════════════════════════════════════════════════════════════════════════
#
# 역할: 킹핀(조향축)을 중심으로 돌며, 스터브 액슬(휠 축)을 물고,
#       스티어링 암의 힘을 받는다.
#
#   프레임 ──킹핀 볼트── [너클 판] ──액슬 볼트── 휠(베어링)
#                           │
#                       스티어링 암 볼트 ×2
#
# 형상: **수평 판 1장** (2.5D, 눕혀 출력 — 모든 볼트축 ⊥ 층).
#   킹핀 구멍 ←― arm ―→ 액슬 구멍.  암 볼트 구멍 2개는 킹핀 옆.
#
# 하중 (전부 액슬 구멍에 걸린다):
#   ① 수직 W (휠하중) — 판이 눕혀 있으므로 **약축 굽힘** ← 이게 지배한다
#   ② 제동 F = μ·W — 판면 안 방향, **강축 굽힘**
#   ③ 지압 — 킹핀·액슬 구멍
#
# ⚠️ 축(액슬)은 **강재 볼트를 사서** 쓴다. PLA 축은 논외다.
#   너클은 그 볼트를 물고 있는 판일 뿐이다.

def steering_knuckle(load: float = None,
                     arm: float = 40.0,
                     axle_bolt: str = "M12", kingpin_bolt: str = "M6",
                     arm_bolt: str = "M4",
                     mu_brake: float = None,
                     thickness: float = None, height: float = None,
                     layer_h: float = 0.2, dynamic: bool = True,
                     hours: float = 3.0, aging_h: float = 5.0) -> dict:
    """조향 너클 치수 유도 + 구조 검사.

    load : **이 휠 1개가 받는 수직 하중** [N]. None → `calc.load_cases()` 의
           최악 케이스(범프)를 쓴다.

    ⚠️ 2026-08-15 정정 (`DEFECTS_LOG` D-16): 이전 기본값은 **245.25 N = 490.5 ÷ 2** 였고
    독스트링이 "앞 2륜이면 총하중의 앞축 분담 ÷ 2" 라고 적혀 있었다. 그러나 헌법값
    490.5 N 은 **휠 1개당**이다(HANDOFF §1-4). 즉 이 부품은 실제 하중의 **절반**으로
    설계돼 있었고, 최악 케이스(범프 981 N)를 걸면 σ 28.87 MPa 로 **허용치의 2.9배**였다.
    arm  : 킹핀 축 ↔ 액슬 축 거리 [mm] (스크럽 반경 성분 포함)
    mu_brake : 제동 마찰계수. None → tpu 모듈의 건조 하한 0.24 를 쓰되
               **수요 산정은 상한 0.57** (보수 — 제동력은 클수록 불리)
    """
    import tpu as _tpu
    if load is None:
        # **지속 최악**을 받는다. `worst` 는 bump(= 정적 × DYN)라 아래에서
        # DYN 을 또 곱하면 정적의 4배가 된다 — 실제로 그랬다(D-48).
        load = calc.load_cases()["worst_sustained"]["N"]
    if load <= 0 or arm <= 0:
        raise ValueError("하중·암 길이는 양수")
    for b_ in (axle_bolt, kingpin_bolt, arm_bolt):
        if b_ not in calc.BOLT:
            raise ValueError(f"모르는 볼트: {b_}")

    mu = _tpu.MU_DEMAND if mu_brake is None else mu_brake
    dyn = calc.DYN_FACTOR if dynamic else 1.0
    W = load * dyn
    F_brake = mu * load * dyn        # 제동 수요 상한

    ab = calc.BOLT[axle_bolt]
    kb = calc.BOLT[kingpin_bolt]
    basis = []
    _note(basis, "mu", mu, "제동 수요 산정용 마찰 상한",
          "⚠️ 40A 캐스팅 PU 실측(μs/μk 반영 0.57) 이식 — tpu.MU_DEMAND")

    # 판 높이 — 구멍 지름의 6배(순단면 W/D ≥ 6)와 e/D ≥ 3 을 만족
    Dmax = max(ab["hole"], kb["hole"])
    auto_h = height is None
    if auto_h:
        height = math.ceil(6.0 * Dmax)
        _note(basis, "height", height, "최대 구멍의 6배",
              "W/D ≥ 6 (ASTM D5961 §2.1)")

    auto_t = thickness is None
    if auto_t:
        thickness = _size_knuckle_t(W, F_brake, arm, height,
                                    axle_bolt, kingpin_bolt)
        _note(basis, "thickness", thickness,
              f"수직 {W:.0f} N(약축)·제동 {F_brake:.0f} N(강축) 굽힘과 "
              f"지압을 전부 통과하는 최소 두께",
              "약축 굽힘이 지배한다 — 눕혀 출력하는 대가")

    chk = check_knuckle(W, F_brake, arm, height, thickness,
                        axle_bolt, kingpin_bolt, hours, aging_h)

    # 전장 = 킹핀 e + arm + 액슬 e
    e_k = E_D_MIN * kb["hole"]
    e_a = E_D_MIN * ab["hole"]
    total_l = e_k + arm + e_a

    hole_a = calc.hole_size(axle_bolt, layer_h)
    hole_k = calc.hole_size(kingpin_bolt, layer_h)
    hole_m = calc.hole_size(arm_bolt, layer_h)

    geom = []
    _collect_warn(geom, hole_a, hole_k, hole_m)
    if arm < e_k + e_a:
        geom.append(f"암 {arm:g} mm 가 너무 짧다 — 구멍 여유(e/D)만으로 "
                    f"{e_k + e_a:.0f} mm 가 필요하다")

    return {
        "part": "steering_knuckle",
        "input": {"load": load, "arm": arm, "axle_bolt": axle_bolt,
                  "kingpin_bolt": kingpin_bolt, "arm_bolt": arm_bolt,
                  "mu": mu, "dynamic": dynamic},
        "dims": {"total_l": total_l, "height": height, "thickness": thickness,
                 "arm": arm, "e_kingpin": e_k, "e_axle": e_a,
                 "axle_hole_d": hole_a["model"], "kingpin_hole_d": hole_k["model"],
                 "arm_hole_d": hole_m["model"]},
        "loads": {"W_eff": W, "F_brake": F_brake},
        "check": chk,
        "geometry_warn": geom,
        "auto_thickness": auto_t,
        "basis": basis,
        "buy": [f"{axle_bolt} 스터브 축볼트 ×1 — **강재 8.8급 필수, PLA 축 금지**. "
                f"생크 ⌀12. "
                f"길이 ≥ 너클 {thickness:.0f} + 휠폭 40 + 와셔·너트 ~18 ≈ "
                f"**{thickness + 58:.0f} mm** (생크가 그 길이만큼 나사 없이 "
                f"나와야 한다 — 부분나사). 6001 내륜(⌀12)이 생크에 직결(D-61 해결)",
                "베어링 6001 ×2 (전륜 허브 압입 — 보어 28 휠 변형)",
                "내륜 간격튜브 강재 ⌀12(내) × 길이 = 휠폭 40 − 2×베어링폭 8 = "
                "**24 mm** ×1 — 내륜끼리만 눌리게 한다(없으면 조이는 순간 "
                "베어링이 브레이크가 된다)",
                f"{kingpin_bolt} 볼트(킹핀) ×1 + 나일론 록너트",
                f"{arm_bolt} 볼트 ×2 (스티어링 암)",
                f"**펜더와셔 {kingpin_bolt}×⌀{WASHER_FENDER_OD:g} ×2** — 킹핀 "
                f"양면. **표준와셔 금지**(M6 표준 ⌀12 는 좌면압 2.5배 초과, D-31)",
                f"{axle_bolt} 와셔 ×2 (액슬 양면) — **표준(⌀24)으로 충분**: "
                f"M12 좌면이 넓어 5.97 MPa ≤ 10 (D-61 개선의 부수효과)",
                "와셔 각 볼트 양면(암 볼트는 표준와셔로 충분)"],
        "print_note": "눕혀 출력(볼트축 전부 ⊥ 층). 약축 굽힘이 이 배치의 "
                      "대가다 — 두께가 그만큼 두꺼워졌다",
        "assembly_note": "좌우 대칭 2개 필요 — 같은 STL 을 뒤집어 쓰면 된다. "
                         "킹핀은 나일론 록너트로, 회전이 부드럽되 유격 없게",
    }


def _size_knuckle_t(W, F_brake, arm, height, axle_bolt, kingpin_bolt,
                    lo=3.0, hi=60.0) -> float:
    def ok(t):
        c = check_knuckle(W, F_brake, arm, height, t, axle_bolt, kingpin_bolt,
                          3.0, 5.0, sized=True)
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


def pk_fmt(v):
    return f"{v:.2f}"


# 펜더와셔 외경 [mm]. 표준와셔(M6 ⌀12)로는 볼트축 하중의 좌면압이 허용치를
# **2.5배** 넘는다(D-31). 최소 필요 ⌀17.1 인데 ⌀25 를 쓴다 — 펜더와셔는 싸고
# 흔하며, 사람이 타는 하중경로에서 SF 1.4 는 얇다(⌀20 이면 SF 1.43, ⌀25 는 2.33).
WASHER_FENDER_OD = 25.0


def check_knuckle(W, F_brake, arm, height, thickness,
                  axle_bolt, kingpin_bolt, hours, aging_h,
                  e_kingpin=None, e_axle=None,
                  washer_od_kingpin=None, washer_od_axle=None,
                  sized=False) -> dict:
    """너클 구조 검사. W·F_brake 는 동하중 배수 포함.

    킹핀 단면(구멍 뺀 순단면)이 외팔보 뿌리다.
      약축(수직 W):  σ = M/(S_weak),  S_weak = (h_net·t²)/6,  M = W·arm
      강축(제동):    σ = M/(S_strong), S_strong = (t·h_net²)/6, M = F·arm
      결합:          σ_sum = σ_약축 + σ_강축 ≤ 10 (선형 중첩)
    지압: 액슬 W/(d·t), 킹핀 (W+F 합력)/(d·t)
    """
    sig_allow = data.CREEP["limit"]
    ab = calc.BOLT[axle_bolt]
    kb = calc.BOLT[kingpin_bolt]

    h_net = height - kb["hole"]                  # 킹핀 구멍 뺀 순높이
    if h_net <= 0 or thickness <= 0:
        raise ValueError("치수가 성립하지 않는다")
    # 연단거리 기본값 — 인터페이스 계약의 e/D ≥ 3 을 못 받았을 때만 쓴다.
    e_kingpin = E_D_MIN * kb["hole"] if e_kingpin is None else e_kingpin
    e_axle = E_D_MIN * ab["hole"] if e_axle is None else e_axle
    washer_od_kingpin = WASHER_FENDER_OD if washer_od_kingpin is None \
        else washer_od_kingpin
    washer_od_axle = WASHER_FENDER_OD if washer_od_axle is None else washer_od_axle

    M_w = W * arm
    M_b = F_brake * arm
    S_weak = h_net * thickness ** 2 / 6.0
    S_strong = thickness * h_net ** 2 / 6.0
    # **깊은 부재 보정** — 이 외팔보는 L/h 가 1 근처라 보이론이 성립하는
    # 영역이 아니다(D-37). 약축은 두께가, 강축은 높이가 단면 깊이다.
    #   arm 40 / 두께 52.1 → L/h 0.77 → ×1.056
    #   arm 40 / 높이 40   → L/h 1.00 → ×1.033
    # 자체 평면응력 CST 실측이고, L/h=10 에서 1.004 가 나와 방법이 검증된다.
    f_deep_w = calc.deep_beam_factor(arm, thickness)
    f_deep_b = calc.deep_beam_factor(arm, height)
    sig_w = M_w / S_weak * f_deep_w
    sig_b = M_b / S_strong * f_deep_b
    sig_sum = sig_w + sig_b

    R_king = math.hypot(W, F_brake)              # 킹핀 반력 합력
    sig_bear_a = W / (ab["d"] * thickness)
    sig_bear_k = R_king / (kb["d"] * thickness)

    def item(key, value, lim, desc, sizing=True):
        okv = value <= lim
        sf = lim / value if value else float("inf")
        st = "ok" if okv else "bad"
        if st == "ok" and sf < calc.SIZING_SF_TARGET:
            st = "warn"
        return {"name": key, "value": value, "limit": lim, "unit": "MPa",
                "pass": okv, "state": st, "sf": sf, "desc": desc,
                "sizing": sizing}

    tests = [
        item("결합 굽힘 (약축+강축)", sig_sum, sig_allow,
             f"약축(수직) {sig_w:.2f} + 강축(제동) {sig_b:.2f}. "
             f"M_w = {M_w:.0f}, M_b = {M_b:.0f} N·mm, 순높이 {h_net:.1f}. "
             f"눕혀 출력이라 수직하중이 약축을 때린다 — 이게 두께를 정한다"),
        item("액슬 지압", sig_bear_a, sig_allow,
             f"W {W:.0f} N ÷ ({ab['d']:g} × {thickness:g})"),
        item("킹핀 지압 (합력)", sig_bear_k, sig_allow,
             f"√(W²+F²) = {R_king:.0f} N ÷ ({kb['d']:g} × {thickness:g})"),
    ]

    # 구멍 응력집중 — 2026-08-15 신설(D-22 → D-26). 그 전까지 전 부품이
    # 순단면만 쓰고 **응력집중을 한 번도 곱하지 않았다.**
    #   킹핀 구멍: 지압(킹핀 볼트가 전달) + 바이패스(약축 굽힘이 지나감)
    #   액슬 구멍: 지압만 — 외팔보 끝이라 굽힘 모멘트가 0 이다
    # 강축(제동) 굽힘은 **구멍이 중립축에 있어** 구멍 가장자리 공칭이 외단
    # 첨두의 d/height 배(여기선 ~17 %)뿐이다. 게다가 코드가 쓰는 S_strong 은
    # 정확 순단면계수보다 1.4배 보수라 그 몫을 이미 덮는다 — 그래서 안 더한다.
    # 와셔 좌면 — **볼트축 방향 하중은 구멍 벽이 아니라 좌면이 받는다.**
    #
    # 눕혀 출력이라 두 구멍 축이 모두 두께(수직) 방향이다. 수직하중 W 는 그
    # 축과 **나란하므로 구멍 벽에 지압을 만들지 않는다** — 볼트를 타고 내려가
    # 와셔 좌면에서 PLA 를 누른다. 그런데 2026-08-16 이전에는 이 경로가
    # **어디에서도 검사되지 않았다.** `calc.washer_bearing` 은 있었지만
    # `calc.fastener` 가 **체결 예하중**에만 쓰고 외부 축하중에는 안 썼다.
    #
    # 실측하니 M6 표준와셔(⌀12)에서 **24.9 MPa vs 허용 10** — SF 0.40 이었다.
    # 저장소에서 가장 크게 초과한 검사다. 펜더와셔로 좌면을 넓혀 해결한다(D-31).
    #
    # ⚠️ 이 판정은 **코드 자신의 하중 모델**(W ∥ 두께 ∥ 볼트축) 위에서 성립한다.
    # 실제 조립 기하가 다르면 달라진다 — 그 기하는 사용자 소관이다(D-24).
    # 다만 모델이 2.5배 초과라고 말하는데 검사하지 않는 것은 다른 문제다.
    for _nm, _bolt, _od in (("킹핀", kingpin_bolt, washer_od_kingpin),
                            ("액슬", axle_bolt, washer_od_axle)):
        _wb = calc.washer_bearing(_bolt, W, washer_od=_od)
        _sf = sig_allow / _wb["pressure"] if _wb["pressure"] else float("inf")
        _ok = _wb["pressure"] <= sig_allow
        tests.append({
            "name": f"{_nm} 와셔 좌면 (볼트축 하중)", "value": _wb["pressure"],
            "limit": sig_allow, "unit": "MPa", "pass": _ok, "sf": _sf,
            "state": "ok" if _ok and _sf >= 1.2 else ("warn" if _ok else "bad"),
            "sizing": False,
            "desc": f"W {W:.0f} N ÷ 좌면 {_wb['A_P']:.0f} mm² (와셔 ⌀{_od:g}). "
                    f"볼트축과 나란한 하중은 구멍 벽이 아니라 **좌면**이 받는다. "
                    f"표준와셔 ⌀{calc.BOLT[_bolt]['w_od']:g} 였으면 "
                    f"{W / (math.pi / 4 * (calc.BOLT[_bolt]['w_od'] ** 2 - calc.BOLT[_bolt]['hole'] ** 2)):.1f} MPa"})

    # 층간전단 — FDM 고유의 약면. **눕혀 출력하므로 층은 두께 방향으로 쌓인다.**
    # 수직하중 W 가 평판을 가로지르는 전단력이고, 그 상보전단이 **층면 위에서**
    # 작용한다 → 층간전단이다. 제동력 F 의 전단은 높이 방향이라 층면이 아니다
    # (층내 전단) — 그래서 합력이 아니라 **W 만** 넘긴다.
    #
    # 2026-08-15 이전에는 `calc.interlaminar` 가 **휠에서만** 불렸다. 차량 부품
    # 8종은 층간전단을 한 번도 검사하지 않았다 — D-21 이 "선언만 돼 있고 어떤
    # 검사에도 안 쓰인다"를 고쳤는데 그 고침이 부품까지 오지 않았다(D-29).
    il = calc.interlaminar(W, h_net, thickness)
    tests.append({
        "name": "층간전단 (수직하중 면외)", "value": il["tau_max"],
        "limit": il["allow"], "unit": "MPa", "pass": il["pass"],
        "state": "ok" if il["pass"] and il["sf"] >= 1.2
                 else ("warn" if il["pass"] else "bad"),
        "sf": il["sf"], "sizing": True,
        "desc": f"τ = 1.5·{W:.0f}/({h_net:.1f}×{thickness:g}) — 층은 두께 방향으로 "
                f"쌓인다. 제동 전단은 층면이 아니라 층내라 안 더한다. "
                f"ILSS {il['allow']:g} (Reverte 2020, ASTM D2344)"})

    # 구멍 첨두는 **층면 안**에서 작용한다 — 후프 응력이 판 평면 방향이고 볼트축이
    # 층법선이라 그렇다. 따라서 `K_DIR_PARA`(층을 가로지를 때의 감쇄) 를 적용하지
    # 않는다. **적용하지 않는다는 것도 판단이라 여기 적어 둔다** — 침묵은 "처리됨"
    # 으로 읽힌다(D-29). 층을 가로지르는 성분은 바로 위 층간전단이 받는다.
    # 강축(제동) 굽힘도 구멍 가장자리를 지나간다. 2026-08-16 이전에는 빼면서
    # *"S_strong 이 정확 순단면계수보다 1.4배 보수라 그 몫을 이미 덮는다"* 고
    # 적었다 — **틀린 정당화다.** 그 보수는 순단면응력 ≤ 10 MPa 검사 안에 있고,
    # 누락은 첨두 ≤ 26 MPa 검사에 있다. **한 검사의 여유가 다른 검사의 부족을
    # 대신 갚지 못한다.** D-25 와 같은 부류의 오류다(D-31).
    #
    # 구멍이 중립축에 있으므로 가장자리 공칭은 외단 첨두의 d/height 배다.
    sig_b_hole = sig_b * (kb["hole"] / height)
    peak_k = calc.hole_peak(R_king, sig_w + sig_b_hole, kb["hole"], height,
                            thickness, e_kingpin)
    peak_a = calc.hole_peak(W, 0.0, ab["hole"], height, thickness, e_axle)
    for nm, pk, extra in (("킹핀 구멍 첨두 (지압+바이패스)", peak_k,
                           f"지압 {pk_fmt(peak_k['sigma_pin'])} + 바이패스 "
                           f"Kt {peak_k['kt_open_applied']:.2f}×({sig_w:.2f} 약축 + "
                           f"{sig_b_hole:.2f} 강축@구멍)"),
                          ("액슬 구멍 첨두 (지압)", peak_a,
                           f"Kt_pin {peak_a['kt_pin']:.2f} × 지압 "
                           f"{peak_a['sigma_bearing']:.2f}")):
        okv = pk["pass"]
        sf = pk["sf"]
        st = "ok" if okv else "bad"
        if st == "ok" and sf < calc.SIZING_SF_TARGET:
            st = "warn"
        tests.append({
            "name": nm, "value": pk["peak"], "limit": pk["limit"], "unit": "MPa",
            "pass": okv, "state": st, "sf": sf, "sizing": True,
            "desc": f"{extra}. e/D {pk['e_over_D']:.2f} · d/W {pk['d_over_W']:.3f}. "
                    f"첨두는 **파단** 기준(항복 하한 {calc.YIELD_MIN:g})에 댄다 — "
                    f"크리프 한계 {sig_allow:g} 은 순단면이 받는다"})

    out = {"pass": all(t["pass"] for t in tests), "tests": tests,
           "sigma_weak": sig_w, "sigma_strong": sig_b, "sigma_sum": sig_sum,
           "S_weak": S_weak, "S_strong": S_strong, "h_net": h_net,
           "R_kingpin": R_king,
           "caveat": "외팔보 뿌리 = 킹핀 순단면 가정. 결합응력은 선형 중첩. "
                     "액슬 볼트의 굽힘은 강재라 검사 대상이 아니다(전단만 확인: "
                     "M6 전단강도 ≫ 이 하중)"}
    if not sized:
        # 끝하중 외팔보: δ = W·L³/(3EI). (한때 일정모멘트 공식 ÷2 를 잘못 써서
        # 1.5배 과대였다 — 보수 방향이었지만 공식이 틀린 건 틀린 거다)
        # 전단변형 포함(Timoshenko) — 이 외팔보는 L/h < 1 이라
        # 전단이 굽힘보다 크다. 보이론만 쓰면 처짐이 절반 이하다(D-37).
        _f_sh = calc.shear_deflection_factor(arm, thickness)
        I_wk = h_net * thickness ** 3 / 12
        cr = calc.creep_deflection(
            W * arm ** 3 / (3 * calc.material(100, 3)["E"] * I_wk),
            hours, aging_h, sigma=sig_sum)
        out["creep"] = cr
        out["tests"].append(item("크리프 처짐 ≤ 두께", cr["delta_t"], thickness,
                                 f"{hours:g} h 후 액슬 끝 처짐 {cr['delta_t']:.2f} mm. "
                                 f"모델 성립 조건", sizing=False))
        out["pass"] = all(t["pass"] for t in out["tests"])
    return out


def build_knuckle(spec: dict) -> dict:
    d = spec["dims"]
    L, H, t = d["total_l"], d["height"], d["thickness"]
    e_k = d["e_kingpin"]

    outer = [(0.0, -H / 2), (L, -H / 2), (L, H / 2), (0.0, H / 2)]
    x_king = e_k
    x_axle = e_k + d["arm"]
    holes = [M.circle_poly(x_king, 0, d["kingpin_hole_d"] / 2, ccw=False),
             M.circle_poly(x_axle, 0, d["axle_hole_d"] / 2, ccw=False)]
    # 암 볼트 2개 — 킹핀 위아래 (조향축에 가깝게)
    dy = H / 2 - 1.5 * d["arm_hole_d"]
    for sy in (-1, 1):
        holes.append(M.circle_poly(x_king + 3.0 * d["arm_hole_d"], sy * dy,
                                   d["arm_hole_d"] / 2, ccw=False))

    m = M.Mesh()
    M.plate(m, outer, holes, 0, t)
    c = m.check()
    return {"mesh": m,
            "report": {"tri": len(m.f), "volume_mm3": c["volume"],
                       "mass_g": calc.mass_g(c["volume"]),
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"]},
            "bbox": {"x": L, "y": H, "z": t}}


def knuckle_stl(spec: dict) -> bytes:
    built = build_knuckle(spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    return built["mesh"].to_stl_binary(
        f"steering knuckle arm{spec['dims']['arm']:g}")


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
                 length: float = 60.0, bolt: str = "M4",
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
                  "dynamic": dynamic},
        "dims": {"total_l": total_l, "width": width, "thickness": thickness,
                 "hole_span": length, "hole_model_d": hole["model"]},
        "loads": {"F_eff": F},
        "check": chk,
        "auto_thickness": auto_t,
        "basis": basis,
        "buy": [f"{bolt} 볼트 ×2 + 나일론 록너트 ×2 (회전 조인트 — 꽉 조이지 마라)",
                "타이로드: M6 로드엔드 ×2 + 강봉 — 구매. PLA 긴 봉 금지"],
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
