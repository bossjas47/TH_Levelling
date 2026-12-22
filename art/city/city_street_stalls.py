"""แผงลอย รถเข็น และโต๊ะริมถนน (หันหน้าร้าน −Y คนขายยืนฝั่ง +Y)"""
import math

from city_street_parts import *  # noqa: F401,F403
from city_street_parts import np, piece
from city_street_signs import arcpts, bez  # noqa: F401

STALL = dict(budget=500, amb=(0.66, 0.65, 0.76), aod=0.7)


def leg4(p, x, y, z0, z1, r=0.035, slot=IRON, seg=4):
    for sx in (-1, 1):
        for sy in (-1, 1):
            p.tube([(sx * x, sy * y, z0), (sx * x, sy * y, z1)], r, slot, seg)


def crate_open(p, x, y, z, w, d, h, slot, fill_, n=5, r=0.09, tilt=0.0, seg=4, hgt=1.0, rows=2):
    """ลังผลไม้เปิดฝา: ผนังลัง + ผลไม้เรียงพูน"""
    with p.at(x, y, z, rx=tilt):
        p.box(-w / 2, w / 2, -d / 2, d / 2, 0, h, slot, skip="bdt")
        p.poly([(-w / 2, -d / 2, h * 0.86), (w / 2, -d / 2, h * 0.86), (w / 2, d / 2, h * 0.86), (-w / 2, d / 2, h * 0.86)], WOODD, 0.6)
        fr = p.rng
        cols = fill_ if hasattr(fill_, "__len__") else [fill_]
        nx = n
        for j in range(rows):
            for i in range(nx - j):
                fx = -w / 2 + w * (i + 0.5 + j * 0.5) / nx
                fy = -d / 2 + d * ((0.30 + 0.42 * j) if rows > 1 else 0.48)
                ball(p, fx, fy, h * 0.86 + r * 0.55 * hgt + 0.03 * j, r * fr.uniform(0.9, 1.08), cols[(i + j) % len(cols)], hgt)


def ball(p, x, y, z, r, slot, h=1.0, seg=5):
    """ผลไม้กลมครึ่งบน (15 tris)"""
    p.lathe([(r * 0.98, -r * 0.25 * h), (r * 0.76, r * 0.52 * h), (0, r * 0.95 * h)], slot, seg, (x, y, z), caps=(False, False), angle=80, ph=p.rng.uniform(0, 70), c=[0.5, 0.9, 1.0])


def cwheel(p, x, y, z, r, w, seg=9, side=1, slot=STEEL):
    """ล้อรถเข็นแบบซี่ (~58 tris) แกนหมุนตาม X"""
    with p.at(x, y, z, rz=90 if side > 0 else -90):
        o, i = circle(0, 0, r, seg, 0.3), circle(0, 0, r * 0.80, seg, 0.3)
        for k in range(seg):
            j = (k + 1) % seg
            p.poly([(o[k][0], -w / 2, o[k][1]), (o[k][0], w / 2, o[k][1]), (o[j][0], w / 2, o[j][1]), (o[j][0], -w / 2, o[j][1])], RUBBER)
            p.poly([(o[k][0], -w / 2, o[k][1]), (o[j][0], -w / 2, o[j][1]), (i[j][0], -w / 2, i[j][1]), (i[k][0], -w / 2, i[k][1])], RUBBER, 1.3)
        p.poly([(a, w * 0.1, b) for a, b in i], IRON, 0.45)
        p.poly([(a, w / 2, b) for a, b in reversed(o)], RUBBER)
        for k in range(4):
            a = 0.4 + k * math.pi / 4
            c, d = math.cos(a) * r * 0.82, math.sin(a) * r * 0.82
            stroke(p, [(-c, -d), (c, d)], r * 0.07, slot, -w * 0.12 - 0.003 * k)


def bowl(p, x, y, z, r=0.13, h=0.10, slot=CREAM, inn=RUST, seg=7):
    """ชาม + ของในชาม"""
    p.lathe([(r * 0.45, 0), (r, h)], slot, seg, (x, y, z), caps=(False, False), angle=40, c=[0.7, 1.0])
    p.poly([(x + r * 0.92 * math.cos(2 * math.pi * k / seg), y + r * 0.92 * math.sin(2 * math.pi * k / seg), z + h * 0.88) for k in range(seg)], inn, 0.9)


