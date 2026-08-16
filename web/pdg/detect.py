"""registry 시드 후보 생성기 + 산문 대조기.

    python web/pdg/detect.py                 # 전 탐지기 요약
    python web/pdg/detect.py --pointing      # 레지스트리 후보만
    python web/pdg/detect.py --quotes        # .py 산문 인용 불일치 (G7 입력)
    python web/pdg/detect.py --docs          # .md 문서 불일치 (G8 입력)

왜 자동 등재하지 않는가
-----------------------
"주석이 다른 모듈을 지목하는 수치상수"는 **등가클래스 후보**일 뿐 등가클래스가
아니다. `PLA_TG_C = 60.0  # data 의 Tg 와 동일` 은 진짜 중복이고,
`K_TORQUE = 0.20  # VDI 2230 역산 0.186–0.192 를 올림` 은 아니다. 이 구분은 물리를
아는 사람이 해야 한다. 그래서 여기서는 **후보만** 뽑아 PDG.md 에 남기고
registry.json 에는 사람이 손으로 옮긴다(자동 등재 금지).

탐지기 4종
----------
- `comment_pointing()` : 수치 리터럴 상수인데 주석이 **다른 모듈**을 지목한다.
- `prose_quotes()`     : `.py` 의 주석·문자열이 `mod.SYM = 숫자` 를 **인용**한 곳과
  실제 정적값을 대조한다 (G7).
- `doc_quotes()`       : **`.md` 문서**가 `mod.SYM = 숫자` 를 인용한 곳을 대조 (G8-a).
- `doc_retired()`      : **`.md` 문서**에 폐기값이 **단위·심볼과 함께** 살아 있는 곳 (G8-b).
- `doc_facts()`        : `<!-- pdg:fact NAME -->값<!-- /pdg -->` 앵커를 유도값과 대조 (G8-c).

G8 이 car/ 원형에 없는 이유
---------------------------
car/ 의 G7 은 `.py` 안 산문만 본다. 그런데 **이 저장소의 실제 결함은 문서에서 났다**:
`docs/05 §4` 가 `E = 2000 MPa`(구버전)로 손계산을 싣고 있어 필요 단면을 12 % 과소
평가했고(비보수 방향), 검증 건수가 코드와 문서 4곳에서 갈렸다. 문서가 산출물인
저장소에서는 문서도 게이트 대상이어야 한다.

정밀도 설계 — 왜 맨 숫자를 세지 않는가
--------------------------------------
`.md` 에서 `2000` 을 통째로 찾으면 연도·인용번호·무관한 수치가 전부 걸려 게이트가
소음이 된다. 그래서 폐기값은 **`unit` 또는 `symbols` 와 인접할 때만** 센다
(`2000 MPa`, `E ≈ 2000`). 정정 이력을 서술하는 줄은 `<!-- pdg:ok 사유 -->` 마커로
명시 면제한다 — 한국어 산문에 대한 추측(휴리스틱) 대신 **명시 선언**을 쓴다.
"""
from __future__ import annotations

import argparse
import ast
import glob
import os
import re
import sys
import tokenize
from collections import namedtuple

try:
    from . import scan as _scan
except ImportError:                       # 단독 실행(python pdg/detect.py)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import scan as _scan

ROOT, say = _scan.ROOT, _scan.say
SRC_DIR_DEFAULT = _scan.SRC_DIR_DEFAULT

Pointing = namedtuple("Pointing", "mod file line symbol value target comment")
Mismatch = namedtuple("Mismatch", "mod file line quoted_ref quoted actual kind text")
DocHit = namedtuple("DocHit", "file line kind ref quoted actual text")

# 산문 인용 패턴: `data.E_TENSILE = 2388.8`, `calc.DYN_FACTOR=2.0`, `M.WELD = 1e-3`
# 소수점에 **쉼표도 잡는다**(D-52). 초판은 `50,5` 를 50 으로 잘라 읽어
# 실제값 50 과 일치 → 틀린 인용이 조용히 통과했다. 쉼표는 소수점으로
# 해석해 비교한다 — 천단위 구분(1,234)이면 1.234 로 읽혀 불일치로 뜬다.
# 조용한 통과보다 시끄러운 오탐이 낫고, 이 저장소 문서에 천단위 쉼표는 없다.
_QUOTE_RE = re.compile(
    r"(?<![\w.])([A-Za-z_][A-Za-z0-9_]*)\.([A-Z][A-Z0-9_]{1,})\s*[=:]\s*"
    r"(-?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)")

