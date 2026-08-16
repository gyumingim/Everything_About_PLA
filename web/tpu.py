"""TPU 트레드 모델 — 완충을 전담하는 부재의 물성과 계산.

왜 이 모듈이 있는가
-------------------
PLA 휠 구조의 수직강성은 문헌 NPT 실측의 66배다(wheel.py 참조).
**완충은 전부 트레드가 맡는다.** 그 트레드의 압축·접지·발열·접합을
여기서 계산한다. data.py 는 "순수 PLA 전용" 선언이라 건드리지 않는다.

물성의 근거 (2026-08-14 조사, 15에이전트 + 반대심문)
---------------------------------------------------
핵심 앵커는 Sardinha et al., Rapid Prototyping Journal 31(11):62-81,
doi:10.1108/RPJ-06-2024-0241 (CC BY 오픈액세스, 전문 정독, 반대심문 통과):
  Ultimaker TPU 95A, 인필 100 %, [0°/90°], 층면 직교 하중, 10 mm 큐브,
  2 mm/min, n=4:  σ(10 %) = 5.4 / σ(20 %) = 9.4 / σ(50 %) = 23.9 /
  σ(70 %) = 60.9 MPa.  압축 시컨트 계수 E(1–20 %) = 46.0 ± 1.1 MPa.

⚠️ 브랜드 산포가 크다 — 같은 95A 인장 E 가 문헌에서 13–62 MPa.
   조달 예정(Moment TPU95A-HF)은 자체 압축시험 전까지 이 값이 **대용**이다.
"""
from __future__ import annotations

import math

# ── 채택 물성 (반대심문 통과) ────────────────────────────────────────────
# (변형률, 압축응력 MPa) — Sardinha Table 6, C2(235 °C)
SIGMA_ANCHORS = [(0.10, 5.4), (0.20, 9.4), (0.50, 23.9), (0.70, 60.9)]
E_SECANT = 46.0            # MPa, 1–20 % 시컨트, 층면 직교 하중
E_SECANT_PARALLEL = 40.2   # 평행 하중 하한 (인필 [0/0] Y)
NU = 0.5                   # 포아송비 — 비압축 가정. ⚠️실제 0.46–0.48 (임의)
MULLINS_DERATE = 0.70      # 반복하중 강성 감가. ⚠️초록 근거(−24~−29 %) + 격자
                           # 데이터의 솔리드 이식 — 둘 다 추정
HARDNESS_STRAIN_RATIO_82A = 2.2   # 같은 응력에서 82A 가 95A 의 2.2배 눌림
                                  # (León-Calero PMC8540301, GRID 50 % 한정)

# 트레드 인필 20 % 플래토 응력 [MPa] — 이보다 접지압이 크면 즉시 밀도화
PLATEAU_20PCT = {"95A": 0.24, "88A": 0.16, "82A": 0.10, "70A": 0.06}

# 발열 관련
ROLL_B_MM = 1.194          # 구름마찰 팔 길이 b [mm]. ⚠️캐스팅 PU 85A 이식
K_FDM = (1.5, 2.0)         # FDM 손실 배율 (tanδ 교차 계산 파생. ⚠️실측 아님)
# 2026-08-16 신규 앵커 — **FDM 인쇄 95A 의 첫 피어리뷰 DMA**(Elkhoury 2026,
# Eng Life Sci e70078, CC-BY 전문 판독 · Recreus 95A · 100 % 인필 · 0.1–10 Hz ·
# 30–120 °C). 30 °C 차트 판독: tanδ 0.065@0.1 Hz → 0.09@1 Hz → 0.10–0.11@10 Hz.
# 구름 주파수 대역(10–100 Hz)은 여전히 직접 실측 0건 — 기울기 외삽 ~0.11–0.13.
# **발열 모델은 그대로 둔다**: 현 계산이 기대는 격자 1 Hz 앵커(0.18–0.20,
# PMC8433625)는 경도 일치 신규 실측보다 1.5~2배 높다 — 발열에서 높은 tanδ 는
# 보수 방향이므로 유지하고, 이 여유가 실측으로 확인됐음을 여기 기록한다.
TAND_95A_SOLID_10HZ = (0.10, 0.11)   # 30 °C, 차트 판독 (Elkhoury 2026)
H_CONV = ((1.4, 20.0), (3.14, 32.0), (4.0, 35.0))   # (속도 m/s, h W/m²K)
                           # 32@3.14 만 실측(PMC9182718), 나머지는 ⚠️스케일
