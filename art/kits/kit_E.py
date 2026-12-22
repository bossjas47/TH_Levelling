"""ชุดดันเจียน `kit_E` ตลาดหลังฝน: ตลาดนัดกลางคืนที่จมลงท่อระบายน้ำ

รัน:  blender -b --factory-startup -P art/kits/kit_E.py      (ลองงานบางชิ้น: ดูหัวไฟล์ kit_common.py)
ผลลัพธ์: art/out/kit_E.glb -> public/models/kit_E.glb · art/blend/kit_E.blend · art/meta/kit_E.json
ชิ้นงานและงบอยู่ใน art/README.md ข้อ 4   ตัวอักษรบนป้ายทุกตัวคิดขึ้นเอง ไม่มีข้อความจริง
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_common import (Piece, arcpts, bez, cable, ccw, chamfer, circle, crack, drip, fill, floor, glyph, inset, jag, np, octa, panel, ring, run,  # noqa: E402,F401
                        slab, stroke, tideline, tiles, unit, wheel)

NAME = "kit_E"

# ---------------------------------------------------------------- ช่องสี
CON, CONL, COND, GAP, TILE, TILEW, TILER, ALG, MOSS, RUST = range(10)
RUSTL, IRON, WOODD, WOOD, AWR, AWC, AWB, TARP, RUB, PLAS = range(10, 20)
WATER, STEEL, PIPE, GLAZE = range(20, 24)
GG, GGD, GO, GB, GOD, GW, GP, GR = range(24, 32)

BASE = {
    CON: "#6b5a62", CONL: "#94828a", COND: "#463b42", GAP: "#17151a", TILE: "#857f7c", TILEW: "#aea196", TILER: "#8c4034", ALG: "#33402c", MOSS: "#5c7436", RUST: "#7b3f28",
    RUSTL: "#b06238", IRON: "#34323a", WOODD: "#452f24", WOOD: "#7d583e", AWR: "#a43a30", AWC: "#bba98a", AWB: "#35646a", TARP: "#32568a", RUB: "#1a181f", PLAS: "#b9464f",
    WATER: "#152a2c", STEEL: "#7a7f82", PIPE: "#46524f", GLAZE: "#5f3524",
    GG: "#9dff8a", GGD: "#3f9a56", GO: "#ff7d33", GB: "#ffcf8a", GOD: "#a67444", GW: "#58c79a", GP: "#d8ffcf", GR: "#ff5a2a",
}
ROWS = [("drain", BASE)]

L_BULB = (1.0, 0.56, 0.24)        # แสงอบจากหลอดส้ม
L_SICK = (0.45, 1.0, 0.42)        # แสงอบจากน้ำเขียว

REG = {}


def piece(fn):
    REG[fn.__name__] = fn
    return fn


# ================================================================ พื้น 4×4 ม. ผิวบน z = 0
FLOOR = dict(budget=100, amb=(0.70, 0.70, 0.74), aok=0.75, aod=0.4, ground=None)
SLAB = dict(gap=0.03, bev=0.032, depth=0.02, edge=CONL, cb=0.6, lim=2.0)


def base(p, c=0.55):
    """ก้นร่องใต้แผ่นพื้น: แผ่นเดียวเต็มช่อง ขอบมีแค่ 4 จุด จึงต่อกับทุกแผ่นไม่มีรอยแตก"""
    p.poly([(-2, -2, -0.035), (2, -2, -0.035), (2, 2, -0.035), (-2, 2, -0.035)], GAP, c)


def puddle(p, x, y, r, sq=0.62, rz=0.0, z=0.004, pts=None):
    """แอ่งน้ำรูปอิสระ: คราบเปียกรอบนอก ผิวน้ำมันวาว ริ้วสะท้อนไฟ (~24 tris)"""
    o = pts or [(-1.0, -0.15), (-0.62, -0.62), (-0.05, -0.50), (0.45, -0.78), (0.98, -0.30), (0.80, 0.22), (1.06, 0.66), (0.42, 0.88), (-0.10, 0.55), (-0.70, 0.72)]
    o = [(a * r, b * r * sq) for a, b in o]
    with floor(p, z, x, y, rz):
        fill(p, [(a * 1.15 - 0.02, b * 1.22 + 0.02) for a, b in o], COND, 0.95)
        fill(p, o, WATER, 1.0, -0.003)
        for dx, dy, L, w in ((-0.15, 0.10, 0.40, 0.040), (0.30, -0.22, 0.26, 0.028)):
            fill(p, [((dx - L) * r, dy * r), (dx * r, dy * r - w * r), ((dx + L) * r, (dy + 0.03) * r), (dx * r, dy * r + w * r)], GGD, 0.42, -0.006)


def weeds(p, pts, w=0.07, z=0.003):
    """ตะไคร่ตามร่องแตก: สามเหลี่ยมแบนสลับข้าง  pts = [(x, y, มุมองศา), ...]"""
    r = p.rng
    for x, y, a in pts:
        with floor(p, z, x, y, a):
            fill(p, [(-w * r.uniform(1.5, 3), 0), (w * 0.2, -w * r.uniform(0.6, 1.1)), (w * r.uniform(1.5, 3), 0), (0, w * r.uniform(0.7, 1.4))], MOSS, r.uniform(0.6, 0.85))


@piece
def floor_a():
    """คอนกรีตเปียกแตกเป็นแผ่น แอ่งน้ำตื้น ตะไคร่ตามร่อง"""
    p = Piece("floor_a", **FLOOR)
    base(p)
    slab(p, [(-2, -2), (0.4, -2), (0.4, 0.1), (-0.5, 0.55), (-1.2, 0.35), (-2, 0.7)], CON, c=0.92, **SLAB)
    slab(p, [(-2, 0.7), (-1.2, 0.35), (-0.5, 0.55), (-0.32, 1.2), (-0.15, 2), (-2, 2)], CON, c=0.76, **SLAB)
    slab(p, [(-0.5, 0.55), (0.4, 0.1), (0.4, 2), (-0.15, 2), (-0.32, 1.2)], CON, z=-0.012, c=0.60, **SLAB)
    slab(p, [(0.4, -2), (2, -2), (2, -0.6), (0.4, -0.6)], CON, c=0.72, **SLAB)
    slab(p, [(0.4, -0.6), (2, -0.6), (2, 2), (0.4, 2)], CON, c=0.98, **SLAB)
    puddle(p, 1.12, 0.92, 0.62, rz=24)
    weeds(p, ((-1.2, 0.36, -8), (-0.45, 0.62, 50), (0.4, -0.62, 0), (0.4, 1.7, 88)))
    with floor(p, 0.003):
        crack(p, [(2.0, -0.6), (1.62, -0.98), (1.5, -1.4), (1.18, -1.62)], 0.035, GAP, 0)
        fill(p, [(-1.66, -1.3), (-1.42, -1.38), (-1.36, -1.2), (-1.6, -1.12)], AWC, 0.55)
    return p


@piece
def floor_b():
    """พื้นตลาดเก่า: กระเบื้องลายหมากรุกแตกหาย + ตะแกรงระบายน้ำ"""
    p = Piece("floor_b", **FLOOR)
    base(p)
    K = {**SLAB, "bev": 0}
    slab(p, [(-2, -2), (-0.9, -2), (-0.9, 0.6), (-2, 0.6)], CON, c=0.80, **SLAB)
    slab(p, [(-2, 0.6), (-0.9, 0.6), (0.3, 0.6), (0.62, 1.1), (0.45, 2), (-2, 2)], CON, c=0.94, **SLAB)
    slab(p, [(0.62, 1.1), (2, 0.92), (2, 2), (0.45, 2)], CON, c=0.72, **SLAB)
    p.poly([(-0.88, -1.98, -0.02), (1.98, -1.98, -0.02), (1.98, 0.90, -0.02), (0.62, 1.08, -0.02), (0.3, 0.58, -0.02), (-0.88, 0.58, -0.02)], COND, 0.62)
    miss = {(0, 5), (1, 5), (4, 3), (5, 3), (4, 4), (2, 5), (3, 5), (5, 0), (6, 1), (0, 3), (3, 2), (6, 5)}
    with floor(p):
        tiles(p, -0.87, -1.98, 7, 6, 0.408, 0.028, (TILEW, TILER), y=0.0, miss=miss | {(i, k) for i in range(7) for k in range(6) if k == 5 and i < 4}, c=(0.40, 0.58))
    return p


@piece
def floor_c():
    """ฝาท่อกลมเลื่อนเปิดครึ่ง แสงเขียวลอดขึ้นมา"""
    p = Piece("floor_c", **FLOOR)
    base(p)
    n, R, q = 12, 0.80, 1.08
    A = [(R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for i in range(4):                                                            # กรอบปูนรอบปาก
        with p.at(rz=90 * i):
            o = inset([(q, 0), (q, q), (0, q)] + [A[k] for k in (3, 2, 1, 0)], 0.008)
            p.poly([(x, y, 0) for x, y in o], CON, (0.98, 0.86, 0.92, 0.82)[i])
            slab(p, [(-q, q), (2, q), (2, 2), (-q, 2)], CON, c=(0.80, 0.95, 0.70, 0.88)[i], **SLAB)      # แผ่นรอบนอกหมุนเป็นกังหัน
    with floor(p):
        ring(p, 0.64, 0.785, n, STEEL, 0.0, 0.45, c1=0.7)
        fill(p, [(0.63 * math.cos(a), 0.63 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], GGD, [0.75, 0.30, 0.12, 0.10, 0.16, 0.40, 0.9, 1.1], 0.02)
        fill(p, [(0.34, -0.42), (0.52, -0.20), (0.55, 0.10), (0.44, -0.06)], GG, 0.75, 0.015)
        with p.at(-0.25, 0, 0.21):
            fill(p, circle(0, 0, 0.60, 10, 0.2), IRON, 1.0, -0.030)
            for i in range(2):
                stroke(p, [(-0.40, -0.20 + i * 0.30), (0.0, -0.06 + i * 0.30), (0.40, -0.20 + i * 0.30)], 0.09, STEEL, -0.034, c=0.45)
    return p


# ================================================================ ผนัง 4 ม.
H = 7.2
CURB = [(-0.30, 0.0), (-0.30, 0.25), (-0.23, 0.33), (0.0, 0.40)]
TIDE = 1.35
BAND = [(0.0, 3.28), (-0.14, 3.40), (-0.14, 3.70), (0.0, 3.80)]
UPPER = [(0.0, 3.80), (-0.05, 5.40), (-0.30, H)]
RX, BX, RY = 1.74, 1.58, -0.25                         # ซี่อุโมงค์ที่รอยต่อ: ขอบหน้า ขอบที่ชนผนัง ความนูน
PY, PZ, PR = -0.145, 4.28, 0.185                       # ท่อใหญ่แนวนอน ผ่านทุกผนังที่ระดับเดียวกัน
WY, WZ = -0.285, 3.02                                  # สายไฟที่รอยต่อ
FADE = [(0, 1.0), (2.4, 1.0), (3.4, 0.62), (4.6, 0.30), (6.0, 0.10), (7.2, 0.028)]


def ribs(p, low=ALG):
    """ซี่คอนกรีตครึ่งซีกที่ขอบซ้ายขวา ต่อกับผนังข้าง ๆ กลายเป็นซี่อุโมงค์เต็มซี่ และซ่อนรอยต่อ"""
    Z = [(0.30, RY, 0), (TIDE, RY, 0), (3.3, RY, 0), (4.7, RY, 0), (H, -0.33, -0.29)]
    for sg in (-1, 1):
        with p.at(mx=sg < 0):
            for (z0, y0, b0), (z1, y1, b1), sl in zip(Z, Z[1:], (low, CON, COND, COND)):
                p.poly([(RX, y0, z0), (2, y0, z0), (2, y1, z1), (RX, y1, z1)], sl)
                p.poly([(BX, b0, z0), (RX, y0, z0), (RX, y1, z1), (BX, b1, z1)], sl, 0.92)


def plain_bay(p, cx):
    """ผนังเปล่า 1 ช่วง ใช้คำนวณแสงที่ขอบรอยต่อ"""
    with p.at(cx):
        p.profile(CURB, [-2, 2], CON)
        p.profile([(0.0, 0.40)] + BAND + UPPER[1:], [-BX, BX], CON)
        ribs(p)
        p.hpipe([-2, 2], PY, PZ, PR, PIPE)


WALL = dict(budget=450, amb=(0.50, 0.50, 0.54), aod=0.8, aok=0.92, fade=FADE, lock=(2.0, plain_bay))


def curb(p, X=(-2, -0.7, 0.8, 2), moss=()):
    """ขอบรางน้ำโคนผนัง + ตะไคร่ห้อยย้อย  moss = [(x0, x1), ...]"""
    p.profile(CURB, list(X), [COND, CONL, CON], c=0.95)
    r = p.rng
    for a, b in moss:
        n = max(2, int((b - a) / 0.30))
        xs = [a + (b - a) * i / n for i in range(n + 1)]
        for i in range(n):
            m = (xs[i] + xs[i + 1]) / 2 + r.uniform(-0.06, 0.06)
            p.poly([(xs[i], -0.310, 0.256), (m, -0.310, 0.256 - r.uniform(0.05, 0.20)), (xs[i + 1], -0.310, 0.256)], MOSS, [0.7, 0.5, 0.7])
            p.poly([(xs[i], -0.310, 0.256), (xs[i + 1], -0.310, 0.256), (xs[i + 1], -0.237, 0.342), (xs[i], -0.237, 0.342)], MOSS, 0.85)
            p.poly([(xs[i], -0.237, 0.342), (xs[i + 1], -0.237, 0.342), (m, -0.12 - r.uniform(0, 0.08), 0.378)], MOSS, 1.0)


def upper(p, X=(-BX, 0, BX)):
    p.profile(BAND, [-BX, -0.4, 0.8, BX], [COND, CONL, CON])
    p.profile(UPPER, list(X), COND)


def wire(p, bulbs=(), dead=(), sag=0.16, n=6):
    """สายไฟหลอดเปลือยพาดจากซี่ถึงซี่  bulbs = ตำแหน่ง x ของหลอดติด  dead = หลอดดับ"""
    X = np.linspace(-2, 2, n + 1)
    P = [(x, WY + 0.07 * (1 - abs(x) / 2), WZ - sag * (1 - (x / 2) ** 2)) for x in X]
    p.tube(P, 0.016, RUB, 3)
    for x, on in [(x, 1) for x in bulbs] + [(x, 0) for x in dead]:
        y, z = np.interp(x, X, [q[1] for q in P]), np.interp(x, X, [q[2] for q in P])
        p.lathe([(0.026, -0.10), (0.032, 0.0)], RUB, 4, (x, y, z), caps=(False, False))
        octa(p, x, y, z - 0.165, 0.062, GB if on else TILEW, 1.0 if on else 0.45, 1.3)
        if on:
            p.glow(x, y - 0.12, z - 0.18, L_BULB, 2.3, 1.15)


def halo(p, x, z, r, y=-0.004, slot=GOD, c=(0.085, 0.19), ph=0.2, sq=1.0):
    """วงแสงไฟบนผนังแบบตัดชั้น (สีเรืองแสงหรี่ จึงอุ่นได้แม้แสงหลักเป็นสีเขียว)"""
    rr = p.rng
    for k, (q, cc) in enumerate(((1.0, c[0]), (0.52, c[1]))):
        fill(p, [(x + r * q * rr.uniform(0.9, 1.08) * math.cos(a), z + r * q * sq * rr.uniform(0.9, 1.08) * math.sin(a)) for a in np.linspace(ph, ph + 2 * math.pi, 10 if k == 0 else 8)[:-1]], slot, cc, y - 0.004 * k)


@piece
def wall_a():
    """ช่วงอุโมงค์ท่อ: ซี่คอนกรีต กระเบื้องตลาดเก่าหลุดร่อน ท่อใหญ่ สายไฟหลอดเปลือย"""
    p = Piece("wall_a", **WALL)
    r = p.rng
    curb(p, moss=((-1.5, -0.3), (0.9, 1.5)))
    ribs(p)
    p.rect(-BX, BX, 0.38, TIDE, ALG, c=0.45)
    p.poly([(-BX, 0, TIDE), (BX, 0, TIDE), (BX, 0, 3.28), (-BX, 0, 3.28)], CON)
    halo(p, 0.62, 2.72, 0.62)
    miss = {(0, 5), (1, 5), (2, 5), (1, 4), (3, 5), (2, 4), (6, 5), (7, 5), (6, 0), (3, 1), (4, 0), (7, 2), (2, 3)}
    tiles(p, -1.58, 0.44, 10, 6, 0.316, 0.022, lambda i, k: ALG if k < 2 or (k == 2 and i in (0, 1, 4, 5, 8)) else (TILEW if (i * 7 + k * 5) % 11 in (0, 4) else TILE), miss=miss, c=(0.78, 1.0))
    crack(p, [(-1.18, 3.28), (-1.02, 2.95), (-0.74, 2.74), (-0.78, 2.42), (-0.52, 2.2), (-0.56, 1.98)], 0.055, GAP)
    crack(p, [(-0.74, 2.74), (-0.42, 2.62), (-0.30, 2.46)], 0.03, GAP)
    # ท่อลงราง
    x = 1.36
    p.lathe([(0.095, 0.33), (0.095, 1.9), (0.095, 4.12)], PIPE, 6, (x, -0.17, 0), caps=(False, False), arc=0.5, ph=180, angle=80)
    for z in (0.44, 2.0):
        p.lathe([(0.095, z - 0.05), (0.135, z - 0.05), (0.135, z + 0.05), (0.095, z + 0.05)], RUST, 6, (x, -0.17, 0), caps=(False, False), arc=0.5, ph=180, angle=30)
    p.hpipe([-2, 0, 2], PY, PZ, PR, PIPE, collars=(-0.9,), cslot=RUST)
    upper(p)
    wire(p, bulbs=(0.62,), dead=(-0.7,))
    return p


@piece
def wall_b():
    """แผงลอยที่ถูกดูดฝังเข้าไปในผนังท่อ: เคาน์เตอร์เอียง ผ้าใบลายขาด หลอดไฟยังติด ป้ายซีดตัวอักษรสมมุติ"""
    p = Piece("wall_b", **WALL)
    r = p.rng
    curb(p, X=(-2, 0.3, 2), moss=((0.7, 1.5),))
    ribs(p)
    x0, x1, zt, D = -1.44, 1.44, 3.0, 0.95
    p.wall(-BX, BX, 0.38, 3.28, COND, holes=[(x0, x1, 0.3, zt)])
    lit = lambda x, y, z: 0.022 + 0.20 * math.exp(-((x + 0.45) ** 2 + (z - 2.24) ** 2) / 0.42) + 0.15 * math.exp(-((x - 0.74) ** 2 + (z - 2.12) ** 2) / 0.34)  # noqa: E731
    p.grid(np.linspace(x0, x1, 6), (0.4, 1.4, 2.0, 2.5, zt), GOD, D, lit)
    p.poly([(x0, 0, 0.4), (x0, D, 0.4), (x0, D, zt), (x0, 0, zt)], GOD, [0.02, 0.03, 0.09, 0.03])
    p.poly([(x1, D, 0.4), (x1, 0, 0.4), (x1, 0, zt), (x1, D, zt)], GOD, [0.03, 0.02, 0.03, 0.09])
    p.flat(x0, x1, 0.0, D, 0.40, WOODD, 0.5)
    # ชั้นหลังร้าน + เงาขวดโหล
    for z, xa, xb, tilt in ((1.62, -1.40, 0.35, -2.5), (2.18, -0.1, 1.40, 3)):
        with p.at((xa + xb) / 2, 0, z, ry=tilt):
            w = (xb - xa) / 2
            p.box(-w, w, 0.70, D - 0.02, -0.04, 0, WOODD, skip="blrd", c=1.4)
            n = int(w * 2 / 0.27)
            for i in range(n):
                if r.random() < 0.2:
                    continue
                x, h, k = -w + 0.16 + i * 0.27, r.uniform(0.20, 0.38), r.uniform(0.055, 0.095)
                fill(p, [(x - k, 0), (x + k, 0), (x + k, h * 0.62), (x + k * 0.35, h * 0.78), (x + k * 0.35, h), (x - k * 0.35, h), (x - k * 0.35, h * 0.78), (x - k, h * 0.62)] if i % 2 else [(x - k * 1.2, 0), (x + k * 1.2, 0), (x + k, h * 0.7), (x - k, h * 0.7)], (GLAZE, RUB, AWB, WOODD)[i % 4], 1.0, 0.78)
    # เคาน์เตอร์เอียง + ผ้าลายห้อย
    with p.at(0.05, 0, 0.40, ry=-3.2):
        p.box(-1.42, 1.36, -0.20, 0.42, -0.08, 0.66, WOOD, skip="bdlr", c=0.95, cb=0.55, t=WOODD)
        for x in (-0.95, -0.35, 0.30, 0.92):
            p.rect(x - 0.014, x + 0.014, 0.0, 0.62, GAP, -0.206, 0.8)
        for i in range(5):
            a = -1.36 + i * 0.27
            zz = 0.20 + (0.07, -0.05, 0.10, -0.02, 0.14)[i]
            p.poly([(a, -0.225, zz), (a + 0.135, -0.228, zz - 0.09), (a + 0.27, -0.225, zz), (a + 0.27, -0.215, 0.67), (a, -0.215, 0.67)], AWR if i % 2 == 0 else AWC, [0.6, 0.5, 0.6, 0.95, 0.95])
        # หม้อ + โถ + ลัง
        p.lathe([(0.21, 0.66), (0.23, 0.94), (0.24, 0.95), (0.05, 1.02)], STEEL, 7, (0.62, 0.05, 0), caps=(False, True), angle=35)
        for x, h, k, s in ((-0.62, 0.30, 0.09, GLAZE), (-0.40, 0.22, 0.075, AWB)):
            p.lathe([(k, 0.66), (k * 1.1, 0.66 + h * 0.7), (k * 0.6, 0.66 + h)], s, 5, (x, 0.02, 0), caps=(False, True), angle=35)
        p.box(-1.28, -0.84, -0.10, 0.26, 0.66, 0.88, WOOD, skip="db", c=0.9, t=RUB)
    # หลอดไฟในร้าน
    for x, z in ((-0.45, 2.24), (0.74, 2.12)):
        p.tube([(x, 0.30, zt), (x, 0.30, z + 0.10)], 0.012, RUB, 3)
        octa(p, x, 0.30, z, 0.085, GB, 1.0, 1.25)
        p.glow(x, 0.10, z - 0.1, L_BULB, 2.4, 1.0)
    # ผ้าใบลายขาดวิ่น
    n, X = 7, np.linspace(-1.55, 1.55, 8)
    tear = (0.0, 0.10, -0.06, 0.34, 0.05, -0.04, 0.16)
    for i in range(n):
        a, b, zf = X[i], X[i + 1], 2.50 + tear[i]
        yf = -0.06 - 0.285 * (3.24 - zf) / 0.74
        s = AWR if i % 2 == 0 else AWC
        p.poly([(a, yf, zf), (b, yf, zf + (0.05 if i % 2 else -0.04)), (b, -0.05, 3.24), (a, -0.05, 3.24)], s, [1, 1, 0.75, 0.75])
        p.poly([(a, yf, zf), ((a + b) / 2 + r.uniform(-0.05, 0.05), yf + 0.01, zf - r.uniform(0.10, 0.24)), (b, yf, zf + (0.05 if i % 2 else -0.04))], s, 0.72)
    p.poly([(1.55, 0, 3.22), (1.55, -0.30, 2.62), (-1.55, -0.30, 2.62), (-1.55, 0, 3.22)], AWR, 0.35)
    # ป้ายซีดเอียง
    p.hpipe([-2, 2], PY, PZ, PR, PIPE)
    p.profile(BAND, [-BX, BX], [COND, CONL, CON])
    p.profile(UPPER, [-BX, BX], COND)
    with p.at(-0.06, -0.30, 3.66, ry=2.6):
        fill(p, [(-1.18, -0.29), (0.80, -0.29), (1.18, -0.20), (1.18, 0.29), (-0.96, 0.29), (-1.18, 0.14)], AWC, 0.95, -0.035)
        p.prism([(-1.18, -0.29), (0.80, -0.29), (1.18, -0.20), (1.18, 0.29), (-0.96, 0.29), (-1.18, 0.14)], -0.035, 0.02, IRON, front=False, skip=(3, 4))
        for k, x, cc in ((0, -0.76, 1.0), (4, -0.24, 0.8), (1, 0.28, 1.0), (3, 0.78, 0.7)):
            glyph(p, k, x, 0.0, 0.40, TILER, -0.040, 0.15, cc)
        drip(p, 0.52, 0.29, 0.20, 0.44, COND, -0.044, 1.0)
        drip(p, -0.52, 0.29, 0.12, 0.30, COND, -0.044, 0.9)
    wire(p, sag=0.10, n=4)
    return p


@piece
def wall_c():
    """ปากท่อระบายน้ำยักษ์ ลูกกรงหัก น้ำเขียวไหลเป็นม่านลงราง"""
    p = Piece("wall_c", **WALL)
    curb(p, X=(-2, 2))
    ribs(p)
    n, R, R1, cz, D = 12, 1.02, 1.32, 2.28, 0.95
    A = [math.radians(-90 + 360 * k / n) for k in range(n + 1)]

    def C(q, k, y):
        return (q * math.cos(A[k]), y, cz + q * math.sin(A[k]))
    h = n // 2                                                                    # ผนังเจาะรูกลม สองซีก
    p.poly([(0, 0, 0.38), (BX, 0, 0.38), (BX, 0, 3.62), (0, 0, 3.62)] + [C(R1, k, 0) for k in range(h, -1, -1)], COND, 0.95)
    p.poly([(0, 0, 3.62), (-BX, 0, 3.62), (-BX, 0, 0.38), (0, 0, 0.38)] + [C(R1, k, 0) for k in range(n, h - 1, -1)], COND, 0.95)
    for k in range(n):
        low = math.sin((A[k] + A[k + 1]) / 2) < -0.55
        p.poly([C(R, k + 1, -0.29), C(R, k, -0.29), C(R1, k, -0.27), C(R1, k + 1, -0.27)], ALG if low else CON if k % 2 else CONL, 1.0 if low else 0.85)
        if not low:
            p.poly([C(R1, k, 0), C(R1, k + 1, 0), C(R1, k + 1, -0.27), C(R1, k, -0.27)], COND, 0.9)
        p.poly([C(R, k, -0.29), C(R, k + 1, -0.29), C(R, k + 1, D), C(R, k, D)], GGD, [0.03, 0.03, 0.15, 0.15])
    p.poly([C(R, k, D) for k in range(n)], GGD, 0.17)
    fill(p, circle(0.05, cz - 0.05, 0.56, 8, 0.3), GGD, 0.38, D - 0.02)
    # ลูกกรงหัก
    for x, za, zb, bend in ((-0.66, -1, 1, 0), (-0.33, -1, 1, 0), (0.0, 0.25, 1, 0.16), (0.33, -1, -0.35, -0.2), (0.66, -1, 1, 0)):
        e = math.sqrt(R * R - x * x)
        P = [(x, -0.16, cz + za * e), (x, -0.16, cz + zb * e)]
        if bend > 0:
            P = [(x + bend, -0.30, cz + 0.16), (x, -0.16, cz + 0.42), (x, -0.16, cz + e)]
        elif bend < 0:
            P = [(x, -0.16, cz - e), (x, -0.16, cz - 0.55), (x + bend, -0.28, cz - 0.28)]
        p.tube(P, 0.036, RUST, 4, c=0.9)
    p.tube([(-0.93, -0.19, cz + 0.42), (0.93, -0.19, cz + 0.42)], 0.036, RUST, 4, c=0.9)
    # ม่านน้ำ
    lip = cz - R + 0.12
    path = [(0.60, lip + 0.04, 0.62), (-0.27, lip, 0.60), (-0.335, lip - 0.20, 0.54), (-0.345, 0.02, 0.70)]
    cols = (-1, -0.55, -0.18, 0.30, 0.66, 1)
    for i in range(len(path) - 1):
        (ya, za, wa), (yb, zb, wb) = path[i], path[i + 1]
        t0, t1 = ((0.45, 0.85), (1.15, 0.95), (0.9, 0.7))[i]
        for k in range(len(cols) - 1):
            a, b, q = cols[k], cols[k + 1], (0.27, 0.15, 0.24, 0.13, 0.22)[k]
            p.poly([(a * wb, yb, zb), (b * wb, yb, zb), (b * wa, ya, za), (a * wa, ya, za)], GW, [q * t1, q * t1, q * t0, q * t0])
    for x, z0, z1, w in ((-0.40, lip - 0.02, 0.55, 0.055), (-0.10, lip - 0.10, 0.22, 0.06), (0.24, lip, 0.70, 0.045), (0.47, lip - 0.2, 0.16, 0.05)):
        p.poly([(x, -0.350, z1), (x + w / 2, -0.349, (z0 + z1) / 2), (x, -0.341, z0), (x - w / 2, -0.349, (z0 + z1) / 2)], GP, 0.45)
    for x, q in ((-0.58, 0.14), (-0.20, 0.19), (0.22, 0.17), (0.60, 0.15)):           # ฟองที่โคน
        p.lathe([(q, 0.0), (q * 0.7, q * 0.6), (0, q * 0.85)], GP, 5, (x, -0.35 + q * 0.55, 0), caps=(False, False), angle=20, c=[0.14, 0.30, 0.45], sq=(1.25, 0.55))
    drip(p, -1.18, cz - 0.30, 0.24, 1.0, MOSS, -0.29, 0.8, 0.4)
    drip(p, 1.14, cz - 0.45, 0.28, 0.75, MOSS, -0.29, 0.8, 0.4)
    p.glow(0, -0.6, 2.0, L_SICK, 2.6, 0.9)
    p.glow(0, -0.9, 0.7, L_SICK, 1.8, 0.7)
    p.hpipe([-2, 2], PY, PZ, PR, PIPE)
    p.profile([(-0.14, 3.40), (-0.14, 3.70), (0.0, 3.80)], [-BX, BX], [CONL, CON])
    p.profile(UPPER, [-BX, BX], COND)
    wire(p, dead=(-1.25,), n=4)
    return p


@piece
def corner():
    """เสามุมลบเหลี่ยม: ฐาน แถบคาด ท่อดิ่งแนบทุกเหลี่ยม"""
    p = Piece("corner", budget=300, amb=WALL["amb"], aod=0.8, aok=0.92, fade=FADE)
    prof = [(0.0, 0.64, 0.20, COND), (0.30, 0.64, 0.20, CONL), (0.38, 0.58, 0.20, ALG), (TIDE, 0.58, 0.20, CON), (3.24, 0.58, 0.20, COND), (3.34, 0.66, 0.22, CONL), (3.72, 0.66, 0.22, CON), (3.82, 0.58, 0.20, COND), (5.2, 0.58, 0.20, COND), (7.6, 0.58, 0.20, COND)]
    for (z0, h0, k0, s), (z1, h1, k1, _) in zip(prof, prof[1:]):
        p.loft([[(x, y, z0) for x, y in chamfer(-h0, h0, -h0, h0, k0)], [(x, y, z1) for x, y in chamfer(-h1, h1, -h1, h1, k1)]], s, angle=20)
    for a in range(4):
        with p.at(rz=45 + 90 * a):
            d = 0.665
            p.lathe([(0.10, 0.30), (0.10, 2.4), (0.10, 6.6)], PIPE, 4, (0, -d, 0), caps=(False, False), arc=0.5, ph=180, angle=80)
            z = (0.9, 2.1, 1.6, 2.5)[a]
            p.lathe([(0.145, z - 0.06), (0.145, z + 0.05), (0.10, z + 0.06)], RUST, 4, (0, -d, 0), caps=(False, False), arc=0.5, ph=180, angle=30)
    return p


if __name__ == "__main__":
    run(NAME, ROWS, REG)
