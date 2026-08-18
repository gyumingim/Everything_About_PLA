"""FDM/PLA 구조 계산 엔진.

모든 함수는 순수 함수다. test_calc.py 가 손계산·문헌값과 대조한다.
출처가 붙지 않은 공식은 넣지 않는다.
"""
from __future__ import annotations

import math
from typing import Literal

import data

# ══════════════════════════════════════════════════════════════════════
# 설계 조건 — 프로젝트 헌법값 (사용자 확정 2026-07-27, HANDOFF §1-4)
# ══════════════════════════════════════════════════════════════════════
# **여기서만 선언한다.** 2026-08-15 이전에는 490.5 가 인자 기본값 4곳
# (wheel.wheel · parts.disc_adapter · main 의 요청모델 2개)에 각각 리터럴로
# 박혀 있어, 하중을 바꾸려면 그 4곳을 사람이 찾아야 했다. PDG 게이트 G1
# (quantity `design_load_n`)이 이 클래스를 매 실행 감시한다.
#
# 50.0 × 9.81 == 490.5 은 부동소수에서 **정확히** 성립한다(검산 완료).
# 표준중력 9.80665 가 아니라 9.81 을 쓰는 이유: 문서(docs/05, HANDOFF)의
# 손계산 전량이 9.81 로 유도돼 있어 진실원천을 문서와 일치시킨 것이다.
DESIGN_MASS_KG = 50.0    # 휠 1개가 받는 질량 [kg] — 사람 탑승
G_ACC = 9.81             # 중력가속도 [m/s²]
DESIGN_LOAD_N = DESIGN_MASS_KG * G_ACC   # 휠 1개 설계하중 [N] = 490.5

# ══════════════════════════════════════════════════════════════════════
# 하중 케이스 — 정지 수직하중 하나로는 부족하다
# ══════════════════════════════════════════════════════════════════════
# 2026-08-15 신설. 그 전까지 전 부품이 **정지 수직하중 하나**로만 검사받았다.
# 실제로 타면 제동·선회가 일어나고 하중이 축·좌우로 옮겨간다. 유도는
# `HANDOFF.md` §13-5 에 이미 있었으나 코드에 들어가 있지 않았다.
#
# 차량 제원은 **이 프로젝트에서 확정된 적이 없다.** 아래 기본값은 HANDOFF §13-5 가
# 예시로 든 값이며 ⚠️근거없음이다 — 사용자가 실제 제원을 넣으면 그대로 재산출된다.
VEH_WHEELBASE = 800.0     # mm — ⚠️ 근거없음 (HANDOFF §13-5 예시값)
VEH_TRACK = 600.0         # mm — ⚠️ 근거없음 (예시값)
VEH_CG_HEIGHT = 400.0     # mm — ⚠️ 근거없음 (HANDOFF §13-5 예시값)
VEH_FRONT_FRACTION = 0.5  # 정지 시 전축 분담률 — ⚠️ 근거없음 (대칭 가정)


def load_cases(mass_kg: float = None, wheelbase: float = VEH_WHEELBASE,
               track: float = VEH_TRACK, cg_height: float = VEH_CG_HEIGHT,
               front_fraction: float = VEH_FRONT_FRACTION,
               mu_dry: float = None, mu_wet: float = None,
               dyn: float = None) -> dict:
    """차량 수준 하중 케이스 → **휠 1개가 받는 최악 수직·접선 하중**.

    이 프로젝트가 그동안 쓴 것은 `static` 하나뿐이다. 나머지는 실제로 타면 반드시
    일어나는 것들이고, 부품 사이징은 **그중 최악**을 받아야 한다.

    케이스와 그 물리
    ----------------
    - `static`   정지. 축별 정적 분담만.
    - `braking`  제동. 최대 감속은 마찰이 정한다 — `a_x = μ·g`.
                 세로 하중이동 `ΔW = W·a_x·h/(g·L)` 만큼 **전축으로 옮겨간다**.
                 접지에는 접선력 `F_x = μ·N` 이 걸린다(휠에 토크를 준다).
    - `cornering` 선회. 횡가속 상한은 **미끄럼과 전복 중 먼저 오는 쪽**:
                 `a_y = min(μ, SSF)·g`, `SSF = T/(2h)` (NHTSA 정적안정계수).
                 가로 하중이동 `ΔW = W·a_y·h/(g·T)` 가 **바깥 바퀴로** 옮겨간다.
    - `combined` 제동+선회 동시. 마찰 타원 `(a_x/μg)² + (a_y/μg)² ≤ 1` 에서
                 두 성분을 같게 잡으면 각각 `μ·g/√2` 다. **양쪽 하중이동이 겹친다.**
    - `bump`     연석·요철. 수직 동하중 배수 `DYN_FACTOR`(⚠️근거없음 2.0)만 적용.

    미끄럼이 먼저인가 전복이 먼저인가
    ---------------------------------
    `SSF = T/(2h)` 이고 우리 μ 는 0.24 로 낮다. 전복이 먼저 오려면 `SSF < μ`,
    즉 `h > T/(2μ) = T × 2.08` 이어야 한다 — 트랙폭 600 mm 면 CG 1250 mm 다.
    **비현실적이므로 이 차는 전복 전에 미끄러진다.** 그래도 판정은 계산으로 낸다.

    반환의 `worst` 는 **휠 1개 최대 수직하중**과 그때의 접선력이다.
    """
    if mass_kg is None:
        mass_kg = DESIGN_MASS_KG * 4.0     # 휠 1개 설계질량 × 4륜
    if mu_dry is None or mu_wet is None:
        import tpu
        # **구조 수요는 마찰 상한을 쓴다.** 이 함수의 결과는 부품이 받는 힘이다 —
        # 마찰이 클수록 힘이 크므로 상한(MU_DEMAND)이 보수다. 하한(MU_BRAKE_*)은
        # "설 수 있는가"(제동 능력) 질문의 보수 방향이고, 초판이 그것을 여기
        # 잘못 썼다 — 제동·선회·조합 수요가 전부 과소였다(D-48, 감사 확정).
        mu_dry = tpu.MU_DEMAND if mu_dry is None else mu_dry
        mu_wet = tpu.MU_BRAKE_WET if mu_wet is None else mu_wet
    if dyn is None:
        dyn = DYN_FACTOR
    for nm, v in (("mass_kg", mass_kg), ("wheelbase", wheelbase),
                  ("track", track), ("cg_height", cg_height)):
        if v <= 0:
            raise ValueError("%s 는 양수여야 한다 (받은 값 %g)" % (nm, v))
    if not 0.0 < front_fraction < 1.0:
        raise ValueError("front_fraction 은 0~1 사이여야 한다")

    W = mass_kg * G_ACC                       # 총 접지하중 [N]
    ssf = track / (2.0 * cg_height)           # 정적안정계수
    cases = {}

    def add(key, label, n_wheel, fx, fy, why):
        cases[key] = {"label": label, "N": n_wheel, "Fx": fx, "Fy": fy,
                      "F_tangential": math.hypot(fx, fy), "why": why}

    # ── static ────────────────────────────────────────────────────────
    n_front = W * front_fraction / 2.0
    n_rear = W * (1.0 - front_fraction) / 2.0
    add("static", "정지", max(n_front, n_rear), 0.0, 0.0,
        "축별 정적 분담. 전축 %.0f N/륜 · 후축 %.0f N/륜" % (n_front, n_rear))

    # ── braking (건조·습윤) ───────────────────────────────────────────
    # **양축을 다 본다.** 초판은 전축만 봤다 — 후륜 편중(front_fraction < 0.5)
    # 이면 제동 중에도 후축이 더 무겁고, 그 바퀴가 지배한다(D-48, 최대 −32 %).
    for tag, mu in (("dry", mu_dry), ("wet", mu_wet)):
        dW = W * mu * cg_height / wheelbase          # 후→전 이동량(총)
        n_f = (W * front_fraction + dW) / 2.0
        n_r = (W * (1.0 - front_fraction) - dW) / 2.0
        # **음수 = 그 축이 뜬다.** 2차 감사 전까지 max() 가 조용히 숨겼다(D-56)
        # — 가벼운 축이 들리면 제동은 앞구르기(전복) 직전이고, 숫자 하나가
        # 아니라 **차량 기하가 틀렸다는 신호**다. 값은 0 으로 물리를 지키되
        # 경고를 케이스에 싣는다.
        lift = min(n_f, n_r) < 0.0
        n_w = max(n_f, n_r)
        add("braking_%s" % tag, "제동(%s)" % ("건조" if tag == "dry" else "습윤"),
            n_w, mu * n_w, 0.0,
            "a_x = %.3f g · 하중이동 %.0f N → 전륜 %.0f / 후륜 %.0f N — "
            "%s축이 지배%s" % (mu, dW, n_f, max(n_r, 0.0),
                              "전" if n_f >= n_r else "후",
                              " ⚠️ **가벼운 축이 들린다(전방 전복 임계)** — "
                              "CG 를 낮추거나 축거를 늘려라" if lift else ""))
        cases["braking_%s" % tag]["axle_lift"] = lift

    # ── cornering ─────────────────────────────────────────────────────
    ay = min(mu_dry, ssf)
    dW_y = W * ay * cg_height / track            # 안→바깥 이동량(총)
    # 가로 이동은 축별 롤강성 배분을 모르므로 **반씩** 나눈다(대칭 가정).
    # 초판은 축 분담까지 50/50 으로 하드코딩해 front_fraction 을 무시했다 —
    # 무거운 축의 바깥 바퀴가 지배한다(D-48).
    heavy = max(front_fraction, 1.0 - front_fraction)
    n_out = W * heavy / 2.0 + dW_y / 2.0
    add("cornering", "선회", n_out, 0.0, ay * n_out,
        "a_y = min(μ %.3f, SSF %.3f) = %.3f g · %s 가 먼저 온다 · "
        "하중이동 %.0f N → 바깥 %.0f N/륜"
        % (mu_dry, ssf, ay, "미끄럼" if mu_dry <= ssf else "전복", dW_y, n_out))

    # ── combined (마찰 타원) ──────────────────────────────────────────
    a_c = mu_dry / math.sqrt(2.0)
    # 횡 성분은 **전복 한계를 못 넘는다** — 선회 케이스는 min(μ, SSF) 를 쓰면서
    # 조합은 μ/√2 를 그대로 썼다. SSF < μ/√2 인 차(높은 CG)에서 물리적으로
    # 불가능한 횡가속을 가정하고 있었다(D-56). 세로 성분은 마찰 타원 안에서
    # 그대로 둔다(횡을 줄이면 타원 안쪽이라 성립).
    a_cy = min(a_c, ssf)
    dW_x = W * a_c * cg_height / wheelbase
    dW_yc = W * a_cy * cg_height / track
    n_cf = (W * front_fraction + dW_x) / 2.0 + dW_yc / 2.0
    n_cr = (W * (1.0 - front_fraction) - dW_x) / 2.0 + dW_yc / 2.0
    n_c = max(n_cf, n_cr)
    add("combined", "제동+선회 동시", n_c, a_c * n_c, a_cy * n_c,
        "마찰 타원 세로 μ/√2 = %.3f g · 가로 min(μ/√2, SSF) = %.3f g · "
        "세로 %.0f + 가로 %.0f N 이동%s"
        % (a_c, a_cy, dW_x, dW_yc,
           " ⚠️ 가로가 전복 한계로 잘렸다" if a_cy < a_c else ""))

    # ── bump ──────────────────────────────────────────────────────────
    add("bump", "연석·요철", max(n_front, n_rear) * dyn, 0.0, 0.0,
        "수직 동하중 배수 %.1f (⚠️근거없음)" % dyn)

    worst_key = max(cases, key=lambda k: cases[k]["N"])
    worst_tan = max(cases, key=lambda k: cases[k]["F_tangential"])
    # **지속 케이스 최악** — bump 를 뺀 최댓값. bump 는 `정적 × DYN_FACTOR` 라
    # 이미 동하중 배수가 들어 있다. 부품은 이 값을 받아 **자기가 DYN 을 한 번**
    # 곱한다 — 초판은 부품이 `worst`(=bump, 이미 ×2)에 ×2 를 또 곱해
    # **정적의 4배**로 설계되고 있었다(D-48, 감사 확정).
    sus_key = max((k for k in cases if k != "bump"),
                  key=lambda k: cases[k]["N"])
    return {
        "cases": cases,
        "vehicle": {"mass_kg": mass_kg, "W_total": W, "wheelbase": wheelbase,
                    "track": track, "cg_height": cg_height, "ssf": ssf,
                    "front_fraction": front_fraction,
                    "mu_dry": mu_dry, "mu_wet": mu_wet, "dyn": dyn},
        "worst": dict(cases[worst_key], key=worst_key),
        "worst_sustained": dict(cases[sus_key], key=sus_key),
        "worst_tangential": dict(cases[worst_tan], key=worst_tan),
        "rollover_before_slide": ssf < mu_dry,
        "cg_for_rollover": track / (2.0 * mu_dry),
        "note": ("전복이 미끄럼보다 먼저 오려면 CG 높이 > %.0f mm 여야 한다 "
                 "(현재 %.0f mm). %s"
                 % (track / (2.0 * mu_dry), cg_height,
                    "**전복이 먼저다 — 위험**" if ssf < mu_dry
                    else "미끄럼이 먼저 온다")),
    }


def traction_torque_cap(load_n: float = None, r_wheel: float = 100.0,
                        mu: float = None, gear_ratio: float = 1.0) -> dict:
    """구동 토크의 **물리적 상한** — 마찰이 허용하는 것 이상은 전달되지 않는다.

        T_wheel = μ · N · r_wheel        휠이 미끄러지기 직전
        T_motor = T_wheel / gear_ratio   감속비가 있으면 모터측은 그만큼 작다

    왜 이것이 설계 기준인가
    -----------------------
    모터가 아무리 세도 **바퀴가 미끄러지면 그 이상 토크가 안 걸린다.** 즉 구동계
    부재(모터 마운트·기어·커플러)가 받을 수 있는 토크에는 재료·모터와 무관한
    **기하·마찰이 정하는 천장**이 있다. 모터가 아직 선정되지 않은 이 프로젝트에서
    **계산 가능한 유일한 상한**이기도 하다.

    ⚠️ 2026-08-15 이전에는 `motor_mount`·`spur_gear` 의 기본 토크가 **1000 N·mm
    (= 1 N·m) 로 주석 없이 박혀 있었다.** 정지하중 기준 트랙션 캡의 **1/11.8** 이다
    (`DEFECTS_LOG` D-17).

    ⚠️ `gear_ratio` 는 **휠 토크 / 모터 토크** 다. 감속비를 모르면 1.0(직결)이
    모터측 부재에 가장 보수적이다.
    """
    if load_n is None:
        # **정하중**을 쓴다. 최악(범프)을 쓰면 그 값이 이미 동하중 배수를 품고 있는데
        # 소비하는 부품이 `dynamic=True` 로 또 곱해 **이중 계상**이 된다.
        # 동하중은 부품 쪽이 일관되게 적용한다(parts.py 전 부품 관례).
        load_n = DESIGN_LOAD_N
    if mu is None:
        import tpu
        mu = tpu.MU_BRAKE_DRY
    if min(load_n, r_wheel, mu) <= 0 or gear_ratio <= 0:
        raise ValueError("트랙션 캡 입력은 전부 양수여야 한다")
    t_wheel = mu * load_n * r_wheel
    return {"T_wheel": t_wheel, "T_motor": t_wheel / gear_ratio,
            "load_n": load_n, "r_wheel": r_wheel, "mu": mu,
            "gear_ratio": gear_ratio,
            "why": ("μ %.3f × N %.1f × r %.0f = %.0f N·mm (%.2f N·m). "
                    "모터가 더 세도 바퀴가 먼저 미끄러진다"
                    % (mu, load_n, r_wheel, t_wheel, t_wheel / 1000.0))}


