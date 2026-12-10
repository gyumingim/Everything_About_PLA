"""힘 방향별 탭 (2026-12-10): 무엇이 버티나(랭킹) · 최적 설정 · 챔퍼/필렛.

계산 근거
- 길이로 당기기: build.py 의 표 1 (실측 5칸 보정 + 효율선) 에서 '튼튼(꽉 찬 것의 85 %)' 급 가장 가벼운 설정.
- 휨 2종: 같은 혼합 법칙을 단면 2차모멘트(I)로 가중 (추정, 보 공식).
    벽 띠(전 높이 사각형) × r + 상하층(= 안쪽 I − 코어 I) + 코어 I × ρ^m, 꽉 찬 단면(I 전체, r = 1) 로 나눔, 1 에서 자름.
    벽 수·상하 층 수를 따로 바꿔 효율선을 만들고 85 % 에 닿는 가장 가벼운 설정을 고른다. 휨은 인필 10 % 는 뺀다(코어 전단·층 분리 위험).
    kg = 50 mm 받침 3점 휨. 꽉 찬 휨강도는 범위로: 아래 = 6절 Reverte 2020 실측 (눕혀 55.6, 모로 세움 42.5 MPa), 위 = 70 MPa 가정.
    % 범위 = 공식 계수 r 의 범위(MP['r_range'], m 은 r 프로파일 값)에서 다시 계산.
- 나머지 탭: 역학 원리·경험칙 (추정).
"""
from html import escape

import data

NL = chr(10)
SPAN, SIG_F = 50.0, 70.0          # 3점 휨 받침 간격(mm), 꽉 찬 PLA 휨강도 위쪽 값(MPa) — 가정
_FS = {r["dir"]: r["fs"] for r in data.DIRECTION["rows"]}
SIG_LO = {"flat": _FS["Flat"], "edge": _FS["On-edge"]}   # 6절 실측 굽힘강도 (인필 100 %)


def parts(b, t, n, k, w, h):
    wb = min(2 * n * w, b)
    ib = max(b - 2 * n * w, 0.0)
    sk = min(2 * k * h, t)
    tc = max(t - 2 * k * h, 0.0)
    return wb, ib, sk, tc


def share_tension(b, t, n, k, rho, r, m, w, h):
    wb, ib, sk, tc = parts(b, t, n, k, w, h)
    return wb * t * r, ib * sk, ib * tc * rho ** m


def share_flat(b, t, n, k, rho, r, m, w, h):
    """위에서 누르기: 굽힘축이 폭 방향 → 위·아래 면이 바깥."""
    wb, ib, sk, tc = parts(b, t, n, k, w, h)
    Iw = wb * t ** 3 / 12
    Ic = ib * tc ** 3 / 12
    Is = ib * t ** 3 / 12 - Ic
    return Iw * r, Is, Ic * rho ** m


def share_edge(b, t, n, k, rho, r, m, w, h):
    """옆에서 누르기: 굽힘축이 두께 방향 → 양옆 벽이 바깥."""
    wb, ib, sk, tc = parts(b, t, n, k, w, h)
    Iw = t * (b ** 3 - ib ** 3) / 12
    Is = sk * ib ** 3 / 12
    Ic = tc * ib ** 3 / 12
    return Iw * r, Is, Ic * rho ** m


def I_total(b, t, kind):
    return b * t ** 3 / 12 if kind == "flat" else t * b ** 3 / 12


def bend_frac(kind, b, t, n, k, rho, r, m, w, h):
    f = share_flat if kind == "flat" else share_edge
    return min(1.0, sum(f(b, t, n, k, rho, r, m, w, h)) / I_total(b, t, kind))


def bend_kg(kind, b, t, frac, sig=SIG_F):
    c = t / 2 if kind == "flat" else b / 2
    return frac * 4 * sig * I_total(b, t, kind) / (c * SPAN) / 9.81


def kg_rng(kind, b, t, frac):
    return f"약 {bend_kg(kind, b, t, frac, SIG_LO[kind]):.0f}–{bend_kg(kind, b, t, frac):.0f} kg (추정)"


def frac_rng(MP, kind, b, t, n, k, rho, w, h):
    """r 범위 양 끝(m 은 r 프로파일 값)에서 다시 계산한 % 범위."""
    vs = []
    for r in MP["r_range"]:
        m = min(MP["profile"], key=lambda p: abs(p[0] - r))[2]
        vs.append(bend_frac(kind, b, t, n, k, rho, r, m, w, h))
    return min(vs), max(vs)


