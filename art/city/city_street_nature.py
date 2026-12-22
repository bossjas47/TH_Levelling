"""ต้นไม้ของเมือง: ปาล์ม จามจุรี ไทร กล้วย พุ่มไม้ เฟื่องฟ้า (ทรงใบว่าวซ้อนเกล็ด อ่านทรงได้จากไกล)"""
import math

from city_street_parts import *  # noqa: F401,F403
from city_street_parts import np, piece, unit

TREE = dict(budget=700, amb=(0.66, 0.70, 0.78), aod=1.6, aok=0.9)


def frond(p, base, d, L, w, bend, n=7, slots=(LEAFL, LEAF), k=1.0, sag=0.35):
    """ทางปาล์ม: ก้านโค้งตก + ใบย่อยสามเหลี่ยมสองข้าง (4 tris ต่อคู่ เห็นสองด้าน)"""
    base, d = np.asarray(base, float), unit(d)
    side = unit(np.cross(d, (0, 0, 1)))
    at = lambda t: base + d * L * t + np.array([0, 0, -bend * t * t])
    for i in range(n):
        t0, t1 = 0.10 + 0.86 * i / n, 0.10 + 0.86 * (i + 1.02) / n
        a, b = at(t0), at(t1)
        m = (t0 + t1) / 2
        ww = w * math.sin(math.pi * min(0.16 + 0.80 * m, 1.0)) ** 0.8
        fw = unit(b - a)
        for sg in (-1, 1):
            tip = (a + b) / 2 + side * sg * ww + fw * ww * 0.55 + np.array([0, 0, -ww * sag])
            q = [a, tip, b] if sg > 0 else [b, tip, a]
            q = [np.asarray(x) for x in q]
            if np.cross(q[1] - q[0], q[2] - q[0])[2] < 0:
                q = q[::-1]
            c = [k * (0.62 if np.allclose(v, a) or np.allclose(v, b) else 1.0) for v in q]
            p.poly(q, slots[0] if sg > 0 else slots[1], c)
            p.poly(q[::-1], LEAFD, [x * 1.1 for x in c[::-1]])


def bleaf(p, base, d, L, w, bend, slots=(LEAFL, LEAF), tear=(1,), n=4, k=1.0):
    """ใบกล้วย: แผ่นกว้างพับกลาง มีรอยฉีก tear = แถบที่ฉีกแยก"""
    base, d = np.asarray(base, float), unit(d)
    side = unit(np.cross(d, (0, 0, 1)))
    T = np.linspace(0, 1, n + 1)
    at = lambda t: base + d * L * t + np.array([0, 0, -bend * t * t])
    prof = lambda t: w / 2 * (0.10 + 0.90 * math.sin(math.pi * min(0.10 + 0.88 * t, 1.0)) ** 0.55) if t < 0.999 else 0.0
    for i in range(n):
        g = 0.035 if i in tear else 0.0
        t0, t1 = T[i] + g, T[i + 1]
        a, b = at(T[i]), at(T[i + 1])
        for sg in (-1, 1):
            up = np.array([0, 0, 1.0])
            ea = at(t0) + side * sg * prof(t0) + up * prof(t0) * 0.30
            eb = at(t1) + side * sg * prof(t1) + up * prof(t1) * (0.30 - (0.45 if (i + 1) in tear else 0.0))
            q = [a, ea, eb, b] if prof(t1) > 1e-3 else [a, ea, b]
            v = [np.asarray(x) for x in q]
            c = [k * 0.72, k, k, k * 0.72] if len(q) == 4 else [k * 0.72, k, k]
            if np.cross(v[1] - v[0], v[2] - v[0])[2] < 0:
                q, c = q[::-1], c[::-1]
            s = slots[0] if sg > 0 else slots[1]
            if len(q) == 4:                                          # สองสามเหลี่ยม กันแผ่นบิดพับผิดทาง
                for t in ((0, 1, 2), (0, 2, 3)):
                    f = [q[j] for j in t]
                    p.poly(f, s, [c[j] for j in t])
                    p.poly(f[::-1], LEAFD, [c[j] * 1.15 for j in reversed(t)])
            else:
                p.poly(q, s, c)
                p.poly(q[::-1], LEAFD, [x * 1.15 for x in c[::-1]])


