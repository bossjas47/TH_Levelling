"""ป้ายนีออนยื่นจากผนัง 8 แบบ (สัญลักษณ์คิดเอง ไม่มีตัวอักษร)

แขวนที่ผนัง y = 0 ยื่นไป −Y ขอบล่างที่ z = 0  เห็นได้ทั้งสองหน้า (±X)
พิกัดวาดป้าย: x = ระยะห่างจากผนัง  z = สูง
"""
import math

from city_street_parts import *  # noqa: F401,F403
from city_street_parts import np, piece

NEON = dict(budget=500, amb=(0.52, 0.52, 0.64), aod=0.5, ground=None)


def arcpts(cx, cz, r, a0, a1, n, rz=None):
    """จุดบนเส้นโค้ง องศา a0 -> a1"""
    rz = r if rz is None else rz
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + rz * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def bez(a, b, c, n=4):
    """เส้นโค้งสามจุดคุม"""
    a, b, c = (np.asarray(q, float) for q in (a, b, c))
    return [tuple(a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t) for t in np.linspace(0, 1, n + 1)]


def chamfer(x0, x1, z0, z1, k):
    return [(x0 + k, z0), (x1 - k, z0), (x1, z0 + k), (x1, z1 - k), (x1 - k, z1), (x0 + k, z1), (x0, z1 - k), (x0, z0 + k)]


def board(p, outline, th=0.2, slot=PAINT, edge=IRON):
    """แผ่นหลังป้าย หนา th เห็นสองหน้า"""
    with p.at(rz=-90):
        p.prism(outline, -th / 2, th / 2, slot, edge=edge, back=True)


def sides2(p, th, fn):
    """วาดลายเดียวกันบนสองหน้าป้าย (ด้านนอกชี้ออกจากผนังเหมือนกัน)"""
    for sg in (1, -1):
        with p.at(sg * th / 2, 0, 0, rz=90 if sg > 0 else -90, mx=sg > 0):
            fn()


def tubeline(p, pts, w, slot, closed=False, c=1.0, y=-0.05, halo=0.0):
    """หลอดนีออน: เส้นสว่าง + รัศมีจาง"""
    if halo:
        stroke(p, pts, w * 2.8, slot, y + 0.025, closed, halo)
    stroke(p, pts, w, slot, y, closed, c)


def fill(p, pts, slot, c=1.0, y=-0.03):
    """พื้นเรืองจางในรูปปิด หมุนทิศให้หันออกเอง"""
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if a < 0:
        pts, c = pts[::-1], c[::-1] if isinstance(c, list) else c
    p.poly([(x, y, z) for x, z in pts], slot, c)


def arm(p, z, x1, drop=0.35, up=True):
    """ขายึดผนัง: แผ่นเหล็ก + คาน + ค้ำเฉียง"""
    p.box(-0.10, 0.10, -0.06, 0, z - 0.16, z + 0.16, IRON, skip="b")
    p.tube([(0, -0.04, z), (0, -x1, z)], 0.045, IRON, 4)
    if drop:
        s = drop if up else -drop
        p.tube([(0, -0.03, z + s), (0, -x1 * 0.8, z)], 0.025, IRON, 3)


