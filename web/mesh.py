"""삼각형 메시 · 바이너리 STL 생성 — 외부 의존 없음.

이 모듈은 형상을 모른다. 정점과 삼각형만 다룬다.
휠 형상은 wheel.py 가 만든다.

설계 원칙
---------
1. **정점은 인덱스로만 다룬다.** 좌표를 직접 복사하면 시임(seam)에서
   부동소수 오차로 정점이 갈라져 워터타이트가 깨진다. `Mesh.vertex()` 가
   좌표를 양자화해 같은 점이면 같은 인덱스를 준다.
2. **삼각형 감김은 반시계(CCW) = 바깥.** 오른손 법칙으로 법선이 밖을 향한다.
3. **검증은 만든 다음에 한다.** `check()` 가 에지 매니폴드와 부피 부호를
   검사한다. 통과 못 하면 STL 을 쓰지 않는다.

STL 은 법선을 신뢰하지 않는 슬라이서가 많지만, 우리는 정확히 써준다.
정확히 쓰면 부피 부호로 방향 오류를 잡을 수 있기 때문이다.
"""
from __future__ import annotations

import math
import struct
from collections import defaultdict

# 정점 병합 격자. 0.001 mm — FDM 노즐 0.4 mm 의 1/400 이라 형상에 영향 없다.
WELD = 1e-3