def interlaminar(V: float, width: float, thick: float,
                 section: str = "rect") -> dict:
    """**층간전단** 검사 — FDM 고유의 약면.

    2026-08-15 신설. 그 전까지 `ILSS = 11.4 MPa` 는 **선언만 돼 있고 어떤 검사에도
    쓰이지 않았다**(AST 확인: 이름 참조가 선언과 주석 문자열 2곳뿐). FDM 부재를
    무너뜨리는 대표 모드를 상수로 적어 두고 아무것도 대조하지 않은 것이다.

    무엇이 층간전단인가
    -------------------
    2.5D 원칙상 층은 **Z 압출 방향에 수직**으로 쌓인다. 하중이 부재를 **면외(Z 방향)로**
    휘게 하면 그 굽힘이 만드는 횡전단이 **층과 층 사이 면**에 걸린다 — 그것이
    층간전단이고, 그 면의 강도는 층내 강도보다 훨씬 낮다(ILSS 11.4 MPa,
    Reverte 2020 Flat, ASTM D2344).

    반대로 **면내 하중**(휠의 수직하중 등)이 만드는 전단은 층 안을 지나므로 이 검사
    대상이 아니다. **어느 쪽인지는 하중 방향과 인쇄 방향의 관계가 정한다** —
    호출자가 그 판단을 하고 면외 성분만 여기 넣어야 한다.

        τ_max = 1.5 · V / A     (직사각 단면의 포물선 분포 최댓값)

    ⚠️ ILSS 11.4 는 **인필 100 % · 레이어 0.16 mm** 실측이다. 레이어를 두껍게 하면
    층간 접착 면적당 결합이 달라져 이 값이 유효하지 않다.
    """
    if min(V, width, thick) < 0 or width <= 0 or thick <= 0:
        raise ValueError("층간전단 입력은 양수여야 한다 (V ≥ 0)")
    A = width * thick
    k = 1.5 if section == "rect" else 4.0 / 3.0        # 직사각 vs 원형
    tau = k * V / A
    return {"tau_max": tau, "A": A, "k": k, "allow": ILSS,
            "sf": ILSS / tau if tau else float("inf"),
            "pass": tau <= ILSS,
            "why": ("τ = %.1f·V/A = %.1f·%.1f/%.1f = %.3f MPa vs ILSS %.1f "
                    "(SF %.2f)" % (k, k, V, A, tau, ILSS,
                                   ILSS / tau if tau else float("inf")))}


# ══════════════════════════════════════════════════════════════════════
# 단면 특성
# ══════════════════════════════════════════════════════════════════════

SECTIONS = {
    "rect":   {"label": "직사각형",   "dims": ["b (폭)", "h (높이)"]},
    "circle": {"label": "원형",       "dims": ["d (지름)"]},
    "tube":   {"label": "중공 원형",  "dims": ["D (외경)", "d (내경)"]},
    "box":    {"label": "각관",       "dims": ["B (외폭)", "H (외높이)", "t (살두께)"]},
    "ibeam":  {"label": "I형",        "dims": ["B (플랜지폭)", "H (전체높이)", "tw (웹두께)", "tf (플랜지두께)"]},
}


def section_props(shape: str, dims: list[float]) -> dict:
    """단면적 A [mm²], 단면2차모멘트 I [mm⁴], 도심거리 c [mm], 단면계수 S [mm³],
    회전반경 k [mm]. I 는 강축(수평축) 기준. I_min 은 약축.
    """
    if shape == "rect":
        b, h = dims[0], dims[1]
        A = b * h
        I = b * h ** 3 / 12
        I_min = h * b ** 3 / 12
        c = h / 2
    elif shape == "circle":
        d = dims[0]
        A = math.pi * d ** 2 / 4
        I = I_min = math.pi * d ** 4 / 64
        c = d / 2
    elif shape == "tube":
        D, d = dims[0], dims[1]
        if d >= D:
            raise ValueError("내경이 외경보다 작아야 합니다")
        A = math.pi * (D ** 2 - d ** 2) / 4
        I = I_min = math.pi * (D ** 4 - d ** 4) / 64
        c = D / 2
    elif shape == "box":
        B, H, t = dims[0], dims[1], dims[2]
        if 2 * t >= min(B, H):
            raise ValueError("살두께가 너무 큽니다")
        bi, hi = B - 2 * t, H - 2 * t
        A = B * H - bi * hi
        I = (B * H ** 3 - bi * hi ** 3) / 12
        I_min = (H * B ** 3 - hi * bi ** 3) / 12
        c = H / 2
    elif shape == "ibeam":
        B, H, tw, tf = dims[0], dims[1], dims[2], dims[3]
        if 2 * tf >= H:
            raise ValueError("플랜지 두께가 너무 큽니다")
        hw = H - 2 * tf
        A = 2 * B * tf + tw * hw
        I = (B * H ** 3 - (B - tw) * hw ** 3) / 12
        I_min = (2 * tf * B ** 3 + hw * tw ** 3) / 12
        c = H / 2
    else:
        raise ValueError(f"알 수 없는 단면: {shape}")

    return {
        "A": A, "I": I, "I_min": I_min, "c": c,
        "S": I / c if c else 0.0,
        "k": math.sqrt(I / A) if A else 0.0,
        "k_min": math.sqrt(I_min / A) if A else 0.0,
    }


# ══════════════════════════════════════════════════════════════════════
# 보 (beam)
# ══════════════════════════════════════════════════════════════════════
# M_coef : M_max = coef · F · L      (집중하중)  또는 coef · w · L²  (분포하중)
# d_coef : δ_max = coef · F · L³/(EI) 또는 coef · w · L⁴/(EI)

BEAM_CASES = {
    "ss_center":   {"label": "단순지지 · 중앙 집중하중", "M": 1 / 4,   "D": 1 / 48,    "dist": False, "x_max": 0.5},
    "ss_udl":      {"label": "단순지지 · 등분포하중",   "M": 1 / 8,   "D": 5 / 384,   "dist": True,  "x_max": 0.5},
    "cant_end":    {"label": "외팔보 · 끝단 집중하중", "M": 1.0,      "D": 1 / 3,     "dist": False, "x_max": 0.0},
    "cant_udl":    {"label": "외팔보 · 등분포하중",     "M": 1 / 2,   "D": 1 / 8,     "dist": True,  "x_max": 0.0},
    "fix_center":  {"label": "양단고정 · 중앙 집중하중", "M": 1 / 8,   "D": 1 / 192,   "dist": False, "x_max": 0.0},
    "fix_udl":     {"label": "양단고정 · 등분포하중",   "M": 1 / 12,  "D": 1 / 384,   "dist": True,  "x_max": 0.0},
}


def beam(case: str, load: float, L: float, E: float, I: float, c: float) -> dict:
    """굽힘 최대응력 [MPa]과 최대처짐 [mm].

    load: 집중하중이면 [N], 등분포면 [N/mm].
    출처: 표준 재료역학 (Shigley / Roark) 표준 계수.
    """
    cs = BEAM_CASES[case]
    if cs["dist"]:
        M = cs["M"] * load * L ** 2
        d = cs["D"] * load * L ** 4 / (E * I) if E * I else float("inf")
    else:
        M = cs["M"] * load * L
        d = cs["D"] * load * L ** 3 / (E * I) if E * I else float("inf")
    sigma = M * c / I if I else float("inf")
    return {"M": M, "sigma": sigma, "delta": d, "label": cs["label"]}


def beam_diagram(case: str, load: float, L: float, E: float, I: float, n: int = 61) -> dict:
    """모멘트·처짐 선도. x [mm], M [N·mm], y [mm]."""
    xs, Ms, Ys = [], [], []
    for i in range(n):
        x = L * i / (n - 1)
        r = x / L if L else 0.0
        if case == "ss_center":
            M = load * x / 2 if r <= 0.5 else load * (L - x) / 2
            if r <= 0.5:
                y = load * x * (3 * L ** 2 - 4 * x ** 2) / (48 * E * I)
            else:
                xr = L - x
                y = load * xr * (3 * L ** 2 - 4 * xr ** 2) / (48 * E * I)
        elif case == "ss_udl":
            M = load * x * (L - x) / 2
            y = load * x * (L ** 3 - 2 * L * x ** 2 + x ** 3) / (24 * E * I)
        elif case == "cant_end":
            M = load * (L - x)
            y = load * x ** 2 * (3 * L - x) / (6 * E * I)
        elif case == "cant_udl":
            M = load * (L - x) ** 2 / 2
            y = load * x ** 2 * (6 * L ** 2 - 4 * L * x + x ** 2) / (24 * E * I)
        elif case == "fix_center":
            M = load * (4 * x - L) / 8 if r <= 0.5 else load * (4 * (L - x) - L) / 8
            xm = min(x, L - x)
            y = load * xm ** 2 * (3 * L - 4 * xm) / (48 * E * I)
        elif case == "fix_udl":
            M = load * (6 * L * x - 6 * x ** 2 - L ** 2) / 12
            y = load * x ** 2 * (L - x) ** 2 / (24 * E * I)
        else:
            M = y = 0.0
        xs.append(x); Ms.append(M); Ys.append(y)
    return {"x": xs, "M": Ms, "y": Ys}


# ══════════════════════════════════════════════════════════════════════
# 좌굴 (Euler)
# ══════════════════════════════════════════════════════════════════════

# 유효길이계수 K. **이론값과 설계권장값을 둘 다 싣는다.**
#
# 근거: AISC/LRFD "Table C-C2.1, K values for columns" (현 AISC 360 Commentary
# Table C-A-7.1 과 동일 내용). MIT OCW 1.51 이 스캔본을 공개하고 있어 원표를 직접
# 확인했다 — https://web.mit.edu/1.51/www/pdf/3/c-c2-1.pdf
# 표의 두 행 라벨이 "Theoretical K value" 와 "Recommended design value when ideal
# conditions are approximated" 다.
#
# ⚠️ **이론값을 쓰면 P_cr 을 과대평가한다** (P_cr ∝ 1/K²):
#     고정-핀   (0.80/0.70)² = 1.306 -> +30.6 %
#     고정-고정 (0.65/0.50)² = 1.69  -> +69 %
#     고정-자유 (2.10/2.00)² = 1.103 -> +10.3 %
#     핀-핀     이론 = 설계 = 1.0    -> 차이 없음 (진짜 핀은 회전구속이 실제로 0)
# 차이의 이유는 표 라벨 그대로다: 실제 접합은 "무한 강성 고정"도 "완전 자유 핀"도
# 아니다. 사람이 타는 설계이므로 **판정은 설계권장값(k_design)으로 한다.**
#
# 이론 고정-핀은 표에 0.7 로 인쇄돼 있다. tan(x)=x 의 정확한 근은 0.6991556596…
# (Yaw 2019, Walla Walla Univ. 기술노트에서 유도 확인). 여기서는 표기값 0.699 를
# 이론값으로 두되 **판정에는 쓰지 않는다**.
END_COND = {
    "pinned":  {"label": "핀 – 핀",     "k": 1.0,   "k_design": 1.00},
    "fixfree": {"label": "고정 – 자유",  "k": 2.0,   "k_design": 2.10},
    "fixpin":  {"label": "고정 – 핀",    "k": 0.699, "k_design": 0.80},
    "fixfix":  {"label": "고정 – 고정",  "k": 0.5,   "k_design": 0.65},
}


def euler_buckling(E: float, I: float, L: float, end: str, A: float) -> dict:
    """P_cr = π²EI/(kL)².  압축 부재에는 반드시 압축탄성계수를 쓸 것.

    **`P_cr` 은 설계권장 K 로 계산한 값이다**(AISC 표, 위 END_COND 주석 참조).
    이론 K 로 계산한 값은 `P_cr_theory` 로 따로 낸다 — 둘을 비교해야 "이 접합을
    얼마나 고정으로 믿느냐"가 얼마짜리 가정인지 보인다. 2026-08-15 이전에는
    이론값 하나만 냈고, 고정-고정을 고르면 P_cr 을 **69 % 과대평가**했다.
    """
    ec = END_COND[end]
    k_th = ec["k"]
    k = ec["k_design"]
    Le = k * L
    Le_th = k_th * L
    P_cr = math.pi ** 2 * E * I / Le ** 2 if Le else float("inf")
    P_cr_th = math.pi ** 2 * E * I / Le_th ** 2 if Le_th else float("inf")
    r = math.sqrt(I / A) if A else 0.0
    note = ""
    if abs(k - k_th) > 1e-12:
        note = ("설계권장 K=%.2f 로 판정한다. 이론 K=%.3f 를 쓰면 P_cr 이 %.0f %% "
                "높게 나오지만 실제 접합은 이상적 고정/핀이 아니다 (AISC 표)"
                % (k, k_th, (P_cr_th / P_cr - 1.0) * 100.0))
    return {
        "P_cr": P_cr, "k": k, "Le": Le,
        "P_cr_theory": P_cr_th, "k_theory": k_th,
        "slenderness": Le / r if r else float("inf"),
        "sigma_cr": P_cr / A if A else float("inf"),
        "label": ec["label"], "note": note,
    }


# ══════════════════════════════════════════════════════════════════════
# 응력집중 — Noda, Takase & Monda (1997) Int. J. Fatigue 19(1):75-84
# ══════════════════════════════════════════════════════════════════════
# 계단형 평판(stepped flat bar)의 어깨 필렛. 공칭응력은 순단면(폭 d) 기준.
#   D : 큰 쪽 폭, d : 작은 쪽 폭, rho : 필렛 반경
#   h = (D-d)/2, a = d/2, lam = 2h/D, eps = 2rho/D
# 원문 PDF: https://nao3886noda.sakura.ne.jp/thesis/pdf/773.pdf