def stool(p, x, y, slot=RED, h=0.45, s=0.15, rz=0.0):
    """เก้าอี้พลาสติกทรงสอบ (18 tris)"""
    with p.at(x, y, 0, rz=rz):
        a, b = s * 1.25, s
        for i in range(4):
            with p.at(rz=90 * i):
                p.poly([(-a, -a, 0), (-a * 0.55, -a, 0), (-b * 0.5, -b, h * 0.72), (b * 0.5, -b, h * 0.72), (a * 0.55, -a, 0), (a, -a, 0), (b, -b, h), (-b, -b, h)], slot, [0.6, 0.6, 0.8, 0.8, 0.6, 0.6, 1.0, 1.0], two=True)
        p.poly([(-b, -b, h), (b, -b, h), (b, b, h), (-b, b, h)], slot)


def string_bulbs(p, a, b, n, sag=0.18, r=0.07):
    bulbs_on(p, a, b, sag, n, r, BULB, L_BULB, 2.6, 0.8)


@piece("stall_a", row="ochre", box=[1.3, 1.0], light={"color": "#ffc060", "z": 1.9, "range": 6}, **STALL)
def stall_a(p):
    """แผงผลไม้: ร่มลายสลับ โต๊ะลาดสองขั้นวางลังผลไม้พูน หลอดไฟห้อยใต้ร่ม"""
    umbrella(p, 0.35, 0.45, 0, 2.55, 1.55, 8, ACC, ACC2, (4, -3), rise=0.42, val=0.17)
    # โต๊ะหน้า + ขั้นหลัง
    p.box(-1.25, 1.25, -0.95, -0.25, 0.0, 0.62, WOOD, skip="bd", cb=0.55, t=WOODL)
    p.box(-1.25, 1.25, -0.25, 0.42, 0.0, 0.92, WOODD, skip="d", cb=0.55, t=WOODL)
    for x in (-0.62, 0.0, 0.62):
        p.rect(x - 0.02, x + 0.02, 0.04, 0.60, WOODD, -0.958)
    p.poly([(-1.27, -0.97, 0.62), (1.27, -0.97, 0.62), (1.27, -0.97, 0.50), (1.05, -0.97, 0.40), (0.85, -0.97, 0.50), (0.6, -0.97, 0.40), (0.35, -0.97, 0.50), (0.1, -0.97, 0.40), (-0.15, -0.97, 0.50), (-0.4, -0.97, 0.40), (-0.65, -0.97, 0.50), (-0.9, -0.97, 0.40), (-1.27, -0.97, 0.50)][::-1], RED, 0.9)
    for i, (s, n, r, h) in enumerate(((RED, 3, 0.125, 0.95), (LEAFL, 3, 0.125, 0.85), (BRASS, 2, 0.175, 1.0))):
        crate_open(p, -0.82 + i * 0.82, -0.60, 0.62, 0.74, 0.50, 0.17, WOODL, s, n, r, tilt=-9, hgt=h)
    for i, (s, n, r) in enumerate(((ACC2, 3, 0.14), (LEAF, 2, 0.20))):
        crate_open(p, -0.72 + i * 0.95, 0.05, 0.92, 0.82, 0.46, 0.16, WOODL, s, n, r, tilt=-9, rows=1)
    # ตาชั่ง
    p.box(0.88, 1.16, -0.05, 0.20, 0.92, 1.12, STEEL, skip="d")
    p.lathe([(0.10, 0), (0.18, 0.05)], STEEL, 7, (1.02, 0.07, 1.14), angle=30)
    p.poly([(q[0], -0.055, q[1]) for q in circle(1.02, 1.02, 0.075, 7)], BULB, 0.45)
    # หลอดไฟใต้ร่ม + พวงกล้วยแขวน
    for x, y in ((-0.45, -0.25), (0.75, -0.30)):
        bulb(p, x, y, 1.84, 0.085, drop=0.36, rng=3.4, pw=1.25)
    p.tube([(-0.05, 0.0, 2.1), (-0.05, 0.0, 1.72)], 0.012, RUBBER, 3)
    for i in range(5):
        a = i * 1.257
        d = (math.cos(a) * 0.55, math.sin(a) * 0.55, -0.75)
        kite(p, (-0.05 + d[0] * 0.05, d[1] * 0.05, 1.74), d, (math.cos(a), math.sin(a), 0.4), 0.26, 0.10, BRASS)


