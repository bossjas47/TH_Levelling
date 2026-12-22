"""ตัวช่วยเสริมของชุดดันเจียน kit_C (เหมืองใต้ตึก) และ kit_B (ดงกล้วย) ต่อยอดจาก kit_common

* ผลึก / รอยแตกเรืองแสง / เหล็กเส้น / แถบเตือน          (kit_C)
* ใบไม้แถบกว้าง / ก้านโค้ง / ผิวน้ำ                     (kit_B)
* `run` เหมือน kit_common.run แต่เขียน `light` ของผนัง พื้น และฉากยักษ์ลง meta ด้วย (เกมระบายวงแสงบนพื้นจากค่านี้ทุกชิ้น)
"""
import fnmatch
import json
import math
import os
import time

from kit_common import M, S, TAU, circle, crack, fill, np, stroke, unit

LDIR = unit((-0.50, -0.62, 0.60))                     # ทิศแสงสมมุติที่ใช้ตัดน้ำหนักหน้าผลึก


def crystal(p, b, d, L, r, slots, n=5, k=1.0, lo=0.16, tip=0.34, ph=None, core=True, sq=1.0):
    """ผลึกแท่งปลายแหลม โคนที่ b ชี้ไปทาง d ยาว L รัศมี r  โคนจมมืด ปลายสว่าง หน้าแต่ละด้านสว่างไม่เท่ากัน (3n + 1 tris)
    slots = (สว่าง, เข้ม, แกนขาว)  k = ความสว่างรวม"""
    q = p.rng
    gv, gd, gh = slots
    R = S.basis_from_dir(unit(d)).astype(float)
    b = np.asarray(b, float)
    ph = q.uniform(0, TAU) if ph is None else ph
    A = [ph + TAU * (i + q.uniform(-0.18, 0.18)) / n for i in range(n)]
    P = lambda rr, a, h: b + R @ np.array([rr * math.cos(a), rr * math.sin(a) * sq, h])          # noqa: E731
    lo_ = [P(r * 0.74, a, 0.0) for a in A]
    hi_ = [P(r, a, L * (1 - tip) * q.uniform(0.92, 1.06)) for a in A]
    t = P(r * q.uniform(0.0, 0.35), q.uniform(0, TAU), L)
    best = None
    for i in range(n):
        j = (i + 1) % n
        s = float(unit(np.cross(lo_[j] - lo_[i], hi_[i] - lo_[i])) @ LDIR)
        s2 = float(unit(np.cross(hi_[j] - hi_[i], t - hi_[i])) @ LDIR)
        for sh, f in ((s, 0), (s2, 1)):
            sl, c = (gv, 0.98) if sh > 0.52 else (gv, 0.62) if sh > 0.10 else (gd, 0.95) if sh > -0.45 else (gd, 0.55)
            c *= k
            if f:
                p.poly([hi_[i], hi_[j], t], sl, [c * 0.95, c * 0.95, min(1.0, c * 1.25)])
            else:
                p.poly([lo_[i], lo_[j], hi_[j], hi_[i]], sl, [c * lo, c * lo, c * 0.88, c * 0.88])
        if best is None or s > best[0]:
            best = (s, i, j)
    if core:                                                  # เสี้ยวสะท้อนขาวบนหน้าที่สว่างสุด
        _, i, j = best
        e = unit(np.cross(lo_[j] - lo_[i], hi_[i] - lo_[i])) * max(0.004, r * 0.03)
        m = lambda u, v: lo_[i] * (1 - u) * (1 - v) + lo_[j] * u * (1 - v) + hi_[j] * u * v + hi_[i] * (1 - u) * v + e          # noqa: E731
        p.poly([m(0.20, 0.30), m(0.36, 0.50), m(0.30, 0.97)], gh, [0.35 * k, 0.8 * k, min(1.0, 0.95 * k)])
    return p


