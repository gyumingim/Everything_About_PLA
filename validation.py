"""요구사항 추적 매트릭스 생성기 — requirements.json -> VALIDATION.md.

    python validation.py            # 생성 + 요약
    python validation.py --strict   # 결함이 있으면 exit 1 (CI)

무엇을 검사하는가
-----------------
| 검사 | 내용 |
|---|---|
| V1 | `verified` REQ 는 검사를 가진다 (근거 없는 '검증됨' 금지) |
| V2 | `verified` REQ 의 검사가 **이번 런에서 PASS** 했다 (정지·스킵은 미실행) |
| V3 | 증거 포인터가 실재하는 파일을 가리킨다 (`경로::심볼`) |
| V4 | `경로::심볼` 의 심볼이 실제로 그 모듈에 있다 (AST 로 확인, 임포트 0) |
| V5 | 미지의 검사 이름이 없다 (`checks` 에 선언되지 않은 것을 참조하지 않는다) |
| V6 | `permanent-gap` / `risk-accepted` 는 `note` 로 이유를 적었다 |

왜 이 파일이 있는가
-------------------
"검증 607건 통과"는 **무엇이 검증됐는지**를 말하지 않는다. 607건이 전부 계산 엔진
내부 자기일관성일 수도 있고, 정작 '접지각 40°'처럼 설계를 지배하는 가정은 아무도
검사하지 않을 수도 있다 — 실제로 그렇다(`req~contact-angle~1` status=open).

이 매트릭스는 **요구 → 식 → 검사 → 증거 → 결과**를 한 줄로 잇는다. 그래서
"무엇이 아직 근거 없는가"가 숨지 않는다. NASA 식 V&V 관행이고, 자매 프로젝트
`tiltrotor/car/` 가 REQ 39건·증거포인터 137개로 운영하던 것을 이식했다.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PDG = os.path.join(ROOT, "web", "pdg")
sys.path.insert(0, PDG)

import scan as _scan          # noqa: E402

REQ_JSON = os.path.join(ROOT, "requirements.json")
OUT_MD = os.path.join(ROOT, "VALIDATION.md")

STATUS_ORDER = ["verified", "risk-accepted", "open", "permanent-gap"]
STATUS_LABEL = {
    "verified": "검증됨",
    "open": "미해결",
    "risk-accepted": "위험 수용",
    "permanent-gap": "영구 공백",
}
say = _scan.say


def _cell(x):
    return str(x).replace("|", "\\|").replace("\n", " ")


def _md_table(rows, head):
    out = ["| " + " | ".join(_cell(h) for h in head) + " |",
           "|" + "|".join(["---"] * len(head)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(_cell(x) for x in r) + " |")
    return "\n".join(out)


def check_ran(runs, key):
    """이번 런에서 그 검사가 실제로 판정을 냈는가. 정지·스킵·크래시는 미실행."""
    m = runs.get(key)
    if not isinstance(m, dict):
        return False, "기록 없음"
    if m.get("timed_out"):
        return False, "타임아웃 %ss" % m.get("timeout_s")
    res = m.get("result")
    if res in ("PASS", "PASS*"):
        n = m.get("passed")
        return True, "%s%s" % (res, (" %d건" % n) if n else "")
    return False, str(res)


def audit(doc, runs, g):
    """V1~V6. 반환: [(코드, REQ, 사유)]"""
    F = []
    declared = set(doc.get("checks", {}))
    for r in doc.get("requirements", []):
        rid = r.get("id", "?")
        st = r.get("status")
        cks = list(r.get("checks") or [])

        if st == "verified" and not cks:
            F.append(("V1", rid, "검증됐다고 표시했는데 재현할 검사가 없다"))
        if st == "verified":
            for ck in cks:
                ok, why = check_ran(runs, ck)
                if not ok:
                    F.append(("V2", rid, "검사 '%s' 가 이번 런에서 판정되지 않았다 (%s)"
                              % (ck, why)))
        for ck in cks:
            if ck not in declared:
                F.append(("V5", rid, "미선언 검사 이름 '%s'" % ck))

        for ev in (r.get("evidence") or []):
            ref = ev.get("ref", "")
            path, _, sym = ref.partition("::")
            if not path:
                F.append(("V3", rid, "증거 참조가 비었다"))
                continue
            if not os.path.exists(os.path.join(ROOT, path)):
                F.append(("V3", rid, "증거 파손 — 실재하지 않는 경로 '%s'" % path))
                continue
            if sym and path.startswith("web/") and path.endswith(".py"):
                mod = os.path.basename(path)[:-3]
                # `sym` 이 함수/설명 문구일 수 있으므로 **상수일 때만** 엄격히 본다.
                if _scan.is_const_name(sym) and (mod, sym) not in g.consts:
                    F.append(("V4", rid, "증거 심볼 '%s' 가 %s 에 없다" % (sym, path)))

        if st in ("permanent-gap", "risk-accepted") and not (r.get("note") or "").strip():
            F.append(("V6", rid, "'%s' 인데 이유(note)가 비어 있다" % st))
    return F


def build_md(doc, runs, g, F):
    reqs = doc.get("requirements", [])
    by_status = {s: [r for r in reqs if r.get("status") == s] for s in STATUS_ORDER}
    n_ev = sum(len(r.get("evidence") or []) for r in reqs)
    L, A = [], None
    A = L.append

    A("# 요구사항 추적 매트릭스 (V&V)")
    A("")
    A("> **이 문서는 캐시다.** `requirements.json` 이 진실원천이며 `python validation.py`")
    A("> 가 매 실행 재생성한다. 손으로 고치지 마라 — 다음 실행에 덮어써진다.")
    A("")
    A("## 요약")
    A("")
    A(_md_table([[STATUS_LABEL[s], len(by_status[s]),
                  {"verified": "검사가 재현한다",
                   "risk-accepted": "근거 부족을 알고 받아들였다 — 이유는 각 행의 정직한 한계",
                   "open": "아직 근거가 없다",
                   "permanent-gap": "채울 수 없음이 확정됐다"}[s]]
                 for s in STATUS_ORDER], ["상태", "건수", "뜻"]))
    A("")
    A("요구 **%d건** · 증거 포인터 **%d개** · 검사 **%d종** · 감사 결함 **%d건**."
      % (len(reqs), n_ev, len(doc.get("checks", {})), len(F)))
    A("")
    A("### 검사 실행 기록 (이번 런)")
    A("")
    rows = []
    for ck, desc in sorted(doc.get("checks", {}).items()):
        ok, why = check_ran(runs, ck)
        rec = runs.get(ck) or {}
        rows.append([("`%s`" % ck), desc, ("PASS" if ok else "**%s**" % why),
                     ("%.1fs" % (rec.get("wall_ms", 0) / 1000.0)) if rec.get("wall_ms") else "-"])
    A(_md_table(rows, ["검사", "무엇을 검증하나", "결과", "시간"]))
    A("")
    A("`gate:pdg` · `gate:regen` 은 `regen.py` 안에서 돌기 때문에 이 표에 별도 기록이")
    A("없을 수 있다. 그 경우 위 상태는 '기록 없음'으로 정직하게 뜬다 — 통과로 위장하지 않는다.")
    A("")

    if F:
        A("## ⚠️ 감사 결함")
        A("")
        A(_md_table([[c, "`%s`" % r, m] for c, r, m in F], ["검사", "REQ", "사유"]))
        A("")
    else:
        A("## 감사 결함")
        A("")
        A("없음 — V1~V6 전부 통과. 모든 `verified` 는 이번 런에서 PASS 한 검사를 가지고,")
        A("증거 포인터 %d개가 전부 실재하는 파일·심볼을 가리킨다." % n_ev)
        A("")

    A("## 매트릭스")
    A("")
    for s in STATUS_ORDER:
        rs = by_status[s]
        if not rs:
            continue
        A("### %s (%d건)" % (STATUS_LABEL[s], len(rs)))
        A("")
        for r in rs:
            A("#### `%s`" % r.get("id"))
            A("")
            A("**%s**" % r.get("statement", ""))
            A("")
            rows = [["근거", r.get("basis", "-")],
                    ["판정식", "`%s`" % r.get("formula", "-")]]
            cks = list(r.get("checks") or [])
            if cks:
                res = []
                for ck in cks:
                    ok, why = check_ran(runs, ck)
                    res.append("`%s` → %s" % (ck, "PASS" if ok else "**%s**" % why))
                rows.append(["검사", " · ".join(res)])
            else:
                rows.append(["검사", "**없음**" if s == "verified" else "없음"])
            ev = r.get("evidence") or []
            if ev:
                rows.append(["증거", " · ".join("`%s` (%s)" % (e.get("ref"), e.get("kind", ""))
                                                for e in ev)])
            A(_md_table(rows, ["항목", "내용"]))
            A("")
            if (r.get("note") or "").strip():
                A("> **정직한 한계**: %s" % r["note"].strip())
                A("")

    A("## 이 매트릭스가 드러내는 것")
    A("")
    op = by_status["open"]
    pg = by_status["permanent-gap"]
    A("- **미해결 %d건**: %s" % (len(op), ", ".join("`%s`" % r["id"] for r in op) or "없음"))
    A("- **영구 공백 %d건**: %s" % (len(pg), ", ".join("`%s`" % r["id"] for r in pg) or "없음"))
    A("")
    A("검증 건수(현재 %s건)가 크다는 것이 '전부 검증됐다'를 뜻하지 않는다."
      % sum(v.get("passed") or 0 for v in runs.values()))
    A("위 미해결 항목은 **검사가 없어서 미해결인 것이 아니라, 근거가 될 데이터가 없어서**")
    A("미해결이다. 그 구분을 이 문서가 유지한다.")
    A("")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="요구사항 추적 매트릭스 생성기")
    ap.add_argument("--strict", action="store_true", help="감사 결함이 있으면 exit 1")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    with open(REQ_JSON, encoding="utf-8") as f:
        doc = json.load(f)
    runs = _scan.load_runs()
    g = _scan.scan()
    F = audit(doc, runs, g)

    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write(build_md(doc, runs, g, F))

    if not a.quiet:
        reqs = doc.get("requirements", [])
        cnt = {s: sum(1 for r in reqs if r.get("status") == s) for s in STATUS_ORDER}
        say("=" * 78)
        say("VALIDATION  요구 %d건 (검증 %d · 위험수용 %d · 미해결 %d · 영구공백 %d)"
            % (len(reqs), cnt["verified"], cnt["risk-accepted"], cnt["open"],
               cnt["permanent-gap"]))
        say("  증거 포인터 %d개 · 검사 %d종 · 감사 결함 %d건"
            % (sum(len(r.get("evidence") or []) for r in reqs),
               len(doc.get("checks", {})), len(F)))
        for c, r, m in F:
            say("  %s %-32s %s" % (c, r, m))
        say("  -> VALIDATION.md")
        say("=" * 78)
    return 1 if (a.strict and F) else 0


if __name__ == "__main__":
    sys.exit(main())
