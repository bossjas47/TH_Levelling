"""กล่องเครื่องมือของชุดถนนเมือง (city_street): ตัวปั้นหน้าเหลี่ยมประหยัดสามเหลี่ยม + อบแสง/เงาอมลงสีจุด + ชิ้นส่วนตึกและของริมถนนที่ใช้ซ้ำ

แนวคิด
  * Piece = ของ 1 ชิ้น มีสแต็กเมทริกซ์ (`with p.at(x, y, z, rz=...)`) ทุกฟังก์ชันวาดในพิกัดท้องถิ่นนั้น
  * หน้าตึกวาดบนระนาบ y = 0 หันออก −Y แล้วค่อยย้ายไปแปะผนังจริง
  * ก่อนส่งออก `bake` ยิงรังสีคำนวณเงาอม (AO) และแสงจากหลอดไฟ/ป้ายไฟในชิ้นเดียวกัน เก็บเป็นสีจุด
    ผนังมืดจึงมีวงแสงอุ่นรอบร้านค้าโดยไม่ต้องใช้ไฟจริงในเกม
"""
import math
import os
import random
import sys
import zlib
from contextlib import contextmanager

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

F = np.float32

# ---------------------------------------------------------------- บทบาทของช่องสี (ทุกแถวพาเลตใช้ความหมายเดียวกัน)
WALL, TRIM, WALL2, ACC, ACC2, ZINC, IRON, CONC, CONC2, WOODL = range(10)
WOOD, WOODD, LEAFL, LEAF, LEAFD, RUST, CREAM, RED, RUBBER, BLUE = range(10, 20)
STEEL, BRASS, PAINT, GLASS, WARM, BULB, COOL, NEONA, NEONB, NEONC, RIFT, LANT = range(20, 32)

# สีแสงที่อบลงผิวรอบดวงไฟ (เชิงเส้น)
L_WARM = (1.0, 0.70, 0.38)
L_BULB = (1.0, 0.80, 0.52)
L_COOL = (0.58, 0.86, 1.0)
L_RED = (1.0, 0.34, 0.24)
L_RIFT = (0.72, 0.36, 1.0)
L_TEAL = (0.35, 1.0, 0.86)
L_PINK = (1.0, 0.36, 0.62)
L_GREEN = (0.62, 1.0, 0.46)


def unit(a):
    a = np.asarray(a, float)
    n = np.linalg.norm(a)
    return a / n if n > 1e-12 else a


def _hemi(n):
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        r, a = math.sqrt(u), i * 2.399963
        out.append((r * math.cos(a), r * math.sin(a), math.sqrt(1 - u)))
    return np.array(out)


HEMI = _hemi(26)


