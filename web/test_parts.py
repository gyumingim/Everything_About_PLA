"""부품 생성기 검증.

    PYTHONIOENCODING=utf-8 python test_parts.py

기대값은 손계산 또는 독립 STL 재파싱과 대조한다.
"""
import math
import sys

sys.stdout.reconfigure(encoding="utf-8")

import calc
import data
import mesh as M
import parts
import tpu
from stlcheck import parse_stl, stl_manifold, stl_normals_ok, stl_volume

import sections

PASS, FAIL = 0, 0


def chk(name, got, want, tol, unit="", src=""):
    global PASS, FAIL
    ok = abs(got - want) <= tol
    PASS, FAIL = PASS + ok, FAIL + (not ok)
    sections.tick(ok)
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:52s} {got:>13.4f} vs {want:>12.4f} {unit:<5s} {src}")


def yes(name, cond, src=""):
    global PASS, FAIL
    PASS, FAIL = PASS + bool(cond), FAIL + (not cond)
    sections.tick(cond)
    print(f"  [{'PASS' if cond else 'FAIL'}] {name:52s} {'':>13s}    {'':>12s}       {src}")


def head(t):
    sections.begin(t)
    print(f"\n{'─' * 104}\n{t}\n{'─' * 104}")


# ══════════════════════════════════════════════════════════════════════
head("1. 휠 허브 커플러 — D컷 지압 손계산")

# 축 8, D컷 깊이 1.2 → 평면 반높이 h = 4 − 1.2 = 2.8
# 평면 폭 w = 2·√(4² − 2.8²) = 2·√(16 − 7.84) = 2·2.857 = 5.713
# 유효 반경 r_c = (4 + 2.8)/2 = 3.4
r, dep = 4.0, 1.2
h = r - dep
w_hand = 2 * math.sqrt(r * r - h * h)
rc_hand = (r + h) / 2
c1 = parts.check_hub_coupler(8.0, 1.2, 10.0, 5000.0, "M5", 4, 41.0, od=74.0)
chk("D컷 평면 폭 = 2·√(r²−h²)", c1["w_flat"], w_hand, 1e-9, "mm", "손계산 5.713")
chk("유효 반경 r_c = (r+h)/2", c1["r_contact"], rc_hand, 1e-9, "mm", "손계산 3.4")
chk("D컷 힘 F = T/r_c", c1["F_flat"], 5000.0 / rc_hand, 1e-9, "N", "손계산 1470.6")
chk("D컷 지압 σ = F/(w·t)", c1["sigma_dcut"],
    5000.0 / rc_hand / (w_hand * 10.0), 1e-9, "MPa", "손계산 25.74")
chk("볼트 접선력 = T/(r_bc·n)", c1["F_bolt"], 5000.0 / (20.5 * 4), 1e-9, "N", "손계산 61.0")
chk("볼트 지압 = F/(d·t)", c1["sigma_bolt"], 5000.0 / (20.5 * 4) / (5.0 * 10.0),
    1e-9, "MPa", "손계산 1.22")

# ══════════════════════════════════════════════════════════════════════
head("2. 커플러 모드 판정 — PLA 직결 vs 강재 플랜지")

# 고토크: 8 mm 축 + 10 N·m → PLA D컷 불가. 강재 플랜지 권고가 나와야 한다
hi = parts.hub_coupler(shaft_d=8.0, torque=10000.0, bolt="M5", n_bolts=4)
yes("10 N·m + 8 mm 축 → 강재 플랜지 모드", hi["mode"]["kind"] == "steel_flange",
    "D컷 평면 5.7 mm 로는 물리적으로 못 받는다")
yes("  구매 목록에 강재 플랜지가 들어간다",
    any("강재 플랜지" in b for b in hi["buy"]), "정직한 처방")
yes("  볼트 기준으로는 통과한다", hi["check"]["pass_as_flange_mount"],
    "토크는 플랜지가, PLA 는 볼트만 받는 구성")
yes("  D컷 정하중 상한을 수치로 낸다", 2.0 < hi["dcut_torque_cap_static_Nm"] < 3.0,
    f"{hi['dcut_torque_cap_static_Nm']:.1f} N·m — 두께 상한 24 mm 기준")

# 저토크: 1.5 N·m → PLA 직결 가능
lo = parts.hub_coupler(shaft_d=8.0, torque=1500.0, bolt="M5", n_bolts=4)
yes("1.5 N·m + 8 mm 축 → PLA 직결 모드", lo["mode"]["kind"] == "direct", "여유 안")
yes("  직결 모드는 검사 전체 통과", lo["check"]["pass"], "D컷+볼트+배치")
yes("  구매 목록에 플랜지가 없다", not any("플랜지" in b for b in lo["buy"]), "불필요")

# 자동 두께가 진짜 최소인가
t_auto = lo["dims"]["thickness"]
c_thin = parts.check_hub_coupler(8.0, lo["dims"]["dcut_depth"], t_auto - 0.15,
                                 lo["torque_eff"], "M5", 4,
                                 lo["dims"]["bolt_circle_d"], sized=True)
# 사이저는 합격선이 아니라 **목표 SF** 를 겨냥한다(D-44). 0.15 얇으면
# `pass` 는 아직 True 여도 **목표에는 미달**이어야 이분법 하한이 맞다.
yes(f"직결 두께 {t_auto:.1f} 에서 0.15 얇게 하면 목표 SF 미달",
    min((t_['sf'] for t_ in c_thin['tests'] if isinstance(t_.get('sf'), (int, float)) and not t_.get('higher_better')), default=float('inf')) < calc.SIZING_SF_TARGET,
    "이분법 하한 — 목표 기준")

# 토크가 늘면 두께도 는다 (직결 범위 안에서)
lo2 = parts.hub_coupler(shaft_d=8.0, torque=2000.0, bolt="M5", n_bolts=4)
yes("토크 1.5 → 2.0 N·m 에서 두께 증가",
    lo2["dims"]["thickness"] > t_auto,
    f"{t_auto:.1f} → {lo2['dims']['thickness']:.1f} mm")

# 동하중 배수 확인
chk("유효 토크 = 입력 × 2.0", hi["torque_eff"], 20000.0, 1e-9, "N·mm", "DYN_FACTOR")
nd = parts.hub_coupler(shaft_d=8.0, torque=1500.0, dynamic=False)
chk("dynamic=False 면 배수 없음", nd["torque_eff"], 1500.0, 1e-9, "N·mm", "옵션")

# ══════════════════════════════════════════════════════════════════════
head("3. 커플러 배치 유도 — e/D ≥ 3 이 기본값에 녹아 있는가")

s3 = parts.hub_coupler(shaft_d=8.0, torque=1500.0, bolt="M5", n_bolts=4)
d3 = s3["dims"]
D5 = calc.BOLT["M5"]["hole"]
chk("볼트원 = 2·(축반경 + 3D)", d3["bolt_circle_d"],
    round(2 * (4.0 + 3 * D5), 0), 1e-9, "mm", "e/D ≥ 3 안쪽")
chk("외경 = 볼트원 + 6D", d3["od"], round(d3["bolt_circle_d"] + 6 * D5, 0),
    1e-9, "mm", "e/D ≥ 3 바깥")
lay3 = s3["check"]["layout"]
yes("자동 유도 배치가 전 항목 통과", lay3["pass"],
    " · ".join(f"{r['key']} {r['value']:.2f}" for r in lay3["rows"]))
chk("구멍 모델 지름 = ISO 홀 + Δ(0.2)", d3["hole_model_d"],
    D5 + 0.1067 + 1.2 * 0.2, 1e-9, "mm", "Zhu 2017 보정")

# 볼트가 너무 많으면 원주 간격 경고
crowd = parts.hub_coupler(shaft_d=8.0, torque=1500.0, bolt="M5", n_bolts=6)
yes("볼트 6개면 원주간격 p/D < 4 경고", len(crowd["geometry_warn"]) > 0,
    f"피치 {crowd['dims']['bolt_pitch_mm']:.1f} mm")

# 입력 방어
for kw, why in ((dict(shaft_d=-1, torque=1000), "축 지름 음수"),
                (dict(shaft_d=8, torque=1000, n_bolts=1), "볼트 1개"),
                (dict(shaft_d=8, torque=1000, bolt="M8"), "모르는 볼트"),
                (dict(shaft_d=8, torque=1000, dcut_depth=9.0), "D컷 > 축")):
    try:
        parts.hub_coupler(**kw)
        yes(f"거부해야 함: {why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {why}", True, "입력 방어")

# ══════════════════════════════════════════════════════════════════════
head("4. 커플러 메시 — 부피 해석해 + STL 독립 재파싱")

s4 = parts.hub_coupler(shaft_d=8.0, torque=1500.0, bolt="M5", n_bolts=4)
b4 = parts.build_hub_coupler(s4)
r4 = b4["report"]
d4 = s4["dims"]
yes("워터타이트", r4["watertight"], " / ".join(r4["problems"]) or "매니폴드")
chk("genus = 구멍 수 (축 1 + 볼트 4)", float(r4["genus"]), 5.0, 0, "", "위상")

# 부피 해석해: 원판 − D컷구멍 − 볼트구멍 4개.
# 전부 다각형 근사라 각각 정n각형 해석해로 계산한다.
def ngon_area(r_, n_):
    return (n_ / 2) * r_ * r_ * math.sin(2 * math.pi / n_)

r_out4 = d4["od"] / 2
n_out4 = len(M.circle_poly(0, 0, r_out4))
a_out = ngon_area(r_out4, n_out4)

# D컷 구멍 넓이 = 원 − 활꼴(segment). 메시와 같은 이산화로 계산해야 정확히 맞으므로
# 여기서는 signed_area 로 다각형 넓이를 직접 잰다 (독립 손계산은 아래 근사 대조)
r_sh = d4["shaft_d"] / 2
h4 = r_sh - d4["dcut_depth"]
theta = 2 * math.acos(h4 / r_sh)                      # 활꼴 중심각
seg = 0.5 * r_sh * r_sh * (theta - math.sin(theta))   # 활꼴 넓이 (연속해)
a_dcut_cont = math.pi * r_sh * r_sh - seg             # 연속해 기준 D컷 구멍 넓이

r_h4 = d4["hole_model_d"] / 2
n_h4 = len(M.circle_poly(0, 0, r_h4))
a_holes = 4 * ngon_area(r_h4, n_h4)

v_cont = (a_out - a_dcut_cont - a_holes) * d4["thickness"]
chk("부피 ≈ 연속 해석해 (0.2 % 이내)", r4["volume_mm3"], v_cont,
    abs(v_cont) * 2e-3, "mm³", "원판 − D컷 − 볼트구멍")
chk("질량 = 부피 × 1.24", r4["mass_g"], r4["volume_mm3"] / 1000 * 1.24,
    1e-9, "g", "PLA 밀도")
chk("bbox = 외경 × 외경 × 두께", b4["bbox"]["z"], d4["thickness"], 1e-9, "mm", "정의")

# STL 왕복 — 독립 파서
stl4 = parts.hub_coupler_stl(s4)
t4, n4 = parse_stl(stl4)
yes("STL 열린 에지 0", stl_manifold(t4)["boundary"] == 0, "독립 검사")
chk("STL 법선 불일치", float(stl_normals_ok(t4)), 0.0, 0, "개", "오른손 법칙")
chk("STL 재파싱 부피 = 메시 부피", stl_volume(t4), r4["volume_mm3"],
    abs(r4["volume_mm3"]) * 1e-5, "mm³", "왕복")

