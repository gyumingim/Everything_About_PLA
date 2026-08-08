# PLA 구조설계 조회기 (FastAPI)

공개 문헌의 FDM PLA 실측 데이터를 조회하고 크리프·피로·필렛 한계를 검증하는 로컬 웹 도구.

## 실행

```bash
cd web
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

→ http://127.0.0.1:8000

API 문서는 http://127.0.0.1:8000/docs (FastAPI 자동 생성)

## 구조

```
web/
  main.py            FastAPI — 페이지와 /api/dataset 제공
  data.py            데이터셋 (docs/07-dataset.md 를 그대로 옮긴 것)
  static/index.html  페이지. /api/dataset 을 읽어 클라이언트에서 계산
  requirements.txt
```

**단일 진실 원천은 [`../docs/07-dataset.md`](../docs/07-dataset.md)** 입니다.
값을 고칠 때는 **그 문서를 먼저 고치고** `data.py`를 맞추십시오.

## 엔드포인트

| 경로 | 내용 |
|---|---|
| `GET /` | 페이지 |
| `GET /api/dataset` | 전체 데이터셋 (JSON) |
| `GET /api/health` | 상태 + 데이터 점 개수 |

## 계산 내용

| 항목 | 근거 |
|---|---|
| 인필 → 인장강도·영률 | 실측 보간 (80 % 영률 이상치 제외) |
| 벽 개수 → 강도 배율 | 실측 보간, 2겹 기준 정규화 |
| 공정 파라미터 회귀 | 논문 회귀식, 유효범위 이탈 시 경고 |
| 노즐/레이어 비 r | `UFS = UFS_max − 58.19/r^1.5`, 구간 판정 |
| 굽힘 응력·처짐 | `σ = Mc/I`, `δ = FL³/(48EI)` 또는 `FL³/(3EI)` |
| 크리프 한계 | 10 MPa (25 °C 무파단 실측) |
| 피로 한계 | UTS의 60 % (약 10만 사이클) |
| 필렛 | R/T 구간 판정 + PLA 취성 보정 (Kf ≈ Kt) |

## ⚠️ 한계

1. **벽 개수와 인필은 서로 다른 논문에서 각각 측정**됐습니다. 곱해서 합치는 것은 **가정**입니다.
2. **벽 4겹 이상 데이터 없음** — 외삽하지 않고 3겹 값으로 고정 후 경고합니다.
3. **필렛 Kt는 R/T < 0.5 구간의 정확한 값을 내지 않습니다** — Peterson 원본(유료) 미확보.
4. 프린터·재료·시험규격이 데이터셋마다 다릅니다. **경향 비교용**입니다.
5. 미수록 항목은 `docs/07-dataset.md` §11 참조.

**사람이 타는 구조물에는 자체 시험이 필수입니다.**

## 검증

```bash
cd web
python -c "
import data, json
d = data.as_dict()
rg = d['regression']; c = rg['coef']
ts = rg['const'] + c['speed']*600 + c['layer']*0.4 + c['line_w']*0.4 + c['infill']*100
print(f'회귀 검산: {ts:.2f} MPa (논문 실측 최대 47.84)')
"
```
