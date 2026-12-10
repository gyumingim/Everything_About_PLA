"""site/public/strength.html 생성 — 표를 전부 여기서 미리 계산한다 (페이지에 계산기 없음).
사용: python site/build.py   그 다음  cd site && npx -y wrangler@4 deploy

기준 데이터: PMC12251818 (FlashForge PLA, 허니콤, 레이어 0.2 mm, ISO 527-2, n=5).
이 논문은 벽 수와 상하 솔리드 층 수를 같이 바꿨다 (벽 n겹 = 상하 n층).
실측 칸은 논문 값 그대로. 빈 칸은 면적 가중 공식(site/fit/fit_rom.py) 값을
'가장 가까운 실측 칸'에 맞게 배율 보정한 값 → 실측 칸에서는 정확히 논문 값과 같다."""
import html
import io
import json
import math
import sys
from datetime import date
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "web"))
import data  # noqa: E402

# 공식 계수: 5개 논문 공동 맞춤 (site/fit/fit_multi.py). r = 벽/상하 강도비, m = 인필 지수.
# 범위(lo/hi) = r 프로파일에서 RMS ≤ 최소×1.1 인 양 끝. 절대 수준은 아래 보정으로 PMC12251818 실측에 맞춘다.
MP = json.loads((HERE / "fit" / "multi_params.json").read_text(encoding="utf-8"))
_S0 = MP["S"]["P12251818"]


def _set(r):
    rr, rms, mm = min(MP["profile"], key=lambda p: abs(p[0] - r))
    return {"sigma_w": r * _S0, "sigma_s": _S0, "m": mm, "r": r}


SETS = {"lo": _set(MP["r_range"][0]), "mid": {"sigma_w": MP["r"] * _S0, "sigma_s": _S0, "m": MP["m"], "r": MP["r"]},
        "hi": _set(MP["r_range"][1])}
W_LINE, H_LAYER = 0.4, 0.2          # 논문 미기재 → 가정 (fit 과 같은 값)
SPEC = (10.0, 4.0)                   # 시험편 게이지 단면 — ISO 527-2 1A 로 가정

# PMC12251818 실측: (벽=상하 층수, 인필 %) → (MPa, SD)
MEAS = {
    (1, 60): (21.79, 0.14),
    (2, 60): (28.59, 2.49),
    (3, 40): (30.75, 1.57),
    (3, 60): (32.94, 0.06),
    (3, 100): (49.11, 0.31),   # 100 % 는 line 패턴
}


def rom(P, b, t, n, k, rho, w=W_LINE, h=H_LAYER):
    A = b * t
    wall = min(2 * n * w, b) * t
    ib = max(b - 2 * n * w, 0.0)
    skin = ib * min(2 * k * h, t)
    core = ib * max(t - 2 * k * h, 0.0)
    return (wall * P["sigma_w"] + skin * P["sigma_s"] + core * P["sigma_s"] * rho ** P["m"]) / A


def corr(P, n, i):
    """실측/공식 보정 배율을 거리 가중(IDW, 거듭제곱 4)으로 섞는다.
    실측 칸에서는 그 칸의 배율과 정확히 같고, 사이에서는 매끄럽게 이어진다.
    거리: 벽 1겹 차이 ≈ 인필 10 %p 차이 (5–20 을 훑어 모든 표에서 역전이 없는 값으로 정함)."""
    num = den = 0.0
    for (an, ai), (av, _) in MEAS.items():
        c = av / rom(P, *SPEC, an, an, ai / 100)
        d2 = ((an - n) * 10) ** 2 + (ai - i) ** 2
        if d2 == 0:
            return c
        num += c / d2 ** 2
        den += 1 / d2 ** 2
    return num / den


# 인필 100 % = 단면이 전부 꽉 참 → 벽·상하 층 수와 무관하게 같다.
# 남는 차이는 선 방향뿐: 벽 선은 하중 방향(0°), 인필·상하 선은 ±45°.
# 근거 [9] Polymers 2026 18(2):158, 인필 100 %, 항복강도 래스터 0°/45°/90° = 29.0/27.4/25.7 MPa
#   → 벽/인필 강도비 1.0(같다고 봄, 가운데) ~ 29.0/25.7 = 1.13(최대) 를 범위로 쓴다.
SOLID_RATIO = (1.0, 29.0 / 25.7)


def est_solid(n, k, b=SPEC[0], t=SPEC[1]):
    v0 = MEAS[(3, 100)][0]
    def r(q):
        P = {"sigma_w": q, "sigma_s": 1.0, "m": 1.0}
        return v0 * rom(P, b, t, n, k, 1.0) / rom(P, *SPEC, 3, 3, 1.0)
    vals = [r(q) for q in SOLID_RATIO]
    return vals[0], min(vals), max(vals)