TPU_SOFTEN_C = 158.0       # TMA 연화 개시 [°C] (PMC7694035)
TPU_MAX_SERVICE_C = 100.0  # 제조사 상한 (Ultimaker TDS)
TPU_HDT_UNVERIFIED_C = 50.3  # ⚠️스니펫만 — 검증 보류. 맞다면 보행속도도 경계
PLA_TG_C = 60.0            # 판정선: 트레드 열이 밴드로 전도되면 PLA 크리프 가속

# 계면 (PLA-TPU)
INTERFACE_SHEAR_MIN = 0.37   # MPa — 직접 계면 최약 실측 (PMC8585249, ISO 1922)
INTERFACE_INTERLOCK = 1.32   # MPa — 인터로킹 시 (+371 %, ⚠️2차 인용)
MU_BRAKE_DRY = 0.24          # 건조 목재 하한 (Yadav 2025, ⚠️40A 캐스팅 PU 이식)
MU_BRAKE_WET = 0.13          # 습윤 PVC 하한
MU_DEMAND = 0.57             # 계면 수요 산정용 상한 (μs/μk 1.17–1.19 반영)


# ─────────────────────────────────────────────────────────────────────────
# 압축 응력-변형 — 구간별 멱함수 (앵커 4점 + 원점)
# ─────────────────────────────────────────────────────────────────────────
# 지수 = ln(σᵢ₊₁/σᵢ)/ln(εᵢ₊₁/εᵢ). 0–10 % 는 원점-σ10 시컨트(54 MPa).
_SEGS = []
_prev = (0.10, 5.4)
for _nxt in SIGMA_ANCHORS[1:]:
    _n = math.log(_nxt[1] / _prev[1]) / math.log(_nxt[0] / _prev[0])
    _SEGS.append((_prev[0], _nxt[0], _prev[1], _n))
    _prev = _nxt


def sigma_tpu(strain: float) -> float:
    """압축 변형률 → 응력 [MPa]. 유효범위 0–0.70."""
    if strain < 0:
        raise ValueError("변형률은 0 이상")
    if strain > 0.70:
        raise ValueError("변형률 0.70 초과 — 측정 범위 밖, 급경화 구간이라 외삽 금지")
    if strain <= 0.10:
        return 54.0 * strain                    # 원점-σ10 시컨트
    for e0, e1, s0, n in _SEGS:
        if strain <= e1 + 1e-12:
            return s0 * (strain / e0) ** n
    return SIGMA_ANCHORS[-1][1]


def strain_from_sigma(sigma: float) -> float:
    """압축 응력 [MPa] → 변형률. sigma_tpu 의 해석적 역함수."""
    if sigma < 0:
        raise ValueError("응력은 0 이상")
    if sigma > SIGMA_ANCHORS[-1][1]:
        raise ValueError(f"응력 {sigma:.1f} > 측정 최대 {SIGMA_ANCHORS[-1][1]} MPa")
    if sigma <= 5.4:
        return sigma / 54.0
    for e0, e1, s0, n in _SEGS:
        s1 = s0 * (e1 / e0) ** n
        if sigma <= s1 + 1e-12:
            return e0 * (sigma / s0) ** (1.0 / n)
    return SIGMA_ANCHORS[-1][0]


