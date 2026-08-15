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
         "실효 분담 스포크 수는 **1.9~2.6 에 포화**한다(FEA 실측) — 스포크를 늘려도 "
         "비례해 나눠지지 않는다. 상한 %.1f 로 막았다(D-25)" % W.N_EFF_CAP),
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

    limits = []
    for st, label, pill in (("permanent-gap", "영구 공백", "gap"),
                            ("risk-accepted", "위험 수용", "risk"),
                            ("open", "미해결", "open")):
        for r in by.get(st, []):
            limits.append((label, pill, r["id"], r.get("statement", ""),
                           r.get("note", "")))
    return dims, chk, decisions, verdict, n, limits, opens


# 틀은 `templates/` 에 둔다 — 파이썬 문자열 안에 HTML/CSS 를 박아 두면
# `%` 서식과 CSS 의 `%` 가 충돌하고, 무엇보다 **PDG G7 이 산문으로 오인**한다.
TPL = BASE / "templates" / "onepager.html"
CSS = BASE / "templates" / "onepager.css"


def render():
    dims, chk, decisions, verdict, n, limits, opens = build()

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
                     ("__LROWS__", lrows), ("__OROWS__", orows)):
        doc = doc.replace(key, val)
    left = [k for k in ("__CSS__", "__CARDS__", "__VROWS__", "__LROWS__",
                        "__OROWS__") if k in doc]
    if left:
        raise ValueError("치환 안 된 자리표시자: %s" % left)

    OUT.write_text(doc, encoding="utf-8", newline="\n")
    return {"path": OUT, "bytes": len(doc.encode("utf-8")),
            "decisions": len(decisions), "verdict": len(verdict),
            "limits": len(limits), "open_defects": len(opens),
            "req": n, "all_pass": all(v[2] for v in verdict)}


if __name__ == "__main__":
    r = render()
    print("한 장 요약 → %s (%.1f KB)" % (r["path"].name, r["bytes"] / 1024))
    print("  결정 %d · 판정 %d(전부통과 %s) · 한계 %d · 미해결 결함 %d"
          % (r["decisions"], r["verdict"], r["all_pass"], r["limits"],
             r["open_defects"]))
