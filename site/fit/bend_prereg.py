"""휨 실측 9종(+누름판 변형) 사전 등록 예측값을 계산해 얼린다 (2026-12-11).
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


if __name__ == "__main__":
    rows = compute()
    if "--check" in sys.argv or OUT.exists():
        old = {r["id"]: r for r in json.loads(OUT.read_text(encoding="utf-8"))["rows"]} if OUT.exists() else {}
        for r in rows:
            o = old.get(r["id"])
            print(r["id"], r["lo"], r["hi"], r["g"], r["mode"], r.get("ratio"), "" if not o else
                  ("같음" if (o["lo"], o["hi"]) == (r["lo"], r["hi"]) else f"얼린 값 {o['lo']}–{o['hi']}"))
        sys.exit(0)
    meta = dict(made="2026-12-11", frozen=True, span_mm=force.SPAN, width_mm=B, length_mm=LEN,
                model="site/force.py modes_kg (commit e579ce8 기준) — lo = 보수(r 하한·45 MPa·벽 기둥 ½), hi = 낙관(r 상한·70 MPa) 의 최소",
                note="사전 등록: 시험 전에 고정. 실측 후 이 값은 고치지 않고 옆에 실측을 적는다.")
    OUT.write_text(json.dumps(dict(meta=meta, rows=rows), ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rows:
        print(r)
