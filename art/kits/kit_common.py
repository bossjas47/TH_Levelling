"""กล่องเครื่องมือของชุดดันเจียน (kit_E, kit_D): ตัวปั้นหน้าเหลี่ยมประหยัดสามเหลี่ยม + อบเงาอมและแสงไฟลงสีจุด + ชิ้นส่วนที่ใช้ซ้ำ

แนวคิด
  * Piece = ของ 1 ชิ้น มีสแต็กเมทริกซ์ (`with p.at(x, y, z, rz=...)`) ทุกฟังก์ชันวาดในพิกัดท้องถิ่น
  * ลวดลายผนังวาดบนระนาบ y = 0 หันออก −Y ด้วยพิกัด (x, z)   ลวดลายพื้นใช้ฟังก์ชันเดิมใต้ `with floor(p):` (x, z) -> (x, y) หงายขึ้น
  * ผนังที่ต้องต่อกัน: `lock=(ครึ่งกว้าง, ฟังก์ชันวาดผนังเปล่า 1 ช่วง)` จุดที่ขอบซ้ายขวาได้แสงจากแนวผนังเปล่าเสมอ ทุกชิ้นจึงต่อกันไม่เห็นรอย
  * สูงขึ้นมืดลงด้วย `fade` (ไม่มีเพดาน)

ลองงาน:  KIT_DEV=<โฟลเดอร์> [KIT_ONLY="wall_*,floor_a"] blender -b ... -P art/kits/kit_E.py   -> .glb ดิบ + meta ในโฟลเดอร์นั้น ไม่แตะไฟล์ที่เกมใช้
"""
import fnmatch
import json
import math
import os
import random
import sys
import time
import zlib
from contextlib import contextmanager

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

F = np.float32
TAU = 2 * math.pi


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


HEMI = _hemi(28)


