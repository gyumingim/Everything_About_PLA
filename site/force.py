"""힘 방향별 탭 (2026-12-10): 무엇이 버티나(랭킹) · 최적 설정 · 챔퍼/필렛.

계산 근거
- 길이로 당기기: build.py 의 표 1 (실측 5칸 보정 + 효율선) 에서 '튼튼(꽉 찬 것의 85 %)' 급 가장 가벼운 설정.
- 휨 2종: 같은 혼합 법칙을 단면 2차모멘트(I)로 가중 (추정, 보 공식).
    벽 띠(전 높이 사각형) × r + 상하층(= 안쪽 I − 코어 I) + 코어 I × ρ^m, 꽉 찬 단면(I 전체, r = 1) 로 나눔, 1 에서 자름.
    벽 수·상하 층 수를 따로 바꿔 효율선을 만들고 85 % 에 닿는 가장 가벼운 설정을 고른다. 휨은 인필 10 % 는 뺀다(코어 전단·층 분리 위험).
    kg = 100 mm 받침 3점 휨 (양끝 받치고 가운데 누름). 꽉 찬 휨강도는 범위로: 아래 = 6절 Reverte 2020 실측 (눕혀 55.6, 모로 세움 42.5 MPa), 위 = 70 MPa 가정.
    % 범위 = 공식 계수 r 의 범위(MP['r_range'], m 은 r 프로파일 값)에서 다시 계산.
- 나머지 탭: 역학 원리·경험칙 (추정).
"""
from html import escape

import data

RHO = data.RHO_PLA                 # g/cm³

NL = chr(10)
SPAN, SIG_F = 100.0, 70.0         # 3점 휨 받침 간격(mm), 꽉 찬 PLA 휨강도 위쪽 값(MPa) — 가정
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


# ── 3점 휨: 양끝 100 mm 받침, 가운데 누름. 두께도 고르는 변수 (2026-12-10) ──
BT_LOADS = (2, 5, 10, 20, 50, 100)                     # 목표 kg (행)
BT_T = [x / 2 for x in range(4, 41)]                  # 두께 2–20 mm, 0.5 단위
BT_I = (15, 20, 30, 40, 50, 60, 70, 80, 90, 100)      # 인필 10 % 는 휨에서 제외 (코어 전단). 15 % 도 코어 전단·층 분리 위험은 남음 — 두꺼운 보(L/t < 10)·고하중에서 특히 (추정)
BASE = (2, 4, 15)                                      # Bambu 기본 (벽, 상하, 인필)
PIK = ("#e0782a", "#0f8a4a")


_RE = {}


def r_ends(MP):
    """r 범위 양 끝과 그때의 m (r 프로파일)."""
    key = id(MP)
    if key not in _RE:
        _RE[key] = [(r, min(MP["profile"], key=lambda p: abs(p[0] - r))[2]) for r in MP["r_range"]]
    return _RE[key]


def bend_eval(MP, b, t, n, k, i, w, h, wfrac):
    """(보수 kg, kg 범위 아래, 위, 무게 g). 보수 = r 범위 아래 끝 × 실측 휨강도 55.6 MPa → 고를 때 씀."""
    if i >= 100 or (n, k) == (0, 0):
        f_lo = f_hi = 1.0
    else:
        fs = [bend_frac("flat", b, t, n, k, i / 100, r, m, w, h) for r, m in r_ends(MP)]
        f_lo, f_hi = min(fs), max(fs)
    lo = bend_kg("flat", b, t, f_lo, SIG_LO["flat"])
    hi = bend_kg("flat", b, t, f_hi, SIG_F)
    g = (1.0 if i >= 100 else wfrac(n, k, i, b, t)) * b * t * SPAN / 1000 * RHO
    return lo, lo, hi, g


def bend_space(MP, b, w, h, wfrac):
    """폭 b 에서 (두께, 벽, 상하, 인필) 전부. 벽은 폭 안에 들어가는 만큼만."""
    nmax = max(2, min(10, int(b / (2 * w) + 1e-9)))
    P = []
    for t in BT_T:
        kmax = max(3, int(round(t / (2 * h))))
        for n in range(2, nmax + 1):
            for k in range(3, kmax + 1):
                for i in BT_I:
                    c, lo, hi, g = bend_eval(MP, b, t, n, k, i, w, h, wfrac)
                    P.append(dict(t=t, n=n, k=k, i=i, c=c, lo=lo, hi=hi, g=g))
        P.append(dict(t=t, n=0, k=0, i=100, **dict(zip(("c", "lo", "hi", "g"), bend_eval(MP, b, t, 0, 0, 100, w, h, wfrac)))))
    return P


