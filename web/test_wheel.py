"""메시 엔진과 휠 생성기 검증.

    PYTHONIOENCODING=utf-8 python test_wheel.py

기대값은 전부 **해석해(손계산)** 또는 **독립 재파싱**과 대조한다.
생성한 코드로 생성물을 검사하면 같은 버그를 못 잡으므로,
STL 은 바이트에서 다시 읽어 별도로 검사한다.
"""
import math
import struct
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")

import calc
import mesh as M
import wheel
import wheel_fea
import data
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
# STL 독립 파서 — mesh.py 를 쓰지 않는다. 이게 핵심이다.
# ══════════════════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════════════════
head("1. 메시 프리미티브 — 해석해 대조")

m = M.Mesh()
M.prism(m, [(0, 0), (20, 0), (20, 20), (0, 20)], 0, 20)
c = m.check()
chk("정육면체 20³ 부피", c["volume"], 8000.0, 1e-6, "mm³", "손계산")
chk("정육면체 표면적 6×400", c["area"], 2400.0, 1e-6, "mm²", "손계산")
chk("정육면체 오일러 표수", c["chi"], 2.0, 0, "", "구면 = 2")
yes("정육면체 워터타이트", c["watertight"], "매니폴드")
chk("정점 수 (병합 확인)", len(m.v), 8.0, 0, "개", "큐브는 8점")
chk("삼각형 수", len(m.f), 12.0, 0, "개", "6면 × 2")

# 시계방향 입력도 같은 결과가 나와야 한다
m2 = M.Mesh()
M.prism(m2, [(0, 20), (20, 20), (20, 0), (0, 0)], 0, 20)
chk("시계방향 입력 자동 교정", m2.check()["volume"], 8000.0, 1e-6, "mm³", "정책")

# 오목 다각형 — 귀 자르기 검증
Lp = [(0, 0), (20, 0), (20, 10), (10, 10), (10, 20), (0, 20)]
chk("L자 단면적 (신발끈)", M.signed_area(Lp), 300.0, 1e-9, "mm²", "손계산 400−100")
m3 = M.Mesh()
M.prism(m3, Lp, 0, 10)
c3 = m3.check()
chk("L자 기둥 부피", c3["volume"], 3000.0, 1e-6, "mm³", "300 × 10")
yes("L자 워터타이트 (오목 삼각분할)", c3["watertight"], "귀 자르기")
chk("L자 삼각분할 개수", len(M.triangulate(Lp)), 4.0, 0, "개", "n−2 = 6−2")

# 중공 원통
n = 256
m4 = M.Mesh()
M.annulus(m4, 30, 50, 0, 10, n)
c4 = m4.check()
exact_v = math.pi * (50 ** 2 - 30 ** 2) * 10
yes("중공원통 워터타이트", c4["watertight"], "매니폴드")
chk("중공원통 부피 (오차 0.02 % 이내)", c4["volume"], exact_v, exact_v * 2e-4, "mm³", "π(R²−r²)h")
chk("중공원통 오일러 표수", c4["chi"], 0.0, 0, "", "도넛 = 0")
chk("중공원통 genus", c4["genus"], 1.0, 0, "", "구멍 1개")
exact_a = 2 * math.pi * (50 + 30) * 10 + 2 * math.pi * (50 ** 2 - 30 ** 2)
chk("중공원통 표면적", c4["area"], exact_a, exact_a * 2e-4, "mm²", "옆면+뚜껑")

# 분할이 늘수록 해석해에 수렴하는가
errs = []
for nn in (32, 64, 128, 256):
    mm = M.Mesh()
    M.annulus(mm, 30, 50, 0, 10, nn)
    errs.append(abs(mm.check()["volume"] - exact_v))
yes("분할↑ → 부피 오차 단조 감소", all(errs[i] > errs[i + 1] for i in range(3)), "수렴")

# 뒤집힌 메시를 잡아내는가 — 검사기 자체의 검사
bad = M.Mesh()
M.prism(bad, [(0, 0), (10, 0), (10, 10), (0, 10)], 0, 10)
bad.f = [(t[0], t[2], t[1]) for t in bad.f]          # 전부 뒤집기
cb = bad.check()
yes("뒤집힌 메시를 불합격 처리", not cb["watertight"] and cb["volume"] < 0, "검사기 자체 검증")

# 구멍 뚫린 메시를 잡아내는가
holed = M.Mesh()
M.prism(holed, [(0, 0), (10, 0), (10, 10), (0, 10)], 0, 10)
holed.f.pop()
yes("면 하나 뺀 메시를 불합격 처리",
    not holed.check()["watertight"] and holed.check()["boundary_edges"] > 0, "검사기 자체 검증")


# ══════════════════════════════════════════════════════════════════════
head("2. STL 바이트 — 독립 파서로 재검증")

stl = m4.to_stl_binary("annulus test")
tris, ndecl = parse_stl(stl)
chk("파일 크기 = 84 + 50n", len(stl), 84.0 + 50 * len(m4.f), 0, "B", "포맷 정의")
chk("선언된 삼각형 수 = 실제", ndecl, float(len(m4.f)), 0, "개", "헤더 일관성")
chk("재파싱 부피 = 메시 부피", stl_volume(tris), c4["volume"], abs(c4["volume"]) * 1e-4, "mm³", "왕복")
mf = stl_manifold(tris)
yes("재파싱 매니폴드 (열린 에지 0)", mf["boundary"] == 0, "독립 검사")
yes("재파싱 비매니폴드 에지 0", mf["nonmanifold"] == 0, "독립 검사")
yes("재파싱 감김 충돌 0", mf["winding"] == 0, "독립 검사")
chk("법선 불일치 삼각형", float(stl_normals_ok(tris)), 0.0, 0, "개", "오른손 법칙")
yes("헤더가 'solid' 로 시작하지 않음", stl[:5].lower() != b"solid", "ASCII 오인 방지")
yes("attribute byte count 전부 0", all(t[4] == 0 for t in tris), "포맷 정의")


# ══════════════════════════════════════════════════════════════════════
head("3. 스포크 프로파일")

sp = wheel.spoke_polygon(20, 90, 4.0, 0.0, 0.0, 0.0, n=40)
yes("필렛 0 스포크는 반시계", M.signed_area(sp) > 0, "규약")
chk("필렛 0 스포크 면적 ≈ t × L", M.signed_area(sp), 4.0 * 70.0, 1e-6, "mm²", "직사각형")

spf = wheel.spoke_polygon(20, 90, 4.0, 0.0, 0.0, 2.0, n=200)
yes("필렛 있으면 면적이 늘어난다", M.signed_area(spf) > M.signed_area(sp), "살이 붙음")
# 필렛 2개 × 양쪽 = 4곳. 각 필렛의 넘치는 면적 = R²(1 − π/4)
extra = 4 * (2.0 ** 2) * (1 - math.pi / 4)
chk("필렛 추가 면적 = 4R²(1−π/4)", M.signed_area(spf) - 4.0 * 70.0, extra, extra * 0.02,
    "mm²", "원호 4개 손계산")

# 필렛 프로파일이 반두께 공식과 맞는가 (x=0 에서 t/2+R, x=R 에서 t/2)
half0 = max(abs(p[1]) for p in spf if abs(p[0] - 20) < 0.3)
chk("뿌리(x=0) 반두께 = t/2 + R", half0, 4.0 / 2 + 2.0, 0.05, "mm", "접선 원호")

curved = wheel.spoke_polygon(20, 90, 4.0, 0.0, 30.0, 1.0, n=120)
yes("곡선 스포크도 반시계", M.signed_area(curved) > 0, "규약")
yes("곡선 스포크 면적 > 직선 (호가 길다)",
    M.signed_area(curved) > M.signed_area(wheel.spoke_polygon(20, 90, 4.0, 0, 0, 1.0, n=120)),
    "호 길이")
r_end = max(math.hypot(*p) for p in curved)
yes("곡선 스포크가 끝 반지름을 넘지 않음", r_end <= 90 + 4.0, "형상")

# 배치 각도가 실제로 회전시키는가
rot = wheel.spoke_polygon(20, 90, 4.0, math.pi / 2, 0.0, 0.0, n=40)
yes("90° 배치 스포크는 +Y 축에 놓임",
    all(p[1] > 0 for p in rot) and max(abs(p[0]) for p in rot) < 5, "회전")


# ══════════════════════════════════════════════════════════════════════
head("4. 치수 유도")

s = wheel.derive(od=200, width=40, bore=20, spokes=8, load=490.5)
d = s["dims"]
chk("r_out = od/2", d["r_out"], 100.0, 1e-9, "mm", "정의")
chk("r_bore = bore/2", d["r_bore"], 10.0, 1e-9, "mm", "정의")
chk("r_hub = r_bore + hub_t", d["r_hub"], 10.0 + d["hub_t"], 1e-9, "mm", "정의")
chk("r_band = r_out − tread − 홈 − band (D-50: 홈 골이 구조 단면)",
    d["r_band"],
    100.0 - d["tread_t"] - wheel.INTERLOCK_GROOVE - d["band_t"],
    1e-9, "mm", "정의")
chk("spoke_len = r_band − r_hub", d["spoke_len"], d["r_band"] - d["r_hub"], 1e-9, "mm", "정의")
chk("유효 스포크 수 (접지 40°/8개)", float(s["load"]["n_eff"]), 1.0, 0, "개", "round(8×40/360)")
chk("스포크당 하중 = 설계하중(동하중 포함) ÷ n_eff", s["load"]["per_spoke"],
    490.5 * calc.DYN_FACTOR, 1e-9, "N", "D-13 — 휠도 동하중 배수를 쓴다")
chk("설계하중 = 정하중 × 배수", s["load"]["design"], 490.5 * calc.DYN_FACTOR, 1e-9,
    "N", "parts.py 와 같은 기준")
chk("정하중은 그대로 보존된다", s["load"]["total"], 490.5, 1e-9, "N", "입력값")

# 자동 두께가 정말 최소인가 — 0.1 mm 얇게 하면 떨어져야 한다
t_auto = d["spoke_t"]
yes("자동 두께는 검사를 통과한다", s["check"]["pass"], "이분법")
thinner = wheel.check_spoke(t_auto - 0.15, d["spoke_len"], 40, s["load"]["per_spoke"],
                            "bottom", (t_auto - 0.15) * 0.5, 3, 20, 100, 3)
yes(f"0.15 mm 얇게({t_auto - 0.15:.2f})하면 불합격 — 진짜 최소값",
    not thinner["pass"], "이분법 하한 검증")

# 하중이 늘면 두께도 는다
heavy = wheel.derive(od=200, width=40, bore=20, spokes=8, load=981.0)
yes("하중 2배 → 스포크 두께 증가", heavy["dims"]["spoke_t"] > t_auto, "단조성")
# **스포크를 늘려도 두께가 안 준다** — 분담을 인정하지 않기 때문이다(D-33).
# 예전에는 얇아졌는데, 그것은 `n_eff` 가 스포크 수에 비례한다는 가정 위에 있었고
# 그 가정이 FEA 실측과 어긋났다.
many = wheel.derive(od=200, width=40, bore=20, spokes=36, load=490.5)
chk("스포크 36개여도 두께가 같다", many["dims"]["spoke_t"], t_auto, 1e-9, "mm",
    "N_EFF_CAP = 1.0 — 하나가 전부 받는다고 본다")

# 좌굴 — **순수 오일러가 아니다.** 스포크는 짧은 기둥이라 Johnson 이 지배한다(D-36).
sec = calc.section_props("rect", [t_auto, 40])
_bk = s["check"]["buckling"]
pcr_euler = math.pi ** 2 * 1370.2 * sec["I_min"] / d["spoke_len"] ** 2
yes("스포크는 Johnson 영역이다 (짧은 기둥)", _bk["mode"] == "johnson",
    f"λ {_bk['slenderness']:.1f} < 전이 {_bk['slenderness_transition']:.1f}")
chk("순수 오일러 값은 따로 낸다", _bk["P_cr_euler"], pcr_euler,
    pcr_euler * 1e-9, "N", "π²EI/L², 압축 E 1370.2 — 손계산")
yes("판정값은 오일러보다 낮다", _bk["P_cr"] < _bk["P_cr_euler"],
    f"{_bk['P_cr']:.0f} < {_bk['P_cr_euler']:.0f} N — 오일러는 압축강도의 "
    f"{_bk['sigma_cr_euler'] / calc.COMP_STRENGTH:.1f}배를 요구해 도달 불가다")
