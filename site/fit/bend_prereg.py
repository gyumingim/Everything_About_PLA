"""휨 실측 9종(+누름판 변형) 사전 등록 예측값을 계산해 얼린다 (2026-12-11).
--check --revise: 원본 rows 는 그대로 두고 "개정 2026-12-11 (시험 전)" 기록(revisions)을 한 번만 덧붙인다.
한 번만 돌려 docs/data/bend_test_prereg.json 을 만든다. 이미 있으면 덮어쓰지 않는다(사전 등록 = 시험 전 고정).
--check 로 돌리면 지금 모델 값과 얼린 값의 차이만 보여 준다."""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
SITE = HERE.parent
sys.path.insert(0, str(SITE))
sys.path.insert(0, str(SITE.parent / "web"))
import force  # noqa: E402

MP = json.loads((HERE / "multi_params.json").read_text(encoding="utf-8"))
OUT = SITE.parent / "docs" / "data" / "bend_test_prereg.json"
W, H, B, LEN, RHO = 0.4, 0.2, 10.0, 130.0, 1.24


def wfrac(n, k, i, b, t, w=W, h=H):
    A = b * t
    wall = min(2 * n * w, b) * t
    ib = max(b - 2 * n * w, 0.0)
    skin = ib * min(2 * k * h, t)
    core = ib * max(t - 2 * k * h, 0.0)
    return (wall + skin + core * i / 100) / A


# (ID, 두께, 벽, 상하, 인필, 가르는 것, 맞춤/검증, 비교 대상)
SPECS = [
    ("S0", 4, 0, 0, 100, "휨강도 보정 (꽉 채움 기준)", "맞춤", None),
    ("S1", 6, 0, 0, 100, "두께² 확인", "맞춤", "S0"),
    ("H1", 6, 2, 3, 15, "속 빈 보 기준", "맞춤", "S1"),
    ("H2", 6, 2, 6, 15, "상하층 몫", "검증", "H1"),
    ("H3", 6, 2, 3, 10, "주름 절벽 (인필 10 ↔ 15 %)", "맞춤", "H1"),
    ("H4", 6, 2, 3, 30, "인필 효과", "검증", "H1"),
    ("H5", 6, 5, 3, 15, "벽 몫 (r)", "맞춤", "H1"),
    ("T1", 10, 2, 3, 10, "두꺼운 보의 주름·꺼짐", "검증", "S0"),
    ("T2", 10, 2, 3, 15, "핵심 주장: 두껍게 + 속 비우기", "검증", "S0"),
]
PHYS = {"휨": "아랫면 균열", "전단": "옆벽 층 벌어짐", "꺼짐": "누름점 찌그러짐", "주름": "윗판 꺾임"}


def pred(t, n, k, i):
    M0 = force.modes_kg(MP, B, t, n, k, i, W, H, 0)
    M1 = force.modes_kg(MP, B, t, n, k, i, W, H, 1)
    mode = min(M0, key=M0.get)
    lo, hi = M0[mode], min(M1.values())
    srt = sorted(M0.items(), key=lambda kv: kv[1])
    tie = srt[1][1] <= srt[0][1] * (1 + force.TIE)
    g = (1.0 if i >= 100 else wfrac(n, k, i, B, t)) * B * t * LEN / 1000 * RHO
    return dict(lo=round(lo, 2), hi=round(max(hi, lo), 2), g=round(g, 2), mode=mode,
                mode2=srt[1][0] if tie else None, modes_lo={k_: round(v, 1) for k_, v in M0.items() if v != float("inf")})


