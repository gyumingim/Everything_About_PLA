"""계수 대장 생성기 — 그래프에서 COEFFICIENTS.md 를 **유도한다**.

    python coefficients.py            # 생성 + 요약
    python coefficients.py --strict   # 근거등급 '없음' 이 있으면 exit 1

왜 손으로 쓰지 않는가
---------------------
자매 프로젝트 `tiltrotor/car/COEFFICIENTS.md` 는 **수기 문서**다. 그것을 그대로 이식하면
이 저장소가 이미 겪은 결함(문서가 코드보다 낙관적이 되고, 다음 사람이 코드를 문서 쪽으로
끌어내린다 — `DEFECTS_LOG.md` D-03·D-07)을 새 파일에서 다시 만들 뿐이다.

그래서 이 대장은 **AST 그래프에서 매 실행 재유도한다.** 사람이 관리하는 입력은
코드 안의 **주석**뿐이고, 근거등급은 그 주석에 실제로 있는 표시로만 매긴다.

근거등급 판정 규칙 (이 규칙이 전부다 — 추측하지 않는다)
------------------------------------------------------
| 등급 | 판정 |
|---|---|
| `유도` | 우변에 수치 리터럴이 없다 = 다른 상수에서 유도된다 |
| `없음` | 주석이 아예 없다 |
| `근거없음` | 주석에 "근거없음/근거 없음/임의" 가 있다 |
| `주의` | 주석에 `⚠️` 가 있다 (외삽·스니펫·2차인용·타재료 이식·미실측) |
| `문헌` | 주석에 출처 표시가 있다 (PMC/arXiv/DOI/저자+연도) |
| `규격` | 주석에 표준 표시가 있다 (ASTM/ISO/DIN/VDI/NHTSA/표준) |
| `미분류` | 위 어디에도 안 걸린다 |

**한계를 먼저 밝힌다**: 이 등급은 주석 텍스트의 표시로만 매긴 것이라, `⚠️` 가 약점
경고가 아니라 단순 부연인 경우에도 `주의` 로 내려간다. **보수적 오분류**이고, 반대
방향(약한 근거를 강하게 보이게)으로는 틀리지 않는다.
"""
from __future__ import annotations

import argparse
import ast
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PDG = os.path.join(ROOT, "web", "pdg")
sys.path.insert(0, PDG)

import detect as _detect      # noqa: E402
import scan as _scan          # noqa: E402

OUT_MD = os.path.join(ROOT, "COEFFICIENTS.md")
say = _scan.say

# 등급 판정용 표시. **주석에 실제로 있는 것만** 본다.
_RE_NOBASIS = re.compile(r"근거\s?없음|임의")
_RE_WARN = re.compile(r"⚠")
_RE_STD = re.compile(r"\bASTM\b|\bISO\b|\bDIN\b|\bVDI\b|NHTSA|표준|규격")
_RE_LIT = re.compile(r"PMC\d|arXiv|doi:|10\.\d{4}/|\b(19|20)\d{2}\b|et al")

GRADES = ["없음", "근거없음", "주의", "규격", "문헌", "유도", "미분류"]
GRADE_DESC = {
    "없음": "주석이 없다 — 이 값이 어디서 왔는지 아무도 모른다",
    "근거없음": "주석이 '근거없음/임의'라고 **스스로 밝힌다**",
    "주의": "주석에 ⚠️ 경고가 있다 (외삽·스니펫·2차인용·타재료 이식·미실측)",
    "규격": "표준·규격 근거 (ASTM/ISO/DIN/VDI/NHTSA)",
    "문헌": "논문 출처 (PMC/arXiv/DOI/저자+연도)",
    "유도": "다른 상수에서 유도된다 — 자체 값을 정하지 않는다",
    "미분류": "주석은 있으나 위 어느 표시도 없다",
}


def grade(comment, derived):
    """근거등급. 판정 순서가 곧 보수성이다 — 약한 쪽을 먼저 본다."""
    if derived:
        return "유도"
    if not comment:
        return "없음"
    if _RE_NOBASIS.search(comment):
        return "근거없음"
    if _RE_WARN.search(comment):
        return "주의"
    if _RE_LIT.search(comment):
        return "문헌"
    if _RE_STD.search(comment):
        return "규격"
    return "미분류"