@piece("neon_a", row="ochre", light={"color": "#ff7a4a", "z": 1.9, "y": -1.0, "range": 8}, **NEON)
def neon_a(p):
    """ชามก๋วยเตี๋ยว: ชามไอน้ำลอย ตะเกียบคีบ และไม้ลูกชิ้นด้านล่าง (1.6 × 3.5 ม.)"""
    board(p, chamfer(0.22, 1.62, 0, 3.5, 0.18), 0.22, PAINT, ACC)
    arm(p, 2.9, 0.3, 0.45)
    arm(p, 0.6, 0.3, 0)
    cx = 0.92

    def face():
        tubeline(p, chamfer(0.30, 1.54, 0.08, 3.42, 0.16), 0.055, NEONA, True, 0.9)
        bowl = [(0.42, 2.02)] + arcpts(cx, 2.02, 0.5, 200, 340, 5, 0.62) + [(1.42, 2.02)]
        p.poly([(x, -0.03, z) for x, z in bowl], NEONA, 0.20)
        tubeline(p, bowl, 0.075, NEONA, True)
        tubeline(p, [(0.72, 1.36), (0.78, 1.26), (1.06, 1.26), (1.12, 1.36)], 0.06, NEONA)
        tubeline(p, [(0.62, 1.74), (0.77, 1.62), (0.92, 1.74), (1.07, 1.62), (1.22, 1.74)], 0.05, NEONC)
        n = [(0.47, 2.10)] + [(0.47 + 0.9 * i / 7, 2.13 + (0.11 if i % 2 else 0.02)) for i in range(1, 7)] + [(1.37, 2.10)]
        tubeline(p, n, 0.06, NEONC)
        for a, b in (((0.86, 2.2), (1.42, 3.05)), ((1.00, 2.18), (1.50, 2.88))):
            tubeline(p, [a, b], 0.055, BULB, c=0.85, y=-0.062)
        for x in (0.52, 0.76):
            tubeline(p, [(x, 2.36), (x + 0.09, 2.52), (x - 0.03, 2.70), (x + 0.07, 2.92)], 0.05, COOL, c=0.8)
        tubeline(p, [(0.40, 1.08), (1.44, 1.08)], 0.04, NEONC, c=0.7)
        tubeline(p, [(0.36, 0.52), (1.48, 0.72)], 0.05, BULB, c=0.8, y=-0.04)
        for i in range(3):
            q = circle(0.62 + i * 0.31, 0.568 + i * 0.055, 0.135, 7)
            p.poly([(x, -0.055, z) for x, z in q], NEONC if i % 2 else NEONA, 0.85)
    sides2(p, 0.22, face)
    for sg in (-1, 1):
        p.glow(sg * 1.1, -0.9, 1.9, L_RED, 3.0, 0.9)
        p.glow(sg * 0.9, -0.9, 0.6, L_WARM, 2.0, 0.7)


@piece("neon_b", row="teal", light={"color": "#45e6d4", "z": 1.8, "y": -1.0, "range": 8}, **NEON)
def neon_b(p):
    """กาน้ำชา: จานกลมรูปกาพ่นไอ แขวนป้ายถ้วยชาเล็กด้วยโซ่ (1.9 × 2.9 ม.)"""
    cx, cz, R = 1.0, 1.98, 0.88
    board(p, circle(cx, cz, R, 14, math.pi / 14), 0.2, PAINT, TRIM)
    board(p, chamfer(0.48, 1.52, 0.0, 0.62, 0.12), 0.16, PAINT, TRIM)
    for x in (0.62, 1.38):
        p.tube([(0, -x, 0.60), (0, -x, 1.32)], 0.018, IRON, 3)
    arm(p, 2.0, 0.2, 0.0)
    arm(p, 2.55, 0.42, 0.0)

    def face():
        tubeline(p, circle(cx, cz, R - 0.08, 14, math.pi / 14), 0.055, NEONB, True, 0.95)
        body = arcpts(cx, 1.78, 0.44, 25, -205, 9, 0.34)
        fill(p, body, NEONA, 0.22)
        tubeline(p, body, 0.07, NEONA, True)
        tubeline(p, arcpts(cx, 1.94, 0.27, 12, 168, 5, 0.17), 0.06, NEONA)
        p.poly([(x, -0.05, z) for x, z in circle(cx, 2.19, 0.065, 6)], NEONC)
        tubeline(p, [(1.40, 1.70), (1.56, 1.80), (1.60, 1.98), (1.72, 2.02)], 0.075, NEONA)
        tubeline(p, arcpts(0.55, 1.82, 0.20, 60, 300, 5, 0.20), 0.065, NEONA)
        tubeline(p, [(0.74, 1.72), (0.87, 1.62), (1.0, 1.72), (1.13, 1.62), (1.26, 1.72)], 0.05, NEONC)
        for x, z in ((0.86, 2.34), (1.12, 2.36)):
            tubeline(p, [(x, z), (x + 0.07, z + 0.10), (x - 0.02, z + 0.21), (x + 0.05, z + 0.34)], 0.045, COOL, c=0.85)
        cup = [(0.72, 0.42), (0.80, 0.18), (1.08, 0.18), (1.16, 0.42)]
        tubeline(p, cup, 0.055, NEONB, True)
        tubeline(p, [(1.15, 0.38), (1.27, 0.34), (1.24, 0.24), (1.11, 0.24)], 0.045, NEONB)
        tubeline(p, [(0.62, 0.10), (1.30, 0.10)], 0.04, NEONC)
    sides2(p, 0.2, face)
    for sg in (-1, 1):
        p.glow(sg * 1.0, -1.0, 1.9, L_TEAL, 2.8, 0.9)