# ─────────────────────────────────────────────────────────────────────────
# 접지 — Hertz(반무한체) vs Johnson(얇은 접착층) 중 짧은 쪽
# ─────────────────────────────────────────────────────────────────────────

def contact_half_width(load: float, od: float, width: float, tread_t: float,
                       e_mpa: float = E_SECANT, nu: float = NU,
                       derate: float = 1.0) -> dict:
    """접지 반길이 a [mm] 와 접촉 영역 판정.

    Hertz 선접촉:      a = √(4·P'·R/(π·E*))
    Johnson 접착 박층: a = (30·P'·R·t³/E*)^(1/5)
    a_used = min — 얇은 접착층은 기판(PLA 밴드) 강화로 접지가 짧아진다.
    ⚠️ min 전환 규칙은 전이역(h/a 0.26–0.56) 해석해가 없어 정한 대체 규칙이다.
    """
    if min(load, od, width, tread_t) <= 0:
        raise ValueError("하중·외경·폭·두께는 양수")
    E_eff = e_mpa * derate
    E_star = E_eff / (1.0 - nu * nu)
    P_line = load / width                       # N/mm
    R = od / 2.0                                # **바깥** 반경 — 바닥과 닿는 원통이다
    a_h = math.sqrt(4.0 * P_line * R / (math.pi * E_star))
    a_j = (30.0 * P_line * R * tread_t ** 3 / E_star) ** 0.2
    regime = "thin_layer" if a_j < a_h else "half_space"
    a = min(a_h, a_j)
    return {"a": a, "a_hertz": a_h, "a_johnson": a_j, "regime": regime,
            "R": R, "E_star": E_star, "P_line": P_line}