# ================================================================ ชิ้นงาน
class Piece:
    """ของ 1 ชิ้นในชุด  row = แถวพาเลต  budget = งบสามเหลี่ยม
    amb = แสงพื้นฐาน (เชิงเส้น)  aod = ระยะเงาอม (ม.)  aok = ความเข้มเงาอม  fade = [(z, ตัวคูณ), ...] ไล่มืดตามความสูง
    ground = ระดับพื้นที่ช่วยบังแสง (None = ไม่มี)  meta = ข้อมูลที่เกมใช้
    lock = (ครึ่งกว้าง, fn(piece, cx)) ล็อกแสงที่ขอบซ้ายขวา  fn วาดผนังเปล่า 1 ช่วงที่มีศูนย์กลาง x = cx"""

    def __init__(self, name, row=0, budget=350, amb=(0.66, 0.66, 0.70), aod=0.8, aok=0.9, fade=None, ground=0.0, lock=None, **meta):
        self.name, self.row, self.budget, self.meta = name, row, budget, meta
        self.amb, self.aod, self.aok, self.fade, self.ground, self.lock = np.array(amb, float), aod, aok, fade, ground, lock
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
        """หน้าแบน ทวนเข็มเมื่อมองจากด้านนอก  c = ตัวคูณแสง: เลขเดียว / rgb / รายการต่อจุด / ฟังก์ชัน(x, y, z)  two = เห็นสองด้าน"""
        if callable(c):
            c = [c(*q) for q in pts]
        P = self.w(pts)
        n = len(P)
        if isinstance(c, list):
            C = [(k, k, k) if not hasattr(k, "__len__") else tuple(k) for k in c]
        else:
            C = [(c, c, c) if not hasattr(c, "__len__") else tuple(c)] * n
        if self.flip:
            P, C = P[::-1], C[::-1]
        for q, k in ((P, C), (P[::-1], C[::-1]))[:2 if two else 1]:
            i0 = len(self.v)
            self.v += [tuple(a) for a in q]
            self.c += k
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
        for k, pt in q.items():
            if k in skip:
                continue
            cc = c if k == "t" else lo if k == "d" else [lo, lo, c, c]
            self.poly(pt, over.get(k, slot), cc)
        return self

    def rect(self, x0, x1, z0, z1, slot, y=0.0, c=1.0, two=False):
        """แผ่นหันหน้า −Y  c รายการ = ซ้ายล่าง ขวาล่าง ขวาบน ซ้ายบน"""
        return self.poly([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], slot, c, two)

    def flat(self, x0, x1, y0, y1, z, slot, c=1.0):
        """แผ่นนอนหงายขึ้น"""
        return self.poly([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], slot, c)

    def grid(self, X, Z, slot, y=0.0, c=1.0, skip=()):
        """แผ่นหันหน้า −Y ซอยตามเส้น X, Z ให้แสงอบไล่นุ่ม  y = เลขเดียวหรือฟังก์ชัน(z)"""
        fy = y if callable(y) else (lambda z: y)
        for i in range(len(X) - 1):
            for k in range(len(Z) - 1):
                if (i, k) in skip:
                    continue
                a, b, z0, z1 = X[i], X[i + 1], Z[k], Z[k + 1]
                self.poly([(a, fy(z0), z0), (b, fy(z0), z0), (b, fy(z1), z1), (a, fy(z1), z1)], slot, c)
        return self

    def profile(self, prof, X, slots, c=1.0, skip=()):
        """ลากหน้าตัด prof = [(y, z), ...] จากล่างขึ้นบน ไปตามแกน X  slots = ช่องสีต่อช่วง (หรือเลขเดียว)"""
        for k in range(len(prof) - 1):
            s = slots[k] if hasattr(slots, "__len__") else slots
            if s is None:
                continue
            (ya, za), (yb, zb) = prof[k], prof[k + 1]
            for i in range(len(X) - 1):
                if (i, k) in skip:
                    continue
                self.poly([(X[i], ya, za), (X[i + 1], ya, za), (X[i + 1], yb, zb), (X[i], yb, zb)], s, c)
        return self

    def wall(self, x0, x1, z0, z1, slot, holes=(), y=0.0, c=1.0):
        """ผนังมีช่องเปิดสี่เหลี่ยม holes = [(x0, x1, z0, z1)] จุดรอยต่อครบทุกขอบ"""
        zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
        zs = [z for z in zs if z0 - 1e-6 <= z <= z1 + 1e-6]
        for a, b in zip(zs, zs[1:]):
            m = (a + b) / 2
            cur = x0
            for h0, h1 in sorted([(max(h[0], x0), min(h[1], x1)) for h in holes if h[2] < m < h[3]]) + [(x1, x1)]:
                if h0 > cur + 1e-6:
                    self.rect(cur, h0, a, b, slot, y, c)
                cur = max(cur, h1)
        return self

    def prism(self, outline, y0, y1, slot, edge=None, back=False, front=True, c=1.0, skip=(), sides=True):
        """แผ่นหนาจากเส้นรอบรูป (x, z)  หนาจาก y0 (หน้า) ถึง y1  skip = ดัชนีขอบที่ไม่ต้องสร้าง"""
        o = ccw(outline)
        k = c if not isinstance(c, list) else 1.0
        if front:
            self.poly([(x, y0, z) for x, z in o], slot, c)
        if back:
            self.poly([(x, y1, z) for x, z in reversed(o)], slot, k)
        if sides:
            e = slot if edge is None else edge
            for i in range(len(o)):
                if i in skip:
                    continue
                (xa, za), (xb, zb) = o[i], o[(i + 1) % len(o)]
                self.poly([(xa, y0, za), (xa, y1, za), (xb, y1, zb), (xb, y0, zb)], e, k)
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
        """งานกลึง prof = [(รัศมี, สูง)] ไล่จากล่างขึ้นบน  c = แสงต่อวง  ph = หมุนเฟส (องศา)  arc < 1 = ไม่ครบวง  sq = ยืดแกน x, y"""
        full = arc >= 0.999
        m = seg if full else seg + 1
        th = [math.radians(ph) + TAU * arc * i / seg for i in range(m)]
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

    def cyl(self, a, b, r, slot, seg=6, caps=(False, True), r2=None, angle=70.0, c=None, ph=0.0):
        """ทรงกระบอก/กรวยตัด จาก a ถึง b"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.linalg.norm(b - a))
        return self.lathe([(r, 0), (r if r2 is None else r2, L)], slot, seg, a, (b - a) / max(L, 1e-9), caps, angle=angle, c=c, ph=ph)

    def hpipe(self, X, y, z, r, slot, seg=5, a0=125.0, a1=305.0, c=None, collars=(), cr=1.35, cw=0.07, cslot=None):
        """ท่อนอนแนวแกน X เห็นครึ่งหน้า (มุม 180 = −Y, 270 = ล่าง, 90 = บน)  X = จุดแบ่งตามยาว  collars = x ของหน้าแปลน"""
        th = [math.radians(a0 + (a1 - a0) * i / seg) for i in range(seg + 1)]
        P = lambda x, k, R: (x, y + R * math.cos(th[k]), z + R * math.sin(th[k]))          # noqa: E731
        V, fc, C = [], [], []
        m = seg + 1
        for i, x in enumerate(X):
            V += [P(x, k, r) for k in range(m)]
            C += [1.0 if c is None else c[i] if hasattr(c, "__len__") else c] * m
        for i in range(len(X) - 1):
            fc += [(i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k) for k in range(seg)]
        self.mesh(V, fc, slot, 80, C)
        for x in collars:
            V, fc = [], []
            for xx, R in ((x - cw, r), (x - cw, r * cr), (x + cw, r * cr), (x + cw, r)):
                V += [P(xx, k, R) for k in range(m)]
            for i in range(3):
                fc += [(i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k) for k in range(seg)]
            self.mesh(V, fc, slot if cslot is None else cslot, 30)
        return self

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
            if i:                                                    # หมุนกรอบตามมุมเลี้ยว
                v, cs = np.cross(T[i - 1], T[i]), float(T[i - 1] @ T[i])
                if cs > -0.999:
                    x = x * cs + np.cross(v, x) + v * (v @ x) / (1 + cs)
            x = unit(x - T[i] * (x @ T[i]))
            y = np.cross(T[i], x)
            k = 1.0
            if 0 < i < n - 1 or closed:                              # ชดเชยมุมหักไม่ให้ท่อแฟบ
                k = 1 / max(0.6, float(T[i] @ d[i % len(d)]))
            for j in range(seg):
                t = math.radians(ph) + TAU * j / seg
                V.append(P[i] + (x * math.cos(t) + y * math.sin(t)) * R[i] * k)
        faces = []
        for i in range(n if closed else n - 1):
            a, b = i * seg, ((i + 1) % n) * seg
            faces += [(a + k, a + (k + 1) % seg, b + (k + 1) % seg, b + k) for k in range(seg)]
        if caps[0] and not closed:
            faces.append(tuple(range(seg - 1, -1, -1)))
        if caps[1] and not closed:
            faces.append(tuple((n - 1) * seg + k for k in range(seg)))
        cc = None
        if c is not None:
            cc = np.repeat(np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(c)), c), seg) if hasattr(c, "__len__") else np.full(len(V), c)
        return self.mesh(V, faces, slot, angle if seg > 4 else 30.0 if seg == 4 else 10.0, cc)

    def loft(self, secs, slots, closed=True, caps=(None, None), angle=40.0, c=None, skip=()):
        """ลากผิวผ่านหน้าตัด (จุด 3 มิติจำนวนเท่ากัน)  slots = ช่องสีต่อแถบ  caps = ช่องสีฝาหัว/ท้าย  c = แสงต่อหน้าตัด"""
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
    def glow(self, x, y, z, col, r=3.0, pw=1.0):
        """ดวงไฟที่อบลงผิวรอบ ๆ (ไม่ใช่ไฟจริงในเกม)"""
        q = self.w([(x, y, z)])[0]
        self.lights.append((q, np.array(col, float), r, pw))
        return self

    def _tree(self, chunks, ctx=()):
        V, FC, off = [], [], 0
        for ch in chunks:
            V += [tuple(map(float, q)) for q in ch.v]
            FC += [tuple(int(i) + off for i in f) for f in ch.f]
            off = len(V)
        for q in ctx:
            FC.append(tuple(range(len(V), len(V) + len(q))))
            V += [tuple(a) for a in q]
        if self.ground is not None:
            g, n = self.ground - 0.002, len(V)
            V += [(-300, -300, g), (300, -300, g), (300, 300, g), (-300, 300, g)]
            FC.append((n, n + 1, n + 2, n + 3))
        return BVHTree.FromPolygons(V, FC)

    def _bake(self, chunks):
        side, plain, ex = (), None, 1e9
        if self.lock:
            ex, fn = self.lock

            def bays(*cx):
                q = Piece("plain", ground=None)
                for a in cx:
                    fn(q, a)
                return [[q.v[i] for i in f] for f in q.f] + [[tuple(ch.v[int(i)]) for i in f] for ch in q.chunks for f in ch.f]
            plain = self._tree([], bays(-3 * ex, -ex, ex, 3 * ex))          # รอยต่ออยู่ที่ x = 0
            side = bays(-4 * ex, -2 * ex, 2 * ex, 4 * ex)                    # ผนังข้างเคียงช่วยบังแสง
        tree = self._tree(chunks, side)
        cache = {}

        def dirs(n):
            k = tuple(np.round(n, 2))
            if k not in cache:
                cache[k] = [Vector(q) for q in HEMI @ S.basis_from_dir(n).astype(float).T]
            return cache[k]

        def occl(tr, q, n):
            o = 0.0
            for d in dirs(n):
                h = tr.ray_cast(q, d, self.aod)
                if h[0] is not None and h[3] < 0.05:       # ทะลุแผ่นแปะบาง ๆ
                    h = tr.ray_cast(h[0] + d * 0.01, d, self.aod)
                if h[0] is not None:
                    o += 1 - 0.6 * h[3] / self.aod
            return o / len(HEMI)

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
                edge = abs(abs(p[0]) - ex) < 0.004
                if edge:
                    q = Vector((0.0, p[1], p[2])) + Vector(n) * 0.02
                    k = self.amb * (1 - self.aok * min(1, occl(plain, q, n)))
                else:
                    if cen is not None:
                        g = cen[i] - p
                        L = np.linalg.norm(g)
                        p = p + g * min(0.3, 0.12 / max(L, 1e-6))
                    q = Vector(p + n * 0.02)
                    k = self.amb * (1 - self.aok * min(1, occl(tree, q, n)))
                if self.fade:
                    k = k * float(np.interp(p[2], [a for a, _ in self.fade], [b for _, b in self.fade]))
                if not edge:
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
        for ch, i, (tot, cnt) in todo:             # จุดเดียวกันระนาบเดียวกันได้แสงเท่ากัน
            ch.c[i] = ch.c[i] * (tot / cnt)

    # ---- สร้างวัตถุ
    @property
    def tris(self):
        return sum(len(f) - 2 for f in self.f) + sum(len(f) - 2 for ch in self.chunks for f in ch.f)

    def bounds(self):
        P = np.concatenate([np.asarray(self.v, float).reshape(-1, 3)] + [np.asarray(ch.v, float) for ch in self.chunks])
        return P.min(0), P.max(0)

    def build(self, mat):
        if self.ground is not None:                       # ของบนพื้นไม่ทะลุ z = 0
            lo = self.ground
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


@contextmanager
def floor(p, z=0.0, x=0.0, y=0.0, rz=0.0, s=1.0):
    """พิกัดผนัง (x, z) กลายเป็นพื้น (x, y) หงายขึ้น  ความลึก −y ของผนัง = สูงขึ้น"""
    with p.at(x, y, z, rz=rz, s=s):
        with p.at(rx=-90):
            yield p


# ================================================================ รูปทรง 2 มิติ
def area(o):
    return 0.5 * sum(o[i][0] * o[(i + 1) % len(o)][1] - o[(i + 1) % len(o)][0] * o[i][1] for i in range(len(o)))


def ccw(o):
    o = [tuple(q) for q in o]
    return o if area(o) >= 0 else o[::-1]


def circle(cx, cz, r, n=10, ph=0.0, rz=None):
    rz = r if rz is None else rz
    return [(cx + r * math.cos(ph + TAU * i / n), cz + rz * math.sin(ph + TAU * i / n)) for i in range(n)]


def arcpts(cx, cz, r, a0, a1, n, rz=None):
    """จุดบนเส้นโค้ง องศา a0 -> a1 (n ช่วง)"""
    rz = r if rz is None else rz
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + rz * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def chamfer(x0, x1, z0, z1, k):
    return [(x0 + k, z0), (x1 - k, z0), (x1, z0 + k), (x1, z1 - k), (x1 - k, z1), (x0 + k, z1), (x0, z1 - k), (x0, z0 + k)]


def bez(a, b, c, n=4):
    a, b, c = (np.asarray(q, float) for q in (a, b, c))
    return [tuple(a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t) for t in np.linspace(0, 1, n + 1)]


def inset(o, d):
    """หดเส้นรอบรูปเข้าด้านใน d (ต่อมุมแบบไมเตอร์)"""
    P = np.asarray(ccw(o), float)
    e1 = np.array([unit(v) for v in P - np.roll(P, 1, 0)])
    e2 = np.array([unit(v) for v in np.roll(P, -1, 0) - P])
    n1, n2 = np.stack([-e1[:, 1], e1[:, 0]], 1), np.stack([-e2[:, 1], e2[:, 0]], 1)
    nn = np.array([unit(v) for v in n1 + n2])
    k = d / np.maximum((nn * n1).sum(1), 0.45)
    return [tuple(q) for q in P + nn * k[:, None]]


def jag(a, b, n, amp, rng):
    """เส้นหยักจาก a ไป b (n ช่วง) เบี่ยงตั้งฉากไม่เกิน amp"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    m = np.array([-d[1], d[0]])
    out = [tuple(a)]
    for i in range(1, n):
        t = (i + rng.uniform(-0.28, 0.28)) / n
        out.append(tuple(a + (b - a) * t + m * rng.uniform(-amp, amp)))
    return out + [tuple(b)]


