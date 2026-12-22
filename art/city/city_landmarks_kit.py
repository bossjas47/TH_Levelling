"""ตัวช่วยสร้างสถาปัตยกรรมขอบคม ใช้กับ city_landmarks.py

  Mesh        ตะกร้าหน้าแบน ทุกหน้ามีจุดของตัวเอง ขอบจึงคมและไล่เงาต่อจุดได้อิสระ
  redent      ผังย่อมุม   circle  ผังกลม   arch  เส้นซุ้ม   frame  กรอบประตูหน้าต่างนูนจากผนัง
  thai_roof   หลังคาจั่วแอ่นซ้อนตับ พร้อมป้านลม ใบระกา หางหงส์ ช่อฟ้า หน้าบันลายพรรณไม้
  finish      เงาอมจริง: ยิงรังสีใส่ตัวโมเดลเอง (ใต้ชายคาและซอกมืดเอง) + ไล่มืดตามความสูง + แสงโคมย้อมผนัง
  inspect     ตรวจหน้ากลับด้าน/รู และหน้าซ้อนระนาบเดียวกันที่จะกะพริบ (z-fighting)

แกนเหมือน art/lib: Z ขึ้น หันหน้า -Y หน่วยเมตร
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import sculpt as S  # noqa: E402

F = np.float32
TAU = 2 * math.pi


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def rnd(*k):
    """เลขสุ่มคงที่ 0..1 จากคีย์ (ผลเหมือนเดิมทุกครั้งที่รัน)"""
    h = 2166136261
    for a in k:
        h = ((h ^ (int(a * 1009) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 15
    h = (h * 2246822519) & 0xFFFFFFFF
    h ^= h >> 13
    return (h & 0xFFFFFF) / 0x1000000


def newell(p):
    n = [0.0, 0.0, 0.0]
    m = len(p)
    for i in range(m):
        a, b = p[i], p[(i + 1) % m]
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
    return n[0] / ln, n[1] / ln, n[2] / ln


# ---------------------------------------------------------------- ตะกร้าหน้าแบน
class Mesh:
    def __init__(self, k=0.92, facet=0.13):
        """k = ความสว่างตั้งต้น, facet = หน้าข้าง (±X) มืดกว่าหน้าตรงเท่าไร ช่วยให้มุมตึกอ่านออกแม้แสงตัดชั้นเท่ากัน"""
        self.v, self.c, self.f, self.s = [], [], [], []
        self.k, self.facet = k, facet

    def poly(self, pts, slot, k=1.0):
        """หนึ่งหน้า เรียงจุดทวนเข็มเมื่อมองจากด้านนอก  k = ความสว่าง: ค่าเดียว / รายการต่อจุด / ฟังก์ชันของจุด"""
        i = len(self.v)
        for j, p in enumerate(pts):
            self.v.append((float(p[0]), float(p[1]), float(p[2])))
            self.c.append(float(k(p) if callable(k) else k[j] if hasattr(k, "__len__") else k))
        self.f.append(tuple(range(i, i + len(pts))))
        self.s.append(slot)
        return self

    def box(self, x0, x1, y0, y1, z0, z1, slot, skip="b", k=1.0, kt=None, grow=(0, 0), sl=None):
        """กล่อง  skip = หน้าที่ไม่ต้องมี (w e s n b t)  grow = ขยายหน้าบนต่อข้าง (ติดลบ = สอบ)  k/kt = เงาล่าง/บน"""
        kt = k if kt is None else kt
        gx, gy = grow
        b = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]
        u = [(x0 - gx, y0 - gy, z1), (x1 + gx, y0 - gy, z1), (x1 + gx, y1 + gy, z1), (x0 - gx, y1 + gy, z1)]
        sl = sl or {}
        for name, i, j in (("s", 0, 1), ("e", 1, 2), ("n", 2, 3), ("w", 3, 0)):
            if name not in skip:
                self.poly([b[i], b[j], u[j], u[i]], sl.get(name, slot), [k, k, kt, kt])
        if "t" not in skip:
            self.poly(u, sl.get("t", slot), kt)
        if "b" not in skip:
            self.poly(b[::-1], sl.get("b", slot), k)
        return self

    def loops(self, loops, slots, ks=None, cap=(False, True), capslot=None, closed=True):
        """ผิวลากผ่านวงจุดที่มีจำนวนเท่ากัน เรียงจากล่างขึ้นบน (วงทวนเข็มมองจากปลายทาง)
        slots = ช่องสีต่อช่วง หรือ fn(ช่วง, ด้าน) (None = เว้นหน้านั้น)  ks = เงาต่อวง หรือ fn(จุด)"""
        n = len(loops[0])
        fk = ks if callable(ks) else None
        ks = [1.0] * len(loops) if ks is None or fk else list(ks) + [ks[-1]] * (len(loops) - len(ks))
        for r in range(len(loops) - 1):
            a, b = loops[r], loops[r + 1]
            for i in range(n if closed else n - 1):
                j = (i + 1) % n
                sl = slots(r, i) if callable(slots) else slots[min(r, len(slots) - 1)] if hasattr(slots, "__len__") else slots
                if sl is None:
                    continue
                q = [a[i], a[j], b[j], b[i]]
                kk = [ks[r], ks[r], ks[r + 1], ks[r + 1]]
                q, kk = _dedupe(q, kk)
                if len(q) >= 3:
                    self.poly(q, sl, fk or kk)
        cs = capslot if capslot is not None else (slots[-1] if hasattr(slots, "__len__") else slots)
        if cap[0]:
            self.poly(list(loops[0])[::-1], cs, fk or ks[0])
        if cap[1]:
            self.poly(list(loops[-1]), cs, fk or ks[-1])
        return self

    def prism(self, plan, levels, slots, ks=None, cap=(False, True), capslot=None, at=(0, 0)):
        """ตั้งผังซ้อนชั้น  levels = [(z, ขยาย)] หรือ [(z, ขยาย x, ขยาย y)]"""
        lp = []
        for lv in levels:
            sx, sy = (lv[1], lv[2]) if len(lv) > 2 else (lv[1], lv[1])
            lp.append([(x * sx + at[0], y * sy + at[1], lv[0]) for x, y in plan])
        return self.loops(lp, slots, ks, cap, capslot)

    def slab(self, outline, y0, y1, slot, edge=None, k=1.0, back=True, front=True, ke=0.85):
        """แผ่นตั้งในระนาบ xz จากเส้นรอบรูป (x, z)  ผิวหน้าอยู่ที่ y0 (น้อยกว่า = หันหน้า -Y) หลังอยู่ที่ y1"""
        o = [tuple(p) for p in outline]
        if sum(o[i][0] * o[(i + 1) % len(o)][1] - o[(i + 1) % len(o)][0] * o[i][1] for i in range(len(o))) < 0:
            o = o[::-1]
        ks = k if hasattr(k, "__len__") and not callable(k) else None
        if front:
            self.poly([(x, y0, z) for x, z in o], slot, k)
        if back:
            self.poly([(x, y1, z) for x, z in reversed(o)], slot, ks[::-1] if ks else k)
        e = slot if edge is None else edge
        if e >= 0:
            for i in range(len(o)):
                a, b = o[i], o[(i + 1) % len(o)]
                self.poly([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])], e, ke)
        return self

    def merge(self, o, deg=0.0, t=(0, 0, 0), mir=False):
        """แปะตะกร้าอื่นเข้ามา (หมุนรอบ z แล้วเลื่อน, mir = กลับซ้ายขวาก่อน)"""
        ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        i = len(self.v)
        for x, y, z in o.v:
            if mir:
                x = -x
            self.v.append((ca * x - sa * y + t[0], sa * x + ca * y + t[1], z + t[2]))
        self.c += o.c
        for f, s in zip(o.f, o.s):
            g = tuple(j + i for j in f)
            self.f.append(g[::-1] if mir else g)
            self.s.append(s)
        return self

    def warp(self, fn):
        """ดัดจุดทุกจุด fn(x, y, z) -> (x, y, z)"""
        self.v = [tuple(map(float, fn(*p))) for p in self.v]
        return self

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def chunk(self):
        C = np.empty((len(self.v), 3), F)
        V = np.asarray(self.v, F).reshape(-1, 3)
        for f, s in zip(self.f, self.s):
            idx = list(f)
            if s >= S.GLOW0:
                C[idx] = np.asarray([self.c[i] for i in idx], F)[:, None]
                continue
            n = newell([self.v[i] for i in idx])
            g = self.k * (1 - self.facet * abs(n[0]) - 0.22 * max(-n[2], 0.0))
            C[idx] = (np.asarray([self.c[i] for i in idx], F) * g)[:, None]
        return S.Chunk(V, list(self.f), self.s[0] if self.s else 0, None, 20.0, C, None, list(self.s))


def _dedupe(q, kk):
    out, ko = [], []
    for p, k in zip(q, kk):
        if not out or max(abs(p[i] - out[-1][i]) for i in range(3)) > 1e-5:
            out.append(p)
            ko.append(k)
    if len(out) > 1 and max(abs(out[0][i] - out[-1][i]) for i in range(3)) < 1e-5:
        out.pop()
        ko.pop()
    return out, ko


def turn(ch, deg=0.0, t=(0, 0, 0), s=None):
    """สำเนาของ Chunk ที่หมุนรอบ z แล้วเลื่อน"""
    c = S.Chunk(ch.v.copy(), list(ch.f), ch.slot, None if ch.n is None else ch.n.copy(), ch.angle, ch.c.copy(), None, ch.fslot)
    return c.xform(S.rot_xyz((0, 0, deg)), t, s)


def shade(ch, fn):
    """คูณความสว่างต่อจุดด้วย fn(x, y, z)"""
    ch.c = ch.c * np.asarray([fn(*map(float, p)) for p in ch.v], F).reshape(len(ch.v), -1)
    return ch


# ---------------------------------------------------------------- ผัง / เส้น
def redent(hx, hy, d, n=2):
    """ผังสี่เหลี่ยมย่อมุม n ชั้น ชั้นละ d เมตร (ครึ่งกว้าง hx, hy) ทวนเข็ม"""
    q = []
    for i in range(n + 1):
        q.append((hx - i * d, hy - (n - i) * d))
        if i < n:
            q.append((hx - (i + 1) * d, hy - (n - i) * d))
    return q + [(-x, y) for x, y in reversed(q)] + [(-x, -y) for x, y in q] + [(x, -y) for x, y in reversed(q)]


def circle(r, n, rot=0.0):
    return [(r * math.cos(TAU * i / n + rot), r * math.sin(TAU * i / n + rot)) for i in range(n)]


def arch(w, h, spring, kind="point", n=8):
    """เส้นซุ้ม (x, z) ซ้ายล่าง -> ยอด -> ขวาล่าง  spring = ความสูงที่เริ่มโค้ง"""
    a = w / 2
    if kind == "flat":
        return [(-a, 0), (-a, h), (a, h), (a, 0)]
    if kind == "round":
        return [(-a, 0)] + [(-a * math.cos(math.pi * i / n), spring + (h - spring) * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(a, 0)]
    if kind == "low":
        return [(-a, 0), (-a, spring), (0, h), (a, spring), (a, 0)]
    m = [(-a, 0), (-a, spring), (-a * 0.66, lerp(spring, h, 0.56)), (0, h)]
    return m + [(-x, z) for x, z in m[-2::-1]]


def grow(pts, d):
    """ขยายเส้นซุ้มออก d เมตร (ปลายล่างไม่ขยับลง)"""
    out = []
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        e1 = _unit(p[0] - a[0], p[1] - a[1]) if i > 0 else None
        e2 = _unit(b[0] - p[0], b[1] - p[1]) if i < len(pts) - 1 else None
        e1, e2 = e1 or e2, e2 or e1
        n1, n2 = (-e1[1], e1[0]), (-e2[1], e2[0])
        m = _unit(n1[0] + n2[0], n1[1] + n2[1])
        s = 1.0 / max(m[0] * n1[0] + m[1] * n1[1], 0.5)
        out.append((p[0] + m[0] * d * s, p[1] + m[1] * d * s if 0 < i < len(pts) - 1 else p[1]))
    return out


def _unit(x, y):
    n = math.hypot(x, y) or 1.0
    return x / n, y / n


def frame(inner, width, out, slot, panel=None, back=0.0, k=1.0, inset=0.07, kp=1.0, crest=0.0):
    """กรอบซุ้มนูนจากผนัง (ผนังอยู่ที่ y = back หันหน้า -Y) มีแผงบานอยู่ลึกในกรอบ  crest = ยอดแหลมเหนือซุ้ม"""
    m = Mesh()
    outer = grow(inner, width)
    if crest:
        t = max(range(len(outer)), key=lambda i: outer[i][1])
        outer[t] = (outer[t][0], outer[t][1] + crest)
    y = back - out
    for i in range(len(inner) - 1):
        a, b, c, d = outer[i], outer[i + 1], inner[i + 1], inner[i]
        m.poly([(a[0], y, a[1]), (d[0], y, d[1]), (c[0], y, c[1]), (b[0], y, b[1])], slot, k)
        m.poly([(a[0], back, a[1]), (a[0], y, a[1]), (b[0], y, b[1]), (b[0], back, b[1])], slot, 0.9 * k)
        m.poly([(d[0], y, d[1]), (d[0], back - inset, d[1]), (c[0], back - inset, c[1]), (c[0], y, c[1])], slot, 0.6 * k)
    if panel is not None:
        m.poly([(x, back - inset, z) for x, z in reversed(inner)], panel, kp)
    return m


# ---------------------------------------------------------------- ชิ้นส่วนซ้ำ ๆ
def column(m, x, y, z0, z1, w, slot, cap=None, base=None, sides=4, kt=0.75):
    """เสาเหลี่ยม ฐานบัว หัวบัวผาย"""
    a = w / 2
    cap = slot if cap is None else cap
    base = slot if base is None else base
    zb, zc = z0 + w * 0.6, z1 - w * 0.8
    p = redent(a, a, 0, 0) if sides == 4 else circle(a * 1.08, sides, math.pi / sides)
    return m.prism(p, [(z0, 1.45), (zb, 1.0), (zc, 0.94), (z1, 1.36)], [base, slot, cap], [0.85, 0.95, kt, 0.9], cap=(False, False), at=(x, y))


def leaf(cx, cz, ang, ln, wd, y, curl=0.0):
    """ใบไม้แบนหนึ่งใบ (จุดบนระนาบ xz ที่ y) ชี้ไปทาง ang องศา (0 = +x, 90 = ขึ้น)"""
    a = math.radians(ang)
    ux, uz, vx, vz = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
    pts = [(0, 0), (0.28, -0.42), (0.62, -0.34), (1.0, curl), (0.66, 0.30), (0.30, 0.42)]
    return [(cx + (p * ln) * ux + (q * wd) * vx, y, cz + (p * ln) * uz + (q * wd) * vz) for p, q in pts]


def crystal(m, p, d, ln, r, body, glow, sides=5, seed=0, sink=0.5):
    """ผลึกรอยแยก: แท่งเหลี่ยมปลายเฉียง บางหน้าเรืองแสง"""
    R = S.basis_from_dir(d)
    p = np.asarray(p, float) - np.asarray(R[:, 2], float) * sink
    ln = ln + sink
    ph = rnd(seed, 3) * TAU
    ring = lambda s, h, tilt=0.0: [tuple(p + R @ np.array([r * s * math.cos(TAU * i / sides + ph), r * s * math.sin(TAU * i / sides + ph),  # noqa: E731
                                                          h + tilt * math.cos(TAU * i / sides + ph)])) for i in range(sides)]
    a, b = ring(0.78, 0.0), ring(1.0, ln * (0.62 + 0.1 * rnd(seed, 1)), r * 0.8)
    tip = tuple(p + R @ np.array([r * 0.25 * math.cos(ph), r * 0.25 * math.sin(ph), ln]))
    g = int(rnd(seed, 5) * sides)
    for i in range(sides):
        j = (i + 1) % sides
        lit = i == g or (sides > 4 and i == (g + 2) % sides)
        m.poly([a[i], a[j], b[j], b[i]], glow if lit else body, [0.55, 0.55, 1.0, 1.0] if lit else [0.6, 0.6, 1.0, 1.0])
        m.poly([b[i], b[j], tip], glow if i == (g + 1) % sides else body, [0.9, 0.9, 1.0] if i == (g + 1) % sides else 1.0)
    return m


def lantern(m, x, y, z, r, h, glow, trim, sides=6, tail=True):
    """โคมแขวน จุดแขวนที่ z ห้อยลงยาว h (มีพู่ต่อลงไปอีก)"""
    lv = [(z - h, 0.40), (z - h * 0.88, 0.62), (z - h * 0.66, 1.0), (z - h * 0.34, 1.0), (z - h * 0.12, 0.62), (z, 0.30)]
    m.prism([(px * r, py * r) for px, py in circle(1.0, sides)], lv, [trim, glow, glow, glow, trim], [0.9, 0.72, 0.95, 1.0, 0.75, 0.9], cap=(True, False), at=(x, y))
    if tail:
        for q in (1, -1):
            m.poly([(x - q * r * 0.16, y, z - h * 1.42), (x + q * r * 0.16, y, z - h * 1.42), (x + q * r * 0.08, y, z - h * 0.98), (x - q * r * 0.08, y, z - h * 0.98)], trim)
    return m


def rod(m, a, b, r, slot, sides=4, k0=1.0, k1=1.0, r1=None, cap=False):
    """แท่งตรงบาง ๆ (สายเคเบิล ราว)"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    R = S.basis_from_dir(b - a)
    r1 = r if r1 is None else r1

    def ring(c, q):
        return [tuple(c + R @ np.array([q * math.cos(TAU * (i + 0.5) / sides), q * math.sin(TAU * (i + 0.5) / sides), 0])) for i in range(sides)]
    A, B = ring(a, r), ring(b, r1)
    for i in range(sides):
        j = (i + 1) % sides
        m.poly([A[i], A[j], B[j], B[i]], slot, [k0, k0, k1, k1])
    if cap:
        m.poly(A[::-1], slot, k0)
        m.poly(B, slot, k1)
    return m


