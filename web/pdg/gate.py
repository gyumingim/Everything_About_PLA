"""설계 그래프 게이트 G1~G8 -> PDG.md + outputs/pdg_report.json.

    python web/pdg/gate.py                    # 래칫 판정(기준선 이하면 exit 0)
    python web/pdg/gate.py --strict           # 위반 0 을 요구(하나라도 있으면 exit 1)
    python web/pdg/gate.py --set-baseline     # 현 실측치를 registry.json 기준선에 박는다
    python web/pdg/gate.py --verify-determinism

무엇을 세어 무엇과 비교하는가
-----------------------------
| G1 | registry 각 물리량 클래스의 선언 사이트 수      | == 1  (exempt_reason 시 면제) |
| G2 | 같은 클래스 멤버의 distinct 정적값 수           | == 1                          |
| G3 | registry retired 값의 **코드** 스코프 한정 히트 | == 0                          |
| G4 | checks==[] AND status=="verified" 인 REQ 수    | == 0                          |
| G5 | 검사 1종에 매달린 REQ 수가 상한을 넘는 검사 수 | == 0 (상한 8)                 |
| G6 | 미실행 검사에 의존하는 verified REQ 수         | == 0                          |
| G7 | **.py** 주석·문자열 인용값 vs 정적값 불일치     | == 0                          |
| G8 | **.md** 문서 인용값·폐기값·fact앵커 불일치      | == 0                          |

G8 이 왜 이 저장소에 필요한가 (실측 근거)
-----------------------------------------
이 저장소는 **문서가 산출물**이다. 그리고 실제로 문서에서 결함이 났다:
- `docs/05 §4` 가 `E = 2000 MPa`(구버전 근사)로 손계산을 싣고 있었다. 압축 실측
  1370.2 로 고치니 필요 단면이 8.42 -> **9.55 mm** — 옛 값이 12 % 과소평가였고
  **비보수 방향**이었다(사람이 타는 설계다).
- 검증 건수가 코드와 문서 **4곳**에서 갈렸다(2026-08-13 인수인계 §13-3).
G7 은 `.py` 안만 본다. 문서를 보지 않으면 이 저장소의 주된 결함 통로가 무감시로 남는다.

래칫(ratchet)
-------------
전부 0 을 당장 요구하면 이 게이트는 첫날 꺼진다. 그래서 기본은 **기준선 대비**다:
`위반수 <= baseline` 이면 WARN(exit 0), `> baseline` 이면 FAIL(exit 1). 기준선은
registry.json 의 `baseline` 에 실측으로 박혀 있고 **내리는 방향으로만** 갱신한다.
`--strict` 에서만 0 을 요구한다.

자기감사
--------
이 계층은 fastapi/numpy/scipy 를 임포트하면 존재 이유의 절반을 잃는다(무거운 의존이
깨져도 살아야 한다). 그래서 매 실행 끝에 sys.modules 를 직접 확인해 보고서에 적는다
— 규칙을 말로만 두지 않는다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import namedtuple

try:
    from . import detect as _detect
    from . import scan as _scan
except ImportError:                       # 단독 실행(python web/pdg/gate.py)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import detect as _detect
    import scan as _scan

ROOT, say = _scan.ROOT, _scan.say
HERE = _scan.HERE
REPORT_JSON = os.path.join(_scan.OUT_DIR, "pdg_report.json")
GRAPH_JSON = os.path.join(_scan.OUT_DIR, "graph.json")
REPORT_MD = os.path.join(ROOT, "PDG.md")
REGISTRY = os.path.join(HERE, "registry.json")

REQ_PER_CHECK_CAP = 8                 # G5 상한
GATE_IDS = ("G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9",
             "G10")
GATE_DESC = {
    "G1": "물리량 1개 = 선언 1곳 (초과 선언 사이트 수)",
    "G2": "같은 물리량 = 같은 값 (canonical 과 갈린 멤버 수)",
    "G3": "폐기값이 코드에 남아 있지 않다",
    "G4": "verified REQ 는 검사를 가진다",
    "G5": "검사 1종에 REQ 가 몰리지 않는다 (<=%d)" % REQ_PER_CHECK_CAP,
    "G6": "verified REQ 의 검사는 이번 런에서 실행됐다",
    "G7": ".py 산문이 인용한 값 = 실제 값",
    "G8": ".md 문서가 인용한 값 = 실제 값 (심볼·폐기값·fact앵커)",
    "G9": "같은 규칙이 여러 함수에 반복되지 않는다 (미수용 반복 수)",
    "G10": "생산된 경고가 소비된다 (미수용 버림 수)",
}

Finding = namedtuple("Finding", "gate severity file line symbol observed expected msg")


def _rel(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


def _fmt(v):
    if v is None:
        return "-"
    if isinstance(v, float):
        return ("%.6g" % v)
    return str(v)


# ==================================================== registry 멤버 해석
MemberVal = namedtuple("MemberVal", "ref mod name key scale note const value ok why")


def _member_spec(m):
    if isinstance(m, str):
        return {"ref": m}
    return dict(m)


def resolve_member(g, m):
    """registry 멤버 1건 -> 실제 선언(const) 과 정규화된 정적값.

    `key` 로 dict 상수 안의 항목을 지목할 수 있다(예: `data.CREEP` 의 `"limit"`).
    `scale` 은 단위가 다른 선언을 같은 클래스로 묶을 때만 쓴다(m -> mm 은 1000)."""
    spec = _member_spec(m)
    ref = spec.get("ref", "")
    mod, _, name = ref.partition(".")
    key = spec.get("key")
    scale = float(spec.get("scale", 1.0))
    c = g.consts.get((mod, name)) or g.module_names.get((mod, name))
    if c is None:
        return MemberVal(ref, mod, name, key, scale, spec.get("note", ""), None,
                         None, False, "선언 없음")
    if not c.resolvable:
        return MemberVal(ref, mod, name, key, scale, spec.get("note", ""), c,
                         None, False, c.why)
    raw = c.static_value
    if key is not None:
        if not isinstance(raw, dict) or key not in raw:
            return MemberVal(ref, mod, name, key, scale, spec.get("note", ""), c,
                             None, False, "키 '%s' 없음" % key)
        raw = raw[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return MemberVal(ref, mod, name, key, scale, spec.get("note", ""), c,
                         None, False, "비수치:%s" % type(raw).__name__)
    return MemberVal(ref, mod, name, key, scale, spec.get("note", ""), c,
                     float(raw) * scale, True, "")


# =========================================================== REQ 그래프 유도
def req_edges(doc):
    """verifies(req->check) 엣지. checks[] 와 result_probe.check 의 합집합."""
    edges = []
    for r in doc.get("requirements", []):
        rid = r.get("id")
        cks = list(r.get("checks") or [])
        rp = (r.get("result_probe") or {}).get("check")
        if rp and rp not in cks:
            cks.append(rp)
        for c in cks:
            edges.append((rid, c))
    return edges


def evidence_edges(g, doc):
    """evidences(req -> const|module|artifact). '경로::심볼' 을 파싱해 종류를 판정."""
    edges = []
    for r in doc.get("requirements", []):
        rid = r.get("id")
        for ev in (r.get("evidence") or []):
            ref = ev.get("ref", "")
            path, _, sym = ref.partition("::")
            mod = None
            if path.startswith("web/") and path.endswith(".py"):
                mod = os.path.basename(path)[:-3]
            if mod and sym and (mod, sym) in g.consts:
                kind, tgt = "const", "%s.%s" % (mod, sym)
            elif mod:
                kind, tgt = "module", (mod if not sym else "%s::%s" % (mod, sym))
            else:
                kind, tgt = "artifact", path
            edges.append((rid, kind, tgt, ev.get("kind", "")))
    return edges


def broken_evidence(doc):
    """증거 포인터가 실재하는 파일을 가리키는가. 파손 = 근거가 사라진 REQ."""
    bad = []
    for r in doc.get("requirements", []):
        for ev in (r.get("evidence") or []):
            path, _, _sym = ev.get("ref", "").partition("::")
            if not path:
                continue
            if not os.path.exists(os.path.join(ROOT, path)):
                bad.append((r.get("id"), ev.get("ref")))
    return bad


def check_ran(runs, key):
    """이번 런에서 그 검사가 **실제로 돌아 판정을 냈는가**.

    핵심: 정지(timeout)·크래시·스킵은 전부 '미실행'이다. 정지한 프로세스는 시간도
    결과도 남기지 않아 사후 게이트가 원리적으로 발화할 수 없다 — 그래서 '기록 없음'을
    통과로 보지 않는다."""
    m = runs.get(key)
    if not isinstance(m, dict):
        return False, "기록 없음"
    if m.get("skipped"):
        return False, "스킵(%s)" % m.get("skipped")
    if m.get("timed_out"):
        return False, "타임아웃 %ss" % m.get("timeout_s")
    res = m.get("result")
    if res in ("PASS", "PASS*"):
        return True, res
    return False, str(res)


# ================================================================ fact 유도
def derive_facts(g, reg, runs):
    """`registry.json` 의 `facts[]` -> {이름: (값문자열, 출처)}.

    출처 문법
    ---------
      const:mod.SYM[#key]   정적 그래프에서 읽는다
      run:<check>.<field>   validation_runs.json 에서 읽는다(실행 기록)
      sum:a+b+c             다른 fact 들의 합

    **왜 fact 를 문서에 직접 쓰지 않고 앵커로 두는가**: 문서에 박힌 숫자는 반드시
    스테일해진다. 앵커(`<!-- pdg:fact NAME -->값<!-- /pdg -->`)로 두면 게이트가 매
    실행 대조하고, `regen.py` 가 자동 갱신한다. 검증 건수 4곳 불일치가 정확히 이
    메커니즘이 없어서 생겼다."""
    out = {}
    pending = list(reg.get("facts", []))
    for _round in range(4):                     # sum 은 다른 fact 에 의존 -> 몇 바퀴
        rest = []
        for f in pending:
            name, src = f.get("name"), f.get("source", "")
            fmt = f.get("fmt")
            val = None
            if src.startswith("const:"):
                ref = src[6:]
                ref, _, key = ref.partition("#")
                mod, _, sym = ref.partition(".")
                mv = resolve_member(g, {"ref": "%s.%s" % (mod, sym),
                                        "key": key or None})
                val = mv.value if mv.ok else None
            elif src.startswith("run:"):
                ck, _, field = src[4:].rpartition(".")
                rec = runs.get(ck)
                val = rec.get(field) if isinstance(rec, dict) else None
            elif src.startswith("sum:"):
                parts = [p.strip() for p in src[4:].split("+") if p.strip()]
                if all(p in out for p in parts):
                    try:
                        val = sum(float(out[p][0]) for p in parts)
                    except (TypeError, ValueError):
                        val = None
                else:
                    rest.append(f)
                    continue
            if val is None:
                out[name] = (None, src)
                continue
            if fmt:
                txt = fmt % val
            elif isinstance(val, float) and float(val).is_integer():
                txt = str(int(val))
            else:
                txt = str(val)
            out[name] = (txt, src)
        pending = rest
        if not pending:
            break
    for f in pending:                            # 순환/미해결
        out[f.get("name")] = (None, f.get("source", ""))
    return out


# ================================================================== 게이트
def gate(g, reg, baseline, strict=False, runs=None, doc=None, quotes=None, dochits=None):
    """전 게이트 실행 -> (findings, exit_code, counts, verdict, detail).

    findings 는 위반 '사이트' 단위이고, 래칫 판정은 게이트별 '계수 대상' 단위다.
    둘을 섞지 않으려고 계수는 Finding.observed 가 아니라 counts 로 따로 돌려준다."""
    doc = doc if doc is not None else _scan.load_reqs()
    runs = runs if runs is not None else _scan.load_runs()
    F, counts, detail = [], {}, {}
    qs = reg.get("quantities", [])

    # ---- G1 : 물리량 1개 = 선언 1곳 -----------------------------------------
    # 계수 단위는 **초과 선언 사이트**다(클래스가 아니라). 그래야 중복 하나를 지울
    # 때마다 래칫이 내려간다 — 클래스 단위로 세면 4선언을 3선언으로 줄여도 숫자가
    # 그대로라 개선이 보상받지 못한다.
    bad, g1d = 0, []
    for q in qs:
        canon = q.get("canonical")
        ct = tuple(canon.split(".", 1)) if canon else None
        mvs = [resolve_member(g, m) for m in q.get("members", [])]
        present = [mv for mv in mvs if mv.const is not None]
        # 별칭(canonical 을 전이적으로 참조하고 자체 리터럴이 없다)은 선언이 아니다.
        sites, aliases = [], []
        for mv in present:
            if mv.ref != canon and ct and g.references(mv.mod, mv.name, ct) \
                    and not g.has_literal(mv.mod, mv.name):
                aliases.append(mv)
            else:
                sites.append(mv)
        # 인자 기본값 선언(arg_default)은 const 노드가 아니라 사이트로만 잡힌다.
        extra = []
        for spec in q.get("arg_default_sites", []):
            extra.append(spec)
        exempt = q.get("exempt_reason")
        n_decl = len(sites) + len(extra)
        g1d.append({"name": q["name"], "declarations": n_decl,
                    "aliases": [mv.ref for mv in aliases],
                    "arg_defaults": extra,
                    "missing": [mv.ref for mv in mvs if mv.const is None],
                    "exempt": exempt, "ok": n_decl <= 1 or bool(exempt)})
        if n_decl <= 1 or exempt:
            continue
        for mv in sites:
            if mv.ref == canon:
                continue
            bad += 1
            F.append(Finding(
                "G1", "", _rel(g.modules[mv.mod].path), mv.const.line,
                mv.ref, "%d선언" % n_decl, "1선언(canonical %s)" % canon,
                "물리량 '%s' 중복 선언. %s" % (q["name"], mv.note or
                                             "canonical 을 import/유도하라")))
        for spec in extra:
            bad += 1
            F.append(Finding(
                "G1", "", spec.get("file", "?"), spec.get("line", 0),
                spec.get("symbol", "?"), "인자 기본값", "canonical %s 유도" % canon,
                "물리량 '%s' 가 인자 기본값으로 재선언됐다" % q["name"]))
    counts["G1"], detail["G1"] = bad, g1d

    # ---- G2 : 같은 물리량 = 같은 값 -----------------------------------------
    bad, g2d = 0, []
    for q in qs:
        mvs = [resolve_member(g, m) for m in q.get("members", [])]
        vals = [mv for mv in mvs if mv.ok]
        distinct = sorted({round(mv.value, 9) for mv in vals})
        unresolved = [mv for mv in mvs if not mv.ok]
        g2d.append({"name": q["name"], "distinct": distinct,
                    "unresolved": [[mv.ref, mv.why] for mv in unresolved]})
        # **정적 평가 불가 멤버는 위반이다**(D-52). `X = canonical × 미지함수()`
        # 는 G1 이 별칭으로 봐주고(전이 참조 + 리터럴 없음) 여기서도 값을 못
        # 재 조용히 빠졌다 — 어느 게이트도 2배 갈림을 못 잡는 구멍이었다.
        # 등재된 물리량의 멤버는 **값 일치를 증명할 수 있어야** 등재 자격이 있다.
        # **표준(canonical) 자신은 예외** — 튜플·딕트 컨테이너가 표준인 물리량
        # (YIELD_RANGE·LAYOUT_MIN)은 컨테이너에 '값'이 없는 것이 정상이다.
        # 갈릴 수 있는 것은 **비표준 멤버**뿐이다.
        if not q.get("exempt_reason"):
            for mv in (m for m in unresolved if m.ref != q.get("canonical")):
                bad += 1
                F.append(Finding(
                    "G2", "", mv.ref, 0, mv.ref, "정적 평가 불가",
                    "%s 와 일치 증명" % q.get("canonical"),
                    "물리량 '%s' 멤버를 정적으로 못 잰다 (%s) — 일치를 증명할 "
                    "수 없으면 등재 자격이 없다" % (q["name"], mv.why or "?")))
        if len(distinct) <= 1 or q.get("exempt_reason"):
            continue
        canon = q.get("canonical")
        cv = next((mv.value for mv in vals if mv.ref == canon), None)
        for mv in vals:
            if cv is not None and abs(mv.value - cv) < 1e-9:
                continue
            bad += 1
            F.append(Finding(
                "G2", "", _rel(g.modules[mv.mod].path), mv.const.line, mv.ref,
                _fmt(mv.value), "%s (= %s)" % (_fmt(cv), canon),
                "물리량 '%s' 값 불일치 [%s]. %s" % (q["name"], q.get("unit", ""),
                                                  mv.note or "")))
    counts["G2"], detail["G2"] = bad, g2d

    # ---- G3 : 폐기값이 코드에 남아 있지 않다 --------------------------------
    bad, g3d = 0, []
    for q in qs:
        for rt in q.get("retired", []):
            v = rt.get("value")
            hits = g.literal_sites(v) if isinstance(v, (int, float)) else []
            g3d.append({"name": q["name"], "value": v, "hits": len(hits),
                        "retired_on": rt.get("retired_on"), "why": rt.get("why", "")})
            bad += len(hits)
            for s in hits:
                F.append(Finding(
                    "G3", "", s.file, s.line, s.symbol, _fmt(s.literal),
                    "부재(폐기 %s)" % rt.get("retired_on"),
                    "'%s' 폐기값 잔존: %s" % (q["name"], rt.get("why", "")[:90])))
    counts["G3"], detail["G3"] = bad, g3d

    # ---- G4 : verified REQ 는 검사를 가진다 ---------------------------------
    bad, g4d = 0, []
    for r in doc.get("requirements", []):
        cks = list(r.get("checks") or [])
        if cks or r.get("status") != "verified":
            continue
        bad += 1
        g4d.append(r.get("id"))
        F.append(Finding("G4", "", "requirements.json", 0, r.get("id"),
                         "checks=[] status=verified", "checks>=1",
                         "검증됐다고 표시했는데 그것을 재현할 검사가 없다: %s"
                         % (r.get("statement", "")[:70])))
    counts["G4"], detail["G4"] = bad, g4d

    # ---- G5 : 검사 1종에 REQ 가 몰리지 않는다 -------------------------------
    load = {}
    for rid, ck in req_edges(doc):
        load.setdefault(ck, []).append(rid)
    over = sorted([c for c in load if len(load[c]) > REQ_PER_CHECK_CAP])
    for c in over:
        F.append(Finding("G5", "", "requirements.json", 0, c, "%d REQ" % len(load[c]),
                         "<=%d REQ" % REQ_PER_CHECK_CAP,
                         "검사 1종이 REQ %d건의 유일한 근거다 — 그 검사가 죽으면 %d건이 "
                         "한꺼번에 근거를 잃는다" % (len(load[c]), len(load[c]))))
    counts["G5"] = len(over)
    detail["G5"] = {c: len(load[c]) for c in sorted(load)}

    # ---- G7 : .py 산문이 인용한 값 = 실제 값 --------------------------------
    quotes = quotes if quotes is not None else _detect.prose_quotes(g=g)
    for x in quotes:
        F.append(Finding("G7", "", x.file, x.line, x.quoted_ref, _fmt(x.quoted),
                         _fmt(x.actual), "[%s] 산문이 옛 값을 인용한다: %s"
                         % (x.kind, x.text[:80])))
    counts["G7"] = len(quotes)
    detail["G7"] = [{"file": x.file, "line": x.line, "ref": x.quoted_ref,
                     "quoted": x.quoted, "actual": x.actual} for x in quotes]

    # ---- G8 : .md 문서가 인용한 값 = 실제 값 --------------------------------
    dochits = dochits if dochits is not None else []
    for x in dochits:
        F.append(Finding("G8", "", x.file, x.line, x.ref, _fmt(x.quoted),
                         _fmt(x.actual), "[%s] %s" % (x.kind, x.text[:88])))
    counts["G8"] = len(dochits)
    detail["G8"] = [{"file": x.file, "line": x.line, "kind": x.kind, "ref": x.ref,
                     "quoted": x.quoted, "actual": x.actual} for x in dochits]

    # ---- G9 : 같은 규칙이 여러 함수에 반복되지 않는다 -----------------------
    # **G1 의 사각을 메운다.** G1 은 등록된 물리량만 지키므로 "G1 PASS 0건"은
    # 사실 *"등록된 것에 대해서는 성립"* 이다 — 등록을 잊으면 몇 곳에 흩어져
    # 있든 조용하다. 실제로 `3.0*X["hole"]`(e/D, 표준 선언이 이미 있는데 6곳
    # 재선언)과 밀도 `1.24`(11곳, 세 가지 단위 규약)가 그렇게 살아남았다.
    #
    # 그래서 **등록을 기다리지 않고 반복 자체를 찾는다.** 순수 산술(2π, 반지름×2)은
    # 반복이 정상이므로 registry 의 `accepted_repeats` 에 **이유와 함께** 등재해
    # 면제한다 — 면제에 이유를 요구하는 것이 이 게이트의 핵심이다.
    acc = {a["rule"]: a for a in reg.get("accepted_repeats", [])}
    rules = _detect.repeated_rules(src_dir=_scan.SRC_DIR_DEFAULT,
                                   roots=[_scan.ROOT])
    g9 = [r for r in rules if r["rule"] not in acc]
    for r in g9:
        f0, fn0, ln0 = r["sites"][0]
        F.append(Finding("G9", "", f0, ln0, r["rule"], "%d함수/%d곳"
                         % (r["n_funcs"], r["n_sites"]), "1곳",
                         "같은 규칙이 %s 에 반복 — 표준 선언으로 모으거나 "
                         "accepted_repeats 에 이유를 적어라"
                         % " · ".join("%s:%s()" % (a, b)
                                      for a, b, _ in r["sites"][:3])))
    counts["G9"] = len(g9)
    detail["G9"] = {"unaccepted": g9,
                    "accepted": [{"rule": k, "why": v.get("why", "")}
                                 for k, v in sorted(acc.items())],
                    "scanned_rules": len(rules)}

    # ---- G10 : 생산된 경고가 소비되는가 ------------------------------------
    # D-38 이 크리프 경고가 **만들어지고 버려지는** 것을 잡았다. 세어 보니
    # `parts.py`·`main.py` 는 `["warn"]` 을 한 번도 안 읽으면서 경고 생산자를
    # 열넷 부르고 있었다 — 실재 버림 **11건**.
    #
    # **선언만 하고 안 쓰는 것(D-21·D-29)보다 나쁘다.** 경고 기구가 코드에
    # 있으니 있다고 믿게 되는데 실제로는 아무 데도 도달하지 않는다.
    #
    # 루프 내부처럼 버리는 것이 옳은 자리가 있다 — `accepted_warn_drops` 에
    # **이유와 함께** 등재해 면제한다(G9 와 같은 규율).
    accw = {a["at"]: a for a in reg.get("accepted_warn_drops", [])}
    wc = _detect.warn_consumption(src_dir=_scan.SRC_DIR_DEFAULT,
                                  roots=[_scan.ROOT])
    g10 = []
    for d in wc["dropped"]:
        key = "%s:%s->%s" % (d["file"], d["func"], d["callee"])
        if key in accw:
            continue
        g10.append(dict(d, key=key))
        F.append(Finding("G10", "", d["file"], d["line"], d["callee"],
                         "버림", "소비/전파",
                         "%s() 가 %s() 의 경고를 버린다 — %s"
                         % (d["func"], d["callee"], d["why"])))
    counts["G10"] = len(g10)
    detail["G10"] = {"dropped": g10, "n_calls": wc["n_calls"],
                     "producers": sorted(wc["producers"]),
                     "accepted": [{"at": k, "why": v.get("why", "")}
                                  for k, v in sorted(accw.items())]}

    # ---- G6 : verified REQ 의 검사는 이번 런에서 실행됐다 -------------------
    # **G6 을 마지막에 두는 이유(순환 차단)**: `gate:pdg` 자신이 여러 REQ 의 검사다.
    # 그것을 실행기록 파일에서 읽으면 "게이트가 자기 판정을 기다리는" 순환이 된다
    # (실제로 첫 도입 때 자기충족 FAIL 이 났다). 그래서 **G6 을 뺀 나머지 게이트의
    # 결과로 이 런의 `gate:pdg` 판정을 먼저 확정**하고, G6 은 그것을 입력으로 쓴다.
    # 자기충족이 아니다 — G1~G5·G7·G8 중 하나라도 깨지면 self_pass 가 False 가 되고
    # G6 이 그 사실을 REQ 쪽에서 다시 잡는다.
    _non_g6 = [gid for gid in GATE_IDS if gid != "G6"]
    self_pass = all((counts.get(gid, 0) == 0) if strict
                    else (counts.get(gid, 0) <= int(baseline.get(gid, 0)))
                    for gid in _non_g6)
    runs = dict(runs)
    runs.setdefault("gate:pdg", {
        "desc": "이 런의 자기판정 (G6 제외 전 게이트)",
        "result": "PASS" if self_pass else "FAIL", "self_recorded": True})

    bad, g6d = 0, []
    status = {r.get("id"): r.get("status") for r in doc.get("requirements", [])}
    seen = set()
    for rid, ck in req_edges(doc):
        if status.get(rid) != "verified":
            continue
        ok, why = check_ran(runs, ck)
        if ok or (rid, ck) in seen:
            continue
        seen.add((rid, ck))
        bad += 1
        g6d.append({"req": rid, "check": ck, "why": why})
        F.append(Finding("G6", "", "outputs/validation_runs.json", 0, rid,
                         "%s: %s" % (ck, why), "PASS/PASS*",
                         "verified REQ 가 **이번 런에서 판정되지 않은** 검사에 매달려 있다"))
    counts["G6"], detail["G6"] = bad, g6d

    # ---- 래칫 판정 -----------------------------------------------------------
    verdict, fail = {}, False
    for gid in GATE_IDS:
        n = counts.get(gid, 0)
        base = int(baseline.get(gid, 0))
        if strict:
            v = "PASS" if n == 0 else "FAIL"
        elif n > base:
            v = "FAIL"
        elif n == 0:
            v = "PASS"
        else:
            v = "WARN"
        verdict[gid] = {"count": n, "baseline": base, "verdict": v}
        fail = fail or (v == "FAIL")

    F = [f._replace(severity=verdict[f.gate]["verdict"]) for f in F]
    return F, (1 if fail else 0), counts, verdict, detail


# =================================================================== 보고서
def self_audit():
    """이 계층이 무거운 패키지를 임포트하지 않았음을 **실행 중에** 확인한다."""
    loaded = sorted(m for m in _scan.FORBIDDEN_IMPORTS if m in sys.modules)
    return {"forbidden_loaded": loaded, "clean": not loaded}


def build_report(g, reg, doc, runs, man, facts, F, counts, verdict, detail, seconds):
    cov = g.coverage()
    ck_names = set(doc.get("checks", {}))
    for r in doc.get("requirements", []):
        rp = (r.get("result_probe") or {}).get("check")
        if rp:
            ck_names.add(rp)
    ev = evidence_edges(g, doc)
    qs = reg.get("quantities", [])
    rep = {
        "_note": "derived cache - regenerated every run; NOT a source of truth",
        "generator": "web/pdg/gate.py",
        "registry": _rel(REGISTRY),
        "nodes": {
            "const": len(g.consts), "module": len(g.modules),
            "req": len(doc.get("requirements", [])), "check": len(ck_names),
            "artifact_manifest": len(man.get("artifacts", {})),
            "artifact_on_disk": _scan.outputs_files(),
            "quantity": len(qs), "doc": len(_scan.doc_files()),
            "fact": len(facts),
        },
        "edges": {
            "defines": len(g.consts),
            "member_of": sum(len(q.get("members", [])) for q in qs),
            "retires": sum(len(q.get("retired", [])) for q in qs),
            "verifies": len(req_edges(doc)), "evidences": len(ev),
            "ran": sum(1 for c in ck_names if c in runs),
        },
        "coverage": {k: (round(v, 4) if isinstance(v, float) else v)
                     for k, v in cov.items()},
        "timing": {"parse_s": round(g.parse_seconds, 4),
                   "eval_s": round(g.eval_seconds, 4),
                   "total_s": round(seconds, 4)},
        "self_audit": self_audit(),
        "gates": {k: dict(verdict[k], desc=GATE_DESC[k]) for k in GATE_IDS},
        "violations_total": sum(counts.values()),
        "broken_evidence": broken_evidence(doc),
        "facts": {k: {"value": v[0], "source": v[1]} for k, v in sorted(facts.items())},
        "findings": [f._asdict() for f in F],
        "detail": detail,
    }
    # content_sha256 = **벽시계를 제외한 전량**의 해시. 이게 있어야 '캐시를 지우고
    # 재실행해도 같은 결과'를 바이트로 증명할 수 있다. timing 은 원리적으로 재현
    # 불가능하므로 해시 밖에 두고, 그 사실 자체를 문서에 적는다.
    rep["content_sha256"] = content_hash(rep)
    return rep


def content_hash(rep):
    body = {k: v for k, v in rep.items() if k not in ("timing", "content_sha256")}
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True)
                          .encode("utf-8")).hexdigest()


def _cell(x):
    """마크다운 표 셀. `|` 를 반드시 이스케이프한다 — 안 하면 'req→const|module'
    같은 정직한 라벨 하나가 표 전체를 어긋나게 만든다."""
    return str(x).replace("|", "\\|").replace("\n", " ")


def _md_table(rows, head):
    out = ["| " + " | ".join(_cell(h) for h in head) + " |",
           "|" + "|".join(["---"] * len(head)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(_cell(x) for x in r) + " |")
    return "\n".join(out)


def write_md(rep, F, reg, g, cands):
    """PDG.md. **시각을 넣지 않는다** — 입력이 같으면 바이트까지 같아야
    '캐시가 진실원천이 아니다'를 재실행으로 증명할 수 있다."""
    L = []
    A = L.append
    A("# 설계 파라미터 의존그래프 (PDG) — 게이트 보고서")
    A("")
    A("> 이 문서와 `outputs/pdg_report.json` 은 **캐시다**. 매 실행 `web/*.py` 를 AST 로")
    A("> 다시 읽어 전량 재유도하며, 사람이 손으로 관리하는 입력은")
    A("> `web/pdg/registry.json`(무엇이 같은 물리량인가) 하나뿐이다.")
    A("> 생성: `python web/pdg/gate.py`")
    A("")
    n, e, c, t = rep["nodes"], rep["edges"], rep["coverage"], rep["timing"]
    A("## 그래프 규모")
    A("")
    A(_md_table([
        ["const (모듈수준 UPPER 대입)", n["const"], "defines (module→const)", e["defines"]],
        ["module (web/*.py, 테스트 제외)", n["module"], "member_of (const→quantity)", e["member_of"]],
        ["req (requirements.json)", n["req"], "retires (quantity→폐기값)", e["retires"]],
        ["check (checks + result_probe)", n["check"], "verifies (req→check)", e["verifies"]],
        ["quantity (registry 등가클래스)", n["quantity"], "evidences (req→const|module|artifact)", e["evidences"]],
        ["doc (스캔한 .md)", n["doc"], "ran (check→validation_runs)", e["ran"]],
        ["fact (문서 앵커 유도값)", n["fact"], "artifact (매니페스트 / 실재)",
         "%d / %d" % (n["artifact_manifest"], n["artifact_on_disk"])],
    ], ["노드", "수", "엣지", "수"]))
    A("")
    A("정적평가 커버리지 **%.1f%%** (%d/%d) — `ast.literal_eval` 단독 %.1f%% 대비 "
      "+%.1f%%p. 그중 수치 스칼라 %d개."
      % (c["pct"], c["resolvable"], c["n"], c["literal_pct"],
         c["pct"] - c["literal_pct"], c["numeric"]))
    A("")
    A("실행 %.3fs (파싱 %.3fs + 평가 %.3fs). 무거운 패키지 임포트: **%s** — "
      "fastapi·numpy·scipy 가 깨져도 이 게이트는 돈다."
      % (t["total_s"], t["parse_s"], t["eval_s"],
         ", ".join(rep["self_audit"]["forbidden_loaded"]) or "0개"))
    A("")
    A("`content_sha256` = `%s`" % rep["content_sha256"])
    A("")
    A("이 문서에서 **벽시계(위 실행시간 줄)를 뺀 전량**이 저 해시로 잠겨 있다. 캐시를")
    A("지우고 다시 돌리면 해시가 같아야 한다 — 그것이 '이 문서는 진실원천이 아니라")
    A("유도 결과'라는 주장의 증명이다. `gate.py --verify-determinism` 이 매번 확인한다.")
    A("")
    A("## 게이트 판정 (래칫: 위반 <= 기준선이면 WARN, 초과하면 FAIL)")
    A("")
    rows = []
    for gid in GATE_IDS:
        v = rep["gates"][gid]
        mark = {"PASS": "PASS", "WARN": "WARN", "FAIL": "**FAIL**"}[v["verdict"]]
        rows.append([gid, GATE_DESC[gid], v["count"], v["baseline"], mark])
    A(_md_table(rows, ["#", "무엇을 세는가", "위반", "기준선", "판정"]))
    A("")
    A("총 위반 **%d건**. `--strict` 는 전 게이트 0 을 요구한다." % rep["violations_total"])
    A("")

    A("## 유도값 앵커 (fact)")
    A("")
    A("문서에 박힌 숫자는 반드시 스테일해진다. `<!-- pdg:fact NAME -->값<!-- /pdg -->`")
    A("앵커로 두면 이 게이트가 매 실행 대조한다(G8-c). **검증 건수가 코드와 문서 4곳에서")
    A("갈렸던 결함**(2026-08-13)이 정확히 이 메커니즘의 부재로 생겼다.")
    A("")
    A(_md_table([[k, _fmt(v["value"]), "`%s`" % v["source"]]
                 for k, v in sorted(rep["facts"].items())],
                ["fact", "유도값", "출처"]))
    A("")

    A("## 위반 상세 (파일::라인)")
    A("")
    if not F:
        A("없음.")
    for gid in GATE_IDS:
        fs = [f for f in F if f.gate == gid]
        if not fs:
            continue
        A("### %s — %s (%d건)" % (gid, GATE_DESC[gid], len(fs)))
        A("")
        A(_md_table([["`%s:%d`" % (f.file, f.line) if f.line else "`%s`" % f.file,
                      "`%s`" % f.symbol, f.observed, f.expected, f.msg]
                     for f in fs],
                    ["위치", "심볼", "실측", "요구", "사유"]))
        A("")

    A("## 등가클래스 (registry.json)")
    A("")
    rows = []
    g1by = {d["name"]: d for d in rep["detail"]["G1"]}
    for q in reg.get("quantities", []):
        mvs = [resolve_member(g, m) for m in q.get("members", [])]
        vals = sorted({round(mv.value, 9) for mv in mvs if mv.ok})
        d1 = g1by.get(q["name"], {})
        rows.append([q["name"], q.get("unit", ""), "`%s`" % q.get("canonical", ""),
                     d1.get("declarations", "?"), len(d1.get("aliases") or []),
                     ", ".join(_fmt(v) for v in vals) or "-",
                     ", ".join(_fmt(r["value"]) for r in q.get("retired", [])) or "-"])
    A(_md_table(rows, ["물리량", "단위", "canonical", "선언", "별칭", "정적값", "폐기값"]))
    A("")
    A("`선언` 은 값을 스스로 정하는 곳, `별칭` 은 canonical 을 (전이적으로) 참조만 하는")
    A("곳이다. 중복을 `import`/유도로 바꾸면 선언이 별칭으로 내려가고 G1 이 그만큼 준다.")
    A("")
    A("폐기값 감시는 **청산 증명**이기도 하다: 히트 0 이면 그 값이 코드·문서에서")
    A("사라졌다는 것을 매 실행 재확인한 것이다.")
    A("")

    A("## 레지스트리 후보 (사람이 채울 큐 — 자동 등재하지 않는다)")
    A("")
    A("`detect.comment_pointing()`: 수치 리터럴 상수인데 주석이 **다른 모듈**을 "
      "지목하는 곳 **%d건 / %d모듈**. 전부가 중복은 아니다(`0.6 × 640` 같은 유도 "
      "근거도 여기 걸린다) — 물리를 아는 사람이 골라 `registry.json` 으로 옮겨라."
      % (len(cands), len({h.mod for h in cands})))
    A("")
    if cands:
        A(_md_table([["`%s:%d`" % (h.file, h.line), "`%s`" % h.symbol, _fmt(h.value),
                      h.target, h.comment[:76]] for h in cands],
                    ["위치", "심볼", "값", "지목 모듈", "주석"]))
    else:
        A("없음.")
    A("")
    A("## 증거 포인터 파손")
    A("")
    be = rep["broken_evidence"]
    if be:
        A(_md_table([[r, "`%s`" % ref] for r, ref in be], ["REQ", "실재하지 않는 참조"]))
    else:
        A("파손 0건 — 모든 REQ 증거 포인터가 실재하는 파일을 가리킨다.")
    A("")
    txt = "\n".join(L) + "\n"
    with open(REPORT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    return txt


# ====================================================================== main
def collect_dochits(g, reg, facts):
    """G8 입력 3종을 모은다: 심볼 인용 · 폐기값 잔존 · fact 앵커."""
    return (_detect.doc_quotes(g) + _detect.doc_retired(reg)
            + _detect.doc_facts(facts))


def main(argv=None):
    ap = argparse.ArgumentParser(description="설계 그래프 게이트 G1~G8")
    ap.add_argument("--strict", action="store_true", help="위반 0 요구(exit 1)")
    ap.add_argument("--src", default=_scan.SRC_DIR_DEFAULT)
    ap.add_argument("--set-baseline", action="store_true",
                    help="현 실측치를 registry.json 의 baseline 에 기록한다")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--verify-determinism", action="store_true",
                    help="전량 재유도를 2회 돌려 content_sha256 이 같은지 확인한다")
    a = ap.parse_args(argv)

    t0 = time.time()
    g = _scan.scan(a.src)
    reg = _scan.load_registry()
    doc = _scan.load_reqs()
    runs = _scan.load_runs()
    man = _scan.load_manifest()
    facts = derive_facts(g, reg, runs)
    quotes = _detect.prose_quotes(a.src, g)
    cands = _detect.comment_pointing(a.src, g)
    dochits = collect_dochits(g, reg, facts)
    base = reg.get("baseline", {})

    F, rc, counts, verdict, detail = gate(g, reg, base, strict=a.strict, runs=runs,
                                          doc=doc, quotes=quotes, dochits=dochits)
    seconds = time.time() - t0
    rep = build_report(g, reg, doc, runs, man, facts, F, counts, verdict, detail, seconds)
    os.makedirs(_scan.OUT_DIR, exist_ok=True)
    with open(REPORT_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(rep, f, ensure_ascii=False, indent=1, sort_keys=True)
    with open(GRAPH_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(g.as_json(), f, ensure_ascii=False, indent=1, sort_keys=True)
    write_md(rep, F, reg, g, cands)

    if a.verify_determinism:
        # 캐시(방금 쓴 pdg_report.json/PDG.md)를 무시하고 **처음부터 다시 유도**한다.
        g2 = _scan.scan(a.src)
        reg2, doc2, runs2 = _scan.load_registry(), _scan.load_reqs(), _scan.load_runs()
        facts2 = derive_facts(g2, reg2, runs2)
        F2, _rc2, c2, v2, d2 = gate(g2, reg2, base, strict=a.strict, runs=runs2,
                                    doc=doc2, quotes=_detect.prose_quotes(a.src, g2),
                                    dochits=collect_dochits(g2, reg2, facts2))
        rep2 = build_report(g2, reg2, doc2, runs2, _scan.load_manifest(), facts2,
                            F2, c2, v2, d2, 0.0)
        same = rep2["content_sha256"] == rep["content_sha256"]
        say("[결정론] 2회 전량 재유도 content_sha256 %s"
            % ("일치 %s" % rep["content_sha256"][:16] if same
               else "불일치! %s vs %s" % (rep["content_sha256"][:16],
                                         rep2["content_sha256"][:16])))
        if not same:
            return 2

    if a.set_baseline:
        with open(REGISTRY, encoding="utf-8") as f:
            raw = json.load(f)
        raw.setdefault("baseline", {}).update({k: counts[k] for k in GATE_IDS})
        with open(REGISTRY, "w", encoding="utf-8", newline="\n") as f:
            json.dump(raw, f, ensure_ascii=False, indent=1)
        say("기준선 갱신 -> %s" % _rel(REGISTRY))

    if not a.quiet:
        say("=" * 78)
        say("PDG 게이트  const %d · module %d · req %d · check %d · quantity %d · "
            "doc %d · fact %d"
            % (rep["nodes"]["const"], rep["nodes"]["module"], rep["nodes"]["req"],
               rep["nodes"]["check"], rep["nodes"]["quantity"], rep["nodes"]["doc"],
               rep["nodes"]["fact"]))
        say("  커버리지 %.1f%% (literal_eval 단독 %.1f%%) · 실행 %.3fs · 무거운 임포트 %s"
            % (rep["coverage"]["pct"], rep["coverage"]["literal_pct"], seconds,
               ",".join(rep["self_audit"]["forbidden_loaded"]) or "0개"))
        say("-" * 78)
        for gid in GATE_IDS:
            v = verdict[gid]
            say("%-3s %-6s %3d건 (기준선 %d)  %s"
                % (gid, v["verdict"], v["count"], v["baseline"], GATE_DESC[gid]))
        say("-" * 78)
        for f in F:
            say("  %s %s:%s  %s  실측=%s 요구=%s" % (f.gate, f.file, f.line or "-",
                                                   f.symbol, f.observed, f.expected))
        say("-" * 78)
        say("총 위반 %d건 · %s · %s" % (rep["violations_total"], _rel(REPORT_MD),
                                       _rel(REPORT_JSON)))
        say("모드=%s -> exit %d" % ("strict" if a.strict else "ratchet", rc))
        say("=" * 78)
    return rc


if __name__ == "__main__":
    sys.exit(main())