_NODA_M = {"tension": 1.6, "bending": 1.4}

# 보정계수 Kt/KtN 5차식 (인장, 0.1 < eps <= 1.0, 0.02 <= lam <= 1.0)
# 각 항은 eps 의 2차식. 원문 Appendix II.
_NODA_CORR_TENSION = [
    (0.9960,  0.0036, -0.0009),
    (0.3277, -0.4241,  0.2786),
    (-1.5500, 3.6049, -2.4421),
    (3.8632, -8.0532,  4.6901),
    (-4.3296, 5.3136, -1.9942),
    (1.6912, -0.4402, -0.5356),
]


def _kt_shallow(h: float, rho: float) -> float:
    """Kts — 얕은 노치 극한 (반무한 평판 필렛 KtF). 원문 식 (5a)/(5b), 오차 <0.2 %."""
    KtH = 1.0 + math.sqrt(h / rho)
    xi = math.sqrt(h / rho)
    if xi <= 1.0:
        f = 1.000 + 0.159 * xi - 0.127 * xi ** 2 + 0.050 * xi ** 3
    else:
        eta = math.sqrt(rho / h)
        f = 1.106 + 0.016 * eta - 0.059 * eta ** 2 + 0.019 * eta ** 3
    return f * KtH


def _kt_deep(a: float, rho: float, mode: str) -> float:
    """Ktd — 깊은 노치 극한. 원문 식 (9) 인장 / (10) 굽힘."""
    ar = a / rho
    s = math.sqrt(ar)
    at = math.atan(s)
    if mode == "tension":
        return 2 * (ar + 1) * s / ((ar + 1) * at + s)
    return 4 * ar * s / (3 * (s + (ar - 1) * at))


def kt_fillet(D: float, d: float, rho: float, mode: Literal["tension", "bending"] = "tension") -> dict:
    """계단형 평판 어깨 필렛의 Kt.

    반환의 kt 는 보정계수까지 적용한 값(인장), 굽힘은 보정계수 미확보라 KtN 단계까지.
    """
    if not (D > d > 0):
        raise ValueError("D > d > 0 이어야 합니다")
    if rho <= 0:
        raise ValueError("필렛 반경은 0보다 커야 합니다")

    h = (D - d) / 2
    a = d / 2
    lam = 2 * h / D
    eps = 2 * rho / D

    Kts = _kt_shallow(h, rho)
    Ktd = _kt_deep(a, rho, mode)
    m = _NODA_M[mode]

    s1, s2 = Kts - 1.0, Ktd - 1.0
    if s1 <= 0 or s2 <= 0:
        KtN = 1.0
    else:
        KtN = s1 * s2 / (s1 ** m + s2 ** m) ** (1 / m) + 1.0

    corr = 1.0
    corr_valid = False
    if mode == "tension" and 0.1 < eps <= 1.0 and 0.02 <= lam <= 1.0:
        corr = sum(
            (c0 + c1 * eps + c2 * eps ** 2) * lam ** i
            for i, (c0, c1, c2) in enumerate(_NODA_CORR_TENSION)
        )
        corr_valid = True

    return {
        "kt": KtN * corr,
        "KtN": KtN, "Kts": Kts, "Ktd": Ktd,
        "h": h, "a": a, "lambda": lam, "eps": eps,
        "m": m, "corr": corr, "corr_valid": corr_valid,
        "mode": mode,
        "note": (
            "보정계수 적용 (오차 <1 %)" if corr_valid else
            ("굽힘 보정계수 미확보 — KtN 단계까지만" if mode == "bending"
             else f"보정계수 유효범위 밖 (eps={eps:.3f}, lam={lam:.3f}) — KtN 사용")
        ),
        "nominal": "순단면(폭 d) 기준",
    }


def kt_curve(D: float, d_over_D: float, mode: str = "tension", n: int = 60) -> dict:
    """R/d 를 훑으며 Kt 곡선. 그래프용."""
    d = D * d_over_D
    h = (D - d) / 2
    xs, ys = [], []
    if h <= 0:
        return {"x": xs, "y": ys}
    for i in range(1, n + 1):
        rt = 0.02 + (1.2 - 0.02) * (i - 1) / (n - 1)   # rho/d
        rho = rt * d
        try:
            r = kt_fillet(D, d, rho, mode)
        except ValueError:
            continue
        xs.append(rt); ys.append(r["kt"])
    return {"x": xs, "y": ys}


# ══════════════════════════════════════════════════════════════════════
# 재료 — 문헌 보간
# ══════════════════════════════════════════════════════════════════════

def _lerp(pts: list[dict], x: float, kx: str, ky: str) -> tuple[float, bool]:
    if not pts:
        return 0.0, True
    pts = sorted(pts, key=lambda p: p[kx])
    if x <= pts[0][kx]:
        return pts[0][ky], x < pts[0][kx]
    if x >= pts[-1][kx]:
        return pts[-1][ky], x > pts[-1][kx]
    for a, b in zip(pts, pts[1:]):
        if a[kx] <= x <= b[kx]:
            t = (x - a[kx]) / (b[kx] - a[kx]) if b[kx] != a[kx] else 0.0
            return a[ky] + t * (b[ky] - a[ky]), False
    return pts[-1][ky], True


def material(infill: float, wall: float) -> dict:
    """인필·벽 조합의 추정 물성.

    ⚠️ 벽 배율과 인필값은 서로 다른 논문에서 왔다. 곱셈은 가정이다.

    E 값이 두 계통으로 갈린다 — 버그가 아니라 문헌 산포다
    ------------------------------------------------------
    여기서 내는 E 는 인필 데이터셋 [1](PMC11315003, Bambu X1C, 허니콤,
    ISO 527-2) 보간값이라 인필 100 % 에서 1051.2 MPa 다. 그런데 재료상수
    표의 `E_TENSILE` 은 [7](PMC6981541, 인필 90 %, ASTM D638) 의
    2388.8 MPa 로 **2.27배** 차이가 난다. 둘 다 원문 확인된 값이다.
    원인은 `docs/01` 이 규명했다 — 인필·측정법·재료등급.

    **낮은 쪽을 쓴다.** 처짐은 E 에 반비례하므로 낮은 E 가 처짐을 크게
    내고, 그쪽이 보수적이기 때문이다. 좌굴은 별도로 `E_COMPRESSIVE`
    (1370.2, 압축시험 실측)를 쓴다 — 압축 부재에 인장계수를 쓰면 안 된다.
    """
    ts_i, cl_i = _lerp(data.INFILL, infill, "infill", "ts")
    e_i, _ = _lerp([r for r in data.INFILL if not r["e_excluded"]], infill, "infill", "e")
    ts_w, cl_w = _lerp(data.WALL, wall, "wall", "ts")
    ref = next(w["ts"] for w in data.WALL if w["wall"] == data.WALL_REF)
    factor = ts_w / ref
    max_wall = max(w["wall"] for w in data.WALL)
    return {
        "ts_infill": ts_i, "E": e_i, "wall_factor": factor,
        "ts": ts_i * factor,
        "clamped_infill": cl_i, "clamped_wall": cl_w,
        "max_wall": max_wall,
        "E_alt": data.E_TENSILE,
        "E_ratio": data.E_TENSILE / e_i if e_i else None,
        "E_note": f"E {e_i:.0f} MPa 는 인필 데이터셋[1] 보간값이다. 재료상수표의 "
                  f"인장 E {data.E_TENSILE:.1f} MPa[7] 와 "
                  f"{data.E_TENSILE / e_i:.2f}배 차이가 나는데 둘 다 원문 확인값이다 "
                  f"(원인: 인필·측정법·재료등급, docs/01). "
                  f"**낮은 쪽을 쓴다 — 처짐이 크게 나와 보수적이기 때문이다.** "
                  f"좌굴에는 압축 실측 {data.E_COMPRESSIVE:.1f} MPa 를 따로 쓴다.",
        "assumption": "강도 = 인필값 × 벽배율. 두 독립 실험의 곱이며 상호작용은 미측정.",
    }


def regression_ts(speed: float, layer: float, line_w: float, infill: float) -> dict:
    """PMC12300564 회귀식. 유효범위 이탈 인자를 함께 반환."""
    rg = data.REGRESSION
    c = rg["coef"]
    ts = (rg["const"] + c["speed"] * speed + c["layer"] * layer
          + c["line_w"] * line_w + c["infill"] * infill)
    oor = []
    for key, val, name in (("speed", speed, "속도"), ("layer", layer, "레이어"),
                           ("line_w", line_w, "선폭"), ("infill", infill, "인필")):
        lo, hi = rg["valid"][key]
        if val < lo or val > hi:
            oor.append(name)
    return {"ts": ts, "out_of_range": oor, "r2": rg["r2"]}


def nozzle_layer(nozzle: float, layer: float) -> dict:
    """r = N/L 판정. Kuznetsov 2018, R²=0.958."""
    nl = data.NOZZLE_LAYER
    r = nozzle / layer if layer else float("inf")
    zone = next((z for z in nl["zones"] if r < z["max"]), nl["zones"][-1])
    penalty = nl["penalty_coef"] / r ** nl["penalty_exp"] if r > 0 else float("inf")
    return {
        "r": r, "penalty": penalty, "zone": zone,
        "layer_for_r2": nozzle / 2, "layer_for_r4": nozzle / 4,
    }


# ══════════════════════════════════════════════════════════════════════
# 한계 검증
# ══════════════════════════════════════════════════════════════════════

def limits(sigma_local: float, ts: float) -> list[dict]:
    """크리프·피로 한계 판정."""
    cl = data.CREEP["limit"]
    cr = data.CREEP["rupture_stress"]
    fat = data.FATIGUE["limit_pct"] / 100 * ts
    out = []

    if sigma_local <= cl:
        st, pill = "ok", "안전"
    elif sigma_local <= cr:
        st, pill = "warn", "경계"
    else:
        st, pill = "bad", "파단 구간"
    out.append({
        "key": "크리프 (지속하중)", "state": st, "pill": pill,
        "value": sigma_local, "limit": cl,
        "desc": f"25 °C에서 {cl} MPa는 3 h 무파단, {cr} MPa는 "
                f"{data.CREEP['rupture_hours'][0]}–{data.CREEP['rupture_hours'][1]} h 만에 파단.",
    })

    out.append({
        "key": "피로 (반복하중)",
        "state": "ok" if sigma_local <= fat else "bad",
        "pill": "여유" if sigma_local <= fat else "초과",
        "value": sigma_local, "limit": fat,
        "desc": f"UTS의 {data.FATIGUE['limit_pct']} % = {fat:.2f} MPa에서 약 10만 사이클. "
                f"노치가 있으면 수명이 절반으로 줄어든다.",
    })
    return out


def stress_field(case: str, load: float, L: float, I: float, c: float,
                 nx: int = 140, ny: int = 49) -> dict:
    """보 전 길이에 걸친 굽힘응력 분포 σ(x, y) = M(x)·y / I.

    Euler-Bernoulli 보 이론의 정확해다 (FEA 근사가 아니다).
    y 는 중립축 기준 (-c ~ +c). 대칭 단면이면 단면 형상과 무관하게 성립한다.
    부호: + 인장, − 압축.
    """
    dg = beam_diagram(case, load, L, 1.0, 1.0, nx)   # E, I 는 M 계산에 무관
    xs = dg["x"]
    Ms = dg["M"]
    ys = [-c + 2 * c * j / (ny - 1) for j in range(ny)]
    grid = [[(M * y / I) if I else 0.0 for M in Ms] for y in ys]
    flat = [v for row in grid for v in row]
    return {
        "x": xs, "y": ys, "sigma": grid,
        "max": max(flat), "min": min(flat),
        "max_abs": max(abs(min(flat)), abs(max(flat))),
        "note": "σ = M(x)·y/I — 보 이론 정확해. FEA 아님. 응력집중(필렛·구멍)은 미포함.",
    }


def stress_profile(case: str, load: float, L: float, I: float, c: float, ny: int = 41) -> dict:
    """최대 모멘트 단면에서의 σ vs y 프로파일."""
    cs = BEAM_CASES[case]
    M = cs["M"] * load * (L ** 2 if cs["dist"] else L)
    ys = [-c + 2 * c * j / (ny - 1) for j in range(ny)]
    return {"y": ys, "sigma": [M * y / I if I else 0.0 for y in ys], "M": M}


def thermal_contraction(L: float, dT: float, alpha: float = 68e-6,
                        E: float = None, A: float = None) -> dict:
    """냉각 수축량과 완전구속 시 응력·힘. 워핑 검토용."""
    E = data.E_TENSILE if E is None else E
    dL = L * alpha * dT
    strain = alpha * dT
    sigma = E * strain
    return {
        "dL": dL, "strain": strain, "sigma": sigma,
        "force": sigma * A if A else None,
        "note": "완전구속 상한값. 실제로는 접착 양보와 응력이완으로 더 작다.",
    }


# ══════════════════════════════════════════════════════════════════════
# 모서리 처리 — 필렛 vs 챔퍼 vs 각진 모서리
# ══════════════════════════════════════════════════════════════════════
# ⚠️ 필렛만 검증된 공식(Noda 1997)이 있다. 챔퍼·각진 모서리의 Kt 는
#    피어리뷰 출처를 확보하지 못했고, 아래 값은 CNC 설계 블로그에서 온
#    [커뮤니티-검증안됨] 등급이다. 범위로만 쓰고 단일값으로 신뢰하지 말 것.

CORNER_KT = {
    "sharp":   {"label": "각진 모서리", "kt": (3.0, 4.0), "grade": "커뮤니티-검증안됨"},
    "chamfer": {"label": "챔퍼 45°",   "kt": (1.5, 2.0), "grade": "커뮤니티-검증안됨"},
}


def allowable_load(sigma_allow: float, S: float, kt: float, case: str, L: float) -> dict:
    """이 형상이 견딜 수 있는 하중.

    허용 국부응력 = sigma_allow  →  허용 공칭응력 = sigma_allow / kt
    M_allow = 허용 공칭응력 × S,  하중은 보 케이스의 M 계수로 역산.
    """
    cs = BEAM_CASES[case]
    sig_nom = sigma_allow / kt if kt else 0.0
    M_allow = sig_nom * S
    denom = cs["M"] * (L ** 2 if cs["dist"] else L)
    return {
        "sigma_nominal_allow": sig_nom,
        "M_allow": M_allow,
        "load_allow": M_allow / denom if denom else float("inf"),
        "unit": "N/mm" if cs["dist"] else "N",
    }