@piece("stall_b", row="teal", box=[1.3, 1.0], light={"color": "#ffb050", "z": 1.9, "range": 6}, **STALL)
def stall_b(p):
    """แผงปิ้งย่าง: ผ้าใบขึงสี่เสา เตาถ่านเรืองแดง ไม้เสียบเรียงแถว ควันจากปล่อง ถังแช่"""
    # เสา + ผ้าใบแอ่น
    for x, y, z in ((-1.25, -0.95, 1.94), (1.25, -0.95, 1.94), (-1.25, 0.95, 2.37), (1.25, 0.95, 2.37)):
        p.tube([(x, y, 0), (x, y, z)], 0.035, IRON, 4)
    X = (-1.38, -0.69, 0.0, 0.69, 1.38)
    top = [[(x, y, z - (0.13 if i % 2 == 0 and 0 < i < 4 else 0.0) + (0.0 if i in (0, 4) else -0.06)) for i, x in enumerate(X)] for y, z in ((-1.10, 2.02), (0.0, 2.24), (1.05, 2.48))]
    for j in range(2):
        for i in range(4):
            q = [top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]]
            p.poly(q, ACC if i % 2 == 0 else BLUE, [1.0, 1.0, 0.85, 0.85])
            p.poly(q[::-1], ACC if i % 2 == 0 else BLUE, 0.62)
    for i in range(4):
        a, b = top[0][i], top[0][i + 1]
        m = (np.array(a) + b) / 2
        p.poly([(a[0], a[1], a[2] - 0.12), (m[0], m[1] - 0.01, m[2] - 0.20), (b[0], b[1], b[2] - 0.12), b, a], ACC2 if i % 2 == 0 else CREAM, [0.8, 0.7, 0.8, 1, 1], two=True)
    # โต๊ะและเตา
    p.box(-1.1, 1.1, -0.85, -0.05, 0.0, 0.80, STEEL, skip="d", cb=0.45)
    p.rect(-1.0, 1.0, 0.12, 0.66, ACC, -0.86, 0.9)
    stroke(p, [(-0.75, 0.39), (-0.4, 0.55), (-0.05, 0.25), (0.3, 0.55), (0.65, 0.25), (0.85, 0.39)], 0.07, ACC2, -0.865)
    p.box(-0.95, 0.45, -0.72, -0.18, 0.80, 0.98, IRON, skip="dt")
    p.poly([(-0.93, -0.70, 0.93), (0.43, -0.70, 0.93), (0.43, -0.20, 0.93), (-0.93, -0.20, 0.93)], LANT, [0.75, 0.35, 0.55, 0.95])
    for i in range(8):                                               # ลวดตะแกรง + ไม้เสียบ
        x = -0.86 + i * 0.172
        s = (RUST, CREAM, ACC, RUST)[i % 4]
        p.box(x - 0.012, x + 0.012, -0.92, -0.22, 1.00, 1.018, WOODL, skip="bdlr")
        p.box(x - 0.045, x + 0.045, -0.66, -0.28, 0.985, 1.055, s, skip="bd", c=0.95)
    p.glow(-0.25, -0.45, 1.12, L_RED, 2.2, 1.5)
    # กล่องน้ำจิ้ม หม้อ
    for i, s in enumerate((RED, BRASS, LEAF)):
        p.box(0.55 + i * 0.18, 0.55 + i * 0.18 + 0.14, -0.72, -0.48, 0.80, 0.93, STEEL, skip="bd", t=s)
    p.lathe([(0.17, 0), (0.19, 0.24), (0.20, 0.25)], STEEL, 8, (0.80, -0.24, 0.80), angle=50)
    p.box(0.45, 1.15, 0.30, 0.80, 0.0, 0.50, CREAM, skip="d", t=BLUE)                # ถังแช่
    p.lathe([(0.21, 0), (0.23, 0.42)], RED, 7, (-0.85, 0.55, 0.0), angle=50, fslots=[RED], caps=(False, True))
    string_bulbs(p, (-1.25, -0.98, 1.98), (1.25, -0.98, 1.98), 5, 0.16)
    p.glow(0, 0.1, 1.9, L_BULB, 3.4, 0.9)


