# Bambu Studio 프리셋 백업 (2026-12-10)

프린터: Bambu Lab P1S, 0.4 노즐, Textured PEI 판. Bambu Studio 2.05.
원본 위치: `%APPDATA%\BambuStudio\user\<id>\process|filament\*.json` (사용자 프리셋은 기본값과 **다른 값만** 들어 있음).

## 지금 쓰는 조합 (레이저 클램프 B 세워 출력, 2026-12-10 14:37 슬라이스 화면 기준)
- 공정: `process/2026-12-03 외벽느림.json` (상속: 0.20mm Standard @BBL X1C)
- 필라멘트: `filament/Bambu PLA Basic @BBL P1S 0.4 nozzle - 복사.json` (상속: Bambu PLA Basic @BBL P1S 0.4 nozzle)
- 프린터: Bambu Lab P1S 0.4 nozzle (기본값, 사용자 수정 없음)

### 외벽느림 (공정) 핵심 값
| 항목 | 값 | 기본값 |
|---|---|---|
| 벽 생성기 | arachne | classic |
| 벽 수 | 5 | 2 |
| 외벽 가속도 | 2000 | 5000 |
| 외벽 속도 | 100 | 200 |
| 정밀 외벽 | 켬 | 끔 |
| 상단 층 | 6 | |
| 내부 채움 | gyroid | |
| XY 구멍 보정 | 0.1 | 0 |
| 브림 | 바깥만 9 mm | |
| 서포트 | 켬, 45° | 끔 |
| 다림질 | 윗면 | |

### PLA "- 복사" (필라멘트) 핵심 값 (12:21 저장본)
노즐 215 °C (첫 층 215), 보조팬 100, 첫 3층 팬 끔, 유량 0.98, Z-hop 0.4 나선, Textured 판 60 °C.

## 파일
- `process/*.json`, `filament/*.json` — 이 PC 의 사용자 프리셋 전부 (외벽느림, 2026-12-03, X1C 복사, 기본적인셋팅ㅇㅇ / PLA 복사, 보조팬70, 큰판(배기팬 약함), 기본적인셋팅).
- `part3mf_project_settings_1138.json` — `part.3mf` (11:38 저장) 안의 전체 설정 (모든 값 펼친 것). **주의: 그 뒤에 바꾼 값(arachne, 벽 순서, 노즐 215, 보조팬)은 반영 전** — 참고용.

## 다시 넣는 법
Bambu Studio 를 끈 뒤 json 을 위 원본 위치의 같은 폴더에 복사하고 다시 켠다. (또는 프리셋 메뉴 → 가져오기)
화면에서 저장 안 한 수정은 이 백업에 없다 — 저장(디스크 아이콘) 후 다시 백업할 것.