@piece("neon_c", row="plum", light={"color": "#6ab8ff", "z": 1.4, "y": -1.1, "range": 8}, **NEON)
def neon_c(p):
    """ปลากระโดด: ตัวแผ่นเป็นรูปปลาโค้ง เกล็ดไล่ดวง คลื่นสองชั้นด้านล่าง (2.1 × 2.6 ม.)"""
    body = bez((0.62, 2.42), (1.55, 2.62), (1.98, 1.72), 5) + bez((1.98, 1.72), (1.92, 1.30), (1.55, 1.36), 3)[1:] + bez((1.55, 1.36), (1.10, 1.52), (0.80, 2.02), 4)[1:]
    tail = [(0.80, 2.02), (0.36, 1.78), (0.40, 2.20), (0.20, 2.60), (0.62, 2.42)]
    out = body + tail[1:-1]
    grow = [(x, z) for x, z in out]
    board(p, grow, 0.22, PAINT, ACC)
    wv = [(0.25, 0.0), (1.95, 0.0), (1.95, 0.55), (1.62, 0.80), (1.30, 0.55), (0.98, 0.82), (0.66, 0.55), (0.42, 0.74), (0.25, 0.55)]
    board(p, wv, 0.18, PAINT, TRIM)
    p.tube([(0, -0.45, 0.60), (0, -0.45, 1.95)], 0.035, IRON, 4)
    p.tube([(0, -1.62, 0.70), (0, -1.62, 1.45)], 0.035, IRON, 4)
    arm(p, 0.3, 0.3, 0)
    arm(p, 2.05, 0.5, 0.3)

    def face():
        tubeline(p, body, 0.075, NEONB)
        tubeline(p, tail, 0.07, NEONA)
        tubeline(p, [(0.80, 2.02), (0.92, 2.22), (0.62, 2.42)], 0.05, NEONB, c=0.8)
        tubeline(p, bez((1.62, 2.24), (1.42, 1.95), (1.58, 1.42), 3), 0.05, NEONB, c=0.9)
        p.poly([(x, -0.055, z) for x, z in circle(1.74, 1.92, 0.07, 7)], BULB)
        for x, z, r in ((1.36, 2.18, 0.13), (1.32, 1.86, 0.13), (1.10, 2.28, 0.11), (1.08, 1.98, 0.12), (1.34, 1.58, 0.09)):
            tubeline(p, arcpts(x, z, r, 100, 260, 2), 0.045, NEONC, c=0.9, y=-0.036)
        tubeline(p, [(1.36, 2.44), (1.12, 2.62), (0.98, 2.44)], 0.055, NEONA, y=-0.04)
        tubeline(p, [(1.30, 1.44), (1.16, 1.22), (1.44, 1.34)], 0.055, NEONA, y=-0.04)
        for z, s, k in ((0.42, NEONB, 1.0), (0.18, COOL, 0.6)):
            tubeline(p, [(0.33 + 0.77 * i / 5 * 2, z + (0.13 if i % 2 else 0)) for i in range(6)], 0.06, s, c=k)
    sides2(p, 0.22, face)
    for sg in (-1, 1):
        p.glow(sg * 1.0, -1.1, 1.8, (0.45, 0.72, 1.0), 2.6, 0.9)