def tread_deflection(load: float, od: float, width: float, tread_t: float,
                     e_mpa: float = E_SECANT, nu: float = NU,
                     derate: float = 1.0, infill: float = 100.0,
                     hardness: str = "95A") -> dict:
    """트레드 눌림량 δ [mm] — 3중 추정 후 보수 브래킷.

    ① 1축: 접지압 → σ-ε 곡선 역산 → ε·t
    ② 폐형식: δ = (t·P / (2·w·E_eff·√(6R)))^(2/3)
       (1축 응력 + a=√(6Rδ) 접착층 기하의 자체 유도. ⚠️PSI 업계 경험식과
        같은 2/3 멱이 유일한 방증)
    ③ Johnson: δ = a_J²/(6R)  (thin_layer 일 때만)
    δ = max(추정들) — 완충 여유·발열 판정에 보수적인 쪽.
    """
    ct = contact_half_width(load, od, width, tread_t, e_mpa, nu, derate)
    a, R = ct["a"], ct["R"]
    E_eff = e_mpa * derate

    A_contact = 2.0 * a * width
    p_mean = load / A_contact
    p_max = p_mean * (15.0 / 8.0 if ct["regime"] == "thin_layer" else 4.0 / math.pi)

    ests = {}
    try:
        ests["uniaxial"] = strain_from_sigma(p_mean) * tread_t
    except ValueError:
        ests["uniaxial"] = float("inf")         # 접지압이 곡선 밖 — 판정에서 걸린다
    # 시컨트 46 기반 — σ-ε 곡선의 0–10 % 기울기(54)와 측정 E(1–20 %)=46 이
    # 병존한다(원문 정의 차이). 보수 브래킷에 둘 다 넣는다.
    ests["secant"] = p_mean / E_eff * tread_t
    ests["hybrid"] = (tread_t * load /
                      (2.0 * width * E_eff * math.sqrt(6.0 * R))) ** (2.0 / 3.0)
    if ct["regime"] == "thin_layer":
        ests["johnson"] = ct["a_johnson"] ** 2 / (6.0 * R)

    finite = {k: v for k, v in ests.items() if math.isfinite(v)}
    delta = max(finite.values()) if finite else float("inf")
    strain = delta / tread_t if tread_t else float("inf")

    tests = []
    def item(name, value, lim, desc, higher=False):
        okv = value >= lim if higher else value <= lim
        sf = (value / lim) if higher else (lim / value if value else float("inf"))
        st = "ok" if okv else "bad"
        if st == "ok" and sf < 1.2:
            st = "warn"
        tests.append({"name": name, "value": value, "limit": lim,
                      "pass": okv, "state": st, "sf": sf, "desc": desc})

    item("트레드 변형률 (발열 임계)", strain, 0.10,
         "PU 업계: 사용 5–10 %, 초과 시 발열 지수 증가. ⚠️캐스팅 규칙 이식")
    item("트레드 변형률 (절대한계)", strain, 0.25,
         "PU 업계 절대한계. ⚠️이식")
    # **첨두로 가드한다** — 초판은 p_mean 으로 검사해, 모델 자신이 계산한
    # 첨두(얇은층 1.875×p_mean)가 한계를 넘는데도 통과했다(D-51, 감사 확정).
    # 자기 자신이 낸 값과 자기 가드가 다른 기준을 쓰면 가드가 아니다.
    item("접지압 첨두 ≤ σ(10 %)", p_max, 5.4,
         f"선형 구간 성립 조건 — p_max = {p_max / p_mean:.3f}×p_mean. "
         f"넘으면 위 δ 계산 자체가 흔들린다")

    warn = []
    if infill < 100.0:
        pl = PLATEAU_20PCT.get(hardness, 0.24)
        tests.append({"name": "인필 100 % 필수", "value": infill, "limit": 100.0,
                      "pass": False, "state": "bad", "sf": 0.0,
                      "desc": f"접지압 {p_mean:.2f} MPa 는 GRID 20 % 플래토 "
                              f"({pl} MPa)의 {p_mean / pl:.0f}배 — 저인필 트레드는 "
                              f"즉시 밀도화 구간으로 들어가 완충이 사라진다"})
    if hardness != "95A":
        warn.append(f"경도 {hardness} 의 솔리드 σ-ε 실측이 없다. 95A 곡선을 쓰되 "
                    f"82A 는 같은 응력에서 {HARDNESS_STRAIN_RATIO_82A}배 눌린다는 "
                    f"규칙(GRID 50 % 한정)만 확보됨 — 자체 시험 필요")
    warn.append("δ 는 순간 탄성값이다 — TPU 하중유지 크리프 실측 0건. "
                "장시간 정지 보관 시 하중을 빼라(플랫스팟)")

    return {"delta": delta, "delta_min": min(finite.values()) if finite else None,
            "estimates": ests, "strain": strain,
            "a": a, "regime": ct["regime"], "A_contact": A_contact,
            "p_mean": p_mean, "p_max": p_max,
            "pass": all(t["pass"] for t in tests),
            "tests": tests, "warn": warn,
            "basis": [
                "σ-ε 앵커: Sardinha RPJ 31(11) Table 6 — 반대심문 통과",
                "접촉식: Hertz + Johnson 접착박층, min 규칙은 ⚠️대체 규칙",
                f"E 시컨트 {e_mpa:g} MPa (1–20 %), 감가 {derate:g}"
                + (" — Mullins ⚠️추정" if derate != 1.0 else ""),
                "ν = 0.5 비압축 가정 (실제 0.46–0.48)",
                "전폭 접촉 A = 2aw 가정 — CA/FA 0.70 적용하면 접지압 1.43배",
            ]}