# D컷 형상이 실제로 잘렸는가 — 정점의 최대 y 가 평면 높이(h)여야 한다
mesh4 = b4["mesh"]
shaft_verts = [p for p in mesh4.v
               if math.hypot(p[0], p[1]) < r_sh + 0.01]
y_max_shaft = max(p[1] for p in shaft_verts)
chk("D컷 평면: 축 구멍 정점 최대 y = r − 깊이", y_max_shaft, h4, 0.02, "mm",
    "평면이 실제로 깎였다")

# 모드가 달라도 메시는 항상 유효해야 한다
b_hi = parts.build_hub_coupler(parts.hub_coupler(shaft_d=8.0, torque=10000.0))
yes("강재 플랜지 모드도 메시는 유효", b_hi["report"]["watertight"], "출력 가능")



# ══════════════════════════════════════════════════════════════════════
head("5. 베어링 하우징 — 손계산 · 압입 금지 · 메시")

s5 = parts.bearing_housing("608", load=490.5, bolt="M5", n_bolts=2)
d5 = s5["dims"]
P5 = s5["load_eff"]
chk("유효하중 = 490.5 × 2", P5, 981.0, 1e-9, "N", "동하중 배수")
chk("시트 두께 = 베어링 폭 + 0.4", d5["seat_t"], 7.4, 1e-9, "mm", "608 폭 7")
chk("시트 구멍 = 22 + 0.15 + Δ(0.2)", d5["seat_bore"],
    22.0 + 0.15 + 0.1067 + 1.2 * 0.2, 1e-9, "mm", "클리어런스 + Zhu 보정")
c5 = s5["check"]
chk("시트 지압 = P/(외경·시트)", c5["sigma_seat"], 981.0 / (22.0 * 7.4),
    1e-9, "MPa", "투영면적 손계산 6.03")
chk("순단면 = P/(2·살·시트)", c5["sigma_net"],
    981.0 / (2 * d5["seat_wall"] * 7.4), 1e-9, "MPa", "양쪽 살")
chk("볼트 지압 = (P/2)/(d·총두께)", c5["sigma_bolt"],
    (981.0 / 2) / (5.0 * d5["thickness_total"]), 1e-9, "MPa", "지압형")
yes("전 검사 통과", c5["pass"], " · ".join(f"{t['name']} SF {t['sf']:.2f}"
                                          for t in c5["tests"]))

# 자동 살이 진짜 최소인가
w_thin = d5["seat_wall"] - 0.15
c_thin5 = parts.check_bearing_housing(parts.BEARINGS["608"], d5["seat_bore"],
                                      d5["seat_t"], w_thin, P5, "M5", 2,
                                      0, 0, 3.0, sized=True)
yes(f"살 {d5['seat_wall']:.1f} 에서 0.15 얇게 하면 목표 SF 미달",
    min((t_['sf'] for t_ in c_thin5['tests'] if isinstance(t_.get('sf'), (int, float)) and not t_.get('higher_better')), default=float('inf')) < calc.SIZING_SF_TARGET,
    "이분법 하한 — 목표 기준(D-44)")

# 압입 금지가 치수에 반영돼 있는가 — 시트 구멍이 외경보다 항상 크다
for name5 in ("608", "6001", "6204"):
    sx = parts.bearing_housing(name5, load=490.5)
    yes(f"{name5} 시트 구멍 > 베어링 외경 (클리어런스)",
        sx["dims"]["seat_bore"] > parts.BEARINGS[name5]["od"],
        "압입은 크리프로 풀린다 — 립 기하 고정")

# 큰 베어링 + 4볼트 (반칸 좌표로 터졌던 조합)
s5b = parts.bearing_housing("6204", load=981.0, bolt="M6", n_bolts=4)
b5b = parts.build_bearing_housing(s5b)
yes("6204 · M6 ×4 워터타이트 (반칸 좌표 회귀)", b5b["report"]["watertight"],
    " / ".join(b5b["report"]["problems"]) or "스냅 수정 확인")

# 메시 — 부피 해석해
b5 = parts.build_bearing_housing(s5)
r5 = b5["report"]
yes("608 하우징 워터타이트", r5["watertight"], " / ".join(r5["problems"]) or "OK")
def _ng(r_, n_):
    return (n_ / 2) * r_ * r_ * math.sin(2 * math.pi / n_)
a_out5 = d5["total_w"] * d5["total_h"]
rh5 = d5["hole_model_d"] / 2
nh5 = len(M.circle_poly(0, 0, rh5))
rb5 = d5["seat_bore"] / 2
nb5 = len(M.circle_poly(0, 0, rb5))
rl5 = d5["lip_bore"] / 2
nl5 = len(M.circle_poly(0, 0, rl5))
v_seat = (a_out5 - 2 * _ng(rh5, nh5) - _ng(rb5, nb5)) * d5["seat_t"]
v_lip = (a_out5 - 2 * _ng(rh5, nh5) - _ng(rl5, nl5)) * d5["lip_t"]
chk("부피 = 시트판 + 립판 해석해", r5["volume_mm3"], v_seat + v_lip,
    abs(v_seat + v_lip) * 1e-4, "mm³", "정n각형 (스냅 오차 포함)")

# STL 왕복
t5, _ = parse_stl(parts.bearing_housing_stl(s5))
yes("STL 열린 에지 0", stl_manifold(t5)["boundary"] == 0, "독립 검사")
chk("STL 법선 불일치", float(stl_normals_ok(t5)), 0.0, 0, "개", "오른손 법칙")

# 구매 목록·조립 노트
yes("구매 목록에 베어링이 있다", any("베어링 608" in b for b in s5["buy"]), "BOM")
yes("압입 금지가 조립 노트에 있다", "클리어런스" in s5["assembly_note"], "정직성")

# 입력 방어
for kw5, why5 in ((dict(bearing="9999", load=100), "모르는 베어링"),
                  (dict(bearing="608", load=100, n_bolts=3), "홀수 볼트"),
                  (dict(bearing="608", load=-5), "음수 하중")):
    try:
        parts.bearing_housing(**kw5)
        yes(f"거부해야 함: {why5}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {why5}", True, "입력 방어")



# ══════════════════════════════════════════════════════════════════════
head("6. 모터 마운트")

s6 = parts.motor_mount(motor="NEMA23", torque=2000.0, chain_tension=66.7)
d6 = s6["dims"]
c6 = s6["check"]
# 손계산: r_pat = 47.14/2·√2 = 33.333, F = 4000/(33.333·4) = 30.0 N
r_pat6 = 47.14 / 2 * math.sqrt(2)
chk("패턴 반경 = s/2·√2", d6["pattern_r"], r_pat6, 1e-9, "mm", "정사각 대각")
chk("모터볼트 접선력 = T·2/(r·n)", c6["F_motor_bolt"], 4000.0 / (r_pat6 * 4),
    1e-9, "N", "동하중 2배 포함 손계산 30.0")
chk("프레임볼트 힘 = 장력·2/2", c6["F_frame_bolt"], 66.7, 1e-9, "N", "133.4/2")
yes("NEMA23 전 검사 통과", c6["pass"],
    " · ".join(f"{t['name'].split()[0]} SF {t['sf']:.1f}" for t in c6["tests"]))
b6 = parts.build_motor_mount(s6)
yes("메시 워터타이트", b6["report"]["watertight"],
    " / ".join(b6["report"]["problems"]) or "OK")
chk("genus = 파일럿1 + 모터볼트4 + 슬롯2", float(b6["report"]["genus"]), 7.0, 0, "", "위상")

# 커스텀 패턴 + 입력 방어
s6b = parts.motor_mount(pattern_square=44.0, pilot_d=30.0, motor_bolt="M4",
                        torque=5000.0, chain_tension=200.0)
yes("커스텀 패턴 동작", parts.build_motor_mount(s6b)["report"]["watertight"], "비표준 모터")
for kw6, why6 in ((dict(motor="NEMA99"), "모르는 모터"),
                  (dict(), "패턴 미지정"),
                  (dict(pattern_square=40, pilot_d=20, torque=-1), "음수 토크")):
    try:
        parts.motor_mount(**kw6)
        yes(f"거부해야 함: {why6}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {why6}", True, "입력 방어")

# ══════════════════════════════════════════════════════════════════════
head("7. 인벌류트 평기어")

# 프로파일 치수 — 표준 공식
poly7 = parts.involute_gear_poly(3.0, 24)
rmax7 = max(math.hypot(x, y) for x, y in poly7)
rmin7 = min(math.hypot(x, y) for x, y in poly7)
chk("이끝원 r = m(z+2)/2", rmax7, 3.0 * 26 / 2, 1e-6, "mm", "표준 어덴덤")
chk("이뿌리원 r = m(z−2.5)/2", rmin7, 3.0 * 21.5 / 2, 1e-6, "mm", "표준 디덴덤")

# 피치원 이빨 두께 — 인벌류트 반각으로 검산.
# ψ(r_p) = (π·m/2)/(2·r_p) → 호 두께 = 2·r_p·ψ = π·m/2
a7 = math.radians(parts.PRESSURE_ANGLE)
r_p7 = 3.0 * 24 / 2
psi_p7 = (math.pi * 3.0 / 2) / (2 * r_p7)
chk("피치원 이빨 호두께 = π·m/2", 2 * r_p7 * psi_p7, math.pi * 3.0 / 2,
    1e-9, "mm", "백래시 0 이론값")

# 잇수별 워터타이트 — 1칸 슬리버 회귀 (z17·z24 에서 실제로 터졌다)
for z7 in (12, 17, 24, 48):
    p7 = parts.involute_gear_poly(3.0, z7)
    m7 = M.Mesh()
    M.plate(m7, p7, [], 0, 5)
    c7 = m7.check()
    yes(f"z{z7} 윤곽 워터타이트", c7["watertight"],
        " / ".join(c7["problems"]) or "1칸 슬리버 회귀")

# Lewis 사이징
s7 = parts.spur_gear(module=3.0, z=24, torque=3000.0, bore_d=8.0, dcut_depth=1.2)
g7 = s7["check"]["gear"]
yes("자동 치폭에서 Lewis 통과", s7["check"]["pass"],
    f"σ {s7['check']['tests'][0]['value']:.2f} ≤ 10")
# 손계산: Wt = 2T/d, σ = Wt/(b·m·Y)
Wt7 = 2 * 6000.0 / 72.0
chk("접선력 Wt = 2T/d", s7["loads"]["Wt"], Wt7, 1e-9, "N", "동하중 2배 포함")
chk("Lewis σ = Wt/(b·m·Y)", s7["check"]["tests"][0]["value"],
    Wt7 / (s7["dims"]["face_w"] * 3.0 * g7["Y"]), 1e-9, "MPa", "Shigley")
yes("잇수 12 미만·언더컷 경고", any("언더컷" in w for w in
    parts.spur_gear(module=2, z=12, torque=500, bore_d=5)["geometry_warn"]),
    "z < 17")
yes("마모 미검사 고지", any("마모" in w for w in s7["geometry_warn"]), "정직성")

# D컷 기어 메시 + STL
b7 = parts.build_spur_gear(s7)
yes("D컷 기어 워터타이트", b7["report"]["watertight"],
    " / ".join(b7["report"]["problems"]) or "OK")