def _num_of(node):
    """수치 Constant 또는 그 단항부호 -> float. 아니면 None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
            and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = _num_of(node.operand)
        if v is not None:
            return -v if isinstance(node.op, ast.USub) else v
    return None


# 이 저장소가 dict 상수 안에 근거를 적는 관용구. 주석이 아니라 **형제 키**다:
#   NET_TENSION_REF = {"value": 29.96, "src": "doi:10.3390/... Table 2 에서 재계산",
#                      "cond": "...", "grade": "파생-검증필요"}
# 이걸 안 보면 출처가 명시된 값이 '주석 없음'으로 분류된다(초판이 그랬다).
_SRC_KEYS = ("src", "source", "출처", "cond", "grade", "std", "ref", "note")


def _sibling_evidence(node):
    """dict 노드의 형제 근거 키들을 한 줄로 합친다. dict 가 아니면 빈 문자열."""
    if not isinstance(node, ast.Dict):
        return ""
    out = []
    for kn, vn in zip(node.keys, node.values):
        if not (isinstance(kn, ast.Constant) and kn.value in _SRC_KEYS):
            continue
        if isinstance(vn, ast.Constant) and isinstance(vn.value, str):
            out.append("%s=%s" % (kn.value, vn.value))
        elif isinstance(vn, ast.JoinedStr) or isinstance(vn, ast.BinOp):
            # 문자열 연결로 쪼개 적은 경우 — 리터럴 조각만 모은다.
            frag = [s.value for s in ast.walk(vn)
                    if isinstance(s, ast.Constant) and isinstance(s.value, str)]
            if frag:
                out.append("%s=%s" % (kn.value, " ".join(frag)))
    return " / ".join(out)


def _ast_leaves(node, path=(), depth=0):
    """**AST 로** dict 안의 수치 잎을 (키경로, 값, 그 잎의 행)으로 뽑는다.

    왜 평가값이 아니라 AST 인가: 잎마다 **자기 줄의 인라인 주석**이 근거다.
    `{"limit": 10.0,  # 계산기 채택 한계 [MPa]` 에서 근거는 그 줄에 있지, 상수 위의
    섹션 헤더(`── 8. 설계 한계 ──`)에 있지 않다. 평가값만 보면 잎의 행을 알 수 없어
    전 잎이 부모의 주석을 상속받고, 등급이 통째로 잘못 매겨진다(초판이 그랬다).

    리스트는 **펼치지 않는다** — `data.MATERIAL` 같은 것은 계수가 아니라 문헌 데이터표다.
    펼치면 대장이 수백 줄이 되고 '설계 계수' 라는 이 문서의 뜻이 사라진다."""
    v = _num_of(node)
    if v is not None:
        return [(path, v, getattr(node, "lineno", 0), "")]
    if isinstance(node, ast.Dict) and depth < 2:
        sib = _sibling_evidence(node)          # 이 dict 의 src/cond/grade 형제 키
        out = []
        for kn, vn in zip(node.keys, node.values):
            if not (isinstance(kn, ast.Constant) and isinstance(kn.value, (str, int))):
                continue
            for (p2, v2, l2, s2) in _ast_leaves(vn, path + (str(kn.value),), depth + 1):
                out.append((p2, v2, l2, s2 or sib))
        return out
    return []


def collect(g):
    """(계수행, 문헌데이터표, 정적평가불가) 세 목록."""
    cmaps = {m: _detect._comment_map(g.modules[m].path) for m in g.modules}
    rows, tables, opaque = [], [], []
    for (m, n) in sorted(g.consts):
        c = g.consts[(m, n)]
        cmap = cmaps.get(m, ({}, {}))
        if not c.resolvable:
            # 정적 평가 불가 = 대개 **계수가 아니다**(`main.BASE = Path(__file__).parent`).
            # 근거없음 목록에 넣으면 "우리 계수의 N %가 근거 없다"는 지표가 오염된다.
            # 숨기지도 않는다 — 별도 절로 낸다.
            opaque.append((m, n, c.line, c.why, (c.expr_src or "")[:48]))
            continue
        v = c.static_value
        if isinstance(v, (list, tuple)):
            tables.append((m, n, len(v), c.line))
            continue
        if isinstance(v, str):
            continue
        derived = not g.has_literal(m, n)
        leaves = _ast_leaves(c._node)
        if not leaves and c.numeric:
            # 우변이 리터럴도 dict 도 아닌 **파생식**(`DESIGN_MASS_KG * G_ACC`).
            # 잎 탐색이 BinOp 를 못 잡으므로 여기서 평가값으로 한 줄 낸다.
            # 이 분기가 없으면 이 저장소에서 가장 중요한 상수(설계하중)가 대장에서
            # 통째로 빠진다 — 초판이 그랬고 `유도` 등급이 0 으로 나와서 드러났다.
            leaves = [((), float(c.static_value), c.line, "")]
        for path, num, ln, sib in leaves:
            # 근거 우선순위: 잎 자신의 줄 주석 -> 형제 src/cond 키 -> 상수 선언 줄 문맥.
            cm = _detect._context_comment(cmap, ln)
            if not cm and sib:
                cm = sib
            if not cm and ln != c.line:
                cm = _detect._context_comment(cmap, c.line)
            rows.append((m, n, ".".join(path), num, cm, grade(cm, derived),
                         ln or c.line, ""))
    return rows, tables, opaque


def _cell(x):
    return str(x).replace("|", "\\|").replace("\n", " ")


def _md_table(rs, head):
    out = ["| " + " | ".join(_cell(h) for h in head) + " |",
           "|" + "|".join(["---"] * len(head)) + "|"]
    for r in rs:
        out.append("| " + " | ".join(_cell(x) for x in r) + " |")
    return "\n".join(out)


def _fmt(v):
    if v is None:
        return "-"
    return ("%.6g" % v) if isinstance(v, float) else str(v)


def _sym(mod, name, key):
    return "%s.%s%s" % (mod, name, ("[%s]" % key) if key else "")


def build_md(g, rows, tables, opaque, reg):
    by_grade = {gr: [r for r in rows if r[5] == gr] for gr in GRADES}
    quant_refs = set()
    for q in reg.get("quantities", []):
        for m in q.get("members", []):
            ref = m if isinstance(m, str) else m.get("ref", "")
            quant_refs.add(ref)

    L, A = [], None
    A = L.append
    A("# 설계 계수 대장")
    A("")
    A("> **이 문서는 캐시다.** `python coefficients.py` 가 `web/*.py` 를 AST 로 읽어 매 실행")
    A("> 재유도한다. 손으로 고치지 마라 — 다음 실행에 덮어써진다. 값을 바꾸려면 코드를,")
    A("> 근거를 바꾸려면 **그 상수의 주석**을 고쳐라.")
    A("")
    A("계수 **%d개** · 문헌 데이터표 **%d개** · 모듈 %d개."
      % (len(rows), len(tables), len(g.modules)))
    A("")
    A("## 근거등급 분포")
    A("")
    A(_md_table([[gr, len(by_grade[gr]), GRADE_DESC[gr]] for gr in GRADES
                 if by_grade[gr]], ["등급", "개수", "뜻"]))
    A("")
    weak = by_grade["없음"] + by_grade["근거없음"]
    A("**근거가 없는 계수 %d개** (등급 `없음` + `근거없음`) = 전체의 %.0f %%."
      % (len(weak), 100.0 * len(weak) / max(1, len(rows))))
    A("주의(⚠️) 까지 합하면 %d개 = %.0f %% 다."
      % (len(weak) + len(by_grade["주의"]),
         100.0 * (len(weak) + len(by_grade["주의"])) / max(1, len(rows))))
    A("")
    A("> 이 비율이 이 프로젝트의 **정직한 충실도 지표**다. 실물 시험이 영구 불가")
    A("> (`req~physical-test~1`)이므로 근거는 문헌·유도·규격뿐이고, 그중 어느 것도")
    A("> 없는 값이 몇 개인지가 곧 설계가 서 있는 땅의 단단함이다.")
    A("")

    A("## ⚠️ 근거 없는 계수 — 먼저 볼 것")
    A("")
    if weak:
        A(_md_table([["`%s`" % _sym(m, n, k), _fmt(v), gr,
                      ("`web/%s.py:%d`" % (m, ln)), (cm or "*(주석 없음)*")[:70]]
                     for (m, n, k, v, cm, gr, ln, _w) in sorted(weak)],
                    ["심볼", "값", "등급", "위치", "주석"]))
    else:
        A("없음.")
    A("")
    A("이 목록을 줄이는 방법은 두 가지뿐이다: **출처를 찾아 주석에 적거나**,")
    A("**다른 상수에서 유도되게 바꾸거나.** 값만 바꾸는 것은 등급을 올리지 못한다.")
    A("")

    A("## 모듈별 전체 대장")
    A("")
    for m in sorted(g.modules):
        rs = [r for r in rows if r[0] == m]
        if not rs:
            continue
        A("### `web/%s.py` (%d개)" % (m, len(rs)))
        A("")
        A(_md_table([[("`%s`" % _sym(mm, n, k)) + (" 🔒" if _sym(mm, n, "") in quant_refs
                                                   or ("%s.%s" % (mm, n)) in quant_refs else ""),
                      _fmt(v), gr, ln, (cm or "")[:66]]
                     for (mm, n, k, v, cm, gr, ln, _w) in sorted(rs)],
                    ["심볼", "값", "근거등급", "행", "주석"]))
        A("")
    A("🔒 = `web/pdg/registry.json` 의 등가클래스에 등재돼 **PDG 게이트 G1/G2/G3 이 감시**하는 값.")
    A("")

    A("## 문헌 데이터표 (계수가 아니다)")
    A("")
    A("아래는 설계 계수가 아니라 **문헌에서 옮긴 관측 데이터표**다. 계수 대장에서 분리한다 —")
    A("펼치면 수백 줄이 되고 '무엇이 설계 입력인가'가 묻힌다.")
    A("")
    A(_md_table([["`%s.%s`" % (m, n), "%d행" % k, "`web/%s.py:%d`" % (m, ln)]
                 for (m, n, k, ln) in sorted(tables)], ["심볼", "규모", "위치"]))
    A("")

    A("## 정적 평가 불가 (계수가 아닌 것으로 판정)")
    A("")
    A("AST 정적 평가기가 값을 못 푼 모듈수준 상수다. 대부분 **경로·객체**라 설계 계수가")
    A("아니다 — 근거등급 통계에서 빼되 **숨기지는 않는다.** 여기 진짜 수치가 나타나면")
    A("그것은 평가기가 못 접는 표현식을 쓴 것이므로 상수 쪽을 단순화해야 한다.")
    A("")
    if opaque:
        A(_md_table([["`%s.%s`" % (m, n), "`web/%s.py:%d`" % (m, ln), why, "`%s`" % src]
                     for (m, n, ln, why, src) in sorted(opaque)],
                    ["심볼", "위치", "사유", "우변"]))
    else:
        A("없음.")
    A("")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="계수 대장 생성기")
    ap.add_argument("--strict", action="store_true",
                    help="근거등급 '없음' 이 하나라도 있으면 exit 1")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)

    g = _scan.scan()
    reg = _scan.load_registry()
    rows, tables, opaque = collect(g)
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write(build_md(g, rows, tables, opaque, reg))

    by = {gr: sum(1 for r in rows if r[5] == gr) for gr in GRADES}
    if not a.quiet:
        say("=" * 78)
        say("COEFFICIENTS  계수 %d개 · 문헌 데이터표 %d개" % (len(rows), len(tables)))
        say("  " + " · ".join("%s %d" % (gr, by[gr]) for gr in GRADES if by[gr]))
        weak = by["없음"] + by["근거없음"]
        say("  근거 없음 %d개 (%.0f%%) · 주의 포함 %d개 (%.0f%%)"
            % (weak, 100.0 * weak / max(1, len(rows)),
               weak + by["주의"], 100.0 * (weak + by["주의"]) / max(1, len(rows))))
        say("  -> COEFFICIENTS.md")
        say("=" * 78)
    return 1 if (a.strict and by["없음"]) else 0


if __name__ == "__main__":
    sys.exit(main())