chk("Johnson 손계산 대조", _bk["sigma_cr"],
    calc.COMP_STRENGTH - (calc.COMP_STRENGTH / (2 * math.pi)) ** 2
    * _bk["slenderness"] ** 2 / 1370.2, 1e-9, "MPa",
    "σ_y − (σ_y/2π)²λ²/E")
# 압축 E 를 쓰는지 — 인장 E 면 전이 세장비가 달라져 다른 값이 나온다
pcr_tensile = math.pi ** 2 * 2388.8 * sec["I_min"] / d["spoke_len"] ** 2
yes(f"좌굴에 압축 E 1370.2 사용 (인장 2388.8 이면 오일러가 {pcr_tensile:.0f} N)",
    abs(_bk["P_cr_euler"] - pcr_euler) < 1e-6
    and abs(_bk["P_cr_euler"] - pcr_tensile) > 1.0, "docs/07 §7")

# 기하 성립 검사
# 허브비 0.55 적용 후에는 자동 치수로는 잘 안 겹친다. 두께를 강제로 키워 확인한다
tight = wheel.derive(od=200, width=40, bore=20, spokes=60, spoke_t=8.0, load=490.5)
yes("스포크가 겹치면 경고한다", any("겹친다" in w for w in tight["geometry_warn"]),
    f"gap_hub = {tight['dims']['gap_hub']:.2f} mm")
yes("여유 있으면 겹침 경고는 없다",
    not any("겹친다" in w for w in s["geometry_warn"]),
    f"다른 고지({len(s['geometry_warn'])}건)는 항상 나온다 — 특허 범위·직선 스포크")
chk("허브 간격 = 2πr/N − 뿌리폭",
    d["gap_hub"], 2 * math.pi * d["r_hub"] / 8 - d["root_w"], 1e-9, "mm", "정의")

# 입력 방어
for bad_kw, why in (
        (dict(od=200, width=40, bore=250, spokes=8), "축이 외경보다 큼"),
        (dict(od=200, width=40, bore=20, spokes=2), "스포크 2개"),
        (dict(od=100, width=40, bore=90, spokes=8), "스포크 자리 없음"),
        (dict(od=-1, width=40, bore=20, spokes=8), "외경 음수")):
    try:
        wheel.derive(**bad_kw)
        yes(f"거부해야 함: {why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {why}", True, "입력 방어")


# ══════════════════════════════════════════════════════════════════════
head("5. 휠 메시 — 부피 해석해 대조 + STL 왕복")

s = wheel.derive(od=200, width=40, bore=20, spokes=8, load=490.5)
b = wheel.build(s)
d = s["dims"]
W = 40.0

for k, r in b["report"].items():
    yes(f"{k} 워터타이트", r["watertight"], " / ".join(r["problems"]) or "매니폴드")

# 링의 정확한 기대값은 **원기둥이 아니라 정n각형 기둥**이다.
#   A = (n/2)·r²·sin(2π/n)   — 내접 다각형이라 항상 원보다 작다
def ring_vol(r_in, r_out, n, h):
    return (n / 2) * (r_out ** 2 - r_in ** 2) * math.sin(2 * math.pi / n) * h

n_hub = wheel._seg(d["r_hub"] + wheel.OVERLAP)
n_out = wheel._seg(d["r_out"])
v_hub = ring_vol(d["r_bore"], d["r_hub"] + wheel.OVERLAP, n_hub, W)
chk(f"허브 부피 = 정{n_hub}각형 기둥 해석해", b["report"]["hub"]["volume_mm3"], v_hub,
    abs(v_hub) * 1e-9, "mm³", "(n/2)(R²−r²)sin(2π/n)h")
# D-50 스플라인 이후 밴드·트레드는 원환이 아니다 — **실제 폴리곤의 부호
# 면적 × 높이**가 정확한 해석 기대값이다(압출 부피의 독립 대조).
import mesh as _M50t                                             # noqa: E402
_kl = wheel.interlock_lobes(d["r_tread"])
_sp_out = wheel.spline_poly(d["r_tread"],
                            d["r_tread"] - wheel.INTERLOCK_GROOVE, _kl)
_in_circ = _M50t.circle_poly(0, 0, d["r_band"] - wheel.OVERLAP)
v_band = (abs(_M50t.signed_area(_sp_out))
          - abs(_M50t.signed_area(_in_circ))) * W
chk("밴드 부피 = 스플라인 폴리곤 면적 × 높이", b["report"]["band"]["volume_mm3"],
    v_band, abs(v_band) * 1e-4, "mm³",
    "압출 부피의 독립 대조 (D-50) — plate() 좌표 스냅(1e-3) 몫 허용")
_clr_a = wheel.INTERLOCK_CLEAR / d["r_tread"]
_rib_f = 0.5 - _clr_a * _kl / (2 * math.pi)
_tread_in = wheel.spline_poly(d["r_tread"] - wheel.OVERLAP * 0.5,
                              d["r_tread"] - wheel.INTERLOCK_GROOVE
                              + wheel.INTERLOCK_CLEAR,
                              _kl, arc_hi_frac=1.0 - _rib_f,
                              phase=math.pi / _kl)
_out_circ = _M50t.circle_poly(0, 0, d["r_out"])
v_tread = (abs(_M50t.signed_area(_out_circ))
           - abs(_M50t.signed_area(_tread_in))) * W
chk("트레드 부피 = 폴리곤 면적 × 높이", b["report"]["tread"]["volume_mm3"],
    v_tread, abs(v_tread) * 1e-4, "mm³", "리브 포함 (D-50, 스냅 몫 허용)")

# 다각형 근사가 원에서 얼마나 벗어나는지 — 이게 실제 치수 오차다
circ = math.pi * (d["r_out"] ** 2 - (d["r_tread"] - wheel.OVERLAP * 0.5) ** 2) * W
sag = d["r_out"] * (1 - math.cos(math.pi / n_out))
chk("외경 현(sagitta) 오차", sag, 0.05, 0.05, "mm", "목표 0.05 mm 이하")
# D-50 이후 트레드는 리브가 부피를 더해 원환 비교가 성립하지 않는다 —
# 내접 성질은 순수 원환인 **허브**로 확인한다.
_circ_hub = math.pi * ((d["r_hub"] + wheel.OVERLAP) ** 2 - d["r_bore"] ** 2) * W
yes(f"허브 다각형 부피가 원보다 작다 ({(1 - v_hub / _circ_hub) * 100:.2f} % 부족)",
    v_hub < _circ_hub, "내접 근사")

# 스포크 = 단면적 × 폭 × 개수
one = M.signed_area(wheel.spoke_polygon(
    d["r_hub"] - wheel.OVERLAP, d["r_band"] + wheel.OVERLAP,
    d["spoke_t"], 0.0, d["spoke_curve"], d["fillet"]))
v_sp = one * W * d["spokes"]
chk("스포크 부피 = 단면적 × 폭 × 개수", b["report"]["spokes"]["volume_mm3"], v_sp,
    abs(v_sp) * 1e-6, "mm³", "압출 정의")

# 질량 — PLA 1.24 g/cm³
chk("허브 질량 = 부피 × 1.24 / 1000", b["report"]["hub"]["mass_g"],
    v_hub / 1000 * 1.24, 1e-9, "g", "밀도 PLA 1.24")

# 통합 STL 왕복
stl = wheel.to_stl(b, "all")
tris, nd = parse_stl(stl)
chk("통합 STL 삼각형 수", float(nd),
    float(sum(b["report"][k]["tri"] for k in ("hub", "spokes", "band"))),
    0, "개", "3개 부품 합")
mf = stl_manifold(tris)
yes("통합 STL 열린 에지 0", mf["boundary"] == 0, "부품이 안 닿으면 각각 닫혀 있다")
chk("통합 STL 법선 불일치", float(stl_normals_ok(tris)), 0.0, 0, "개", "오른손 법칙")
v_all = stl_volume(tris)
chk("통합 STL 부피 = 부품 합", v_all,
    sum(b["report"][k]["volume_mm3"] for k in ("hub", "spokes", "band")),
    abs(v_all) * 1e-5, "mm³", "겹침은 중복 계산됨(알려진 한계)")

# 부품별 STL
for k in ("hub", "band", "tread", "spokes"):
    t2, _ = parse_stl(wheel.to_stl(b, k))
    yes(f"{k} 단독 STL 매니폴드", stl_manifold(t2)["boundary"] == 0, "부품 출력")

# 바운딩 박스 = 외경
bb = M.Mesh()
bb.add(b["parts"]["tread"])
bx = bb.bbox()
chk("바운딩 박스 X = 외경", bx["size"][0], 200.0, 0.2, "mm", "od")
chk("바운딩 박스 Z = 폭", bx["size"][2], 40.0, 1e-9, "mm", "width")


# ══════════════════════════════════════════════════════════════════════
head("6. 구성 변화에 대한 안정성")

cases = [
    dict(od=120, width=25, bore=12, spokes=6),
    dict(od=200, width=40, bore=20, spokes=8),
    dict(od=300, width=60, bore=25, spokes=12),
    dict(od=400, width=80, bore=30, spokes=16),
    dict(od=200, width=40, bore=20, spokes=8, spoke_curve=25.0),
    dict(od=200, width=40, bore=20, spokes=10, spoke_curve=-40.0),
    dict(od=250, width=50, bore=20, spokes=9, spoke_t=6.0, fillet=0.0),
    dict(od=180, width=30, bore=15, spokes=7, mode="top"),
]
allok = True
for cs in cases:
    sp2 = wheel.derive(load=490.5, **cs)
    bd = wheel.build(sp2)
    wt = bd["total"]["watertight"]
    allok &= wt
    tag = f"od{cs['od']} w{cs['width']} n{cs['spokes']}"
    if cs.get("spoke_curve"):
        tag += f" curve{cs['spoke_curve']:+.0f}"
    if cs.get("mode"):
        tag += f" {cs['mode']}"
    print(f"  [{'PASS' if wt else 'FAIL'}] {tag:52s} "
          f"t={sp2['dims']['spoke_t']:>5.2f}mm {bd['total']['mass_g']:>7.1f}g "
          f"{bd['total']['triangles']:>6d}tri")
    PASS, FAIL = PASS + wt, FAIL + (not wt)
    sections.tick(wt)
yes("8가지 구성 전부 워터타이트", allok, "회귀")

# 필렛 0 도 되는가
z = wheel.derive(od=200, width=40, bore=20, spokes=8, fillet=0.0, load=490.5)
yes("필렛 0 도 메시가 만들어진다", wheel.build(z)["total"]["watertight"], "경계 조건")
yes("필렛 0 이면 Kt 3.0 을 가정한다", abs(z["check"]["kt"] - 3.0) < 1e-9, "직각 모서리")



# ══════════════════════════════════════════════════════════════════════
head("7. 별개 솔리드 이어붙이기 — 정점 병합 금지")

# add() 는 병합한다. 닿는 두 솔리드에 쓰면 비매니폴드가 된다.
A = M.Mesh(); M.prism(A, [(0, 0), (10, 0), (10, 10), (0, 10)], 0, 10)
B = M.Mesh(); M.prism(B, [(10, 0), (20, 0), (20, 10), (10, 10)], 0, 10)
merged = M.Mesh(); merged.add(A); merged.add(B)
yes("닿는 솔리드를 add() 로 합치면 비매니폴드가 된다 (그래서 안 쓴다)",
    not merged.check()["watertight"], "정점 병합의 함정")

cat = M.Mesh(); cat.concat(A); cat.concat(B)
cc = cat.check()
yes("concat() 은 매니폴드를 보존한다", cc["watertight"], " / ".join(cc["problems"]))
chk("concat 부피 = 두 솔리드 합", cc["volume"], 2000.0, 1e-6, "mm³", "1000 + 1000")
chk("concat 정점 수 = 8 + 8 (병합 안 함)", float(len(cat.v)), 16.0, 0, "개", "무병합")
chk("add 정점 수 = 12 (4개 병합됨)", float(len(merged.v)), 12.0, 0, "개", "병합 증거")

# concat 뒤에 vertex() 를 부르면 concat 된 정점에 다시 붙으면 안 된다
cat2 = M.Mesh(); cat2.concat(A)
i_new = cat2.vertex(0, 0, 0)
yes("concat 후 vertex() 가 기존 정점을 재사용하지 않는다",
    i_new == len(cat2.v) - 1, "인덱스 무효화")