@piece("neon_d", row="slate", light={"color": "#ffd36a", "z": 1.7, "y": -1.0, "range": 8}, **NEON)
def neon_d(p):
    """จันทร์เสี้ยว: แมวนั่งบนโค้งจันทร์ ดาวห้อยสายสามดวง (2.0 × 2.9 ม.)"""
    cx, cz, R = 1.02, 1.90, 0.92
    outer = arcpts(cx, cz, R, 70, 335, 11)
    inner = arcpts(cx + 0.30, cz + 0.17, 0.70, 318, 87, 9)
    board(p, outer + inner, 0.24, PAINT, BRASS)
    arm(p, 1.9, 0.16, 0)
    arm(p, 2.45, 0.35, 0)
    stars = [(1.52, 0.72, 0.17), (1.12, 0.28, 0.22), (0.72, 0.60, 0.15)]
    for x, z, r in stars:
        p.tube([(0, -x, z + r), (0, -x, 1.12 + (0.10 if x < 1 or x > 1.4 else 0))], 0.014, IRON, 3)

    def face():
        tubeline(p, arcpts(cx, cz, R - 0.07, 74, 331, 11), 0.075, NEONC)
        tubeline(p, arcpts(cx + 0.30, cz + 0.17, 0.77, 316, 91, 8), 0.055, NEONC, c=0.75)
        for a in (150, 185, 220, 255):
            x, z = arcpts(cx - 0.02, cz - 0.02, R - 0.24, a, a, 1)[0]
            p.poly([(q[0], -0.04, q[1]) for q in circle(x, z, 0.05, 5)], NEONC, 0.6)
    sides2(p, 0.24, face)

    def star():
        for x, z, r in stars:
            k = r * 0.30
            p.poly([(x, 0, z - r), (x + k, 0, z - k), (x + r, 0, z), (x + k, 0, z + k), (x, 0, z + r), (x - k, 0, z + k), (x - r, 0, z), (x - k, 0, z - k)], BULB, 0.95)
    sides2(p, 0.02, star)
    # แมวนั่งบนโค้งใน
    cat = [(1.02, 1.42), (1.40, 1.32), (1.46, 1.58), (1.36, 1.80), (1.38, 1.98), (1.41, 2.14), (1.31, 2.06), (1.20, 2.07), (1.11, 2.16), (1.11, 1.98), (1.14, 1.82), (1.02, 1.64)]
    board(p, cat, 0.16, PAINT, IRON)

    def meow():
        tubeline(p, cat, 0.05, NEONB, True)
        tubeline(p, [(1.44, 1.42), (1.62, 1.46), (1.66, 1.62), (1.58, 1.72)], 0.05, NEONB)
        for x in (1.19, 1.31):
            p.poly([(x - 0.03, -0.05, 1.95), (x, -0.05, 1.925), (x + 0.03, -0.05, 1.95), (x, -0.05, 1.975)], NEONC)
    sides2(p, 0.16, meow)
    for sg in (-1, 1):
        p.glow(sg * 1.0, -0.8, 1.7, L_BULB, 2.6, 0.9)