def corner_compare(D: float, d: float, rho: float, mode: str,
                   sigma_allow: float, S: float, case: str, L: float) -> list[dict]:
    """각진 모서리 / 챔퍼 / 필렛의 허용하중 비교.

    필렛만 Noda 공식으로 정확히 계산한다. 나머지는 범위 추정이며 등급을 낮춰 표시.
    """
    out = []
    try:
        kt_f = kt_fillet(D, d, rho, mode)["kt"]
    except ValueError:
        kt_f = None

    for key in ("sharp", "chamfer"):
        c = CORNER_KT[key]
        lo, hi = c["kt"]
        a_lo = allowable_load(sigma_allow, S, hi, case, L)   # Kt 큰 쪽 = 하중 작은 쪽
        a_hi = allowable_load(sigma_allow, S, lo, case, L)
        out.append({
            "key": key, "label": c["label"], "grade": c["grade"], "verified": False,
            "kt_lo": lo, "kt_hi": hi,
            "load_lo": a_lo["load_allow"], "load_hi": a_hi["load_allow"],
            "unit": a_lo["unit"],
        })

    if kt_f is not None:
        a = allowable_load(sigma_allow, S, kt_f, case, L)
        out.append({
            "key": "fillet", "label": f"필렛 R={rho:g}", "grade": "논문-검증됨 (Noda 1997)",
            "verified": True, "kt_lo": kt_f, "kt_hi": kt_f,
            "load_lo": a["load_allow"], "load_hi": a["load_allow"], "unit": a["unit"],
        })

    # Kt=1 (응력집중 없음) 이론 상한
    a1 = allowable_load(sigma_allow, S, 1.0, case, L)
    out.append({
        "key": "ideal", "label": "응력집중 없음 (Kt=1)", "grade": "이론 상한",
        "verified": True, "kt_lo": 1.0, "kt_hi": 1.0,
        "load_lo": a1["load_allow"], "load_hi": a1["load_allow"], "unit": a1["unit"],
    })
    return out


# ══════════════════════════════════════════════════════════════════════
# 질량 · 최적 조합 탐색
# ══════════════════════════════════════════════════════════════════════

def solid_fraction(shape: str, dims: list[float], wall: float,
                   line_w: float, infill: float) -> dict:
    """단면에서 실제로 재료가 차지하는 비율.

    벽 = 둘레 × (벽개수 × 선폭), 코너 중복분 보정.
    나머지 코어에 인필 비율만큼 재료가 있다고 본다.
    ⚠️ 상하 솔리드 레이어는 단면 계산이라 반영되지 않는다.
    """
    sec = section_props(shape, dims)
    A = sec["A"]
    t = wall * line_w

    if shape == "rect":
        b, h = dims[0], dims[1]
        peri = 2 * (b + h)
    elif shape == "circle":
        peri = math.pi * dims[0]
    elif shape == "tube":
        peri = math.pi * (dims[0] + dims[1])
    elif shape == "box":
        peri = 2 * (dims[0] + dims[1])
    else:  # ibeam — 둘레 근사
        B, H, tw, tf = dims[0], dims[1], dims[2], dims[3]
        peri = 2 * (2 * B + H + 2 * (B - tw))

    wall_area = min(peri * t - 4 * t ** 2, A)      # 코너 중복 보정, A 초과 방지
    wall_area = max(wall_area, 0.0)
    core_area = max(A - wall_area, 0.0)
    mat_area = wall_area + core_area * infill / 100.0
    return {
        "A": A, "wall_area": wall_area, "core_area": core_area,
        "material_area": mat_area,
        "fraction": mat_area / A if A else 0.0,
        "wall_t": t,
    }


def optimize(shape: str, dims: list[float], line_w: float,
             case: str, load: float, span: float,
             infills: list[float] = None, walls: list[int] = None) -> dict:
    """인필 × 벽 조합을 훑어 강도·질량·안전율 격자를 만든다.

    ⚠️ 강도는 material() 을 쓰므로 '벽배율 × 인필값' 가정이 그대로 들어간다.
    """
    infills = infills or [i for i in range(10, 101, 5)]
    walls = walls or [1, 2, 3]
    sec = section_props(shape, dims)
    rows = []
    for w in walls:
        for inf in infills:
            m = material(inf, w)
            sf_geom = solid_fraction(shape, dims, w, line_w, inf)
            b = beam(case, load, span, m["E"], sec["I"], sec["c"])
            rows.append({
                "wall": w, "infill": inf,
                "ts": m["ts"], "E": m["E"],
                "frac": sf_geom["fraction"],
                "sigma": b["sigma"], "delta": b["delta"],
                "sf": m["ts"] / b["sigma"] if b["sigma"] else float("inf"),
                "ts_per_mass": m["ts"] / sf_geom["fraction"] if sf_geom["fraction"] else 0.0,
                "clamped": m["clamped_wall"] or m["clamped_infill"],
            })
    best_ts = max(rows, key=lambda r: r["ts"])
    best_eff = max(rows, key=lambda r: r["ts_per_mass"])
    ok = [r for r in rows if r["sf"] >= 2.0]
    lightest_ok = min(ok, key=lambda r: r["frac"]) if ok else None
    return {
        "rows": rows, "infills": infills, "walls": walls,
        "best_strength": best_ts, "best_efficiency": best_eff,
        "lightest_safe": lightest_ok,
        "note": "강도는 '인필값 × 벽배율' 가정에 기반한다. 질량은 단면 기하로 계산했고 "
                "상하 솔리드 레이어는 미반영이다.",
    }


# ══════════════════════════════════════════════════════════════════════
# 기어 — Lewis
# ══════════════════════════════════════════════════════════════════════
# Shigley's Mechanical Engineering Design 10th ed. Table 14-2
# 압력각 20°, full-depth
LEWIS_Y = [
    (12, 0.245), (13, 0.261), (14, 0.277), (15, 0.290), (16, 0.296),
    (17, 0.303), (18, 0.309), (19, 0.314), (20, 0.322), (21, 0.328),
    (22, 0.331), (24, 0.337), (26, 0.346), (28, 0.353), (30, 0.359),
    (34, 0.371), (38, 0.384), (43, 0.397), (50, 0.409), (60, 0.422),
    (75, 0.435), (100, 0.447), (150, 0.460), (300, 0.472),
]

# Gleason 시스템 최소 피니언 잇수 (축각 90°, 압력각 20°)
BEVEL_MIN_TEETH = {
    "straight": [(1.00, 16), (1.13, 15), (1.43, 14), (2.31, 13)],
    "spiral":   [(1.00, 17), (1.13, 16), (1.27, 15), (1.43, 14), (1.69, 13), (2.17, 12)],
}


# 20° 압력각 full-depth 인벌류트의 **언더컷 개시 잇수**. 이보다 적으면 커터가
# 이뿌리를 파고들어 실제 이 두께가 표가 가정한 형상보다 얇아진다 —
# 표의 Y 를 그대로 쓰면 **뿌리 강도를 과대평가**한다.
#   z_min = 2k/sin²φ = 2·1.0/sin²20° = 17.1  (k=1 full-depth)
UNDERCUT_MIN_TEETH = 17


def lewis_y(z: float) -> float:
    """잇수 z 의 Lewis 형상계수. 표 내 선형보간.

    **표 아래는 거부한다.** 2026-08-16 이전에는 z=8 에도 z=12 의 값(0.245)을
    조용히 돌려줬다 — 데이터가 없는 구간에서 **비보수적으로 클램프**한 것이다.
    `main.py` 가 `gear_z ≥ 6` 을 허용하므로 도달 가능한 경로였다(D-38).

    위쪽 클램프는 유지한다 — Y 는 잇수가 늘수록 **포화**하므로 물리적이다."""
    if z < LEWIS_Y[0][0]:
        raise ValueError(
            "잇수 %g 는 Lewis 표(Shigley Table 14-2, 20° full-depth) 최소 %g "
            "미만이다. 이 구간은 데이터가 없고 클램프는 뿌리 강도를 "
            "과대평가한다 — 잇수를 늘리거나 전위(profile shift)를 쓰고 그때는 "
            "이 함수를 쓰지 마라" % (z, LEWIS_Y[0][0]))
    if z == LEWIS_Y[0][0]:
        return LEWIS_Y[0][1]
    if z >= LEWIS_Y[-1][0]:
        return LEWIS_Y[-1][1]
    for (z1, y1), (z2, y2) in zip(LEWIS_Y, LEWIS_Y[1:]):
        if z1 <= z <= z2:
            return y1 + (y2 - y1) * (z - z1) / (z2 - z1)
    return LEWIS_Y[-1][1]


def gear(torque: float, z: float, module: float, face: float,
         kind: str = "spur", pitch_angle: float = 45.0,
         allow: float = None) -> dict:
    """Lewis 굽힘식으로 이뿌리 응력.

    torque [N·mm], module [mm], face = 치폭 b [mm], pitch_angle = 피치원추각 [deg] (베벨)
    sigma = Wt / (b · m · Y)
    베벨은 Tredgold 근사로 상당잇수 zv = z / cos(delta) 를 써서 Y 를 조회.
    """
    allow = data.CREEP["limit"] if allow is None else allow
    d_pitch = module * z
    Wt = 2 * torque / d_pitch if d_pitch else float("inf")
    if kind == "bevel":
        zv = z / math.cos(math.radians(pitch_angle))
    else:
        zv = z
    Y = lewis_y(zv)
    sigma = Wt / (face * module * Y) if face * module * Y else float("inf")
    warn = []
    if z < UNDERCUT_MIN_TEETH:
        warn.append(
            "잇수 %g 는 언더컷 개시 %d 미만이다 — 커터가 이뿌리를 파고들어 "
            "실제 이 두께가 Lewis 표가 가정한 형상보다 얇다. 표의 Y 를 그대로 "
            "쓰면 **뿌리 강도를 과대평가**한다(D-38). 전위기어를 쓰거나 "
            "잇수를 %d 이상으로 올려라" % (z, UNDERCUT_MIN_TEETH,
                                          UNDERCUT_MIN_TEETH))
    return {
        "d_pitch": d_pitch, "Wt": Wt, "zv": zv, "Y": Y, "sigma": sigma,
        "allow": allow, "sf": allow / sigma if sigma else float("inf"),
        "b_over_m": face / module if module else 0.0,
        "warn": warn,
    }


def bevel_min_teeth(ratio: float, kind: str = "straight") -> dict:
    """Gleason 시스템 최소 피니언 잇수. 표 보간(계단식, 보수적으로 큰 값)."""
    tbl = BEVEL_MIN_TEETH[kind]
    best = tbl[0][1]
    for r, z in tbl:
        if ratio >= r:
            best = z
    return {"min_teeth": best, "table": tbl}


def gear_y_curve(z_from: int = 12, z_to: int = 60) -> dict:
    """잇수 대비 Lewis Y, 그리고 고정 피치원 지름에서의 상대 이뿌리응력 (∝ z/Y)."""
    xs, ys, rel = [], [], []
    base = None
    for z in range(z_from, z_to + 1):
        Y = lewis_y(z)
        v = z / Y
        if base is None:
            base = v
        xs.append(z); ys.append(Y); rel.append(v / base)
    return {"z": xs, "Y": ys, "rel_stress": rel}


# ══════════════════════════════════════════════════════════════════════
# 그래프용 시리즈
# ══════════════════════════════════════════════════════════════════════

def series_infill() -> dict:
    return {
        "x": [r["infill"] for r in data.INFILL],
        "ts": [r["ts"] for r in data.INFILL],
        "ts_sd": [r["ts_sd"] for r in data.INFILL],
        "e": [r["e"] for r in data.INFILL],
        "e_sd": [r["e_sd"] for r in data.INFILL],
        "e_excluded": [r["e_excluded"] for r in data.INFILL],
    }


def series_sn() -> dict:
    """S-N. 시편 종류별로 분리."""
    out: dict[str, dict] = {}
    for r in data.FATIGUE["sn"]:
        g = out.setdefault(r["spec"], {"n": [], "amp": []})
        for nf in r["nf"]:
            g["n"].append(nf)
            g["amp"].append(r["amp"])
    return out


def series_nl() -> dict:
    nl = data.NOZZLE_LAYER
    pts = sorted(({"r": r["nozzle"] / r["layer"], "ufs": r["ufs"], "mode": r["mode"]}
                  for r in nl["raw"]), key=lambda p: p["r"])
    xs, ys = [], []
    for i in range(80):
        r = 0.9 + (7.0 - 0.9) * i / 79
        xs.append(r)
        ys.append(nl["penalty_coef"] / r ** nl["penalty_exp"])
    return {"points": pts, "curve_x": xs, "curve_y": ys}


def series_beam(case: str, load: float, L: float, E: float, I: float) -> dict:
    return beam_diagram(case, load, L, E, I)


def series_buckling(E: float, I: float, A: float, end: str,
                    L_from: float = 10, L_to: float = 400, n: int = 80) -> dict:
    xs, ys = [], []
    for i in range(n):
        L = L_from + (L_to - L_from) * i / (n - 1)
        xs.append(L)
        ys.append(euler_buckling(E, I, L, end, A)["P_cr"])
    return {"x": xs, "y": ys}


# ─────────────────────────────────────────────────────────────────────────
# 크리프 — Kohlrausch 늘어진 지수 (stretched exponential)
#   J(t) = J0 · exp((t/τ)^m)          Fischbach & Weinberg 2023
#   처짐은 컴플라이언스에 비례하므로  δ(t) = δ_elastic · J(t)/J0
# ─────────────────────────────────────────────────────────────────────────

# 숙성시간 te[h] → (m, τ[s]).  출력 직후일수록 τ 가 작아 빨리 처진다
CREEP_AGING = [
    (1.25, 0.35, 1.09e5),
    (2.5, 0.36, 1.40e5),
    (5.0, 0.35, 2.38e5),
    (10.0, 0.35, 4.19e5),
    (20.0, 0.34, 7.58e5),
]
# 외삽 상한은 문헌(Fischbach & Weinberg 2023)에서 나온 값이라 data 가 진실원천이다.
# 2026-08-15 이전에는 여기에 24.0 을 다시 적어 두 곳이 갈릴 수 있었다 — PDG G1 이 잡았다.
CREEP_VALID_H = data.CREEP_J["valid_hours"]   # 이 이상 외삽 금지
CREEP_SIGMA_TEST = 4.8      # MPa — 측정 응력