@piece("stall_c", row="rose", box=[1.3, 1.0], light={"color": "#ffb8d8", "z": 1.9, "range": 6}, **STALL)
def stall_c(p):
    """แผงเสื้อและของเล่นไฟ: ราวแขวนเสื้อ ผนังตะแกรง หมวก ลูกโป่งเรืองแสง ร่มใหญ่สีหวาน"""
    umbrella(p, -0.30, 0.55, 0, 2.70, 1.60, 8, RED, CREAM, (6, 2), rise=0.45, val=0.16)
    p.box(-1.25, 1.25, -0.90, 0.05, 0.62, 0.70, WOODL, skip="", cb=0.7)
    p.poly([(-1.25, -0.92, 0.08), (1.25, -0.92, 0.08), (1.25, -0.92, 0.70), (-1.25, -0.92, 0.70)], RED, [0.55, 0.55, 1, 1], two=True)
    for x in (-1.18, 1.18):
        p.poly([(x, 0.05, 0.08), (x, -0.92, 0.08), (x, -0.92, 0.70), (x, 0.05, 0.70)], RED, 0.7, two=True)
    for i in range(6):                                               # พับผ้าซ้อน
        x = -1.05 + i * 0.40
        s = (CREAM, ACC, BRASS, BLUE, LEAF, ACC2)[i]
        for k in range(1 + (i * 2) % 3):
            p.box(x - 0.15, x + 0.15, -0.80 + (i % 2) * 0.36, -0.46 + (i % 2) * 0.36, 0.70 + k * 0.075, 0.765 + k * 0.075, (s, CREAM, ACC2)[k], skip="bd")
    # ราวเสื้อด้านหลัง
    for x in (-1.2, 1.2):
        p.tube([(x, 0.80, 0), (x, 0.80, 1.95)], 0.03, IRON, 4)
    p.tube([(-1.25, 0.80, 1.93), (1.25, 0.80, 1.93)], 0.025, IRON, 4)
    for i in range(5):
        x = -0.92 + i * 0.46
        s = (BLUE, CREAM, RED, ACC2, LEAF)[i]
        o = [(-0.14, 1.12), (0.14, 1.12), (0.14, 1.60), (0.25, 1.46), (0.31, 1.56), (0.16, 1.80), (-0.16, 1.80), (-0.31, 1.56), (-0.25, 1.46), (-0.14, 1.60)]
        with p.at(x, 0.78, 0, rz=p.rng.uniform(-14, 14)):
            p.poly([(u, 0, v) for u, v in o], s, [0.7, 0.7, 0.9, 0.85, 0.9, 1, 1, 0.9, 0.85, 0.9], two=True)
            p.tube([(0, 0, 1.80), (0, 0.0, 1.93)], 0.01, IRON, 3)
            q = (LANT, NEONB, NEONC, NEONA, BULB)[i]                 # ลายกลางอกคิดเอง
            p.poly([(u, -0.01, v) for u, v in (circle(0, 1.50, 0.07, 6) if i % 2 else [(-0.08, 1.44), (0.08, 1.44), (0, 1.60)])], q, 0.45)
    # ลูกโป่งไฟ
    for i, (x, y, z, s) in enumerate(((1.02, -0.62, 1.72, NEONA), (1.24, -0.40, 1.98, NEONC), (0.86, -0.40, 2.05, NEONB), (1.10, -0.18, 2.25, RIFT))):
        p.tube([(1.04, -0.42, 0.72), (x, y, z - 0.2)], 0.007, CREAM, 3)
        p.lathe([(0.03, -0.21), (0.16, -0.06), (0.15, 0.08), (0, 0.18)], s, 6, (x, y, z), caps=(False, False), angle=80, c=[0.3, 0.6, 0.85, 1.0])
    p.glow(1.05, -0.6, 1.8, L_PINK, 2.4, 0.9)
    bulb(p, -0.55, -0.35, 1.95, 0.085, drop=0.36, rng=3.2, pw=1.3)
    bulb(p, 0.40, -0.35, 1.90, 0.085, drop=0.40, rng=3.2, pw=1.2)


