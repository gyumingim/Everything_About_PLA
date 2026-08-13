"""FDM/PLA 구조 계산 엔진.

모든 함수는 순수 함수다. test_calc.py 가 손계산·문헌값과 대조한다.
출처가 붙지 않은 공식은 넣지 않는다.
"""
from __future__ import annotations

import math
from typing import Literal

import data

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

END_COND = {
    "pinned": {"label": "핀 – 핀",   "k": 1.0},
    "fixfree": {"label": "고정 – 자유", "k": 2.0},
    "fixpin": {"label": "고정 – 핀",  "k": 0.699},
    "fixfix": {"label": "고정 – 고정", "k": 0.5},
}


def euler_buckling(E: float, I: float, L: float, end: str, A: float) -> dict:
    """P_cr = π²EI/(kL)².  압축 부재에는 반드시 압축탄성계수를 쓸 것."""
    k = END_COND[end]["k"]
    Le = k * L
    P_cr = math.pi ** 2 * E * I / Le ** 2 if Le else float("inf")
    r = math.sqrt(I / A) if A else 0.0
    return {
        "P_cr": P_cr, "k": k, "Le": Le,
        "slenderness": Le / r if r else float("inf"),
        "sigma_cr": P_cr / A if A else float("inf"),
        "label": END_COND[end]["label"],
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


def lewis_y(z: float) -> float:
    """잇수 z 의 Lewis 형상계수. 표 내 선형보간."""
    if z <= LEWIS_Y[0][0]:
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
    return {
        "d_pitch": d_pitch, "Wt": Wt, "zv": zv, "Y": Y, "sigma": sigma,
        "allow": allow, "sf": allow / sigma if sigma else float("inf"),
        "b_over_m": face / module if module else 0.0,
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
CREEP_VALID_H = 24.0        # 이 이상 외삽 금지 (data.CREEP_J limits 참조)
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
    return {"x": xs, "y": ys, "aging_h": aging_h}
