"""부품 간 **치수 계약** 레지스트리 — 조립 모델 없이 정합을 검사한다.

    python interfaces.py            # 전 계약 검사 리포트

왜 이것이 필요한가
------------------
사용자 확정 제약: **"부품은 개별적으로 만들어라. 통합 조립 모델 금지"**(`HANDOFF` §13-4).
그래서 이 저장소는 부품 8종 + 휠을 **서로 모르는 채로** 생성한다. 각 부품은 자기
검사를 통과하지만 **서로 맞는지는 아무도 안 본다** — `ASSEMBLY.md` 가 스스로
"인터페이스 정합이 미검증이다, 조립하다 안 맞을 수 있다"고 적고 있었다.

자매 프로젝트 `tiltrotor/car/` 는 통합 어셈블리로 이 부류를 잡았고 실제로
**31,605 mm³ 의 간섭**을 찾아냈다. 우리는 그 방법을 못 쓴다(제약).

**대신 형상이 아니라 치수 계약만 검사한다.** 조립체를 만들지 않으므로 제약을
지키면서, "볼트원이 상대 부재 살 안에 드는가" 같은 **조립을 좌우하는 관계**는 잡는다.

계약의 종류
-----------
| 종류 | 뜻 |
|---|---|
| `equal` | 두 치수가 같아야 한다 (축경 ↔ 보어) |
| `inside` | 안쪽 치수 + 여유 ≤ 바깥 치수 |
| `bolt_on_material` | 볼트원이 상대 부재의 **살 위**에 오고 가장자리 거리 e/D 를 지킨다 |
| `same_bolt` | 두 부품이 **같은 규격 볼트**를 쓴다 |

**e/D ≥ 3 은 이 저장소의 기존 규칙**이다(`calc.LAYOUT_MIN`, ASTM D5961-13 §2.1).
볼트원이 살 경계에 너무 가까우면 지압이 아니라 **가장자리 찢김**으로 파손된다.
"""
from __future__ import annotations

import argparse
import sys

import calc

# ⚠️ 이 값들은 **차량 구성 가정**이다. `bom.QTY` 와 같은 성격으로 확정된 적이 없다.
AXLE_D = 12.0        # mm — 베어링 6001 내경 · 허브커플러 축경과 일치해야 한다
COLUMN_D = 12.0      # mm — 조향 칼럼


def _e_over_d_ok(bcd, bolt, inner_d, outer_d, min_ratio=None):
    """볼트원이 살 위에 오고 가장자리 거리를 지키는가.

    살은 `inner_d/2 ~ outer_d/2` 의 환이다. 볼트 중심이 그 안에 있어야 하고,
    안팎 경계까지 각각 `e ≥ min_ratio × 볼트구멍지름` 이어야 한다."""
    if min_ratio is None:
        min_ratio = calc.LAYOUT_MIN["e1_D"]["min"]
    D = calc.BOLT[bolt]["hole"]
    e_in = bcd / 2.0 - inner_d / 2.0
    e_out = outer_d / 2.0 - bcd / 2.0
    need = min_ratio * D
    return {
        "e_inner": e_in, "e_outer": e_out, "need": need, "hole_d": D,
        "ok": e_in >= need and e_out >= need,
        "why": ("안쪽 여유 %.1f · 바깥 여유 %.1f mm (각 ≥ %.1f 필요, e/D ≥ %.0f)"
                % (e_in, e_out, need, min_ratio)),
    }


def bcd_window(inner_d, outer_d, bolt, min_ratio=None):
    """상대 부재의 살(`inner_d~outer_d` 환)에 볼트원을 놓을 수 있는 **허용 구간**.

    검사만 하는 것으로는 부족하다 — 사람이 값을 손으로 고르면 **또 어긋난다.**
    그래서 이 함수가 계약값을 **계산해 제공**하고 `parts_export._specs()` 가
    그것을 쓴다. 그러면 휠 허브 치수가 바뀌어도 볼트원이 따라온다.

        BCD_min = inner_d + 2·e_need
        BCD_max = outer_d − 2·e_need,   e_need = min_ratio × 볼트구멍지름
    """
    if min_ratio is None:
        min_ratio = calc.LAYOUT_MIN["e1_D"]["min"]
    D = calc.BOLT[bolt]["hole"]
    need = min_ratio * D
    lo, hi = inner_d + 2 * need, outer_d - 2 * need
    return {"lo": lo, "hi": hi, "need": need, "hole_d": D,
            "feasible": hi >= lo,
            "mid": (lo + hi) / 2.0 if hi >= lo else None,
            "why": ("살 ⌀%.1f~⌀%.1f 에 %s 볼트원은 ⌀%.1f~⌀%.1f (e ≥ %.1f)"
                    % (inner_d, outer_d, bolt, lo, hi, need))}


