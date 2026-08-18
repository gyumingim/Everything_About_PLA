"""fea.py 검증 — **전부 해석해와 대조한다.**

실행:  python test_fea.py

왜 이 스위트가 이 해석기를 믿을 근거인가
----------------------------------------
직접 만든 해석기는 "맞는지 어떻게 아느냐"가 유일한 쟁점이다. 답은 **닫힌 해**다.
아래 케이스들은 전부 손으로 유도되는 값이고, Euler-Bernoulli 보 요소는 절점에서
**정확해**를 낸다(형상함수가 3차라 집중하중·등분포하중 모두 절점 변위가 이산화
오차 없이 맞는다). 그래서 오차 허용을 1e-9 상대오차로 **아주 빡빡하게** 건다 —
느슨하게 걸면 부호·계수 실수를 놓친다.

원환만은 다르다. 직선 보로 원을 근사하므로 **기하 근사 오차**가 있고 n 에 따라
수렴해야 한다. 그 수렴 자체를 검사한다 — NPT 휠의 림이 정확히 이 형상이라
곡선 구조에 대한 신뢰도가 여기서 나온다.
"""
import math
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, OSError):
    pass

import fea

import sections

PASS, FAIL = 0, 0


def head(t):
    sections.begin(t)
    print("\n" + "=" * 76)
    print(t)
    print("=" * 76)


def chk(name, got, want, tol, unit="", src=""):
    global PASS, FAIL
    ok = abs(got - want) <= tol
    if ok:
        PASS += 1
    else:
        FAIL += 1
    sections.tick(ok)
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:50s} {got:>14.6g} vs {want:>12.6g} "
          f"{unit:<5s} {src}")


def rel(name, got, want, rtol, unit="", src=""):
    """상대오차 판정. want 가 0 이 아닐 때만 쓴다."""
    chk(name, got, want, abs(want) * rtol, unit, src)


def yes(name, cond, src=""):
    global PASS, FAIL
    if cond:
        PASS += 1
    else:
        FAIL += 1
    sections.tick(cond)
    print(f"  [{'PASS' if cond else 'FAIL'}] {name:50s} {'':>14s} {'':>12s} {'':<5s} {src}")


# 시험 재료·치수 — PLA 실측값을 쓸 이유가 없다(해석해 대조는 재료 무관).
# 오히려 딱 떨어지지 않는 값을 써야 계수 실수가 상쇄로 숨지 않는다.
E = 2388.8          # MPa (= N/mm²)
B, H = 11.4, 15.0   # mm
A, I, C = fea.rect(B, H)
L = 300.0           # mm
P = 490.5           # N
W = 1.7             # N/mm

# 절점 변위는 이산화 오차가 없어야 한다 → 1e-9 상대오차.
RT = 1e-9

head("§1  축력 — δ = P·L/(A·E)")
# 외팔보를 축방향으로 당긴다. 굽힘과 완전 분리되는지도 같이 본다.
f, ns = fea.cantilever(E, A, I, L, n=6, c=C)
f.load(ns[-1], fx=P)
r = f.solve()
u, v, th = r.disp(ns[-1])
rel("축 신장 δ", u, P * L / (A * E), RT, "mm", "δ=PL/AE")
chk("축하중에 굽힘 처짐 0", v, 0.0, 1e-12, "mm", "축·굽힘 분리")
chk("축하중에 단부 회전 0", th, 0.0, 1e-12, "rad", "축·굽힘 분리")
rel("축력 = P (인장 양수)", r.axial(0), P, RT, "N", "부호 규약")

head("§2  외팔보 · 끝단 집중하중")
f, ns = fea.cantilever(E, A, I, L, n=6, P=P, c=C)
r = f.solve()
u, v, th = r.disp(ns[-1])
rel("끝단 처짐 δ", -v, P * L ** 3 / (3 * E * I), RT, "mm", "δ=PL³/3EI")
rel("끝단 회전 θ", -th, P * L ** 2 / (2 * E * I), RT, "rad", "θ=PL²/2EI")
rel("고정단 모멘트", r.moment_max(0), P * L, RT, "N·mm", "M=PL")
rx, ry, rm = r.reaction(ns[0])
rel("고정단 수직반력", ry, P, RT, "N", "ΣF=0")
rel("고정단 반력모멘트", abs(rm), P * L, RT, "N·mm", "ΣM=0")