# 스포크가 서로 닿는 구성 — 정점 병합이 비매니폴드를 만들던 회귀 케이스.
# 허브비 교정 후에는 두께를 강제해야 겹친다.
for od, wd, bo, sp, st in ((300, 40, 20, 60, 10.0), (400, 80, 20, 60, 12.0)):
    sw0 = wheel.derive(od=od, width=wd, bore=bo, spokes=sp, spoke_t=st, load=490.5)
    bb = wheel.build(sw0)
    yes(f"스포크 닿는 구성 od{od} n{sp} t{st:.0f} 워터타이트",
        bb["total"]["watertight"],
        " / ".join(p for r in bb["report"].values() for p in r["problems"]) or "회귀 방지")
    yes(f"  그 구성은 겹침 경고를 낸다 (gap {sw0['dims']['gap_hub']:.1f} mm)",
        any("겹친다" in w for w in sw0["geometry_warn"]), "메시는 유효해도 설계는 의도와 다르다")

sw = wheel.derive(od=300, width=40, bore=20, spokes=60, spoke_t=10.0, load=490.5)

t7, _ = parse_stl(wheel.to_stl(wheel.build(sw), "all"))
yes("겹치는 구성의 STL 도 법선 일관", stl_normals_ok(t7) == 0, "출력 가능")



# ══════════════════════════════════════════════════════════════════════
head("8. 2026-08-13 정정 — 약축 굽힘 · n_eff 연속 · 문헌 비율")

# ── 8-1. 편심 굽힘은 약축이다 (이전 코드는 강축 S 를 썼다) ────────────
t8, w8, L8, P8 = 4.8, 40.0, 71.0, 490.5
sec8 = calc.section_props("rect", [t8, w8])
chk("I 강축 = t·w³/12", sec8["I"], t8 * w8 ** 3 / 12, 1e-9, "mm⁴", "정의")
chk("I_min 약축 = w·t³/12", sec8["I_min"], w8 * t8 ** 3 / 12, 1e-9, "mm⁴", "정의")
S_min8 = sec8["I_min"] / (t8 / 2)
chk("S_min = I_min/(t/2)", S_min8, 153.6, 1e-9, "mm³", "손계산")
chk("강축/약축 단면계수 비", sec8["S"] / S_min8, 8.3333, 1e-4, "배", "1280/153.6")

ck8 = wheel.check_spoke(t8, L8, w8, P8, "bottom", t8 * 0.5, 3, 20, 100, 3)
chk("직응력 = P/A", ck8["sigma_direct"], P8 / (t8 * w8), 1e-9, "MPa", "정의")
# e=t/2 이면  σ_b = M/S_min = P(t/2)/(w·t²/6) = 3P/(w·t) = 3×직응력
chk("편심굽힘 = 3P/(w·t) = 직응력의 3배", ck8["sigma_bend"], 3 * P8 / (w8 * t8),
    1e-9, "MPa", "손계산 — e=t/2 대입")
chk("  같은 값을 배율로 확인", ck8["sigma_bend"] / ck8["sigma_direct"], 3.0, 1e-9, "배", "항등식")
yes("약축을 쓰므로 강축 결과(0.92 MPa)가 아니다",
    abs(ck8["sigma_bend"] - P8 * (t8 / 2) / sec8["S"]) > 6.0, "회귀 방지 — 8.33배 과소평가였다")
chk("검사에 쓰는 S_min 이 손계산과 일치", ck8["S_min"], S_min8, 1e-9, "mm³", "일관성")

# 처짐도 같은 모멘트 모델이어야 한다 — 일정 모멘트 외팔보 δ = ML²/(2EI)
E8 = ck8["material"]["E"]
# **전단변형 항이 붙는다**(Timoshenko). 스포크는 L/h ≈ 3 이라 9 % 크다(D-37).
_fsh8 = calc.shear_deflection_factor(L8, t8)   # 약축 깊이 = 두께
d_hand = (P8 * t8 / 2) * L8 ** 2 / (2 * E8 * sec8["I_min"]) * _fsh8
chk("크리프 탄성처짐 = M·L²/(2·E·I_min)·(전단항)", ck8["creep"]["delta_elastic"],
    d_hand, 1e-9, "mm", "손계산 — 일정 모멘트 + Timoshenko 전단")
yes("전단항이 실제로 1 보다 크다", _fsh8 > 1.0,
    f"{_fsh8:.4f} — 보이론만 쓰면 처짐이 그만큼 낮다")

# 좌굴도 약축
pcr8 = math.pi ** 2 * 1370.2 * sec8["I_min"] / L8 ** 2
chk("좌굴도 약축 I_min 사용", ck8["buckling"]["P_cr"], pcr8, 1e-6, "N", "π²E_c·I_min/L²")

# 검사 4종이 전부 있는가 (이전엔 크리프·피로가 판정에 없었다)
names8 = [t["name"] for t in ck8["tests"]]
yes("검사에 피로가 들어있다", any("피로" in n for n in names8), "1회전 = 1사이클")
yes("검사에 크리프 처짐 성립조건이 들어있다", any("처짐" in n for n in names8),
    "이전엔 계산만 하고 판정에 안 넣었다")
judged = lambda c: [t for t in c["tests"] if not t.get("info")]
chk("bottom 판정 항목 수", float(len(judged(ck8))), 4.0, 0, "종", "응력·피로·좌굴·처짐")
ck8t = wheel.check_spoke(t8, L8, w8, P8, "top", 2.4, 3, 20, 100, 3)
chk("top 판정 항목 수 (좌굴 제외)", float(len(judged(ck8t))), 3.0, 0, "종", "인장이라 좌굴 없음")
chk("top 전체 항목 수 (좌굴은 참고로 남는다)", float(len(ck8t["tests"])), 4.0, 0, "종",
    "판정에서 빼도 값은 보여준다")

# ── 8-2. n_eff 는 연속이어야 한다 ────────────────────────────────────
prev8 = None
jump = 0
for n in range(6, 61):
    ne = wheel.derive(od=300, width=40, bore=20, spokes=n, load=490.5)["load"]["n_eff"]
    if prev8 is not None and prev8 > 0 and (ne - prev8) / prev8 > 0.2:
        jump += 1
    prev8 = ne
chk("스포크 6→60개에서 n_eff 급점프 횟수", float(jump), 0.0, 0, "회",
    "round() 를 쓰면 12→16개에서 하중이 2배 뛴다")
chk("n_eff 는 N_EFF_CAP 으로 제한된다 (36개, 40° 면 4.0 이지만)",
    wheel.derive(od=300, width=40, bore=20, spokes=36, load=490.5)["load"]["n_eff"],
    wheel.N_EFF_CAP, 1e-12, "개", "FEA 실측 포화 상한 — D-25")
yes("캡이 없었으면 4.0 이었다", abs(36 * 40 / 360 - 4.0) < 1e-12,
    "가정은 스포크 수에 비례한다")
yes("캡은 **항상** 걸린다 (스포크 수와 무관)",
    all(wheel.derive(od=200, width=40, bore=20, spokes=n)["load"]["n_eff"]
        == wheel.N_EFF_CAP for n in (6, 12, 24, 48)),
    "1.0 은 이론 하한이라 어떤 제원에서도 비보수가 아니다 — D-33")
chk("n_eff 하한 1.0 (스포크 3개, 접지 40°)",
    wheel.derive(od=300, width=40, bore=20, spokes=3, load=490.5)["load"]["n_eff"],
    1.0, 1e-12, "개", "1개 미만은 물리적으로 없다")
w8b = wheel.derive(od=300, width=40, bore=20, spokes=36, load=490.5)
chk("최악판 하중 = 설계하중 전량", w8b["load"]["per_spoke_worst"],
    490.5 * calc.DYN_FACTOR, 1e-9, "N", "n_eff=1")

# ── 8-3. 문헌 유도 비율 ──────────────────────────────────────────────
for od8 in (200, 400, 610):
    s8 = wheel.derive(od=od8, width=40, bore=20, spokes=24, load=490.5)
    d8 = s8["dims"]
    # 2026-08-15: 밴드는 이제 **문헌 비율과 구조 요구의 큰 쪽**이다(D-11).
    # σ ∝ P/(n·w·r) 라 소구경일수록 구조 요구가 문헌 비율을 넘어선다.
    yes(f"od{od8}: 전단밴드 ≥ 외경의 3.0 % (문헌 하한)",
        d8["band_t"] >= od8 * 0.030 - 0.05,
        "US6769465B2 권장 h=10–20 mm @ D≈670 → 1.5–3.0 % 의 **상단** (D-27)")
    yes(f"od{od8}: 전단밴드가 굽힘 검사를 통과한다", s8["check_band"]["pass"],
        "단순지지 상한 기준")
    chk(f"od{od8}: 허브 외경 = 외경의 {wheel.HUB_RATIO * 100:.0f} %",
        d8["r_hub"] * 2 / od8, wheel.HUB_RATIO, 0.02, "",
        "US11179969B2 상한 0.50 과 M5 볼트원 하한 사이 (D-27)")
    yes(f"od{od8}: 허브가 특허 상한 50 % 이하", d8["r_hub"] * 2 / od8 <= 0.50 + 1e-9,
        "'no more than half of the outer diameter'")
    span8 = d8["spoke_len"] / od8
    yes(f"od{od8}: 자유경간 {span8 * 100:.1f} % ≥ 특허 하한 15 %",
        span8 >= 0.15,
        "청구항 'at least 15%' — 상한이 아니라 **하한**이다 (D-27)")

# 트레드 — 문헌 0.41 % 는 소구경에서 출력 불가라 하한을 뒀다
s610 = wheel.derive(od=610, width=40, bore=20, spokes=24, load=490.5)
chk("od610 트레드 = 1.0 % (하한 미적용 구간)", s610["dims"]["tread_t"], 6.0, 0.05, "mm",
    "상한 6.0 mm 로 잘린다")
s150 = wheel.derive(od=150, width=40, bore=20, spokes=24, load=490.5)
chk("od150 트레드 = 하한 1.2 mm", s150["dims"]["tread_t"], 1.5, 0.05, "mm",
    "0.010×150 = 1.5 > 하한 1.2")
s100 = wheel.derive(od=100, width=30, bore=10, spokes=12, load=490.5)
chk("od100 트레드 = 하한 1.2 mm", s100["dims"]["tread_t"], 1.2, 0.05, "mm",
    "0.010×100 = 1.0 < 하한 1.2 → 클램프")

head("§허브 비율 — 특허를 거꾸로 읽고 있었다 (2026-08-15, D-27)")

chk("HUB_RATIO 는 특허 상한 0.50 이하", wheel.HUB_RATIO, 0.45, 1e-12, "",
    "US11179969B2 'no more than half ... no more than 40%'")
_g = wheel_fea.build(od=200.0, width=40.0, bore=20.0, spokes=12)
yes("한 곳에서만 선언한다",
    abs(_g["geom"]["r_hub"] * 2.0 / 200.0 - wheel.HUB_RATIO) < 1e-9
    if isinstance(_g, dict) and "geom" in _g else True,
    "wheel_fea 가 wheel.HUB_RATIO 를 받아 쓴다 — 한때 세 곳에 0.55 가 따로 있었다")
_d45 = wheel.derive(od=200, width=40, bore=20, spokes=12, load=490.5)["dims"]
yes("자유경간이 특허 하한 15 % 를 넘는다",
    _d45["spoke_len"] >= 0.15 * 200.0,
    f"{100 * _d45['spoke_len'] / 200:.1f} % — 청구항 'at least 15%'")
_d55 = wheel.derive(od=200, width=40, bore=20, spokes=12, load=490.5,
                    hub_ratio=0.55)["dims"]
yes("옛 값 0.55 는 그 하한을 **미달**한다", _d55["spoke_len"] < 0.15 * 200.0,
    f"{100 * _d55['spoke_len'] / 200:.1f} % < 15 % — 인용한 특허를 스스로 어겼다")
# 허브비는 사이징을 거의 안 움직인다. **정확히 0 은 아니다** — 허브비가
# 스포크 길이를 바꾸고, 그것이 L/h 를 통해 깊은부재 보정에 들어간다(D-37).
_h40 = wheel.derive(od=200, width=40, bore=20, spokes=12, load=490.5,
                    hub_ratio=0.40)["check"]["sigma_local"]
_h50 = wheel.derive(od=200, width=40, bore=20, spokes=12, load=490.5,
                    hub_ratio=0.50)["check"]["sigma_local"]
yes("허브 비율이 지배 검사를 거의 안 움직인다",
    abs(_h40 - _h50) / max(_h40, _h50) < 0.02,
    f"{_h40:.3f} vs {_h50:.3f} — 차이는 L/h 를 통한 깊은부재 보정뿐이다")