@piece("stall_d", row="sage", box=[1.3, 1.0], light={"color": "#ffcf80", "z": 1.8, "range": 6}, **STALL)
def stall_d(p):
    """ซุ้มไม้ของปั่นและขนม: หลังคาไม้ลาดมุงผ้าใบ โถน้ำหลากสี เครื่องปั่น ป้ายกระดานรูปแก้ว"""
    for x in (-1.2, 1.2):
        p.box(x - 0.05, x + 0.05, -0.85, -0.75, 0.98, 1.98, WOODD, skip="td")
        p.box(x - 0.05, x + 0.05, 0.75, 0.85, 0.0, 2.34, WOODD, skip="td")
    n = 8
    X = np.linspace(-1.45, 1.45, n + 1)
    for i in range(n):
        s = ACC if i % 2 == 0 else CREAM
        q = [(X[i], -1.15, 1.96), (X[i + 1], -1.15, 1.96), (X[i + 1], 0.95, 2.42), (X[i], 0.95, 2.42)]
        p.poly(q, s, [1, 1, 0.85, 0.85])
        xm = (X[i] + X[i + 1]) / 2
        p.poly([(X[i], -1.15, 1.84), (xm, -1.16, 1.75), (X[i + 1], -1.15, 1.84), (X[i + 1], -1.15, 1.96), (X[i], -1.15, 1.96)], CREAM if i % 2 == 0 else ACC, [0.8, 0.7, 0.8, 1, 1], two=True)
    p.poly([(-1.45, 0.95, 2.40), (1.45, 0.95, 2.40), (1.45, -1.15, 1.94), (-1.45, -1.15, 1.94)], ACC, 0.6)
    p.box(-1.25, 1.25, -0.85, -0.20, 0.0, 0.92, WOOD, skip="d", cb=0.5, t=WOODL)
    for i in range(1, 7):
        p.rect(-1.25 + i * 0.357 - 0.015, -1.25 + i * 0.357 + 0.015, 0.02, 0.86, WOODD, -0.856)
    p.box(-1.32, 1.32, -0.92, -0.16, 0.92, 0.98, WOODL, skip="")
    # โถน้ำสี
    for i, s in enumerate((NEONC, NEONA, NEONB, LANT)):
        x = -0.98 + i * 0.34
        p.lathe([(0.12, 0), (0.135, 0.27)], s, 6, (x, -0.52, 0.98), caps=(False, False), angle=40, c=[0.22, 0.65])
        p.lathe([(0.145, 0.27), (0.07, 0.37)], STEEL, 6, (x, -0.52, 0.98), angle=30)
    p.box(0.45, 0.72, -0.66, -0.38, 0.98, 1.16, IRON, skip="d")
    p.lathe([(0.08, 0), (0.12, 0.28)], COOL, 6, (0.585, -0.52, 1.16), caps=(False, False), c=[0.15, 0.4])
    p.lathe([(0.125, 0.28), (0.09, 0.33)], IRON, 6, (0.585, -0.52, 1.16))
    for i in range(2):                                               # แก้วซ้อน
        p.lathe([(0.045, 0), (0.065, 0.22 + 0.07 * (i % 2))], CREAM, 5, (0.88 + i * 0.15, -0.62 + 0.1 * (i % 2), 0.98), angle=30)
    # ป้ายกระดานแขวน รูปแก้วปั่น
    p.box(-0.55, 0.55, -1.16, -1.10, 1.30, 1.72, WOODD)
    for sd in (0, 1):
        with p.at(0, -1.13, 0, rz=180 * sd):
            stroke(p, [(-0.48, 1.34), (0.48, 1.34), (0.48, 1.68), (-0.48, 1.68)], 0.025, WOODL, -0.035, closed=True)
            stroke(p, [(-0.09, 1.60), (-0.06, 1.40), (0.06, 1.40), (0.09, 1.60)], 0.025, NEONB, -0.037, closed=True)
            stroke(p, [(0.02, 1.52), (0.10, 1.67)], 0.02, NEONA, -0.046)
            for x in (-0.30, 0.30):
                p.poly([(q[0], -0.037, q[1]) for q in circle(x, 1.51, 0.07, 7)], NEONC if x < 0 else LANT, 0.7)
    for x in (-0.45, 0.45):
        p.tube([(x, -1.13, 1.72), (x, -1.13, 1.95)], 0.01, IRON, 3)
    string_bulbs(p, (-1.4, -1.17, 1.80), (1.4, -1.17, 1.80), 6, 0.06, 0.06)
    p.glow(0, -0.2, 1.85, L_BULB, 3.2, 1.2)
    p.lathe([(0.20, 0), (0.24, 0.40)], BLUE, 7, (0.75, 0.35, 0.0), angle=50)
    p.box(-0.95, -0.35, 0.15, 0.65, 0.0, 0.42, WOODL, skip="d", t=WOODD)