@piece("neon_e", row="rose", light={"color": "#ff6ab0", "z": 2.4, "y": -1.0, "range": 9}, **NEON)
def neon_e(p):
    """ดอกบัว: ดอกบัวบานเหนือก้านและใบ ระลอกน้ำด้านล่าง กรอบทรงกลีบสูง (1.8 × 4.0 ม.)"""
    cx = 1.0
    o = [(0.55, 0.0), (1.45, 0.0), (1.78, 0.5)] + bez((1.85, 1.9), (1.92, 3.1), (cx, 4.0), 5) + bez((cx, 4.0), (0.08, 3.1), (0.15, 1.9), 5)[1:] + [(0.22, 0.5)]
    board(p, o, 0.22, PAINT, TRIM)
    arm(p, 2.4, 0.25, 0.4)
    arm(p, 0.7, 0.3, 0)

    def petal(ax, az, w, h, tilt, slot, c, fill):
        t = math.radians(tilt)
        R = lambda u, v: (ax + u * math.cos(t) + v * math.sin(t), az - u * math.sin(t) + v * math.cos(t))
        q = [R(0, 0), R(w, h * 0.42), R(w * 0.62, h * 0.76), R(0, h), R(-w * 0.62, h * 0.76), R(-w, h * 0.42)]
        p.poly([(x, -0.03 - 0.004 * (30 - abs(tilt)) / 10, z) for x, z in q], slot, fill)
        tubeline(p, q, 0.05, slot, True, c, y=-0.055)

    def face():
        s = 0.075
        tubeline(p, [(cx + (x - cx) * 0.90, 2.0 + (z - 2.0) * 0.945) for x, z in o], 0.05, NEONB, True, 0.8)
        for tilt, w, h, c, f in ((78, 0.13, 0.62, 0.8, 0.10), (-78, 0.13, 0.62, 0.8, 0.10), (42, 0.17, 0.78, 0.9, 0.14), (-42, 0.17, 0.78, 0.9, 0.14), (0, 0.21, 0.92, 1.0, 0.24)):
            petal(cx + math.sin(math.radians(tilt)) * 0.06, 2.16, w, h, tilt, NEONA, c, f)
        tubeline(p, [(cx - 0.26, 2.14), (cx, 2.05), (cx + 0.26, 2.14)], 0.06, NEONC)
        tubeline(p, bez((cx, 2.02), (cx + 0.14, 1.5), (cx - 0.02, 0.92), 3), 0.055, NEONB)
        leaf = arcpts(cx - 0.30, 1.38, 0.24, 20, 320, 6, 0.13)
        tubeline(p, leaf, 0.045, NEONB, True, 0.9)
        leaf = arcpts(cx + 0.38, 1.62, 0.20, 200, 500, 6, 0.11)
        tubeline(p, leaf, 0.045, NEONB, True, 0.9)
        for z, w, k in ((0.86, 0.5, 1.0), (0.64, 0.38, 0.75), (0.42, 0.22, 0.5)):
            tubeline(p, [(cx - w, z), (cx - w * 0.5, z - 0.06), (cx, z), (cx + w * 0.5, z - 0.06), (cx + w, z)], 0.05, COOL, c=k)
        for x, z in ((0.62, 3.2), (1.38, 3.2), (cx, 3.48)):
            p.poly([(x - 0.04, -0.05, z), (x, -0.05, z - 0.09), (x + 0.04, -0.05, z), (x, -0.05, z + 0.09)], NEONC, 0.8)
    sides2(p, 0.22, face)
    for sg in (-1, 1):
        p.glow(sg * 1.1, -1.0, 2.6, L_PINK, 3.2, 1.0)
        p.glow(sg * 0.9, -1.0, 0.8, L_TEAL, 2.0, 0.5)