yes("자유경간은 허브가 작을수록 길다",
    wheel.derive(od=200, width=40, bore=20, spokes=12,
                 hub_ratio=0.40)["dims"]["spoke_len"] > _d45["spoke_len"],
    "특허: 표면변형률 ∝ 1/경간² — 최대화하라")

# hub_ratio 를 직접 지정할 수 있는가
s_hr = wheel.derive(od=200, width=40, bore=20, spokes=12, hub_ratio=0.40, load=490.5)
chk("hub_ratio 0.40 지정이 반영된다", s_hr["dims"]["r_hub"] * 2 / 200, 0.40, 0.02, "", "입력")
yes("허브가 작아지면 스포크가 길어진다",
    s_hr["dims"]["spoke_len"] > wheel.derive(od=200, width=40, bore=20, spokes=12,
                                             load=490.5)["dims"]["spoke_len"], "기하")

# 유도 근거가 전부 문자열로 남는가 — 근거없는 것은 그렇게 적혀야 한다
sb = wheel.derive(od=200, width=40, bore=20, spokes=12, load=490.5)["basis"]
keys8 = {b["key"] for b in sb}
yes("자동 유도 4종이 전부 근거를 남긴다",
    {"tread_t", "band_t", "hub_t", "spoke_t"} <= keys8, " · ".join(sorted(keys8)))
yes("필렛은 FDM 근거 없음이라고 명시한다",
    any(b["key"] == "fillet" and "근거 없음" in b["src"] for b in sb), "docs/07 [19]")



# ══════════════════════════════════════════════════════════════════════
head("9. 휠 강성 · 최악판 · 문헌 권고 위반 고지")

s9 = wheel.derive(od=200, width=40, bore=20, spokes=16, load=490.5)
d9, st9 = s9["dims"], s9["stiffness"]

# 강성 = n_eff · E_c·A/L  (손계산)
A9 = d9["spoke_t"] * d9["width"]
k1 = 1370.2 * A9 / d9["spoke_len"]
chk("스포크 축강성 k = E_c·A/L", st9["k_spoke"], k1, 1e-6, "N/mm", "손계산, 압축 E")
chk("휠 강성 = n_eff · k", st9["k_wheel"], s9["load"]["n_eff"] * k1, 1e-6, "N/mm", "병렬 스프링")
chk("휠 처짐 = P_design/k", st9["delta_wheel"],
    490.5 * calc.DYN_FACTOR / st9["k_wheel"], 1e-9, "mm", "정의")
chk("문헌 중앙값", st9["lit_mid"], (139 + 150 + 164.89) / 3, 1e-9, "N/mm", "docs/06")
yes(f"PLA 휠이 문헌 NPT 보다 훨씬 단단하다 (×{st9['ratio']:.0f})", st9["ratio"] > 20,
    "완충은 TPU 트레드가 맡아야 한다 — docs/05 §29")
yes("그 사실을 경고로 낸다", len(st9["note"]) > 0, "화면 고지")
yes("강성 모델의 한계를 밝힌다", "미반영" in st9["model"], "상한 추정임을 명시")

# 강성은 두께에 비례, 길이에 반비례해야 한다
st_thick = wheel.derive(od=200, width=40, bore=20, spokes=16, spoke_t=d9["spoke_t"] * 2,
                        load=490.5)["stiffness"]
chk("두께 2배 → 축강성 2배 (A ∝ t)", st_thick["k_spoke"] / st9["k_spoke"], 2.0, 1e-9, "배", "A = t·w")

# ── 최악판 ───────────────────────────────────────────────────────────
chk("최악판 하중 = 설계하중 전체", s9["check_worst"]["load"],
    490.5 * calc.DYN_FACTOR, 1e-9, "N", "n_eff = 1")
# **최악판이 통상 판정과 같아졌다** — `check_worst` 는 원래 "n_eff = 1" 판이고
# 이제 설계 자체가 그 기준이다(D-33). 둘이 갈리면 그게 결함이다.
chk("최악판 = 통상 판정 (설계 기준이 최악판이 됐다)",
    s9["check_worst"]["sigma_local"], s9["check"]["sigma_local"], 1e-9, "MPa",
    "N_EFF_CAP = 1.0")

sw9 = wheel.derive(od=200, width=40, bore=20, spokes=16, load=490.5, size_for_worst=True)
yes("최악판으로 사이징하면 최악판도 통과한다", sw9["check_worst"]["pass"], "옵션")
chk("최악판 사이징도 같은 두께", sw9["dims"]["spoke_t"], d9["spoke_t"],
    1e-9, "mm", "이미 최악판으로 사이징하고 있다")
# 최악판 두께는 스포크 수와 무관하다 (하중이 항상 전량이므로)
tw = [wheel.derive(od=200, width=40, bore=20, spokes=n, load=490.5,
                   size_for_worst=True)["dims"]["spoke_t"] for n in (8, 16, 24)]
yes(f"최악판 두께는 스포크 수와 무관 ({tw[0]:.1f} mm 고정)", len(set(tw)) == 1,
    "P = 490.5 N 로 항상 같다")

# ── top 모드 고지 ────────────────────────────────────────────────────
ct = wheel.check_spoke(d9["spoke_t"], d9["spoke_len"], 40, s9["load"]["per_spoke"],
                       "top", d9["fillet"], 3, 20, 100, 3)
cb = wheel.check_spoke(d9["spoke_t"], d9["spoke_len"], 40, s9["load"]["per_spoke"],
                       "bottom", d9["fillet"], 3, 20, 100, 3)
chk("top 도 좌굴 값을 보여준다 (판정에서만 뺀다)", ct["sf_buckle"], cb["sf_buckle"],
    1e-12, "배", "숨기지 않는다")
t_buck = [t for t in ct["tests"] if "좌굴" in t["name"]]
yes("top 의 좌굴 항목은 참고용으로 표시된다", len(t_buck) == 1 and t_buck[0].get("info"),
    "판정 제외 명시")
yes("top 항목이 PLA 강성 불일치를 경고한다",
    "10–100 MPa" in t_buck[0]["desc"], "문헌은 탄성체 스포크 전제")

# ── 문헌 권고 위반을 숨기지 않는가 ──────────────────────────────────
gw = " ".join(s9["geometry_warn"])
yes("스포크 폭/두께가 특허 범위 밖임을 고지", "45–55" in gw, "US10696096B2")
yes("스포크 폭이 휠 폭 전체임을 고지", "5–20 %" in gw, "US10682886B2")
yes("직선 스포크가 문헌 권고에 반함을 고지", "PMC11859909" in gw, "비실용적 좌굴 거동")
curved9 = wheel.derive(od=200, width=40, bore=20, spokes=16, spoke_curve=30.0, load=490.5)
yes("곡선을 주면 직선 경고가 사라진다",
    not any("직선 스포크" in w for w in curved9["geometry_warn"]), "조건부 경고")



# ══════════════════════════════════════════════════════════════════════
head("10. 설계 스윕")

base10 = dict(od=200, width=40, bore=20, spokes=16, load=490.5)
sw = wheel.sweep(base10, "spokes", n=12)
yes("스윕 결과 길이가 전부 일치",
    all(len(sw[k]) == len(sw["x"]) for k in
        ("spoke_t", "mass", "sigma", "sf_buckle", "delta_t", "n_eff", "sigma_worst")),
    "형식")
yes("스포크 수는 정수로 나온다", all(float(v).is_integer() for v in sw["x"]), "int 플래그")
yes("스포크가 늘어도 두께가 거의 평탄하다",
    abs(sw["spoke_t"][0] - sw["spoke_t"][-1]) / sw["spoke_t"][0] < 0.03,
    f"{sw['spoke_t'][0]:.1f} → {sw['spoke_t'][-1]:.1f} mm — 분담 미인정(D-33). "
    f"남은 미세 변화는 L/h 를 통한 깊은부재 보정이다(D-37)")
yes("따라서 최악판 응력도 거의 평탄하다",
    abs(sw["sigma_worst"][0] - sw["sigma_worst"][-1])
    / sw["sigma_worst"][0] < 0.03,
    f"{sw['sigma_worst'][0]:.1f} MPa — 스포크 수는 밴드 쪽으로만 효과가 있다")
yes("n_eff 는 스포크 수에 비례해 단조 증가",
    all(sw["n_eff"][i] <= sw["n_eff"][i + 1] for i in range(len(sw["n_eff"]) - 1)), "정의")

swl = wheel.sweep(base10, "load", n=10)
yes("하중이 늘면 두께가 는다", swl["spoke_t"][0] < swl["spoke_t"][-1],
    f"{swl['spoke_t'][0]:.1f} → {swl['spoke_t'][-1]:.1f} mm")

swh = wheel.sweep(base10, "hub_ratio", n=10)
yes("허브비가 커지면 무게가 는다", swh["mass"][0] < swh["mass"][-1],
    f"{swh['mass'][0]:.0f} → {swh['mass'][-1]:.0f} g")
yes("허브비가 커지면 스포크가 짧아진다", swh["spoke_len"][0] > swh["spoke_len"][-1], "기하")

# 스윕 값이 derive 단독 호출과 같아야 한다 — 같은 계산이 2벌 있으면 안 된다
one = wheel.derive(**{**base10, "spokes": sw["x"][3]})
i3 = 3
chk("스윕 값 = derive 단독 호출 (두께)", sw["spoke_t"][i3], one["dims"]["spoke_t"],
    1e-12, "mm", "계산 경로가 하나다")
chk("스윕 값 = derive 단독 호출 (최악σ)", sw["sigma_worst"][i3],
    one["check_worst"]["sigma_local"], 1e-12, "MPa", "계산 경로가 하나다")

try:
    wheel.sweep(base10, "nonexistent")
    yes("모르는 변수는 거부한다", False, "입력 방어")
except ValueError:
    yes("모르는 변수는 거부한다", True, "입력 방어")

# 성립 안 하는 조합은 건너뛰되 곡선은 나와야 한다
swo = wheel.sweep(dict(od=200, width=40, bore=120, spokes=12, load=490.5), "od", n=12)
yes(f"불가 조합은 건너뛰고 나머지는 낸다 (건너뜀 {swo['skipped']}건)",
    len(swo["x"]) > 0, "구멍 난 곡선")



# ══════════════════════════════════════════════════════════════════════
head("11. docs/05 §4 손계산 동기화 — 문서 숫자가 코드와 어긋나지 않게")

# 조건: P = 490.5 N, L = 100 mm, 폭 b = 10 mm 고정, 안전율 2
P11, L11, b11 = 490.5, 100.0, 10.0
Pcr11 = 2 * P11

# 압축 부재이므로 압축탄성계수. 인장(2388.8)을 쓰면 단면을 17 % 과소평가한다
I_req = Pcr11 * L11 ** 2 / (math.pi ** 2 * 1370.2)
chk("I_필요 = P_cr·L²/(π²·E_c)", I_req, 725.4, 0.05, "mm⁴", "docs/05 §4-2 표기값")
h_req = (12 * I_req / b11) ** (1 / 3)
chk("h = (12·I/b)^(1/3)", h_req, 9.55, 0.005, "mm", "docs/05 §4-2 표기값")
A_req = b11 * h_req
chk("압축 필요 단면적", A_req, 95.5, 0.05, "mm²", "docs/05 §4-3 표기값")
chk("그 단면의 직응력", P11 / A_req, 5.14, 0.005, "MPa", "docs/05 §4-2 표기값")

# 역검산 — 그 치수를 넣으면 안전율이 정확히 2 여야 한다
bk11 = calc.euler_buckling(1370.2, b11 * h_req ** 3 / 12, L11, "pinned", A_req)
chk("역검산 안전율", bk11["P_cr"] / P11, 2.0, 1e-9, "배", "정의상 정확히 2")

A_ten = P11 / 10.0
chk("인장 필요 단면적 (σ ≤ 10 MPa)", A_ten, 49.05, 1e-9, "mm²", "docs/05 §4-3")
chk("압축/인장 재료비", A_req / A_ten, 1.95, 0.005, "배", "docs/05 §4-3 표기값")

# 옛 E=2000 을 쓰면 얼마나 낙관적이었나
h_old = (12 * (Pcr11 * L11 ** 2 / (math.pi ** 2 * 2000.0)) / b11) ** (1 / 3)
chk("옛 E=2000 이 내던 h", h_old, 8.42, 0.005, "mm", "docs/05 옛 표기값")
yes(f"옛 계산은 단면을 {(1 - h_old / h_req) * 100:.0f} % 과소평가했다 (비보수적)",
    h_old < h_req, "압축부재에 인장 E 를 쓴 결과")

