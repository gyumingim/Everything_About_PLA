"""휠 하중분담 해석 — 접지각 가정을 **구조 계산으로 대체한다**.

    python wheel_fea.py            # 기본 제원 리포트 + 스윕

무엇을 푸는가
-------------
`wheel.py` 는 스포크당 하중을 이렇게 정한다:

    n_eff = spokes × contact_deg / 360      (contact_deg = 40° 기본값)
    p_spoke = load / n_eff

이 `contact_deg` 는 **실측 0건의 임의값**이고(`req~contact-angle~1`), 스포크당 하중
전체가 여기 비례한다. 이 저장소의 **최대 미해결 가정**이다.

그런데 이것은 원래 가정할 문제가 아니라 **풀 수 있는 구조 문제**다. 접지에서 몇 개의
스포크가 하중을 나눠 받는지는 **전단밴드(림)와 스포크의 상대강성**이 정한다. 밴드가
무한히 뻣뻣하면 전 스포크가 균등 분담하고, 밴드가 무르면 접지 바로 위 스포크 하나가
전량 받는다. 그 사이 어디인지는 계산으로 나온다.

여기서 하는 일: 밴드를 원환 보로, 스포크를 방사 보로 모델링하고 접지에 반력을 걸어
**스포크별 축력을 실제로 뽑는다.** 그리고 그것을 `wheel.py` 의 `n_eff` 와 대조한다.

모델과 그 한계 (정직하게)
-------------------------
- **2D 평면 프레임.** 휠 자체 평면 안의 거동만 본다. 면외(캠버·측력) 거동은 안 본다.
- **허브는 강체·접지**로 본다. 축이 반력점이므로 자유물체도가 맞고, 허브는 스포크보다
  훨씬 두꺼운 환이라 강체 가정이 보수적이지도 비보수적이지도 않다.
- **트레드(TPU)를 모델에 넣지 않는다.** 트레드는 PLA 밴드보다 2 자릿수 무르고
  (E 46 MPa vs 1370 MPa) 접지압을 **퍼뜨리는** 역할을 한다. 빼면 접지가 더 집중되고
  분담 스포크 수가 **적게** 나온다 → **보수적**이다. 이 방향을 확인하려면
  `contact_arc_deg` 를 키워 보면 된다(그 결과도 이 모듈이 낸다).
- **선형탄성·소변형.** 좌굴 후 거동, 접촉 비선형은 안 본다.
- **E 는 분담비에 거의 영향이 없다** — 밴드와 스포크가 같은 재료라 강성비에서 상쇄된다.
  그 사실 자체를 `sensitivity()` 가 수치로 확인한다.
"""
from __future__ import annotations

import math

import data
import fea
import wheel

# 밴드 원주를 스포크 피치당 몇 조각으로 자를 것인가. 원환 수렴은 `test_fea.py` §8 에서
# n=256 에 0.01 % 였다. 스포크 12개 × 8 = 96 조각이면 그 곡선 위에 있다.
SEG_PER_PITCH = 8