# ================================================================ ชิ้นงาน
class Piece:
    """ของ 1 ชิ้นในชุด  row = แถวพาเลต  budget = งบสามเหลี่ยม
    amb = แสงพื้นฐานก่อนเจอไฟ (เชิงเส้น)  aod = ระยะเงาอม (ม.)  fade = (z0, z1, ตัวคูณที่ยอด) ไล่มืดขึ้นด้านบน"""

    def __init__(self, name, row=0, budget=500, amb=(0.74, 0.75, 0.86), aod=0.8, aok=0.85, fade=None, ground=0.0, **meta):
        self.name, self.row, self.budget, self.meta = name, row, budget, meta
        self.amb, self.aod, self.aok, self.fade, self.ground = np.array(amb, float), aod, aok, fade, ground
        self.v, self.c, self.f, self.s = [], [], [], []     # หน้าเหลี่ยมคม (จุดไม่ใช้ร่วมกัน)
        self.chunks, self.lights = [], []
        self.T = np.eye(4)
        self.rng = random.Random(zlib.crc32(name.encode()))

    # ---- เมทริกซ์
    @contextmanager
    def at(self, x=0.0, y=0.0, z=0.0, rz=0.0, rx=0.0, ry=0.0, s=1.0, mx=False):
        old = self.T
        sc = np.array([s, s, s] if not hasattr(s, "__len__") else s, float)
        if mx:
            sc = sc * [-1, 1, 1]
        A = np.eye(4)
        A[:3, :3] = S.rot_xyz((rx, ry, rz)).astype(float) * sc
        A[:3, 3] = (x, y, z)
        self.T = old @ A
        try:
            yield self
        finally:
            self.T = old

    def w(self, pts):
        """พิกัดท้องถิ่น -> พิกัดชิ้นงาน"""
        P = np.asarray(pts, float)
        return P @ self.T[:3, :3].T + self.T[:3, 3]

    @property
    def flip(self):
        return np.linalg.det(self.T[:3, :3]) < 0

    # ---- หน้าโพลีกอน
    def poly(self, pts, slot, c=1.0, two=False):
        """หน้าแบน ทวนเข็มเมื่อมองจากด้านนอก  c = ตัวคูณแสง (เลขเดียว / tuple rgb / list ต่อจุด)  two = เห็นสองด้าน"""
        P = self.w(pts)
        n = len(P)
        if isinstance(c, list):
            C = [(k, k, k) if not hasattr(k, "__len__") else tuple(k) for k in c]
        else:
            C = [(c, c, c) if not hasattr(c, "__len__") else tuple(c)] * n
        if self.flip:
            P, C = P[::-1], C[::-1]
        i0 = len(self.v)
        self.v += [tuple(q) for q in P]
        self.c += C
        self.f.append(tuple(range(i0, i0 + n)))
        self.s.append(slot)
        if two:
            i0 = len(self.v)
            self.v += [tuple(q) for q in P[::-1]]
            self.c += C[::-1]
            self.f.append(tuple(range(i0, i0 + n)))
            self.s.append(slot)
        return self

    def box(self, x0, x1, y0, y1, z0, z1, slot, skip="", c=1.0, cb=None, **over):
        """กล่องตามแกน  skip = หน้าที่ไม่ต้องสร้าง (f หน้า b หลัง l −X r +X t บน d ล่าง)  cb = แสงขอบล่าง  over: t=ช่องสี ฯลฯ"""
        lo = c if cb is None else cb
        q = {
            "f": ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)),
            "b": ((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)),
            "l": ((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)),
            "r": ((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)),
            "t": ((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)),
            "d": ((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)),
        }
        for k, p in q.items():
            if k in skip:
                continue
            cc = c if k == "t" else lo if k == "d" else [lo, lo, c, c]
            self.poly(p, over.get(k, slot), cc)
        return self

    def rect(self, x0, x1, z0, z1, slot, y=0.0, c=1.0, two=False):
        """แผ่นหันหน้า −Y"""
        return self.poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], slot, c, two)

    def grid(self, x0, x1, z0, z1, nx, nz, slot, y=0.0, c=1.0):
        """แผ่นหันหน้า −Y ซอยเป็นตาราง ให้วงแสงอบไล่นุ่มขึ้น"""
        X, Z = np.linspace(x0, x1, nx + 1), np.linspace(z0, z1, nz + 1)
        for i in range(nx):
            for k in range(nz):
                self.rect(X[i], X[i + 1], Z[k], Z[k + 1], slot, y, c)
        return self

    def flat(self, x0, x1, y0, y1, z, slot, c=1.0, up=True):
        p = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        return self.poly(p if up else p[::-1], slot, c)

    def wall(self, x0, x1, z0, z1, slot, holes=(), y=0.0, reveal=0.0, rslot=None, rsides="lrtb", c=1.0):
        """ผนังมีช่องเปิด holes = [(x0, x1, z0, z1)]  จุดรอยต่อครบทุกขอบ (ไม่มีรอยแตกแบบตัวที)"""
        zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
        zs = [z for z in zs if z0 - 1e-6 <= z <= z1 + 1e-6]
        bands = []
        for a, b in zip(zs, zs[1:]):
            m = (a + b) / 2
            cut = sorted([(max(h[0], x0), min(h[1], x1)) for h in holes if h[2] < m < h[3]])
            xs, cur = [], x0
            for h0, h1 in cut:
                if h0 > cur + 1e-6:
                    xs.append((cur, h0))
                cur = max(cur, h1)
            if cur < x1 - 1e-6:
                xs.append((cur, x1))
            bands.append((a, b, xs))
        for i, (a, b, xs) in enumerate(bands):
            lo = {e for s in (bands[i - 1][2] if i else []) for e in s}
            hi = {e for s in (bands[i + 1][2] if i + 1 < len(bands) else []) for e in s}
            for p0, p1 in xs:
                pts = [(p0, y, a)] + [(e, y, a) for e in sorted(lo) if p0 + 1e-6 < e < p1 - 1e-6] + [(p1, y, a), (p1, y, b)]
                pts += [(e, y, b) for e in sorted(hi, reverse=True) if p0 + 1e-6 < e < p1 - 1e-6] + [(p0, y, b)]
                self.poly(pts, slot, c)
        if reveal:
            rs = slot if rslot is None else rslot
            for h0, h1, a, b in holes:
                self.reveal(h0, h1, a, b, y, reveal, rs, rsides)
        return self

    def reveal(self, x0, x1, z0, z1, y, d, slot, sides="lrtb", c=1.0, ci=None):
        """ผิวด้านในของช่องเปิด ลึกเข้าไปทาง +Y"""
        ci = c if ci is None else ci
        cc = [c, ci, ci, c]
        if "l" in sides:
            self.poly([(x0, y, z0), (x0, y + d, z0), (x0, y + d, z1), (x0, y, z1)], slot, cc)
        if "r" in sides:
            self.poly([(x1, y, z1), (x1, y + d, z1), (x1, y + d, z0), (x1, y, z0)], slot, cc)
        if "t" in sides:
            self.poly([(x0, y, z1), (x0, y + d, z1), (x1, y + d, z1), (x1, y, z1)], slot, cc)
        if "b" in sides:
            self.poly([(x1, y, z0), (x1, y + d, z0), (x0, y + d, z0), (x0, y, z0)], slot, cc)
        return self

    def prism(self, outline, y0, y1, slot, edge=None, back=False, front=True, c=1.0, sides=True, skip=()):
        """แผ่นหนาจากเส้นรอบรูป (x, z) ทวนเข็มเมื่อมองจากด้านหน้า  หนาจาก y0 (หน้า) ถึง y1  skip = ดัชนีขอบที่ไม่ต้องสร้าง"""
        o = [tuple(q) for q in outline]
        a = sum(o[i][0] * o[(i + 1) % len(o)][1] - o[(i + 1) % len(o)][0] * o[i][1] for i in range(len(o)))
        if a < 0:
            o = o[::-1]
        cc = c if not isinstance(c, list) else None
        if front:
            self.poly([(x, y0, z) for x, z in o], slot, c)
        if back:
            self.poly([(x, y1, z) for x, z in reversed(o)], slot, cc if cc is not None else 1.0)
        if sides:
            e = slot if edge is None else edge
            for i in range(len(o)):
                if i in skip:
                    continue
                (xa, za), (xb, zb) = o[i], o[(i + 1) % len(o)]
                self.poly([(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)], e, cc if cc is not None else 1.0)
        return self

    # ---- เมชจุดร่วม (ผิวโค้ง)
    def add(self, ch, shade=None):
        """รับ S.Chunk ใด ๆ แล้วแปลงด้วยเมทริกซ์ปัจจุบัน"""
        A = self.T[:3, :3]
        ch.v = (np.asarray(ch.v, float) @ A.T + self.T[:3, 3]).astype(F)
        if ch.n is not None:
            q = np.asarray(ch.n, float) @ np.linalg.inv(A)
            ch.n = (q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)).astype(F)
        if self.flip:
            ch.f = [tuple(reversed(tuple(f))) for f in ch.f]
        if shade is not None:
            ch.c = ch.c * F(shade)
        self.chunks += _split_glow(ch)
        return self

    def mesh(self, V, faces, slot, angle=40.0, c=None, fslot=None, normals=None):
        V = np.asarray(V, float)
        C = np.ones((len(V), 3))
        if c is not None:
            c = np.asarray(c, float)
            C = C * (c[:, None] if c.ndim == 1 and len(c) == len(V) else c)
        return self.add(S.Chunk(V, [tuple(f) for f in faces], slot, normals, angle, C, None, fslot))

    def lathe(self, prof, slot, seg=8, at=(0, 0, 0), axis=None, caps=(False, True), fslots=None, angle=50.0, c=None, ph=0.0, arc=1.0, sq=(1, 1)):
        """งานกลึง prof = [(รัศมี, สูง)] ไล่จากล่างขึ้นบน  c = แสงต่อวง  ph = หมุนเฟส (องศา)  arc < 1 = ไม่ครบวง"""
        full = arc >= 0.999
        m = seg if full else seg + 1
        th = [math.radians(ph) + 2 * math.pi * arc * i / seg for i in range(m)]
        V, C, idx = [], [], []
        for k, (r, z) in enumerate(prof):
            cc = 1.0 if c is None else c[k] if hasattr(c, "__len__") else c
            if r < 1e-4:
                idx.append([len(V)] * m)
                V.append((0, 0, z))
                C.append(cc)
            else:
                idx.append(list(range(len(V), len(V) + m)))
                V += [(r * math.cos(t) * sq[0], r * math.sin(t) * sq[1], z) for t in th]
                C += [cc] * m
        faces, fs = [], []
        for k in range(len(prof) - 1):
            for i in range(seg):
                j = (i + 1) % m
                q = []
                for t in (idx[k][i], idx[k][j], idx[k + 1][j], idx[k + 1][i]):
                    if t not in q:
                        q.append(t)
                if len(q) >= 3:
                    faces.append(tuple(q))
                    fs.append(fslots[k] if fslots else slot)
        if full and caps[0] and prof[0][0] > 1e-4:
            faces.append(tuple(reversed(idx[0])))
            fs.append(fslots[0] if fslots else slot)
        if full and caps[1] and prof[-1][0] > 1e-4:
            faces.append(tuple(idx[-1]))
            fs.append(fslots[-1] if fslots else slot)
        C = np.array([(k, k, k) if not hasattr(k, "__len__") else k for k in C], float)
        ch = S.Chunk(V, faces, slot, None, angle, C, None, fs)
        ch.xform(S.basis_from_dir(axis) if axis is not None else None, at)
        return self.add(ch)

    def cyl(self, a, b, r, slot, seg=6, caps=(False, True), r2=None, angle=70.0, c=None):
        """ทรงกระบอก/กรวยตัด จาก a ถึง b"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.linalg.norm(b - a))
        return self.lathe([(r, 0), (r if r2 is None else r2, L)], slot, seg, a, (b - a) / max(L, 1e-9), caps, angle=angle, c=c)

    def tube(self, pts, r, slot, seg=4, caps=(False, False), closed=False, angle=75.0, c=None, ph=45.0):
        """ท่อ/สาย/ราว ตามเส้นหัก  r = ค่าเดียวหรือรายการต่อจุด  seg 3 = สายไฟ 4 = เหล็กกล่อง"""
        P = np.asarray(pts, float)
        n = len(P)
        R = np.full(n, r, float) if not hasattr(r, "__len__") else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r)
        d = [unit(P[(i + 1) % n] - P[i]) for i in range(n if closed else n - 1)]
        T = []
        for i in range(n):
            if closed:
                T.append(unit(d[i - 1] + d[i]))
            else:
                T.append(d[0] if i == 0 else d[-1] if i == n - 1 else unit(d[i - 1] + d[i]))
        ref = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([0, 1.0, 0])
        x = unit(np.cross(ref, T[0]))
        V = []
        for i in range(n):
            if i:                                                    # หมุนกรอบตามมุมเลี้ยว (ฉายตรง ๆ จะยุบเป็นศูนย์ตอนเลี้ยวฉาก)
                v, cs = np.cross(T[i - 1], T[i]), float(T[i - 1] @ T[i])
                if cs > -0.999:
                    x = x * cs + np.cross(v, x) + v * (v @ x) / (1 + cs)
            x = unit(x - T[i] * (x @ T[i]))
            y = np.cross(T[i], x)
            for k in range(seg):
                t = math.radians(ph) + 2 * math.pi * k / seg
                V.append(P[i] + (x * math.cos(t) + y * math.sin(t)) * R[i])
        faces = []
        for i in range(n if closed else n - 1):
            a, b = i * seg, ((i + 1) % n) * seg
            for k in range(seg):
                j = (k + 1) % seg
                faces.append((a + k, a + j, b + j, b + k))
        if caps[0] and not closed:
            faces.append(tuple(range(seg - 1, -1, -1)))
        if caps[1] and not closed:
            faces.append(tuple((n - 1) * seg + k for k in range(seg)))
        cc = None
        if c is not None:
            cc = np.repeat(np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(c)), c), seg) if hasattr(c, "__len__") else np.full(len(V), c)
        return self.mesh(V, faces, slot, angle if seg > 4 else 30.0 if seg == 4 else 10.0, cc)

    def loft(self, secs, slots, closed=True, caps=(None, None), angle=40.0, c=None, skip=()):
        """ลากผิวผ่านหน้าตัด (รายการจุด 3 มิติจำนวนเท่ากัน)  slots = ช่องสีต่อแถบตามแนวหน้าตัด  caps = ช่องสีฝาหัว/ท้าย
        ลำดับจุดในหน้าตัดทวนเข็มเมื่อมองสวนทิศที่ลากไป"""
        m = len(secs[0])
        V = np.array([q for s in secs for q in s], float)
        faces, fs = [], []
        for i in range(len(secs) - 1):
            for k in range(m if closed else m - 1):
                sl = slots[k % len(slots)] if hasattr(slots, "__len__") else slots
                if sl is None or (i, k) in skip:
                    continue
                j = (k + 1) % m
                faces.append((i * m + k, i * m + j, (i + 1) * m + j, (i + 1) * m + k))
                fs.append(sl)
        if caps[0] is not None:
            faces.append(tuple(range(m - 1, -1, -1)))
            fs.append(caps[0])
        if caps[1] is not None:
            faces.append(tuple((len(secs) - 1) * m + k for k in range(m)))
            fs.append(caps[1])
        cc = None if c is None else np.repeat(np.asarray(c, float), m) if len(c) == len(secs) else np.asarray(c, float)
        return self.mesh(V, faces, fs[0] if fs else 0, angle, cc, fs)

    # ---- แสงอบ
    def glow(self, x, y, z, col=L_WARM, r=4.0, pw=1.0):
        q = self.w([(x, y, z)])[0]
        self.lights.append((q, np.array(col, float), r, pw))
        return self

    def _bake(self, chunks):
        V, FC, off = [], [], 0
        for ch in chunks:
            V += [tuple(map(float, q)) for q in ch.v]
            FC += [tuple(int(i) + off for i in f) for f in ch.f]
            off += len(ch.v)
        if self.ground is not None:
            g = self.ground - 0.002
            V += [(-300, -300, g), (300, -300, g), (300, 300, g), (-300, 300, g)]
            FC.append((off, off + 1, off + 2, off + 3))
        tree = BVHTree.FromPolygons(V, FC)
        cache = {}

        def dirs(n):
            k = tuple(np.round(n, 2))
            if k not in cache:
                cache[k] = [Vector(q) for q in HEMI @ S.basis_from_dir(n).astype(float).T]
            return cache[k]

        lights = [(Vector(q), c, r, pw) for q, c, r, pw in self.lights]
        acc, todo = {}, []
        for ch in chunks:
            if ch.slot >= S.GLOW0:
                continue
            vn = ch.n if ch.n is not None else S._vnormals(np.asarray(ch.v, float), ch.f)
            cen = getattr(ch, "cen", None)
            for i in range(len(ch.v)):
                n = unit(vn[i])
                p = np.asarray(ch.v[i], float)
                if cen is not None:
                    g = cen[i] - p
                    L = np.linalg.norm(g)
                    p = p + g * min(0.3, 0.14 / max(L, 1e-6))
                q = Vector(p + n * 0.02)
                occ = 0.0
                for d in dirs(n):
                    h = tree.ray_cast(q, d, self.aod)
                    if h[0] is not None and h[3] < 0.06:       # ทะลุแผ่นแปะบาง ๆ (กระจก ลายป้าย)
                        h = tree.ray_cast(h[0] + d * 0.01, d, self.aod)
                    if h[0] is not None:
                        occ += 1 - 0.6 * h[3] / self.aod
                k = self.amb * (1 - self.aok * occ / len(HEMI))
                if self.fade:
                    t = min(max((p[2] - self.fade[0]) / (self.fade[1] - self.fade[0]), 0), 1)
                    k = k * (1 + (self.fade[2] - 1) * t)
                nv = Vector(n)
                for lp, col, r, pw in lights:
                    d = lp - q
                    L = d.length
                    if L >= r or L < 1e-5:
                        continue
                    nl = max(0.0, (nv.dot(d) / L + 0.3) / 1.3)
                    if nl <= 0:
                        continue
                    vis = 0.15 if tree.ray_cast(q, d / L, max(L - 0.22, 0.01))[0] is not None else 1.0
                    k = k + col * (pw * nl * vis * (1 - (L / r) ** 2) ** 2)
                key = (tuple(np.round(np.asarray(ch.v[i], float), 3)), tuple(np.round(n, 1)))
                a = acc.setdefault(key, [np.zeros(3), 0])
                a[0] += k
                a[1] += 1
                todo.append((ch, i, a))
        for ch, i, (tot, cnt) in todo:             # จุดเดียวกันระนาบเดียวกันได้แสงเท่ากัน ผนังจึงไม่เห็นรอยต่อ
            ch.c[i] = ch.c[i] * (tot / cnt)

    # ---- สร้างวัตถุ
    @property
    def tris(self):
        return sum(len(f) - 2 for f in self.f) + sum(len(f) - 2 for ch in self.chunks for f in ch.f)

    def bounds(self):
        P = np.concatenate([np.asarray(self.v, float).reshape(-1, 3)] + [np.asarray(ch.v, float) for ch in self.chunks])
        return P.min(0), P.max(0)

    def build(self, mat):
        lo = -self.meta.get("below", 0.0)              # ของบนพื้นไม่ทะลุ z = 0  (เสาในน้ำตั้ง below)
        if self.ground is not None:
            self.v = [(x, y, max(z, lo)) for x, y, z in self.v]
            for ch in self.chunks:
                ch.v = np.asarray(ch.v, F).copy()
                ch.v[:, 2] = np.maximum(ch.v[:, 2], lo)
        chunks = list(self.chunks)
        for glow in (False, True):
            ids = [i for i, s in enumerate(self.s) if (s >= S.GLOW0) == glow]
            if not ids:
                continue
            V, C, faces, fs, cen = [], [], [], [], []
            for i in ids:
                f = self.f[i]
                P = [self.v[j] for j in f]
                g = np.mean(P, 0)
                faces.append(tuple(range(len(V), len(V) + len(f))))
                V += P
                C += [self.c[j] for j in f]
                cen += [g] * len(f)
                fs.append(self.s[i])
            ch = S.Chunk(V, faces, fs[0], None, 1.0, np.array(C, float), None, fs)
            ch.cen = np.array(cen)
            chunks.append(ch)
        self._bake(chunks)
        m = M.Model(self.name, material=mat, row=self.row, ao=0)
        for ch in chunks:
            m.add(ch)
        ob = m.build(None, obj_name=self.name)
        if ob["tris"] > self.budget:
            print(f"!! {self.name} เกินงบ {ob['tris']} > {self.budget}")
        return ob


def _split_glow(ch):
    """แยกหน้าเรืองแสงออกจากหน้าปกติ เพื่อไม่ให้แสงอบไปทับสีเรือง"""
    fs = ch.fslot or [ch.slot] * len(ch.f)
    g = [s >= S.GLOW0 for s in fs]
    if all(g) or not any(g):
        ch.slot = fs[0]
        return [ch]
    out = []
    for want in (False, True):
        ids = [i for i, k in enumerate(g) if k == want]
        used = sorted({int(j) for i in ids for j in ch.f[i]})
        mp = {j: k for k, j in enumerate(used)}
        out.append(S.Chunk(ch.v[used], [tuple(mp[int(j)] for j in ch.f[i]) for i in ids], fs[ids[0]],
                           None if ch.n is None else ch.n[used], ch.angle, ch.c[used], None, [fs[i] for i in ids]))
    return out


# ================================================================ รูปทรง 2 มิติ
def circle(cx, cz, r, n=10, ph=0.0, rz=None):
    rz = r if rz is None else rz
    return [(cx + r * math.cos(ph + 2 * math.pi * i / n), cz + rz * math.sin(ph + 2 * math.pi * i / n)) for i in range(n)]


def arch(x0, x1, z0, z1, n=4, rise=None):
    """กรอบหัวโค้ง: สี่เหลี่ยม + โค้งบน  ทวนเข็ม"""
    r = (x1 - x0) / 2
    h = r if rise is None else rise
    cx = (x0 + x1) / 2
    return [(x0, z0), (x1, z0)] + [(cx + r * math.cos(math.pi * i / n), z1 - h + h * math.sin(math.pi * i / n)) for i in range(n + 1)]


def jag(a, b, n, amp, rng, axis=1):
    """เส้นแตกหยัก ๆ จาก a ไป b (รวมปลาย)"""
    out = [tuple(a)]
    for i in range(1, n):
        t = i / n + rng.uniform(-0.25, 0.25) / n
        q = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]
        q[axis] += rng.uniform(-amp, amp)
        out.append(tuple(q))
    out.append(tuple(b))
    return out


# ================================================================ ชิ้นส่วนตึก (วาดบนระนาบ y=0 หันออก −Y)
def stroke(p, pts, w, slot, y=0.0, closed=False, c=1.0):
    """เส้นแบนกว้าง w ตามจุด (x, z) มุมต่อเนียน ใช้ทำหลอดนีออน กรอบ ลายป้าย"""
    P = np.asarray(pts, float)
    n = len(P)
    d = [unit(P[(i + 1) % n] - P[i]) for i in range(n if closed else n - 1)]
    L, R = [], []
    for i in range(n):
        a = d[i - 1] if (closed or i > 0) else d[0]
        b = d[i % len(d)] if (closed or i < n - 1) else d[-1]
        t = unit(a + b) if np.linalg.norm(a + b) > 1e-6 else a
        m = np.array([-t[1], t[0]])
        k = 1 / max(0.5, float(m @ np.array([-a[1], a[0]])))
        L.append(P[i] + m * w / 2 * k)
        R.append(P[i] - m * w / 2 * k)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        p.poly([(R[i][0], y, R[i][1]), (R[j][0], y, R[j][1]), (L[j][0], y, L[j][1]), (L[i][0], y, L[i][1])], slot, c)


def ledge(p, x0, x1, z, h, d, slot, ends="", c=1.0, y=0.0):
    """บัวปูน/ขอบพื้นยื่น (ไม่มีหน้าหลัง)  ends = 'lr' ถ้าต้องเห็นหัวท้าย"""
    p.box(x0, x1, y - d, y, z, z + h, slot, skip="b" + "".join(k for k in "lr" if k not in ends), c=c)


def frame(p, x0, x1, z0, z1, w, d, slot, y=0.0, sill=None, inner=True):
    """กรอบหน้าต่างนูน d: หน้ากรอบ 4 แถบ + ขอบใน"""
    a = [(x0 - w, z0 - w), (x1 + w, z0 - w), (x1 + w, z1 + w), (x0 - w, z1 + w)]
    b = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    f = y - d
    for i in range(4):
        j = (i + 1) % 4
        p.poly([(a[i][0], f, a[i][1]), (a[j][0], f, a[j][1]), (b[j][0], f, b[j][1]), (b[i][0], f, b[i][1])], slot)
        p.poly([(a[i][0], f, a[i][1]), (a[i][0], y, a[i][1]), (a[j][0], y, a[j][1]), (a[j][0], f, a[j][1])], slot)
    if inner:
        p.reveal(x0, x1, z0, z1, f, d, slot)
    if sill:
        ledge(p, x0 - w * 1.8, x1 + w * 1.8, z0 - w - sill, sill, d + 0.10, slot, "lr", y=y)


def pane(p, x0, x1, z0, z1, slot, y=0.0, mv=1, mh=1, bar=0.05, bslot=IRON, c=None, curtain=0.0, k=1.0, deco=""):
    """กระจก + เส้นแบ่งบาน  ช่องเรืองแสงไล่สว่างจากเพดานลงพื้นห้อง  k = ความสว่างห้อง
    curtain = สัดส่วนผ้าม่านบังด้านซ้าย  deco: blind มู่ลี่ครึ่งบน, cat แมวริมหน้าต่าง, plant กระถางเงาดำ, man เงาคนหลังม่าน"""
    lite = slot >= S.GLOW0
    if c is None:
        c = [0.26 * k, 0.26 * k, 0.92 * k, 0.92 * k] if lite else 1.0
    xa = x0
    if curtain > 0 and lite:
        xa = x0 + (x1 - x0) * curtain
        p.rect(x0, xa, z0, z1, slot, y, [0.13 * k, 0.17 * k, 0.40 * k, 0.30 * k])
    p.rect(xa, x1, z0, z1, slot, y, c)
    w, h, xm = x1 - x0, z1 - z0, (xa + x1) / 2
    if deco == "blind":
        zb = z1 - h * p.rng.uniform(0.32, 0.5)
        p.rect(xa, x1, zb, z1, slot, y - 0.008, [0.45 * k, 0.45 * k, 0.2 * k, 0.2 * k])
        p.rect(xa, x1, zb - 0.04, zb, bslot, y - 0.010)
    elif deco == "cat":
        q = [(-0.13, 0), (0.12, 0), (0.13, 0.13), (0.07, 0.24), (0.085, 0.37), (0.04, 0.33), (-0.01, 0.33), (-0.055, 0.37), (-0.045, 0.24), (-0.12, 0.13)]
        p.poly([(xm + u, y - 0.012, z0 + v) for u, v in q], RUBBER)
        p.poly([(xm + 0.10, y - 0.012, z0), (xm + 0.34, y - 0.012, z0 + 0.03), (xm + 0.30, y - 0.012, z0 + 0.08), (xm + 0.10, y - 0.012, z0 + 0.06)], RUBBER)
    elif deco == "plant":
        for u, v, t in ((-0.16, 0.42, 0.11), (0.02, 0.55, 0.1), (0.18, 0.38, 0.11)):
            p.poly([(xm - 0.03, y - 0.012, z0 + 0.14), (xm + 0.03, y - 0.012, z0 + 0.14), (xm + u + t * 0.4, y - 0.012, z0 + v * 0.75), (xm + u * 1.2, y - 0.012, z0 + v), (xm + u - t * 0.4, y - 0.012, z0 + v * 0.7)], LEAFD)
        p.rect(xm - 0.1, xm + 0.1, z0, z0 + 0.17, RUBBER, y - 0.022)
    elif deco == "man":
        q = [(-0.30, 0), (0.30, 0), (0.27, 0.42), (0.10, 0.54), (0.13, 0.66), (0.08, 0.80), (-0.04, 0.82), (-0.11, 0.70), (-0.08, 0.54), (-0.25, 0.42)]
        p.poly([(xm + u, y - 0.012, z0 + v) for u, v in q], slot if lite else RUBBER, 0.07)
    f = y - 0.03
    for i in range(1, mv + 1):
        x = x0 + w * i / (mv + 1)
        p.rect(x - bar / 2, x + bar / 2, z0, z1, bslot, f)
    for i in range(1, mh + 1):
        z = z0 + h * i / (mh + 1)
        p.rect(x0, x1, z - bar / 2, z + bar / 2, bslot, f - 0.004)


def shutter(p, x0, x1, z0, z1, n, slot=ZINC, y=0.0, d=0.05, c=1.0):
    """ประตูเหล็กม้วน: ลอนนอนเอียงสลับ"""
    h = (z1 - z0) / n
    for i in range(n):
        a = z0 + h * i
        m = a + h * 0.62
        k = c * (0.62 + 0.38 * (i + 1) / n)
        p.poly([(x0, y, a), (x1, y, a), (x1, y - d, m), (x0, y - d, m)], slot, k * 0.72)
        p.poly([(x0, y - d, m), (x1, y - d, m), (x1, y, a + h), (x0, y, a + h)], slot, k)


def bars(p, x0, x1, z0, z1, nv, nh, slot=IRON, y=0.0, w=0.045, two=False):
    """ลูกกรงแบน"""
    for i in range(nv):
        x = x0 + (x1 - x0) * (i + 0.5) / nv
        p.rect(x - w / 2, x + w / 2, z0, z1, slot, y, 1.0, two)
    for i in range(nh):
        z = z0 + (z1 - z0) * (i / max(nh - 1, 1))
        z = min(max(z, z0 + w / 2), z1 - w / 2)
        p.rect(x0, x1, z - w / 2, z + w / 2, slot, y - 0.012, 1.0, two)


def cage(p, x0, x1, z0, z1, d, nv=6, nh=3, slot=IRON, w=0.045, y=0.0, floor=True):
    """กรงเหล็กดัดยื่นหน้าต่าง: หน้า + สองข้าง + พื้นตะแกรง"""
    f = y - d
    bars(p, x0, x1, z0, z1, nv, nh, slot, f, w)
    for x, sg in ((x0, -1), (x1, 1)):
        for z in [z0 + w / 2 + (z1 - z0 - w) * i / max(nh - 1, 1) for i in range(nh)]:
            q = [(x, y, z - w / 2), (x, f, z - w / 2), (x, f, z + w / 2), (x, y, z + w / 2)]
            p.poly(q if sg < 0 else q[::-1], slot)
        q = [(x, f + w, z0), (x, f, z0), (x, f, z1), (x, f + w, z1)]
        p.poly(q if sg < 0 else q[::-1], slot)
    if floor:
        p.box(x0, x1, f, y, z0 - 0.05, z0, slot, skip="blr")
    p.poly([(x0, f, z1), (x1, f, z1), (x1, y, z1 + d * 0.35), (x0, y, z1 + d * 0.35)], ZINC, 0.8)


def awning(p, x0, x1, zt, zf, d, n, a=ACC, b=ACC2, val=0.24, y=0.0, sag=0.05, sides=True, struts=True):
    """กันสาดผ้าใบลายทาง: ผืนบนแอ่นเล็กน้อย ใต้ผืน ระบายชายหยัก"""
    X = np.linspace(x0, x1, n + 1)
    zm = (zt + zf) / 2 - sag
    for i in range(n):
        s = a if i % 2 == 0 else b
        xa, xb = X[i], X[i + 1]
        p.poly([(xa, y - d / 2, zm), (xb, y - d / 2, zm), (xb, y, zt), (xa, y, zt)], s, 0.8)
        p.poly([(xa, y - d, zf), (xb, y - d, zf), (xb, y - d / 2, zm), (xa, y - d / 2, zm)], s)
        xm = (xa + xb) / 2
        if val:
            p.poly([(xa, y - d, zf - val * 0.62), (xm, y - d - 0.02, zf - val), (xb, y - d, zf - val * 0.62), (xb, y - d, zf), (xa, y - d, zf)], s, [0.8, 0.7, 0.8, 1, 1])
    p.poly([(x0, y, zt - 0.02), (x1, y, zt - 0.02), (x1, y - d, zf - 0.02), (x0, y - d, zf - 0.02)], a, 0.9)
    if sides:
        for x, sg in ((x0, -1), (x1, 1)):
            q = [(x, y, zf), (x, y - d, zf), (x, y - d / 2, zm), (x, y, zt)]
            p.poly(q if sg < 0 else q[::-1], a, 0.8, two=True)


def tin(p, x0, x1, zt, zf, d, n, slot=ZINC, y=0.0, rib=0.05, two=True, lip=0.10, c=1.0):
    """แผ่นสังกะสีลอน: ขอบบนที่ y สูง zt ลาดลงไปทาง −Y ระยะ d ถึงขอบล่างสูง zf"""
    X = np.linspace(x0, x1, 2 * n + 1)
    for i in range(2 * n):
        ra, rb = (0, rib) if i % 2 == 0 else (rib, 0)
        k = c * (1.0 if i % 2 == 0 else 0.72)
        p.poly([(X[i], y - d, zf + ra), (X[i + 1], y - d, zf + rb), (X[i + 1], y, zt + rb), (X[i], y, zt + ra)], slot, [k, k, k * 0.8, k * 0.8])
    if lip:
        p.poly([(x0, y - d, zf - lip), (x1, y - d, zf - lip), (x1, y - d, zf + rib * 0.5), (x0, y - d, zf + rib * 0.5)], slot, 0.7, two=two)
    if two:
        p.poly([(x0, y, zt - 0.01), (x1, y, zt - 0.01), (x1, y - d, zf - 0.01), (x0, y - d, zf - 0.01)], slot, 0.7)


def shed(p, x0, x1, y0, y1, z0, za, zb, slot, c=1.0):
    """ผนังเพิงสี่ด้านหัวเอียงตามหลังคา: หน้า (y0) สูงถึง za หลัง (y1) สูงถึง zb"""
    p.poly([(x0, y0, z0), (x1, y0, z0), (x1, y0, za), (x0, y0, za)], slot, c)
    p.poly([(x1, y1, z0), (x0, y1, z0), (x0, y1, zb), (x1, y1, zb)], slot, c)
    p.poly([(x1, y0, z0), (x1, y1, z0), (x1, y1, zb), (x1, y0, za)], slot, c)
    p.poly([(x0, y1, z0), (x0, y0, z0), (x0, y0, za), (x0, y1, zb)], slot, c)


def parapet(p, x0, x1, y0, y1, z0, z1, slot, th=0.25, inner=None, c=1.0):
    """ขอบกันตกรอบดาดฟ้า: ผิวนอก หลังขอบ ผิวใน (24 tris)"""
    o = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    n = [(x0 + th, y0 + th), (x1 - th, y0 + th), (x1 - th, y1 - th), (x0 + th, y1 - th)]
    for i in range(4):
        j = (i + 1) % 4
        p.poly([(*o[i], z0), (*o[j], z0), (*o[j], z1), (*o[i], z1)], slot, c)
        p.poly([(*o[i], z1), (*o[j], z1), (*n[j], z1), (*n[i], z1)], slot, c)
        p.poly([(*n[i], z1), (*n[j], z1), (*n[j], z0), (*n[i], z0)], slot if inner is None else inner, c * 0.8)


def aircon(p, x, z, y=0.0, w=0.84, h=0.60, d=0.34, slot=CREAM, drip=0.0):
    """คอมแอร์แขวนผนัง: กล่อง พัดลมแปดเหลี่ยม ขาเหล็ก คราบน้ำหยด"""
    x0, x1 = x - w / 2, x + w / 2
    p.box(x0, x1, y - d, y, z, z + h, slot, skip="b", c=0.95, cb=0.75)
    cx = x - w * 0.14
    p.poly([(q[0], y - d - 0.012, q[1]) for q in circle(cx, z + h / 2, h * 0.40, 8, math.pi / 8)], IRON, 0.8)
    p.poly([(q[0], y - d - 0.022, q[1]) for q in circle(cx, z + h / 2, h * 0.13, 4, 0)], slot, 0.7)
    p.rect(x1 - w * 0.2, x1 - w * 0.06, z + h * 0.2, z + h * 0.8, IRON, y - d - 0.012, 1.2)
    if drip:
        p.poly([(x0 + 0.1, y - 0.006, z), (x0 + 0.16, y - 0.006, z - drip), (x0 + 0.24, y - 0.006, z - drip * 0.8), (x0 + 0.34, y - 0.006, z)][::1], WALL2, 0.55)


def pot(p, x, y, z, r=0.17, h=0.26, slot=RUST, seg=5):
    p.lathe([(r * 0.72, 0), (r, h)], slot, seg, (x, y, z), caps=(False, False), angle=20)
    p.lathe([(r * 0.92, 0)] + [(0, 0.0)], WOODD, seg, (x, y, z + h - 0.03), caps=(False, False), c=0.5)


def tank(p, x, y, z, r=0.62, h=1.5, stand=0.45, seg=7, slot=STEEL):
    """ถังน้ำสแตนเลสบนดาดฟ้า + แท่นเหล็ก (~57 tris)"""
    if stand:
        k = r * 0.72
        p.box(x - k, x + k, y - k, y + k, z, z + stand, IRON, skip="dt", cb=0.4)
    p.lathe([(r, 0), (r * 0.97, h * 0.48), (r, h * 0.82), (r * 0.36, h)], slot, seg, (x, y, z + stand), angle=55, c=[0.45, 0.95, 0.7, 1.0])


def dish(p, x, y, z, r=0.42, rz=0.0, slot=CREAM):
    """จานดาวเทียม"""
    with p.at(x, y, z, rz=rz):
        p.tube([(0, 0, 0), (0, -0.05, 0.66)], 0.035, IRON, 3)
        with p.at(0, -0.12, 0.72, rx=55):
            p.lathe([(0.0, 0.0), (r, 0.15)], slot, 7, caps=(False, False), angle=60, c=0.8)
            p.lathe([(r, 0.151), (0.0, 0.02)], slot, 7, caps=(False, False), angle=60)
        p.tube([(0, -0.18, 0.76), (0, -0.50, 1.02)], 0.02, IRON, 3)


def octa(p, x, y, z, r, slot, c=1.0, rz=1.0, seg=4):
    """หลอดไฟ/ผลไม้จิ๋ว 8 หน้า"""
    p.lathe([(0, -r * rz), (r, 0), (0, r * rz)], slot, seg, (x, y, z), caps=(False, False), angle=10 if seg < 5 else 80, c=c)


def bulb(p, x, y, z, r=0.07, slot=BULB, col=L_BULB, rng=2.6, pw=0.9, drop=0.0):
    if drop:
        p.tube([(x, y, z + drop), (x, y, z + r * 0.6)], 0.012, RUBBER, 3)
    octa(p, x, y, z, r, slot, rz=1.25)
    p.glow(x, y, z, col, rng, pw)


def cable(p, a, b, sag=0.3, n=5, r=0.018, slot=RUBBER):
    a, b = np.asarray(a, float), np.asarray(b, float)
    P = [a + (b - a) * t - np.array([0, 0, sag * 4 * t * (1 - t)]) for t in np.linspace(0, 1, n)]
    p.tube(P, r, slot, 3)
    return P


def bulbs_on(p, a, b, sag=0.3, n=5, r=0.055, slot=BULB, col=L_BULB, rng=2.2, pw=0.55, wire=True):
    """สายไฟประดับห้อยหลอด"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if wire:
        cable(p, a, b, sag, max(n, 4))
    for i in range(n):
        t = (i + 0.5) / n
        q = a + (b - a) * t - np.array([0, 0, sag * 4 * t * (1 - t) + r * 1.4])
        octa(p, *q, r, slot, seg=3, rz=1.3)
        if col is not None and i % 2 == 0:
            p.glow(*q, col, rng, pw)