def creep_params(aging_h: float) -> tuple:
    """숙성시간(h)에 대한 (m, τ).  표 밖이면 양 끝값으로 고정한다.

    τ 는 te 에 대해 거의 선형이 아니라 멱함수적으로 늘어나므로
    표 안에서는 log-log 선형보간한다.
    """
    rows = CREEP_AGING
    if aging_h <= rows[0][0]:
        return rows[0][1], rows[0][2]
    if aging_h >= rows[-1][0]:
        return rows[-1][1], rows[-1][2]
    for i in range(len(rows) - 1):
        t0, m0, tau0 = rows[i]
        t1, m1, tau1 = rows[i + 1]
        if t0 <= aging_h <= t1:
            f = (math.log(aging_h) - math.log(t0)) / (math.log(t1) - math.log(t0))
            m = m0 + (m1 - m0) * f
            tau = math.exp(math.log(tau0) + (math.log(tau1) - math.log(tau0)) * f)
            return m, tau
    return rows[-1][1], rows[-1][2]


def creep_factor(hours: float, aging_h: float = 5.0) -> dict:
    """t 시간 뒤 컴플라이언스 배율 J(t)/J0.

    hours    : 하중 유지 시간 [h]
    aging_h  : 출력 후 하중 걸기까지 방치한 시간 [h] (물리적 숙성)
    """
    if hours < 0:
        raise ValueError("시간은 음수일 수 없다")
    m, tau = creep_params(aging_h)
    t = hours * 3600.0
    factor = math.exp((t / tau) ** m) if t > 0 else 1.0
    warn = []
    if hours > CREEP_VALID_H:
        warn.append(
            f"{CREEP_VALID_H:.0f} h 초과 외삽입니다. 논문 170 h 실측과 모델이 "
            f"어긋나므로(2.53배 vs 1.79배) 이 값을 쓰지 마십시오"
        )
    if aging_h < CREEP_AGING[0][0]:
        warn.append(f"숙성 {CREEP_AGING[0][0]} h 미만은 측정 범위 밖 — 가장 불리한 값으로 고정했습니다")
    if aging_h > CREEP_AGING[-1][0]:
        warn.append(f"숙성 {CREEP_AGING[-1][0]} h 초과는 측정 범위 밖 — 끝값으로 고정했습니다(실제는 더 유리)")
    return {"factor": factor, "m": m, "tau": tau, "hours": hours,
            "aging_h": aging_h, "warn": warn}


def creep_deflection(delta_elastic: float, hours: float, aging_h: float = 5.0,
                     sigma: float = None) -> dict:
    """탄성 처짐 → t 시간 뒤 처짐.

    sigma 를 주면 측정 응력(4.8 MPa) 대비 얼마나 외삽했는지 경고한다.
    PLA 는 비선형 점탄성이라 응력이 높으면 실제 처짐은 이보다 크다.
    """
    cf = creep_factor(hours, aging_h)
    delta_t = delta_elastic * cf["factor"]
    warn = list(cf["warn"])
    if sigma is not None and sigma > CREEP_SIGMA_TEST:
        warn.append(
            f"측정 응력 {CREEP_SIGMA_TEST} MPa 의 {sigma / CREEP_SIGMA_TEST:.1f} 배로 "
            f"외삽했습니다. 비선형 점탄성이라 실제 처짐은 이보다 큽니다(하한값)"
        )
    return {"delta_elastic": delta_elastic, "delta_t": delta_t,
            "increase": delta_t - delta_elastic,
            "factor": cf["factor"], "m": cf["m"], "tau": cf["tau"],
            "hours": hours, "aging_h": aging_h, "warn": warn}


def creep_curve(delta_elastic: float, hours_max: float = 24.0,
                aging_h: float = 5.0, n: int = 80) -> dict:
    """δ(t) 곡선.  log 간격이라 초반 급상승이 보인다."""
    t_min = 1.0 / 60.0          # 1분
    hours_max = max(hours_max, t_min * 2)
    xs, ys = [], []
    for i in range(n):
        f = i / (n - 1)
        h = math.exp(math.log(t_min) + (math.log(hours_max) - math.log(t_min)) * f)
        xs.append(h)
        ys.append(delta_elastic * creep_factor(h, aging_h)["factor"])
    # **곡선도 경고를 들고 다닌다.** 끝점만 유효범위를 넘어도 그 뒤 구간 전체가
    # 외삽이다 — 그리기만 하고 조용하면 보는 사람이 실측으로 읽는다(D-38).
    warn = list(creep_factor(hours_max, aging_h)["warn"])
    valid_frac = min(1.0, CREEP_VALID_H / hours_max) if hours_max else 1.0
    return {"x": xs, "y": ys, "aging_h": aging_h, "warn": warn,
            "hours_max": hours_max, "valid_hours": CREEP_VALID_H,
            "valid_fraction": valid_frac,
            "extrapolated": hours_max > CREEP_VALID_H}


# ═════════════════════════════════════════════════════════════════════════
# 볼트 체결부 — 관통볼트 + 너트 + 와셔
# ═════════════════════════════════════════════════════════════════════════
#
# ⚠️ 이 절의 허용응력은 **전부 10.0 MPa**(data.CREEP["limit"]) 다.
#    문헌의 FDM PLA 지압강도 60–184 MPa 는 반대심문에서 전부 기각됐다:
#      · 극한값이고 ASTM D5961 의 2 % offset 지압강도(Fbro)가 미보고
#      · 무클램프 핀 · 이중전단이라 볼트+너트+와셔와 하중경로가 다르다
#      · 정적 단조 2 mm/min 뿐 — 크리프·피로 데이터 0
#      · W/D 를 바꾼다면서 W·e·t 를 고정하고 D 만 바꿔 형상비와 절대 지름이 교락
#    참고 상한(BEARING_REF)으로만 남기고 설계에는 쓰지 않는다.
#
# 가장 중요한 결론 — **마찰형 조인트는 불가능하다**
#    PLA 좌면이 10 MPa 를 못 넘으므로 M6 축력 상한이 788.9 N 이다.
#    μ = 0.4 로 봐도 마찰력 315 N < 휠하중 490.5 N.
#    → **모든 조인트를 지압형으로 설계하라.** 볼트 생크가 하중을 받는다.

# ISO 273 medium(관통홀) · ISO 7089(와셔) · ISO 4032(육각너트)
# 값 출처(전 행 공통): 구멍 hole = ISO 273 중간끼움(medium) · 와셔 w_od/w_t =
# ISO 7089(보통 와셔, 200 HV) · 너트 nut_s(대변)/nut_m(높이) = ISO 4032(스타일 1).
# M12 의 hole 12.5 만 예외 — 미끄럼 끼움(아래 주석). 2026-08-18 전수 대조.
#
# **규격 통일(사용자 확정, 2026-08-18)**: 이 차량의 체결류는 **M5 + M12 2종**만
# 쓴다. M3·M4·M6 행은 계산기(워크벤치) 일반용으로 남긴다 — 부품 기본값이
# 이 두 규격 밖이면 `test_parts` 체결류 절이 잡는다.
BOLT = {
    "M3": {"d": 3.0, "hole": 3.4, "w_od":  7.0, "w_t": 0.5, "nut_s":  5.5, "nut_m": 2.4},
    "M4": {"d": 4.0, "hole": 4.5, "w_od":  9.0, "w_t": 0.8, "nut_s":  7.0, "nut_m": 3.2},
    "M5": {"d": 5.0, "hole": 5.5, "w_od": 10.0, "w_t": 1.0, "nut_s":  8.0, "nut_m": 4.7},
    "M6": {"d": 6.0, "hole": 6.6, "w_od": 12.0, "w_t": 1.6, "nut_s": 10.0, "nut_m": 5.2},
    # M12 — 전륜 스터브 축(D-61 결정 ⑤). 생크 ⌀12 가 6001 내경과 직결된다.
    # hole 12.5 는 미끄럼 끼움(베어링은 축이 아니라 내륜 간격튜브로 정렬).
    # 와셔 ISO 7089(⌀24×2.5) · 너트 ISO 4032(s18, m10.8).
    "M12": {"d": 12.0, "hole": 12.5, "w_od": 24.0, "w_t": 2.5, "nut_s": 18.0,
            "nut_m": 10.8},
}

K_TORQUE = 0.20       # 토크계수. VDI 2230 역산 0.186–0.192 를 올림. 강-강 좌면
# **처방(T_max) 계산용 하한.** T = K·F·d 에서 F = T/(K·d) 이므로 같은 토크로
# 생기는 축력은 **K 가 낮을수록 크다** — 처방 토크를 K 상단(0.20)으로 만들면
# 실제 K 가 0.186 인 볼트에서 좌면 한계를 8 % 초과한다(D-51, 감사 확정).
# 처방은 하한으로, 역산(가한 토크 → 축력 추정)은 상황별 보수 방향으로.
K_TORQUE_LOW = 0.186
K_DIR_PARA = 0.241    # 볼트축 ∥ 층일 때 감쇄. Reverte 2020 Upright/Flat **인장**비
                      # 11.5/47.8 이다. 지압 실측이 아니라 빌려온 값이다
DYN_FACTOR = 2.0      # 사람 탑승 동하중 배수. ⚠️ 근거없음
HOLE_A, HOLE_B = 0.1067, 1.2000          # Δ(h) = a + b·h [mm], R²=0.9908
NUT_POCKET_S, NUT_POCKET_M = 0.25, 0.20  # ⚠️ 근거없음 (출처 2곳이 4배 차이)
ILSS = 11.4           # 층간전단강도 [MPa]. Reverte 2020 Flat, ASTM D2344

# 배치 최소비. 항목마다 근거 강도가 다르다 — grade 를 반드시 같이 보여줄 것
LAYOUT_MIN = {
    "e1_D": {"min": 3.0, "rec": 5.0, "label": "하중방향 끝면거리 e1/D",
             "src": "ASTM D5961-13 §2.1 규격 요구값 · 권장 5.0 은 Hertel 2024 포화점",
             "grade": "규격-원문확인"},
    "e2_D": {"min": 3.0, "rec": 3.0, "label": "직각 가장자리거리 e2/D",
             "src": "W/D ≥ 6 의 절반에서 유도", "grade": "⚠️유도값 — 직접 근거 없음"},
    "W_D":  {"min": 6.0, "rec": 6.0, "label": "부재 폭 W/D",
             "src": "ASTM D5961-13 §2.1", "grade": "규격-원문확인"},
    "p1_D": {"min": 4.0, "rec": 4.0, "label": "하중방향 볼트간격 p1/D",
             "src": "ASCE Pre-Standard LRFD Pultruded FRP 2010 s_min = 4d",
             "grade": "⚠️비-PLA 대용 — FDM PLA 근거 0건"},
}

# 참고 상한 — **설계에 쓰지 말 것.** 여유가 얼마나 되는지 보여주는 용도
BEARING_REF = {
    "value": 107.0, "sd": 1.0,
    "cond": "ASTM D5961-13 이중전단 무클램프 핀, D=6·t=5·W=36·e=18, "
            "인필 100 %·벽 2·±45°·레이어 0.25, 정적 2 mm/min, n=4, **극한값**",
    "src": "Khosravani 2023, doi:10.3390/polym15071660",
    "grade": "논문-전문확인 · 설계부적합",
}
NET_TENSION_REF = {
    "value": 29.96,
    "cond": "Khosravani D=12: 3595 N / ((36−12)×5). PLA 유일의 net-tension 파괴점",
    "src": "doi:10.3390/polym15071660 Table 2 에서 재계산",
    "grade": "파생-검증필요",
}


def hole_size(bolt: str, layer_h: float = 0.2) -> dict:
    """모델에 뚫어야 할 구멍 지름.

    FDM 구멍은 수축·엘리펀트풋으로 **작게** 나온다. 레이어 두께가 지배 인자다.
        Δ(h) = 0.1067 + 1.2000·h   [mm]   R² = 0.9908 (Zhu 2017 3점 회귀)

    ⚠️ 원 데이터는 **⌀10 mm 단일 지름**이고 인필·벽 개수가 미기재다.
       M3–M6 로의 외삽은 검증되지 않았다. 첫 출력에서 실측하고 보정하라.
    """
    if bolt not in BOLT:
        raise ValueError(f"모르는 볼트: {bolt}. 가능: {', '.join(BOLT)}")
    target = BOLT[bolt]["hole"]
    delta = HOLE_A + HOLE_B * layer_h
    warn = []
    if not (0.1 - 1e-9 <= layer_h <= 0.3 + 1e-9):
        warn.append(f"구멍 보정식 유효범위 0.1–0.3 mm 밖이다(레이어 {layer_h}) — 외삽")
    return {"target": target, "delta": delta, "model": target + delta,
            "layer_h": layer_h, "bolt_d": BOLT[bolt]["d"], "warn": warn,
            "src": "Zhu et al. 2017 ICMIA pp.547-551 — ⌀10 실측 3점 회귀. "
                   "지름 의존성·인필·벽 미검증"}


def nut_pocket(bolt: str) -> dict:
    """육각 너트 포켓 치수. 대변거리(across-flats) 기준.

    ⚠️ **근거 등급 없음.** 확보 출처가 블로그·온라인계산기뿐이고 여유값이
       +0.10 과 +0.4 mm 로 4배 차이난다. 중앙값을 골랐다. 테스트 출력 필수.

    포켓은 **바닥면에 두어라.** PETG 실측이지만 바닥 포켓 M3 풀아웃 1628 N vs
    측면 슬라이드인 843 N 로 1.93배다(CNC Kitchen). 측면은 너트가 시편을 전단한다.
    """
    if bolt not in BOLT:
        raise ValueError(f"모르는 볼트: {bolt}")
    b = BOLT[bolt]
    return {"across_flats": b["nut_s"] + NUT_POCKET_S,
            "depth": b["nut_m"] + NUT_POCKET_M, "chamfer": 0.5,
            "nut_s": b["nut_s"], "nut_m": b["nut_m"],
            "note": "⚠️ 여유값 근거없음 — 테스트 출력으로 확정할 것. 포켓은 바닥면에 둘 것"}


def washer_bearing(bolt: str, preload: float,
                   hole_d: float = None, washer_od: float = None) -> dict:
    """와셔 좌면 압축응력.  A_P = (π/4)(d_w² − d_h²),  p = F/A_P.  VDI 2230"""
    if bolt not in BOLT:
        raise ValueError(f"모르는 볼트: {bolt}")
    b = BOLT[bolt]
    dh = b["hole"] if hole_d is None else hole_d
    dw = b["w_od"] if washer_od is None else washer_od
    if dw <= dh:
        raise ValueError(f"와셔 외경({dw})이 구멍({dh}) 이하다")
    A = math.pi / 4 * (dw * dw - dh * dh)
    return {"A_P": A, "pressure": preload / A if A else float("inf"),
            "washer_od": dw, "hole_d": dh, "preload": preload}