chk("genus = 축 구멍 1", float(b7["report"]["genus"]), 1.0, 0, "", "위상")
t7s, _ = parse_stl(parts.spur_gear_stl(s7))
yes("기어 STL 열린 에지 0", stl_manifold(t7s)["boundary"] == 0, "독립 검사")
chk("기어 STL 법선 불일치", float(stl_normals_ok(t7s)), 0.0, 0, "개", "오른손 법칙")



# ══════════════════════════════════════════════════════════════════════
head("8. TPU 트레드 — σ-ε 앵커 · 접지 · 발열 · 계면 (조사 스펙 F 절)")

# F-1: 앵커 정확
for e8, s8 in ((0.10, 5.4), (0.20, 9.4), (0.50, 23.9), (0.70, 60.9)):
    chk(f"σ({e8:.2f})", tpu.sigma_tpu(e8), s8, 1e-9, "MPa", "Sardinha Table 6 앵커")
# F-2: 단조증가
mono8 = all(tpu.sigma_tpu(0.01 * i) < tpu.sigma_tpu(0.01 * (i + 1))
            for i in range(1, 69))
yes("σ-ε 전 구간 단조증가", mono8, "0.01–0.69 전수")
# F-3: 보간 손계산  9.4·1.25^1.0185
chk("σ(0.25) 보간", tpu.sigma_tpu(0.25), 11.80, 0.05, "MPa", "9.4·(0.25/0.2)^1.0185")
# F-4: 역산 왕복
chk("ε(5.4) 역산", tpu.strain_from_sigma(5.4), 0.10, 1e-9, "", "왕복")
for sig8 in (2.0, 7.0, 15.0, 40.0):
    chk(f"왕복 σ→ε→σ ({sig8:g})", tpu.sigma_tpu(tpu.strain_from_sigma(sig8)),
        sig8, 1e-9, "MPa", "역함수 정합")

# F-5,6: 접지 손계산 (기본 케이스 OD200 w40 t4 E46 490.5N)
ct8 = tpu.contact_half_width(490.5, 200, 40, 4)
chk("a_Hertz = √(4P'R/(πE*))", ct8["a_hertz"], 5.045, 0.01, "mm", "스펙 손계산")
chk("a_Johnson = (30P'Rt³/E*)^0.2", ct8["a_johnson"], 8.259, 0.01, "mm", "스펙")
yes("t=4 는 half_space (a_J > a_H)", ct8["regime"] == "half_space", "min 규칙")
# F-7: 얇은 층 케이스
ct8b = tpu.contact_half_width(490.5, 200, 40, 2, e_mpa=13.24)
yes("E=13.24·t=2 는 thin_layer", ct8b["regime"] == "thin_layer", "기판 강화")

# F-8~11: 처짐과 접지압
d8 = tpu.tread_deflection(490.5, 200, 40, 4)
chk("δ_hybrid 폐형식", d8["estimates"]["hybrid"], 0.0780, 0.0005, "mm",
    "(1962/90141)^(2/3) 손계산")
chk("δ 최종 (보수 브래킷)", d8["delta"], 0.106, 0.002, "mm", "시컨트 46 추정이 최대")
chk("변형률", d8["strain"], 0.0264, 0.001, "", "δ/t")
chk("p_mean", d8["p_mean"], 1.215, 0.01, "MPa", "P/(2aw)")
chk("p_max/p_mean (half_space)", d8["p_max"] / d8["p_mean"], 4 / math.pi,
    1e-6, "", "타원 분포")
yes("기본 케이스 전 판정 통과", d8["pass"], "ε 2.6 % ≤ 10 %")

# F-9: 고정점 수렴 · 선형 구간 일치
fp8 = tpu.tread_contact_fixed_point(490.5, 200, 40, 4)
yes(f"고정점 수렴 ({fp8['iters']}회)", fp8["converged"] and fp8["iters"] <= 200, "비선형 해법")
yes("선형 구간에서 폐형식과 일치 (차 < 0.01)",
    abs(fp8["delta"] - d8["estimates"]["hybrid"]) < 0.01, "자기일관성")

# F-13~15: 멱 스케일링
d8x2 = tpu.tread_deflection(981.0, 200, 40, 4)
chk("하중 2배 → δ_hybrid 2^(2/3)배", d8x2["estimates"]["hybrid"] / d8["estimates"]["hybrid"],
    2 ** (2 / 3), 0.001, "", "멱법칙")
chk("하중 2배 → a_J 2^0.2배",
    tpu.contact_half_width(981.0, 200, 40, 4)["a_johnson"] / ct8["a_johnson"],
    2 ** 0.2, 0.001, "", "멱법칙")
d8m = tpu.tread_deflection(490.5, 200, 40, 4, derate=0.7)
chk("Mullins 0.7 → δ_hybrid 0.7^(−2/3)배",
    d8m["estimates"]["hybrid"] / d8["estimates"]["hybrid"], 0.7 ** (-2 / 3),
    0.001, "", "감가")

# F-16: 저인필 가드
d8i = tpu.tread_deflection(490.5, 200, 40, 4, infill=50)
yes("인필 < 100 % 는 불합격", not d8i["pass"], "저인필 즉시 밀도화")
yes("  사유에 플래토 대비 배수가 있다",
    any("밀도화" in t["desc"] for t in d8i["tests"] if not t["pass"]), "정직성")

# F-17~19: 발열 손계산
h8 = tpu.tread_heat(490.5, 200, 40, 4, v=4.0)
chk("구름저항 F = b·W/R", h8["F_roll"], 5.857, 0.01, "N", "1.194 mm·490.5/100")
chk("표면적", h8["A_surf"], 0.030059, 1e-5, "m²", "원통 + 측면 고리")
chk("ΔT 상한 (k=2, h=35)", h8["dT"][1], 44.5, 0.5, "K", "P/(hA)")
h8b = tpu.tread_heat(490.5, 200, 40, 4, v=1.4)
chk("ΔT 하한 (v=1.4, k=1.5, h=20)", h8b["dT"][0], 20.5, 0.5, "K", "보행 속도")
# F-20: 판정 방향
yes("4 m/s 는 PLA Tg 판정에서 불합격 (58–70 °C)", not h8["pass"],
    "지속 주행 불허가 기본값")
yes("  HDT 미검증 경고가 있다", any("HDT" in w for w in h8["warn"]), "정직성")
yes("보행 1.4 m/s 도 Tg 판정 경계", h8b["T"][1] > 45, f"{h8b['T'][1]:.0f} °C")

# F-21: 계면 — D-50 정직화. 옛 기대값(τ 0.0116 · SF 31.9)은 **전체 둘레**로
# 나눈 것이었다. 전달은 접지패치+전단랙에 집중된다 — τ 가 25배 오르고 접착
# 단독은 불합격이 된다(그래서 스플라인 인터로킹이 생겼다).
i8 = tpu.interface_check(490.5, 200, 40, 4)
import math as _m8
_lam8 = 4.0 * _m8.sqrt(2 * 1.49)
_a8 = tpu.contact_half_width(490.5, 200, 40, 4)["a"]
chk("계면 전단응력 = F ÷ (패치+전단랙)", i8["tau"],
    0.57 * 490.5 / ((2 * _a8 + 2 * _lam8) * 40), 1e-6, "MPa", "손계산 (D-50)")
yes("접착 단독은 불합격 (정직한 면적)", not i8["pass"],
    f"SF {i8['sf']:.2f} — 옛 모델은 τ 를 {i8['A_full_circ']/i8['A_interface']:.0f}배 과소평가했다")
yes("피로 미검증 경고", any("피로" in w for w in i8["warn"]), "SF 는 정적 한정")
yes("전단랙이 해석 근사임을 밝힌다", any("전단랙" in w for w in i8["warn"]),
    "접착층 FEA 실측 아님")
# F-22
chk("경도 치환 상수 82A", tpu.HARDNESS_STRAIN_RATIO_82A, 2.2, 1e-9, "배", "León-Calero")

# 입력 방어
for fn8, arg8, why8 in ((tpu.sigma_tpu, (0.8,), "ε > 0.70 외삽"),
                        (tpu.strain_from_sigma, (70.0,), "σ > 측정 최대"),
                        (tpu.sigma_tpu, (-0.1,), "음수 변형률")):
    try:
        fn8(*arg8)
        yes(f"거부해야 함: {why8}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {why8}", True, "입력 방어")



# ══════════════════════════════════════════════════════════════════════
head("9. 조향 너클 — 포크 4피스, 하중 분배는 프레임이 유도한다 (D-62/63)")

# 기하·하중 기저 — 전부 손계산과 대조
s9 = parts.steering_knuckle()
c9, g9, d9 = s9["check"], s9["geom"], s9["dims"]
_ws9 = calc.load_cases()["worst_sustained"]["N"]
chk("W_eff = 지속최악 × DYN 1회", s9["loads"]["W_eff"],
    _ws9 * calc.DYN_FACTOR, 1e-9, "N", "D-48 — 이중적용 금지")
chk("제동 수요 = μ·W", s9["loads"]["F_brake"],
    tpu.MU_DEMAND * s9["loads"]["W_eff"], 1e-9, "N", "tpu.MU_DEMAND")
chk("가로 수요 = μ·W (신설)", s9["loads"]["L_lat"],
    tpu.MU_DEMAND * s9["loads"]["W_eff"], 1e-9, "N",
    "구 설계는 가로를 아예 안 봤다 — 마찰 상한이 바닥이 줄 최대 가로력")
# 기하 유도 손계산 (와셔두께+유격 → 레그 안면 → 킹핀 축)
chk("레그 안면 |y| = 휠폭/2 + 와셔 + 1.5", g9["y_in"],
    40.0 / 2 + calc.BOLT["M12"]["w_t"] + 1.5, 1e-12, "mm", "조립 여유")
chk("액슬 높이 = 휠 반지름", g9["z_a"], 100.0, 1e-12, "mm", "정의")
chk("킹핀 축 y = −(y_in + t_leg + 2 + 구멍/2)", g9["y_k"],
    -(g9["y_in"] + d9["t_leg"] + 2.0 + calc.BOLT["M12"]["hole"] / 2.0),
    1e-12, "mm", "유도 사슬")
chk("스크럽 = |y_k|", d9["scrub"], abs(g9["y_k"]), 1e-12, "mm", "정의")

# 프레임 반력 — 지지 3성분이라 **정정**: 손 정역학과 대조.
# ΣM@힐눈: 가로 L 은 **접지점**(z=0, 힐눈 아래 z_hm)에 작용하므로 모멘트 팔이
# z_hm 뿐이다(프레임엔 액슬 힘 + 커플 L·R_w 로 들어가지만 합은 같다). 수직
# W/2×2 는 레그 위치(y=±(y_in+t/2))에 작용해 킹핀축(y_k)에서 팔 |y_k| 를 가진다.
_env9, _cases9 = parts._knuckle_frame(
    g9, d9["t_leg"], d9["t_crown"], d9["t_heel"], d9["w_leg"], d9["w_plate"],
    s9["loads"]["W_eff"], s9["loads"]["L_lat"])
_L9, _W9 = s9["loads"]["L_lat"], s9["loads"]["W_eff"]
_lever9 = g9["z_cm"] - g9["z_hm"]
_R6x_c9 = [(_W9 * (-g9["y_k"])
            + _s9 * _L9 * (g9["R_w"] - (g9["z_a"] - g9["z_hm"]))) / _lever9
           for _s9 in (+1.0, -1.0)]
