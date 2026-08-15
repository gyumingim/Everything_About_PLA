"""2D 평면 프레임 유한요소 해석기 — 외부 의존 numpy 하나.

    python fea.py            # 해석해 대조 검증 전량 실행

왜 이것을 직접 만드는가
-----------------------
이 저장소의 **최대 미해결 가정**은 접지각 40°다(`req~contact-angle~1`). 스포크당
하중 전체가 여기 비례하는데 실측이 0건이고, 실물 시험은 **영구 불가**다
(`req~physical-test~1`, 사용자 확정). 즉 이 가정을 좁힐 길은 **독립 수치해석뿐**이다.

`sudo` 가 없어 FreeCAD/CalculiX 를 설치할 수 없다(실측 확인). 그래서 `mesh.py` 와
같은 자족 원칙으로 직접 만든다. **직접 만든 해석기는 해석해로 검증할 수 있으므로**
신뢰의 근거가 오히려 명확하다 — `test_fea.py` 가 매 실행 그것을 증명한다.

왜 3D 솔리드가 아니라 **평면 프레임**인가
------------------------------------------
접지각 문제는 연속체 문제가 아니라 **구조 문제**다. "접지에서 스포크 몇 개가
하중을 나눠 받는가"는 림(원환)과 스포크의 **상대 강성**이 정하며, 그것은 보 요소로
정확히 풀린다. 3D 테트라 메시는 같은 답을 100배 비싸게, 더 많은 가정을 얹어 낸다.
응력집중(Kt) 처럼 연속체가 필요한 것은 이미 폐형식(Noda 1997)이 `calc.py` 에 있다.

왜 scipy 를 안 쓰는가
---------------------
이 환경의 scipy 1.8.0 은 numpy 1.26.4 와 **버전 불일치 경고**를 낸다(실측).
사람이 타는 설계의 해석 도구가 불일치 스택 위에 서면 안 된다. 이 문제 규모는
노드 수백 개 = DOF 1500 미만이라 **밀집 행렬 직접해로 즉시 풀린다**(0.1 s 미만).
DOF 가 5000 을 넘으면 그때 희소해를 재검토한다 — 지금 넣는 것은 근거 없는 복잡도다.

부호·좌표 규약
--------------
- 전역 좌표 x(우) · y(위). 절점 자유도 순서는 `(u, v, θ)`, θ 는 **반시계 양**.
- 요소 국부 x 축은 절점 i → j 방향. 국부 y 는 그것을 반시계 90° 돌린 방향.
- 요소 단부력은 **국부 좌표**로 돌려준다: `(N_i, V_i, M_i, N_j, V_j, M_j)`.
  `N_i` 는 국부 x 방향 성분이므로 **압축이 양수**가 아니다 — 인장이 양수가 되도록
  `axial()` 이 부호를 정리해 준다(관례 혼동이 실제 설계 오류를 만든 적이 있다).
"""
from __future__ import annotations

import math

import numpy as np

DOF_PER_NODE = 3

# 조건수(cond) 는 SVD 라 O(n³) 이고 상수가 크다. 이 크기 이하에서만 진단용으로 낸다 —
# 특이성의 실제 검출은 LinAlgError · 유한성 · **평형 잔여력**이 담당한다(solve 주석 참조).
COND_MAX_DOF = 400


