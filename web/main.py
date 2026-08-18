"""PLA 구조설계 워크벤치 — FastAPI 서버.

실행:
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8000
그 다음 http://127.0.0.1:8000

계산은 전부 calc.py(서버측)에서 한다. test_calc.py 가 그 수식을 검증한다.
데이터 출처는 docs/07-dataset.md.
"""
import json
import re
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import calc
import data
import parts as partsmod
import tpu
import wheel as wheelmod
import wheel as wheelmod

BASE = Path(__file__).parent
STATIC = BASE / "static"

app = FastAPI(
    title="PLA 구조설계 워크벤치",
    description="FDM/PLA 부품의 물성 조회 · 보 · 좌굴 · 필렛 응력집중 · 기어 · 열수축 계산. "
                "모든 수식은 test_calc.py 로 검증됨.",
    version="1.0.0",
)


class CalcIn(BaseModel):
    # 인쇄 파라미터
    infill: float = Field(40, ge=0, le=100)
    wall: float = Field(2, ge=1, le=12)
    nozzle: float = Field(0.4, gt=0, le=2)
    layer: float = Field(0.2, gt=0, le=2)
    line_w: float = Field(0.42, gt=0, le=2)
    speed: float = Field(200, gt=0, le=2000)

    # 단면
    shape: Literal["rect", "circle", "tube", "box", "ibeam"] = "rect"
    dims: list[float] = Field(default_factory=lambda: [11.4, 15.0])

    # 보
    beam_case: str = "ss_center"
    load: float = Field(calc.DESIGN_LOAD_N, ge=0)
    span: float = Field(100, gt=0)

    # 좌굴
    end_cond: Literal["pinned", "fixfree", "fixpin", "fixfix"] = "pinned"
    col_len: float = Field(100, gt=0)

    # 필렛 (계단형 평판 어깨)
    fillet_D: float = Field(20, gt=0)
    fillet_d: float = Field(10, gt=0)
    fillet_r: float = Field(2, gt=0)
    fillet_mode: Literal["tension", "bending"] = "tension"

    # 기어
    gear_torque: float = Field(10000, ge=0)
    gear_z: float = Field(20, ge=6)
    gear_module: float = Field(3, gt=0)
    gear_face: float = Field(24, gt=0)
    gear_kind: Literal["spur", "bevel"] = "spur"
    gear_pitch_angle: float = Field(45, gt=0, lt=90)

    # 크리프 (시간 의존 처짐)
    creep_hours: float = Field(3, ge=0, le=1000)
    creep_aging: float = Field(5, gt=0, le=10000)

    # 열수축
    warp_len: float = Field(320, gt=0)
    warp_dT: float = Field(35, ge=0)