def build(od=200.0, width=40.0, bore=20.0, spokes=12, spoke_t=3.8,
          hub_t=None, band_t=None, tread_t=None, hub_ratio=None,
          load=None, E=None, seg=SEG_PER_PITCH, contact_arc_deg=0.0,
          phase=0.0, tangential=0.0):
    """휠 평면 프레임 모델을 만든다. 치수 유도는 `wheel.py` 와 같은 규칙이다.

    `contact_arc_deg` : 접지 반력을 퍼뜨릴 원호 각도. 0 이면 **점 접지**(가장 보수적).
    `phase` : 스포크 배열을 접지 대비 얼마나 돌릴지. **0 = 접지 바로 위에 스포크**,
              0.5 = 스포크와 스포크의 **정중앙**에 접지. 단위는 스포크 피치.
    `tangential` : 접지 접선력 [N] (제동·선회·구동). 접지점에서 **+x 방향**으로 건다.

    **왜 접선력이 필요한가**: 제동·선회에서 접지에는 `F = μ·N` 이 걸리고, 그것이
    `T = F·r_out` 의 토크로 스포크를 통해 허브에 전달된다. 방사형 스포크는 토크를
    **굽힘**으로 받는다(축력이 아니다). 이 하중경로는 2026-08-15 까지 이 저장소
    어디에서도 검사되지 않았다 — `calc.load_cases()` 가 접선력을 내기 시작하면서
    비로소 검사할 대상이 생겼다.

    **왜 phase 가 필요한가**: 휠은 굴러간다. 접지가 스포크 바로 아래일 때는 그 스포크가
    순수 압축을 받고, 스포크 사이일 때는 밴드가 휘면서 양옆 스포크가 **굽힘**을 받는다.
    둘은 다른 파손 모드이고 **어느 쪽이 나쁜지는 제원마다 다르다.** 초판은 phase 를
    두지 않아 우연히 정렬된 경우만 봤고, 스포크 6개 구성에서 축력이 작게 나오는 것을
    '하중분담이 좋다'로 오독했다(실제로는 굽힘으로 넘어간 것) — `worst_phase()` 가
    이제 한 바퀴를 쓸어 최악을 찾는다.
    """
    if load is None:
        import calc
        load = calc.DESIGN_LOAD_N
    if E is None:
        E = data.E_COMPRESSIVE          # 스포크가 압축 지배라 압축 계수

    r_out = od / 2.0
    r_bore = bore / 2.0
    if tread_t is None:
        tread_t = round(min(6.0, max(1.2, od * 0.010)), 1)
    if band_t is None:
        band_t = round(od * 0.030, 1)
    if hub_t is None:
        hub_ratio = wheel.HUB_RATIO if hub_ratio is None else hub_ratio
        hub_t = round(max(3.0, od * hub_ratio / 2.0 - r_bore), 1)
    r_hub = r_bore + hub_t
    r_band = r_out - tread_t - band_t          # 밴드 안쪽 = 스포크 끝
    if r_band <= r_hub:
        raise ValueError("스포크 자리가 없다 (허브 %.1f ≥ 밴드 안쪽 %.1f)"
                         % (r_hub, r_band))
    r_band_mid = r_band + band_t / 2.0         # 밴드 중립축 반경

    # 단면: 휠 평면 안의 굽힘이므로 **깊이는 반경방향/접선방향 치수**다.
    #  밴드 — 깊이 = band_t(반경방향), 폭 = width(축방향)
    #  스포크 — 깊이 = spoke_t(접선방향), 폭 = width(축방향)  ← wheel.py 의 약축과 동일
    A_b, I_b, c_b = fea.rect(width, band_t)
    A_s, I_s, c_s = fea.rect(width, spoke_t)

    f = fea.Frame()
    nb = spokes * seg
    # 접지를 항상 정확히 아래(−y)에 두고 **스포크 배열을 phase 만큼 돌린다.**
    # 밴드 절점은 접지 절점이 반드시 존재하도록 아래를 기준으로 깐다.
    off = 2.0 * math.pi * (phase % 1.0) / spokes      # 라디안, 스포크 피치의 phase 배
    band = []
    for k in range(nb):
        th = -math.pi / 2.0 + 2.0 * math.pi * k / nb
        band.append(f.node(r_band_mid * math.cos(th), r_band_mid * math.sin(th)))
    for k in range(nb):
        f.beam(band[k], band[(k + 1) % nb], E, A_b, I_b, c=c_b)

    # 스포크: 허브 원 -> 밴드. phase 가 0 이 아니면 밴드 부착점이 절점 사이에 오므로
    # 가장 가까운 밴드 절점에 붙인다(이산화 오차는 seg 를 키우면 준다).
    spoke_elems, hub_nodes, spoke_band = [], [], []
    for s in range(spokes):
        k = int(round((s * seg + off / (2.0 * math.pi) * nb))) % nb
        bk = band[k]
        th = -math.pi / 2.0 + 2.0 * math.pi * k / nb
        hn = f.node(r_hub * math.cos(th), r_hub * math.sin(th))
        hub_nodes.append(hn)
        spoke_band.append(bk)
        spoke_elems.append(f.beam(hn, bk, E, A_s, I_s, c=c_s))
        f.fix(hn)

    # 접지 반력: 밴드 절점 0 이 정확히 아래(−y)다.
    ground = band[0]
    if contact_arc_deg <= 0:
        f.load(ground, fy=+load, fx=tangential)    # 점 접지 — 지면이 위로 민다
        contact = [ground]
    else:
        half = math.radians(contact_arc_deg) / 2.0
        gi = band.index(ground)
        contact = [band[(gi + d) % nb] for d in range(-nb, nb)
                   if abs(2.0 * math.pi * d / nb) <= half]
        contact = sorted(set(contact))
        for n in contact:
            f.load(n, fy=+load / len(contact), fx=tangential / len(contact))

    L_spoke = r_band_mid - r_hub
    note = fea.Frame.slenderness_note(L_spoke, spoke_t)
    if note:
        f.warn("스포크: " + note)
    return {
        "frame": f, "band": band, "hub": hub_nodes, "spokes": spoke_elems,
        "spoke_band": spoke_band, "phase": phase,
        "ground": ground, "contact": contact, "load": load, "E": E,
        "tangential": tangential,
        "geom": {"od": od, "width": width, "bore": bore, "spokes": spokes,
                 "spoke_t": spoke_t, "hub_t": hub_t, "band_t": band_t,
                 "tread_t": tread_t, "r_hub": r_hub, "r_band": r_band,
                 "r_band_mid": r_band_mid, "spoke_len": L_spoke},
    }