def est(n, k, i, b=SPEC[0], t=SPEC[1]):
    """(값, 하한, 상한, 실측여부). 공식 × 보정 배율(실측 5칸에 정확히 맞춤)."""
    if (n, i) in MEAS and k == n and (b, t) == SPEC:
        v = MEAS[(n, i)][0]
        return v, v, v, True, (n, i)
    if i >= 100:
        v, lo, hi = est_solid(n, k, b, t)
        return v, lo, hi, False, None
    vals = [rom(SETS[s], b, t, n, k, i / 100) * corr(SETS[s], n, i) for s in ("lo", "mid", "hi")]
    v, lo, hi = vals[1], min(vals), max(vals)
    # 인필을 늘려서 약해질 수는 없다 → 같은 벽 수·상하 층의 인필 100 % 값(꽉 찬 단면)을 상한으로.
    # (실측: 인필 100 % 에서는 벽을 늘려도 강해지지 않음 — Tunçay 45° 벽 2→8: 52.42→49.46)
    s0, slo, shi = est_solid(n, k, b, t)
    return min(v, s0), min(lo, slo), min(hi, shi), False, None


def f1(x):
    return f"{x:.1f}"


# ── 표 1: 벽(=상하 층) × 인필, 시험편 단면 ─────────────────────────
INF = [10, 15, 20, 30, 40, 50, 60, 70, 80, 90, 100]
WALLS = list(range(1, 11))   # 벽 1–10겹 (Kakošová 실측 범위)
vmin = est(1, 1, 10)[0]
vmax = max(est(n, n, 100)[0] for n in WALLS)


RHO_PLA = data.RHO_PLA   # g/cm³ (제조사 공칭)


def wfrac(n, k, i, b=SPEC[0], t=SPEC[1], w=W_LINE, h=H_LAYER):
    """무게 비율 (꽉 찬 단면 = 1). 벽·상하 = 꽉 참, 인필 = 밀도만큼. 단면 면적 기준.
    검증: Sherrill 2026 실측 필라멘트 g (16 패턴 × 10–100 %, 벽2·상하4 가정) 평균 −0.7 %p, 최대 9 %p."""
    A = b * t
    wall = min(2 * n * w, b) * t
    ib = max(b - 2 * n * w, 0.0)
    skin = ib * min(2 * k * h, t)
    core = ib * max(t - 2 * k * h, 0.0)
    return (wall + skin + core * i / 100) / A


SOLID_G100 = SPEC[0] * SPEC[1] * 100 / 1000 * RHO_PLA   # 시험편 단면 길이 100 mm 꽉 찬 무게 (g)


def wlabel(n, k, i, b=SPEC[0], t=SPEC[1]):
    p = wfrac(n, k, i, b, t) * 100
    return (f'<span class="wb" title="무게 {p:.0f} % (꽉 찬 것 대비)"><i style="width:{p:.0f}%"></i></span>'
            f'<small class="wt">{p:.0f}%</small>')


def cell(v, lo, hi, meas, sd=None, wt=""):
    t = (v - vmin) / (vmax - vmin)
    bg = f"color-mix(in srgb, var(--accent) {round(6 + 55 * max(0, min(1, t)))}%, var(--card))"
    if meas:
        return f'<td class="num m" style="background:{bg}" title="실측 ± {sd} MPa"><span class="sv">{f1(v)}</span>{wt}</td>'
    return (f'<td class="num e" style="background:{bg}" title="추정 범위 {f1(lo)}–{f1(hi)} MPa">'
            f'<span class="sv">{f1(v)}</span>{wt}</td>')


def grid(b, t):
    E = {(n, i): list(est(n, n, i, b, t)[:4]) for n in WALLS for i in INF}
    # 인필·벽을 늘려서 약해질 수는 없다 → 앞 칸(인필 낮은 칸, 벽 적은 칸)보다 작으면 그 값으로 올림.
    # (시험편 기준 보정 배율을 다른 굵기에 쓰면 작은 역전이 생김 — 2026-12-10 6×3·80×40 에서 확인)
    for q in range(3):
        for n in WALLS:
            for a, c in zip(INF, INF[1:]):
                E[(n, c)][q] = max(E[(n, c)][q], E[(n, a)][q])
        for i in INF:
            for a, c in zip(WALLS, WALLS[1:]):
                E[(c, i)][q] = max(E[(c, i)][q], E[(a, i)][q])
    return E