class Frame(object):
    """2D 평면 프레임. 보 요소는 Euler-Bernoulli(전단변형 무시).

    전단변형을 무시해도 되는 근거: **부재** 세장비 L/h > 10 이면 Timoshenko 대비
    오차가 수 % 이하다. 이 저장소의 스포크는 L/t 가 10 을 넘는다(예 60/3.8 ≈ 16).
    부재 세장비가 그보다 작으면 모델 작성자가 `warn()` 으로 등재한다 —
    **요소 길이로 판정하지 않는다**(`warn()` 독스트링에 이유가 있다).
    """

    def __init__(self):
        self.nodes = []          # [(x, y)]
        self.elems = []          # [dict(i, j, E, A, I, c, udl)]
        self._fixed = {}         # node -> set of local dof index (0=u,1=v,2=theta)
        self._loads = {}         # node -> [fx, fy, mz]
        self.notes = []          # 모델 작성자가 붙인 경고(세장비 등)

    def warn(self, msg):
        """모델 수준 경고를 붙인다.

        **왜 요소 단위로 자동 판정하지 않는가**: 전단변형 무시 오차는 (h/L)² 로
        스케일하는데 그 L 은 **부재의 굽힘 스팬**이지 요소 길이가 아니다. 슬렌더한
        보를 요소 10개로 쪼갠다고 전단오차가 커지지 않는다. 그런데 초판은 요소
        길이로 판정해서 정상 모델(L/h = 20)에 거짓 경고를 냈다 — `test_fea.py` §9 가
        잡았다. 스팬을 아는 것은 **모델을 만드는 쪽**이므로 판정도 거기서 한다."""
        self.notes.append(str(msg))

    @staticmethod
    def slenderness_note(L_member, h, ratio_min=10.0):
        """부재 스팬 L / 단면높이 h 가 작으면 경고 문자열, 아니면 None."""
        if h <= 0:
            return None
        r = L_member / h
        if r >= ratio_min:
            return None
        return ("세장비 L/h = %.1f < %.0f — Euler-Bernoulli 가 전단변형을 무시하므로 "
                "처짐을 과소평가한다(오차 ~(h/L)² 스케일)" % (r, ratio_min))

    # ------------------------------------------------------------ 모델 구성
    def node(self, x, y):
        self.nodes.append((float(x), float(y)))
        return len(self.nodes) - 1

    def beam(self, i, j, E, A, I, c=None, udl=0.0):
        """보 요소. `c` 는 중립축~최외단 거리(응력용), `udl` 은 국부 y 등분포하중."""
        if i == j:
            raise ValueError("요소의 두 절점이 같다: %d" % i)
        if min(E, A, I) <= 0:
            raise ValueError("E·A·I 는 양수여야 한다 (E=%g A=%g I=%g)" % (E, A, I))
        self.elems.append({"i": int(i), "j": int(j), "E": float(E), "A": float(A),
                           "I": float(I), "c": (None if c is None else float(c)),
                           "udl": float(udl)})
        return len(self.elems) - 1

    def fix(self, n, u=True, v=True, rot=True):
        s = self._fixed.setdefault(int(n), set())
        if u:
            s.add(0)
        if v:
            s.add(1)
        if rot:
            s.add(2)

    def load(self, n, fx=0.0, fy=0.0, mz=0.0):
        p = self._loads.setdefault(int(n), [0.0, 0.0, 0.0])
        p[0] += float(fx)
        p[1] += float(fy)
        p[2] += float(mz)

    # ------------------------------------------------------------ 요소 행렬
    def _geom(self, e):
        xi, yi = self.nodes[e["i"]]
        xj, yj = self.nodes[e["j"]]
        dx, dy = xj - xi, yj - yi
        L = math.hypot(dx, dy)
        if L <= 0:
            raise ValueError("요소 길이가 0 이다 (절점 %d-%d)" % (e["i"], e["j"]))
        return L, dx / L, dy / L

    @staticmethod
    def _k_local(E, A, I, L):
        """국부 강성 6×6. 축(0,3) + 굽힘(1,2,4,5)."""
        k = np.zeros((6, 6))
        ea = E * A / L
        k[0, 0] = k[3, 3] = ea
        k[0, 3] = k[3, 0] = -ea
        ei = E * I
        a = 12.0 * ei / L ** 3
        b = 6.0 * ei / L ** 2
        c4 = 4.0 * ei / L
        c2 = 2.0 * ei / L
        idx = [1, 2, 4, 5]
        kb = np.array([[a,  b, -a,  b],
                       [b, c4, -b, c2],
                       [-a, -b,  a, -b],
                       [b, c2, -b, c4]])
        for r in range(4):
            for s in range(4):
                k[idx[r], idx[s]] = kb[r, s]
        return k

    @staticmethod
    def _T(cx, cy):
        """전역 → 국부 변환 6×6."""
        T = np.zeros((6, 6))
        for blk in (0, 3):
            T[blk + 0, blk + 0] = cx
            T[blk + 0, blk + 1] = cy
            T[blk + 1, blk + 0] = -cy
            T[blk + 1, blk + 1] = cx
            T[blk + 2, blk + 2] = 1.0
        return T

    @staticmethod
    def _fef(w, L):
        """등분포하중 w(국부 y)의 고정단력 `(V_i, M_i, V_j, M_j)`.

        부호: 아래로 향하는 하중을 w<0 으로 준다. 고정단 반력은 그 반대다."""
        return np.array([w * L / 2.0, w * L ** 2 / 12.0,
                         w * L / 2.0, -w * L ** 2 / 12.0])

    # ------------------------------------------------------------------ 해
    def solve(self):
        n = len(self.nodes)
        if n == 0:
            raise ValueError("절점이 없다")
        ndof = n * DOF_PER_NODE
        K = np.zeros((ndof, ndof))
        F = np.zeros(ndof)
        warnings = list(self.notes)

        for eid, e in enumerate(self.elems):
            L, cx, cy = self._geom(e)
            kl = self._k_local(e["E"], e["A"], e["I"], L)
            T = self._T(cx, cy)
            kg = T.T @ kl @ T
            dofs = self._dofs(e)
            K[np.ix_(dofs, dofs)] += kg
            if e["udl"]:
                # 등가절점하중 = −고정단력. 국부 → 전역.
                v_i, m_i, v_j, m_j = self._fef(e["udl"], L)
                fl = np.array([0.0, v_i, m_i, 0.0, v_j, m_j])
                F[dofs] += T.T @ fl

        for nd, p in self._loads.items():
            b = nd * DOF_PER_NODE
            F[b:b + 3] += np.array(p)

        fixed = sorted({nd * DOF_PER_NODE + d
                        for nd, s in self._fixed.items() for d in s})
        free = np.array([i for i in range(ndof) if i not in set(fixed)], dtype=int)
        if free.size == 0:
            raise ValueError("자유도가 전부 구속됐다")

        Kff = K[np.ix_(free, free)]
        # 특이성 검사 — 강체운동이 남아 있으면 여기서 정직하게 죽는다.
        # (선형해에서 조용히 쓰레기 값을 내는 것이 최악이다)
        #
        # **초판은 매 해마다 `np.linalg.cond` 를 불렀는데 그것은 SVD 라 O(n³) 이고
        # 상수가 크다.** 밴드 576절점(DOF 1764) 모델에서 위상 25개를 쓸자 수 분이
        # 걸렸다 — 정확도에 기여하지 않는 순수 낭비였다. 지금은 세 겹으로 본다:
        #   (1) 정확 특이 -> LAPACK 이 LinAlgError 를 던진다
        #   (2) 근사 특이 -> 해가 발산해 유한성 검사에 걸린다
        #   (3) 그 외 -> **평형 잔여력**이 진짜 검출기다(아래). O(n²) 로 충분하다.
        # cond 는 작은 계에서만(진단이 싼 구간) 참고로 낸다.
        try:
            d = np.zeros(ndof)
            d[free] = np.linalg.solve(Kff, F[free])
        except np.linalg.LinAlgError:
            raise ValueError(
                "강성행렬이 특이하다. 구속이 부족해 강체운동이 남아 있거나 "
                "요소가 끊겨 있다.")
        if not np.isfinite(d).all():
            raise ValueError("해가 유한하지 않다 — 강성행렬이 사실상 특이하다.")

        R = K @ d - F                      # 전 절점 잔여력 = 반력(구속점) / ~0(자유점)

        # 평형 검사: 자유 자유도의 잔여력은 0 이어야 한다. **이것이 주 검출기다.**
        resid = float(np.abs(R[free]).max()) if free.size else 0.0
        scale = max(1.0, float(np.abs(F).max()))
        if resid / scale > 1e-8:
            raise ValueError("평형이 안 맞는다 (잔여 %.3g / 하중 %.3g)" % (resid, scale))

        cond = float(np.linalg.cond(Kff)) if free.size <= COND_MAX_DOF else None
        return Result(self, d, R, warnings, cond)

    def _dofs(self, e):
        i, j = e["i"], e["j"]
        return np.array([i * 3, i * 3 + 1, i * 3 + 2,
                         j * 3, j * 3 + 1, j * 3 + 2], dtype=int)