def lantern(p, x, y, z, r=0.22, slot=LANT, seg=6, drop=0.0, col=L_RED, rng=2.8, pw=0.9, rz=0.9, fine=False):
    """โคมผ้า/กระดาษห้อย (~36 tris, fine ~60)  จุดแขวน = z + r*rz + drop"""
    h = r * rz
    if drop:
        p.tube([(x, y, z + h + drop), (x, y, z + h)], 0.014, RUBBER, 3)
    if fine:
        body = [(r * 0.42, -h), (r * 0.90, -h * 0.55), (r, 0), (r * 0.90, h * 0.55), (r * 0.42, h)]
        cc = [0.25, 0.7, 1.0, 0.75, 0.22]
    else:
        body = [(r * 0.45, -h), (r, -h * 0.38), (r, h * 0.38), (r * 0.45, h)]
        cc = [0.25, 0.95, 0.85, 0.22]
    p.lathe(body, slot, seg, (x, y, z), caps=(False, False), angle=10, c=cc)
    ring = [(x + r * 0.45 * math.cos(2 * math.pi * k / seg), y + r * 0.45 * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    p.poly([(*q, z + h) for q in ring], BRASS)
    p.lathe([(0, -h - r * 0.95), (r * 0.45, -h)], BRASS, seg, (x, y, z), caps=(False, False), angle=10)
    if col is not None:
        p.glow(x, y, z, col, rng, pw)


# ================================================================ พืช
_PHI = (1 + 5 ** 0.5) / 2
ICO_V = np.array([unit(q) for q in [(-1, _PHI, 0), (1, _PHI, 0), (-1, -_PHI, 0), (1, -_PHI, 0), (0, -1, _PHI), (0, 1, _PHI), (0, -1, -_PHI), (0, 1, -_PHI), (_PHI, 0, -1), (_PHI, 0, 1), (-_PHI, 0, -1), (-_PHI, 0, 1)]])
ICO_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]


def clump(p, x, y, z, r, n=14, leaf=0.62, sq=(1, 1, 0.8), core=True, low=-0.45, wid=0.62, slots=(LEAFL, LEAF, LEAFD), flare=0.05, jit=0.45, corek=0.90, cseg=None):
    """พุ่มใบไม้: แกนเหลี่ยมสองเฉด + ใบว่าวใหญ่เรียงซ้อนแบบเกล็ดแนบผิว ปลายใบเลยขอบให้เงารูปหยัก  leaf = ความยาวใบเทียบรัศมี"""
    rng = p.rng
    sq = np.array(sq, float)
    c = np.array([x, y, z], float)
    if core:
        if cseg:
            p.lathe([(0, -r * corek * sq[2]), (r * corek * (sq[0] + sq[1]) / 2, 0), (0, r * corek * sq[2])], slots[2], cseg, (x, y, z), caps=(False, False), angle=80)
        else:
            V = ICO_V * [[1 + rng.uniform(-0.09, 0.09)] for _ in ICO_V] * sq * r * corek + c
            fs = [slots[1] if ICO_V[list(f)].mean(0)[2] > 0.30 else slots[2] for f in ICO_F]
            p.mesh(V, ICO_F, slots[2], normals=np.array([unit(q) for q in ICO_V / sq]), fslot=fs, c=[0.62 + 0.40 * (q[2] + 1) / 2 for q in ICO_V])
    V, fc, N, fs, C = [], [], [], [], []
    ga = math.pi * (3 - 5 ** 0.5)
    off = rng.uniform(0, 6.28)
    for i in range(n):
        h = 1 - (1 - low) * (i + 0.5) / n
        a = off + i * ga + rng.uniform(-0.2, 0.2)
        k = math.sqrt(max(0, 1 - h * h))
        d = np.array([k * math.cos(a), k * math.sin(a), h])
        o = c + d * sq * r * rng.uniform(0.86, 0.95)
        nn = unit(d / sq)
        dn = np.array([0, 0, -1.0]) - nn * (-nn[2])
        if np.linalg.norm(dn) < 0.25:
            dn = np.array([math.cos(a), math.sin(a), 0]) - nn * (nn @ np.array([math.cos(a), math.sin(a), 0]))
        dn = unit(dn)
        sd = np.cross(nn, dn)
        w = rng.uniform(-jit, jit) * 1.6
        dn, sd = dn * math.cos(w) + sd * math.sin(w), sd * math.cos(w) - dn * math.sin(w)
        L = leaf * r * rng.uniform(0.8, 1.25)
        b = o - dn * L * 0.50 - nn * r * 0.10                       # โคนจมในแกน
        t = o + dn * L * 0.62 - nn * L * 0.10 + nn * L * flare * rng.uniform(0.5, 1.5)
        m = o + nn * L * 0.10 + dn * L * 0.02
        i0 = len(V)
        s1, s2 = m + sd * L * wid * 0.5 - nn * L * 0.12, m - sd * L * wid * 0.5 - nn * L * 0.12
        V += [b, s1, t, b, t, s2]
        q1, q2 = unit(nn + sd * 0.50), unit(nn - sd * 0.50)
        N += [q1, q1, q1, q2, q2, q2]
        s = slots[0] if h + rng.uniform(-0.22, 0.22) > 0.42 else slots[1] if h + rng.uniform(-0.2, 0.2) > -0.25 else slots[2]
        v = rng.uniform(0.85, 1.12)
        C += [0.60 * v, 1.0 * v, 1.12 * v, 0.60 * v, 1.12 * v, 0.88 * v]
        f1, f2 = (i0, i0 + 1, i0 + 2), (i0 + 3, i0 + 4, i0 + 5)
        if np.cross(s1 - b, t - b) @ nn < 0:
            f1, f2 = f1[::-1], f2[::-1]
        fc += [f1, f2]
        fs += [s, s]
    p.mesh(V, fc, slots[1], normals=np.array(N), fslot=fs, c=C)


def blade(p, base, d, L, w, bend, slot, n=3, c=(0.7, 1.0), two=True, up=(0, 0, 1)):
    """ใบยาวโค้งลง (ปาล์ม กล้วย เฟิน): สันกลาง 2 แถบ  d = ทิศชี้ออก  bend = ระยะปลายตก"""
    base, d, up = np.asarray(base, float), unit(d), np.asarray(up, float)
    sd = unit(np.cross(d, up)) if np.linalg.norm(np.cross(d, up)) > 1e-3 else np.array([1.0, 0, 0])
    V, C = [], []
    for i in range(n + 1):
        t = i / n
        q = base + d * L * t + np.array([0, 0, -bend * t * t])
        k = w * math.sin(math.pi * min(0.12 + 0.88 * t, 1.0)) ** 0.7 if i < n else 0.0
        V += [q - sd * k / 2 - np.array([0, 0, k * 0.16]), q, q + sd * k / 2 - np.array([0, 0, k * 0.16])]
        C += [c[0] + (c[1] - c[0]) * t] * 3
    fc = []
    for i in range(n):
        a, b = i * 3, i * 3 + 3
        if i == n - 1:
            fc += [(a, a + 1, b + 1), (a + 1, a + 2, b + 1)]
        else:
            fc += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1)]
    q = [np.asarray(V[k]) for k in fc[0][:3]]
    if np.cross(q[1] - q[0], q[2] - q[0])[2] < 0:
        fc = [tuple(reversed(f)) for f in fc]
    p.mesh(V, fc, slot, 30, C)
    if two:
        p.mesh(np.asarray(V) - np.array([0, 0, 0.004]), [tuple(reversed(f)) for f in fc], slot, 30, np.asarray(C) * 0.6)