def tread_contact_fixed_point(load: float, od: float, width: float,
                              tread_t: float, e_mpa: float = E_SECANT,
                              derate: float = 1.0,
                              tol: float = 1e-4, max_iter: int = 200) -> dict:
    """비선형 σ-ε 곡선과 접지 기하를 자기일관되게 푸는 고정점 반복.

    δ → a = √(6Rδ) → p = P/(2aw) → ε = ε(p) → δ' = ε·t, 댐핑 0.5.
    선형 구간(ε ≤ 10 %)에서는 폐형식과 일치해야 한다 — 그게 검증이다.
    """
    R = od / 2.0
    E_eff = e_mpa * derate
    delta = (tread_t * load / (2.0 * width * E_eff * math.sqrt(6.0 * R))) ** (2.0 / 3.0)
    for i in range(max_iter):
        a = math.sqrt(max(6.0 * R * delta, 1e-12))
        p = load / (2.0 * a * width)
        try:
            eps = strain_from_sigma(p)
        except ValueError:
            return {"converged": False, "iters": i, "delta": None,
                    "why": f"접지압 {p:.1f} MPa 가 곡선 밖 — 트레드가 너무 얇거나 하중이 크다"}
        d_new = eps * tread_t
        step = d_new - delta
        delta += 0.5 * step
        if abs(step) < tol:
            return {"converged": True, "iters": i + 1, "delta": delta,
                    "a": math.sqrt(6.0 * R * delta), "p_mean": p, "strain": eps}
    return {"converged": False, "iters": max_iter, "delta": delta,
            "why": "수렴 실패"}


# ─────────────────────────────────────────────────────────────────────────
# 발열 — 에너지 수지 (SBR 솔리드 타이어 실측 대비 오차 4.2 % 모델)
# ─────────────────────────────────────────────────────────────────────────

def _h_conv(v: float) -> float:
    """대류계수 h(v) [W/m²K] — 실측 1점(32@3.14) 선형 스케일. ⚠️스케일 임의"""
    pts = H_CONV
    if v <= pts[0][0]:
        return pts[0][1]
    if v >= pts[-1][0]:
        return pts[-1][1]
    for (v0, h0), (v1, h1) in zip(pts, pts[1:]):
        if v0 <= v <= v1:
            return h0 + (h1 - h0) * (v - v0) / (v1 - v0)
    return pts[-1][1]


def tread_heat(load: float, od: float, width: float, tread_t: float,
               v: float, t_amb: float = 25.0) -> dict:
    """정상상태 트레드 온도 추정.

    F_roll = b·W/R,  P_loss = k_fdm·F_roll·v,  ΔT = P/(h·A_surf).
    정상상태 도달 ≈ 60분 → 3시간 주행이면 이 값 그대로다.
    """
    if v < 0:
        raise ValueError("속도는 0 이상")
    R_m = od / 2000.0                            # m
    F_roll = ROLL_B_MM / 1000.0 * load / R_m / 1.0   # b[m]·W/R[m] → N
    # A_surf: 원통면 + 양 측면 고리
    R = od / 2000.0
    Ri = R - tread_t / 1000.0
    A = 2 * math.pi * R * (width / 1000.0) + 2 * math.pi * (R * R - Ri * Ri)
    h = _h_conv(v)
    dT_lo = K_FDM[0] * F_roll * v / (h * A)
    dT_hi = K_FDM[1] * F_roll * v / (h * A)
    T_lo, T_hi = t_amb + dT_lo, t_amb + dT_hi

    tests = []
    def item(name, value, lim, desc):
        okv = value <= lim
        tests.append({"name": name, "value": value, "limit": lim, "pass": okv,
                      "state": "ok" if okv else "bad",
                      "sf": lim / value if value else float("inf"), "desc": desc})
    item("트레드 온도 vs 제조사 상한", T_hi, TPU_MAX_SERVICE_C,
         "Ultimaker TDS 100 °C")
    item("트레드 온도 vs PLA Tg", T_hi, PLA_TG_C,
         "트레드 열이 밴드로 전도되면 PLA 크리프가 가속된다. ⚠️판정선은 임의")

    warn = [f"발열 배율 {K_FDM[0]}–{K_FDM[1]} 는 tanδ 교차 계산 파생 — 실측 아님",
            f"구름 팔 b={ROLL_B_MM} mm 는 캐스팅 PU 85A 이식"]
    if T_hi >= TPU_HDT_UNVERIFIED_C:
        warn.append(f"⚠️ 미검증 HDT {TPU_HDT_UNVERIFIED_C} °C 스니펫이 맞다면 "
                    f"상한 {T_hi:.0f} °C 는 초과다 — TDS 확보/실측 전 "
                    f"이 속도의 지속 주행을 불허 판정한다")

    return {"F_roll": F_roll, "P_loss": (K_FDM[0] * F_roll * v, K_FDM[1] * F_roll * v),
            "A_surf": A, "h": h, "dT": (dT_lo, dT_hi), "T": (T_lo, T_hi),
            "t_amb": t_amb, "v": v,
            "pass": all(t["pass"] for t in tests), "tests": tests, "warn": warn,
            "note": "정상상태 도달 ≈ 60분 — 3시간 주행이면 이 온도 그대로다"}


