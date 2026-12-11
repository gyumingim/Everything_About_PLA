"""휨 실측 재맞춤·채점 방법 — 시험 전에 얼림 (개정 2026-12-11, 시험 전). 실측을 보고 이 파일의 방법을 바꾸지 않는다.

입력: docs/data/bend_test_results.json  {"S0": [kg, kg, kg], ...}  (통·물·걸이 통째 무게, 시편별 3개)
      docs/data/bend_test_prereg.json   (사전 등록, 마지막 개정의 rows)

채점 (기준 2 를 둘로 나눔, 기준점 = 점 예측, 판정 = 실측 평균 / 점 예측):
  (a) 얼린 모델 + 휨강도만 보정: σ = 45 MPa × 기하평균(S0 실측/S0 보수, S1 실측/S1 보수).
      이 σ 를 보수·낙관 둘 다에 넣고 (나머지 가정은 그대로) 다시 계산 → 점 예측 = √(보정 보수 × 보정 낙관).
      채점 대상: S0·S1·H1·H2·H3·H4·H5·T1·T2 전부.
  (b) 재맞춤한 뒤 검증 4종(H2·H4·T1·T2)만 채점.
      맞출 계수 2개 (σ 는 (a) 값 그대로 고정):
        r   — 휨용 벽 계수. multi_params.json profile 의 r 격자(0.40–2.50) 중 하나, m 은 그 r 의 profile 값.
        c_w — 주름(윗판 꺾임) 응력 배율. 0.25–4 의 로그 격자 (61점).
      방법: 맞춤용 H1·H3·H5 실측 평균에 대해 Σ ln(실측/예측)² 최소 (격자 전수 탐색).
      예측 = 네 모드(휨·전단·꺼짐·주름) 최소. 전단·꺼짐은 얼린 보수 가정(opt 0) 그대로.
  합격: 0.75 ≤ 실측/점 예측 ≤ 1.25 (가운데에서 ±25 %). 0.60–1.40 밖이면 그 시편의 1등 모드 식 불합격.
  H1p·S1p (평판 누름) 는 맞춤·채점에 안 씀 — 반증 확인만 (test.html 기준 6).

--selftest : 모델로 만든 가짜 실측(σ 55, r 1.5, c_w 0.8)으로 재맞춤이 그 값을 되찾는지 확인.
"""
import json
import math
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
SITE = HERE.parent
sys.path.insert(0, str(SITE))
sys.path.insert(0, str(SITE.parent / "web"))
import force  # noqa: E402

MP = json.loads((HERE / "multi_params.json").read_text(encoding="utf-8"))
DOCS = SITE.parent / "docs" / "data"
W, H, B = 0.4, 0.2, 10.0
SIG0 = force.SIG_T_LO                                   # 보수 휨강도 45 MPa (사전 등록 lo 의 기준)
FIT = ("H1", "H3", "H5")
VAL = ("H2", "H4", "T1", "T2")
ALL = ("S0", "S1", "H1", "H2", "H3", "H4", "H5", "T1", "T2")
R_GRID = [p[0] for p in MP["profile"]]
M_OF = {p[0]: p[2] for p in MP["profile"]}
CW_GRID = [math.exp(math.log(0.25) + j * (math.log(4) - math.log(0.25)) / 60) for j in range(61)]
PASS, FAIL = (0.75, 1.25), (0.60, 1.40)


def rows():
    P = json.loads((DOCS / "bend_test_prereg.json").read_text(encoding="utf-8"))
    rr = P["revisions"][-1]["rows"] if P.get("revisions") else P["rows"]
    return {r["id"]: r for r in rr}


def mean(x):
    x = [v for v in x if v is not None]
    return sum(x) / len(x) if x else None


def sigma_cal(R, meas):
    g = [meas[s] / R[s]["lo"] for s in ("S0", "S1")]
    return SIG0 * math.sqrt(g[0] * g[1])