def load_sharing(model=None, **kw):
    """스포크별 축력을 뽑아 **실효 분담 개수**를 낸다.

    `n_eff_fea = 총하중 / |가장 큰 스포크 축력|`

    왜 이 정의인가: `wheel.py` 가 `p_spoke = load / n_eff` 로 쓰므로, **가장 많이 받는
    스포크의 하중**이 설계를 지배한다. 그 스포크가 P/n 을 받으면 n 이 곧 실효 분담수다.
    평균으로 정의하면 최악 스포크를 숨기게 되어 설계에 쓸 수 없다."""
    m = model if model is not None else build(**kw)
    r = m["frame"].solve()
    P = m["load"]
    n_band_el = len(m["band"])          # 밴드 요소가 요소목록 앞쪽 전부다
    band_sigma = max(r.stress(e) for e in range(n_band_el))
    band_worst = max(range(n_band_el), key=lambda e: r.stress(e))
    forces = []
    for s, eid in enumerate(m["spokes"]):
        n_ax = r.axial(eid)                # 인장 +, 압축 −
        th = 360.0 * s / m["geom"]["spokes"]
        forces.append({"spoke": s, "angle_deg": th, "axial": n_ax,
                       "stress": r.stress(eid)})
    fmax = max(abs(x["axial"]) for x in forces)
    comp = [x for x in forces if x["axial"] < 0]
    tens = [x for x in forces if x["axial"] > 0]
    n_eff = P / fmax if fmax > 0 else float("inf")
    # '유효하게 참여하는' 스포크: 최대치의 절반 이상을 받는 것들.
    # 임계값 0.5 는 관행이며 근거없음 — 그래서 분포 전량을 같이 낸다.
    active = [x for x in forces if abs(x["axial"]) >= 0.5 * fmax]
    spoke_sigma = max(x["stress"] for x in forces)
    return {
        # ⚠️ 'sigma_max' 라는 키는 **일부러 없다**(D-53). 초판은 스포크 성분값을
        # 그 이름으로 내보냈다 — 최댓값이 아닌 것에 최댓값 이름이 붙어 있으면
        # 새 소비자가 밴드 지배 케이스를 3배 과소로 읽는다. D-33 이 정확히
        # 그렇게(잘못된 열을 읽어서) 났다. 성분은 성분 이름으로만 낸다.
        "n_eff_fea": n_eff, "f_max": fmax,
        "sigma_spoke": spoke_sigma, "sigma_band": band_sigma,
        "sigma_gov": max(spoke_sigma, band_sigma),
        "governs": "band" if band_sigma > spoke_sigma else "spoke",
        "band_worst_elem": band_worst,
        "forces": forces, "n_active_half": len(active),
        "compression": len(comp), "tension": len(tens),
        "sum_compression": sum(x["axial"] for x in comp),
        "sum_tension": sum(x["axial"] for x in tens),
        "warnings": r.warnings, "load": P, "tangential": m.get("tangential", 0.0),
        "geom": m["geom"],
        "worst_angle": max(forces, key=lambda x: abs(x["axial"]))["angle_deg"],
    }


