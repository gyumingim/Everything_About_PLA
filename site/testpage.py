"""휨 실험 페이지 (public/test.html) — 사전 등록 예측(docs/data/bend_test_prereg.json, 얼린 값)을 표로. build.py 가 부른다.
실측이 생기면 docs/data/bend_test_results.json 에 {"S0": [kg1, kg2, kg3], ...} 로 넣으면 실측 칸에 나온다."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent / "docs" / "data"
NAV = '<nav><a href="/">출력 설정</a><a href="/strength.html">벽·인필 강도</a><a href="/fit.html">나사·너트 치수</a><a class="on" href="/test.html">휨 실험</a></nav>'
PHYS = {"휨": "아랫면 균열", "전단": "옆벽 층 벌어짐", "꺼짐": "누름점 찌그러짐", "주름": "윗판 꺾임"}


def cfg(r):
    if r["i"] >= 100:
        return f'두께 <b>{r["t"]} mm</b> · 꽉 채움 (인필 100 %)'
    return f'두께 <b>{r["t"]} mm</b> · 벽 <b>{r["n"]}</b> · 상하 <b>{r["k"]}</b>층 · 인필 <b>{r["i"]} %</b>'


def build():
    P = json.loads((DOCS / "bend_test_prereg.json").read_text(encoding="utf-8"))
    rf = DOCS / "bend_test_results.json"
    RES = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}
    rows = ['<tr><th>ID</th><th>두께·설정</th><th>가르는 것</th><th class="num">무게 g</th><th class="num">파괴 kg<br><small>보수–낙관</small></th>'
            '<th class="num">비율 예측</th><th>파괴 모드 예측</th><th>용도</th><th class="num">실측 1</th><th class="num">실측 2</th><th class="num">실측 3</th></tr>']
    for r in P["rows"]:
        mode = PHYS[r["mode"]] + (f' <small>({r["mode"]}/{r["mode2"]} 구분 불가)</small>' if r.get("mode2") else "")
        if r["id"] == "H1p":
            mode += '<small>H1 과 같게 예측 — 평판 누름</small>'
        ratio = (f'{r["id"]}/{r["ref"]} = <b>{r["ratio"][0]:.2f}' + (f'–{r["ratio"][1]:.2f}' if r["ratio"][1] != r["ratio"][0] else "") + "</b>") if r.get("ref") else "기준"
        m = RES.get(r["id"], [])
        meas = "".join(f'<td class="num">{(f"{m[j]:.2f}" if j < len(m) and m[j] is not None else "")}</td>' for j in range(3))
        rows.append(f'<tr><td><b>{r["id"]}</b></td><td>{cfg(r)}</td><td>{r["what"]}</td><td class="num">{r["g"]:.2f}</td>'
                    f'<td class="num">{r["lo"]:.1f}–{r["hi"]:.1f}</td><td class="num">{ratio}</td><td>{mode}</td><td>{r["use"]}</td>{meas}</tr>')
    table = "\n".join(rows)
    fig = ('<svg viewBox="0 0 440 210" style="width:100%;max-width:520px;display:block;margin:6px 0" role="img" aria-label="받침 두 개, 가운데 누름봉, 아래 물통">'
           '<rect x="10" y="150" width="420" height="10" fill="var(--line)"/>'
           '<rect x="70" y="70" width="18" height="80" fill="var(--muted)" opacity=".5"/><rect x="352" y="70" width="18" height="80" fill="var(--muted)" opacity=".5"/>'
           '<circle cx="79" cy="66" r="6" fill="var(--muted)"/><circle cx="361" cy="66" r="6" fill="var(--muted)"/>'
           '<rect x="50" y="50" width="340" height="10" rx="1" fill="var(--accent)" opacity=".8"/>'
           '<circle cx="220" cy="44" r="6" fill="#e0782a"/>'
           '<path d="M214 44 L210 120 M226 44 L230 120" stroke="#e0782a" stroke-width="1.5" fill="none"/>'
           '<path d="M196 120 h48 l-6 44 h-36 z" fill="#2f6fd6" opacity=".35" stroke="#2f6fd6"/>'
           '<path d="M200 140 h40" stroke="#2f6fd6" stroke-width="1" opacity=".6"/>'
           '<line x1="79" y1="30" x2="361" y2="30" stroke="var(--muted)"/><line x1="79" y1="25" x2="79" y2="35" stroke="var(--muted)"/><line x1="361" y1="25" x2="361" y2="35" stroke="var(--muted)"/>'
           '<text x="220" y="24" font-size="12" text-anchor="middle" fill="var(--muted)">받침 간격 100 mm (봉 중심)</text>'
           '<text x="96" y="88" font-size="11" fill="var(--muted)">받침봉 Ø8–10</text>'
           '<text x="252" y="48" font-size="11" fill="#e0782a">누름봉 Ø10 + 끈</text>'
           '<text x="252" y="148" font-size="11" fill="#2f6fd6">물통 (바닥에서 3 cm 이내)</text>'
           '<text x="20" y="46" font-size="11" fill="var(--accent)">시편 130 × 10</text>'
           '<text x="220" y="185" font-size="11" text-anchor="middle" fill="var(--muted)">수건 깔기 · 보안경</text></svg>')
    meta = P["meta"]
    head = (HERE / "public" / "index.html").read_text(encoding="utf-8")
    head = head[:head.index("<body>")].replace("<title>PLA 출력 설정 — P1S</title>", "<title>휨 실험 — PLA P1S</title>")
    head = head.replace("</style>", "  td small, td b + small { display:block; color: var(--muted); font-size: 12px; font-weight: 400; }\n"
                        "  ol li { margin: 4px 0; } .tiny { color: var(--muted); font-size: 13px; }\n</style>")
    body = f'''<body>
<main>
  {NAV}
  <h1>휨 실험 — 공식을 믿을 수 있는지 집에서 확인</h1>
  <p class="sub">강도 페이지의 휨 공식은 아직 실측이 한 점도 없습니다. 막대 30개를 눌러 부러뜨려 공식이 맞는지 가립니다.</p>

  <h2>공통 조건</h2>
  <ul>
    <li>시편 <b>길이 130 × 폭 10 mm</b>, 두께는 표대로. <b>눕혀</b> 출력, 길이를 X 방향으로.</li>
    <li>레이어 <b>0.2 mm</b>, 선폭 전부 <b>0.4 mm</b>, 인필 <b>grid(격자) 45°</b>. 같은 스풀(건조), 판 위 위치는 섞기.</li>
    <li>슬라이서: <b>상단/하단 쉘 최소 두께 = 0</b> (안 하면 층 수가 지정대로 안 나옴). 미리보기에서 벽·상하 층 수 확인.</li>
    <li>출력 후 <b>24시간</b> 두었다가 시험.</li>
    <li>종류마다 <b>3개</b> (H1p 는 H1 과 같은 시편 3개를 평판으로 누름) → 30개.</li>
  </ul>

  <h2>시편과 사전 등록 예측</h2>
  <p class="tiny">예측값은 시험 <b>전에</b> 고정했습니다 ({meta["made"]}, 모델: <code>site/force.py</code> modes_kg). 실측이 나와도 이 값은 고치지 않고 옆에 적습니다 — 결과를 보고 공식을 끼워 맞추는 것을 막기 위해서입니다.
  보수 = 공식 계수 r 하한 · 휨강도 45 MPa · 벽 기둥 항 ½, 낙관 = r 상한 · 70 MPa. 범위는 오차 범위가 아니라 가정 두 묶음의 계산값입니다.</p>
  <div class="wrap"><table>
{table}
  </table></div>
  <p class="tiny"><b>맞춤용</b> 시편(S0·S1·H1·H3·H5·H1p)으로만 계수(꽉 찬 휨강도, 휨용 벽 계수, 주름 또는 벽 기둥 배율 — 최대 3개)를 다시 맞추고,
  <b>검증용</b>(H2·H4·T1·T2)은 맞춤에 쓰지 않고 새 공식이 미리 맞히는지 봅니다. 같은 데이터로 맞추고 채점하면 공식이 늘 좋아 보이기 때문입니다.
  인장 쪽 인필 지수 m 은 이 실험으로 못 가립니다(휨에서는 인필 몫이 작아 H4/H1 이 거의 안 움직임).</p>

  <h2>측정 방법</h2>
  {fig}
  <ol>
    <li><b>받침</b>: 지름 8–10 mm 둥근 봉 2개를 같은 높이로 고정. 간격(봉 중심) <b>100 ± 0.5 mm</b>, 캘리퍼스로.</li>
    <li><b>누름봉</b>: 지름 10 mm 봉이나 볼트를 시편 가운데에 걸치고 끈으로 아래 물통을 매단다. H1p 만 폭 20 mm 평판을 대고 누른다.</li>
    <li><b>물통</b>: 바닥에서 3 cm 이내로 띄우고 밑에 수건. <b>보안경</b>을 쓴다 (PLA 는 깨질 때 튐).</li>
    <li><b>하중</b>: 빈 통에서 시작해 가는 물줄기로 <b>분당 약 2–4 kg</b>. 모든 시편이 1–3분 안에 깨지게 속도를 맞춘다 (오래 걸면 더 낮은 하중에서 깨짐). T1·T2 는 26–29 kg 까지 갈 수 있어 2 L 물병 묶음을 같이 준비.</li>
    <li><b>깨지면</b> 물을 바로 멈추고 통·물·걸이를 <b>통째로</b> 단다 (여행용 손저울 50 kg급, ±0.05 kg).</li>
    <li><b>촬영</b>: 옆에서 휴대폰 슬로모션 — 어디가 먼저 깨지는지 보려고.</li>
    <li><b>기록</b>: 시험 전 시편 무게(0.01 g)·실제 폭·두께, 파괴 kg, 처음 깨진 곳(윗판 눌림·꺾임 / 아랫면 균열 / 옆벽 층 벌어짐 / 끝단 미끄러짐), 파단면 사진, 실내 온도.</li>
  </ol>

  <h2>합격 기준 (시험 전에 고정)</h2>
  <ol>
    <li><b>핵심 주장</b>: T2 / S0 ≥ <b>2.0</b> 이면 합격, <b>1.5 미만</b>이면 불합격 → "두껍게 + 속 비우기" 표를 내린다.</li>
    <li><b>비율</b>: 꽉 찬 휨강도를 S0·S1 로만 보정한 뒤, 속 빈 시편의 예측/실측이 <b>±25 %</b> 안이면 합격. 한 종이라도 ±40 % 를 넘으면 그 파괴 모드 식은 불합격.</li>
    <li><b>순위</b>: H2 &gt; H1, H5 &gt; H1, T2 &gt; S1 이어야 한다.</li>
    <li><b>파괴 모드</b>: H3·T1 은 윗판이 먼저 꺾이고, 나머지는 아랫면 균열. H3 가 H1 보다 25 % 넘게 약하면 주름 식이 낙관적 → 인필 하한을 15 % 로 올린다.</li>
    <li><b>무게</b>: 무게 식이 실측 시편 무게와 <b>±8 %</b> 안.</li>
  </ol>
  <p class="tiny">반복 3개에 흩어짐 5–10 % 를 가정하면 약 20 % 넘는 차이만 가릴 수 있습니다. H4 처럼 "거의 같음"을 예측한 것은 ±15 % 안이면 합격으로 봅니다.
  모두 통과하면 2차로 새 조합 3–4종(예: 8 mm 벽 3·상하 4·인필 20, 폭 20 mm 한 종, gyroid 한 종)을 다시 예측부터 적고 시험합니다. 그것도 ±25 % 안이면 "실측 검증됨 (폭 10–20, 두께 4–10, 인필 10–30 %)"이라고 씁니다.</p>

  <h2>비용·시간 (추정)</h2>
  <ul>
    <li>필라멘트 약 <b>170 g</b> (4–5천 원) · 손저울 없으면 약 1만 원.</li>
    <li>출력 2판 <b>6–8시간</b> · 시험 약 <b>3시간</b>.</li>
  </ul>

  <p class="note">결과(시편별 kg 3개와 깨진 곳)를 채팅으로 주면 이 표의 실측 칸을 채우고, 맞춤용 시편으로 공식을 다시 맞춘 뒤 검증용으로 채점합니다.</p>
  <footer>사전 등록 원본: docs/data/bend_test_prereg.json · 생성: site/testpage.py</footer>
</main>
</body>
</html>
'''
    (HERE / "public" / "test.html").write_text(head + body, encoding="utf-8", newline="\n")