@piece("palm", row="timber", r=0.3, **TREE)
def palm(p):
    """ปาล์มข้างถนน 8 ม.: ลำต้นโค้งมีข้อ ทางใบแผ่สองชั้น ทะลายมะพร้าว"""
    r = p.rng
    pts = [(0, 0, 0), (0.03, 0, 0.35), (0.10, 0.02, 1.3), (0.22, 0.03, 2.5), (0.30, 0.0, 3.8), (0.30, -0.04, 5.1), (0.22, -0.06, 6.2), (0.16, -0.06, 6.75)]
    p.tube(pts, [0.36, 0.25, 0.20, 0.185, 0.17, 0.16, 0.15, 0.17], WALL, 7, c=[0.55, 0.95, 0.75, 1.0, 0.75, 1.0, 0.8, 0.9])
    for z in (1.3, 2.5, 3.8, 5.1):
        x = float(np.interp(z, [q[2] for q in pts], [q[0] for q in pts]))
        p.lathe([(0.235 - z * 0.012, 0), (0.245 - z * 0.012, 0.07)], WOODL, 7, (x, 0, z), caps=(False, False), angle=20)
    o = np.array([0.15, -0.06, 6.72])
    for i in range(9):
        a = 2 * math.pi * i / 9 + r.uniform(-0.15, 0.15)
        frond(p, o, (math.cos(a), math.sin(a), 0.62 + 0.18 * (i % 2)), 2.85 * r.uniform(0.92, 1.08), 0.74, 2.35, 7)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.4
        frond(p, o + (0, 0, 0.1), (math.cos(a), math.sin(a), 0.95), 2.35, 0.62, 1.55, 5, (LEAFL, LEAFL))
    for i in range(4):
        a = i * 1.57 + 0.5
        p.lathe([(0, -0.15), (0.13, 0.0), (0, 0.13)], ACC2 if i % 2 else LEAF, 5, tuple(o + (0.24 * math.cos(a), 0.24 * math.sin(a), -0.20)), caps=(False, False), angle=80, c=[0.5, 0.9, 1.0])


def limbs(p, items, slot=WOODD, seg=5, c=(0.8, 1.2)):
    for pts, r in items:
        p.tube(pts, r, slot, seg, c=list(c))


@piece("raintree", row="timber", r=0.6, **TREE)
def raintree(p):
    """จามจุรีใหญ่ 9.5 ม.: โคนแผ่ กิ่งแตกเป็นร่ม พุ่มแบนกว้างซ้อนชั้น"""
    p.tube([(0, 0, 0), (0.03, 0, 0.5), (0.10, 0.02, 1.9), (0.05, 0.05, 3.2)], [0.75, 0.46, 0.38, 0.42], WOOD, 7, c=[0.5, 0.9, 1.0, 0.9])
    limbs(p, [([(0.0, 0, 2.7), (-1.1, -0.3, 4.4), (-2.6, -0.7, 5.9)], [0.27, 0.10]), ([(0.05, 0, 2.9), (1.2, -0.6, 4.6), (2.7, -1.0, 6.0)], [0.27, 0.10]),
              ([(0.05, 0.05, 2.9), (0.4, 1.4, 4.7), (0.8, 2.6, 6.1)], [0.25, 0.10]), ([(0.05, 0, 3.0), (-0.3, 0.6, 5.0), (-1.0, 1.8, 6.6)], [0.22, 0.08]), ([(0.05, 0, 3.0), (0.2, -0.6, 5.2), (0.2, -1.6, 6.9)], [0.22, 0.08])], WOOD)
    for x, y, z, rr, n in ((-2.9, -0.9, 6.5, 2.0, 24), (2.9, -1.2, 6.6, 2.0, 24), (0.9, 2.7, 6.7, 2.1, 22), (-1.6, 2.0, 7.3, 1.9, 20), (0.1, -2.0, 7.4, 2.1, 26), (0.4, 0.4, 8.2, 2.4, 28)):
        clump(p, x, y, z, rr, n, 0.60, (1.12, 1.12, 0.52), low=-0.55)