def worst_phase(n_phase=17, **kw):
    """스포크 피치 한 칸을 쓸어 **최악 위상**을 찾는다.

    왜 필수인가: 휠은 굴러가므로 접지는 스포크 바로 아래(phase 0)와 스포크 사이
    (phase 0.5) 사이를 **매 회전 지난다.** 두 상태의 파손 모드가 다르다 —
    정렬됐을 때는 순수 압축, 어긋났을 때는 밴드가 휘며 스포크에 **굽힘**이 실린다.
    실측: ⌀200·스포크 12·t 5.0 에서 σ_max 가 phase 0.00 에서 2.37 MPa,
    phase 0.25 에서 **8.59 MPa** 로 3.6배다. **정렬된 경우만 보면 설계가 무너진다.**

    대칭성상 한 피치의 절반(0~0.5)만 쓸면 되지만, 이산 부착(가장 가까운 밴드 절점)
    때문에 완전 대칭이 아니라 한 피치 전량을 쓴다."""
    out = []
    for i in range(n_phase):
        ph = i / float(n_phase - 1)
        r = load_sharing(phase=ph, **kw)
        out.append({"phase": ph,
                    "sigma_spoke": r["sigma_spoke"], "sigma_band": r["sigma_band"],
                    "sigma_gov": r["sigma_gov"], "governs": r["governs"],
                    "n_eff": r["n_eff_fea"], "f_max": r["f_max"], "res": r})
    worst = max(out, key=lambda x: x["sigma_gov"])
    best = min(out, key=lambda x: x["sigma_gov"])

    # ⚠️ **`worst["n_eff"]` 를 지배 분담수로 쓰지 마라.**
    #
    # `worst` 는 **σ_gov 가 최대인 위상**이다. 그런데 σ_gov 는 거의 항상 밴드가
    # 지배하고, 밴드 응력이 최대인 위상은 접지가 스포크 **사이**(phase 0.5)일 때다.
    # 바로 그 위상에서 스포크 축력은 **최소**이므로 `n_eff` 는 **최대**가 된다.
    #
    # 실측(⌀200·폭40·490.5 N, 위상 0→0.5→1):
    #   스포크 12: n_eff  1.15 1.19 1.32 1.55 **1.95** 1.55 1.32 1.19 1.15
    #                     ↑ 설계를 지배하는 값        ↑ worst["n_eff"] 가 주는 값
    #
    # D-25 가 `N_EFF_CAP = 1.9` 를 잡을 때 이 표의 **1.95 쪽**을 읽었다.
    # 설계에 필요한 것은 **위상 최소**다 — `p_spoke = load/n_eff` 이므로 n_eff 가
    # 작을수록 스포크 하중이 크고, 그것이 최악이다. D-33.
    n_eff_min = min(x["n_eff"] for x in out)
    n_eff_at_worst_sigma = worst["n_eff"]
    return {"worst": worst, "best": best, "sweep": out,
            "n_eff_min": n_eff_min,
            "n_eff_at_worst_sigma": n_eff_at_worst_sigma,
            "n_eff_phase": min(out, key=lambda x: x["n_eff"])["phase"],
            "sigma_ratio": worst["sigma_gov"] / max(1e-12, best["sigma_gov"]),
            "note": "설계용 분담수는 **n_eff_min** 이다. worst['n_eff'] 는 "
                    "σ 최대 위상의 값이고 그 위상은 스포크 하중이 가장 가벼운 "
                    "곳이다 — 그것을 쓰면 비보수다(D-33)"}


def spoke_torque_hand(geom, tangential, r_out):
    """접선력이 만드는 **스포크 굽힘응력**의 손계산.

        T = F·r_out                       접지 토크
        f = T / (n · r_band_mid)          스포크 1개가 밴드 끝에서 받는 접선력
        M = f · spoke_len                 방사 스포크는 캔틸레버다
        σ = M / S_min,  S_min = w·t²/6    **약축** — 접선 방향 굽힘이다

    토크가 스포크에 **균등 분배된다**고 본 값이라 실제(부정정)와 다르다.
    FEA 와 대조하는 것이 이 함수의 존재 이유다."""
    n = geom["spokes"]
    T = abs(tangential) * r_out
    f_spoke = T / (n * geom["r_band_mid"]) if n and geom["r_band_mid"] else 0.0
    M = f_spoke * geom["spoke_len"]
    S_min = geom["width"] * geom["spoke_t"] ** 2 / 6.0
    return {"torque": T, "f_per_spoke": f_spoke, "M": M, "S_min": S_min,
            "sigma": M / S_min if S_min else float("inf")}


