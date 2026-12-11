# 할 일 (나중에)

- **휨 실측 9종 — 결과 오면 계수 재맞춤** (2026-12-11 등록)
  - 계획·사전 등록 예측: https://pla-print-settings.a31620504.workers.dev/test · `docs/data/bend_test_prereg.json` (얼린 값, 고치지 말 것)
  - 실측은 `docs/data/bend_test_results.json` 에 `{"S0": [kg1, kg2, kg3], ...}` 로 넣고 `cd site && python build.py` → 실측 칸이 채워짐.
  - 맞춤용(S0·S1·H1·H3·H5·H1p)으로만 계수 최대 3개(꽉 찬 휨강도, 휨용 벽 계수, 주름 또는 벽 기둥 배율)를 다시 맞추고, 검증용(H2·H4·T1·T2)으로 채점.
  - 합격 기준 1(T2/S0 ≥ 2.0)·2(±25 %) 통과 시 strength 1절 휨 표의 "가설" 표시를 내리고, 실패하면 규칙 4개와 실측표만 남긴다.
- Sherrill 벽 실험 그래프 수치화(벽 0–3 × 상하 0·5 × 인필 15·60) → 인필 지수 m 을 한 점이 아닌 여러 점으로.