def torque_limit(bolt: str, p_allow: float = None, K: float = K_TORQUE_LOW,
                 hole_d: float = None, washer_od: float = None) -> dict:
    """PLA 좌면이 견디는 최대 축력과 그때의 **처방** 조임 토크.

        F_max = p_allow · A_P
        T_max = K · (d/1000) · F_max      [N·m]

    **처방에는 K 하한(0.186)을 쓴다** — F = T/(K·d) 라 같은 토크로 생기는
    축력은 K 가 낮을수록 크다. 초판은 상단 반올림(0.20)으로 처방해, 실제 K 가
    0.186 인 볼트에서 좌면 한계를 **8 % 초과**하게 만들었다(D-51, 감사 확정).
    관통볼트+너트+와셔 구성에서 PLA 는 회전면이 아니므로 금속 K 범위를 쓴다.
    """
    p_allow = data.CREEP["limit"] if p_allow is None else p_allow
    wb = washer_bearing(bolt, 0.0, hole_d, washer_od)
    F = p_allow * wb["A_P"]
    d = BOLT[bolt]["d"]
    T = K * (d / 1000.0) * F
    mu = 0.3
    return {"A_P": wb["A_P"], "F_max": F, "T_max": T, "p_allow": p_allow, "K": K,
            "friction_capacity": F * mu, "mu": mu,
            "note": f"T_max {T:.3f} N·m 는 일반 클릭식 토크렌치 하한(1–2 N·m)보다 작다. "
                    f"소형 토크 드라이버가 필요하다 — 손감각으로 조이면 반드시 초과한다. "
                    f"이 축력의 마찰 전달력은 μ {mu} 에서 {F * mu:.0f} N 뿐이다"}


def preload_relaxation(preload0: float, hours: float, aging_h: float = 5.0) -> dict:
    """시간에 따른 볼트 축력 손실.  F(t) = F0 · J₀/J(t)

    ⚠️ **역수 근사는 가정이다.** 선형점탄성에서도 J(t)·E(t) ≠ 1 이고,
       J(t) 는 굽힘 크리프이며 볼트 이완은 압축 응력이완이라 물리량이 다르다.
       다만 **보수 방향으로 틀린다** — 600 s 에서 모델 11.6 % vs 압축 실측
       2.0–6.4 %(평균 3.8 %)로 3.05배 과대예측한다. 재조임을 더 자주 하게 만든다.
    """
    cf = creep_factor(hours, aging_h)
    ret = 1.0 / cf["factor"] if cf["factor"] else 1.0
    return {"F0": preload0, "F_t": preload0 * ret, "retention": ret,
            "loss_pct": 100.0 * (1.0 - ret), "hours": hours, "aging_h": aging_h,
            "J": cf["factor"], "warn": list(cf["warn"]),
            "measured_600s": (2.0, 6.4),
            "note": "압축 실측(ISO 3384-1, 600 s, n=270)은 2.0–6.4 %. 이 모델은 "
                    "3.05배 과대예측하는 상한이다. 실제는 그 사이 어딘가다 — "
                    "1 h 이후 FDM PLA 압축 이완 실측은 존재하지 않는다"}


def layout_check(bolt: str, hole_d: float, e1: float, e2: float,
                 pitch: float, width: float, n_bolts: int = 1) -> dict:
    """볼트 배치가 최소비를 만족하는가."""
    D = hole_d
    got = {"e1_D": e1 / D, "e2_D": e2 / D, "W_D": width / D}
    if pitch:
        got["p1_D"] = pitch / D
    rows, bad = [], False
    for k, v in got.items():
        m = LAYOUT_MIN[k]
        ok = v >= m["min"]
        bad = bad or (not ok)
        rows.append({"key": k, "label": m["label"], "value": v,
                     "min": m["min"], "rec": m["rec"], "pass": ok,
                     "state": "ok" if v >= m["rec"] else ("warn" if ok else "bad"),
                     "src": m["src"], "grade": m["grade"], "need_mm": m["min"] * D})
    return {"pass": not bad, "rows": rows, "hole_d": D,
            "warn": [f"{r['label']} = {r['value']:.2f} 가 최소 {r['min']:.1f} 미만이다 "
                     f"(치수로는 {r['need_mm']:.1f} mm 이상 필요)"
                     for r in rows if not r["pass"]]}


def _fchk(key, formula, value, lim, src, grade, desc, higher_better=False):
    """체결 검사 항목 하나. 안전율과 상태를 붙인다."""
    if higher_better:
        sf = value / lim if lim else float("inf")
        ok = value >= lim
    else:
        sf = lim / value if value else float("inf")
        ok = value <= lim
    state = "ok" if ok else "bad"
    if state == "ok" and sf < 1.2:
        state = "warn"
    return {"key": key, "formula": formula, "value": value, "allow": lim,
            "sf": sf, "state": state,
            "pill": {"ok": "안전", "warn": "경계", "bad": "초과"}[state],
            "src": src, "grade": grade, "desc": desc}


def fastener(bolt: str, plate_t: float, load: float,
             edge_dist: float, width: float,
             edge_side: float = None, pitch: float = None,
             n_bolts: int = 1, bolt_axis: str = "perp",
             hole_d: float = None, washer_od: float = None,
             preload: float = None, layer_h: float = 0.2,
             dynamic: bool = True, hours: float = 3.0,
             aging_h: float = 5.0) -> dict:
    """PLA 볼트 체결부 종합 검사.

    ★ `load` 는 **이 PLA 부재 한 장이 받는 하중**이다. 총 하중이 아니다.
      이중겹침의 바깥 판 1장이면 총하중의 절반을 넣어라. 안 그러면 2배 틀린다.

    검사 7종 — 허용은 전부 10 MPa (근거는 이 절 상단 주석)
      1 지압(볼트 기준)  σ = P/(k·d·t)          ← 구멍 기준보다 크다. 주 판정
      2 지압(구멍 기준)  σ = P/(k·D·t)          ASTM D5961 §13.3 Eq 4
      3 순단면 인장      σ = P/((W − D)·t)
      4 전단아웃         τ = P/(k·2·(e1 − D/2)·t)
      5 와셔 좌면 압축   p = F/A_P               VDI 2230
      6 크리프 이완      잔류율 ≥ 0.50
      7 쪼개짐           max(3, 4)               ⚠️ PLA 실측 0건. 보수 처리
    """
    if bolt not in BOLT:
        raise ValueError(f"모르는 볼트: {bolt}. 가능: {', '.join(BOLT)}")
    if plate_t <= 0 or width <= 0 or edge_dist <= 0:
        raise ValueError("두께·폭·가장자리 거리는 양수여야 한다")
    if n_bolts < 1:
        raise ValueError("볼트는 1개 이상이어야 한다")
    if bolt_axis not in ("perp", "para"):
        raise ValueError("bolt_axis 는 perp(볼트축 ⊥ 층) 또는 para(∥ 층)")

    b = BOLT[bolt]
    D = b["hole"] if hole_d is None else hole_d
    d = b["d"]
    e2 = width / 2 if edge_side is None else edge_side
    k_dir = 1.0 if bolt_axis == "perp" else K_DIR_PARA
    allow = data.CREEP["limit"] * k_dir
    P = load * (DYN_FACTOR if dynamic else 1.0)

    tl = torque_limit(bolt, hole_d=hole_d, washer_od=washer_od)
    F0 = tl["F_max"] if preload is None else preload
    wb = washer_bearing(bolt, F0, hole_d, washer_od)
    rel = preload_relaxation(F0, hours, aging_h)

    net_w = width - D
    shear_len = edge_dist - D / 2

    checks = [
        _fchk("지압 (볼트 기준)", "σ = P/(k·d·t)", P / (n_bolts * d * plate_t), allow,
              "식 ASTM D5961 Eq4 · 허용 Dogan 2022", "규격+논문",
              f"볼트 생크 {d} mm 기준. 구멍 기준보다 응력이 크게 나와 보수적이다. "
              f"참고: 문헌 극한 지압강도 {BEARING_REF['value']:.0f} MPa 지만 "
              f"극한값·무클램프 핀이라 설계엔 못 쓴다"),
        _fchk("지압 (구멍 기준)", "σ = P/(k·D·t)", P / (n_bolts * D * plate_t), allow,
              "ASTM D5961 §13.3 Eq 4", "규격-원문확인",
              f"규격 정의. 구멍 {D:.2f} mm 기준"),
        _fchk("순단면 인장", "σ = P/((W−D)·t)",
              P / (net_w * plate_t) if net_w > 0 else float("inf"), allow,
              "표준 순단면 정의 · 허용 Dogan 2022", "정의+논문",
              f"구멍이 빠진 폭 {net_w:.1f} mm. 참고 극한 {NET_TENSION_REF['value']:.1f} MPa"),
        _fchk("전단아웃", "τ = P/(k·2·(e1−D/2)·t)",
              P / (n_bolts * 2 * shear_len * plate_t) if shear_len > 0 else float("inf"),
              allow, "표준 2면 전단아웃 · ⚠️허용 근거없음", "⚠️허용 임의",
              f"전단 길이 {shear_len:.1f} mm. PLA 전단 크리프 데이터가 없어 인장 한계를 "
              f"그대로 썼다. 층간전단강도 {ILSS} MPa 보다는 낮게 잡은 것이다"),
        _fchk("와셔 좌면 압축", "p = F/A_P", wb["pressure"], data.CREEP["limit"],
              "VDI 2230 · doi:10.3390/polym17030268", "논문-전문확인",
              f"축력 {F0:.0f} N ÷ 좌면적 {wb['A_P']:.1f} mm². 이게 조임 토크 상한을 정한다"),
        _fchk("크리프 이완 잔류율", "F(t)/F0 = J₀/J(t)", rel["retention"], 0.50,
              "역수 근사 · J(t)는 arXiv:2302.11240", "⚠️근사",
              f"{hours:g} h 후 축력 {rel['F_t']:.0f} N (손실 {rel['loss_pct']:.1f} %). "
              f"압축 실측 600 s 는 2.0–6.4 % 라 이 모델이 3배 보수적이다",
              higher_better=True),
    ]
    checks.append(_fchk("쪼개짐 (복합)", "max(순단면, 전단아웃)",
                        max(checks[2]["value"], checks[3]["value"]), allow,
                        "⚠️PLA 쪼개짐 실측 0건", "⚠️보수 처리",
                        "Khosravani 시편은 W = 2e 라 순단면과 전단아웃이 항등적으로 같아서 "
                        "두 모드를 분리할 수 없다. 큰 쪽으로 잡았다"))

    lay = layout_check(bolt, D, edge_dist, e2, pitch, width, n_bolts)
    hs = hole_size(bolt, layer_h)

    warn = list(lay["warn"]) + list(hs["warn"]) + list(rel["warn"])
    if bolt_axis == "para":
        warn.append("볼트축이 층에 평행하다. FDM PLA 지압 실측이 **0건**인 배치다. "
                    "계수 0.241 은 인장 데이터에서 빌린 값이라 지압 검증이 없다. "
                    "부품을 90° 돌려 출력하라")
    if tl["friction_capacity"] < load:
        warn.append(f"마찰 전달 불가 — 축력 {F0:.0f} N × μ {tl['mu']} = "
                    f"{tl['friction_capacity']:.0f} N 이 하중 {load:.0f} N 에 못 미친다. "
                    f"**지압형으로 설계하라.** 볼트 생크가 하중을 받아야 한다")

    worst = min(checks, key=lambda c: c["sf"])
    return {
        "pass": all(c["state"] != "bad" for c in checks) and lay["pass"],
        "checks": checks, "layout": lay, "hole": hs, "nut": nut_pocket(bolt),
        "washer": wb, "torque": tl, "relaxation": rel,
        "worst": worst["key"], "P_eff": P, "dynamic": dynamic,
        "k_dir": k_dir, "allow": allow, "bolt": bolt, "warn": warn,
        "assumptions": [
            f"동하중 배수 {DYN_FACTOR}배 — ⚠️근거없음",
            "허용 10 MPa 는 **인장** 크리프 한계(Dogan 2022)를 지압에 전용한 것이다",
            "문헌 지압강도 60–184 MPa 는 극한값·무클램프 핀·정적 단조라 설계에 못 쓴다",
            "load 는 이 부재 한 장이 받는 하중이다. 총하중을 넣으면 2배 틀린다",
        ],
    }


# ═══════════════════════════════════════════════════════════════════════════
# 볼트 구멍 응력집중 — 2026-08-15 신설
# ═══════════════════════════════════════════════════════════════════════════
#
# 그 전까지 `kt` 사용이 부품에서 **0건**이었다(D-22). 전 부품이 구멍에서 순단면만
# 쓰고 응력집중을 곱하지 않았다. `kt_fillet` 은 있지만 **필렛용**이고 부품이 안 부른다.
#
# 구멍은 **두 하중을 동시에** 받는다 — 표준 볼트체결부 분해다:
#   ① 바이패스(bypass): 구멍 옆을 지나가는 응력. 개방구멍 Kt.
#   ② 지압(bearing):    볼트가 **전달하는** 하중. 핀 하중 Kt.
# 둘 다 구멍 옆면(하중 직각 방향)에서 최대이고 **더해진다**.
#
# ⚠️ D-22 는 *"볼트가 채우면 Kt 가 낮아진다"* 고 적었다. **하중전달 구멍에서는
# 정반대다** — 하중 전부가 구멍 벽을 통해 두 리거먼트로 몰리기 때문이다.
# 같은 순단면응력에서 핀 하중이 개방구멍보다 **2.3배 높다**(D-26).

# 개방구멍 Heywood 유한폭 근사의 계수 — Kt_net = 2 + (1 − d/W)³
KT_OPEN_BASE = 2.0

# 핀 하중 Kt(지압응력 기준)의 d/W 2차 적합계수.
# `web/fea.py` 평면응력 CST 스윕(d/W 0.08–0.40, e/D=6)에 대한 최소제곱이다.
# **적합을 만든 그 6점에서는** 0.34 % 이내지만, 그 사이와 다른 e/D 에서는
# 더 벌어진다 — 실측 최대 **+0.64 %**(d/W 0.35), 그리고 분리형 가정
# `f(d/W)·g(e/D)` 가 d/W 0.40 부근에서 깨져 e/D 1.5 에서 **+24.6 %**(보수측)다.
# 초판은 "전 구간 0.34 % 이내"라고 적었는데 **적합점에서만 참인 말**이었다(D-31).
# 계수는 실측이 아니라 **적합값**이고, 원 데이터는 FEA 다.
KT_PIN_C2, KT_PIN_C1, KT_PIN_C0 = 4.38396, 0.47334, 0.89492