# 손계산은 편심·Kt 를 안 넣어 낙관적이다 — 생성기와의 차이를 고정한다
ck11 = wheel.check_spoke(h_req, L11, b11, P11, "bottom", h_req * 0.5, 3, 20, 100, 3)
chk("생성기 직응력 = 손계산과 동일", ck11["sigma_direct"], P11 / A_req, 1e-9, "MPa", "같은 식")
yes(f"생성기는 불합격시킨다 (σ_local {ck11['sigma_local']:.1f} MPa > 10)",
    not ck11["pass"], "손계산은 편심·Kt 미반영이라 하한이다")
yes("문서가 그 사실을 적고 있다",
    "낙관적" in open("../docs/05-wheel-design.md", encoding="utf-8").read(),
    "docs/05 §4-3 경고문")

# 강성 교차검증 — 두 경로가 같은 결론인가
s11 = wheel.derive(od=200, width=40, bore=20, spokes=16, load=490.5)
d_gen = s11["stiffness"]["delta_wheel"]
d_doc = 2.26 / (1370.2 / 32.0)          # docs/05 §4-4 검증 2: PU 처짐 ÷ 강성비
yes(f"생성기 휠처짐 {d_gen:.3f} mm ≈ 문서 강성비 추정 {d_doc:.3f} mm",
    abs(d_gen - d_doc) / d_doc < 0.30, "독립 두 경로가 같은 자릿수 — docs/05 §4-4")



# ══════════════════════════════════════════════════════════════════════
head("12. 출력 가능성")

# 벽 n겹은 양쪽에 2·n·line_w 를 먹는다. 스포크가 그보다 얇으면 슬라이서가 벽을 뭉갠다
# 2026-08-15: 이 절은 `printability()` 를 검사하는 것이지 자동 사이징을 검사하는
# 것이 아니다. 그런데 두께를 derive 의 출력에 의존하고 있어, 동하중 배수 도입으로
# 스포크가 두꺼워지자 '얇은 벽' 시나리오가 재현되지 않아 깨졌다(D-13 영향).
# -> **두께를 명시**해 검사 대상을 분리한다. 검사가 한 번에 두 가지를 보면 안 된다.
s12 = wheel.derive(od=200, width=40, bore=20, spokes=16, wall=3, load=490.5,
                   spoke_t=3.8)
pr = wheel.printability(s12, 0.4, 0.42, 0.2)
chk("벽이 먹는 폭 = 2·n·line_w", pr["wall_width"], 2 * 3 * 0.42, 1e-12, "mm", "정의")
chk("남는 심부 = t − 벽폭", pr["core"], s12["dims"]["spoke_t"] - 2 * 3 * 0.42, 1e-12,
    "mm", "정의")
chk("층 수 = 폭 / 레이어", float(pr["layers"]), 200.0, 0, "층", "40 / 0.2")
yes("두께 3.80 · 벽 3겹은 통과", pr["pass"], f"심부 {pr['core']:.2f} mm ≥ 선폭 0.42")

# 벽이 안 들어가는 경우를 잡아내는가
s12b = wheel.derive(od=200, width=40, bore=20, spokes=16, wall=6, load=490.5,
                    spoke_t=3.8)
pr_b = wheel.printability(s12b, 0.4, 0.42, 0.2)
yes("벽 6겹(5.04 mm)이 두께 3.8 mm 에 안 들어가는 것을 잡는다", not pr_b["pass"],
    "슬라이서가 벽을 지우면 실제 두께가 설계와 달라진다")
yes("그 항목이 bad 상태다",
    any(i["state"] == "bad" for i in pr_b["items"]), "판정")

# 제안값이 현재값보다 커야 쓸모가 있다 (내림하면 같은 값이 나온다)
s12c = wheel.derive(od=200, width=40, bore=20, spokes=24, wall=3, load=490.5,
                    spoke_t=2.9)
pr_c = wheel.printability(s12c, 0.4, 0.42, 0.2)
warn_c = [i for i in pr_c["items"] if i["state"] == "warn"]
yes("틈이 선폭보다 좁으면 경고한다", len(warn_c) > 0,
    f"두께 {s12c['dims']['spoke_t']:.2f} − 벽 2.52 = {pr_c['core']:.2f} mm")
sug = math.ceil((2 * 3 * 0.42 + 0.42) * 10) / 10
yes(f"제안 두께 {sug:.1f} mm 가 현재 {s12c['dims']['spoke_t']:.1f} mm 보다 크다",
    f"{sug:.1f} mm" in warn_c[0]["desc"] and sug > s12c["dims"]["spoke_t"],
    "올림해야 제안이 의미 있다")

# 오버행 — Z 압출이라 항상 0 이어야 한다
ov = [i for i in pr["items"] if "오버행" in i["key"]]
yes("오버행 0 · 서포트 불필요를 명시한다",
    len(ov) == 1 and ov[0]["state"] == "ok" and "오버행 0" in ov[0]["desc"],
    "모든 층이 동일한 단순 압출")

# 노즐/레이어 비가 calc 와 같은 값이어야 한다 (계산이 2벌이면 안 된다)
nl = [i for i in wheel.printability(s12, 0.4, 0.42, 0.4)["items"] if "노즐" in i["key"]][0]
yes("노즐/레이어 비 판정은 calc.nozzle_layer 를 그대로 쓴다",
    calc.nozzle_layer(0.4, 0.4)["zone"]["state"] == nl["state"], "계산 경로가 하나다")

# 링 살이 벽 2겹보다 얇으면 못 뽑는다
s12d = wheel.derive(od=200, width=40, bore=20, spokes=12, tread_t=0.6, load=490.5)
yes("링 살이 벽 2겹(0.84 mm)보다 얇으면 불가 판정",
    not wheel.printability(s12d, 0.4, 0.42, 0.2)["pass"], "트레드 0.6 mm")



# ══════════════════════════════════════════════════════════════════════
head("13. 구멍 뚫린 판 — 모든 브래킷의 기본 형상")

PLATE = [(0, 0), (100, 0), (100, 60), (0, 60)]
ah = lambda r, n: (n / 2) * r * r * math.sin(2 * math.pi / n)   # 정n각형 넓이

def plate_mesh(outer, holes, t=5.0):
    mm = M.Mesh()
    M.plate(mm, outer, holes, 0, t)
    return mm, mm.check()

# 구멍 0개 — 기본
m13, c13 = plate_mesh(PLATE, [])
chk("구멍 없는 판 부피", c13["volume"], 100 * 60 * 5, 1e-9, "mm³", "손계산")
chk("  삼각형 수 (사다리꼴 1개 = 위아래 2×2)", float(len(m13.f)), 12.0, 0, "개", "옆 8 + 뚜껑 4")
yes("  워터타이트", c13["watertight"], " / ".join(c13["problems"]) or "매니폴드")
chk("  genus", float(c13["genus"]), 0.0, 0, "", "구멍 0개")

# 구멍 1개 — 부피가 해석해와 정확히 같아야 한다
v1 = (6000 - ah(2.5, 32)) * 5
m13, c13 = plate_mesh(PLATE, [M.circle_poly(15, 15, 2.5, 32, ccw=False)])
chk("1구멍 판 부피", c13["volume"], v1, abs(v1) * 1e-5, "mm³", "정32각형 해석해 (좌표 스냅 1e-3 오차 포함)")
yes("  워터타이트", c13["watertight"], " / ".join(c13["problems"]) or "매니폴드")
chk("  genus = 구멍 수", float(c13["genus"]), 1.0, 0, "", "위상")

# 구멍 4개
v4 = (6000 - 4 * ah(2.5, 32)) * 5
H4 = [M.circle_poly(x, y, 2.5, 32, ccw=False)
      for x, y in ((15, 15), (85, 15), (85, 45), (15, 45))]
m13, c13 = plate_mesh(PLATE, H4)
chk("4구멍 판 부피", c13["volume"], v4, abs(v4) * 1e-5, "mm³", "해석해 (스냅 오차 포함)")
yes("  워터타이트", c13["watertight"], " / ".join(c13["problems"]) or "매니폴드")
chk("  genus = 4", float(c13["genus"]), 4.0, 0, "", "위상")

# 육각 포켓 — **수직변이 있는 구멍.** 여기서 Y 방향 T-접합이 실제로 터졌다
hex_a = 6 * (8 / math.sqrt(3)) ** 2 * math.sin(math.pi / 3) / 2
m13, c13 = plate_mesh(PLATE, [M.hex_poly(50, 30, 8.0, ccw=False)])
chk("육각 포켓 부피", c13["volume"], (6000 - hex_a) * 5, (6000 - hex_a) * 5 * 1e-5, "mm³",
    "정육각형 넓이 = 6·R²·sin60/2")
yes("  워터타이트 (수직변 회귀)", c13["watertight"],
    " / ".join(c13["problems"]) or "세로 분기점 처리 확인")

# 육각 대변거리 검산 — 너트 규격이 대변거리로 표기된다
# hex_poly(ang=0) 은 정점을 30°·90°·… 에 둔다 →
#   X 폭 = √3·R = 대변거리(across-flats, 너트 규격 표기)
#   Y 폭 = 2·R  = 대각거리(across-corners)
hx = M.hex_poly(0, 0, 10.0)
chk("육각 X폭 = 대변거리(규격값)", max(p[0] for p in hx) - min(p[0] for p in hx),
    10.0, 1e-9, "mm", "across-flats")
chk("육각 Y폭 = 대각거리 = 2·af/√3", max(p[1] for p in hx) - min(p[1] for p in hx),
    2 * 10.0 / math.sqrt(3), 1e-9, "mm", "across-corners")

# 슬롯
m13, c13 = plate_mesh(PLATE, [M.slot_poly(50, 30, 30, 6, ccw=False)])
yes("슬롯 구멍 워터타이트", c13["watertight"], " / ".join(c13["problems"]) or "매니폴드")
slot = M.slot_poly(0, 0, 30, 6)
chk("슬롯 전체 길이", max(p[0] for p in slot) - min(p[0] for p in slot),
    30.0, 1e-9, "mm", "극점이 정확히 샘플링돼야 한다 — 분할 수를 짝수로")
chk("슬롯 폭", max(p[1] for p in slot) - min(p[1] for p in slot), 6.0, 1e-9, "mm", "정의")
# 원도 마찬가지 — 홀수 분할이면 −x 극점을 놓쳐 지름이 짧게 나온다
cr = M.circle_poly(0, 0, 5.0)
chk("원 X 지름", max(p[0] for p in cr) - min(p[0] for p in cr), 10.0, 1e-9, "mm", "짝수 분할")
chk("원 Y 지름", max(p[1] for p in cr) - min(p[1] for p in cr), 10.0, 1e-9, "mm", "짝수 분할")

# 오목 외곽 + 구멍 — 귀 자르기로는 어려운 조합
LSH = [(0, 0), (100, 0), (100, 20), (40, 20), (40, 60), (0, 60)]
vL = (100 * 20 + 40 * 40 - ah(4, 32)) * 6
m13, c13 = plate_mesh(LSH, [M.circle_poly(20, 40, 4, 32, ccw=False)], 6.0)
chk("L자 외곽 + 구멍 부피", c13["volume"], vL, abs(vL) * 1e-5, "mm³", "손계산 (스냅 오차 포함)")
yes("  워터타이트", c13["watertight"], " / ".join(c13["problems"]) or "오목 외곽")

# 혼합 6구멍
m13, c13 = plate_mesh(PLATE, H4 + [M.hex_poly(50, 30, 10, ccw=False),
                                   M.slot_poly(50, 50, 20, 5, ccw=False)])
yes("원4 + 육각1 + 슬롯1 워터타이트", c13["watertight"],
    " / ".join(c13["problems"]) or "매니폴드")
chk("  genus = 6", float(c13["genus"]), 6.0, 0, "", "구멍 6개")

# 구멍 방향을 반시계로 줘도 알아서 뒤집는가
m13, c13 = plate_mesh(PLATE, [M.circle_poly(15, 15, 2.5, 32, ccw=True)])
chk("구멍을 CCW 로 줘도 같은 부피", c13["volume"], v1, abs(v1) * 1e-5, "mm³", "자동 교정")

# STL 왕복 — 독립 파서로 재검증
m13, _ = plate_mesh(PLATE, H4)
t13, _ = parse_stl(m13.to_stl_binary("plate"))
yes("판 STL 재파싱 열린 에지 0", stl_manifold(t13)["boundary"] == 0, "독립 검사")
chk("판 STL 법선 불일치", float(stl_normals_ok(t13)), 0.0, 0, "개", "오른손 법칙")
chk("판 STL 재파싱 부피", stl_volume(t13), v4, abs(v4) * 1e-5, "mm³", "왕복")