def kite(p, b, d, n, L, w, slot, c=1.0):
    """ใบเดี่ยวรูปว่าว โคน b ชี้ไปทาง d หันหน้าไปทาง n"""
    b, d, n = np.asarray(b, float), unit(d), unit(n)
    s = unit(np.cross(n, d))
    m = b + d * L * 0.42 + n * L * 0.10
    t = b + d * L
    p.poly([b, m - s * w / 2, t], slot, c)
    p.poly([b, t, m + s * w / 2], slot, c if isinstance(c, list) else c * 0.82)


def vine(p, x, y, z, L, n=7, leaf=0.26, slots=(LEAFL, LEAF, LEAFD), sway=0.12, flower=None):
    """ไม้เลื้อยห้อยหน้าผนัง: ใบว่าวสลับซ้ายขวาไล่ลงล่าง"""
    for i in range(n):
        t = (i + 0.3) / n
        sg = 1 if i % 2 else -1
        s = slots[0] if i < n * 0.4 and i % 2 else slots[1] if i % 3 else slots[2]
        if flower is not None and i % 3 == 1:
            s = flower
        kite(p, (x + sway * math.sin(i * 1.7) + 0.0, y - 0.02 * (i % 3), z - L * t), (sg * 0.8, -0.35, -0.75), (sg * 0.25, -1, 0.35), leaf * p.rng.uniform(0.85, 1.25), leaf * 0.62, s)