# 연단거리 보정 — e/D 가 짧으면 전단아웃 쪽으로 흘러 첨두가 올라간다.
# g(e/D) = 1 + A·exp(−B·e/D), e/D ≥ 6 에서 1.0 으로 포화한다.
KT_PIN_A, KT_PIN_B = 1.9660, 1.1229

# 적합식이 **항상 FEA 이상**이도록 얹는 여유. 두 가지를 덮는다:
#   ① 적합 잔차            최대 −0.34 %
#   ② CST 메시 수렴 부족   ≈ −1.6 %  (nr 16→20→28 에서 Kt_br 1.1610→1.1683→1.1739,
#                            차분비 0.77 의 등비합으로 외삽하면 극한 ≈ 1.193)
# CST 는 아래에서 수렴하므로 **유한메시 FEA 자체가 과소평가**다. 그래서 여유는
# 적합 오차만이 아니라 해석기 오차까지 함께 받는다. `fea.verify_kt_fit()` 이
# 매 실행 두 메시로 이 가정을 재확인한다.
KT_FIT_MARGIN = 1.06

# **헐거운 끼워맞춤의 접촉각 축소.** 볼트가 구멍을 꽉 채우지 않는다 —
# M6 볼트 ⌀6.0 이 ⌀6.6 구멍에 들어가면 지름 틈이 **10 %** 다. 그러면 접촉
# 반각이 90° 가 아니라 30~60° 로 좁아지고 첨두가 올라간다.
#
# FEA 실측(합력 보존, d/W 0.165):
#     α  90°   75°    60°    45°    30°
#   Kt  1.174 1.284  1.370  1.412  1.383     ← 45° 가 최악, +20.3 %
#   θ    89°   79°    70°    60°    54°      ← 첨두가 이동한다
#
# 첨두가 이동하므로 **바이패스가 있는 부품에서는** 두 첨두가 벌어져 상쇄된다
# (너클 실측 포락 1.014). 그런데 **바이패스가 0 인 순수 지압 조인트**(스티어링
# 암 같은 축력 링크)는 상쇄할 것이 없어 폐형식이 실제보다 **12 % 낮았다**.
# 그 사실은 `verify_superposition` 을 만들고 나서야 보였다 — 그 전에는 너클만
# 봤고 너클에서는 우연히 흡수됐다(D-31).
KT_PIN_CLEARANCE = 1.21

# 적합이 유효한 범위. 밖에서는 외삽하지 않고 거부한다.
KT_PIN_DW = (0.08, 0.40)
KT_PIN_ED_MIN = 1.5

# 첨두응력을 대는 **파단** 기준 — 제조사 5종 항복강도의 **최솟값**.
# 허용치 10 MPa(크리프 한계)를 첨두에 대는 것은 이중계상이다: 크리프는 첨두를
# **완화시키는** 기구이고, 하중에는 이미 동하중 배수가 들어 있다.
# 순단면응력은 여전히 10 MPa 로 검사한다 — 그쪽이 장기 변형을 지배한다.
# **여기서 값을 다시 적지 않는다** — `data.YIELD_RANGE` 가 표와 계산의 단일 출처다.
# 초판은 26.0 을 그대로 박았는데, 그러면 데이터표를 고쳐도 이 값이 안 따라온다.
YIELD_MIN = data.YIELD_RANGE[0]      # MPa — 제조사 5종 하한 (Hodžić 2020, src 10)


# 개방구멍 Kt 에 얹는 여유. Heywood 는 **긴 띠판** 해라 연단거리가 짧으면
# 낮게 나온다 — 실제 부품(e/D = 3 러그 형상)에서 FEA 가 **+4.0 %** 높다.
# 초판은 이 항에 여유를 **하나도** 안 줬는데, 너클 첨두의 **63 %** 가 이 항이다(D-31).
KT_OPEN_MARGIN = 1.05


def kt_open_hole(d: float, W: float) -> float:
    """유한폭 판 개방구멍(바이패스 인장)의 **순단면 기준** Kt — Heywood 근사.

        Kt_net = 2 + (1 − d/W)³

    d/W → 0 에서 3.0(Kirsch 무한판)으로 수렴한다. `web/fea.py` 의 평면응력 CST 가
    이 식을 d/W 0.10–0.40 에서 **+1.6~1.9 %(보수측)** 로 재현한다."""
    if not (0 < d < W):
        raise ValueError("0 < d < W 이어야 한다")
    # 여유는 여기서 곱하지 **않는다** — 이 함수는 Heywood 원식 그대로여야
    # 문헌 대조 검사가 문헌값과 직접 맞는다. 여유는 `hole_peak` 이 곱한다.
    # 초판은 둘을 한 함수에 섞어 놔서 Kirsch 극한 검사가 3.15 를 냈다(D-32).
    return KT_OPEN_BASE + (1.0 - d / W) ** 3


def kt_pin_hole(d: float, W: float, e: float) -> float:
    """하중전달(핀 지압) 구멍의 **지압응력 기준** Kt.

        σ_hoop_max = Kt_pin · σ_br,   σ_br = P/(d·t)

    순단면 기준이 아니라 **지압 기준**으로 정의한 이유: 순단면 기준 Kt 는
    d/W → 0 에서 발산하지만(σ_net → 0 인데 σ_hoop 는 σ_br 이 잡는다),
    지압 기준은 0.96~1.79 로 완만해 적합이 안정하다.

    e : 구멍 중심에서 **하중 방향 자유단**까지의 연단거리 [mm]."""
    if not (0 < d < W):
        raise ValueError("0 < d < W 이어야 한다")
    if e <= d / 2.0:
        raise ValueError("연단거리는 구멍 반경보다 커야 한다")
    x = d / W
    # **아래쪽은 거부하지 않고 죈다.** Kt_br 은 d/W 에 단조증가라 하한에서 재면
    # 그보다 작은 d/W 에 대해 **과대평가**다 — 안전한 방향이다. 거부하면 판을
    # 넓히는(=더 안전한) 설계 방향에서 공개 API 가 예외를 던진다(D-31).
    # 위쪽은 죄지 않는다 — 과소평가가 되기 때문이다.
    if x > KT_PIN_DW[1]:
        raise ValueError(
            f"d/W = {x:.3f} 는 적합 유효범위 상한 {KT_PIN_DW[1]} 을 넘는다 — "
            "외삽하면 과소평가라 거부한다")
    x = max(x, KT_PIN_DW[0])
    ed = e / d
    # 부동소수 경계. `e/d` 가 1.4999999999999998 로 떨어져 같은 공칭비가
    # 갈리던 일이 있었다(D-31).
    if ed < KT_PIN_ED_MIN * (1.0 - 1e-9):
        raise ValueError(
            f"e/D = {ed:.3f} < {KT_PIN_ED_MIN} — 이 아래는 전단아웃이 지배하고 "
            "이 적합은 순인장만 본다")
    ed = max(ed, KT_PIN_ED_MIN)
    base = KT_PIN_C2 * x * x + KT_PIN_C1 * x + KT_PIN_C0
    return (base * (1.0 + KT_PIN_A * math.exp(-KT_PIN_B * ed))
            * KT_FIT_MARGIN * KT_PIN_CLEARANCE)


def hole_peak(P_pin: float, sigma_bypass: float, d: float, W: float,
              t: float, e: float) -> dict:
    """볼트 구멍 가장자리의 **첨두 인장** — 지압 + 바이패스 중첩.

    P_pin        : 이 볼트가 **전달하는** 하중 [N] (지압 반력)
    sigma_bypass : 구멍 옆을 지나가는 **순단면** 공칭응력 [MPa]
    W            : 구멍이 뚫린 방향의 부재 폭(=순단면을 만드는 치수) [mm]
    t            : 지압 길이(판 두께) [mm]

    ⚠️ **두 첨두가 같은 자리에 있다고 가정한다.** 실제로는 지압 방향과 바이패스
    방향이 어긋나면 첨두 위치가 벌어져 합이 줄어든다 — 그 각도는 조립 기하가
    정해지기 전엔 모른다(D-24). **겹친다고 보는 쪽이 보수적**이라 그렇게 둔다."""
    if t <= 0:
        raise ValueError("두께는 양수")
    # 부호 방어 — 음수 하중은 유한하고 **통과처럼 보이는** 값을 냈다(D-31).
    # 지금 호출자 중에 음수를 넘기는 곳은 없지만, 조용히 통과하는 것보다
    # 거부하는 편이 낫다.
    if P_pin < 0 or sigma_bypass < 0:
        raise ValueError("핀 하중과 바이패스 응력은 0 이상이어야 한다 "
                         "(압축은 이 검사의 대상이 아니다)")
    s_br = P_pin / (d * t)
    kt_p = kt_pin_hole(d, W, e)
    kt_o = kt_open_hole(d, W)
    s_pin = kt_p * s_br
    s_byp = kt_o * KT_OPEN_MARGIN * sigma_bypass
    peak = s_pin + s_byp
    return {"peak": peak, "sigma_pin": s_pin, "sigma_bypass_peak": s_byp,
            "kt_pin": kt_p, "kt_open": kt_o,
            "kt_open_applied": kt_o * KT_OPEN_MARGIN, "sigma_bearing": s_br,
            "d_over_W": d / W, "e_over_D": e / d,
            "limit": YIELD_MIN, "pass": peak <= YIELD_MIN,
            "sf": YIELD_MIN / peak if peak else float("inf"),
            "layer_direction": "in_plane",
            # 이 값은 **두 최댓값의 단순합**이라 실제 중첩 첨두 이상이다.
            # `fea.verify_superposition()` 이 매 실행 그 보수도를 잰다 —
            # 바이패스가 큰 부품(너클)에서 첨두가 벌어져 실제는 더 낮고,
            # 바이패스 0 인 축력 링크에서는 거의 같다(D-31).
            "is_upper_bound": True,
            "note": "첨두는 **파단** 기준(제조사 5종 항복 하한 %g)에 댄다. "
                    "크리프 한계 %g 는 순단면응력이 받는다 — 크리프는 첨두를 "
                    "완화시키는 기구라 첨두에 대면 이중계상이다. "
                    "**층 방향**: 후프 응력은 판 평면 안에서 작용하고 볼트축이 "
                    "층법선이라 이 첨두는 **층내**(강한 방향)다 — `K_DIR_PARA` "
                    "감쇄를 적용하지 않는다. 층을 가로지르는 성분은 "
                    "`interlaminar()` 가 따로 받는다"
                    % (YIELD_MIN, data.CREEP["limit"])}


def hole_peak_bound(sigma_bearing_limit: float = None,
                    dw_max: float = None, ed_min: float = 3.0) -> dict:
    """**바이패스가 없는** 볼트 구멍 첨두의 전역 상한.

    부품 대부분은 볼트원(bolt circle) 위에 구멍이 있어 `strip_with_hole` 의
    띠판 기하가 그대로 맞지 않는다. 개별 모델링 대신 **상한으로 닫는다**:

        Kt_pin 은 d/W 와 e/D 에 **단조**다 — d/W 가 클수록, e/D 가 짧을수록 높다.
        따라서 유효범위의 모서리(d/W = 0.40, e/D = ed_min)가 최댓값이고,
        지압응력이 허용치 이하이면 첨두는 그 곱 이하다.

    이 저장소는 이미 **전 부품에서 지압 ≤ 10 MPa 를 검사**하고, 인터페이스
    계약이 **e/D ≥ 3** 을 강제한다(ASTM D5961-13). 그래서 이 상한이
    파단 기준 아래면 **볼트원 부품 전부가 개별 해석 없이 통과**한다.

    ⚠️ 바이패스가 있는 부품(굽힘이 구멍 옆을 지나가는 너클 같은)은 이 상한이
    **덮지 못한다** — 그쪽은 `hole_peak()` 으로 개별 검사한다."""
    sig = data.CREEP["limit"] if sigma_bearing_limit is None else sigma_bearing_limit
    if sig <= 0:
        raise ValueError("지압 허용치는 양수")
    dw = KT_PIN_DW[1] if dw_max is None else dw_max
    kt = kt_pin_hole(dw * 100.0, 100.0, ed_min * dw * 100.0)
    peak = kt * sig
    return {"kt_max": kt, "sigma_bearing_limit": sig, "peak_bound": peak,
            "limit": YIELD_MIN, "pass": peak <= YIELD_MIN,
            "sf": YIELD_MIN / peak if peak else float("inf"),
            "d_over_W_max": dw, "e_over_D_min": ed_min,
            "note": "Kt_pin 은 d/W·(1/(e/D)) 에 단조라 유효범위 모서리가 최댓값이다. "
                    "바이패스 있는 부품은 이 상한 밖 — 개별 검사한다"}

# ── 사이징 목표 안전율 (2026-08-16 신설, D-44) ────────────────────────────
#
# **합격 기준과 사이징 목표가 어긋나 있었다.** 부품 검사는 `sf < 1.2` 를
# `warn` 으로 표시한다 — 즉 저장소가 **1.2 를 편안한 문턱으로 선언**한다.
# 그런데 이분 탐색 사이저는 `c["pass"]`(SF ≥ 1.0)에서 멈췄다.
# 결과: 설계가 **warn 구간에 정확히 착지**했다.
#
# 실측 — 세 검사가 SF ≈ 1.00 이었다:
#   너클 킹핀 구멍 첨두  25.97 / 26.0   SF 1.001
#   스티어링 암 볼트 지압  9.99 / 10.0    SF 1.001
#   너클 결합 굽힘        9.93 / 10.0    SF 1.007
#
# **사람이 타는 하중경로다.** 사이저가 합격선에 딱 붙이면 다음 보정 하나에
# 불합격이 되고, 실제로 이 세션에서 보정이 여러 번 들어왔다.
#
# 목표를 문턱과 **같은 값**으로 묶는다 — 두 곳이 갈리면 또 어긋난다.
SIZING_SF_TARGET = 1.2



def mass_g(volume_mm3: float, rho: float = None) -> float:
    """부피[mm³] → 질량[g]. `rho` 는 g/cm³ (기본 PLA).

    환산 자체를 여기 모은다 — 2026-08-15 이전에는 `volume/1000*밀도` 가
    부품 빌더 **5곳과 휠**에 각각 적혀 있었다. 밀도를 `data` 로 모은 뒤에도
    **규칙이 반복되면 단위 실수가 한 곳에서만 안 잡힌다.** PDG G9 가 잡았다(D-28).

    ⚠️ 밀도가 제조사 공칭이라 이 질량은 **상한**이다 — 실제 출력물은 인필·벽수·
    보이드 때문에 가볍다. 필라멘트 구매량에는 안전한 방향이고, 관성·무게중심에
    쓰면 과대평가다."""
    if volume_mm3 < 0:
        raise ValueError("부피는 0 이상")
    r = data.RHO_PLA if rho is None else rho
    if r <= 0:
        raise ValueError("밀도는 양수")
    return volume_mm3 / 1000.0 * r


