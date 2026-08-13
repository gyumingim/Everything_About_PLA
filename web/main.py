"""PLA 구조설계 워크벤치 — FastAPI 서버.

실행:
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8000
그 다음 http://127.0.0.1:8000

계산은 전부 calc.py(서버측)에서 한다. test_calc.py 가 그 수식을 검증한다.
데이터 출처는 docs/07-dataset.md.
"""
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import calc
import data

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
    load: float = Field(490.5, ge=0)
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

    # 좌굴은 압축 부재이므로 압축탄성계수를 쓴다
    bk = calc.euler_buckling(data.E_COMPRESSIVE, sec["I_min"], inp.col_len,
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


@app.get("/api/health", tags=["data"])
def health() -> dict:
    return {"ok": True, "infill_points": len(data.INFILL),
            "wall_points": len(data.WALL), "gaps": len(data.GAPS)}


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
