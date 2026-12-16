# Everything About PLA

PLA·TPU 로 **사람이 타는 탈것의 비공기압 휠(NPT)** 을 3D 프린팅하기 위한 자료집 + 계산기 + STL 생성기.
시험 장비가 없어서, 논문 값과 계산으로 "이 치수면 버틴다"를 근거 있게 말하는 것이 목적이다.

| 구성 | 내용 |
|---|---|
| `docs/` | 문헌에서 모은 PLA·TPU 물성과 출처 (모든 숫자의 근거) |
| `web/` | FastAPI 계산기: 단면·보·좌굴·필렛·크리프·기어 + 휠/부품 STL 생성기 |
| `site/` | 벽 수·인필별 강도 표, 휨 실험 예측을 담은 정적 페이지 |
| `bambu_presets/` | 실제로 쓴 Bambu Lab P1S 출력 설정 |

> ⚠️ **실물 하중 시험을 하지 않았다.** 계산 검사가 통과한 것과 사람이 타도 되는 것은 다르다.

## 빠른 시작

```bash
git clone https://github.com/gyumingim/Everything_About_PLA.git
cd Everything_About_PLA/web
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

| 주소 | 화면 |
|---|---|
| http://127.0.0.1:8000/ | 구조 계산기 |
| http://127.0.0.1:8000/wheel | 휠 생성기 (STL 내려받기) |
| http://127.0.0.1:8000/parts | 차량 부품 8종 생성기 |
| http://127.0.0.1:8000/docs | API 문서 |

## 검사

```bash
python regen.py               # 검사 실행 → 문서 숫자 갱신 → 게이트
python regen.py --check       # 아무것도 쓰지 않고 검사만
python regen.py --skip-tests  # 직전 검사 기록 재사용
```

개별 검사는 `web/` 에서 `python test_calc.py`, `test_wheel.py`, `test_parts.py`, `test_fea.py`.
Windows 에서는 `PYTHONIOENCODING=utf-8` 이 필요하다. **하나라도 실패하면 STL 을 출력하지 말 것.**

## 구조

```
docs/00-INDEX.md      자료 목차 (여기부터)
docs/01~04            PLA·TPU 물성, 벽·인필, 크리프·피로
docs/05, 06, 10       휠 설계, 비슷한 분야 자료, 기어 마모
docs/07-dataset.md    계산기 데이터 원본 (web/data.py 가 옮긴 것)
docs/08               FDM 설계 팁 330건 (교차 검증 안 됨)
docs/11               벽·패턴별 추가 실측 자료
docs/99-sources.md    출처와 등급
web/calc.py           모든 수식
web/wheel.py parts.py tpu.py   휠·부품·트레드
web/mesh.py stlcheck.py        메시 생성과 독립 STL 검사
web/pdg/              값 의존 그래프와 게이트
site/build.py         site/public 페이지 생성
bom.py onepager.py parts_export.py   부품표·요약·STL 내보내기
out/                  생성된 STL 예시
```

작업 순서는 [HANDOFF.md](HANDOFF.md)(전체 인계) → [STATUS.md](STATUS.md)(진행) → [HARNESS.md](HARNESS.md)(규칙) → [DEFECTS_LOG.md](DEFECTS_LOG.md)(찾은 결함).

## 값을 바꿀 때

- 설계 상수의 기준은 **코드**다. 예: 설계하중은 `web/calc.py`, 물성은 `web/data.py`.
- 문서의 `<!-- pdg:fact ... -->` 안 숫자는 `regen.py` 가 덮어쓴다. 손으로 고치면 게이트가 실패한다.
- 근거 없는 숫자는 "근거 없음"이라고 적는다.

## 설계 조건과 핵심 값

- 휠당 50 kg(490.5 N), 실내, 몇 시간짜리 시연용
- PLA 설계응력 상한 10 MPa (크리프 기준), 피로 한계는 인장강도의 60 %
- 좌굴 계산에는 **압축** 탄성계수(1370 MPa)를 쓴다. 인장 값(2389 MPa)을 쓰면 크게 낙관적이다
- 출력 후 하루 두고 쓰면 크리프 처짐이 줄어든다 (3시간 기준 1.56배 → 1.27배)

## 남은 일

1. 시제품 출력 후 정하중 시험. 계산으로 대신할 수 없다.
2. `site/` 의 휨 실험: 예측은 미리 적어 두었고 실험은 아직이다.
3. 앞바퀴 브레이크 캘리퍼 마운트 없음 (D-64).
4. 전복 모멘트 계산에는 실제 조립 치수가 필요하다 (D-24).