def bend_front(P):
    """효율선: 무게가 늘 때 보수 kg 이 더 커지는 점만."""
    F, best = [], -1
    for p in sorted(P, key=lambda q: (q["g"], -q["c"])):
        if p["c"] > best + 1e-9:
            F.append(p)
            best = p["c"]
    return F


def lightest(P, kgt, cond=lambda p: True):
    ok = [p for p in P if p["c"] >= kgt and cond(p)]
    return min(ok, key=lambda p: (p["g"], p["t"])) if ok else None


def bend_block(MP, b, w, h, wfrac):
    """1절 굵기 탭 안: 목표 하중별 가장 가벼운 조합 표 + 무게–kg 그래프."""
    P = bend_space(MP, b, w, h, wfrac)
    F = bend_front(P)
    solid = lambda p: p["i"] >= 100 and p["n"] == 0
    base = lambda p: (p["n"], p["k"], p["i"]) == BASE
    rows = ['<tr><th class="num">목표</th><th>가장 가벼운 조합</th><th class="num">PLA 무게</th><th class="num">버팀 (추정 범위)</th>'
            '<th>꽉 채움으로 하면</th><th>Bambu 기본으로 하면</th></tr>']
    picks, info, msg_ok, same_t, lighter, n_no = [], {}, [], [], [], 0
    for j, L in enumerate(BT_LOADS, 1):
        p = lightest(P, L)
        if p is None:
            rows.append(f'<tr><td class="num"><b>{L} kg</b></td><td colspan="5" class="tiny">불가 — 폭 {b} mm 로는 두께 20 mm 까지 해도 못 버팀 (추정)</td></tr>')
            info[L] = None
            n_no += 1
            continue
        ps, pb = lightest(P, L, solid), lightest(P, L, base)
        picks.append((j, L, p))

        def cmp(q):
            if q is None:
                return '<td class="tiny">20 mm 로도 불가</td>'
            d = (q["g"] / p["g"] - 1) * 100
            return f'<td>두께 <b>{q["t"]:g}</b> mm · <b>{q["g"]:.1f} g</b><small>{"같음" if abs(d) < 0.5 else f"{d:+.0f} % 무거움"}</small></td>'
        cfg = "꽉 채움" if solid(p) else f'벽 <b>{p["n"]}</b> · 상하 <b>{p["k"]}</b>층 · 인필 <b>{p["i"]} %</b>'
        warn = L >= 20 or SPAN / p["t"] < 10
        wmark = ' <span title="20 kg 이상 또는 두께 &gt; 받침 간격의 1/10 — 전단·누름점 꺼짐이 먼저 올 수 있음 (추정)">⚠</span>' if warn else ""
        rows.append(f'<tr><td class="num"><b>{L} kg</b>{wmark}</td>'
                    f'<td><span class="rn2">{j}</span> 두께 <b>{p["t"]:g} mm</b> · {cfg}</td>'
                    f'<td class="num"><b>{p["g"]:.1f} g</b></td><td class="num">{p["lo"]:.1f}–{p["hi"]:.1f} kg</td>{cmp(ps)}{cmp(pb)}</tr>')
        info[L] = (p, ps, pb)
        if ps:
            ok = p["t"] > ps["t"] and p["g"] < ps["g"] and p["i"] <= 30
            msg_ok.append(ok)
            lighter.append(p["g"] < ps["g"])
            if not ok:
                same_t.append(p["t"] == ps["t"] and p["g"] < ps["g"])
    table = '<table class="rec">' + NL.join(rows) + '</table>'

    # ── 그래프: x = 무게 g, y = 버티는 kg (둘 다 로그) ──
    import math
    W, H, ml, mr, mt, mb = 660, 330, 52, 18, 14, 40
    pw, ph = W - ml - mr, H - mt - mb
    gs = [q["g"] for q in P]
    gx0, gx1 = min(gs), max(gs)
    ky0, ky1 = 0.5, max(150.0, max(q["c"] for q in P))
    X = lambda g: ml + (math.log10(g) - math.log10(gx0)) / (math.log10(gx1) - math.log10(gx0)) * pw
    Y = lambda v: mt + ph - (math.log10(max(v, ky0)) - math.log10(ky0)) / (math.log10(ky1) - math.log10(ky0)) * ph
    o = [f'<svg class="sc" viewBox="0 0 {W} {H}" role="img" aria-label="휨 하중-무게 그래프 폭 {b} mm">']
    for v in (0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000):
        if ky0 <= v <= ky1:
            o.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/><text x="{ml - 6}" y="{Y(v) + 4:.1f}" class="tk" text-anchor="end">{v:g}</text>')
    for g in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000):
        if gx0 <= g <= gx1:
            o.append(f'<line y1="{mt}" y2="{mt + ph}" x1="{X(g):.1f}" x2="{X(g):.1f}" class="gl"/><text x="{X(g):.1f}" y="{H - mb + 16}" class="tk" text-anchor="middle">{g:g} g</text>')
    o.append(f'<text x="{ml + pw / 2}" y="{H - 4}" class="al" text-anchor="middle">PLA 무게 (받침 사이 100 mm 길이) →</text>')
    o.append(f'<text x="12" y="{mt + ph / 2}" class="al" text-anchor="middle" transform="rotate(-90 12 {mt + ph / 2})">가운데 누름 버팀 kg (보수값, 추정) →</text>')
    n4 = min(4, max(q["n"] for q in P))
    # (이름, 조건, 색, 점선, 굵기) — 효율선(주황 굵은 선) 위에 그려서 겹쳐도 보이게
    fams = [("꽉 채움", solid, "var(--ink)", "", 1.6), ("Bambu 기본 (벽 2·상하 4·인필 15 %)", base, "#2f6fd6", "7 4", 2.2),
            ("벽 2·상하 3·인필 15 %", lambda p: (p["n"], p["k"], p["i"]) == (2, 3, 15), "#7fbf98", "2 2", 1.6),
            (f"벽 {n4}·상하 6·인필 15 %", lambda p: (p["n"], p["k"], p["i"]) == (n4, 6, 15), "#8a3fb8", "1.5 3", 2.4)]
    o.append('<polyline class="fr" points="' + " ".join(f'{X(q["g"]):.1f},{Y(q["c"]):.1f}' for q in F) + '"/>')
    lg = []
    for name, f, col, da, sw in fams:
        S = sorted((q for q in P if f(q)), key=lambda q: q["t"])
        if len(S) < 2:
            continue
        dattr = f' stroke-dasharray="{da}"' if da else ""
        o.append(f'<polyline fill="none" stroke="{col}" stroke-width="{sw}"{dattr} stroke-linecap="round" points="'
                 + " ".join(f'{X(q["g"]):.1f},{Y(q["c"]):.1f}' for q in S) + '"/>')
        lg.append(f'<span><svg width="24" height="8" style="vertical-align:0;margin-right:4px"><line x1="1" y1="4" x2="23" y2="4" stroke="{col}" '
                  f'stroke-width="{sw}"{dattr} stroke-linecap="round"/></svg>{name} — 두께 2→20 mm</span>')
    # 같은 조합을 고른 행은 번호를 묶어 한 배지로 ("1·2")
    grp = {}
    for j, L, p in picks:
        o.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(L):.1f}" y2="{Y(L):.1f}" stroke="#e0782a" stroke-width=".6" opacity=".35"/>')
        grp.setdefault(id(p), []).append((j, L, p))
    for G in grp.values():
        p = G[0][2]
        ids = "·".join(str(j) for j, _, _ in G)
        tgt = ", ".join(f"{L} kg" for _, L, _ in G)
        tip = f'<title>{tgt} 목표 → 두께 {p["t"]:g} mm · 벽 {p["n"]} · 상하 {p["k"]} · 인필 {p["i"]} % · {p["g"]:.1f} g</title>'
        bw = 15 if len(G) == 1 else 7 + 6.2 * len(ids)
        cx, cy = X(p["g"]) - 4 - bw / 2, Y(p["c"]) - 11
        if cx - bw / 2 < ml + 1:                       # 왼쪽 축을 넘으면 점 오른쪽 위로
            cx = X(p["g"]) + 4 + bw / 2
        o.append(f'<circle cx="{X(p["g"]):.1f}" cy="{Y(p["c"]):.1f}" r="4" class="fp">{tip}</circle>'
                 f'<rect x="{cx - bw / 2:.1f}" y="{cy - 7.5:.1f}" width="{bw:.1f}" height="15" rx="7.5" class="rb"/>'
                 f'<text x="{cx:.1f}" y="{cy + 3.8:.1f}" class="rt" text-anchor="middle">{ids}</text>')
    o.append("</svg>")
    legend = ('<div class="seclg"><span><i style="background:#e0782a"></i>효율선: 그 무게로 버틸 수 있는 최대 kg (두께·벽·상하·인필 전부 바꿔 봄)</span>'
              + "".join(lg) + '<span>번호 = 위 표의 행</span><span>두 축 모두 로그 눈금</span></div>')
    msg = ""
    if msg_ok:
        npos = len(msg_ok)
        rest = ""
        if not all(msg_ok) and same_t and all(same_t):
            rest = " 나머지는 꽉 채움과 같은 두께에 속만 비운 것이 가장 가볍습니다."
        allw = "가능한 목표 " if n_no else ""
        head = (f'{allw}{npos}개 모두에서 가장 가벼운 조합은 꽉 채움보다 두껍고, 인필은 낮고(≤ 30 %), 그래도 더 가볍습니다' if all(msg_ok)
                else f'목표 {sum(msg_ok)}/{npos}개에서 "두껍게 + 속은 비우기"(꽉 채움보다 두껍고 인필 ≤ 30 %)가 가장 가볍습니다 (추정).{rest}')
        always = " 표의 모든 조합이 같은 목표의 꽉 채움보다 가볍습니다 (추정)." if all(lighter) else ""
        msg = (f'<p class="key">👉 <b>같은 하중이면 "두껍게 + 속은 비우기"가 가볍습니다.</b> {head}{"" if head.endswith(".") else " (추정 — 보 공식)."}{always}<br>'
               '⚠ 단, 20 kg 이상이거나 두께가 받침 간격의 1/10을 넘는 행은 실제로 전단·누름점 꺼짐이 먼저 올 수 있어, '
               '<b>벽 3–4겹·인필 25–30 %</b>로 올리기를 권합니다 (추정, 미검증).</p>')
    note = (f'<p class="tiny">조합 고르기와 그래프 = <b>보수값</b> — <b>공식 계수 r 하한 {MP["r_range"][0]:.2f}</b> × 실측 휨강도 {SIG_LO["flat"]:g} MPa. 범위 위 끝 = r 상한 {MP["r_range"][1]:.2f} × {SIG_F:g} MPa 가정. '
            '탐색: 두께 2–20 mm (0.5 단위) · 벽 ≥ 2 · 상하 ≥ 3층 · 인필 15–100 % (10 % 제외). 무게 = 받침 사이 100 mm 길이, 밀도 1.24 g/cm³. '
            '모두 <b>추정</b> (보 공식 — 코어 전단·위판 좌굴·누름점 꺼짐 무시, 실제는 더 낮을 수 있음). '
            '<b>무게 절감은 낙관적 상한</b>, 현실은 약 10–40 % 절감일 수 있음 (추정). ⚠ = 20 kg 이상 또는 두께 &gt; 받침 간격의 1/10.<br>'
            '두께 2배 → 약 4배, 폭 2배 → 2배, 받침 간격 2배 → 절반. 금은 <b>아랫면</b>(늘어나는 쪽)부터. '
            '<b>쳤을 때</b>(망치·떨어뜨림)는 천천히 누를 때보다 더 약할 수 있습니다 (추정).</p>')
    svgfig = ('<svg viewBox="0 0 320 62" style="width:100%;max-width:360px;display:block;margin:2px 0 6px" role="img" aria-label="양끝 받침, 가운데 누름, 간격 100 mm">'
              '<rect x="40" y="24" width="240" height="10" rx="2" fill="var(--accent)" opacity=".75"/>'
              '<polygon points="50,34 43,48 57,48" fill="var(--muted)"/><polygon points="270,34 263,48 277,48" fill="var(--muted)"/>'
              '<line x1="160" y1="2" x2="160" y2="18" stroke="#e0782a" stroke-width="3"/><polygon points="160,23 153,13 167,13" fill="#e0782a"/>'
              '<text x="172" y="13" font-size="11" fill="#e0782a">가운데 누름</text>'
              '<text x="160" y="60" font-size="10" text-anchor="middle" fill="var(--muted)">← 받침 간격 100 mm →</text></svg>')
    html = (f'<h3 class="ph">가운데를 누르면 — 폭 {b} mm, 양끝 받침 100 mm <small>(탭의 두께는 무시하고 <b>두께도 고름</b>)</small></h3>{svgfig}'
            f'{msg}<div class="wrap">{table}</div>'
            f'<div class="wrap">{"".join(o)}</div>{legend}{note}')
    return html, info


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
             extra='<p class="chp">📊 <b>두께까지 고르는 표·그래프</b>(목표 kg → 가장 가벼운 두께·벽·상하·인필, 받침 100 mm)는 <a href="#s1">1절</a> 굵기 탭마다 있습니다.</p>',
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
                      f'{tb.get("extra", "")}'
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