def band_hand_bounds(geom, load):
    """밴드 굽힘응력의 **손계산 상하한**. FEA 를 믿기 전에 이것과 대조한다.

    접지가 스포크 사이 정중앙일 때, 밴드는 인접 스포크 두 개 사이를 잇는 보이고
    중앙에 집중하중 P 를 받는다. 스팬은 그 호길이다:

        L = 2π·r_band_mid / spokes

    스포크가 밴드를 **완전 고정**하면 M = PL/8, **단순지지**면 M = PL/4 다.
    실제 구속은 그 사이(스포크가 유한한 회전강성을 준다)이므로

        σ(고정-고정)  ≤  σ_FEA  ≤  σ(단순지지)

    이 성립해야 한다. 이 부등식이 깨지면 FEA 모델이 틀린 것이다.
    """
    L = 2.0 * math.pi * geom["r_band_mid"] / geom["spokes"]
    A, I, c = fea.rect(geom["width"], geom["band_t"])
    lo = (load * L / 8.0) * c / I          # 양단고정
    hi = (load * L / 4.0) * c / I          # 단순지지
    return {"span_mm": L, "sigma_fixfix": lo, "sigma_simple": hi, "I": I, "c": c}


def equivalent_contact_deg(res):
    """FEA 실효 분담수를 `wheel.py` 의 접지각 언어로 되돌린다.

    `n_eff = spokes × deg / 360` 의 역산 = **이 구조가 실제로 행동하는 접지각**."""
    return 360.0 * res["n_eff_fea"] / res["geom"]["spokes"]


def sensitivity(**kw):
    """분담비가 무엇에 민감한지 실제로 흔들어 본다.

    E 는 밴드·스포크가 같은 재료라 강성비에서 상쇄돼야 한다 — 그 예상을 검사한다.
    분담을 실제로 지배하는 것은 **밴드/스포크 강성비**이며 그것은 두께비가 정한다."""
    base = load_sharing(**kw)
    out = {"base": base, "E": [], "band_t": [], "spoke_t": [], "contact_arc": []}
    for E in (data.E_COMPRESSIVE, data.E_TENSILE, 500.0):
        r = load_sharing(**dict(kw, E=E))
        out["E"].append({"E": E, "n_eff": r["n_eff_fea"]})
    for bt in (2.0, 4.0, 6.0, 9.0, 12.0):
        r = load_sharing(**dict(kw, band_t=bt))
        out["band_t"].append({"band_t": bt, "n_eff": r["n_eff_fea"]})
    for st in (2.0, 3.0, 3.8, 5.0, 7.0):
        r = load_sharing(**dict(kw, spoke_t=st))
        out["spoke_t"].append({"spoke_t": st, "n_eff": r["n_eff_fea"]})
    for ca in (0.0, 10.0, 20.0, 40.0):
        r = load_sharing(**dict(kw, contact_arc_deg=ca))
        out["contact_arc"].append({"arc_deg": ca, "n_eff": r["n_eff_fea"]})
    return out


def _fmt_report(res):
    g = res["geom"]
    L = []
    A = L.append
    A("=" * 78)
    A("휠 하중분담 FEA — ⌀%.0f · 폭 %.0f · 스포크 %d개 t=%.1f · 밴드 %.1f · 하중 %.1f N"
      % (g["od"], g["width"], g["spokes"], g["spoke_t"], g["band_t"], res["load"]))
    A("=" * 78)
    A("  스포크별 축력 (인장 +, 압축 −)")
    for x in res["forces"]:
        bar = "#" * int(round(abs(x["axial"]) / max(1e-9, res["f_max"]) * 40))
        A("   %3.0f°  %9.1f N  σ %6.2f MPa  %s"
          % (x["angle_deg"], x["axial"], x["stress"], bar))
    A("-" * 78)
    A("  최대 축력          %.1f N  (%.0f° 스포크)" % (res["f_max"], res["worst_angle"]))
    A("  스포크 최대 응력   %.3f MPa" % res["sigma_spoke"])
    A("  **밴드 최대 응력   %.3f MPa**  -> 지배 부재: %s"
      % (res["sigma_band"], "밴드" if res["governs"] == "band" else "스포크"))
    A("  압축 %d개 합 %.1f N · 인장 %d개 합 %.1f N"
      % (res["compression"], res["sum_compression"],
         res["tension"], res["sum_tension"]))
    A("  **n_eff (FEA)      %.3f**   = 총하중 / 최대 스포크 축력" % res["n_eff_fea"])
    A("  최대치의 50 %% 이상 받는 스포크: %d개" % res["n_active_half"])
    A("  등가 접지각        %.1f°   (wheel.py 언어로 되돌린 값)"
      % equivalent_contact_deg(res))
    for w in res["warnings"]:
        A("  ⚠️ %s" % w)
    A("=" * 78)
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass
    res = load_sharing()
    print(_fmt_report(res))
    print()
    s = sensitivity()
    print("민감도 — n_eff 가 무엇에 반응하는가")
    print("-" * 78)
    print("  E [MPa]      : " + " · ".join("%.0f→%.3f" % (d["E"], d["n_eff"])
                                           for d in s["E"]))
    print("  밴드두께[mm] : " + " · ".join("%.1f→%.3f" % (d["band_t"], d["n_eff"])
                                          for d in s["band_t"]))
    print("  스포크두께   : " + " · ".join("%.1f→%.3f" % (d["spoke_t"], d["n_eff"])
                                          for d in s["spoke_t"]))
    print("  접지원호[°]  : " + " · ".join("%.0f→%.3f" % (d["arc_deg"], d["n_eff"])
                                          for d in s["contact_arc"]))