@piece("cart_noodle", row="rose", budget=500, amb=(0.66, 0.65, 0.76), aod=0.7, box=[1.05, 0.6], light={"color": "#ffb45e", "z": 1.7, "range": 6})
def cart_noodle(p):
    """รถเข็นก๋วยเตี๋ยว: ตู้กระจกไฟอุ่นแขวนเส้น หม้อต้มไอพวย ล้อซี่ หลังคาสังกะสี โคมแดง"""
    # ตัวรถ
    p.box(-0.95, 0.95, -0.48, 0.48, 0.42, 0.95, STEEL, skip="t", cb=0.55)
    p.rect(-0.88, 0.88, 0.50, 0.88, ACC, -0.49)
    stroke(p, [(-0.80, 0.58), (-0.6, 0.72), (-0.4, 0.58), (-0.2, 0.72), (0.0, 0.58), (0.2, 0.72), (0.4, 0.58), (0.6, 0.72), (0.8, 0.58)], 0.05, ACC2, -0.50)
    p.box(-1.02, 1.02, -0.56, 0.52, 0.95, 1.0, STEEL)
    for sx in (-1, 1):
        cwheel(p, sx * 0.99, 0.10, 0.36, 0.36, 0.07, 9, sx, ACC2)
        p.tube([(sx * 0.80, -0.40, 0.42), (sx * 0.80, -0.40, 0.0)], 0.03, IRON, 4)
    p.tube([(-0.95, 0.30, 0.9), (-1.32, 0.30, 0.98), (-1.32, -0.30, 0.98), (-0.95, -0.30, 0.9)], 0.03, STEEL, 3)
    # ตู้กระจก
    p.box(-0.92, -0.02, -0.42, 0.18, 1.0, 1.52, WARM, skip="bd", c=0.85, cb=0.30, t=STEEL)
    p.box(-0.92, -0.02, -0.40, 0.19, 1.0, 1.52, STEEL, skip="fdlrt", c=0.8)
    for x in (-0.92, -0.02):
        p.box(x - 0.02, x + 0.02, -0.44, -0.40, 1.0, 1.54, STEEL, skip="bdt")
    p.box(-0.94, 0.0, -0.44, 0.20, 1.52, 1.57, STEEL, skip="")
    p.rect(-0.90, -0.04, 1.24, 1.265, STEEL, -0.425)
    for i in range(5):                                               # พวงเส้น/ผักในตู้
        x = -0.80 + i * 0.165
        s = (CREAM, LEAFL, RUST, CREAM, RUST)[i]
        p.poly([(x - 0.045, -0.43, 1.28), (x + 0.045, -0.43, 1.28), (x + 0.03, -0.43, 1.47), (x - 0.03, -0.43, 1.47)], s, [0.8, 0.8, 0.6, 0.6])
        p.rect(x - 0.06, x + 0.05, 1.02, 1.10 + 0.05 * (i % 2), (LEAF, CREAM, RUST, ACC2, LEAFL)[i], -0.43, 0.8)
    # หม้อต้ม + ไอ
    for x, y, r, h in ((0.34, -0.10, 0.23, 0.30), (0.78, 0.0, 0.17, 0.24)):
        p.lathe([(r, 0), (r * 1.05, h)], STEEL, 9, (x, y, 1.0), caps=(False, False), angle=50, c=[0.55, 1.0])
        p.poly([(x + r * math.cos(k * 0.698), y + r * math.sin(k * 0.698), 1.0 + h * 0.90) for k in range(9)], RUST, 0.8)
    p.tube([(0.42, -0.16, 1.20), (0.52, -0.42, 1.52)], 0.012, STEEL, 3)
    # หลังคา
    for x, y in ((-0.93, 0.44), (0.93, 0.44)):
        p.tube([(x, y, 1.0), (x, y, 2.12)], 0.025, IRON, 4)
    tin(p, -1.12, 1.12, 2.22, 1.98, 1.15, 6, ACC, y=0.55, rib=0.035, lip=0.07)
    for x in (-0.55, 0.55):
        lantern(p, x, -0.52, 1.76, 0.13, seg=5, drop=0.10, rng=2.6, pw=0.8)
    p.box(-0.35, 0.35, 0.02, 0.07, 1.99, 2.03, BULB, skip="", c=1.0)
    p.glow(0, -0.1, 1.88, L_BULB, 3.0, 1.1)
    p.glow(-0.45, -0.75, 1.35, L_WARM, 2.2, 0.9)
    for i, s in enumerate((RUST, LEAF)):                             # พวงเครื่องปรุง
        p.lathe([(0.045, 0), (0.05, 0.11)], s, 5, (0.08 + i * 0.12, -0.46, 1.0), angle=30)


