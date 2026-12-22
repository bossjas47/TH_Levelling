"""ชุดดันเจียน `kit_E` ตลาดหลังฝน: ตลาดนัดกลางคืนที่จมลงท่อระบายน้ำ

รัน:  blender -b --factory-startup -P art/kits/kit_E.py      (ลองงานบางชิ้น: ดูหัวไฟล์ kit_common.py)
ผลลัพธ์: art/out/kit_E.glb -> public/models/kit_E.glb · art/blend/kit_E.blend · art/meta/kit_E.json
ชิ้นงานและงบอยู่ใน art/README.md ข้อ 4   ตัวอักษรบนป้ายทุกตัวคิดขึ้นเอง ไม่มีข้อความจริง
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_common import (Piece, arcpts, bez, cable, canopy, ccw, chamfer, chunk, circle, crack, crate, drip, fill, floor, glyph, inset, jag, light_disc, np,  # noqa: E402,F401
                        octa, panel, ring, run, sector, slab, stool, stroke, tideline, tiles, unit, wheel)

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


def puddle(p, x, y, r, sq=0.60, rz=0.0, z=0.004, c=1.0, dz=0.003):
    """แอ่งน้ำนิ่ง (ช่องเรืองแสงหรี่ จึงดูเป็นน้ำสะท้อนไฟเท่ากันทุกที่): คราบเปียก ผิวน้ำ เสี้ยวสะท้อนที่ขอบไกลกับขอบใกล้ (~34 tris)"""
    q = p.rng
    n = 12
    k = [1.0 + 0.10 * math.sin(2 * math.pi * i / n * 2 + q.uniform(0, 6)) + q.uniform(-0.05, 0.05) for i in range(n)]
    P = lambda i, s, dy=0.0: (r * s * k[i % n] * math.cos(2 * math.pi * i / n), r * sq * s * k[i % n] * math.sin(2 * math.pi * i / n) + dy)          # noqa: E731
    with floor(p, z, x, y, rz):
        fill(p, [P(i, 1.13, -0.012) for i in range(n)], COND, 0.72)
        fill(p, [P(i, 1.0) for i in range(n)], GW, [c * (0.030 + 0.030 * max(0.0, math.sin(2 * math.pi * i / n))) for i in range(n)], -dz)
        for i0, i1, w, cc in ((1, 5, 0.18, 0.19), (8, 10, 0.12, 0.10)):
            m = i1 - i0
            for j in range(m):
                w0, w1 = w * math.sin(math.pi * j / m), w * math.sin(math.pi * (j + 1) / m)
                o = [P(i0 + j, 0.93), P(i0 + j + 1, 0.93), P(i0 + j + 1, 0.93 - w1), P(i0 + j, 0.93 - w0)]
                o = [o[t] for t in range(4) if not (t == 3 and j == 0) and not (t == 2 and j == m - 1)]
                fill(p, o, GW, cc * c, -2 * dz)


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
        crack(p, [(1.97, -0.62), (1.62, -0.98), (1.5, -1.4), (1.18, -1.62)], 0.035, GAP, 0)
        fill(p, [(-1.66, -1.3), (-1.42, -1.38), (-1.36, -1.2), (-1.6, -1.12)], AWC, 0.36)
    return p


@piece
def floor_b():
    """พื้นตลาดเก่า: กระเบื้องสลับสีแตกหาย + ตะแกรงระบายน้ำ"""
    p = Piece("floor_b", **FLOOR)
    base(p)
    slab(p, [(-2, -2), (-0.9, -2), (-0.9, 0.5), (-2, 0.5)], CON, c=0.80, **SLAB)
    slab(p, [(-2, 0.5), (-0.9, 0.5), (0.3, 0.5), (0.62, 1.0), (0.45, 2), (-2, 2)], CON, c=0.94, **SLAB)
    slab(p, [(0.62, 1.0), (2, 0.82), (2, 2), (0.45, 2)], CON, c=0.72, **SLAB)
    p.poly([(x, y, -0.02) for x, y in ((-0.88, -1.98), (1.98, -1.98), (1.98, 0.80), (0.62, 0.98), (0.3, 0.48), (-0.88, 0.48))], COND, 0.62)
    miss = {(0, 4), (1, 4), (2, 4), (5, 0), (4, 2), (5, 3), (3, 3), (0, 2), (4, 4)}
    with floor(p):
        tiles(p, -0.87, -1.98, 6, 5, 0.476, 0.028, lambda i, k: TILER if (i + k) % 2 else TILE, y=0.0, miss=miss, c=(0.44, 0.56))
        with p.at(1.24, 0, 1.44, ry=0):                                          # ตะแกรง
            p.rect(-0.54, 0.54, -0.30, 0.30, RUST, -0.003, 0.72)
            p.rect(-0.47, 0.47, -0.23, 0.23, GAP, -0.006, 0.8)
            for i in range(5):
                p.rect(-0.40 + i * 0.176, -0.31 + i * 0.176, -0.23, 0.23, IRON, -0.009, 1.3)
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
UPPER = [(0.0, 3.76), (-0.05, 5.40), (-0.30, H)]
RX, BX, RY = 1.74, 1.58, -0.25                         # ซี่อุโมงค์ที่รอยต่อ: ขอบหน้า ขอบที่ชนผนัง ความนูน
FX, LX = BX - 0.04, 1.69                               # โคนซี่ (หลังผิวผนัง) กับปลายบัว ต้องเหลื่อมเข้าหากัน ไม่งั้นเห็นทะลุเป็นเส้น
PY, PZ, PR = -0.145, 4.28, 0.185                       # ท่อใหญ่แนวนอน ผ่านทุกผนังที่ระดับเดียวกัน
WY, WZ = -0.285, 3.02                                  # สายไฟที่รอยต่อ
FADE = [(0, 1.0), (2.4, 1.0), (3.4, 0.62), (4.6, 0.30), (6.0, 0.10), (7.2, 0.028)]


def ribs(p, low=ALG):
    """ซี่คอนกรีตครึ่งซีกที่ขอบซ้ายขวา ต่อกับผนังข้าง ๆ กลายเป็นซี่อุโมงค์เต็มซี่ และซ่อนรอยต่อ"""
    Z = [(0.30, RY, 0.05), (TIDE, RY, 0.05), (3.3, RY, 0.05), (5.4, -0.27, 0.0), (H, -0.33, -0.25)]        # โคนซี่ฝังหลังผิวผนัง 5 ซม. ไม่เห็นรอยแตก
    for sg in (-1, 1):
        with p.at(mx=sg < 0):
            for (z0, y0, b0), (z1, y1, b1), sl in zip(Z, Z[1:], (low, CON, COND, COND)):
                p.poly([(RX, y0, z0), (2, y0, z0), (2, y1, z1), (RX, y1, z1)], sl)
                p.poly([(FX, b0, z0), (RX, y0, z0), (RX, y1, z1), (FX, b1, z1)], sl, 0.92)


def plain_bay(p, cx):
    """ผนังเปล่า 1 ช่วง ใช้คำนวณแสงที่ขอบรอยต่อ"""
    with p.at(cx):
        p.profile(CURB, [-2, 2], CON)
        p.profile([(0.0, 0.40)] + BAND + UPPER[1:], [-LX, LX], CON)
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


def upper(p, X=(-LX, 0, LX)):
    p.profile(BAND, [-LX, -0.4, 0.8, LX], [COND, CONL, CON])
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


def halo(p, x, z, r, **k):
    """วงแสงหลอดส้มบนผนัง"""
    light_disc(p, x, z, r, GOD, **k)


@piece
def wall_a():
    """ช่วงอุโมงค์ท่อ: ซี่คอนกรีต กระเบื้องตลาดเก่าหลุดร่อน ท่อใหญ่ สายไฟหลอดเปลือย"""
    p = Piece("wall_a", **WALL)
    r = p.rng
    curb(p, moss=((-1.5, -0.3), (0.9, 1.5)))
    ribs(p)
    p.rect(-BX, BX, 0.38, TIDE, ALG, c=0.45)
    p.poly([(-BX, 0, TIDE), (BX, 0, TIDE), (BX, 0, 3.30), (-BX, 0, 3.30)], CON)
    halo(p, 0.62, 2.70, 0.74)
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
    p.wall(-BX, BX, 0.38, 3.30, COND, holes=[(x0, x1, 0.3, zt)])
    lit = lambda x, y, z: 0.022 + 0.20 * math.exp(-((x + 0.45) ** 2 + (z - 2.24) ** 2) / 0.42) + 0.15 * math.exp(-((x - 0.74) ** 2 + (z - 2.12) ** 2) / 0.34)  # noqa: E731
    p.grid(np.linspace(x0, x1, 6), (0.4, 1.4, 2.0, 2.5, zt), GOD, D, lit)
    p.poly([(x0, 0, 0.4), (x0, D, 0.4), (x0, D, zt), (x0, 0, zt)], GOD, [0.02, 0.03, 0.09, 0.03])
    p.poly([(x1, D, 0.4), (x1, 0, 0.4), (x1, 0, zt), (x1, D, zt)], GOD, [0.03, 0.02, 0.03, 0.09])
    p.flat(x0, x1, 0.0, D, 0.40, WOODD, 0.5)
    p.poly([(x0, D, zt), (x1, D, zt), (x1, 0, zt), (x0, 0, zt)], GOD, [0.05, 0.05, 0.02, 0.02])      # เพดานซุ้มร้าน: กล้องต่ำเงยขึ้นต้องไม่เห็นฟ้า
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
        p.lathe([(0.21, 0.66), (0.23, 0.94), (0.24, 0.95), (0.05, 1.02)], STEEL, 6, (0.62, 0.05, 0), caps=(False, True), angle=35)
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
        yf = max(-0.348, -0.06 - 0.285 * (3.24 - zf) / 0.74)                        # ยื่นเข้าห้องไม่เกิน 0.35
        s = AWR if i % 2 == 0 else AWC
        p.poly([(a, yf, zf), (b, yf, zf + (0.05 if i % 2 else -0.04)), (b, -0.05, 3.24), (a, -0.05, 3.24)], s, [1, 1, 0.75, 0.75])
        p.poly([(a, yf, zf), ((a + b) / 2 + r.uniform(-0.05, 0.05), yf + 0.01, zf - r.uniform(0.10, 0.24)), (b, yf, zf + (0.05 if i % 2 else -0.04))], s, 0.72)
    p.poly([(1.55, 0, 3.22), (1.55, -0.30, 2.62), (-1.55, -0.30, 2.62), (-1.55, 0, 3.22)], AWR, 0.35)
    # ป้ายซีดเอียง
    p.hpipe([-2, 2], PY, PZ, PR, PIPE)
    p.profile(BAND, [-LX, LX], [COND, CONL, CON])
    p.profile(UPPER, [-LX, LX], COND)
    with p.at(-0.06, -0.30, 3.66, ry=2.6):
        fill(p, [(-1.18, -0.29), (0.80, -0.29), (1.18, -0.20), (1.18, 0.29), (-0.96, 0.29), (-1.18, 0.14)], AWC, 0.78, -0.035)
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
    p.poly([(0, 0, 0.38), (BX, 0, 0.38), (BX, 0, 3.84), (0, 0, 3.84)] + [C(R1, k, 0) for k in range(h, -1, -1)], COND, 0.95)
    p.poly([(0, 0, 3.84), (-BX, 0, 3.84), (-BX, 0, 0.38), (0, 0, 0.38)] + [C(R1, k, 0) for k in range(n, h - 1, -1)], COND, 0.95)
    for k in range(n):
        low = math.sin((A[k] + A[k + 1]) / 2) < -0.55
        p.poly([C(R, k + 1, -0.29), C(R, k, -0.29), C(R1, k, -0.27), C(R1, k + 1, -0.27)], ALG if low else CON if k % 2 else CONL, 1.0 if low else 0.85)
        p.poly([C(R1, k, 0), C(R1, k + 1, 0), C(R1, k + 1, -0.27), C(R1, k, -0.27)], ALG if low else COND, 0.6 if low else 0.9)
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
    for x, w, h_ in ((-0.55, 0.30, 0.16), (-0.27, 0.34, 0.24), (0.06, 0.32, 0.18), (0.36, 0.34, 0.26), (0.62, 0.22, 0.14)):       # ฟองที่โคน
        p.poly([(x - w / 2, -0.3500, 0.0), (x + w / 2, -0.3500, 0.0), (x + w * 0.12, -0.3495, h_)], GP, [0.34, 0.34, 0.16])
    drip(p, -1.18, cz - 0.30, 0.24, 1.0, MOSS, -0.29, 0.8, 0.4)
    drip(p, 1.14, cz - 0.45, 0.28, 0.75, MOSS, -0.29, 0.8, 0.4)
    p.glow(0, -0.6, 2.0, L_SICK, 2.6, 0.9)
    p.glow(0, -0.9, 0.7, L_SICK, 1.8, 0.7)
    p.hpipe([-2, 2], PY, PZ, PR, PIPE)
    p.profile([(-0.14, 3.40), (-0.14, 3.70), (0.0, 3.80)], [-LX, LX], [CONL, CON])
    p.profile(UPPER, [-LX, LX], COND)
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


# ================================================================ เสากลางห้อง
PILLAR = dict(budget=500, amb=(0.50, 0.50, 0.54), aod=0.8, aok=0.9, fade=FADE)


def octo(r, z, ph=22.5, n=8):
    return [(r * math.cos(math.radians(ph) + 2 * math.pi * i / n), r * math.sin(math.radians(ph) + 2 * math.pi * i / n), z) for i in range(n)]


def shaft(p, prof, n=8, ph=22.5, angle=20):
    """เสาหลายเหลี่ยม prof = [(รัศมี, สูง, ช่องสีของช่วงถัดไป), ...]"""
    for (r0, z0, s), (r1, z1, _) in zip(prof, prof[1:]):
        p.loft([octo(r0, z0, ph, n), octo(r1, z1, ph, n)], s, angle=angle)


@piece
def pillar_a():
    """เสาตลาด: กระเบื้องโคนเสา ผ้าใบลายกางรอบ ป้ายไม้สามด้าน สายหลอดไฟพันเสา"""
    p = Piece("pillar_a", r=1.05, **PILLAR)
    r = p.rng
    shaft(p, [(1.06, 0.0, COND), (1.06, 0.34, CONL), (0.98, 0.42, CON), (0.70, 0.44, ALG), (0.68, 1.45, CON), (0.68, 3.30, COND), (0.80, 3.42, CON), (0.80, 3.78, CONL), (0.68, 3.90, COND), (0.68, 5.2, COND), (0.66, 7.4, COND)])
    w = 2 * 0.70 * math.sin(math.radians(22.5))
    for i in range(8):
        with p.at(rz=45 * i):
            with p.at(0, -0.70 * math.cos(math.radians(22.5)), 0):
                miss = {(r.randrange(2), 2)} if i % 2 else {(0, 1), (1, 2)} if i == 4 else set()
                tiles(p, -w / 2 + 0.01, 0.50, 2, 3, w / 2 - 0.01, 0.022, lambda a, b, i=i: ALG if b == 0 else (TILER if (a + b + i) % 5 == 0 else TILE), y=-0.022, miss=miss, c=(0.75, 1.0))
    # ผ้าใบรอบเสา
    n = 10
    P = lambda q, i, z: (q * math.cos(2 * math.pi * i / n), q * math.sin(2 * math.pi * i / n), z)          # noqa: E731
    for i in range(n):
        s, dz = AWR if i % 2 == 0 else AWC, (0.0, 0.05, -0.05, 0.16, 0.02)[i % 5]
        p.poly([P(1.10, i, 2.80 + dz), P(1.10, i + 1, 2.80 + dz), P(0.66, i + 1, 3.34), P(0.66, i, 3.34)], s, [1.0, 1.0, 0.75, 0.75])
        p.poly([P(1.10, i, 2.80 + dz), P(1.09, i + 0.5, 2.62 + dz), P(1.10, i + 1, 2.80 + dz)], s, 0.7, two=True)
        p.poly([P(1.09, i + 1, 2.79 + dz), P(1.09, i, 2.79 + dz), P(0.66, i, 3.30), P(0.66, i + 1, 3.30)], s, 0.4)
    # ป้าย
    for a, z, tl, k, wd, sl in ((0, 2.16, -4, 3, 0.52, AWC), (125, 1.98, 5, 7, 0.44, AWB), (232, 2.24, 3, 2, 0.48, AWC)):
        with p.at(rz=a):
            with p.at(0, -0.80, z, ry=tl):
                fill(p, [(-wd, -0.24), (wd * 0.8, -0.26), (wd, -0.10), (wd, 0.26), (-wd, 0.24)], sl, 0.72, -0.02)
                p.prism([(-wd, -0.24), (wd * 0.8, -0.26), (wd, -0.10), (wd, 0.26), (-wd, 0.24)], -0.02, 0.10, IRON, front=False, skip=(2,))
                glyph(p, k, -0.17, 0, 0.36, TILER if sl == AWC else TILEW, -0.026, 0.15, 0.9)
                if k == 3:
                    glyph(p, 5, 0.22, 0, 0.30, TILER, -0.026, 0.15, 0.7)
    # หลอดไฟห้อยชายผ้าใบ
    for i, on in ((1, 1), (3, 1), (5, 0), (6, 1), (9, 1)):
        x, y, z = P(0.87, i, 2.92)                                               # ชิดเสา: กล้องเฉียดเสาได้ถึง 1.27 ม. หลอดต้องไม่บังจอ
        p.tube([(x, y, z), (x, y, z - 0.33)], 0.010, RUB, 3)
        octa(p, x, y, z - 0.40, 0.054, GB if on else TILEW, 1.0 if on else 0.5, 1.3)
        if on:
            p.glow(x * 1.28, y * 1.28, z - 0.44, L_BULB, 2.0, 1.0)
    return p


@piece
def pillar_b():
    """ท่อดิ่งยักษ์: หน้าแปลน ท่อแยกหักศอก วาล์ว มาตรวัด รอยรั่วเรืองเขียว"""
    p = Piece("pillar_b", r=1.05, **PILLAR)
    shaft(p, [(1.06, 0.0, COND), (1.06, 0.42, CONL), (0.96, 0.50, CON), (0.60, 0.52, CON)])
    for z0, z1, s in ((0.50, 1.35, ALG), (1.35, 2.86, PIPE), (2.86, 5.3, PIPE), (5.3, 7.4, PIPE)):
        p.lathe([(0.60, z0), (0.60, z1)], s, 10, caps=(False, False), angle=50)
    for z in (0.52, 2.86, 5.3):
        p.lathe([(0.79, z - 0.10), (0.79, z + 0.10), (0.60, z + 0.12)], RUST, 10, caps=(False, False), angle=25)
    fy = -0.60 * math.cos(math.radians(18)) - 0.006                     # หน้าเหลี่ยมอยู่ทุก 36 องศา
    for i in range(10):
        with p.at(rz=36 * i):
            fill(p, [(-0.17, 2.18), (-0.02, 2.18), (0.17, 2.50), (0.02, 2.50)], RUSTL if i % 4 else AWC, 0.62, fy)
    # ท่อแยก
    p.tube([(0.5, 0.05, 1.72), (0.86, 0.05, 1.72), (0.93, 0.05, 1.62), (0.93, 0.05, 0.40)], 0.155, PIPE, 7, angle=60)
    p.lathe([(0.225, 0.0), (0.225, 0.09), (0.155, 0.10)], RUST, 7, (0.60, 0.05, 1.72), axis=(1, 0, 0), caps=(False, False), angle=25)
    # วาล์วด้านหน้า
    p.cyl((0, -0.55, 1.62), (0, -0.90, 1.62), 0.09, RUST, 6)
    with p.at(0, -0.93, 1.62):
        wheel(p, 0.36, 0.07, 9, TILER, 3, 0.05, 0.24, 1.15)
    # มาตรวัดด้านหลัง
    with p.at(rz=144):
        p.cyl((0, -0.56, 1.95), (0, -0.70, 1.95), 0.17, IRON, 8, (False, False), c=1.3)
        fill(p, circle(0, 1.95, 0.145, 8, 0.39), GGD, 0.40, -0.70)
        stroke(p, [(0.02, 1.90), (-0.07, 2.04)], 0.025, RUB, -0.705)
    # รอยรั่ว + เมือกเขียว
    with p.at(rz=-72):
        fill(p, [(-0.03, 2.10), (0.06, 1.88), (0.0, 1.62), (0.08, 1.42), (0.015, 1.22), (-0.06, 1.50), (-0.02, 1.70), (-0.09, 1.90)], GG, 0.75, fy - 0.004)
        drip(p, 0.0, 1.62, 0.30, 1.05, GGD, fy, 0.42, 0.20)
        p.glow(0, -1.05, 1.5, L_SICK, 1.7, 0.9)
    for a, z, L, k in ((36, 2.72, 0.8, 1), (108, 2.72, 1.2, 0.8), (216, 2.72, 0.6, 1), (288, 5.15, 1.4, 1)):
        with p.at(rz=a):
            drip(p, 0.04, z, 0.18, L, RUST, fy - 0.002, k, 0.6)
    return p


# ================================================================ ของวาง
PROP = dict(budget=350, amb=(0.56, 0.56, 0.60), aod=0.6, aok=0.9)


def bottle(p, x, y, z, h=0.28, r=0.045, slot=GLAZE, c=1.0):
    p.lathe([(r, 0), (r, h * 0.62), (r * 0.4, h * 0.78), (r * 0.4, h)], slot, 5, (x, y, z), caps=(False, True), angle=40, c=[0.7 * c, c, c, c])


@piece
def prop_a():
    """ลังตลาดซ้อนกองเอียง ผักเน่าขึ้นรา ขวดเปล่า (ทุบแตก)"""
    p = Piece("prop_a", box=[0.72, 0.50], breakable=True, **PROP)
    with p.at(-0.30, 0.02, 0, rz=6):
        crate(p, 0.78, 0.60, 0.42, WOOD, 3)
    with p.at(0.46, -0.05, 0, rz=-9):
        crate(p, 0.62, 0.54, 0.34, AWB, 2, fill_=WOODD)
        for x, y, q, s in ((-0.16, -0.10, 0.12, MOSS), (0.08, -0.12, 0.13, ALG), (-0.05, 0.12, 0.13, MOSS), (0.18, 0.08, 0.11, TILER)):
            octa(p, x, y, 0.35, q, s, 1.0, 0.75, 5)
    with p.at(-0.26, 0.04, 0.42, rz=-14):
        crate(p, 0.70, 0.52, 0.36, PLAS, 2, fill_=RUB)
        for i, (x, y) in enumerate(((-0.22, -0.12), (0.0, -0.13), (0.20, -0.10), (-0.10, 0.10), (0.14, 0.11))):
            bottle(p, x, y, 0.10, 0.42, 0.055, (GLAZE, AWB, GLAZE)[i % 3])
    with p.at(0.10, -0.52, 0.03, rz=70, rx=90):
        bottle(p, 0, 0, -0.14, 0.30, 0.05, AWB)
    p.poly([(0.32, -0.50, 0.012), (0.62, -0.56, 0.012), (0.66, -0.36, 0.012), (0.40, -0.34, 0.012)], AWC, 0.6)
    return p


@piece
def prop_b():
    """ชุดโต๊ะแผงลอย: โต๊ะพับขาหักปูผ้าลาย เก้าอี้พลาสติกซ้อนกองกับตัวที่ล้ม (ทุบแตก)"""
    p = Piece("prop_b", box=[0.95, 0.52], breakable=True, **PROP)
    r = p.rng
    with p.at(-0.10, 0.06, 0.50, ry=13, rz=-5):                                   # หน้าโต๊ะเอียง
        p.box(-0.66, 0.66, -0.36, 0.36, 0, 0.04, AWC, skip="d", c=0.75, cb=0.5)
        for i in range(3):
            p.flat(-0.66 + i * 0.44 + 0.02, -0.66 + i * 0.44 + 0.22, -0.36, 0.36, 0.044, AWR, 0.85)
        n = 6
        for i in range(n):                                                        # ชายผ้าห้อย
            a, b_ = -0.66 + 1.32 * i / n, -0.66 + 1.32 * (i + 1) / n
            z = -0.20 - r.uniform(0, 0.10)
            p.poly([(a, -0.375, z), ((a + b_) / 2, -0.385, z - 0.09), (b_, -0.375, z), (b_, -0.362, 0.04), (a, -0.362, 0.04)], AWR if i % 2 == 0 else AWC, [0.6, 0.5, 0.6, 0.9, 0.9])
        p.poly([(0.66, -0.36, 0.0), (0.66, -0.36, -0.22), (0.67, 0.0, -0.30), (0.66, 0.36, -0.20), (0.66, 0.36, 0.0)][::-1], AWR, 0.6, two=True)
        p.lathe([(0.07, 0.045), (0.13, 0.12), (0.12, 0.122), (0.06, 0.07)], TILEW, 7, (0.10, -0.12, 0), caps=(False, True), angle=30, c=[0.6, 0.95, 0.7, 0.4])
        bottle(p, -0.34, 0.08, 0.04, 0.30, 0.05, GLAZE)
        bottle(p, -0.20, 0.16, 0.04, 0.24, 0.045, AWB)
    for x, y, u, w, z in ((-0.64, -0.24, 0.0, -0.06, 0.62), (-0.62, 0.34, 0.0, 0.06, 0.62), (0.42, -0.24, 0.30, -0.10, 0.36), (0.42, 0.28, 0.26, 0.10, 0.36)):
        p.tube([(x, y, z), (x + u, y + w, 0.0)], 0.022, IRON, 4, c=1.3)
    with p.at(0.80, 0.16, 0, rz=12):
        stool(p, PLAS, 0.165, 0.46, 4, 0.95)
    with p.at(0.70, -0.46, 0.165, rz=-35, rx=96):
        with p.at(0, 0, -0.20):
            stool(p, AWB, 0.16, 0.44, 1, 1.0)
    return p


def cartwheel(p, r, w=0.06, seg=9, c=1.0):
    """ล้อรถเข็นหันหน้า −Y ขอบยาง + ซี่"""
    o, i = circle(0, 0, r, seg, 0.3), circle(0, 0, r * 0.78, seg, 0.3)
    for k in range(seg):
        j = (k + 1) % seg
        p.poly([(o[k][0], -w, o[k][1]), (o[j][0], -w, o[j][1]), (i[j][0], -w, i[j][1]), (i[k][0], -w, i[k][1])], RUB, 1.5 * c)
        p.poly([(o[k][0], 0, o[k][1]), (o[j][0], 0, o[j][1]), (o[j][0], -w, o[j][1]), (o[k][0], -w, o[k][1])], RUB, c)
    for k in range(3):
        a = 0.4 + k * math.pi / 3
        stroke(p, [(-math.cos(a) * r * 0.8, -math.sin(a) * r * 0.8), (math.cos(a) * r * 0.8, math.sin(a) * r * 0.8)], r * 0.09, STEEL, -w * 0.6 - 0.002 * k, c=0.8 * c)


@piece
def prop_c():
    """รถเข็นขายของล้อหลุด หลังคาผ้าใบขาด ตู้กระจกไฟยังอุ่น"""
    p = Piece("prop_c", box=[1.10, 0.55], **PROP)
    r = p.rng
    with p.at(0, 0, 0.30, ry=6.5):
        p.box(-0.98, 0.98, -0.40, 0.40, 0.08, 0.72, AWB, skip="", c=0.95, cb=0.55, t=STEEL)
        with p.at(0, -0.405, 0):
            fill(p, [(-0.90, 0.14), (0.88, 0.14), (0.88, 0.64), (-0.90, 0.64)], AWC, 0.62)
            for k, x in ((4, -0.52), (7, 0.0), (0, 0.52)):
                glyph(p, k, x, 0.39, 0.36, TILER, -0.004, 0.14, 0.9)
            drip(p, 0.24, 0.64, 0.14, 0.40, COND, -0.007, 0.8)
        # ตู้กระจก
        p.box(-0.88, -0.02, -0.30, 0.30, 0.72, 1.16, GOD, skip="td", c=0.30, cb=0.16)
        for i, x in enumerate((-0.76, -0.60, -0.44, -0.28, -0.13)):
            h = r.uniform(0.16, 0.30)
            fill(p, [(x - 0.05, 0.74), (x + 0.05, 0.74), (x + 0.04, 0.74 + h), (x - 0.04, 0.74 + h)], (RUB, GLAZE, WOODD)[i % 3], 1.0, -0.306)
        p.box(-0.92, 0.02, -0.34, 0.34, 1.16, 1.21, WOODD, c=1.3)
        # หม้อ
        p.lathe([(0.17, 0.72), (0.19, 0.98), (0.20, 0.99), (0.04, 1.05)], STEEL, 7, (0.40, 0.02, 0), caps=(False, True), angle=35)
        # เสา + หลังคาลาย
        for x, y, z in ((-0.95, -0.38, 1.96), (0.95, -0.38, 1.60), (-0.95, 0.38, 2.04), (0.95, 0.38, 1.84)):
            p.tube([(x, y, 0.70), (x, y, z)], 0.022, IRON, 3, c=1.3)
        X = np.linspace(-1.08, 1.08, 7)
        zz = [2.00, 1.96, 1.80, 1.74, 1.78, 1.72, 1.58]
        for i in range(6):
            if i == 4:
                continue
            s = AWR if i % 2 == 0 else AWC
            q = [(X[i], -0.56, zz[i] - 0.06), (X[i + 1], -0.56, zz[i + 1] - 0.06), (X[i + 1], 0.46, zz[i + 1] + 0.14), (X[i], 0.46, zz[i] + 0.14)]
            p.poly(q, s, [1, 1, 0.85, 0.85])
            p.poly([(a, b, z - 0.012) for a, b, z in q[::-1]], s, 0.45)
            m = (np.asarray(q[0]) + q[1]) / 2
            p.poly([q[0], (m[0], m[1] - 0.01, m[2] - r.uniform(0.12, 0.24)), q[1]], s, 0.75, two=True)
    for x, y, a in ((-0.58, -0.44, 0),):
        with p.at(x, y, 0.33):
            cartwheel(p, 0.33)
    with p.at(0.98, -0.62, 0.05, rz=-20, rx=-82):
        cartwheel(p, 0.33)
    p.glow(-0.45, -0.75, 1.25, L_BULB, 1.7, 0.9)
    return p


@piece
def prop_d():
    """ถังแก๊ส เตาผัดกับกระทะ ลังถ่าน"""
    p = Piece("prop_d", box=[0.75, 0.42], **PROP)
    # ถังแก๊ส
    p.lathe([(0.17, 0.0), (0.24, 0.09), (0.25, 0.62), (0.15, 0.80), (0.07, 0.83), (0.06, 0.92)], GLAZE, 7, (-0.50, 0.02, 0), caps=(False, True), angle=40, fslots=[IRON, GLAZE, GLAZE, GLAZE, STEEL])
    p.lathe([(0.15, 0.86), (0.155, 0.99)], GLAZE, 5, (-0.50, 0.02, 0), caps=(False, False), arc=0.72, ph=60)
    p.lathe([(0.253, 0.30), (0.253, 0.42)], AWC, 7, (-0.50, 0.02, 0), caps=(False, False), c=0.62)
    p.tube([(-0.48, -0.03, 0.90), (-0.34, -0.22, 0.72), (-0.20, -0.30, 0.24), (0.0, -0.28, 0.05), (0.16, -0.16, 0.16)], 0.020, RUB, 4, c=1.6)
    # เตาถัง
    p.lathe([(0.26, 0.0), (0.30, 0.52), (0.33, 0.54), (0.33, 0.62), (0.24, 0.62), (0.18, 0.50)], RUST, 8, (0.32, 0.04, 0), caps=(False, False), angle=30, c=[0.6, 1, 1, 1.1, 0.8, 0.5])
    p.poly([(0.32 + 0.20 * math.cos(a), 0.04 + 0.20 * math.sin(a), 0.52) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], GOD, 0.6)
    with p.at(0.32, 0.04, 0):
        for a in (-30, 40):
            with p.at(rz=a):
                fill(p, [(-0.07, 0.12), (0.07, 0.12), (0.05, 0.28), (-0.05, 0.28)], GO, 0.55, -0.292)
    with p.at(0.36, 0.0, 0.72, rx=-14, ry=9):                                   # กระทะเอียง
        p.lathe([(0.12, -0.09), (0.28, -0.01), (0.36, 0.08), (0.342, 0.082), (0.16, -0.03)], STEEL, 8, caps=(True, True), angle=50, c=[0.5, 0.7, 1.0, 1.0, 0.4], fslots=[IRON, IRON, STEEL, IRON])
        p.tube([(0.34, 0, 0.08), (0.62, 0, 0.17)], 0.024, WOOD, 4, (False, True))
    chunk(p, 0.74, -0.24, 0, 0.13, 0.10, RUB, 5, c=(1.0, 1.7))
    chunk(p, 0.60, -0.36, 0, 0.09, 0.07, RUB, 5, c=(1.0, 1.7))
    p.glow(0.32, -0.5, 0.35, L_BULB, 0.9, 0.9)
    p.glow(0.32, 0.04, 0.70, L_BULB, 0.6, 0.8)
    return p


@piece
def prop_e():
    """กองของคลุมผ้าใบน้ำเงิน มัดเชือก กระสอบข้าง ๆ"""
    p = Piece("prop_e", box=[0.95, 0.60], **PROP)
    r = p.rng
    nx, ny = 6, 4
    X, Y = np.linspace(-0.95, 0.80, nx + 1), np.linspace(-0.58, 0.55, ny + 1)
    H_ = [[0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], [0.03, 0.72, 0.80, 0.72, 0.52, 0.55, 0.05], [0.05, 0.95, 1.04, 0.90, 0.62, 0.66, 0.06], [0.03, 0.80, 0.92, 0.80, 0.56, 0.58, 0.05], [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]]
    V = [[(X[i] + (0.05 * math.sin(i * 2.4 + j)), Y[j] + 0.06 * math.sin(i * 2.1), H_[j][i] + (r.uniform(-0.03, 0.03) if H_[j][i] > 0.2 else 0)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            q = [V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]]
            k = [0.55 if a[2] < 0.1 else 1.0 for a in q]
            tri = [(0, 1, 2), (0, 2, 3)] if (i + j) % 2 else [(0, 1, 3), (1, 2, 3)]
            for t in tri:
                p.poly([q[a] for a in t], TARP, [k[a] * (0.92 if (i + j) % 2 else 1.0) for a in t])
    # เชือกรัด
    for i in (2, 4):
        q = [tuple(np.asarray(V[j][i]) + (0.03, -0.02 if j < 2 else 0.02, 0.02)) for j in range(ny + 1)]
        p.tube(q, 0.016, AWC, 3, c=0.8)
    # กระสอบ
    p.lathe([(0.17, 0.0), (0.23, 0.12), (0.21, 0.36), (0.07, 0.46), (0.10, 0.55)], WOOD, 7, (0.98, -0.12, 0), caps=(False, True), angle=50, c=[0.6, 1.0, 1.1, 0.8, 1.1])
    p.lathe([(0.17, -0.19), (0.21, 0.0), (0.17, 0.19)], WOOD, 6, (0.86, -0.52, 0.15), axis=(0.9, 0.3, 0.1), caps=(True, True), angle=50, c=0.9)
    # ลังโผล่ชายผ้า
    with p.at(-0.62, -0.60, 0, rz=10):
        crate(p, 0.46, 0.30, 0.26, PLAS, 2)
    return p


@piece
def prop_f():
    """ป้ายไฟตกพื้นปักซากปูน ยังกะพริบเขียว เหล็กเส้นงอ"""
    p = Piece("prop_f", box=[1.05, 0.55], **PROP)
    for x, y, q, h, t in ((-0.70, 0.18, 0.42, 0.42, 8), (0.55, 0.22, 0.46, 0.50, -10), (0.02, 0.34, 0.40, 0.36, 4), (0.92, -0.22, 0.24, 0.22, 0), (-0.98, -0.18, 0.20, 0.18, 0), (-0.60, -0.40, 0.18, 0.13, 0)):
        chunk(p, x, y, 0, q, h, CON if q > 0.3 else COND, 6, tilt=t, top=CONL if q > 0.3 else CON)
    for P in ([(0.62, 0.24, 0.4), (0.72, 0.22, 0.85), (0.98, 0.10, 1.05)], [(0.42, 0.26, 0.4), (0.36, 0.30, 0.95), (0.18, 0.36, 1.18)], [(-0.80, 0.2, 0.3), (-0.98, 0.16, 0.72)]):
        p.tube(P, 0.018, RUST, 4, c=1.2)
    with p.at(-0.10, 0.0, 0.16, ry=-13, rx=-16):
        p.box(-0.80, 0.80, -0.09, 0.09, 0.0, 0.96, IRON, c=1.2, cb=0.7)
        fill(p, chamfer(-0.72, 0.72, 0.08, 0.88, 0.05), GGD, 0.10, -0.098)
        stroke(p, chamfer(-0.70, 0.70, 0.10, 0.86, 0.05), 0.035, GGD, -0.104, closed=True, c=0.55)
        glyph(p, 1, -0.34, 0.48, 0.56, GG, -0.106, 0.11, 0.95)
        glyph(p, 3, 0.32, 0.48, 0.56, GG, -0.106, 0.11, 0.28)
        p.glow(-0.3, -0.7, 0.5, L_SICK, 1.6, 1.0)
        p.tube([(0.70, 0.02, 0.96), (0.82, 0.05, 1.22), (0.70, 0.15, 1.36), (0.80, 0.25, 1.52)], 0.014, RUB, 3, c=1.4)
    return p


@piece
def prop_g():
    """ท่อซีเมนต์แตก เมือกเขียวไหลออกมากองพื้น"""
    p = Piece("prop_g", box=[1.0, 0.72], **PROP)
    n, R, R1 = 12, 0.52, 0.66
    with p.at(0.18, 0.10, 0.66, rz=-24):
        A = [2 * math.pi * k / n for k in range(n + 1)]
        C = lambda q, k, y: (q * math.cos(A[k]), y, q * math.sin(A[k]))          # noqa: E731
        for k in range(n):
            e0, e1 = (-0.62 + (0.22 if k in (2, 3, 4) else 0.0), -0.62 + (0.22 if k + 1 in (3, 4) else 0.10 if k + 1 in (2, 5) else 0.0))
            p.poly([C(R, k + 1, e1), C(R, k, e0), C(R1, k, e0), C(R1, k + 1, e1)], CONL, 0.9)
            p.poly([C(R1, k, 0.62), C(R1, k + 1, 0.62), C(R1, k + 1, e1), C(R1, k, e0)], CON if k % 3 else COND, 0.95)
            p.poly([C(R, k, e0), C(R, k + 1, e1), C(R, k + 1, 0.62), C(R, k, 0.62)], COND, [0.7, 0.7, 0.25, 0.25])
            p.poly([C(R, k, 0.62), C(R, k + 1, 0.62), C(R1, k + 1, 0.62), C(R1, k, 0.62)], CON, 0.8)
        # เมือกในท่อ
        p.poly([(-0.42, 0.55, -0.30), (-0.44, -0.55, -0.28), (0.44, -0.55, -0.28), (0.42, 0.55, -0.30)], GGD, [0.12, 0.45, 0.45, 0.12])
        crack(p, [(-0.30, 0.55), (-0.18, 0.62)], 0.02, GAP, -0.63)
        p.poly([(-0.44, -0.55, -0.28), (-0.36, -0.70, -0.50), (0.34, -0.72, -0.50), (0.44, -0.55, -0.28)], GGD, [0.55, 0.42, 0.42, 0.55])
        p.glow(0, -0.9, -0.25, L_SICK, 1.3, 1.0)
    with floor(p, 0.012, -0.12, -0.62, -24):
        fill(p, [(-0.62, -0.10), (-0.30, -0.24), (0.20, -0.20), (0.62, -0.05), (0.50, 0.20), (0.30, 0.34), (-0.34, 0.34), (-0.55, 0.14)], GGD, [0.20, 0.16, 0.16, 0.2, 0.3, 0.45, 0.45, 0.3])
        fill(p, [(-0.25, 0.02), (0.05, -0.08), (0.28, 0.05), (0.02, 0.12)], GG, 0.55, -0.005)
    chunk(p, -0.72, -0.10, 0, 0.26, 0.24, CON, 6, top=CONL)
    chunk(p, 0.92, -0.42, 0, 0.17, 0.15, COND, 5, top=CON)
    return p


def drum(p, slot, r=0.29, h=0.86, band=RUST, seg=8, lid=True, c=1.0):
    """ถังน้ำมัน 200 ลิตร สันรัดสองเส้น"""
    p.lathe([(r, 0.0), (r, h * 0.32), (r * 1.05, h * 0.345), (r, h * 0.37), (r, h * 0.66), (r * 1.05, h * 0.685), (r, h * 0.71), (r, h)], slot, seg, caps=(False, False), angle=35,
            c=[0.55 * c, 0.9 * c, 1.1 * c, 0.9 * c, 0.95 * c, 1.15 * c, 0.95 * c, c], fslots=[band, band, slot, slot, slot, slot, slot])
    if lid:
        p.poly([(r * 0.90 * math.cos(2 * math.pi * k / seg), r * 0.90 * math.sin(2 * math.pi * k / seg), h - 0.03) for k in range(seg)], band, 0.8)


@piece
def prop_h():
    """ถังน้ำมันสนิมสองใบกับโอ่งเคลือบ เมือกล้น (ทุบแตก)"""
    p = Piece("prop_h", box=[0.85, 0.48], breakable=True, **PROP)
    with p.at(-0.46, 0.06, 0, rz=10):
        drum(p, AWB, lid=False)
        p.poly([(0.27 * math.cos(2 * math.pi * k / 8), 0.27 * math.sin(2 * math.pi * k / 8), 0.80) for k in range(8)], GGD, 0.45)
        for a, L in ((-95, 0.42), (-60, 0.26)):
            with p.at(rz=a + 90):
                drip(p, 0, 0.86, 0.15, L, GGD, -0.296, 0.45, 0.25)
    with p.at(0.20, 0.10, 0.27, rz=-24, rx=90):
        with p.at(0, 0, -0.42):
            drum(p, RUST, 0.27, 0.80, RUSTL)
    # โอ่ง
    p.lathe([(0.15, 0.0), (0.27, 0.20), (0.28, 0.38), (0.17, 0.56), (0.20, 0.61), (0.15, 0.60)], GLAZE, 9, (0.68, -0.18, 0), caps=(False, True), angle=50, c=[0.6, 0.95, 1.0, 0.9, 1.1, 0.4])
    with floor(p, 0.010, -0.42, -0.36):
        fill(p, [(-0.24, -0.02), (-0.05, -0.12), (0.20, -0.05), (0.22, 0.10), (0.0, 0.16), (-0.20, 0.12)], GGD, 0.26)
    p.glow(-0.46, -0.1, 1.0, L_SICK, 0.9, 0.9)
    p.glow(-0.46, -0.6, 0.3, L_SICK, 0.9, 0.5)
    return p


# ================================================================ ดวงไฟ
LIGHT = dict(budget=250, amb=(0.56, 0.56, 0.60), aod=0.6, aok=0.85)


@piece
def light_a():
    """เสาไฟแผงลอยทำเอง: ถังสีเทปูน ท่อเหล็กดัด กะละมังคว่ำเป็นโคม หลอดส้ม สายโยงเข้าผนัง"""
    p = Piece("light_a", r=0.28, light={"color": "#ff7d33", "z": 2.35, "range": 9}, **LIGHT)
    p.lathe([(0.20, 0.0), (0.255, 0.38), (0.27, 0.41), (0.22, 0.37)], AWB, 7, caps=(False, True), angle=35, c=[0.55, 0.95, 1.1, 0.7], fslots=[AWB, AWB, CON])
    p.tube([(0, 0, 0.34), (0.05, 0.02, 1.45), (0.0, 0.0, 2.62), (0.0, -0.20, 2.82), (0.0, -0.42, 2.66)], 0.036, RUST, 4)
    p.lathe([(0.052, 0.97), (0.052, 1.07)], AWC, 4, (0.035, 0.012, 0), caps=(False, False), c=0.7, ph=45)
    with p.at(0.0, -0.43, 2.40, rx=-10):                                          # โคมกะละมัง
        p.lathe([(0.40, 0.0), (0.385, 0.035), (0.21, 0.19), (0.06, 0.24)], AWR, 8, caps=(False, True), angle=35, c=[1.0, 1.0, 0.85, 0.8], fslots=[AWC, AWR, AWR])
        p.poly([(0.385 * math.cos(a), 0.385 * math.sin(a), 0.004) for a in np.linspace(2 * math.pi, 0, 9)[:-1]], GOD, 0.75)
        p.lathe([(0.0, -0.13), (0.08, -0.06), (0.045, 0.05)], GB, 6, caps=(False, False), angle=80)
    with p.at(0.05, -0.05, 1.52, ry=5):                                           # ป้ายห้อย
        p.prism([(-0.25, -0.17), (0.21, -0.19), (0.25, 0.15), (-0.25, 0.17)], -0.025, 0.005, AWC, IRON, c=0.72, back=True)
        glyph(p, 6, 0.0, 0.0, 0.25, TILER, -0.031, 0.15, 0.9)
    cable(p, (0.0, -0.05, 2.74), (0.90, 0.50, 2.90), 0.20, 3, 0.013, RUB)
    p.box(0.20, 0.42, -0.24, -0.13, 0, 0.08, TILER, skip="d", c=0.95, cb=0.6)
    p.glow(0.0, -0.45, 2.22, L_BULB, 2.6, 1.0)
    p.glow(0.0, -0.8, 1.2, L_BULB, 1.8, 0.35)
    return p


@piece
def light_b():
    """ตู้ไฟป้ายตั้งพื้นเอียง: หน้าเรืองเขียวมีเครื่องหมายสมมุติ มุมแตกเห็นหลอด ลูกศรนีออนบนหัว"""
    p = Piece("light_b", box=[0.42, 0.24], light={"color": "#9dff8a", "z": 1.55, "range": 8}, **LIGHT)
    with p.at(rz=0, ry=-4):
        p.box(-0.38, 0.38, -0.22, 0.22, 0.05, 0.16, IRON, c=1.2, cb=0.6)
        for x in (-0.30, 0.30):
            p.box(x - 0.05, x + 0.05, -0.20, 0.20, 0.0, 0.06, RUB, skip="t")
        p.box(-0.36, 0.36, -0.13, 0.13, 0.16, 1.98, IRON, skip="d", c=1.25, cb=0.8)
        y = -0.134
        o = [(-0.30, 0.46), (-0.12, 0.40), (-0.08, 0.24), (0.30, 0.22), (0.30, 1.92), (-0.30, 1.92)]
        fill(p, o, GGD, [0.62, 0.70, 0.60, 0.55, 0.85, 0.85], y)
        fill(p, [(-0.23, 0.62), (0.23, 0.42), (0.23, 1.84), (-0.23, 1.84)], GG, [0.50, 0.45, 0.72, 0.72], y - 0.004)
        fill(p, [(-0.30, 0.22), (-0.09, 0.22), (-0.13, 0.39), (-0.30, 0.45)], RUB, 1.0, y - 0.001)      # มุมแตก
        p.rect(-0.25, -0.21, 0.23, 0.43, GP, y - 0.006, 0.9)
        for k, z in ((5, 1.48), (0, 0.90)):
            glyph(p, k, 0.0, z, 0.44, RUB, y - 0.009, 0.16)
        for x in (-0.40, 0.40):                                                   # หลอดข้างตู้
            p.box(x - 0.018, x + 0.018, -0.10, -0.064, 0.30, 1.86, GP if x < 0 else GGD, skip="", c=0.85 if x < 0 else 0.35)
        q = [(0.30, 2.02), (0.30, 2.40), (-0.14, 2.40)]
        for a, w, sl, cc in ((-0.02, 0.11, IRON, 1.2), (-0.045, 0.045, GG, 0.95)):
            stroke(p, q, w, sl, a, c=cc)
            stroke(p, [(0.04, 2.58), (-0.18, 2.40), (0.04, 2.22)], w, sl, a - 0.004, c=cc)
        stroke(p, q[::-1], 0.11, IRON, 0.02, c=0.8)
    cable(p, (0.34, 0.12, 0.30), (0.62, 0.42, 0.02), 0.06, 3, 0.014, RUB)
    with floor(p, 0.006, 0.02, -0.52):
        fill(p, [(-0.55, 0.02), (-0.28, -0.16), (0.24, -0.20), (0.56, -0.02), (0.38, 0.22), (-0.36, 0.24)], GGD, [0.05, 0.07, 0.07, 0.05, 0.22, 0.22])
        fill(p, [(-0.20, 0.10), (0.02, 0.04), (0.22, 0.10), (0.0, 0.16)], GG, 0.35, -0.004)
    p.glow(0, -0.7, 1.4, L_SICK, 1.8, 0.7)
    return p


HANG = dict(budget=250, amb=(0.52, 0.52, 0.56), aod=0.6, aok=0.8, ground=None, fade=[(-6, 1.0), (-2.6, 1.0), (-1.4, 0.30), (0, 0.03)])


@piece
def hang_a():
    """วงล้อเก่าแขวนหลอดเปลือยเป็นช่อ"""
    p = Piece("hang_a", light={"color": "#ff7d33", "z": -3.7, "range": 9}, h=4.5, **HANG)
    p.tube([(0, 0, 0), (0.02, 0, -1.70)], 0.022, RUB, 3)
    with p.at(0, 0, -2.45, rx=7, ry=-5):
        R = circle(0, 0, 0.62, 9)
        p.tube([(x, y, 0) for x, y in R], 0.035, RUST, 3, closed=True)
        for i in (0, 3, 6):
            p.tube([(R[i][0], R[i][1], 0), (0.02, 0.0, 0.76)], 0.011, RUB, 3)
    for x, y, a, z, on in ((0.60, 0.05, -2.45, -3.45, 1), (0.05, 0.60, -2.4, -3.95, 1), (-0.52, 0.30, -2.4, -3.30, 0), (-0.44, -0.42, -2.45, -4.15, 1), (0.30, -0.52, -2.52, -3.70, 1), (0.02, 0.0, -1.7, -4.40, 1)):
        p.tube([(x, y, a), (x, y, z + 0.16)], 0.011, RUB, 3)
        p.lathe([(0.042, 0.06), (0.030, 0.18)], IRON, 4, (x, y, z), caps=(False, False), c=1.4)
        octa(p, x, y, z, 0.085, GB if on else TILEW, 1.0 if on else 0.55, 1.3)
        if on:
            p.glow(x, y, z, L_BULB, 1.9, 0.8)
    return p


@piece
def hang_b():
    """ร่มตลาดก้านหักแขวนเอียง โหลแก้วเรืองเขียวแทนโคม"""
    p = Piece("hang_b", light={"color": "#9dff8a", "z": -3.85, "range": 8}, h=4.4, **HANG)
    for x, y in ((0.5, 0.1), (-0.4, -0.2)):
        p.tube([(x, y, 0), (x * 0.1, 0, -2.30)], 0.016, RUB, 3)
    with p.at(0, 0, -2.92, rx=8, ry=-11):
        canopy(p, 1.25, 0.58, 8, (AWR, AWC), 0.17, 0.58, under=GGD, uc=0.42, ph=0.2, miss=(5,))
        for i in range(8):
            a = 0.2 + math.pi * i / 4
            p.tube([(0, 0, 0.44), (1.24 * math.cos(a), 1.24 * math.sin(a), -0.03)], 0.014, IRON, 3, c=1.4)
        p.tube([(0, 0, 0.60), (0, 0, -0.42), (0.14, 0.05, -0.62)], 0.026, IRON, 4, c=1.4)
    x, y = 0.02, -0.02
    p.tube([(x, y, -3.1), (x, y, -3.62)], 0.012, RUB, 3)
    p.lathe([(0.13, 0.13), (0.15, 0.20), (0.05, 0.26)], RUST, 6, (x, y, -3.86), caps=(False, True), angle=30)
    p.lathe([(0.09, -0.24), (0.17, -0.17), (0.17, 0.06), (0.12, 0.13)], GG, 6, (x, y, -3.86), caps=(True, False), angle=60, c=[0.55, 0.75, 1.0, 0.8])
    p.poly([(x - 0.03, y, -4.09), (x + 0.03, y, -4.09), (x, y, -4.42)], GGD, [0.9, 0.9, 0.5], two=True)
    p.glow(x, y, -3.75, L_SICK, 2.0, 0.9)
    return p


# ================================================================ ลานบอส: ผนังบ่อพักน้ำยักษ์ 5.5 ม.
AH, AX, ARX, ABX, ARY = 12.0, 2.75, 2.30, 2.06, -0.34          # สูง ครึ่งกว้าง ขอบซี่ ขอบซี่ชนผนัง ความนูนซี่
ATIDE = 2.2
ACURB = [(-0.33, 0.0), (-0.33, 0.44), (-0.24, 0.56), (0.0, 0.64)]
TR0, TR1, TRD = 5.7, 7.3, 0.62                                 # ร่องท่อยักษ์
APY, APZ, APR = 0.20, 6.48, 0.50
AWZ = 4.78                                                     # สายไฟรอบลาน
AFADE = [(0, 1.0), (3.6, 1.0), (5.0, 0.68), (7.0, 0.32), (9.0, 0.12), (12.3, 0.025)]


def aribs(p, sides=(-1, 1)):
    for sg in sides:
        with p.at(mx=sg < 0):
            for (z0, z1), sl in zip(((0.5, ATIDE), (ATIDE, TR0), (TR0, TR1), (TR1, AH)), (ALG, CON, COND, COND)):
                p.poly([(ARX, ARY, z0), (AX, ARY, z0), (AX, ARY, z1), (ARX, ARY, z1)], sl)
                p.poly([(ABX - 0.04, 0.05, z0), (ARX, ARY, z0), (ARX, ARY, z1), (ABX - 0.04, 0.05, z1)], sl, 0.92)
            p.poly([(ABX, TRD, TR0), (ABX, 0, TR0), (ABX, 0, TR1), (ABX, TRD, TR1)], COND, 0.8)


def awall_base(p, x0=-ABX, x1=ABX, wall=True, low=True):
    """ส่วนที่ทุกช่วงเหมือนกัน: ฐาน ร่องท่อ ท่อยักษ์ ผนังบน"""
    if wall:
        if low:
            p.rect(x0, x1, 0.62, ATIDE, ALG, c=0.55)
        p.rect(x0, x1, ATIDE, TR0, CON)
    p.flat(x0, x1, 0, TRD, TR0, COND, 0.8)
    p.poly([(x0, TRD, TR0), (x1, TRD, TR0), (x1, TRD, TR1), (x0, TRD, TR1)], COND, 0.6)
    p.poly([(x0 - 0.10, TRD, TR1), (x1 + 0.10, TRD, TR1), (x1 + 0.10, 0, TR1), (x0 - 0.10, 0, TR1)], COND, 0.8)
    p.profile([(0.0, TR1), (-0.10, TR1 + 0.18), (-0.10, TR1 + 0.55), (0.0, TR1 + 0.68), (0.0, AH)], [x0 - 0.10, x1 + 0.10], [COND, CONL, CON, COND])


def plain_abay(p, cx):
    with p.at(cx):
        p.profile(ACURB, [-AX, AX], CON)
        awall_base(p)
        aribs(p)
        p.hpipe([-AX, AX], APY, APZ, APR, PIPE, 6)


AWALL = dict(budget=700, amb=(0.62, 0.62, 0.66), aod=1.1, aok=0.9, fade=AFADE, lock=(AX, plain_abay))


def awire(p, on, x0=-AX, x1=AX, sag=0.34, n=6):
    """สายหลอดไฟรอบลาน  on = [(x, ติด?), ...]"""
    X = np.linspace(x0, x1, n + 1)
    f = lambda x: (-0.355 - 0.10 * (1 - abs(x) / AX), AWZ - sag * (1 - (x / AX) ** 2))          # noqa: E731
    p.tube([(x, *f(x)) for x in X], 0.022, RUB, 3)
    for x, k in on:
        y, z = np.interp(x, X, [f(q)[0] for q in X]), np.interp(x, X, [f(q)[1] for q in X])
        p.lathe([(0.036, -0.15), (0.045, 0.0)], RUB, 4, (x, y, z), caps=(False, False))
        octa(p, x, y, z - 0.25, 0.095, GB if k else TILEW, 1.0 if k else 0.45, 1.3)
        if k:
            p.glow(x, y - 0.2, z - 0.3, L_BULB, 2.6, 0.75)


@piece
def awall_a():
    """ผนังบ่อพักน้ำ: แผ่นปูนหล่อ ท่อดิ่งเข้าท่อยักษ์ หลอดไฟราวรอบลาน คราบน้ำ"""
    p = Piece("awall_a", **AWALL)
    r = p.rng
    curbX = [-AX, -0.9, 0.9, AX]
    p.profile(ACURB, curbX, [COND, CONL, CON], c=0.95)
    aribs(p)
    awall_base(p)
    halo(p, 0.55, 4.14, 1.10)
    # แผ่นปูนหล่อ
    for i, (a, b) in enumerate(((-0.62, 0.68), (0.72, 2.0))):
        panel(p, a, b, 2.32, 3.36, 0.055, 0.05, CON, c=(0.86, 1.0)[i])
        for x in (a + 0.2, b - 0.2):
            fill(p, circle(x, 3.14, 0.045, 4), GAP, 1.0, -0.060)
    for i in range(4):                                                            # แผ่นตะไคร่ช่วงล่าง
        a = -2.02 + i * 1.02
        for k in range(2):
            if (i, k) in ((2, 1),):
                continue
            x = a + (0.5 if k and i < 3 else 0)
            panel(p, x, min(x + 0.97, 2.03), 0.70 + k * 0.74, 1.39 + k * 0.74, 0.045, 0.045, ALG if k == 0 or i % 2 else COND, c=r.uniform(0.82, 1.05))
    # ท่อดิ่ง
    x = -1.32
    p.lathe([(0.33, 0.58), (0.33, 3.0), (0.33, 6.2)], PIPE, 7, (x, 0.02, 0), caps=(False, False), arc=0.5, ph=180, angle=70)
    for z in (0.72, 3.0, 5.5):
        p.lathe([(0.40, z - 0.09), (0.40, z + 0.08), (0.33, z + 0.10)], RUST, 7, (x, 0.04, 0), caps=(False, False), arc=0.5, ph=180, angle=30)
    with p.at(x, -0.32, 2.16):
        drip(p, 0.05, 0.75, 0.20, 1.1, RUST, -0.012, 0.9, 0.6)
    crack(p, [(1.98, 5.68), (1.70, 5.15), (1.82, 4.75), (1.42, 4.30), (1.50, 3.95), (1.22, 3.52)], 0.09, GAP, -0.020)
    crack(p, [(1.42, 4.30), (1.05, 4.18), (0.92, 3.90)], 0.05, GAP, -0.024)
    for x, w, L, z in ((-0.45, 0.36, 1.5, 5.68), (0.22, 0.24, 0.9, 5.68), (1.15, 0.30, 0.7, 5.68)):
        drip(p, x, z, w, L, COND, -0.016, 0.9, 0.8)
    p.hpipe([-AX, 0, AX], APY, APZ, APR, PIPE, 6)
    awire(p, ((-1.7, 0), (-0.75, 1), (0.55, 1), (1.75, 1)))
    return p


@piece
def awall_b():
    """ปากท่อระบายน้ำยักษ์มีลูกกรง น้ำเขียวไหล ซากหลังคาแผงลอยถูกน้ำพัดมาอัด"""
    p = Piece("awall_b", **AWALL)
    r = p.rng
    p.profile(ACURB, [-AX, -1.0, 1.0, AX], [COND, CONL, CON], c=0.95)
    aribs(p)
    awall_base(p, wall=False)
    n, R, R1, cz, D = 16, 1.52, 1.90, 3.22, 1.0
    A = [math.radians(-90 + 360 * k / n) for k in range(n + 1)]

    def C(q, k, y):
        return (q * math.cos(A[k]), y, cz + q * math.sin(A[k]))
    h = n // 2
    p.poly([(0, 0, 0.60), (ABX, 0, 0.60), (ABX, 0, TR0), (0, 0, TR0)] + [C(R1, k, 0) for k in range(h, -1, -1)], COND, 1.0)
    p.poly([(0, 0, TR0), (-ABX, 0, TR0), (-ABX, 0, 0.60), (0, 0, 0.60)] + [C(R1, k, 0) for k in range(n, h - 1, -1)], COND, 1.0)
    for k in range(n):
        low = math.sin((A[k] + A[k + 1]) / 2) < -0.5
        s = ALG if low else CON if k % 2 else CONL
        p.poly([C(R, k + 1, -0.33), C(R, k, -0.33), C(R1, k, -0.27), C(R1, k + 1, -0.27)], s, 1.0 if low else 0.86)
        p.poly([C(R1, k, 0), C(R1, k + 1, 0), C(R1, k + 1, -0.27), C(R1, k, -0.27)], COND, 0.9)
        p.poly([C(R, k, -0.33), C(R, k + 1, -0.33), C(R, k + 1, D), C(R, k, D)], GGD, [0.03, 0.03, 0.16, 0.16])
    p.poly([C(R, k, D) for k in range(n)], GGD, 0.17)
    fill(p, circle(0.1, cz + 0.05, 1.08, 10, 0.3), GGD, 0.30, D - 0.02)
    fill(p, circle(0.14, cz + 0.1, 0.62, 8, 0.1), GG, 0.30, D - 0.04)
    for i, x in enumerate((-1.14, -0.72, -0.30, 0.30, 0.72, 1.14)):                # ลูกกรง
        e = math.sqrt(R * R - x * x)
        P = [(x, -0.16, cz - e), (x, -0.16, cz + e)]
        if i == 2:
            P = [(x, -0.16, cz + e), (x, -0.16, cz + 0.5), (x - 0.28, -0.30, cz + 0.05)]
        elif i == 3:
            P = [(x, -0.16, cz - e), (x, -0.16, cz - 0.65), (x + 0.24, -0.30, cz - 0.25)]
        p.tube(P, 0.055, RUST, 4, c=0.9)
    for z in (0.72, -0.62):
        e = math.sqrt(R * R - z * z)
        p.tube([(-e, -0.20, cz + z), (e, -0.20, cz + z)], 0.05, RUST, 4, c=0.9)
    # ม่านน้ำแคบสองเส้น
    for x0, w, k in ((-0.52, 0.46, 0.30), (0.62, 0.30, 0.24)):
        lip = cz - math.sqrt(R * R - x0 * x0) + 0.06
        path = [(0.4, lip + 0.04), (-0.32, lip), (-0.40, lip - 0.35), (-0.41, 0.55), (-0.43, 0.02)]
        for i in range(4):
            (ya, za), (yb, zb) = path[i], path[i + 1]
            for j in range(3):
                a, b, q = x0 - w / 2 + w * j / 3, x0 - w / 2 + w * (j + 1) / 3, k * (1.0, 0.55, 0.85)[j]
                p.poly([(a, yb, zb), (b, yb, zb), (b, ya, za), (a, ya, za)], GW, [q, q, q * 1.15, q * 1.15])
        p.poly([(x0 - w * 0.75, -0.435, 0.0), (x0 + w * 0.75, -0.435, 0.0), (x0 + 0.05, -0.432, 0.34)], GP, [0.32, 0.32, 0.12])
        p.poly([(x0 - w * 0.95, -0.440, 0.0), (x0 + w * 0.05, -0.440, 0.0), (x0 - w * 0.4, -0.436, 0.22)], GP, [0.4, 0.4, 0.2])
    # ซากหลังคาผ้าใบลายอัดคาฐานปาก
    with p.at(1.32, -0.18, 0.62, ry=-24, rx=-9):
        for i in range(5):
            a = -0.72 + i * 0.29
            z1 = 1.05 + (0.0, 0.10, -0.12, 0.05, -0.20)[i]
            p.poly([(a, 0, 0), (a + 0.29, 0, 0), (a + 0.29, 0.02, z1), (a + 0.15, 0.0, z1 + 0.16), (a, 0.02, z1 - 0.04)], AWR if i % 2 == 0 else AWC, [0.6, 0.6, 1.0, 1.0, 1.0])
        p.tube([(-0.80, -0.03, 0.42), (0.80, -0.03, 0.36)], 0.028, IRON, 3, c=1.3)
    with p.at(-1.50, -0.26, 0.60, ry=17, rx=-6):
        fill(p, [(-0.46, 0.0), (0.42, 0.0), (0.46, 0.50), (0.05, 0.62), (-0.46, 0.55)], AWC, 0.72, -0.03)
        p.prism([(-0.46, 0.0), (0.42, 0.0), (0.46, 0.50), (0.05, 0.62), (-0.46, 0.55)], -0.03, 0.02, IRON, front=False, skip=(0,))
        glyph(p, 2, -0.20, 0.29, 0.36, TILER, -0.036, 0.15, 0.9)
        glyph(p, 6, 0.20, 0.27, 0.34, TILER, -0.036, 0.15, 0.6)
    drip(p, -1.72, cz - 0.4, 0.30, 1.3, MOSS, -0.28, 0.8, 0.4)
    p.glow(0, -0.9, 2.9, L_SICK, 3.4, 0.9)
    p.glow(0, -1.0, 0.8, L_SICK, 2.2, 0.5)
    p.hpipe([-AX, 0, AX], APY, APZ, APR, PIPE, 6)
    awire(p, ((-1.9, 1), (0.1, 0), (1.95, 1)), n=5)
    return p


# ================================================================ ซุ้มประตูน้ำเข้าลานบอส
@piece
def arch():
    """ประตูน้ำยักษ์ยกค้างครึ่งบาน ป้ายไฟตลาดห้อยหน้าซุ้ม ปีกโค้งต่อเข้ากำแพงลาน (มองได้สองด้าน)"""
    p = Piece("arch", budget=1000, amb=(0.58, 0.58, 0.62), aod=1.1, aok=0.9, fade=[(0, 1.0), (4.0, 1.0), (6.5, 0.62), (8.0, 0.34), (10.0, 0.12), (12.3, 0.03)], piers=[[-4.65, 0.2, 1.05, 0.95], [4.65, 0.2, 1.05, 0.95]])
    # เสาซุ้ม: ผังลบมุม ทวนเข็ม เห็นเฉพาะด้านในกับด้านลาน
    def plan(o, z):
        q = [(5.65, 0.30), (5.65, 0.92), (5.42, 1.15), (3.86, 1.15), (3.62, 0.91), (3.62, -0.48), (3.86, -0.72), (4.4, -0.72)]
        m = [(o, 0), (o, 0), (o * 0.7, o), (-o * 0.7, o), (-o, 0), (-o, 0), (-o * 0.7, -o), (0, -o)]
        return [(x + a, y + b, z) for (x, y), (a, b) in zip(q, m)]
    prof = [(0.0, 0.09, COND), (0.46, 0.09, CONL), (0.58, 0.0, ALG), (ATIDE, 0.0, CON), (6.05, 0.08, CONL), (6.55, 0.08, CON), (6.7, 0.0, COND), (AH, 0.0, None)]
    for sg in (-1, 1):
        with p.at(mx=sg < 0):
            for (z0, o0, sl), (z1, o1, _) in zip(prof, prof[1:]):
                p.loft([plan(o0, z0), plan(o1, z1)], sl, closed=False, angle=15)
            # รางเลื่อนบานประตู + แถบเตือน + โคมกรง
            for y0, y1 in ((-0.02, 0.07), (0.43, 0.52)):
                p.box(3.50, 3.63, y0, y1, 0.0, 8.0, RUST, skip="rtd", c=0.95)
            p.poly([(3.612, 0.43, 0.6), (3.612, 0.07, 0.6), (3.612, 0.07, 8.0), (3.612, 0.43, 8.0)], GAP, 1.0)
            for i in range(4):
                z = 1.02 + i * 0.30
                p.poly([(3.610, -0.05, z), (3.610, -0.46, z + 0.22), (3.610, -0.46, z + 0.37), (3.610, -0.05, z + 0.15)], RUSTL if i % 2 else AWC, 0.62)
            for y, f in ((-0.30, 1), (0.76, 0)):
                p.box(3.44, 3.62, y - 0.07, y + 0.07, 3.02, 3.10, IRON, skip="r", c=1.3)
                octa(p, 3.47, y, 2.86, 0.115, GB, 1.0, 1.35, 5)
                p.lathe([(0.10, 0.0), (0.075, 0.10)], IRON, 5, (3.47, y, 2.93), caps=(False, False), c=1.3)
                p.glow(3.2, y - 0.1, 2.8, L_BULB, 2.6, 0.9)
                with p.at(3.612, y, 2.86, rz=-90):
                    halo(p, 0, 0, 0.62, c=(0.06, 0.15))
            # ปีกต่อเข้ากำแพงลาน (พิกัดเดียวกับ awall ช่วงถัดไป)
            with p.at(5.437, 0.315, 0, rz=191.25):
                X = (-AX, -0.10)
                p.profile(ACURB, list(X), [COND, CONL, CON], c=0.95)
                aribs(p, (-1,))
                awall_base(p, -ABX, -0.10)
                p.hpipe([-AX, -1.2, -0.10], APY, APZ, APR, PIPE, 6)
                p.lathe([(APR + 0.12, 0), (APR + 0.12, 0.16)], RUST, 7, (-0.42, APY, APZ), axis=(1, 0, 0), caps=(False, False), angle=25)
                panel(p, -1.98, -1.02, 2.32, 3.6, 0.055, 0.05, CON, c=0.9)
                drip(p, -1.55, 5.68, 0.40, 1.5, COND, -0.006, 0.9, 0.8)
                cable(p, (-AX, -0.355, AWZ), (-0.12, -0.85, 5.2), 0.28, 3, 0.022, RUB)
    # คานบน
    p.box(-3.70, 3.70, -0.66, 1.10, 8.05, AH, COND, skip="lrt", c=0.95)
    p.profile([(-0.66, 8.05), (-0.78, 8.20), (-0.78, 8.75), (-0.66, 8.90)], [-3.70, 3.70], [COND, CONL, CON])
    with p.at(rz=180):
        p.profile([(-1.10, 8.05), (-1.22, 8.20), (-1.22, 8.75), (-1.10, 8.90)], [-3.70, 3.70], [COND, CONL, CON])
    # บานประตูเหล็กฟันแหลมยกค้าง
    n = 8
    w = 7.1 / n
    for i in range(n):
        a = -3.55 + i * w
        dz = (0.0, 0.06, -0.10, 0.02, 0.30, -0.04, 0.08, 0.0)[i]
        for y, fl in ((0.16, 0), (0.34, 1)):
            q = [(a + 0.05, y, 7.18), (a + w / 2, y, 6.52 + dz), (a + w - 0.05, y, 7.18), (a + w, y, 7.36), (a + w, y, 8.1), (a, y, 8.1), (a, y, 7.36)]
            p.poly(q[::-1] if fl else q, IRON if i % 2 else COND, 1.35 if i % 2 else 1.0)
        p.poly([(a + 0.05, 0.34, 7.18), (a + w / 2, 0.34, 6.52 + dz), (a + w / 2, 0.16, 6.52 + dz), (a + 0.05, 0.16, 7.18)], STEEL, 0.7)
        p.poly([(a + w / 2, 0.34, 6.52 + dz), (a + w - 0.05, 0.34, 7.18), (a + w - 0.05, 0.16, 7.18), (a + w / 2, 0.16, 6.52 + dz)], STEEL, 0.7)
    for y in (0.10, 0.40):
        p.box(-3.55, 3.55, y - 0.05 if y < 0.2 else y - 0.06, y + 0.06 if y < 0.2 else y + 0.05, 7.42, 7.62, RUST, skip="lr", c=0.95)
    # ป้ายตลาดห้อยหน้าซุ้ม
    with p.at(0.0, -0.95, 7.62, ry=-2.2):
        o = [(-2.65, -0.52), (2.35, -0.52), (2.65, -0.30), (2.65, 0.52), (-2.40, 0.52), (-2.65, 0.36)]
        p.prism(o, -0.06, 0.06, IRON, RUST, c=1.2, back=True)
        stroke(p, inset(o, 0.10), 0.055, GO, -0.066, closed=True, c=0.75)
        for i, (g, k) in enumerate(((3, 0.95), (1, 0.95), (6, 0.22), (2, 0.95), (0, 0.95))):
            glyph(p, g, -1.92 + i * 0.95, 0.0, 0.66, GO if k > 0.5 else GOD, -0.068, 0.125, k)
        for x in (-2.1, 2.1):
            p.tube([(x, 0, 0.50), (x, 0.25, 1.30)], 0.03, IRON, 3, c=1.2)
        p.glow(0, -0.9, -0.2, L_BULB, 3.2, 0.7)
    # พวงมาลัยวาล์วฝั่งลาน + ไฟเขียว
    with p.at(0, 1.12, 9.55, rz=180):
        wheel(p, 1.10, 0.20, 12, TILER, 6, 0.16, 0.26, 2.6)
        for x in (-2.2, 2.2):
            octa(p, x, -0.16, -0.05, 0.20, GG, 0.8, 1.0, 6)
            p.glow(x, -0.5, -0.1, L_SICK, 2.4, 0.8)
        p.glow(0.6, -1.6, 0.5, L_SICK, 3.6, 0.8)
    return p


# ================================================================ พื้นลานบอส รัศมี 28 ม.
@piece
def arena_floor():
    """ก้นบ่อพักน้ำกลม: ตะแกรงวาล์วยักษ์กลางลาน ซี่ราง 6 เส้น วงแหวนเหล็กที่ตั้งวาล์ว เส้นคราบน้ำท่วม ซากแผงลอยถูกอัดแบน"""
    p = Piece("arena_floor", budget=3000, amb=(0.66, 0.66, 0.70), aok=0.7, aod=0.5, ground=None)
    # ลายแบนทุกชั้นต้องห่างกันอย่างน้อย 4 มม.: ตอนบีบไฟล์ ตำแหน่งในลาน 56 ม. ถูกปัดทีละ 3.4 มม. ใกล้กว่านี้จะกะพริบ
    # โทนลาน: พื้นที่ใหญ่มืดและสีจาง แสงเหลือแค่เส้นบาง ๆ ใกล้ดุม ให้ลายเตือนสีชมพูของบอสเด่นกว่าเสมอ
    r = p.rng
    D = lambda q, a: (q * math.cos(math.radians(a)), q * math.sin(math.radians(a)))          # noqa: E731
    HW = 0.98                                                                     # ครึ่งกว้างของซี่ราง
    off = lambda q: math.degrees(math.asin(HW / q))          # noqa: E731
    with floor(p, -0.06):
        ring(p, 4.70, 28.0, 24, GAP, 0.0, 0.8)

    # ---- แผ่นปูนวงใน (ระหว่างซี่ราง)
    K = dict(gap=0.07, bev=0.05, depth=0.03, edge=CONL, cb=0.6)
    for r0, r1, cuts in ((5.75, 8.9, (0.52,)), (8.9, 12.5, (0.30, 0.68)), (12.5, 16.1, (0.24, 0.49, 0.77))):
        for s_ in range(6):
            a = 30 + 60 * s_
            e = [(a + off(r0), a + off(r1))] + [(a + 60 * (c + r.uniform(-0.045, 0.045)),) * 2 for c in cuts] + [(a + 60 - off(r0), a + 60 - off(r1))]
            for u, v in zip(e, e[1:]):
                o, n = sector(r0, r1, u, v)
                slab(p, o, CON, 0.0, c=r.choice((0.62, 0.70, 0.77, 0.83)), only=(n,), **K)
    # ---- แผ่นปูนวงนอก
    for r0, r1, m, ph in ((18.95, 22.5, 26, 3), (22.5, 26.0, 30, 9)):
        cut = [ph + 360 * (k + r.uniform(-0.22, 0.22)) / m for k in range(m)]
        for u, v in zip(cut, cut[1:] + [cut[0] + 360]):
            o, _ = sector(r0, r1, u, v)
            slab(p, o, CON if r0 < 20 else (CON if r.random() < 0.6 else COND), 0.0, c=r.uniform(0.63, 0.83), **{**K, "bev": 0})
    with floor(p):
        ring(p, 26.03, 28.0, 48, ALG, 0.0, 0.95, c1=0.40)
    # ---- วงแหวนเหล็กที่วาล์วตั้งอยู่
        ring(p, 16.15, 16.55, 48, RUST, -0.002, 0.46)
        ring(p, 18.50, 18.90, 48, RUST, -0.002, 0.42)
        for k in range(72):
            a = 5 * k
            fill(p, [D(18.47, a + 0.55), D(18.47, a + 4.45), D(16.58, a + 4.45), D(16.58, a + 0.55)], IRON, 1.35 if k % 6 else 1.0, 0.004 if k % 2 else 0.0)
    # ---- ซี่ราง 6 เส้น: ร่องน้ำเรืองใต้ตะแกรง
    for s_ in range(6):
        with p.at(rz=30 + 60 * s_):
            with floor(p):
                a, b, w = 5.62, 16.16, 0.62
                q = [a, 8.5, 12.0, b]
                kk = [0.105, 0.055, 0.028, 0.015]
                for i in range(3):
                    p.poly([(q[i], 0.05, -w), (q[i + 1], 0.05, -w), (q[i + 1], 0.05, w), (q[i], 0.05, w)], GGD, [kk[i], kk[i + 1], kk[i + 1], kk[i]])
                for sg in (-1, 1):
                    z0, z1 = (w, 0.93) if sg > 0 else (-0.93, -w)
                    p.poly([(a, -0.002, z0), (b, -0.002, z0), (b, -0.002, z1), (a, -0.002, z1)], RUST, 0.46)
                for i in range(17):
                    x = 5.95 + i * 0.60
                    if (i * 5 + s_ * 7) % 23 == 3:
                        continue
                    t = 0.10 if (i + s_ * 3) % 11 == 5 else 0.0
                    p.poly([(x - 0.15 - t, 0, -w), (x + 0.15 - t, 0, -w), (x + 0.15 + t, 0, w), (x - 0.15 + t, 0, w)], IRON, 1.3)
    # ---- กลางลาน: ฝาวาล์วยักษ์
    with floor(p):
        n = 24
        for q0, q1, c0, c1, sl, yy in ((0.0, 1.6, 0.30, 0.21, GG, 0.235), (1.6, 4.72, 0.38, 0.06, GGD, 0.24)):
            for k in range(0, n, 2):
                a0, a1 = 15 * k, 15 * (k + 2)
                o = [D(q1, a0), D(q1, a0 + 15), D(q1, a1)] + ([D(q0, a1), D(q0, a0)] if q0 else [(0, 0)])
                fill(p, o, sl, [c1, c1, c1] + ([c0, c0] if q0 else [c0]), yy)
        for k in range(n):                                                        # ผนังหลุม
            (xa, za), (xb, zb) = D(4.72, 15 * k), D(4.72, 15 * (k + 1))
            p.poly([(xb, 0.24, zb), (xa, 0.24, za), (xa, 0, za), (xb, 0, zb)], GGD, [0.07, 0.07, 0.02, 0.02])
        ring(p, 1.15, 1.23, 12, GG, 0.05, 0.85)                                    # เส้นแสงบางรอบดุม โผล่เป็นขีดระหว่างซี่
        ring(p, 4.70, 5.66, n, RUST, 0.0, 0.46, c1=0.54)
        ring(p, 5.02, 5.30, n, RUSTL, -0.006, 0.34)
        ring(p, 3.22, 3.62, n, IRON, -0.002, 1.3)
        ring(p, 1.95, 2.30, n, IRON, -0.002, 1.3)
        for k in range(24):                                                       # ลูกกรงรัศมี
            a = 15 * k + 7.5
            c_, s2 = D(1, a)
            for w0, w1, q0, q1 in ((0.10, 0.17, 1.0, 4.74),):
                P = [(q0 * c_ + w0 * s2, q0 * s2 - w0 * c_), (q1 * c_ + w1 * s2, q1 * s2 - w1 * c_), (q1 * c_ - w1 * s2, q1 * s2 + w1 * c_), (q0 * c_ - w0 * s2, q0 * s2 + w0 * c_)]
                fill(p, P, IRON, 1.15, 0.004)
                for i, j in ((0, 1), (2, 3)):
                    (xa, za), (xb, zb) = P[i], P[j]
                    p.poly([(xa, 0.09, za), (xb, 0.09, zb), (xb, 0.004, zb), (xa, 0.004, za)], IRON, 0.7)
        for k in range(12):                                                       # หมุดยึด
            x, z = D(5.16, 30 * k + 15)
            fill(p, circle(x, z, 0.17, 6), RUST, 0.80, -0.014)
        fill(p, circle(0, 0, 1.12, 12), RUST, 0.60, -0.004)                         # ดุมวาล์ว
        ring(p, 0.78, 0.96, 12, RUSTL, -0.010, 0.48)
        for k in range(6):
            a = 60 * k + 30
            stroke(p, [D(0.12, a), D(0.80, a)], 0.17, RUSTL, -0.012, c=0.48)
        fill(p, circle(0, 0, 0.30, 6), RUSTL, 0.62, -0.018)
        for k in range(3):                                                        # ลูกศรทิศหมุนวาล์ว สีลอก
            a = 100 + 120 * k
            for i in range(4):
                b, e = a + i * 7.5, a + i * 7.5 + (6.4 if i != 1 else 4.0)
                fill(p, [D(7.45, b), D(7.45, e), D(6.75, e), D(6.75, b)], AWC, 0.16 if i % 2 else 0.19, -0.009)
            fill(p, [D(6.2, a + 30), D(8.0, a + 30), D(7.1, a + 41)], AWC, 0.19, -0.009)
        # ---- เส้นคราบน้ำท่วม
        for R, w, amp, cc in ((14.2, 0.24, 0.45, 0.50), (20.5, 0.24, 0.50, 0.55), (24.3, 0.36, 0.45, 0.62)):
            f1, f2 = r.uniform(0, 6), r.uniform(0, 6)
            m = 40
            pts = [(q, 360 * k / m) for k, q in enumerate(R + amp * (0.6 * math.sin(3 * t + f1) + 0.4 * math.sin(7 * t + f2)) for t in np.linspace(0, 2 * math.pi, m + 1)[:-1])]
            for k in range(m):
                (q0, a0), (q1, a1) = pts[k], pts[(k + 1) % m]
                a1 = a1 if a1 > a0 else a1 + 360
                if R < 16 and any(min((t - 30) % 60, (30 - t) % 60) < 5.0 for t in (a0, a1)):
                    continue
                if (k * 7 + int(R)) % 13 == 0:
                    continue
                w0, w1 = w * (0.7 + 0.6 * ((k * 5) % 7) / 7), w * (0.7 + 0.6 * (((k + 1) * 5) % 7) / 7)
                fill(p, [D(q0, a0), D(q0 + w0, a0), D(q1 + w1, a1), D(q1, a1)], ALG, cc, -0.009)
    # ---- แอ่งน้ำ ตะไคร่ รอยแตก
    for a, q, z_ in ((60, 11.6, 1.8), (122, 13.8, 1.3), (178, 8.0, 1.1), (238, 13.0, 1.9), (300, 10.8, 1.5), (0, 13.6, 1.4), (24, 21.4, 1.7), (152, 23.2, 1.5), (268, 21.0, 1.7)):
        x, y = D(q, a)
        puddle(p, x, y, z_, rz=a + 90 + r.uniform(-25, 25), z=0.014, dz=0.005, c=0.42)
    for a, q0, q1 in ((44, 9.0, 12.4), (82, 13.0, 15.9), (131, 9.2, 12.2), (203, 12.7, 15.8), (247, 6.1, 8.7), (318, 12.6, 15.6), (8, 19.2, 22.3), (74, 22.7, 25.6), (166, 19.1, 22.2), (222, 22.6, 25.7), (287, 22.7, 25.7), (338, 19.2, 22.2)):
        with floor(p):
            crack(p, [D(q0 + (q1 - q0) * t, a + r.uniform(-4, 4) * (1 if 0 < t < 1 else 0.2)) for t in (0, 0.3, 0.62, 1)], 0.085, GAP, -0.004)
    for k in range(20):
        a = 18 * k + r.uniform(-7, 7)
        x, y = D(26.0 + r.uniform(-0.12, 0.25), a)
        weeds(p, ((x, y, a + 90),), r.uniform(0.18, 0.34), 0.004)
    # ---- ซากแผงลอยถูกน้ำอัดแบน
    for i, (a, q, rz) in enumerate(((12, 23.7, 20), (63, 21.6, 75), (128, 21.8, 140), (192, 22.9, 100), (246, 23.4, 205), (322, 22.0, 60))):
        x, y = D(q, a)
        with p.at(x, y, 0.022, rz=rz):
            with floor(p):
                fill(p, [(-1.9, -1.0), (1.7, -1.2), (2.0, 0.9), (0.3, 1.3), (-1.7, 1.0)], COND, 0.62, 0.003)
                n = 6
                for k in range(n):                                                # ผ้าใบลาย
                    u0, u1 = -1.45 + k * 0.47, -1.45 + (k + 1) * 0.47
                    t0, t1 = r.uniform(-0.95, -0.55), r.uniform(0.55, 0.95)
                    if k == (i + 2) % n:
                        t1 *= 0.1
                    fill(p, [(u0, t0), (u0 + 0.24, t0 - 0.20), (u1, t0 + 0.05), (u1 + 0.1, t1), (u0 + 0.1, t1 + 0.05)], (AWR, AWC) [k % 2] if i % 2 == 0 else (AWB, AWC)[k % 2], r.uniform(0.36, 0.48), -0.002 - 0.005 * (k % 2))
                for u, v, L, t, sl in ((-1.6, 0.9, 2.6, -8, WOOD), (0.9, -1.1, 1.9, 22, WOODD), (1.75, 0.2, 1.7, 80, IRON)):
                    c_, s2 = math.cos(math.radians(t)), math.sin(math.radians(t))
                    stroke(p, [(u, v), (u + L * c_, v + L * s2)], 0.13, sl, -0.022, c=1.1)
                if i % 2 == 0:                                                    # ป้าย
                    with p.at(-0.9, -0.028, -1.45, ry=14):
                        p.rect(-0.95, 0.95, -0.32, 0.32, AWC, 0.0, 0.46)
                        for g, u in ((i, -0.52), (i + 3, 0.10), (i + 5, 0.62)):
                            glyph(p, g, u, 0, 0.44, TILER, -0.004, 0.14, 0.85)
                else:                                                             # หลอดยังติด
                    halo(p, 0.4, 1.5, 1.25, y=-0.012, c=(0.035, 0.08))
                    fill(p, circle(0.4, 1.5, 0.13, 6), GB, 1.0, -0.03)
                    stroke(p, [(0.4, 1.5), (0.9, 1.0), (0.5, 0.5)], 0.04, RUB, -0.026)
    p.glow(0, 0, 1.6, L_SICK, 7.0, 0.22)
    return p


# ================================================================ ฉากยักษ์นอกกำแพง
BIG = dict(budget=1800, amb=(0.50, 0.50, 0.55), aod=3.0, aok=0.85, ground=None, fade=[(0, 0.35), (6, 0.80), (15, 0.80), (23, 0.50), (32, 0.28)])


@piece
def big_a():
    """หลังคาตลาดหลังมหึมาจมเอียงครึ่งหลัง สังกะสีลาย จั่วโครงเหล็ก ป้ายไฟบนสันหลังคา น้ำไหลจากชาย"""
    p = Piece("big_a", **BIG)
    r = p.rng
    E, RD, W, L = 3.6, 10.2, 8.6, 13.0                                            # ชายคา สัน ครึ่งกว้าง ครึ่งยาว
    with p.at(0, 0, 4.0, rx=7, ry=-13):
        zy = lambda y: RD - (RD - E) * abs(y) / W          # noqa: E731
        nx, rows = 20, [W, 6.1, 3.2, 0.25]
        for sg in (-1, 1):
            for i in range(nx):
                a, b = -L + 2 * L * i / nx, -L + 2 * L * (i + 1) / nx
                m = (a + b) / 2
                for k in range(3):
                    hole = (i * 7 + k * 5 + (sg > 0) * 4) % 17 == 0 or (i, k, sg) in ((9, 1, -1), (10, 1, -1), (14, 0, 1), (15, 0, 1))
                    y0, y1 = sg * rows[k], sg * rows[k + 1]
                    if hole:
                        q = [(a, y0, zy(y0) - 0.5), (b, y0, zy(y0) - 0.5), (b, y1, zy(y1) - 0.5), (a, y1, zy(y1) - 0.5)]
                        p.poly(q if sg < 0 else q[::-1], GOD, [0.34, 0.20, 0.42, 0.55])
                        continue
                    sl = (AWR, AWC)[i % 2] if (i + k * 2) % 7 else RUST
                    c = r.uniform(0.55, 0.78)
                    up = r.uniform(0.1, 0.5) if r.random() < 0.12 else 0.0
                    for u, v, h0, h1 in ((a, m, 0.0, 0.16), (m, b, 0.16, 0.0)):
                        q = [(u, y0, zy(y0) + h0 + up), (v, y0, zy(y0) + h1 + up), (v, y1, zy(y1) + h1), (u, y1, zy(y1) + h0)]
                        p.poly(q if sg < 0 else q[::-1], sl, c)
            q = [(-L, sg * W, E - 0.3), (L, sg * W, E - 0.3), (L, 0, RD - 0.6), (-L, 0, RD - 0.6)]        # ใต้หลังคา
            p.poly(q[::-1] if sg < 0 else q, COND, [0.6, 0.6, 0.35, 0.35])
            p.box(-L, L, sg * W - 0.15, sg * W + 0.15, E - 0.45, E + 0.05, IRON, skip="lr", c=1.2)
        p.box(-L - 0.3, L + 0.3, -0.45, 0.45, RD - 0.10, RD + 0.35, RUST, c=0.9, cb=0.6)
        for x, sg in ((-L, -1), (L, 1)):                                          # จั่วโครงเหล็ก กระจกบางช่องยังมีไฟ
            for i, q in enumerate((((-W, E), (0, RD)), ((0, RD), (W, E)), ((-W, E), (W, E)), ((-W * 0.5, E), (-W * 0.5, zy(W * 0.5))), ((0, E), (0, RD)), ((W * 0.5, E), (W * 0.5, zy(W * 0.5))), ((-W * 0.5, E), (0, RD)), ((W * 0.5, E), (0, RD)))):
                (ya, za), (yb, zb) = q
                xx = x + sg * (0.25 + 0.02 * i)
                p.tube([(xx, ya, za), (xx, yb, zb)], 0.20, IRON, 4, c=1.3)
            for i, (tri, k) in enumerate((([(-W, E), (-W * 0.5, E), (-W * 0.5, zy(W * 0.5))], 0.05), ([(-W * 0.5, E), (0, RD), (-W * 0.5, zy(W * 0.5))], 0.50), ([(-W * 0.5, E), (0, E), (0, RD)], 0.75), ([(0, E), (W * 0.5, E), (0, RD)], 0.40), ([(W * 0.5, E), (W * 0.5, zy(W * 0.5)), (0, RD)], 0.10), ([(W * 0.5, E), (W, E), (W * 0.5, zy(W * 0.5))], 0.32))):
                q = [(x, y, z) for y, z in tri]
                p.poly(q if sg > 0 else q[::-1], GOD, [k * 1.2, k * 1.2, k * 0.5])
        for i in range(5):                                                        # เสา
            for y in (-W + 0.8, W - 0.8):
                x = -L + 1 + i * 6
                p.tube([(x, y, E), (x + r.uniform(-0.3, 0.3), y, -9)], 0.32, IRON, 4, c=1.2)
        for sg in (-1, 1):                                                        # หลอดไฟยักษ์ใต้ชายคา
            for i in range(13):
                x = -L + 1.0 + i * 2.0
                if (i + sg) % 5 == 0:
                    continue
                octa(p, x, sg * (W + 0.1), E - 0.85 - 0.3 * (i % 3), 0.20, GB, 0.95, 1.3)
                p.rect(x - 0.03, x + 0.03, E - 0.7 - 0.3 * (i % 3), E - 0.4, RUB, sg * (W + 0.1), two=True)
        for x, y, k in ((-6.4, 4.6, 0), (3.4, 3.4, 1), (8.8, 5.4, 0)):                # แผงลอยปีนขึ้นมาตั้งบนหลังคา
            with p.at(x, -y, zy(y) + 0.5, ry=13, rx=-7):
                ministall(p, 2.4, 2.1, 1.3, k)
        for x in (-8.5, 1.0, 9.2):                                                # ลูกหมุนระบายอากาศ
            p.lathe([(0.7, 0), (1.05, 0.5), (0.95, 1.05), (0.3, 1.4)], STEEL, 8, (x, 0, RD + 0.3), caps=(False, True), angle=35, c=[0.5, 0.8, 0.9, 0.7])
        with p.at(-3.6, 0, RD + 2.4, ry=4):                                       # ป้ายบนสัน
            for y0, rz in ((-0.3, 0), (0.3, 180)):
                with p.at(rz=rz):
                    p.prism([(-4.0, -1.5), (3.4, -1.5), (4.0, -0.9), (4.0, 1.5), (-3.3, 1.5), (-4.0, 1.0)], -0.30, 0.0, IRON, c=1.1)
                    stroke(p, chamfer(-3.7, 3.7, -1.25, 1.25, 0.5), 0.16, GO, -0.34, closed=True, c=0.55)
                    for i, (g, k) in enumerate(((3, 0.8), (1, 0.18), (6, 0.8))):
                        glyph(p, g, -2.3 + i * 2.3, 0, 1.75, GO if k > 0.5 else GOD, -0.36, 0.13, k)
            for x in (-3, 3):
                p.tube([(x, 0, -1.4), (x, 0, -2.6)], 0.16, IRON, 4, c=1.2)
        for x, w in ((-10.5, 1.0), (4.6, 1.5), (8.4, 0.8)):                         # น้ำไหลจากชายคา
            for k in range(3):
                z0, z1 = E - 0.2 - k * 4.0, E - 4.2 - k * 4.0
                p.poly([(x - w / 2 * (1 + 0.1 * k), -W - 0.35, z1), (x + w / 2 * (1 + 0.1 * k), -W - 0.35, z1), (x + w / 2, -W - 0.35, z0), (x - w / 2, -W - 0.35, z0)], GW, [0.20, 0.30, 0.30, 0.20], two=True)
    return p


def ministall(p, w=2.6, h=2.4, d=1.6, k=0, c=1.0):
    """แผงลอยเล็กเกาะผนังยักษ์ บอกขนาด (หันหน้า −Y พื้นที่ z=0) ~40 tris"""
    p.box(-w / 2 - 0.2, w / 2 + 0.2, -d - 0.4, 0, -0.18, 0, WOODD, c=1.2 * c)
    p.rect(-w / 2, w / 2, 0, h, GOD, -0.06, [0.50 * c, 0.32 * c, 0.75 * c, 0.95 * c])
    p.box(-w / 2, w / 2, -d * 0.75, -d * 0.55, 0, 0.9, WOOD, skip="db", c=0.8 * c)
    for i in range(3):
        x = -w / 2 + w * (i + 0.5) / 3
        fill(p, [(x - 0.22, 1.0), (x + 0.22, 1.0), (x + 0.16, 1.6), (x - 0.16, 1.6)], RUB, 1.0, -0.10)
    n = 5
    for i in range(n):
        a, b = -w / 2 - 0.25 + (w + 0.5) * i / n, -w / 2 - 0.25 + (w + 0.5) * (i + 1) / n
        p.poly([(a, -d - 0.3, h * 0.80), (b, -d - 0.3, h * 0.80), (b, 0, h + 0.35), (a, 0, h + 0.35)], (AWR, AWC)[(i + k) % 2], 0.85 * c, two=True)
        p.poly([(a, -d - 0.3, h * 0.80), ((a + b) / 2, -d - 0.32, h * 0.80 - 0.4), (b, -d - 0.3, h * 0.80)], (AWR, AWC)[(i + k) % 2], 0.6 * c, two=True)
    p.glow(0, -d * 0.6, h * 0.6, L_BULB, 3.5, 0.8)


@piece
def big_b():
    """ข้อศอกท่อยักษ์สูง 22 ม. ปากท่อเรืองเขียว น้ำตกยาวถึงพื้น แผงลอยเกาะข้างท่อ"""
    p = Piece("big_b", **BIG)
    n, R = 16, 4.3
    th = [2 * math.pi * k / n for k in range(n)]
    path = [((0, 0, -1), (0, 0, 1)), ((0, 0, 4), (0, 0, 1)), ((0, 0, 8.6), (0, 0, 1)), ((0, 0, 12), (0, 0, 1))]
    for i in range(1, 6):
        t = math.pi / 2 * i / 5
        path.append(((6 - 6 * math.cos(t), 0, 12 + 6 * math.sin(t)), (math.sin(t), 0, math.cos(t))))
    path += [((9.5, 0, 18), (1, 0, 0)), ((13.5, 0, 17.8), (1, 0, -0.05))]

    def sec(q, d, rr):
        d = unit(d)
        u = np.array([0, 1.0, 0])
        v = np.cross(d, u)
        return [tuple(np.asarray(q, float) + (v * math.cos(t) + u * math.sin(t)) * rr) for t in th]
    S_ = [sec(q, d, R) for q, d in path]
    for i in range(len(S_) - 1):
        for k in range(n):
            j = (k + 1) % n
            sl = RUST if (i * 7 + k * 3) % 17 < 2 else COND if (i * 5 + k * 11) % 13 == 0 else PIPE
            p.poly([S_[i][j], S_[i][k], S_[i + 1][k], S_[i + 1][j]], sl, 0.95 if (i + k) % 3 else 0.78)
    for i, wd in ((1, 0.55), (3, 0.55), (9, 0.6), (10, 0.5)):                      # หน้าแปลน
        q, d = np.asarray(path[i][0], float), unit(path[i][1])
        A, B, C_, D_ = (sec(q + d * a, d, rr) for a, rr in ((-wd, R), (-wd, R + 0.62), (wd, R + 0.62), (wd, R)))
        for U, V, c in ((A, B, 0.7), (B, C_, 1.0), (C_, D_, 0.9)):
            for k in range(n):
                j = (k + 1) % n
                p.poly([U[j], U[k], V[k], V[j]], RUST if k % 5 else RUSTL, c)
    # ปากท่อ
    q, d = np.asarray(path[-1][0], float), unit(path[-1][1])
    A, B, C_ = sec(q + d * 0.5, d, R), sec(q + d * 0.5, d, R - 0.55), sec(q - d * 3.0, d, R - 0.55)
    for k in range(n):
        j = (k + 1) % n
        p.poly([A[j], A[k], B[k], B[j]], RUSTL, 1.0)
        p.poly([B[j], B[k], C_[k], C_[j]], GGD, [0.12, 0.12, 0.40, 0.40])
    p.poly(C_[::-1], GGD, 0.55)
    p.poly([tuple(np.asarray(z) + d * 0.1) for z in sec(q - d * 3.0, d, 2.1)][::-1], GG, 0.55)
    for k in (-2.4, -0.8, 0.8, 2.4):                                              # ลูกกรงปาก
        e = math.sqrt((R - 0.5) ** 2 - k * k)
        x = q[0] + 0.2
        p.tube([(x, k, q[2] - e), (x, k, q[2] + e * (0.2 if k == 0.8 else 1))], 0.17, RUST, 4)
    # น้ำตกจากปากท่อ
    top = q[2] - R + 0.75
    P = [(q[0] - 1.5, top + 0.2, 1.9), (q[0] + 0.8, top, 1.9), (q[0] + 1.7, top - 1.8, 1.7), (q[0] + 2.0, 6.0, 1.9), (q[0] + 2.1, -1.0, 2.4)]
    for (xa, za, wa), (xb, zb, wb) in zip(P, P[1:]):
        for k in range(5):
            u, v, c = -1 + 0.4 * k, -0.6 + 0.4 * k, (0.34, 0.20, 0.30, 0.17, 0.32)[k]
            p.poly([(xb, u * wb, zb), (xb, v * wb, zb), (xa, v * wa, za), (xa, u * wa, za)], GW, [c * 0.7, c * 0.7, c, c], two=True)
    # ขาคอนกรีตรับท่อนอน
    for y in (-2.6, 2.6):
        p.loft([[(x + a, y * k + b, z) for a, b in ((-0.7, -0.6), (0.7, -0.6), (0.7, 0.6), (-0.7, 0.6))] for x, k, z in ((9.6, 1.5, -1), (9.4, 1.0, 14.4))], CON, angle=20)
    p.box(8.6, 10.2, -3.9, 3.9, 9.0, 10.0, COND, c=0.9)
    # แผงลอยเกาะท่อ + บันได
    for z, a, k in ((8.0, 200, 0), (11.6, 262, 1), (9.6, 318, 0), (13.4, 185, 1)):
        with p.at(rz=a - 270):
            with p.at(0, -R - 0.05, z):
                ministall(p, 2.8, 2.3, 1.5, k)
    for a, z0, z1 in ((228, 0, 11.0), (292, 6, 14.0)):
        with p.at(rz=a - 270):
            for x in (-0.35, 0.35):
                p.tube([(x, -R - 0.25, z0), (x, -R - 0.25, z1)], 0.06, IRON, 3, c=1.4)
            for i in range(int((z1 - z0) / 0.9)):
                p.rect(-0.35, 0.35, z0 + 0.4 + i * 0.9, z0 + 0.52 + i * 0.9, IRON, -R - 0.27, 1.4)
    with p.at(rz=-55):                                                            # รอยรั่วใหญ่
        drip(p, 0, 11.4, 1.6, 6.5, GGD, -R - 0.06, 0.40, 0.14)
        drip(p, 0.1, 11.2, 0.7, 4.0, GG, -R - 0.12, 0.55, 0.30)
    p.glow(q[0] + 2.0, 0, q[2], L_SICK, 9, 0.8)
    return p


@piece
def big_c():
    """หอศูนย์อาหารเอียง 6 ชั้น ผ้าใบทุกชั้น หน้าต่างอุ่น ป้ายตั้งเรืองแสง ถังน้ำบนยอด"""
    p = Piece("big_c", **BIG)
    r = p.rng
    z, tilt = -1.5, 0.0
    X0 = np.array([0.0, 0.0])
    fl = [(5.4, 4.8, 4.4, 0), (5.0, 4.6, 4.2, 8), (5.3, 4.2, 4.2, -7), (4.4, 4.2, 4.0, 12), (4.6, 3.6, 4.0, -4), (3.6, 3.4, 3.8, 16)]
    for i, (hx, hy, h, rz) in enumerate(fl):
        tilt = 3.0 + 1.6 * i
        with p.at(X0[0], X0[1], z, rz=rz, ry=tilt, rx=-tilt * 0.35):
            p.box(-hx - 0.5, hx + 0.5, -hy - 0.5, hy + 0.5, -0.35, 0.25, CONL, c=0.8, cb=0.5, d=COND)
            p.box(-hx + 0.7, hx - 0.7, -hy + 0.7, hy - 0.7, 0.25, h - 0.3, COND, skip="td", c=0.75, cb=0.5)
            for x in (-hx, hx):
                for y in (-hy, hy):
                    p.box(x - 0.25, x + 0.25, y - 0.25, y + 0.25, 0.25, h - 0.3, CON, skip="td", c=0.8)
            for s_, (w, d) in enumerate(((hx, hy), (hy, hx), (hx, hy), (hy, hx))):
                with p.at(rz=90 * s_):
                    m = 3
                    for k in range(m):                                            # หน้าร้านแต่ละช่อง
                        a, b = -w + 1.0 + (2 * w - 2) * k / m, -w + 1.0 + (2 * w - 2) * (k + 1) / m
                        on = (i * 5 + s_ * 3 + k * 7) % 6
                        cc = (0.85, 0.5, 0.08, 0.65, 0.05, 0.30)[on]
                        p.rect(a + 0.12, b - 0.12, 0.35, h - 1.0, GOD, -d + 0.66, [cc * 0.6, cc * 0.45, cc, cc])
                        if cc > 0.4:
                            p.rect(a + 0.12, b - 0.12, 0.35, 1.25, WOODD, -d + 0.60, 0.9)
                    n = 5
                    for k in range(n):                                            # ผ้าใบ
                        a, b = -w - 0.3 + (2 * w + 0.6) * k / n, -w - 0.3 + (2 * w + 0.6) * (k + 1) / n
                        if (k * 3 + i + s_ * 2) % 9 == 0:
                            continue
                        zz = h - 1.35 + 0.15 * math.sin(k * 2.1 + i)
                        p.poly([(a, -d - 1.0, zz), (b, -d - 1.0, zz), (b, -d + 0.1, h - 0.35), (a, -d + 0.1, h - 0.35)], ((AWR, AWC), (AWB, AWC), (AWR, WOOD))[(i + s_) % 3][k % 2], 0.8, two=True)
            if i in (1, 3, 4):                                                    # ป้ายตั้ง
                with p.at(hx + 0.4, -hy - 0.2, 0.2, rz=(0, 20, -15)[i % 3]):
                    for q in (0, 180):
                        with p.at(1.0, 0, 0, rz=q):
                            p.prism([(-0.85, -1.0), (0.85, -1.0), (0.85, 4.0), (-0.85, 4.0)], -0.22, 0, IRON, c=1.2)
                            sl, dm = ((GG, GGD), (GO, GOD))[i % 2]
                            stroke(p, chamfer(-0.7, 0.7, -0.85, 3.85, 0.2), 0.10, sl, -0.25, closed=True, c=0.5)
                            for k in range(3):
                                glyph(p, i * 2 + k * 3, 0, 3.0 - k * 1.5, 1.05, sl if k != 1 else dm, -0.26, 0.14, 0.8 if k != 1 else 0.35)
        ax, ay = math.sin(math.radians(tilt)), math.sin(math.radians(tilt * 0.35))
        X0 = X0 + np.array([ax, ay]) * h
        z += h * math.cos(math.radians(tilt))
    with p.at(X0[0], X0[1], z, ry=14, rx=-5):                                      # ยอด: ดาดฟ้า ถังน้ำ ร่ม
        p.box(-3.9, 3.9, -3.6, 3.6, -0.35, 0.2, CONL, c=0.8, cb=0.5)
        p.lathe([(1.5, 1.4), (1.5, 3.6), (0.3, 4.4)], RUST, 9, (-1.4, 0.8, 0), caps=(True, True), angle=35)
        for x, y in ((-2.3, -0.1), (-0.5, -0.1), (-2.3, 1.7), (-0.5, 1.7)):
            p.tube([(x, y, 0.2), (x, y, 1.5)], 0.10, IRON, 3, c=1.3)
        p.tube([(2.0, -1.6, 0.2), (2.1, -1.6, 2.9)], 0.09, IRON, 4, c=1.3)
        with p.at(2.1, -1.6, 2.4, ry=8):
            canopy(p, 1.9, 0.8, 8, (AWR, AWC), 0.3, 0.58, miss=(3,))
        p.tube([(0.6, 2.6, 0.2), (0.6, 2.6, 5.4)], 0.08, IRON, 3, c=1.3)
        octa(p, 0.6, 2.6, 5.6, 0.30, GR, 1.0, 1.0)
    for a, b in (((-6.2, -4.6, 2.0), (-1.5, -5.6, 14.5)), ((-6.0, 3.2, 1.0), (0.5, 4.8, 17.0))):       # ท่อเลื้อยข้างตึก
        m = (np.asarray(a) + b) / 2 + (-1.0, -0.8 if a[1] < 0 else 0.8, 0)
        p.tube([a, tuple(m), b], 0.42, PIPE, 6, angle=60)
    return p


if __name__ == "__main__":
    run(NAME, ROWS, REG)