@app.post("/api/calc", tags=["calc"])
def compute(inp: CalcIn) -> dict:
    try:
        sec = calc.section_props(inp.shape, inp.dims)
    except (ValueError, IndexError) as e:
        raise HTTPException(422, f"단면 입력 오류: {e}")

    mat = calc.material(inp.infill, inp.wall)
    E = mat["E"]

    bm = calc.beam(inp.beam_case, inp.load, inp.span, E, sec["I"], sec["c"])
    # **깊은 부재 보정** — D-37 이 wheel/parts 에는 적용되고 API 워크벤치만
    # 순수 보이론으로 남아 있었다(D-49). L/h < 10 이면 응력은 실측 보정표,
    # 처짐은 Timoshenko 전단항을 곱한다. 슬렌더 부재에서는 둘 다 1 이다.
    _h_beam = 2.0 * sec["c"]
    _f_deep = calc.deep_beam_factor(inp.span, _h_beam)
    _f_shear = calc.shear_deflection_factor(inp.span, _h_beam)
    bm = dict(bm, sigma=bm["sigma"] * _f_deep, delta=bm["delta"] * _f_shear,
              deep_beam_factor=_f_deep, shear_deflection_factor=_f_shear,
              slender=(inp.span / _h_beam >= 10.0))

    # 좌굴은 압축 부재이므로 압축탄성계수를 쓴다
    # 세장비를 보고 오일러/Johnson 을 고른다 — D-36 수정이 wheel/parts 에는
    # 이식되고 **API 만 순수 오일러로 남아** L=30 에서 SF 를 6.3배 부풀렸다
    # (감사 확정·안전, D-49).
    bk = calc.column_critical(data.E_COMPRESSIVE, sec["I_min"], inp.col_len,
                             inp.end_cond, sec["A"])

    try:
        kt = calc.kt_fillet(inp.fillet_D, inp.fillet_d, inp.fillet_r, inp.fillet_mode)
    except ValueError as e:
        raise HTTPException(422, f"필렛 입력 오류: {e}")

    sigma_local = bm["sigma"] * kt["kt"]

    gr = calc.gear(inp.gear_torque, inp.gear_z, inp.gear_module, inp.gear_face,
                   inp.gear_kind, inp.gear_pitch_angle)
    ratio = 1.0
    bmt = calc.bevel_min_teeth(ratio, "straight" if inp.gear_kind == "spur" else "straight")

    th = calc.thermal_contraction(inp.warp_len, inp.warp_dT, 68e-6,
                                  data.E_TENSILE, sec["A"])

    sig_allow = data.CREEP["limit"]
    corners = calc.corner_compare(inp.fillet_D, inp.fillet_d, inp.fillet_r,
                                  inp.fillet_mode, sig_allow, sec["S"],
                                  inp.beam_case, inp.span)
    cr = calc.creep_deflection(bm["delta"], inp.creep_hours, inp.creep_aging,
                               sigma=sigma_local)

    opt = calc.optimize(inp.shape, inp.dims, inp.line_w,
                        inp.beam_case, inp.load, inp.span)
    frac = calc.solid_fraction(inp.shape, inp.dims, inp.wall, inp.line_w, inp.infill)

    return {
        "corners": corners,
        "corner_sigma_allow": sig_allow,
        "optimize": opt,
        "solid_fraction": frac,
        "stress_field": calc.stress_field(inp.beam_case, inp.load, inp.span,
                                          sec["I"], sec["c"]),
        "stress_profile": calc.stress_profile(inp.beam_case, inp.load, inp.span,
                                              sec["I"], sec["c"]),
        "section": sec,
        "material": mat,
        "beam": bm,
        "buckling": bk,
        "buckling_sf": bk["P_cr"] / inp.load if inp.load else None,
        "kt": kt,
        "sigma_nominal": bm["sigma"],
        "sigma_local": sigma_local,
        "limits": calc.limits(sigma_local, mat["ts"]),
        "regression": calc.regression_ts(inp.speed, inp.layer, inp.line_w, inp.infill),
        "nozzle_layer": calc.nozzle_layer(inp.nozzle, inp.layer),
        "gear": gr,
        "bevel_min": bmt,
        "thermal": th,
        "creep": cr,
        "charts": {
            "beam": calc.beam_diagram(inp.beam_case, inp.load, inp.span, E, sec["I"]),
            "buckling": calc.series_buckling(data.E_COMPRESSIVE, sec["I_min"], sec["A"],
                                             inp.end_cond, 10, max(400, inp.col_len * 2)),
            "kt": calc.kt_curve(inp.fillet_D, inp.fillet_d / inp.fillet_D, inp.fillet_mode),
            "gear_y": calc.gear_y_curve(12, 60),
            "creep": calc.creep_curve(bm["delta"],
                                      max(24.0, inp.creep_hours),
                                      inp.creep_aging),
        },
    }


@app.get("/api/dataset", tags=["data"])
def dataset() -> dict:
    """문헌 데이터셋 + 그래프용 시리즈 + 옵션 목록."""
    d = data.as_dict()
    d["series"] = {
        "infill": calc.series_infill(),
        "sn": calc.series_sn(),
        "nl": calc.series_nl(),
    }
    d["options"] = {
        "sections": calc.SECTIONS,
        "beam_cases": {k: v["label"] for k, v in calc.BEAM_CASES.items()},
        "end_cond": {k: v["label"] for k, v in calc.END_COND.items()},
        "lewis_y": calc.LEWIS_Y,
        "bevel_min_teeth": calc.BEVEL_MIN_TEETH,
    }
    return d


# ── 파라메트릭 휠 ────────────────────────────────────────────────────────