# ================================================================ ลวดลายบนระนาบ y=0 หันออก −Y
def fill(p, pts, slot, c=1.0, y=0.0, two=False):
    """รูปปิดแบน (x, z) หมุนทิศให้หันออกเอง"""
    if area(pts) < 0:
        pts, c = pts[::-1], c[::-1] if isinstance(c, list) else c
    p.poly([(x, y, z) for x, z in pts], slot, c, two)


def stroke(p, pts, w, slot, y=0.0, closed=False, c=1.0, taper=None):
    """เส้นแบนกว้าง w ตามจุด (x, z) มุมต่อเนียน  taper = ตัวคูณความกว้างต่อจุด (0 ที่ปลาย = แหลม)"""
    P = np.asarray(pts, float)
    n = len(P)
    d = [unit(P[(i + 1) % n] - P[i]) for i in range(n if closed else n - 1)]
    L, R = [], []
    for i in range(n):
        a = d[i - 1] if (closed or i > 0) else d[0]
        b = d[i % len(d)] if (closed or i < n - 1) else d[-1]
        t = unit(a + b) if np.linalg.norm(a + b) > 1e-6 else a
        m = np.array([-t[1], t[0]])
        k = 1 / max(0.5, float(m @ np.array([-a[1], a[0]]))) * (1 if taper is None else taper[i])
        L.append(P[i] + m * w / 2 * k)
        R.append(P[i] - m * w / 2 * k)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        q = [R[i], R[j], L[j], L[i]]
        cc = [c[i], c[j], c[j], c[i]] if isinstance(c, list) else c
        if taper is not None and taper[i] < 1e-3:
            q, cc = [R[j], L[j], P[i]], [cc[1], cc[1], cc[0]] if isinstance(cc, list) else cc
        elif taper is not None and taper[j] < 1e-3:
            q, cc = [R[i], P[j], L[i]], [cc[0], cc[1], cc[0]] if isinstance(cc, list) else cc
        p.poly([(a[0], y, a[1]) for a in q], slot, cc)