# ---------------------------------------------------------------- หลังคาจั่วทรงไทย
class Slope:
    """เส้นหลังคาแอ่น: t = 0 สันหลังคา, 1 ชายคา -> (ระยะจากสัน, สูง)"""

    def __init__(self, zr, ze, w, sag=0.34):
        self.zr, self.ze, self.w, self.sag = zr, ze, w, sag

    def __call__(self, t):
        return self.w * t, self.zr - (self.zr - self.ze) * (t * (1 + self.sag) - self.sag * t * t)

    def at(self, y):
        return self(clamp(y / self.w))[1]


def roof_leaf(m, sl, x0, x1, ta, tb, lift, field, border, ends=(True, True), seg=3, th=0.16, strip=1.15, soffit=None, edge=0.42, kf=1.0):
    """หลังคาหนึ่งตับ สองข้าง (y ลบ/บวก) จาก x0 ถึง x1  ขอบเขียว พื้นส้ม ไล่ลอนสลับอ่อนแก่"""
    lnw = math.hypot(sl.w, sl.zr - sl.ze)
    te = tb - edge / lnw
    ts = [lerp(ta, te, i / seg) for i in range(seg + 1)] + [tb]
    xa, xb = x0 + (edge if ends[0] else 0), x1 - (edge if ends[1] else 0)
    n = max(1, round((xb - xa) / strip))
    xs = ([(x0, border)] if ends[0] else []) + [(lerp(xa, xb, i / n), field) for i in range(n)] + ([(xb, border)] if ends[1] else [])
    xe = [x for x, _ in xs] + [x1]
    for sg in (-1, 1):
        P = [(sg * sl(t)[0], sl(t)[1] + lift) for t in ts]
        for r in range(len(ts) - 1):
            (y0, z0), (y1, z1) = P[r], P[r + 1]
            last = r == len(ts) - 2
            cols = [(x0, x1, border, 0)] if last else [(xe[i], xe[i + 1], xs[i][1], i) for i in range(len(xs))]
            for a, b, s, i in cols:
                kk = kf * (0.98 if s == border else (1.0 if i % 2 else 0.84)) * lerp(0.86, 1.0, (r + 1) / len(ts))
                q = [(a, y1, z1), (b, y1, z1), (b, y0, z0), (a, y0, z0)]
                m.poly(q if sg < 0 else q[::-1], s, kk)
        ya, za = P[-1]
        q = [(x0, ya, za - th), (x1, ya, za - th), (x1, ya, za), (x0, ya, za)]
        m.poly(q if sg < 0 else q[::-1], border, 0.8)
        if soffit is not None:
            for r in range(0, len(ts) - 1):
                (y0, z0), (y1, z1) = P[r], P[r + 1]
                q = [(x0, y0, z0 - th), (x1, y0, z0 - th), (x1, y1, z1 - th), (x0, y1, z1 - th)]
                m.poly(q if sg < 0 else q[::-1], soffit, 0.7)
    return m