class WheelIn(BaseModel):
    """비워 두면(=None) 자동 유도한다. 어떤 규칙으로 유도했는지 응답의 basis 에 남는다."""
    od: float = Field(200, gt=10, le=2000, description="휠 외경 [mm]")
    width: float = Field(40, gt=2, le=500, description="휠 폭 [mm]")
    bore: float = Field(20, gt=1, le=500, description="축 구멍 지름 [mm]")
    spokes: int = Field(8, ge=3, le=120)
    spoke_t: float | None = Field(None, gt=0, le=100, description="비우면 하중에서 자동 산출")
    hub_t: float | None = Field(None, gt=0, le=200)
    band_t: float | None = Field(None, gt=0, le=200)
    tread_t: float | None = Field(None, gt=0, le=200)
    spoke_curve: float = Field(0, ge=-120, le=120, description="스포크 곡률 [deg]")
    hub_ratio: float = Field(wheelmod.HUB_RATIO, gt=0.05, lt=0.95,
                             description="허브 외경 / 휠 외경")
    fillet: float | None = Field(None, ge=0, le=100)
    load: float = Field(calc.DESIGN_LOAD_N, ge=0, le=1e5,
                        description="휠 1개가 받는 하중 [N]")
    mode: Literal["bottom", "top"] = "bottom"
    contact_deg: float = Field(40, gt=0, le=180)
    size_for_worst: bool = Field(False, description="스포크 1개가 전량 부담한다고 보고 사이징")
    hours: float = Field(3, ge=0, le=24, description="24 h 초과는 크리프 외삽 금지")
    aging: float = Field(20, gt=0, le=10000)
    infill: float = Field(100, ge=0, le=100)
    wall: float = Field(3, ge=1, le=12)
    nozzle: float = Field(0.4, gt=0, le=2, description="노즐 지름 [mm]")
    line_w: float = Field(0.42, gt=0, le=2, description="선폭 [mm]")
    layer: float = Field(0.2, gt=0, le=1, description="레이어 두께 [mm]")
    build_x: float = Field(256, gt=0, description="프린터 빌드 사이즈 X [mm]")
    build_y: float = Field(256, gt=0)
    build_z: float = Field(256, gt=0)
    speed_ms: float = Field(1.4, ge=0, le=15, description="주행 속도 [m/s] — 트레드 발열 판정")
    tread_infill: float = Field(100, ge=0, le=100)