class Result(object):
    """해 결과. 변위·반력·요소 단부력·응력."""

    def __init__(self, frame, d, R, warnings, cond):
        self.f = frame
        self.d = d
        self.R = R
        self.warnings = warnings
        self.cond = cond

    # ------------------------------------------------------------- 절점 값
    def disp(self, n):
        b = n * DOF_PER_NODE
        return float(self.d[b]), float(self.d[b + 1]), float(self.d[b + 2])

    def reaction(self, n):
        b = n * DOF_PER_NODE
        return float(self.R[b]), float(self.R[b + 1]), float(self.R[b + 2])

    def max_disp(self):
        """(최대 |변위| 크기, 그 절점)."""
        best, bi = 0.0, 0
        for i in range(len(self.f.nodes)):
            u, v, _t = self.disp(i)
            m = math.hypot(u, v)
            if m > best:
                best, bi = m, i
        return best, bi

    # ----------------------------------------------------------- 요소 단부력
    def end_forces(self, eid):
        """국부 좌표 단부력 `(N_i, V_i, M_i, N_j, V_j, M_j)`.

        등분포하중이 있으면 **고정단력을 되더한다** — 안 더하면 요소 내부 하중이
        절점으로만 반영돼 단부 모멘트가 틀린다(이 부류가 프레임 해석의 고전적 오류다)."""
        e = self.f.elems[eid]
        L, cx, cy = self.f._geom(e)
        T = self.f._T(cx, cy)
        kl = self.f._k_local(e["E"], e["A"], e["I"], L)
        dofs = self.f._dofs(e)
        fl = kl @ (T @ self.d[dofs])
        if e["udl"]:
            v_i, m_i, v_j, m_j = self.f._fef(e["udl"], L)
            fl += np.array([0.0, -v_i, -m_i, 0.0, -v_j, -m_j])
        return tuple(float(x) for x in fl)

    def axial(self, eid):
        """축력 [N]. **인장이 양수**(국부 부호를 관례로 정리한 값)."""
        N_i = self.end_forces(eid)[0]
        return -N_i

    def moment_max(self, eid):
        """요소 양단 |M| 중 큰 값 [N·mm].

        등분포하중이 있으면 경간 내부가 더 클 수 있다 — 그 경우 내부 최대도 함께 본다."""
        N_i, V_i, M_i, N_j, V_j, M_j = self.end_forces(eid)
        best = max(abs(M_i), abs(M_j))
        e = self.f.elems[eid]
        if e["udl"]:
            L = self.f._geom(e)[0]
            w = e["udl"]
            # M(x) = -M_i + V_i·x + w·x²/2 (국부). 정점 x* = -V_i/w
            if w != 0:
                xs = -V_i / w
                if 0.0 < xs < L:
                    best = max(best, abs(-M_i + V_i * xs + w * xs ** 2 / 2.0))
        return best

    def stress(self, eid):
        """축응력 + 굽힘응력의 절대 최대 [MPa]. `c` 를 준 요소만.

        σ = |N|/A + |M|·c/I. **두 항을 절대값으로 더한다** — 어느 단면 어느 섬유가
        최악인지 모를 때 그것이 보수적이다."""
        e = self.f.elems[eid]
        if e["c"] is None:
            raise ValueError("요소 %d 에 c(중립축~최외단)가 없다" % eid)
        N = abs(self.axial(eid))
        M = self.moment_max(eid)
        return N / e["A"] + M * e["c"] / e["I"]