def contracts(specs):
    """계약 목록을 실제 스펙에 대고 판정한다.

    `specs` 는 `{부품키: spec}` — `bom._collect()` 또는 `parts_export._specs()` 가 만든다.
    없는 부품은 **조용히 건너뛰지 않고** `skipped` 로 낸다 — 검사 안 한 것과
    통과한 것은 다르다."""
    out = []

    def add(name, kind, ok, detail, parts_involved, why=""):
        out.append({"name": name, "kind": kind, "ok": bool(ok),
                    "detail": detail, "parts": parts_involved, "why": why})

    def skip(name, kind, missing):
        out.append({"name": name, "kind": kind, "ok": None,
                    "detail": "부품 없음: %s" % missing, "parts": [], "why": ""})

    hc = specs.get("hub_coupler")
    bh = specs.get("bearing_housing")
    kn = specs.get("steering_knuckle")
    sa = specs.get("steering_arm")
    da = specs.get("disc_adapter")
    wh = specs.get("wheel_pla")
    hh = specs.get("handlebar_hub")

    # ── 1. 축 계통이 하나의 지름을 공유하는가 ────────────────────────────
    if hc and bh:
        shaft = hc["input"]["shaft_d"]
        brg_id = bh["bearing"]["id"]
        add("축경 ↔ 베어링 내경", "equal", abs(shaft - brg_id) < 1e-9,
            "커플러 축 ⌀%.1f vs 베어링 %s 내경 ⌀%.1f"
            % (shaft, bh["bearing"]["name"], brg_id),
            ["hub_coupler", "bearing_housing"],
            "같은 축이 둘을 통과한다 — 다르면 조립 자체가 불가능하다")
    else:
        skip("축경 ↔ 베어링 내경", "equal", "hub_coupler/bearing_housing")

    # 기어 단품 계약은 배치 64 에서 기어박스 계약으로 대체됐다 — 출력
    # 대기어는 D컷 직결이 아니라 강재 플랜지(D보어 = 구동축경) 결합이다.
    gb = specs.get("gearbox")
    if gb and hc:
        add("기어박스 플랜지 D보어 ↔ 구동축경", "equal",
            abs(gb["dims"]["flange_dbore"] - hc["input"]["shaft_d"]) < 1e-9,
            "플랜지 D보어 ⌀%.1f vs 구동축 ⌀%.1f"
            % (gb["dims"]["flange_dbore"], hc["input"]["shaft_d"]),
            ["gearbox", "hub_coupler"],
            "출력 기어가 앉는 강재 플랜지가 구동축에 들어가야 한다")
    else:
        skip("기어박스 플랜지 D보어 ↔ 구동축경", "equal", "gearbox/hub_coupler")

    # ── 1-2. 휠 허브 비율이 특허 경계 안에 있는가 (D-27) ─────────────────
    # 이 두 줄이 없어서 0.55 가 오래 살아남았다. 값이 아니라 **경계**를 계약으로
    # 박아 두면 누가 다시 키워도 게이트가 잡는다.
    if wh:
        _od = wh["dims"]["r_out"] * 2.0
        _hub = wh["dims"]["r_hub"] * 2.0
        _span = wh["dims"]["spoke_len"]
        add("허브 외경 \u2264 외경의 50 %", "patent_bound", _hub <= 0.50 * _od + 1e-9,
            "허브 \u2300%.1f / 외경 \u2300%.1f = %.1f %%" % (_hub, _od, 100 * _hub / _od),
            ["wheel_pla"],
            'US11179969B2: "the inner diameter D_TI ... may be **no more than '
            'half** of the outer diameter D_T ... in some cases no more than '
            '40 % ... and in some cases even a smaller fraction." '
            "FIG. 2A 실시례가 정확히 D_T 33\u2033 / D_TI 16.5\u2033 = 50.0 %")
        add("스포크 자유경간 \u2265 외경의 15 %", "patent_bound",
            _span >= 0.15 * _od - 1e-9,
            "자유경간 %.2f / 외경 \u2300%.1f = %.1f %%" % (_span, _od, 100 * _span / _od),
            ["wheel_pla"],
            'US11179969B2 청구항: "each of the spokes has a free span length of '
            '**at least 15 %** of an outer diameter." 명세서는 20 %\u00b725 % 로 '
            "올라가는 **하한 사다리**이고 "
            '"maximize the free span spoke length" 라고 못박는다 \u2014 '
            "저장소는 한때 이것을 '15\u201325 % 창'으로 읽어 허브를 **키우는** 근거로 "
            "썼다(D-27). 스포크 표면변형률은 경간의 **제곱에 반비례**한다")
    else:
        skip("허브 외경 \u2264 외경의 50 %", "patent_bound", "wheel_pla")
        skip("스포크 자유경간 \u2265 외경의 15 %", "patent_bound", "wheel_pla")

    # ── 2. 볼트원이 상대 부재 살 위에 오는가 ─────────────────────────────
    if hc and wh:
        r = _e_over_d_ok(hc["dims"]["bolt_circle_d"], hc["input"]["bolt"],
                         wh["dims"]["r_bore"] * 2, wh["dims"]["r_hub"] * 2)
        add("커플러 볼트원 ↔ 휠 허브 살", "bolt_on_material", r["ok"],
            "볼트원 ⌀%.1f 가 허브 살 ⌀%.1f~⌀%.1f 안에 · %s"
            % (hc["dims"]["bolt_circle_d"], wh["dims"]["r_bore"] * 2,
               wh["dims"]["r_hub"] * 2, r["why"]),
            ["hub_coupler", "wheel_pla"],
            "볼트가 살 밖으로 나가면 가장자리 찢김으로 파손된다")
    else:
        skip("커플러 볼트원 ↔ 휠 허브 살", "bolt_on_material", "hub_coupler/wheel")

    if da and wh:
        bcd = da["dims"].get("hub_bcd") or da["input"].get("hub_bcd")
        r = _e_over_d_ok(bcd, da["input"]["hub_bolt"],
                         wh["dims"]["r_bore"] * 2, wh["dims"]["r_hub"] * 2)
        add("디스크어댑터 볼트원 ↔ 휠 허브 살", "bolt_on_material", r["ok"],
            "볼트원 ⌀%.1f 가 허브 살 ⌀%.1f~⌀%.1f 안에 · %s"
            % (bcd, wh["dims"]["r_bore"] * 2, wh["dims"]["r_hub"] * 2, r["why"]),
            ["disc_adapter", "wheel_pla"],
            "볼트가 살 밖으로 나가면 가장자리 찢김으로 파손된다")
    else:
        skip("디스크어댑터 볼트원 ↔ 휠 허브 살", "bolt_on_material", "disc_adapter/wheel")

    # ── 3. 맞물리는 볼트 규격이 같은가 ───────────────────────────────────
    if kn and sa:
        add("너클 암볼트 ↔ 스티어링암 볼트", "same_bolt",
            kn["input"]["arm_bolt"] == sa["input"]["bolt"],
            "너클 %s vs 암 %s" % (kn["input"]["arm_bolt"], sa["input"]["bolt"]),
            ["steering_knuckle", "steering_arm"],
            "같은 볼트가 둘을 관통한다")
    else:
        skip("너클 암볼트 ↔ 스티어링암 볼트", "same_bolt", "knuckle/arm")

    # ── 4. 조향 칼럼 ─────────────────────────────────────────────────────
    if hh:
        add("핸들허브 보어 ↔ 조향 칼럼", "equal",
            abs(hh["input"]["shaft_d"] - COLUMN_D) < 1e-9,
            "핸들허브 ⌀%.1f vs 칼럼 ⌀%.1f (가정)"
            % (hh["input"]["shaft_d"], COLUMN_D),
            ["handlebar_hub"],
            "⚠️ 칼럼 지름은 확정된 적 없는 가정값이다")
    else:
        skip("핸들허브 보어 ↔ 조향 칼럼", "equal", "handlebar_hub")

    # ── 5. 너클 액슬 볼트가 베어링에 들어가는가 ──────────────────────────
    if kn and bh:
        ab = calc.BOLT[kn["input"]["axle_bolt"]]["d"]
        add("너클 액슬볼트 ↔ 베어링 내경", "inside",
            ab <= bh["bearing"]["id"],
            "액슬볼트 %s (⌀%.1f) vs 베어링 내경 ⌀%.1f"
            % (kn["input"]["axle_bolt"], ab, bh["bearing"]["id"]),
            ["steering_knuckle", "bearing_housing"],
            "너클의 스터브 액슬이 휠 베어링을 통과한다면 들어가야 한다. "
            "⚠️ 이 둘이 실제로 만나는지는 차량 구성에 달렸다")
    else:
        skip("너클 액슬볼트 ↔ 베어링 내경", "inside", "knuckle/bearing")

    # ── 6. 너클 포크가 휠 실측 외피를 감싼다 (D-62 — 조립 가능성) ────────
    # 크라운 지상고·레그 간격은 너클이 **입력으로 받은** 휠 외피에서 유도된다.
    # 실제 휠과 다르면 크라운이 트레드를 문지르거나 레그가 휠을 못 삼킨다 —
    # "개별 검사 전부 통과·조립 불가"(D-62)를 낳은 바로 그 결합부다.
    if kn and wh:
        _od_k, _w_k = kn["input"]["wheel_od"], kn["input"]["wheel_w"]
        _od_w, _w_w = wh["dims"]["r_out"] * 2.0, wh["dims"]["width"]
        add("너클 휠 외피 ↔ 휠 실측 외피", "equal",
            abs(_od_k - _od_w) < 1e-9 and abs(_w_k - _w_w) < 1e-9,
            "너클 가정 ⌀%.1f×%.1f vs 휠 실측 ⌀%.1f×%.1f (트레드 포함)"
            % (_od_k, _w_k, _od_w, _w_w),
            ["steering_knuckle", "wheel_pla"],
            "포크 안치수가 휠 실측 외피에서 나온다 — 다르면 간섭이거나 헛돈다")
    else:
        skip("너클 휠 외피 ↔ 휠 실측 외피", "equal", "knuckle/wheel")

    # ── 7. 조향 기하 — 타이로드 힘의 기저가 하나인가 (D-65) ──────────────
    # 타이로드 힘 = μW·스크럽/레버. 너클과 암이 **다른 스크럽·레버**를 가정하면
    # 같은 링크의 하중 기저가 부품마다 달라진다 — 구 설계의 기저 1/4 결함(D-65)
    # 이 정확히 이 미계약에서 났다.
    if kn and sa:
        _sk, _lk = kn["dims"]["scrub"], kn["dims"]["steer_lever"]
        _sa_, _la = sa["input"]["scrub"], sa["input"]["arm_r"]
        add("너클 조향기하 ↔ 암 조향기하", "equal",
            abs(_sk - _sa_) < 1e-6 and abs(_lk - _la) < 1e-6,
            "너클 스크럽 %.2f·레버 %.1f vs 암 스크럽 %.2f·레버 %.1f"
            % (_sk, _lk, _sa_, _la),
            ["steering_knuckle", "steering_arm"],
            "타이로드 힘 = μW·스크럽/레버 — 기하가 갈리면 하중 기저가 갈린다")
    else:
        skip("너클 조향기하 ↔ 암 조향기하", "equal", "knuckle/arm")

    return out


def report(specs):
    rs = contracts(specs)
    ok = [r for r in rs if r["ok"] is True]
    bad = [r for r in rs if r["ok"] is False]
    skipped = [r for r in rs if r["ok"] is None]
    return {"contracts": rs, "n": len(rs), "ok": len(ok), "bad": len(bad),
            "skipped": len(skipped), "pass": not bad}


def main(argv=None):
    ap = argparse.ArgumentParser(description="부품 간 치수 계약 검사")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    sys.path.insert(0, "..")
    import bom                                     # noqa: E402
    specs = {i["key"]: i["spec"] for i in bom._collect()}
    rep = report(specs)
    if not a.quiet:
        print("=" * 78)
        print("부품 간 치수 계약  %d건 · 통과 %d · **불일치 %d** · 검사불가 %d"
              % (rep["n"], rep["ok"], rep["bad"], rep["skipped"]))
        print("-" * 78)
        for r in rep["contracts"]:
            mark = {True: "OK  ", False: "**NG**", None: "SKIP"}[r["ok"]]
            print("  %s %-34s %s" % (mark, r["name"], r["detail"]))
            if r["ok"] is False and r["why"]:
                print("       -> %s" % r["why"])
        print("=" * 78)
    return 0 if rep["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