def _spec(inp: WheelIn) -> dict:
    try:
        return wheelmod.derive(
            od=inp.od, width=inp.width, bore=inp.bore, spokes=inp.spokes,
            spoke_t=inp.spoke_t, hub_t=inp.hub_t, band_t=inp.band_t,
            tread_t=inp.tread_t, spoke_curve=inp.spoke_curve, fillet=inp.fillet,
            hub_ratio=inp.hub_ratio,
            load=inp.load, mode=inp.mode, contact_deg=inp.contact_deg,
            hours=inp.hours, aging=inp.aging, infill=inp.infill, wall=inp.wall,
            tread_infill=inp.tread_infill,
            size_for_worst=inp.size_for_worst)
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.post("/api/wheel", tags=["wheel"])
def wheel_calc(inp: WheelIn) -> dict:
    """치수 유도 + 구조 검사 + 메시 통계 + 미리보기 윤곽선. STL 바이트는 안 준다."""
    spec = _spec(inp)
    built = wheelmod.build(spec)
    d = spec["dims"]

    fits = (inp.od <= inp.build_x and inp.od <= inp.build_y
            and inp.width <= inp.build_z)
    if not fits:
        # 눕혀 출력하면 od×od 바닥, 높이 width
        alt = inp.od <= max(inp.build_x, inp.build_y) and inp.width <= inp.build_z
        spec["geometry_warn"] = list(spec["geometry_warn"]) + [
            f"프린터에 안 들어간다. 필요 {inp.od:.0f}×{inp.od:.0f}×{inp.width:.0f} mm vs "
            f"빌드 {inp.build_x:.0f}×{inp.build_y:.0f}×{inp.build_z:.0f} mm."
            + ("" if alt else " 분할 출력이 필요하다")]

    # **판정을 버리지 않는다.** 초판은 check/check_worst 만 내보냈다 —
    # `check_band`(FEA 실측으로 **전 구성에서 지배**하는 검사)·`check_cases`·
    # `check_interlaminar` 가 응답에 없어서, band_t=2 로 밴드가 350 MPa
    # (허용 10)여도 API 는 all-pass 를 돌려줬다(D-49, 감사 확정·안전).
    # `ok` 는 **전 판정의 논리곱**이다 — 클라이언트가 무엇을 봐야 하는지
    # 고르게 하지 않는다.
    _tread_defl = tpu.tread_deflection(
        inp.load, inp.od, inp.width, spec["dims"]["tread_t"],
        derate=tpu.MULLINS_DERATE, infill=inp.tread_infill)
    _verdicts = {
        "check": spec["check"]["pass"],
        "check_worst": spec["check_worst"]["pass"],
        "check_band": spec["check_band"]["pass"],
        "check_cases": spec["check_cases"]["pass"],
        "check_interlaminar": spec["check_interlaminar"]["pass"],
        "check_interlock": spec["check_interlock"]["pass"],
        # 트레드 판정도 버리지 않는다(D-56) — 인필 20 % 면 처짐이 불합격인데
        # ok=True 로 나가고 있었다. D-49 가 wheel.derive 판정만 고친 잔재다.
        "tread_deflection": bool(_tread_defl["pass"]),
        "watertight": all(r.get("watertight", False)
                          for r in built["report"].values()),
    }
    return {
        "dims": d,
        "load": spec["load"],
        "check": spec["check"],
        "check_worst": spec["check_worst"],
        "check_band": spec["check_band"],
        "check_cases": spec["check_cases"],
        "check_interlaminar": spec["check_interlaminar"],
        "check_interlock": spec["check_interlock"],
        "ok": all(_verdicts.values()),
        "verdicts": _verdicts,
        "stiffness": spec["stiffness"],
        "tread": {
            "deflection": _tread_defl,
            "heat": tpu.tread_heat(inp.load, inp.od, inp.width,
                                   spec["dims"]["tread_t"], inp.speed_ms),
            # 접착 단독 기준 — 정직한 면적에서 **불합격**이다. 지배 판정은
            # 형상 기반 `check_interlock`(스플라인, D-50)이다.
            "interface": dict(tpu.interface_check(inp.load, inp.od, inp.width,
                                                  spec["dims"]["tread_t"]),
                              superseded_by="check_interlock"),
        },
        "basis": spec["basis"],
        "geometry_warn": spec["geometry_warn"],
        "auto_thickness": spec["auto_thickness"],
        "mesh": built["report"],
        "total": built["total"],
        "bbox": built["bbox"],
        "fits_printer": fits,
        "outline": wheelmod.outline(spec),
        "printability": wheelmod.printability(spec, inp.nozzle, inp.line_w, inp.layer),
        "sweep_params": {k: v["label"] for k, v in wheelmod.SWEEP_PARAMS.items()},
    }