def compute():
    rows = []
    P = {}
    for sid, t, n, k, i, what, use, ref in SPECS:
        p = pred(t, n, k, i)
        P[sid] = p
        rows.append(dict(id=sid, t=t, n=n, k=k, i=i, what=what, use=use, ref=ref, **p))
    for r in rows:
        if r["ref"]:
            q = P[r["ref"]]
            a, b = r["lo"] / q["lo"], r["hi"] / q["hi"]
            r["ratio"] = [round(min(a, b), 2), round(max(a, b), 2)]
    rows.append(dict(id="H1p", t=6, n=2, k=3, i=15, what="꺼짐 식 (폭 20 mm 평판으로 누름)", use="맞춤", ref="H1",
                     **{k_: v for k_, v in P["H1"].items()}, ratio=[1.0, 1.0],
                     note="모델은 누름 폭을 안 봄 → H1 과 같음. 실측에서 H1p 가 H1 보다 15 % 넘게 세면 꺼짐이 모델보다 일찍 옴"))
    return rows


REV_LABEL = "개정 2026-12-11 (시험 전)"
PLATE = (1.0, 1.25)   # 폭 20 mm 평판 누름 / 둥근 봉 누름. 판이 양 끝으로 닿으면 4점 휨(하중점 ±10 mm) → M 이 20 % 작아져 1.25, 고르게 닿으면 약 1.11


def load_plan(r):
    """먼저 거는 무게(물병, 보수값의 50 %), 그 뒤 약 2분에 예측 가운데까지 가는 물 속도, 통이 맡을 최대 kg."""
    pre = round(0.5 * r["lo"], 1)
    return dict(preload_kg=pre, rate_kg_min=round(max(((r["lo"] + r["hi"]) / 2 - pre) / 2, 0.5), 1),
                bucket_max_kg=round(r["hi"] - pre, 1))


def revise(orig):
    """개정 2026-12-11 (시험 전): 원본 rows 는 그대로 두고, 바뀐 행만 고친 새 rows 를 만든다."""
    O = {r["id"]: r for r in orig}
    rows = []
    for r in orig:
        q = dict(r)
        if q["id"] == "H1p":
            q.update(use="반증 확인", hi=round(O["H1"]["hi"] * PLATE[1], 2), ratio=list(PLATE),
                     note="평판(폭 20)은 3점이 아니라 3점–4점 휨 사이 → 같은 시편도 1.0–1.25 배 세게 나옴. 맞춤에 안 씀. "
                          "H1p/H1 이 S1p/S1(같은 기하 효과, 꺼짐 없음)보다 15 % 넘게 크면 H1 은 꺼짐이 모델보다 먼저 → 꺼짐 식 불합격")
        if q.get("mode2"):
            q["mode_accept"] = [q["mode"], q["mode2"]]   # 1등·2등 구분 불가 → 둘 다 인정 (모드 채점 제외)
        rows.append(q)
    s1 = dict(O["S1"], id="S1p", what="평판 누름의 기하 효과 (꺼짐 없음)", use="반증 확인", ref="S1",
              hi=round(O["S1"]["hi"] * PLATE[1], 2), ratio=list(PLATE),
              note="꽉 찬 시편은 꺼짐이 300 kg 대라 평판 효과만 남음 → H1p/H1 을 해석하는 대조")
    rows.insert([r["id"] for r in rows].index("H1p") + 1, s1)
    for q in rows:
        q.update(load_plan(q))
    criteria = [
        "1 핵심 주장: T2/S0(실측 평균) ≥ 2.0 합격 · 1.5–2.0 보류 · 1.5 미만 불합격. 주장 합격과 공식 합격은 별개.",
        "2a 얼린 모델 + 휨강도만 S0·S1 로 보정 → S0·S1·H1–H5·T1·T2 전부 채점 (site/fit/bend_refit.py).",
        "2b 재맞춤(r, 주름 배율 c_w; H1·H3·H5) 뒤 검증 4종 H2·H4·T1·T2 만 채점.",
        "2 공통: 기준점 = 점 예측(2a 는 √(보정 보수×보정 낙관)), 0.75 ≤ 실측/점 예측 ≤ 1.25 합격, 0.60–1.40 밖이면 그 모드 식 불합격.",
        "3 S1/S0 = 2.25 ± 15 % (1.91–2.59).",
        "4 순위: H2 > H1, H5 > H1, T2 > S1.",
        "5 파괴 모드: H3·T1(구분 불가)은 윗판 꺾임 또는 아랫면 균열 둘 다 인정, 나머지는 아랫면 균열. H3/H1 < 0.75 → 주름 식 낙관 → 인필 하한 15 %.",
        "6 평판 대조(반증 확인): S1p/S1, H1p/H1 예측 1.0–1.25. H1p/H1 > S1p/S1 × 1.15 → 꺼짐 식 불합격.",
        "7 무게: 무게 식이 실측 시편 무게와 ±8 % 안.",
    ]
    changes = [
        "H1p: 맞춤용 → 반증 확인용. H1p/H1 예측 1.00 → 1.00–1.25 (평판 = 3점–4점 휨 사이), 낙관값 12.71 → H1 낙관 × 1.25.",
        "S1p 추가 (S1 시편 3개를 평판으로 누름, 33개로). 예측 S1p/S1 = 1.00–1.25.",
        "합격 기준 2 를 (a)·(b) 로 나누고 ±25 % 기준점을 점 예측으로 정함. 기준 1 의 1.5–2.0 = 보류. S1/S0 기준 추가. H3·T1 모드 채점 제외.",
        "재맞춤 방법을 site/fit/bend_refit.py 로 얼림 (맞춤용: S0·S1 → σ, H1·H3·H5 → r·c_w).",
        "행마다 먼저 걸 무게(보수 50 %)·물 속도(약 2분)·통 최대 kg 추가. 원본 예측 lo/hi 는 H1p 낙관값 외 그대로.",
    ]
    return dict(label=REV_LABEL, date="2026-12-11", before_test=True, changes=changes, criteria=criteria,
                refit="site/fit/bend_refit.py", rows=rows)


