"""BOM · 조립 순서서 생성기 — 부품 스펙에서 **유도한다**.

    python bom.py            # BOM.md + ASSEMBLY.md
    python bom.py --check    # 아무것도 쓰지 않고 검사만

왜 손으로 쓰지 않는가
---------------------
부품 생성기가 이미 `buy`(구매 목록) · `nut`(너트 포켓) · `torque_wrench`(조임 토크
상한) · `assembly_note` · `print_note` · `hole`(구멍 보정)을 **전부 들고 있다.**
그것을 손으로 옮겨 적으면 `DEFECTS_LOG` D-03·D-07 이 났던 부류(문서가 코드보다
낙관적이 되고 다음 사람이 코드를 문서 쪽으로 끌어내린다)를 새 파일에서 반복할 뿐이다.

**사용자가 직접 조립한다**(`HANDOFF` §13-4). 그래서 이 두 문서가 이 저장소의
**실질적 최종 산출물**이다 — STL 만 넘기고 "알아서 조립하세요"는 납품이 아니다.

수량 가정은 명시한다
--------------------
차량 구성(몇 륜인가·전륜 조향인가)은 **확정된 적이 없다.** 아래 `QTY` 는 4륜 · 전륜
조향 · 후륜 구동을 가정한 값이고 **⚠️근거없음**이다. 구성이 바뀌면 이 표만 고치면 된다.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "web"))
sys.path.insert(0, os.path.join(ROOT, "web", "pdg"))

import calc                      # noqa: E402
import parts_export as PE        # noqa: E402
import scan as _scan             # noqa: E402
import wheel as W                # noqa: E402

# 차량 구성 가정 — ⚠️근거없음. 4륜 · 전륜 조향 · 후륜 구동 1축.
# 구성이 확정되면 여기만 고친다. 다른 곳에 수량을 적지 않는다(단일 선언).
QTY = {
    "wheel_pla": 4, "wheel_tread": 4,
    "bearing_housing": 2,          # 후륜 구동축 **바깥쪽** 지지 2. 전륜은
    #                                D-61 스터브축부터 하우징 불필요, 안쪽 2는
    #                                기어박스 측판이 겸한다(배치 64 — 4→2)
    "gearbox": 1,                  # 구매·조립 단위 — 인쇄물은 아래 피스
    "gearbox_pinion": 1, "gearbox_unit": 1, "gearbox_outgear": 1,
    "gearbox_plate_motor": 1, "gearbox_plate_far": 1,
    "steering_knuckle": 2,         # 전륜만 — 구매·조립 단위(인쇄는 아래 피스)
    "knuckle_leg": 4,              # 너클당 2 (포크 4피스, D-62)
    "knuckle_crown": 2, "knuckle_heel": 2,
    "steering_arm": 2,
    "hub_coupler": 2,              # 구동 후륜만
    "disc_adapter": 2,             # 전륜 제동 (배치 66 에서 후륜 1축 검토)
    "handlebar_hub": 1,            # motor_mount·spur_gear 단품은 기어박스로
    #                                흡수됐다(배치 64)
}

# 볼트 규격별 대략 길이 — 구매 편의용. 실제 길이는 상대 부재 두께에 달렸다.
# 두 자리 규격(M12 스터브 축, D-61)까지 — 한 자리만 잡던 초판은 M12 절을
BOLT_RE = re.compile(r"\bM(\d{1,2})\b")   # 통째로 증발시켰다(집계 사각)
QTY_RE = re.compile(r"[×x]\s*(\d+)")


def _collect():
    """전 부품의 스펙을 한 번에 모은다. `parts_export` 와 **같은 사양**을 쓴다 —
    두 문서가 다른 부품을 말하면 안 되므로 사양 선언은 한 곳이다."""
    out = []
    for key, label, gen, _build, kw, why in PE._specs():
        spec = gen(**kw)
        out.append({"key": key, "label": label, "why": why, "spec": spec,
                    "qty": QTY.get(key, 1)})
    # 조향 너클 — 구매·조립은 **1조 단위**(buy 를 한 번만 센다), 인쇄 질량·
    # 시간은 **피스 단위**(파일이 셋이다). 둘을 한 행에 우겨넣으면 체결류가
    # 3배로 집계되거나 인쇄표에서 질량이 0 이 된다 — 그래서 행을 나눈다.
    gspec = PE.gearbox_spec()
    out.append({"key": "gearbox",
                "label": "PLA 기어박스 (2단 감속기 5피스 1조)",
                "why": "구매·조립 단위 — 인쇄물은 gearbox_* 5행",
                "spec": gspec, "qty": QTY["gearbox"], "print": False})
    for pk, pl in (("gearbox_pinion", "기어박스 모터 피니언"),
                   ("gearbox_unit", "기어박스 중간 기어유닛"),
                   ("gearbox_outgear", "기어박스 출력 대기어"),
                   ("gearbox_plate_motor", "기어박스 측판(모터측)"),
                   ("gearbox_plate_far", "기어박스 측판(반대측)")):
        out.append({"key": pk, "label": pl, "why": "gearbox 의 피스",
                    "spec": {"part": pk, "buy": [],
                             "print_note": "gearbox 절 참조(피스 공통)"},
                    "qty": QTY[pk]})
    kspec = PE.knuckle_spec()
    out.append({"key": "steering_knuckle",
                "label": "조향 너클 (포크 4피스 1조, D-62)",
                "why": "구매·조립 단위 — 인쇄물은 knuckle_* 3행",
                "spec": kspec, "qty": QTY["steering_knuckle"],
                "print": False})
    for pk, pl in (("knuckle_leg", "너클 레그"),
                   ("knuckle_crown", "너클 크라운"),
                   ("knuckle_heel", "너클 힐")):
        out.append({"key": pk, "label": pl, "why": "steering_knuckle 의 피스",
                    "spec": {"part": pk, "buy": [],
                             "print_note": "steering_knuckle 절 참조(피스 공통)"},
                    "qty": QTY[pk]})
    wspec = W.derive(od=200.0, width=40.0, bore=20.0, spokes=12)
    out.append({"key": "wheel_pla", "label": "휠 (PLA: 허브+스포크+밴드)",
                "why": "⌀200 · 폭 40 · 스포크 12", "spec": wspec,
                "qty": QTY["wheel_pla"]})
    out.append({"key": "wheel_tread", "label": "휠 트레드 (TPU)",
                "why": "TPU 95A 권장 — 완충을 전담한다", "spec": wspec,
                "qty": QTY["wheel_tread"]})
    return out


# ── 체결류 수식어 (2026-08-16 신설, D-40) ────────────────────────────────
#
# 집계가 종류를 **부분문자열**로 판정하고 있었다. 그래서 `"펜더와셔"` 가 그냥
# `"와셔"` 로, `"나일론 록너트"` 가 그냥 `"너트"` 로 뭉개졌다.
#
# **펜더와셔 건은 안전 결과가 있다** — D-31 이 표준와셔의 좌면압이 허용치를
# **2.5배** 넘는 것을 잡고 펜더와셔를 처방했는데, 집계표만 보고 사는 사용자는
# **표준와셔를 사게 된다.** 처방이 한 칸 옮겨지며 사라진 셈이다.
#
# 수식어는 **선언해야 집계에 들어온다.** 선언 안 된 수식어가 나오면 게이트가
# FAIL 한다 — 문구를 바꾸면서 조용히 뭉개지는 것을 막는다.
FASTENER_VARIANTS = {
    "펜더": {"label": "펜더와셔", "buy": True,
             "why": "좌면을 넓혀 볼트축 하중을 받는다. 표준와셔는 2.5배 초과(D-31)"},
    "표준": {"label": "표준와셔", "buy": True,
             "why": "M12 급은 표준 좌면(⌀24)으로 지압이 충분하다(D-61) — "
                    "'펜더 불요'를 처방으로 명시한 것"},
    "나일론 록": {"label": "나일론 록너트", "buy": True,
                 "why": "회전 조인트·진동부. 평너트로 대체하면 풀린다"},
    "장": {"label": "장볼트", "buy": True,
           "why": "스터브 액슬용. 길이가 달라 평볼트로 대체 불가"},
    "스터브 축": {"label": "스터브 축볼트(부분나사)", "buy": True,
                 "why": "전륜 축. 생크 ⌀12 가 6001 내륜에 직결 — 전산나사로 대체 불가(D-61)"},
    "부속": {"label": "(부속품 — 따로 사지 말 것)", "buy": False,
             "why": "구매한 조립품에 딸려 온다. 집계에 넣으면 사용자가 더 산다"},
}

# 수식어가 아니라 **조사로 끝나는 문장 조각**. `"스템에 볼트"` 같은 형태다.
_PARTICLES = ("에", "를", "을", "로", "으로", "가", "이", "은", "는", "와", "과", "의")


def _variant_of(clause, kind):
    """종류 낱말 앞에 붙은 한글 수식어를 뽑는다 — 붙임말 + 앞 낱말 하나."""
    i = clause.find(kind)
    if i < 0:
        return ""
    j = i
    while j > 0 and "가" <= clause[j - 1] <= "힣":
        j -= 1
    pre = clause[j:i]
    m = re.search(r"([가-힣]+)\s+$", clause[:j])
    if m:
        w = m.group(1)
        if not any(w.endswith(x) for x in _PARTICLES):
            pre = (w + " " + pre).strip()
    return pre.strip()


def _fastener_rollup(items):
    """`buy` 문장에서 볼트·너트·와셔 규격과 개수를 뽑아 합산한다.

    ⚠️ **문장 파싱이다.** 부품이 구조화된 필드를 주지 않아 이렇게 한다 —
    `buy` 문구가 바뀌면 이 집계가 조용히 틀릴 수 있다. 그래서 **원문 문장을
    BOM 에 그대로 같이 싣는다**(집계만 믿지 말라는 뜻이다).

    **한 줄에 여러 품목이 있다**: `"M4 볼트 ×2 + 나일론 록너트 ×2"` 같은 형태다.
    줄 단위로 종류를 판정하면 이 줄이 통째로 '너트'가 되어 **볼트 4개가 사라진다**
    (초판이 그랬고 손 검산에서 드러났다). 그래서 `+` 로 **절을 쪼개** 각각 센다.
    규격이 없는 절은 **같은 줄의 앞 규격을 이어받는다**(`M5 볼트 ×4 + 너트 ×4`).
    """
    roll, undeclared = {}, []
    for it in items:
        for line in (it["spec"].get("buy") or []):
            size = None
            for clause in line.split("+"):
                m = BOLT_RE.search(clause)
                if m:
                    size = "M" + m.group(1)
                if size is None:
                    continue                      # 아직 규격이 안 나왔다
                if not any(w in clause for w in ("볼트", "너트", "와셔")):
                    continue                      # 품목이 아닌 절(설명·괄호)
                qm = QTY_RE.search(clause)
                n = int(qm.group(1)) if qm else 1
                kind = ("너트" if "너트" in clause else
                        "와셔" if "와셔" in clause else "볼트")
                var = _variant_of(clause, kind)
                if var and var not in FASTENER_VARIANTS:
                    undeclared.append({"variant": var, "kind": kind,
                                       "part": it["spec"].get("part", "?"),
                                       "clause": clause.strip()[:70]})
                    var = ""
                spec = FASTENER_VARIANTS.get(var)
                if spec is not None and not spec["buy"]:
                    continue          # 부속품 — 따로 사지 않는다
                label = spec["label"] if spec else kind
                roll[(size, label)] = roll.get((size, label), 0) + n * it["qty"]
    _fastener_rollup.undeclared = undeclared
    return roll


def _cell(x):
    return str(x).replace("|", "\\|").replace("\n", " ")


def _md(rows, head):
    out = ["| " + " | ".join(_cell(h) for h in head) + " |",
           "|" + "|".join(["---"] * len(head)) + "|"]
    for r in rows:
        out.append("| " + " | ".join(_cell(x) for x in r) + " |")
    return "\n".join(out)


def build_bom(items, export):
    by_key = {r["key"]: r for r in export}
    L, A = [], None
    A = L.append
    A("# BOM — 부품표")
    A("")
    A("> **이 문서는 캐시다.** `python bom.py` 가 부품 스펙에서 매 실행 재생성한다.")
    A("> 손으로 고치지 마라 — 부품 생성기의 `buy`·`nut` 필드를 고쳐야 여기 반영된다.")
    A("")
    A("⚠️ **수량은 가정이다.** 차량 구성(4륜 · 전륜 조향 · 후륜 구동)은 확정된 적이 없다.")
    A("`bom.py` 의 `QTY` 표 하나만 고치면 전 문서가 따라온다.")
    A("")

    A("## 1. 인쇄 부품")
    A("")
    rows, tot_g, tot_h = [], 0.0, 0.0
    for it in items:
        if it.get("print") is False:
            continue          # 조립 단위 행 — 인쇄 질량·시간은 피스 행이 센다
        e = by_key.get(it["key"], {})
        g = e.get("mass_g", 0.0) * it["qty"]
        h = e.get("hours", 0.0) * it["qty"]
        tot_g += g
        tot_h += h
        rows.append([it["key"], it["label"], it["qty"],
                     "%.0f" % e.get("mass_g", 0), "%.0f" % g, "%.1f" % h,
                     "TPU" if "tread" in it["key"] else "PLA"])
    A(_md(rows, ["파일", "이름", "수량", "1개 g", "합계 g", "합계 h", "재료"]))
    A("")
    A("**총 필라멘트 %.0f g · 총 인쇄 %.1f h** (≈ %.1f 일 연속 가동)"
      % (tot_g, tot_h, tot_h / 24.0))
    A("")
    A("PLA %.0f g · TPU %.0f g."
      % (sum(by_key.get(i["key"], {}).get("mass_g", 0) * i["qty"] for i in items
             if "tread" not in i["key"]),
         sum(by_key.get(i["key"], {}).get("mass_g", 0) * i["qty"] for i in items
             if "tread" in i["key"])))
    A("")
    A("⚠️ 시간·질량은 **1차 근사**다(`PRINT_PLAN.md` 의 한계 서술 참조). ±30 % 는 예사다.")
    A("")

    A("## 2. 구매 부품 — 체결류 집계")
    A("")
    roll = _fastener_rollup(items)
    A(_md([[k[0], k[1], v] for k, v in sorted(roll.items())],
          ["규격", "종류", "수량"]))
    A("")
    A("⚠️ **이 집계는 `buy` 문장을 파싱한 것이다.** 문구가 바뀌면 조용히 틀릴 수 있어")
    A("아래에 **원문을 그대로** 싣는다 — 집계만 믿지 마라. 볼트 **길이는 상대 부재**")
    A("두께에 달렸으므로 여기 없다. 각 부품의 원문에 최소 길이가 적혀 있다.")
    A("")

    A("## 3. 구매 부품 — 부품별 원문")
    A("")
    for it in items:
        buy = it["spec"].get("buy") or []
        if not buy:
            continue
        A("**%s** (%s · ×%d)" % (it["label"], it["key"], it["qty"]))
        A("")
        for b in buy:
            A("- %s" % b)
        A("")

    A("## 4. 강재 대체가 강제되는 곳")
    A("")
    steel = [it for it in items
             if (it["spec"].get("mode") or {}).get("kind") == "steel_flange"]
    if steel:
        A(_md([[it["key"], (it["spec"]["mode"] or {}).get("label", ""),
                "%.2f N·m" % (it["spec"]["input"].get("torque", 0) / 1000.0)]
               for it in steel], ["부품", "사유", "요구 토크"]))
        A("")
        A("PLA D컷 토크 전달 상한은 **정하중 기준 수 N·m** 이다. 이 상한을 넘으면")
        A("두께를 아무리 키워도 D컷 평면 지압이 초과한다 — **형상의 한계**이지")
        A("사이징으로 풀 문제가 아니다. 강재 플랜지를 사서 축에 물리고 PLA 부품은")
        A("그 플랜지에 **볼트로만** 붙인다(볼트 지압은 통과한다).")
    else:
        A("없음.")
    A("")
    return "\n".join(L) + "\n"


# 금지·필수 조항을 알아보는 표지. `buy` 문장에 이런 말이 들어 있으면
# **대체하면 안 되는 것**을 지시하는 것이다.
PROHIBITION_MARKERS = ("금지", "반드시", "필수")


def _prohibitions(spec):
    """부품의 `buy` 에서 **금지 조항**만 뽑아 한 줄씩 돌려준다.

    2026-08-16 이전에는 금지 조항이 `buy`(구매 목록)에만 있고 **조립 순서서에
    닿지 않았다**(D-42). 사용자는 조립 단계를 보며 손을 움직이는데, 그 순간에
    *"표준와셔 금지"* 가 눈앞에 없으면 표준와셔를 쓴다.

    실측 3건이 그 상태였다 — 스터브 액슬 강재 · 펜더와셔 · 타이로드 구매.
    **셋 다 PLA 로 대체하면 위험한 것**이다."""
    out = []
    for line in (spec.get("buy") or []):
        if any(m in line for m in PROHIBITION_MARKERS):
            out.append(line.replace("**", "").strip())
    return out


def build_assembly(items, export):
    by_key = {r["key"]: r for r in export}
    L, A = [], None
    A = L.append
    A("# ASSEMBLY — 인쇄·조립 순서서")
    A("")
    A("> **이 문서는 캐시다.** `python bom.py` 가 부품 스펙의 `print_note`·")
    A("> `assembly_note`·`nut`·`hole`·`torque_wrench` 에서 매 실행 재생성한다.")
    A("")
    A("사용자가 직접 조립한다(`HANDOFF` §13-4 — 프레임은 만들지 않는다).")
    A("이 문서는 **부품을 어떻게 뽑고 어떻게 붙이는가**만 다룬다.")
    A("")

    A("## 0. 먼저 읽을 것 — PLA 조립에서 가장 자주 깨지는 두 가지")
    A("")
    tw = next((it["spec"]["torque_wrench"] for it in items
               if "torque_wrench" in it["spec"]), None)
    if tw:
        A("### ⚠️ 조임 토크 — **토크렌치 눈금보다 작다**")
        A("")
        A("이 설계의 볼트 조임 상한은 **%.2f N·m** 다(좌면 지압이 PLA 허용 %.0f MPa 를"
          % (tw["T_max"], tw["p_allow"]))
        A("넘지 않는 값). 일반 토크렌치의 하한(보통 2~5 N·m)보다 **한 자릿수 작다.**")
        A("")
        A("- **금속 규정토크로 조이면 PLA 가 먼저 항복한다.** 좌면이 파여 들어간다.")
        A("- 손으로 조이되 **와셔를 반드시 양면에** 넣어 압력을 분산하라.")
        A("- 축력이 작으므로 **마찰로 버티는 설계가 아니다** — 이 저장소의 모든")
        A("  조인트는 **지압형**이다(볼트 몸통이 구멍 벽을 미는 방식).")
        A("- 진동으로 풀린다: **나일론 록너트** 또는 나사풀림방지제를 쓰라.")
        A("- PLA 는 크리프한다 — 볼트 이완이 **24 h 에 약 절반**이다. 조립 후")
        A("  **사용 직전 재조임**하라.")
        A("")
    hole = next((it["spec"]["hole"] for it in items if "hole" in it["spec"]), None)
    if hole:
        A("### ⚠️ 구멍 지름 — 이미 보정돼 있다")
        A("")
        A("STL 의 구멍은 공칭보다 **%.3f mm 크게** 뚫려 있다(레이어 %.1f mm 기준)."
          % (hole["delta"], hole["layer_h"]))
        A("FDM 이 구멍을 작게 뽑는 것을 미리 상쇄한 값이다 — **드릴로 다시 넓히지 마라.**")
        A("레이어 높이를 바꾸면 보정량이 달라지므로 STL 을 다시 뽑아야 한다.")
        A("")
        A("근거: %s" % hole.get("src", "-"))
        A("")

    A("## 1. 인쇄 — 방향과 조건")
    A("")
    A("**전 부품이 2.5D(2D 단면의 Z 압출)** 이므로 오버행이 없고 **서포트가 필요 없다.**")
    A("")
    A(_md([[it["key"], it["spec"].get("print_note", "-"),
            "%.0f g · %.1f h ×%d" % (by_key.get(it["key"], {}).get("mass_g", 0),
                                     by_key.get(it["key"], {}).get("hours", 0),
                                     it["qty"])]
           for it in items], ["부품", "인쇄 방향", "물량"]))
    A("")
    A("**인필 100 % · 벽 3겹 이상.** 구조 부재라 인필을 낮추면 검사 전제가 깨진다 —")
    A("이 저장소의 모든 응력 계산이 솔리드 단면을 가정한다.")
    A("")

    A("## 2. 조립 순서")
    A("")
    A("부품이 서로 독립이라 **엄격한 순서는 없다.** 다만 되돌리기 어려운 것부터 한다:")
    A("")
    steps = [
        ("① 구매품 먼저 확보", "강재 플랜지·베어링·로드엔드·브레이크 세트가 있어야 "
                          "PLA 부품의 상대 치수를 실측 확인할 수 있다. **인쇄 전에 사라.**"),
        ("② 시험 출력 1개", "볼트 구멍 하나짜리 조각을 먼저 뽑아 **너트 포켓과 구멍 "
                        "끼워맞춤을 실측**하라. 여유값이 ⚠️근거없음이라 프린터마다 다르다."),
        ("③ 휠", "가장 오래 걸린다(1개 %.1f h). 먼저 걸어 두고 나머지를 뽑는다."
               % by_key.get("wheel_pla", {}).get("hours", 0)),
        # D-59: 스플라인 인터로킹(D-50) 이후 트레드는 평 링이 아니다 —
        # 옛 지시(압입 전제)만 있으면 사용자가 리브를 부수며 반경으로 밀어 넣는다.
        ("④ 트레드", "TPU 는 재료가 달라 노즐 교체·설정 변경이 필요하다 — 한 번에 4개를 뽑아라. "
                    "🚫 **인필 100 % 필수** — 격자로 뽑으면 인터로킹 리브 용량이 22배 준다(D-56). "
                    "끼울 때는 **리브를 밴드 홈에 맞춰 축방향으로 밀어 넣는다**(반경 방향 강제 금지 — "
                    "리브가 부러진다). 크레스트 압입 0.3 mm 이 있어 TPU 를 살짝 늘리며 들어간다. "
                    "🚫 **접착만으로 부착 금지** — 접착 단독은 제동 전단 불합격(D-50), "
                    "맞물림이 하중을 받는다."),
        ("⑤ 베어링 하우징 → 축", "베어링을 **손으로** 밀어 넣는다. 압입 금지 — "
                            "PLA 는 크리프로 조임이 풀린다."),
        ("⑥ 너클 → 킹핀", "좌우 대칭 2개. 같은 STL 을 뒤집어 쓴다."),
        ("⑦ 조향계 · 구동계", "타이로드·기어는 상대 부품(로드엔드·금속 기어)과 "
                        "맞물림을 먼저 확인하고 조인다."),
        ("⑧ 브레이크", "로터·캘리퍼는 구매품. PLA 는 어댑터만이다."),
        ("⑨ 전 볼트 재조임", "PLA 크리프로 **24 h 에 축력이 절반**이 된다. "
                        "사용 직전 한 번 더 조여라."),
    ]
    A(_md(steps, ["단계", "내용"]))
    A("")

    A("## 3. 부품별 조립 주의")
    A("")
    # 금지 조항을 **주의 칸에 합친다.** 구매 목록에만 있으면 조립하는 손에
    # 닿지 않는다(D-42).
    notes = []
    for it in items:
        base = it["spec"].get("assembly_note") or ""
        pro = _prohibitions(it["spec"])
        if pro:
            base = ((base + " ") if base else "") + " ".join(
                "🚫 **%s**" % x for x in pro)
        if base:
            notes.append((it["key"], base))
    if notes:
        A(_md(notes, ["부품", "주의"]))
    else:
        A("없음.")
    A("")
    nut = next((it["spec"]["nut"] for it in items if "nut" in it["spec"]), None)
    if nut:
        A("### 너트 포켓")
        A("")
        A("육각 대변 **%.2f mm** · 깊이 **%.2f mm** · 모따기 %.1f mm."
          % (nut["across_flats"], nut["depth"], nut["chamfer"]))
        A("")
        A("%s" % nut.get("note", ""))
        A("")

    A("## 4. 이 조립이 **검증되지 않은** 부분")
    A("")
    A("- **실물 시험이 없다.** 사용자가 할 수 없다고 확정했다(`req~physical-test~1`).")
    A("  이 문서의 모든 수치는 문헌·계산·자체 FEA 에서 나온 것이고, 조립체가 실제로")
    A("  50 kg 를 버티는지는 **아무도 확인하지 않았다.**")
    A("- **부품 간 치수 정합은 `web/interfaces.py` 계약 대장이 매 실행 검사한다**")
    A("  (건수·판정은 regen 출력이 진실이다). 콜드스타트 리허설의 조립 블로커")
    A("  2건은 시행됐다: D-61(전륜 베어링 계면 → M12 스터브 축, 배치 59)·")
    A("  D-62(너클 조향축 → 포크 4피스 직교 재설계, 배치 60). 단 **전륜 캘리퍼")
    A("  마운트가 아직 없어 제동 토크의 반력 경로는 미정**이다(D-64).")
    A("- **너트 포켓·베어링 끼움 여유값이 ⚠️근거없음**이다. 프린터마다 다르므로")
    A("  위 ② 시험 출력을 반드시 하라.")
    A("")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="BOM · 조립 순서서 생성기")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    write = not a.check

    items = _collect()
    export = ([PE.export_one(k, lb, g, b, kw, why, write=False)
               for (k, lb, g, b, kw, why) in PE._specs()]
              + PE.export_knuckle(write=False)
              + PE.export_gearbox(write=False)
              + PE.export_wheel(write=False))
    bom = build_bom(items, export)
    asm = build_assembly(items, export)
    if write:
        with open(os.path.join(ROOT, "BOM.md"), "w", encoding="utf-8",
                  newline="\n") as f:
            f.write(bom)
        with open(os.path.join(ROOT, "ASSEMBLY.md"), "w", encoding="utf-8",
                  newline="\n") as f:
            f.write(asm)

    by_key = {r["key"]: r for r in export}
    tot_g = sum(by_key.get(i["key"], {}).get("mass_g", 0) * i["qty"] for i in items)
    tot_h = sum(by_key.get(i["key"], {}).get("hours", 0) * i["qty"] for i in items)
    roll = _fastener_rollup(items)
    if not a.quiet:
        say = _scan.say
        say("=" * 78)
        say("BOM · ASSEMBLY  인쇄부품 %d종 · 총 %.0f g · %.1f h (%.1f 일)"
            % (len(items), tot_g, tot_h, tot_h / 24.0))
        say("  체결류: " + " · ".join("%s %s %d" % (k[0], k[1], v)
                                    for k, v in sorted(roll.items())))
        steel = [i["key"] for i in items
                 if (i["spec"].get("mode") or {}).get("kind") == "steel_flange"]
        say("  강재 강제: %s" % (", ".join(steel) or "없음"))
        say("  -> BOM.md · ASSEMBLY.md")
        say("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())