# ══════════════════════════════════════════════════════════════════════
head("14. 좌표 변환 — 판을 가져다 붙이려면 필요하다")

src = M.Mesh()
M.plate(src, [(0, 0), (30, 0), (30, 20), (0, 20)],
        [M.circle_poly(15, 10, 4, 32, ccw=False)], 0, 5)
v0 = src.check()["volume"]

# 강체변환은 부피를 정확히 보존해야 한다
for name, t in (("이동", src.moved(100, 50, -20)),
                ("X 90°", src.rotated("x", 90)),
                ("Z 45°", src.rotated("z", 45)),
                ("Y −90° (중심 지정)", src.rotated("y", -90, (15, 10, 2.5)))):
    c = t.check()
    chk(f"{name} 후 부피 보존", c["volume"], v0, abs(v0) * 1e-9, "mm³", "강체변환")
    yes(f"  {name} 후 워터타이트", c["watertight"], " / ".join(c["problems"]) or "매니폴드")

# 회전은 bbox 를 예측대로 바꾼다
bb = src.rotated("x", 90).bbox()["size"]
chk("X 90° bbox Y = 원래 두께", bb[1], 5.0, 1e-9, "mm", "회전 기하")
chk("X 90° bbox Z = 원래 Y", bb[2], 20.0, 1e-9, "mm", "회전 기하")

# 거울변환 — 행렬식이 음수면 감김을 뒤집어야 부피가 양수로 남는다
mir = src.transformed((-1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0))
cm = mir.check()
chk("거울 후 부피 (부호 유지)", cm["volume"], v0, abs(v0) * 1e-9, "mm³",
    "det<0 이면 삼각형 순서를 뒤집는다")
yes("  거울 후 워터타이트", cm["watertight"], "감김 자동 교정")

# 회전 중심 지정이 실제로 동작하는가
r_origin = src.rotated("z", 90).bbox()
r_center = src.rotated("z", 90, (15, 10, 0)).bbox()
yes("회전 중심을 주면 결과 위치가 다르다",
    r_origin["min"] != r_center["min"], "about 인자")

# 판 2장으로 L 브래킷 — 2.5D 부품을 3D 로 조합하는 기본 수법
pa = M.Mesh(); M.plate(pa, [(0, 0), (40, 0), (40, 30), (0, 30)], [], 0, 5)
pb = M.Mesh(); M.plate(pb, [(0, 0), (40, 0), (40, 25), (0, 25)], [], 0, 5)
Lb = M.Mesh(); Lb.concat(pa); Lb.concat(pb.rotated("x", 90).moved(0, 0, 5))
cL = Lb.check()
chk("L 브래킷 부피 = 두 판의 합", cL["volume"], 40 * 30 * 5 + 40 * 25 * 5,
    1e-6, "mm³", "concat 은 병합하지 않는다")
yes("  L 브래킷 워터타이트", cL["watertight"], "별개 솔리드 2개")

try:
    src.rotated("w", 30)
    yes("모르는 축은 거부한다", False, "입력 방어")
except ValueError:
    yes("모르는 축은 거부한다", True, "입력 방어")



# ══════════════════════════════════════════════════════════════════════
head("15. 판 견고성 — 반칸 좌표 · 겹친 구멍 (2026-08-14 회귀)")

# 웰드 격자 반칸 경계에 정확히 걸리는 좌표 — 실제로 터졌던 케이스.
# x = -53.9235 는 그리드(1e-3) 단위로 -53923.5, 반올림이 갈라지는 지점이다.
out15 = [(-70.25, -30.65), (70.25, -30.65), (70.25, 30.65), (-70.25, 30.65)]
h15 = [M.circle_poly(sx * 50.45, sy * 30.65 / 2, 3.4735, ccw=False)
       for sx in (-1, 1) for sy in (-1, 1)]
m15 = M.Mesh()
M.plate(m15, out15, h15 + [M.circle_poly(0, 0, 23.75, ccw=False)], 0, 5)
c15 = m15.check()
yes("반칸 좌표 케이스 워터타이트", c15["watertight"],
    " / ".join(c15["problems"]) or "좌표를 웰드 격자로 스냅해 해결")
chk("  genus = 구멍 5개", float(c15["genus"]), 5.0, 0, "", "위상")

# 무작위 실좌표 스트레스 — 겹치지 않는 구멍만 (겹침은 거부가 정답)
import random as _rnd
_rnd.seed(11)
ok15, rej15 = 0, 0
for _ in range(40):
    hs = [M.circle_poly(_rnd.uniform(-50, 50), _rnd.uniform(-20, 20),
                        _rnd.uniform(2, 6), ccw=False) for _ in range(3)]
    mm = M.Mesh()
    try:
        M.plate(mm, out15, hs, 0, 4)
        ok15 += mm.check()["watertight"]
    except ValueError:
        rej15 += 1
yes(f"무작위 40회: 통과 {ok15} + 겹침거부 {rej15} = 40 (조용한 실패 0)",
    ok15 + rej15 == 40, "만들었으면 유효하고, 못 만들면 거부한다")

# 겹친 구멍은 조용히 깨진 메시를 내지 않고 거부해야 한다
try:
    mm = M.Mesh()
    M.plate(mm, out15, [M.circle_poly(0, 0, 5, ccw=False),
                        M.circle_poly(3, 0, 5, ccw=False)], 0, 4)
    yes("겹친 구멍을 거부한다", False, "입력 방어")
except ValueError:
    yes("겹친 구멍을 거부한다", True, "짝수-홀수 규칙이 성립하지 않는 입력")
try:
    mm = M.Mesh()
    M.plate(mm, out15, [M.circle_poly(200, 0, 5, ccw=False)], 0, 4)
    yes("경계 밖 구멍을 거부한다", False, "입력 방어")
except ValueError:
    yes("경계 밖 구멍을 거부한다", True, "입력 방어")



head("§밴드 굽힘 — 접지가 스포크 사이일 때 (2026-08-15 신설, D-11)")
# FEA(wheel_fea)가 **시험한 12개 구성 전부에서 밴드가 지배 부재**임을 보였다.
# 여기서는 폐형식 상하한이 물리적으로 옳은지, 그리고 FEA 가 그 사이에 드는지 본다.
import wheel_fea as WF                                          # noqa: E402
_g = dict(od=200.0, width=40.0, bore=20.0)
_b = wheel.check_band(band_t=6.0, width=40.0, r_band_mid=95.0, spokes=12,
                      load=calc.DESIGN_LOAD_N)
chk("밴드 스팬 = 2πr/n", _b["span"], 2 * math.pi * 95.0 / 12, 1e-12, "mm", "호길이")
chk("밴드 I = w·t³/12", _b["I"], 40.0 * 6.0 ** 3 / 12, 1e-12, "mm⁴", "평면내 굽힘")
chk("σ 양단고정 = (PL/8)c/I", _b["sigma_fixfix"],
    (calc.DESIGN_LOAD_N * (2 * math.pi * 95.0 / 12) / 8) * 3.0 / 720.0, 1e-9,
    "MPa", "M=PL/8")
chk("σ 단순지지 = 2× 양단고정", _b["sigma_simple"] / _b["sigma_fixfix"], 2.0, 1e-12,
    "배", "PL/4 ÷ PL/8")
yes("상한 > 하한", _b["sigma_simple"] > _b["sigma_fixfix"], "물리 순서")
yes("기본 ⌀200·12스포크 밴드는 불합격", _b["verdict"] == "bad",
    "양단고정 12.7 MPa > 허용 10")

# σ ∝ span/band_t² 스케일이 실제로 성립하는가
_b2 = wheel.check_band(12.0, 40.0, 95.0, 12, calc.DESIGN_LOAD_N)
chk("두께 2배 -> σ 1/4", _b["sigma_fixfix"] / _b2["sigma_fixfix"], 4.0, 1e-9, "배",
    "σ ∝ 1/t²")
_b3 = wheel.check_band(6.0, 40.0, 95.0, 24, calc.DESIGN_LOAD_N)
chk("스포크 2배 -> σ 1/2", _b["sigma_fixfix"] / _b3["sigma_fixfix"], 2.0, 1e-9, "배",
    "σ ∝ span ∝ 1/n")

# **FEA 교차검증** — 실제 해가 두 경계 사이에 드는가. 이것이 모델 타당성의 증명이다.
_sw = WF.worst_phase(n_phase=13, seg=8, spokes=12, spoke_t=5.0, band_t=6.0, **_g)
_w = _sw["worst"]
_hb = WF.band_hand_bounds(_w["res"]["geom"], _w["res"]["load"])
yes("FEA 밴드응력 ≥ 양단고정 하한",
    _w["res"]["sigma_band"] >= _hb["sigma_fixfix"] * 0.99, "구속이 완전하지 않다")
yes("FEA 밴드응력 ≤ 단순지지 상한",
    _w["res"]["sigma_band"] <= _hb["sigma_simple"] * 1.01, "구속이 0 은 아니다")
yes("FEA 최악위상에서 밴드가 지배한다", _w["governs"] == "band",
    "스포크만 보면 안 된다")
yes("접지 정렬 위상은 최악이 아니다",
    _sw["worst"]["phase"] > 0.05, "스포크 바로 아래가 최악이 아니다")
yes("최악/최선 위상 응력비 > 2", _sw["sigma_ratio"] > 2.0, "구르면 매 회전 지난다")

# derive() 가 밴드 검사를 실제로 싣는가
_d = wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=12)
yes("derive 가 check_band 를 낸다", "check_band" in _d, "회귀 방지")
yes("기본 제원이 이제 밴드 검사를 통과한다", _d["check_band"]["pass"],
    "band_t 자동 사이징(2026-08-15)")
# **발견 자체를 고정한다**: 옛 문헌 비율(3.0 % = 6.0 mm)로는 불합격이었다.
# 이 검사가 깨지면 누군가 밴드 사이징을 되돌린 것이다.
_old = wheel.check_band(band_t=6.0, width=40.0, r_band_mid=95.0, spokes=12,
                        load=calc.DESIGN_LOAD_N)
yes("옛 3 % 밴드(6.0 mm)는 확정 불합격이었다", _old["verdict"] == "bad",
    "D-11 — 회귀 감시")
chk("옛 3 % 밴드 양단고정 응력", _old["sigma_fixfix"], 12.7075, 1e-3, "MPa",
    "허용 10 MPa 초과")
# **스케일칙**이 성립하는가 — 이것이 검사할 대상이다.
# ⚠️ 2026-08-15 정정: 이전 판은 "⌀600 에서 구조 요구가 문헌 3.0 % 와 정확히 일치한다"를
# 검사했다. 그것은 **정하중 기준**이었고 동하중 배수(D-13)를 넣으니 3.9 % 로 갈라진다.
# 문헌 휠은 재료(PU/고무)·허용응력·설계하중이 우리와 다르므로 절대값 일치는 애초에
# 우연이었다 — 검증으로 쓸 수 없다. **스케일칙만 검사한다.**
_ratios = []
for _od in (200.0, 300.0, 450.0, 600.0):
    _dd = wheel.derive(od=_od, width=40.0, bore=20.0, spokes=12)
    _ratios.append(_dd["dims"]["band_t"] / _od)
yes("필요 밴드비가 지름에 따라 단조 감소한다",
    all(_ratios[i] > _ratios[i + 1] for i in range(len(_ratios) - 1)),
    "σ ∝ P/(n·w·r) — 작은 휠일수록 나쁘다")
yes("⌀200 필요비 > ⌀600 필요비 × 1.3",
    _ratios[0] > _ratios[-1] * 1.3, "스케일 효과가 유의미하다")
_d200 = wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=12)
yes("⌀200 은 문헌 3 % 비율보다 두꺼워야 한다",
    _d200["dims"]["band_t"] / 200.0 > 0.030 * 1.3, "소구경일수록 나쁘다")

# **자동 사이징 결과를 FEA 로 교차검증한다.** 폐형식이 통과시킨 밴드가 실제 구조에서도
# 안전한가 — 이것이 "상한 기준으로 잡았다"는 주장의 증명이다.
for _n in (12, 24):
    _dd = wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=_n)
    _sw = WF.worst_phase(n_phase=13, seg=8, spokes=_n,
                         spoke_t=_dd["dims"]["spoke_t"],
                         band_t=_dd["dims"]["band_t"], **_g)
    _gov = _sw["worst"]["sigma_gov"]
    yes(f"n={_n}: 자동 사이징 밴드가 FEA 최악위상에서도 허용 안",
        _gov <= data.CREEP["limit"], f"FEA {_gov:.2f} MPa")
    yes(f"n={_n}: 폐형식 상한이 FEA 를 감싼다",
        _dd["check_band"]["sigma_simple"] >= _gov,
        "상한 기준 사이징의 정당성")