def main_table(b, t):
    rows = ['<tr><th>벽 = 상하 층</th>' + "".join(f'<th class="num">{i}%</th>' for i in INF) + "</tr>"]
    E = grid(b, t)
    for n in WALLS:
        r = f"<tr><th>{n}겹 / {n}층</th>"
        for i in INF:
            v, lo, hi, m = E[(n, i)]
            r += cell(v, lo, hi, m, MEAS.get((n, i), (0, 0))[1], wlabel(n, n, i, b, t))
        rows.append(r + "</tr>")
    return NL.join(rows)


NL = chr(10)


def section_svg(b, t, n, k, rho=0.15, w=W_LINE, h=H_LAYER):
    """단면을 mm 좌표로 그림 → 화면에서는 CSS 변수 --mm(1 mm 의 px) 로 실제 크기 표시.
    벽 = 진녹색, 상하 층 = 파랑, 인필 = 격자(선폭 w, 간격 w/ρ)."""
    ww = min(n * w, b / 2)
    ib = max(b - 2 * ww, 0)
    sk = min(k * h, t / 2)
    core_h = max(t - 2 * sk, 0)
    ns = 'vector-effect="non-scaling-stroke"'
    out = [f'<svg viewBox="0 0 {b} {t}" style="width:calc(var(--mm) * {b});height:calc(var(--mm) * {t})" '
           f'preserveAspectRatio="none" role="img" aria-label="단면 {b}×{t} mm, 벽 {n}겹, 상하 {k}층">']
    if core_h > 0 and ib > 0:
        gap = w / rho
        pid = f"inf{b}x{t}n{n}"
        out.append(f'<defs><pattern id="{pid}" width="{gap:.3f}" height="{gap:.3f}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                   f'<rect width="{gap:.3f}" height="{gap:.3f}" fill="var(--card)"/>'
                   f'<rect width="{w}" height="{gap:.3f}" fill="#c9a86a"/><rect width="{gap:.3f}" height="{w}" fill="#c9a86a"/></pattern></defs>')
        out.append(f'<rect x="{ww:.3f}" y="{sk:.3f}" width="{ib:.3f}" height="{core_h:.3f}" fill="url(#{pid})"/>')
    if sk > 0 and ib > 0:
        out.append(f'<rect x="{ww:.3f}" y="0" width="{ib:.3f}" height="{sk:.3f}" fill="#4a7fc1"/>')
        out.append(f'<rect x="{ww:.3f}" y="{t - sk:.3f}" width="{ib:.3f}" height="{sk:.3f}" fill="#4a7fc1"/>')
    if ww > 0:
        out.append(f'<rect x="0" y="0" width="{ww:.3f}" height="{t}" fill="#1f7a4a"/>')
        out.append(f'<rect x="{b - ww:.3f}" y="0" width="{ww:.3f}" height="{t}" fill="#1f7a4a"/>')
        for q in range(1, n):          # 벽 한 겹씩 구분선 (0.4 mm 간격)
            for x in (q * w, b - q * w):
                if 0 < x < b and q * w < b / 2:
                    out.append(f'<line x1="{x:.3f}" y1="0" x2="{x:.3f}" y2="{t}" stroke="#ffffff66" stroke-width=".6" {ns}/>')
    out.append(f'<rect x="0" y="0" width="{b}" height="{t}" fill="none" stroke="var(--ink)" stroke-width="1" {ns}/></svg>')
    return "".join(out)


def section_row(b, t):
    figs = []
    for n in (2, 5, 10):
        v = est(n, n, 15, b, t)[0]
        figs.append(f'<figure class="sec">{section_svg(b, t, n, n)}<figcaption>벽 {n}겹 · 상하 {n}층 · 인필 15 %<br>'
                    f'<b>{f1(v)} MPa</b> · 무게 {wfrac(n, n, 15, b, t) * 100:.0f} %</figcaption></figure>')
    return (f'<div class="secs">{"".join(figs)}</div>'
            '<div class="seclg"><span><i style="background:#1f7a4a"></i>벽</span><span><i style="background:#4a7fc1"></i>상하 솔리드 층</span>'
            '<span><i style="background:#c9a86a"></i>인필</span><span>· <b>실제 크기</b> (아래 "화면 크기 맞추기" 기준, 선폭 0.4 · 레이어 0.2 mm)</span></div>')