@piece("banyan", row="slate", r=0.95, **TREE)
def banyan(p):
    """ไทรยักษ์ 8.5 ม.: ลำต้นรวมจากหลายราก รากอากาศห้อยลงดิน พุ่มทึบต่ำ"""
    r = p.rng
    n = 9
    rad = [1.25, 0.72, 1.10, 0.66, 1.2, 0.75, 1.05, 0.68, 0.98]      # โคนแฉกราก
    V = []
    for z, k, m in ((0, 1.0, 1.0), (0.7, 0.62, 0.55), (2.1, 0.46, 0.32), (3.7, 0.60, 0.25)):
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n + z * 0.10
            q = k * ((rad[i] - 0.92) * m + 0.92)
            ring.append((q * math.cos(a), q * math.sin(a) * 0.9, z))
        V.append(ring)
    p.loft(V, WALL, angle=28, c=[0.45, 0.85, 1.0, 0.7])
    limbs(p, [([(-0.2, 0, 3.2), (-1.5, -0.4, 4.6), (-3.0, -0.8, 5.4)], [0.30, 0.12]), ([(0.2, 0, 3.2), (1.6, -0.5, 4.7), (3.0, -0.9, 5.5)], [0.30, 0.12]),
              ([(0, 0.2, 3.2), (0.5, 1.6, 4.8), (1.1, 2.7, 5.6)], [0.28, 0.12]), ([(0, 0.1, 3.3), (-0.8, 1.4, 5.0), (-1.6, 2.3, 5.8)], [0.24, 0.10])], WALL)
    for x, y, z0, x1, y1 in ((-1.9, -0.62, 4.7, -2.05, -0.70), (-2.5, -0.55, 5.0, -2.45, -0.5), (-1.35, -0.45, 4.4, -1.30, -0.62), (2.1, -0.62, 4.9, 2.2, -0.72), (1.5, -0.55, 4.6, 1.42, -0.60), (2.7, -0.75, 5.2, 2.66, -0.80),
                             (0.85, 2.05, 5.0, 0.95, 2.1), (-1.2, 1.8, 5.2, -1.3, 1.85)):   # รากอากาศลงดิน
        xm, ym = (x + x1) / 2 + r.uniform(-0.12, 0.12), (y + y1) / 2 + r.uniform(-0.12, 0.12)
        p.tube([(x, y, z0), (xm, ym, z0 * 0.5), (x1, y1, 0)], [0.05, 0.055, 0.11], WALL, 3, c=[0.7, 1.0, 0.6])
    for x, y, z0, z1 in ((-2.2, -1.5, 4.8, 2.6), (-0.8, -1.7, 4.9, 2.9), (0.7, -1.8, 5.0, 2.4), (2.4, -1.6, 4.9, 3.0), (1.9, 1.6, 5.0, 2.8)):   # รากฝอยห้อยลอย
        p.tube([(x, y, z0), (x + 0.05, y - 0.03, z1)], [0.04, 0.012], WALL, 3, c=[0.7, 1.1])
    for x, y, z, rr, m in ((-2.9, -0.9, 5.9, 1.75, 24), (2.9, -1.0, 6.0, 1.75, 24), (1.2, 2.5, 6.2, 1.8, 20), (-1.6, 2.1, 6.4, 1.7, 18), (0.0, -0.7, 7.0, 2.2, 30)):
        clump(p, x, y, z, rr, m, 0.62, (1.1, 1.1, 0.68), low=-0.6, slots=(LEAF, LEAF, LEAFD) if rr < 1.8 else (LEAFL, LEAF, LEAFD))


@piece("banana", row="timber", r=0.35, **TREE)
def banana(p):
    """กอกล้วย 3.8 ม.: สามต้น ใบใหญ่ฉีกโค้งตก เครือกล้วยกับหัวปลี"""
    r = p.rng
    for j, (x, y, h, k, n, L) in enumerate(((0.0, 0.05, 2.35, 0.17, 6, 1.95), (-0.55, -0.25, 1.65, 0.14, 5, 1.55), (0.50, -0.32, 1.15, 0.11, 4, 1.20))):
        lean = (x * 0.22, y * 0.3)
        top = np.array([x + lean[0], y + lean[1], h])
        p.tube([(x, y, 0), (x + lean[0] * 0.4, y + lean[1] * 0.4, h * 0.45), tuple(top)], [k * 1.25, k, k * 0.55], LEAFL, 6, c=[0.45, 0.85, 1.0])
        p.poly([(x + lean[0] * 0.3 - 0.07, y - k * 1.25, h * 0.12), (x + lean[0] * 0.3 + 0.05, y - k * 1.25, h * 0.12), (x + lean[0] * 0.5 + 0.02, y - k * 1.08, h * 0.62)], WOODL, 0.8)
        off = r.uniform(0, 6)
        for i in range(n):
            a = off + 2 * math.pi * i / n + r.uniform(-0.2, 0.2)
            up = 1.1 if i % 2 else 0.62
            bleaf(p, top + (0, 0, 0.022 * i), (math.cos(a), math.sin(a), up), L * r.uniform(0.88, 1.1), 0.58 if j < 2 else 0.44, L * (0.92 if i % 2 else 0.78), (LEAFL, LEAF), ((1, 3) if i % 2 else (2,)), 4)
        bleaf(p, top, (0.15, 0.1, 1.6), L * 0.75, 0.30, 0.2, (LEAFL, LEAFL), (), 2)
    # เครือ + หัวปลี
    t = np.array([0.0, 0.06, 2.35])
    p.tube([tuple(t), (0.10, -0.32, 2.50), (0.16, -0.52, 2.05), (0.17, -0.55, 1.45)], 0.035, LEAF, 4)
    for k in range(3):
        p.lathe([(0.10, 0), (0.17, 0.06), (0.13, 0.17)], LEAFL, 6, (0.165, -0.53, 1.98 - k * 0.19), caps=(True, False), angle=20, ph=30 * k, c=[0.8, 1.45, 1.2])
    p.lathe([(0, 0), (0.10, 0.14), (0.05, 0.30)], RED, 6, (0.17, -0.55, 1.17), caps=(False, False), angle=30, c=[0.8, 1.0, 0.7])


