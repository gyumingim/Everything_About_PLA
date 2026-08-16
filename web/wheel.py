"""파라메트릭 비공기압 휠(NPT) 생성기.

변수를 넣으면 형상이 나오고, 그 형상을 calc.py 로 검사해서
"이 치수로 50 kg 를 버티는가"까지 같이 낸다.

구조
----
    허브(hub)  ─ 스포크(spoke) ×N ─ 전단밴드(band) ─ 트레드(tread)
     PLA          PLA               PLA              TPU 권장

솔리드를 4종으로 분리해 STL 을 낸다. 각각이 워터타이트다.
겹치는 부분(overlap)을 두어 슬라이서가 합집합으로 붙인다 —
슬라이서는 닫힌 솔리드끼리의 겹침은 정확히 합친다.

좌표계
------
    Z = 휠 축.  z ∈ [0, width].  XY 평면이 휠 단면.
    출력 시 이 자세 그대로 눕혀 놓으면 스포크가 flat 방향이 된다.

⚠️ 하중 분배는 가정이다
----------------------
실제 NPT 는 부정정 구조라 스포크마다 하중이 다르다. 여기서는
접지각 안의 스포크만 균등하게 받는다고 본다. 이건 문헌이 아니라
설계 관행이며, `docs/05` 의 승인 대기 손계산과 같은 가정이다.
"""
from __future__ import annotations

import math

import calc
import data
import mesh as M

# 스포크가 허브·밴드에 파고드는 깊이 [mm]. 슬라이서 합집합용.
OVERLAP = 0.6

# 허브 외경 / 휠 외경. **여기서만 선언한다** — 2026-08-15 이전에는 이 값이
# `wheel.py` · `wheel_fea.py` · `main.py` **세 곳**에 각각 0.55 로 적혀 있었다.
#
# 0.55 는 US11179969B2 를 **거꾸로 읽은** 값이었다(D-27). 특허 원문:
#   "the inner diameter D_TI ... may be **no more than half** of the outer
#    diameter D_T ... in some cases **no more than 40 %** ... and in some cases
#    even a smaller fraction"           ← 0.55 는 이 상한을 **넘는다**
#   "the free span length ... may be **at least 15 %** ... **at least 20 %** ...
#    **at least 25 %** ... and in some cases even more"   ← 하한 사다리다
#   "Spoke surface strains decrease with the **square** of the free span length;
#    thus it may be advantageous ... to **maximize** the free span spoke length"
# 저장소는 이 하한 사다리를 "15–25 % 창"으로 읽고 허브를 **키우는** 근거로 썼다.
#
# 실제 창은 아래위가 다 막혀 있다:
#   위 — 특허 상한 0.50 (FIG. 2A 실시례가 정확히 D_T 33″ / D_TI 16.5″ = 0.500)
#   아래 — M5 볼트원이 허브 살에 안 들어간다 (0.42 에서 불가)
# 그 안에서 특허가 "자유경간을 최대화하라"고 명시하므로 **볼트원이 허용하는
# 최소 쪽**을 택한다. 0.45 에서 자유경간은 외경의 19.9 % 다.
HUB_RATIO = 0.45

# 실효 분담 스포크 수의 **상한**.
#
# **1.0 = 스포크 하나가 전부 받는다** — 즉 하중 분담을 **인정하지 않는다.**
# 물리적으로 도달 가능한 하한이라 어떤 제원에서도 비보수가 될 수 없다.
#
# 왜 실측값이 아니라 이론 하한인가: 2026-08-15 의 `N_EFF_CAP = 1.9`(D-25)는
# `worst_phase()["worst"]["n_eff"]` 로 잡은 값이었는데, 그 `worst` 는
# **σ_gov 최대 위상**이고 σ_gov 는 거의 항상 밴드가 지배한다. 밴드 응력이
# 최대인 위상은 접지가 스포크 **사이**일 때이고, **바로 거기서 스포크 축력이
# 최소**다 — 그래서 n_eff 가 최대로 나온다. 설계에 필요한 것은 그 반대다.
#
# 실측 위상 스윕(⌀200·폭40·490.5 N, 스포크 12):
#   위상 0 →0.5→ 1 :  1.15  1.19  1.32  1.55  **1.95**  1.55  1.32  1.19  1.15
#                       ↑ 설계 지배               ↑ D-25 가 읽은 값
#
# 설계 범위(⌀150~400 × 폭 20~80 × 하중 245~981 × 스포크 12~48) 전역 최소는
# **1.0662** 다. 이론 하한 1.0 을 쓰는 비용은 그 대비 **6 %** 뿐이라,
# 실측 캘리브레이션을 유지하며 "어느 위상을 읽었는가"를 매번 다시 틀릴 위험을
# 감수할 이유가 없다. **캘리브레이션이 필요 없는 값이 캘리브레이션 오류에
# 면역이다.** D-33.
N_EFF_CAP = 1.0

# ── 트레드 인터로킹 (2026-08-16 신설, D-50) ──────────────────────────────
#
# 정직한 계면 모델(접지패치 + 전단랙)에서 **접착만으로는 제동 전단이 SF 0.90
# 으로 불합격**이다 — 초판의 전체-둘레 모델이 τ 를 36배 과소평가했다(감사 확정).
# 인터로킹 실측 용량(1.32 MPa)이면 SF 3.2 로 통과한다. 그래서 형상으로 만든다:
#
#   **축방향 스플라인** — 밴드 바깥에 홈, 트레드 안쪽에 맞물리는 리브.
#   Z-압출이라 2.5D 헌법에 맞고(오버행 0), 맞물림 방향이 정확히
#   제동 전단(원주) 방향이다.
#
# 홈은 밴드 **구조 두께 바깥에 추가**한다 — 홈 골이 구조 단면이 되도록
# r_band 를 그만큼 안쪽으로 옮긴다(구조 두께 불변, 자유경간은 그만큼 준다).
INTERLOCK_GROOVE = 1.2       # mm — 홈 깊이. 노즐 0.4 의 3배
INTERLOCK_CLEAR = 0.25       # mm — 리브-홈 틈새 (반경·접선 공통)
INTERLOCK_PITCH_MIN = 9.6    # mm — 잇 피치 하한 (홈·리브 각 4.8 ≫ 노즐)


def verify_spline_mate(spec: dict, n_samples: int = 720) -> dict:
    """**리브가 실제로 홈에 들어가는가** — 전 각도 간극 샘플링(D-56).

    D-50 은 물림을 상수로만 검사하고 기하로는 한 번도 확인하지 않았다 —
    위상이 반 피치 어긋나 리브가 크레스트 위에 앉는 채(간섭 0.95 mm) 출하됐고,
    2차 감사의 각도 샘플링이 잡았다. **상수 검사는 기하 검사를 대신하지 못한다.**

    간극 = 트레드 안쪽 경계 반경 − 밴드 바깥 경계 반경 (같은 각도).
    하한 = −(압입 0.3 + 현 새그 2×) — 크레스트 압입은 의도된 간섭이다."""
    d = spec["dims"]
    k = interlock_lobes(d["r_tread"])
    ca = INTERLOCK_CLEAR / d["r_tread"]
    rf = 0.5 - ca * k / (2.0 * math.pi)
    band = spline_poly(d["r_tread"], d["r_tread"] - INTERLOCK_GROOVE, k)
    tread = spline_poly(d["r_tread"] - OVERLAP * 0.5,
                        d["r_tread"] - INTERLOCK_GROOVE + INTERLOCK_CLEAR,
                        k, arc_hi_frac=1.0 - rf, phase=-ca / 2.0)

    def r_at(poly, th):
        best = None
        n = len(poly)
        st, ct = math.sin(th), math.cos(th)
        for j in range(n):
            x1, y1 = poly[j]
            x2, y2 = poly[(j + 1) % n]
            dx, dy = x2 - x1, y2 - y1
            den = dx * st - dy * ct
            if abs(den) < 1e-12:
                continue
            t = (y1 * ct - x1 * st) / den
            if -1e-9 <= t <= 1 + 1e-9:
                xi, yi = x1 + t * dx, y1 + t * dy
                if xi * ct + yi * st > 0:
                    r = math.hypot(xi, yi)
                    best = r if best is None else min(best, r)
        return best

    # 현 새그: 반 피치 호를 선분 하나로 근사한 몫
    arc = math.pi * d["r_tread"] / k
    sag = arc * arc / (8.0 * d["r_tread"])
    floor = -(OVERLAP * 0.5 + 2.0 * sag)
    worst, n_bad = 1e9, 0
    for i2 in range(n_samples):
        th = 2.0 * math.pi * i2 / n_samples
        rb, rt = r_at(band, th), r_at(tread, th)
        if rb is None or rt is None:
            continue
        gap = rt - rb
        worst = min(worst, gap)
        if gap < floor - 1e-9:
            n_bad += 1
    return {"min_gap": worst, "floor": floor, "n_bad": n_bad,
            "sag": sag, "k_lobes": k, "ok": n_bad == 0,
            "why": ("최소 간극 %.3f ≥ 하한 %.3f (압입 0.3 + 새그 2×%.3f)"
                    % (worst, floor, sag) if n_bad == 0 else
                    "%d각에서 하한 미달 — 위상/치수 물림 붕괴" % n_bad)}