class Mesh:
    """정점 병합을 하는 삼각형 메시."""

    def __init__(self, weld: float = WELD):
        self.v: list[tuple[float, float, float]] = []
        self.f: list[tuple[int, int, int]] = []
        self._weld = weld
        self._idx: dict[tuple[int, int, int], int] = {}

    # ── 정점 ────────────────────────────────────────────────────────────
    def vertex(self, x: float, y: float, z: float) -> int:
        """좌표 → 정점 인덱스. 같은 위치면 같은 인덱스를 돌려준다."""
        w = self._weld
        key = (int(round(x / w)), int(round(y / w)), int(round(z / w)))
        i = self._idx.get(key)
        if i is not None:
            return i
        i = len(self.v)
        self._idx[key] = i
        self.v.append((x, y, z))
        return i

    # ── 면 ──────────────────────────────────────────────────────────────
    def tri(self, a: int, b: int, c: int) -> None:
        """삼각형 하나. 축퇴(같은 정점 2개 이상)면 조용히 버린다.

        축퇴 삼각형은 회전체의 극(pole)에서 필연적으로 생긴다.
        버려도 워터타이트가 깨지지 않는다 — 그 에지는 원래 길이 0 이다.
        """
        if a == b or b == c or a == c:
            return
        self.f.append((a, b, c))

    def quad(self, a: int, b: int, c: int, d: int) -> None:
        """사각형을 삼각형 2개로. a→b→c→d 가 반시계여야 한다."""
        self.tri(a, b, c)
        self.tri(a, c, d)

    def strip(self, ring0: list[int], ring1: list[int], closed: bool = True) -> None:
        """두 고리를 옆면으로 잇는다. ring0 → ring1 방향이 바깥이 되도록 감는다.

        두 고리의 길이가 같아야 한다. closed 면 마지막과 처음도 잇는다.
        """
        n = len(ring0)
        if n != len(ring1):
            raise ValueError(f"고리 길이가 다르다: {n} vs {len(ring1)}")
        last = n if closed else n - 1
        for i in range(last):
            j = (i + 1) % n
            self.quad(ring0[i], ring0[j], ring1[j], ring1[i])

    def fan(self, center: int, ring: list[int], closed: bool = True,
            flip: bool = False) -> None:
        """중심점과 고리로 뚜껑을 만든다."""
        n = len(ring)
        last = n if closed else n - 1
        for i in range(last):
            j = (i + 1) % n
            if flip:
                self.tri(center, ring[j], ring[i])
            else:
                self.tri(center, ring[i], ring[j])

    def add(self, other: "Mesh") -> None:
        """다른 메시를 흡수하고 **정점을 병합**한다.

        ⚠️ 서로 닿는 별개 솔리드에 쓰면 안 된다. 접점에서 정점이 합쳐지면
        그 에지를 4개 면이 공유해 **비매니폴드**가 된다. 그런 경우엔
        `concat()` 을 써라.
        """
        remap = [self.vertex(*p) for p in other.v]
        for a, b, c in other.f:
            self.tri(remap[a], remap[b], remap[c])

    def concat(self, other: "Mesh") -> None:
        """다른 메시를 **병합 없이** 이어붙인다. 인덱스만 밀어준다.

        겹치거나 닿는 별개 솔리드를 한 파일에 담을 때 쓴다. STL 은 솔리드
        구분이 없지만, 슬라이서는 닫힌 볼륨끼리의 겹침을 합집합으로 정확히
        처리한다. 정점을 안 합치므로 각 솔리드의 매니폴드성이 보존된다.
        """
        off = len(self.v)
        self.v.extend(other.v)
        for a, b, c in other.f:
            self.f.append((a + off, b + off, c + off))
        # 병합 인덱스는 무효화한다 — 이후 vertex() 호출이 concat 된 정점을
        # 재사용하면 다시 붙어버린다
        self._idx.clear()

    # ── 변환 ────────────────────────────────────────────────────────────
    def transformed(self, m: tuple) -> "Mesh":
        """4×3 아핀 행렬을 적용한 **새 메시**. 원본은 안 건드린다.

        m = (r00,r01,r02, r10,r11,r12, r20,r21,r22, tx,ty,tz)
        행렬식이 음수면(거울) 감김이 뒤집히므로 삼각형 순서를 바꾼다.
        """
        (a, b, c, d, e, f, g, h, i, tx, ty, tz) = m
        out = Mesh(self._weld)
        det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
        remap = [out.vertex(a * x + b * y + c * z + tx,
                            d * x + e * y + f * z + ty,
                            g * x + h * y + i * z + tz) for x, y, z in self.v]
        for p, q, r in self.f:
            if det < 0:
                out.tri(remap[p], remap[r], remap[q])
            else:
                out.tri(remap[p], remap[q], remap[r])
        return out

    def moved(self, dx: float = 0, dy: float = 0, dz: float = 0) -> "Mesh":
        return self.transformed((1, 0, 0, 0, 1, 0, 0, 0, 1, dx, dy, dz))

    def rotated(self, axis: str, deg: float,
                about: tuple = (0.0, 0.0, 0.0)) -> "Mesh":
        """axis 축으로 deg 만큼 회전. about 을 중심으로 돈다."""
        t = math.radians(deg)
        ca, sa = math.cos(t), math.sin(t)
        if axis == "x":
            R = (1, 0, 0, 0, ca, -sa, 0, sa, ca)
        elif axis == "y":
            R = (ca, 0, sa, 0, 1, 0, -sa, 0, ca)
        elif axis == "z":
            R = (ca, -sa, 0, sa, ca, 0, 0, 0, 1)
        else:
            raise ValueError("axis 는 x / y / z")
        ox, oy, oz = about
        # p' = R·(p − o) + o   →   평행이동 = o − R·o
        tx = ox - (R[0] * ox + R[1] * oy + R[2] * oz)
        ty = oy - (R[3] * ox + R[4] * oy + R[5] * oz)
        tz = oz - (R[6] * ox + R[7] * oy + R[8] * oz)
        return self.transformed(R + (tx, ty, tz))

    # ── 기하 ────────────────────────────────────────────────────────────
    def normal(self, t: tuple[int, int, int]) -> tuple[float, float, float]:
        ax, ay, az = self.v[t[0]]
        bx, by, bz = self.v[t[1]]
        cx, cy, cz = self.v[t[2]]
        ux, uy, uz = bx - ax, by - ay, bz - az
        vx, vy, vz = cx - ax, cy - ay, cz - az
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        L = math.sqrt(nx * nx + ny * ny + nz * nz)
        if L < 1e-12:
            return (0.0, 0.0, 0.0)
        return (nx / L, ny / L, nz / L)

    def volume(self) -> float:
        """부호있는 부피 [mm³]. 원점 기준 사면체 합.

        감김이 전부 바깥이면 양수다. 음수면 안팎이 뒤집힌 것이다.
        원점이 메시 밖에 있어도 성립한다 — 발산 정리라서.
        """
        s = 0.0
        for a, b, c in self.f:
            ax, ay, az = self.v[a]
            bx, by, bz = self.v[b]
            cx, cy, cz = self.v[c]
            s += (ax * (by * cz - bz * cy)
                  - ay * (bx * cz - bz * cx)
                  + az * (bx * cy - by * cx))
        return s / 6.0

    def area(self) -> float:
        s = 0.0
        for a, b, c in self.f:
            ax, ay, az = self.v[a]
            bx, by, bz = self.v[b]
            cx, cy, cz = self.v[c]
            ux, uy, uz = bx - ax, by - ay, bz - az
            vx, vy, vz = cx - ax, cy - ay, cz - az
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            s += math.sqrt(nx * nx + ny * ny + nz * nz)
        return s / 2.0

    def bbox(self) -> dict:
        if not self.v:
            return {"min": (0, 0, 0), "max": (0, 0, 0), "size": (0, 0, 0)}
        xs = [p[0] for p in self.v]
        ys = [p[1] for p in self.v]
        zs = [p[2] for p in self.v]
        lo = (min(xs), min(ys), min(zs))
        hi = (max(xs), max(ys), max(zs))
        return {"min": lo, "max": hi,
                "size": (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])}

    # ── 검증 ────────────────────────────────────────────────────────────
    def check(self) -> dict:
        """워터타이트 검사.

        판정
        ----
        - 모든 무향 에지가 정확히 2회 등장해야 한다 (2-manifold)
        - 각 에지의 두 방향이 서로 반대여야 한다 (일관된 감김)
        - 부피가 양수여야 한다 (법선이 바깥)
        - 오일러 표수 V − E + F = 2(1 − g). 구면이면 2, 도넛이면 0.
          휠은 구멍이 많아 g 가 크므로 표수 자체는 판정 기준이 아니고
          짝수인지만 본다.
        """
        edge_count: dict[tuple[int, int], int] = defaultdict(int)
        directed: set[tuple[int, int]] = set()
        dup_directed = 0
        for a, b, c in self.f:
            for u, v in ((a, b), (b, c), (c, a)):
                edge_count[(u, v) if u < v else (v, u)] += 1
                if (u, v) in directed:
                    dup_directed += 1
                directed.add((u, v))

        counts = defaultdict(int)
        for n in edge_count.values():
            counts[n] += 1
        boundary = counts.get(1, 0)          # 열린 에지 — 구멍
        nonmanifold = sum(c for n, c in counts.items() if n > 2)

        degen = sum(1 for t in self.f
                    if self.normal(t) == (0.0, 0.0, 0.0))

        V, E, F = len(self.v), len(edge_count), len(self.f)
        chi = V - E + F
        vol = self.volume()

        problems = []
        if boundary:
            problems.append(f"열린 에지 {boundary}개 — 메시에 구멍이 있다")
        if nonmanifold:
            problems.append(f"비매니폴드 에지 {nonmanifold}개 — 3개 이상 면이 공유")
        if dup_directed:
            problems.append(f"감김 불일치 {dup_directed}개 — 이웃 면의 방향이 반대")
        if vol <= 0:
            problems.append(f"부피가 {vol:.3f} — 법선이 안쪽을 향한다")
        if chi % 2:
            problems.append(f"오일러 표수 {chi} 가 홀수 — 위상이 깨졌다")
        if degen:
            problems.append(f"면적 0 삼각형 {degen}개 — 법선이 (0,0,0) 으로 나간다")

        return {
            "watertight": not problems,
            "problems": problems,
            "V": V, "E": E, "F": F, "chi": chi,
            "genus": (2 - chi) // 2 if chi % 2 == 0 else None,
            "volume": vol,
            "area": self.area(),
            "boundary_edges": boundary,
            "nonmanifold_edges": nonmanifold,
            "winding_conflicts": dup_directed,
            "degenerate": degen,
        }

    # ── 출력 ────────────────────────────────────────────────────────────
    def to_stl_binary(self, header: str = "") -> bytes:
        """바이너리 STL.

        레이아웃 (리틀엔디언)
        --------------------
        [0:80]   헤더 80바이트. "solid" 로 시작하면 안 된다 — ASCII 로 오인된다
        [80:84]  uint32 삼각형 수
        이후 삼각형당 50바이트:
            float32 × 3   법선
            float32 × 9   정점 3개
            uint16        attribute byte count (0)
        """
        h = header.encode("utf-8", "replace")[:79]
        if h[:5].lower() == b"solid":
            # ⚠️ 가드가 2바이트를 **앞에 붙인 뒤** 다시 잘라야 한다. 초판은
            # 붙이기만 해서 79바이트 'solid…' 헤더가 81바이트가 됐고 —
            # 삼각형 수 필드부터 전 레코드가 1~2바이트씩 밀려 파일 전체가
            # 깨졌다(선언 3192 vs 실제 3 로 파싱 거부, D-51).
            h = (b"# " + h)[:79]               # ASCII STL 오인 방지 + 재절단
        out = bytearray(h.ljust(80, b"\0"))
        out += struct.pack("<I", len(self.f))
        for t in self.f:
            n = self.normal(t)
            out += struct.pack("<3f", *n)
            for i in t:
                out += struct.pack("<3f", *self.v[i])
            out += struct.pack("<H", 0)
        return bytes(out)

    def to_stl_ascii(self, name: str = "mesh") -> str:
        """사람이 읽는 STL. 디버깅용 — 파일이 5배 크다."""
        L = [f"solid {name}"]
        for t in self.f:
            nx, ny, nz = self.normal(t)
            L.append(f"  facet normal {nx:.6e} {ny:.6e} {nz:.6e}")
            L.append("    outer loop")
            for i in t:
                x, y, z = self.v[i]
                L.append(f"      vertex {x:.6e} {y:.6e} {z:.6e}")
            L.append("    endloop")
            L.append("  endfacet")
        L.append(f"endsolid {name}")
        return "\n".join(L)