def rosette(p, x, y, z, r, n=7, lift=0.8, wid=0.34, slots=(LEAFL, LEAF, LEAFD), arch_=0.35, c=1.0, two=True):
    """ไม้กระถางใบแหลมแผ่รัศมี (4 tris/ใบ เห็นสองด้าน)  lift = ความชัน 0 แบน .. 2 ตั้ง"""
    off = p.rng.uniform(0, 6.28)
    for i in range(n):
        a = off + 2 * math.pi * i / n + p.rng.uniform(-0.2, 0.2)
        L = r * p.rng.uniform(0.8, 1.15)
        up = lift * (1.35 if i % 2 else 0.75)
        d = unit((math.cos(a), math.sin(a), up))
        sd = np.array([-math.sin(a), math.cos(a), 0]) * L * wid / 2
        b = np.array([x, y, z], float)
        m = b + d * L * 0.55 + np.array([0, 0, L * arch_ * 0.22])
        t = b + d * L + np.array([0, 0, -L * arch_ * 0.45])
        s = slots[0] if i % 3 == 0 else slots[1]
        q = np.array([0, 0, L * 0.05])
        for k, tri in enumerate(([b, m - sd + q, t], [b, t, m + sd + q])):
            u = np.cross(np.asarray(tri[1]) - tri[0], np.asarray(tri[2]) - tri[0])
            if u[2] < 0:
                tri = tri[::-1]
            p.poly(tri, s, [c * (0.6 if np.allclose(v, b) else 1.0) for v in tri])
            if two:
                p.poly(tri[::-1], slots[2], c * 0.9)