def points(b, t):
    E = grid(b, t)
    P = [dict(n=n, i=i, v=E[(n, i)][0], lo=E[(n, i)][1], hi=E[(n, i)][2], m=E[(n, i)][3],
              w=wfrac(n, n, i, b, t) * 100) for n in WALLS for i in INF]
    front, best = [], -1
    for p in sorted(P, key=lambda p: (p["w"], -p["v"])):    # 같은 무게면 강한 것 먼저
        if p["v"] > best + 0.05:
            front.append(p)
            best = p["v"]
    for p in P:
        p["front"] = p in front
    return P, front, E


REC_T = [(0.3, "아주 가볍게"), (0.5, "가볍게"), (0.7, "보통"), (0.85, "튼튼"), (1.0, "최대 (꽉 채움급)")]


def recommend(b, t):
    """효율선에서 목표 강도(꽉 찬 것 대비)에 닿는 가장 가벼운 설정."""
    P, front, E = points(b, t)
    vmax = max(p["v"] for p in P)
    base = next(p for p in P if p["n"] == 2 and p["i"] == 15)
    picks, seen = [], set()
    for frac, name in REC_T:
        p = next((q for q in front if q["v"] >= frac * vmax - 0.05), front[-1])
        if (p["n"], p["i"]) in seen:
            continue
        seen.add((p["n"], p["i"]))
        picks.append((name, frac, p))
    return picks, base, P, front, vmax


def kg(v, b, t):
    return v * b * t / 9.81


def rec_table(b, t):
    picks, base, P, front, vmax = recommend(b, t)
    rows = ['<tr><th></th><th>목표</th><th>설정</th><th class="num">강도</th><th class="num">당기면 약</th><th>PLA 무게</th><th></th></tr>']
    def row(tag, name, p, cls=""):
        tagc = "실측" if p["m"] else f"추정 {f1(p['lo'])}–{f1(p['hi'])}"
        return (f'<tr class="{cls}"><td class="rn">{tag}</td><td><b>{name}</b></td>'
                f'<td>벽 <b>{p["n"]}</b> · 상하 <b>{p["n"]}</b>층 · 인필 <b>{p["i"]} %</b></td>'
                f'<td class="num"><b>{f1(p["v"])}</b> MPa<small>기본의 {p["v"] / base["v"]:.1f}배</small></td>'
                f'<td class="num">{kg(p["v"], b, t):,.0f} kg<small>{b}×{t} mm 단면</small></td>'
                f'<td class="wcol"><span class="wbig"><i style="width:{p["w"]:.0f}%"></i></span><small>{p["w"]:.0f} %</small></td>'
                f'<td><small class="{"tagm" if p["m"] else "tage"}">{tagc}</small></td></tr>')
    rows.append(row("기준", "Bambu 기본쯤", base, "basel"))
    for k, (name, frac, p) in enumerate(picks, 1):
        rows.append(row(chr(0x2460 + k - 1), name, p))
    return "<table class=\"rec\">" + NL.join(rows) + "</table>", picks


def wall_color(n):
    a, c = (183, 223, 197), (11, 77, 42)
    f = (n - 1) / 9
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * f) for x, y in zip(a, c))