@piece("neon_f", row="lacquer", light={"color": "#ff6a3a", "z": 3.2, "y": -1.0, "range": 10}, **NEON)
def neon_f(p):
    """หม้อไฟ: ป้ายลูกศรสูงชี้ลงหาร้าน หม้อปล่องกลางเปลวไฟ ฟองเดือด หัวลูกศรไล่ลง (1.7 × 4.8 ม.)"""
    cx = 0.98
    o = [(cx, 0.0), (1.74, 0.85), (1.42, 0.85), (1.42, 2.35), (1.74, 2.55), (1.74, 4.55), (1.50, 4.8), (0.46, 4.8), (0.22, 4.55), (0.22, 2.55), (0.54, 2.35), (0.54, 0.85), (0.22, 0.85)]
    board(p, o, 0.24, PAINT, ACC)
    arm(p, 4.2, 0.28, 0.45)
    arm(p, 1.6, 0.6, 0)

    def face():
        q = [(cx, 0.13), (1.55, 0.77), (1.34, 0.77), (1.34, 2.40), (1.66, 2.60), (1.66, 4.51), (1.46, 4.71), (0.50, 4.71), (0.30, 4.51), (0.30, 2.60), (0.62, 2.40), (0.62, 0.77), (0.41, 0.77)]
        tubeline(p, q, 0.055, NEONC, True, 0.9)
        pot_ = [(0.44, 3.62), (0.50, 3.30), (0.68, 3.08), (1.28, 3.08), (1.46, 3.30), (1.52, 3.62)]
        p.poly([(x, -0.03, z) for x, z in pot_], NEONA, 0.22)
        tubeline(p, pot_, 0.075, NEONA, True)
        tubeline(p, [(0.74, 3.06), (0.66, 2.80), (1.30, 2.80), (1.22, 3.06)], 0.06, NEONA)
        for sx in (-1, 1):
            tubeline(p, [(cx + sx * 0.50, 3.46), (cx + sx * 0.62, 3.50), (cx + sx * 0.60, 3.32), (cx + sx * 0.47, 3.30)], 0.045, NEONC, y=-0.04)
        tubeline(p, [(0.82, 3.66), (0.86, 4.0), (1.10, 4.0), (1.14, 3.66)], 0.06, NEONB)
        fl = [(cx, 4.02), (cx + 0.16, 4.14), (cx + 0.12, 4.30), (cx + 0.02, 4.56), (cx - 0.06, 4.36), (cx - 0.15, 4.28), (cx - 0.15, 4.12)]
        p.poly([(x, -0.045, z) for x, z in fl], LANT, [0.5, 0.7, 0.9, 1.0, 0.9, 0.8, 0.7])
        for x, z, r in ((0.60, 3.80, 0.06), (0.70, 4.02, 0.045), (1.36, 3.82, 0.055), (1.28, 4.06, 0.045)):
            tubeline(p, circle(x, z, r, 5), 0.03, COOL, True, 0.9)
        p.poly([(x, -0.045, z) for x, z in [(0.80, 2.86), (0.88, 2.86), (0.84, 3.0)]], LANT, 0.9)
        p.poly([(x, -0.045, z) for x, z in [(0.94, 2.86), (1.02, 2.86), (0.98, 3.02)]], NEONC, 0.9)
        p.poly([(x, -0.045, z) for x, z in [(1.08, 2.86), (1.16, 2.86), (1.12, 3.0)]], LANT, 0.9)
        for i in range(4):
            z = 2.02 - i * 0.38
            tubeline(p, [(cx - 0.24, z + 0.12), (cx, z - 0.10), (cx + 0.24, z + 0.12)], 0.075, (NEONC, NEONA)[i % 2], c=1.0 - 0.12 * i)
    sides2(p, 0.24, face)
    for sg in (-1, 1):
        p.glow(sg * 1.1, -1.0, 3.6, L_RED, 3.0, 1.0)
        p.glow(sg * 0.9, -1.0, 1.4, L_WARM, 2.4, 0.7)


@piece("neon_g", row="sage", light={"color": "#a8e4ff", "z": 1.3, "y": -0.8, "range": 7}, **NEON)
def neon_g(p):
    """ฟัน: กล่องไฟขาวเย็นรูปฟันกรามยิ้ม มีประกายสะอาด (1.3 × 2.5 ม.)"""
    cx = 0.78
    o = bez((0.30, 2.02), (0.32, 2.50), (0.66, 2.42), 3) + bez((0.90, 2.42), (1.24, 2.50), (1.26, 2.02), 3) + [(1.24, 1.55), (1.13, 1.05), (1.06, 0.62), (0.96, 0.60), (0.90, 1.02), (0.78, 1.18), (0.66, 1.02), (0.60, 0.60), (0.50, 0.62), (0.43, 1.05), (0.32, 1.55)]
    board(p, o, 0.30, CREAM, STEEL)
    board(p, chamfer(0.34, 1.22, 0.0, 0.42, 0.10), 0.16, PAINT, STEEL)
    for x in (0.55, 1.01):
        p.tube([(0, -x, 0.40), (0, -x, 0.66)], 0.03, IRON, 4)
    arm(p, 1.75, 0.34, 0.35)
    arm(p, 0.22, 0.36, 0)

    def face():
        n = [(cx + (x - cx) * 0.86, 1.56 + (z - 1.56) * 0.90) for x, z in o]
        fill(p, n, COOL, [0.30 + 0.42 * min(max((z - 0.6) / 1.5, 0), 1) for _, z in n], y=-0.012)
        tubeline(p, n, 0.05, NEONB, True, y=-0.03)
        tubeline(p, [(0.60, 1.62), (0.70, 1.52), (0.86, 1.52), (0.96, 1.62)], 0.05, RUBBER, y=-0.035)
        for x in (0.62, 0.94):
            p.poly([(q[0], -0.035, q[1]) for q in circle(x, 1.84, 0.055, 6)], RUBBER)
    sides2(p, 0.30, face)

    def low():
        x0, z0 = 0.52, 0.21
        for x, r in ((0.52, 0.13), (0.78, 0.09), (1.03, 0.13)):
            k = r * 0.26
            p.poly([(x, -0.03, z0 - r), (x + k, -0.03, z0 - k), (x + r, -0.03, z0), (x + k, -0.03, z0 + k), (x, -0.03, z0 + r), (x - k, -0.03, z0 + k), (x - r, -0.03, z0), (x - k, -0.03, z0 - k)], NEONC if r > 0.1 else BULB)
    sides2(p, 0.16, low)
    for sg in (-1, 1):
        p.glow(sg * 1.0, -0.8, 1.6, L_COOL, 2.4, 0.9)