def crack(p, pts, w, slot, y=-0.006, c=1.0, start=0.6):
    """รอยแตกเรียวปลายแหลม"""
    n = len(pts)
    stroke(p, pts, w, slot, y, c=c, taper=[start + (1 - start) * min(1, 3 * i / n) if i < n - 1 else 0.0 for i in range(n)])


def drip(p, x, z, w, L, slot, y=-0.005, c=1.0, c2=None):
    """คราบน้ำไหลเป็นลิ้นยาว ปลายแหลมเยื้อง (4 tris)"""
    c2 = c if c2 is None else c2
    fill(p, [(x - w * 0.5, z), (x + w * 0.5, z), (x + w * 0.30, z - L * 0.55), (x + w * 0.05, z - L), (x - w * 0.12, z - L * 0.62), (x - w * 0.36, z - L * 0.34)], slot, [c, c, (c + c2) / 2, c2, c2, c], y)


def tideline(p, pts, w, slot, y=-0.004, c=1.0):
    """เส้นคราบระดับน้ำ: แถบบางหนาไม่เท่ากันตามเส้น pts (x, z) ซ้ายไปขวา"""
    r = p.rng
    lo = [(x, z - w * (0.5 if i in (0, len(pts) - 1) else r.uniform(0.2, 0.7))) for i, (x, z) in enumerate(pts)]
    hi = [(x, z + w * (0.5 if i in (0, len(pts) - 1) else r.uniform(0.2, 0.8))) for i, (x, z) in enumerate(pts)]
    for i in range(len(pts) - 1):
        p.poly([(q[0], y, q[1]) for q in (lo[i], lo[i + 1], hi[i + 1], hi[i])], slot, c)


