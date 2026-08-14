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