# ─────────────────────────────────────────────────────────────────────────
# 프리미티브
# ─────────────────────────────────────────────────────────────────────────

def prism(mesh: Mesh, poly: list[tuple[float, float]],
          z0: float, z1: float) -> None:
    """XY 평면 다각형을 Z 로 밀어 각기둥을 만든다.

    poly 는 **반시계(CCW)** 여야 한다. 시계방향이면 자동으로 뒤집는다.
    윗면 법선 +Z, 아랫면 −Z, 옆면 바깥.
    """
    if len(poly) < 3:
        raise ValueError("다각형은 정점이 3개 이상이어야 한다")
    poly = simplify_poly(poly)
    if len(poly) < 3:
        raise ValueError("단순화 후 정점이 3개 미만이다 — 다각형이 찌부러졌다")
    if signed_area(poly) < 0:
        poly = list(reversed(poly))
    if z1 < z0:
        z0, z1 = z1, z0

    bot = [mesh.vertex(x, y, z0) for x, y in poly]
    top = [mesh.vertex(x, y, z1) for x, y in poly]

    # 옆면 — 아래고리에서 위고리로, 바깥에서 보아 반시계
    mesh.strip(bot, top, closed=True)

    # 뚜껑 — 볼록/오목 모두 되도록 귀자르기(ear clipping)
    for a, b, c in triangulate(poly):
        mesh.tri(top[a], top[b], top[c])          # +Z
        mesh.tri(bot[a], bot[c], bot[b])          # −Z (뒤집기)