def tiles(p, x0, z0, nx, nz, s, gap, slots, y=-0.018, miss=(), jit=0.0, c=(0.85, 1.05)):
    """กระเบื้องเรียงตาราง slots = ฟังก์ชัน(i, k) หรือรายการสลับ  miss = ช่องที่หลุดหาย"""
    r = p.rng
    for k in range(nz):
        for i in range(nx):
            if (i, k) in miss:
                continue
            sl = slots(i, k) if callable(slots) else slots[(i + k) % len(slots)]
            if sl is None:
                continue
            a, b = x0 + i * s + gap / 2, z0 + k * s + gap / 2
            e = s - gap
            j = [r.uniform(-jit, jit) for _ in range(4)]
            p.poly([(a + j[0], y, b + j[1]), (a + e + j[2], y, b), (a + e, y, b + e + j[3]), (a, y, b + e)], sl, r.uniform(*c))


def panel(p, x0, x1, z0, z1, d, b, slot, y=0.0, edge=None, c=1.0, sides="lrtb"):
    """แผ่นนูนลบเหลี่ยม: หน้า + ขอบเอียง (10 tris)"""
    e = slot if edge is None else edge
    o = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    i_ = [(x0 + b, z0 + b), (x1 - b, z0 + b), (x1 - b, z1 - b), (x0 + b, z1 - b)]
    p.poly([(a, y - d, k) for a, k in i_], slot, c)
    for n, s in enumerate("brtl"):
        if s in sides:
            m = (n + 1) % 4
            p.poly([(o[n][0], y, o[n][1]), (o[m][0], y, o[m][1]), (i_[m][0], y - d, i_[m][1]), (i_[n][0], y - d, i_[n][1])], e, c)


def inset_each(o, ds):
    """หดเส้นรอบรูปโดยแต่ละขอบ (จุด i -> i+1) หดไม่เท่ากัน ds = ระยะต่อขอบ  o ต้องทวนเข็ม"""
    P = np.asarray(o, float)
    n = len(P)
    e = [unit(P[(i + 1) % n] - P[i]) for i in range(n)]
    m = [np.array([-d[1], d[0]]) for d in e]
    out = []
    for i in range(n):
        a, b = i - 1, i
        cr = e[a][0] * e[b][1] - e[a][1] * e[b][0]
        if abs(cr) < 0.05:
            out.append(P[i] + unit(m[a] + m[b]) * (ds[a] + ds[b]) / 2)
            continue
        qa, qb = P[i] + m[a] * ds[a], P[i] + m[b] * ds[b]
        t = ((qb - qa)[0] * e[b][1] - (qb - qa)[1] * e[b][0]) / cr
        out.append(qa + e[a] * t)
    return [tuple(q) for q in out]


def slab(p, o, slot, z=0.0, gap=0.03, bev=0.0, depth=0.03, edge=None, c=1.0, cb=0.5, lim=None, only=None):
    """แผ่นพื้นรูป o (x, y) หดขอบ gap/2 ให้เห็นร่อง  bev > 0 = ขอบเอียงลงไป depth (2 tris ต่อขอบ)
    lim = ครึ่งกว้างของแผ่น 4 ม.: ขอบที่อยู่ริมแผ่นไม่ต้องลบเหลี่ยม (เส้นตารางจะไม่เด่น)  only = ลบเหลี่ยมเฉพาะขอบเหล่านี้  ใช้นอก floor()"""
    o = ccw(o)
    n = len(o)

    def rim(i):
        (xa, ya), (xb, yb) = o[i], o[(i + 1) % n]
        if only is not None and i not in only:
            return True
        return lim is not None and any(abs(abs(u) - lim) < 1e-6 and abs(u - v) < 1e-6 for u, v in ((xa, xb), (ya, yb)))
    q = inset_each(o, [gap / 2] * n)
    t = inset_each(o, [gap / 2 + (0 if rim(i) else bev) for i in range(n)]) if bev else q
    p.poly([(x, y, z) for x, y in t], slot, c)
    if bev:
        k = c if not isinstance(c, list) else 1.0
        for i in range(n):
            j = (i + 1) % n
            if not rim(i):
                p.poly([(*q[i], z - depth), (*q[j], z - depth), (*t[j], z), (*t[i], z)], slot if edge is None else edge, [k * cb, k * cb, k, k])


def garc(r, a0, a1, step):
    """จุดบนวงรัศมี r จากมุม a0 ถึง a1 โดยหักมุมเฉพาะที่พหุคูณของ step องศา: ทุกแผ่นที่ใช้ step เดียวกันจึงต่อกันสนิท"""
    lo, hi = min(a0, a1), max(a0, a1)
    g = [step * i for i in range(math.floor(lo / step) - 1, math.ceil(hi / step) + 2)]

    def on(a):
        i = math.floor(a / step + 1e-9)
        p0, p1 = ((r * math.cos(math.radians(step * j)), r * math.sin(math.radians(step * j))) for j in (i, i + 1))
        t = a / step - i
        d0, d1 = math.sin(math.radians(step * t)), math.sin(math.radians(step * (1 - t)))
        w = d0 / max(d0 + d1, 1e-9)
        return (p0[0] + (p1[0] - p0[0]) * w, p0[1] + (p1[1] - p0[1]) * w)
    A = [lo] + [q for q in g if lo + 0.6 < q < hi - 0.6] + [hi]
    P = [on(q) for q in A]
    return P if a1 >= a0 else P[::-1]


def sector(r0, r1, a0, a1, step=7.5):
    """แผ่นวงแหวน (x, y) ทวนเข็ม มุมเป็นองศา  a0, a1 = เลขเดียว หรือ (มุมที่ขอบใน, มุมที่ขอบนอก)  คืน (จุด, จำนวนช่วงของโค้งนอก)"""
    i0, o0 = a0 if hasattr(a0, "__len__") else (a0, a0)
    i1, o1 = a1 if hasattr(a1, "__len__") else (a1, a1)
    o = garc(r1, o0, o1, step)
    return o + garc(r0, i1, i0, step), len(o) - 1