# 주석이 지목한 모듈 참조: `data.CREEP_J`, `tpu.py`, `mesh 기준`
_MODREF_RE = re.compile(r"(?<![\w.])([a-z_][a-z0-9_]{2,})(?=\.py\b|\.[A-Za-z_]|\b)")

# 명시 면제 마커. 한국어 산문 휴리스틱 대신 이것만 인정한다.
#   <!-- pdg:ok 사유 -->      마커 줄 + 다음 1줄 면제
#   <!-- pdg:ok+5 사유 -->    마커 줄 + 다음 5줄 면제 (표 블록처럼 여러 줄일 때)
# 범위를 숫자로 적게 한 이유: 시작/끝 쌍(begin/end)은 한쪽을 지우면 문서 전체가 조용히
# 면제되는 실패모드가 있다. 숫자는 틀려도 그 자리에서 위반이 다시 뜬다.
_OK_RE = re.compile(r"<!--\s*pdg:ok(?:\+(\d+))?\b(.*?)-->", re.S)

# 유도값 앵커: <!-- pdg:fact test_total -->607<!-- /pdg -->
_FACT_RE = re.compile(r"<!--\s*pdg:fact\s+([A-Za-z0-9_.:-]+)\s*-->(.*?)<!--\s*/pdg\s*-->", re.S)

# 상대오차 허용: 산문이 반올림해 적은 것(0.333 vs 1/3)을 결함으로 세지 않는다.
QUOTE_RTOL = 1e-3


