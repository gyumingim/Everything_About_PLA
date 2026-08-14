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
        bolt_circle_d = round(2 * (shaft_d / 2 + 3.0 * D_hole), 0)
        _note(basis, "bolt_circle_d", bolt_circle_d,
              "축 반지름 + 3·구멍지름 의 2배",
              "배치 규칙 e/D ≥ 3 (ASTM D5961 §2.1) 을 안쪽에 적용")

    if od is None:
        # 바깥 가장자리도 e2/D ≥ 3
        od = round(bolt_circle_d + 2 * 3.0 * D_hole, 0)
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
            return all(x["pass"] for x in c["tests"] if "볼트" in x["name"])
        return c["pass"]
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
        if st == "ok" and sf < 1.2:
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
    rho = 1.24
    return {"mesh": m,
            "report": {"tri": len(m.f), "vert": len(m.v),
                       "volume_mm3": c["volume"], "mass_g": c["volume"] / 1000 * rho,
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
    ear = 3.0 * D_hole
    mount_span = body_w + 2 * ear               # 볼트 중심 간 거리
    total_w = mount_span + 2 * ear
    total_h = max(body_w, 6.0 * D_hole)         # 세로도 e/D 만족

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
        return all(t["pass"] for t in c["tests"] if t.get("sizing"))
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
        if st == "ok" and sf < 1.2:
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

    seat = M.Mesh()
    M.plate(seat, outer,
            mount_holes() + [M.circle_poly(0, 0, d["seat_bore"] / 2, ccw=False)],
            0, d["seat_t"])

    lip = M.Mesh()
    M.plate(lip, outer,
            mount_holes() + [M.circle_poly(0, 0, d["lip_bore"] / 2, ccw=False)],
            0, d["lip_t"])

    whole = M.Mesh()
    whole.concat(seat.moved(0, 0, d["lip_t"]))     # 립이 바닥(베드), 시트가 위
    whole.concat(lip)

    c = whole.check()
    rho = 1.24
    rep = {"tri": len(whole.f), "vert": len(whole.v),
           "volume_mm3": c["volume"], "mass_g": c["volume"] / 1000 * rho,
           "watertight": c["watertight"], "problems": c["problems"],
           "genus": c["genus"]}
    return {"mesh": whole, "seat": seat, "lip": lip, "report": rep,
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
                torque: float = 1000.0,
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
        t_motor = F_mbolt / (data.CREEP["limit"] * mb["d"])
        F_fbolt = F_chain / 2 if F_chain else 0.0     # 프레임 볼트 2개 가정
        t_frame = F_fbolt / (data.CREEP["limit"] * fb["d"]) if F_fbolt else 0.0
        thickness = max(4.0, math.ceil(max(t_motor, t_frame) * 10) / 10)
        _note(basis, "thickness", thickness,
              f"모터볼트 지압 필요 {t_motor:.1f} / 프레임볼트 {t_frame:.1f} mm 중 "
              f"큰 쪽, 최소 4 mm",
              "σ = F/(d·t) ≤ 10 MPa. 최소 4 mm 는 ⚠️관행")

    # 판 크기 — 패턴 + e/D 여유, 귀에 슬롯
    Dm = mb["hole"]
    Df = fb["hole"]
    core_w = pattern_square + 2 * 3.0 * Dm            # 모터 영역
    ear_w = slot_travel + 6.0 * Df                    # 슬롯 길이 + 양끝 e/D
    total_w = core_w + 2 * ear_w
    total_h = max(pattern_square + 2 * 3.0 * Dm, pilot_d + 2 * 4.0)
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
        if st == "ok" and sf < 1.2:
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
                       "mass_g": c["volume"] / 1000 * 1.24,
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
              torque: float = 1000.0,
              bore_d: float = 8.0, dcut_depth: float = None,
              layer_h: float = 0.2, dynamic: bool = True) -> dict:
    """평기어 치수 유도 + Lewis 굽힘 검사.

    module : 모듈 [mm] — 물리는 기어와 반드시 같아야 한다
    z      : 잇수
    torque : 전달 토크 [N·mm]
    face_w : 치폭 [mm]. None → Lewis 검사를 통과하는 최소값
    bore_d : 축 구멍 [mm]. dcut_depth 주면 D컷
    """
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
        Y = g0["Y"]
        face_w = max(4.0, math.ceil(Wt / (data.CREEP["limit"] * module * Y) * 10) / 10)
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
                       "mass_g": c["volume"] / 1000 * 1.24,
                       "watertight": c["watertight"], "problems": c["problems"],
                       "genus": c["genus"]},
            "bbox": {"x": d["d_tip"], "y": d["d_tip"], "z": d["face_w"]}}


def spur_gear_stl(spec: dict) -> bytes:
    built = build_spur_gear(spec)
    if not built["report"]["watertight"]:
        raise ValueError(f"메시 결함: {built['report']['problems']}")
    return built["mesh"].to_stl_binary(
        f"spur gear m{spec['input']['module']:g} z{spec['input']['z']}")