def bargeboard(m, sl, x, sx, ta, tb, lift, slot, teeth=6, th=0.20, up=0.12, down=0.34, tooth=0.40, curl=0.8):
    """ป้านลมหนึ่งช่วงตับ (สองข้าง) มีใบระกาและหางหงส์  x = ตำแหน่งแผ่น, sx = ทิศหันออก"""
    o = []
    for i in range(teeth):
        t0, t1 = lerp(ta, tb, i / teeth), lerp(ta, tb, (i + 1) / teeth)
        y, z = sl(t0)
        o.append((y, z + lift + up))
        y, z = sl(lerp(t0, t1, 0.42))
        o.append((y + tooth * 0.10, z + lift + up + tooth))
    y, z = sl(tb)
    c = curl
    o += [(y + 0.02 * c, z + lift + up), (y + 0.40 * c, z + lift + 0.10 * c), (y + 0.60 * c, z + lift + 0.98 * c),
          (y + 0.90 * c, z + lift + 0.22 * c), (y + 0.60 * c, z + lift - 0.22 * c), (y + 0.06 * c, z + lift - down)]
    top, bot = [], []
    for i in range(3):
        y, z = sl(lerp(ta, tb, i / 2))
        top.append((y, z + lift + up))
        bot.append((y, z + lift - down))
    o += [bot[1], bot[0]]
    t = Mesh()
    t.slab(o, -th / 2, th / 2, slot, edge=-1)
    for i in range(2):                               # สันบนและท้องแผ่น (ใบระกาเป็นแผ่นบาง ไม่ต้องมีความหนา)
        (a, za), (b, zb) = top[i], top[i + 1]
        t.poly([(a, -th / 2, za), (b, -th / 2, zb), (b, th / 2, zb), (a, th / 2, za)], slot, 1.0)
        (a, za), (b, zb) = bot[i], bot[i + 1]
        t.poly([(a, -th / 2, za), (a, th / 2, za), (b, th / 2, zb), (b, -th / 2, zb)], slot, 0.8)
    for mir in (False, True):
        q = Mesh()
        q.merge(t, mir=mir)
        m.merge(q, 90, (x, 0, 0))
    return m


