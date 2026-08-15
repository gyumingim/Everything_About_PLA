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

sections.dump("test_fea")
head(f"결과:  통과 {PASS}  실패 {FAIL}")
if FAIL:
    print("\n※ 실패 항목이 있습니다. 수정 전까지 이 해석기의 결과를 신뢰하지 마십시오.")
    sys.exit(1)
print("\n전부 통과. 모든 기대값은 해석해(닫힌 해)와 대조한 것입니다.")