@piece("neon_h", row="plum", light={"color": "#ff5fd0", "z": 1.5, "y": -1.1, "range": 8}, **NEON)
def neon_h(p):
    """พัดคลี่: ซี่ทองรัศมี ใบพัดลายคลื่นสองชั้น พู่ห้อย (2.1 × 2.7 ม.)"""
    cx, cz, R = 1.14, 1.16, 1.06
    A0, A1 = 168, 12
    n = 9
    rim = arcpts(cx, cz, R, A1, A0, n)
    o = [(cx + 0.10, cz - 0.20)] + rim + [(cx - 0.10, cz - 0.20)]
    board(p, o, 0.20, PAINT, BRASS)
    arm(p, 1.98, 0.56, 0.30)
    arm(p, 1.52, 0.22, 0)
    p.tube([(0, -cx, 0.98), (0, -cx - 0.02, 0.62)], 0.022, BRASS, 3)
    p.lathe([(0.05, 0.62), (0.10, 0.52), (0.055, 0.44)], ACC, 6, (0, -cx - 0.02, 0), angle=20)
    p.lathe([(0.12, 0.0), (0.05, 0.44)], NEONA, 6, (0, -cx - 0.02, 0), caps=(True, False), c=[0.35, 0.9])

    def face():
        tubeline(p, arcpts(cx, cz, R - 0.08, A1 + 4, A0 - 4, n), 0.07, NEONA)
        tubeline(p, arcpts(cx, cz, 0.52, A1 + 8, A0 - 8, 7), 0.05, NEONA, c=0.85)
        for i in range(8):
            a = A1 + 6 + (A0 - A1 - 12) * i / 7
            q0, q1 = arcpts(cx, cz, 0.12, a, a, 1)[0], arcpts(cx, cz, R - 0.10, a, a, 1)[0]
            tubeline(p, [q0, q1], 0.032, NEONC, c=0.8, y=-0.04)
        w = []
        for i in range(15):
            a = A1 + 8 + (A0 - A1 - 16) * i / 14
            w.append(arcpts(cx, cz, 0.80 + (0.09 if i % 2 else -0.05), a, a, 1)[0])
        tubeline(p, w, 0.055, NEONB, y=-0.06)
        p.poly([(q[0], -0.055, q[1]) for q in circle(cx, cz - 0.02, 0.09, 8)], NEONC)
        for a in (55, 90, 125):
            x, z = arcpts(cx, cz, 0.66, a, a, 1)[0]
            p.poly([(q[0], -0.05, q[1]) for q in circle(x, z, 0.055, 5)], NEONB, 0.9)
    sides2(p, 0.20, face)
    for sg in (-1, 1):
        p.glow(sg * 1.0, -1.1, 1.8, L_PINK, 2.8, 0.95)
