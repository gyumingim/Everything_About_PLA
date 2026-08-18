"""재생성 파이프라인 — 검증 실행 → 유도값 앵커 동기화 → 매니페스트 → 게이트.

    python regen.py              # 전 단계 실행 후 게이트 strict
    python regen.py --check      # **아무것도 쓰지 않고** 검사만 (CI/사전점검)
    python regen.py --skip-tests # 검증 스위트 생략(직전 기록 재사용) — 앵커·게이트만

왜 이 파일이 있는가
-------------------
이 저장소가 반복해서 만든 결함은 **"값을 고쳤는데 그것을 인용한 산문을 안 고친다"** 이다.
검증 건수가 코드와 문서 4곳에서 갈렸고(2026-08-13), `docs/05 §4` 는 폐기된 탄성계수로
손계산을 실은 채 남아 있었다. 사람이 손으로 동기화하는 한 이 부류는 반드시 재발한다.

그래서 산문의 숫자를 **앵커**로 만든다:

    검증 <!-- pdg:fact tests.total -->607<!-- /pdg -->건 통과

`regen.py` 가 실행 기록에서 값을 유도해 앵커 안을 **덮어쓰고**, PDG 게이트 G8-c 가
매 실행 앵커와 유도값을 대조한다. 사람이 앵커 밖에서 숫자를 고치면 게이트가 잡는다.

무엇이 진실원천인가
-------------------
- 검증 건수의 진실원천은 **실제 실행**이다(정적 AST 계수가 아니다). 스위트가 루프로
  케이스를 생성하는 곳이 있어(휠 675구성 쓸기) 정적 계수는 실행 결과와 갈린다.
- 설계 상수의 진실원천은 **코드**다. `web/pdg/scan.py` 가 임포트 없이 AST 로 읽는다.
- `outputs/*.json` · `PDG.md` · `VALIDATION.md` 는 **전부 캐시다.** 지우고 재실행하면
  같은 것이 나와야 하고, `gate.py --verify-determinism` 이 그것을 해시로 증명한다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, "web")
OUT = os.path.join(ROOT, "outputs")
PDG = os.path.join(WEB, "pdg")
sys.path.insert(0, PDG)

import scan as _scan          # noqa: E402  (경로 삽입 후여야 한다)
import gate as _gate          # noqa: E402

# 검증 스위트. key 는 requirements.json 의 `checks` 이름과 같아야 한다(G6 가 대조한다).
SUITES = [
    ("suite:test_calc",  "test_calc.py",  "계산 엔진 (단면·보·좌굴·Kt·크리프·기어·볼트)"),
    ("suite:test_wheel", "test_wheel.py", "메시·판·변환·휠 생성기"),
    ("suite:test_parts", "test_parts.py", "부품 8종 · TPU 트레드"),
    ("suite:test_fea",   "test_fea.py",   "2D 평면 프레임 해석기 — 전부 해석해 대조"),
]
SUITE_TIMEOUT_S = 1800

# 스위트가 마지막에 찍는 줄: "결과:  통과 208  실패 0"
_RESULT_RE = re.compile(r"통과\s+(\d+)\s+실패\s+(\d+)")

_FACT_RE = re.compile(
    r"(<!--\s*pdg:fact\s+([A-Za-z0-9_.:-]+)\s*-->)(.*?)(<!--\s*/pdg\s*-->)", re.S)


def say(msg=""):
    _scan.say(msg)


# ------------------------------------------------------------------ 1. 검증
def run_suites():
    """스위트를 실제로 돌려 판정을 기록한다 -> outputs/validation_runs.json 형식.

    **정지·크래시·스킵은 전부 '미실행'으로 기록한다.** 통과로 떨어지면 G6 가
    '근거 없는 verified' 를 통과시키게 된다."""
    runs = {}
    for key, fname, desc in SUITES:
        t0 = time.time()
        rec = {"desc": desc, "script": "web/" + fname}
        try:
            p = subprocess.run(
                [sys.executable, fname], cwd=WEB, capture_output=True, timeout=SUITE_TIMEOUT_S,
                env=dict(os.environ, PYTHONIOENCODING="utf-8", PDG_SECTIONS="1"))
            out = p.stdout.decode("utf-8", "replace")
            m = None
            for line in out.splitlines():
                mm = _RESULT_RE.search(line)
                if mm:
                    m = mm
            rec["exit"] = p.returncode
            if m:
                rec["passed"], rec["failed"] = int(m.group(1)), int(m.group(2))
            else:
                rec["passed"] = rec["failed"] = None
                rec["note"] = "결과 줄을 못 찾았다 — 스위트가 형식을 바꿨거나 중간에 죽었다"
            rec["result"] = "PASS" if (p.returncode == 0 and rec.get("failed") == 0) else "FAIL"
            if p.returncode != 0 and not out.strip():
                rec["stderr_tail"] = p.stderr.decode("utf-8", "replace")[-400:]
        except subprocess.TimeoutExpired:
            rec.update(result="TIMEOUT", timed_out=True, timeout_s=SUITE_TIMEOUT_S)
        except OSError as ex:
            rec.update(result="ERROR", note="%s: %s" % (type(ex).__name__, ex))
        rec["wall_ms"] = int((time.time() - t0) * 1000)
        runs[key] = rec
        # **절별 판정을 개별 검사로 승격한다.** PDG G5 가 "검사 1종에 REQ 가 몰리지
        # 않는다(<=8)"를 요구하는데, 검사 단위가 파일 하나면 부품 8종에 REQ 가 몰릴
        # 수밖에 없다. 절 단위로 쪼개면 REQ 의 근거 범위가 실제 인과와 맞는다.
        sec = _scan._load_json(os.path.join(OUT, "sections_%s.json"
                                            % key.split(":", 1)[1]), {})
        for sk, sv in sec.items():
            sv["wall_ms"] = None          # 절별 시간은 안 잰다(측정 비용 > 가치)
            sv["section_of"] = key        # 합계 이중계상 방지 표식
            runs[sk] = sv                 # 키는 sections.py 가 이미 `suite:<파일>§<절>`
        say("  %-18s %-8s 통과 %-5s 실패 %-4s %5.1fs"
            % (key, rec.get("result"), rec.get("passed"), rec.get("failed"),
               rec["wall_ms"] / 1000.0))
    return runs


# ------------------------------------------- 2. 유도값 앵커 동기화 (G8-c 의 짝)
def sync_anchors(facts, write=True):
    """`<!-- pdg:fact NAME -->값<!-- /pdg -->` 안을 유도값으로 덮어쓴다.

    반환: (갱신목록, 출처없음목록). 출처가 없는 앵커는 **건드리지 않는다** —
    조용히 지우면 문서가 근거 없이 깨끗해 보이고, 게이트가 그것을 위반으로 잡아야 한다."""
    changed, unknown = [], []
    for path in _scan.doc_files():
        try:
            with open(path, encoding="utf-8") as f:
                src = f.read()
        except OSError:
            continue
        rel = os.path.relpath(path, ROOT).replace("\\", "/")
        hits = []

        def _sub(m):
            open_t, name, cur, close_t = m.groups()
            if name not in facts or facts[name][0] is None:
                unknown.append((rel, name))
                return m.group(0)
            want = facts[name][0]
            if cur.strip() != want:
                hits.append((name, cur.strip(), want))
            return open_t + want + close_t

        new = _FACT_RE.sub(_sub, src)
        if hits:
            changed.extend((rel,) + h for h in hits)
        if write and new != src:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(new)
    return changed, unknown


# --------------------------------------------------------------- 3. 매니페스트
# 매니페스트에 올리는 산출물. **생성기를 같이 적는다** — 파일만 적으면 "이 STL 을
# 무엇이 만들었나"를 사람이 기억해야 하고, 그 기억이 스테일해지는 것이 스테일 산출물의
# 근본 원인이다.
ARTIFACTS = [
    ("out/npt_200_pla.stl",       "web/wheel.py"),
    ("out/npt_200_tread_tpu.stl", "web/wheel.py"),
] + [("out/%s.stl" % k, "parts_export.py") for k in
     ("hub_coupler", "bearing_housing",
      # 너클은 포크 4피스(D-62) · 기어박스는 5피스(배치 64) · 휠은 전/후륜
      # 변형(D-61). 구 steering_knuckle/wheel_pla/motor_mount/spur_gear .stl
      # 은 더 이상 생성되지 않는다(마운트·기어 단품은 기어박스로 흡수).
      "knuckle_leg", "knuckle_crown", "knuckle_heel",
      "gearbox_pinion", "gearbox_unit", "gearbox_outgear",
      "gearbox_plate_motor", "gearbox_plate_far",
      "steering_arm", "handlebar_hub", "disc_adapter",
      "wheel_front_pla", "wheel_rear_pla", "wheel_tread")]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_manifest():
    arts = {}
    for rel, gen in ARTIFACTS:
        p = os.path.join(ROOT, rel)
        if os.path.exists(p):
            arts[rel] = {"sha256": sha256_file(p), "bytes": os.path.getsize(p),
                         "generator": gen}
        else:
            arts[rel] = {"missing": True, "generator": gen}
    return {"_note": "derived cache - regenerated every run; NOT a source of truth",
            "artifacts": arts}


# ====================================================================== main
def main(argv=None):
    ap = argparse.ArgumentParser(description="재생성 파이프라인")
    ap.add_argument("--check", action="store_true",
                    help="아무것도 쓰지 않고 검사만 한다(CI). 앵커가 어긋나면 exit 1")
    ap.add_argument("--skip-tests", action="store_true",
                    help="검증 스위트를 돌리지 않고 직전 기록을 재사용한다")
    a = ap.parse_args(argv)
    write = not a.check
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)

    say("=" * 78)
    say("[1/9] 검증 스위트")
    if a.skip_tests:
        runs = _scan.load_runs()
        say("  건너뜀 — 직전 기록 %d건 재사용" % len(runs))
    else:
        runs = run_suites()
        if write:
            with open(os.path.join(OUT, "validation_runs.json"), "w",
                      encoding="utf-8", newline="\n") as f:
                json.dump(runs, f, ensure_ascii=False, indent=1, sort_keys=True)

    say("[2/9] 산출물 매니페스트")
    man = build_manifest()
    n_ok = sum(1 for v in man["artifacts"].values() if not v.get("missing"))
    say("  등재 %d / 실재 %d" % (len(man["artifacts"]), n_ok))
    for rel, v in sorted(man["artifacts"].items()):
        if v.get("missing"):
            say("  ⚠️ 없음: %s (생성기 %s)" % (rel, v["generator"]))
    if write:
        with open(os.path.join(OUT, "manifest.json"), "w",
                  encoding="utf-8", newline="\n") as f:
            json.dump(man, f, ensure_ascii=False, indent=1, sort_keys=True)

    say("[3/9] 제조 익스포터")
    import parts_export as _pe                    # noqa: E402 — 경로 삽입 후
    _recs = ([_pe.export_one(k, lb, g, b, kw, why, write)
              for (k, lb, g, b, kw, why) in _pe._specs()]
             + _pe.export_knuckle(write) + _pe.export_gearbox(write)
             + _pe.export_wheel(write))
    _pok = [r for r in _recs if r.get("ok")]
    _pbad = [r for r in _recs if not r.get("ok")]
    if write:
        with open(os.path.join(OUT, "parts_export.json"), "w",
                  encoding="utf-8", newline="\n") as f:
            json.dump({"_note": "derived cache", "parts": _recs}, f,
                      ensure_ascii=False, indent=1, sort_keys=True)
        with open(os.path.join(ROOT, "PRINT_PLAN.md"), "w",
                  encoding="utf-8", newline="\n") as f:
            f.write(_pe.build_md(_recs))
    say("  부품 %d종 · 통과 %d · 문제 %d · 총 %.0f g · %.1f h"
        % (len(_recs), len(_pok), len(_pbad),
           sum(r.get("mass_g", 0) for r in _pok),
           sum(r.get("hours", 0) for r in _pok)))
    for r in _pbad:
        say("  ⚠️ %s: %s" % (r["key"], r.get("error") or "검사 불합격"))
    runs["gate:parts_export"] = {
        "desc": "제조 익스포터 — STL 생성 + 워터타이트(독립 파서) + 베드핏 + 구조검사",
        "script": "parts_export.py",
        "result": "PASS" if not _pbad else "FAIL",
        "parts": len(_recs), "ok": len(_pok),
        "mass_g": round(sum(r.get("mass_g", 0) for r in _pok), 1),
        "hours": round(sum(r.get("hours", 0) for r in _pok), 2),
    }

    say("[4/9] 부품 간 치수 계약")
    import interfaces as _IF                       # noqa: E402
    _ifspecs = {}
    for _k, _lb, _g, _b, _kw, _why in _pe._specs():
        _ifspecs[_k] = _g(**_kw)
    _ifspecs["steering_knuckle"] = _pe.knuckle_spec()   # 4피스 1조(D-62)
    _ifspecs["gearbox"] = _pe.gearbox_spec()            # 5피스 1조(배치 64)
    _ifspecs["wheel_pla"] = _scan_wheel = __import__("wheel").derive(
        od=200.0, width=40.0, bore=20.0, spokes=12)
    _ifrep = _IF.report(_ifspecs)
    say("  계약 %d건 · 통과 %d · 불일치 %d · 검사불가 %d"
        % (_ifrep["n"], _ifrep["ok"], _ifrep["bad"], _ifrep["skipped"]))
    for _c in _ifrep["contracts"]:
        if _c["ok"] is False:
            say("  ⚠️ %s — %s" % (_c["name"], _c["detail"]))
    runs["gate:interfaces"] = {
        "desc": "부품 간 치수 계약 — 축경·보어·볼트원 e/D·볼트규격 정합",
        "script": "web/interfaces.py",
        "result": "PASS" if _ifrep["pass"] else "FAIL",
        "contracts": _ifrep["n"], "ok": _ifrep["ok"], "bad": _ifrep["bad"],
    }

    # 폐형식이 FEA 를 감싸는가 — **핫 패스가 아니라 여기서** 돈다(FEA 1회 ~0.15 s).
    import wheel as _wh                            # noqa: E402
    import calc as _ca                             # noqa: E402
    import wheel_fea as _wf                        # noqa: E402
    _env = []
    for _n in (12, 24, 48):
        _sp = _wh.derive(od=200.0, width=40.0, bore=20.0, spokes=_n)
        _v = _wf.verify_closed_form(_sp, n_phase=9, seg=8)
        _env.append((_n, _v))
    _bad_env = [(n, v) for n, v in _env if not v["envelops"]]
    say("  폐형식 vs FEA 포락(성분별): " + " · ".join(
        "n=%d 스포크%.2f/밴드%.2f/조합%.2f배" % (
            n, v["ratio_spoke"], v["ratio_band"],
            (v.get("combined_envelope") or {}).get("ratio", float("nan")))
        for n, v in _env)
        + (" **미달 %d건**" % len(_bad_env) if _bad_env else " (전부 감쌈)"))
    runs["gate:interfaces"]["closed_form_envelops"] = not _bad_env
    if _bad_env:
        runs["gate:interfaces"]["result"] = "FAIL"
        for n, v in _bad_env:
            say("  ⚠️ 스포크 %d: %s" % (n, v["why"]))

    # 구멍 응력집중 폐형식이 FEA 를 감싸는가 (D-26). 5회 해석 ~13 s.
    _kv = _wf and None
    import fea as _fe                            # noqa: E402
    _kt = _fe.verify_kt_box()
    say("  Kt_pin 격자 %d점 · 최악 포락 %.4f @ d/W %.3f e/D %.1f · "
        "메시보정 %.4f(p=%.2f, 실측)%s"
        % (_kt["n"], _kt["worst_converged"], _kt["worst_at"][0],
           _kt["worst_at"][1], _kt["mesh"]["deficit"],
           _kt["mesh"]["order"] or 0.0,
           "" if _kt["envelops"] else "  **미달 %d점**" % _kt["n_bad"]))
    _sm = _wh.verify_spline_mate(_wh.derive(od=200.0, width=40.0, bore=20.0,
                                            spokes=12, load=_ca.DESIGN_LOAD_N))
    say("  스플라인 물림: " + _sm["why"])
    runs["gate:interfaces"]["spline_mate_ok"] = _sm["ok"]
    if not _sm["ok"]:
        runs["gate:interfaces"]["result"] = "FAIL"

    _sp = _fe.verify_superposition()
    say("  중첩 첨두: " + " · ".join(
        "%s 폐형식/실제 %.3f배(접촉각 %.0f°)"
        % (r["name"], r["ratio"], r["arc_deg"]) for r in _sp["rows"])
        + ("" if _sp["envelops"] else "  **미달**"))
    runs["gate:interfaces"]["kt_box_envelops"] = _kt["envelops"]
    runs["gate:interfaces"]["superposition_envelops"] = _sp["envelops"]
    if not (_kt["envelops"] and _sp["envelops"]):
        runs["gate:interfaces"]["result"] = "FAIL"
        say("  ⚠️ " + (_kt["why"] or "") + " " + (_sp["why"] or ""))
    # 볼트원 부품을 개별 해석 없이 닫는 전역 상한
    _bd = _ca.hole_peak_bound(ed_min=3.0)
    say("  구멍첨두 전역상한(e/D≥3): %.2f MPa / 파단 %.1f · SF %.2f"
        % (_bd["peak_bound"], _bd["limit"], _bd["sf"]))
    runs["gate:interfaces"]["hole_peak_bound_ok"] = _bd["pass"]
    if not _bd["pass"]:
        runs["gate:interfaces"]["result"] = "FAIL"

    # 자유경간 계약이 **선언 스윕 범위 전체**에서 어디까지 성립하는가 (D-35).
    # 계약 자체는 배포 제원 한 점에서만 판정된다 — 그 한 점은 통과한다.
    _sd = _wh.free_span_domain()
    say("  자유경간 도메인: " + _sd["why"] + " · 기준선 %d%s"
        % (_sd["baseline"], "  **증가**" if _sd["grew"] else ""))
    runs["gate:interfaces"]["span_domain_ok"] = not _sd["grew"]
    if _sd["grew"]:
        runs["gate:interfaces"]["result"] = "FAIL"

    say("[5/9] BOM · 조립 순서서")
    import bom as _bom                             # noqa: E402
    _items = _bom._collect()
    _bom_md = _bom.build_bom(_items, _recs)
    _asm_md = _bom.build_assembly(_items, _recs)
    if write:
        for _fn, _txt in (("BOM.md", _bom_md), ("ASSEMBLY.md", _asm_md)):
            with open(os.path.join(ROOT, _fn), "w", encoding="utf-8",
                      newline="\n") as f:
                f.write(_txt)
    _bk = {r["key"]: r for r in _recs}
    _tg = sum(_bk.get(i["key"], {}).get("mass_g", 0) * i["qty"] for i in _items)
    _th = sum(_bk.get(i["key"], {}).get("hours", 0) * i["qty"] for i in _items)
    _roll = _bom._fastener_rollup(_items)
    say("  차량 1대분: 필라멘트 %.0f g · 인쇄 %.1f h (%.1f 일) · 체결류 %d종 %d개"
        % (_tg, _th, _th / 24.0, len(_roll), sum(_roll.values())))

    runs["gate:bom"] = {
        "desc": "BOM · 조립 순서서 — 부품 스펙에서 유도(구매목록·너트·조임토크·구멍보정)",
        "script": "bom.py", "result": "PASS",
        "total_g": round(_tg, 1), "total_h": round(_th, 2),
        "fastener_kinds": len(_roll), "fasteners": sum(_roll.values()),
    }

    # 체결류 수식어가 전부 선언돼 있는가 (D-40). 선언 안 된 수식어는 집계에서
    # **뭉개진다** — 펜더와셔가 그냥 와셔가 되면 사용자가 표준와셔를 산다.
    _ud = getattr(_bom._fastener_rollup, "undeclared", [])
    if _ud:
        runs["gate:bom"]["result"] = "FAIL"
        say("  ⚠️ 미선언 체결류 수식어 %d건: %s" % (
            len(_ud), " · ".join("%s%s(%s)" % (u["variant"], u["kind"], u["part"])
                                 for u in _ud[:3])))
    else:
        say("  체결류 수식어 전부 선언됨 (펜더와셔·록너트·장볼트 분리 집계)")
    runs["gate:bom"]["variants_declared"] = not _ud

    # 금지 조항이 **조립 순서서까지** 닿는가 (D-42). 구매 목록에만 있으면
    # 조립하는 손에 안 닿는다 — 사용자는 단계를 보며 움직인다.
    _pro = [(i["spec"].get("part", "?"), x)
            for i in _items for x in _bom._prohibitions(i["spec"])]
    _unreached = [(p_, x) for p_, x in _pro if x[:18] not in _asm_md]
    say("  금지 조항 %d건 · 조립서 도달 %d건%s"
        % (len(_pro), len(_pro) - len(_unreached),
           "  **미도달 %d**" % len(_unreached) if _unreached else ""))
    runs["gate:bom"]["prohibitions_reach_assembly"] = not _unreached
    if _unreached:
        runs["gate:bom"]["result"] = "FAIL"

    say("[6/9] 유도값 앵커 동기화")
    g = _scan.scan()
    reg = _scan.load_registry()
    facts = _gate.derive_facts(g, reg, runs)
    changed, unknown = sync_anchors(facts, write=write)
    for rel, name, was, now in changed:
        say("  %-34s %-18s %s -> %s" % (rel, name, was, now))
    for rel, name in unknown:
        say("  ⚠️ %s: 앵커 '%s' 의 출처가 없다 (registry.facts 에 등재하라)" % (rel, name))
    if not changed and not unknown:
        say("  앵커 전부 최신 (%d개 fact)" % len(facts))


    # 한 장 요약 — 요구 상태·미해결 결함이 바뀌면 자동으로 따라온다.
    import onepager as _op                        # noqa: E402
    _1p = _op.render()
    say("  한 장 요약 %s (%.1f KB) · 결정 %d · 한계 %d · 미해결 결함 %d"
        % (_1p["path"].name, _1p["bytes"] / 1024, _1p["decisions"],
           _1p["limits"], _1p["open_defects"]))
    runs["gate:bom"]["onepager_all_pass"] = _1p["all_pass"]

    # 여유가 얇은 검사가 **요약에 실리는가** (D-43). "통과"만 적으면 SF 1.001 과
    # SF 3.6 이 같아 보인다 — 얼마나 통과했는지가 타도 되는지를 정한다.
    _tm = _op.thin_margins()
    _op_html = (_op.OUT.read_text(encoding="utf-8") if _op.OUT.exists() else "")
    _tm_miss = [r for r in _tm if ("%.3f" % r["sf"]) not in _op_html]
    say("  여유 얇은 검사 %d건(최소 SF %.3f) · 요약 도달 %d건%s"
        % (len(_tm), min([r["sf"] for r in _tm], default=float("nan")),
           len(_tm) - len(_tm_miss),
           "  **미도달 %d**" % len(_tm_miss) if _tm_miss else ""))
    runs["gate:bom"]["thin_margins_shown"] = not _tm_miss
    if _tm_miss:
        runs["gate:bom"]["result"] = "FAIL"

    say("[7/9] 계수 대장")
    import coefficients as _coef                   # noqa: E402 — 경로 삽입 후
    _g = _scan.scan()
    _rows, _tabs, _opq = _coef.collect(_g)
    if write:
        with open(_coef.OUT_MD, "w", encoding="utf-8", newline="\n") as f:
            f.write(_coef.build_md(_g, _rows, _tabs, _opq, reg))
    _by = {gr: sum(1 for r in _rows if r[5] == gr) for gr in _coef.GRADES}
    _weak = _by["없음"] + _by["근거없음"]
    say("  계수 %d개 · 근거없음 %d (%.0f%%) · 주의 포함 %d (%.0f%%) · 데이터표 %d"
        % (len(_rows), _weak, 100.0 * _weak / max(1, len(_rows)),
           _weak + _by["주의"], 100.0 * (_weak + _by["주의"]) / max(1, len(_rows)),
           len(_tabs)))
    runs["gate:coefficients"] = {
        "desc": "계수 대장 — 근거등급 분포 (COEFFICIENTS.md)",
        "script": "coefficients.py", "result": "PASS",
        "coefficients": len(_rows), "no_basis": _weak,
        "with_caution": _weak + _by["주의"], "tables": len(_tabs),
        "by_grade": {k: v for k, v in _by.items() if v},
    }

    say("[8/9] PDG 게이트 (strict + 결정론)")
    # 이 파이프라인 자신의 판정을 **게이트보다 먼저** 기록한다 — `gate:regen` 은
    # req~prose-matches-code~1 의 검사이고, 기록이 없으면 G6 이 정당하게 FAIL 한다.
    # (`gate:pdg` 의 자기참조는 gate.py 안에서 G6 을 마지막에 두는 방식으로 끊었다.)
    runs["gate:regen"] = {
        "desc": "재생성 파이프라인 — 유도값 앵커 동기화 + 산출물 매니페스트",
        "script": "regen.py",
        "result": "PASS" if not unknown and n_ok == len(man["artifacts"]) else "FAIL",
        "anchors_updated": len(changed), "anchors_unknown": len(unknown),
        "artifacts_present": n_ok, "artifacts_listed": len(man["artifacts"]),
        "wall_ms": int((time.time() - t0) * 1000),
    }
    if write:
        with open(os.path.join(OUT, "validation_runs.json"), "w",
                  encoding="utf-8", newline="\n") as f:
            json.dump(runs, f, ensure_ascii=False, indent=1, sort_keys=True)

    t_g = time.time()
    rc = _gate.main(["--strict", "--verify-determinism", "--quiet"])
    runs["gate:pdg"] = {
        "desc": "설계 파라미터 의존그래프 게이트 G1~G8 (strict + 결정론)",
        "script": "web/pdg/gate.py", "exit": rc,
        "result": "PASS" if rc == 0 else "FAIL",
        "wall_ms": int((time.time() - t_g) * 1000),
    }
    if write:
        with open(os.path.join(OUT, "validation_runs.json"), "w",
                  encoding="utf-8", newline="\n") as f:
            json.dump(runs, f, ensure_ascii=False, indent=1, sort_keys=True)

    say("[9/9] 요구사항 추적 매트릭스")
    import validation as _val                       # noqa: E402 — 경로 삽입 후
    rc_val = _val.main(["--strict", "--quiet"])
    say("  VALIDATION.md 재생성 · 감사 exit %d" % rc_val)

    say("-" * 78)
    bad_suites = [k for k, v in runs.items() if v.get("result") != "PASS"]
    # 절 기록은 스위트 기록의 **부분집합**이라 합계에서 뺀다(이중계상 방지).
    total = sum(v.get("passed") or 0 for v in runs.values()
                if isinstance(v.get("passed"), int) and not v.get("section_of"))
    say("검증 %d건 · 실패 검사 %d · 앵커 갱신 %d · 앵커 출처없음 %d · 게이트 exit %d · REQ 감사 exit %d"
        % (total, len(bad_suites), len(changed), len(unknown), rc, rc_val))
    say("총 %.1fs · 모드=%s" % (time.time() - t0, "check(무기록)" if a.check else "regen"))
    say("=" * 78)

    if bad_suites or unknown or rc != 0 or rc_val != 0:
        return 1
    if a.check and changed:
        say("⚠️ --check 인데 앵커가 어긋나 있다. `python regen.py` 로 동기화하라.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
