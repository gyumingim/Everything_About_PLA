"""검사 스위트의 **절별 판정 기록기**.

왜 필요한가
-----------
PDG 게이트 **G5** 는 "검사 1종에 REQ 가 몰리지 않는다(≤8)"를 본다. 이유는 명확하다 —
검사 1종이 REQ 10건의 유일한 근거면 **그 검사가 죽는 순간 10건이 한꺼번에 근거를 잃는다.**

그런데 이 저장소의 검사 단위는 파일(`suite:test_parts`) 하나였다. 부품이 8종인데 검사가
1개면 REQ 가 몰릴 수밖에 없다. 2026-08-15 에 REQ 가 늘면서 실제로 G5 가 발화했다.

**상한을 올리는 것은 문제를 감추는 것**이므로, 검사 단위를 **절(section)** 로 쪼갠다.
그러면 `req~traction-cap~1` 은 `suite:test_parts§트랙션 캡` 을 근거로 갖고, 그 절이
깨질 때만 그 REQ 가 근거를 잃는다 — **책임 범위가 실제 인과와 맞는다.**

쓰는 법
-------
검사 파일의 `head()` 안에서 `sections.begin(name)` 을 부르고, `chk`/`yes` 가
`sections.tick(ok)` 를 부른다. 파일 끝에서 `sections.dump("test_parts")`.
환경변수 `PDG_SECTIONS=1` 일 때만 기록한다 — 사람이 그냥 돌릴 때는 아무 부담이 없다.
"""
from __future__ import annotations

import json
import os

ENABLED = os.environ.get("PDG_SECTIONS") == "1"
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "outputs")

_cur = None
_rows = []


def begin(name):
    """새 절을 연다. 앞 절은 자동으로 닫힌다."""
    global _cur
    if not ENABLED:
        return
    # 절 제목의 장식(선행 §·번호)을 벗긴다 — 키가 `suite:<파일>§<절>` 하나로 통일돼야
    # `requirements.json` 이 그것을 그대로 적을 수 있다.
    nm = str(name).strip().lstrip("§").strip()
    _cur = {"name": nm, "passed": 0, "failed": 0}
    _rows.append(_cur)


def tick(ok):
    """검사 1건의 결과를 현재 절에 기록한다."""
    if not ENABLED or _cur is None:
        return
    _cur["passed" if ok else "failed"] += 1


def dump(suite):
    """`outputs/sections_<suite>.json` 으로 낸다.

    절 이름은 **머리글 첫 줄의 앞부분**을 쓴다 — 검사 파일이 절 제목을 바꾸면
    검사 이름도 바뀌므로 `requirements.json` 이 따라가야 한다. 그것이 의도다:
    절 제목은 **계약**이고, 바꾸면 REQ 연결이 끊긴 것이 G4/G6 에 뜬다."""
    if not ENABLED:
        return
    os.makedirs(OUT_DIR, exist_ok=True)
    out = {}
    for r in _rows:
        if not r["name"]:
            continue
        key = "suite:%s§%s" % (suite, r["name"])
        # 같은 이름의 절이 둘이면 합친다(검사 파일이 절을 나눠 쓴 경우).
        if key in out:
            out[key]["passed"] += r["passed"]
            out[key]["failed"] += r["failed"]
        else:
            out[key] = {"desc": r["name"], "script": "web/%s.py" % suite,
                        "passed": r["passed"], "failed": r["failed"]}
    for v in out.values():
        v["result"] = "PASS" if v["failed"] == 0 else "FAIL"
    with open(os.path.join(OUT_DIR, "sections_%s.json" % suite), "w",
              encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