# ── 짧은 기둥 — 오일러가 성립하지 않는 영역 (2026-08-16 신설, D-36) ────────
#
# `euler_buckling` 은 세장비와 σ_cr 을 **계산은 하는데 유효성을 판정하지 않았다.**
# 실측: 휠 스포크 λ = 10.3 인데 σ_cr = **126.5 MPa** 가 나온다 — 비례한도
# (0 % offset 항복 6.7)의 **19배**, 0.2 % offset 항복(25.7~29)의 **4배**다.
# 그 응력에 도달하기 전에 재료가 먼저 뭉개진다. **좌굴 SF 68.6 은 일어날 수
# 없는 모드에 대한 값**이었고, 실제 압축 파손 모드는 그 검사가 안 봤다.
#
# 표준 처방은 **Johnson 포물선**이다 — 전이 세장비 λ_c 아래에서 오일러 대신 쓰고
# λ_c 에서 오일러와 매끄럽게 만난다:
#
#     λ_c = π·√(2E/σ_y)
#     λ < λ_c :  σ_cr = σ_y − (σ_y/(2π))²·λ²/E      (압괴 지배)
#     λ ≥ λ_c :  σ_cr = π²E/λ²                       (오일러)
#
# σ_y 는 **압축 강도**를 쓴다. `data.TCF` 의 단주 각주 실측 26.87 MPa —
# 네 형상 중 **가장 낮은** 값이라 보수적이다(원주는 41.86, 장주는 34.02).
COMP_STRENGTH = 26.87        # MPa — data.TCF "압축 단주 각주 L=2a", ASTM D695


def column_critical(E: float, I: float, L: float, end: str, A: float,
                    sigma_y: float = None) -> dict:
    """세장비를 보고 **오일러/Johnson 중 맞는 쪽**으로 임계응력을 낸다.

    `euler_buckling` 을 감싼다 — 그쪽은 순수 오일러라 짧은 기둥에서 물리적으로
    도달 불가능한 값을 낸다. 이 함수는 **어느 영역인지 함께 돌려준다.**"""
    if A <= 0 or L <= 0 or I <= 0:
        raise ValueError("A·L·I 는 양수여야 한다")
    sy = COMP_STRENGTH if sigma_y is None else sigma_y
    if sy <= 0 or E <= 0:
        raise ValueError("압축강도와 탄성계수는 양수")
    eb = euler_buckling(E, I, L, end, A)
    lam = eb["slenderness"]
    lam_c = math.pi * math.sqrt(2.0 * E / sy)
    if lam >= lam_c:
        sig = eb["sigma_cr"]
        mode = "euler"
        why = ("세장비 %.1f ≥ 전이 %.1f — 탄성좌굴이 지배한다" % (lam, lam_c))
    else:
        sig = sy - (sy / (2.0 * math.pi)) ** 2 * lam * lam / E
        mode = "johnson"
        why = ("세장비 %.1f < 전이 %.1f — **짧은 기둥**이라 오일러가 성립하지 "
               "않는다. Johnson 포물선으로 판정한다(압괴 지배). 순수 오일러는 "
               "σ_cr %.1f MPa 를 냈는데 압축강도 %.1f 의 %.1f배로 도달 불가다"
               % (lam, lam_c, eb["sigma_cr"], sy, eb["sigma_cr"] / sy))
    return dict(eb, sigma_cr=sig, sigma_cr_euler=eb["sigma_cr"],
                P_cr=sig * A, P_cr_euler=eb["P_cr"],
                slenderness_transition=lam_c, mode=mode,
                euler_valid=(lam >= lam_c), sigma_y=sy, why=why)


# ── 깊은 부재 — 보이론이 성립하지 않는 형상 (2026-08-16 신설, D-37) ────────
#
# 오일러-베르누이는 **전단변형을 무시**한다. L/h ≳ 10 에서만 타당한데,
# 이 저장소의 부재는 전부 그 밖이다:
#
#   너클 외팔보  arm 40 / 두께 52.1 → L/h **0.77**   (약축)
#                arm 40 / 높이 40   → L/h **1.00**   (강축)
#   휠 스포크    39.7 / 13.3        → L/h **2.98**
#   스티어링 암  60 / 14            → L/h **4.29**
#
# **처짐**은 교과서 해가 있다(Timoshenko). 직사각 단면 전단계수 k=1.2:
#
#     δ_total/δ_bend = 1 + 0.6·(1+ν)·(h/L)²
#
# L/h=1·ν=0.36 이면 **1.82배** — 보이론이 처짐을 45 % 과소평가한다.
#
# **응력**은 해석해가 없어 자체 평면응력 CST 로 쟀다. 뿌리 고정단 인공물을
# 피해 0.35L 지점에서, 메시 2종으로:
#
#     L/h      0.77   1.00   2.00   3.00   10.0
#     σ_FEA/σ_보 1.056  1.033  1.019  1.014  1.004
#                                            ↑ 보이론이 맞는 영역 — 방법 검증
#
# 초판 측정은 뿌리에서 성긴 메시로 재 **1.17~1.24** 가 나왔다. 그것은 대부분
# **고정단 모서리 특이점**이었다 — 경계에서 떨어뜨리고 세분하니 3~6 % 로 줄었다.
# *측정값이 크게 나오면 물리인지 인공물인지부터 갈라라.*
DEEP_BEAM_TABLE = ((0.77, 1.056), (1.00, 1.033), (2.00, 1.019),
                   (3.00, 1.014), (10.00, 1.004))


def shear_deflection_factor(L: float, h: float, nu: float = 0.36,
                            k: float = 1.2) -> float:
    """전단변형까지 포함한 처짐 배수 — Timoshenko. 직사각 단면 k=1.2.

        δ_total/δ_bend = 1 + k·(1+ν)·(h/L)²·(3/5)·(5/3)  →  1 + 0.6(1+ν)(h/L)²

    유도: δ_s/δ_b = k·(3EI)/(G·A·L²), I=bh³/12, A=bh, G=E/(2(1+ν))."""
    if L <= 0 or h <= 0:
        raise ValueError("L·h 는 양수")
    if not -1.0 < nu < 0.5 or k <= 0:
        raise ValueError("포아송비는 −1<ν<0.5, 전단계수는 양수")
    return 1.0 + 0.5 * k * (1.0 + nu) * (h / L) ** 2



# ═════════════════════════════════════════════════════════════════════════
# 평면 프레임 강성해석 (2026-08-16, D-62)
# ═════════════════════════════════════════════════════════════════════════
#
# 왜 필요한가: 포크형 너클(레그 2 + 크라운 + 힐)은 **부정정**이다 — 가로하중이
# 레그 캔틸레버로 가는지, 힐-킹핀 경로로 가는지는 강성비가 정한다. 손으로
# "보수적으로" 경로 하나를 고르면 다른 경로의 부재가 **검사에서 빠진다**.
# 저장소의 규율은 "근거 없는 값 금지"다 — 하중 분배도 값이다. 유도한다.
#
# 범위: 소변위 · 선형탄성 · Euler-Bernoulli(전단변형 무시 — 개별 부재 검사가
# `deep_beam_factor`/`shear_deflection_factor` 로 따로 보정한다).

def plane_frame(nodes, members, loads, supports):
    """2D 평면 프레임. 절점당 3 자유도 (u, v, θ).

    nodes    : [(x, y), ...]  [mm]
    members  : [{"n": (i, j), "E": MPa, "A": mm², "I": mm⁴}, ...]
    loads    : {절점: (Fx [N], Fy [N], M [N·mm])}
    supports : {절점: (x고정, y고정, 회전고정)}  — bool 3개

    돌려주는 것
      disp      : 절점별 (u, v, θ)
      reactions : 지지 절점별 (Rx, Ry, M)
      forces    : 부재별 {"axial"(+인장), "shear", "m_i", "m_j", "m_max"}
      residual  : 전체 평형 잔차 |Σ외력+Σ반력| (x·y 각각의 절대값 합) — 0 이어야 한다(검증용)
    """
    n = len(nodes)
    ndof = 3 * n
    K = [[0.0] * ndof for _ in range(ndof)]
    F = [0.0] * ndof

    def _elem(m):
        i, j = m["n"]
        xi, yi = nodes[i]
        xj, yj = nodes[j]
        L = math.hypot(xj - xi, yj - yi)
        if L <= 0:
            raise ValueError("부재 길이 0")
        c, s_ = (xj - xi) / L, (yj - yi) / L
        E, A, I = m["E"], m["A"], m["I"]
        a = E * A / L
        b = E * I / L ** 3
        # 국소 강성 (축 + 굽힘)
        k = [[a, 0, 0, -a, 0, 0],
             [0, 12 * b, 6 * b * L, 0, -12 * b, 6 * b * L],
             [0, 6 * b * L, 4 * b * L * L, 0, -6 * b * L, 2 * b * L * L],
             [-a, 0, 0, a, 0, 0],
             [0, -12 * b, -6 * b * L, 0, 12 * b, -6 * b * L],
             [0, 6 * b * L, 2 * b * L * L, 0, -6 * b * L, 4 * b * L * L]]
        # 변환 T: 전역 → 국소
        T = [[c, s_, 0, 0, 0, 0], [-s_, c, 0, 0, 0, 0], [0, 0, 1, 0, 0, 0],
             [0, 0, 0, c, s_, 0], [0, 0, 0, -s_, c, 0], [0, 0, 0, 0, 0, 1]]
        # 전역 강성 Tᵀ k T
        kt = [[sum(k[r][q] * T[q][col] for q in range(6)) for col in range(6)]
              for r in range(6)]
        kg = [[sum(T[q][r] * kt[q][col] for q in range(6)) for col in range(6)]
              for r in range(6)]
        return L, c, s_, k, T, kg

    elems = [_elem(m) for m in members]
    for m, (_L, _c, _s, _k, _T, kg) in zip(members, elems):
        i, j = m["n"]
        dof = [3 * i, 3 * i + 1, 3 * i + 2, 3 * j, 3 * j + 1, 3 * j + 2]
        for r in range(6):
            for col in range(6):
                K[dof[r]][dof[col]] += kg[r][col]
    for nd, (fx, fy, mz) in (loads or {}).items():
        F[3 * nd] += fx
        F[3 * nd + 1] += fy
        F[3 * nd + 2] += mz

    fixed = set()
    for nd, (bx, by, br) in (supports or {}).items():
        if bx:
            fixed.add(3 * nd)
        if by:
            fixed.add(3 * nd + 1)
        if br:
            fixed.add(3 * nd + 2)
    if not fixed:
        raise ValueError("지지가 없다 — 강체운동")
    free = [d for d in range(ndof) if d not in fixed]

    # 축소계 가우스 소거 (부분 피벗). 자유도 수십 개라 이걸로 충분하다.
    A_ = [[K[r][c2] for c2 in free] for r in free]
    b_ = [F[r] for r in free]
    nf = len(free)
    for col in range(nf):
        piv = max(range(col, nf), key=lambda r: abs(A_[r][col]))
        if abs(A_[piv][col]) < 1e-12:
            raise ValueError("특이 강성행렬 — 기구(mechanism)다")
        A_[col], A_[piv] = A_[piv], A_[col]
        b_[col], b_[piv] = b_[piv], b_[col]
        inv = 1.0 / A_[col][col]
        for r in range(col + 1, nf):
            f = A_[r][col] * inv
            if f:
                for c2 in range(col, nf):
                    A_[r][c2] -= f * A_[col][c2]
                b_[r] -= f * b_[col]
    x = [0.0] * nf
    for r in range(nf - 1, -1, -1):
        x[r] = (b_[r] - sum(A_[r][c2] * x[c2] for c2 in range(r + 1, nf)))             / A_[r][r]
    U = [0.0] * ndof
    for d, v in zip(free, x):
        U[d] = v

    # 반력 = K·U − F (고정 자유도에서)
    KU = [sum(K[r][c2] * U[c2] for c2 in range(ndof) if U[c2]) for r in range(ndof)]
    reactions = {}
    for nd in (supports or {}):
        reactions[nd] = tuple(KU[3 * nd + k_] - F[3 * nd + k_] if (3 * nd + k_) in fixed
                              else 0.0 for k_ in range(3))

    forces = []
    for m, (_L, c, s_, k, T, _kg) in zip(members, elems):
        i, j = m["n"]
        ug = [U[3 * i], U[3 * i + 1], U[3 * i + 2], U[3 * j], U[3 * j + 1], U[3 * j + 2]]
        ul = [sum(T[r][q] * ug[q] for q in range(6)) for r in range(6)]
        fl = [sum(k[r][q] * ul[q] for q in range(6)) for r in range(6)]
        # 국소: fl[0] = i단 축력(−가 인장이 아니라, i단에 작용하는 힘) — 부재
        # 인장 = j단 축력 fl[3] 이 +. 모멘트는 양 끝 절점값.
        forces.append({"axial": fl[3], "shear": max(abs(fl[1]), abs(fl[4])),
                       "m_i": fl[2], "m_j": fl[5],
                       "m_max": max(abs(fl[2]), abs(fl[5]))})

    resF = [0.0, 0.0]
    for nd, (fx, fy, _m) in (loads or {}).items():
        resF[0] += fx
        resF[1] += fy
    # 평형 잔차: **외력 합 + 반력 합 = 0** 이어야 한다. 초판은 차(−)를 내서
    # 정확한 해에 잔차 2P 가 떴다 — 검증기 자신부터 반증하라(D-39).
    sRx = sum(r[0] for r in reactions.values())
    sRy = sum(r[1] for r in reactions.values())
    residual = abs(resF[0] + sRx) + abs(resF[1] + sRy)
    return {"disp": [(U[3 * i_], U[3 * i_ + 1], U[3 * i_ + 2]) for i_ in range(n)],
            "reactions": reactions, "forces": forces, "residual": residual}


def deep_beam_factor(L: float, h: float) -> float:
    """깊은 부재의 **응력** 보정 — 위 실측표를 선형보간(범위 밖은 끝값 유지).

    보수적으로 쓰려면 이 값을 보이론 응력에 **곱한다.** L/h 가 클수록 1 로
    간다 — 즉 슬렌더 부재에서는 아무것도 안 한다."""
    if L <= 0 or h <= 0:
        raise ValueError("L·h 는 양수")
    r = L / h
    tb = DEEP_BEAM_TABLE
    if r <= tb[0][0]:
        return tb[0][1]
    if r >= tb[-1][0]:
        return 1.0
    for (r0, f0), (r1, f1) in zip(tb, tb[1:]):
        if r0 <= r <= r1:
            return f0 + (f1 - f0) * (r - r0) / (r1 - r0)
    return 1.0