@piece("cart_fruit", row="timber", budget=500, amb=(0.66, 0.65, 0.76), aod=0.7, box=[1.0, 0.55], light={"color": "#c8ffd8", "z": 1.6, "range": 5})
def cart_fruit(p):
    """รถเข็นผลไม้น้ำแข็ง: ตู้กระจกเฉียงไฟเย็น แตงโมผ่าซีก สับปะรด ร่มเล็กเอียง ล้อจักรยาน"""
    p.box(-0.85, 0.85, -0.42, 0.42, 0.45, 0.90, ACC2, skip="t", cb=0.55)
    p.rect(-0.80, 0.80, 0.50, 0.85, LEAF, -0.43)
    for i in range(4):                                               # ลายเสี้ยวแตงโม
        x = -0.6 + i * 0.4
        p.poly([(x + 0.14 * math.cos(a), -0.436, 0.76 + 0.17 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 6)], RED)
    p.box(-0.92, 0.92, -0.48, 0.46, 0.90, 0.95, STEEL)
    for sx in (-1, 1):
        cwheel(p, sx * 0.90, 0.12, 0.38, 0.38, 0.06, 9, sx, STEEL)
        p.tube([(sx * 0.70, -0.36, 0.45), (sx * 0.70, -0.36, 0.0)], 0.028, IRON, 4)
    p.tube([(0.85, 0.28, 0.86), (1.20, 0.28, 0.98), (1.20, -0.28, 0.98), (0.85, -0.28, 0.86)], 0.026, STEEL, 4)
    # ตู้กระจกเฉียง ไฟเย็นจากก้นตู้
    x0, x1 = -0.86, 0.52
    o = [(-0.44, 0.95), (0.36, 0.95), (0.36, 1.50), (-0.12, 1.50), (-0.44, 1.18)]
    p.flat(x0 + 0.03, x1 - 0.03, -0.42, 0.34, 0.965, COOL, 0.55)
    for x, sg in ((x0, -1), (x1, 1)):
        with p.at(x, 0, 0, rz=90 * 1):
            stroke(p, o, 0.045, STEEL, -0.012 if sg > 0 else 0.012, closed=True)
        with p.at(x, 0, 0, rz=-90):
            stroke(p, [(-a, b) for a, b in o], 0.045, STEEL, 0.012 if sg > 0 else -0.012, closed=True)
    p.box(x0, x1, -0.13, 0.37, 1.49, 1.53, STEEL)
    p.box(x0, x1, -0.46, -0.42, 1.15, 1.19, STEEL, skip="lr")
    p.box(x0, x1, 0.34, 0.37, 0.95, 1.50, STEEL, skip="dlrt", c=0.7)
    p.box(x0 + 0.1, x1 - 0.1, -0.05, 0.0, 1.455, 1.485, COOL, skip="tlr")
    # ผลไม้บนน้ำแข็ง
    for i, (x, s) in enumerate(((-0.62, RED), (-0.28, LEAFL), (0.06, NEONC), (0.36, ACC2))):
        if i == 0:
            for k in range(2):
                p.poly([(x - 0.16 + k * 0.05, -0.30 + 0.24 * k, 0.99), (x + 0.16 + k * 0.05, -0.30 + 0.24 * k, 0.99), (x + 0.12 + k * 0.05, -0.26 + 0.24 * k, 1.13), (x + k * 0.05, -0.24 + 0.24 * k, 1.18), (x - 0.12 + k * 0.05, -0.26 + 0.24 * k, 1.13)], RED, [1, 1, 0.9, 0.85, 0.9], two=True)
                p.box(x - 0.17 + k * 0.05, x + 0.17 + k * 0.05, -0.32 + 0.24 * k, -0.27 + 0.24 * k, 0.96, 1.0, LEAF, skip="bd")
        else:
            for k in range(2):
                ball(p, x + 0.07 * (k % 2) - 0.03, -0.28 + 0.26 * k, 1.03, 0.11, BRASS if s == NEONC else s)
    # สับปะรดท้ายรถ
    for x, y in ((0.70, -0.12),):
        p.lathe([(0.085, 0), (0.12, 0.12), (0.085, 0.26)], BRASS, 6, (x, y, 0.95), angle=20)
        rosette(p, x, y, 1.20, 0.24, 5, 2.2, 0.36, two=False)
    umbrella(p, 0.15, 0.40, 0.95, 1.45, 1.05, 7, LEAF, CREAM, (9, 5), rise=0.30, val=0.12)
    bulb(p, 0.0, -0.05, 1.86, 0.07, drop=0.28, rng=2.8, pw=1.2)
    p.glow(-0.2, -0.7, 1.2, L_COOL, 2.2, 1.0)