def signed_area(poly: list[tuple[float, float]]) -> float:
    """신발끈 공식. 반시계면 양수."""
    s = 0.0
    n = len(poly)
    for i in range(n):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return s / 2.0


def triangulate(poly: list[tuple[float, float]]) -> list[tuple[int, int, int]]:
    """귀 자르기(ear clipping). 단순 다각형(자기교차 없음) 전용.

    반환은 **입력 poly 의 인덱스** 삼각형이다. 입력은 반시계여야 한다.
    O(n²) 이지만 우리 다각형은 정점이 수십 개라 문제없다.
    """
    n = len(poly)
    if n < 3:
        return []
    if n == 3:
        return [(0, 1, 2)]

    idx = list(range(n))
    if signed_area(poly) < 0:
        idx.reverse()

    out: list[tuple[int, int, int]] = []
    guard = 0
    while len(idx) > 3:
        guard += 1
        if guard > 4 * n * n:
            # 자기교차 등 병리적 입력. 부채꼴로 때워 구멍은 남기지 않는다.
            for i in range(1, len(idx) - 1):
                out.append((idx[0], idx[i], idx[i + 1]))
            return out
        cut = False
        m = len(idx)
        for k in range(m):
            i0, i1, i2 = idx[(k - 1) % m], idx[k], idx[(k + 1) % m]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if _cross(a, b, c) <= 0:              # 볼록 정점이 아니다
                continue
            if any(_inside(a, b, c, poly[j])
                   for j in idx if j not in (i0, i1, i2)):
                continue
            out.append((i0, i1, i2))
            idx.pop(k)
            cut = True
            break
        if not cut:
            for i in range(1, len(idx) - 1):
                out.append((idx[0], idx[i], idx[i + 1]))
            return out
    out.append((idx[0], idx[1], idx[2]))
    return out


def _cross(a, b, c) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _inside(a, b, c, p) -> bool:
    d1, d2, d3 = _cross(a, b, p), _cross(b, c, p), _cross(c, a, p)
    return d1 >= 0 and d2 >= 0 and d3 >= 0


def simplify_poly(poly: list[tuple[float, float]],
                  tol: float = 1e-4) -> list[tuple[float, float]]:
    """동일선상·중복 점을 없앤다.

    직선 구간을 균등 샘플링하면 세 점이 한 직선 위에 놓여 **면적 0 삼각형**이
    생긴다. 매니폴드는 유지되지만 법선이 (0,0,0) 이 되고 파일만 커진다.
    점 B 가 선분 A→C 에서 tol 보다 가까우면 B 를 버린다.
    """
    pts = [poly[0]]
    for p in poly[1:]:
        if math.dist(p, pts[-1]) > tol:
            pts.append(p)
    if len(pts) > 1 and math.dist(pts[0], pts[-1]) <= tol:
        pts.pop()
    if len(pts) < 3:
        return pts

    changed = True
    while changed and len(pts) > 3:
        changed = False
        out = []
        n = len(pts)
        i = 0
        while i < n:
            a, b, c = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
            base = math.dist(a, c)
            # 삼각형 넓이 = |cross|/2 → 밑변 대비 높이 = |cross|/base
            cr = abs(_cross(a, b, c))
            if base > tol and cr / base < tol:
                changed = True                 # b 는 a-c 직선 위 → 버린다
            else:
                out.append(b)
            i += 1
        if len(out) < 3:
            return pts
        pts = out
    return pts