@piece("bush", row="sage", **{**TREE, "budget": 500, "aod": 0.7})
def bush(p):
    """พุ่มไม้ริมทาง 1.1 ม."""
    clump(p, 0.0, 0.05, 0.52, 0.66, 38, 0.62, (1, 1, 0.88), low=-0.6)
    clump(p, -0.58, -0.10, 0.34, 0.44, 24, 0.62, (1, 1, 0.85), low=-0.6)
    clump(p, 0.56, -0.16, 0.30, 0.40, 22, 0.62, (1, 1, 0.85), low=-0.6, slots=(LEAF, LEAF, LEAFD))


@piece("bougainvillea", row="rose", r=0.3, **TREE)
def bougainvillea(p):
    """เฟื่องฟ้า 2.7 ม.: ลำต้นบิด กิ่งโค้งทิ้งช่อสีชมพูม่วง ดอกร่วงบนพื้น"""
    r = p.rng
    p.tube([(0.05, 0.05, 0), (-0.10, 0.02, 0.5), (0.08, 0.0, 1.0), (0.0, 0.05, 1.5)], [0.16, 0.11, 0.09, 0.08], WOODL, 6, c=[0.5, 0.9, 1, 1])
    p.tube([(-0.05, 0.02, 0.6), (-0.42, -0.1, 1.1), (-0.72, -0.15, 1.6)], [0.07, 0.04], WOODL, 4)
    p.tube([(0.05, 0.0, 0.9), (0.45, -0.1, 1.35), (0.78, -0.1, 1.7)], [0.07, 0.04], WOODL, 4)
    pk = (RED, RED, LEAF)
    clump(p, 0.0, 0.05, 1.98, 0.72, 44, 0.50, (1.05, 1, 0.85), low=-0.5, slots=pk, flare=0.15)
    clump(p, -0.78, -0.15, 1.62, 0.52, 32, 0.54, (1.05, 1, 0.82), low=-0.6, slots=pk, flare=0.15)
    clump(p, 0.80, -0.12, 1.66, 0.54, 32, 0.54, (1.05, 1, 0.82), low=-0.6, slots=(RED, LEAF, LEAFD), flare=0.15)
    # กิ่งทิ้งตัว
    for x, y, z, L, a in ((-1.12, -0.25, 1.50, 0.95, -1), (1.16, -0.22, 1.52, 1.05, 1), (-0.45, -0.60, 1.55, 0.85, -0.4), (0.42, -0.62, 1.62, 0.95, 0.4), (0.1, 0.62, 1.7, 0.9, 0.1)):
        q = [(x, y, z), (x + 0.16 * a, y - 0.08 * (1 if y < 0 else -1), z - L * 0.45), (x + 0.20 * a, y - 0.10 * (1 if y < 0 else -1), z - L)]
        p.tube(q, 0.012, WOODL, 3)
        for i in range(7):
            t = (i + 0.4) / 7
            c = np.array(q[0]) * (1 - t) ** 2 + 2 * t * (1 - t) * np.array(q[1]) + t * t * np.array(q[2])
            an = i * 2.4
            f = 1 if y < 0 else -1
            kite(p, tuple(c), (math.cos(an), -0.4 * f, -0.7), (math.cos(an) * 0.3, -f, 0.35), 0.26, 0.20, RED if i % 4 else LEAF, r.uniform(0.85, 1.15))
    for i in range(7):                                               # กลีบร่วง
        a, R = r.uniform(0, 6.28), r.uniform(0.3, 1.2)
        x, y, t = R * math.cos(a), R * math.sin(a), r.uniform(0, 6.28)
        p.poly([(x + 0.06 * math.cos(t + k * 1.57) * (1 if k % 2 else 0.6), y + 0.06 * math.sin(t + k * 1.57) * (1 if k % 2 else 0.6), 0.012) for k in range(4)], RED)