def verify_closed_form(spec, n_phase=13, seg=8):
    """`wheel.derive()` 의 **폐형식 결과가 FEA 를 감싸는가**를 실제로 확인한다.

    왜 필요한가 — 두 오차가 우연히 상쇄되고 있다
    ---------------------------------------------
    `wheel.py` 는 아직 `n_eff = spokes × contact_deg/360`(접지각 40°)을 쓴다.
    배치 5 의 FEA 는 그 가정이 **낙관**임을 보였다(스포크 12개에서 하중 29 % 과소평가).
    그런데 폐형식은 동시에 **보수적인** 가정도 쓴다 — 편심 `e = t/2` 를 최악으로 잡아
    `σ_b = 3P/(w·t)` 로 직응력의 정확히 3배를 만든다.

    실측(⌀200): 폐형식 σ **9.95** MPa vs FEA 최악위상 **6.35~7.79** MPa.
    **폐형식이 위에 있다 — 하지만 그것은 두 오차가 상쇄된 결과이지 설계된 여유가 아니다.**
    제원이 바뀌면 상쇄가 깨질 수 있다. 그래서 **매 실행 확인**한다.

    이 함수를 `derive()` 안에서 부르지 않는 이유: FEA 1회가 약 0.15 s 라
    검사 스위트(수백 회 호출)가 수십 초가 된다. **핫 패스가 아니라 게이트에서** 돈다.
    """
    d = spec["dims"]
    load = spec["load"]["design"]
    # **유도된 제원을 전부 넘긴다.** 초판은 od/width/bore/spokes/spoke_t/band_t
    # 만 넘겨서 `hub_t`·`tread_t` 가 `build()` 기본값으로 떨어졌다 — 즉
    # **유도된 휠이 아니라 다른 휠을 검증**하고 있었다. 실측: `hub_ratio=0.30`
    # 으로 유도하면 r_hub 30.0 인데 FEA 모델은 45.0 이었다(D-35).
    sw = worst_phase(n_phase=n_phase, seg=seg, spokes=d["spokes"],
                     spoke_t=d["spoke_t"], band_t=d["band_t"],
                     hub_t=d["hub_t"], tread_t=d["tread_t"],
                     od=d["r_out"] * 2, width=d["width"],
                     bore=d["r_bore"] * 2, load=load)
    fea_sig = sw["worst"]["sigma_gov"]
    cf_sig = spec["check"]["sigma_local"]
    band_cf = spec["check_band"]["sigma_simple"]

    # **성분별로 갈라 비교한다.** 초판은 `max(폐형식) >= max(FEA)` 였는데,
    # FEA 는 검사한 전 구성에서 **밴드가 지배**했다. 그러면 그 비교는 사실상
    # 밴드 대 밴드가 되고 **스포크 예측은 한 번도 대조되지 않는다** — D-33 의
    # `n_eff` 오류가 이 게이트를 통과한 이유다. 게이트가 잡으라고 만든 오차
    # 부류를 **구조적으로** 못 잡고 있었다(D-34).
    #
    # 위상 최대도 성분별로 따로 잡는다 — 스포크가 최악인 위상과 밴드가 최악인
    # 위상이 다르다(스포크는 접지 정렬 phase 0, 밴드는 스포크 사이 phase 0.5).
    fea_spoke = max(x["sigma_spoke"] for x in sw["sweep"])
    fea_band = max(x["sigma_band"] for x in sw["sweep"])
    ph_spoke = max(sw["sweep"], key=lambda x: x["sigma_spoke"])["phase"]
    ph_band = max(sw["sweep"], key=lambda x: x["sigma_band"])["phase"]
    ok_spoke = cf_sig >= fea_spoke
    ok_band = band_cf >= fea_band
    bad = []
    if not ok_spoke:
        bad.append("스포크: 폐형식 %.3f < FEA %.3f (위상 %.2f)"
                   % (cf_sig, fea_spoke, ph_spoke))
    if not ok_band:
        bad.append("밴드: 폐형식 %.3f < FEA %.3f (위상 %.2f)"
                   % (band_cf, fea_band, ph_band))
    # ── 지배 케이스(조합 = 수직 + 접선) FEA 포락 (D-57) ────────────────
    # D-48 이후 **조합이 전 구성 지배**인데, 접선 경로의 폐형식(σ_v + σ_torque)
    # 은 손공식으로만 검증되고 FEA 대조가 없었다 — 감사 F1b 가 지적한 잔재.
    # 지배 케이스야말로 포락이 필요하다. governing_case 와 **같은 하중 쌍**
    # (조합 N·Ft, dyn 미적용 — governing 도 케이스 원값을 쓴다)으로 위상을
    # 쓸고, 폐형식 조합 σ_total 이 FEA 스포크 최대를 감싸는지 본다.
    gov = spec.get("check_cases", {})
    comb = (gov.get("per_case") or {}).get("combined")
    comb_env = None
    if comb:
        sw_t = worst_phase(n_phase=n_phase, seg=seg, spokes=d["spokes"],
                           spoke_t=d["spoke_t"], band_t=d["band_t"],
                           hub_t=d["hub_t"], tread_t=d["tread_t"],
                           od=d["r_out"] * 2, width=d["width"],
                           bore=d["r_bore"] * 2, load=comb["N"],
                           tangential=comb["Ft"])
        fea_comb_spoke = max(x["sigma_spoke"] for x in sw_t["sweep"])
        comb_env = {"closed_form": comb["sigma_total"],
                    "fea_spoke": fea_comb_spoke,
                    "ratio": comb["sigma_total"] / fea_comb_spoke
                             if fea_comb_spoke else float("inf"),
                    "ok": comb["sigma_total"] >= fea_comb_spoke}
        ok_spoke = ok_spoke and comb_env["ok"]
        if not comb_env["ok"]:
            bad.append("조합(지배): 폐형식 %.3f < FEA 스포크 %.3f"
                       % (comb["sigma_total"], fea_comb_spoke))

    return {
        "closed_form_spoke": cf_sig, "closed_form_band": band_cf,
        "fea_spoke": fea_spoke, "fea_band": fea_band,
        "combined_envelope": comb_env,
        "phase_spoke": ph_spoke, "phase_band": ph_band,
        "ratio_spoke": cf_sig / fea_spoke if fea_spoke else float("inf"),
        "ratio_band": band_cf / fea_band if fea_band else float("inf"),
        "envelops_spoke": ok_spoke, "envelops_band": ok_band,
        "fea_worst": fea_sig, "fea_governs": sw["worst"]["governs"],
        "fea_phase": sw["worst"]["phase"],
        "n_eff_min": sw["n_eff_min"],
        "envelops": ok_spoke and ok_band,
        "margin": min(cf_sig - fea_spoke, band_cf - fea_band),
        "ratio": min(cf_sig / fea_spoke if fea_spoke else float("inf"),
                     band_cf / fea_band if fea_band else float("inf")),
        "why": " · ".join(bad) if bad else
               ("스포크 %.2f/%.2f = %.2f배(위상 %.2f) · 밴드 %.2f/%.2f = %.2f배"
                "(위상 %.2f) · FEA 지배 %s"
                % (cf_sig, fea_spoke, cf_sig / max(fea_spoke, 1e-12), ph_spoke,
                   band_cf, fea_band, band_cf / max(fea_band, 1e-12), ph_band,
                   sw["worst"]["governs"])),
    }