def hedge(p, x0, x1, y, z, h, d, n, slots=(LEAFL, LEAF, LEAFD), droop=0.12, back=False, flower=None):
    """พุ่มแนวยาวในกระบะ n ใบ: ใบแหลมพับครึ่ง (อ่อน/เข้ม) คั่นด้วยร่องมืด (~8 tris ต่อใบ)  หน้า −Y"""
    r = p.rng.uniform
    m = 2 * n
    X = np.linspace(x0, x1, m + 1)
    top, fr = [], []
    for i in range(m + 1):
        pk = i % 2
        top.append((X[i] + (r(-0.06, 0.06) if 0 < i < m else 0), y + (r(-0.14, 0.02) if pk else 0), z + h * (r(0.75, 1.25) if pk else r(0.32, 0.5))))
        fr.append((X[i] + (r(-0.03, 0.03) if 0 < i < m else 0), y - d * (r(0.95, 1.25) if pk else r(0.5, 0.65)), z + (r(0.0, 0.10) * h if pk else -droop * r(0.4, 1.4))))
    for j in range(1, m, 2):
        s1 = flower if flower is not None and j % 3 == 1 else slots[0]
        p.poly([fr[j - 1], fr[j], top[j]], s1, [0.6, 0.85, 1.0])
        p.poly([fr[j], fr[j + 1], top[j]], slots[1], [0.85, 0.6, 1.0])
        p.poly([fr[j - 1], top[j], top[j - 1]], slots[2], [0.7, 1.0, 0.8])
        p.poly([fr[j + 1], top[j + 1], top[j]], slots[2], [0.7, 0.8, 1.0])
    if back:
        bk = [(q[0], y + d * 0.5, z) for q in fr]
        for i in range(m):
            p.poly([bk[i + 1], bk[i], top[i], top[i + 1]], slots[2])