# ══════════════════════════════════════════════════════════════════════
# 단면 헬퍼 — 직사각 단면(이 저장소의 2.5D 부재는 전부 직사각이다)
# ══════════════════════════════════════════════════════════════════════
def rect(b, h):
    """폭 b(면외) × 높이 h(굽힘 방향) 직사각 단면 -> (A, I, c).

    **어느 쪽이 굽힘 방향인지 틀리면 8.33배 과소평가한다** — 이 저장소가 실제로
    겪은 결함이다(2026-08-13, 강축 단면계수를 약축 굽힘에 썼다). h 가 굽힘
    평면 안의 치수다."""
    A = b * h
    I = b * h ** 3 / 12.0
    return A, I, h / 2.0


# ══════════════════════════════════════════════════════════════════════
# 표준 모델 — 검증용
# ══════════════════════════════════════════════════════════════════════
def cantilever(E, A, I, L, n=8, P=0.0, w=0.0, c=None):
    """한쪽 고정 외팔보. 끝단 하중 P(전역 −y) 또는 등분포 w."""
    f = Frame()
    ns = [f.node(L * k / n, 0.0) for k in range(n + 1)]
    for k in range(n):
        f.beam(ns[k], ns[k + 1], E, A, I, c=c, udl=w)
    f.fix(ns[0])
    if P:
        f.load(ns[-1], fy=-P)
    if c:
        note = Frame.slenderness_note(L, 2.0 * c)
        if note:
            f.warn("외팔보: " + note)
    return f, ns