def plate(mesh: Mesh, outer: list[tuple[float, float]],
          holes: list[list[tuple[float, float]]],
          z0: float, z1: float, *,
          cap_top: bool = True, cap_bottom: bool = True,
          extra_xs: tuple = ()) -> None:
    """구멍 뚫린 판을 Z 로 압출한다. **모든 브래킷의 기본 형상.**

    왜 다리(bridge)를 안 쓰는가
    ---------------------------
    구멍을 바깥 경계에 다리로 이어 단순 다각형을 만드는 방식(earcut 계열)은
    다리 양끝 정점이 **중복**된다. 정점을 병합하면 대각선 하나가 4번 쓰여
    비매니폴드가 된다. 렌더링용으로는 괜찮지만 **솔리드로는 못 쓴다.**

    슬랩 분해 (여기서 쓰는 방식)
    ----------------------------
    1. 모든 정점의 x 를 모아 정렬 → 세로 띠(슬랩)로 자른다
    2. 각 변을 슬랩 경계에서 분할한다 → 모든 변이 슬랩 하나만 걸친다
    3. 슬랩마다 그 슬랩을 걸치는 변들을 y 로 정렬하고 **짝수-홀수 규칙**으로
       (0,1) (2,3) … 쌍이 내부다
    4. 쌍마다 사다리꼴 하나 → 삼각형 2개

    정점이 중복되지 않고, 벽과 뚜껑이 **같은 분할점**을 쓰므로 T-접합이 없다.
    구멍 개수·볼록/오목 무관하게 성립한다.

    다층 합집합 (2026-08-16, D-47)
    ------------------------------
    단면이 다른 판 두 장을 그냥 concat 하면 **접촉면이 양쪽에 다 남아**
    그 면의 에지가 4번 쓰인다 — 비매니폴드다. 베어링 하우징이 정확히 그
    상태였고, `bool(dict)` 결함으로 죽어 있던 독립 워터타이트 게이트를
    살리자마자 드러났다. 그래서:

    - `cap_top/cap_bottom=False` 로 **접촉면 뚜껑을 억제**하고,
    - 노출되는 부분(선반 고리)만 `face()` 로 따로 낸다.
    - `extra_xs` 로 **모든 층이 같은 슬랩 경계**를 쓰게 한다 — 안 그러면
      층마다 원 다각형이 다른 x 에서 잘려 접촉 링에 T-접합이 난다.
    """
    if z1 < z0:
        z0, z1 = z1, z0

    # 좌표를 처음부터 **정점 병합 격자(WELD = 1e-3)** 로 스냅한다. 이유 둘:
    # 1) 캡은 슬랩 경계 x 에서 좌표를 평가하고 벽은 입력 좌표를 쓴다. 둘이
    #    병합 격자의 반칸 경계에 걸리면 서로 다른 칸으로 반올림돼 T-접합이
    #    난다. 실제로 x = -53.9235 (= 그리드 -53923.5) 에서 터졌다.
    # 2) 스냅 격자가 병합 격자보다 가늘면(1e-6 으로 해봤다) 병합 폭보다
    #    좁은 슬랩이 생겨, 캡 정점은 하나로 합쳐지는데 벽 정점은 남아
    #    또 열린 에지가 난다. 무작위 좌표 30회 중 6회 실패했다.
    # 같은 격자로 스냅하면: 모든 좌표가 그리드 정수 × 1e-3 이라 비트 단위로
    # 일치하고, 최소 슬랩 폭 = 병합 폭이라 붕괴가 불가능하다.
    # 기하 오차 0.0005 mm — 노즐 0.4 mm 의 1/800, 무시해도 된다.
    Q = WELD
    snap = lambda v: round(v / Q) * Q

    outer = simplify_poly([(snap(x), snap(y)) for x, y in outer])
    if len(outer) < 3:
        raise ValueError("바깥 경계가 다각형이 아니다")
    if signed_area(outer) < 0:
        outer.reverse()

    loops = [outer]
    for h in holes or []:
        h = simplify_poly([(snap(x), snap(y)) for x, y in h])
        if len(h) < 3:
            continue
        if signed_area(h) > 0:
            h.reverse()                       # 구멍은 시계방향
        loops.append(h)

    # ── 0. 구멍 유효성 — 겹친 구멍은 짝수-홀수 규칙이 성립하지 않는다 ────
    # 조용히 깨진 메시를 내느니 여기서 거부한다. 실제로 무작위 시험에서
    # 겹친 구멍이 감김 불일치 52개짜리 쓰레기를 만들었다.
    def _seg_hit(a, b, c, d):
        """선분 ab 와 cd 가 교차하는가 (끝점 접촉 제외)."""
        d1 = _cross(c, d, a)
        d2 = _cross(c, d, b)
        d3 = _cross(a, b, c)
        d4 = _cross(a, b, d)
        return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))

    def _poly_hit(p1, p2):
        """두 다각형이 겹치는가 — 변 교차 또는 포함."""
        n1, n2 = len(p1), len(p2)
        for i in range(n1):
            for j in range(n2):
                if _seg_hit(p1[i], p1[(i + 1) % n1], p2[j], p2[(j + 1) % n2]):
                    return True
        # 변 교차가 없으면 완전 포함 여부만 보면 된다
        return _point_in(p1[0], p2) or _point_in(p2[0], p1)

    def _point_in(pt, poly):
        x, y = pt
        inside = False
        n = len(poly)
        for i in range(n):
            (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
            if (y0 > y) != (y1 > y):
                if x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                    inside = not inside
        return inside

    hs_ = loops[1:]
    for i in range(len(hs_)):
        if not _point_in(hs_[i][0], outer):
            raise ValueError(f"구멍 {i} 가 바깥 경계 밖에 있다")
        for j in range(i + 1, len(hs_)):
            if _poly_hit(hs_[i], hs_[j]):
                raise ValueError(
                    f"구멍 {i} 와 {j} 가 겹친다 — 겹친 구멍으로는 유효한 "
                    f"솔리드를 만들 수 없다. 구멍을 합쳐 하나의 다각형으로 넣어라")
        for k in range(len(outer)):
            a, b = outer[k], outer[(k + 1) % len(outer)]
            for m_ in range(len(hs_[i])):
                if _seg_hit(a, b, hs_[i][m_], hs_[i][(m_ + 1) % len(hs_[i])]):
                    raise ValueError(f"구멍 {i} 가 바깥 경계를 가로지른다")

    # ── 1. 슬랩 경계 ────────────────────────────────────────────────────
    xs = sorted({p[0] for lp in loops for p in lp}
                | {snap(x) for x in extra_xs})

    # ── 2. 변을 슬랩 경계에서 분할 → 강화 루프 ──────────────────────────
    rich = []
    for lp in loops:
        out = []
        n = len(lp)
        for i in range(n):
            a, b = lp[i], lp[(i + 1) % n]
            out.append(a)
            if a[0] == b[0]:
                continue                      # 수직변 — 스냅 후라 비트 비교가 성립
            lo, hi = (a[0], b[0]) if a[0] < b[0] else (b[0], a[0])
            # ⚠️ 여유 없이 **순수 부등호**. `lo+Q < x` 로 하면 끝점에서 격자
            # 1칸 안에 있는 슬랩 경계를 못 자른다 — 벽은 통짜인데 캡은 거기서
            # 갈라져 T-접합이 난다. 기어 이뿌리 호에서 실제로 터졌다.
            # 좌표가 전부 스냅돼 있어 경계 == 끝점 비교는 비트 단위로 정확하다.
            cuts = [x for x in xs if lo < x < hi]
            # 분할점 y 도 같은 격자 — 안 그러면 같은 문제가 y 에서 난다
            if a[0] > b[0]:
                cuts.reverse()
            for x in cuts:
                t = (x - a[0]) / (b[0] - a[0])
                out.append((x, snap(a[1] + t * (b[1] - a[1]))))
        # ⚠️ 여기서 simplify_poly 를 부르면 안 된다. 방금 넣은 분할점은
        # 직선 위에 있어서 동일선상 제거에 지워지고, 그러면 벽과 뚜껑이
        # 어긋나 T-접합이 생긴다(열린 에지). 실제로 그렇게 깨졌었다.
        rich.append(out)

    # ── 3. 슬랩별 사다리꼴 ──────────────────────────────────────────────
    segs = []                                 # ((x_l, y_l), (x_r, y_r))
    for lp in rich:
        n = len(lp)
        for i in range(n):
            a, b = lp[i], lp[(i + 1) % n]
            # ⚠️ 수직 판정은 **정확히 0** 이어야 한다. `<= Q` 로 하면 x 차가
            # 격자 1칸(=Q)인 변을 수직으로 오판해 건너뛰고, 그 1칸짜리 슬랩을
            # 아무도 안 덮어 열린 에지가 난다. 기어 이빨 극점에서 실제로 터졌다.
            if a[0] == b[0]:
                continue
            segs.append((a, b) if a[0] < b[0] else (b, a))

    def y_at(sg, x):
        a, b = sg
        d = b[0] - a[0]
        return a[1] if abs(d) < 1e-15 else a[1] + (b[1] - a[1]) * (x - a[0]) / d

    # 슬랩 경계마다 **모든 y 분기점**을 모은다.
    # 이게 없으면 이웃 슬랩의 세로변이 서로 안 맞아 Y 방향 T-접합이 생긴다.
    # (육각 포켓처럼 수직변이 있는 구멍에서 실제로 터졌다)
    breaks = {x: set() for x in xs}
    for lp in rich:
        for px, py in lp:
            if px in breaks:                   # 이미 스냅됐으므로 직접 비교
                breaks[px].add(py)
    for sg in segs:
        for x in (sg[0][0], sg[1][0]):
            if x in breaks:
                breaks[x].add(snap(y_at(sg, x)))

    def side(x, y_lo, y_hi):
        """세로변 위의 점들 (오름차순). 분기점을 끼워 넣는다."""
        ys = [y for y in breaks.get(x, ()) if y_lo + 1e-9 < y < y_hi - 1e-9]
        return [(x, y) for y in [y_lo] + sorted(ys) + [y_hi]]

    def ribbon(mesh, L, R, z, flip):
        """두 세로변(둘 다 오름차순) 사이를 삼각형 띠로 채운다.

        점 개수가 달라도 된다. 진행률이 뒤처진 쪽을 전진시킨다.
        사다리꼴은 항상 볼록이라 이 방식이 항상 유효한 삼각분할을 낸다.
        """
        vi = [mesh.vertex(x, y, z) for x, y in L]
        vj = [mesh.vertex(x, y, z) for x, y in R]
        i = j = 0
        yl0, yl1 = L[0][1], L[-1][1]
        yr0, yr1 = R[0][1], R[-1][1]
        while i < len(L) - 1 or j < len(R) - 1:
            ti = (L[i][1] - yl0) / (yl1 - yl0) if yl1 > yl0 else 1.0
            tj = (R[j][1] - yr0) / (yr1 - yr0) if yr1 > yr0 else 1.0
            if j < len(R) - 1 and (i >= len(L) - 1 or tj <= ti):
                a, b, c = vi[i], vj[j], vj[j + 1]
                j += 1
            else:
                a, b, c = vi[i], vj[j], vi[i + 1]
                i += 1
            mesh.tri(a, c, b) if flip else mesh.tri(a, b, c)

    for k in range(len(xs) - 1):
        xl, xr = xs[k], xs[k + 1]
        # 여유는 반칸 — 한 칸(Q)으로 하면 경계에 '닿기만 하는' 변까지
        # 끌려 들어와 짝수-홀수 짝이 깨진다. 좌표는 스냅돼 있으므로
        # 반칸 여유는 부동소수 표현 오차만 흡수한다.
        span = [sg for sg in segs
                if sg[0][0] <= xl + Q * 0.5 and sg[1][0] >= xr - Q * 0.5]
        if len(span) < 2:
            continue
        xm = (xl + xr) / 2
        span.sort(key=lambda sg: y_at(sg, xm))
        for t in range(0, len(span) - 1, 2):
            lo, hi = span[t], span[t + 1]
            L = side(xl, snap(y_at(lo, xl)), snap(y_at(hi, xl)))
            R = side(xr, snap(y_at(lo, xr)), snap(y_at(hi, xr)))
            if cap_top:
                ribbon(mesh, L, R, z1, False)     # 윗면 +Z
            if cap_bottom:
                ribbon(mesh, L, R, z0, True)      # 아랫면 −Z

    # ── 4. 옆면 — 강화 루프로 만든다 (뚜껑과 같은 분할점을 쓴다) ─────────
    if z1 > z0:                               # z0 == z1 이면 face() 용 — 벽 없음
        for lp in rich:
            vb = [mesh.vertex(x, y, z0) for x, y in lp]
            vt = [mesh.vertex(x, y, z1) for x, y in lp]
            mesh.strip(vb, vt)


def face(mesh: Mesh, outer: list[tuple[float, float]],
         holes: list[list[tuple[float, float]]],
         z: float, up: bool = True, extra_xs: tuple = ()) -> None:
    """구멍 뚫린 **단독 면** — 다층 합집합의 노출 접촉면(선반 고리)용(D-47).

    `plate` 의 캡 기계를 z 하나에서 한 방향으로만 돌린다. 벽은 없다.
    `up=True` 면 법선 +Z (재료가 아래), `False` 면 −Z."""
    plate(mesh, outer, holes, z, z,
          cap_top=up, cap_bottom=not up, extra_xs=extra_xs)


# 원을 다각형으로 근사할 때 허용하는 **현 오차**. `n = π√(r/CHORD_TOL)` 이면
# 새그(sagitta) ≈ r·(π/n)²/2 = CHORD_TOL/2 = 0.05 mm 로 **반지름과 무관하게**
# 일정하다. 따라서 **지름은 최대 CHORD_TOL 만큼 작게** 나온다.
#
# 이 값이 선언돼 있어야 `parts_export` 가 "빌더가 선언한 치수 vs STL 실측"을
# 대조할 때 **허용오차를 추측하지 않고 유도**할 수 있다(D-41).
CHORD_TOL = 0.1              # mm — 지름 기준 최대 축소량


def circle_poly(cx: float, cy: float, r: float, n: int = 0,
                ccw: bool = True) -> list[tuple[float, float]]:
    """원 다각형. n=0 이면 현 오차 `CHORD_TOL` 기준으로 자동."""
    if n <= 0:
        n = max(12, int(math.ceil(math.pi * math.sqrt(r / CHORD_TOL))))
    n += n % 2          # 짝수라야 ±x 극점이 정확히 샘플링된다
    pts = [(cx + r * math.cos(2 * math.pi * i / n),
            cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return pts if ccw else pts[::-1]


def hex_poly(cx: float, cy: float, across_flats: float,
             ang: float = 0.0, ccw: bool = True) -> list[tuple[float, float]]:
    """육각형. across_flats 는 **대변거리**(너트 규격 표기).

    외접원 반지름 = 대변거리 / √3.  (대변거리 = √3 × R)
    """
    R = across_flats / math.sqrt(3.0)
    pts = [(cx + R * math.cos(ang + math.pi / 6 + 2 * math.pi * i / 6),
            cy + R * math.sin(ang + math.pi / 6 + 2 * math.pi * i / 6))
           for i in range(6)]
    return pts if ccw else pts[::-1]


def slot_poly(cx: float, cy: float, length: float, width: float,
              ang: float = 0.0, ccw: bool = True) -> list[tuple[float, float]]:
    """장공(슬롯). 중심간 거리 length, 폭 width 의 스타디움 형상.

    조정 여유가 필요한 볼트 구멍에 쓴다.
    """
    r = width / 2
    half = max(0.0, length / 2 - r)
    # 반원을 n 등분. **짝수여야** 각도 0(=최대 x)이 정확히 샘플링돼
    # 슬롯 전체 길이가 length 와 정확히 일치한다.
    n = max(8, int(math.ceil(math.pi * math.sqrt(r / 0.1)) / 2))
    n += n % 2
    pts = []
    for i in range(n + 1):                      # 오른쪽 반원
        a = -math.pi / 2 + math.pi * i / n
        pts.append((half + r * math.cos(a), r * math.sin(a)))
    for i in range(n + 1):                      # 왼쪽 반원
        a = math.pi / 2 + math.pi * i / n
        pts.append((-half + r * math.cos(a), r * math.sin(a)))
    ca, sa = math.cos(ang), math.sin(ang)
    out = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]
    return out if ccw else out[::-1]


def ring_xy(r: float, n: int, z: float, phase: float = 0.0) -> list[tuple[float, float, float]]:
    """반지름 r 의 원 위 점 n개. 반시계."""
    return [(r * math.cos(phase + 2 * math.pi * i / n),
             r * math.sin(phase + 2 * math.pi * i / n), z) for i in range(n)]


def annulus(mesh: Mesh, r_in: float, r_out: float, z0: float, z1: float,
            n: int) -> None:
    """중공 원통(도넛 기둥). 내경 r_in, 외경 r_out.

    위상: genus 1. 오일러 표수 0.
    """
    if r_in >= r_out:
        raise ValueError(f"내경({r_in})이 외경({r_out}) 이상이다")
    if z1 < z0:
        z0, z1 = z1, z0

    oi = [mesh.vertex(*p) for p in ring_xy(r_out, n, z0)]
    oo = [mesh.vertex(*p) for p in ring_xy(r_out, n, z1)]
    ii = [mesh.vertex(*p) for p in ring_xy(r_in, n, z0)]
    io = [mesh.vertex(*p) for p in ring_xy(r_in, n, z1)]

    mesh.strip(oi, oo)                    # 바깥 옆면 (밖 향함)
    mesh.strip(io, ii)                    # 안쪽 옆면 (안 향함 = 구멍 밖)
    for i in range(n):
        j = (i + 1) % n
        mesh.quad(io[i], oo[i], oo[j], io[j])     # 윗면 +Z (안→밖→둘레)
        mesh.quad(ii[i], ii[j], oi[j], oi[i])     # 아랫면 −Z


def rect_poly(cx: float, cy: float, w: float, h: float,
              ang: float = 0.0) -> list[tuple[float, float]]:
    """중심 (cx,cy), 폭 w × 높이 h 의 직사각형을 ang 만큼 돌린 것. 반시계."""
    ca, sa = math.cos(ang), math.sin(ang)
    out = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
        out.append((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca))
    return out