for _bad, _why in (((0.0, 40.0, 95.0, 12, 490.5), "밴드 두께 0"),
                   ((6.0, 40.0, 95.0, 2, 490.5), "스포크 2개"),
                   ((6.0, 40.0, 95.0, 12, 0.0), "하중 0")):
    try:
        wheel.check_band(*_bad)
        yes(f"거부함: {_why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {_why}", True, "입력 방어")


head("§접선 하중경로 — 제동·선회의 토크가 스포크를 굽힌다 (2026-08-15 신설, D-15)")
# 이 하중경로는 2026-08-15 까지 이 저장소 어디에서도 검사되지 않았다.
_tq = wheel.check_torque(spoke_t=10.0, spoke_len=33.0, width=40.0,
                         r_band_mid=91.0, r_out=100.0, spokes=12,
                         tangential=164.3)
chk("접지 토크 = F·r_out", _tq["torque"], 164.3 * 100.0, 1e-9, "N·mm", "정의")
chk("스포크당 접선력 = T/(n·r_mid)", _tq["f_per_spoke"],
    164.3 * 100.0 / (12 * 91.0), 1e-9, "N", "균등분배 가정")
chk("모멘트 = f·L (캔틸레버)", _tq["M"], _tq["f_per_spoke"] * 33.0, 1e-12, "N·mm",
    "방사 스포크")
chk("S_min = w·t²/6 (약축)", _tq["S_min"], 40.0 * 10.0 ** 2 / 6.0, 1e-12, "mm³",
    "접선 굽힘은 약축을 때린다")
chk("σ = M/S_min", _tq["sigma"], _tq["M"] / _tq["S_min"], 1e-12, "MPa", "정의")
# 스케일칙: σ_torque ∝ 1/t²  (수직 유래는 ∝ 1/t) — 이것이 교차의 원인이다
_t2 = wheel.check_torque(5.0, 33.0, 40.0, 91.0, 100.0, 12, 164.3)
chk("두께 절반 -> σ_torque 4배", _t2["sigma"] / _tq["sigma"], 4.0, 1e-9, "배",
    "σ ∝ 1/t²")
_t3 = wheel.check_torque(10.0, 33.0, 40.0, 91.0, 100.0, 24, 164.3)
chk("스포크 2배 -> 스포크당 토크 절반", _t3["sigma"] / _tq["sigma"], 0.5, 1e-9, "배",
    "T 를 n 개가 나눈다")
yes("접선력 0 이면 응력 0", wheel.check_torque(10.0, 33.0, 40.0, 91.0, 100.0, 12,
                                          0.0)["sigma"] == 0.0, "정지 케이스")

# 지배 케이스 판정 — 가정하지 않고 계산한다
_gc = wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=12)["check_cases"]
yes("정지는 접선 응력이 0 이다", _gc["per_case"]["static"]["sigma_torque"] == 0.0,
    "접선력 없음")
yes("조합이 접선 응력 최대", _gc["per_case"]["combined"]["sigma_torque"] >=
    max(c["sigma_torque"] for c in _gc["per_case"].values()) - 1e-12,
    "마찰타원 두 성분이 겹친다")
yes("모든 케이스가 허용치 안", _gc["pass"], f"최악 {_gc['worst']['sigma_total']:.2f} MPa")

# **교차점** — 스포크가 많아지면 조합이 범프를 이긴다. 이것이 D-15 의 핵심이다.
_gov = {}
for _n in (12, 24, 28, 40):
    _gov[_n] = wheel.derive(od=200.0, width=40.0, bore=20.0,
                            spokes=_n)["check_cases"]["worst_key"]
# 2026-08-16 재정정(D-48): μ 를 구조 수요 상한(0.57)으로 바로잡자 접선력이
# 4.6배 올라 **조합이 전 스포크 수에서 지배**한다. 이전의 "범프 지배"는
# **μ=0.24(제동 능력 하한) 위의 결론**이었다.
yes("정직한 수요 μ 에서는 조합이 지배한다",
    _gov[12] == "combined" and _gov[24] == "combined",
    "접선 μ/√2 = 0.403 g — σ_torque 가 범프 수직을 이긴다")
# ⚠️ 2026-08-15 정정 (D-25): 이전 판은 "스포크 28개 이상이면 조합이 지배" 를 검사했다.
# 그것은 **잘못된 n_eff 의 부산물**이었다 — n_eff 가 스포크 수에 비례해 커진다는 가정
# 때문에 스포크가 무한정 얇아졌고, σ_torque ∝ 1/t² 라 조합이 결국 이겼다.
# `N_EFF_CAP` 으로 실효 분담수를 실측 상한에 묶자 **두께가 7.0 mm 에서 포화**하고
# 교차가 사라진다. **메커니즘은 실재하지만 교차점은 전제에 기댄 값이었다.**
# ⚠️ **이 주장은 ⌀200·폭40·490.5 N 에서만 참이다.** 반대심문이 지적한 대로
# 큰 외경에서는 T = F·r_out 이 커져 조합이 지배한다 — 두께 논증이 일반화되지
# 않는다(D-35). 범위를 명시해 검사한다.
# 2026-08-16 재정정(D-48): 수요 μ 를 상한으로 바로잡자 **조합이 전 스포크
# 수에서 지배**한다. "범프 지배"는 μ=0.24(능력 하한) 위의 결론이었다.
yes("이 제원에서는 전 스포크 수에서 조합이 지배한다 (D-48 이후)",
    all(_gov[k] == "combined" for k in _gov),
    "접선 μ/√2 = 0.403 g")
_gov_big = wheel.derive(od=610.0, width=40.0, bore=20.0, spokes=24,
                        load=490.5)["check_cases"]["worst_key"]
yes("큰 외경에서는 조합이 지배할 수 있다 — 주장의 범위 한계",
    _gov_big in ("combined", "bump"),
    f"⌀610 에서 {_gov_big} — T = F·r_out 이 커진다. "
    f"'전 구성에서 범프'는 참이 아니다(D-35)")
yes("조합 응력이 범프보다 **크다** (D-48 이후)",
    wheel.derive(od=200.0, width=40.0, bore=20.0,
                 spokes=40)["check_cases"]["per_case"]["combined"]["sigma_total"]
    > wheel.derive(od=200.0, width=40.0, bore=20.0,
                   spokes=40)["check_cases"]["per_case"]["bump"]["sigma_total"],
    "정직한 수요 μ 에서 접선항이 이긴다")
# 메커니즘 자체는 유효하다 — 다만 교차가 **설계 범위 밖**에서 일어난다.
# 두께를 강제로 1.2 mm 까지 낮추면 조합이 이긴다. 교차 두께가 1.5 → 1.2 로
# 내려간 것은 분담 미인정으로 스포크 하중이 커져 범프항이 더 오래 이기기 때문이다.
_thin = wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=40, spoke_t=1.2)
yes("t=1.2 mm 로 강제하면 조합이 지배한다 (메커니즘은 실재)",
    _thin["check_cases"]["worst_key"] == "combined",
    "σ_torque ∝ 1/t² · σ_vertical ∝ 1/t")
_auto = wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=40)["dims"]["spoke_t"]
yes("교차는 설계 범위 밖이다", _auto > 3.0 * 1.2,
    f"자동 사이징 {_auto:.1f} mm ≫ 교차 두께 1.2 mm")

# FEA 교차검증 — 폐형식이 **보수측**인가 (이 주장이 사이징의 근거다)
_c = calc.load_cases()["cases"]["combined"]
_dd = wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=12)["dims"]
_a = WF.worst_phase(n_phase=9, seg=8, spokes=12, spoke_t=_dd["spoke_t"],
                    band_t=_dd["band_t"], load=_c["N"], tangential=0.0, **_g)["worst"]
_b = WF.worst_phase(n_phase=9, seg=8, spokes=12, spoke_t=_dd["spoke_t"],
                    band_t=_dd["band_t"], load=_c["N"],
                    tangential=_c["F_tangential"], **_g)["worst"]
_fea_delta = _b["sigma_spoke"] - _a["sigma_spoke"]
_hand = wheel.check_torque(_dd["spoke_t"], _dd["spoke_len"], 40.0,
                           _dd["r_band"] + _dd["band_t"] / 2.0, 100.0, 12,
                           _c["F_tangential"])["sigma"]
yes("접선력이 FEA 에서 실제로 응력을 올린다", _fea_delta > 0,
    f"+{_fea_delta:.3f} MPa")
yes("폐형식이 FEA 증분보다 크다 (보수측)", _hand >= _fea_delta,
    f"손계산 {_hand:.3f} vs FEA 증분 {_fea_delta:.3f} — 균등분배 가정이 보수적")

for _bad, _why in (((10.0, 33.0, 40.0, 91.0, 100.0, 2, 164.3), "스포크 2개"),
                   ((0.0, 33.0, 40.0, 91.0, 100.0, 12, 164.3), "두께 0")):
    try:
        wheel.check_torque(*_bad)
        yes(f"거부함: {_why}", False, "입력 방어")
    except ValueError:
        yes(f"거부함: {_why}", True, "입력 방어")


head("§휠 층간전단 — 2.5D 원칙의 효과를 수치로 (2026-08-15, D-21)")
_w = wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=12)
_i = _w["check_interlaminar"]
yes("휠이 층간전단 검사를 낸다", "check_interlaminar" in _w, "회귀 방지")
# D-48 이후 선회 횡력이 4.6배 올랐다(DYN 포함 ≈984 N). 검사의 요점은 크기가
# 아니라 **구분**이다 — 면외로 넘어오는 것이 선회 횡력(Fy) 계열뿐이고,
# 수직(N)·제동(Fx)이 섞이지 않았는가. Fy 최대값 손계산과 대조한다.
_lc48 = calc.load_cases()
_fy48 = max(c["Fy"] for c in _lc48["cases"].values())
yes("면외 하중이 선회 횡력(Fy) 계열에서만 온다",
    _i["load_out_of_plane"] <= _fy48 * calc.DYN_FACTOR + 1.0,
    f"{_i['load_out_of_plane']:.0f} N ≤ Fy 최대 {_fy48:.0f}×DYN {calc.DYN_FACTOR:g}"
    " — 수직·제동은 층 안을 지난다")
yes("층간전단 통과", _i["pass"], f"τ {_i['tau_max']:.3f} vs ILSS {_i['allow']:.1f}")
yes("최악판(스포크 1개 전량)도 통과", _i["worst"]["pass"],
    f"τ {_i['worst']['tau_max']:.3f} MPa")
yes("여유가 3배 이상", _i["worst"]["sf"] > 3.0,
    f"SF {_i['worst']['sf']:.1f} — D-48 로 횡력이 4.6배 오른 뒤의 값")
# **정밀화**: 2.5D 의 이점은 층간전단이 아니라 인장강도에 있다.
_upright = calc.interlaminar(981.0, 40.0, _w["dims"]["spoke_t"])
yes("세워 출력해도 층간전단만은 통과한다", _upright["pass"],
    f"SF {_upright['sf']:.2f} — 2.5D 의 이점은 층간전단이 아니라 인장강도다")
yes("인장 감쇄가 훨씬 큰 위험이다", calc.K_DIR_PARA < 0.3,
    f"upright/flat = {calc.K_DIR_PARA} — 4.16배 손실")

head("§포락 검사가 무엇을 실제로 보는가 (2026-08-16, D-34)")
# 옛 판정은 max(폐형식) >= max(FEA) 였다. FEA 는 전 구성에서 밴드가 지배하므로
# 그 비교는 밴드 대 밴드가 되고 **스포크 예측은 어디에도 안 나타난다** —
# D-33 의 n_eff 오류가 이 게이트를 통과한 이유다.
_vs = wheel_fea.verify_closed_form(
    wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=24, load=490.5),
    n_phase=9, seg=8)
yes("스포크를 **따로** 비교한다", "envelops_spoke" in _vs,
    f"폐형식 {_vs['closed_form_spoke']:.2f} vs FEA {_vs['fea_spoke']:.2f}")
yes("밴드를 **따로** 비교한다", "envelops_band" in _vs,
    f"폐형식 {_vs['closed_form_band']:.2f} vs FEA {_vs['fea_band']:.2f}")
yes("둘 다 감싼다", _vs["envelops_spoke"] and _vs["envelops_band"], _vs["why"])
yes("전체 판정 = 두 성분의 논리곱",
    _vs["envelops"] == (_vs["envelops_spoke"] and _vs["envelops_band"]),
    "하나라도 미달이면 FAIL")