# ------------------------------------------------------------------ .py 산문
def _comment_map(path):
    """(inline, own) 두 맵. line -> 주석 텍스트.

    tokenize 를 쓰므로 문자열 안의 '#' 를 주석으로 오인하지 않는다. **inline(코드 뒤
    주석)과 own(주석 전용 줄)을 분리**하는 게 핵심이다 — 둘을 섞으면 `A = 1  # ...` 가
    연달아 오는 구간에서 위 상수의 인라인 주석이 아래 상수의 '문맥'으로 새어 들어가
    오탐이 쏟아진다."""
    inline, own = {}, {}
    try:
        with open(path, "rb") as f:
            for tok in tokenize.tokenize(f.readline):
                if tok.type != tokenize.COMMENT:
                    continue
                txt = tok.string.lstrip("#").strip()
                if not txt or set(txt) <= set("=-~*_ "):        # 구분선은 문맥이 아니다
                    continue
                if tok.line[:tok.start[1]].strip():             # 앞에 코드가 있다
                    inline[tok.start[0]] = txt
                else:
                    own[tok.start[0]] = txt
    except (OSError, tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return inline, own


def _prose_spans(path):
    """(line, kind, text) — 주석과 문자열(독스트링 포함) 전부. 코드는 제외."""
    spans = []
    try:
        with open(path, "rb") as f:
            for tok in tokenize.tokenize(f.readline):
                if tok.type == tokenize.COMMENT:
                    spans.append((tok.start[0], "comment", tok.string))
                elif tok.type == tokenize.STRING:
                    spans.append((tok.start[0], "string", tok.string))
    except (OSError, tokenize.TokenError, IndentationError, SyntaxError):
        pass
    return spans


def _context_comment(cmaps, line):
    """대입 줄의 인라인 주석 + 위에 붙은 **주석 전용** 블록(최대 4줄).

    **빈 줄 1개는 건너뛴다.** 이 저장소의 흔한 배치가

        # M_coef : M_max = coef · F · L
        # d_coef : δ_max = coef · F · L³/(EI)
        (빈 줄)
        BEAM_CASES = {...}

    인데, 빈 줄에서 멈추면 그 블록이 통째로 사라져 `BEAM_CASES` 가 '주석 없음'으로
    분류된다(계수 대장 초판이 그랬다). 2개 이상 비면 문맥이 끊긴 것으로 본다 —
    무한정 거슬러 올라가면 위 상수의 주석이 아래 상수로 새어 들어간다."""
    inline, own = cmaps
    parts = []
    skipped_blank = False
    for up in range(line - 1, max(0, line - 6), -1):
        if up in own:
            parts.append(own[up])
        elif not skipped_blank and not parts:
            skipped_blank = True          # 선언 바로 위 빈 줄 1개만 허용
        else:
            break
    parts.reverse()
    if line in inline:
        parts.append(inline[line])
    return " / ".join(parts)


def comment_pointing(src_dir=SRC_DIR_DEFAULT, g=None):
    """수치 상수인데 주석이 **다른 모듈**을 지목하는 곳 -> 등가클래스 후보."""
    g = g or _scan.scan(src_dir)
    mods = set(g.modules)
    cmaps = {m: _comment_map(g.modules[m].path) for m in g.modules}
    hits = []
    for (m, n) in sorted(g.consts):
        c = g.consts[(m, n)]
        if not c.numeric:
            continue
        txt = _context_comment(cmaps.get(m, ({}, {})), c.line)
        if not txt:
            continue
        targets = sorted({t for t in _MODREF_RE.findall(txt) if t in mods and t != m})
        if not targets:
            continue
        hits.append(Pointing(m, os.path.relpath(g.modules[m].path, ROOT).replace("\\", "/"),
                             c.line, n, float(c.static_value), ",".join(targets), txt[:110]))
    return hits


def prose_quotes(src_dir=SRC_DIR_DEFAULT, g=None):
    """`.py` 의 주석·문자열이 인용한 `mod.SYM = 숫자` 를 정적값과 대조한다 (G7)."""
    g = g or _scan.scan(src_dir)
    out = []
    for m in sorted(g.modules):
        mod = g.modules[m]
        alias = dict(mod.alias_mod)                      # M -> mesh
        for line, kind, text in _prose_spans(mod.path):
            if _OK_RE.search(text):
                continue
            for base, sym, num in _QUOTE_RE.findall(text):
                tgt = base if base in g.modules else alias.get(base)
                if tgt is None:
                    continue
                ok, val, _why = g.value(tgt, sym)
                if not ok or val is None:
                    continue
                try:
                    q = float(num.replace(",", "."))   # 쉼표 소수점(D-52)
                except ValueError:
                    continue
                if q == val or (val and abs(q - val) <= QUOTE_RTOL * abs(val)):
                    continue
                out.append(Mismatch(
                    m, os.path.relpath(mod.path, ROOT).replace("\\", "/"), line,
                    "%s.%s" % (tgt, sym), q, val, kind,
                    re.sub(r"\s+", " ", text.strip())[:110]))
    return out


# ------------------------------------------------------------------- .md 문서
def _doc_lines(path):
    """(lineno, text). 코드펜스 안은 그대로 본다 — 문서의 손계산 블록이 정확히
    스테일해지는 자리라 제외하면 안 된다(docs/05 §4 가 그 사례다)."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return list(enumerate(f.read().splitlines(), 1))
    except OSError:
        return []


def _exempt_lines(lines):
    """`<!-- pdg:ok[+N] -->` 가 있는 줄과 **그 뒤 N줄**(기본 1)을 면제한다.

    다음 줄까지 면제하는 이유: 마커를 표 행 위에 따로 두는 편이 표를 안 깨뜨린다."""
    ex = set()
    for no, txt in lines:
        m = _OK_RE.search(txt)
        if not m:
            continue
        span = int(m.group(1)) if m.group(1) else 1
        for k in range(0, span + 1):
            ex.add(no + k)
    return ex


def doc_quotes(g=None, files=None):
    """`.md` 가 인용한 `mod.SYM = 숫자` 를 정적값과 대조한다 (G8-a)."""
    g = g or _scan.scan()
    out = []
    for path in (files or _scan.doc_files()):
        lines = _doc_lines(path)
        ex = _exempt_lines(lines)
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        for no, txt in lines:
            if no in ex:
                continue
            for base, sym, num in _QUOTE_RE.findall(txt):
                if base not in g.modules:
                    continue
                ok, val, _why = g.value(base, sym)
                if not ok or val is None:
                    continue
                try:
                    q = float(num.replace(",", "."))   # 쉼표 소수점(D-52)
                except ValueError:
                    continue
                if q == val or (val and abs(q - val) <= QUOTE_RTOL * abs(val)):
                    continue
                out.append(DocHit(rel, no, "quote", "%s.%s" % (base, sym), q, val,
                                  re.sub(r"\s+", " ", txt.strip())[:110]))
    return out


def _retired_patterns(value, unit, symbols):
    """폐기값을 **단위·심볼과 인접할 때만** 잡는 정규식들.

    맨 숫자를 세면 연도·인용번호·무관 수치가 전부 걸려 게이트가 소음이 된다."""
    if float(value) == int(value):
        num = r"%d(?:\.0+)?" % int(value)          # 2000 과 2000.0 을 같이
    else:
        num = re.escape(("%g" % value))
    pats = []
    if unit:
        u = re.escape(unit)
        pats.append(re.compile(r"(?<![\d.])" + num + r"\s*" + u + r"(?![\w])"))
    for s in (symbols or []):
        # `E = 2000` · `E ≈ 2000` · `E(PLA) 2000` 처럼 심볼이 앞에 오는 형태
        pats.append(re.compile(re.escape(s) + r"[^\n\d]{0,24}?(?<![\d.])" + num + r"(?![\d.])"))
    return pats


def doc_retired(reg, files=None):
    """`.md` 에 폐기값이 살아 있는가 (G8-b).

    `registry.json` 의 `quantities[].retired[]` 를 입력으로 쓴다. 각 폐기값의
    `unit`(물리량 단위) 또는 `doc_symbols`(문서에서 그 값을 부르는 이름)와
    인접한 경우만 히트로 센다."""
    out = []
    for q in reg.get("quantities", []):
        unit = q.get("unit", "")
        syms = q.get("doc_symbols", [])
        for rt in q.get("retired", []):
            v = rt.get("value")
            if not isinstance(v, (int, float)):
                continue
            pats = _retired_patterns(v, unit, syms)
            if not pats:
                continue
            for path in (files or _scan.doc_files()):
                lines = _doc_lines(path)
                ex = _exempt_lines(lines)
                rel = os.path.relpath(path, ROOT).replace("\\", "/")
                for no, txt in lines:
                    if no in ex:
                        continue
                    if any(p.search(txt) for p in pats):
                        out.append(DocHit(rel, no, "retired", q["name"], float(v),
                                          None, re.sub(r"\s+", " ", txt.strip())[:110]))
    return out


def doc_facts(facts, files=None):
    """`<!-- pdg:fact NAME -->값<!-- /pdg -->` 앵커를 유도값과 대조한다 (G8-c).

    `facts` 는 {이름: (값, 출처)} — `gate.derive_facts()` 가 만든다. 앵커 이름이
    facts 에 없으면 **출처 없음**으로 위반이다(조용히 통과시키면 앵커가 장식이 된다).
    """
    out = []
    for path in (files or _scan.doc_files()):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                src = f.read()
        except OSError:
            continue
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        for m in _FACT_RE.finditer(src):
            name, shown = m.group(1), m.group(2).strip()
            line = src.count("\n", 0, m.start()) + 1
            if name not in facts:
                out.append(DocHit(rel, line, "fact-unknown", name, None, None,
                                  "앵커 '%s' 의 출처가 없다 (gate.derive_facts 미등재)" % name))
                continue
            want, _src = facts[name]
            if str(shown).strip() != str(want).strip():
                out.append(DocHit(rel, line, "fact", name, shown, want,
                                  "앵커값 '%s' vs 유도값 '%s'" % (shown, want)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="registry 시드 후보 + 산문 대조기")
    ap.add_argument("--src", default=SRC_DIR_DEFAULT)
    ap.add_argument("--pointing", action="store_true")
    ap.add_argument("--quotes", action="store_true")
    ap.add_argument("--docs", action="store_true")
    a = ap.parse_args(argv)
    both = not (a.pointing or a.quotes or a.docs)
    g = _scan.scan(a.src)

    if a.pointing or both:
        hits = comment_pointing(a.src, g)
        say("=" * 78)
        say("레지스트리 후보 (주석이 다른 모듈을 지목하는 수치상수) — %d건 / %d모듈"
            % (len(hits), len({h.mod for h in hits})))
        say("-" * 78)
        for h in hits:
            say("%s:%d  %s.%s = %g  -> %s" % (h.file, h.line, h.mod, h.symbol,
                                              h.value, h.target))
            say("      %s" % h.comment)
    if a.quotes or both:
        ms = prose_quotes(a.src, g)
        say("=" * 78)
        say("[G7] .py 산문 인용 불일치 — %d건" % len(ms))
        say("-" * 78)
        for x in ms:
            say("%s:%d  [%s] %s 인용 %g vs 실제 %g" % (x.file, x.line, x.kind,
                                                     x.quoted_ref, x.quoted, x.actual))
            say("      %s" % x.text)
    if a.docs or both:
        reg = _scan.load_registry()
        qs = doc_quotes(g)
        rs = doc_retired(reg)
        say("=" * 78)
        say("[G8-a] .md 심볼 인용 불일치 — %d건" % len(qs))
        for x in qs:
            say("  %s:%d  %s 인용 %g vs 실제 %g" % (x.file, x.line, x.ref, x.quoted, x.actual))
            say("        %s" % x.text)
        say("[G8-b] .md 폐기값 잔존 — %d건" % len(rs))
        for x in rs:
            say("  %s:%d  '%s' 폐기값 %g" % (x.file, x.line, x.ref, x.quoted))
            say("        %s" % x.text)
    say("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())


# ═══════════════════════════════════════════════════════════════════════════
# G9 — 반복 규칙 (2026-08-15 신설, D-28)
# ═══════════════════════════════════════════════════════════════════════════
#
# G1 은 **등록된** 물리량만 지킨다. 그래서 "G1 PASS 0건"은 실제로는
# *"등록된 8개에 대해서는 단일 선언이 성립한다"* 는 뜻이고, 등록을 잊은 값은
# 몇 곳에 흩어져 있든 게이트가 조용하다. 실제로 그렇게 두 건이 살아남았다:
#
#   `3.0 * X["hole"]`  — e/D ≥ 3. **표준 선언이 이미 있는데**(ASTM 출처까지 달린
#                        `calc.LAYOUT_MIN["e1_D"]["min"]`) 부품이 6곳에서 다시 박았다.
#   `... * 1.24`       — PLA 밀도. `data.py` 에 없고 11곳에 **세 가지 단위 규약**으로
#                        흩어져 있었다. 저장소의 모든 질량 수치가 여기서 나온다.
#
# 그래서 등록을 기다리지 않고 **반복 자체를 찾는다.** 값이 아니라 **규칙**을 본다 —
# 숫자만 세면 `2.0`·`1.0` 같은 산술이 전부를 덮어 신호가 죽는다.
#
# 규칙 = 수식의 모양인데, **의미 있는 잎은 지우지 않는다**:
#   첨자 문자열 키 → `_['hole']`      (여기에 의미가 실려 있다)
#   속성           → `_.pi`
#   이름           → 그대로
#   숫자           → `#3`
# 그러면 `3.0*kb["hole"]` · `3.0*ab["hole"]` · `3.0*b["hole"]` 가 **한 규칙**으로 모인다.

_RULE_MIN_FUNCS = 3          # 서로 다른 함수 이 수 이상에서 반복돼야 규칙으로 본다


def _rule_leaf(n):
    """의미가 실린 잎만 이름을 남긴다. 나머지는 None."""
    if isinstance(n, ast.Subscript):
        k = n.slice
        if isinstance(k, ast.Constant) and isinstance(k.value, str):
            return "_[%r]" % k.value
        return "_[]"
    if isinstance(n, ast.Attribute):
        return "_.%s" % n.attr
    if isinstance(n, ast.Name):
        return n.id
    return None


def _rule_shape(n):
    leaf = _rule_leaf(n)
    if leaf is not None:
        return leaf
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) \
            and not isinstance(n.value, bool):
        return "#%g" % n.value
    if isinstance(n, ast.BinOp):
        return "(%s %s %s)" % (_rule_shape(n.left), type(n.op).__name__[:3],
                               _rule_shape(n.right))
    if isinstance(n, ast.Call):
        return "call(%s)" % ",".join(_rule_shape(a) for a in n.args)
    return "?"


def repeated_rules(src_dir=SRC_DIR_DEFAULT, roots=None, min_funcs=None):
    """숫자와 의미 있는 잎을 동시에 가진 수식 중 **여러 함수에서 반복**되는 것.

    `roots` 로 저장소 루트의 `.py` 도 함께 본다 — `parts_export.py` 처럼 밖에
    있는 파일이 같은 규칙을 또 박는 경우가 실제로 있었다.

    검사 파일은 제외한다. 검사는 기대값을 **일부러** 되풀이해 적는 곳이라
    거기서의 반복은 결함이 아니다."""
    min_funcs = _RULE_MIN_FUNCS if min_funcs is None else min_funcs
    paths = sorted(glob.glob(os.path.join(src_dir, "*.py")))
    for r in (roots or []):
        paths.extend(sorted(glob.glob(os.path.join(r, "*.py"))))
    hits = {}
    for path in paths:
        name = os.path.basename(path)
        if name.startswith("test_") or name == "__init__.py":
            continue
        try:
            tree = ast.parse(open(path, encoding="utf-8").read())
        except (SyntaxError, OSError):
            continue
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for sub in ast.walk(node):
                if not isinstance(sub, ast.BinOp):
                    continue
                s = _rule_shape(sub)
                if "#" not in s:
                    continue                      # 숫자가 없으면 값 결합이 아니다
                if "_[" not in s and "_." not in s:
                    continue                      # 의미 있는 잎이 없으면 순수 산술
                hits.setdefault(s, []).append((name, node.name, sub.lineno))
    out = []
    for s, sites in hits.items():
        funcs = {(f, fn) for f, fn, _ in sites}
        if len(funcs) >= min_funcs:
            out.append({"rule": s, "n_funcs": len(funcs), "n_sites": len(sites),
                        "sites": sorted(sites)})
    out.sort(key=lambda r: (-r["n_funcs"], -r["n_sites"], r["rule"]))
    return out


# ═══════════════════════════════════════════════════════════════════════════
# G10 — 생산된 경고가 소비되는가 (2026-08-16 신설, D-39)
# ═══════════════════════════════════════════════════════════════════════════
#
# D-38 이 크리프 경고가 **만들어지고 버려지는** 것을 잡았다. 그 뒤 세어 보니
# `parts.py` 와 `main.py` 는 `["warn"]` 을 **한 번도** 읽지 않는다 — 경고를
# 내는 함수를 열넷이나 부르면서.
#
# **선언만 하고 안 쓰는 것(D-21·D-29)보다 나쁘다.** 코드에 경고 기구가 있으니
# 있다고 믿게 되는데, 실제로는 아무 데도 도달하지 않는다.
#
# 판정:
#   생산자  = 반환 dict 에 `"warn"` 키가 있는 함수
#   소비    = 호출 결과에서 `["warn"]` 을 읽거나, **결과를 통째로** 반환/수납
#   버림    = 다른 키만 꺼내 쓰고 warn 은 어디에도 안 감

_WARN_KEY = "warn"


def _warn_producers(paths):
    out = {}
    for path in paths:
        try:
            tree = ast.parse(open(path, encoding="utf-8").read())
        except (SyntaxError, OSError):
            continue
        for n in ast.walk(tree):
            if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for sub in ast.walk(n):
                if isinstance(sub, ast.Dict):
                    for k in sub.keys:
                        if isinstance(k, ast.Constant) and k.value == _WARN_KEY:
                            out[n.name] = os.path.basename(path)
    return out


def _enclosing_func(tree, node):
    for f in ast.walk(tree):
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for s in ast.walk(f):
                if s is node:
                    return f
    return None


def warn_consumption(src_dir=SRC_DIR_DEFAULT, roots=None):
    """경고 생산자의 호출부마다 **소비/전파/버림**을 판정한다."""
    paths = sorted(glob.glob(os.path.join(src_dir, "*.py")))
    for r in (roots or []):
        paths.extend(sorted(glob.glob(os.path.join(r, "*.py"))))
    paths = [p for p in paths
             if not os.path.basename(p).startswith("test_")
             and os.path.basename(p) != "__init__.py"]
    prod = _warn_producers(paths)
    rows = []
    for path in paths:
        name = os.path.basename(path)
        try:
            tree = ast.parse(open(path, encoding="utf-8").read())
        except (SyntaxError, OSError):
            continue
        for n in ast.walk(tree):
            if not isinstance(n, ast.Call):
                continue
            fn = (n.func.attr if isinstance(n.func, ast.Attribute)
                  else n.func.id if isinstance(n.func, ast.Name) else None)
            if fn not in prod:
                continue
            fdef = _enclosing_func(tree, n)
            verdict, why = _classify_call(tree, fdef, n, fn)
            rows.append({"file": name, "line": n.lineno, "callee": fn,
                         "verdict": verdict, "why": why,
                         "func": fdef.name if fdef else "<module>"})
    dropped = [r for r in rows if r["verdict"] == "dropped"]
    return {"producers": prod, "calls": rows, "dropped": dropped,
            "n_dropped": len(dropped), "n_calls": len(rows)}


def _classify_call(tree, fdef, call, callee):
    """호출 하나를 소비/전파/버림으로 가른다."""
    scope = fdef if fdef is not None else tree
    # 1) 대입되지 않고 바로 쓰이면 — 그 자리가 반환/수납이면 전파
    parent_assign = None
    for n in ast.walk(scope):
        if isinstance(n, ast.Assign) and n.value is call:
            parent_assign = n
            break
    if parent_assign is None:
        for n in ast.walk(scope):
            if isinstance(n, ast.Subscript) and n.value is call:
                k = n.slice
                if isinstance(k, ast.Constant) and k.value == _WARN_KEY:
                    return "consumed", "호출 즉시 [\"warn\"] 를 읽는다"
                return "dropped", "호출 즉시 다른 키만 꺼낸다 (%r)" % (
                    getattr(k, "value", "?"),)
        return "propagated", "대입 없이 쓰인다 — 반환/수납으로 본다"
    tgts = [t.id for t in parent_assign.targets if isinstance(t, ast.Name)]
    if not tgts:
        return "propagated", "튜플/속성 대입 — 추적하지 않는다"
    var = tgts[0]
    # **재대입 스코프**(D-52): 같은 이름이 다시 대입되면 그 뒤의 첨자·get 은
    # 두 번째 값의 것이다. 초판은 함수 전체에서 이름만 보고 세어, 호출 결과를
    # 버리고 재대입한 경우를 '소비'로 오탐했다. 이 대입 이후 ~ 다음 재대입
    # 이전 구간만 인정한다.
    lo = parent_assign.lineno
    hi = float("inf")
    for n in ast.walk(scope):
        if isinstance(n, ast.Assign) and n is not parent_assign                 and any(isinstance(t, ast.Name) and t.id == var
                        for t in n.targets) and n.lineno > lo:
            hi = min(hi, n.lineno)

    def _in_scope(node):
        return lo <= getattr(node, "lineno", lo) < hi
    saw_warn, saw_other, saw_whole = False, False, False
    for n in ast.walk(scope):
        if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name) \
                and n.value.id == var and _in_scope(n):
            k = n.slice
            if isinstance(k, ast.Constant) and k.value == _WARN_KEY:
                saw_warn = True
            else:
                saw_other = True
        # `var.get("warn", ...)` 도 소비다. 초판은 첨자만 봐서 `.get` 을
        # 놓쳤고, 내가 그 형태로 고친 코드를 **버림으로 오탐**했다(D-39).
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
                and n.func.attr == "get" \
                and isinstance(n.func.value, ast.Name) \
                and n.func.value.id == var and _in_scope(n) and n.args \
                and isinstance(n.args[0], ast.Constant) \
                and n.args[0].value == _WARN_KEY:
            saw_warn = True
        elif isinstance(n, ast.Name) and n.id == var and n is not \
                getattr(parent_assign.targets[0], "id", None):
            # 통째로 쓰이는가 — 수납/반환/인자
            pass
    for n in ast.walk(scope):
        if isinstance(n, (ast.Return, ast.Dict, ast.Call)) and _in_scope(n):
            for sub in ast.iter_child_nodes(n):
                if isinstance(sub, ast.Name) and sub.id == var:
                    saw_whole = True
            if isinstance(n, ast.Dict):
                for v in n.values:
                    if isinstance(v, ast.Name) and v.id == var:
                        saw_whole = True
        # `out["creep"] = cr` — 통째로 출력 구조에 담는 형태. 초판 분류기가
        # dict **리터럴**만 봐서 이걸 버림으로 오탐했다(D-39).
        elif isinstance(n, ast.Assign) and isinstance(n.value, ast.Name) \
                and n.value.id == var and _in_scope(n):
            saw_whole = True
    if saw_warn:
        return "consumed", "`%s[\"warn\"]` 를 읽는다" % var
    if saw_whole:
        return "propagated", "`%s` 를 통째로 반환/수납한다" % var
    if saw_other:
        return "dropped", "`%s` 에서 다른 키만 꺼낸다" % var
    return "dropped", "`%s` 가 쓰이지 않는다" % var