def chofa(x, z, sx, h, slot, r=0.15):
    """ช่อฟ้า: เขาเรียวโค้งที่ปลายสัน มีจะงอยเล็กที่อก"""
    p = [(-0.10, -0.06), (0.17, 0.17), (0.235, 0.38), (0.165, 0.64), (0.23, 1.0)]
    c = S.pipe([(x + a * h * sx, 0, z + b * h) for a, b in p], [r * 1.25, r * 1.2, r * 0.95, r * 0.55, 0.012], slot, seg=4, n=7, cap=False, angle=60)
    i = len(c.v)
    q = [(0.20, 0.27), (0.40, 0.30), (0.25, 0.41)]
    v = [(x + a * h * sx, y, z + b * h) for y in (-0.03, 0.03) for a, b in q]
    c.v = np.concatenate([c.v, np.asarray(v, F)])
    c.c = np.ones((len(c.v), 3), F)
    f = [(i, i + 1, i + 2), (i + 5, i + 4, i + 3)]
    c.f += f if sx > 0 else [t[::-1] for t in f]
    return c


def pediment(m, sl, x, sx, zb, back, gold, drop=0.16, relief=True, inset=0.0, border=None):
    """หน้าบันสามเหลี่ยมใต้หลังคา ลายพรรณไม้ก้านขดคิดเอง (ไม่มีรูปเคารพหรือตรา)"""
    ts = [i / 5 for i in range(6)]
    L = [(-sl(t)[0], sl(t)[1] - drop) for t in reversed(ts)]
    R = [(sl(t)[0], sl(t)[1] - drop) for t in ts[1:]]
    pts = [(y, max(z, zb)) for y, z in L + R]
    w = max(abs(y) for y, z in pts if z > zb - 1e-6)
    t = Mesh()
    o = [(-w, zb)] + [p for p in pts if p[1] > zb + 1e-4] + [(w, zb)]
    t.poly([(a, 0, b) for a, b in o][::-1], back, 0.95)
    if relief:
        h = sl.zr - drop - zb
        c = zb + h * 0.10
        y = -0.09
        t.poly(leaf(0, c, 90, h * 0.62, h * 0.30, y), gold)
        for s in (-1, 1):
            for i, (u, v, a, q) in enumerate(((0.10, 0.06, 62, 0.40), (0.15, 0.02, 30, 0.42), (0.36, 0.04, 58, 0.27), (0.42, 0.01, 18, 0.34), (0.66, 0.02, 34, 0.20))):
                p = leaf(s * w * u, c + h * v, a if s > 0 else 180 - a, h * q, h * q * 0.46 * s, y, 0.22)
                t.poly(p if s > 0 else p[::-1], gold, 0.95 - 0.06 * i)
        bz = h * 0.07
        t.poly([(-w * 0.98, y, zb), (w * 0.98, y, zb), (w * 0.90, y, zb + bz), (-w * 0.90, y, zb + bz)], border if border is not None else gold, 0.9)
    m.merge(t, 90 * sx, (x - inset * sx, 0, 0))
    return m