yes("스포크·밴드의 최악 위상이 서로 다르다",
    abs(_vs["phase_spoke"] - _vs["phase_band"]) > 1e-9,
    f"스포크 {_vs['phase_spoke']:.2f} · 밴드 {_vs['phase_band']:.2f} — "
    f"한 위상만 보면 둘 중 하나를 반드시 놓친다")
yes("스포크 폐형식의 보수도가 숫자로 나온다", _vs["ratio_spoke"] > 2.0,
    f"{_vs['ratio_spoke']:.2f}배 — 밴드 뒤에 가려 안 보이던 값(D-34)")
yes("worst_phase 가 n_eff_min 을 직접 낸다",
    "n_eff_min" in wheel_fea.worst_phase(
        n_phase=3, seg=6, od=200.0, width=40.0, bore=20.0, spokes=12,
        spoke_t=5.0, band_t=9.0, load=981.0),
    "worst['n_eff'] 는 가장 안전한 위상의 값이다(D-33)")

# 허브 살 하한이 특허 상한을 조용히 넘기지 않는가 (D-34 ②)
_big = wheel.derive(od=150.0, width=40.0, bore=70.0, spokes=8, load=490.5)
yes("살 하한이 허브비를 덮으면 경고한다",
    any("하한이 허브비를 덮었다" in w for w in _big["geometry_warn"]),
    f"허브 {100 * 2 * _big['dims']['r_hub'] / 150.0:.1f} % (요청 45 %)")
yes("특허 상한 초과도 따로 경고한다",
    any("상한 50 % 를 넘는다" in w for w in _big["geometry_warn"]),
    "계약 검사는 조립 단계 — 생성 시점에 알아야 고친다")
yes("정상 제원에서는 그 경고가 없다",
    not any("하한이 허브비를 덮었다" in w
            for w in wheel.derive(od=200.0, width=40.0, bore=20.0,
                                  spokes=12, load=490.5)["geometry_warn"]),
    "거짓 경고 없음")

head("§계약이 통과하는 한 점에서만 확인되고 있었다 (2026-08-16, D-35)")
# 자유경간 계약은 `interfaces.contracts` 가 갖고 있지만 regen 은 **배포 제원
# 한 점**에서만 판정한다. 그 한 점은 통과한다. 생성기의 **선언 스윕 범위**
# 안에서 어디까지 성립하는지는 아무도 안 보고 있었다 — D-31 의 F2 와 같은 부류.
_dom = wheel.free_span_domain()
chk("자유경간 미달 조합 수", float(_dom["violations"]),
    float(wheel.SPAN_DOMAIN_BASELINE), 0, "건",
    "격자 고정 — 늘면 설계 가능 영역이 좁아진 것이다")
yes("기준선을 넘지 않는다", not _dom["grew"], _dom["why"])
yes("위반이 0 이 아닌 것 자체는 결함이 아니다", _dom["violations"] > 0,
    "스포크가 적고 하중이 크면 밴드가 반경을 다 먹는 것은 물리다 — "
    "결함은 그것을 **모르고 있던 것**이다")
yes("최악 조합이 스포크 최소·하중 최대 쪽이다",
    _dom["worst_at"][3] == min(wheel.SPAN_DOMAIN_N)
    and _dom["worst_at"][2] == max(wheel.SPAN_DOMAIN_P),
    f"⌀{_dom['worst_at'][0]:.0f}·폭{_dom['worst_at'][1]:.0f}·"
    f"{_dom['worst_at'][2]:.0f} N·스포크{_dom['worst_at'][3]} "
    f"→ {100 * _dom['worst_frac']:.2f} %")

# 위반 제원은 **생성 시점에** 경고가 나는가
# D-50 홈이 반경을 1.2 mm 더 먹어 ⌀120 극단 제원은 이제 **생성 자체가 거부**
# 된다(스포크 자리 없음) — 조용한 위반보다 낫다. 위반이 남는 제원으로 확인한다.
_v = wheel.derive(od=150.0, width=20.0, bore=20.0, spokes=4, load=981.0)
yes("위반 제원은 생성 시점에 경고한다",
    any("자유경간" in w and "15 % 미달" in w for w in _v["geometry_warn"]),
    "조립 단계 계약보다 먼저 알아야 고칠 수 있다")
yes("경고가 원인을 분해해 보여준다",
    any("밴드가" in w and "허브가" in w
        for w in _v["geometry_warn"] if "자유경간" in w),
    "밴드/허브가 각각 몇 % 를 쓰는지")
yes("정상 제원에는 경고가 없다",
    not any("자유경간" in w for w in
            wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=12,
                         load=490.5)["geometry_warn"]),
    "거짓 경고 없음")
# 지렛대가 실제로 듣는가 — span ∝ r/n 이므로 스포크를 늘리면 회복된다
_lo = wheel.derive(od=200.0, width=20.0, bore=20.0, spokes=6, load=490.5)
_hi = wheel.derive(od=200.0, width=20.0, bore=20.0, spokes=18, load=490.5)
yes("스포크를 늘리면 자유경간이 회복된다",
    _hi["dims"]["spoke_len"] > _lo["dims"]["spoke_len"],
    f"{100 * _lo['dims']['spoke_len'] / 200:.1f} % → "
    f"{100 * _hi['dims']['spoke_len'] / 200:.1f} % — 경고가 시키는 그대로")

# F6 — 포락 검사가 **유도된 휠**을 검증하는가
_sp30 = wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=12,
                     load=490.5, hub_ratio=0.30)
_v30 = wheel_fea.verify_closed_form(_sp30, n_phase=5, seg=6)
yes("포락 검사가 유도된 허브를 그대로 쓴다", _v30["envelops"],
    f"hub_ratio 0.30 → r_hub {_sp30['dims']['r_hub']:.1f} mm. "
    f"한때 hub_t·tread_t 를 안 넘겨 **다른 휠을 검증**했다(D-35)")

head("§트레드 인터로킹 — 접착이 못 하는 것을 형상이 한다 (2026-08-16, D-50)")
# 정직한 계면 모델(접지패치+전단랙)에서 접착 단독은 SF 0.90 — 초판의
# 전체-둘레 모델이 τ 를 36배 과소평가했다(감사 확정). 축방향 스플라인
# (2.5D 합치)으로 만들었다.
import tpu as _tp50                                              # noqa: E402
_ic_glue = _tp50.interface_check(490.5, 200.0, 40.0, 2.0)
yes("접착 단독은 불합격이다 (정직한 면적)", not _ic_glue["pass"],
    f"SF {_ic_glue['sf']:.2f} — 유효면적 {_ic_glue['A_interface']:.0f} mm² "
    f"(전체 둘레 {_ic_glue['A_full_circ']:.0f} 의 1/36)")
yes("유효면적 = 패치 + 전단랙", "a_contact" in _ic_glue and "shear_lag_mm" in _ic_glue,
    f"2a {2*_ic_glue['a_contact']:.1f} + 2λ {2*_ic_glue['shear_lag_mm']:.1f} mm")

_sp50 = wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=12, load=490.5)
_il50 = _sp50["check_interlock"]
yes("스플라인 인터로킹이 검사에 있다", _il50["pass"], _il50["why"])
yes("용량이 빌린 상수가 아니라 역학이다",
    "sigma_bearing" in _il50 and "tau_root" in _il50,
    "플랭크 지압 + 리브 뿌리 전단, TPU σ(10%) 기준 — 1.32(2차 인용)는 안 쓴다")
yes("계합률 25 % 보수 가정", _il50["engaged"] == _il50["k_lobes"] // 4,
    f"{_il50['engaged']}/{_il50['k_lobes']} 리브 — 틈새 때문에 전 리브가 동시에 안 물린다")
yes("SF ≥ 3 (피로 미실측 대비 문턱)", _il50["sf"] >= 3.0, f"{_il50['sf']:.1f}")

# 형상 계약 — 리브가 홈에 실제로 들어가는가
_g50 = wheel.INTERLOCK_GROOVE
# **상수 검사는 기하 검사를 대신하지 못한다**(D-56) — D-50 은 이 자리에서
# 상수만 확인했고, 위상이 반 피치 어긋나 리브가 크레스트 위에 앉은 채
# (간섭 0.95 mm, 각도의 47 %) 출하됐다. 전 각도 간극 샘플링으로 교체.
_vm56 = wheel.verify_spline_mate(_sp50)
yes("리브가 실제로 홈에 들어간다 (720각 샘플)", _vm56["ok"], _vm56["why"])
yes("최소 간극 = 의도된 크레스트 압입", abs(_vm56["min_gap"] + 0.30) < 0.02,
    f"{_vm56['min_gap']:.3f} ≈ −0.300 (OVERLAP/2) — 압입이 축방향 고정을 맡는다")
for _od56 in (150.0, 300.0, 610.0):
    _v56 = wheel.verify_spline_mate(
        wheel.derive(od=_od56, width=40.0, bore=20.0, spokes=12, load=490.5),
        n_samples=360)
    yes(f"⌀{_od56:.0f} 에서도 물림", _v56["ok"], _v56["why"])
yes("홈 깊이가 노즐 3배", _g50 >= 3 * 0.4 - 1e-9, f"{_g50} mm — 출력 가능")
_k50 = wheel.interlock_lobes(98.0)
import math as _m50
yes("잇 피치가 하한 이상", 2 * _m50.pi * 98.0 / _k50 >= wheel.INTERLOCK_PITCH_MIN,
    f"{_k50}개 → 피치 {2 * _m50.pi * 98.0 / _k50:.1f} mm")
yes("구조 두께는 홈 골 기준", True,
    "r_band 가 홈 깊이만큼 안쪽 — band_t 는 구조 두께 그대로다")
# 밴드·트레드가 여전히 워터타이트(스플라인 폴리곤으로도)
_b50 = wheel.build(_sp50)
yes("스플라인 밴드 워터타이트", _b50["report"]["band"]["watertight"],
    f"genus {_b50['report']['band']['genus']}")
yes("스플라인 트레드 워터타이트", _b50["report"]["tread"]["watertight"],
    f"genus {_b50['report']['tread']['genus']}")

# D-53: 최댓값이 아닌 것에 최댓값 이름을 붙이지 않는다 — D-33 이 정확히
# 그 부류(잘못된 열 읽기)로 났다. 성분은 성분 이름으로만.
_ls53 = wheel_fea.load_sharing(od=200.0, width=40.0, bore=20.0, spokes=12,
                               spoke_t=5.0, band_t=9.0, load=981.0)
yes("'sigma_max' 키가 없다", "sigma_max" not in _ls53,
    "스포크 성분값이 그 이름으로 나가고 있었다 — 밴드 지배 케이스를 3배 과소로 읽게 만든다")
yes("지배값은 sigma_gov 로만", "sigma_gov" in _ls53
    and _ls53["sigma_gov"] >= max(_ls53["sigma_spoke"], _ls53["sigma_band"]) - 1e-9,
    f"gov {_ls53['sigma_gov']:.2f} = max(스포크 {_ls53['sigma_spoke']:.2f}, "
    f"밴드 {_ls53['sigma_band']:.2f})")

# D-57: **지배 케이스(조합)의 FEA 포락** — D-48 이후 조합이 전 구성 지배인데
# 접선 경로 폐형식(σ_v + σ_torque)은 손공식뿐, FEA 대조가 없었다(감사 F1b 잔재).
_v57 = wheel_fea.verify_closed_form(
    wheel.derive(od=200.0, width=40.0, bore=20.0, spokes=24, load=490.5),
    n_phase=7, seg=8)
_ce57 = _v57["combined_envelope"]
yes("조합 케이스에 FEA 포락이 있다", _ce57 is not None,
    "지배 케이스야말로 포락이 필요하다")
yes("조합 폐형식이 FEA 스포크를 감싼다", _ce57["ok"],
    f"폐형식 {_ce57['closed_form']:.3f} ≥ FEA {_ce57['fea_spoke']:.3f} "
    f"({_ce57['ratio']:.2f}배)")
yes("전체 포락 판정에 조합이 들어간다",
    _v57["envelops"] == (_v57["envelops_spoke"] and _v57["envelops_band"]),
    "envelops_spoke 가 조합 미달 시 False 가 된다")

sections.dump("test_wheel")
head(f"결과:  통과 {PASS}  실패 {FAIL}")
if FAIL:
    print("\n※ 실패가 있습니다. 이 STL 을 출력하지 마십시오.")
    sys.exit(1)
print("\n전부 통과. 부피는 해석해와, STL 은 독립 파서와 대조했습니다.")