def snake(p, x, y, z, h, n=5, slots=(LEAF, LEAFL)):
    """ลิ้นมังกร: ใบดาบตั้ง"""
    for i in range(n):
        a = i * 2.4 + p.rng.uniform(-0.3, 0.3)
        o = np.array([x + 0.07 * math.cos(a), y + 0.07 * math.sin(a), z])
        t = o + np.array([math.cos(a) * h * 0.28, math.sin(a) * h * 0.28, h * p.rng.uniform(0.75, 1.15)])
        sd = np.array([-math.sin(a), math.cos(a), 0]) * h * 0.09
        m = (o * 0.55 + t * 0.45)
        p.poly([o, m + sd, t, m - sd], slots[i % 2], [0.6, 0.9, 1.0, 0.9], two=True)


def cloth(p, x, z, w, h, slot, y=0.0, sw=0.05, c=1.0):
    """ผ้าตากบนราว เห็นสองด้าน"""
    p.poly([(x - w / 2, y + sw, z - h), (x + w / 2, y - sw, z - h * p.rng.uniform(0.92, 1.05)), (x + w / 2, y, z), (x - w / 2, y, z)], slot, [c * 0.75, c * 0.75, c, c], two=True)


# ================================================================ ผลึกรอยแยก หิน เหล็กเส้น
def crystal(p, base, d, L, r, seg=5, slot=RIFT, c0=0.03, c1=0.75, twist=0.0, flat=0.78, tip=0.30, edge=0.0, seed=None):
    """ผลึกแท่งเหลี่ยม: โคนมืด ปลายสว่าง หน้าเข้ม/อ่อนสลับ  tip = สัดส่วนส่วนแหลม  edge = ความกว้างสันเรืองแสง (0 = ไม่มี)"""
    rng = p.rng if seed is None else random.Random(seed)
    base, d = np.asarray(base, float), unit(d)
    B = S.basis_from_dir(d).astype(float)
    ph = rng.uniform(0, 6.28)
    ang = [ph + 2 * math.pi * (k + rng.uniform(-0.16, 0.16)) / seg for k in range(seg)]
    rad = [rng.uniform(0.84, 1.14) for _ in range(seg)]
    zt = [L * (1 - tip * rng.uniform(0.75, 1.25)) for _ in range(seg)]

    def ring(zz, k, tw=0.0):
        return [base + B @ np.array([math.cos(a + tw) * r * k * q, math.sin(a + tw) * r * k * q * flat, z]) for a, q, z in zip(ang, rad, zz)]

    r0, r1 = ring([0] * seg, 0.78), ring(zt, 1.0, twist)
    top = base + B @ np.array([r * rng.uniform(-0.3, 0.3), r * rng.uniform(-0.2, 0.2), L])
    tone = (0.16, 0.95, 0.34, 0.62, 0.22, 0.80, 0.42)
    k0 = rng.randrange(7)
    for k in range(seg):
        j = (k + 1) % seg
        s = tone[(k * 3 + k0) % 7]
        m = c1 * 0.62 * s
        p.poly([r0[k], r0[j], r1[j], r1[k]], slot, [c0 * s, c0 * s, m, m * 1.2])
        p.poly([r1[k], r1[j], top], slot, [m * 1.45, m * 1.2, min(c1 * (0.6 + 0.6 * s), 1.0)])
    if edge:
        for k in range(seg):
            if tone[(k * 3 + k0) % 7] < 0.3 and seg > 4:
                continue
            a, q, t = r0[k], r1[k], top
            o = unit(q - base - d * float((q - base) @ d))
            sd = unit(np.cross(d, o)) * edge
            for u, v, cu, cv, wu, wv in ((a, q, 0.05, 0.75, 0.6, 1.0), (q, t, 0.75, 1.0, 1.0, 0.0)):
                e = o * edge * 0.35
                pts = [u - sd * wu + e, u + sd * wu + e, v + sd * wv + e, v - sd * wv + e]
                cc = [cu, cu, cv, cv]
                if wv == 0:
                    pts, cc = pts[:3], cc[:3]
                p.poly(pts, slot, cc)


