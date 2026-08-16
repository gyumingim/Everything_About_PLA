"""바이너리 STL 독립 검증기.

mesh.py 를 **쓰지 않는다** — 생성 코드로 생성물을 검사하면 같은 버그를
못 잡는다. 바이트에서 다시 파싱해 매니폴드·법선·부피를 따로 계산한다.
test_wheel.py 와 test_parts.py 가 같이 쓴다.
"""
import math
import struct
from collections import defaultdict


def parse_stl(b: bytes):
    """바이너리 STL → (삼각형 리스트, 선언된 개수). 포맷을 처음부터 다시 읽는다."""
    if len(b) < 84:
        raise ValueError("STL 이 84바이트보다 짧다")
    n = struct.unpack("<I", b[80:84])[0]
    if len(b) != 84 + 50 * n:
        raise ValueError(f"길이 불일치: {len(b)} != 84 + 50×{n}")
    tris = []
    for i in range(n):
        o = 84 + 50 * i
        vals = struct.unpack("<12fH", b[o:o + 50])
        tris.append((vals[0:3], vals[3:6], vals[6:9], vals[9:12], vals[12]))
    return tris, n


def stl_volume(tris):
    """파싱한 삼각형에서 직접 계산한 부호있는 부피."""
    s = 0.0
    for _, a, bb, c in ((t[0], t[1], t[2], t[3]) for t in tris):
        s += (a[0] * (bb[1] * c[2] - bb[2] * c[1])
              - a[1] * (bb[0] * c[2] - bb[2] * c[0])
              + a[2] * (bb[0] * c[1] - bb[1] * c[0]))
    return s / 6.0


def stl_manifold(tris, weld=1e-3):
    """파싱한 삼각형만으로 워터타이트 판정. 좌표를 다시 양자화해 병합한다."""
    def key(p):
        return (round(p[0] / weld), round(p[1] / weld), round(p[2] / weld))

    edges = defaultdict(int)
    directed = set()
    dup = 0
    for _, a, b, c in ((t[0], t[1], t[2], t[3]) for t in tris):
        ka, kb, kc = key(a), key(b), key(c)
        for u, v in ((ka, kb), (kb, kc), (kc, ka)):
            edges[(u, v) if u < v else (v, u)] += 1
            if (u, v) in directed:
                dup += 1
            directed.add((u, v))
    counts = defaultdict(int)
    for v in edges.values():
        counts[v] += 1

    # **꼭짓점 비매니폴드** — 에지 검사의 사각(D-51, 감사 지적). 두 닫힌
    # 솔리드가 점 하나를 공유하면 모든 에지가 2배수라 위 검사는 통과하는데,
    # 그 점의 링크(입사 삼각형을 공유 에지로 이은 그래프)가 두 조각이다.
    # 판정: 각 꼭짓점에서 입사 삼각형들이 **한 부채꼴**로 이어지는가.
    vert_tris = defaultdict(list)
    tri_keys = []
    for i, t in enumerate(tris):
        ks = (key(t[1]), key(t[2]), key(t[3]))
        tri_keys.append(ks)
        for k in set(ks):
            vert_tris[k].append(i)
    pinched = 0
    for vk, tlist in vert_tris.items():
        if len(tlist) < 2:
            continue
        # 이 꼭짓점 주위 에지(반대편 꼭짓점) → 삼각형 목록
        by_opp = defaultdict(list)
        for ti in tlist:
            ks = tri_keys[ti]
            opp = [k for k in ks if k != vk]
            for o in opp:
                by_opp[o].append(ti)
        # 공유 에지로 삼각형을 잇는다 — 연결성분이 2개 이상이면 핀치
        parent = {ti: ti for ti in tlist}
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for o, ts in by_opp.items():
            for a2 in ts[1:]:
                ra, rb = find(ts[0]), find(a2)
                if ra != rb:
                    parent[ra] = rb
        if len({find(t2) for t2 in tlist}) > 1:
            pinched += 1
    return {"boundary": counts.get(1, 0),
            "nonmanifold": sum(c for k, c in counts.items() if k > 2),
            "winding": dup, "pinched_vertices": pinched}


def stl_normals_ok(tris, tol=1e-3):
    """파일에 적힌 법선이 정점 순서에서 나오는 법선과 일치하는가."""
    bad = 0
    for n, a, b, c in ((t[0], t[1], t[2], t[3]) for t in tris):
        u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
        m = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        L = math.sqrt(sum(x * x for x in m))
        if L < 1e-9:
            continue
        m = tuple(x / L for x in m)
        if sum((m[i] - n[i]) ** 2 for i in range(3)) > tol:
            bad += 1
    return bad