@app.post("/api/wheel/sweep", tags=["wheel"])
def wheel_sweep(inp: WheelIn, param: str = "spokes", n: int = 28) -> dict:
    """변수 하나를 훑으며 설계 결과를 곡선으로. 어느 값을 고를지 판단용."""
    base = dict(
        od=inp.od, width=inp.width, bore=inp.bore, spokes=inp.spokes,
        spoke_t=inp.spoke_t, hub_t=inp.hub_t, band_t=inp.band_t,
        tread_t=inp.tread_t, spoke_curve=inp.spoke_curve, fillet=inp.fillet,
        hub_ratio=inp.hub_ratio, load=inp.load, mode=inp.mode,
        contact_deg=inp.contact_deg, hours=inp.hours, aging=inp.aging,
        infill=inp.infill, wall=inp.wall, size_for_worst=inp.size_for_worst)
    try:
        return wheelmod.sweep(base, param, max(6, min(60, n)))
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.post("/api/wheel/stl", tags=["wheel"])
def wheel_stl(inp: WheelIn, part: str = "all") -> Response:
    """STL 다운로드. part = all(PLA 3종) | everything | hub | spokes | band | tread"""
    spec = _spec(inp)
    built = wheelmod.build(spec)
    if not built["total"]["watertight"]:
        bad = {k: v["problems"] for k, v in built["report"].items() if v["problems"]}
        raise HTTPException(500, f"메시가 워터타이트가 아니라 내보내지 않습니다: {bad}")
    # **구조 불합격 설계는 인쇄 파일을 내주지 않는다**(D-49). 워터타이트만
    # 보던 초판은 밴드가 350 MPa 로 깨지는 휠도 STL 을 내줬다 — 사람이 타는
    # 부품이다. 그래도 받고 싶으면 검사를 통과하는 제원으로 고쳐라.
    _fail = [k for k in ("check", "check_worst", "check_band",
                         "check_cases", "check_interlaminar", "check_interlock")
             if not spec[k]["pass"]]
    if _fail:
        raise HTTPException(422, "구조 검사 불합격이라 내보내지 않습니다: "
                                 + ", ".join(_fail))
    try:
        blob = wheelmod.to_stl(built, part, f"NPT od{inp.od:.0f} n{inp.spokes}")
    except ValueError as e:
        raise HTTPException(422, str(e))
    name = f"npt_od{inp.od:.0f}_w{inp.width:.0f}_n{inp.spokes}_{part}.stl"
    return Response(blob, media_type="model/stl",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@app.get("/wheel", include_in_schema=False)
def wheel_page() -> FileResponse:
    return FileResponse(STATIC / "wheel.html")


# ── 부품별 독립 생성기 ────────────────────────────────────────────────────
# 조립은 사용자가 한다. 각 부품은 derive(검사 포함) / build / stl 3단.
# 입력은 자유 dict — 각 derive 함수가 자체 검증하고 ValueError 로 거부한다.

PARTS = {
    "hub_coupler":     (partsmod.hub_coupler, partsmod.build_hub_coupler,
                        partsmod.hub_coupler_stl, "휠 허브 커플러"),
    "bearing_housing": (partsmod.bearing_housing, partsmod.build_bearing_housing,
                        partsmod.bearing_housing_stl, "베어링 하우징"),
    "motor_mount":     (partsmod.motor_mount, partsmod.build_motor_mount,
                        partsmod.motor_mount_stl, "모터 마운트"),
    "spur_gear":       (partsmod.spur_gear, partsmod.build_spur_gear,
                        partsmod.spur_gear_stl, "평기어 (인벌류트)"),
    "steering_knuckle": (partsmod.steering_knuckle, partsmod.build_knuckle,
                         partsmod.knuckle_stl, "조향 너클"),
    "gearbox":         (partsmod.gearbox, partsmod.build_gearbox,
                        partsmod.gearbox_stl, "PLA 기어박스 (2단 감속)"),
    "steering_arm":    (partsmod.steering_arm, partsmod.build_steering_arm,
                        partsmod.steering_arm_stl, "스티어링 암"),
    "handlebar_hub":   (partsmod.handlebar_hub, partsmod.build_hub_coupler,
                        partsmod.hub_coupler_stl, "핸들 허브"),
    "disc_adapter":    (partsmod.disc_adapter, partsmod.build_disc_adapter,
                        partsmod.disc_adapter_stl, "브레이크 디스크 어댑터"),
}


@app.post("/api/part/{name}", tags=["parts"])
def part_calc(name: str, body: dict) -> dict:
    if name not in PARTS:
        raise HTTPException(404, f"모르는 부품: {name}. 가능: {', '.join(PARTS)}")
    derive, build, _, label = PARTS[name]
    body = dict(body or {})
    body.pop("piece", None)     # 다피스 부품의 STL 전용 선택자 — 계산과 무관
    try:
        spec = derive(**body)
        built = build(spec)
    except (ValueError, TypeError) as e:
        raise HTTPException(422, str(e))
    spec_out = {k: v for k, v in spec.items()}
    # 종합 ok — 클라이언트가 어느 판정을 봐야 하는지 고르게 하지 않는다(D-49/56).
    _ok = bool(spec.get("check", {}).get("pass", True)) \
        and bool(built["report"].get("watertight", True))
    return {"label": label, "spec": spec_out, "ok": _ok,
            "mesh": built["report"], "bbox": built["bbox"]}


@app.post("/api/part/{name}/stl", tags=["parts"])
def part_stl(name: str, body: dict) -> Response:
    if name not in PARTS:
        raise HTTPException(404, f"모르는 부품: {name}")
    derive, _, stl_fn, _ = PARTS[name]
    body = dict(body or {})
    # 다피스 부품(너클 leg/crown/heel)은 어느 피스의 STL 인지 골라 받는다.
    piece = body.pop("piece", None)
    try:
        spec = derive(**body)
    except (ValueError, TypeError) as e:
        raise HTTPException(422, str(e))
    # **불합격 부품은 인쇄 파일을 내주지 않는다**(D-56). 휠 STL 은 D-49 가
    # 막았는데 부품 STL 은 그대로였다 — 같은 결함의 잔재. 강재 처방 모드
    # (steel_flange)의 의도된 D컷 불합격은 예외다(그게 처방이다, D-18).
    _chk = spec.get("check", {})
    if (spec.get("mode") or {}).get("kind") == "steel_flange":
        _fails = [t["name"] for t in _chk.get("tests", [])
                  if not t.get("pass", True) and "D컷" not in t.get("name", "")]
    else:
        _fails = [] if _chk.get("pass", True) else             [t["name"] for t in _chk.get("tests", []) if not t.get("pass", True)]
    if _fails:
        raise HTTPException(422, "구조 검사 불합격이라 내보내지 않습니다: "
                                 + ", ".join(_fails[:4]))
    try:
        blob = stl_fn(spec, piece) if piece else stl_fn(spec)
    except (ValueError, TypeError) as e:
        raise HTTPException(422, str(e))
    fname = f"{name}_{piece}.stl" if piece else f"{name}.stl"
    return Response(blob, media_type="model/stl",
                    headers={"Content-Disposition":
                             f'attachment; filename="{fname}"'})


@app.get("/api/ackermann", tags=["parts"])
def ackermann_calc(wheelbase: float, track: float, steer_outer_deg: float) -> dict:
    try:
        return partsmod.ackermann(wheelbase, track, steer_outer_deg)
    except ValueError as e:
        raise HTTPException(422, str(e))


@app.get("/parts", include_in_schema=False)
def parts_page() -> FileResponse:
    return FileResponse(STATIC / "parts.html")


@app.get("/api/health", tags=["data"])
def health() -> dict:
    return {"ok": True, "infill_points": len(data.INFILL),
            "wall_points": len(data.WALL), "gaps": len(data.GAPS)}


@app.get("/viewer", include_in_schema=False)
def viewer_page() -> FileResponse:
    return FileResponse(STATIC / "viewer.html")


@app.get("/onepager", include_in_schema=False)
def onepager_page() -> FileResponse:
    """한 장 요약. `onepager.py` 가 `regen.py` 안에서 매 실행 재생성한다 —
    이 라우트는 그 결과를 낼 뿐 아무것도 계산하지 않는다."""
    f = STATIC / "onepager.html"
    if not f.exists():
        raise HTTPException(status_code=503,
                            detail="아직 생성되지 않았다 — `python regen.py` 를 돌려라")
    return FileResponse(f)


@app.get("/api/parts-export", tags=["data"])
def parts_export_report() -> dict:
    """`parts_export.py` 의 마지막 실행 결과. **캐시를 읽을 뿐 생성하지 않는다.**

    생성은 `python parts_export.py`(또는 `regen.py`)가 한다 — API 요청이 STL 10종을
    다시 만들면 응답이 수 초가 되고, 더 나쁘게는 **화면이 파일과 다른 것을 보여줄 수
    있다.** 뷰어는 디스크에 있는 그 파일을 그대로 읽어야 한다."""
    p = BASE.parent / "outputs" / "parts_export.json"
    if not p.exists():
        raise HTTPException(
            status_code=503,
            detail="parts_export.json 이 없다. `python parts_export.py` 를 먼저 돌려라")
    return json.loads(p.read_text(encoding="utf-8"))


@app.get("/out/{name}", include_in_schema=False)
def stl_file(name: str) -> FileResponse:
    """생성된 STL 을 뷰어에 넘긴다. 경로 조작을 막기 위해 **파일명만** 받는다."""
    if not re.fullmatch(r"[A-Za-z0-9_]+\.stl", name):
        raise HTTPException(status_code=400, detail="파일명이 유효하지 않다")
    p = BASE.parent / "out" / name
    if not p.exists():
        raise HTTPException(status_code=404, detail="없는 파일: %s" % name)
    return FileResponse(p, media_type="model/stl")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