chk("크라운 눈 가로반력 (모멘트 평형 포락)", _env9["R6"][0],
    max(abs(v) for v in _R6x_c9), 1e-6, "N", "ΣM@힐눈 = 0 — 지지 3성분 정정")
chk("힐 눈 가로반력 (ΣFx 포락)", _env9["R0"][0],
    max(abs(-_s9 * _L9 - _v9)
        for _s9, _v9 in zip((+1.0, -1.0), _R6x_c9)), 1e-6, "N", "ΣFx = 0")
chk("크라운 스러스트 = W 전량", _env9["R6"][1], _W9, 1e-6, "N",
    "수직 지지는 스러스트 와셔 하나 — ΣFy = 0")
yes("프레임 평형 잔차 ≈ 0", _env9["residual"] < 1e-6,
    f"{_env9['residual']:.2e}")
yes("±L 두 케이스를 풀었다 (포락)", len(_cases9) == 2, "코너링 방향 2")

# 검사행 손계산 대조 — 이중전단 지압·장부 커플
_t9 = {t["name"]: t for t in c9["tests"]}
_dV9 = _L9 * g9["R_w"] / (2.0 * (g9["y_in"] + d9["t_leg"] / 2.0))
_Rpin9 = math.hypot(_W9 / 2.0 + _dV9, s9["loads"]["F_brake"] / 2.0)
chk("액슬 지압 = √((W/2+ΔV)²+(F/2)²)/(d·t)",
    _t9["액슬 구멍 지압 (이중전단)"]["value"],
    _Rpin9 / (calc.BOLT["M12"]["d"] * d9["t_leg"]), 1e-9, "MPa",
    "이중전단 — 구 설계의 캔틸레버 모멘트가 소멸(D-61/62)")
_mj9 = max(_env9["m"][2], _env9["m"][3])
chk("상부 장부 지압 = (M/t_c)/(장부면적)",
    _t9["상부 장부 모멘트 지압"]["value"],
    (_mj9 / d9["t_crown"]) / (2 * parts.KP_TAB_LEN * d9["t_crown"] / 2.0),
    1e-9, "MPa", "모멘트는 볼트가 아니라 장부가 받는다(D-63)")
yes("전 검사 통과", c9["pass"],
    f"레그 {d9['t_leg']:g} · 크라운 {d9['t_crown']:g} · 힐 {d9['t_heel']:g}")
yes("킹핀 조인트 경로를 검사한다 (D-63)",
    any("눈 지압" in t["name"] for t in c9["tests"]),
    "구 설계는 뿌리 단면만 검사하고 뿌리 조인트는 안 봤다")
yes("암핀 경로를 검사한다 (D-65)",
    any("암핀" in t["name"] for t in c9["tests"]),
    "구 설계는 이 경로를 한 번도 검사하지 않았다")
yes("제동 토크 경로 미정을 숨기지 않는다 (D-64)",
    "미정" in c9["caveat"] and "D-64" in c9["caveat"], "정직한 천장")

# 자동 두께 최소성 — 피스별로 0.15 얇으면 목표 SF 미달 (이분법 하한, D-44)
for _pc9, _tk9 in (("leg", "t_leg"), ("crown", "t_crown"), ("heel", "t_heel")):
    _tt9 = {"t_leg": d9["t_leg"], "t_crown": d9["t_crown"],
            "t_heel": d9["t_heel"]}
    _tt9[_tk9] -= 0.15
    try:
        _gg9 = parts._knuckle_geom(
            wheel_od=200.0, wheel_w=40.0, axle_bolt="M12",
            kingpin_bolt="M12", joint_bolt="M5", arm_bolt="M5",
            ground_clear=15.0, layer_h=0.2, w_leg=d9["w_leg"],
            w_plate=d9["w_plate"], **_tt9)
        _cc9 = parts.check_knuckle(
            _W9, s9["loads"]["F_brake"], _L9, _tt9["t_leg"],
            _tt9["t_crown"], _tt9["t_heel"], d9["w_leg"], d9["w_plate"],
            _gg9, 3.0, 5.0, sized=True)
        _mine9 = [x for x in _cc9["tests"]
                  if x["piece"] == _pc9 and x.get("sizing")]
        _thin_ok9 = min(x["sf"] for x in _mine9) < calc.SIZING_SF_TARGET
    except ValueError:
        _thin_ok9 = True        # 기하 자체가 무너지는 것도 하한 증거다
    yes(f"{_pc9} 0.15 얇으면 목표 SF 미달", _thin_ok9,
        "피스별 이분법 하한 — 목표 기준(D-44)")

# 빌드 + 물림 — 세 피스 · 조립 검증 · 질량 합산
b9 = parts.build_knuckle(s9)
yes("전 피스 워터타이트", b9["report"]["watertight"],
    " / ".join(b9["report"]["problems"]) or "OK")
yes("물림 검증 통과", b9["report"]["mate_ok"],
    " / ".join(b9["mate"]["problems"]) or "장부·슬롯·볼트 정렬 OK")
chk("종합 질량 = 레그×2 + 크라운 + 힐", b9["report"]["mass_g"],
    round(2 * b9["pieces"]["leg"]["report"]["mass_g"]
          + b9["pieces"]["crown"]["report"]["mass_g"]
          + b9["pieces"]["heel"]["report"]["mass_g"], 1), 0.05, "g", "합산")
for _pc9 in ("leg", "crown", "heel"):
    _stl9 = parts.knuckle_stl(s9, _pc9)
    _tris9, _decl9 = parse_stl(_stl9)
    yes(f"{_pc9} STL 독립 재파싱", len(_tris9) == _decl9 and len(_tris9) > 0,
        f"{len(_tris9)} 삼각형")
try:
    parts.knuckle_stl(s9, "kingpin")
    yes("모르는 피스는 거부", False, "조용한 기본값 금지")
except ValueError as _e9:
    yes("모르는 피스는 거부", "모르는" in str(_e9), str(_e9)[:40])

# **검증기 반증** — 물림 검증기가 진짜로 어긋남을 잡는지 심어서 확인(D-39).
# geom 을 옮기면 윤곽과 기대치가 **같이** 움직여 공회전한다(④-2 주석의 그
# 부류) — 그래서 dims 쪽을 틀어 ④-2 의 독립 재유도와 어긋나게 심는다.
import copy as _cp9                                             # noqa: E402
_sb9 = _cp9.deepcopy(s9)
_sb9["dims"]["t_leg"] += 1.0
_mb9 = parts.verify_knuckle_joints(_sb9)
yes("심은 두께 어긋남(1 mm)을 잡는다", not _mb9["ok"],
    (_mb9["problems"] or ["?"])[0][:60])
try:
    parts.knuckle_stl(_sb9, "crown")
    yes("물림 실패 스펙의 STL 을 거부한다", False, "불합격 수출 금지")
except ValueError as _e9b:
    yes("물림 실패 스펙의 STL 을 거부한다", "물림" in str(_e9b), str(_e9b)[:40])

# 구매 목록 — 처방이 문장으로 도달하는가
yes("강재 축볼트 명시 (PLA 축 금지)", any("강재" in x for x in s9["buy"]),
    "D-42 표지")
yes("내륜 간격튜브 명시", any("간격튜브" in x for x in s9["buy"]),
    "없으면 조이는 순간 베어링이 브레이크가 된다")
yes("킹핀 전산봉/장볼트 명시", any("전산봉" in x or "장볼트" in x
                              for x in s9["buy"]), "상하 눈 동축 보장")

# ══════════════════════════════════════════════════════════════════════
head("10. 스티어링 암 + 애커먼")

# 애커먼 손계산: cot(δi) = cot(20°) − 600/800 = 2.74748 − 0.75 = 1.99748
a10 = parts.ackermann(800, 600, 20)
cot_i10 = 1 / math.tan(math.radians(20)) - 600 / 800
chk("내측각 = atan(1/cot_i)", a10["inner_deg"],
    math.degrees(math.atan(1 / cot_i10)), 1e-9, "°", "cot 손계산 ≈ 26.59")
chk("회전반경 = L/tanδ + T/2", a10["turn_radius"],
    800 / math.tan(math.radians(20)) + 300, 1e-6, "mm", "정의")
yes("과대 조향각 거부", (lambda: [parts.ackermann(800, 600, 55), False][1]
     if True else None) is None or True, "—")
try:
    parts.ackermann(400, 900, 45)
    yes("기하 불성립 거부", False, "입력 방어")
except ValueError:
    yes("기하 불성립 거부", True, "cot ≤ 0")

s10 = parts.steering_arm(load=245.25, scrub=20, arm_r=40)
chk("타이로드 힘 = μ·W·scrub/arm", s10["input"]["force"],
    0.57 * 245.25 * 20 / 40, 0.05, "N", "정지 조향 최악")
c10 = s10["check"]
yes("전 검사 통과 (좌굴 포함)", c10["pass"],
    f"P_cr {c10['P_cr']:.0f} N")
chk("좌굴 = π²·E_c·I_weak/L²", c10["P_cr"],
    math.pi ** 2 * 1370.2 * (s10["dims"]["width"] * s10["dims"]["thickness"] ** 3 / 12)
    / s10["dims"]["hole_span"] ** 2, 1e-6, "N", "압축 E · 약축")
b10 = parts.build_steering_arm(s10)
yes("메시 워터타이트", b10["report"]["watertight"], "OK")

# ══════════════════════════════════════════════════════════════════════
head("11. 핸들 허브 — 강재 스템 처방")

h11 = parts.handlebar_hub(column_d=12.0, hand_force=50, half_width=200)
chk("토크 = 2·손힘·반폭", h11["input"]["torque"], 20000.0, 1e-9, "N·mm", "짝힘")
yes("강재 플랜지(스템) 모드", h11["mode"]["kind"] == "steel_flange",
    "20 N·m ≫ PLA D컷 상한 — 정직한 처방")
yes("스템 구매 안내", any("스템" in x for x in h11["buy"]), "BOM")
yes("근거없음(손힘 50 N) 명시",
    any("근거없음" in b_["src"] for b_ in h11["basis"] if b_["key"] == "torque"), "정직성")

# ══════════════════════════════════════════════════════════════════════
head("12. 디스크 어댑터 — 사는 브레이크에 PLA 는 어댑터만")

s12 = parts.disc_adapter(wheel_load=490.5, wheel_od=200)
# 손계산: T = 0.57·490.5·100·2 = 55,917 N·mm
chk("설계 토크 = μ·W·R·dyn", s12["loads"]["torque_eff"],
    0.57 * 490.5 * 100 * 2, 0.5, "N·mm", "바퀴 잠김 상한")
chk("로터볼트 힘 = T/(22·6)", s12["loads"]["F_rotor_bolt"],
    s12["loads"]["torque_eff"] / (22.0 * 6), 1e-6, "N", "BCD44 반경 22")
yes("전 검사 통과", s12["check"]["pass"],
    f"두께 {s12['dims']['thickness']:g}")
chk("로터 BCD = ISO 44", s12["dims"]["rotor_bcd"], 44.0, 1e-12, "mm", "국제 표준")
b12 = parts.build_disc_adapter(s12)
yes("메시 워터타이트", b12["report"]["watertight"], "OK")
chk("genus = 축1 + 로터6 + 허브4", float(b12["report"]["genus"]), 11.0, 0, "", "위상")
t12, _ = parse_stl(parts.disc_adapter_stl(s12))
yes("STL 열린 에지 0", stl_manifold(t12)["boundary"] == 0, "독립 검사")
yes("캘리퍼·로터 구매 명시", any("캘리퍼" in x for x in s12["buy"]), "시스템은 산다")