def same(a, b):
    return all(abs(a[x] - b[x]) < 1e-9 for x in ("lo", "hi", "g"))


if __name__ == "__main__":
    rows = compute()
    if "--check" in sys.argv or OUT.exists():
        P = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else dict(rows=[])
        old = {r["id"]: r for r in P["rows"]}
        bad = 0
        for r in rows:
            o = old.get(r["id"])
            ok = bool(o) and same(o, r)
            bad += not ok
            print(r["id"], r["lo"], r["hi"], r["g"], r["mode"], r.get("ratio"), "" if not o else
                  ("같음" if ok else f"얼린 값 {o['lo']}–{o['hi']}"))
        want = revise(rows)
        have = P.get("revisions", [])
        if "--revise" in sys.argv and not any(v["label"] == REV_LABEL for v in have):
            P.setdefault("revisions", []).append(want)
            OUT.write_text(json.dumps(P, ensure_ascii=False, indent=1), encoding="utf-8")
            print("개정 기록 추가:", REV_LABEL)
            have = P["revisions"]
        got = {v["label"]: v for v in have}.get(REV_LABEL)
        if got:
            g = {r["id"]: r for r in got["rows"]}
            for r in want["rows"]:
                ok = r["id"] in g and same(g[r["id"]], r) and g[r["id"]]["ratio" if r.get("ref") else "id"] == r["ratio" if r.get("ref") else "id"]
                bad += not ok
                print(" ", REV_LABEL, r["id"], r["lo"], r["hi"], r.get("ratio"), r["preload_kg"], r["rate_kg_min"], r["bucket_max_kg"], "같음" if ok else "다름")
        print("check", "통과" if not bad else f"실패 {bad}")
        sys.exit(1 if bad else 0)
    meta = dict(made="2026-12-11", frozen=True, span_mm=force.SPAN, width_mm=B, length_mm=LEN,
                model="site/force.py modes_kg (commit e579ce8 기준) — lo = 보수(r 하한·45 MPa·벽 기둥 ½), hi = 낙관(r 상한·70 MPa) 의 최소",
                note="사전 등록: 시험 전에 고정. 실측 후 이 값은 고치지 않고 옆에 실측을 적는다.")
    OUT.write_text(json.dumps(dict(meta=meta, rows=rows), ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rows:
        print(r)