def check_interlock(r_tread: float, width: float, F_tan: float,
                    tread_infill: float = 100.0) -> dict:
    """스플라인 계면의 **역학 기반** 용량 — 빌린 상수가 아니라 형상에서.

    접착 계면 검사(`tpu.interface_check`)는 정직한 면적에서 SF 0.9 로
    불합격이다 — 그래서 형상(스플라인)으로 만들었고, 그 용량은 두 모드다:

    ① **플랭크 지압**: 원주력이 리브 옆면(깊이 g × 폭 w)을 누른다.
    ② **리브 뿌리 전단**: 리브가 뿌리(호 길이 × 폭)에서 잘린다.

    두 모드 다 **TPU 재료 강도**가 기준이다 — 압축 플래토(σ10 ≈ 5.4 MPa 급)의
    하한으로 지압을, 그 1/√3 로 전단을 잡는다(von Mises). 빌린 인터로킹
    상수(1.32, 2차 인용)는 **다른 형상의 랩 조인트**라 쓰지 않는다.

    ⚠️ 틈새(0.25) 때문에 전 리브가 동시에 물리지 않는다 — **계합률 25 %**
    (k/4 개)만 인정한다. 근거 실측은 없다(보수 방향 가정).
    """
    k = interlock_lobes(r_tread)
    engaged = max(1, k // 4)
    arc = math.pi * r_tread / k                  # 리브 호 길이(반 피치)
    a_bear = INTERLOCK_GROOVE * width * engaged
    a_shear = arc * width * engaged
    sigma_bear = F_tan / a_bear if a_bear else float("inf")
    tau_root = F_tan / a_shear if a_shear else float("inf")
    import tpu as _tpu
    # **리브는 트레드로 인쇄된다** — 인필이 100 % 미만이면 리브 내부가 격자라
    # 지압 용량이 솔리드 σ(10 %)가 아니라 **저인필 플래토**(GRID 20 % 에서
    # 0.24 MPa, 22배 낮다)로 떨어진다. 2차 감사 전까지 이 함수가 인필을
    # 몰랐다 — API 로 20 % 를 넣으면 SF 7.6 을 그대로 돌려줬다(D-56).
    if tread_infill >= 100.0:
        cap_bear = _tpu.sigma_tpu(0.10)          # 솔리드 — 10 % 변형 응력
    else:
        cap_bear = _tpu.PLATEAU_20PCT.get("95A", 0.24)
    cap_shear = cap_bear / math.sqrt(3.0)
    sf = min(cap_bear / sigma_bear if sigma_bear else float("inf"),
             cap_shear / tau_root if tau_root else float("inf"))
    return {"k_lobes": k, "engaged": engaged, "F_tan": F_tan,
            "sigma_bearing": sigma_bear, "tau_root": tau_root,
            "cap_bearing": cap_bear, "cap_shear": cap_shear,
            "sf": sf, "pass": sf >= 3.0,
            "tread_infill": tread_infill,
            "why": ("원주력 %.0f N · 계합 %d/%d 리브 · 지압 %.3f/%.2f · "
                    "뿌리전단 %.3f/%.2f MPa → SF %.1f"
                    % (F_tan, engaged, k, sigma_bear, cap_bear,
                       tau_root, cap_shear, sf))}


def interlock_lobes(r: float) -> int:
    """반지름 r 에서의 스플라인 잇수 — 피치 하한을 지키는 최대 짝수."""
    k = int(2.0 * math.pi * r / INTERLOCK_PITCH_MIN)
    return max(8, k - (k % 2))


def spline_poly(r_hi: float, r_lo: float, k: int,
                arc_hi_frac: float = 0.5, phase: float = 0.0) -> list:
    """사각파 폴리곤 — 섹터마다 바깥호(r_hi)와 안호(r_lo)가 번갈아 나온다.

    호 하나(≈4.8 mm, r≈98)의 현 새그는 c²/8r ≈ 0.03 mm 로 `CHORD_TOL` 안이라
    호당 선분 1개면 된다."""
    pts = []
    for i in range(k):
        t0 = phase + 2.0 * math.pi * i / k
        tm = t0 + 2.0 * math.pi * arc_hi_frac / k
        t1 = t0 + 2.0 * math.pi / k
        pts.append((r_hi * math.cos(t0), r_hi * math.sin(t0)))
        pts.append((r_hi * math.cos(tm), r_hi * math.sin(tm)))
        pts.append((r_lo * math.cos(tm), r_lo * math.sin(tm)))
        pts.append((r_lo * math.cos(t1), r_lo * math.sin(t1)))
    return pts


# 원주 방향 기본 분할 수. 지름에 따라 늘린다.
def _seg(radius: float, min_n: int = 48, max_n: int = 512) -> int:
    """현(chord) 오차가 0.05 mm 이하가 되는 분할 수.

    sagitta s = r(1 − cos(π/n)) ≈ r·π²/(2n²)  →  n ≈ π·sqrt(r/(2s))
    """
    s = 0.05
    n = int(math.ceil(math.pi * math.sqrt(radius / (2 * s))))
    return max(min_n, min(max_n, n + (n % 2)))


# ─────────────────────────────────────────────────────────────────────────
# 스포크 2D 프로파일
# ─────────────────────────────────────────────────────────────────────────

def spoke_polygon(r0: float, r1: float, thick: float, theta: float,
                  curve_deg: float = 0.0, fillet: float = 0.0,
                  n: int = 40) -> list[tuple[float, float]]:
    """스포크 1개의 XY 다각형. 반시계.

    r0, r1     : 시작·끝 반지름 (허브 바깥, 밴드 안쪽)
    thick      : 스포크 두께 [mm]
    theta      : 배치 각도 [rad]
    curve_deg  : 곡률. 0 이면 직선 방사형. 양수면 시계 반대로 휜다
    fillet     : 양 끝 뿌리 필렛 R [mm]

    필렛 프로파일
    -------------
    직선 경계에 접하는 반지름 R 의 원호:
        y(x) = t/2 + R − sqrt(R² − (x − R)²),   0 ≤ x ≤ R
    x=0 에서 y = t/2 + R, x=R 에서 y = t/2 로 매끄럽게 만난다.
    ⚠️ 허브 표면은 직선이 아니라 곡선이라 근사다. r0 ≫ R 일 때 유효.
    """
    if r1 <= r0:
        raise ValueError(f"바깥 반지름({r1})이 안쪽({r0}) 이하다")
    if thick <= 0:
        raise ValueError("스포크 두께가 0 이하다")
    L = r1 - r0
    R = max(0.0, min(fillet, L / 2 - 1e-6, thick * 4))     # 서로 침범하지 않게
    curve = math.radians(curve_deg)

    def half_w(x: float) -> float:
        """스포크 축 좌표 x(0..L) 에서의 반두께."""
        w = thick / 2
        if R > 0:
            if x < R:
                w += R - math.sqrt(max(0.0, R * R - (x - R) ** 2))
            elif x > L - R:
                u = x - (L - R)
                w += R - math.sqrt(max(0.0, R * R - u * u))
        return w

    # 샘플 위치 — **필렛 구간을 조밀하게** 잡는다.
    # 필렛은 원호라 균등 샘플링하면 현(chord) 오차가 그대로 면적 오차가 되고,
    # 여기가 응력집중부라 형상이 뭉개지면 안 된다.
    xs = set()
    for i in range(n + 1):
        xs.add(L * i / n)
    if R > 0:
        nf = max(24, int(n * 0.4))
        for i in range(nf + 1):
            # 각도 균등(원호 위 등간격) — 수직접선 구간에 점이 몰린다
            t_ang = (math.pi / 2) * i / nf
            xs.add(R * (1 - math.cos(t_ang)))
            xs.add(L - R * (1 - math.cos(t_ang)))
    # 너무 가까운 샘플은 버린다. 안 그러면 슬리버(바늘) 삼각형이 생겨
    # float32 STL 로 내릴 때 법선이 뭉개지고 파일만 커진다.
    MIN_DX = 0.02
    xs = sorted(v for v in xs if -1e-9 <= v <= L + 1e-9)
    kept = [xs[0]]
    for v in xs[1:]:
        if v - kept[-1] >= MIN_DX:
            kept.append(v)
    if L - kept[-1] < MIN_DX and len(kept) > 1:
        kept.pop()
    kept.append(L)
    xs = kept

    # 중심선 — 곡률이 있으면 반지름에 비례해 각도가 돈다
    pts = []
    for x in xs:
        f = x / L
        pts.append((r0 + x, theta + curve * f, half_w(x)))

    def side(sign: int) -> list[tuple[float, float]]:
        out = []
        for k, (r, a, w) in enumerate(pts):
            # 중심선의 국소 접선에 수직인 방향으로 오프셋
            k0 = max(0, k - 1)
            k1 = min(len(pts) - 1, k + 1)
            r_a, a_a, _ = pts[k0]
            r_b, a_b, _ = pts[k1]
            ax, ay = r_a * math.cos(a_a), r_a * math.sin(a_a)
            bx, by = r_b * math.cos(a_b), r_b * math.sin(a_b)
            tx, ty = bx - ax, by - ay
            tl = math.hypot(tx, ty) or 1.0
            nx, ny = -ty / tl, tx / tl                 # 왼쪽 법선
            cx, cy = r * math.cos(a), r * math.sin(a)
            out.append((cx + sign * w * nx, cy + sign * w * ny))
        return out

    left = side(+1)
    right = side(-1)
    poly = right + list(reversed(left))
    if M.signed_area(poly) < 0:
        poly.reverse()
    return poly


# ─────────────────────────────────────────────────────────────────────────
# 치수 유도 — 사용자는 몇 개만 넣고 나머지는 여기서 나온다
# ─────────────────────────────────────────────────────────────────────────

def derive(od: float, width: float, bore: float, spokes: int,
           spoke_t: float | None = None,
           hub_t: float | None = None,
           band_t: float | None = None,
           tread_t: float | None = None,
           spoke_curve: float = 0.0,
           fillet: float | None = None,
           hub_ratio: float = HUB_RATIO,
           load: float = calc.DESIGN_LOAD_N,
           dynamic: bool = True,
           mode: str = "bottom",
           contact_deg: float = 40.0,
           size_for_worst: bool = False,
           hours: float = 3.0, aging: float = 20.0,
           infill: float = 100.0, wall: float = 3.0,
           tread_infill: float = 100.0) -> dict:
    """입력 몇 개 → 전체 치수 + 구조 검사.

    비워 두면 아래 규칙으로 자동 유도한다. 규칙의 근거는 반환값의
    `basis` 에 항목별로 적는다. **근거 없는 것은 "관행"이라고 적는다.**
    """
    if od <= 0 or width <= 0:
        raise ValueError("외경과 폭은 양수여야 한다")
    if bore <= 0 or bore >= od:
        raise ValueError("축 구멍이 0 이하이거나 외경 이상이다")
    if spokes < 3:
        raise ValueError("스포크는 3개 이상이어야 한다")
    if mode not in ("bottom", "top"):
        raise ValueError("mode 는 bottom(압축) 또는 top(인장)")

    # ── 동하중 배수 ──────────────────────────────────────────────────────
    # 2026-08-15 신설 (`DEFECTS_LOG` D-13). 그 전까지 **휠만** 정하중 1배로
    # 설계됐다 — `parts.py` 의 부품 8종은 전부 `dynamic=True` 로 2배를 쓰는데,
    # 정작 **사람 몸무게가 직접 실리는 부재**가 유일하게 빠져 있었다.
    # 배수 자체(2.0)는 ⚠️근거없음이지만, 부품과 다른 기준을 쓰는 것은 결함이다.
    dyn = calc.DYN_FACTOR if dynamic else 1.0
    load_design = load * dyn

    r_out = od / 2
    r_bore = bore / 2
    basis: list[dict] = []

    def note(k, v, why, src):
        basis.append({"key": k, "value": v, "why": why, "src": src})

    # ── 트레드 — 접지·마모용. TPU 권장 ────────────────────────────────
    # 문헌 실측 비율: 2.5 mm / 610 mm = 0.41 % (휠체어 NPT, docs/06 §188)
    # 소구경에 0.41 % 를 그대로 쓰면 200 mm 휠에 0.8 mm 라 노즐 0.4 × 벽 3겹
    # = 1.2 mm 미만이 되어 출력이 안 된다. 하한 1.2 mm 는 출력 제약이다.
    if tread_t is None:
        tread_t = round(min(6.0, max(1.2, od * 0.010)), 1)
        note("tread_t", tread_t, "외경의 1.0 % (1.2–6.0 mm 로 제한)",
             "문헌 0.41 %(docs/06 §188 실측)와 출력하한 1.2 mm 사이의 타협값 — "
             "계수 1.0 % 자체는 근거없음")
    # ── 전단밴드 — 하중을 여러 스포크로 퍼뜨리는 링 ──────────────────────
    # 3.0 % 는 **하한으로만** 쓴다. 원문 확인 결과 "독립 4사례 2.9–3.6 % 수렴"은
    # 성립하지 않는다(D-27) — 아래 note 참조. 이 크기에서는 구조 요구가 이기므로
    # 출력에 영향이 없다.
    if band_t is None:
        lit_t = round(od * 0.030, 1)                     # 문헌 비율 (하한으로 쓴다)
        need_t = _size_band(width, r_out, tread_t, spokes, load_design)
        band_t = max(lit_t, need_t)
        if need_t > lit_t:
            note("band_t", band_t,
                 f"**구조 요구**가 문헌 비율을 넘는다 — 굽힘 검사가 요구하는 "
                 f"{need_t:.1f} mm 를 채택(문헌 3.0 % = {lit_t:.1f} mm)",
                 "접지가 스포크 사이일 때 밴드가 인접 스포크를 잇는 보가 된다. "
                 "σ ∝ P·span/(w·t²) 이고 span ∝ r/n 이라 **작은 휠일수록 나쁘다** — "
                 "문헌 3.0 % 는 ⌀554~610 실물에서 나온 값이라 소구경에 그대로 못 쓴다. "
                 "DEFECTS_LOG D-2026-0815-11 · 판정은 단순지지 상한 기준")
        else:
            note("band_t", band_t,
                 "외경의 3.0 %% (구조 요구 %.1f mm 를 이미 충족)" % need_t,
                 "US6769465B2(Rhyne·Cron)는 **비율을 주지 않는다** — P_eff·R ≈ G·h "
                 "관계를 주고 승용차 조건(R≈335, G 3–10 MPa)에서 h = 10–20 mm 를 "
                 "권한다. 외경 대비 **1.5–3.0 %** 이므로 3.0 % 는 그 범위의 "
                 "**상단**이지 중앙이 아니다. 직접 확인된 실사례는 금호 17/554 = "
                 "3.07 %(Appl.Sci. 2021,11,2369, PU·FEA) 하나뿐이다 — D-27")

    # ── 허브 — 축 주위 살 ────────────────────────────────────────────────
    # 근거는 `HUB_RATIO` 선언부에 있다. 한때 근거로 쓰던 "실측 허브비 0.625–0.642"
    # 는 **허브 최적값이 아니라 림 규격**이었다 — 355.6 mm = 정확히 14인치(승용차
    # 공기입 타이어 림), 250 mm = 포뮬러 스튜던트 10인치 규정. 우리 보어는 ⌀20 이고
    # 어떤 림 규격도 적용되지 않는다. D-27.
    auto_hub = hub_t is None
    if hub_t is None:
        r_hub_target = od * hub_ratio / 2
        # ⚠️ 살 최소 3 mm 하한이 `hub_ratio` 를 **조용히 덮을 수 있다** —
        # 보어가 크면(bore > hub_ratio·od − 6) 하한이 이기고 허브가 특허 상한
        # 50 % 를 넘는다. 실측: ⌀150·보어 70 → 50.7 %, ⌀120·보어 55 → 50.8 %.
        # 계약 검사는 `interfaces.contracts` 가 하지만 **그건 조립 단계**라,
        # 여기서 먼저 경고를 낸다 — 생성 시점에 알아야 고칠 수 있다(D-34).
        hub_t = round(max(3.0, r_hub_target - r_bore), 1)
        if hub_t > r_hub_target - r_bore + 1e-9:
            _actual = 2 * (r_bore + hub_t) / od
            wall_floor_note = (
                "살 최소 3 mm 하한이 허브비를 덮었다 — 요청 %.0f %% 인데 실제 %.0f %%"
                % (hub_ratio * 100, _actual * 100))
        else:
            wall_floor_note = None
        note("hub_t", hub_t,
             f"허브 외경 = 외경의 {hub_ratio * 100:.0f} % (= ⌀{2 * (r_bore + hub_t):.0f} mm)",
             "US11179969B2 상한(≤ 0.50)과 M5 볼트원 하한(0.42 에서 불가) 사이에서 "
             "특허의 \"자유경간을 최대화하라\" 를 따라 작은 쪽을 택한 값. "
             "살 최소 3 mm 는 근거없음")

    r_hub = r_bore + hub_t                  # 허브 바깥
    # 홈 깊이만큼 안쪽으로 — 홈 **골**이 구조 단면이다(D-50). band_t 는
    # 구조 두께 그대로고, 크레스트 링(골 바깥 잇살)은 보너스 재료다.
    r_band = r_out - tread_t - INTERLOCK_GROOVE - band_t
    if r_band <= r_hub:
        raise ValueError(
            f"스포크 자리가 없다. 허브 바깥 {r_hub:.1f} ≥ 밴드 안쪽 {r_band:.1f}. "
            f"축 구멍·허브·밴드·트레드를 줄이거나 외경을 키워라")
    spoke_len = r_band - r_hub

    # ── 스포크 하중 ──────────────────────────────────────────────────────
    # 접지각 안의 스포크만 받는다고 본다. ⚠️ 가정
    # **반올림하지 않는다.** round() 를 쓰면 스포크 12개에서 n_eff=1,
    # 16개에서 n_eff=2 로 설계하중이 한 번에 절반이 된다. 스포크 4개
    # 추가로 하중이 반토막 나는 것은 물리가 아니라 계단함수의 부작용이다.
    # 접지각 가정은 `n_eff ∝ 스포크수` 를 함의한다. **FEA 는 그렇지 않다고 답한다** —
    # 실효 분담수는 스포크 수와 거의 무관하게 **1.9~2.6 에 포화**한다
    # (⌀200 실측: n=6 → 1.95 · 12 → 1.98 · 24 → 1.96 · 32 → 2.09 · 64 → 2.59).
    # 밴드/스포크 강성비가 정하는 값이라 스포크를 늘려도 밴드가 그만큼 뻣뻣해지지 않는다.
    #
    # 캡을 안 걸면 **스포크 48개에서 폐형식이 FEA 아래로 내려간다**(9.85 vs 10.19) —
    # 즉 생성기가 **불합격 설계를 통과시킨다**. 그 전까지는 낙관적 n_eff 와 보수적
    # 편심 가정(e = t/2)이 **우연히 상쇄**돼 안전해 보였을 뿐이다(D-25).
    #
    # 캡 1.9 는 위 스윕에서 관측된 **최솟값**이다 — 어느 제원에서도 FEA 값 이하이므로
    # 보수적이다. `wheel_fea.verify_closed_form()` 이 매 실행 그것을 재확인한다.
    n_eff = max(1.0, min(N_EFF_CAP, spokes * contact_deg / 360.0))
    p_spoke = load_design / n_eff
    p_spoke_worst = load_design             # 스포크 1개가 전량 부담하는 하한판

    # ── 스포크 두께 자동 결정 ────────────────────────────────────────────
    auto_t = spoke_t is None
    if auto_t:
        p_size = p_spoke_worst if size_for_worst else p_spoke
        spoke_t = _size_spoke(p_size, spoke_len, width, mode,
                              hours, aging, infill, wall)
        note("spoke_t", spoke_t,
             f"하중 {p_size:.0f} N/스포크에서 응력·피로·좌굴·처짐 4검사를 "
             f"전부 통과하는 최소 두께"
             + ("  ← **최악판**: 스포크 1개가 전량 부담한다고 보고 잡았다"
                if size_for_worst else
                f"  (접지각 {contact_deg:.0f}° 안 {n_eff:.2f}개 분담 가정)"),
             "calc.py — 크리프 한계 10 MPa · 피로 0.6·TS · Euler 좌굴(압축 E)")
    if fillet is None:
        fillet = round(spoke_t * 0.5, 2)
        note("fillet", fillet, "스포크 두께의 50 %",
             "⚠️ 사출성형 규칙(Protolabs). FDM 근거 없음 — docs/07 [19]")

    chk = check_spoke(spoke_t, spoke_len, width, p_spoke, mode,
                      fillet, hours, aging, infill, wall)
    # 최악판 — 접지각 가정이 틀려서 스포크 1개가 전량 부담하면?
    # contact_deg 는 실측 0건의 완전 임의값이라 n_eff 전체가 여기 비례한다.
    # 이 스펙에서 가장 취약한 단일 가정이므로 하한판을 같이 낸다.
    chk_worst = check_spoke(spoke_t, spoke_len, width, p_spoke_worst, mode,
                            fillet, hours, aging, infill, wall)
    stiff = wheel_stiffness(spoke_t, width, spoke_len, n_eff, load_design)
    # 밴드 검사 — 2026-08-15 신설. FEA 가 **전 구성에서 밴드가 지배**임을 보였다.
    band = check_band(band_t, width, r_band + band_t / 2.0, spokes, load_design)

    # ── 하중 케이스 지배 판정 + 필요시 스포크 재사이징 ────────────────────
    # 범프(수직 2배, 접선 0)와 조합(수직 1.4배 + 접선)이 경쟁한다. 어느 쪽이 이기는지는
    # **제원에 따라 다르다** — 스포크가 많아지면 얇아지고, 접선 유래 토크굽힘은
    # σ ∝ 1/t² 라 더 빨리 커진다. ⌀200 기준 폐형식 교차점은 스포크 28개다.
    # 2026-08-15 이전에는 접선 하중경로 자체가 없어 **이 케이스가 보이지 않았다**(D-15).
    _lc = calc.load_cases(mass_kg=load / calc.G_ACC * 4.0)
    gov = governing_case(spoke_t, spoke_len, width, r_band + band_t / 2.0, r_out,
                         spokes, n_eff, _lc["cases"])
    # ── 층간전단 (면외 하중) ─────────────────────────────────────────────
    # 2.5D 원칙상 층은 축 방향으로 쌓인다. **선회 횡력만이 면외**다 — 수직·제동은
    # 휠 평면 안이라 층 안을 지난다. ILSS 는 2026-08-15 까지 선언만 돼 있고 어떤
    # 검사에도 쓰이지 않았다(D-21).
    _fy = max(c["Fy"] for c in _lc["cases"].values()) * dyn
    ilss = calc.interlaminar(_fy / n_eff, width, spoke_t)
    ilss_worst = calc.interlaminar(_fy, width, spoke_t)   # 스포크 1개 전량
    if auto_t and not gov["pass"]:
        # 수직 기준으로 잡은 두께가 지배 케이스를 못 버틴다 → 통과할 때까지 키운다.
        # 0.1 mm 씩 올리는 이유: 이분법을 쓰려면 check_spoke 를 통째로 다시 엮어야 하는데,
        # 여기 필요한 증가폭은 실측상 1 mm 미만이라 그럴 값어치가 없다.
        for _ in range(200):
            spoke_t = round(spoke_t + 0.1, 1)
            gov = governing_case(spoke_t, spoke_len, width, r_band + band_t / 2.0,
                                 r_out, spokes, n_eff, _lc["cases"])
            if gov["pass"]:
                break
        note("spoke_t", spoke_t,
             f"**하중 케이스 재사이징** — 수직 기준 두께가 지배 케이스"
             f"({gov['worst_key']})를 못 버텨 키웠다",
             "제동·선회의 접선력이 스포크를 약축으로 굽힌다. "
             "σ_torque ∝ 1/t² 라 스포크가 많아 얇을수록 지배한다 — D-2026-0815-15")
        chk = check_spoke(spoke_t, spoke_len, width, p_spoke, mode,
                          fillet if fillet is not None else round(spoke_t * 0.5, 2),
                          hours, aging, infill, wall)

    # ── 형상 성립 검사 ───────────────────────────────────────────────────
    # 뿌리에서 이웃 스포크와 겹치지 않는가. 필렛까지 포함한 실제 폭으로 본다.
    root_w = spoke_t + 2 * fillet
    gap_hub = 2 * math.pi * r_hub / spokes - root_w
    gap_band = 2 * math.pi * r_band / spokes - root_w
    geom = []
    if gap_hub < 0:
        geom.append(
            f"허브에서 이웃 스포크와 {-gap_hub:.1f} mm 겹친다 — 뿌리가 붙어 원판이 된다. "
            f"스포크를 {int(2 * math.pi * r_hub / root_w)}개 이하로 줄이거나 "
            f"허브 지름을 {math.ceil(spokes * root_w / math.pi):.0f} mm 이상으로 키워라")
    if auto_hub and wall_floor_note:
        geom.append(wall_floor_note)
        if 2 * r_hub / od > 0.50 + 1e-9:
            geom.append("허브가 외경의 %.1f %% 로 **US11179969B2 상한 50 %% 를 넘는다** "
                        "— 보어를 줄이거나 외경을 키워라 (D-34)"
                        % (100 * 2 * r_hub / od))
    if gap_hub < 0.4:
        geom.append(f"허브 쪽 스포크 간격이 {gap_hub:.2f} mm 뿐이다 — 노즐 0.4 mm 로는 "
                    f"틈이 메워질 수 있다")
    if gap_band < 0:
        geom.append(f"밴드에서 이웃 스포크와 {-gap_band:.1f} mm 겹친다")
    if fillet * 2 > spoke_len:
        geom.append("필렛이 스포크 길이의 절반을 넘어 직선 구간이 없다")

    # 자유경간이 특허 청구항 하한(외경의 15 %)에 못 미치는가 (D-35).
    #
    # `interfaces.contracts` 가 이 경계를 계약으로 갖고 있지만 **조립 단계**라
    # regen 은 배포 제원 한 점에서만 본다. 그런데 생성기의 **선언 스윕 범위**
    # (`SWEEP_PARAMS`: 스포크 4~48 · 폭 15~100 · 외경 100~500 · 하중 100~1500)
    # 안에서 **360조합 중 48건이 위반**한다 — 계약이 통과하는 한 점에서만
    # 확인되고 있었던 것이다(D-31 의 F2 와 같은 부류).
    #
    # 원인은 밴드다. 구조 요구 σ ∝ P·span/(w·t²) 이고 span ∝ r/n 이라
    # **스포크가 적고 하중이 크면 밴드가 반경을 다 먹는다.**
    # 실측(⌀120 · 폭20 · 981 N · 스포크 4): 밴드가 외경의 **26.3 %**,
    # 허브 45 % 와 합쳐 자유경간이 **0.2 %** 만 남는다.
    #
    # 지렛대는 **스포크 수**다 — span ∝ r/n 이므로 스포크를 늘리면 밴드가 얇아진다.
    _span_frac = spoke_len / od if od else 0.0
    if _span_frac < 0.15:
        geom.append(
            "자유경간이 외경의 %.1f %% 뿐이다 — US11179969B2 청구항 하한 15 %% 미달. "
            "밴드가 %.1f %%(구조 요구), 허브가 %.0f %% 를 쓴다. "
            "스포크 표면변형률은 경간의 **제곱에 반비례**하므로 이 제원은 "
            "스포크 균열에 취약하다. **스포크 수를 늘려라** — 밴드 요구가 "
            "span ∝ r/n 으로 줄어 경간이 회복된다 (D-35)"
            % (100 * _span_frac, 100 * band_t / od, 100 * 2 * r_hub / od))
    # 특허 형상 규칙 — 우리는 폭 전체를 스포크로 쓴다. 두 규칙 다 벗어난다
    w_over_t = width / spoke_t if spoke_t else float("inf")
    if not (45 <= w_over_t <= 55):
        geom.append(
            f"스포크 폭/두께 = {w_over_t:.1f} — 특허 US10696096B2 최적 45–55 를 벗어난다. "
            f"이 도구는 스포크 축방향 두께를 휠 폭 전체로 잡는데, "
            f"US10682886B2 는 휠 폭의 5–20 % 를 권고한다. "
            f"출력 편의상의 선택이며 문헌 권고에 반한다")
    if spoke_curve == 0:
        geom.append(
            "직선 스포크다. PMC11859909 는 직선을 '비실용적 좌굴 거동'으로 배제했다. "
            "허브비 교정으로 좌굴 여유는 확보됐지만 문헌 권고에 반하는 선택이다")

    return {
        "input": {"od": od, "width": width, "bore": bore, "spokes": spokes,
                  "hub_ratio": hub_ratio, "size_for_worst": size_for_worst,
                  "spoke_curve": spoke_curve, "load": load, "mode": mode,
                  "contact_deg": contact_deg, "hours": hours, "aging": aging,
                  "infill": infill, "wall": wall, "dynamic": dynamic},
        "dims": {
            "r_out": r_out, "r_bore": r_bore,
            "r_hub": r_hub, "r_band": r_band,
            "r_tread": r_out - tread_t,
            "hub_t": hub_t, "band_t": band_t, "tread_t": tread_t,
            "spoke_t": spoke_t, "spoke_len": spoke_len, "fillet": fillet,
            "width": width, "spokes": spokes, "spoke_curve": spoke_curve,
            "pitch_deg": 360.0 / spokes,
            "gap_hub": gap_hub, "gap_band": gap_band, "root_w": root_w,
        },
        "geometry_warn": geom,
        "load": {"total": load, "dyn": dyn, "design": load_design,
                 "n_eff": n_eff, "per_spoke": p_spoke,
                 "per_spoke_worst": p_spoke_worst,
                 "contact_deg": contact_deg,
                 "assumption": f"접지각 {contact_deg:.0f}° 안의 {n_eff:.2f}개가 균등 분담한다고 "
                               f"가정했다. 실제 NPT 는 부정정이라 이대로가 아니다. "
                               f"최악(스포크 1개가 전량 부담)이면 {p_spoke_worst:.0f} N 이고, "
                               f"반대로 전단밴드가 하중을 퍼뜨리는 효과는 계산에 안 넣었다(보수적)"},
        "check": chk,
        "check_band": band,
        "check_cases": gov,
        "check_interlock": check_interlock(
            r_band + band_t + INTERLOCK_GROOVE, width,
            max(c["F_tangential"] for c in _lc["cases"].values()),
            tread_infill=tread_infill),
        "check_interlaminar": dict(ilss, load_out_of_plane=_fy / n_eff,
                                   worst=ilss_worst,
                                   why="선회 횡력만이 면외다 — 수직·제동은 휠 평면 안이라 "
                                       "층 안을 지난다. 2.5D 원칙이 이 하중을 약면에서 "
                                       "떼어 놓는다"),
        "check_worst": {"pass": chk_worst["pass"], "load": p_spoke_worst,
                        "sigma_local": chk_worst["sigma_local"],
                        "sf_buckle": chk_worst["sf_buckle"],
                        "delta_t": chk_worst["creep"]["delta_t"],
                        "tests": chk_worst["tests"],
                        "why": "접지각은 실측 0건의 임의값(40°)이고 n_eff 전체가 여기 "
                               "비례한다. 가정이 틀려 스포크 1개가 전량 부담하는 경우다"},
        "stiffness": stiff,
        "auto_thickness": auto_t,
        "basis": basis,
    }


def _size_spoke(p: float, length: float, width: float, mode: str,
                hours: float, aging: float, infill: float, wall: float,
                lo: float = 1.0, hi: float = 40.0) -> float:
    """검사를 전부 통과하는 최소 두께를 이분법으로 찾는다. 0.1 mm 로 올림."""
    if not check_spoke(hi, length, width, p, mode, hi * 0.5,
                       hours, aging, infill, wall)["pass"]:
        return hi
    for _ in range(60):
        mid = (lo + hi) / 2
        if check_spoke(mid, length, width, p, mode, mid * 0.5,
                       hours, aging, infill, wall)["pass"]:
            hi = mid
        else:
            lo = mid
        if hi - lo < 0.01:
            break
    return round(math.ceil(hi * 10) / 10, 1)


def _size_band(width: float, r_out: float, tread_t: float, spokes: int,
               load: float, lo: float = 0.5, hi: float = 60.0) -> float:
    """밴드 굽힘 검사를 통과하는 **최소 두께**를 이분법으로 찾는다. 0.1 mm 로 올림.

    판정 기준은 **단순지지 상한**(`σ_hi = (P·L/4)·c/I ≤ 허용`)이다.

    왜 상한 기준인가
    ----------------
    스포크가 밴드를 얼마나 회전구속하는지는 제원마다 다르고, FEA 로 재보니 구속계수
    `k = σ_FEA/σ_lo` 가 **0.95 ~ 1.70** 으로 흔들린다(`DEFECTS_LOG` D-11). 하한(양단고정)
    기준으로 잡으면 k 가 큰 제원에서 그대로 초과한다. 상한 기준으로 잡으면
    `σ_hi = 2·σ_lo` 이고 `σ_FEA ≤ 1.70·σ_lo = 0.85·σ_hi` 이므로 **어떤 제원에서도
    실제 응력이 허용치의 85 % 이하**임이 보장된다. 사람이 타는 부재라 이쪽을 택한다.

    두께가 커지면 스팬도 준다(`r_band_mid = r_out − tread − t/2`)는 결합이 있어
    닫힌 해가 3차식이 된다 — 이분법이 더 짧고 틀릴 여지가 없다.
    """
    allow = data.CREEP["limit"]

    def ok(t):
        rmid = r_out - tread_t - t / 2.0
        if rmid <= 0:
            return False
        return check_band(t, width, rmid, spokes, load)["sigma_simple"] <= allow

    if not ok(hi):
        return hi
    for _ in range(80):
        mid = (lo + hi) / 2.0
        if ok(mid):
            hi = mid
        else:
            lo = mid
        if hi - lo < 0.005:
            break
    return round(math.ceil(hi * 10) / 10, 1)


def check_torque(spoke_t: float, spoke_len: float, width: float,
                 r_band_mid: float, r_out: float, spokes: int,
                 tangential: float) -> dict:
    """접지 접선력 → 스포크 굽힘 (제동·선회의 하중경로).

    2026-08-15 신설. **이 하중경로는 그 전까지 어디에서도 검사되지 않았다.**
    `calc.load_cases()` 가 접선력을 내기 시작하면서 비로소 검사할 대상이 생겼다.

        T = F·r_out                    접지 토크 (휠 전체)
        f = T / (n · r_band_mid)       스포크 1개가 밴드 끝에서 받는 접선력
        M = f · spoke_len              방사 스포크는 캔틸레버다
        σ = M / S_min,  S_min = w·t²/6 **약축** — 접선 굽힘이 약축을 때린다

    ⚠️ **토크가 스포크에 균등 분배된다고 본다.** 실제 NPT 는 부정정이라 그렇지 않다.
    FEA(`wheel_fea`, `tangential=` 인자)로 실측하면 이 손계산이 **보수측**이었다:
    조합 케이스에서 손계산 0.82 MPa vs FEA 증분 0.55 MPa.
    """
    if spokes < 3 or min(spoke_t, spoke_len, width, r_band_mid, r_out) <= 0:
        raise ValueError("토크 검사 입력이 유효하지 않다")
    T = abs(tangential) * r_out
    f_spoke = T / (spokes * r_band_mid)
    M = f_spoke * spoke_len
    S_min = width * spoke_t ** 2 / 6.0
    sigma = M / S_min
    return {"torque": T, "f_per_spoke": f_spoke, "M": M, "S_min": S_min,
            "sigma": sigma, "allow": data.CREEP["limit"],
            "pass": sigma <= data.CREEP["limit"]}


def governing_case(spoke_t: float, spoke_len: float, width: float,
                   r_band_mid: float, r_out: float, spokes: int,
                   n_eff: float, cases: dict) -> dict:
    """하중 케이스 중 **어느 것이 스포크를 지배하는가**를 계산으로 정한다.

    범프(수직 2배)와 조합(수직 1.4배 + 접선)이 경쟁한다. 어느 쪽이 이기는지는
    제원에 따라 다르므로 **가정하지 않고 전부 계산해 비교한다.**

    스포크 응력은 두 성분의 합이다:
      · 수직 유래 편심 굽힘  σ_v = 3·(N/n_eff)/(w·t)      (기존 모델)
      · 접선 유래 토크 굽힘  σ_t = check_torque(...)      (신설)
    같은 약축이므로 **대수합**한다 — 둘 다 접선방향 굽힘이라 겹친다.
    """
    out = {}
    for key, c in cases.items():
        p = c["N"] / n_eff
        sig_v = 3.0 * p / (width * spoke_t)
        tq = check_torque(spoke_t, spoke_len, width, r_band_mid, r_out, spokes,
                          c["F_tangential"])
        out[key] = {"label": c["label"], "N": c["N"], "Ft": c["F_tangential"],
                    "sigma_vertical": sig_v, "sigma_torque": tq["sigma"],
                    "sigma_total": sig_v + tq["sigma"]}
    worst = max(out, key=lambda k: out[k]["sigma_total"])
    return {"per_case": out, "worst_key": worst, "worst": out[worst],
            "allow": data.CREEP["limit"],
            "pass": out[worst]["sigma_total"] <= data.CREEP["limit"]}


def check_band(band_t: float, width: float, r_band_mid: float, spokes: int,
               load: float) -> dict:
    """전단밴드 굽힘 검사 — **접지가 스포크 사이에 있을 때**.

    왜 이 검사가 필요한가 (2026-08-15 신설, `DEFECTS_LOG` D-11)
    ---------------------------------------------------------
    이 저장소는 스포크만 사이징하고 **밴드는 한 번도 검사하지 않았다.** 그런데
    평면 프레임 FEA(`wheel_fea.py`)로 한 바퀴를 쓸어 보니 **시험한 12개 구성 전부에서
    밴드가 지배 부재**였다. 휠은 굴러가므로 접지는 매 회전 스포크 사이를 지나고,
    그때 밴드는 인접 스포크 두 개 사이를 잇는 보가 되어 중앙에 전하중을 받는다.

    상하한으로 판정하는 이유
    ------------------------
    스포크가 밴드를 얼마나 회전구속하는지는 **제원마다 다르다**. FEA 로 재보니
    구속계수 k = σ_FEA / σ(PL/8) 가 **0.95 ~ 1.70** 으로 흔들려 단일 보정계수를
    쓸 수 없었다. 그래서 물리적으로 확실한 두 경계만 낸다:

        양단고정  M = P·L/8   -> σ_lo   (스포크가 밴드를 완전 고정)
        단순지지  M = P·L/4   -> σ_hi   (스포크가 회전을 전혀 안 잡음)
        L = 2π·r_band_mid / spokes      (스포크 사이 호길이)

    실제는 반드시 그 사이다. **σ_lo 조차 허용치를 넘으면 확정 불합격**이고,
    그 사이면 "FEA 로 확인 필요"다 — 없는 정밀도를 지어내지 않는다.
    """
    if min(band_t, width, r_band_mid, load) <= 0 or spokes < 3:
        raise ValueError("밴드 검사 입력이 유효하지 않다")
    span = 2 * math.pi * r_band_mid / spokes
    sec = calc.section_props("rect", [width, band_t])
    I = width * band_t ** 3 / 12.0        # 휠 평면 안 굽힘 — 깊이는 반경방향 band_t
    c = band_t / 2.0
    sigma_lo = (load * span / 8.0) * c / I
    sigma_hi = (load * span / 4.0) * c / I
    allow = data.CREEP["limit"]
    verdict = ("bad" if sigma_lo > allow else
               "warn" if sigma_hi > allow else "ok")
    return {
        "span": span, "I": I, "c": c, "A": sec["A"],
        "sigma_fixfix": sigma_lo, "sigma_simple": sigma_hi, "allow": allow,
        "verdict": verdict, "pass": verdict == "ok",
        "sf_lo": allow / sigma_lo if sigma_lo else float("inf"),
        "why": {
            "ok": "가장 불리한 단순지지 가정으로도 허용치 안이다",
            "warn": f"양단고정({sigma_lo:.1f})은 통과하나 단순지지({sigma_hi:.1f})는 "
                    f"넘는다. 실제 구속은 그 사이라 wheel_fea.worst_phase() 로 "
                    f"확인해야 한다",
            "bad": f"**가장 유리한 양단고정 가정으로도 {sigma_lo:.1f} MPa 로 허용 "
                   f"{allow:.0f} MPa 를 넘는다.** 밴드를 두껍게 하거나 스포크를 "
                   f"늘려 스팬을 줄여야 한다 (σ ∝ span/band_t²)",
        }[verdict],
    }


def check_spoke(thick: float, length: float, width: float, p: float,
                mode: str, fillet: float,
                hours: float, aging: float,
                infill: float, wall: float) -> dict:
    """스포크 1개 구조 검사. calc.py 를 그대로 쓴다.

    축 방향
    -------
    스포크는 **원주 방향으로 얇고(t) 축 방향으로 넓다(w)**. 편심도 좌굴도
    전부 원주 방향이므로 **약축(I_min = w·t³/12)** 을 쓴다.
    강축 단면계수 S = I/c 를 쓰면 8배 이상 과소평가한다 — 실제로 그랬다.

    검사 4종
    --------
    1. 국부응력 σ_local ≤ 10 MPa (크리프 한계, Dogan 2022)
    2. 피로       σ_local ≤ 0.6·TS (PMC12787623, 약 10만 사이클)
    3. 좌굴       P_cr/P ≥ 2  — 압축 모드일 때만. **압축 E 사용**
    4. 모델 성립  크리프 처짐 δ(t) ≤ 두께 t
       δ 가 단면 두께만큼 커지면 P-δ 2차효과로 "모멘트 일정" 가정이 깨진다.
       이건 강성 기준이 아니라 **계산 자체가 유효한 범위인가**를 보는 것이다.

    ⚠️ 편심 e = t/2 는 가정이다. 하중이 단면 끝단에 걸린다는 최악값이라
    σ_bend = M/S_min = 3P/(w·t) 로 **직응력의 정확히 3배**가 된다.
    """
    sec = calc.section_props("rect", [thick, width])
    A, I_min = sec["A"], sec["I_min"]
    c_min = thick / 2
    S_min = I_min / c_min                       # ← sec["S"](강축) 를 쓰면 안 된다
    sig_allow = data.CREEP["limit"]

    direct = p / A
    mat = calc.material(infill, wall)

    # 좌굴 — 양단 핀(pinned)이 보수적. 실제 허브·밴드 구속은 fixfix 에 가까워 4배 유리
    bk = calc.column_critical(data.E_COMPRESSIVE, I_min, length, "pinned", A)
    sf_buckle = bk["P_cr"] / p if p > 0 else float("inf")

    # 편심 굽힘 — 모멘트는 길이 방향으로 **일정**하다 (편심 축하중이므로)
    ecc = c_min
    Mb = p * ecc
    sig_bend = Mb / S_min

    # 응력집중 — 인장과 굽힘은 Kt 가 다르다
    if fillet > 0.05:
        kt_t = calc.kt_fillet(thick + 2 * fillet, thick, fillet, "tension")
        kt_b = calc.kt_fillet(thick + 2 * fillet, thick, fillet, "bending")
        kt_tension, kt_bending = kt_t["kt"], kt_b["kt"]
        kt_note = kt_b.get("note", "")
    else:
        kt_tension = kt_bending = 3.0
        kt_note = "필렛 없음 — 직각 모서리 Kt 3.0 가정 (근거없음)"
    # 깊은 부재 보정 — 스포크는 L/h ≈ 3 이다(D-37).
    _f_deep = calc.deep_beam_factor(length, c_min * 2.0)
    sig_local = (direct * kt_tension + sig_bend * kt_bending) * _f_deep

    # 크리프 처짐 — 응력 모델과 **정합**시킨다.
    # 일정 모멘트 M 이 걸린 외팔보:  δ = M·L²/(2·E·I)   (곡률 M/EI 가 일정 → 원호)
    E = mat["E"]
    # **전단변형을 더한다.** 스포크는 L/h ≈ 3 이라 보이론 처짐이 9 % 낮다
    # (Timoshenko, 직사각 k=1.2). 교과서 해라 보정이 아니라 항의 추가다(D-37).
    _f_shear = calc.shear_deflection_factor(length, c_min * 2.0)
    delta_el = (Mb * length ** 2 / (2 * E * I_min) * _f_shear
                if I_min else float("inf"))
    cr = calc.creep_deflection(delta_el, hours, aging, sigma=sig_local)

    lim = calc.limits(sig_local, mat["ts"])
    fatigue_limit = lim[1]["limit"]

    tests = [
        {"name": "국부응력 (크리프 한계)", "value": sig_local, "limit": sig_allow,
         "unit": "MPa", "pass": sig_local <= sig_allow,
         "desc": f"직응력 {direct:.2f}×Kt {kt_tension:.2f} + 편심굽힘 {sig_bend:.2f}×Kt {kt_bending:.2f}. "
                 f"25 °C 3 h 무파단 한계 (Dogan 2022). PLA 는 취성이라 정하중에도 Kt 적용"
                 + (f" — {kt_note}" if kt_note else "")},
        {"name": "피로", "value": sig_local, "limit": fatigue_limit, "unit": "MPa",
         "pass": sig_local <= fatigue_limit,
         "desc": f"UTS {mat['ts']:.1f} MPa 의 60 % (PMC12787623, 약 10만 사이클). "
                 f"1회전 = 1사이클이라 저주기 영역이 핵심이다"},
    ]
    if mode == "top":
        # 인장측이 하중을 받는다는 전제라 좌굴을 합격조건에서 뺀다.
        # 그러나 **압축측 스포크는 실제로 좌굴한다** — 값은 반드시 보여준다.
        tests.append({"name": "좌굴 (참고, 판정 제외)", "value": sf_buckle,
                      "limit": 2.0, "unit": "배", "pass": True, "higher_better": True,
                      "info": True,
                      "desc": f"top 모드는 인장측이 하중을 받는다고 보아 판정에서 뺐다. "
                              f"압축측 스포크의 좌굴 안전율은 {sf_buckle:.2f} 다. "
                              f"⚠️ 문헌은 top-loader 스포크 탄성계수를 10–100 MPa 로 "
                              f"권고하는데 PLA 는 {data.E_COMPRESSIVE:.0f} MPa 로 "
                              f"{data.E_COMPRESSIVE / 100:.0f}배 이상 단단하다. PLA 스포크는 "
                              f"부드럽게 좌굴하지 않고 **부러진다**"})
    if mode == "bottom":
        tests.append({"name": "좌굴 안전율", "value": sf_buckle, "limit": 2.0,
                      "unit": "배", "pass": sf_buckle >= 2.0, "higher_better": True,
                      "desc": f"P_cr {bk['P_cr']:.0f} N, 세장비 {bk['slenderness']:.0f}. "
                              f"약축 I_min {I_min:.0f} mm⁴, 양단 핀(보수적), "
                              f"압축 E {data.E_COMPRESSIVE:.0f} MPa. 안전율 2 는 근거없음"})
    # 크리프 경고를 **버리지 않는다.** `calc.creep_deflection` 이 외삽·비선형
    # 경고를 만드는데 2026-08-16 이전에는 아무도 읽지 않았다(D-38).
    _cw = " ⚠️ " + " / ".join(cr["warn"]) if cr.get("warn") else ""
    tests.append({"name": "모델 성립 (처짐 ≤ 두께)", "value": cr["delta_t"], "limit": thick,
                  "unit": "mm", "pass": cr["delta_t"] <= thick,
                  "creep_warn": list(cr.get("warn", [])),
                  "desc": f"{hours:g} h 후 스포크 횡처짐. 두께를 넘으면 P-δ 2차효과로 "
                          f"'모멘트 일정' 가정이 깨져 이 계산 자체가 무효가 된다. "
                          f"강성 기준이 아니다 + _cw"})

    return {
        "pass": all(t["pass"] for t in tests),
        "tests": tests,
        "section": sec,
        "S_min": S_min,
        "I_min": I_min,
        "material": mat,
        "buckling": bk,
        "sf_buckle": sf_buckle,
        "sigma_direct": direct,
        "sigma_bend": sig_bend,
        "sigma_local": sig_local,
        "kt": kt_tension,
        "kt_bending": kt_bending,
        "limits": lim,
        "creep": cr,
        "eccentricity": ecc,
        "caveat": "편심 e = t/2 (단면 끝단, 최악값) 가정. 이 때문에 굽힘응력이 "
                  "직응력의 3배가 된다. 실제 편심은 전단밴드 강성에 달렸고, "
                  "밴드가 하중을 여러 스포크로 퍼뜨리는 효과는 계산에 넣지 않았다(보수적)",
    }


def wheel_stiffness(spoke_t: float, width: float, length: float,
                    n_eff: float, load: float) -> dict:
    """휠 수직강성 추정 + 문헌 실측 대조.

    모델
    ----
    접지 스포크를 **축방향 스프링**으로 보고 병렬 합산한다.
        k_spoke = E_c · A / L,   k_wheel ≈ n_eff · k_spoke

    ⚠️ 이건 **강성 상한**(처짐 하한)이다. 전단밴드의 굽힘, 트레드 압축,
    접지부 국부변형, 스포크 굽힘 컴플라이언스를 전부 무시했다.
    실제는 이보다 무르다. 그런데도 문헌보다 훨씬 단단하다는 것이 요점이다.

    문헌 실측 (docs/06) — 전부 **탄성체 스포크**, 외경 610–700 mm:
        휠체어 NPT 139 / 자전거 FFF NPT 150 / 164.89 N/mm
    """
    A = spoke_t * width
    k_spoke = data.E_COMPRESSIVE * A / length if length else float("inf")
    k_wheel = n_eff * k_spoke
    delta = load / k_wheel if k_wheel else float("inf")
    lit = [139.0, 150.0, 164.89]
    lit_mid = sum(lit) / len(lit)
    ratio = k_wheel / lit_mid if lit_mid else float("inf")

    note = []
    if ratio > 5:
        note.append(
            f"문헌 NPT 실측({lit_mid:.0f} N/mm)보다 **{ratio:.0f}배 단단하다**. "
            f"490.5 N 에서 휠이 {delta:.3f} mm 밖에 안 눌린다(문헌급은 "
            f"{load / lit_mid:.2f} mm). 즉 **이 PLA 구조는 완충을 거의 못 한다** — "
            f"충격 흡수는 전부 TPU 트레드가 맡아야 한다. "
            f"문헌 실측은 탄성체 스포크(E 10–100 MPa) 기준이고 PLA 는 "
            f"{data.E_COMPRESSIVE:.0f} MPa 다")
    elif ratio < 0.3:
        note.append(f"문헌 대비 {1 / ratio:.1f}배 무르다. 처짐 {delta:.1f} mm 를 확인하라")

    return {"k_spoke": k_spoke, "k_wheel": k_wheel, "delta_wheel": delta,
            "lit": lit, "lit_mid": lit_mid, "ratio": ratio, "note": note,
            "model": "접지 스포크를 축방향 스프링 병렬로 본 상한 추정. "
                     "전단밴드·트레드·접지 변형 미반영"}


# ─────────────────────────────────────────────────────────────────────────
# 메시 생성
# ─────────────────────────────────────────────────────────────────────────

def build(spec: dict) -> dict:
    """derive() 결과 → 솔리드 4종. 각각 워터타이트."""
    d = spec["dims"]
    w = d["width"]
    n_out = _seg(d["r_out"])
    n_hub = _seg(d["r_hub"] + OVERLAP)      # 실제 바깥 반지름 기준으로 현 오차를 잡는다

    # 허브 — 축 구멍 뚫린 원통
    hub = M.Mesh()
    M.annulus(hub, d["r_bore"], d["r_hub"] + OVERLAP, 0, w, n_hub)

    # 전단밴드
    band = M.Mesh()
    # 밴드 바깥 = **스플라인**(홈 골 r_tread−g, 크레스트 r_tread) — D-50.
    # plate() 가 다각형 고리를 워터타이트로 만들어 준다(genus 1).
    _k_lobe = interlock_lobes(d["r_tread"])
    _band_out = spline_poly(d["r_tread"], d["r_tread"] - INTERLOCK_GROOVE,
                            _k_lobe)
    M.plate(band, _band_out,
            [M.circle_poly(0, 0, d["r_band"] - OVERLAP, ccw=False)], 0, w)

    # 트레드
    tread = M.Mesh()
    # 트레드 안쪽 = 맞물리는 리브. 리브 끝 r_tread−g+틈새 · 뿌리 r_tread+틈새.
    # 위상을 반 피치 돌려 밴드 홈 자리에 리브가 온다. 접선 틈새는 리브 호를
    # 틈새 각도만큼 좁혀서 만든다.
    # 반경: 리브 뿌리는 **압입 간섭**(OVERLAP/2 = 0.3, 원설계 그대로 — TPU 를
    # 늘려 끼우는 축방향 고정), 리브 끝은 홈 골에 틈새 0.25. 접선: 리브 호를
    # 틈새 각도만큼 좁힌다 — 조립은 축방향 슬라이드다.
    _clr_ang = INTERLOCK_CLEAR / d["r_tread"]
    _rib_frac = 0.5 - _clr_ang * _k_lobe / (2.0 * math.pi)
    # **위상은 반 피치가 아니다**(D-56). 초판은 phase=π/k 로 놓았는데, 그러면
    # 리브가 밴드 **크레스트 위**에 앉는다 — 720각 샘플링에서 47 % 구간이
    # 0.95 mm(=홈깊이−틈새) 간섭이었다. 물림 조건: 리브 중심 = 홈 중심.
    #   밴드 홈 중심 = 1.5π/k.  리브 중심 = p + (2π/k)(1 − rib_frac/2)
    #   ⇒ p = −clr_ang/2  (틈새 각의 절반만큼 음의 위상)
    # 아래 검사(전 각도 간극 샘플링)가 매 스위트 실행에서 이것을 지킨다.
    _tread_in = spline_poly(d["r_tread"] - OVERLAP * 0.5,
                            d["r_tread"] - INTERLOCK_GROOVE + INTERLOCK_CLEAR,
                            _k_lobe, arc_hi_frac=1.0 - _rib_frac,
                            phase=-_clr_ang / 2.0)
    M.plate(tread, M.circle_poly(0, 0, d["r_out"]), [_tread_in], 0, w)

    # 스포크 — 겹침만큼 양쪽으로 파고들게.
    # **스포크마다 별개 메시로 만들어 concat 한다.** 하나의 메시에 다 넣으면
    # 뿌리에서 이웃 스포크와 닿을 때 정점이 병합돼 비매니폴드가 된다.
    spokes = M.Mesh()
    N = int(d["spokes"])
    for i in range(N):
        theta = 2 * math.pi * i / N
        poly = spoke_polygon(
            d["r_hub"] - OVERLAP, d["r_band"] + OVERLAP,
            d["spoke_t"], theta, d["spoke_curve"], d["fillet"])
        one = M.Mesh()
        M.prism(one, poly, 0, w)
        spokes.concat(one)

    parts = {"hub": hub, "band": band, "tread": tread, "spokes": spokes}
    report = {}
    for k, m in parts.items():
        c = m.check()
        report[k] = {"tri": len(m.f), "vert": len(m.v),
                     "volume_mm3": c["volume"], "watertight": c["watertight"],
                     "problems": c["problems"], "genus": c["genus"]}

    # 질량 — 트레드만 TPU 고 나머지는 PLA. 밀도는 `data` 단일 선언.
    rho = {"hub": data.RHO_PLA, "band": data.RHO_PLA,
           "spokes": data.RHO_PLA, "tread": data.RHO_TPU}
    for k in report:
        report[k]["mass_g"] = calc.mass_g(report[k]["volume_mm3"], rho[k])
    total_vol = sum(r["volume_mm3"] for r in report.values())
    total_mass = sum(r["mass_g"] for r in report.values())

    return {
        "parts": parts,
        "report": report,
        "total": {
            "volume_mm3": total_vol,
            "mass_g": total_mass,
            "triangles": sum(r["tri"] for r in report.values()),
            "watertight": all(r["watertight"] for r in report.values()),
            "note": "겹침(overlap)을 둔 별개 솔리드다. 슬라이서가 합집합으로 붙인다. "
                    "합친 부피는 겹침만큼 과대평가된다",
        },
        "bbox": {"x": d["r_out"] * 2, "y": d["r_out"] * 2, "z": w},
        # **부분별 외피.** 익스포트가 PLA/TPU 로 나눠 내보내는데 전체 기준
        # bbox 하나만 주면 PLA 부의 선언이 트레드 두께만큼 크게 나온다
        # (⌀200 선언 vs 실측 ⌀196). 치수 대조 검사가 그것을 잡았다(D-41).
        "bbox_by_part": {
            "all": {"x": d["r_out"] * 2, "y": d["r_out"] * 2, "z": w},
            "pla": {"x": (d["r_out"] - d["tread_t"]) * 2,
                    "y": (d["r_out"] - d["tread_t"]) * 2, "z": w},
            "tread": {"x": d["r_out"] * 2, "y": d["r_out"] * 2, "z": w},
        },
    }


def to_stl(built: dict, which: str = "all", header: str = "NPT wheel") -> bytes:
    """STL 바이트. which='all' 이면 PLA 3종을 한 파일에, 아니면 부품 하나."""
    if which in ("all", "everything"):
        keys = ("hub", "spokes", "band") if which == "all"             else ("hub", "spokes", "band", "tread")
        m = M.Mesh()
        for k in keys:
            m.concat(built["parts"][k])       # 병합하지 않는다 — 별개 솔리드다
        tag = "PLA: hub+spokes+band" if which == "all" else "all"
        return m.to_stl_binary(f"{header} ({tag})")
    if which not in built["parts"]:
        raise ValueError(f"모르는 부품: {which}")
    return built["parts"][which].to_stl_binary(f"{header} — {which}")


def printability(spec: dict, nozzle: float = 0.4, line_w: float = 0.42,
                 layer: float = 0.2) -> dict:
    """출력 가능성 검사.

    이 형상은 Z 방향 단순 압출이라 **오버행이 0** 이고 서포트가 필요 없다.
    문제가 되는 것은 **벽이 두께 안에 들어가는가** 다.

    벽 n 겹을 양쪽에 두면 2·n·line_w 를 먹는다. 스포크가 그보다 얇으면
    슬라이서가 벽을 겹치거나 지워서 실제 두께가 설계와 달라진다.
    남는 폭이 line_w 보다 작으면 그 틈은 채워지지 않거나 과압출된다.
    """
    d = spec["dims"]
    wall = spec["input"]["wall"]
    t = d["spoke_t"]
    wall_w = 2 * wall * line_w
    core = t - wall_w
    layers = int(round(d["width"] / layer))

    def up(v):
        """0.1 mm 단위 올림. 내림하면 제안값이 현재값과 같아져 쓸모없어진다."""
        return math.ceil(v * 10) / 10

    items, bad = [], False
    if core < 0:
        bad = True
        items.append({
            "key": "스포크에 벽이 안 들어간다", "state": "bad",
            "desc": f"두께 {t:.2f} mm < 벽 {wall:.0f}겹 양쪽 {wall_w:.2f} mm. "
                    f"슬라이서가 벽을 지우거나 겹쳐서 **실제 두께가 설계와 달라진다.** "
                    f"벽을 {int(t / (2 * line_w))}겹 이하로 줄이거나 두께를 "
                    f"{up(wall_w):.1f} mm 이상으로"})
    elif core < line_w:
        items.append({
            "key": "벽 사이 틈이 선폭보다 좁다", "state": "warn",
            "desc": f"두께 {t:.2f} − 벽 {wall_w:.2f} = {core:.2f} mm 남는다 "
                    f"(선폭 {line_w} mm). 그 틈은 안 채워지거나 과압출된다. "
                    f"두께를 {up(wall_w + line_w):.1f} mm 로 올리면 깔끔하다"})
    else:
        items.append({
            "key": "스포크 벽 배치", "state": "ok",
            "desc": f"두께 {t:.2f} = 벽 {wall_w:.2f} + 내부 {core:.2f} mm. "
                    f"인필 {spec['input']['infill']:.0f} % 가 들어갈 자리가 있다"})

    # 가장 얇은 살 — 트레드
    thin = min(d["tread_t"], d["band_t"], d["hub_t"])
    min_wall = 2 * line_w
    if thin < min_wall:
        bad = True
        items.append({"key": "링 살이 벽 2겹보다 얇다", "state": "bad",
                      "desc": f"최소 살 {thin:.2f} mm < {min_wall:.2f} mm. 출력이 안 된다"})

    items.append({
        "key": "오버행 · 서포트", "state": "ok",
        "desc": f"Z 축이 휠 축이라 **모든 층이 동일**하다. 오버행 0°, 서포트 불필요. "
                f"{layers}층 × {layer} mm. 스포크가 flat 방향이라 "
                f"Reverte 2020 기준 Upright 대비 인장강도 4.2배"})

    r = calc.nozzle_layer(nozzle, layer)
    items.append({
        "key": "노즐 / 레이어 비", "state": r["zone"]["state"],
        "desc": f"r = {r['r']:.1f} — {r['zone']['desc']}. 강도 페널티 "
                f"−{r['penalty']:.1f} MPa (Kuznetsov 2018, R²=0.958)"})

    return {"pass": not bad, "items": items,
            "wall_width": wall_w, "core": core, "layers": layers,
            "nozzle": nozzle, "line_w": line_w, "layer": layer}


# 설계 스윕 — 변수 하나를 훑어서 결과가 어떻게 움직이는지 본다.
# 어느 값을 고를지는 표 하나보다 곡선 하나가 빠르다.
SWEEP_PARAMS = {
    "spokes":      {"label": "스포크 개수",   "unit": "개",  "lo": 4,    "hi": 48,   "int": True},
    "hub_ratio":   {"label": "허브비",        "unit": "",    "lo": 0.25, "hi": 0.75, "int": False},
    "contact_deg": {"label": "접지각",        "unit": "°",   "lo": 10,   "hi": 120,  "int": False},
    "load":        {"label": "하중",          "unit": "N",   "lo": 100,  "hi": 1500, "int": False},
    "width":       {"label": "휠 폭",         "unit": "mm",  "lo": 15,   "hi": 100,  "int": False},
    "od":          {"label": "외경",          "unit": "mm",  "lo": 100,  "hi": 500,  "int": False},
}


def sweep(base: dict, param: str, n: int = 28) -> dict:
    """변수 하나를 훑으며 설계 결과를 곡선으로 낸다.

    base 는 derive() 에 넘길 인자 dict. param 만 바꿔가며 재계산한다.
    성립하지 않는 조합(스포크 자리 없음 등)은 조용히 건너뛴다 — 곡선에 구멍이 난다.
    """
    if param not in SWEEP_PARAMS:
        raise ValueError(f"스윕할 수 없는 변수: {param}. "
                         f"가능: {', '.join(SWEEP_PARAMS)}")
    meta = SWEEP_PARAMS[param]
    xs, out = [], {k: [] for k in
                   ("spoke_t", "mass", "sigma", "sf_buckle", "delta_t",
                    "n_eff", "spoke_len", "k_wheel", "sigma_worst")}
    fails = 0
    for i in range(n):
        v = meta["lo"] + (meta["hi"] - meta["lo"]) * i / (n - 1)
        if meta["int"]:
            v = int(round(v))
            if xs and v == xs[-1]:
                continue
        kw = dict(base)
        kw[param] = v
        # 스윕하는 변수는 자동 유도에 맡긴다 — 직접 지정돼 있으면 곡선이 평평해진다
        if param in ("load", "spokes", "contact_deg"):
            kw["spoke_t"] = None
            kw["fillet"] = None
        try:
            sp = derive(**kw)
        except ValueError:
            fails += 1
            continue
        d, c = sp["dims"], sp["check"]
        xs.append(v)
        out["spoke_t"].append(d["spoke_t"])
        out["mass"].append(build(sp)["total"]["mass_g"])
        out["sigma"].append(c["sigma_local"])
        out["sf_buckle"].append(c["sf_buckle"])
        out["delta_t"].append(c["creep"]["delta_t"])
        out["n_eff"].append(sp["load"]["n_eff"])
        out["spoke_len"].append(d["spoke_len"])
        out["k_wheel"].append(sp["stiffness"]["k_wheel"])
        out["sigma_worst"].append(sp["check_worst"]["sigma_local"])
    return {"param": param, "label": meta["label"], "unit": meta["unit"],
            "x": xs, **out, "skipped": fails,
            "sigma_limit": data.CREEP["limit"], "sf_limit": 2.0}


def outline(spec: dict, n_ring: int = 180) -> dict:
    """화면 미리보기용 2D 윤곽선 (XY 평면). 폴리라인 목록."""
    d = spec["dims"]

    def circ(r):
        return {"x": [r * math.cos(2 * math.pi * i / n_ring) for i in range(n_ring + 1)],
                "y": [r * math.sin(2 * math.pi * i / n_ring) for i in range(n_ring + 1)]}

    rings = [
        {"label": "외경", "r": d["r_out"], **circ(d["r_out"])},
        {"label": "트레드 안쪽", "r": d["r_tread"], **circ(d["r_tread"])},
        {"label": "밴드 안쪽", "r": d["r_band"], **circ(d["r_band"])},
        {"label": "허브 바깥", "r": d["r_hub"], **circ(d["r_hub"])},
        {"label": "축", "r": d["r_bore"], **circ(d["r_bore"])},
    ]
    sp = []
    N = int(d["spokes"])
    for i in range(N):
        poly = spoke_polygon(d["r_hub"], d["r_band"], d["spoke_t"],
                             2 * math.pi * i / N, d["spoke_curve"], d["fillet"])
        sp.append({"x": [p[0] for p in poly] + [poly[0][0]],
                   "y": [p[1] for p in poly] + [poly[0][1]]})
    return {"rings": rings, "spokes": sp, "r_max": d["r_out"]}


# 자유경간 계약을 감시할 격자. **선언 스윕 범위(`SWEEP_PARAMS`)를 대표**하도록
# 고정한다 — 고정이라야 위반 건수를 검사로 못 박을 수 있다.
SPAN_DOMAIN_OD = (120.0, 150.0, 200.0, 250.0, 300.0, 400.0, 500.0, 610.0)
SPAN_DOMAIN_W = (20.0, 40.0, 80.0)
SPAN_DOMAIN_P = (245.0, 490.5, 981.0)
SPAN_DOMAIN_N = (4, 6, 12, 24, 48)

# 현재 위반 건수. **줄이는 방향으로만 갱신하라** — 늘면 설계 가능 영역이
# 좁아졌다는 뜻이고, 그건 대개 다른 값을 고치다 생긴 부작용이다(D-35).
# 2026-08-16 D-50: 48 → 50. 인터로킹 홈(1.2 mm)이 r_band 를 안쪽으로 옮겨
# 자유경간이 그만큼 줄었다 — **접착 계면 SF 0.9 를 형상으로 3 이상으로 올린
# 의식적 대가**다. "내리는 방향으로만" 규칙의 예외는 이렇게 이유와 함께 적는다.
SPAN_DOMAIN_BASELINE = 50


def free_span_domain(min_frac=0.15):
    """선언 스윕 범위에서 **자유경간 계약이 깨지는 조합**을 센다.

    계약(`interfaces.contracts`)은 배포 제원 한 점에서만 판정된다. 그런데
    생성기는 훨씬 넓은 범위를 받는다 — 그 안에서 계약이 어디까지 성립하는지
    **아무도 안 보고 있었다**(D-35). 여기서 격자로 훑어 건수를 고정한다.

    위반이 0 이 아닌 것은 결함이 아니다 — 스포크가 적고 하중이 크면 밴드가
    반경을 다 먹는 것은 **물리**다. 결함은 그것을 **모르고 있던 것**이고,
    조용히 **늘어나는 것**이다. 그래서 건수를 기준선으로 박는다."""
    bad, total, worst = [], 0, (2.0, None)
    for od in SPAN_DOMAIN_OD:
        for wd in SPAN_DOMAIN_W:
            for P in SPAN_DOMAIN_P:
                for n in SPAN_DOMAIN_N:
                    try:
                        d = derive(od=od, width=wd, bore=20.0, spokes=n,
                                   load=P)["dims"]
                    except (ValueError, ZeroDivisionError):
                        continue
                    total += 1
                    f = d["spoke_len"] / od
                    if f < min_frac:
                        bad.append({"od": od, "width": wd, "load": P,
                                    "spokes": n, "span_frac": f})
                        if f < worst[0]:
                            worst = (f, (od, wd, P, n))
    return {"violations": len(bad), "total": total, "rows": bad,
            "worst_frac": worst[0] if worst[1] else None,
            "worst_at": worst[1], "baseline": SPAN_DOMAIN_BASELINE,
            "grew": len(bad) > SPAN_DOMAIN_BASELINE,
            "why": ("%d/%d 조합이 자유경간 %.0f %% 미달 (최악 %.2f %% @ "
                    "⌀%.0f·폭%.0f·%.0f N·스포크%d)"
                    % (len(bad), total, 100 * min_frac,
                       100 * worst[0], *worst[1]) if worst[1]
                    else "0/%d — 전 범위 충족" % total)}