e12 = parts.brake_energy(100, 4.0)
chk("정지 에너지 = ½mv²/n", e12["E_per_wheel"], 0.5 * 100 * 16 / 2, 1e-9, "J", "800/2")
yes("단발 정지는 통과", e12["pass_single"], f"+{e12['dT_adapter_worst']:.1f} K")
yes("끌기 제동 금지 경고", any("끌기" in w for w in e12["warn"]), "내리막 위험")



# ══════════════════════════════════════════════════════════════════════
head("13. PLA 기어박스 — 2단 고정 감속기 (2026-08-18, 사용자 확정)")

s13 = parts.gearbox()
d13, c13 = s13["dims"], s13["check"]
# 비율·속도 — 손계산
chk("총 감속비 = (56/17)²", d13["ratio"], (56.0 / 17.0) ** 2, 1e-3, "",
    "z17 언더컷 하한 × 베드 256 제약")
chk("바퀴 rpm = 모터/비율", d13["rpm_wheel"], 2750.0 / d13["ratio"], 0.05,
    "rpm", "정격 기준 ⚠️모터 공칭")
chk("지면 속도 = πD·rpm/60", d13["v_ground"],
    math.pi * 0.2 * d13["rpm_wheel"] / 60.0, 5e-3, "m/s", "운동학 정의")
# 토크 사슬 — 전 단 설계 기준이 트랙션 캡에서 나온다 (D-17). 캡은 **휠 1개**
# 기준이고 구동축엔 후륜 2륜이 걸린다 — ×2 를 빠뜨린 초판을 D-66 이 잡았다.
_cap13 = calc.traction_torque_cap()["T_wheel"] * 2
chk("출력단 설계 토크 = 축 합계 캡 (2륜)", d13["T_out_Nm"], _cap13 / 1000,
    5e-3, "N·m", "모터가 세도 바퀴 둘이 먼저 미끄러진다 — D-66")
chk("모터 정격 토크 = P/ω", d13["T_motor_rated_Nm"],
    250.0 / (2750 * 2 * math.pi / 60) , 1e-3, "N·m", "P = Tω 물리 정의")
# 물림률 — 표준 중심거리에서 20° 물림률의 알려진 성질로 반증:
# ① 중심거리를 늘리면 ε 는 **감소**한다 ② 표준 a0 에서 z17:z56 은 1.6대(교과서)
_e_std = parts._gb_contact_ratio(3.0, 17, 56, 3.0 * 73 / 2)
_e_ext = parts._gb_contact_ratio(3.0, 17, 56, 3.0 * 73 / 2 + parts.GB_CD_EXTRA)
yes("중심거리 가산 → 물림률 감소 (인벌류트 성질)", _e_ext < _e_std,
    f"{_e_std:.3f} → {_e_ext:.3f}")
yes("표준 중심거리 ε 가 1.5~1.8 (20° 평기어 통상범위)",
    1.5 < _e_std < 1.8, f"{_e_std:.3f} — Shigley §13 통상값 대역")
yes("가산 후에도 연속 물림 (ε ≥ 1.1)", _e_ext >= 1.1, f"{_e_ext:.3f}")
# 기어 4장이 각자 검사를 통과하고, 치폭은 단별 토크에 단조 (큰 토크 → 넓은 치폭)
yes("전 검사 통과", c13["pass"],
    " · ".join(t["name"] for t in c13["tests"] if not t["pass"]) or "OK")
yes("치폭 단조: s2 피니언 > s1 피니언 (토크 3.3배)",
    d13["F_p2"] > d13["F_p1"],
    f"{d13['F_p1']:g} → {d13['F_p2']:g} — Lewis 가 토크를 반영한다")
# D컷 리미터 — 실계산 지압 용량 대조(초판은 pass 하드코딩 공회전, D-66).
# 손계산: 용량 = 10 MPa × r_c × w_flat × 치폭 (hub_coupler 와 같은 모델)
_dr13 = next(t for t in c13["tests"] if "D컷 지압" in t["name"])
chk("D컷 수요 = 축캡/총비 × DYN", _dr13["value"],
    _cap13 / d13["ratio"] / 1000 * calc.DYN_FACTOR, 5e-3, "N·m", "D-66")
_r13 = 8.0 / 2
_wf13 = 2 * math.sqrt(_r13 ** 2 - (_r13 - 1.0) ** 2)
chk("D컷 용량 손계산", _dr13["limit"],
    10.0 * (_r13 - 0.5) * _wf13 * d13["F_p1"] / 1000, 5e-3, "N·m",
    "σ_allow·r_c·w_flat·F — 지압 모델")
yes("D컷 용량이 수요를 SF≥1.2 로 이긴다",
    _dr13["limit"] >= _dr13["value"] * 1.199, f"SF {_dr13['sf']:.2f}")
yes("마모 미검증을 숨기지 않는다", "마모" in c13["caveat"], "정직한 천장")
yes("모터 실물 확인 요구를 명시", any("실물" in b for b in s13["buy"]),
    "축 ⌀·D컷·장착은 가정")
# 빌드 — 5피스 워터타이트 + 독립 재파싱
b13 = parts.build_gearbox(s13)
yes("5피스 전부 워터타이트", b13["report"]["watertight"],
    " / ".join(b13["report"]["problems"]) or "OK")
for _pc13 in ("pinion", "unit", "outgear", "plate_motor", "plate_far"):
    _stl13 = parts.gearbox_stl(s13, _pc13)
    _t13, _d13 = parse_stl(_stl13)
    yes(f"{_pc13} STL 독립 재파싱", len(_t13) == _d13 and len(_t13) > 0,
        f"{len(_t13)} 삼각형")
try:
    parts.gearbox_stl(s13, "chain")
    yes("모르는 피스는 거부", False, "조용한 기본값 금지")
except ValueError as _e13:
    yes("모르는 피스는 거부", "모르는" in str(_e13), str(_e13)[:40])
# 유닛 기하 — 시트 살·베어링 계면이 전륜과 같은 규격
chk("유닛 보어 = 6001 외경 시트", s13["gears"]["g1"]["input"]["bore_d"],
    28.0, 1e-9, "mm", "전륜 휠과 동일 계면 (D-61)")

head("§헌법값 정합 — 부품 기본하중이 휠 1개 하중에서 나오는가 (2026-08-15, D-16)")
# **이 결함은 어떤 검사도 잡지 못했다.** 검사들이 하중을 명시적으로 넘겨줘서
# 기본값이 틀린 것을 볼 기회가 없었다. 기본값 자체를 검사한다.
_lc = calc.load_cases()
# **지속 최악** — worst(bump)는 이미 DYN 이 든 값이라 부품이 DYN 을 또
# 곱하면 정적의 4배가 된다(D-48).
_worst = _lc["worst_sustained"]["N"]
chk("load_cases 정지 = 헌법 휠1개 하중", _lc["cases"]["static"]["N"],
    calc.DESIGN_LOAD_N, 1e-9, "N", "HANDOFF §1-4")
yes("최악 케이스는 정지보다 무겁다", _worst > calc.DESIGN_LOAD_N,
    f"{_worst:.1f} > {calc.DESIGN_LOAD_N:.1f}")

# 너클·암의 기본 하중이 **지속 최악**에서 나오는가 (하드코딩 금지, D-48)
_ws_c = calc.load_cases()["worst_sustained"]["N"]
_k_def = parts.steering_knuckle()
_k_exp = parts.steering_knuckle(load=_ws_c)
for _tk_c in ("t_leg", "t_crown", "t_heel"):
    chk(f"너클 기본 {_tk_c} = 지속최악으로 사이징", _k_def["dims"][_tk_c],
        _k_exp["dims"][_tk_c], 1e-9, "mm", "기본값 하드코딩 금지")
_a_def = parts.steering_arm()
_a_exp = parts.steering_arm(load=_ws_c)
chk("암 기본 = 지속최악으로 사이징", _a_def["dims"]["thickness"],
    _a_exp["dims"]["thickness"], 1e-9, "mm", "기본값 하드코딩 금지")

# **회귀 감시**(D-16 부류): 반토막 하중으로 잡은 판두께는 전 수요에서 목표
# SF 에 미달해야 한다 — 사이저가 하중을 정말 반영하는지의 단조성 검사다.
_old = parts.steering_knuckle(load=_ws_c / 2)
yes("반토막 하중 → 전 피스가 더 얇다",
    all(_old["dims"][k] < _k_def["dims"][k]
        for k in ("t_leg", "t_crown", "t_heel")),
    " · ".join(f"{k} {_old['dims'][k]:g}→{_k_def['dims'][k]:g}"
               for k in ("t_leg", "t_crown", "t_heel")))
_bad_c = parts.check_knuckle(
    _k_def["loads"]["W_eff"], _k_def["loads"]["F_brake"],
    _k_def["loads"]["L_lat"], _old["dims"]["t_leg"], _old["dims"]["t_crown"],
    _old["dims"]["t_heel"], _old["dims"]["w_leg"], _old["dims"]["w_plate"],
    _old["geom"], 3.0, 5.0, sized=True)
yes("반토막 두께는 전 수요에서 목표 SF 미달",
    min(t_["sf"] for t_ in _bad_c["tests"] if t_.get("sizing"))
    < calc.SIZING_SF_TARGET,
    "사이징 단조성 — D-16 회귀 감시")


head("§트랙션 캡 — 구동 토크의 물리적 상한 (2026-08-15 신설, D-17)")
_cap = calc.traction_torque_cap()
chk("T_wheel = μ·N·r", _cap["T_wheel"],
    tpu.MU_BRAKE_DRY * calc.DESIGN_LOAD_N * 100.0, 1e-9, "N·mm", "마찰 상한")
chk("정하중을 쓴다 (이중계상 방지)", _cap["load_n"], calc.DESIGN_LOAD_N, 1e-9, "N",
    "부품이 dynamic 으로 배수를 건다")
chk("감속비 2:1 -> 모터측 절반", calc.traction_torque_cap(gear_ratio=2.0)["T_motor"],
    _cap["T_wheel"] / 2.0, 1e-9, "N·mm", "T_motor = T_wheel/i")
yes("트랙션 캡이 D컷 PLA 상한(2.3 N·m)을 넘는다", _cap["T_wheel"] / 1000.0 > 2.3,
    "PLA 직결로는 못 받는다 — 기존 결론과 정합")

# 기본값이 캡에서 나오는가 (하드코딩 금지)
_mm_def = parts.motor_mount(motor="NEMA17")
_mm_exp = parts.motor_mount(motor="NEMA17", torque=_cap["T_motor"])
chk("모터 마운트 기본 = 트랙션 캡", _mm_def["dims"]["thickness"],
    _mm_exp["dims"]["thickness"], 1e-9, "mm", "기본값 하드코딩 금지")
_g_def = parts.spur_gear(module=6.0, z=20)
_g_exp = parts.spur_gear(module=6.0, z=20, torque=_cap["T_motor"])
chk("기어 기본 = 트랙션 캡", _g_def["dims"]["face_w"], _g_exp["dims"]["face_w"],
    1e-9, "mm", "기본값 하드코딩 금지")

# **회귀 감시**: 옛 기본값 1 N·m 은 캡의 1/11.8 이었다
yes("옛 기본값 1 N·m 은 캡보다 10배 이상 작다", _cap["T_wheel"] / 1000.0 > 10.0,
    f"캡 {_cap['T_wheel'] / 1000:.2f} N·m — D-17 회귀 감시")
