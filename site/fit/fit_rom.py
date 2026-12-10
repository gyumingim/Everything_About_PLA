"""면적 가중(혼합 법칙) 강도 모델을 PMC12251818 데이터에 맞춘다.
σ = (A_벽·σ_w + A_상하·σ_s + A_코어·σ_s·ρ^m) / A
가정: 시편 게이지 단면 10×4 mm (ISO 527-2 1A 로 추정 — 논문 미기재), 선폭 0.4 mm(미기재), 레이어 0.2 mm."""
import json, sys
import numpy as np
from scipy.optimize import least_squares
sys.stdout.reconfigure(encoding="utf-8")

def areas(b, t, n, k, w, h):
    A = b * t
    wall = min(2 * n * w, b) * t                  # 양옆 벽 띠, 전 두께
    inner_b = max(b - 2 * n * w, 0)
    skin = inner_b * min(2 * k * h, t)            # 위·아래 솔리드 층
    core = inner_b * max(t - 2 * k * h, 0)
    return A, wall, skin, core

def model(p, b, t, n, k, rho, w=0.4, h=0.2):
    sw, ss, m = p
    A, aw, as_, ac = areas(b, t, n, k, w, h)
    return (aw * sw + as_ * ss + ac * ss * rho ** m) / A

# PMC12251818 (FlashForge PLA, 허니콤, 레이어 0.2) — 벽 수 = 상하 층 수
TRAIN = [  # n, k, rho, σ
    (1, 1, 0.6, 21.79), (2, 2, 0.6, 28.59), (3, 3, 0.6, 32.94),
    (3, 3, 0.4, 30.75), (3, 3, 1.0, 49.11),
]
B, T = 10.0, 4.0
def res(p):
    return [model(p, B, T, n, k, r) - s for n, k, r, s in TRAIN]
fit = least_squares(res, [60, 45, 1.0], bounds=([20, 20, 0.1], [120, 100, 4]))
p = fit.x
print("params σ_w=%.1f σ_s=%.1f m=%.2f" % tuple(p))
for (n, k, r, s), e in zip(TRAIN, res(p)):
    print(f"  train n={n} k={k} ρ={r:.1f}: meas {s:5.2f} pred {s+e:5.2f}  err {e:+.2f}")

# 독립 검증 1: Khmissi 2026 — 150×20×4, 레이어 0.1, 인필 40 %, 벽 2/4/6 × 상하 2/4/6
print("Khmissi (20×4, h=0.1, ρ=0.4): 실측 범위 27.22–49.5, 최적 검증 53.26 (벽6·상하6, 삼각형)")
for n, k in [(2, 2), (2, 6), (6, 2), (4, 4), (6, 6)]:
    print(f"  n={n} k={k}: pred {model(p, 20, 4, n, k, 0.4, h=0.1):.1f}")
# 독립 검증 2: PMC11315003 (Bambu X1C, 상단 4 / 하단 3 ≈ k=3.5, 벽 수 미기재 → 2·3 둘 다)
print("PMC11315003 (10×4 가정, k=3.5): 실측 40:22.49 60:26.95 80:35.54 100:45.00")
for n in (2, 3):
    print(f"  벽{n}: " + "  ".join(f"{int(r*100)}:{model(p, B, T, n, 3.5, r):.1f}" for r in (0.4, 0.6, 0.8, 1.0)))
# 벽/상하 강도비는 학습 데이터로 잘 분리되지 않음 (벽 수 = 상하 층 수).
# 학습 오차는 비 1.2–2.0 을 약하게 선호, Khmissi ANOVA(상하 78 % vs 벽 16.5 %)는 비 ~0.6–0.7 을 가리킴.
# → 중앙 1.0(절충), 범위 0.6–1.64. (독립 검사 2026-12-10 반영)
SETS = {}
for name, ratio in (("lo", 0.6), ("mid", 1.0), ("hi", 1.64)):
    f2 = least_squares(lambda q: res([q[0] * ratio, q[0], q[1]]), [45, 1.5], bounds=([10, 0.1], [150, 4]))
    SETS[name] = {"ratio": ratio, "sigma_w": f2.x[0] * ratio, "sigma_s": f2.x[0], "m": f2.x[1],
                  "rms": float(np.sqrt(np.mean(np.square(f2.fun)))), "max_err": float(np.max(np.abs(f2.fun)))}
    print(name, SETS[name])
json.dump({"sets": SETS, "train_section": [B, T], "w": 0.4, "h": 0.2,
           "note": "PMC12251818 5점 맞춤. 시편 10×4·선폭 0.4 는 가정(논문 미기재). 상대 비율로만 쓴다."},
          open(__file__.replace("fit_rom.py", "rom_params.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