def vein(p, pts, w, slots, gap, y=0.0, k=0.9, halo=3.2, hc=0.12, start=0.6, dy=0.004):
    """รอยแตกเรืองแสงบนระนาบผนัง: แสงอาบผิวแบบตัดชั้น -> ร่องดำ -> เส้นสว่าง (6 tris ต่อช่วง)"""
    gv, gd, _ = slots
    if halo:
        crack(p, pts, w * halo, gd, y - dy, c=hc, start=0.8)
    crack(p, pts, w, gap, y - 2 * dy, start=start)
    crack(p, pts, w * 0.52, gv, y - 3 * dy, c=k, start=start * 0.8)


def tape(p, a, b, w, slots, sag=0.12, n=6, tw=0.0, c=0.9):
    """แถบเตือนหย่อนจาก a ถึง b สลับสีเป็นลายเฉียง (เห็นสองด้าน 4 tris ต่อช่วง)  tw = พลิ้วชายล่าง"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    f = lambda t: a + (b - a) * t - np.array([0, 0, sag * 4 * t * (1 - t)])          # noqa: E731
    e = min(0.45 / n, 0.7 * w / max(1e-6, float(np.linalg.norm(b - a))))
    r = p.rng
    T = [f(0.0)] + [f(i / n + e) for i in range(1, n)] + [f(1.0)]
    B = [f(i / n - (e if 0 < i < n else 0)) + np.array([r.uniform(-tw, tw), r.uniform(-tw, tw), -w]) for i in range(n + 1)]
    for i in range(n):
        p.poly([B[i], B[i + 1], T[i + 1], T[i]], slots[i % len(slots)], c, two=True)


def chevron(p, x0, x1, z0, z1, n, slot, y=0.0, c=0.7, rise=0.5, fill_=0.5):
    """ลายเฉียงเตือนอันตรายในกรอบ x0..x1 z0..z1 (2 tris ต่อเส้น) ขอบบนล่างไม่ล้นกรอบ"""
    h = (z1 - z0) / n
    up = (x1 - x0) * rise
    for i in range(n):
        a = z0 + i * h
        q = [(x0, a), (x1, a + up), (x1, a + up + h * fill_), (x0, a + h * fill_)]
        fill(p, [(x, min(z, z1)) for x, z in q], slot, c, y)


def rebar(p, pts, r, slot, seg=3, c=1.0):
    p.tube(pts, r, slot, seg, (False, True), c=c)


def hoop(p, x, y, z, R, w, n, slot, axis="x", c=1.0, ph=0.0):
    """ห่วงแบนรอบแกน (ริบบิ้นสองด้าน 4n tris)"""
    A = [ph + TAU * i / n for i in range(n)]
    f = {"x": lambda a, s: (x + s, y + R * math.cos(a), z + R * math.sin(a)), "z": lambda a, s: (x + R * math.cos(a), y + R * math.sin(a), z + s)}[axis]
    for i in range(n):
        a, b = A[i], A[(i + 1) % n]
        p.poly([f(a, -w / 2), f(b, -w / 2), f(b, w / 2), f(a, w / 2)], slot, c * (1.0 if i % 2 else 0.86), two=True)


def on_cyl(p, cx, cy, R, a0, pts, slot, c, d=0.008, n=None):
    """แปะรูป (องศาจากหน้า, z) ลงบนผิวทรงกระบอกแกนตั้ง ทีละแผ่นสี่เหลี่ยม"""
    q = [(cx + (R + d) * math.sin(math.radians(a0 + a)), cy - (R + d) * math.cos(math.radians(a0 + a)), z) for a, z in pts]
    p.poly(q, slot, c)


# ================================================================ ใบไม้ ไผ่ โคมกระดาษ (kit_B)
_LW = ((0.0, 0.05), (0.09, 0.07), (0.16, 0.62), (0.32, 0.97), (0.55, 1.0), (0.78, 0.86), (0.92, 0.56), (1.0, 0.16))      # ความกว้างใบกล้วยตามยาว


def _lw(t):
    return float(np.interp(t, [q[0] for q in _LW], [q[1] for q in _LW]))


def blade(p, P, S_, N, W, slots, n=5, tear=0.3, v=0.2, flap=0.10, two=False, c=1.0, under=None, t0=0.10, rib=None, rw=0.05, ribc=1.0, miss=0.0):
    """แผ่นใบกว้างฉีกเป็นริ้ว  P(t) = เส้นกลางใบ  S_(t) = ทิศข้างซ้าย  N(t) = ทิศบนใบ  slots = (ครึ่งซ้าย, ครึ่งขวา)
    v = ใบตกข้าง (ลบ) หรือห่อขึ้น (บวก) ต่อความกว้าง  flap = ริ้วห้อยไม่เท่ากัน  (4n tris, สองด้าน 8n)"""
    r = p.rng
    T = np.linspace(t0, 1.0, n + 1)
    dt = (1.0 - t0) / n
    for i in range(n):
        for s in (1, -1):
            if miss and r.random() < miss and 0 < i < n - 1:
                continue
            a, b = T[i], T[i + 1]
            g0 = dt * tear * r.uniform(0.0, 0.7) if i else 0.0
            g1 = dt * tear * r.uniform(0.3, 1.0) if i < n - 1 else 0.0
            sag = -flap * W * r.uniform(0.0, 1.0)
            u0, u1 = _lw(a + g0) * W, _lw(b - g1) * W * r.uniform(0.90, 1.06)
            m0, m1 = P(a), P(b)
            o0 = P(a + g0 + dt * 0.10) + S_(a) * (s * u0) + N(a) * (v * u0) + np.array([0, 0, sag])
            o1 = P(b - g1 + dt * 0.10 * (i < n - 1)) + S_(b) * (s * u1) + N(b) * (v * u1) + np.array([0, 0, sag])
            q = [m0, m1, o1, o0] if s > 0 else [m0, o0, o1, m1]
            k = c * r.uniform(0.88, 1.08)
            cc = [k * 0.92, k * 0.92, k * 1.06, k * 1.06]
            p.poly([tuple(x) for x in q], slots[0 if s > 0 else 1], cc)
            if two:
                p.poly([tuple(x) for x in q[::-1]], slots[1] if under is None else under, k * 0.85)
    if rib is not None:                                       # เส้นกลางใบ (2 tris ต่อช่วง ใช้ 3 ช่วง)
        Q = (0.0, 0.30, 0.64, 0.97)
        for a, b in zip(Q, Q[1:]):
            w0, w1 = rw * W * (1.25 - a), rw * W * (1.25 - b)
            e0, e1 = N(a) * 0.012, N(b) * 0.012
            p.poly([tuple(x) for x in (P(a) - S_(a) * w0 + e0, P(b) - S_(b) * w1 + e1, P(b) + S_(b) * w1 + e1, P(a) + S_(a) * w0 + e0)], rib, ribc)


def _curve(base, D, L, el, bend, m=16, k=1.25):
    """เส้นโค้งในระนาบ (D, z): เริ่มที่มุมเงย el แล้วก้มลงรวม bend องศา  คืนฟังก์ชันตำแหน่ง ทิศปลาย ทิศบน"""
    base, D = np.asarray(base, float), np.asarray(D, float)
    Z = np.array([0, 0, 1.0])
    ts = np.linspace(0, 1, m + 1)
    th = np.radians(el - bend * ts ** k)
    pts = [base]
    for i in range(m):
        a = (th[i] + th[i + 1]) / 2
        pts.append(pts[-1] + (D * math.cos(a) + Z * math.sin(a)) * (L / m))
    pts = np.array(pts)

    def P(t):
        x = min(max(t, 0.0), 1.0) * m
        i = min(int(x), m - 1)
        return pts[i] + (pts[i + 1] - pts[i]) * (x - i)

    def N(t):
        a = float(np.interp(t, ts, th))
        return Z * math.cos(a) - D * math.sin(a)
    return P, N


def bleaf(p, base, az, L, W, slots, el=60.0, bend=110.0, n=5, two=True, **k):
    """ใบกล้วยสามมิติ ออกจาก base ไปทางมุมราบ az (องศา 0 = +X, -90 = -Y)"""
    a = math.radians(az)
    D, S_ = np.array([math.cos(a), math.sin(a), 0.0]), np.array([-math.sin(a), math.cos(a), 0.0])
    P, N = _curve(base, D, L, el, bend)
    blade(p, P, lambda t: S_, N, W, slots, n, two=two, **k)
    return P


def wleaf(p, x, z, ang, L, W, slots, y=(-0.05, -0.25), bend=70.0, n=5, v=0.25, **k):
    """ใบกล้วยแบนบนผนังหันหน้า -Y  โคนที่ (x, z) ชี้ไปมุม ang (0 = ขวา 90 = บน) ปลายห้อยลง bend องศา  y = (โคน, ปลาย)
    v = ขอบใบถอยเข้าผนังต่อความกว้าง ทำให้สองครึ่งรับแสงไม่เท่ากัน"""
    s = 1.0 if math.cos(math.radians(ang)) >= 0 else -1.0
    el = ang if s > 0 else 180 - ang
    P0, N0 = _curve((0, 0, 0), (1, 0, 0), L, el, bend)

    def P(t):
        q = P0(t)
        return np.array([x + s * q[0], y[0] + (y[1] - y[0]) * min(1.0, 1.15 * t), z + q[2]])

    def S_(t):
        q = N0(t)
        return np.array([s * q[0], 0, q[2]]) * s
    blade(p, P, S_, lambda t: np.array([0, -1.0, 0]), W, slots, n, two=False, v=-v, **k)
    return P


def pole(p, x, z0, z1, r, y, slot, c=1.0, lean=0.0, tip=None, nodes=(), nslot=None, cut=0.22, breaks=(), nc=0.55):
    """ลำไผ่แนบผนัง เห็นสามหน้า (6 tris ต่อช่วง + ปลายตัดเฉียง 2 + ข้อ 2)  lean = เอนไปข้าง (ม.) ที่ปลาย"""
    f = lambda z: x + lean * (z - z0) / max(1e-6, z1 - z0)          # noqa: E731
    X = ((-1.0, 0.0), (-0.52, -0.86), (0.52, -0.86), (1.0, 0.0))
    Z = [z0, *[b for b in breaks if z0 < b < z1], z1]
    q = lambda i, z, top=False: (f(z) + X[i][0] * r, y + X[i][1] * r, z - (cut if top and i in (1, 2) else 0))          # noqa: E731
    for a, b in zip(Z, Z[1:]):
        top = b == z1 and tip is not None
        for i in range(3):
            k = c * (0.80, 1.0, 0.70)[i]
            p.poly([q(i, a), q(i + 1, a), q(i + 1, b, top), q(i, b, top)], slot, k)
    if tip is not None:
        p.poly([q(1, z1, True), q(2, z1, True), q(3, z1), q(0, z1)], tip, 1.0)
    for z in nodes:
        if z0 < z < z1 - cut:
            u = f(z)
            p.poly([(u - r * 1.02, y - 0.004, z - 0.016), (u - 0.0, y - r * 0.90 - 0.006, z - 0.030), (u + r * 1.02, y - 0.004, z - 0.016), (u, y - r * 0.90 - 0.006, z + 0.016)], slot if nslot is None else nslot, nc)


def lantern(p, x, y, z, r, h, slot, cap, seg=6, on=1.0, tassel=None, rows=3, cord=None, tl=0.22):
    """โคมกระดาษ กลางโคมที่ (x, y, z) สว่างกลางมืดขอบ (~seg*2*(rows-1)... + ฝา)"""
    if rows >= 3:
        prof, cc = [(0.50 * r, -h / 2), (r, -h * 0.16), (r, h * 0.16), (0.50 * r, h / 2)], [0.45, 0.95, 1.0, 0.55]
    else:
        prof, cc = [(0.50 * r, -h / 2), (r, 0.0), (0.50 * r, h / 2)], [0.50, 1.0, 0.60]
    p.lathe(prof, slot, seg, (x, y, z), caps=(True, False), angle=80, c=[k * on for k in cc])
    p.lathe([(0.56 * r, h / 2 - 0.004), (0.40 * r, h / 2 + 0.16 * r)], cap, seg, (x, y, z), caps=(False, True), angle=30, c=1.2)
    if tassel is not None:
        w = r * 0.22
        p.poly([(x - w * 0.5, y, z - h / 2), (x - w, y, z - h / 2 - tl), (x + w, y, z - h / 2 - tl), (x + w * 0.5, y, z - h / 2)], tassel, 0.9, two=True)
    if cord:
        p.tube([(x, y, z + h / 2), cord], 0.010 + r * 0.02, cap, 3, caps=(False, False), c=1.2)


def tuft(p, x, y, z, h, n, slot, w=0.035, spread=0.5, c=(0.6, 1.0), two=False, az=None):
    """กอหญ้า ใบละ 1 tri (สองด้าน 2)"""
    r = p.rng
    for i in range(n):
        u = (i + 0.5) / n - 0.5
        b = x + u * w * n * 0.9
        L = h * r.uniform(0.65, 1.1) * (1 - 0.5 * abs(u))
        tx, ty = b + u * 2 * spread * h + r.uniform(-0.05, 0.05) * h, y - r.uniform(0.0, 0.25) * h
        p.poly([(b - w / 2, y, z), (b + w / 2, y, z), (tx, ty, z + L)], slot, [c[0], c[0], c[1] * r.uniform(0.85, 1.1)], two=two)


def pad(p, x, y, r, rz, slot, z=0.004, c=1.0, n=8, sq=1.0, rim=None):
    """ใบบัวแบน มีรอยบาก (n tris)"""
    a = [math.radians(rz + 14 + (332 / n) * i) for i in range(n + 1)]
    o = [(x + 0.12 * r * math.cos(math.radians(rz)), y + 0.12 * r * math.sin(math.radians(rz)))] + [(x + r * math.cos(t), y + r * sq * math.sin(t)) for t in a]
    p.poly([(u, v, z) for u, v in o], slot, [c * 0.7] + [c * (0.9 + 0.15 * (i % 2)) for i in range(n + 1)])


def lotus(p, x, y, z, r, slots, n=6, open_=0.75, c=1.0, h=1.0, two=False, inner=None):
    """ดอกบัวกลีบแหลมสองชั้น (n*2 + n tris)"""
    for k, (q, zz, sl, m) in enumerate(((1.0, 0.45, slots[0], n), (0.62, 0.95, slots[1], inner or max(4, n - 1)))):
        for i in range(m):
            a = TAU * (i + 0.5 * k) / m
            w = TAU / m * 0.62
            e = open_ * q * r
            b0, b1 = (x + 0.28 * e * math.cos(a - w), y + 0.28 * e * math.sin(a - w), z), (x + 0.28 * e * math.cos(a + w), y + 0.28 * e * math.sin(a + w), z)
            m0, m1 = (x + 0.80 * e * math.cos(a - w * 0.62), y + 0.80 * e * math.sin(a - w * 0.62), z + 0.45 * zz * r * h), (x + 0.80 * e * math.cos(a + w * 0.62), y + 0.80 * e * math.sin(a + w * 0.62), z + 0.45 * zz * r * h)
            t = (x + e * 1.12 * math.cos(a), y + e * 1.12 * math.sin(a), z + zz * r * h)
            q_ = [b0, m0, t, m1, b1]
            p.poly(q_, sl, [0.45 * c, 0.8 * c, 1.0 * c, 0.8 * c, 0.45 * c], two=two)


def cone(p, x, y, z, r, h, slot, seg=6, c=1.0, tip=None, tc=1.0, tr=0.18, lean=(0, 0)):
    """กรวยใบตอง ปลายมีดอกไม้หรือจุดธูป"""
    t = (x + lean[0], y + lean[1], z + h)
    P = [(x + r * math.cos(TAU * i / seg + 0.3), y + r * math.sin(TAU * i / seg + 0.3), z) for i in range(seg)]
    for i in range(seg):
        k = c * (1.0 if i % 2 else 0.72)
        p.poly([P[i], P[(i + 1) % seg], t], slot, [k * 0.7, k * 0.7, k * 1.1])
    if tip is not None:
        q = r * tr * 2
        p.lathe([(0, -q), (q, 0), (0, q)], tip, 4, (t[0], t[1], t[2] + q * 0.4), caps=(False, False), angle=10, c=tc)


def swag(p, a, b, sag, w, slot, n=6, c=1.0, two=True, fold=0.35):
    """ผ้าขึงหย่อนเป็นท้องช้าง กว้าง w ห้อยลง (2n tris หรือ 4n สองด้าน)"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    r = p.rng
    f = lambda t: a + (b - a) * t - np.array([0, 0, sag * 4 * t * (1 - t)])          # noqa: E731
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        w0, w1 = (w * (0.45 + fold * 4 * t * (1 - t) + 0.25) for t in (t0, t1))
        p.poly([tuple(f(t0) - np.array([0, 0, w0])), tuple(f(t1) - np.array([0, 0, w1])), tuple(f(t1)), tuple(f(t0))], slot, [c * 0.7, c * 0.7, c * (1.05 if i % 2 else 0.85), c * (1.05 if i % 2 else 0.85)], two=two)