# ---------------------------------------------------------------- เงาอม + ไล่สี
_DIRS = None


def _hemi(n):
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        r = math.sqrt(u)
        a = i * 2.399963
        out.append((r * math.cos(a), r * math.sin(a), math.sqrt(max(0.0, 1 - u))))
    return np.asarray(out, F)


def bake(chunks, reach=3.0, k=0.8, lo=0.30, rays=14, ground=0.0, extra=None):
    """เงาอมต่อจุด: ยิงรังสีครึ่งทรงกลม ระยะ reach เมตร  ช่องเรืองแสงไม่โดน"""
    from mathutils.bvhtree import BVHTree
    V = np.concatenate([c.v for c in chunks]).astype(float)
    polys, off = [], 0
    for c in chunks:
        polys += [tuple(int(i) + off for i in f) for f in c.f]
        off += len(c.v)
    bvh = BVHTree.FromPolygons(V.tolist(), polys)
    D = _hemi(rays)
    for c in chunks:
        glow = np.zeros(len(c.v), bool)
        for i, f in enumerate(c.f):
            if (c.fslot[i] if c.fslot else c.slot) >= S.GLOW0:
                glow[list(f)] = True
        if glow.all():
            continue
        N = c.n if c.n is not None else S._vnormals(c.v, c.f)
        memo = {}
        occ = np.zeros(len(c.v), F)
        eps = min(0.05, reach * 0.02)
        for i in range(len(c.v)):
            if glow[i]:
                continue
            p, n = c.v[i], N[i]
            key = (round(float(p[0]) * 20), round(float(p[1]) * 20), round(float(p[2]) * 20), round(float(n[0]) * 4), round(float(n[1]) * 4), round(float(n[2]) * 4))
            a = memo.get(key)
            if a is None:
                W = (D @ S.basis_from_dir(n).T).tolist()
                o = (p + n * eps).tolist()
                a = 0.0
                for d in W:
                    h = bvh.ray_cast(o, d, reach)[3]
                    if h is not None:
                        a += 1 - (h / reach) ** 1.5
                    elif ground is not None and d[2] < -1e-3:
                        t = (ground - o[2]) / d[2]
                        if 0 <= t < reach:
                            a += 0.7 * (1 - (t / reach) ** 1.5)
                a /= rays
                memo[key] = a
            occ[i] = a
        c.c = c.c * np.where(glow, 1.0, np.clip(1 - k * occ * 1.25, lo, 1.0))[:, None].astype(F)