def shard(p, c, size, slot=CONC, c1=1.0, rot=None, jit=0.28, skip_bottom=False, top=None):
    """ก้อนคอนกรีตแตก: กล่องบิดมุม"""
    rng = p.rng
    h = np.asarray(size, float) / 2
    R = S.rot_xyz(rot if rot is not None else (rng.uniform(-25, 25), rng.uniform(-25, 25), rng.uniform(0, 360))).astype(float)
    V = [np.asarray(c, float) + R @ (np.array([sx, sy, sz]) * h * (1 + np.array([rng.uniform(-jit, jit) for _ in range(3)]))) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
    for i, f in enumerate([(4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5), (0, 2, 3, 1)]):
        if skip_bottom and i == 5:
            continue
        p.poly([V[k] for k in f], top if (top is not None and i == 0) else slot, c1)


def rebar(p, pts, r=0.022, slot=RUST):
    p.tube(pts, r, slot, 3)


# ================================================================ ล้อ ร่ม หลังคาผ้า
def wheel(p, x, y, z, r, w, seg=10, tire=RUBBER, rim=STEEL, side=1, hub=0.58, spokes=0, both=False):
    """ล้อ แกนหมุนตาม X  side = +1 หน้าล้อหันไป +X"""
    a, b = (-w / 2, w / 2)
    prof = [(r * 0.90, a), (r, a + w * 0.22), (r, b - w * 0.22), (r * 0.90, b), (r * hub, b - w * 0.02), (r * hub * 0.86, b - w * 0.24), (0, b - w * 0.12)]
    fs = [tire, tire, tire, tire, rim, rim]
    if both:
        prof = [(0, a + w * 0.12), (r * hub * 0.86, a + w * 0.24), (r * hub, a + w * 0.02)] + prof
        fs = [rim, rim, tire] + fs
    with p.at(x, y, z, rz=0 if side > 0 else 180):
        p.lathe(prof, tire, seg, axis=(1, 0, 0), caps=(not both, False), fslots=fs, angle=40, c=[0.75 if q[0] < r * 0.95 else 1.0 for q in prof])


def umbrella(p, x, y, z0, h, r, seg=8, a=ACC, b=ACC2, tilt=(0, 0), pole=CREAM, rise=0.42, val=0.16, glow=None):
    """ร่มสนามแผงลอย: กลีบสลับสี ชายระบาย ใต้ร่มเข้ม"""
    p.tube([(x, y, z0), (x, y, z0 + h - 0.06)], 0.035, pole, 4)
    with p.at(x, y, z0 + h, rx=tilt[0], ry=tilt[1]):
        P = [(r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
        for k in range(seg):
            j = (k + 1) % seg
            s = a if k % 2 == 0 else b
            A, B_ = P[k], P[j]
            m = 0.55
            p.poly([(A[0] * m, A[1] * m, -rise * 0.36), (B_[0] * m, B_[1] * m, -rise * 0.36), (0, 0, 0.0)], s, [0.92, 0.92, 0.8])
            p.poly([(A[0], A[1], -rise), (B_[0], B_[1], -rise), (B_[0] * m, B_[1] * m, -rise * 0.36), (A[0] * m, A[1] * m, -rise * 0.36)], s)
            if val:
                p.poly([(A[0], A[1], -rise - val), (B_[0], B_[1], -rise - val), (B_[0], B_[1], -rise), (A[0], A[1], -rise)], b if s == a else a, [0.75, 0.75, 1, 1], two=False)
        p.poly([(q[0] * 0.98, q[1] * 0.98, -rise - 0.02) for q in reversed(P)], a, 0.55)
        octa(p, 0, 0, 0.03, 0.05, BRASS)


# ================================================================ ทะเบียนชิ้นงาน
REG = {}


def piece(name, **kw):
    """ตัวตกแต่งฟังก์ชันปั้น: @piece("ชื่อ", row=2, budget=900, box=[2, 6], ...) def f(p): ..."""
    def deco(fn):
        def make():
            p = Piece(name, **kw)
            fn(p)
            return p
        REG[name] = make
        return fn
    return deco