def point_a(r, sig):
    """(a) 얼린 모델, σ 만 바꿈 → √(보수 × 낙관)."""
    old = force.SIG_F, dict(force.SIG_LO)
    force.SIG_F, force.SIG_LO["flat"] = sig, sig
    try:
        lo = min(force.modes_kg(MP, B, r["t"], r["n"], r["k"], r["i"], W, H, 0).values())
        hi = min(force.modes_kg(MP, B, r["t"], r["n"], r["k"], r["i"], W, H, 1).values())
    finally:
        force.SIG_F, force.SIG_LO = old[0], old[1]
    return math.sqrt(lo * hi)


def point_b(r, sig, rw, cw):
    """(b) 재맞춤 모델: 휨(σ, r, m) · 주름(c_w × 얼린 꺾임 응력) · 전단·꺼짐(보수 그대로) 의 최소."""
    t, n, k, i = r["t"], r["n"], r["k"], r["i"]
    rho, m = i / 100, M_OF[rw]
    if i >= 100 or (n, k) == (0, 0):
        return force.bend_kg("flat", B, t, 1.0, sig)
    fb = force.bend_frac("flat", B, t, n, k, rho, rw, m, W, H)
    Fs, Fi, fbk = force.other_modes(B, t, n, k, rho, m, W, H, 0)
    out = [force.bend_kg("flat", B, t, fb, sig), Fs, Fi]
    fbk *= cw
    if fbk < sig:
        out.append(force.bend_kg("flat", B, t, force.bend_frac_capped(B, t, n, k, rho, rw, m, W, H, fbk / sig), sig))
    return min(out)


def refit(R, meas, sig):
    best = None
    for rw in R_GRID:
        for cw in CW_GRID:
            e = sum(math.log(meas[s] / point_b(R[s], sig, rw, cw)) ** 2 for s in FIT)
            if best is None or e < best[0]:
                best = (e, rw, cw)
    return best


def verdict(x):
    return "합격" if PASS[0] <= x <= PASS[1] else ("불합격(식)" if not FAIL[0] <= x <= FAIL[1] else "불합격")


def run(meas):
    R = rows()
    sig = sigma_cal(R, meas)
    print(f"(a) σ 보정 = {sig:.1f} MPa (S0·S1)")
    for s in ALL:
        if s in meas:
            p = point_a(R[s], sig)
            print(f"  {s}: 실측 {meas[s]:.2f} / 점 예측 {p:.2f} = {meas[s] / p:.2f} → {verdict(meas[s] / p)}")
    e, rw, cw = refit(R, meas, sig)
    edge = " (격자 끝 — 범위 밖일 수 있음)" if rw in (R_GRID[0], R_GRID[-1]) or cw in (CW_GRID[0], CW_GRID[-1]) else ""
    print(f"(b) 재맞춤: r = {rw:.2f}, c_w = {cw:.2f}, 맞춤 오차 Σln² = {e:.4f}{edge}")
    for s in VAL:
        if s in meas:
            p = point_b(R[s], sig, rw, cw)
            print(f"  {s}: 실측 {meas[s]:.2f} / 예측 {p:.2f} = {meas[s] / p:.2f} → {verdict(meas[s] / p)}")
    return sig, rw, cw


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        R = rows()
        true = (55.0, 1.5, 0.8)
        cw_true = min(CW_GRID, key=lambda c: abs(c - true[2]))
        fake = {s: point_b(R[s], true[0], true[1], cw_true) for s in ALL}
        sig, rw, cw = run(fake)
        ok = abs(sig - true[0]) < 0.1 and abs(rw - true[1]) < 1e-9 and abs(cw - cw_true) < 1e-9
        print("selftest", "통과" if ok else "실패 (H1·H3·H5 만으로 r·c_w 가 안 갈릴 수 있음)")
        sys.exit(0 if ok else 1)
    f = DOCS / "bend_test_results.json"
    if not f.exists():
        print("실측 없음:", f)
        sys.exit(0)
    raw = json.loads(f.read_text(encoding="utf-8"))
    run({k: mean(v if isinstance(v, list) else v["kg"]) for k, v in raw.items() if k in ALL})