@piece("table_set", row="sage", budget=500, amb=(0.70, 0.69, 0.80), aod=0.6, box=[0.65, 0.65])
def table_set(p):
    """โต๊ะสแตนเลสพับกับเก้าอี้พลาสติกสี่ตัว ชามก๋วยเตี๋ยว พวงพริก ขวดน้ำ"""
    h = 0.74
    p.lathe([(0.60, h - 0.03), (0.62, h), (0.60, h + 0.012)], STEEL, 12, caps=(True, True), angle=30, c=[0.6, 1.0, 1.0])
    for a in (25, 115, 205, 295):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.tube([(c * 0.46, s * 0.46, 0), (-c * 0.10, -s * 0.10, h - 0.03)], 0.022, STEEL, 4)
    for i, (x, y, rz, s) in enumerate(((-0.86, -0.22, 12, RED), (0.80, -0.38, 30, BLUE), (0.62, 0.74, -8, RED), (-0.42, 0.88, 22, BLUE))):
        stool(p, x, y, s, 0.46, 0.15, rz)
    bowl(p, -0.28, -0.18, h + 0.01, 0.135, 0.10, CREAM, RUST)
    bowl(p, 0.26, -0.10, h + 0.01, 0.135, 0.10, ACC, LEAF)
    for x, y in ((-0.30, -0.14), (0.24, -0.06)):
        for d in (-0.02, 0.02):
            p.tube([(x + d, y - 0.02, h + 0.09), (x + 0.12 + d, y + 0.16, h + 0.20)], 0.007, WOODL, 3)
    p.box(-0.06, 0.18, 0.16, 0.30, h + 0.012, h + 0.05, STEEL, skip="d")
    for i, s in enumerate((RED, BRASS, LEAF)):
        p.lathe([(0.032, 0), (0.036, 0.10)], s, 5, (-0.01 + i * 0.07, 0.23, h + 0.05), angle=30)
    p.lathe([(0.045, 0), (0.05, 0.15), (0.018, 0.22), (0.02, 0.26)], BLUE, 6, (-0.20, 0.22, h + 0.01), angle=50)
    for x, y in ((0.02, -0.34), (0.42, 0.14)):
        p.lathe([(0.030, 0), (0.038, 0.11)], COOL, 6, (x, y, h + 0.012), caps=(False, True), c=[0.12, 0.30])