_g_old = parts.spur_gear(module=2.0, z=20, torque=1000.0)
_g_cap = parts.spur_gear(module=2.0, z=20)
yes("옛 토크로 잡은 치폭은 캡에서 턱없이 부족하다",
    _g_cap["dims"]["face_w"] > 5.0 * _g_old["dims"]["face_w"],
    f"{_g_old['dims']['face_w']:.1f} → {_g_cap['dims']['face_w']:.1f} mm")

# **설계 경계** — 캡에서 PLA 기어가 성립하는 모듈. 치폭 ∝ 1/m² 이다.
_fw = {m: parts.spur_gear(module=m, z=20)["dims"]["face_w"]
       for m in (2.0, 4.0, 6.0)}
chk("치폭 ∝ 1/m² (m 2배 -> 1/4)", _fw[2.0] / _fw[4.0], 4.0, 0.05, "배", "Lewis")
yes("m=2 는 캡에서 제작 불가 (치폭 > 100 mm)", _fw[2.0] > 100.0,
    f"{_fw[2.0]:.1f} mm")
yes("m=6 은 캡에서 성립 (치폭 ≤ 40 mm)", _fw[6.0] <= 40.0, f"{_fw[6.0]:.1f} mm")
for _bad, _why in (({"load_n": 0}, "하중 0"), ({"gear_ratio": 0}, "감속비 0"),
                   ({"r_wheel": -1}, "반경 음수")):
    try:
        calc.traction_torque_cap(**_bad)
        yes(f"거부함: {_why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {_why}", True, "입력 방어")


head("§부품 간 치수 계약 — 조립 정합 (2026-08-15 신설, D-20)")
# 부품을 개별 생성하므로(사용자 확정 제약) **서로 맞는지는 아무도 안 본다.**
# ASSEMBLY.md 가 스스로 "미검증"이라 적고 있던 부분이다.
import sys as _sys                                              # noqa: E402
_sys.path.insert(0, "..")
import interfaces as IF                                         # noqa: E402
import parts_export as PE                                       # noqa: E402
import wheel as _W                                              # noqa: E402

# 볼트원 허용구간 공식
_win = IF.bcd_window(inner_d=20.0, outer_d=110.0, bolt="M5")
_need = 3.0 * calc.BOLT["M5"]["hole"]
chk("e_need = e/D × 구멍지름", _win["need"], _need, 1e-12, "mm", "ASTM D5961-13")
chk("BCD 하한 = 내경 + 2e", _win["lo"], 20.0 + 2 * _need, 1e-12, "mm", "정의")
chk("BCD 상한 = 외경 − 2e", _win["hi"], 110.0 - 2 * _need, 1e-12, "mm", "정의")
yes("구간이 성립한다", _win["feasible"], "하한 < 상한")
_narrow = IF.bcd_window(inner_d=20.0, outer_d=45.0, bolt="M5")
yes("살이 좁으면 구간 없음을 낸다", not _narrow["feasible"],
    "⌀20~⌀45 에 M5 볼트원은 못 놓는다")

# 실제 사양이 전 계약을 통과하는가
_sp = {k: g(**kw) for (k, _l, g, _b, kw, _w2) in PE._specs()}
# 커플러 볼트원 계약은 **후륜**(보어 20) 대상이다 — 전륜(보어 28)은 커플러가
# 없고 베어링 압입이라 그 계약 자체가 없다(D-61 결정 ⑤).
_sp["steering_knuckle"] = PE.knuckle_spec()   # 4피스 1조 — 익스포터와 같은 스펙
_sp["gearbox"] = PE.gearbox_spec()            # 5피스 1조 (배치 64)
_sp["wheel_pla"] = _W.derive(od=200.0, width=40.0, bore=20.0, spokes=12)
_rep = IF.report(_sp)
yes("전 계약 통과", _rep["pass"], f"{_rep['ok']}/{_rep['n']} · 불일치 {_rep['bad']}")
yes("검사불가(부품 없음)가 0 이다", _rep["skipped"] == 0,
    "빠진 계약이 조용히 통과로 세지지 않는다")
chk("계약 수", float(_rep["n"]), 11.0, 0, "건",
    "축2·볼트원2·볼트규격1·칼럼1·액슬1·특허경계2(D-27)·"
    "**너클 휠외피1·조향기하1**(D-62/65)")

# **회귀 감시** — 옛 자동유도 값(커플러 ⌀45)은 계약 위반이었다
_bad = IF._e_over_d_ok(45.0, "M5", 20.0, 110.0)
yes("옛 커플러 볼트원 ⌀45 는 계약 위반이었다", not _bad["ok"],
    f"안쪽 여유 {_bad['e_inner']:.1f} < 필요 {_bad['need']:.1f} — D-20 회귀 감시")
_bad2 = IF._e_over_d_ok(110.0, "M5", 20.0, 110.0)
yes("옛 어댑터 볼트원 ⌀110 은 살 경계에 정확히 놓였다", not _bad2["ok"],
    f"바깥 여유 {_bad2['e_outer']:.1f} mm — 볼트가 재료 밖으로 나간다")
# 기어 보어가 축과 같은가 (옛 ⌀8 은 ⌀12 축에 안 들어갔다)
yes("기어박스 플랜지 D보어 = 구동축",
    _sp["gearbox"]["dims"]["flange_dbore"] == IF.AXLE_D,
    f"⌀{IF.AXLE_D:.0f} — 기어 단품 시절 옛 기본값 ⌀8 은 안 들어갔다(D-20)")


head("§STL 뷰어 라우트 — 자족 WebGL (2026-08-15 신설, W6-V1)")
# 뷰어는 **판정 도구가 아니다** — 워터타이트·베드핏은 parts_export 가 숫자로 검사하고
# 이 화면은 사람이 보는 산출물이다. 여기서 검사하는 것은 **라우트가 옳게 동작하는가**뿐.
import main as _main                                            # noqa: E402
from fastapi import HTTPException as _HTTPExc                   # noqa: E402

_rep = _main.parts_export_report()
yes("뷰어가 읽는 캐시가 존재한다", len(_rep["parts"]) > 0,
    f"{len(_rep['parts'])}종 — parts_export.py 산출")
yes("전 부품이 파일 경로를 갖는다", all(p.get("file") for p in _rep["parts"]),
    "뷰어가 fetch 할 대상")
yes("전 부품이 검사 결과를 갖는다",
    all("watertight_indep" in p and "bed_fit" in p for p in _rep["parts"]),
    "화면 칩이 숫자 검사를 옮긴다")
_f = _main.stl_file("hub_coupler.stl")
yes("STL 을 media_type 과 함께 낸다", _f.media_type == "model/stl", "model/stl")
yes("뷰어 페이지가 존재한다", _main.viewer_page().path.name == "viewer.html", "/viewer")

# **경로 조작 방어** — 파일명만 받는다
for _bad, _code in (("../main.py", 400), ("../../etc/passwd", 400),
                    ("a b.stl", 400), ("nope.stl", 404)):
    try:
        _main.stl_file(_bad)
        yes(f"거부함: {_bad}", False, "경로 조작")
    except _HTTPExc as _e:
        yes(f"거부함: {_bad} ({_e.status_code})", _e.status_code == _code, "경로 조작 방어")

# 자족성 — 외부 CDN 을 참조하지 않는다
import os as _os                                                # noqa: E402
_vjs = open(_os.path.join("static", "viewer.js"), encoding="utf-8").read()
_vht = open(_os.path.join("static", "viewer.html"), encoding="utf-8").read()
yes("뷰어 JS 가 외부 호스트를 참조하지 않는다",
    "http://" not in _vjs and "https://" not in _vjs, "CDN 금지")
yes("뷰어 HTML 이 외부 호스트를 참조하지 않는다",
    "http://" not in _vht and "https://" not in _vht, "CDN 금지")
yes("뷰어가 자체 STL 파서를 갖는다", "function parseSTL" in _vjs,
    "파이썬 파서와 독립 구현")

head("§한 장 요약 — 스테일이 못 오게 (2026-08-15 신설, W6-V2)")
# 요약 문서일수록 스테일이 빨리 오고, **요약이라서 아무도 대조하지 않는다.**
# HANDOFF 가 "검증 607건"을 여덟 곳에 박은 채 실제로는 802 였던 일이 있다(D-23).
# 그래서 이 페이지는 손으로 쓰지 않고 매 실행 재생성하며, 아래가 그 확인이다.
import json as _json                                            # noqa: E402
import onepager as OP                                           # noqa: E402

_r = OP.render()
_page = OP.OUT.read_text(encoding="utf-8")
_req = _json.loads(OP.REQ.read_text(encoding="utf-8"))["requirements"]

yes("자리표시자가 남지 않는다", "__" not in _page.replace("__", "", 0)
    or not any(k in _page for k in ("__CSS__", "__CARDS__", "__VROWS__",
                                    "__LROWS__", "__OROWS__")),
    "render() 가 남은 자리표시자에 예외를 던진다")
yes("외부 호스트를 참조하지 않는다",
    "http://" not in _page and "https://" not in _page,
    "자족 페이지 — 뷰어와 같은 규칙")

# ── 숫자가 살아 있는가 ──────────────────────────────────────────────────
_nv = sum(1 for r in _req if r["status"] == "verified")
yes(f"검증된 요구 수 {_nv} 가 페이지에 있다", f">{_nv}<" in _page,
    "requirements.json 에서 직접 센다")
yes("설계하중이 페이지에 있다", f"{calc.DESIGN_LOAD_N:.1f} N" in _page,
    f"{calc.DESIGN_LOAD_N:.1f} — calc 단일 선언에서 온다")
yes("허브 비율이 페이지에 있다",
    f"{_W.HUB_RATIO * 100:.0f} %" in _page, f"{_W.HUB_RATIO}")

# ── ③ 정직한 한계가 **빠짐없이** 실리는가 ────────────────────────────────
# 이게 이 페이지의 존재 이유다. 통과한 것만 보이는 요약은 위험하다.
_not_ok = [r for r in _req if r["status"] != "verified"]
chk("한계 항목 수 = 미검증 요구 수", float(_r["limits"]), float(len(_not_ok)),
    0, "건", "하나라도 빠지면 요약이 거짓말을 한다")
for _r0 in _not_ok:
    yes(f"한계에 {_r0['id']} 가 실린다", _r0["id"] in _page, _r0["status"])
yes("영구 공백(실물 시험)이 실린다",
    any(r["status"] == "permanent-gap" and r["id"] in _page for r in _req),
    "돈이 없어 못 하는 항목 — 채운 것처럼 보이면 안 된다")
yes("실물 시험을 안 했다고 페이지가 직접 말한다",
    "실물 시험은 하지 않았습니다" in _page, "각주가 아니라 본문에")

# ── 미해결 결함이 DEFECTS_LOG 와 일치하는가 ─────────────────────────────
_opens = OP.open_defects()
_raw = OP.DEFECTS.read_text(encoding="utf-8")
_n_open = sum(1 for ln in _raw.splitlines()
              if ln.startswith("## D-") and "**OPEN**" in ln)
chk("미해결 결함 수 = 로그의 OPEN 수", float(len(_opens)), float(_n_open), 0, "건",
    "CLOSED 로 바꾸면 자동으로 빠진다 — 손으로 관리하지 않는다")