def warm(chunks, lamps, tint=(1.0, 0.86, 0.66)):
    """แสงโคมย้อมผนังใกล้ ๆ  lamps = [(x, y, z, รัศมี, แรง)]"""
    if not lamps:
        return
    T = np.asarray(tint, F)
    for c in chunks:
        g = np.zeros(len(c.v), F)
        for x, y, z, r, a in lamps:
            d = np.linalg.norm(c.v - F([x, y, z]), axis=1) / r
            g = np.maximum(g, a * np.clip(1 - d, 0, 1) ** 1.3)
        if g.max() <= 0:
            continue
        g = g[:, None]
        c.c = np.clip(c.c * (1 + 0.75 * g), 0, 1) * (1 - g + g * T)


def finish(model, reach=3.0, k=0.8, lo=0.30, fade=None, lamps=None, rays=14, ground=0.0):
    """ปิดงานหนึ่งชิ้น  fade = (z เริ่ม, z ยอด, ความสว่างที่ยอด)"""
    bake(model.chunks, reach, k, lo, rays, ground)
    warm(model.chunks, lamps)
    if fade:
        z0, z1, kt = fade
        for c in model.chunks:
            t = np.clip((c.v[:, 2] - z0) / (z1 - z0), 0, 1)
            m = 1 - (1 - kt) * t * t * (3 - 2 * t)
            gl = np.zeros(len(c.v), bool)
            for i, f in enumerate(c.f):
                if (c.fslot[i] if c.fslot else c.slot) >= S.GLOW0:
                    gl[list(f)] = True
            c.c = c.c * np.where(gl, 1.0, m)[:, None].astype(F)
    return model


