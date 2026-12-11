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
        return f'두께 <b>{r["t"]} mm</b> · 벽 <b>2</b> · 인필 <b>100 %</b> (꽉 채움)'
    return f'두께 <b>{r["t"]} mm</b> · 벽 <b>{r["n"]}</b> · 상하 <b>{r["k"]}</b>층 · 인필 <b>{r["i"]} %</b>'


def build():
    P = json.loads((DOCS / "bend_test_prereg.json").read_text(encoding="utf-8"))
    REV = P["revisions"][-1] if P.get("revisions") else None
    ROWS = REV["rows"] if REV else P["rows"]
    ORIG = {r["id"]: r for r in P["rows"]}
    rf = DOCS / "bend_test_results.json"
    RES = json.loads(rf.read_text(encoding="utf-8")) if rf.exists() else {}
    t1 = ['<tr><th>ID</th><th class="num">두께</th><th class="num">벽</th><th class="num">상하</th><th class="num">인필</th><th>누르는 법</th></tr>']
    t2 = ['<tr><th>ID</th><th class="num">먼저 걸기<br><small>물병 kg</small></th><th class="num">물 붓기<br><small>kg/분</small></th><th class="num">예상 파괴<br><small>kg</small></th><th class="num">실측 1</th><th class="num">실측 2</th><th class="num">실측 3</th></tr>']
    t3 = ['<tr><th>ID</th><th>가르는 것</th><th class="num">무게 g</th><th class="num">비율 예측</th><th>먼저 깨질 곳</th><th>용도</th></tr>']
    for r in ROWS:
        mode = PHYS[r["mode"]] + (f' <small>{r["mode"]}/{r["mode2"]} 구분 불가</small>' if r.get("mode2") else "")
        o = ORIG.get(r["id"])
        rng = f'{r["lo"]:.1f}–{r["hi"]:.1f}'
        ratio = (f'{r["id"]}/{r["ref"]} <b>{r["ratio"][0]:.2f}' + (f'–{r["ratio"][1]:.2f}' if r["ratio"][1] != r["ratio"][0] else "") + "</b>") if r.get("ref") else "기준"
        if o and o.get("ratio") and o["ratio"] != r["ratio"]:
            ratio += f'<small>원본 {o["ratio"][0]:.2f}</small>'
        m = RES.get(r["id"], [])
        m = m["kg"] if isinstance(m, dict) else m
        meas = "".join(f'<td class="num">{(f"{m[j]:.2f}" if j < len(m) and m[j] is not None else "")}</td>' for j in range(3))
        flat = r["id"] in ("H1p", "S1p")
        full = r["i"] >= 100
        how = f'폭 20 mm 평판 <small>{r["ref"]} 와 같은 설정</small>' if flat else "봉"
        t1.append(f'<tr><td><b>{r["id"]}</b></td><td class="num">{r["t"]} mm</td><td class="num">{2 if full else r["n"]}</td>'
                  f'<td class="num">{"—" if full else r["k"]}</td><td class="num">{"100 %" if full else str(r["i"]) + " %"}</td><td>{how}</td></tr>')
        big = ' style="color:#c0392b"' if r["bucket_max_kg"] > 10 else ""
        t2.append(f'<tr><td><b>{r["id"]}</b></td><td class="num">{r["preload_kg"]:.1f}</td><td class="num"{big}>{r["rate_kg_min"]:.1f}</td>'
                  f'<td class="num">{rng}</td>{meas}</tr>')
        t3.append(f'<tr><td><b>{r["id"]}</b></td><td>{r["what"]}</td><td class="num">{r["g"]:.2f}</td><td class="num">{ratio}</td><td>{mode}</td><td>{r["use"]}</td></tr>')
    T1, T2, T3 = "\n".join(t1), "\n".join(t2), "\n".join(t3)
    n_sp = 3 * len(ROWS)
    grams = 3 * sum(r["g"] for r in ROWS)
    rev_html = ""
    if REV:
        rev_html = (f'<details class="tiny"><summary><b>{REV["label"]}</b> — 시험 전에 고친 내용 (원본은 JSON <code>rows</code> 에 그대로)</summary><ul>'
                    + "".join(f"<li>{c}</li>" for c in REV["changes"]) + "</ul></details>")
    fig = ('<svg viewBox="0 0 440 260" style="width:100%;max-width:520px;display:block;margin:6px 0" role="img" aria-label="구멍 뚫린 나무판 위 받침봉 두 개, 가운데 누름봉, 끈이 구멍을 지나 판 아래 가방과 통에 연결">'
           '<line x1="0" y1="248" x2="440" y2="248" stroke="var(--line)" stroke-width="3"/>'
           '<rect x="14" y="150" width="70" height="98" fill="var(--muted)" opacity=".25"/><rect x="356" y="150" width="70" height="98" fill="var(--muted)" opacity=".25"/>'
           '<text x="49" y="205" font-size="11" text-anchor="middle" fill="var(--muted)">의자·블록</text><text x="391" y="205" font-size="11" text-anchor="middle" fill="var(--muted)">의자·블록</text>'
           '<rect x="10" y="138" width="195" height="12" fill="#a0703a" opacity=".7"/><rect x="235" y="138" width="195" height="12" fill="#a0703a" opacity=".7"/>'
           '<text x="220" y="162" font-size="10" text-anchor="middle" fill="#a0703a">구멍 30 mm</text>'
           '<rect x="150" y="126" width="8" height="12" fill="#a0703a"/><rect x="282" y="126" width="8" height="12" fill="#a0703a"/>'
           '<circle cx="165" cy="132" r="6" fill="var(--muted)"/><circle cx="275" cy="132" r="6" fill="var(--muted)"/>'
           '<rect x="135" y="120" width="170" height="6" rx="1" fill="var(--accent)" opacity=".85"/>'
           '<circle cx="220" cy="114" r="6" fill="#e0782a"/>'
           '<path d="M214 114 L214 176 M226 114 L226 176" stroke="#e0782a" stroke-width="1.5" fill="none"/>'
           '<circle cx="220" cy="180" r="5" fill="none" stroke="#e0782a" stroke-width="2"/>'
           '<path d="M216 184 L180 196 M224 184 L262 196" stroke="#e0782a" stroke-width="1.5" fill="none"/>'
           '<rect x="150" y="196" width="60" height="34" rx="4" fill="#8a6d3b" opacity=".35" stroke="#8a6d3b"/>'
           '<rect x="158" y="203" width="12" height="24" fill="#2f6fd6" opacity=".4"/><rect x="174" y="203" width="12" height="24" fill="#2f6fd6" opacity=".4"/><rect x="190" y="203" width="12" height="24" fill="#2f6fd6" opacity=".4"/>'
           '<path d="M236 196 h52 l-6 38 h-40 z" fill="#2f6fd6" opacity=".35" stroke="#2f6fd6"/>'
           '<line x1="165" y1="92" x2="275" y2="92" stroke="var(--muted)"/><line x1="165" y1="87" x2="165" y2="97" stroke="var(--muted)"/><line x1="275" y1="87" x2="275" y2="97" stroke="var(--muted)"/>'
           '<text x="220" y="84" font-size="12" text-anchor="middle" fill="var(--muted)">받침 간격 100 mm (봉 중심)</text>'
           '<text x="96" y="118" font-size="11" fill="var(--muted)">강철 봉 Ø10</text>'
           '<text x="300" y="112" font-size="11" fill="#e0782a">누름봉 Ø10 + 끈 100 kg급</text>'
           '<text x="20" y="114" font-size="11" fill="var(--accent)">시편 130 × 10</text>'
           '<text x="146" y="135" font-size="10" fill="#a0703a" text-anchor="end">멈춤목</text>'
           '<text x="146" y="243" font-size="11" text-anchor="end" fill="#8a6d3b">가방: 물병 (먼저)</text>'
           '<text x="296" y="222" font-size="11" fill="#2f6fd6">통: 물 (나중, ≤ 약 10 kg)</text>'
           '<text x="296" y="242" font-size="11" fill="var(--muted)">바닥에서 3 cm 이내 · 수건</text>'
           '<text x="220" y="24" font-size="12" text-anchor="middle" fill="var(--muted)">욕실·베란다 · 보안경 · 발은 통 밑에 두지 않기</text></svg>')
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
    <li>같은 스풀(건조), 판 위 위치는 섞기. 출력 후 <b>24시간</b> 두었다가 시험.</li>
    <li>종류마다 <b>3개</b> (H1p·S1p 는 H1·S1 과 같은 설정으로 따로 3개씩 출력해 평판으로 누름) → <b>{n_sp}개</b>.</li>
  </ul>
  <h3>Bambu Studio 설정</h3>
  <p class="tiny">항목 이름은 Bambu Studio 영문 화면 기준입니다. 이름은 기억에 의존했고 메뉴 위치·한국어 번역은 버전마다 다를 수 있습니다 (<b>확인 안 됨</b> — 다르면 비슷한 이름을 찾아 주세요).</p>
  <ul>
    <li><b>Layer height</b> 0.2 · <b>Initial layer height</b> 0.2 mm.</li>
    <li><b>Line width</b> 전부 <b>0.4 mm</b> (기본값은 0.42·0.45·0.5 처럼 서로 다름): Default · Initial layer · Outer wall · Inner wall · Sparse infill · Internal solid infill · Top surface.</li>
    <li><b>Wall loops</b> = 표의 벽 수. <b>S0·S1 은 벽 2 · Sparse infill density 100 %</b> 로 고정.</li>
    <li><b>Top shell layers</b> = <b>Bottom shell layers</b> = 표의 상하 층. <b>Top shell thickness = 0</b>, <b>Bottom shell thickness = 0</b> (0 이 아니면 층 수가 두께 기준으로 늘어남).</li>
    <li><b>Sparse infill pattern</b> = Grid, 방향 45° (Bambu 기본), <b>Sparse infill density</b> = 표의 인필.</li>
    <li><b>Only one wall on top surfaces</b> 끄기 (켜져 있으면 맨 윗층 벽이 1개로 줄어 누르는 면이 달라짐).</li>
  </ul>
  <p><b>미리보기 확인</b> (시편 종류마다, 확인 결과를 기록): ① 벽 수 ② 위·아래 꽉 찬 층 수 (층 슬라이더) ③ 맨 윗층에도 벽이 표의 수만큼 있는지 (Only one wall 꺼짐 확인)
  ④ <b>누름점(길이 65 mm 지점) 바로 아래</b> 인필이 격자 교차점인지 칸 가운데인지 — 주름·꺼짐 값이 달라질 수 있어 기록만 하고 고치지는 않음.</p>

  <h2>시편과 사전 등록 예측</h2>
  <p class="tiny">예측값은 시험 <b>전에</b> 고정했습니다 ({meta["made"]}, 모델: <code>site/force.py</code> modes_kg). 실측이 나와도 이 값은 고치지 않고 옆에 적습니다 — 결과를 보고 공식을 끼워 맞추는 것을 막기 위해서입니다.
  보수 = 공식 계수 r 하한 · 휨강도 45 MPa · 벽 기둥 항 ½, 낙관 = r 상한 · 70 MPa. 범위는 오차 범위가 아니라 가정 두 묶음의 계산값입니다.
  <b>무게 g 는 시편 전체(130 mm) 기준</b>입니다 — 강도 페이지의 g 는 받침 사이 100 mm 기준이라 같은 설정이면 이 표가 1.3 배 큽니다.</p>
  {rev_html}
  <h3>① 뽑을 것 <span class="tiny">— 종류마다 3개</span></h3>
  <div class="wrap"><table>
{T1}
  </table></div>
  <h3>② 시험할 때 <span class="tiny">— 물병을 먼저 걸고, 물을 이 속도로 부어 약 2분 안에 깨지게</span></h3>
  <div class="wrap"><table>
{T2}
  </table></div>
  <p class="tiny"><span style="color:#c0392b">빨간</span> 속도 = 통 물이 10 kg 을 넘는 시편 → 통이 약 10 kg 이 되면 2 L 병을 15초에 하나씩 더하기.</p>
  <details><summary><b>예측 상세 (사전 등록)</b> — 무엇을 가르는지 · 무게 · 비율 · 먼저 깨질 곳</summary>
  <div class="wrap"><table>
{T3}
  </table></div></details>
  <p class="tiny"><b>맞춤용</b>: S0·S1 → 꽉 찬 휨강도 σ, H1·H3·H5 → 휨용 벽 계수 r 과 주름 배율 c_w (2개). <b>검증용</b>(H2·H4·T1·T2)은 맞춤에 쓰지 않고 새 공식이 미리 맞히는지 봅니다.
  <b>반증 확인</b>(H1p·S1p)은 맞춤·채점에 쓰지 않습니다. 맞추는 방법은 시험 전에 <code>site/fit/bend_refit.py</code> 로 얼렸습니다 (Σ ln(실측/예측)² 최소, 격자 전수 탐색).
  인장 쪽 인필 지수 m 은 이 실험으로 못 가립니다(휨에서는 인필 몫이 작아 H4/H1 이 거의 안 움직임).</p>

  <h2>준비물·받침 틀</h2>
  {fig}
  <ol>
    <li><b>받침 틀</b>: 두께 18 mm 이상 나무판 한 장 (약 300 × 150 mm). 가운데에 폭 약 30 · 길이 약 60 mm 구멍을 뚫는다 — 끈이 지나가고, 시편이 휘어도 판에 안 닿게.</li>
    <li><b>받침봉</b>: 강철 봉 Ø10 (길이 60 mm 이상) 2개를 중심 간격 <b>100 ± 0.5 mm</b>(캘리퍼스)로 판 위에 놓는다. <b>봉 길이 전체가 판에 닿게</b> 하고, 바깥쪽에 각목을 나사로 박거나 얕은 홈(2–3 mm)을 파서 <b>구르지 않게</b> 막는다. 판은 의자 두 개(블록) 위에 걸쳐 아래로 짐이 매달릴 공간을 둔다.</li>
    <li><b>누름봉</b>: Ø10 봉이나 볼트를 시편 가운데(65 mm 지점)에 걸치고 양 끝에 끈. <b>끈은 100 kg급</b>(예: 파라코드)으로, 구멍을 지나 아래 고리에 묶는다. H1p·S1p 만 폭 20 mm 평판을 시편 위에 대고 그 위에 누름봉.</li>
    <li><b>틀 시험</b>: 시편 대신 강철 봉(또는 굵은 각목)을 올리고 <b>30 kg</b> 을 걸어 판·봉·끈·고리가 버티는지 먼저 본다.</li>
    <li><b>저울</b>: 여행용 손저울 50 kg급. 정확도는 약 <b>±1 %</b> 로 봅니다 (가정 — 제품마다 다름). 시작 전에 주방저울로 잰 <b>2 L 물병</b>을 달아 차이를 기록.</li>
    <li><b>물병</b>: 2 L·0.5 L 병을 미리 주방저울로 달아 무게를 적어 둔다 (가장 무거운 T2 는 먼저 걸기 7.4 kg + 병 추가분).</li>
  </ol>

  <h2>측정 방법</h2>
  <ol>
    <li><b>장소·안전</b>: 욕실이나 베란다 (물이 쏟아져도 되는 곳). <b>보안경</b> (PLA 는 깨질 때 튐). 가방·통은 바닥에서 3 cm 이내, 밑에 수건. <b>발을 통 밑에 두지 않는다.</b></li>
    <li><b>먼저 걸기</b>: 튼튼한 가방에 물병을 표의 <b>"먼저 걸기"</b>(예측 보수값의 50 %)만큼 <b>하나씩 살며시</b> 넣는다. 여기서 깨지면 그 무게로 기록하고 "먼저 걸기 중"이라고 적는다.</li>
    <li><b>물 채우기</b>: 같은 고리에 건 통에 표의 <b>"물 속도"</b>로 물을 붓는다 — 예측 가운데에 약 <b>2분</b> 뒤 닿는 속도. 타이머로 물 시작부터 깨질 때까지 <b>시간(초)</b>을 잰다. 목표 1–3분 (오래 걸면 더 낮은 하중에서 깨짐).</li>
    <li><b>통은 약 10 kg 까지만</b>: "통 최대"가 빨간 시편({"·".join(r["id"] for r in ROWS if r["bucket_max_kg"] > 10)})은 통 물이 약 10 kg 이 되면 미리 단 2 L 병을 <b>15초에 하나씩</b>(분당 약 8 kg) 가방에 살며시 더한다.</li>
    <li><b>파괴 정의</b>: 하중이 갑자기 떨어지는 순간. 또는 시편이 접혀 <b>통·가방이 바닥에 닿거나</b>, 시편이 <b>받침에서 빠지거나</b>, 시편이 판에 닿으면 — <b>그 순간의 하중</b>을 파괴 하중으로 하고 어느 경우인지 적는다.</li>
    <li><b>깨지면</b> 물을 바로 멈추고 가방·병·통·물·걸이·누름봉을 <b>통째로</b> 단다.</li>
    <li><b>촬영</b>: 옆에서 휴대폰 슬로모션 — 어디가 먼저 깨지는지 보려고.</li>
    <li><b>기록</b>: 시험 전 시편 무게(0.01 g)·실제 폭·두께, 먼저 걸기 kg, 파괴 kg, 물 시작–파괴 시간(초), 처음 깨진 곳(윗판 눌림·꺾임 / 아랫면 균열 / 옆벽 층 벌어짐 / 끝단 미끄러짐 / 접힘·빠짐), 파단면 사진, 실내 온도, 미리보기 확인 ①–④.</li>
  </ol>

  <h2>합격 기준 (시험 전에 고정, {REV["label"] if REV else meta["made"]})</h2>
  <ol>
    <li><b>핵심 주장</b>: T2 / S0 (실측 평균) ≥ <b>2.0</b> 합격 · <b>1.5–2.0 보류</b> · 1.5 미만 불합격 → "두껍게 + 속 비우기" 표를 내린다. <b>주장 합격과 공식 합격은 별개</b>입니다 (주장이 맞아도 공식 숫자는 틀릴 수 있음).</li>
    <li><b>공식 숫자</b> — 기준점은 <b>점 예측</b>, 판정은 실측 평균 / 점 예측이 <b>0.75–1.25</b>(가운데에서 ±25 %)면 합격, <b>0.60–1.40</b> 밖이면 그 시편의 1등 모드 식 불합격.
      <br>(a) 얼린 모델에 휨강도만 S0·S1 로 보정 → <b>전 시편</b>(S0·S1·H1–H5·T1·T2) 채점. 점 예측 = √(보정 보수 × 보정 낙관).
      <br>(b) 재맞춤(<code>bend_refit.py</code>) 뒤 <b>검증 4종</b>(H2·H4·T1·T2)만 채점.</li>
    <li><b>두께²</b>: S1 / S0 = <b>2.25 ± 15 %</b> (1.91–2.59).</li>
    <li><b>순위</b>: H2 &gt; H1, H5 &gt; H1, T2 &gt; S1 이어야 한다.</li>
    <li><b>파괴 모드</b>: H3·T1 은 1등·2등 모드가 구분 불가라 <b>윗판 꺾임 또는 아랫면 균열 둘 다 인정</b>(모드 채점 제외). 나머지는 아랫면 균열. H3 / H1 &lt; 0.75 면 주름 식이 낙관적 → 인필 하한을 15 % 로 올린다.</li>
    <li><b>평판 대조</b> (반증 확인): 평판은 3점과 4점 휨 사이라 같은 시편도 <b>1.0–1.25 배</b> 세게 나옵니다. S1p / S1 이 그 기하 효과(꽉 찬 시편은 꺼짐 없음). H1p / H1 이 S1p / S1 보다 <b>15 % 넘게</b> 크면 H1 은 꺼짐이 모델보다 먼저 → 꺼짐 식 불합격.</li>
    <li><b>무게</b>: 무게 식이 실측 시편 무게와 <b>±8 %</b> 안.</li>
  </ol>
  <p class="tiny">반복 3개에 흩어짐 5–10 % 를 가정하면 약 20 % 넘는 차이만 가릴 수 있습니다. H4 처럼 "거의 같음"을 예측한 비율은 ±15 % 안이면 합격으로 봅니다.
  모두 통과하면 2차로 새 조합 3–4종(예: 8 mm 벽 3·상하 4·인필 20, 폭 20 mm 한 종, gyroid 한 종)을 다시 예측부터 적고 시험합니다. 그것도 ±25 % 안이면 "실측 검증됨 (폭 10–20, 두께 4–10, 인필 10–30 %)"이라고 씁니다.</p>

  <h2>비용·시간 (추정)</h2>
  <ul>
    <li>필라멘트 약 <b>{grams:.0f} g</b> (5천 원 안팎) · 손저울 없으면 약 1만 원 · 강철 봉 2개·나무판·100 kg급 끈.</li>
    <li>출력 2판 <b>6–8시간</b> · 시험 약 <b>3.5시간</b>.</li>
  </ul>

  <p class="note">결과(시편별 kg 3개와 깨진 곳)를 채팅으로 주면 이 표의 실측 칸을 채우고, <code>bend_refit.py</code> 로 (a)·(b) 채점을 돌립니다.</p>
  <footer>사전 등록: docs/data/bend_test_prereg.json (원본 rows + revisions) · 재맞춤 방법: site/fit/bend_refit.py · 생성: site/testpage.py</footer>
</main>
</body>
</html>
'''
    (HERE / "public" / "test.html").write_text(head + body, encoding="utf-8", newline="\n")