def simply_supported(E, A, I, L, n=8, P=0.0, w=0.0, c=None):
    """단순지지 보. 중앙 집중하중 P 또는 등분포 w. n 은 짝수여야 중앙 절점이 생긴다."""
    if n % 2:
        raise ValueError("n 은 짝수여야 중앙에 절점이 생긴다")
    f = Frame()
    ns = [f.node(L * k / n, 0.0) for k in range(n + 1)]
    for k in range(n):
        f.beam(ns[k], ns[k + 1], E, A, I, c=c, udl=w)
    f.fix(ns[0], u=True, v=True, rot=False)
    f.fix(ns[-1], u=False, v=True, rot=False)
    if P:
        f.load(ns[n // 2], fy=-P)
    if c:
        note = Frame.slenderness_note(L, 2.0 * c)
        if note:
            f.warn("단순지지보: " + note)
    return f, ns


def fixed_fixed(E, A, I, L, n=8, P=0.0, c=None):
    """양단고정 보, 중앙 집중하중."""
    if n % 2:
        raise ValueError("n 은 짝수여야 한다")
    f = Frame()
    ns = [f.node(L * k / n, 0.0) for k in range(n + 1)]
    for k in range(n):
        f.beam(ns[k], ns[k + 1], E, A, I, c=c)
    f.fix(ns[0])
    f.fix(ns[-1])
    if P:
        f.load(ns[n // 2], fy=-P)
    if c:
        note = Frame.slenderness_note(L, 2.0 * c)
        if note:
            f.warn("양단고정보: " + note)
    return f, ns


def ring(E, A, I, R, n=64, c=None):
    """얇은 원환 — 절점 n 개를 원주에 균등 배치하고 직선 보로 잇는다.

    **왜 검증에 쓰는가**: 원환의 지름방향 집중하중 처짐에는 폐형식이 있다
    (Castigliano). 직선 보로 근사한 다각형이 n 을 늘릴 때 그 값으로 수렴하는지가
    이 해석기의 **곡선 구조 신뢰도**를 증명한다 — NPT 휠의 림이 정확히 그 형상이다.

    반환: (frame, node_ids). 0번 절점이 각도 0(오른쪽), 반시계 순서.
    """
    if n < 8:
        raise ValueError("n >= 8 이어야 원환 근사가 의미 있다")
    f = Frame()
    ns = []
    for k in range(n):
        th = 2.0 * math.pi * k / n
        ns.append(f.node(R * math.cos(th), R * math.sin(th)))
    for k in range(n):
        f.beam(ns[k], ns[(k + 1) % n], E, A, I, c=c)
    if c:
        # 원환의 판정 기준은 **얇은 원환 가정**(R/h)이다. 요소 길이가 아니다 —
        # 요소를 잘게 쪼갤수록 기하는 정확해지지 나빠지지 않는다.
        h = 2.0 * c
        if R / h < 10.0:
            f.warn("원환: R/h = %.1f < 10 — 두꺼운 링이라 굽힘만 고려한 폐형식"
                   "(Δv = 0.1488·PR³/EI)과 어긋난다. 축·전단 성분이 커진다" % (R / h))
    return f, ns


# ══════════════════════════════════════════════════════════════════════
# 평면응력 — 구멍 주변 응력집중처럼 **연속체가 필요한 것**만
# ══════════════════════════════════════════════════════════════════════
# 왜 프레임으로 안 되는가: 보 요소는 단면을 한 점으로 본다. 구멍 가장자리의
# 응력 상승(Kt)은 단면 안의 응력 분포 문제라 연속체 요소가 있어야 보인다.
# `parts.py` 는 구멍에서 **순단면만** 쓰고 Kt 를 전혀 적용하지 않는다
# (`kt` 사용 0건) — 그것이 얼마나 낙관인지 재려면 이 계층이 필요하다.
#
# CST(상수변형률 삼각형)를 쓴다. 요소마다 응력이 상수라 **수렴이 느리고 아래에서**
# 접근한다 — 그래서 Kt 는 반드시 **메시 수렴을 같이 보고**해야 한다. Q4/Q8 이
# 더 빠르지만 CST 는 구현이 짧고 틀릴 자리가 적다. 정확도는 메시로 산다.

class Plane(object):
    """평면응력 CST. 두께 `t` 는 전 요소 공통(2.5D 부재라 그렇다)."""

    def __init__(self, E, nu, t):
        if E <= 0 or t <= 0 or not -1.0 < nu < 0.5:
            raise ValueError("E·t 는 양수, 포아송비는 −1<ν<0.5")
        self.E, self.nu, self.t = float(E), float(nu), float(t)
        self.nodes = []
        self.tris = []
        self._fixed = {}
        self._loads = {}

    def node(self, x, y):
        self.nodes.append((float(x), float(y)))
        return len(self.nodes) - 1

    def tri(self, i, j, k):
        if len({i, j, k}) != 3:
            raise ValueError("삼각형의 세 절점이 서로 달라야 한다")
        self.tris.append((int(i), int(j), int(k)))
        return len(self.tris) - 1

    def fix(self, n, x=False, y=False):
        s = self._fixed.setdefault(int(n), set())
        if x:
            s.add(0)
        if y:
            s.add(1)

    def load(self, n, fx=0.0, fy=0.0):
        p = self._loads.setdefault(int(n), [0.0, 0.0])
        p[0] += float(fx)
        p[1] += float(fy)

    def _D(self):
        """평면응력 구성행렬."""
        E, nu = self.E, self.nu
        c = E / (1.0 - nu * nu)
        return np.array([[c, c * nu, 0.0],
                         [c * nu, c, 0.0],
                         [0.0, 0.0, c * (1.0 - nu) / 2.0]])

    def _B(self, tri):
        """CST 의 변형률-변위 행렬과 면적. 면적이 0 이면 죽는다(조용한 오답 금지)."""
        (x1, y1), (x2, y2), (x3, y3) = (self.nodes[n] for n in tri)
        det = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)
        A = det / 2.0
        if abs(A) < 1e-12:
            raise ValueError("면적 0 삼각형 %s" % (tri,))
        b = [y2 - y3, y3 - y1, y1 - y2]
        c = [x3 - x2, x1 - x3, x2 - x1]
        B = np.zeros((3, 6))
        for i in range(3):
            B[0, 2 * i] = b[i]
            B[1, 2 * i + 1] = c[i]
            B[2, 2 * i] = c[i]
            B[2, 2 * i + 1] = b[i]
        return B / det, A

    def solve(self):
        n = len(self.nodes)
        ndof = 2 * n
        F = np.zeros(ndof)
        D = self._D()

        # ── 요소 강성을 **한 번만** 계산해 들고 있는다(전역 행렬은 만들지 않는다) ──
        # 밀집 전역 행렬은 DOF² 로 커진다: 구멍판 nr=nt=128 이면 DOF 33k → **8.8 GB**
        # 로 프로세스가 죽었다(실측, exit 137). 연속체 메시는 프레임과 규모가 다르다.
        # 그래서 **요소별(EBE) 켤레기울기법**을 쓴다 — 행렬-벡터곱을 요소 단위로 하므로
        # 메모리가 O(요소수) 다. 강성행렬이 대칭 양정치라 CG 가 정확히 맞는 도구다.
        kes, dofs = [], []
        for tri in self.tris:
            B, A = self._B(tri)
            kes.append(B.T @ D @ B * abs(A) * self.t)
            dofs.append(np.array([2 * tri[0], 2 * tri[0] + 1,
                                  2 * tri[1], 2 * tri[1] + 1,
                                  2 * tri[2], 2 * tri[2] + 1]))
        for nd, p in self._loads.items():
            F[2 * nd] += p[0]
            F[2 * nd + 1] += p[1]
        fixed = np.zeros(ndof, dtype=bool)
        for nd, s in self._fixed.items():
            for k in s:
                fixed[nd * 2 + k] = True
        if fixed.all():
            raise ValueError("자유도가 전부 구속됐다")

        def matvec(v):
            """K·v — 구속 자유도는 항등으로 둔다(축소계와 같은 해를 준다)."""
            out = np.zeros(ndof)
            vv = np.where(fixed, 0.0, v)
            for ke, d in zip(kes, dofs):
                out[d] += ke @ vv[d]
            out[fixed] = v[fixed]
            return out

        diag = np.zeros(ndof)
        for ke, d in zip(kes, dofs):
            diag[d] += np.diag(ke)
        diag[fixed] = 1.0
        if np.any(diag <= 0):
            raise ValueError("강성 대각에 0 이하가 있다 — 떠 있는 절점이 있다")

        b = np.where(fixed, 0.0, F)
        u = np.zeros(ndof)
        r = b - matvec(u)
        z = r / diag
        p_ = z.copy()
        rz = float(r @ z)
        b_norm = max(1e-30, float(np.linalg.norm(b)))
        it = 0
        for it in range(1, 20 * ndof + 1):
            Ap = matvec(p_)
            pAp = float(p_ @ Ap)
            if pAp <= 0:
                raise ValueError("강성행렬이 양정치가 아니다 — 구속이 부족하다")
            al = rz / pAp
            u += al * p_
            r -= al * Ap
            if float(np.linalg.norm(r)) / b_norm < 1e-12:
                break
            z = r / diag
            rz2 = float(r @ z)
            p_ = z + (rz2 / rz) * p_
            rz = rz2
        else:
            raise ValueError("CG 가 수렴하지 않았다 (%d 회)" % it)
        if not np.isfinite(u).all():
            raise ValueError("해가 유한하지 않다")

        # 평형 검사 — 자유 자유도의 잔여력. 이것이 해가 맞다는 유일한 증명이다.
        Ku = np.zeros(ndof)
        for ke, d in zip(kes, dofs):
            Ku[d] += ke @ u[d]
        R = Ku - F
        resid = float(np.abs(R[~fixed]).max())
        scale = max(1.0, float(np.abs(F).max()))
        if resid / scale > 1e-7:
            raise ValueError("평형이 안 맞는다 (잔여 %.3g / 하중 %.3g)" % (resid, scale))
        res = PlaneResult(self, u, R, D)
        res.cg_iters = it
        return res


class PlaneResult(object):
    def __init__(self, m, u, R, D):
        self.m, self.u, self.R, self.D = m, u, R, D

    def stress(self, eid):
        """요소 응력 `(σx, σy, τxy)`. CST 라 요소 안에서 **상수**다."""
        tri = self.m.tris[eid]
        B, _A = self.m._B(tri)
        d = np.array([self.u[2 * tri[0]], self.u[2 * tri[0] + 1],
                      self.u[2 * tri[1]], self.u[2 * tri[1] + 1],
                      self.u[2 * tri[2]], self.u[2 * tri[2] + 1]])
        return tuple(float(v) for v in (self.D @ (B @ d)))

    def von_mises(self, eid):
        sx, sy, txy = self.stress(eid)
        return math.sqrt(sx * sx - sx * sy + sy * sy + 3.0 * txy * txy)

    def centroid(self, eid):
        pts = [self.m.nodes[n] for n in self.m.tris[eid]]
        return (sum(p[0] for p in pts) / 3.0, sum(p[1] for p in pts) / 3.0)


def plate_with_hole(E, nu, t, a, R, sigma, nr=24, nt=24):
    """구멍 뚫린 판 — **1/4 대칭 환형 모델**. 원거리 단축인장 `sigma`.

    `R/a` 를 크게 잡으면 무한판에 접근하고, Kirsch 해가 구멍 가장자리
    (하중 직각 방향)에서 **σ_θθ = 3·σ** 를 준다. 이것이 이 계층의 검증 기준이다.

    1/4 만 모델하고 대칭 경계를 건다 — x=0 면은 u=0, y=0 면은 v=0.
    원거리 하중은 바깥 반경에 **절점력**으로 건다(x 방향 단축인장의 성분).
    """
    if not (0 < a < R) or nr < 4 or nt < 4:
        raise ValueError("0 < a < R 이어야 하고 nr·nt ≥ 4")
    m = Plane(E, nu, t)
    # 반경 방향은 기하급수 — 구멍 근처를 촘촘히. Kt 는 가장자리 값이라 여기가 정밀도다.
    rs = [a * (R / a) ** (i / float(nr)) for i in range(nr + 1)]
    ths = [math.pi / 2.0 * j / float(nt) for j in range(nt + 1)]
    idx = {}
    for i, r in enumerate(rs):
        for j, th in enumerate(ths):
            idx[(i, j)] = m.node(r * math.cos(th), r * math.sin(th))
    for i in range(nr):
        for j in range(nt):
            a0, b0 = idx[(i, j)], idx[(i + 1, j)]
            c0, d0 = idx[(i + 1, j + 1)], idx[(i, j + 1)]
            m.tri(a0, b0, c0)
            m.tri(a0, c0, d0)
    for i in range(nr + 1):
        m.fix(idx[(i, 0)], y=True)          # θ=0 (x축) → v=0
        m.fix(idx[(i, nt)], x=True)         # θ=90° (y축) → u=0
    # 바깥 경계 절점력: 단축인장 σ_x 의 법선 성분 t = σ·n_x·x̂, 호 길이로 배분
    for j in range(nt + 1):
        nd = idx[(nr, j)]
        th = ths[j]
        dth = (ths[min(j + 1, nt)] - ths[max(j - 1, 0)]) / 2.0
        arc = R * dth
        m.load(nd, fx=sigma * math.cos(th) * arc * t)
    return m, idx, rs, ths


def hoop_kt(res, a, sigma, theta_min_deg=80.0, ring_tol=1.30):
    """구멍 가장자리 **후프 응력의 최대 Kt**. `plate_with_hole` 결과에 쓴다.

    θ=90°(하중 직각) 근처에서 σ_θθ 가 최대이고 Kirsch 무한판 해가 **3σ** 를 준다.

    ⚠️ **후프 성분을 직접 뽑아야 한다.** θ=90° 에서 후프 방향은 **x축**이라
    `σ_yy` 를 읽으면 엉뚱한 값이 나온다(초판이 그렇게 해서 Kt 0.5 가 나왔다).

        σ_θθ = σx·sin²θ − 2τxy·sinθcosθ + σy·cos²θ

    반경 필터는 **고정 배수가 아니라 최내곽 링**으로 잡는다 — 성긴 메시에서는
    첫 반경 스텝이 1.06a 를 넘어 아무 요소도 안 걸린다(그러면 Kt 가 0 으로 나와
    '통과'처럼 보인다)."""
    m = res.m
    rads = []
    for eid in range(len(m.tris)):
        cx, cy = res.centroid(eid)
        rads.append(math.hypot(cx, cy))
    r_in = min(rads)
    best, n_used = 0.0, 0
    for eid, rad in enumerate(rads):
        if rad > r_in * ring_tol:
            continue
        cx, cy = res.centroid(eid)
        th = math.atan2(cy, cx)
        if math.degrees(th) < theta_min_deg:
            continue
        sx, sy, txy = res.stress(eid)
        st = (sx * math.sin(th) ** 2 - 2 * txy * math.sin(th) * math.cos(th)
              + sy * math.cos(th) ** 2)
        best = max(best, st)
        n_used += 1
    if n_used == 0:
        raise ValueError("구멍 가장자리에서 요소를 못 찾았다 — 메시가 너무 성기다")
    return {"kt": best / sigma, "sigma_hoop": best, "n_elements": n_used,
            "r_inner": r_in, "a": a}