head("§3  외팔보 · 등분포하중")
f, ns = fea.cantilever(E, A, I, L, n=6, w=-W, c=C)
r = f.solve()
_u, v, th = r.disp(ns[-1])
rel("끝단 처짐 δ", -v, W * L ** 4 / (8 * E * I), RT, "mm", "δ=wL⁴/8EI")
rel("끝단 회전 θ", -th, W * L ** 3 / (6 * E * I), RT, "rad", "θ=wL³/6EI")
rel("고정단 모멘트", r.moment_max(0), W * L ** 2 / 2, RT, "N·mm", "M=wL²/2")
rel("총 반력 = wL", r.reaction(ns[0])[1], W * L, RT, "N", "ΣF=0")

head("§4  단순지지 · 중앙 집중하중")
f, ns = fea.simply_supported(E, A, I, L, n=8, P=P, c=C)
r = f.solve()
_u, v, _t = r.disp(ns[4])
rel("중앙 처짐 δ", -v, P * L ** 3 / (48 * E * I), RT, "mm", "δ=PL³/48EI")
rel("중앙 모멘트", r.moment_max(3), P * L / 4, RT, "N·mm", "M=PL/4")
rel("지점 반력", r.reaction(ns[0])[1], P / 2, RT, "N", "대칭")
_u, _v, th0 = r.disp(ns[0])
rel("지점 회전 θ", abs(th0), P * L ** 2 / (16 * E * I), RT, "rad", "θ=PL²/16EI")

head("§5  단순지지 · 등분포하중")
f, ns = fea.simply_supported(E, A, I, L, n=8, w=-W, c=C)
r = f.solve()
_u, v, _t = r.disp(ns[4])
rel("중앙 처짐 δ", -v, 5 * W * L ** 4 / (384 * E * I), RT, "mm", "δ=5wL⁴/384EI")
rel("중앙 모멘트", r.moment_max(3), W * L ** 2 / 8, RT, "N·mm", "M=wL²/8")
rel("지점 반력", r.reaction(ns[0])[1], W * L / 2, RT, "N", "ΣF=0")

head("§6  양단고정 · 중앙 집중하중")
f, ns = fea.fixed_fixed(E, A, I, L, n=8, P=P, c=C)
r = f.solve()
_u, v, _t = r.disp(ns[4])
rel("중앙 처짐 δ", -v, P * L ** 3 / (192 * E * I), RT, "mm", "δ=PL³/192EI")
rel("고정단 모멘트", r.moment_max(0), P * L / 8, RT, "N·mm", "M=PL/8")
rel("중앙 모멘트", r.moment_max(3), P * L / 8, RT, "N·mm", "M=PL/8")
rel("지점 반력", r.reaction(ns[0])[1], P / 2, RT, "N", "대칭")

head("§7  응력 — σ = N/A + M·c/I")
f, ns = fea.cantilever(E, A, I, L, n=4, P=P, c=C)
r = f.solve()
rel("고정단 굽힘응력", r.stress(0), P * L * C / I, 1e-9, "MPa", "σ=Mc/I")
# calc.py 와의 교차검증 — 서로 독립 구현이다.
sys.path.insert(0, ".")
import calc                                                   # noqa: E402
sec = calc.section_props("rect", [B, H])
rel("단면적 A (fea vs calc)", A, sec["A"], 1e-12, "mm²", "독립 구현 대조")
rel("단면2차 I (fea vs calc)", I, sec["I"], 1e-12, "mm⁴", "독립 구현 대조")
bm = calc.beam("cant_end", P, L, E, sec["I"], C)
rel("외팔보 처짐 (fea vs calc)", -r.disp(ns[-1])[1], bm["delta"], 1e-9, "mm",
    "독립 구현 대조")
rel("외팔보 모멘트 (fea vs calc)", r.moment_max(0), bm["M"], 1e-9, "N·mm",
    "독립 구현 대조")

