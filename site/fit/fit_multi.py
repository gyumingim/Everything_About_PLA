"""면적 가중(혼합 법칙) 강도 공식을 여러 논문 실측에 함께 맞춘다 (2026-12-10).

σ = S_논문 × [A_벽·r + A_상하·1 + A_인필·ρ^m] / A
  S_논문 : 논문별 꽉 찬 상하층(±45°) 강도 — 필라멘트·장비·응력면적 차이를 흡수
  r      : 벽 선 강도 / 상하층 강도 (공유)
  m      : 인필 지수 (공유)  — 인필 코어 강도 = S·ρ^m
단면: 벽 띠 = 양옆 n·w, 전 두께 / 상하 = 남은 폭 × 2·k·h / 인필 = 나머지.

입력과 가정(논문 미기재는 '가정'):
  P12251818 : 10×4 (ISO 527-2 1A 가정), w 0.4 가정, h 0.2, 벽 n = 상하 n, 허니콤(100 % 는 line)
  Homrani   : ASTM D638 Type IV 6×3.2 (두께 가정), w 0.4 가정, h 0.15, grid, 항복강도
  Tunçay    : Type IV 6×4 (원문), w 0.4 가정, h 0.2, 상하 4/4, 눕혀(0°) 출력만 사용
  Sherrill  : Type I 13×3.2 (두께 가정), w 0.42 (Bambu 기본) 가정, h 0.2, gyroid, 본문 숫자 3점
  Kakošová  : Type I 13×3.2 가정, w 0.42 가정, h 0.2, cubic 20 %, 상하 = Bambu 기본 상5/하3 → 평균 4 가정
              2–9 겹은 그래프 라벨(본문 미확인) → 가중치 0.5
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
X = json.loads((HERE.parent.parent / "docs" / "data" / "extra_measured.json").read_text(encoding="utf-8"))


def shape(r, m, b, t, n, k, rho, w, h):
    A = b * t
    wall = min(2 * n * w, b) * t
    ib = max(b - 2 * n * w, 0.0)
    skin = ib * min(2 * k * h, t)
    core = ib * max(t - 2 * k * h, 0.0)
    return (wall * r + skin + core * rho ** m) / A


# (논문, b, t, n, k, rho, w, h, 실측, 가중치)
PTS = []
G = dict(b=10, t=4, w=0.4, h=0.2)
for n, i, v in [(1, 60, 21.79), (2, 60, 28.59), (3, 40, 30.75), (3, 60, 32.94), (3, 100, 49.11)]:
    PTS.append(("P12251818", G["b"], G["t"], n, n, i / 100, G["w"], G["h"], v, 1.0))
for n, k, i, y, _ in X["homrani2024"]["groups"]:
    PTS.append(("Homrani", 6, 3.2, n, k, i / 100, 0.4, 0.15, y, 1.0))
for a, i, n, u in X["tuncay2023"]["runs"] + X["tuncay2023"]["validation"]:
    if a == 0:
        PTS.append(("Tuncay", 6, 4, n, 4, i / 100, 0.4, 0.2, u, 1.0))
for r_ in X["sherrill2026"]["wall_study_text_values"]:
    if isinstance(r_["uts"], (int, float)):
        PTS.append(("Sherrill", 13, 3.2, r_["walls"], r_["tb_layers"], r_["infill"] / 100, 0.42, 0.2, r_["uts"], 1.0))
K = X["kakosova2025"]
for n, u in zip(K["walls"], K["uts"]):
    PTS.append(("Kakosova", 13, 3.2, n, 4, 0.20, 0.42, 0.2, u, 1.0 if n in (1, 10) else 0.5))

PAPERS = sorted({p[0] for p in PTS})


def unpack(x):
    r, m = x[0], x[1]
    S = dict(zip(PAPERS, x[2:]))
    return r, m, S


def resid(x, pts=PTS, rel=True, weighted=True):
    r, m, S = unpack(x)
    out = []
    for p, b, t, n, k, rho, w, h, v, wt in pts:
        pred = S[p] * shape(r, m, b, t, n, k, rho, w, h)
        e = (pred - v) / v if rel else (pred - v)                   # 상대오차: 논문 간 크기 차이 공정하게
        out.append(wt * e if weighted else e)
    return np.array(out)


x0 = [1.0, 1.5] + [45.0] * len(PAPERS)
lb = [0.3, 0.3] + [5] * len(PAPERS)
ub = [3.0, 5.0] + [150] * len(PAPERS)
fit = least_squares(resid, x0, bounds=(lb, ub))
r, m, S = unpack(fit.x)
print(f"공유: r(벽/상하) = {r:.3f}   m(인필 지수) = {m:.3f}")
print("논문별 S:", {k: round(v, 1) for k, v in S.items()})
# 표시는 가중치 없이 (2026-12-10 독립 검사 지적: 가중 잔차를 찍어 Kakošová 2–9겹 오차가 절반으로 보였음)
rms_unw = float(np.sqrt(np.mean(resid(fit.x, weighted=False) ** 2)))
print(f"상대오차 RMS (가중치 없음) {rms_unw*100:.1f} %  · 맞춘 값 {len(fit.x)}개 / 점 {len(PTS)}개")
for pp in PAPERS:
    idx = [j for j, q in enumerate(PTS) if q[0] == pp]
    e = resid(fit.x, weighted=False)[idx]
    print(f"   {pp:10} RMS {np.sqrt(np.mean(e**2))*100:4.1f} %  최대 {np.max(np.abs(e))*100:4.1f} %")
for pt, e in zip(PTS, resid(fit.x, rel=False, weighted=False)):
    p, b, t, n, k, rho, w, h, v, wt = pt
    print(f"  {p:10} n={n:>2} k={k} ρ={rho:.2f}: 실측 {v:6.2f}  공식 {v+e:6.2f}  ({e:+.2f})")

# 불확실성: r 을 고정하고 다시 맞춰 RMS 가 최소+허용 안에 드는 r 범위 (프로파일)
best = np.sqrt(np.mean(fit.fun ** 2))
prof = []
for rr in np.round(np.arange(0.4, 2.51, 0.05), 2):
    f2 = least_squares(lambda q: resid([rr] + list(q)), fit.x[1:], bounds=(lb[1:], ub[1:]))
    prof.append((float(rr), float(np.sqrt(np.mean(f2.fun ** 2))), float(f2.x[0])))
tol = best * 1.10   # 최소 RMS 의 +10 % 안 = '데이터와 비슷하게 잘 맞는' 범위
ok = [p for p in prof if p[1] <= tol]
print(f"r 프로파일 (RMS ≤ 최소×1.1 = {tol*100:.1f} %): r {ok[0][0]}–{ok[-1][0]}, m {min(p[2] for p in ok):.2f}–{max(p[2] for p in ok):.2f}")
for rr, rms, mm in prof[::4]:
    print(f"   r={rr:.2f}: RMS {rms*100:.1f} %  m={mm:.2f}")

# 논문 하나씩 빼고 맞춰 보기 (영향 큰 논문 찾기)
for drop in PAPERS:
    sub = [p for p in PTS if p[0] != drop]
    keep = [q for q in PAPERS if q != drop]
    def rs(x):
        rr, mm = x[0], x[1]
        SS = dict(zip(keep, x[2:]))
        return np.array([wt * (SS[p] * shape(rr, mm, b, t, n, k, rho, w, h) - v) / v for p, b, t, n, k, rho, w, h, v, wt in sub])
    f3 = least_squares(rs, [1.0, 1.5] + [45.0] * len(keep), bounds=([0.3, 0.3] + [5] * len(keep), [3, 5] + [150] * len(keep)))
    print(f"  {drop} 빼면: r={f3.x[0]:.2f} m={f3.x[1]:.2f}")

json.dump({"r": r, "m": m, "S": S, "rms_rel": rms_unw, "rms_rel_weighted": best,
           "r_range": [ok[0][0], ok[-1][0]],
           "profile": prof,
           "made": "2026-12-10", "inputs": "docs/data/extra_measured.json + PMC12251818 5점",
           "note": "S 는 논문별 절대 수준. 표에는 r·m(모양)만 쓰고 절대값은 PMC12251818 실측에 맞춘다."},
          open(HERE / "multi_params.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