# ---------------------------------------------------------------- ตรวจงานอัตโนมัติ
def inspect(name, chunks, gap=0.03, n=70):
    """ยิงรังสีจากรอบทิศ: หน้าที่เจอก่อนต้องหันมาหาเรา (ไม่งั้น = หน้ากลับ/รู)  และหาหน้าที่ซ้อนกันห่างไม่ถึง gap เมตร"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V = np.concatenate([c.v for c in chunks]).astype(float)
    polys, slots, off = [], [], 0
    for c in chunks:
        polys += [tuple(int(i) + off for i in f) for f in c.f]
        slots += list(c.fslot) if c.fslot else [c.slot] * len(c.f)
        off += len(c.v)
    bvh = BVHTree.FromPolygons(V.tolist(), polys)
    N = [newell([V[i] for i in f]) for f in polys]
    lo, hi = V.min(0), V.max(0)
    ce, rad = (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2 + 1
    bad, tot, where = 0, 0, {}
    for yaw in range(0, 360, 30):
        for pitch in (0, 8, 30, 62):                 # 0 = กล้องระดับตาคนเดิน มองเฉียงขึ้น
            a, p = math.radians(yaw), math.radians(pitch)
            d = np.array([math.sin(a) * math.cos(p), -math.cos(a) * math.cos(p), math.sin(p)])
            B = S.basis_from_dir(d).astype(float)
            eye = np.array([ce[0] + d[0] * rad * 1.25, ce[1] + d[1] * rad * 1.25, 1.6])
            for i in range(n):
                for j in range(n):
                    q = ce + B[:, 0] * rad * (2 * (i + 0.5) / n - 1) + B[:, 1] * rad * (2 * (j + 0.5) / n - 1)
                    if pitch:
                        o, w = q + d * rad * 2, -d
                    else:
                        o, w = eye, (q - eye) / np.linalg.norm(q - eye)
                    h = bvh.ray_cast(o.tolist(), w.tolist())
                    if h[0] is None or (w[2] < 0 and h[0][2] < 0):
                        continue
                    tot += 1
                    if float(Vector(N[h[2]]).dot(Vector(w))) > 0.02:
                        bad += 1
                        key = (round(h[0][0] * 2) / 2, round(h[0][1] * 2) / 2, round(h[0][2] * 2) / 2, slots[h[2]])
                        where[key] = where.get(key, 0) + 1
    fight = {}
    for i, f in enumerate(polys):
        P = [V[j] for j in f]
        c = np.mean(P, 0)
        for w in (0.0, 0.5):
            for q in ([c] if w == 0 else [lerp(c, a, 0.7) for a in P]):
                nn = np.asarray(N[i])
                h = bvh.ray_cast((q + nn * gap).tolist(), (-nn).tolist(), gap * 2)
                if h[0] is not None and h[2] != i and abs(float(np.dot(N[h[2]], nn))) > 0.985 and float(np.dot(N[h[2]], nn)) > 0:
                    key = (round(float(q[0]), 1), round(float(q[1]), 1), round(float(q[2]), 1), slots[i], slots[h[2]])
                    fight[key] = fight.get(key, 0) + 1
    print(f"  ตรวจ {name}: หน้ากลับ {bad}/{tot} ({100 * bad / max(tot, 1):.2f}%)  ซ้อนระนาบ {len(fight)}  z ต่ำสุด {lo[2]:.3f}  ขนาด {hi[0] - lo[0]:.2f}x{hi[1] - lo[1]:.2f}x{hi[2]:.2f}")
    for k, v in sorted(where.items(), key=lambda t: -t[1])[:6]:
        print("     กลับ", k, v)
    for k, v in list(fight.items())[:8]:
        print("     ซ้อน", k)