def scatter(b, t):
    picks, base, P, front, vmax = recommend(b, t)
    W, H, ml, mr, mt, mb = 660, 320, 48, 58, 14, 40
    pw, ph = W - ml - mr, H - mt - mb
    x0 = max(0, (min(p["w"] for p in P) // 10) * 10 - 5)
    ymax = 55
    X = lambda w: ml + (w - x0) / (100 - x0) * pw
    Y = lambda v: mt + ph - v / ymax * ph
    o = [f'<svg class="sc" viewBox="0 0 {W} {H}" role="img" aria-label="강도-무게 그래프 {b}×{t} mm">']
    for v in range(0, ymax + 1, 10):
        o.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="gl"/><text x="{ml - 6}" y="{Y(v) + 4:.1f}" class="tk" text-anchor="end">{v}</text>')
    for w in range(int(x0 // 10 * 10 + 10), 101, 10):
        o.append(f'<line y1="{mt}" y2="{mt + ph}" x1="{X(w):.1f}" x2="{X(w):.1f}" class="gl"/><text x="{X(w):.1f}" y="{H - mb + 16}" class="tk" text-anchor="middle">{w}%</text>')
    o.append(f'<text x="{ml + pw / 2}" y="{H - 4}" class="al" text-anchor="middle">PLA 무게 (꽉 찬 것 = 100 %) →</text>')
    o.append(f'<text x="12" y="{mt + ph / 2}" class="al" text-anchor="middle" transform="rotate(-90 12 {mt + ph / 2})">강도 MPa →</text>')
    o.append(f'<line x1="{ml}" x2="{W - mr}" y1="{Y(base["v"]):.1f}" y2="{Y(base["v"]):.1f}" class="bl"/>'
             f'<text x="{W - mr + 4}" y="{Y(base["v"]) + 4:.1f}" class="tk">기본</text>')
    used = []
    for n in WALLS:
        S = [p for p in P if p["n"] == n]
        o.append(f'<polyline fill="none" stroke="{wall_color(n)}" stroke-width="1.5" points="'
                 + " ".join(f'{X(p["w"]):.1f},{Y(p["v"]):.1f}' for p in S) + '"/>')
        p0 = S[0]
        ly = Y(p0["v"]) + 4
        if all(abs(ly - u) > 11 for u in used) and X(p0["w"]) > ml + 20:
            used.append(ly)
            o.append(f'<text x="{X(p0["w"]) - 5:.1f}" y="{ly:.1f}" class="wl" text-anchor="end" fill="{wall_color(max(n, 4))}">벽{n}</text>')
    o.append('<polyline class="fr" points="' + " ".join(f'{X(p["w"]):.1f},{Y(p["v"]):.1f}' for p in front) + '"/>')
    for p in P:
        tip = f'<title>벽 {p["n"]} · 상하 {p["n"]} · 인필 {p["i"]} % → {f1(p["v"])} MPa, 무게 {p["w"]:.0f} %{" (실측)" if p["m"] else ""}</title>'
        if p["front"]:
            o.append(f'<line x1="{X(p["w"]):.1f}" x2="{X(p["w"]):.1f}" y1="{Y(p["lo"]):.1f}" y2="{Y(p["hi"]):.1f}" class="eb"/>')
            o.append(f'<circle cx="{X(p["w"]):.1f}" cy="{Y(p["v"]):.1f}" r="4" class="fp">{tip}</circle>')
        else:
            o.append(f'<circle cx="{X(p["w"]):.1f}" cy="{Y(p["v"]):.1f}" r="2.6" fill="{wall_color(p["n"])}" opacity=".55">{tip}</circle>')
        if p["m"]:
            o.append(f'<circle cx="{X(p["w"]):.1f}" cy="{Y(p["v"]):.1f}" r="6" class="mp">{tip}</circle>')
    for k, (name, frac, p) in enumerate(picks, 1):
        o.append(f'<circle cx="{X(p["w"]):.1f}" cy="{Y(p["v"]) - 13:.1f}" r="7.5" class="rb"/>'
                 f'<text x="{X(p["w"]):.1f}" y="{Y(p["v"]) - 9.2:.1f}" class="rt" text-anchor="middle">{k}</text>')
    o.append("</svg>")
    return "".join(o)


def panel(b, t):
    rt, _ = rec_table(b, t)
    return (f'<h3 class="ph">추천 설정 — 목표 강도에 닿는 <b>가장 가벼운</b> 설정</h3><div class="wrap">{rt}</div>'
            f'<p class="tiny">"당기면 약 kg" = 그 단면을 출력 방향(눕혀)으로 곧게 당길 때 끊어지는 무게, 대략. 휘거나 층 방향(세워 출력)으로 당기면 훨씬 약합니다(세우면 약 24 %).<br>'
            f'추천이 대부분 "인필은 낮게, 벽·상하 층을 늘리기"인 것은 공식 결과(추정)입니다. 인필 지수 m이 불확실해서(4절) 인필 쪽 효율은 실제와 다를 수 있습니다.</p>'
            f'<h3 class="ph">강도와 무게 — 모든 설정</h3>'
            f'<div class="wrap">{scatter(b, t)}</div>'
            f'<div class="seclg"><span><i style="background:#e0782a"></i>효율선: 이 무게로 낼 수 있는 최대 강도 (선 아래 점 = 같은 무게로 더 강한 설정이 있음)</span>'
            f'<span>번호 = 위 추천 표</span><span>검은 고리 = 실측</span><span>선 = 같은 벽 수, 왼쪽→오른쪽 인필 10→100 %</span><span>세로 막대 = 추정 범위</span></div>'
            f'<h3 class="ph">단면 실제 크기</h3>{section_row(b, t)}'
            f'<details class="full"><summary>전체 표 보기 (벽 1–10 × 인필 10–100 %, 110칸)</summary>'
            f'<div class="wrap"><table class="heat">{NL}{main_table(b, t)}{NL}</table></div></details>')


T_MAIN = main_table(*SPEC)
# 부품 단면 크기(폭×두께)별 탭 — JS 없이 CSS 라디오로 전환
MAIN_SIZES = [(6, 3, "얇은 고리·브래킷"), (10, 4, "논문 시험편"), (20, 10, "보통 부품"), (40, 20, "두꺼운 부품"), (80, 40, "큰 블록")]
_tabs, _panels = [], []
for j, (b, t, lab) in enumerate(MAIN_SIZES):
    chk = " checked" if (b, t) == SPEC else ""
    _tabs.append(f'<input type="radio" name="sz" id="sz{j}"{chk}><label for="sz{j}">{b}×{t} mm<small>{lab}</small></label>')
    _panels.append(f'<div class="szp" id="szp{j}">{panel(b, t)}</div>')
T_MAIN_TABS = ('<div class="sztabs">' + "".join(_tabs) + "".join(_panels) + "</div>"
               + "<style>" + "".join(f"#sz{j}:checked~#szp{j}{{display:block}}" for j in range(len(MAIN_SIZES))) + "</style>")

# ── 표 2: 벽과 상하 층을 따로 (인필 15 % / 40 %) ───────────────────
def split_table(i):
    ks = [2, 3, 4, 5, 6]
    out = ['<tr><th>벽 \\ 상하 층</th>' + "".join(f'<th class="num">{k}층</th>' for k in ks) + "</tr>"]
    for n in range(1, 11):
        r = f"<tr><th>{n}겹</th>"
        for k in ks:
            v, lo, hi, m, _ = est(n, k, i)
            r += cell(v, lo, hi, m, MEAS.get((n, i), (0, 0))[1], wlabel(n, k, i))
        out.append(r + "</tr>")
    return "\n".join(out)


T_SPLIT15, T_SPLIT40 = split_table(15), split_table(40)

# ── 표 3: 부품 크기별 — 벽(=상하 층) 늘릴 때 강도 (인필 15 %), 벽 2겹 대비 % ──
SIZES = [(6, 3), (10, 4), (20, 10), (40, 20), (80, 40)]
rows = ['<tr><th>단면 (폭×두께 mm)</th>' + "".join(f'<th class="num">벽 {n}</th>' for n in range(2, 11)) + "</tr>"]
for b, t in SIZES:
    base = est(2, 2, 15, b, t)[0]
    r = f"<tr><th>{b:g}×{t:g}</th>"
    for n in range(2, 11):
        v = est(n, n, 15, b, t)[0]
        r += (f'<td class="num">{f1(v)}<small>{"기준" if n == 2 else f"+{(v / base - 1) * 100:.0f} %"}</small>'
              f'{wlabel(n, n, 15, b, t)}</td>')
    rows.append(r + "</tr>")
T_SIZE = "\n".join(rows)

# ── 내 설정 ────────────────────────────────────────────────────────
mv, mlo, mhi, _, ma = est(5, 4.5, 15)   # 상단 6 / 하단 3 → 평균 4.5
MINE = (f"외벽느림 프리셋(벽 5겹 · 상단 6/하단 3층 · 인필 15 %)을 시험편 단면에 넣으면 "
        f"<b>약 {f1(mv)} MPa</b> (범위 {f1(mlo)}–{f1(mhi)})입니다. 실측 범위 밖이라 추정입니다. "
        f"패턴이 gyroid라 허니콤 기준인 이 표와 다를 수 있습니다.")

# ── 근거 표 (data.py 값 그대로) ─────────────────────────────────────
def tbl(head, body):
    return "<tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in body)


T_PAPER2 = tbl(["조건", "벽 / 상하 층", "인필", "인장강도 (MPa)"],
               [["벽 수 비교", f"{n}겹 / {n}층", f"{i} % 허니콤", f"{v} ± {sd}"]
                for (n, i), (v, sd) in MEAS.items() if i == 60 and n < 3] +
               [["인필 비교", "3겹 / 3층", f"{i} % {'line' if i == 100 else '허니콤'}", f"{v} ± {sd}"]
                for (n, i), (v, sd) in MEAS.items() if n == 3])
T_PAPER1 = tbl(["인필", "인장강도 (MPa)", "탄성계수 (MPa)"],
               [[f"{r['infill']} %", f"{r['ts']:.2f} ± {r['ts_sd']:.2f}",
                 f"{r['e']:.0f} ± {r['e_sd']:.0f}" + (" ⚠ 역전" if r["e_excluded"] else "")] for r in data.INFILL])
P = data.INFILL_PATTERN
T_PAT = tbl(["패턴", "인장강도 (MPa)"], [[r["pattern"], f"{r['ts']:.2f} ± {r['sd']:.2f}"] for r in P["rows"]])
DK = {"Flat": "눕혀서", "On-edge": "옆으로 세워", "Upright": "똑바로 세워"}
T_DIR = tbl(["방향", "인장강도 (MPa)", "굽힘강도 (MPa)"],
            [[DK.get(r["dir"], r["dir"]), f"{r['ts']} ± {r['ts_sd']}", f"{r['fs']} ± {r['fs_sd']}"] for r in data.DIRECTION["rows"]])
T_ANOVA = tbl(["인자", "수준", "인장강도 기여율", "강성 기여율"],
              [[r["factor"], r["levels"], f"{r['ts_pct']} %", f"{r['e_pct']} %"] for r in data.ANOVA["factors"]])

# ── 8절: 추가 실측 (docs/data) — 논문별로 따로, 값 그대로 ──────────────
import csv  # noqa: E402
X = json.loads((ROOT / "docs" / "data" / "extra_measured.json").read_text(encoding="utf-8"))
SH = [r for r in csv.reader(l for l in (ROOT / "docs" / "data" / "sherrill2026_pattern_infill.csv")
      .read_text(encoding="utf-8").splitlines() if not l.startswith("#"))][1:]
sh, shg = {}, {}
for p, i, g, E, u, e in SH:
    sh.setdefault(p, {})[int(i)] = float(u)
    shg.setdefault(p, {})[int(i)] = float(g)
SH_INF = list(range(10, 101, 10))
allu = [v for d in sh.values() for v in d.values()]
umin, umax = min(allu), max(allu)


def hcell(v, lo, hi, bold=False, g=None):
    t = (v - lo) / (hi - lo) if hi > lo else 0
    bg = f"color-mix(in srgb, var(--accent) {round(6 + 55 * t)}%, var(--card))"
    gl = f'<small class="wt">{g:.2f} g</small>' if g is not None else ""
    return f'<td class="num{" m" if bold else ""}" style="background:{bg}">{v:.1f}{gl}</td>'


order = sorted(sh, key=lambda p: -sh[p][10])
rows = ['<tr><th>패턴 / 인필</th>' + "".join(f'<th class="num">{i}%</th>' for i in SH_INF) + "</tr>"]
for p in order:
    star = " ★" if p == "Gyroid" else ""
    rows.append(f"<tr><th>{html.escape(p)}{star}</th>" + "".join(hcell(sh[p][i], umin, umax, p == "Gyroid", shg[p][i]) for i in SH_INF) + "</tr>")
T_SHERRILL = "\n".join(rows)
G15 = (sh["Gyroid"][10] + sh["Gyroid"][20]) / 2

K = X["kakosova2025"]
T_KAK = ('<tr><th>벽 수</th>' + "".join(f'<th class="num">{n}</th>' for n in K["walls"]) + "</tr><tr><th>인장강도 (MPa)</th>"
         + "".join(hcell(v, min(K["uts"]), max(K["uts"]), n in (1, 10)) for n, v in zip(K["walls"], K["uts"])) + "</tr>")

TU = X["tuncay2023"]
ang = {0: "눕혀 (0°)", 45: "45°", 90: "옆으로 세워 (90°)"}
T_TUN = tbl(["출력 방향", "인필", "벽", "인장강도 (MPa)"],
            [[ang[a], f"{i} %", f"{w}겹", f"{u:.2f}"] for a, i, w, u in sorted(TU["runs"], key=lambda r: (r[0], r[2], r[1]))] +
            [[ang[a] + " · 검증시험", f"{i} %", f"{w}겹", f"{u:.2f}"] for a, i, w, u in TU["validation"]])

HO = X["homrani2024"]
T_HOM = tbl(["벽", "상하 층", "인필", "항복강도 (MPa)", "범위"],
            [[f"{w}겹", f"{t}층", f"{i} %", f"{y:.2f}", f"{r:.2f}"] for w, t, i, y, r in sorted(HO["groups"], key=lambda g: (g[2], g[1], g[0]))])

FA = X["faizaan2025"]
T_FAI = tbl(["레이어 (mm)", "속도 (mm/s)", "상하 ±45° 층", "인장강도 (MPa)"],
            [[f"{l}", f"{v}", f"{t}층", f"{u:.2f} ± {sd:.2f}"] for l, v, t, u, sd in FA["runs"]])

SW = X["sherrill2026"]["wall_study_text_values"]
T_SHW = tbl(["인필 (gyroid)", "상하 층", "벽", "인장강도 (MPa)"],
            [[f"{r['infill']} %", f"{r['tb_layers']}층", f"{r['walls']}겹", f"{r['uts']}"] for r in SW])

import force  # noqa: E402
T_FORCE_TABS, T_CHAMFER, FORCE_INFO = force.build(MP, wfrac, recommend, kg, *SPEC, W_LINE, H_LAYER)

mid = SETS["mid"]
repl = {
    "{{T_FORCE_TABS}}": T_FORCE_TABS, "{{T_CHAMFER}}": T_CHAMFER,
    "{{T_MAIN}}": T_MAIN, "{{T_MAIN_TABS}}": T_MAIN_TABS, "{{T_SPLIT15}}": T_SPLIT15, "{{T_SPLIT40}}": T_SPLIT40, "{{T_SIZE}}": T_SIZE,
    "{{MINE}}": MINE, "{{T_PAPER2}}": T_PAPER2, "{{T_PAPER1}}": T_PAPER1, "{{T_PAT}}": T_PAT,
    "{{T_DIR}}": T_DIR, "{{T_ANOVA}}": T_ANOVA,
    "{{PAT_SRC}}": html.escape(f"{P['source']} — {P['cond']}"),
    "{{DIR_SRC}}": html.escape(f"{data.DIRECTION['source']} — {data.DIRECTION['cond']}"),
    "{{ANOVA_SRC}}": html.escape(f"{data.ANOVA['source']} — {data.ANOVA['cond']}"),
    "{{R}}": f"{MP['r']:.2f}", "{{RLO}}": f"{MP['r_range'][0]:.2f}", "{{RHI}}": f"{MP['r_range'][1]:.2f}",
    "{{M}}": f"{MP['m']:.2f}", "{{RMS}}": f"{MP['rms_rel']*100:.1f}",
    "{{T_SHERRILL}}": T_SHERRILL, "{{T_KAK}}": T_KAK, "{{T_TUN}}": T_TUN, "{{T_HOM}}": T_HOM,
    "{{T_FAI}}": T_FAI, "{{T_SHW}}": T_SHW, "{{G15}}": f"{G15:.1f}",
    "{{G10}}": f"{sh['Gyroid'][10]:.2f}", "{{G20}}": f"{sh['Gyroid'][20]:.2f}",
    "{{G100}}": f"{SOLID_G100:.2f}",
    "{{BUILT}}": date.today().isoformat(),
}
out = (HERE / "strength.tpl.html").read_text(encoding="utf-8")
for k, v in repl.items():
    out = out.replace(k, v)
assert "{{" not in out, "치환 안 된 자리표시자"
(HERE / "public" / "strength.html").write_text(out, encoding="utf-8")

# 자체 검사: 실측 칸은 논문 값과 정확히 같아야 한다
for (n, i), (v, _) in MEAS.items():
    assert abs(est(n, n, i)[0] - v) < 1e-9
# 자체 검사: 인필 100 % 는 벽 수와 무관하게 같다 (가운데 값)
assert all(abs(est(n, n, 100)[0] - MEAS[(3, 100)][0]) < 1e-9 for n in WALLS)
# 자체 검사 2: 벽·인필이 늘면 강도가 줄지 않아야 한다 (인필 100 % 근처의 0.5 MPa 이내 차이는 허용 — 꽉 찬 단면이라 사실상 같음)
for n in WALLS:
    seq = [est(n, n, i)[0] for i in INF]
    assert all(b >= a - 0.5 for a, b in zip(seq, seq[1:])), f"인필 방향 역전 벽{n}: {seq}"
for i in INF:
    seq = [est(n, n, i)[0] for n in WALLS]
    assert all(b >= a - 0.5 for a, b in zip(seq, seq[1:])), f"벽 방향 역전 인필{i}: {seq}"
for i in (15, 40):
    for k in (2, 3, 4, 5, 6):
        seq = [est(n, k, i)[0] for n in range(1, 11)]
        assert all(b >= a - 0.5 for a, b in zip(seq, seq[1:])), f"2절 벽 방향 역전 인필{i} 상하{k}: {seq}"
    for n in range(1, 11):
        seq = [est(n, k, i)[0] for k in (2, 3, 4, 5, 6)]
        assert all(b >= a - 0.5 for a, b in zip(seq, seq[1:])), f"2절 상하 방향 역전 인필{i} 벽{n}: {seq}"
print("wrote site/public/strength.html — 실측 5칸 일치 · 단조 증가 확인 (1·2절)")
for n in WALLS:
    print(n, " ".join(f1(est(n, n, i)[0]) for i in INF))
print("힘 탭:", {k: v for k, v in FORCE_INFO.items() if k not in ("bp",)})