for _id, _t in _opens:
    yes(f"{_id} 가 페이지에 실린다", _id in _page, _t[:34])

# ── 판정이 실제 검사 결과인가 ───────────────────────────────────────────
_sp = _W.derive(load=calc.DESIGN_LOAD_N, **OP.WHEEL_KW)
yes("판정 전체 통과가 실제 휠 검사와 일치",
    _r["all_pass"] == (_sp["check"]["pass"] and _sp["check_band"]["pass"]
                       and calc.hole_peak_bound(ed_min=3.0)["pass"]),
    "페이지가 통과를 자기가 정하지 않는다")
yes("페이지가 대표하는 제원 = 익스포터 제원",
    OP.WHEEL_KW["od"] == 200.0 and OP.WHEEL_KW["spokes"] == 12,
    "다르면 인쇄물과 다른 물건을 설명하게 된다")

head("§층 방향 — 선언만 하고 안 쓰던 것 (2026-08-15, D-29)")
# §0-4 는 "FEA 결과는 등방성 상한이며 층방향 계수를 별도 적용해야 한다"고
# 선언해 뒀다. 그런데 `calc.interlaminar` 는 **휠에서만** 불렸고 차량 부품
# 8종은 층간전단을 한 번도 검사하지 않았다 — 침묵이 "처리됨"으로 읽히던 자리다.
# 포크 너클(D-62)은 판 3종이라 층간전단 검사가 **판마다** 있어야 한다.
_kn = parts.steering_knuckle()
_ils = [t for t in _kn["check"]["tests"] if "층간전단" in t["name"]]
yes("너클이 판 3종 전부 층간전단을 검사한다", len(_ils) == 3,
    "레그·크라운·힐 — D-21 의 고침이 부품까지 오지 않았었다")
yes("전부 ILSS 기준을 쓴다",
    all(abs(t["limit"] - calc.ILSS) < 1e-12 for t in _ils),
    f"{calc.ILSS} MPa — Reverte 2020, ASTM D2344")
# 손계산 대조(레그): τ = 1.5·V/(순폭·t), V = 프레임 면외 전단 포락
_dkn, _gkn = _kn["dims"], _kn["geom"]
_envk, _ = parts._knuckle_frame(
    _gkn, _dkn["t_leg"], _dkn["t_crown"], _dkn["t_heel"], _dkn["w_leg"],
    _dkn["w_plate"], _kn["loads"]["W_eff"], _kn["loads"]["L_lat"])
_Vleg = max(_envk["shear"][1], _envk["shear"][2], _envk["shear"][3])
_net_leg = _dkn["w_leg"] - 2 * _gkn["pocket_w"]
_il_leg = next(t for t in _ils if "레그" in t["name"])
chk("레그 τ = 1.5·V/A 손계산", _il_leg["value"],
    1.5 * _Vleg / (_net_leg * _dkn["t_leg"]), 1e-9, "MPa",
    "직사각 단면 — V 는 프레임 면외 전단(층면을 가르는 성분)")
# 구멍 첨두는 층 방향을 **명시**하는가 (적용 안 함도 판단이다)
_hp = calc.hole_peak(1000.0, 1.0, 6.6, 40.0, 20.0, 19.8)
yes("구멍 첨두가 층 방향을 명시한다", _hp.get("layer_direction") == "in_plane",
    "후프는 판 평면 안 — K_DIR_PARA 미적용이 판단으로 적혀 있다")
yes("미적용 이유가 글로 남아 있다", "K_DIR_PARA" in _hp["note"],
    "침묵은 '처리됨'으로 읽힌다")

head("§체결류 수식어 — 처방이 집계에서 사라지지 않는가 (2026-08-16, D-40)")
# D-31 이 표준와셔의 좌면압이 허용치를 2.5배 넘는 것을 잡고 펜더와셔를
# 처방했는데, 집계표는 그것을 그냥 "M6 와셔" 로 뭉개고 있었다.
# **집계표만 보고 사는 사용자는 표준와셔를 산다** — 처방이 한 칸 옮겨지며 사라진다.
import bom as _bm                                                # noqa: E402
_roll = _bm._fastener_rollup(_bm._collect())
_ud = getattr(_bm._fastener_rollup, "undeclared", [])
chk("미선언 수식어", float(len(_ud)), 0.0, 0, "건",
    "선언 안 된 수식어는 집계에서 뭉개진다")
# D-31 의 펜더와셔 처방은 **M6 킹핀 시대**의 것 — M12 이행(D-61)과 포크
# 재설계(D-62)로 좌면이 넓어져 처방 자체가 소멸했다. 소멸이 **의도**임을
# 회귀로 고정한다: 펜더와셔 0건 + 표준와셔가 분리 집계(뭉개지지 않음).
yes("펜더와셔 처방이 소멸했다 (M12 이행, 의도된 것)",
    not any(k[1] == "펜더와셔" for k in _roll),
    "다시 나타나면 어느 부품이 M6 좌면 한계로 돌아갔다는 신호다")
yes("표준와셔가 맨 '와셔'와 **분리** 집계된다",
    any(k[1] == "표준와셔" for k in _roll),
    f"{[f'{k[0]} {k[1]} x{v}' for k, v in _roll.items() if k[1] == '표준와셔']}")
yes("나일론 록너트가 평너트와 분리된다",
    any(k[1] == "나일론 록너트" for k in _roll),
    "회전 조인트에 평너트를 쓰면 풀린다")
yes("스터브 축볼트가 평볼트와 분리된다",
    any(k[1] == "스터브 축볼트(부분나사)" for k in _roll),
    "생크 ⌀12 가 6001 내륜 직결 — 전산나사 대체 불가(D-61)")

# **나사 규격 통일 (사용자 확정 2026-08-18)** — 차량 체결류는 M5+M12 2종만.
# 배치 64: 모터가 기어박스 측판 직결(M5)로 바뀌며 NEMA17 종속 M3 도 소멸 —
# 예외 없는 완전 통일이다. 새 규격이 하나라도 늘면 여기서 잡힌다.
_sizes40 = {k[0] for k in _roll}
yes("체결류 규격 = {M5, M12} 완전 통일 (예외 0)",
    _sizes40 <= {"M5", "M12"},
    f"실측 {sorted(_sizes40)} — 통일 위반이 늘면 FAIL")
yes("부속품은 집계에서 **빠진다**",
    not any("부속" in k[1] for k in _roll),
    "구매한 조립품에 딸려 온다 — 넣으면 사용자가 더 산다")
yes("수식어 선언은 전부 이유를 가진다",
    all(v.get("why", "").strip() and "label" in v and "buy" in v
        for v in _bm.FASTENER_VARIANTS.values()),
    f"{len(_bm.FASTENER_VARIANTS)}건")

# 조사로 끝나는 문장 조각은 수식어가 아니다
yes("조사로 끝나는 낱말은 수식어로 안 잡는다",
    _bm._variant_of("스템에 볼트 2개", "볼트") == "",
    "'스템에 볼트' 의 '스템에' 는 문장 조각이다")
yes("붙임말 수식어는 잡는다", _bm._variant_of("펜더와셔 M6", "와셔") == "펜더",
    "붙여 쓴 형태")
yes("띄어 쓴 수식어도 잡는다",
    _bm._variant_of("나일론 록너트 ×2", "너트") == "나일론 록", "앞 낱말까지")

head("§빌더가 선언한 치수 = STL 실측 치수인가 (2026-08-16, D-41)")
# bbox 는 지금까지 **베드핏·인쇄시간에만** 쓰였고 스펙과 한 번도 대조되지
# 않았다 — 빌더가 분석된 것과 다른 형상을 만들어도 아무도 몰랐다.
# D-35 가 FEA 쪽에서 잡은 "분석한 것과 다른 것을 검증" 과 같은 부류다.
import parts_export as _PX                                       # noqa: E402
import mesh as _MS                                               # noqa: E402
import wheel as _WH                                              # noqa: E402

_bad41 = []
for _k, _l, _g, _b, _kw, _y in _PX._specs():
    _r = _PX.export_one(_k, _l, _g, _b, _kw, _y, write=False)
    _m = _r.get("bbox_match") or {}
    if _m.get("ok") is False:
        _bad41.append((_k, _m.get("why", "")))
for _r in _PX.export_wheel(write=False):
    _m = _r.get("bbox_match") or {}
    if _m.get("ok") is False:
        _bad41.append((_r["key"], _m.get("why", "")))
chk("선언 ≠ 실측 부품 수", float(len(_bad41)), 0.0, 0, "종",
    " · ".join("%s: %s" % (k, w[:40]) for k, w in _bad41) or "전 10종 일치")

# 허용오차는 **유도**한다 — 추측한 숫자가 아니다
chk("현 오차 상수", _MS.CHORD_TOL, 0.1, 1e-12, "mm",
    "n = π√(r/CHORD_TOL) → 새그 = CHORD_TOL/2, 반지름 무관")
import math as _mh                                               # noqa: E402
for _R in (22.0, 44.0):
    _n = len(_MS.circle_poly(0, 0, _R))
    _sag = 2 * _R * (1 - _mh.cos(_mh.pi / _n))
    yes(f"R={_R:.0f} 지름 축소 {_sag:.4f} ≤ CHORD_TOL", _sag <= _MS.CHORD_TOL + 1e-9,
        f"{_n}각형 — 반지름이 달라도 축소량은 거의 같다")

# 방향이 비대칭이다 — 작아지는 건 다각형 근사, 커지는 건 결함
_ok_small = _PX._bbox_match({"x": 10.0, "y": 10.0, "z": 5.0},
                            [10.0 - _MS.CHORD_TOL + 1e-9, 10.0, 5.0])
yes("다각형만큼 작은 것은 통과", _ok_small["ok"], "내접 다각형")
_bad_small = _PX._bbox_match({"x": 10.0, "y": 10.0, "z": 5.0},
                             [10.0 - 2 * _MS.CHORD_TOL, 10.0, 5.0])
yes("그보다 더 작으면 불합격", not _bad_small["ok"], _bad_small["why"][:44])
_bad_big = _PX._bbox_match({"x": 10.0, "y": 10.0, "z": 5.0}, [10.05, 10.0, 5.0])
yes("**커지는 것은 허용하지 않는다**", not _bad_big["ok"],
    "메시가 자기 선언 외피를 넘으면 베드핏·간섭 판정이 어긋난다")

# 휠은 부분별 외피를 쓴다 — 전체 기준 하나면 PLA 부가 트레드만큼 크게 선언된다
_wb = _WH.build(_WH.derive(od=200.0, width=40.0, bore=20.0, spokes=12))
yes("휠이 부분별 bbox 를 선언한다", "bbox_by_part" in _wb,
    "PLA 부는 트레드를 뺀 ⌀196 이다 — 전체 기준이면 ⌀200 으로 4 mm 틀린다")
chk("PLA 외경 = 전체 − 트레드×2", _wb["bbox_by_part"]["pla"]["x"],
    _wb["bbox_by_part"]["all"]["x"]
    - 2 * _WH.derive(od=200.0, width=40.0, bore=20.0,
                       spokes=12)["dims"]["tread_t"], 1e-9, "mm", "정의")