def pct_rng(MP, kind, b, t, n, k, rho, w, h, f):
    lo, hi = frac_rng(MP, kind, b, t, n, k, rho, w, h)
    return f"{f * 100:.0f} % ({lo * 100:.0f}–{hi * 100:.0f} %)"


def bend_pick(kind, b, t, r, m, w, h, wfrac, target=0.85):
    kmax = int(round(t / (2 * h)))
    P = []
    for n in range(2, 11):              # 실용 하한: 벽 2겹, 상하 3층(윗면이 막히려면)
        for k in range(3, kmax + 1):
            for i in (15, 20, 30, 40, 50, 60, 70, 80, 90, 100):
                P.append((wfrac(n, k, i, b, t), -bend_frac(kind, b, t, n, k, i / 100, r, m, w, h), n, k, i))
    ok = sorted(p for p in P if -p[1] >= target - 1e-9)
    wgt, nf, n, k, i = ok[0]
    return dict(n=n, k=k, i=i, f=-nf, w=wgt * 100)


def pct(x):
    s = sum(x)
    return [v / s * 100 for v in x]


def build(MP, wfrac, recommend, kg, b=10.0, t=4.0, w=0.4, h=0.2):
    r, m = MP["r"], MP["m"]
    base = dict(n=2, k=4, rho=0.15)
    sh_t = pct(share_tension(b, t, base["n"], base["k"], base["rho"], r, m, w, h))
    sh_f = pct(share_flat(b, t, base["n"], base["k"], base["rho"], r, m, w, h))
    sh_e = pct(share_edge(b, t, base["n"], base["k"], base["rho"], r, m, w, h))

    picks, bp, P, front, vmax = recommend(b, t)
    tp = next(p for name, frac, p in picks if frac == 0.85)
    fp = bend_pick("flat", b, t, r, m, w, h, wfrac)
    ep = bend_pick("edge", b, t, r, m, w, h, wfrac)
    fb = bend_frac("flat", b, t, 2, 4, 0.15, r, m, w, h)
    eb = bend_frac("edge", b, t, 2, 4, 0.15, r, m, w, h)
    bw = wfrac(2, 4, 15, b, t) * 100

    def rank(items):
        return [(lab, f"{v:.0f} %") for lab, v in sorted(items, key=lambda q: -q[1])]

    TM = "추정 (공식 분해, 실측 5칸 맞춤)"
    TB = "추정 (보 공식 — 코어 전단·층 미끄럼·좌굴 무시, 실제는 더 낮을 수 있음)"
    TR = "추정 (경험칙)"
    TEMP_OK = "노즐 210–215 °C · 팬 100 % (출력 설정 페이지 그대로)"
    tabs = [
        dict(key="당기기", title="길이로 당기기", sub="고리·끈·걸이처럼 길게 잡아당김",
             rank=rank([("상하층", sh_t[1]), ("벽", sh_t[0]), ("인필", sh_t[2])]), tag=TM,
             set=[("벽", f"<b>{tp['n']}겹</b>"), ("상하층 (위 / 아래)", f"<b>{tp['n']} / {tp['n']}층</b>"),
                  ("인필", f"<b>{tp['i']} %</b> · 패턴은 영향 작음 (gyroid 무난, 6절)"),
                  ("출력 방향", "<b>눕혀서</b> — 당기는 방향이 바닥판과 평행"), ("온도·냉각", TEMP_OK),
                  ("결과", f"{tp['v']:.1f} MPa (꽉 찬 것의 {tp['v'] / vmax * 100:.0f} %) · 약 {kg(tp['v'], b, t):,.0f} kg · 무게 {tp['w']:.0f} %"
                           f"<br><small>기본(벽 2·상하 2·인필 15 %) {bp['v']:.1f} MPa · {kg(bp['v'], b, t):,.0f} kg · 무게 {bp['w']:.0f} %</small>")],
             settag="표 1 효율선 '튼튼' (추정, 실측 5칸 보정)",
             ch="길이 방향으로 굵기가 바뀌는 곳(어깨)에 <b>필렛 r ≥ 2 mm</b>. 날카로운 단차가 끊어지는 자리입니다 (추정)."),
        dict(key="휨", title="위에서 누르기 (휨)", sub="눕혀 출력한 판·막대를 위에서 누름 — 선반, 레버",
             rank=rank([("상하층", sh_f[1]), ("벽", sh_f[0]), ("인필", sh_f[2])]), tag=TB,
             set=[("벽", f"<b>{fp['n']}겹</b>"), ("상하층 (위 / 아래)", f"<b>{fp['k']} / {fp['k']}층</b> — 아래(늘어나는 쪽)는 1–2층 더 주면 안전"),
                  ("인필", f"<b>{fp['i']} %</b> · 10 % 이하는 피함 (위·아래 판이 미끄러져 벌어짐, 추정)"),
                  ("출력 방향", "<b>눕혀서</b> — 누르는 면이 위"), ("온도·냉각", TEMP_OK),
                  ("결과", f"꽉 찬 것의 {pct_rng(MP, 'flat', b, t, fp['n'], fp['k'], fp['i'] / 100, w, h, fp['f'])} · {kg_rng('flat', b, t, fp['f'])} · 무게 {fp['w']:.0f} %"
                           f"<br><small>기본(벽 2·상하 4·인필 15 %) {pct_rng(MP, 'flat', b, t, 2, 4, 0.15, w, h, fb)} · {kg_rng('flat', b, t, fb)} · 무게 {bw:.0f} %"
                           + (" — <b>기본으로도 85 % 를 넘음</b>. 위 추천은 무게를 조금 줄인 것" if fb >= 0.85 else "") + "</small>")],
             settag=f"벽·상하층을 따로 바꿔 <b>꽉 찬 것의 85 %에 닿는 가장 가벼운 설정</b> (추정). 하한 벽 2 · 상하 3층. 괄호 = 공식 계수 r 범위({MP['r_range'][0]:.2f}–{MP['r_range'][1]:.2f})에서 나오는 범위",
             ch="<b>아랫면 쪽 안쪽 모서리</b>(기둥과 만나는 곳)에 필렛 — 반경 ≥ 두께의 1/4. 바닥면이라 필렛이 처지면 <b>45° 챔퍼</b>로 (추정)."),
        dict(key="모로휨", title="옆에서 누르기 (모로 휨)", sub="눕혀 출력한 막대를 옆에서 누름 — 브래킷 팔, 갈고리",
             rank=rank([("벽", sh_e[0]), ("상하층", sh_e[1]), ("인필", sh_e[2])]), tag=TB,
             set=[("벽", f"<b>{ep['n']}겹</b>"), ("상하층 (위 / 아래)", f"<b>{ep['k']} / {ep['k']}층</b>"),
                  ("인필", f"<b>{ep['i']} %</b>"), ("출력 방향", "눕혀서 — 미는 방향이 바닥판과 평행"), ("온도·냉각", TEMP_OK),
                  ("결과", f"꽉 찬 것의 {pct_rng(MP, 'edge', b, t, ep['n'], ep['k'], ep['i'] / 100, w, h, ep['f'])} · {kg_rng('edge', b, t, ep['f'])} · 무게 {ep['w']:.0f} %"
                           f"<br><small>기본(벽 2·상하 4·인필 15 %) {pct_rng(MP, 'edge', b, t, 2, 4, 0.15, w, h, eb)} · {kg_rng('edge', b, t, eb)} · 무게 {bw:.0f} %</small>")],
             settag=f"벽·상하층을 따로 바꿔 <b>꽉 찬 것의 85 %에 닿는 가장 가벼운 설정</b> (추정). 하한 벽 2 · 상하 3층. 괄호 = 공식 계수 r 범위({MP['r_range'][0]:.2f}–{MP['r_range'][1]:.2f})에서 나오는 범위",
             ch="<b>세로 모서리 필렛 r ≥ 1 mm</b> (XY 평면이라 깔끔하게 나옴). 안쪽 꺾임은 반경 ≥ 폭의 1/4 (추정)."),
        dict(key="비틀기", title="비틀기", sub="손잡이·축·렌치처럼 돌림",
             rank=[("벽 ≈ 상하층 (바깥 껍질)", "—"), ("인필", "작음")], tag=TR,
             set=[("벽", "<b>4–5겹</b>"), ("상하층 (위 / 아래)", "<b>5 / 5층</b>"), ("인필", "<b>20 %</b> gyroid"),
                  ("출력 방향", "축을 <b>눕히는 쪽이 대체로 안전</b> (추정)"), ("온도·냉각", TEMP_OK)],
             settag="추정 (경험칙)",
             ch="축 단면이 바뀌는 곳 필렛 r ≥ 1 mm. 키 홈·D컷의 안쪽 모서리도 둥글게 (추정)."),
        dict(key="짓누르기", title="위에서 짓누르기", sub="넓은 면을 꾹 눌러 면이 꺼짐 — 밟는 판, 받침대",
             rank=[("인필", "1등 (넓은 판)"), ("상하층 (윗면)", "2등"), ("벽", "3등 (좁은 부품은 1등)")], tag=TR,
             set=[("벽", "<b>3겹</b>"), ("상하층 (위 / 아래)", "<b>6 / 4층</b> — 누르는 면이 두꺼워야"),
                  ("인필", "<b>30–50 %</b> gyroid 또는 cubic — 넓은 판에서는 인필이 1등, 좁은 부품은 벽이 기둥처럼 버팀 (추정)"),
                  ("출력 방향", "누르는 면을 <b>위로</b> 또는 바닥으로 (층에 수직으로 누름 → 층 분리 없음)"), ("온도·냉각", TEMP_OK)],
             settag="추정 (경험칙)",
             ch="누르는 면 가장자리 챔퍼 0.5–1 mm (모서리 부서짐 방지). 바닥 모서리는 45° 챔퍼 0.4–0.6 mm (추정)."),
        dict(key="나사", title="나사·인서트", sub="나사 박기, 열압입 인서트, 핀",
             rank=[("벽 (구멍 둘레)", "1등"), ("인필", "2등"), ("상하층", "3등")], tag=TR,
             set=[("벽", "<b>4–6겹</b> — 구멍 둘레 살 두께 ≥ 2 mm"), ("상하층 (위 / 아래)", "<b>5 / 5층</b>"),
                  ("인필", "<b>25–40 %</b>"), ("출력 방향", "뽑는 힘이 크면 구멍 축을 <b>바닥판과 평행</b>하게 (세로 구멍은 층째로 뽑힘). 단, 가로 구멍은 나사가 벌리는 힘에 <b>층이 쪼개질 수 있음</b> (추정)"),
                  ("온도·냉각", TEMP_OK + " · 열압입 인서트는 반복 체결에 유리, 뽑힘 강도 우위는 불확실")],
             settag="추정 (경험칙)",
             ch="<b>구멍 입구 0.5 mm 챔퍼</b> — 나사·인서트가 똑바로 들어가고 입구 갈라짐을 막음. 첫 층 구멍은 엘리펀트 풋으로 좁아지니 바닥 쪽 입구 챔퍼 권장 (추정)."),
        dict(key="층방향", title="층 방향으로 당기기 (세워 출력)", sub="층을 떼어 내는 방향 — 가장 약함 (눕힌 것의 약 24 %, 실측 — 한 논문, 인필 100 %)",
             rank=[("출력 방향 바꾸기", "1등"), ("온도·냉각", "2–3등 (순위 불확실)"), ("꽉 찬 면적 (벽·인필)", "2–3등 (순위 불확실)")], tag=TR,
             set=[("출력 방향", "<b>먼저 눕혀 출력할 수 있는지</b> — 어떤 설정보다 효과 큼"),
                  ("온도·냉각", "<b>노즐 220–230 °C · 팬 30–50 %</b> 쪽이 층 접착 ↑. 출력 설정 페이지(210–215 °C · 팬 100 %)와 <b>상충</b> — 이 부품만 따로"),
                  ("벽", "<b>4겹 이상</b> (층 접착 면적)"), ("상하층 (위 / 아래)", "4 / 4층"),
                  ("인필", "<b>40 % 이상</b> — 층과 층이 닿는 면적이 곧 강도")],
             settag="추정 (경험칙). 24 % 는 6절 실측 (한 논문, 인필 100 %)",
             ch="층 경계에 <b>노치(홈·날카로운 단차)를 만들지 말 것</b> — 세로로 굵기가 바뀌면 45° 경사 또는 필렛 r ≥ 2 mm (추정)."),
        dict(key="충격", title="충격", sub="떨어뜨림·망치 — PLA 는 잘 깨지는 재료",
             rank=[("벽", "1등 (불확실)"), ("인필", "2등 (불확실)"), ("상하층", "3등")], tag=TR,
             set=[("벽", "<b>4–5겹</b>"), ("상하층 (위 / 아래)", "4 / 4층"), ("인필", "<b>20–40 %</b> gyroid (방향 고르게 버팀)"),
                  ("출력 방향", "충격이 층을 떼어 내지 않는 방향"),
                  ("온도·냉각", "노즐 높게(220 °C 쪽)가 덜 깨짐 — 210–215 °C 설정과 상충 가능")],
             settag="추정 — 실측 자료 부족",
             ch="금은 <b>안쪽(오목) 꺾인 모서리</b>에서 시작 — 충격 받는 쪽 안쪽 모서리를 크게 둥글게. 바깥 모서리 필렛 r ≥ 1 mm 는 부딪힐 때 찍힘·깨짐 방지용 (추정)."),
    ]

    # ── HTML ──
    def rank_tbl(tb):
        rows = ['<tr><th></th><th>무엇이 버티나</th><th class="num">몫</th></tr>']
        for j, (lab, v) in enumerate(tb["rank"], 1):
            rows.append(f'<tr><td class="rn">{j}</td><td><b>{lab}</b></td><td class="num">{v}</td></tr>')
        return f'<table class="rec">{NL.join(rows)}</table><p class="tiny">근거: <b>{tb["tag"]}</b></p>'

    def set_tbl(tb):
        rows = [f'<tr><th style="width:150px">항목</th><th>추천</th></tr>']
        rows += [f"<tr><td>{a}</td><td>{v}</td></tr>" for a, v in tb["set"]]
        return f'<table class="rec">{NL.join(rows)}</table><p class="tiny">근거: {tb["settag"]}</p>'

    tabs_html, panels = [], []
    for j, tb in enumerate(tabs):
        chk = " checked" if j == 0 else ""
        tabs_html.append(f'<input type="radio" name="fc" id="fc{j}"{chk}><label for="fc{j}">{tb["title"]}</label>')
        panels.append(f'<div class="szp" id="fcp{j}"><p class="tiny" style="font-size:13px;margin:2px 0 8px">{tb["sub"]}</p>'
                      f'<div class="fgrid"><div><h3 class="ph">무엇이 버티나</h3><div class="wrap">{rank_tbl(tb)}</div></div>'
                      f'<div><h3 class="ph">최적 PLA 설정</h3><div class="wrap">{set_tbl(tb)}</div></div></div>'
                      f'<p class="chp">📐 <b>이 힘에서 챔퍼·필렛:</b> {tb["ch"]}</p></div>')
    style = "".join(f"#fc{j}:checked~#fcp{j}{{display:block}}" for j in range(len(tabs)))
    T_FORCE_TABS = f'<div class="sztabs ftabs">{"".join(tabs_html)}{"".join(panels)}</div><style>{style}</style>'

    T_CHAMFER = NL.join([
        '<tr><th>위치</th><th>권장</th><th>이유</th></tr>',
        '<tr><td>바닥 모서리 (첫 층)</td><td><b>45° 챔퍼 0.4–0.6 mm</b></td><td>첫 층이 눌려 퍼지는 엘리펀트 풋을 상쇄</td></tr>',
        '<tr><td>바닥·오버행 쪽 둥근 모서리</td><td><b>필렛 대신 45° 챔퍼</b></td><td>필렛 아래쪽은 수평에 가까워져 처짐. 45° 는 서포트 없이 출력</td></tr>',
        '<tr><td>윗면 모서리</td><td>필렛 OK (r 0.5–2 mm)</td><td>위로 갈수록 좁아지는 계단이라 출력은 문제 없음. 다만 완만한 곳에 계단 자국 보임</td></tr>',
        '<tr><td>세로 모서리 (XY 평면)</td><td><b>필렛 r ≥ 1 mm</b></td><td>노즐이 매끈하게 돌아 깔끔. 부딪혀 찍히는 것 방지 (금은 바깥이 아니라 안쪽 모서리에서 시작)</td></tr>',
        '<tr><td>안쪽 꺾인 모서리 (힘 받는 곳)</td><td><b>반경 ≥ 그 부분 두께의 1/4</b>, 최소 1 mm</td><td>응력 집중 — r/두께 0.1 이면 약 2배, 0.25 면 약 1.5배 (형상·하중에 따라 1.3–2.5, 추정)</td></tr>',
        '<tr><td>나사·핀 구멍 입구</td><td><b>0.5 mm 챔퍼</b></td><td>바닥 구멍은 첫 층에서 좁아짐 · 입구 갈라짐 방지</td></tr>',
    ])
    return T_FORCE_TABS, T_CHAMFER, dict(t=tp, f=fp, e=ep, sh_t=sh_t, sh_f=sh_f, sh_e=sh_e, fb=fb, eb=eb, bp=bp, vmax=vmax)