# ================================================================ สร้างทั้งชุด
def run(name, rows, reg, order=None):
    """เหมือน kit_common.run  แต่ meta รวม `light` ของทุกชิ้น (ผนัง พื้น ลานบอส ฉากยักษ์)"""
    t0 = time.time()
    dev = os.environ.get("KIT_DEV")
    only = [s for s in os.environ.get("KIT_ONLY", "").split(",") if s] if dev else []
    names = [n for n in (order or reg) if not only or any(fnmatch.fnmatch(n, o) for o in only)]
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
        flat = n.startswith(("floor", "wall", "awall", "arena", "big", "corner"))
        if not flat or "light" in p.meta:
            meta[n] = {**p.meta, "h": p.meta.get("h", round(float(hi[2]), 2))}
        print(f"  {n:12s} {ob['tris']:5d}/{p.budget:<5d} x {lo[0]:6.2f}..{hi[0]:5.2f}  y {lo[1]:6.2f}..{hi[1]:5.2f}  z {lo[2]:6.2f}..{hi[2]:5.2f}", flush=True)
    out = {"rows": rn, "pieces": meta}
    if dev:
        os.makedirs(dev, exist_ok=True)
        part = os.environ.get("KIT_PART", "")
        size = M.export_glb(os.path.join(dev, name + part + ".glb"), obs, anims=False, pack=False)
        old = {}
        fj = os.path.join(dev, name + ".json")
        if only and os.path.exists(fj):                       # ลองบางชิ้น: เก็บ meta ชิ้นอื่นไว้
            with open(fj) as f:
                old = json.load(f).get("pieces", {})
        out["pieces"] = {**old, **meta}
        with open(fj, "w") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
    else:
        M.save_blend(name)
        M.write_meta(name, out)
        size = M.export_glb(name, obs, anims=False)
    print(f"{name}: {len(obs)} ชิ้น {tot} tris {size // 1024} KB{' (ดิบ)' if dev else ''} {time.time() - t0:.1f} วิ")