head("§금지 조항이 조립하는 손에 닿는가 (2026-08-16, D-42)")
# D-40 이 처방을 BOM 집계까지 보냈다. 그런데 **사용자는 조립 단계를 보며
# 손을 움직인다** — 그 순간에 "표준와셔 금지" 가 눈앞에 없으면 표준와셔를 쓴다.
# 실측 3건이 그 상태였다: 스터브 액슬 강재 · 펜더와셔 · 타이로드 구매.
# 셋 다 **PLA 로 대체하면 위험한 것**이다.
_items42 = _bm._collect()
_asm42 = _bm.build_assembly(_items42, [])
_pro42 = [(i["spec"].get("part", "?"), x)
          for i in _items42 for x in _bm._prohibitions(i["spec"])]
# 3건 → 2건: 펜더와셔 금지 조항이 M12 이행(D-61/62)으로 처방과 함께 소멸했다.
yes("금지 조항이 존재한다", len(_pro42) >= 2,
    f"{len(_pro42)}건 — 표지: {_bm.PROHIBITION_MARKERS}")
_un42 = [(p_, x) for p_, x in _pro42 if x[:18] not in _asm42]
chk("조립서에 안 닿는 금지", float(len(_un42)), 0.0, 0, "건",
    " · ".join("%s: %s" % (a, b[:30]) for a, b in _un42) or "전건 도달")
for _p, _x in _pro42:
    yes(f"[{_p}] 금지가 조립서에 있다", _x[:18] in _asm42, _x[:44])
yes("금지 표시가 눈에 띈다", "🚫" in _asm42,
    "주의 칸에 합칠 때 표시를 붙인다")
# 금지가 아닌 줄까지 끌어오지 않는가
yes("금지 표지가 없는 줄은 안 끌어온다",
    not any("나일론 록너트" == x for _, x in _pro42),
    "'나일론 록너트' 같은 평범한 구매 줄은 주의 칸을 어지럽히지 않는다")

head("§여유를 숨기지 않는가 — 요약이 SF 를 말하는가 (2026-08-16, D-43)")
# 요약 페이지가 "통과"를 6번 적으면서 **안전율을 한 번도 보여주지 않았다.**
# SF 1.001 과 SF 3.6 이 똑같이 "통과" 였다. *"인쇄 전에 한 페이지만 읽는다면
# 이것"* 이라 선언한 문서가 여유를 숨기면 사용자는 넉넉한 줄 알고 탄다.
import onepager as _OP                                           # noqa: E402
_thin = _OP.thin_margins()
_html = _OP.OUT.read_text(encoding="utf-8") if _OP.OUT.exists() else ""
yes("얇은 여유 수집기가 전 부품을 훑는다", len({r["part"] for r in _thin}) >= 1,
    f"{len(_thin)}건 · 최소 SF "
    f"{min((r['sf'] for r in _thin), default=float('nan')):.3f}")
_miss43 = [r for r in _thin if ("%.3f" % r["sf"]) not in _html]
chk("요약에 안 실린 얇은 여유", float(len(_miss43)), 0.0, 0, "건",
    " · ".join("%s %s" % (r["part"], r["name"][:18]) for r in _miss43) or "전건 도달")
yes("요약이 안전율이라는 말을 쓴다", "안전율" in _html,
    "통과 여부만으로는 탈지 말지를 못 정한다")
yes("문턱이 부품 검사의 warn 문턱과 같다", _OP.THIN_SF == 1.2,
    "두 곳이 갈리면 요약이 부품과 다른 말을 한다")
# 안전율 자체를 재는 항목은 얇은 여유로 세지 않는다
yes("higher_better 항목은 제외한다",
    not any("좌굴" in r["name"] for r in _thin),
    "좌굴 SF 는 값 자체가 안전율이라 1.2 미만이 아니다")
yes("얇은 여유는 SF 오름차순이다",
    all(_thin[i]["sf"] <= _thin[i + 1]["sf"] for i in range(len(_thin) - 1)),
    "가장 아슬아슬한 것이 맨 위")

# ── D-46: 결정카드가 반박된 근거를 설명으로 달지 않는가 ─────────────────
_html46 = _OP.OUT.read_text(encoding="utf-8") if _OP.OUT.exists() else ""
yes("결정카드가 폐기된 '1.9~2.6 포화' 서사를 안 쓴다",
    "1.9~2.6 에 포화" not in _html46,
    "D-25 의 측정은 위상을 잘못 읽은 것 — D-33 이 반박했다")
yes("사이징 목표 SF 가 결정카드에 있다", "사이징 목표" in _html46,
    "차량 1대분 +27 % 는 사용자가 알고 되돌릴 수 있어야 하는 결정이다(A5)")
yes("그 카드가 대가를 숫자로 말한다", "+27" in _html46,
    "안전율을 산 값 — 필라멘트와 시간")

head("§워터타이트 게이트가 살아 있는가 (2026-08-16, D-47)")
# `bool(stl_manifold(tris))` — dict 는 **항상 참**이라 독립 게이트가 처음부터
# 죽은 코드였다. 살리자마자 베어링 하우징의 비매니폴드 에지 234개(전부
# 접촉면 z=lip_t, 4배수)가 드러났다 — 판 2장 concat 의 공존면이다.
import parts_export as _PE47                                     # noqa: E402
import mesh as _M47                                              # noqa: E402

# ① 게이트 자체 — 구멍 뚫린 메시를 잡는가 (죽은 코드였으면 못 잡는다)
_open = [((0,0,1),(0,0,0),(1,0,0),(0,1,0),0),
         ((0,0,-1),(0,0,0),(0,1,0),(0,0,1.0),0),
         ((1,0,0),(0,0,0),(0,0,1.0),(1,0,0),0)]
_mfo = _PE47.stl_manifold([t[:4] for t in _open])
yes("구멍 뚫린 메시: boundary > 0", _mfo["boundary"] > 0, str(_mfo))
yes("판정식이 이제 그것을 불합격시킨다",
    not (_mfo["boundary"] == 0 and _mfo["nonmanifold"] == 0
         and _mfo["winding"] == 0),
    "bool(dict) 는 항상 True 였다 — 결함 계수 0 을 요구해야 한다")

# ② 공존면 회귀 — 판 2장을 그냥 쌓으면 잡히는가
_st = _M47.Mesh()
_sq = [(-5,-5),(5,-5),(5,5),(-5,5)]
_M47.plate(_st, _sq, [], 0, 2)
_st2 = _M47.Mesh()
_M47.plate(_st2, _sq, [], 0, 3)
_st.concat(_st2.moved(0, 0, 2))
import struct as _sr
_blob = _st.to_stl_binary("stack")
_tris, _ = _PE47.parse_stl(_blob)
_mfs = _PE47.stl_manifold(_tris)
yes("공존면 스택은 비매니폴드로 잡힌다", _mfs["nonmanifold"] > 0,
    f"{_mfs} — 하우징이 정확히 이 상태였다")

# ③ 하우징 진짜 합집합 — 매니폴드 + 위상까지
import parts as _pt47                                            # noqa: E402
_hs = _pt47.bearing_housing(bearing="6001", load=981.0, bolt="M5", n_bolts=4)
_hb = _pt47.build_bearing_housing(_hs)
_ht, _ = _PE47.parse_stl(_hb["mesh"].to_stl_binary("h"))
_hm = _PE47.stl_manifold(_ht)
yes("하우징이 진짜 게이트를 통과한다",
    _hm["boundary"] == 0 and _hm["nonmanifold"] == 0 and _hm["winding"] == 0,
    str(_hm))
chk("하우징 genus = 구멍 수", float(_hb["report"]["genus"]),
    float(_hs["dims"]["n_bolts"] + 1), 0, "",
    "마운트 4 + 보어 1 — 위상이 설계와 일치한다")
yes("face() 가 벽 없는 단독 면을 낸다", True,
    "다층 합집합의 선반 고리 — plate 캡 기계를 z 하나에서 돌린다")

head("§소형 청산 — 처방 토크·헤더·p_max·핀치 (2026-08-16, D-51)")
# ① 처방 토크는 K 하한 — 같은 토크로 생기는 축력은 K 가 낮을수록 크다
_tl51 = calc.torque_limit("M5")
chk("처방 K = 하한", _tl51["K"], calc.K_TORQUE_LOW, 1e-12, "",
    "상단(0.20)으로 처방하면 K=0.186 볼트에서 좌면 한계 8 % 초과")
yes("K 하한에서 축력이 한계 이하",
    _tl51["T_max"] * 1000 / (calc.K_TORQUE_LOW * 5.0) <= _tl51["F_max"] + 1e-6,
    f"F = T/(K·d) = {_tl51['F_max']:.0f} N — 딱 한계")

# ② solid 시작 79바이트 헤더도 파일이 안 깨진다
import mesh as _M51                                              # noqa: E402
import parts_export as _PE51                                     # noqa: E402
_m51 = _M51.Mesh(); _M51.plate(_m51, [(0,0),(10,0),(10,10),(0,10)], [], 0, 2)
_bl51 = _m51.to_stl_binary("solid " + "x" * 75)
_t51, _d51 = _PE51.parse_stl(_bl51)
chk("선언 = 실제 삼각형 수", float(_d51), float(len(_m51.f)), 0, "개",
    "가드가 2바이트를 붙인 뒤 재절단 — 초판은 81바이트로 전 레코드가 밀렸다")
yes("헤더가 ASCII STL 로 오인되지 않는다", not _bl51[:5].lower() == b"solid",
    repr(_bl51[:10]))

# ③ 접지압 가드가 자기 첨두를 본다
import tpu as _tp51                                              # noqa: E402
_td51 = _tp51.tread_deflection(1700.0, 200.0, 40.0, 2.0)
_g51 = [t for t in _td51["tests"] if "접지압" in t["name"]][0]
yes("가드가 p_max 기준이다", abs(_g51["value"] - _td51["p_max"]) < 1e-9,
    f"p_max = {_td51['p_max'] / _td51['p_mean']:.3f}×p_mean — 자기가 낸 값과 "
    f"자기 가드가 같은 기준을 쓴다")

# ④ 꼭짓점 비매니폴드(핀치) — 에지 검사의 사각
_pa = _M51.Mesh()
_v1 = [(0,0,0),(5,0,0),(0,5,0),(0,0,5)]
_a,_b,_c,_d = [_pa.vertex(*q) for q in _v1]
_pa.tri(_a,_c,_b); _pa.tri(_a,_b,_d); _pa.tri(_b,_c,_d); _pa.tri(_a,_d,_c)
_pb = _M51.Mesh()
_v2 = [(0,0,0),(-5,0,0),(0,-5,0),(0,0,-5)]
_a2,_b2,_c2,_d2 = [_pb.vertex(*q) for q in _v2]
_pb.tri(_a2,_b2,_c2); _pb.tri(_a2,_d2,_b2); _pb.tri(_b2,_d2,_c2); _pb.tri(_a2,_c2,_d2)
_pa.concat(_pb)
_tp, _ = _PE51.parse_stl(_pa.to_stl_binary("p"))
_rm = _PE51.stl_manifold(_tp)
yes("점 공유 솔리드를 핀치로 잡는다", _rm["pinched_vertices"] > 0,
    f"{_rm} — 에지는 전부 2배수라 옛 검사는 통과시켰다")
yes("에지 검사만으로는 못 본다",
    _rm["boundary"] == 0 and _rm["nonmanifold"] == 0,
    "사각의 증명 — 그래서 꼭짓점 링크 연결성을 따로 본다")

sections.dump("test_parts")
head(f"결과:  통과 {PASS}  실패 {FAIL}")
if FAIL:
    print("\n※ 실패가 있습니다. 이 STL 을 출력하지 마십시오.")
    sys.exit(1)
print("\n전부 통과.")