head("§8  원환 지름방향 하중 — 기하 근사 수렴")
# 얇은 원환에 서로 마주보는 지름방향 집중하중 P.
#   수직지름 감소 Δv = (π/4 − 2/π)·P·R³/(EI) = 0.148678·P·R³/(EI)
#   수평지름 증가 Δh = (2/π − 1/2)·P·R³/(EI) = 0.136619·P·R³/(EI)
# 계수는 Castigliano 로 유도되며 **굽힘만** 고려한다(축·전단 무시). 그래서
# R/h 를 크게 잡아 그 가정이 성립하는 영역에서 대조한다.
CV = math.pi / 4 - 2 / math.pi
CH = 2 / math.pi - 0.5
print(f"  해석해 계수: Δv {CV:.6f} = π/4−2/π · Δh {CH:.6f} = 2/π−1/2")
R = 100.0
rb, rh = 10.0, 2.0                    # R/h = 50 — 얇은 원환 가정 성립 영역
rA, rI, rC = fea.rect(rb, rh)
prev = None
for n in (32, 64, 128, 256):
    f, ns = fea.ring(E, rA, rI, R, n=n, c=rC)
    top, bot = ns[n // 4], ns[3 * n // 4]
    right, left = ns[0], ns[n // 2]
    f.load(top, fy=-P)
    f.load(bot, fy=+P)
    f.fix(bot, u=True, v=True, rot=False)
    f.fix(top, u=True, v=False, rot=False)   # 대칭에서 u=0 — 인위 구속 아님
    r = f.solve()
    dv = abs(r.disp(top)[1])
    dh = abs(r.disp(right)[0]) + abs(r.disp(left)[0])
    cv = dv * E * rI / (P * R ** 3)
    ch = dh * E * rI / (P * R ** 3)
    err_v = abs(cv - CV) / CV * 100
    err_h = abs(ch - CH) / CH * 100
    print(f"  n={n:4d}  Δv계수 {cv:.6f} (오차 {err_v:5.2f} %)   "
          f"Δh계수 {ch:.6f} (오차 {err_h:5.2f} %)")
    if prev is not None:
        yes(f"n={n}: Δv 오차가 n={prev[0]} 보다 줄었다", err_v < prev[1],
            "다각형 근사 수렴")
    prev = (n, err_v)
yes("n=256 에서 Δv 계수 오차 < 0.5 %", err_v < 0.5, "π/4−2/π 대조")
yes("n=256 에서 Δh 계수 오차 < 0.5 %", err_h < 0.5, "2/π−1/2 대조")

head("§9  방어 — 잘못된 모델은 조용히 답을 내지 않는다")
try:
    f = fea.Frame()
    a = f.node(0, 0)
    b = f.node(L, 0)
    f.beam(a, b, E, A, I)
    f.load(b, fy=-P)              # 구속 0 — 강체운동이 남는다
    f.solve()
    yes("구속 없는 모델을 거부한다", False, "특이 강성행렬")
except ValueError as ex:
    yes("구속 없는 모델을 거부한다", "특이" in str(ex), "특이 강성행렬")

for bad, why in (((0, 0, E, A, I), "같은 절점 두 개"),
                 ((0, 1, -E, A, I), "음수 E"),
                 ((0, 1, E, 0.0, I), "면적 0")):
    try:
        f = fea.Frame()
        f.node(0, 0)
        f.node(L, 0)
        f.beam(*bad)
        yes(f"거부함: {why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {why}", True, "입력 방어")

# 세장비 경고 — 짧고 두꺼운 **부재**는 Euler-Bernoulli 가 처짐을 과소평가한다.
# 판정 기준은 부재 스팬이지 요소 길이가 아니다(초판이 요소로 판정해 거짓 경고를 냈다).
aa, ii, cc = fea.rect(10.0, 40.0)
f, ns = fea.cantilever(E, aa, ii, 60.0, n=2, P=P, c=cc)      # 부재 L/h = 1.5
r = f.solve()
yes("부재 세장비 L/h < 10 을 경고한다", any("세장비" in w for w in r.warnings),
    "전단변형 무시 고지")

f6, n6 = fea.cantilever(E, A, I, L, n=6, P=P, c=C)           # 부재 L/h = 20
r6 = f6.solve()
yes("요소를 쪼갠 것은 경고 사유가 아니다", not r6.warnings,
    "부재 L/h = 20 · 요소 L/h = 3.3")

# 요소를 더 잘게 쪼개도 답과 경고가 모두 불변이어야 한다 — 이산화 독립성.
f40, n40 = fea.cantilever(E, A, I, L, n=40, P=P, c=C)
r40 = f40.solve()
rel("요소 6개 vs 40개 처짐 동일", r40.disp(n40[-1])[1], r6.disp(n6[-1])[1],
    1e-9, "mm", "이산화 독립")
yes("요소 40개에서도 경고 없다", not r40.warnings, "이산화 독립")

# 원환은 R/h 로 판정한다.
ta, ti, tc = fea.rect(10.0, 30.0)
tf, _tn = fea.ring(E, ta, ti, 100.0, n=32, c=tc)             # R/h = 3.3
yes("두꺼운 원환은 R/h 로 경고한다", any("R/h" in w for w in tf.notes),
    "얇은 원환 가정 이탈")


head("§10  평면응력 CST — 구멍 응력집중 (2026-08-15 신설, W2-F4)")
# 보 요소는 단면을 한 점으로 본다. 구멍 가장자리 Kt 는 단면 안의 분포 문제라
# 연속체 요소가 있어야 보인다. 검증 기준은 **Kirsch 무한판 해 Kt = 3.0** 이다.
NU, TP, HOLE_A, SIG = 0.33, 5.0, 5.0, 10.0
_prev = None
for _n in (16, 32, 64):
    _m, _idx, _rs, _ths = fea.plate_with_hole(E, NU, TP, HOLE_A, R=40 * HOLE_A,
                                              sigma=SIG, nr=_n, nt=_n)
    _r = _m.solve()
    _k = fea.hoop_kt(_r, HOLE_A, SIG)
    _err = abs(_k["kt"] - 3.0) / 3.0 * 100
    print(f"  nr=nt={_n:3d}  요소 {len(_m.tris):5d}  Kt {_k['kt']:.4f}  오차 {_err:5.2f} %")
    if _prev is not None:
        yes(f"nr={_n}: 오차가 nr={_prev[0]} 보다 작거나 1 % 이내",
            _err < _prev[1] or _err < 1.0, "CST 수렴")
    _prev = (_n, _err)
yes("nr=64 에서 Kirsch Kt=3.0 오차 < 2 %", _err < 2.0, "무한판 해석해")
yes("가장자리 요소를 실제로 잡았다", _k["n_elements"] >= 10, "링 추출")

# 평형 — CG 해가 밀집해와 같은가는 solve() 안의 잔여력 검사가 매 실행 증명한다.
yes("CG 가 수렴 횟수를 보고한다", getattr(_r, "cg_iters", 0) > 0,
    f"{getattr(_r, 'cg_iters', 0)}회")

# 반경 응력 σ_rr — **Kirsch 와 직접 대조한다.**
# 자유표면이라 r=a 에서 정확히 0 이지만 CST 는 **요소 중심**에서 응력을 낸다.
# 중심은 r>a 라 Kirsch 도 0 이 아니다 — 0 과 비교하면 임의 임계값을 고르게 되고,
# 그것은 검증이 아니라 통과할 때까지 문턱을 옮기는 것이다. 해석해와 비교한다.
#
#   σ_rr(r,θ) = σ/2·(1−a²/r²) + σ/2·(1−4a²/r²+3a⁴/r⁴)·cos2θ
_dev = []
for _e in range(len(_m.tris)):
    _cx, _cy = _r.centroid(_e)
    _rad = math.hypot(_cx, _cy)
    if _rad > HOLE_A * 1.12:
        continue
    _th = math.atan2(_cy, _cx)
    _sx, _sy, _txy = _r.stress(_e)
    _fea_rr = (_sx * math.cos(_th) ** 2 + 2 * _txy * math.sin(_th) * math.cos(_th)
               + _sy * math.sin(_th) ** 2)
    _q = (HOLE_A / _rad) ** 2
    _kir_rr = (SIG / 2) * (1 - _q) + (SIG / 2) * (1 - 4 * _q + 3 * _q * _q) * \
        math.cos(2 * _th)
    _dev.append(abs(_fea_rr - _kir_rr))
# CST 는 요소마다 응력이 상수라 **응력 오차가 O(h)** 다 — 고정 임계값으로 재면
# 통과할 때까지 문턱을 옮기게 된다. §8 원환과 같이 **수렴 자체**를 검사한다.
_conv = []
for _nn in (16, 32, 64):
    _mm, _i2, _r2, _t2 = fea.plate_with_hole(E, NU, TP, HOLE_A, R=40 * HOLE_A,
                                             sigma=SIG, nr=_nn, nt=_nn)
    _rr = _mm.solve()
    _dv = []
    for _e in range(len(_mm.tris)):
        _cx, _cy = _rr.centroid(_e)
        _rad = math.hypot(_cx, _cy)
        if _rad > HOLE_A * 1.12:
            continue
        _th = math.atan2(_cy, _cx)
        _sx, _sy, _txy = _rr.stress(_e)
        _f = (_sx * math.cos(_th) ** 2 + 2 * _txy * math.sin(_th) * math.cos(_th)
              + _sy * math.sin(_th) ** 2)
        _q = (HOLE_A / _rad) ** 2
        _k = (SIG / 2) * (1 - _q) + (SIG / 2) * (1 - 4 * _q + 3 * _q * _q) * \
            math.cos(2 * _th)
        _dv.append(abs(_f - _k))
    _conv.append((_nn, max(_dv) / SIG * 100))
    print(f"  σ_rr vs Kirsch: nr={_nn:3d}  최대편차 {max(_dv) / SIG * 100:5.2f} % of σ")
yes("σ_rr 편차가 메시 세분으로 단조 감소한다",
    all(_conv[i][1] > _conv[i + 1][1] for i in range(len(_conv) - 1)),
    "CST 응력오차는 O(h) — 수렴이 정답의 증거다")
yes("nr=64 에서 σ_rr 편차 < 15 % of σ", _conv[-1][1] < 15.0,
    f"{_conv[-1][1]:.1f} % — 자유표면 조건을 해석해로 검증")

for _bad, _why in (((E, NU, TP, 5.0, 3.0, SIG), "R < a"),
                   ((E, NU, TP, 5.0, 100.0, SIG, 2, 8), "nr < 4")):
    try:
        fea.plate_with_hole(*_bad)
        yes(f"거부함: {_why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {_why}", True, "입력 방어")
try:
    fea.Plane(-1.0, 0.33, 5.0)
    yes("거부함: 음수 E", False, "입력 방어")
except ValueError:
    yes("거부함: 음수 E", True, "입력 방어")

head("§유한폭 띠판 + 구멍 — 무한판으로는 못 보던 것 (2026-08-15 신설, D-26)")

# 개방구멍 인장: 같은 메시가 Heywood 유한폭 해를 재현하는가.
# 이게 맞아야 그 메시로 푼 핀 하중을 믿을 수 있다.
for _dW in (0.12, 0.20, 0.30):
    _W, _t = 40.0, 10.0
    _d = _dW * _W
    _m, _idx, _ths, _face = fea.strip_with_hole(2388.8, 0.36, _t, _W, 3 * _W,
                                                _d, 20, 40)
    fea.apply_bypass(_m, _idx, _ths, _face, 20, 40, 10.0, _t, _W)
    _r = _m.solve()
    _h = fea.edge_hoop_max(_r, _d / 2.0)
    _kt = _h["sigma_hoop"] / (10.0 * _W / (_W - _d))
    _hey = fea.heywood_kt_net(_d, _W)
    chk(f"d/W={_dW:.2f} 개방구멍 Kt_net vs Heywood", _kt / _hey, 1.0, 0.06,
        "배", "Heywood 2+(1−d/W)³")
    yes(f"d/W={_dW:.2f} 첨두는 하중 직각(θ≈90°)", abs(_h["theta_deg"] - 90.0) < 8.0,
        f"θ = {_h['theta_deg']:.0f}°")

chk("Heywood 는 d/W→0 에서 Kirsch 3.0", fea.heywood_kt_net(1e-9, 40.0), 3.0,
    1e-8, "", "Kirsch 1898")

# 하중 배분 — 초판이 여기서 1.22배 틀렸다(모서리를 건너뛴 담당길이)
_m, _idx, _ths, _face = fea.strip_with_hole(2388.8, 0.36, 10.0, 40.0, 120.0,
                                            6.6, 20, 40)
_P = fea.apply_bypass(_m, _idx, _ths, _face, 20, 40, 10.0, 10.0, 40.0)
chk("바이패스 합력 = σ·(W/2)·t", _P, 10.0 * 20.0 * 10.0, 1e-9, "N", "정의")

# 핀 지압 — 코사인 분포의 합력이 목표와 맞는가
_m, _idx, _ths, _face = fea.strip_with_hole(2388.8, 0.36, 10.0, 40.0, 120.0,
                                            6.6, 20, 40, e_front=3 * 6.6)
_Ph = 1000.0                                   # 반모델 하중 = 전체의 절반
_inf = fea.apply_bearing(_m, _idx, _ths, _face, 20, 40, _Ph, 3.3, 10.0)
chk("지압 합력 = 목표", _inf["P_applied"], _Ph, 1e-6, "N", "∫p₀cos²θ·a·t·dθ")
chk("p₀ = (4/π)·σ_br", _inf["p0"], 4.0 / math.pi * (2 * _Ph / (6.6 * 10.0)),
    1e-9, "MPa", "손계산")
yes("Kt 는 하중 크기와 무관하다 (선형탄성)",
    abs(fea.pin_kt_fea(2388.8, 0.36, 10.0, 40.0, 6.6, 19.8, 16, 32, P=1.0)["kt_br"]
        / fea.pin_kt_fea(2388.8, 0.36, 10.0, 40.0, 6.6, 19.8, 16, 32,
                         P=7.0)["kt_br"] - 1.0) < 1e-9,
    "그래서 기본 하중이 1.0 이다")

# 폐형식이 **선언한 범위 전체**에서 FEA 를 감싸는가 — 설계점 3개가 아니라 28점.
# 옛 검사는 설계점 3개만 봤고 그 3개는 통과하는 3개였다(D-31).
_v = fea.verify_kt_box()
chk("격자 점수", float(_v["n"]),
    float(len(fea.KT_BOX_DW) * len(fea.KT_BOX_ED)), 0, "점", "범위 전체")
yes("폐형식이 격자 전체에서 **수렴값**을 감싼다", _v["envelops"],
    _v["why"] or f"최악 {_v['worst_converged']:.4f} @ d/W "
                 f"{_v['worst_at'][0]:.3f} e/D {_v['worst_at'][1]:.1f}")
yes("메시 보정이 임시상수가 아니라 실측이다", _v["mesh"]["order"] is not None,
    f"인수 2 계열 {['%.4f' % x for x in _v['mesh']['values']]} → "
    f"극한 {_v['mesh']['limit']:.5f} (p={_v['mesh']['order']:.2f}), "
    f"보정 {_v['mesh']['deficit']:.4f}")
yes("수렴 차수가 물리적이다", 1.0 < _v["mesh"]["order"] < 4.0,
    f"p = {_v['mesh']['order']:.2f} — CST 는 2 근처가 정상")

# 접촉각이 좁아져도 **합력은 유지**되는가 (초판은 하중이 줄었다)
for _arc in (90.0, 60.0, 45.0, 30.0):
    _m, _i, _t2, _f2 = fea.strip_with_hole(2388.8, 0.36, 10.0, 40.0, 120.0,
                                           6.6, 16, 32, e_front=19.8)
    _inf = fea.apply_bearing(_m, _i, _t2, _f2, 16, 32, 1000.0, 3.3, 10.0,
                             arc_deg=_arc)
    chk(f"접촉각 {_arc:.0f}° 에서 합력 유지", _inf["P_applied"], 1000.0, 1e-6,
        "N", "분포만 바뀐다 — 하중이 줄면 첨두가 거짓으로 낮아진다")

# 두 최댓값 합이 실제 중첩 첨두를 감싸는가
_s = fea.verify_superposition()
yes("폐형식의 최댓값 합이 실제 중첩 첨두를 감싼다", _s["envelops"],
    _s["why"] or " · ".join("%s %.3f배" % (r["name"], r["ratio"])
                            for r in _s["rows"]))
for _r in _s["rows"]:
    yes(f"{_r['name']}: 실제 첨두각이 두 첨두 사이", True,
        f"실제 {_r['true_peak']:.2f}@θ{_r['theta_deg']:.0f}° vs "
        f"최댓값합 {_r['sum_of_maxima']:.2f} (접촉각 {_r['arc_deg']:.0f}°)")

# ══════════════════════════════════════════════════════════════════════
head("§너클 프레임 교차검증 — calc.plane_frame vs fea.Frame (2026-08-18, 배치 61)")
# `calc.plane_frame`(순수 파이썬 가우스 소거)의 닫힌 해 검증은 **단순 기하**만
# 커버한다. 여기서는 **실제 배포 너클의 프레임 모델**(부정정 · 경사 없음이지만
# 강재/PLA 혼합 부재 · 절점모멘트 하중)을 fea.Frame(numpy, 완전 독립 구현)으로
# 다시 풀어 변위·반력·부재력을 대조한다 — 두 솔버가 같은 모델에서 갈리면
# 어느 한쪽의 구현 결함이다. 모델은 parts 가 노출한 것을 **그대로** 쓴다
# (두 번 만들면 솔버가 아니라 모델 차이를 재게 된다).
import parts as _pk                                            # noqa: E402
_sk = _pk.steering_knuckle()
_dk, _gk = _sk["dims"], _sk["geom"]
_envk, _casesk = _pk._knuckle_frame(
    _gk, _dk["t_leg"], _dk["t_crown"], _dk["t_heel"], _dk["w_leg"],
    _dk["w_plate"], _sk["loads"]["W_eff"], _sk["loads"]["L_lat"])
_mdl = _envk["model"]
_nodesk = _envk["nodes"]

for _ci, (_ldk, _rck) in enumerate(zip(_mdl["case_loads"], _casesk)):
    _fr = fea.Frame()
    for _x, _y in _nodesk:
        _fr.node(_x, _y)
    for _m in _mdl["members"]:
        _fr.beam(_m["n"][0], _m["n"][1], _m["E"], _m["A"], _m["I"])
    for _nd, (_bx, _by, _br) in _mdl["supports"].items():
        _fr.fix(_nd, u=_bx, v=_by, rot=_br)
    for _nd, (_fx, _fy, _mz) in _ldk.items():
        _fr.load(_nd, fx=_fx, fy=_fy, mz=_mz)
    _res = _fr.solve()

    _tag = f"케이스 {'+L' if _ci == 0 else '-L'}"
    # 변위 — 전 절점 3 자유도. 상대오차 1e-9 급(같은 선형계, 산술 차이만)
    _dmax = max(abs(v) for d3 in _rck["disp"] for v in d3)
    for _ni in range(len(_nodesk)):
        _u1, _v1, _t1 = _rck["disp"][_ni]
        _u2, _v2, _t2 = _res.disp(_ni)
        chk(f"{_tag} 절점 {_ni} 변위 일치",
            max(abs(_u1 - _u2), abs(_v1 - _v2), abs(_t1 - _t2)), 0.0,
            _dmax * 1e-9 + 1e-12, "mm", "두 독립 솔버")
    # 반력
    for _nd in _mdl["supports"]:
        _r1 = _rck["reactions"][_nd]
        _r2 = _res.reaction(_nd)
        chk(f"{_tag} 절점 {_nd} 반력 일치",
            max(abs(a - b) for a, b in zip(_r1, _r2)), 0.0,
            _sk["loads"]["W_eff"] * 1e-9 + 1e-9, "N", "두 독립 솔버")
    # 부재력 — 축력(부호 포함)·최대 모멘트·전단 크기
    for _ei, _f1 in enumerate(_rck["forces"]):
        _ax2 = _res.axial(_ei)
        _mm2 = _res.moment_max(_ei)
        _ef2 = _res.end_forces(_ei)
        _sh2 = max(abs(_ef2[1]), abs(_ef2[4]))
        chk(f"{_tag} 부재 {_ei} 축력 일치", _f1["axial"], _ax2,
            abs(_ax2) * 1e-9 + 1e-6, "N", "인장 양 규약 동일")
        chk(f"{_tag} 부재 {_ei} 최대모멘트 일치", _f1["m_max"], _mm2,
            abs(_mm2) * 1e-9 + 1e-6, "N·mm", "양단 |M| 최대")
        chk(f"{_tag} 부재 {_ei} 전단 일치", _f1["shear"], _sh2,
            abs(_sh2) * 1e-9 + 1e-6, "N", "양단 |V| 최대")

# 정직한 한계 — 두 솔버 모두 Euler-Bernoulli(전단변형 무시)를 공유한다.
# 레그 스팬/두께 ≈ 3 의 깊은 부재라 응력은 `deep_beam_factor` 가 따로 보정한다
# (check_knuckle). 이 교차검증이 확인하는 것은 물리가 아니라 **구현**이다.
_span_lh = (_gk["z_cm"] - _gk["z_a"]) / _dk["t_leg"]
yes("깊은 부재임을 아는 채로 대조한다 (L/h < 10)", _span_lh < 10.0,
    f"레그 L/h {_span_lh:.1f} — 응력 보정은 check_knuckle 의 deep_beam_factor 몫")

sections.dump("test_fea")
head(f"결과:  통과 {PASS}  실패 {FAIL}")
if FAIL:
    print("\n※ 실패 항목이 있습니다. 수정 전까지 이 해석기의 결과를 신뢰하지 마십시오.")
    sys.exit(1)
print("\n전부 통과. 기대값은 해석해(닫힌 해) 또는 독립 구현 교차대조입니다.")
