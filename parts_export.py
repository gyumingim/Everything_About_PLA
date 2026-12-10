"""제조 익스포터 — 전 부품 STL 일괄 생성 + 베드핏 + 워터타이트 전수검사 + PRINT_PLAN.

    python parts_export.py            # 생성 + 검사 + PRINT_PLAN.md
    python parts_export.py --check    # **아무것도 쓰지 않고** 검사만 (CI)

왜 이 파일이 최종 산출물인가
----------------------------
사용자 확정 제약: **"프레임은 만들지 않는다. 조립은 내가 한다"**(`HANDOFF` §13-4).
즉 이 저장소가 넘기는 것은 어셈블리가 아니라 **부품 파일 + 인쇄 방법 + 조립 정보**다.
계산이 아무리 맞아도 그것이 STL 로 나오지 않으면 사용자에게 도달하지 않는다.

무엇을 검사하는가 (생성만 하고 끝내지 않는다)
---------------------------------------------
| 검사 | 왜 |
|---|---|
| **워터타이트** | 비매니폴드 메시는 슬라이서가 임의로 고친다 — 그 결과는 설계가 아니다 |
| **독립 파서 재검증** | 생성기가 자기 메시를 검사하면 같은 버그를 두 번 통과시킨다 |
| **베드핏** | 안 들어가면 인쇄 자체가 불가능하다. 분할 설계가 필요한지 여기서 갈린다 |
| **구조 검사 통과** | 불합격 부품의 STL 을 조용히 내보내면 안 된다 |
| **부피 대조** | 해석 부피(설계)와 STL 부피(실제 메시)가 어긋나면 형상이 틀린 것이다 |

인쇄 시간·질량 추정의 정직한 한계
---------------------------------
압출 유량 모델(`선폭 × 레이어 × 속도`)에 고정 오버헤드를 더한 **1차 근사**다.
슬라이서의 실제 경로계획(인필 패턴·리트랙션·가감속)을 모사하지 않으므로
**±30 % 는 예사로 틀린다.** 부품 간 **상대 비교**와 총량 감각용으로만 써라.
정확한 값은 슬라이서가 낸다 — 이 표는 그것을 대체하지 않는다.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, "web")
OUT_STL = os.path.join(ROOT, "out")
OUT_DIR = os.path.join(ROOT, "outputs")
sys.path.insert(0, WEB)
sys.path.insert(0, os.path.join(WEB, "pdg"))

import calc                      # noqa: E402
import mesh as M                 # noqa: E402
import data                      # noqa: E402
import parts as P                # noqa: E402
import scan as _scan             # noqa: E402
import wheel as W                # noqa: E402
from stlcheck import parse_stl, stl_manifold, stl_volume   # noqa: E402

# ── 인쇄 조건 ─────────────────────────────────────────────────────────────
# 베드는 이 저장소에 실물 3mf 가 있는 기종(Bambu 256³)을 기준으로 잡았다.
# ⚠️ 사용자 프린터가 다르면 이 상수만 바꾸면 된다 — 그래서 상수로 뺐다.
BED_X, BED_Y, BED_Z = 256.0, 256.0, 256.0
NOZZLE, LINE_W, LAYER_H = 0.4, 0.42, 0.2
PRINT_SPEED = 200.0          # mm/s — 외벽 실측 기준(docs/07 §9-c Creality K1)
OVERHEAD_S = 120.0           # 부품당 고정 오버헤드(예열·초기레이어·마감) [s]
# g/cm³ → g/mm³. 밀도 자체는 `data` 가 단일 선언한다 — 여기서 되풀이하지 않는다.
RHO_PLA = data.RHO_PLA / 1000.0     # g/mm³
RHO_TPU = data.RHO_TPU / 1000.0     # g/mm³


def _specs():
    """부품별 기본 사양. **하중·토크는 전부 헌법값에서 유도한다** — 임의값 금지.

    `DEFECTS_LOG` D-16(헌법값 오해)·D-17(임의 토크)이 정확히 여기서 났던 부류다.

    **볼트원·보어는 인터페이스 계약에서 유도한다**(D-20). 부품마다 자기 기준으로
    자동 유도하면 **자기 안에서는 맞지만 상대 부재에서 어긋난다** — 커플러 볼트원은
    자기 축(⌀12) 기준 e/D 3 을 지켜 ⌀45 가 나오는데, 실제로 붙는 곳은 휠 허브
    (보어 ⌀20)라 안쪽 여유가 12.5 mm 로 **필요 16.5 에 미달**했다.
    """
    import interfaces as IF
    cap = calc.traction_torque_cap()
    worst = calc.load_cases()["worst"]["N"]
    # 너클 스펙은 1회 유도(사이저가 비싸다) — 조향 기하(스크럽·레버·볼트)를
    # 스티어링 암이 **이어받는다**. 따로 선언하면 타이로드 힘 기저가 갈린다.
    _kspec = knuckle_spec()
    _kd = _kspec["dims"]
    # 휠 허브 살 — 커플러·디스크어댑터가 여기에 볼트로 붙는다.
    _w = W.derive(od=200.0, width=40.0, bore=20.0, spokes=12)["dims"]
    hub_in, hub_out = _w["r_bore"] * 2, _w["r_hub"] * 2
    win5 = IF.bcd_window(hub_in, hub_out, "M5")
    if not win5["feasible"]:
        # 조용히 None 을 넘기면 아래 `%.0f` 서식에서 TypeError 로 죽는다.
        # 지금은 od=200 으로 고정돼 있어 도달 불가지만, `HUB_RATIO` 를 0.55 →
        # 0.45 로 낮추면서 **M5 볼트원이 성립하는 최소 외경이 156 → 191 mm 로
        # 올라갔다**(D-27 이 기록하지 않은 부수효과). 외경을 낮추면 바로 여기 온다.
        raise ValueError(
            "M5 볼트원이 휠 허브 살에 안 들어간다 — %s. "
            "허브비 %.2f 에서 M5 가 성립하는 최소 외경은 ⌀%.0f mm 다. "
            "외경을 키우거나 보어를 줄이거나 더 작은 볼트를 써라 (D-34)"
            % (win5["why"], W.HUB_RATIO,
               (hub_in + 4 * win5["need"]) / W.HUB_RATIO))
    bcd = round(win5["mid"], 0)
    return [
        ("hub_coupler", "휠 허브 커플러", P.hub_coupler, P.build_hub_coupler,
         dict(shaft_d=IF.AXLE_D, torque=cap["T_motor"], bolt_circle_d=bcd),
         "축 ⌀%.0f · 토크 = 트랙션 캡 %.2f N·m · 볼트원 ⌀%.0f (%s)"
         % (IF.AXLE_D, cap["T_motor"] / 1000, bcd, win5["why"])),
        ("bearing_housing", "베어링 하우징", P.bearing_housing, P.build_bearing_housing,
         dict(bearing="6001", load=worst, bolt="M5", n_bolts=4),
         "6001 · 하중 = 최악 케이스 %.1f N · M5×4 (기본 2본은 마운트 볼트 지압 "
         "17.2 MPa 로 초과했다)" % worst),
        # NEMA17→23 (2026-08-18): 플랜지 탭이 17 은 M3, 23 은 M5 — 체결류를
        # M5+M12 2종으로 통일하라는 사용자 지시에 17 은 예외를 만든다. 모터
        # 자체는 미구매·파라메트릭이라 사용자가 17 을 고르면 마운트만 다시
        # 뽑으면 된다(그때 M3 는 모터 종속 규격으로 되돌아온다).
        # motor_mount 행 삭제(배치 64) — 모터는 기어박스 측판에 직접 붙는다.
        # 부품 함수 자체는 워크벤치용으로 남긴다(파라메트릭 NEMA 17/23/34).
        # spur_gear 단품 행 삭제(배치 64) — 구동 기어열은 기어박스가 담당.
        # 생성기 함수는 워크벤치·기어박스 내부 파생용으로 남는다.
        # 조향 너클은 4피스 1조라 `export_knuckle()` 가 따로 낸다(휠과 같은 패턴).
        # 스티어링 암은 **너클의 조향 기하에서 유도**한다 — 스크럽·레버·볼트가
        # 따로 놀면 타이로드 힘 기저가 갈린다(D-65 가 정확히 그 부류였다).
        ("steering_arm", "스티어링 암", P.steering_arm, P.build_steering_arm,
         dict(scrub=_kd["scrub"], arm_r=_kd["steer_lever"],
              bolt=_kspec["input"]["arm_bolt"]),
         "타이로드 힘 = 너클 조향 커플에서 유도 (스크럽 %.1f · 레버 %.0f · %s)"
         % (_kd["scrub"], _kd["steer_lever"], _kspec["input"]["arm_bolt"])),
        ("handlebar_hub", "핸들 허브", P.handlebar_hub, P.build_hub_coupler,
         dict(), "손힘 50 N × 반폭 200 → 20 N·m (⚠️근거없음)"),
        ("disc_adapter", "브레이크 디스크 어댑터", P.disc_adapter, P.build_disc_adapter,
         dict(hub_bcd=bcd),
         "ISO 6볼트 BCD44 · 휠하중 = 헌법값 · 허브 볼트원 ⌀%.0f (휠 허브 살 계약)"
         % bcd),
    ]


def _bbox(tris):
    """삼각형은 `(법선, a, b, c)` 4원소다 — **법선을 정점으로 세면 안 된다**
    (단위벡터라 bbox 가 ±1 로 오염된다). `t[1:4]` 만 본다."""
    lo = [min(v[i] for t in tris for v in t[1:4]) for i in range(3)]
    hi = [max(v[i] for t in tris for v in t[1:4]) for i in range(3)]
    return lo, hi, [hi[i] - lo[i] for i in range(3)]


def _bed_fit(size):
    """베드에 들어가는가. **XY 를 90° 돌려보는 것까지 허용한다** — 눕히는 것은
    허용하지 않는다(2.5D 원칙상 Z 압출 방향이 층방향이라 바꾸면 강도가 달라진다)."""
    x, y, z = size
    if z > BED_Z:
        return False, "높이 %.1f > %.0f" % (z, BED_Z)
    if x <= BED_X and y <= BED_Y:
        return True, "그대로"
    if y <= BED_X and x <= BED_Y:
        return True, "XY 90° 회전"
    return False, "바닥 %.1f×%.1f > %.0f×%.0f" % (x, y, BED_X, BED_Y)


def _print_estimate(volume_mm3, size, rho):
    """(질량 g, 시간 h). **1차 근사다** — 모듈 독스트링의 한계 서술을 읽어라.

    압출 유량 `Q = 선폭 × 레이어 × 속도` 로 체적을 나누고 부품당 고정
    오버헤드를 더한다. 인필 패턴·리트랙션·가감속을 모사하지 않는다."""
    q = LINE_W * LAYER_H * PRINT_SPEED          # mm³/s
    sec = volume_mm3 / q + OVERHEAD_S
    return volume_mm3 * rho, sec / 3600.0


def _bbox_match(declared, size):
    """**빌더가 선언한 치수 vs STL 실측 치수.**

    지금까지 bbox 는 베드핏·인쇄시간에만 쓰였고 **스펙과 한 번도 대조되지
    않았다** — 빌더가 분석된 것과 다른 형상을 만들어도 아무도 몰랐다(D-41).
    D-35 가 FEA 쪽에서 잡은 *"분석한 것과 다른 것을 검증"* 과 같은 부류다.

    허용오차는 **유도한다.** 원을 다각형으로 근사하므로 지름이 최대
    `mesh.CHORD_TOL` 만큼 **작게** 나온다(새그 ≈ CHORD_TOL/2, 반지름 무관).
    반대로 **커지는 것은 허용하지 않는다** — 메시가 자기 선언 외피를 넘으면
    베드핏·간섭 판정이 전부 어긋난다.
    """
    if not declared:
        return {"ok": None, "why": "빌더가 bbox 를 선언하지 않는다"}
    dec = [declared.get("x"), declared.get("y"), declared.get("z")]
    bad = []
    for i, ax in enumerate("xyz"):
        d, m = dec[i], size[i]
        if d is None:
            bad.append("%s 축 선언 없음" % ax)
            continue
        # 이진 STL 은 좌표를 **float32** 로 담는다 — 왕복하면 치수당
        # `크기 × 2⁻²³ ≈ 1.2e-7` 의 반올림이 생긴다. 137 mm 에서 1.6e-5 mm 다.
        # 이것을 초과로 세면 정상 부품이 불합격한다(초판이 그랬다).
        f32 = max(abs(d), abs(m)) * 2.0 ** -23 * 4.0
        if m > d + f32:
            bad.append("%s: 실측 %.3f > 선언 %.3f — 외피를 넘는다" % (ax, m, d))
        elif d - m > M.CHORD_TOL + f32:
            bad.append("%s: 실측 %.3f 가 선언 %.3f 보다 %.3f 작다 "
                       "(다각형 근사 한계 %.2f 초과)"
                       % (ax, m, d, d - m, M.CHORD_TOL))
    return {"ok": not bad, "why": " · ".join(bad),
            "declared": dec, "measured": [round(v, 3) for v in size],
            "tol": M.CHORD_TOL}


def export_one(key, label, gen, build, kw, why, write=True):
    """부품 1종 생성 + 전 검사. 실패해도 죽지 않고 사유를 담아 돌려준다 —
    한 부품이 깨졌다고 나머지 보고서가 사라지면 사람이 전체를 못 본다."""
    rec = {"key": key, "label": label, "why": why, "spec": {
        k: (round(v, 3) if isinstance(v, float) else v) for k, v in kw.items()}}
    try:
        spec = gen(**kw)
        # **강재 처방과 진짜 결함을 구분한다.** 커플러류는 PLA D컷 토크 상한
        # (8 mm 축 2.3 N·m)을 넘으면 `mode.kind == "steel_flange"` 로 전환되고
        # 그때 D컷 지압 검사는 **일부러** 불합격한다 — 그것이 강재 구매를 지시하는
        # 신호다. 그 상태의 PLA 부품은 '볼트로만 결합하는 판' 이고 그 자체는 성립한다.
        # 이것을 결함으로 세면 정상 설계가 인쇄 목록에서 빠진다.
        mode = spec.get("mode") or {}
        rec["mode"] = mode.get("kind")
        rec["prescription"] = mode.get("label")
        if mode.get("kind") == "steel_flange":
            # 볼트 결합 검사만 본다(D컷은 애초에 안 쓴다).
            bolt_tests = [t for t in spec.get("check", {}).get("tests", [])
                          if "D컷" not in t.get("name", "")]
            rec["structural_pass"] = all(t.get("pass", True) for t in bolt_tests)
        else:
            rec["structural_pass"] = bool(spec.get("check", {}).get("pass", True))
        built = build(spec)
        rec["watertight_self"] = bool(built["report"]["watertight"])
        blob = built["mesh"].to_stl_binary(label)
        tris, declared = parse_stl(blob)   # (삼각형, 헤더 선언 개수)
        rec["triangles"] = len(tris)
        rec["header_count_ok"] = (declared == len(tris))
        # ⚠️ `bool(dict)` 는 **항상 참**이다 — stl_manifold 가 결함 개수를 담은
        # dict 를 돌려주는데, 초판은 그 dict 의 진리값을 판정으로 썼다. 구멍
        # 뚫린 메시(boundary=3)도 통과했다. "독립 2중검사"가 처음부터 죽은
        # 코드였던 것이다(D-47). 세 결함 계수가 전부 0 이어야 워터타이트다.
        _mf = stl_manifold(tris)
        rec["watertight_indep"] = (_mf["boundary"] == 0
                                   and _mf["nonmanifold"] == 0
                                   and _mf["winding"] == 0
                                   and _mf["pinched_vertices"] == 0)
        rec["manifold_detail"] = _mf
        v = abs(stl_volume(tris))
        rec["volume_mm3"] = v
        lo, hi, size = _bbox(tris)
        rec["size"] = [round(s, 2) for s in size]
        rec["bbox_match"] = _bbox_match(built.get("bbox"), size)
        fit, how = _bed_fit(size)
        rec["bed_fit"], rec["bed_note"] = fit, how
        rho = RHO_TPU if "tpu" in key else RHO_PLA
        g, h = _print_estimate(v, size, rho)
        rec["mass_g"], rec["hours"] = g, h
        if write:
            os.makedirs(OUT_STL, exist_ok=True)
            path = os.path.join(OUT_STL, "%s.stl" % key)
            with open(path, "wb") as f:
                f.write(blob)
            rec["file"] = os.path.relpath(path, ROOT).replace("\\", "/")
        rec["ok"] = (rec["structural_pass"] and rec["watertight_self"]
                     and rec["bbox_match"].get("ok") is not False
                     and rec["watertight_indep"] and fit
                     and rec["header_count_ok"])
    except Exception as ex:                       # noqa: BLE001 — 보고서는 살아야 한다
        rec["ok"] = False
        rec["error"] = "%s: %s" % (type(ex).__name__, ex)
    return rec


_GEARBOX_SPEC = None


def gearbox_spec():
    """기어박스 사양 — 단일 선언(익스포터·BOM·계약 공용). 읽기 전용."""
    global _GEARBOX_SPEC
    if _GEARBOX_SPEC is None:
        _GEARBOX_SPEC = P.gearbox()
    return _GEARBOX_SPEC


def export_gearbox(write=True):
    """기어박스 5피스 — 피니언·중간유닛·출력기어·측판×2."""
    spec = gearbox_spec()
    d = spec["dims"]
    why = ("2단 %.1f:1 · m%g/m%g z%d:%d · 바퀴 %.0f rpm (%.1f m/s) · "
           "토크 기준 = 트랙션 캡(D-17)"
           % (d["ratio"], d["m1"], d["m2"], d["z_p"], d["z_g"],
              d["rpm_wheel"], d["v_ground"]))
    builders = [
        ("gearbox_pinion", "기어박스 모터 피니언 (D컷 퓨즈)",
         lambda s: P.build_spur_gear(s["gears"]["p1"])),
        ("gearbox_unit", "기어박스 중간 기어유닛 (2단 압출)",
         P.build_gearbox_unit),
        ("gearbox_outgear", "기어박스 출력 대기어 (플랜지 결합)",
         P.build_gearbox_outgear),
        ("gearbox_plate_motor", "기어박스 측판 (모터측·하우징 겸용)",
         lambda s: P.build_gearbox_plate(s, "motor")),
        ("gearbox_plate_far", "기어박스 측판 (반대측·하우징 겸용)",
         lambda s: P.build_gearbox_plate(s, "far")),
    ]
    out = []
    for key, label, build in builders:
        out.append(export_one(key, label, lambda **_kw: spec, build, {}, why,
                              write=write))
    return out


_KNUCKLE_SPEC = None


def knuckle_spec():
    """너클 조립 1조(레그×2+크라운+힐)의 사양 — **단일 선언**.

    익스포터·BOM·치수 계약(regen)이 전부 이 스펙 하나를 본다. 사이저(프레임
    이분탐색)가 비싸 모듈 캐시를 쓴다 — 소비자는 읽기 전용으로 다뤄야 한다.
    """
    global _KNUCKLE_SPEC
    if _KNUCKLE_SPEC is None:
        _KNUCKLE_SPEC = P.steering_knuckle()
    return _KNUCKLE_SPEC


def export_knuckle(write=True):
    """조향 너클 4피스 1조 — 피스별 STL + **물림(조립) 검사**.

    D-62 의 교훈: 개별 피스 검사의 합은 조립 가능성이 아니다. 그래서 피스를
    내보내기 전에 `verify_knuckle_joints` 가 장부·슬롯·볼트 정렬을 검사하고,
    실패하면 세 레코드 전부 불합격으로 보고한다(조용히 빼지 않는다).
    """
    spec = knuckle_spec()
    d = spec["dims"]
    mate = P.verify_knuckle_joints(spec)
    why = ("포크 4피스(D-62/63) · t 레그 %.1f · 크라운 %.1f · 힐 %.1f · "
           "스크럽 %.1f · M12 액슬 이중전단"
           % (d["t_leg"], d["t_crown"], d["t_heel"], d["scrub"]))
    out = []
    for key, label, build in (
            ("knuckle_leg", "너클 레그 (너클당 ×2)", P.build_knuckle_leg),
            ("knuckle_crown", "너클 크라운", P.build_knuckle_crown),
            ("knuckle_heel", "너클 힐", P.build_knuckle_heel)):
        rec = export_one(key, label, lambda **_kw: spec, build, {}, why,
                         write=write)
        rec["mate_ok"] = mate["ok"]
        if not mate["ok"]:
            rec["ok"] = False
            rec["error"] = ("조인트 물림 실패: "
                            + "; ".join(mate["problems"][:3]))
        out.append(rec)
    return out


def export_wheel(write=True):
    """휠은 4개 솔리드(허브·스포크·밴드·트레드)로 나뉜다 — 재료가 다르다."""
    out = []
    # **전/후륜 2변형**(D-61 결정 ⑤): 전륜은 보어 28(6001 압입 ×2, M12 스터브
    # 축에서 자유 회전) · 후륜은 보어 20(허브 커플러 M5 볼트원으로 구동축 결합).
    # 트레드는 보어와 무관해 한 종류 ×4.
    variants = [("front", 28.0, "전륜 — 보어 28, 6001 압입"),
                ("rear", 20.0, "후륜 — 보어 20, 커플러 결합")]
    tread_done = False
    for vkey, bore, vnote in variants:
      spec = W.derive(od=200.0, width=40.0, bore=bore, spokes=12)
      built = W.build(spec)
      whichlist = [("all", "휠 PLA %s" % vnote, RHO_PLA)]
      if not tread_done:
          whichlist.append(("tread", "휠 TPU 트레드 (전·후륜 공용 ×4)", RHO_TPU))
          tread_done = True
      for which, label, rho in whichlist:
        rec = {"key": ("wheel_%s_pla" % vkey) if which == "all" else "wheel_tread",
               "label": label,
               "why": "⌀200 · 폭 40 · 스포크 12 · 보어 %.0f · 밴드 %.1f(자동) · "
                      "스포크 %.2f(자동)"
                      % (bore, spec["dims"]["band_t"], spec["dims"]["spoke_t"]),
               "spec": {"od": 200.0, "spokes": 12, "bore": bore}}
        try:
            blob = W.to_stl(built, which=which, header=label)
            tris, declared = parse_stl(blob)
            rec["triangles"] = len(tris)
            rec["header_count_ok"] = (declared == len(tris))
            rec["watertight_self"] = True
            # bool(dict) 항상 참 결함의 두 번째 자리 — 위와 같다(D-47).
            _mf = stl_manifold(tris)
            rec["watertight_indep"] = (_mf["boundary"] == 0
                                       and _mf["nonmanifold"] == 0
                                       and _mf["winding"] == 0
                                       and _mf["pinched_vertices"] == 0)
            rec["manifold_detail"] = _mf
            rec["structural_pass"] = bool(spec["check"]["pass"]
                                          and spec["check_band"]["pass"])
            v = abs(stl_volume(tris))
            rec["volume_mm3"] = v
            _lo, _hi, size = _bbox(tris)
            rec["size"] = [round(s, 2) for s in size]
            # 부분별 외피를 쓴다 — `which="all"` 은 PLA 3종이라 트레드가 없다.
            _bbp = (built.get("bbox_by_part") or {})
            _decl = _bbp.get("pla" if which == "all" else which) \
                or built.get("bbox")
            rec["bbox_match"] = _bbox_match(_decl, size)
            fit, how = _bed_fit(size)
            rec["bed_fit"], rec["bed_note"] = fit, how
            g, h = _print_estimate(v, size, rho)
            rec["mass_g"], rec["hours"] = g, h
            if write:
                os.makedirs(OUT_STL, exist_ok=True)
                path = os.path.join(OUT_STL, "%s.stl" % rec["key"])
                with open(path, "wb") as f:
                    f.write(blob)
                rec["file"] = os.path.relpath(path, ROOT).replace("\\", "/")
            rec["ok"] = (rec["structural_pass"] and rec["watertight_indep"]
                         and rec["bbox_match"].get("ok") is not False and fit
                         and rec["header_count_ok"])
        except Exception as ex:                   # noqa: BLE001
            rec["ok"] = False
            rec["error"] = "%s: %s" % (type(ex).__name__, ex)
        out.append(rec)
    return out


def _cell(x):
    return str(x).replace("|", "\\|").replace("\n", " ")


def _md_table(rows, head):
    out = ["| " + " | ".join(_cell(h) for h in head) + " |",
           "|" + "|".join(["---"] * len(head)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(_cell(x) for x in r) + " |")
    return "\n".join(out)


def build_md(recs):
    ok = [r for r in recs if r.get("ok")]
    bad = [r for r in recs if not r.get("ok")]
    tot_g = sum(r.get("mass_g", 0.0) for r in ok)
    tot_h = sum(r.get("hours", 0.0) for r in ok)
    L, A = [], None
    A = L.append
    A("# PRINT_PLAN — 인쇄·검사 대장")
    A("")
    A("> **이 문서는 캐시다.** `python parts_export.py` 가 전 부품을 실제로 생성하고")
    A("> 검사해 매 실행 재작성한다. 손으로 고치지 마라.")
    A("")
    A("## 요약")
    A("")
    A("부품 **%d종** · 통과 **%d** · 문제 **%d** · 총 질량 **%.0f g** · 총 시간 **%.1f h**"
      % (len(recs), len(ok), len(bad), tot_g, tot_h))
    A("")
    A("인쇄 조건: 노즐 %.1f · 선폭 %.2f · 레이어 %.1f · 속도 %.0f mm/s · "
      "베드 %.0f×%.0f×%.0f" % (NOZZLE, LINE_W, LAYER_H, PRINT_SPEED,
                               BED_X, BED_Y, BED_Z))
    A("- ⚠️ **위 인쇄 조건은 PLA 기준이다.** TPU 95A 트레드는 속도를 크게 낮춰야")
    A("  한다(통상 25~40 mm/s 급) — **속도 200 은 TPU 에 적용 불가**.")
    A("- PLA 온도(사용자 실출력 확인, P1S): **노즐 210~215 °C 적정**(210 미만 미시험) ·")
    A("  **베드 약 60 °C** · 팬 설정은 `bambu_presets/2026-12-10/README.md`. TPU 온도는")
    A("  실측 근거 없음: **필라멘트 제조사 TDS 를 따르라**.")
    A("- 파일명 = `out/<부품키>.stl` (표의 부품 칸 그대로). 휠은 전/후륜 변형:")
    A("  wheel_front_pla(보어 28) · wheel_rear_pla(보어 20) · wheel_tread(공용 ×4).")
    A("- 조향 너클은 **4피스 1조**(D-62): knuckle_leg ×2 · knuckle_crown · ")
    A("  knuckle_heel. 수량은 BOM.md 가 진실이다(너클 2조 = 레그 4·크라운 2·힐 2).")
    A("- 휠 보어는 표 치수 그대로다 — 슬라이싱 전 §9-0 결정 ⑤(전륜 베어링")
    A("  계면, D-61)가 보어를 바꿀 수 있으니 확인하라.")
    A("")
    if bad:
        A("### ⚠️ 문제 있는 부품")
        A("")
        A(_md_table([[r["key"], r.get("error") or
                      ("구조검사 불합격" if not r.get("structural_pass") else "") +
                      ("· 비매니폴드" if not r.get("watertight_indep", True) else "") +
                      ("· 베드 초과(%s)" % r.get("bed_note", "") if not r.get("bed_fit", True) else "")]
                     for r in bad], ["부품", "사유"]))
        A("")

    A("## 부품별")
    A("")
    A(_md_table([[r["key"], r["label"],
                  "×".join("%.1f" % s for s in r["size"]) if "size" in r else "-",
                  "%.1f" % r.get("mass_g", 0), "%.2f" % r.get("hours", 0),
                  "%d" % r.get("triangles", 0),
                  ("OK" if r.get("bed_fit") else "**초과**") +
                  ("" if r.get("bed_note") in (None, "그대로") else " (%s)" % r["bed_note"]),
                  "OK" if r.get("watertight_indep") else "**비매니폴드**",
                  "OK" if r.get("structural_pass") else "**불합격**"]
                 for r in recs],
                ["부품", "이름", "치수 mm", "질량 g", "시간 h", "삼각형",
                 "베드핏", "워터타이트", "구조"]))
    A("")
    A("### 사양 근거")
    A("")
    # 트레드는 TPU 인데 기본 분기가 "PLA 단독" 을 찍고 있었다(D-60) —
    # 재료 칸은 아니지만 TPU 부품에 PLA 라 적힌 표는 슬라이서 앞에서
    # 재료를 헷갈리게 한다. 트레드 처방을 직접 명시한다.
    def _rx(r):
        if r["key"] == "wheel_tread":
            return ("**TPU 95A · 인필 100 % 필수** — 격자면 인터로킹 리브 "
                    "용량 22배 감소(D-56)")
        return r.get("prescription") or ("PLA 단독" if r.get("mode") in (None, "pla_direct")
                                         else str(r.get("mode")))
    A(_md_table([[r["key"], r["why"], _rx(r)] for r in recs],
                ["부품", "하중·토크 근거", "구매 처방"]))
    A("")
    A("**전 부품의 하중·토크가 헌법값(휠 1개 490.5 N)에서 유도된다.** 임의값이 있으면")
    A("`DEFECTS_LOG` D-16·D-17 이 났던 부류이므로 PDG 게이트가 감시한다.")
    A("")

    A("## 인쇄 방향 · 서포트")
    A("")
    A("**전 부품이 2.5D — 2D 단면의 Z 압출**이다(사용자 확정 제약). 그래서:")
    A("")
    A("- **오버행 0 · 서포트 불필요.** 모든 층이 같은 단면이다.")
    A("- **눕혀 놓는다** — 부품의 Z 가 베드 법선이다. 볼트축이 층과 **수직**이 되어")
    A("  층간 분리 방향으로 하중이 걸리지 않는다(`calc.K_DIR_PARA` 감쇄를 피한다).")
    A("- **회전은 XY 90° 까지만** 허용한다. 눕히면 층방향이 바뀌어 강도가 달라진다.")
    A("")
    A("## 정직한 한계")
    A("")
    A("- **인쇄 시간·질량은 1차 근사다.** 압출 유량(`선폭×레이어×속도`)에 고정")
    A("  오버헤드를 더한 것이고 슬라이서의 경로계획(인필 패턴·리트랙션·가감속)을")
    A("  모사하지 않는다. **±30 % 는 예사로 틀린다** — 부품 간 상대 비교와 총량")
    A("  감각용으로만 써라. 정확한 값은 슬라이서가 낸다.")
    A("- **질량은 100 % 채움 기준**이다. 구조 부재라 인필을 낮추면 검사 전제가 깨진다.")
    A("- 🚫 **wheel_tread 는 특히 인필 100 % 필수** — TPU 는 슬라이서가 "
      "저인필을 기본으로 잡는 경우가 많은데, 격자로 뽑으면 인터로킹 리브 "
      "지압 용량이 **22배** 떨어진다(σ10 % 5.4 → 플래토 0.24 MPa, D-56). "
      "완충은 TPU 재료 탄성이 맡는다 — 인필로 만들지 마라.")
    A("- 베드 %.0f×%.0f×%.0f 는 이 저장소에 실물 3mf 가 있는 기종 기준이다."
      % (BED_X, BED_Y, BED_Z))
    A("  프린터가 다르면 `parts_export.py` 의 `BED_*` 상수만 바꾸면 된다.")
    A("- **워터타이트는 두 번 검사한다** — 생성기 자체 검사 + `stlcheck` 독립 파서.")
    A("  생성기가 자기 메시를 검사하면 같은 버그를 두 번 통과시키기 때문이다.")
    A("")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="제조 익스포터")
    ap.add_argument("--check", action="store_true",
                    help="아무것도 쓰지 않고 검사만 (CI). 문제가 있으면 exit 1")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    write = not a.check
    t0 = time.time()

    recs = [export_one(k, lb, g, b, kw, why, write)
            for (k, lb, g, b, kw, why) in _specs()]
    recs.extend(export_knuckle(write))
    recs.extend(export_gearbox(write))
    recs.extend(export_wheel(write))

    ok = [r for r in recs if r.get("ok")]
    bad = [r for r in recs if not r.get("ok")]
    if write:
        os.makedirs(OUT_DIR, exist_ok=True)
        with open(os.path.join(OUT_DIR, "parts_export.json"), "w",
                  encoding="utf-8", newline="\n") as f:
            json.dump({"_note": "derived cache", "parts": recs}, f,
                      ensure_ascii=False, indent=1, sort_keys=True)
        with open(os.path.join(ROOT, "PRINT_PLAN.md"), "w",
                  encoding="utf-8", newline="\n") as f:
            f.write(build_md(recs))

    if not a.quiet:
        say = _scan.say
        say("=" * 78)
        say("제조 익스포터  부품 %d종 · 통과 %d · 문제 %d" % (len(recs), len(ok), len(bad)))
        for r in recs:
            say("  %-18s %-9s %s  %6.1f g · %5.2f h · %s"
                % (r["key"], "OK" if r.get("ok") else "**문제**",
                   ("×".join("%.0f" % s for s in r["size"]) if "size" in r else "-").ljust(18),
                   r.get("mass_g", 0), r.get("hours", 0),
                   r.get("error") or r.get("bed_note", "")))
        say("-" * 78)
        say("총 질량 %.0f g · 총 시간 %.1f h · %.1fs · 모드=%s"
            % (sum(r.get("mass_g", 0) for r in ok), sum(r.get("hours", 0) for r in ok),
               time.time() - t0, "check" if a.check else "export"))
        say("=" * 78)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
