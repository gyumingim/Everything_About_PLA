"""**한 장 요약** — 인쇄 전에 한 페이지만 읽는다면 이것.

    PYTHONIOENCODING=utf-8 python onepager.py

`web/static/onepager.html` 를 **데이터에서 생성**한다. 손으로 쓰지 않는다 —
`HANDOFF.md` 가 "검증 607건"을 여덟 곳에 박아 둔 채 실제로는 802 였던 일이
있었다(D-23). 요약 문서일수록 스테일이 빨리 오고, 요약이라서 아무도 대조하지
않는다. 그래서 **매 실행 전량 재생성**한다.

세 가지를 싣는다:
  ① 결정카드 — 지금 인쇄하면 나오는 물건의 제원과 **왜 그 값인가**
  ② 판정      — 지배 검사와 여유
  ③ **정직한 한계** — 못 채운 칸을 채운 것처럼 보이지 않게

③ 이 이 페이지의 존재 이유다. 통과한 것만 보이는 요약은 위험하다.
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE / "web"))

import calc                                      # noqa: E402
import data                                      # noqa: E402
import wheel as W                                # noqa: E402

OUT = BASE / "web" / "static" / "onepager.html"
REQ = BASE / "requirements.json"
DEFECTS = BASE / "DEFECTS_LOG.md"

# 이 페이지가 대표하는 휠 제원. `parts_export._specs()` 와 같은 값을 쓴다 —
# 다르면 페이지가 인쇄물과 다른 물건을 설명하게 된다.
WHEEL_KW = dict(od=200.0, width=40.0, bore=20.0, spokes=12)


def esc(x):
    return html.escape(str(x))


def md(t):
    """`**굵게**` 만 처리한다 — 요약 한 장에 마크다운 파서를 넣을 이유가 없다."""
    seg = esc(t).split("**")
    return "".join(p if i % 2 == 0 else "<b>%s</b>" % p for i, p in enumerate(seg))


def req_summary():
    rows = json.loads(REQ.read_text(encoding="utf-8"))["requirements"]
    by = {}
    for r in rows:
        by.setdefault(r["status"], []).append(r)
    return rows, by


def open_defects():
    """`DEFECTS_LOG.md` 에서 **아직 OPEN 인 것만** 뽑는다.

    제목줄이 `## D-... · ... — **OPEN**` 형태다. CLOSED 로 바뀌면 자동으로
    빠진다 — 그래서 이 목록을 손으로 관리하지 않는다."""
    out = []
    for line in DEFECTS.read_text(encoding="utf-8").splitlines():
        if line.startswith("## D-") and "**OPEN**" in line:
            ident, _, rest = line[3:].strip().partition("·")
            title = rest.replace("— **OPEN**", "").replace("**", "").strip()
            out.append((ident.strip(), title))
    return out


def governing(cases):
    label = {"bump": "범프(동하중)", "combined": "조합(제동+선회)",
             "braking": "제동", "cornering": "선회", "static": "정하중"}
    return label.get(cases["worst_key"], cases["worst_key"])


# 여유가 이 값 아래면 **"통과"로만 적지 않는다.** 부품 검사들이 쓰는 warn
# 문턱과 같은 값이다 — 두 곳이 갈리면 요약이 부품과 다른 말을 하게 된다.
THIN_SF = 1.2


def thin_margins():
    """**여유가 얇은 채로 통과한 검사**를 — 실제로 **인쇄되는 구성**에서 모은다.

    2026-08-16 이전에는 이 페이지가 `통과` 를 6번 적으면서 **안전율을 한 번도
    보여주지 않았다**(D-43). SF 1.001 과 SF 3.6 이 똑같이 "통과" 였다.

    그리고 초판 수집기는 **자체 인자로 부품을 새로 만들었다** — 익스포트가
    쓰는 구성과 달랐다(하우징 `n_bolts` 2 vs 4, 커플러 축경·토크 전부 다름).
    **인쇄되지 않는 물건의 여유를 보고**하고 있었던 것이다(D-45).
    이제 `parts_export._specs()` 를 읽는다 — **무엇이 인쇄되는가의 단일 출처**다.

    `steel_flange` 모드의 D컷 검사는 **일부러 불합격**시켜 강재 부품 구매를
    지시하는 신호다(D-18) — 얇은 여유가 아니라 **처방**이라 제외한다."""
    import parts_export as PX                       # noqa: E402
    import wheel as W2                              # noqa: E402
    rows = []
    srcs = [("휠", W2.derive(load=calc.DESIGN_LOAD_N, **WHEEL_KW), None)]
    for key, label, gen, _build, kw, _why in PX._specs():
        try:
            srcs.append((label, gen(**kw), key))
        except Exception:
            continue
    for label, spec, _key in srcs:
        steel = (spec.get("mode") or {}).get("kind") == "steel_flange"
        for t in (spec.get("check", {}).get("tests") or []):
            sf = t.get("sf")
            if not isinstance(sf, (int, float)) or sf != sf:
                continue
            if t.get("higher_better"):
                continue                            # 안전율 자체를 재는 항목
            if steel and "D컷" in t.get("name", ""):
                continue                            # 강재 처방 신호 — 결함 아님
            if t.get("pass") and sf < THIN_SF:
                rows.append({"part": label, "name": t["name"], "sf": sf,
                             "value": t.get("value"), "limit": t.get("limit"),
                             "unit": t.get("unit", "")})
    rows.sort(key=lambda r: r["sf"])
    return rows


def build():
    spec = W.derive(load=calc.DESIGN_LOAD_N, **WHEEL_KW)
    dims, chk, cases = spec["dims"], spec["check"], spec["check_cases"]
    rows, by = req_summary()
    opens = open_defects()
    lc = calc.load_cases()
    cap = calc.traction_torque_cap()
    bound = calc.hole_peak_bound(ed_min=3.0)
    od = dims["r_out"] * 2

    decisions = [
        ("휠 외경", "⌀%.0f mm" % od,
         "사용자 확정값. 이 크기가 밴드 비율 문헌(⌀554~610)의 적용 범위 **밖**이라 "
         "구조 요구가 문헌 비율을 이긴다"),
        ("하중", "%.1f N / 휠 1개" % calc.DESIGN_LOAD_N,
         "질량 %.0f kg × %.2f m/s². 프로젝트 헌법값 — `calc.py` **한 곳에서만** "
         "선언한다" % (calc.DESIGN_MASS_KG, calc.G_ACC)),
        ("하중 형식", "Top-loader",
         "압축측 스포크는 좌굴하고 **인장측 스포크가 하중을 전단밴드로 전달**한다. "
         "그래서 스포크를 두껍게 하는 것보다 밴드를 세우는 쪽이 효율적이다"),
        ("스포크", "%d개 · 두께 %.2f mm" % (dims["spokes"], dims["spoke_t"]),
         "분담을 **인정하지 않는다** — 스포크 하나가 전부 받는다고 본다"
         "(상한 %.1f, D-33). 실측 분담수를 캡으로 쓰려다 **위상을 잘못 읽어**"
         " 두 번 틀렸고, 이론 하한은 캘리브레이션 오류에 면역이다. "
         "실측 최소 1.07 대비 비용 6 %%" % W.N_EFF_CAP),
        ("사이징 목표", "안전율 %.1f" % calc.SIZING_SF_TARGET,
         "합격선(1.0)이 아니라 여기를 겨냥해 전 부품을 키운다(D-44). "
         "**대가: 차량 1대분 +27 %% (6476→8241 g · 87→111 h)** — 사람이 타는 "
         "하중경로에서 합격선 착지는 보정 하나에 무너진다. 1.0 으로 되돌리면 "
         "옛 치수가 나온다(자율 결정 A5)"),
        ("전단밴드", "%.1f mm (외경의 %.1f %%)"
         % (dims["band_t"], 100 * dims["band_t"] / od),
         "문헌 3.0 %% = %.1f mm 를 **구조 요구가 넘어선다**. σ ∝ P·span/(w·t²) 이고 "
         "span ∝ r/n 이라 **작은 휠일수록 나쁘다**(D-11)" % (od * 0.03)),
        ("허브 / 자유경간", "%.0f %% / %.1f %%"
         % (100 * dims["r_hub"] * 2 / od, 100 * dims["spoke_len"] / od),
         "US11179969B2 상한(≤ 50 %)과 M5 볼트원 하한 사이. 특허가 "
         "\"자유경간을 최대화하라\"고 해서 작은 쪽을 택했다 — 한때 55 % 였고 "
         "그건 특허 하한 15 % 를 **위반**했다(D-27)"),
        ("지배 케이스", governing(cases),
         "정지 수직하중 하나로 검사하던 때는 이게 안 보였다. %s 중 최악(**%s %.0f N**)을 쓴다"
         % (" · ".join("%s %.0f N" % (c["label"], c["N"]) for c in lc["cases"].values()),
            lc["worst"]["label"], lc["worst"]["N"])),
        ("구동 토크 상한", "%.2f N·m" % (cap["T_motor"] / 1000.0),
         "모터가 아니라 **노면 마찰**이 정하는 물리 천장 T = μ·N·r. "
         "이보다 큰 토크는 바퀴가 헛도는 것으로 끝난다(D-17)"),
        ("트레드 인터로킹",
         "축방향 스플라인 · 홈 %.1f mm" % W.INTERLOCK_GROOVE,
         ("접착만으로는 제동 전단이 **불합격**이다(정직한 계면 모델 SF 0.90 — "
          "옛 전체-둘레 모델은 36배 과소평가). 밴드에 홈, 트레드에 맞물림 리브를 "
          "형상으로 만들었다(2.5D 합치, 역학 기반 SF %.1f). "
          "**트레드 인필 100 %% 전제** — 격자로 뽑으면 리브 용량이 22배 준다. "
          "D-50·D-56·자율결정 A6") % spec["check_interlock"]["sf"]),
    ]

    verdict = [
        ("휠 국부응력", "%.2f / %.1f MPa" % (chk["sigma_local"], data.CREEP["limit"]),
         chk["pass"], "크리프 한계 — 25 °C 3 h 무파단(Dogan 2022)"),
        ("휠 좌굴 안전율", "%.1f 배" % chk["sf_buckle"], chk["sf_buckle"] >= 2.0,
         "압축측 스포크. **압축** 탄성계수를 쓴다 — 인장값의 57 %"),
        ("전단밴드 굽힘", "통과" if spec["check_band"]["pass"] else "미달",
         spec["check_band"]["pass"],
         "접지가 스포크 **사이**일 때가 최악 — 단순지지 상한"),
        ("볼트 구멍 첨두 상한", "%.2f / %.1f MPa" % (bound["peak_bound"], bound["limit"]),
         bound["pass"],
         "지압 ≤ %.0f MPa + 계약 e/D ≥ 3 이면 전 볼트원 부품이 이 아래다(D-26)"
         % data.CREEP["limit"]),
    ]

    n = {k: len(by.get(k, [])) for k in
         ("verified", "risk-accepted", "open", "permanent-gap")}

    thin = thin_margins()

    limits = []
    for st, label, pill in (("permanent-gap", "영구 공백", "gap"),
                            ("risk-accepted", "위험 수용", "risk"),
                            ("open", "미해결", "open")):
        for r in by.get(st, []):
            limits.append((label, pill, r["id"], r.get("statement", ""),
                           r.get("note", "")))
    return dims, chk, decisions, verdict, n, limits, opens, thin


# 틀은 `templates/` 에 둔다 — 파이썬 문자열 안에 HTML/CSS 를 박아 두면
# `%` 서식과 CSS 의 `%` 가 충돌하고, 무엇보다 **PDG G7 이 산문으로 오인**한다.
TPL = BASE / "templates" / "onepager.html"
CSS = BASE / "templates" / "onepager.css"


def render():
    dims, chk, decisions, verdict, n, limits, opens, thin = build()

    cards = "\n".join(
        '<div class="card"><span class="k">%s</span><span class="v">%s</span>'
        '<div class="why">%s</div></div>' % (esc(k), esc(v), md(w))
        for k, v, w in decisions)

    vrows = "\n".join(
        '<tr><td>%s</td><td class="n">%s</td><td>%s</td><td class="why">%s</td></tr>'
        % (esc(a), esc(b), '<span class="pill ok">통과</span>' if c
           else '<span class="pill bad">미달</span>', md(d))
        for a, b, c, d in verdict)

    lrows = "\n".join(
        '<div class="lim %s"><span class="pill %s">%s</span> <code>%s</code>'
        '<div class="why">%s</div><div class="why">%s</div></div>'
        % ("gap" if pill == "gap" else "", pill, esc(label), esc(rid),
           md(stmt), md(note))
        for label, pill, rid, stmt, note in limits)

    trows = "\n".join(
        '<tr><td>%s</td><td>%s</td><td class="n">%.2f / %.1f %s</td>'
        '<td class="n"><b>%.3f</b></td></tr>'
        % (esc(r["part"]), esc(r["name"]), r["value"], r["limit"],
           esc(r["unit"]), r["sf"])
        for r in thin) or \
        '<tr><td colspan="4">없음 — 전 검사가 안전율 %.1f 이상</td></tr>' % THIN_SF

    orows = "\n".join(
        '<tr><td class="n">%s</td><td>%s</td></tr>' % (esc(i), md(t))
        for i, t in opens) or '<tr><td colspan="2">없음</td></tr>'

    doc = TPL.read_text(encoding="utf-8")
    for key, val in (("__CSS__", CSS.read_text(encoding="utf-8")),
                     ("__NOK__", str(n["verified"])),
                     ("__NRISK__", str(n["risk-accepted"])),
                     ("__NOPEN__", str(n["open"])),
                     ("__NGAP__", str(n["permanent-gap"])),
                     ("__CARDS__", cards), ("__VROWS__", vrows),
                     ("__LROWS__", lrows), ("__OROWS__", orows),
                     ("__THINROWS__", trows),
                     ("__THIN_SF__", "%.1f" % THIN_SF)):
        doc = doc.replace(key, val)
    left = [k for k in ("__CSS__", "__CARDS__", "__VROWS__", "__LROWS__",
                        "__OROWS__", "__THINROWS__", "__THIN_SF__") if k in doc]
    if left:
        raise ValueError("치환 안 된 자리표시자: %s" % left)

    OUT.write_text(doc, encoding="utf-8", newline="\n")
    return {"path": OUT, "bytes": len(doc.encode("utf-8")),
            "decisions": len(decisions), "verdict": len(verdict),
            "limits": len(limits), "open_defects": len(opens),
            "thin": len(thin), "thin_min_sf": min((r["sf"] for r in thin),
                                                  default=None),
            "req": n, "all_pass": all(v[2] for v in verdict)}


if __name__ == "__main__":
    r = render()
    print("한 장 요약 → %s (%.1f KB)" % (r["path"].name, r["bytes"] / 1024))
    print("  결정 %d · 판정 %d(전부통과 %s) · 한계 %d · 미해결 결함 %d"
          % (r["decisions"], r["verdict"], r["all_pass"], r["limits"],
             r["open_defects"]))