# ================================================================ ของประกอบ
def octa(p, x, y, z, r, slot, c=1.0, rz=1.0, seg=4):
    p.lathe([(0, -r * rz), (r, 0), (0, r * rz)], slot, seg, (x, y, z), caps=(False, False), angle=10 if seg < 5 else 80, c=c)


def cable(p, a, b, sag=0.3, n=5, r=0.018, slot=18, c=None):
    """สายไฟหย่อน"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    P = [a + (b - a) * t - np.array([0, 0, sag * 4 * t * (1 - t)]) for t in np.linspace(0, 1, n + 1)]
    p.tube(P, r, slot, 3, c=c)
    return P


def wheel(p, r, w, seg, slot, spokes=3, d=0.06, hub=0.22, c=1.0, ph=0.0, y=0.0):
    """พวงมาลัยวาล์วหันหน้า −Y (วง + ซี่ + ดุม)  ~ (seg*4 + spokes*2 + 8) tris"""
    o, i = circle(0, 0, r, seg, ph), circle(0, 0, r - w, seg, ph)
    for k in range(seg):
        j = (k + 1) % seg
        p.poly([(o[k][0], y - d, o[k][1]), (o[j][0], y - d, o[j][1]), (i[j][0], y - d, i[j][1]), (i[k][0], y - d, i[k][1])], slot, c)
        p.poly([(o[k][0], y, o[k][1]), (o[j][0], y, o[j][1]), (o[j][0], y - d, o[j][1]), (o[k][0], y - d, o[k][1])], slot, c * 0.7)
    for k in range(spokes):
        a = ph + TAU * k / spokes + 0.3
        q = (math.cos(a) * (r - w * 0.5), math.sin(a) * (r - w * 0.5))
        stroke(p, [(0, 0), q], w * 0.8, slot, y - d * 0.7, c=c * 0.85)
    fill(p, circle(0, 0, r * hub, 6), slot, c, y - d * 1.15)


def light_disc(p, x, z, r, slot, c=(0.055, 0.10, 0.19), y=-0.004, ph=0.2, sq=1.0):
    """วงแสงไฟบนผนังแบบตัดชั้น (สีเรืองแสงหรี่ จึงคงสีของหลอดได้แม้แสงหลักเป็นสีอื่น)  c = ความสว่างต่อชั้น จากนอกเข้าใน"""
    rr, m = p.rng, len(c)
    for k, cc in enumerate(c):
        q, n = ((1.0, 0.68, 0.36) if m == 3 else (1.0, 0.52))[k], 11 - 2 * k
        fill(p, [(x + r * q * rr.uniform(0.94, 1.06) * math.cos(a), z + r * q * sq * rr.uniform(0.94, 1.06) * math.sin(a)) for a in np.linspace(ph + k, ph + k + TAU, n + 1)[:-1]], slot, cc, y - 0.004 * k)


def clock(p, r, face, rim, tick, hand, y=0.0, d=0.06, n=13, seg=13, minute=-5.5, hour=-0.4, c=1.0, tc=1.0, hub=None, major=True):
    """หน้าปัดหันหน้า −Y ขีด n ขีด ไม่มีตัวเลข  เข็มค้างก่อนถึงหนึ่งนาที  มุมเข็มเป็นองศาจากบนสุด ตามเข็ม = บวก (~seg*5 + n*2 + 10 tris)"""
    ph = math.pi / 2
    o, i = circle(0, 0, r, seg, ph), circle(0, 0, r * 0.90, seg, ph)
    for k in range(seg):
        j = (k + 1) % seg
        p.poly([(o[k][0], y - d, o[k][1]), (o[j][0], y - d, o[j][1]), (i[j][0], y - d, i[j][1]), (i[k][0], y - d, i[k][1])], rim, 1.0)
        p.poly([(o[k][0], y, o[k][1]), (o[j][0], y, o[j][1]), (o[j][0], y - d, o[j][1]), (o[k][0], y - d, o[k][1])], rim, 0.75)
    fill(p, i, face, c, y - d * 0.72)
    for k in range(n):
        a = math.pi / 2 - TAU * k / n
        q0, w = (0.66 if k == 0 or not major else 0.72), (0.085 if k == 0 else 0.055)
        u, v = math.cos(a), math.sin(a)
        fill(p, [(r * (q0 * u - w * v), r * (q0 * v + w * u)), (r * (q0 * u + w * v), r * (q0 * v - w * u)), (r * (0.85 * u + w * v), r * (0.85 * v - w * u)), (r * (0.85 * u - w * v), r * (0.85 * v + w * u))], tick, tc, y - d * 0.80)
    for deg, L, w, e in ((hour, 0.42, 0.11, 0.0), (minute, 0.70, 0.065, 0.05)):
        a = math.pi / 2 - math.radians(deg)
        u, v = math.cos(a), math.sin(a)
        fill(p, [(-r * 0.12 * u - w * 0.5 * r * v, -r * 0.12 * v + w * 0.5 * r * u), (-r * 0.12 * u + w * 0.5 * r * v, -r * 0.12 * v - w * 0.5 * r * u), (r * L * u + w * 0.35 * r * v, r * L * v - w * 0.35 * r * u), (r * L * u - w * 0.35 * r * v, r * L * v + w * 0.35 * r * u)], hand, 1.0, y - d * (0.90 + e))
    fill(p, circle(0, 0, r * 0.075, 5), hand if hub is None else hub, 1.0, y - d * 1.02)


def ring(p, r0, r1, seg, slot, y=0.0, c=1.0, a0=0.0, a1=360.0, c1=None):
    """วงแหวนแบนหันหน้า −Y"""
    full = abs(a1 - a0 - 360) < 1e-6
    c1 = c if c1 is None else c1
    for k in range(seg):
        a, b = (math.radians(a0 + (a1 - a0) * t / seg) for t in (k, k + 1))
        q = [(r1 * math.cos(a), r1 * math.sin(a)), (r1 * math.cos(b), r1 * math.sin(b)), (r0 * math.cos(b), r0 * math.sin(b)), (r0 * math.cos(a), r0 * math.sin(a))]
        p.poly([(x, y, z) for x, z in q], slot, [c1, c1, c, c])
    return full


def chunk(p, x, y, z, r, h, slot, n=6, rz=None, tilt=0.0, c=(0.6, 1.0), top=None, squash=1.0):
    """ก้อนปูน/หินแตกเหลี่ยม (n*3 - 2 tris ไม่มีก้น)"""
    q = p.rng
    a0 = q.uniform(0, TAU) if rz is None else math.radians(rz)
    with p.at(x, y, z, ry=tilt):
        lo = [(r * q.uniform(0.85, 1.12) * math.cos(a0 + TAU * i / n), r * squash * q.uniform(0.85, 1.12) * math.sin(a0 + TAU * i / n)) for i in range(n)]
        k, dx, dy = q.uniform(0.62, 0.82), q.uniform(-0.1, 0.1) * r, q.uniform(-0.1, 0.1) * r
        hi = [(u * k + dx, v * k + dy, h * q.uniform(0.82, 1.08)) for u, v in lo]
        zt = sum(t[2] for t in hi) / n
        hi = [(u, v, zt + (w - zt) * 0.5) for u, v, w in hi]
        for i in range(n):
            j = (i + 1) % n
            p.poly([(*lo[i], 0), (*lo[j], 0), hi[j], hi[i]], slot, [c[0], c[0], c[1] * 0.9, c[1] * 0.9])
        p.poly(hi, slot if top is None else top, c[1])


def crate(p, w, d, h, slot, n=3, inner=18, fill_=None, c=1.0, gap=0.28):
    """ลังไม้/ลังพลาสติก: กล่องในสีเข้ม + ซี่ไม้ลอยหน้า (10 + 8n tris) ฐานอยู่ที่ z=0"""
    p.box(-w / 2 + 0.015, w / 2 - 0.015, -d / 2 + 0.015, d / 2 - 0.015, 0, h * 0.90, inner, skip="d", c=0.8, t=inner if fill_ is None else fill_)
    ph = h / n
    for i in range(n):
        a, b = i * ph + ph * gap * 0.5, (i + 1) * ph - ph * gap * 0.5
        k = c * p.rng.uniform(0.82, 1.05)
        for q in (((-w / 2, -d / 2), (w / 2, -d / 2)), ((w / 2, -d / 2), (w / 2, d / 2)), ((w / 2, d / 2), (-w / 2, d / 2)), ((-w / 2, d / 2), (-w / 2, -d / 2))):
            p.poly([(*q[0], a), (*q[1], a), (*q[1], b), (*q[0], b)], slot, k)


def stool(p, slot, s=0.17, h=0.46, n=1, c=1.0, inner=18):
    """เก้าอี้พลาสติกทรงสอบเว้าขา ซ้อนกัน n ตัว (~36 + 10 ต่อตัวที่ซ้อน)"""
    a, b = s * 1.28, s
    for i in range(4):
        with p.at(rz=90 * i):
            p.poly([(-a, -a, 0), (-a * 0.56, -a, 0), (-b * 0.52, -b * 1.05, h * 0.66), (b * 0.52, -b * 1.05, h * 0.66), (a * 0.56, -a, 0), (a, -a, 0), (b, -b, h), (-b, -b, h)], slot, [0.6 * c, 0.6 * c, 0.85 * c, 0.85 * c, 0.6 * c, 0.6 * c, c, c])
            p.poly([(-a * 0.93, -a * 0.90, 0), (a * 0.93, -a * 0.90, 0), (b * 0.9, -b * 0.90, h * 0.9), (-b * 0.9, -b * 0.90, h * 0.9)], inner, 0.7)
    for k in range(1, n):
        z = h + 0.075 * (k - 1)
        for i in range(4):
            with p.at(rz=90 * i + 2 * k):
                p.poly([(-b * 1.10, -b * 1.10, z - 0.012), (b * 1.10, -b * 1.10, z - 0.012), (b, -b, z + 0.075), (-b, -b, z + 0.075)], slot, [0.55 * c, 0.55 * c, c, c])
    z = h + 0.075 * (n - 1)
    p.poly([(-b, -b, z), (b, -b, z), (b, b, z), (-b, b, z)], slot, c)
    p.poly([(-b * 0.35, -b * 0.35, z + 0.004), (b * 0.35, -b * 0.35, z + 0.004), (b * 0.35, b * 0.35, z + 0.004), (-b * 0.35, b * 0.35, z + 0.004)], inner, 0.8)


def canopy(p, r, rise, n, slots, val=0.16, mid=0.6, under=None, uc=0.45, ph=0.0, miss=(), c=1.0):
    """ร่มตลาด: กลีบลายสลับสองช่วงโค้ง + ระบายชาย + ใต้ร่ม (~n*6 tris) ขอบร่มที่ z=0"""
    P = lambda q, i, z: (q * math.cos(ph + TAU * i / n), q * math.sin(ph + TAU * i / n), z)          # noqa: E731
    for i in range(n):
        if i in miss:
            continue
        s = slots[i % len(slots)]
        p.poly([P(r, i, 0), P(r, i + 1, 0), P(r * mid, i + 1, rise * 0.62), P(r * mid, i, rise * 0.62)], s, [c, c, c * 0.92, c * 0.92])
        p.poly([P(r * mid, i, rise * 0.62), P(r * mid, i + 1, rise * 0.62), (0, 0, rise)], s, c * 0.9)
        if val:
            m = np.asarray(P(r * 1.01, i + 0.5, -val))
            p.poly([P(r, i, 0), tuple(m), P(r, i + 1, 0)], s, c * 0.75, two=True)
        p.poly([P(r, i + 1, -0.012), P(r, i, -0.012), (0, 0, rise * 0.86)], s if under is None else under, uc if under is None else [uc * 0.35, uc * 0.35, uc])


GLYPHS = [                                                     # เครื่องหมายคิดเอง ไม่ใช่ตัวอักษรภาษาใด: เส้นหัก (x, z, ...) ในกรอบสูง 1 กว้าง ~0.8 + จุด (x, z, r)
    (((-0.42, 0.14, -0.20, -0.02, 0.12, -0.04, 0.42, 0.16), (-0.25, -0.12, -0.32, -0.44), (0.0, -0.14, 0.0, -0.32), (0.24, -0.10, 0.32, -0.48)), ((0.0, 0.30, 0.10),)),
    (((-0.15, 0.46, 0.06, 0.24, -0.15, 0.02, -0.36, 0.24, -0.15, 0.46), (0.10, 0.20, 0.34, 0.04, 0.10, -0.16, 0.36, -0.44)), ((-0.24, -0.30, 0.09),)),
    (((0.02, 0.48, -0.13, 0.18, 0.13, -0.12, -0.02, -0.46), (-0.42, 0.34, -0.17, 0.20), (0.17, -0.12, 0.42, -0.02)), ((-0.30, -0.26, 0.08),)),
    (((-0.42, 0.16, -0.20, 0.40, 0.20, 0.40, 0.42, 0.16), (-0.30, -0.12, 0.0, -0.40, 0.30, -0.12)), ((0.0, 0.08, 0.10),)),
    (((-0.42, 0.40, -0.06, 0.32, -0.18, 0.02, -0.42, 0.10), (0.42, -0.40, 0.06, -0.32, 0.18, -0.02, 0.42, -0.10)), ()),
    (((-0.42, -0.42, -0.42, -0.06, 0.0, -0.06, 0.0, 0.34, 0.42, 0.34),), ((-0.22, 0.24, 0.08), (0.24, -0.28, 0.08))),
    (((0.0, -0.46, -0.40, 0.14, -0.16, 0.40, 0.16, 0.40, 0.40, 0.14, 0.0, -0.46), (0.0, -0.40, 0.0, 0.20)), ()),
    (((0.0, 0.48, 0.20, 0.08, 0.0, -0.10, -0.20, 0.08, 0.0, 0.48), (-0.34, -0.26, 0.34, -0.26), (-0.16, -0.44, 0.16, -0.44)), ()),
]


def glyph(p, k, x, z, h, slot, y=0.0, w=0.13, c=1.0, sx=1.0):
    """อักขระสมมุติหนึ่งตัว (~10-16 tris) สูง h กลางที่ (x, z)"""
    st, dots = GLYPHS[k % len(GLYPHS)]
    for q in st:
        stroke(p, [(x + q[i] * h * sx, z + q[i + 1] * h) for i in range(0, len(q), 2)], w * h, slot, y, c=c)
    for a, b, r in dots:
        fill(p, circle(x + a * h * sx, z + b * h, r * h, 4), slot, c, y)


# ================================================================ สร้างทั้งชุด
def run(name, rows, reg):
    """สร้างทุกชิ้นใน reg (dict ชื่อ -> fn() คืน Piece) แล้วส่งออก  rows = รายการ (ชื่อแถว, dict ช่อง -> สี)"""
    t0 = time.time()
    dev = os.environ.get("KIT_DEV")
    only = [s for s in os.environ.get("KIT_ONLY", "").split(",") if s] if dev else []
    names = [n for n in reg if not only or any(fnmatch.fnmatch(n, o) for o in only)]
    rn = [n for n, _ in rows]
    M.reset()
    mat = M.palette_rows(name, [r for _, r in rows])
    obs, meta, tot = [], {}, 0
    for n in names:
        p = reg[n]()
        if isinstance(p.row, str):
            p.row = rn.index(p.row)
        ob = p.build(mat)
        lo, hi = p.bounds()
        obs.append(ob)
        tot += ob["tris"]
        if not n.startswith(("floor", "wall", "awall", "arena", "big", "corner")):
            meta[n] = {**p.meta, "h": p.meta.get("h", round(float(hi[2]), 2))}
        print(f"  {n:12s} {ob['tris']:5d}/{p.budget:<5d} x {lo[0]:6.2f}..{hi[0]:5.2f}  y {lo[1]:6.2f}..{hi[1]:5.2f}  z {lo[2]:6.2f}..{hi[2]:5.2f}")
    out = {"rows": rn, "pieces": meta}
    if dev:
        os.makedirs(dev, exist_ok=True)
        size = M.export_glb(os.path.join(dev, name + ".glb"), obs, anims=False, pack=False)
        with open(os.path.join(dev, name + ".json"), "w") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    else:
        M.save_blend(name)
        M.write_meta(name, out)
        size = M.export_glb(name, obs, anims=False)
    print(f"{name}: {len(obs)} ชิ้น {tot} tris {size // 1024} KB{' (ดิบ)' if dev else ''} {time.time() - t0:.1f} วิ")