# ─────────────────────────────────────────────────────────────────────────
# PLA-TPU 계면
# ─────────────────────────────────────────────────────────────────────────

def interface_check(load: float, od: float, width: float, tread_t: float,
                    mu: float = MU_DEMAND, interlocked: bool = False) -> dict:
    """계면 전단 수요-공급. 제동 최악(μ·W)이 수요다.

    현 휠 좌표계(Z=축)에서 계면이 층면에 수직인 on-edge 구성이 자동
    성립한다 — Flat 대비 계면인성 +389 % (npj, 확인됨). 배향 변경 불필요.
    """
    F_shear = mu * load
    # **전달 면적은 전체 둘레가 아니다**(D-50, 감사 확정). 제동력은 접지에서
    # 생기고, 연질 트레드(E ≈ 10 MPa)는 강성 밴드(2400) 위에서 힘을 멀리
    # 퍼뜨리지 못한다 — 전달은 **접지패치 + 전단랙 감쇠구간**에 집중된다.
    #
    #   감쇠 길이 λ = t·√(E/G) = t·√(2(1+ν))  (연질층 전단랙, ν=0.49 → 1.73t)
    #   A_eff = (2a + 2λ)·width
    #
    # 초판은 π·d·w(전체 둘레)로 나눠 τ 를 **36배 과소**평가했다(SF 33 → 0.9).
    # 굴러가면 패치가 이동하지만 **어느 순간에도 전체 제동력이 현재 패치를
    # 지난다** — 재료점의 첨두 τ 는 패치 통과 시점 값이다.
    ct = contact_half_width(load, od, width, tread_t)
    lam = tread_t * math.sqrt(2.0 * (1.0 + 0.49))
    A_eff = (2.0 * ct["a"] + 2.0 * lam) * width
    A_full = math.pi * (od - 2 * tread_t) * width
    tau = F_shear / A_eff
    cap = INTERFACE_INTERLOCK if interlocked else INTERFACE_SHEAR_MIN
    sf = cap / tau if tau else float("inf")
    return {"F_shear": F_shear, "A_interface": A_eff, "A_full_circ": A_full,
            "a_contact": ct["a"], "shear_lag_mm": lam, "tau": tau,
            "capacity": cap, "sf": sf, "pass": sf >= 3.0,
            "interlocked": interlocked,
            "warn": ["반복하중 계면 피로 실측 0건 — SF 는 정적 한정. "
                     "인터로킹은 피로 보험으로 권장",
                     "μ 수요 0.57 은 40A 캐스팅 PU 실측 이식",
                     "전단랙 λ 는 해석 근사 — 접착층 FEA 실측 아님"],
            "note": f"전단 수요 {F_shear:.0f} N ÷ 유효 계면적 {A_eff:.0f} mm² "
                    f"(패치 2a {2*ct['a']:.1f} + 전단랙 2λ {2*lam:.1f} mm) = "
                    f"{tau:.3f} MPa vs {cap} MPa → SF {sf:.2f}"}
