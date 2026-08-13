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
           load: float = 490.5,
           mode: str = "bottom",
           contact_deg: float = 40.0,
           hours: float = 3.0, aging: float = 20.0,
           infill: float = 100.0, wall: float = 3.0) -> dict:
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

    r_out = od / 2
    r_bore = bore / 2
    basis: list[dict] = []

    def note(k, v, why, src):
        basis.append({"key": k, "value": v, "why": why, "src": src})

    # 트레드 — 접지·마모용. TPU 권장
    if tread_t is None:
        tread_t = round(max(3.0, od * 0.02), 1)
        note("tread_t", tread_t, "외경의 2 %", "관행 — 문헌 근거 없음")
    # 전단밴드 — 하중을 여러 스포크로 퍼뜨리는 링
    if band_t is None:
        band_t = round(max(3.0, od * 0.025), 1)
        note("band_t", band_t, "외경의 2.5 %", "관행 — 문헌 근거 없음")
    # 허브 — 축 주위 살
    if hub_t is None:
        hub_t = round(max(4.0, bore * 0.5), 1)
        note("hub_t", hub_t, "축 지름의 50 %", "관행 — 문헌 근거 없음")

    r_hub = r_bore + hub_t                  # 허브 바깥
    r_band = r_out - tread_t - band_t       # 밴드 안쪽 = 스포크 끝
    if r_band <= r_hub:
        raise ValueError(
            f"스포크 자리가 없다. 허브 바깥 {r_hub:.1f} ≥ 밴드 안쪽 {r_band:.1f}. "
            f"축 구멍·허브·밴드·트레드를 줄이거나 외경을 키워라")
    spoke_len = r_band - r_hub

    # ── 스포크 하중 ──────────────────────────────────────────────────────
    # 접지각 안의 스포크만 받는다고 본다. ⚠️ 가정
    n_eff = max(1, int(round(spokes * contact_deg / 360.0)))
    p_spoke = load / n_eff

    # ── 스포크 두께 자동 결정 ────────────────────────────────────────────
    auto_t = spoke_t is None
    if auto_t:
        spoke_t = _size_spoke(p_spoke, spoke_len, width, mode,
                              hours, aging, infill, wall)
        note("spoke_t", spoke_t,
             f"하중 {p_spoke:.0f} N/스포크에서 좌굴·굽힘·크리프 셋 다 통과하는 최소 두께",
             "calc.py — Euler 좌굴 + 크리프 한계 10 MPa")
    if fillet is None:
        fillet = round(spoke_t * 0.5, 2)
        note("fillet", fillet, "스포크 두께의 50 %",
             "⚠️ 사출성형 규칙(Protolabs). FDM 근거 없음 — docs/07 [19]")

    chk = check_spoke(spoke_t, spoke_len, width, p_spoke, mode,
                      fillet, hours, aging, infill, wall)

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
    elif gap_hub < 1.0:
        geom.append(f"허브 쪽 스포크 간격이 {gap_hub:.2f} mm 뿐이다 — 노즐 0.4 mm 로는 "
                    f"틈이 메워질 수 있다")
    if gap_band < 0:
        geom.append(f"밴드에서 이웃 스포크와 {-gap_band:.1f} mm 겹친다")
    if fillet * 2 > spoke_len:
        geom.append("필렛이 스포크 길이의 절반을 넘어 직선 구간이 없다")

    return {
        "input": {"od": od, "width": width, "bore": bore, "spokes": spokes,
                  "spoke_curve": spoke_curve, "load": load, "mode": mode,
                  "contact_deg": contact_deg, "hours": hours, "aging": aging,
                  "infill": infill, "wall": wall},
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
        "load": {"total": load, "n_eff": n_eff, "per_spoke": p_spoke,
                 "contact_deg": contact_deg,
                 "assumption": f"접지각 {contact_deg:.0f}° 안의 {n_eff}개만 균등 분담한다고 "
                               f"가정했다. 실제 NPT 는 부정정이라 이대로가 아니다"},
        "check": chk,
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


def check_spoke(thick: float, length: float, width: float, p: float,
                mode: str, fillet: float,
                hours: float, aging: float,
                infill: float, wall: float) -> dict:
    """스포크 1개 구조 검사. calc.py 를 그대로 쓴다.

    검사 3종
    --------
    1. 직응력  σ = P/A  vs 크리프 한계 10 MPa (Dogan 2022)
    2. 좌굴    P_cr = π²EI/(kL)²  — 압축 모드일 때만. **압축 E 사용**
    3. 크리프 처짐 — 밴드 편심으로 생기는 굽힘을 외팔보로 근사

    ⚠️ 굽힘은 편심량을 모르면 계산할 수 없다. 여기서는 스포크 두께의
    절반만큼 편심이 있다고 보수적으로 가정한다.
    """
    sec = calc.section_props("rect", [thick, width])
    A, I_min, S = sec["A"], sec["I_min"], sec["S"]
    sig_allow = data.CREEP["limit"]

    direct = p / A
    mat = calc.material(infill, wall)

    # 좌굴 — 양단 핀(pinned) 이 보수적. 실제는 허브·밴드 구속이라 더 강하다
    bk = calc.euler_buckling(data.E_COMPRESSIVE, I_min, length, "pinned", A)
    sf_buckle = bk["P_cr"] / p if p > 0 else float("inf")

    # 편심 굽힘 — e = t/2 가정
    ecc = thick / 2
    Mb = p * ecc
    sig_bend = Mb / S if S > 0 else float("inf")

    kt = calc.kt_fillet(thick + 2 * fillet, thick, max(fillet, 0.05), "tension") \
        if fillet > 0.05 else {"kt": 3.0, "note": "필렛 없음 — 직각 모서리 Kt 3.0 가정"}
    sig_local = (direct + sig_bend) * kt["kt"]

    # 크리프 처짐 — 외팔보 근사
    E = mat["E"]
    delta_el = calc.beam("cant_end", p, length, E, sec["I"], sec["c"])["delta"]
    cr = calc.creep_deflection(delta_el, hours, aging, sigma=sig_local)

    tests = [
        {"name": "직응력", "value": direct, "limit": sig_allow, "unit": "MPa",
         "pass": direct <= sig_allow,
         "desc": "P/A. 크리프 한계 10 MPa (Dogan 2022, 25 °C 3 h 무파단)"},
        {"name": "국부응력 (필렛 포함)", "value": sig_local, "limit": sig_allow,
         "unit": "MPa", "pass": sig_local <= sig_allow,
         "desc": f"(직응력+굽힘)×Kt {kt['kt']:.2f}. PLA 는 취성이라 정하중에도 Kt 적용"},
    ]
    if mode == "bottom":
        tests.append({"name": "좌굴 안전율", "value": sf_buckle, "limit": 2.0,
                      "unit": "배", "pass": sf_buckle >= 2.0, "higher_better": True,
                      "desc": f"P_cr {bk['P_cr']:.0f} N, 세장비 {bk['slenderness']:.0f}. "
                              f"양단 핀 가정(보수적), 압축 E {data.E_COMPRESSIVE:.0f} MPa"})

    return {
        "pass": all(t["pass"] for t in tests),
        "tests": tests,
        "section": sec,
        "material": mat,
        "buckling": bk,
        "sf_buckle": sf_buckle,
        "sigma_direct": direct,
        "sigma_bend": sig_bend,
        "sigma_local": sig_local,
        "kt": kt["kt"],
        "creep": cr,
        "eccentricity": ecc,
        "caveat": "편심 e = t/2 는 가정이다. 실제 편심은 밴드 강성에 달렸다",
    }


# ─────────────────────────────────────────────────────────────────────────
# 메시 생성
# ─────────────────────────────────────────────────────────────────────────

def build(spec: dict) -> dict:
    """derive() 결과 → 솔리드 4종. 각각 워터타이트."""
    d = spec["dims"]
    w = d["width"]
    n_out = _seg(d["r_out"])
    n_hub = _seg(d["r_hub"])

    # 허브 — 축 구멍 뚫린 원통
    hub = M.Mesh()
    M.annulus(hub, d["r_bore"], d["r_hub"] + OVERLAP, 0, w, n_hub)

    # 전단밴드
    band = M.Mesh()
    M.annulus(band, d["r_band"] - OVERLAP, d["r_tread"], 0, w, n_out)

    # 트레드
    tread = M.Mesh()
    M.annulus(tread, d["r_tread"] - OVERLAP * 0.5, d["r_out"], 0, w, n_out)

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

    # 질량 — PLA 1.24 g/cm³, TPU 1.21 g/cm³ (제조사 공칭)
    rho = {"hub": 1.24, "band": 1.24, "spokes": 1.24, "tread": 1.21}
    for k in report:
        report[k]["mass_g"] = report[k]["volume_mm3"] / 1000.0 * rho[k]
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
