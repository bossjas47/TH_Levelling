"""ชุดดันเจียน `kit_C` เหมืองใต้ตึกระฟ้า: หลุมฐานรากตึกเก้าสิบชั้นที่ขุดลึกจนกลายเป็นเหมืองผลึก

รัน:  blender -b --factory-startup -P art/kits/kit_C.py      (ลองงานบางชิ้น: ดูหัวไฟล์ kit_common.py)
ผลลัพธ์: art/out/kit_C.glb -> public/models/kit_C.glb · art/blend/kit_C.blend · art/meta/kit_C.json
ชิ้นงานและงบอยู่ใน art/README.md ข้อ 4   เครื่องหมายบนป้ายคิดขึ้นเองทุกตัว ไม่มีข้อความหรือยี่ห้อจริง
เรื่อง: เสาเข็มต้นสุดท้ายไปโดนบางอย่างที่ตอกกลับ ผลึกม่วงจึงดันทุกอย่างขึ้นจากข้างล่าง
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_common import (Piece, arcpts, bez, cable, ccw, chamfer, chunk, circle, crack, crate, drip, fill, floor, garc, glyph, inset, jag, light_disc,  # noqa: E402,F401
                        np, octa, panel, ring, sector, slab, stroke, tideline, unit, wheel)
from kit_more import chevron, crystal, hoop, on_cyl, rebar, run, tape, vein  # noqa: E402,F401

NAME = "kit_C"

# ---------------------------------------------------------------- ช่องสี
CON, CONL, COND, GAP, TIM, TIMD, RUST, RUSTL, IRON, PRIM = range(10)
HAZ, BLK, ORG, TEAL, WHT, NET, DIRT, ROCK, SHT, BAG = range(10, 20)
RUB = BLK
STEEL, RAIL, CRYG, MUD = range(20, 24)
GV, GVD, GVH, GO, GOD, GB, GH, GVM = range(24, 32)

BASE = {
    CON: "#686f63", CONL: "#96998a", COND: "#434746", GAP: "#131118", TIM: "#94793f", TIMD: "#54442b", RUST: "#7c4c2c", RUSTL: "#b87a3e", IRON: "#343842", PRIM: "#99482c",
    HAZ: "#d3ac35", BLK: "#1c1b21", ORG: "#cf7030", TEAL: "#3a7270", WHT: "#b9b8a0", NET: "#2c6a58", DIRT: "#575040", ROCK: "#3d3a4a", SHT: "#54646a", BAG: "#a59f82",
    STEEL: "#828a8c", RAIL: "#a1a2a4", CRYG: "#573290", MUD: "#231d2c",
    GV: "#c77dff", GVD: "#6a32b4", GVH: "#f3e2ff", GO: "#ff9a4a", GOD: "#a4602f", GB: "#ffdcae", GH: "#ff5c26", GVM: "#9a52e6",
}
ROWS = [("pit", BASE)]
CR = (GV, GVD, GVH)                # ชุดสีผลึก

L_VIO = (0.66, 0.34, 1.0)         # แสงอบจากผลึก
L_ORG = (1.0, 0.58, 0.26)         # แสงอบจากโคมงาน
VIO, AMB = "#c77dff", "#ff9a4a"

REG = {}


def piece(fn):
    REG[fn.__name__] = fn
    return fn


WARM = ((0.052, 0.033, 0.058), (0.110, 0.062, 0.058), (0.250, 0.135, 0.070))      # แสงโคมบนปูน นอก -> ใน (คูณสี GB ให้เหมือนปูนโดนไฟ ไม่ใช่สีทา)


def halo(p, x, z, r, y=-0.004, k=1.0):
    """วงแสงโคมงานบนผนัง"""
    light_disc(p, x, z, r, GB, [tuple(v * k for v in c) for c in WARM], y)


# ================================================================ พื้น 4×4 ม. ผิวบน z = 0
FLOOR = dict(budget=100, amb=(0.72, 0.72, 0.72), aok=0.75, aod=0.4, ground=None)
SLAB = dict(gap=0.03, bev=0.032, depth=0.02, edge=CONL, cb=0.6, lim=2.0)
FREE = {k: v for k, v in SLAB.items() if k != "lim"}


def base(p, c=0.6, slot=GAP):
    """ก้นร่องใต้แผ่นพื้น: แผ่นเดียวเต็มช่อง ขอบมีแค่ 4 จุด จึงต่อกับทุกแผ่นไม่มีรอยแตก"""
    p.poly([(-2, -2, -0.035), (2, -2, -0.035), (2, 2, -0.035), (-2, 2, -0.035)], slot, c)


def pilehead(p, x, y, r, z=0.004, n=12, c=0.62, bars=6, ph=0.2, gap=GAP):
    """หัวเสาเข็มที่เทปูนเสมอพื้น: ร่องรอบ หน้าตัดหยาบ ตอเหล็กเส้น"""
    with floor(p, z, x, y):
        fill(p, circle(0, 0, r, n, ph), gap, 0.9)
        fill(p, circle(0, 0, r * 0.94, n, ph), CONL, c, -0.003)
        for k in range(bars):
            a = 2 * math.pi * k / bars + ph
            fill(p, circle(r * 0.70 * math.cos(a), r * 0.70 * math.sin(a), r * 0.075, 4, a), RUST, 0.8, -0.006)


@piece
def floor_a():
    """พื้นปูนเทสามครั้ง รอยต่อเทไม่ตรงกัน หัวเสาเข็มเสมอพื้น รอยแตก"""
    p = Piece("floor_a", **FLOOR)
    base(p)
    slab(p, [(-2, -2), (0.15, -2), (0.15, -0.5), (0.0, 0.3), (-2, 0.3)], CON, c=0.92, **SLAB)
    slab(p, [(0.15, -2), (2, -2), (2, -0.5), (0.15, -0.5)], CON, c=0.76, **SLAB)
    slab(p, [(0.15, -0.5), (2, -0.5), (2, 2), (-0.35, 2), (0.0, 0.3)], CON, c=0.98, **SLAB)
    slab(p, [(-2, 0.3), (0.0, 0.3), (-0.35, 2), (-2, 2)], CON, z=-0.010, c=0.70, **SLAB)
    pilehead(p, 1.02, 0.80, 0.50, c=0.60, bars=5, gap=COND)
    with floor(p, 0.003):
        crack(p, [(-1.98, -0.9), (-1.5, -0.62), (-1.22, -0.92), (-0.72, -0.70), (-0.5, -0.24)], 0.036, GAP, 0)
        stroke(p, [(-1.15, 1.02), (-1.15, 1.42)], 0.032, HAZ, c=0.36)                 # กากบาทสำรวจ
        stroke(p, [(-1.35, 1.22), (-0.95, 1.22)], 0.032, HAZ, c=0.36)
    return p


@piece
def floor_b():
    """แผ่นเหล็กทางรถทับบ่อโคลน ไม้กระดานพาดข้าง"""
    p = Piece("floor_b", **FLOOR)
    base(p, 0.9, DIRT)
    q = [(-1.45, -1.62), (0.2, -1.52), (1.55, -1.66), (1.66, 0.3), (1.5, 1.55), (0.1, 1.66), (-1.6, 1.5), (-1.5, 0.2)]
    for o, c, only in (([(-2, -2), (0.2, -2), (0.2, -1.52), (-1.45, -1.62), (-2, -1.62)], 0.92, (2,)),
                       ([(0.2, -2), (2, -2), (2, 0.3), (1.66, 0.3), (1.55, -1.66), (0.2, -1.52)], 0.78, (3, 4)),
                       ([(2, 0.3), (2, 2), (0.1, 2), (0.1, 1.66), (1.5, 1.55), (1.66, 0.3)], 0.96, (3, 4)),
                       ([(0.1, 2), (-2, 2), (-2, -1.62), (-1.45, -1.62), (-1.5, 0.2), (-1.6, 1.5), (0.1, 1.66)], 0.84, (3, 4, 5))):
        slab(p, o, CON, c=c, only=only, **FREE)
    with p.at(-0.30, -0.35, -0.012, rz=4):                                       # แผ่นเหล็กลายกันลื่น
        slab(p, [(-1.12, -1.12), (1.12, -1.12), (1.12, 1.10), (-1.12, 1.10)], IRON, c=1.25, edge=RUSTL, cb=0.5, gap=0, bev=0.03, depth=0.022)
        with floor(p, 0.003):
            for i in range(4):
                for k in range(3):
                    x, z = -0.84 + i * 0.56, -0.74 + k * 0.72
                    s = 0.13 if (i + k) % 2 else -0.13
                    stroke(p, [(x - 0.13, z - s), (x + 0.13, z + s)], 0.05, STEEL, c=0.42)
    for i, (y, a, c) in enumerate(((1.02, 2, 0.95), (1.32, -3, 0.78))):           # กระดาน
        with p.at(0.05, y, 0.0, rz=a):
            slab(p, [(-1.42, -0.12), (1.40, -0.12), (1.40, 0.12), (-1.42, 0.12)], TIM, c=c, edge=TIMD, cb=0.6, gap=0, bev=0.02, depth=0.03)
    return p


@piece
def floor_c():
    """ปากเสาเข็มเจาะที่ไม่เคยเทปูน: ผลึกโตขึ้นมาถึงตะแกรงเหล็กเส้น"""
    p = Piece("floor_c", light={"color": VIO, "z": 0.1, "range": 5.5}, **FLOOR)
    base(p)
    n, R, q = 12, 0.86, 1.14
    A = [(R * math.cos(2 * math.pi * k / n), R * math.sin(2 * math.pi * k / n)) for k in range(n)]
    for i in range(4):
        with p.at(rz=90 * i):
            o = inset([(q, 0), (q, q), (0, q)] + [A[k] for k in (3, 2, 1, 0)], 0.008)
            p.poly([(x, y, 0) for x, y in o], CON, (0.98, 0.84, 0.92, 0.80)[i])
            slab(p, [(-q, q), (2, q), (2, 2), (-q, 2)], CON, c=(0.78, 0.95, 0.70, 0.88)[i], **SLAB)
    with floor(p):
        ring(p, 0.72, 0.845, n, RUSTL, 0.0, 0.72, c1=0.9)
        fill(p, circle(0, 0, 0.72, 8, 0.2), GVD, [0.16, 0.10, 0.20, 0.34, 0.30, 0.18, 0.12, 0.10], 0.022)
        for x, z, r, a, k in ((-0.20, 0.16, 0.34, 0.3, 0.9), (0.28, -0.10, 0.27, 1.1, 0.7), (-0.10, -0.38, 0.20, 0.0, 0.6)):   # ยอดผลึกมองจากบน
            o = circle(x, z, r, 5, a)
            t = (x + r * 0.25, z + r * 0.2)
            for i in range(5):
                fill(p, [o[i], o[(i + 1) % 5], t], (GV, GVM, GVD, GVD, GV)[i], [0.55 * k, 0.55 * k, k], 0.012)
        for i, (a, b) in enumerate((((-0.34, -0.74), (-0.30, 0.74)), ((0.16, -0.80), (0.12, 0.80)), ((-0.76, -0.22), (0.76, -0.16)), ((-0.72, 0.34), (0.70, 0.40)))):
            stroke(p, [a, b], 0.045, RUST, -0.003 * i, c=0.9)
    return p


# ================================================================ ผนัง 4 ม. ระหว่างเสาเหล็ก H
H = 7.4
FOOT = [(-0.30, 0.0), (-0.30, 0.20), (-0.23, 0.28), (0.0, 0.32)]
FX, FR, FY = 1.80, 1.88, -0.26                          # ขอบปีกเสา H แนวผนังหลังเสา หน้าปีก
WT = 3.24                                               # ใต้คานรัดรอบ
WALER = [(0.0, 3.24), (-0.335, 3.24), (-0.335, 3.31), (-0.15, 3.33), (-0.15, 3.63), (-0.335, 3.65), (-0.335, 3.72), (0.0, 3.78)]
UPPER = [(0.0, 3.78), (-0.03, 5.3), (-0.24, H)]
FADE = [(0, 1.0), (2.4, 1.0), (3.4, 0.66), (4.6, 0.30), (6.0, 0.10), (7.4, 0.026)]


def soldier(p, sides=(-1, 1)):
    """เสา H ครึ่งซีกที่ขอบซ้ายขวา: ปีกหน้า ร่องมืดหลังปีก ลายเตือนรูปบั้งพอดีรอยต่อ"""
    Z = [(0.27, FY), (0.44, FY), (1.66, FY), (WT, FY), (5.3, FY), (H, -0.34)]
    for sg in sides:
        with p.at(mx=sg < 0):
            for (z0, y0), (z1, y1), sl in zip(Z, Z[1:], (RUST, BLK, RUST, IRON, IRON)):
                p.poly([(FX, y0, z0), (2, y0, z0), (2, y1, z1), (FX, y1, z1)], sl, 1.2 if sl == BLK else 1.0)
                p.poly([(FX, y0 + 0.055, z0), (FX, y0, z0), (FX, y1, z1), (FX, y1 + 0.055, z1)], RUSTL if sl != IRON else IRON, 0.8)
            p.poly([(FR, 0.06, 0.27), (FR, FY + 0.05, 0.27), (FR, FY + 0.05, WT), (FR, 0.06, WT)], GAP, 1.4)
            p.poly([(FR, 0.06, WT), (FR, FY + 0.05, WT), (FR, -0.29, H), (FR, 0.06, H)], GAP, 1.2)
            for i in range(4):
                z = 0.44 + i * 0.305
                q = [(FX, z), (2, z + 0.13), (2, min(z + 0.285, 1.66)), (FX, z + 0.155)]
                fill(p, q, HAZ, (0.62, 0.55, 0.66, 0.50)[i], FY - 0.004)


def waler(p, X=(-2, 0, 2), stiff=(-0.9, 0.9), c=1.0):
    p.profile(WALER, list(X), [PRIM, PRIM, IRON, PRIM, IRON, PRIM, PRIM], c)
    for x in stiff:
        p.poly([(x + 0.03, -0.31, 3.31), (x + 0.03, -0.31, 3.65), (x - 0.03, -0.31, 3.65), (x - 0.03, -0.31, 3.31)][::-1], PRIM, 1.0 * c)
        for sg in (-1, 1):
            q = [(x + sg * 0.03, -0.15, 3.31), (x + sg * 0.03, -0.31, 3.31), (x + sg * 0.03, -0.31, 3.65), (x + sg * 0.03, -0.15, 3.65)]
            p.poly(q if sg < 0 else q[::-1], PRIM, 0.75 * c)


def plain_bay(p, cx):
    """ผนังเปล่า 1 ช่วง ใช้คำนวณแสงที่ขอบรอยต่อ"""
    with p.at(cx):
        p.profile(FOOT, [-2, 2], CON)
        p.rect(-FR, FR, 0.32, WT, CON)
        soldier(p)
        waler(p, (-2, 2), ())
        p.profile(UPPER, [-FR, FR], COND)


WALL = dict(budget=450, amb=(0.50, 0.50, 0.52), aod=0.8, aok=0.92, fade=FADE, lock=(2.0, plain_bay))


def foot(p, X=(-2, -0.6, 0.7, 2), stones=()):
    """ฐานปูน + เศษหินกอง"""
    p.profile(FOOT, list(X), [COND, CONL, CON], 0.95)
    for x, r, h in stones:
        chunk(p, x, -0.20, 0.24, r, h, ROCK if h > 0.13 else COND, 5, c=(0.7, 1.1), top=CON, squash=0.5)


def upper(p, X=(-FR, 0, FR), anchor=0.0, c=1.0):
    """ผนังบนมืด + หัวสมอยึดดิน"""
    p.profile(UPPER, list(X), COND, c)
    if anchor is not None:
        for x in (anchor - 0.95, anchor + 0.95):
            with p.at(x, -0.02, 4.55, rx=-10):
                panel(p, -0.24, 0.24, -0.24, 0.24, 0.09, 0.05, IRON, c=1.4)


def cagelamp(p, x, z, y=0.0, r=0.12, on=True, k=1.0):
    """โคมงานในกรง ยื่นจากผนัง (~46 tris)"""
    with p.at(x, y, z, rx=22):
        p.lathe([(r * 1.35, 0.0), (r * 1.35, 0.05), (r, 0.08)], IRON, 6, (0, 0.03, 0), axis=(0, -1, 0), caps=(False, True), angle=30, c=1.3)
        p.lathe([(r * 0.92, 0.05), (r * 0.86, 0.15), (r * 0.40, 0.215)], GB if on else WHT, 6, axis=(0, -1, 0), caps=(False, True), angle=60, c=[0.75 * k, 1.0 * k, 1.0 * k] if on else 0.4)
        for rz in (90,):
            with p.at(ry=rz):
                p.poly([(-r * 1.12, -0.05, -0.014), (-r * 1.12, -0.05, 0.014), (-r * 0.95, -0.19, 0.014), (-r * 0.95, -0.19, -0.014)], IRON, 1.4, two=True)
                p.poly([(-r * 0.95, -0.19, -0.014), (r * 0.95, -0.19, -0.014), (r * 0.95, -0.19, 0.014), (-r * 0.95, -0.19, 0.014)], IRON, 1.0)
                p.poly([(r * 1.12, -0.05, -0.014), (r * 1.12, -0.05, 0.014), (r * 0.95, -0.19, 0.014), (r * 0.95, -0.19, -0.014)], IRON, 1.4, two=True)


@piece
def wall_a():
    """ปูนหล่อลายไม้แบบ รอยต่อเทเหลื่อม หลุมปูนกะเทาะเห็นเหล็กเส้นกับผลึก โคมงานส้ม"""
    p = Piece("wall_a", **WALL)
    r = p.rng
    foot(p, stones=((-0.55, 0.16, 0.16),))
    soldier(p)
    p.rect(-FR, FR, 0.31, WT, COND, 0.0, 0.72)
    n, h = 8, (WT - 0.32) / 8
    cuts = (0.35, -0.75, 0.9, -0.2, -0.9, 0.55, -0.35, 0.8)
    for k in range(n):                                                            # แผ่นไม้แบบ
        z0, z1 = 0.32 + k * h + 0.011, 0.32 + (k + 1) * h - 0.011
        for a, b in ((-FR, cuts[k] - 0.012), (cuts[k] + 0.012, FR)):
            p.rect(a, b, z0, z1, CON, -0.014, r.uniform(0.74, 0.86) if k < 4 else r.uniform(0.92, 1.06))
    zj = 0.32 + 4 * h                                                              # รอยต่อเทปูน น้ำปูนไหลย้อย
    tideline(p, [(-FR, zj), (-1.1, zj + 0.05), (-0.3, zj - 0.03), (0.42, zj + 0.03)], 0.055, CONL, -0.020, 0.92)
    for x, w, L in ((-1.45, 0.15, 0.62), (-0.12, 0.13, 0.50)):
        drip(p, x, zj, w, L, CONL, -0.018, 0.86, 0.72)
    for x, z in ((-1.25, 0.88), (-0.10, 2.60)):                                    # รูยึดแบบ
        fill(p, circle(x, z, 0.045, 4), GAP, 1.2, -0.019)
    # รอยแยกจากโคนถึงคานรัด ผลึกดันขึ้นมาจากข้างล่าง
    zz = (0.32, 0.72, 1.06, 1.44, 1.84, 2.26, 2.70, WT)
    lf = (0.60, 0.76, 0.58, 0.84, 0.76, 1.00, 0.94, 1.12)
    rt = (1.58, 1.38, 1.52, 1.24, 1.36, 1.14, 1.20, 1.17)
    for i in range(7):
        fill(p, [(lf[i], zz[i]), (rt[i], zz[i]), (rt[i + 1], zz[i + 1]), (lf[i + 1], zz[i + 1])], GAP, 1.0, -0.018)
        if i < 5:
            g = lambda k: (lf[k] * 0.78 + rt[k] * 0.22, lf[k] * 0.24 + rt[k] * 0.76)          # noqa: E731
            (a0, b0), (a1, b1) = g(i), g(i + 1)
            k0, k1 = 0.42 - 0.07 * i, 0.42 - 0.07 * (i + 1)
            fill(p, [(a0, zz[i]), (b0, zz[i]), (b1, zz[i + 1]), (a1, zz[i + 1])], GVD, [k0, k0, k1, k1], -0.022)
    for x, z, u, v in ((0.76, 0.72, -0.17, 0.10), (1.36, 1.84, 0.16, 0.14), (0.84, 1.44, -0.16, 0.12)):       # ขอบปูนบิ่น
        fill(p, [(x, z - 0.15), (x + u, z + v * 0.3), (x + u * 0.2, z + abs(v) + 0.12)], CONL, 0.95, -0.020)
    for x, dx, dz, L, q, n_ in ((1.06, 0.02, 1.0, 1.10, 0.135, 5), (0.80, -0.42, 0.9, 0.66, 0.095, 4), (1.32, 0.45, 0.85, 0.72, 0.10, 4), (1.18, 0.30, 0.45, 0.42, 0.075, 4)):
        crystal(p, (x, -0.02, 0.24), (dx, -0.24 if dz > 0.5 else -0.5, dz), L, q, CR, n_, 0.95)
    for z, b_, xa, xb in ((1.24, 0.12, 0.50, 1.60), (1.80, 0.17, 0.66, 1.50), (2.32, 0.08, 0.88, 1.36)):      # เหล็กเส้นขวางรอยแยก
        p.tube([(xa, -0.01, z), ((xa + xb) / 2, -b_, z + 0.03), (xb, -0.01, z - 0.02)], 0.022, RUSTL, 3)
    # โคมงาน + สายไฟ
    halo(p, -0.72, 2.42, 0.80, y=-0.022)
    for k in (4, 5, 6, 7):                                                        # ร่องไม้แบบต่อเนื่องผ่านวงแสง
        z = 0.32 + k * h
        e = math.sqrt(max(0.0, 0.70 ** 2 - (z - 2.42) ** 2))
        p.rect(-0.72 - e, -0.72 + e, z - 0.011, z + 0.011, GAP, -0.036, 1.0)
    cagelamp(p, -0.72, 2.62)
    p.tube([(-0.72, -0.03, 2.74), (-0.72, -0.03, WT)], 0.022, RUB, 4, c=1.5)
    p.glow(-0.72, -0.35, 2.45, L_ORG, 2.4, 0.9)
    p.glow(1.06, -0.45, 0.95, L_VIO, 1.6, 1.0)
    glyph(p, 5, -1.36, 1.20, 0.32, HAZ, -0.020, 0.13, 0.55)                        # พ่นเครื่องหมายช่าง
    waler(p)
    upper(p, anchor=0.0)
    return p


@piece
def wall_b():
    """เข็มพืดเหล็กถูกผลึกดันจนฉีก แผ่นเหล็กบานออกเป็นกลีบ"""
    p = Piece("wall_b", light={"color": VIO, "x": 0.0, "y": -0.9, "z": 1.7, "range": 6}, **WALL)
    r = p.rng
    foot(p, X=(-2, 0, 2), stones=((-1.0, 0.17, 0.18), (0.95, 0.14, 0.14)))
    soldier(p)
    # ลอนเหล็ก: หน้า ลาด ใน ลาด
    N, per = 5, 2 * FR / 5
    yf, yb = -0.15, 0.09
    hole = lambda x: max(0.0, 1 - (abs(x - 0.02) / 1.0) ** 2.2)          # noqa: E731
    X, Y = [], []
    for i in range(N):
        a = -FR + i * per
        X += [a, a + per * 0.36, a + per * 0.50, a + per * 0.86]
        Y += [yf, yf, yb, yb]
    X.append(FR)
    Y.append(yf)
    for i in range(len(X) - 1):
        (xa, ya), (xb, yb_) = (X[i], Y[i]), (X[i + 1], Y[i + 1])
        m = (xa + xb) / 2
        k = 1.0 if i % 4 == 0 else 0.60 if i % 4 == 2 else 0.78
        g = hole(m)
        lo, hi = 1.78 - 0.80 * g, 1.78 + 0.92 * g
        segs = [(0.31, lo + r.uniform(-0.10, 0.10)), (hi + r.uniform(-0.12, 0.12), WT)] if g > 0.12 else [(0.31, 1.7), (1.7, WT)]
        for j, (z0, z1) in enumerate(segs):
            p.poly([(xa, ya, z0), (xb, yb_, z0), (xb, yb_, z1), (xa, ya, z1)], RUST if j == 0 and (i * 5) % 7 < 4 else SHT, k)
            if g > 0.12 and i % 4 != 2:                                           # กลีบเหล็กฉีก พับบานออกจากขอบโพรง
                ze, sg = (z1, -1) if j == 0 else (z0, 1)
                L = (0.44 if i % 4 == 0 else 0.30) * r.uniform(0.85, 1.15)
                tx = m + (m - 0.02) * 0.22
                q = [(xa, ya, ze), (xb, yb_, ze), (tx + (xb - xa) * 0.18, -0.335, ze + sg * L), (tx - (xb - xa) * 0.25, -0.30, ze + sg * L * 0.72)]
                p.poly(q, RUSTL, [0.55, 0.55, 1.1, 1.0], two=True)
    # โพรงหลังแผ่น
    fill(p, [(-1.12, 0.80), (1.12, 0.80), (1.12, 2.90), (-1.12, 2.90)], GVD, [0.10, 0.10, 0.03, 0.03], 0.62)
    fill(p, circle(0.02, 1.62, 0.72, 8, 0.3), GVD, [0.42, 0.30, 0.20, 0.20, 0.26, 0.42, 0.55, 0.55], 0.60)
    p.poly([(-1.12, 0.62, 0.80), (-1.12, 0.05, 0.80), (1.12, 0.05, 0.80), (1.12, 0.62, 0.80)], GVD, 0.22)
    for x, z, d, L, q, n, k in ((0.02, 1.02, (0.05, -0.22, 1.0), 1.42, 0.20, 6, 1.0), (-0.34, 1.10, (-0.50, -0.26, 0.9), 1.02, 0.145, 5, 0.85), (0.40, 1.08, (0.55, -0.24, 0.85), 1.08, 0.15, 5, 0.85),
                                (-0.14, 0.98, (-0.15, -0.55, 0.55), 0.62, 0.11, 5, 1.0), (0.24, 0.98, (0.35, -0.6, 0.42), 0.50, 0.09, 4, 0.9), (-0.52, 1.10, (-0.95, -0.35, 0.25), 0.55, 0.09, 4, 0.7)):
        crystal(p, (x, 0.18, z), d, L, q, CR, n, k, core=n > 4 or x > 0)
    p.glow(0, -0.55, 1.6, L_VIO, 2.7, 1.25)
    p.glow(0, -0.5, 0.7, L_VIO, 1.6, 0.6)
    # แถบเตือนขึงหน้าโพรง
    tape(p, (-1.84, -0.30, 1.34), (-0.70, -0.345, 1.02), 0.085, (HAZ, BLK), 0.05, 5, 0.02)
    tape(p, (0.62, -0.345, 0.78), (1.84, -0.30, 1.52), 0.085, (HAZ, BLK), 0.05, 5, 0.02)
    with p.at(1.30, -0.17, 2.42, ry=5):                                           # ป้ายเตือน
        o = [(-0.26, -0.22), (0.26, -0.22), (0.0, 0.26)]
        fill(p, o, BLK, 1.4, -0.012)
        fill(p, inset(o, 0.035), HAZ, 0.85, -0.016)
        glyph(p, 2, 0.0, -0.06, 0.23, BLK, -0.020, 0.16)
    waler(p, stiff=())
    upper(p, anchor=0.0)
    return p


@piece
def wall_c():
    """ปากอุโมงค์เหมืองเจาะทะลุแผงไม้กันดิน กรอบไม้ซ้อนลึก รางวิ่งเข้าไปหาแสงม่วง"""
    p = Piece("wall_c", light={"color": AMB, "x": 0.0, "y": -0.8, "z": 2.3, "range": 5.5}, **WALL)
    r = p.rng
    # ฐานปูนขาดตรงปากอุโมงค์
    for a, b in ((-2, -1.36), (1.36, 2)):
        p.profile(FOOT, [a, b], [COND, CONL, CON], 0.95)
        e = b if a < 0 else a
        q = [(e, -0.30, 0.0), (e, 0.0, 0.0), (e, 0.0, 0.32), (e, -0.23, 0.28), (e, -0.30, 0.20)]
        p.poly(q if a < 0 else q[::-1], CON, 0.7)
    soldier(p)
    # แผงไม้กันดิน
    n = 8
    h = (WT - 0.32) / n
    for k in range(n):
        z0, z1 = 0.32 + k * h, 0.32 + (k + 1) * h
        tl = r.uniform(-0.02, 0.02)
        ops = ((-FR, -1.22), (1.22, FR)) if z0 < 2.55 else ((-FR, FR),)
        for a, b in ops:
            p.poly([(a, -0.02 - r.uniform(0, 0.03), z0 + 0.012 + tl), (b, -0.02 - r.uniform(0, 0.03), z0 + 0.012 - tl), (b, -0.02, z1 - 0.012), (a, -0.02, z1 - 0.012)], TIM if (k * 3 + (a > 0)) % 4 else TIMD, r.uniform(0.62, 0.86))
    p.wall(-FR, FR, 0.0, WT, GAP, holes=[(-1.24, 1.24, -1, 2.62)], y=0.02, c=1.0)
    # กรอบไม้สามชั้นถอยลึก
    fr = [(-0.10, 1.22, 2.62, 0.20, 1.0), (0.42, 1.04, 2.34, 0.15, 0.62), (0.86, 0.90, 2.12, 0.12, 0.40)]
    for y, w, zt, t, c in fr:
        for sg in (-1, 1):
            with p.at(mx=sg < 0):
                p.loft([[(w - t * 0.1 + 0.10, y - 0.10, 0), (w + t + 0.10, y - 0.10, 0), (w + t + 0.10, y + 0.08, 0), (w - t * 0.1 + 0.10, y + 0.08, 0)][::1],
                        [(w - t, y - 0.10, zt), (w, y - 0.10, zt), (w, y + 0.08, zt), (w - t, y + 0.08, zt)]], TIM, angle=20, c=[c * 0.9, c])
        p.box(-w - 0.26, w + 0.26, y - 0.13, y + 0.10, zt, zt + t * 1.25, TIM, skip="b", c=c * 1.02, cb=c * 0.8)
    for (y0, w0, zt0, t0, c0), (y1, w1, zt1, t1, c1) in zip(fr, fr[1:] + [(1.15, 0.80, 1.98, 0, 0.3)]):     # ผนังไม้ข้างในอุโมงค์
        for sg in (-1, 1):
            with p.at(mx=sg < 0):
                for k in range(2):
                    za, zb = zt0 * k / 2, zt0 * (k + 1) / 2
                    xa, xb = w0 + 0.05, w1 + 0.05
                    p.poly([(xb, y1, za * zt1 / zt0), (xa, y0, za), (xa, y0, zb), (xb, y1, zb * zt1 / zt0)], TIMD, [c1 * 0.9, c0 * 0.8, c0 * 0.7, c1 * 0.8])
        p.poly([(-w0 - 0.05, y0, zt0 + 0.02), (w0 + 0.05, y0, zt0 + 0.02), (w1 + 0.05, y1, zt1 + 0.02), (-w1 - 0.05, y1, zt1 + 0.02)][::1], TIMD, [c0 * 0.5] * 2 + [c1 * 0.5] * 2)
    # ปลายอุโมงค์: แสงม่วงลึก ๆ
    fill(p, [(-0.86, 0), (0.86, 0), (0.80, 2.02), (-0.80, 2.02)], GVD, [0.34, 0.34, 0.05, 0.05], 1.15)
    fill(p, [(-0.52, 0.04), (0.50, 0.04), (0.44, 0.92), (0.10, 1.36), (-0.36, 1.10)], GVD, [0.85, 0.85, 0.45, 0.30, 0.45], 1.14)
    fill(p, [(-0.26, 0.06), (0.24, 0.06), (0.18, 0.62), (-0.06, 0.86), (-0.22, 0.56)], GV, [0.8, 0.8, 0.45, 0.35, 0.45], 1.13)
    for x, z, w in ((-0.62, 0.55, 0.16), (0.60, 0.72, 0.18), (0.44, 0.36, 0.12)):       # เงาผลึกบังแสง
        fill(p, [(x - w, 0.0), (x + w, 0.0), (x + w * 0.5, z * 0.8), (x + (0.1 if x > 0 else -0.1), z)], GAP, 1.0, 1.12)
    # ราง + หมอน + พื้นหิน
    p.poly([(-1.30, -0.30, 0.012), (1.30, -0.30, 0.012), (0.90, 1.15, 0.05), (-0.90, 1.15, 0.05)], DIRT, [0.75, 0.75, 0.5, 0.5])
    for y in (-0.20, 0.16, 0.56, 0.94):
        p.poly([(-0.62, y - 0.07, 0.055), (0.62, y - 0.07, 0.055), (0.62, y + 0.07, 0.06), (-0.62, y + 0.07, 0.06)], TIMD, 1.0)
        p.poly([(-0.62, y - 0.07, 0.0), (0.62, y - 0.07, 0.0), (0.62, y - 0.07, 0.055), (-0.62, y - 0.07, 0.055)], TIMD, 0.6)
    for x in (-0.40, 0.40):
        p.poly([(x - 0.03, -0.33, 0.115), (x + 0.03, -0.33, 0.115), (x * 0.8 + 0.02, 1.13, 0.115), (x * 0.8 - 0.02, 1.13, 0.115)], RAIL, 0.9)
        p.poly([(x - 0.03, -0.33, 0.05), (x + 0.03, -0.33, 0.05), (x + 0.03, -0.33, 0.115), (x - 0.03, -0.33, 0.115)], RUST, 1.0)
        sg = -1 if x > 0 else 1
        q = [(x + sg * 0.03, -0.33, 0.05), (x * 0.8 + sg * 0.02, 1.13, 0.05), (x * 0.8 + sg * 0.02, 1.13, 0.115), (x + sg * 0.03, -0.33, 0.115)]
        p.poly(q if sg > 0 else q[::-1], RUST, 0.8)
    # ป้ายไม้ + โคมงานหน้าปาก
    with p.at(0.06, -0.26, 2.92, ry=-2.5):
        p.prism([(-0.74, -0.17), (0.70, -0.19), (0.76, 0.15), (-0.72, 0.19)], -0.03, 0.02, WHT, IRON, c=0.72)
        for k, x in ((6, -0.46), (0, 0.0), (4, 0.44)):
            glyph(p, k, x, 0, 0.25, PRIM, -0.036, 0.15, 0.9)
    for x in (-1.10, 1.10):
        p.tube([(x, -0.24, 2.60), (x, -0.27, 2.36)], 0.012, RUB, 3)
        octa(p, x, -0.27, 2.24, 0.085, GB, 1.0, 1.35, 5)
        p.glow(x * 0.8, -0.5, 2.15, L_ORG, 2.2, 0.85)
    p.glow(0, 0.75, 0.55, L_VIO, 1.6, 1.0)
    waler(p, X=(-2, 2), stiff=(-1.2, 1.2))
    upper(p, X=(-FR, FR), anchor=None)
    return p


@piece
def corner():
    """ตอม่อมุมหลุม: ปูนลบเหลี่ยม ปลอกเหล็กแดงรับคานรัดรอบ ลายเตือน เหล็กเส้นโผล่ยอด"""
    p = Piece("corner", budget=300, amb=WALL["amb"], aod=0.8, aok=0.92, fade=FADE)
    prof = [(0.0, 0.66, 0.20, COND), (0.24, 0.66, 0.20, CONL), (0.32, 0.58, 0.18, CON), (0.44, 0.58, 0.18, BLK), (1.66, 0.58, 0.18, CON), (3.10, 0.58, 0.18, PRIM), (3.14, 0.68, 0.20, PRIM), (3.80, 0.68, 0.20, PRIM), (3.84, 0.58, 0.18, COND), (5.3, 0.58, 0.18, COND), (7.6, 0.58, 0.18, COND)]
    for (z0, h0, k0, s), (z1, h1, k1, _) in zip(prof, prof[1:]):
        p.loft([[(x, y, z0) for x, y in chamfer(-h0, h0, -h0, h0, k0)], [(x, y, z1) for x, y in chamfer(-h1, h1, -h1, h1, k1)]], s, angle=20, c=[1.2, 1.2] if s == BLK else None)
    for a in range(4):
        with p.at(rz=90 * a):
            for i in range(4):
                z = 0.44 + i * 0.305
                fill(p, [(-0.40, z), (0.0, z + 0.13), (0.0, min(z + 0.285, 1.66)), (-0.40, z + 0.155)], HAZ, 0.58, -0.584)
                fill(p, [(0.40, z), (0.0, z + 0.13), (0.0, min(z + 0.285, 1.66)), (0.40, z + 0.155)], HAZ, 0.58, -0.584)
            for x in (-0.34, 0.34):
                for z in (3.28, 3.66):
                    fill(p, circle(x, z, 0.055, 4, 0.4), IRON, 1.6, -0.690)
        with p.at(rz=45 + 90 * a):
            d = 0.66
            p.poly([(-0.05, -d, 1.7), (0.05, -d, 1.7), (0.05, -d, 3.12), (-0.05, -d, 3.12)], RUST, 0.9)
    return p


# ================================================================ เสากลางห้อง
PILLAR = dict(budget=500, amb=(0.50, 0.50, 0.52), aod=0.8, aok=0.9, fade=FADE)


def shaft(p, prof, n=8, ph=22.5, angle=20):
    """เสาหลายเหลี่ยม prof = [(รัศมี, สูง, ช่องสีของช่วงถัดไป), ...]"""
    for (r0, z0, s), (r1, z1, _) in zip(prof, prof[1:]):
        p.loft([[(r0 * math.cos(math.radians(ph) + 2 * math.pi * i / n), r0 * math.sin(math.radians(ph) + 2 * math.pi * i / n), z0) for i in range(n)],
                [(r1 * math.cos(math.radians(ph) + 2 * math.pi * i / n), r1 * math.sin(math.radians(ph) + 2 * math.pi * i / n), z1) for i in range(n)]], s, angle=angle)


def casing(p, R, z0, tops, n, ph, slot=RUST, rim=RUSTL, th=0.10, c=1.0):
    """ปลอกเหล็กปากฉีก tops = ความสูงปากต่อจุด"""
    A = [math.radians(ph) + 2 * math.pi * i / n for i in range(n)]
    P = lambda i, q, z: (q * math.cos(A[i % n]), q * math.sin(A[i % n]), z)          # noqa: E731
    V = [P(i, R, z0) for i in range(n)] + [P(i, R, tops[i]) for i in range(n)]
    p.mesh(V, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], slot, 45, [0.8 * c] * n + [c] * n)
    for i in range(n):
        j = (i + 1) % n
        p.poly([P(i, R, tops[i]), P(j, R, tops[j]), P(j, R - th, tops[j] - 0.02), P(i, R - th, tops[i] - 0.02)], rim, 1.1 * c)


@piece
def pillar_a():
    """เสาเข็มเจาะยักษ์: ปลอกเหล็กฉีก เนื้อปูนถูกกินจนเหลือกรงเหล็กเส้น ผลึกงอกกลางลำ"""
    p = Piece("pillar_a", r=1.05, light={"color": VIO, "z": 2.0, "range": 6.5}, **PILLAR)
    n, ph = 10, 0.0
    shaft(p, [(1.06, 0.0, COND), (1.06, 0.26, CONL), (0.97, 0.35, CON), (0.80, 0.37, CON)])
    p.lathe([(0.75, 0.36), (0.75, 2.70), (0.52, 3.02), (0.47, 3.46), (0.56, 3.92), (0.75, 4.20), (0.75, 5.7), (0.75, 7.6)], CON, n, caps=(False, False), angle=40, ph=ph,
            c=[1, 1, 0.8, 0.7, 0.8, 1, 1, 1], fslots=[CON, CONL, COND, COND, CONL, CON, COND])
    tops = [2.10, 2.32, 2.02, 2.46, 2.62, 2.30, 1.62, 0.92, 0.84, 1.50]
    casing(p, 0.87, 0.36, tops, n, ph)
    A = [2 * math.pi * i / n for i in range(n)]
    for i in range(n):                                                            # แนวเชื่อม + ขีดวัดความลึก
        j = (i + 1) % n
        if i not in (6, 7, 8):
            p.poly([(0.878 * math.cos(A[k]), 0.878 * math.sin(A[k]), z) for k, z in ((i, 0.98), (j, 1.04), (j, 1.12), (i, 1.06))], RUSTL, 0.8)
        k = i + 0.5
        a = 2 * math.pi * k / n
        if i not in (1, 4, 8):
            b_ = 0.80
            p.tube([(0.73 * math.cos(a), 0.73 * math.sin(a), 2.66), (b_ * math.cos(a), b_ * math.sin(a), 3.45), (0.73 * math.cos(a), 0.73 * math.sin(a), 4.24)], 0.026, RUSTL, 3)
    hoop(p, 0, 0, 3.42, 0.81, 0.04, n, RUST, "z", 0.9)
    with p.at(rz=0):                                                              # รอยแยกด้านหน้า
        for x, z, d, L, q, m in ((0.02, 0.62, (0.05, -0.34, 1.0), 1.55, 0.185, 5), (-0.24, 0.60, (-0.45, -0.42, 0.9), 0.92, 0.12, 5), (0.26, 0.58, (0.55, -0.42, 0.8), 0.98, 0.13, 5), (0.10, 0.50, (0.25, -0.8, 0.35), 0.46, 0.09, 4)):
            crystal(p, (x, -0.66, z), d, L, q, CR, m, 1.0)
    for a, z, d, L, q in ((40, 3.12, (0.5, 0, 0.9), 0.52, 0.09), (160, 3.60, (0.8, 0, -0.5), 0.44, 0.08), (280, 3.22, (0.75, 0, 0.45), 0.42, 0.08)):
        with p.at(rz=a):
            crystal(p, (0.40, 0, z), d, L, q, CR, 4, 0.8)
    p.glow(0, -1.15, 1.2, L_VIO, 2.2, 1.2)
    for a in (40, 160, 280):
        p.glow(0.95 * math.cos(math.radians(a)), 0.95 * math.sin(math.radians(a)), 3.3, L_VIO, 1.2, 0.7)
    return p


def bucket(p, x, y, z, r=0.13, h=0.24, slot=BLK, fill_=CONL, seg=6):
    p.lathe([(r * 0.78, 0), (r, h), (r * 0.84, h - 0.03)], slot, seg, (x, y, z), caps=(False, True), angle=35, c=[0.9, 1.6, 1.0], fslots=[slot, slot, fill_])


def helmet(p, x, y, z, slot=HAZ, r=0.15, rz=0.0, rx=0.0, c=1.0):
    """หมวกนิรภัย (~34 tris)"""
    with p.at(x, y, z, rz=rz, rx=rx):
        p.lathe([(r * 1.22, 0.0), (r, 0.02), (r * 0.80, r * 0.66), (0.0, r * 0.92)], slot, 7, caps=(False, False), angle=60, c=[0.7 * c, c, c, c], sq=(1.0, 1.18))


@piece
def pillar_b():
    """หอนั่งร้านท่อเหล็ก: แผ่นไม้ห้อย ตาข่ายกันฝุ่นขาด บันได โคมงานแขวน"""
    p = Piece("pillar_b", r=1.05, light={"color": AMB, "z": 3.4, "range": 7.5}, **PILLAR)
    q = 0.74
    C4 = [(-q, -q), (q, -q), (q, q), (-q, q)]
    for i, (x, y) in enumerate(C4):
        p.tube([(x, y, 0.10), (x, y, 3.4), (x, y, 7.3)], 0.050, (HAZ, RUST, HAZ, RUST)[i], 3)
        p.box(x - 0.16, x + 0.16, y - 0.16, y + 0.16, 0, 0.10, TIM, skip="d", c=0.8)
    for i in range(4):
        (xa, ya), (xb, yb) = C4[i], C4[(i + 1) % 4]
        for z in (1.02, 2.16, 4.30, 6.40):
            if z == 1.02 and i in (0, 1):
                continue
            p.tube([(xa, ya, z), (xb, yb, z)], 0.036, IRON if z != 1.02 else HAZ, 3, c=1.5)
        for k, (z0, z1) in enumerate(((0.30, 2.10), (2.25, 4.25), (4.4, 6.3))):
            if (i, k) in ((0, 0), (2, 2), (1, 2), (0, 2)):
                continue
            a, b = ((xa, ya, z0), (xb, yb, z1)) if (i + k) % 2 else ((xb, yb, z0), (xa, ya, z1))
            p.tube([a, b], 0.030, IRON, 3, c=1.4)
    for k, y in enumerate((-0.50, -0.02, 0.48)):                                   # กระดานชั้นล่าง (แผ่นหนึ่งหลุดห้อย)
        if k == 0:
            with p.at(-0.10, y, 2.20, ry=24):
                p.box(-0.72, 0.98, -0.20, 0.20, 0, 0.05, TIM, skip="r", c=0.85)
        else:
            p.box(-0.98, 0.95, y - 0.21, y + 0.21, 2.19, 2.24, TIM, c=(1.0, 0.8)[k - 1])
    for k, y in enumerate((-0.50, -0.02, 0.48)):
        p.box(-0.95, 0.95 - 0.1 * k, y - 0.21, y + 0.21, 4.33, 4.38, TIM, skip="lr", c=(0.9, 1.05, 0.8)[k])
    for x in (0.20, 0.56):                                                        # บันได
        p.tube([(x, 0.92, 0.0), (x, 0.80, 4.6)], 0.026, STEEL, 3, c=0.9)
    for i in range(6):
        z = 0.40 + i * 0.68
        p.poly([(0.20, 0.905 - z * 0.026, z), (0.56, 0.905 - z * 0.026, z), (0.56, 0.905 - z * 0.026, z + 0.045), (0.20, 0.905 - z * 0.026, z + 0.045)], STEEL, 0.9, two=True)
    # ตาข่ายกันฝุ่น
    for (xa, ya), (xb, yb), pts in ((C4[3], C4[0], ((0.0, 2.55), (0.28, 2.15), (0.55, 2.72), (0.80, 2.40), (1.0, 2.95))), (C4[1], C4[2], ((0.0, 3.30), (0.35, 2.85), (0.62, 3.35), (1.0, 3.05)))):
        nx, ny = unit(np.array([yb - ya, xa - xb]))
        f = lambda t, z, b=0.0: (xa + (xb - xa) * t + nx * (0.055 + b), ya + (yb - ya) * t + ny * (0.055 + b), z)          # noqa: E731
        for (ta, za), (tb, zb) in zip(pts, pts[1:]):
            bg = 0.09
            p.poly([f(ta, za, bg if 0 < ta < 1 else 0), f(tb, zb, bg if 0 < tb < 1 else 0), f(tb, 4.30), f(ta, 4.30)], NET, [0.75, 0.75, 1.0, 1.0], two=True)
    bucket(p, 0.55, 0.45, 2.24, seg=5)
    helmet(p, -0.45, 0.40, 2.24, HAZ, 0.15, 30)
    # โคมงานแขวน
    p.tube([(-0.1, -0.60, 4.32), (-0.1, -0.60, 3.72)], 0.012, BLK, 3)
    p.lathe([(0.20, 0.0), (0.09, 0.15), (0.04, 0.20)], ORG, 7, (-0.1, -0.60, 3.52), caps=(False, True), angle=40)
    p.lathe([(0.0, -0.12), (0.095, -0.04), (0.08, 0.04)], GB, 6, (-0.1, -0.60, 3.52), caps=(False, False), angle=80)
    p.glow(-0.1, -0.60, 3.30, L_ORG, 2.8, 1.1)
    # แถบเตือนพันรอบ
    tape(p, (-q, -q - 0.05, 1.10), (q, -q - 0.05, 1.02), 0.10, (HAZ, BLK), 0.10, 6, 0.02)
    tape(p, (q + 0.05, -q, 1.02), (q + 0.05, q, 1.16), 0.10, (HAZ, BLK), 0.08, 4, 0.02)
    return p


# ================================================================ ของวาง
PROP = dict(budget=350, amb=(0.56, 0.56, 0.58), aod=0.6, aok=0.9)


def cartwheel(p, x, y, z, r=0.15, sg=-1, seg=6):
    """ล้อเหล็กหันออก sg (16 tris)"""
    p.lathe([(r * 1.18, 0.0), (r * 1.10, 0.035), (r * 0.72, 0.07)], IRON, seg, (x, y, z), axis=(0, sg, 0), caps=(False, True), angle=30, c=[1.0, 1.5, 1.2], fslots=[IRON, STEEL, IRON])


@piece
def prop_a():
    """รถขนแร่ตกราง ผลึกเต็มกระบะยังเรืองอยู่ (ทุบแตก)"""
    p = Piece("prop_a", box=[0.95, 0.55], breakable=True, light={"color": VIO, "z": 1.0, "range": 5}, **PROP)
    for x in (-0.78, -0.02, 0.74):                                                # หมอนกับราง
        with p.at(x, 0, 0, rz=(4, -2, 7)[int(x * 1.3) + 1]):
            p.box(-0.09, 0.09, -0.54, 0.54, 0, 0.07, TIMD, skip="d", c=1.0)
    for y in (-0.36, 0.36):
        with p.at(0, y, 0.07, rz=2 if y > 0 else -1):
            p.box(-1.05, 1.02, -0.032, 0.032, 0.0, 0.065, RUST, skip="d", t=RAIL)
    with p.at(0.08, -0.02, 0.17, ry=9, rz=-7, rx=-3):
        for x in (-0.34, 0.34):
            for sg in (-1, 1):
                cartwheel(p, x, sg * 0.31, 0.13, 0.13, sg)
        p.box(-0.60, 0.60, -0.27, 0.27, 0.17, 0.27, IRON, skip="t", c=1.3)
        rc = lambda a, b, z: [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)]          # noqa: E731
        p.loft([rc(0.40, 0.25, 0.27), rc(0.64, 0.40, 0.52), rc(0.68, 0.43, 0.92)], RUST, angle=15, c=[0.6, 0.95, 1.0])
        p.loft([rc(0.68, 0.43, 0.90), rc(0.735, 0.485, 0.98), rc(0.67, 0.42, 0.98), rc(0.66, 0.41, 0.84)], RUSTL, angle=15, c=[0.6, 1.1, 1.0, 0.4])
        for sg in (-1, 1):                                                        # ซี่ตั้งข้างกระบะ + ลายเตือน
            with p.at(rz=0 if sg < 0 else 180):
                for x in (-0.42, 0.42):
                    p.poly([(x * 1.0 - 0.035, -0.418, 0.53), (x + 0.035, -0.418, 0.53), (x + 0.035, -0.448, 0.90), (x - 0.035, -0.448, 0.90)], IRON, 1.4)
                with p.at(0, -0.438, 0.72, rx=-4):
                    glyph(p, 6, 0, 0, 0.26, HAZ, 0.0, 0.14, 0.75)
        p.poly(rc(0.65, 0.40, 0.86), ROCK, 0.8)
        for x, y, q, h in ((-0.34, 0.12, 0.22, 0.20), (0.34, -0.12, 0.24, 0.22)):
            chunk(p, x, y, 0.82, q, h, ROCK, 5, c=(0.8, 1.3))
        for x, y, d, L, q, m in ((-0.08, -0.05, (-0.10, -0.12, 1.0), 0.74, 0.12, 5), (-0.32, -0.14, (-0.7, -0.35, 0.8), 0.46, 0.085, 4), (0.16, 0.05, (0.45, 0.1, 0.9), 0.56, 0.09, 5), (0.44, 0.12, (0.9, 0.3, 0.6), 0.36, 0.07, 4)):
            crystal(p, (x, y, 0.86), d, L, q, CR, m, 0.95)
        p.glow(0, 0, 1.55, L_VIO, 1.3, 0.9)
        p.glow(0, -0.9, 1.1, L_VIO, 1.1, 0.45)
    crystal(p, (-0.78, -0.40, 0.04), (-0.8, -0.35, 0.25), 0.34, 0.07, CR, 4, 0.8)
    return p


@piece
def prop_b():
    """โม่ปูนที่หยุดหมุนกลางคัน ปูนไหลค้างแข็งจากปากโม่ พลั่วปักคาก้อนปูน"""
    p = Piece("prop_b", box=[0.85, 0.62], **PROP)
    for y in (-0.34, 0.34):
        p.tube([(-0.50, y, 0.0), (0.12, y * 0.86, 0.98), (0.62, y, 0.0)], 0.042, IRON, 3, c=1.5)
        p.tube([(-0.30, y * 0.96, 0.32), (0.45, y * 0.96, 0.32)], 0.030, IRON, 3, c=1.4)
        with p.at(0.60, y * 1.12, 0.17):                                          # ล้อยาง
            p.lathe([(0.17, -0.05), (0.17, 0.05), (0.08, 0.06)], BLK, 7, axis=(0, 1 if y > 0 else -1, 0), caps=(False, True), angle=30, c=[1.0, 1.5, 1.0], fslots=[BLK, BLK, ORG])
    ax = unit((-0.78, -0.30, 0.52))
    p.lathe([(0.17, -0.52), (0.42, -0.30), (0.47, 0.10), (0.27, 0.50), (0.23, 0.48)], ORG, 9, (0.10, 0.0, 1.06), axis=ax, caps=(True, False), angle=42, c=[0.6, 0.9, 1.0, 1.1, 0.6], fslots=[ORG, HAZ, ORG, BLK])
    p.lathe([(0.45, -0.12), (0.53, -0.09), (0.53, 0.01), (0.46, 0.04)], IRON, 9, (0.10, 0.0, 1.06), axis=ax, caps=(False, False), angle=25, c=[1.0, 1.5, 1.5, 1.0])
    m = np.array((0.10, 0.0, 1.06)) + ax * 0.46                                    # ปูนค้างปากโม่ ไหลลงพื้น
    R = [(m + d, w) for d, w in (((0.05, 0.02, 0.02), 0.20), ((-0.13, -0.05, -0.06), 0.18), ((-0.25, -0.09, -0.36), 0.11), ((-0.30, -0.10, -1.24), 0.20))]
    side = unit((0.30, -0.78, 0))
    p.loft([[tuple(c + side * w), tuple(c + np.array([-0.93, -0.36, 0]) * w * 0.55 + np.array([0, 0, 0.02])), tuple(c - side * w), tuple(c + np.array([0.93, 0.36, 0]) * w * 0.4)] for c, w in R], CONL, angle=50, c=[0.8, 1.0, 0.9, 0.75])
    x0, y0 = float(m[0] - 0.30), float(m[1] - 0.10)
    p.lathe([(0.46, 0.0), (0.38, 0.08), (0.0, 0.17)], CONL, 7, (x0, y0, 0), caps=(False, False), angle=45, c=[0.6, 0.85, 1.0], sq=(1.15, 0.85))
    p.box(0.46, 0.80, -0.22, 0.22, 0.52, 0.86, TEAL, skip="", c=0.95, cb=0.6)      # ตู้มอเตอร์
    for i in range(3):
        p.rect(0.51, 0.75, 0.60 + i * 0.08, 0.635 + i * 0.08, BLK, -0.225, 1.0)
    with p.at(0.16, 0.44, 1.0, rz=180):                                           # พวงมาลัยเทโม่
        wheel(p, 0.27, 0.055, 6, HAZ, 2, 0.04, 0.2, 0.9)
    with p.at(x0 - 0.10, y0 - 0.12, 0.08, ry=-13, rx=9):                           # พลั่ว
        p.tube([(0, 0, 0), (0, 0, 1.02)], 0.022, TIM, 3)
        p.poly([(-0.10, -0.01, 0.0), (0.10, -0.01, 0.0), (0.11, -0.01, 0.22), (-0.11, -0.01, 0.22)], STEEL, 0.8, two=True)
        p.box(-0.075, 0.075, -0.02, 0.02, 1.0, 1.04, TIMD, skip="bd", c=1.2)
    return p


def spool(p, R, W, n, core=0.80, cab=BLK, c=1.0, face=TIM, rows=2):
    """ม้วนสายไฟไม้ แกนหมุน = Y กลางที่จุดกำเนิด (~10n tris)"""
    for sg in (-1, 1):
        with p.at(rz=0 if sg < 0 else 180):
            o, i_ = circle(0, 0, R, n, 0.2), circle(0, 0, R * 0.20, 5)
            fill(p, o, face, c, -W / 2 - 0.05)
            for k in range(n):
                j = (k + 1) % n
                p.poly([(o[k][0], -W / 2, o[k][1]), (o[j][0], -W / 2, o[j][1]), (o[j][0], -W / 2 - 0.05, o[j][1]), (o[k][0], -W / 2 - 0.05, o[k][1])], TIMD, 1.1 * c)
            p.poly([(x, -W / 2, z) for x, z in o][::-1], TIMD, 0.55 * c)
            for x in ((-0.36, 0.0, 0.36) if sg < 0 else (0.0,)):
                e = math.sqrt(max(0, 1 - x * x)) * 0.95
                p.rect(x * R - 0.010, x * R + 0.010, -e * R, e * R, GAP, -W / 2 - 0.054, 1.0)
            fill(p, circle(0, 0, R * 0.24, 6, 0.3), IRON, 1.5, -W / 2 - 0.060)
            fill(p, circle(0, 0, R * 0.10, 4), GAP, 1.0, -W / 2 - 0.066)
    p.lathe([(R * core, -W / 2), (R * core * 1.06, 0), (R * core, W / 2)] if rows > 1 else [(R * core, -W / 2), (R * core, W / 2)], cab, 8, axis=(0, 1, 0), caps=(False, False), angle=30, c=[1.3, 2.4, 1.3][:rows + 1])


@piece
def prop_c():
    """ม้วนสายไฟยักษ์ตั้งกลิ้ง ม้วนเล็กนอนเป็นโต๊ะพัก หมวกนิรภัยกับกระติก (ทุบแตก)"""
    p = Piece("prop_c", box=[1.0, 0.58], breakable=True, **PROP)
    with p.at(-0.36, 0.10, 0.70, rz=14):
        spool(p, 0.70, 0.52, 12)
        with p.at(0, -0.32, 0):
            glyph(p, 1, 0.34, 0.36, 0.30, PRIM, 0.0, 0.14, 0.7)
    with p.at(0.62, -0.12, 0.22, rx=90, rz=0):
        spool(p, 0.42, 0.33, 9, face=TEAL, rows=1)
    p.tube([(-0.10, -0.18, 0.28), (-0.02, -0.44, 0.06), (0.30, -0.62, 0.025), (0.72, -0.66, 0.025), (0.95, -0.52, 0.025)], 0.030, BLK, 3, (False, True), c=2.0)
    helmet(p, 0.54, -0.20, 0.44, HAZ, 0.15, 25)
    p.lathe([(0.07, 0.0), (0.07, 0.20), (0.05, 0.27)], PRIM, 5, (0.80, 0.02, 0.44), caps=(False, True), angle=30, fslots=[PRIM, STEEL])
    return p


@piece
def prop_d():
    """ตู้เก็บของคนงานกับเครื่องตอกบัตร: ประตูกลางถูกผลึกดันเปิด บัตรยังเสียบเต็มช่อง"""
    p = Piece("prop_d", box=[0.92, 0.36], light={"color": VIO, "x": -0.15, "y": -0.5, "z": 0.9, "range": 4}, **PROP)
    W, D, Z0, Z1 = 0.44, 0.24, 0.12, 1.86
    with p.at(-0.22, 0.04, 0, ry=-2.5):
        p.box(-0.68, 0.68, -D, D, Z0, Z1, TEAL, skip="fd", c=0.9, cb=0.55)
        for x in (-0.62, 0.62):
            p.box(x - 0.04, x + 0.04, -D + 0.02, D - 0.02, 0, Z0, IRON, skip="td")
        for i in range(3):
            x0 = -0.66 + i * W
            if i == 1:                                                            # ช่องกลางเปิด
                p.rect(x0 + 0.02, x0 + W - 0.02, Z0 + 0.03, Z1 - 0.03, GVD, 0.18, [0.42, 0.42, 0.06, 0.06])
                for a, b in ((x0, x0 + 0.02), (x0 + W - 0.02, x0 + W)):
                    p.rect(a, b, Z0, Z1, TEAL, -D, 0.8)
                p.poly([(x0 + 0.02, 0.18, Z0), (x0 + 0.02, -D, Z0), (x0 + 0.02, -D, Z1), (x0 + 0.02, 0.18, Z1)], GVD, [0.42, 0.20, 0.03, 0.05])
                p.poly([(x0 + W - 0.02, -D, Z0), (x0 + W - 0.02, 0.18, Z0), (x0 + W - 0.02, 0.18, Z1), (x0 + W - 0.02, -D, Z1)], GVD, [0.20, 0.42, 0.05, 0.03])
                continue
            panel(p, x0 + 0.015, x0 + W - 0.015, Z0 + 0.03, Z1 - 0.03, 0.03, 0.02, TEAL, -D, c=(0.95, 0, 0.82)[i])
            for k in range(3):
                p.rect(x0 + 0.13, x0 + W - 0.13, 1.56 + k * 0.07, 1.59 + k * 0.07, BLK, -D - 0.034, 1.0)
            p.rect(x0 + W - 0.10, x0 + W - 0.07, 0.92, 1.08, STEEL, -D - 0.036, 1.0)
            glyph(p, (7, 0, 3)[i], x0 + W / 2, 1.32, 0.18, WHT, -D - 0.034, 0.15, 0.7)
        for x, z, d, L, q, m in ((0.0, 0.16, (0.05, -0.30, 1.0), 1.12, 0.12, 5), (-0.10, 0.16, (-0.22, -0.62, 0.8), 0.66, 0.085, 4), (0.11, 0.16, (0.20, -0.70, 0.55), 0.56, 0.08, 4)):
            crystal(p, (x, 0.02, z), d, L, q, CR, m, 0.95)
        helmet(p, -0.44, 0.0, Z1, HAZ, 0.15, 20)
        helmet(p, 0.40, 0.02, Z1, WHT, 0.15, -30, c=0.8)
        p.glow(0.0, -0.45, 0.8, L_VIO, 1.3, 1.0)
    with p.at(-0.62, -0.50, 0.03, rz=17, rx=-76):                                  # บานกลางกระเด็นมานอนพิงฐานตู้
        panel(p, -0.24, 0.20, -0.30, 1.10, 0.03, 0.02, TEAL, c=0.95)
        for k in range(3):
            p.rect(-0.10, 0.06, 0.80 + k * 0.07, 0.83 + k * 0.07, BLK, -0.034, 1.0)
        glyph(p, 0, -0.02, 0.52, 0.18, WHT, -0.034, 0.15, 0.7)
    # เครื่องตอกบัตรกับแผงเสียบบัตร
    with p.at(0.74, 0.10, 0, ry=3):
        for x in (-0.20, 0.20):
            p.box(x - 0.025, x + 0.025, -0.03, 0.03, 0, 1.75, IRON, skip="td", c=1.3)
        p.box(-0.24, 0.24, -0.14, 0.05, 1.16, 1.62, PRIM, skip="", c=0.95, cb=0.6)
        fill(p, circle(0, 1.42, 0.13, 8, 0.39), GOD, 0.85, -0.145)
        stroke(p, [(0.0, 1.42), (-0.05, 1.50)], 0.022, BLK, -0.150)
        stroke(p, [(0.0, 1.42), (0.085, 1.45)], 0.018, BLK, -0.150)
        p.rect(-0.10, 0.10, 1.205, 1.235, BLK, -0.146, 1.0)
        p.rect(-0.22, 0.22, 0.52, 1.08, IRON, -0.05, 1.2)
        for k in range(6):
            if k == 4:
                continue
            x, z = -0.13 + 0.13 * (k % 3), 0.60 + 0.25 * (k // 3)
            p.rect(x - 0.045, x + 0.045, z, z + 0.17 + 0.03 * (k % 2), WHT if k != 2 else HAZ, -0.056, 0.8)
    return p


def bag(p, w=0.30, d=0.20, h=0.13, slot=BAG, c=1.0):
    """ถุงปูนป่อง ปลายบีบ (18 tris) ฐานที่ z=0"""
    f = lambda x, k, a: [(x, -d * k, h * a[0]), (x, d * k, h * a[0]), (x, d * k * 0.86, h * a[1]), (x, -d * k * 0.86, h * a[1])]          # noqa: E731
    p.loft([f(-w, 0.9, (0.35, 0.62)), f(-w * 0.72, 1.0, (0.0, 1.0)), f(w * 0.72, 1.0, (0.0, 1.0)), f(w, 0.9, (0.35, 0.62))], [None, slot, slot, slot], caps=(slot, slot), angle=20, c=[0.8 * c, c, c, 0.8 * c])


@piece
def prop_e():
    """พาเลตถุงปูน ใบหนึ่งแตกแล้วแข็งเป็นหิน ผลึกงอกทะลุ ผ้าใบคลุมครึ่งกอง (ทุบแตก)"""
    p = Piece("prop_e", box=[0.92, 0.62], breakable=True, **PROP)
    for y in (-0.44, 0.0, 0.44):
        p.box(-0.72, 0.72, y - 0.06, y + 0.06, 0.0, 0.10, TIMD, skip="dt", c=1.1)
    p.box(-0.76, 0.76, -0.54, 0.54, 0.10, 0.15, TIM, skip="d", c=0.9)
    k = 0
    for lv, rows in enumerate((((-0.40, -0.27, 0), (-0.42, 0.27, 2)), ((-0.38, -0.24, -4), (-0.42, 0.26, 3)), ((-0.36, -0.10, 8),))):
        for x, y, a in rows:
            with p.at(x, y, 0.15 + lv * 0.17, rz=a, ry=(0, 2, -4)[lv]):
                bag(p, 0.40, 0.25, 0.185, BAG if k != 2 else WHT, (0.80, 0.92, 1.0)[lv] * (1.0 if k % 2 else 0.88))
                if lv and k % 2 == 0:
                    with p.at(0, -0.256, 0.085):
                        p.rect(-0.16, 0.16, -0.035, 0.035, PRIM, 0.0, 0.8)
            k += 1
    # ผ้าใบคลุมครึ่งกอง
    X = (0.06, 0.46, 0.86, 0.93)
    Y = ((-0.66, 0.20), (-0.60, 0.56), (-0.36, 0.76), (0.30, 0.77), (0.60, 0.55), (0.66, 0.18))
    dz = lambda i, j: (-0.30 if j in (0, 5) else -0.34 if j in (1, 4) else -0.42) if i == 3 else 0.0          # noqa: E731
    V = [[(X[i] + (0.05 * math.sin(j * 2.3) if i == 0 else 0), y, max(0.10, z + dz(i, j) + (0.07 * math.sin(i * 2.9 + j * 1.7) if j in (0, 5) else 0.012 * math.sin(i * 2 + j)))) for i in range(4)] for j, (y, z) in enumerate(Y)]
    for j in range(5):
        for i in range(3):
            p.poly([V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]], NET, (0.85, 1.0, 1.15, 1.0, 0.8)[j] * (1.0 if i % 2 else 0.88))
    p.tube([(0.26, -0.645, 0.34), (0.27, -0.40, 0.785), (0.27, 0.34, 0.795), (0.27, 0.645, 0.34)], 0.014, BAG, 3)          # เชือกรัด
    # ปูนหกแข็ง + ผลึก
    p.lathe([(0.34, 0.0), (0.26, 0.08), (0.10, 0.15), (0.0, 0.16)], CONL, 7, (-0.66, -0.56, 0), caps=(False, False), angle=45, c=[0.6, 0.85, 0.95, 1.0])
    for x, y, d, L, q in ((-0.62, -0.50, (-0.10, -0.25, 1.0), 0.50, 0.075), (-0.76, -0.52, (-0.7, -0.3, 0.8), 0.34, 0.06)):
        crystal(p, (x, y, 0.05), d, L, q, CR, 4, 0.9)
    helmet(p, -0.20, -0.12, 0.70, ORG, 0.15, 40, -8)
    p.glow(-0.66, -0.85, 0.35, L_VIO, 0.8, 0.9)
    return p


def cone(p, x, y, rz=0, tilt=0, s=1.0):
    """กรวยจราจร (~30 tris)"""
    with p.at(x, y, 0, rz=rz, rx=tilt, s=s):
        p.box(-0.18, 0.18, -0.18, 0.18, 0, 0.035, BLK, skip="d", c=1.6)
        p.lathe([(0.135, 0.035), (0.092, 0.22), (0.062, 0.36), (0.025, 0.52)], ORG, 6, caps=(False, True), angle=50, fslots=[ORG, WHT, ORG], c=[0.8, 1, 1, 1])


@piece
def prop_f():
    """แผงรั้วโครงการล้มพิงแบริเออร์ ภาพตึกในฝันถูกฉีก โคมเตือนส้มยังกะพริบ กรวยล้ม"""
    p = Piece("prop_f", box=[1.12, 0.50], light={"color": AMB, "x": 0.5, "y": -0.2, "z": 1.3, "range": 5}, **PROP)
    for x, a in ((-0.55, 3), (0.62, -4)):                                          # แบริเออร์ปูน
        with p.at(x, -0.10, 0, rz=a):
            prof = [(-0.27, 0.0), (-0.27, 0.12), (-0.13, 0.36), (-0.09, 0.74), (0.09, 0.74), (0.13, 0.36), (0.27, 0.12), (0.27, 0.0)]
            for i in range(7):
                (ya, za), (yb, zb) = prof[i], prof[i + 1]
                p.poly([(-0.56, ya, za), (0.56, ya, za), (0.56, yb, zb), (-0.56, yb, zb)], CONL if i == 3 else CON, 0.95 if i in (0, 3) else 0.85)
            for sg in (-1, 1):
                q = [(sg * 0.56, y, z) for y, z in prof]
                p.poly(q if sg > 0 else q[::-1], COND, 1.0)
            for k in range(4):
                a0 = -0.50 + k * 0.27
                p.poly([(a0, -0.128, 0.40), (a0 + 0.13, -0.128, 0.40), (a0 + 0.20, -0.098, 0.70), (a0 + 0.07, -0.098, 0.70)], HAZ, 0.62)
    with p.at(-0.12, 0.26, 0.10, rx=-9, ry=-5):                                    # แผงภาพ
        o = [(-1.00, 0.0), (1.00, 0.0), (1.00, 1.50), (0.66, 1.92), (0.40, 1.74), (-1.00, 1.96)]
        fill(p, o, TEAL, [0.35, 0.35, 0.75, 0.95, 0.85, 0.95], -0.02)
        p.prism(o, -0.02, 0.03, IRON, front=False, back=True, c=1.2)
        for x, w, h, c in ((-0.70, 0.13, 1.05, 0.8), (-0.42, 0.10, 0.80, 0.7), (0.62, 0.15, 0.96, 0.8), (0.34, 0.10, 0.72, 0.65)):
            p.rect(x - w, x + w, 0.30, h, SHT, -0.024, [c * 0.6, c * 0.6, c, c])
        fill(p, [(-0.20, 0.30), (0.20, 0.30), (0.17, 1.30), (0.06, 1.66), (-0.05, 1.60), (-0.17, 1.24)], WHT, [0.45, 0.45, 0.8, 0.95, 0.95, 0.8], -0.028)
        for k in range(5):
            p.rect(-0.13, 0.13, 0.50 + k * 0.17, 0.55 + k * 0.17, TEAL, -0.032, 0.6)
        p.rect(-1.00, 1.00, 0.02, 0.28, WHT, -0.026, 0.72)
        for g, x in ((4, -0.72), (1, -0.42), (7, -0.12), (3, 0.18)):
            glyph(p, g, x, 0.15, 0.17, PRIM, -0.032, 0.16, 0.9)
        fill(p, [(0.52, 0.80), (0.86, 1.02), (0.70, 1.30), (0.90, 1.52), (0.56, 1.66), (0.44, 1.20)], TIM, 0.7, -0.034)          # โปสเตอร์ฉีก
    for x in (-0.62, 0.52):                                                        # โคมเตือน
        p.box(x - 0.07, x + 0.07, -0.17, -0.03, 0.74, 0.84, HAZ, skip="d", c=1.0)
        p.lathe([(0.075, 0.0), (0.085, 0.10), (0.04, 0.17)], GO, 6, (x, -0.10, 0.84), caps=(False, True), angle=60, c=[0.9, 1.0, 0.8] if x > 0 else 0.22)
    p.glow(0.52, -0.55, 1.0, L_ORG, 1.4, 1.0)
    cone(p, 1.05, -0.36, 10)
    with p.at(-1.02, -0.46, 0.16, rz=-30):
        with p.at(rx=104):
            cone(p, 0, 0, 20)
    return p


@piece
def prop_g():
    """กรงเหล็กเสาเข็มกลิ้งค้าง ผลึกโตเต็มข้างในจนโครงบิด"""
    p = Piece("prop_g", box=[1.15, 0.52], light={"color": VIO, "z": 0.7, "range": 5}, **PROP)
    R = 0.44
    with p.at(0, 0, 0.52, rz=8, ry=-3):
        n = 8
        A = [2 * math.pi * (i + 0.5) / n for i in range(n)]
        for i, a in enumerate(A):
            e = 0.10 if i in (1, 2) else 0.0
            q = R + (0.16 if i in (1, 2) else 0)
            p.tube([(-1.18 - e, R * math.cos(a), R * math.sin(a)), (0.05, q * math.cos(a), q * math.sin(a)), (1.12 + 0.12 * (i % 3), R * math.cos(a) * 1.06, R * math.sin(a) * 1.06)], 0.026, RUSTL if i % 2 else RUST, 3)
        for x in (-0.98, -0.55, 0.52, 0.95):
            hoop(p, x, 0, 0, R + 0.02, 0.045, n, RUST, "x", 1.0, math.pi / n)
        for x, y, z, d, L, q, m, k in ((0.02, 0.0, -0.36, (0.10, -0.12, 1.0), 1.12, 0.16, 5, 1.0), (-0.24, -0.05, -0.34, (-0.55, -0.30, 0.8), 0.74, 0.11, 5, 0.85), (0.28, 0.05, -0.34, (0.65, 0.15, 0.7), 0.78, 0.11, 5, 0.85), (0.08, -0.12, -0.34, (0.25, -0.85, 0.42), 0.52, 0.085, 4, 0.9), (-0.10, 0.14, -0.34, (-0.3, 0.8, 0.5), 0.52, 0.085, 4, 0.7)):
            crystal(p, (x, y, z), d, L, q, CR, m, k)
        p.glow(0, 0, 0.1, L_VIO, 1.2, 0.8)
    for x in (-0.82, 0.86):                                                        # หมอนหนุน
        for sg in (-1, 1):
            p.poly([(x - 0.08, sg * 0.50, 0), (x + 0.08, sg * 0.50, 0), (x + 0.08, sg * 0.22, 0.20), (x - 0.08, sg * 0.22, 0.20)][::-sg], TIM, 0.9)
            p.poly([(x - 0.08, sg * 0.50, 0), (x - 0.08, sg * 0.22, 0.20), (x - 0.08, sg * 0.22, 0)][::sg], TIMD, 0.9, two=True)
            p.poly([(x + 0.08, sg * 0.50, 0), (x + 0.08, sg * 0.22, 0.20), (x + 0.08, sg * 0.22, 0)][::-sg], TIMD, 0.9, two=True)
    chunk(p, 0.02, 0.0, 0, 0.36, 0.13, ROCK, 6, c=(0.8, 1.2))
    p.glow(0.0, -0.75, 0.4, L_VIO, 1.0, 0.6)
    return p


@piece
def prop_h():
    """หัวเสาเข็มที่ถูกตอกกลับ: ปูนแตกเป็นมงกุฎ เหล็กเส้นบาน ผลึกพุ่งขึ้นจากแกน"""
    p = Piece("prop_h", r=0.85, light={"color": VIO, "z": 1.3, "range": 7}, **PROP)
    r = p.rng
    n = 9
    for i in range(n):                                                            # เสี้ยวปูนแตกบานออก
        a = 360 * i / n
        h = (0.52, 0.34, 0.60, 0.42, 0.30, 0.56, 0.38, 0.48, 0.28)[i]
        with p.at(rz=a):
            with p.at(0.50, 0, 0, ry=(16, 26, 12, 22, 30, 14, 24, 18, 28)[i]):
                w = 0.50 * math.tan(math.pi / n) * 1.28
                q = [(-0.10, -w * 0.6), (0.22, -w), (0.22, w), (-0.10, w * 0.6)]
                p.loft([[(x, y, -0.12) for x, y in q], [(x * 0.94, y * 0.94, h + (0.10 if k in (1, 2) else 0) + r.uniform(-0.05, 0.05)) for k, (x, y) in enumerate(q)]], CON, caps=(None, CONL), angle=20, c=[0.6, 1.0])
    for i in range(6):                                                            # เหล็กเส้นบาน
        a = 60 * i + 14
        with p.at(rz=a):
            p.tube([(0.44, 0, 0.30), (0.56, 0, 0.92), (0.86 + 0.1 * (i % 2), 0, 1.20 + 0.14 * (i % 3))], 0.024, RUSTL, 3, (False, True))
    for x, y, d, L, q, m, k in ((0.0, 0.0, (0.06, -0.06, 1.0), 2.05, 0.23, 6, 1.0), (-0.20, -0.10, (-0.42, -0.30, 1.0), 1.32, 0.15, 5, 0.9), (0.22, -0.02, (0.55, -0.12, 0.95), 1.38, 0.15, 5, 0.85), (0.02, 0.22, (0.05, 0.60, 0.95), 1.10, 0.14, 5, 0.8), (0.06, -0.24, (0.18, -0.85, 0.75), 0.82, 0.11, 4, 1.0)):
        crystal(p, (x, y, 0.12), d, L, q, CR, m, k)
    p.glow(0, 0, 0.9, L_VIO, 1.7, 1.0)
    for a in (30, 150, 270):
        p.glow(1.1 * math.cos(math.radians(a)), 1.1 * math.sin(math.radians(a)), 0.7, L_VIO, 1.1, 0.4)
    return p


# ================================================================ โคมไฟริมผนัง (หลังชิ้นชิดผนัง y ≤ 0.4)
LIGHT = dict(budget=250, amb=(0.56, 0.56, 0.58), aod=0.6, aok=0.85)


def flood(p, w=0.25, h=0.18, d=0.17, on=1.0, visor=True):
    """หัวสปอตไลต์ หน้าโคมหันไป −Y กลางหน้าโคมอยู่ที่จุดกำเนิด (~26 tris)"""
    R = lambda q, y: [(-w * q, y, -h * q), (w * q, y, -h * q), (w * q, y, h * q), (-w * q, y, h * q)]          # noqa: E731
    p.loft([R(0.62, d), R(1.0, 0.03), R(1.0, 0.0)], ORG, caps=(IRON, None), angle=15, c=[0.7, 1.0, 1.1])
    p.rect(-w * 0.90, w * 0.90, -h * 0.88, h * 0.88, GO, 0.008, 0.9 * on)
    p.rect(-w * 0.90, w * 0.90, -h, h, BLK, 0.012, 1.0)
    p.rect(-w * 0.66, w * 0.66, -h * 0.60, h * 0.60, GB, 0.002, 1.0 * on)
    if visor:
        for q in ([(-w, 0, h), (w, 0, h), (w * 1.12, -0.17, h * 1.28), (-w * 1.12, -0.17, h * 1.28)],
                  [(-w, 0, -h), (-w, 0, h), (-w * 1.42, -0.12, h * 0.86), (-w * 1.42, -0.12, -h * 0.86)], [(w, 0, h), (w, 0, -h), (w * 1.42, -0.12, -h * 0.86), (w * 1.42, -0.12, h * 0.86)]):
            p.poly(q, IRON, 1.3, two=True)


@piece
def light_a():
    """สปอตไลต์ขาตั้งคู่กับเครื่องปั่นไฟที่ยังเดินอยู่"""
    p = Piece("light_a", r=0.45, light={"color": AMB, "z": 2.2, "range": 9}, **LIGHT)
    for a in (0, 118, 242):                                                       # ขาตั้ง
        c_, s_ = math.sin(math.radians(a)), -math.cos(math.radians(a))
        y1 = min(0.36, 0.50 * s_)
        p.tube([(0.52 * c_, y1, 0.0), (0.03 * c_, 0.04 + 0.03 * s_, 1.05)], 0.026, HAZ, 3)
        p.tube([(0.30 * c_, 0.58 * y1, 0.46), (0, 0.04, 0.60)], 0.016, IRON, 3, c=1.4)
    p.tube([(0, 0.04, 0.55), (0, 0.04, 2.24)], 0.032, STEEL, 4, c=0.9)
    p.box(-0.42, 0.42, 0.01, 0.07, 2.20, 2.27, IRON, c=1.4)
    for x, ry, rz, z in ((-0.33, -4, 12, 2.30), (0.33, 5, -16, 2.26)):
        with p.at(x, -0.10, z, rz=rz, rx=20, ry=ry):
            flood(p)
    p.glow(0, -0.9, 2.1, L_ORG, 1.8, 0.8)
    # เครื่องปั่นไฟ
    with p.at(0.05, 0.10, 0.05, rz=8):
        p.box(-0.24, 0.24, -0.13, 0.13, 0.02, 0.26, BLK, skip="db", c=1.6)
        p.box(-0.21, 0.21, -0.11, 0.11, 0.26, 0.38, PRIM, skip="db", c=1.0)
        fill(p, circle(-0.11, 0.15, 0.075, 6), STEEL, 0.8, -0.136)
        p.rect(0.03, 0.18, 0.09, 0.20, GO, -0.136, [0.25, 0.25, 0.6, 0.6])
        for x in (-0.28, 0.28):
            p.tube([(x, -0.17, 0.0), (x, -0.17, 0.42), (x, 0.17, 0.42), (x, 0.17, 0.0)], 0.018, HAZ, 3, caps=(False, False))
        for y in (-0.17,):
            p.tube([(-0.28, y, 0.42), (0.28, y, 0.42)], 0.018, HAZ, 3)
            p.tube([(-0.28, y, 0.01), (0.28, y, 0.01)], 0.018, HAZ, 3)
    p.tube([(0.10, 0.06, 0.95), (0.14, 0.02, 0.60), (0.02, -0.06, 0.44)], 0.014, BLK, 3)
    return p


@piece
def light_b():
    """ถังน้ำมันผ่าครึ่งที่มีผลึกโตล้น เทปเตือนพันหลักเหล็กเส้น"""
    p = Piece("light_b", r=0.48, light={"color": VIO, "z": 1.2, "range": 8}, **LIGHT)
    n = 10
    tops = [0.66, 0.58, 0.72, 0.80, 0.70, 0.62, 0.74, 0.56, 0.46, 0.54]
    p.box(-0.42, 0.42, -0.36, 0.34, 0.03, 0.10, TIMD, skip="d", c=1.1)
    casing(p, 0.33, 0.10, tops, n, 0, TEAL, RUSTL, 0.05)
    p.lathe([(0.345, 0.30), (0.345, 0.36)], RUST, n, caps=(False, False), angle=30)
    for a, k in ((-52, 5), (24, 2)):
        with p.at(rz=a):
            glyph(p, k, 0, 0.21, 0.16, HAZ, -0.342, 0.15, 0.7)
    p.poly([(x, y, 0.44) for x, y in circle(0, 0, 0.30, 8)], GVD, [0.55, 0.3, 0.5, 0.3, 0.55, 0.3, 0.5, 0.3])
    for x, y, d, L, q, m, k in ((0.0, 0.02, (0.05, -0.05, 1.0), 1.55, 0.165, 6, 1.0), (-0.13, -0.05, (-0.42, -0.20, 1.0), 0.95, 0.105, 5, 0.9), (0.15, 0.0, (0.52, -0.05, 0.95), 1.02, 0.11, 5, 0.85), (0.04, -0.15, (0.12, -0.72, 0.8), 0.66, 0.085, 4, 1.0), (-0.05, 0.14, (-0.10, 0.40, 1.0), 0.80, 0.09, 4, 0.7)):
        crystal(p, (x, y, 0.36), d, L, q, CR, m, k)
    p.glow(0, 0, 0.9, L_VIO, 1.4, 1.1)
    p.glow(0, -0.9, 0.6, L_VIO, 1.2, 0.5)
    for x, y, e in ((-0.56, -0.18, -0.06), (0.55, -0.24, 0.05)):                   # หลักเหล็กเส้น + เทป
        p.tube([(x, y, 0.0), (x + e, y, 0.92)], 0.018, RUSTL, 3, (False, True))
    tape(p, (-0.60, -0.18, 0.80), (0.0, -0.40, 0.44), 0.07, (HAZ, BLK), 0.04, 4, 0.01)
    tape(p, (0.0, -0.40, 0.44), (0.58, -0.24, 0.80), 0.07, (HAZ, BLK), 0.04, 4, 0.01)
    chunk(p, 0.36, -0.28, 0.0, 0.13, 0.12, ROCK, 5, c=(0.8, 1.3))
    return p


# ================================================================ ของห้อยจากความมืด
HANG = dict(budget=250, amb=(0.52, 0.52, 0.54), aod=0.6, aok=0.8, ground=None, fade=[(-6, 1.0), (-2.4, 1.0), (-1.4, 0.34), (0, 0.03)])


@piece
def hang_a():
    """ตะขอทาวเวอร์เครนยังหิ้วถังเทปูนค้างอยู่ ปูนแข็งเป็นหยดใต้ถัง"""
    p = Piece("hang_a", h=4.7, light={"color": AMB, "z": -3.2, "range": 7}, **HANG)
    for x in (-0.15, 0.15):
        p.tube([(x, 0, 0.0), (x, 0, -1.95)], 0.024, IRON, 3, c=1.6)
    o = [(-0.16, -0.46), (0.16, -0.46), (0.34, -0.16), (0.34, 0.22), (0.20, 0.42), (-0.20, 0.42), (-0.34, 0.22), (-0.34, -0.16)]
    with p.at(0, 0, -2.22, ry=4):
        p.prism(o, -0.14, 0.14, HAZ, IRON, back=True, c=0.95)                     # หัวรอกลายเตือน
        for rz in (0, 180):
            with p.at(rz=rz):
                for a in (-0.30, -0.06, 0.18):
                    fill(p, [(-0.33, a), (0.33, a + 0.16), (0.33, min(0.22, a + 0.27) if a > 0.1 else a + 0.27), (-0.33, a + 0.11)], BLK, 1.0, -0.144)
                fill(p, circle(0, 0.02, 0.17, 7), RUST, 1.1, -0.150)
                fill(p, circle(0, 0.02, 0.07, 4), GAP, 1.1, -0.154)
        for x in (-0.44, 0.44):                                                   # ไฟเตือน
            p.lathe([(0.055, -0.10), (0.085, 0.06)], GO, 5, (x, 0, 0.02), caps=(True, False), angle=60)
            p.lathe([(0.11, 0.05), (0.05, 0.14)], IRON, 5, (x, 0, 0.02), caps=(True, True), angle=30, c=1.4)
        p.glow(0, -0.7, -0.2, L_ORG, 2.0, 0.9)
        p.glow(0, 0.7, -0.2, L_ORG, 2.0, 0.9)
        p.tube([(0, 0, -0.44), (0, 0, -0.62), (0.13, 0, -0.74), (0.12, 0, -0.92), (-0.04, 0, -1.0), (-0.17, 0, -0.90)], 0.050, STEEL, 3, (False, True), c=0.9)
    hk, SL = (0.0, 0.0, -3.16), []
    n = 7
    with p.at(0.02, 0, -4.02, rz=20, ry=-5):                                       # ถังเทปูน
        p.lathe([(0.15, -0.38), (0.46, 0.06), (0.485, 0.27), (0.50, 0.44), (0.42, 0.42)], TEAL, n, caps=(True, False), angle=35, c=[0.6, 0.9, 1.0, 1.0, 0.8], fslots=[TEAL, TEAL, HAZ, RUSTL])
        fill_z = [(x, y, 0.33) for x, y in circle(0, 0, 0.43, n)]
        p.poly(fill_z, CONL, 0.8)
        p.lathe([(0.0, -0.78), (0.12, -0.38)], CONL, 4, caps=(False, False), angle=50, c=[1.0, 0.7])
        for i in range(4):
            a = math.pi / 2 * i + 0.4
            SL.append(p.w([(0.47 * math.cos(a), 0.47 * math.sin(a), 0.44)])[0])
    for q in SL:
        p.tube([hk, tuple(q)], 0.016, IRON, 3, c=1.7)
    return p


@piece
def hang_b():
    """เศษพื้นชั้นใต้ดินห้อยคาเหล็กเส้น ผลึกย้อยลงมาเหมือนโคมระย้า"""
    p = Piece("hang_b", h=4.6, light={"color": VIO, "z": -3.4, "range": 7}, **HANG)
    r = p.rng
    o = [(-0.95, -0.30), (-0.42, -0.66), (0.40, -0.58), (0.98, -0.20), (0.80, 0.42), (0.10, 0.64), (-0.70, 0.46)]
    with p.at(0, 0, -2.30, ry=8, rx=-7):
        p.loft([[(x * 0.90 + 0.03, y * 0.88, -0.30) for x, y in o], [(x, y, 0.0) for x, y in o]], CONL, caps=(COND, CON), angle=15, c=[0.85, 1.0])
        p.box(-0.72, 0.66, -0.13, 0.13, -0.56, -0.30, CON, skip="t", c=0.8, cb=0.6)            # คานใต้พื้น
        for x, y, d in ((-0.92, -0.12, (-1, 0, -0.35)), (0.93, 0.05, (1, 0.1, -0.5)), (0.50, -0.55, (0.2, -1, -0.3)), (-0.35, 0.55, (-0.1, 1, -0.4))):
            e = np.array((x, y, -0.16)) + unit(d) * r.uniform(0.28, 0.46)
            p.tube([(x * 0.9, y * 0.9, -0.14), tuple(e)], 0.020, RUSTL, 3, (False, True))
        for x, y, d, L, q, m, k in ((0.02, -0.02, (0.03, 0.04, -1.0), 1.75, 0.18, 6, 1.0), (-0.36, -0.12, (-0.22, -0.18, -1.0), 1.10, 0.125, 5, 0.9), (0.36, 0.10, (0.24, 0.16, -1.0), 1.22, 0.13, 5, 0.9), (0.10, -0.34, (0.10, -0.45, -1.0), 0.80, 0.10, 4, 1.0), (-0.12, 0.34, (-0.12, 0.45, -1.0), 0.86, 0.10, 4, 0.9)):
            crystal(p, (x, y, -0.36), d, L, q, CR, m, k)
        p.glow(0, 0, -0.9, L_VIO, 1.5, 1.2)
        T = [(-0.62, 0.05), (0.56, -0.28), (0.40, 0.30)]
        W = [p.w([(x, y, -0.02)])[0] for x, y in T]
    for (x, y, z), (dx, dy), b in zip(W, ((-0.10, 0.05), (0.12, -0.06), (0.05, 0.10)), (0.14, -0.12, 0.10)):          # เหล็กเส้นที่ยังยึดเพดาน
        p.tube([(x + dx, y + dy, 0.0), (x + dx * 0.3 + b, y + dy, -1.1), (x, y, z)], 0.026, RUST, 3)
    return p


# ================================================================ กำแพงลานบอส: แนวเสาเข็มยักษ์ชิดกัน
AX, AH = 2.75, 12.0
PR, PY = 0.66, 0.36
AS = 0.10                                                # ถอยทั้งแผงเข้าหลังผิวผนัง กล้องกับตัวละครจึงไม่ชนของที่ยื่น
PX = (-2.0625, -0.6875, 0.6875, 2.0625)
AFADE = [(0, 1.0), (3.8, 1.0), (5.2, 0.70), (7.2, 0.34), (9.2, 0.13), (12.0, 0.025)]
AFOOT = [(-0.42, 0.0), (-0.42, 0.34), (-0.33, 0.46), (0.05, 0.52)]
AWAL = [(0.0, 4.38), (-0.45, 4.38), (-0.45, 4.48), (-0.335, 4.50), (-0.335, 4.90), (-0.45, 4.92), (-0.45, 5.02), (0.0, 5.08)]
ACAP = [(0.0, 7.55), (-0.38, 7.55), (-0.44, 7.68), (-0.44, 8.36), (-0.34, 8.52), (0.0, 8.60)]


def bpile(p, cx, rows, slots, seg=6, c=None):
    """เสาเข็มยักษ์ครึ่งต้น rows = ระดับสูง"""
    p.lathe([(PR, z) for z in rows], CON, seg, (cx, PY, 0), caps=(False, False), arc=0.5, ph=180, angle=70, fslots=slots, c=c)


def awash(p, cx, z, k=1.0, up=0.5, dn=1.7, col=GB):
    """แสงโคมอาบผิวเสาเข็มโค้ง ตัดชั้นสองระดับ (16 tris)"""
    for j, (q, c, c1) in enumerate(((1.0, (0.150, 0.086, 0.070), (0.048, 0.033, 0.052)), (0.62, (0.380, 0.210, 0.110), (0.095, 0.058, 0.060)))):
        A = (-62, -31, 0, 31, 62)
        e = lambda a: math.sqrt(max(0.0, 1 - (a / 74.0) ** 2))          # noqa: E731
        for a, b in zip(A, A[1:]):
            on_cyl(p, cx, PY, PR, 0, [(a * q, z - dn * q * e(a)), (b * q, z - dn * q * e(b)), (b * q, z + up * q * e(b)), (a * q, z + up * q * e(a))], col, [tuple(v * k for v in u) for u in (c1, c1, c, c)], 0.010 + 0.006 * j)


def awall_top(p, x0=-AX, x1=AX):
    p.profile(ACAP, [x0, (x0 + x1) / 2, x1], [COND, CONL, CON, CONL, COND])
    p.profile([(0.0, 8.60), (-0.06, 10.2), (-0.22, AH)], [x0, x1], COND)


def awaler(p, x0=-AX, x1=AX, stiff=(), seg=2):
    p.profile(AWAL, [x0, (x0 + x1) / 2, x1] if seg > 1 else [x0, x1], [IRON, PRIM, PRIM, IRON, PRIM, PRIM, IRON])
    for x in stiff:
        p.poly([(x - 0.05, -0.44, 4.48), (x + 0.05, -0.44, 4.48), (x + 0.05, -0.44, 4.92), (x - 0.05, -0.44, 4.92)], PRIM, 1.0)
        for sg in (-1, 1):
            q = [(x + sg * 0.05, -0.335, 4.48), (x + sg * 0.05, -0.44, 4.48), (x + sg * 0.05, -0.44, 4.92), (x + sg * 0.05, -0.335, 4.92)]
            p.poly(q if sg < 0 else q[::-1], PRIM, 0.7)


def plain_abay(p, cx):
    with p.at(cx, AS):
        p.profile(AFOOT, [-AX, AX], CON)
        p.rect(-AX, AX, 0.4, 7.7, GAP, 0.34)
        for x in PX:
            bpile(p, x, (0.40, 7.6), None)
        p.profile(AWAL, [-AX, AX], PRIM)
        p.profile(ACAP, [-AX, AX], CON)
        p.profile([(0.0, 8.60), (-0.06, 10.2), (-0.22, AH)], [-AX, AX], COND)


AWALL = dict(budget=700, amb=(0.62, 0.62, 0.64), aod=1.1, aok=0.9, fade=AFADE, lock=(AX, plain_abay))


def leak(p, x, z0, z1, k=0.8, w=0.085):
    """แสงม่วงรั่วจากร่องระหว่างเสาเข็ม"""
    m = (z0 + z1) / 2
    p.poly([(x - w, 0.10, z0), (x + w, 0.10, z0), (x + w * 0.9, 0.10, m), (x + 0.012, 0.10, z1), (x - 0.012, 0.10, z1), (x - w * 0.9, 0.10, m)], GVD, [0.95 * k, 0.95 * k, 0.8 * k, 0.3 * k, 0.3 * k, 0.8 * k])
    w *= 0.5
    p.poly([(x - w, 0.08, z0), (x + w, 0.08, z0), (x + w * 0.9, 0.08, m), (x, 0.08, z1 * 0.9 + z0 * 0.1), (x - w * 0.9, 0.08, m)], GV, [0.95 * k, 0.95 * k, 0.7 * k, 0.4 * k, 0.7 * k])


def pile_mark(p, cx, a, z, g, h=0.62, c=0.62):
    """พ่นเลขเสาเข็มสมมุติบนผิวโค้ง"""
    with p.at(cx, PY, 0, rz=a):
        with p.at(0, -PR * math.cos(math.radians(16)) - 0.045, 0):
            glyph(p, g, 0, z, h, HAZ, 0.0, 0.12, c)


@piece
def awall_a():
    """แนวเสาเข็มยักษ์สี่ต้น คานรัดแดง สปอตไลต์ส่องลงผิวเสา แสงม่วงรั่วตามร่อง"""
    p = Piece("awall_a", light={"color": AMB, "x": 0.7, "y": -1.2, "z": 4.4, "range": 9}, **AWALL)
    r = p.rng
    with p.at(0, AS):
        p.profile(AFOOT, [-AX, -0.9, 1.1, AX], [COND, CONL, CON], 0.95)
        p.rect(-AX, AX, 0.4, 7.7, GAP, 0.34)
        Z = (0.40, 1.95, 2.02, 4.4, 7.6)
        for i, x in enumerate(PX):
            k = (1.0, 0.90, 1.04, 0.94)[i]
            zz = [z + (0.35 * r.uniform(-1, 1) if j in (1, 2) else 0) * (1 if j == 1 else 0) for j, z in enumerate(Z)]
            zc = Z[1] + r.uniform(-0.45, 0.45)
            bpile(p, x, (0.40, zc, zc + 0.10, 4.4, 7.6), [RUST if i in (0, 3) else CON, RUSTL if i in (0, 3) else COND, CON, CON], c=[0.8 * k, k, k, k, k])
        for x, k in ((-1.375, 0.55), (0.0, 0.95), (1.375, 0.6)):
            leak(p, x, 0.50, (2.6, 4.2, 3.1)[int(x / 1.375) + 1], k)
            p.glow(x, -0.30, 1.2, L_VIO, 1.7, 0.9 * k)
        p.glow(0, -0.35, 2.7, L_VIO, 1.6, 0.7)
        awaler(p, stiff=(-2.0625, -0.6875, 0.6875, 2.0625))
        awall_top(p)
        for x, on in ((-2.0625, 1), (0.6875, 1)):                                     # สปอตไลต์ห้อยคานรัด
            awash(p, x, 3.72, 1.0)
            with p.at(x, -0.56, 4.18, rx=30):
                flood(p, 0.27, 0.19, 0.18, 1.0, True)
            p.tube([(x, -0.44, 4.55), (x, -0.44, 4.26)], 0.05, IRON, 3, c=1.4)
            p.glow(x, -0.70, 3.2, L_ORG, 2.6, 0.7)
        pile_mark(p, PX[1], 6, 2.95, 5)
        pile_mark(p, PX[3], -8, 3.05, 1)
        for x, a, w, L, z in ((PX[1], 20, 0.30, 1.5, 7.5), (PX[2], -24, 0.24, 1.1, 7.5), (PX[3], 10, 0.34, 1.9, 7.5), (PX[0], -12, 0.26, 1.3, 7.5)):      # คราบน้ำปูน
            with p.at(x, PY, 0, rz=a):
                drip(p, 0, z, w, L, CONL, -PR - 0.012, 1.0, 0.85)
        for x in (-1.375, 1.375):                                                     # หัวสมอบนคานหัวเข็ม
            panel(p, x - 0.30, x + 0.30, 7.74, 8.30, 0.10, 0.07, IRON, -0.44, c=1.5)
        # เศษปูนกับท่อนเหล็กที่ตีนกำแพง
        for x, q, h in ((-1.5, 0.24, 0.24), (1.75, 0.20, 0.18), (0.35, 0.16, 0.14)):
            chunk(p, x, -0.36, 0.30, q, h, COND, 5, c=(0.7, 1.1), top=CON, squash=0.55)
    return p


@piece
def awall_b():
    """เสาเข็มสองต้นกลางหักสะบั้น ผลึกยักษ์ทะลวงออกมา ท่อนบนห้อยคาเหล็กเส้น"""
    p = Piece("awall_b", light={"color": VIO, "x": 0.0, "y": -1.6, "z": 3.0, "range": 11}, **AWALL)
    r = p.rng
    with p.at(0, AS):
        p.profile(AFOOT, [-AX, 0.0, AX], [COND, CONL, CON], 0.95)
        # หลังโพรง
        p.wall(-AX, AX, 0.4, 7.7, GAP, holes=[(-1.30, 1.30, 0.9, 5.4)], y=0.34)
        p.rect(-1.5, 1.5, 0.7, 5.6, GVD, 0.95, [0.16, 0.16, 0.05, 0.05])
        fill(p, [(-0.95, 0.9), (0.95, 0.9), (1.10, 2.4), (0.55, 4.2), (-0.10, 4.9), (-0.75, 3.9), (-1.12, 2.3)], GVD, [0.62, 0.62, 0.46, 0.24, 0.14, 0.24, 0.46], 0.92)
        for i in (0, 3):
            zc = 1.8 + 0.5 * i / 3
            bpile(p, PX[i], (0.40, zc, zc + 0.10, 4.4, 7.6), [CON, COND, CON, CON], c=[0.8, 1.0, 1.0, 1.0, 1.0])
        # เสาเข็มกลาง: ตอล่างกับท่อนบน ปากหักเป็นฟัน
        n = 6
        A = [math.radians(180 + 180 * k / n) for k in range(n + 1)]
        for i, (lo, hi) in ((1, ((1.50, 1.05, 1.62, 1.12, 0.92, 1.28, 0.86), (4.30, 4.62, 4.05, 4.44, 4.80, 4.42, 4.86))), (2, ((0.86, 1.18, 0.94, 1.34, 1.02, 1.56, 1.36), (4.82, 4.38, 4.66, 4.20, 4.52, 3.98, 4.34)))):
            P = lambda k, z, q=PR: (PX[i] + q * math.cos(A[k]), PY + q * math.sin(A[k]), z)          # noqa: E731,B023
            for z0, z1, inv in ((None, lo, 0), (hi, None, 1)):
                V = [P(k, 0.40 if z0 is None else z0[k]) for k in range(n + 1)] + [P(k, 7.6 if z1 is None else z1[k]) for k in range(n + 1)]
                p.mesh(V, [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)], CON, 70, 1.0)
                e = z1 if not inv else z0
                for k in range(n):                                                    # หน้าหัก
                    q = [P(k, e[k]), P(k + 1, e[k + 1]), P(k + 1, e[k + 1] + (0.05 if not inv else -0.05) * 0, PR * 0.35), P(k, e[k], PR * 0.35)]
                    p.poly(q if not inv else q[::-1], CONL, [1.1, 1.1, 0.7, 0.7])
            for k in (1, 3, 5):                                                       # เหล็กเส้นงอ
                x, y, _ = P(k, 0, PR * 0.86)
                p.tube([(x, y, hi[k] + 0.15), (x + r.uniform(-0.1, 0.1), y - 0.10, hi[k] - 0.55), (x + r.uniform(-0.3, 0.3), y - 0.26, hi[k] - 0.92)], 0.032, RUSTL, 3, (False, True))
        # ผลึกยักษ์
        for x, y, z, d, L, q, m, k in ((0.02, 0.45, 0.70, (0.04, -0.20, 1.0), 4.25, 0.50, 6, 1.0), (-0.55, 0.40, 0.80, (-0.34, -0.24, 1.0), 2.75, 0.34, 5, 0.85), (0.60, 0.40, 0.80, (0.40, -0.24, 1.0), 3.0, 0.34, 5, 0.85),
                                       (-0.28, 0.20, 0.72, (-0.34, -0.62, 0.8), 1.55, 0.22, 5, 1.0), (0.34, 0.20, 0.72, (0.45, -0.60, 0.62), 1.30, 0.20, 5, 0.95), (-0.95, 0.20, 0.95, (-0.95, -0.42, 0.5), 1.05, 0.15, 4, 0.75), (1.02, 0.18, 1.0, (1.0, -0.40, 0.42), 0.95, 0.14, 4, 0.75), (0.05, 0.08, 0.60, (0.02, -0.75, 0.45), 0.72, 0.13, 4, 1.0)):
            crystal(p, (x, y, z), d, L, q, CR, m, k)
        p.glow(0, -0.9, 2.6, L_VIO, 4.0, 1.25)
        p.glow(0, -0.9, 0.7, L_VIO, 2.4, 0.6)
        # คานรัดขาดกลาง ปลายบิดออก
        for sg in (-1, 1):
            with p.at(mx=sg < 0):
                p.profile(AWAL, [1.22, AX], [IRON, PRIM, PRIM, IRON, PRIM, PRIM, IRON])
                q = [(1.22, y, z) for y, z in AWAL]
                p.poly(q[::-1], PRIM, 0.5)
                with p.at(1.24, 0.0, 0.0):
                    p.poly([(-0.52, -0.46, 4.20), (0.0, -0.45, 4.38), (0.0, -0.45, 4.48), (-0.40, -0.47, 4.36)], PRIM, 1.0, two=True)
                    p.poly([(-0.30, -0.47, 5.16), (0.0, -0.45, 4.92), (0.0, -0.45, 5.02), (-0.22, -0.47, 5.24)], PRIM, 1.0, two=True)
        awall_top(p)
        pile_mark(p, PX[0], 6, 2.95, 3)
        pile_mark(p, PX[3], -6, 2.75, 6)
        for x, q, h, y in ((-1.35, 0.28, 0.28, -0.34), (1.42, 0.24, 0.22, -0.34), (0.45, 0.22, 0.20, -0.36), (-0.35, 0.18, 0.16, -0.38)):
            chunk(p, x, y, 0.30, q, h, COND, 5, c=(0.7, 1.1), top=CONL, squash=0.6)
    return p


# ================================================================ ซุ้มประตูเข้าลานบอส
@piece
def arch():
    """โครงปั้นจั่นตอกเข็ม: ลูกตุ้มยักษ์ค้างเหนือประตู ก้นลูกตุ้มแตกเพราะโดนตอกกลับ ผลึกเสียบคา ปีกโค้งต่อเข้าแนวเสาเข็ม"""
    p = Piece("arch", budget=1000, amb=(0.58, 0.58, 0.60), aod=1.1, aok=0.9, fade=[(0, 1.0), (4.5, 1.0), (6.8, 0.70), (8.5, 0.42), (10.0, 0.16), (12.0, 0.03)],
              piers=[[-4.65, 0.2, 1.05, 0.95], [4.65, 0.2, 1.05, 0.95]], light={"color": AMB, "y": -1.5, "z": 3.4, "range": 9})

    def plan(o, z):
        q = [(5.65, 0.30), (5.65, 0.92), (5.42, 1.15), (3.86, 1.15), (3.62, 0.91), (3.62, -0.48), (3.86, -0.72), (4.4, -0.72)]
        m = [(o, 0), (o, 0), (o * 0.7, o), (-o * 0.7, o), (-o, 0), (-o, 0), (-o * 0.7, -o), (0, -o)]
        return [(x + a, y + b, z) for (x, y), (a, b) in zip(q, m)]
    prof = [(0.0, 0.10, COND), (0.46, 0.10, CONL), (0.58, 0.0, BLK), (2.70, 0.0, CON), (4.38, 0.0, PRIM), (4.42, 0.10, PRIM), (5.02, 0.10, None), (5.02, 0.0, CON), (7.55, 0.0, CONL), (7.66, 0.10, CONL), (8.42, 0.10, None), (8.42, 0.0, COND), (AH, 0.0, None)]
    for sg in (-1, 1):
        with p.at(mx=sg < 0):
            for (z0, o0, sl), (z1, o1, _) in zip(prof, prof[1:]):
                if sl is not None:
                    p.loft([plan(o0, z0), plan(o1, z1)], sl, closed=False, angle=15, c=[1.3, 1.3] if sl == BLK else None)
            for i in range(4):                                                    # ลายเตือนด้านใน หน้า หลัง
                z = 0.68 + i * 0.47
                t = lambda v: min(v, 2.70)          # noqa: E731
                p.poly([(3.612, 0.88, z + 0.34), (3.612, -0.45, z), (3.612, -0.45, z + 0.23), (3.612, 0.88, t(z + 0.57))][::-1], HAZ, 0.60)
                p.poly([(3.87, -0.728, z), (4.38, -0.728, z + 0.14), (4.38, -0.728, z + 0.37), (3.87, -0.728, z + 0.23)], HAZ, 0.60)
                if i % 2 == 0:
                    p.poly([(5.40, 1.158, z + 0.0), (3.88, 1.158, z + 0.42), (3.88, 1.158, z + 0.88), (5.40, 1.158, z + 0.46)], HAZ, 0.60)
            # โคมสปอตหัวเสา
            for y, rz in ((-0.62, -28), (1.02, 208)):
                with p.at(3.52, y, 3.62, rz=rz, rx=18):
                    flood(p, 0.24, 0.17, 0.18, 1.0, False)
                p.box(3.48, 3.64, y - 0.05, y + 0.05, 3.76, 3.88, IRON, skip="rtld", c=1.3)
            p.glow(3.1, -1.1, 3.0, L_ORG, 2.8, 0.8)
            p.glow(3.1, 1.5, 3.0, L_ORG, 2.8, 0.8)
            # ปีกต่อเข้ากำแพงลาน
            with p.at(5.437, 0.315, 0, rz=191.25), p.at(0, AS):
                p.profile(AFOOT, [-AX, -0.10], [COND, CONL, CON], 0.95)
                p.rect(-AX, -0.10, 0.4, 7.7, GAP, 0.34)
                for i in (0, 1):
                    bpile(p, PX[i], (0.40, 4.4, 7.6), [CON, CON], c=[(0.95, 0.85)[i], 1, 1])
                leak(p, -1.375, 0.5, 3.4, 0.75)
                p.glow(-1.375, -0.3, 1.2, L_VIO, 1.7, 0.7)
                awaler(p, -AX, -0.10, seg=1)
                p.profile(ACAP, [-AX, -0.10], [COND, CONL, CON, CONL, COND])
                p.profile([(0.0, 8.60), (-0.06, 10.2), (-0.22, AH)], [-AX, -0.10], COND)
            # รางนำลูกตุ้ม
            p.box(1.42, 1.58, 0.12, 0.28, 6.4, AH, RUST, skip="tdr", c=0.9)
            # โครงถัก
            for y, fl in ((-0.60, 0), (1.00, 1)):
                for i in range(2):
                    xa, xb = 1.55 + i * 1.08, 1.55 + (i + 1) * 1.08
                    za, zb = (7.98, 9.35) if i % 2 else (9.35, 7.98)
                    q = [(xa - 0.07, y, za), (xa + 0.07, y, za), (xb + 0.07, y, zb), (xb - 0.07, y, zb)]
                    p.poly(q, PRIM, 1.1, two=True)
    for y in (-0.60, 1.00):                                                       # คานคู่ล่างบนลายเตือน
        p.box(-3.72, 3.72, y - 0.11, y + 0.11, 7.62, 7.98, HAZ, skip="lr", c=0.85, cb=0.5)
        p.box(-3.72, 3.72, y - 0.11, y + 0.11, 9.35, 9.62, PRIM, skip="lrt", c=1.0, cb=0.6)
        with p.at(0, y, 0, rz=0 if y < 0 else 180):
            for i in range(7):
                x = -3.50 + i * 1.02
                fill(p, [(x, 7.62), (x + 0.36, 7.62), (x + 0.62, 7.98), (x + 0.26, 7.98)], BLK, 1.0, -0.114)
    # ลูกตุ้ม
    n = 11
    p.lathe([(0.92, 6.18), (1.16, 6.42), (1.16, 7.00), (1.00, 7.08), (1.00, 8.75), (1.16, 8.85), (1.16, 9.35)], IRON, n, (0, 0.20, 0), caps=(True, False), angle=28,
            c=[0.7, 1.2, 1.3, 1.2, 1.5, 1.5, 1.5], fslots=[RUST, RUSTL, RUST, IRON, RUST, RUSTL])
    for a, L in ((0, 0), (180, 0)):                                               # รอยแตกร้อนแดง
        with p.at(0, 0.20, 0, rz=a):
            q = 1.17
            crack(p, [(0.10, 6.30), (-0.06, 6.62), (0.12, 6.86), (0.02, 7.02 + 0.0 * L)], 0.10, GH if L else GO, -q + 0.03, c=0.85)
    for x, y, d, L, q, m in ((0.10, 0.05, (0.12, -0.15, -1.0), 0.66, 0.20, 4), (-0.42, 0.20, (-0.5, -0.1, -1.0), 0.52, 0.15, 4), (0.44, 0.45, (0.5, 0.4, -0.9), 0.48, 0.15, 4)):
        crystal(p, (x, y, 6.34), d, L, q, CR, m, 0.95)
    p.glow(0, 0.2, 5.6, L_VIO, 2.0, 0.9)
    p.tube([(0, 0.2, 9.30), (0, 0.2, AH)], 0.09, IRON, 3, c=1.6)
    # ป้ายไฟด้านหน้า
    with p.at(0.0, -0.86, 8.66, ry=1.8):
        o = [(-2.45, -0.46), (2.45, -0.46), (2.45, 0.46), (-2.10, 0.46), (-2.45, 0.24)]
        p.prism(o, -0.06, 0.06, IRON, RUST, c=1.2)
        stroke(p, inset(o, 0.09), 0.05, GO, -0.066, closed=True, c=0.7)
        for i, (g, k) in enumerate(((5, 0.95), (2, 0.95), (0, 0.95))):
            glyph(p, g, -1.50 + i * 1.40, 0.0, 0.60, GO if k > 0.5 else GOD, -0.068, 0.125, k)
        p.glow(0, -0.9, -0.2, L_ORG, 2.8, 0.7)
    # ผลึกเกาะเสาซ้าย
    for x, y, z, d, L, q, m in ((-3.95, -0.66, 0.30, (0.20, -0.45, 1.0), 1.55, 0.20, 5), (-4.28, -0.68, 0.30, (-0.25, -0.60, 1.0), 1.05, 0.16, 4)):
        crystal(p, (x, y, z), d, L, q, CR, m, 0.9)
    p.glow(-4.0, -1.2, 0.9, L_VIO, 1.8, 0.9)
    return p


# ================================================================ พื้นลานบอส รัศมี 28 ม.
@piece
def arena_floor():
    """หลุมเสาเข็มต้นสุดท้าย: หัวเข็มกลางลานแตกเพราะถูกตอกกลับ รอยแยกม่วงแผ่เป็นรัศมี วงหัวเสาเข็ม 24 ต้น เส้นสำรวจ ขอบลายเตือน
    ลานบอสต้องนิ่ง: พื้นใหญ่มืดสีจาง เรืองแสงเฉพาะเส้นบางกับจุดเล็ก วงเตือนโจมตีสีชมพูจึงเด่นกว่าทุกอย่างบนพื้น"""
    p = Piece("arena_floor", budget=3000, amb=(0.55, 0.55, 0.58), aok=0.7, aod=0.5, ground=None)
    r = p.rng
    D = lambda q, a: (q * math.cos(math.radians(a)), q * math.sin(math.radians(a)))          # noqa: E731
    with floor(p, -0.06):
        ring(p, 2.0, 28.0, 16, GAP, 0.0, 0.8)
    K = dict(gap=0.07, bev=0.05, depth=0.03, edge=CON, cb=0.6)
    # ---- แผ่นปูนฝาหัวเข็ม
    for r0, r1, m, ph, cc in ((2.95, 5.6, 8, 11, (0.70, 0.62)), (5.6, 8.6, 12, 4, (0.60, 0.68)), (9.35, 12.4, 13, 9, (0.66, 0.58)), (12.4, 15.5, 16, 2, (0.57, 0.65))):
        cut = [ph + 360 * (k + r.uniform(-0.16, 0.16)) / m for k in range(m)]
        for k, (u, v) in enumerate(zip(cut, cut[1:] + [cut[0] + 360])):
            o, n = sector(r0, r1, u, v)
            slab(p, o, CON if (k * 5) % 7 else COND, 0.0, c=cc[k % 2] * r.uniform(0.96, 1.03), only=(n,), **K)
    for r0, r1, m, ph in ((19.35, 22.6, 19, 3), (22.6, 25.6, 21, 9)):
        cut = [ph + 360 * (k + r.uniform(-0.22, 0.22)) / m for k in range(m)]
        for u, v in zip(cut, cut[1:] + [cut[0] + 360]):
            o, _ = sector(r0, r1, u, v)
            slab(p, o, CON if r.random() < 0.72 else COND, 0.0, c=r.uniform(0.54, 0.68), **{**K, "bev": 0})
    with floor(p):
        # ---- คานเหล็กวงใน + วงหัวเสาเข็ม
        ring(p, 8.70, 9.26, 48, RUST, 0.0, 0.40)
        for k in range(24):
            fill(p, circle(*D(8.98, 15 * k + 3), 0.10, 4), IRON, 1.0, -0.006)
        ring(p, 15.56, 19.28, 48, COND, 0.0, 0.68, c1=0.62)
        ring(p, 15.56, 15.70, 48, RUST, -0.003, 0.52)
        hot = (2, 9, 16, 21)
        for k in range(24):
            x, z = D(17.42, 15 * k + 7.5)
            q = 1.30
            fill(p, circle(x, z, q, 11, k), GAP, 1.0, -0.004)
            if k in hot:                                                          # หัวเข็มที่ผลึกกินทะลุ
                fill(p, circle(x, z, q * 0.93, 11, k), RUST, 0.55, -0.008)
                o = [(x + q * f * math.cos(a), z + q * f * math.sin(a)) for a, f in zip(np.linspace(0, 2 * math.pi, 10)[:-1], (0.80, 0.62, 0.78, 0.55, 0.80, 0.70, 0.58, 0.80, 0.66))]
                fill(p, o, GVD, [0.16, 0.08] * 4 + [0.16], -0.012)
                for dx, dz, w_, a, kk in ((-0.28, 0.20, 0.36, 0.3, 0.44), (0.34, -0.14, 0.28, 1.2, 0.36), (-0.02, -0.46, 0.20, 0.5, 0.40)):
                    c5, t = circle(x + dx, z + dz, w_, 5, a), (x + dx + w_ * 0.25, z + dz + w_ * 0.2)
                    for i in range(5):
                        fill(p, [c5[i], c5[(i + 1) % 5], t], (GV, GVM, GVD, GVD, GV)[i], [0.5 * kk, 0.5 * kk, kk], -0.018)
                continue
            fill(p, circle(x, z, q * 0.94, 11, k), CONL, 0.46 if k % 3 else 0.53, -0.008)
            for i in range(4):
                a = math.pi * 0.5 * i + k
                fill(p, circle(x + q * 0.70 * math.cos(a), z + q * 0.70 * math.sin(a), 0.095, 4, a), RUST, 0.6, -0.012)
            if k % 4 == 0:                                                        # เลขเข็มสมมุติ
                with p.at(x, 0, z, ry=-(15 * k + 7.5) + 90):
                    glyph(p, k // 4, 0, 0, 0.78, HAZ, -0.012, 0.10, 0.36)
        # ---- ขอบลายเตือน + โคลนหินตีนกำแพง
        ring(p, 26.60, 28.0, 48, DIRT, 0.0, 0.60, c1=0.30)
        m = 72
        for k in range(m):
            a, b = 360 * k / m, 360 * (k + 1) / m
            fill(p, [D(25.72, a), D(25.72, b), D(26.52, b + 1.9), D(26.52, a + 1.9)], HAZ if k % 2 else BLK, 0.34 if k % 2 else 1.0, 0.0)
        # ---- หัวเข็มกลางลาน
        ring(p, 2.36, 2.90, 24, RUST, 0.0, 0.46, c1=0.58)
        fill(p, circle(0, 0, 2.36, 24), GAP, 1.0, 0.012)
        S0 = [(0.72 * math.cos(a) * f, 0.72 * math.sin(a) * f) for a, f in zip(np.linspace(0, 2 * math.pi, 13)[:-1], (1.02, 0.70, 1.28, 0.78, 0.86, 0.66, 1.38, 0.74, 0.92, 0.62, 1.22, 0.80))]
        for k in range(12):                                                       # เสี้ยวปูนแตกเป็นแฉก
            a0, a1 = 30 * k + 1.5, 30 * k + 28.5
            t = r.uniform(0.80, 1.02)
            u, v = S0[k], S0[(k + 1) % 12]
            g = lambda P_, Q_, f: (P_[0] + (Q_[0] - P_[0]) * f, P_[1] + (Q_[1] - P_[1]) * f)          # noqa: E731
            fill(p, [D(2.28, a0), D(2.28, (a0 + a1) / 2), D(2.28, a1), g(v, u, 0.07), g(u, v, 0.07)], CONL, 0.56 * t, -0.002)
            fill(p, circle(*D(1.92, 30 * k + 15), 0.10, 4), RUST, 0.6, -0.006)
        fill(p, S0, GH, [0.26, 0.12] * 6, 0.008)                                  # ใจกลางร้อน
        fill(p, [(x * 0.80, z * 0.80) for x, z in S0], GVD, [0.22, 0.34] * 6, 0.004)
        for x, z, w_, a, kk in ((-0.12, 0.08, 0.30, 0.3, 0.62), (0.24, -0.12, 0.20, 1.1, 0.50), (-0.05, -0.28, 0.16, 0.6, 0.50)):
            c5, t = circle(x, z, w_, 5, a), (x + w_ * 0.25, z + w_ * 0.2)
            for i in range(5):
                fill(p, [c5[i], c5[(i + 1) % 5], t], (GV, GVM, GVD, GVD, GV)[i], [0.55 * kk, 0.55 * kk, kk], -0.006)
        # ---- รอยแยกแผ่รัศมี
        def rift(a, q0, q1, w, amp=6.5, m_=6, k=0.34, heat=False):
            P = []
            for i in range(m_ + 1):
                t = i / m_
                P.append(D(q0 + (q1 - q0) * t, a + (r.uniform(-amp, amp) * (1 - 0.45 * t) if 0 < i < m_ else 0)))
            crack(p, P, w * 1.6, GVD, -0.010, c=0.030, start=0.9)
            crack(p, P, w, GAP, -0.014, start=0.8)
            crack(p, P, w * 0.30, GV, -0.018, c=k, start=0.8)
            if heat:
                crack(p, P[:3], w * 0.16, GO, -0.021, c=0.42, start=0.9)
            return P
        for i, (a, q1) in enumerate(((14, 15.2), (62, 12.0), (103, 15.3), (156, 14.4), (205, 15.3), (252, 12.6), (300, 15.2), (338, 11.0))):
            P = rift(a, 2.30, q1, 0.19, heat=i % 4 == 0)
            b = P[4]
            ab = math.degrees(math.atan2(b[1], b[0]))
            qb = math.hypot(*b)
            c_ = D(qb + r.uniform(2.4, 3.4), ab + (15 if i % 2 else -15))
            mid = ((b[0] + c_[0]) / 2 + r.uniform(-0.3, 0.3), (b[1] + c_[1]) / 2 + r.uniform(-0.3, 0.3))
            crack(p, [b, mid, c_], 0.11, GAP, -0.013, start=1.0)
            crack(p, [b, mid, c_], 0.040, GV, -0.017, c=0.28, start=1.0)
        for a, q0, q1 in ((37.5, 19.4, 24.6), (142.5, 19.4, 25.2), (247.5, 19.4, 24.4), (322.5, 19.4, 25.0)):       # จากหัวเข็มที่แตก
            rift(a, q0, q1, 0.16, 3.0, 4, 0.32)
        # ---- เส้นสำรวจ
        for k in range(4):
            a = 80 + 90 * k
            for q0, q1 in ((10.0, 11.6), (12.0, 13.6), (14.0, 15.3), (19.8, 21.4), (21.8, 23.4), (23.8, 25.2)):
                stroke(p, [D(q0, a), D(q1, a)], 0.065, HAZ, -0.004, c=0.34)
            x, z = D(11.8, a)
            ring_at(p, x, z, 0.63, 0.70, 9, HAZ, -0.004, 0.34)
            stroke(p, [(x - 0.9, z), (x + 0.9, z)], 0.050, HAZ, -0.005, c=0.34)
            stroke(p, [(x, z - 0.9), (x, z + 0.9)], 0.050, HAZ, -0.005, c=0.34)
        for a, q0, q1 in ((44, 10.0, 12.2), (128, 9.6, 12.0), (188, 12.7, 15.2), (276, 13.0, 15.3), (8, 19.6, 22.3), (96, 22.8, 25.4), (176, 19.6, 22.4), (292, 22.7, 25.4)):
            crack(p, [D(q0 + (q1 - q0) * t, a + r.uniform(-4, 4) * (1 if 0 < t < 1 else 0.2)) for t in (0, 0.3, 0.62, 1)], 0.085, GAP, -0.004)
    # ---- คราบปูนขาวกับแผ่นเหล็กปูทาง
    for a, q, w_, sc in ((30, 21.8, 40, 1.0), (118, 23.4, 110, 0.9), (212, 21.4, 12, 1.0)):
        x, y = D(q, a)
        with p.at(x, y, 0.006, rz=w_):
            slab(p, [(-1.5 * sc, -1.0 * sc), (1.5 * sc, -1.0 * sc), (1.5 * sc, 1.0 * sc), (-1.5 * sc, 1.0 * sc)], IRON, c=1.0, edge=RUST, cb=0.6, gap=0, bev=0.05, depth=0.012)
            with floor(p, 0.003):
                for i in range(4):
                    for k in range(2):
                        u, v = (-1.05 + i * 0.70) * sc, (-0.45 + k * 0.90) * sc
                        s_ = 0.16 if (i + k) % 2 else -0.16
                        stroke(p, [(u - 0.18, v - s_), (u + 0.18, v + s_)], 0.07, STEEL, c=0.34)
    p.glow(0, 0, 1.2, L_VIO, 6.0, 0.22)
    for k in hot:
        x, y = D(17.42, 15 * k + 7.5)
        p.glow(x, y, 1.0, L_VIO, 3.0, 0.25)
    return p


def ring_at(p, cx, cz, r0, r1, seg, slot, y, c):
    for k in range(seg):
        a, b = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        p.poly([(cx + r1 * math.cos(a), y, cz + r1 * math.sin(a)), (cx + r1 * math.cos(b), y, cz + r1 * math.sin(b)), (cx + r0 * math.cos(b), y, cz + r0 * math.sin(b)), (cx + r0 * math.cos(a), y, cz + r0 * math.sin(a))], slot, c)


# ================================================================ ฉากยักษ์นอกกำแพง
BIG = dict(budget=1800, amb=(0.50, 0.50, 0.53), aod=3.0, aok=0.85, ground=None, fade=[(0, 0.40), (6, 0.85), (16, 0.85), (23, 0.50), (32, 0.20)])


@piece
def big_a():
    """ก้นตึกเก้าสิบชั้น: แกนตึกหน้าต่างมืดนับร้อยตั้งบนเสายักษ์ ปีกข้างยังเป็นโครงเปลือย ใต้ท้องตึกมีผลึกเสียบ"""
    p = Piece("big_a", light={"color": VIO, "z": 9.0, "range": 14}, **BIG)
    r = p.rng
    hx, hy, Z0, Z1 = 6.0, 4.8, 11.4, 30.0
    for x in (-4.4, 4.4):                                                         # เสายักษ์
        for y in (-3.2, 3.2):
            p.lathe([(1.30, 0.0), (1.15, 3.0), (1.05, 9.6), (1.7, 10.4)], CON, 8, (x, y, 0), caps=(False, False), angle=30, ph=22.5, fslots=[RUST if x * y > 0 else COND, CON, CONL])
            for z in (3.0, 6.2):
                p.lathe([(1.22, z), (1.22, z + 0.35)], PRIM, 8, (x, y, 0), caps=(False, False), angle=30, ph=22.5)
    o = [(-7.6, -5.6), (-1.0, -6.1), (6.8, -5.7), (7.5, -1.2), (6.9, 5.8), (0.6, 6.2), (-7.0, 5.7), (-7.9, 0.8)]      # พื้นถ่ายแรงขอบหัก
    p.loft([[(x * 0.96, y * 0.96, 10.3) for x, y in o], [(x, y, 11.4) for x, y in o]], CONL, caps=(COND, CON), angle=15, c=[0.7, 1.0])
    for k in range(18):                                                           # เหล็กเส้นโผล่ขอบ
        i = k % 8
        t = r.random()
        x, y = o[i][0] * (1 - t) + o[(i + 1) % 8][0] * t, o[i][1] * (1 - t) + o[(i + 1) % 8][1] * t
        d = unit((x, y, 0))
        p.tube([(x * 0.97, y * 0.97, 10.8), (x + d[0] * r.uniform(0.6, 1.2), y + d[1] * r.uniform(0.6, 1.2), 10.8 - r.uniform(-0.3, 0.9))], 0.07, RUSTL, 3)
    p.box(-hx, hx, -hy, hy, Z0, Z1, SHT, skip="dt", c=0.62)
    rows, dz = 13, (Z1 - Z0 - 0.8) / 13
    for f, (half, dist, n) in enumerate(((hx, hy, 9), (hy, hx, 7), (hx, hy, 9), (hy, hx, 7))):
        with p.at(rz=90 * f):
            w = 2 * half / n
            for i in range(1, n):                                                 # ครีบตั้ง
                x = -half + i * w
                p.poly([(x - 0.11, -dist - 0.16, Z0), (x + 0.11, -dist - 0.16, Z0), (x + 0.11, -dist - 0.16, Z1), (x - 0.11, -dist - 0.16, Z1)], CON, 0.95)
                p.poly([(x + 0.11, -dist - 0.16, Z0), (x + 0.11, -dist, Z0), (x + 0.11, -dist, Z1), (x + 0.11, -dist - 0.16, Z1)], CON, 0.6)
                p.poly([(x - 0.11, -dist, Z0), (x - 0.11, -dist - 0.16, Z0), (x - 0.11, -dist - 0.16, Z1), (x - 0.11, -dist, Z1)], CON, 0.6)
            for k in range(rows):
                for i in range(n):
                    x, z = -half + (i + 0.5) * w, Z0 + 0.55 + k * dz
                    u = r.random()
                    if (i * 7 + k * 5 + f * 3) % 13 == 0 and k > 3:
                        continue
                    lit = u < 0.055 and k < 10
                    low = k < 2 and u < 0.45
                    sl, c = (GO, r.uniform(0.35, 0.7)) if lit else (GVD, r.uniform(0.35, 0.8) * (1 - k * 0.35)) if low else (BLK, 1.5)
                    p.rect(x - w * 0.33, x + w * 0.33, z, z + dz * 0.60, sl, -dist - 0.02, c)
    # ปีกโครงเปลือยด้านขวา
    for k in range(6):
        z = 13.6 + k * 2.6
        e = (4.4, 4.0, 4.4, 3.4, 2.9, 1.8)[k]
        p.box(hx, hx + e, -3.9, 3.9 - (k % 2) * 1.1, z, z + 0.34, CON, skip="l", c=0.9, cb=0.6)
        if k < 5:
            for y in (-3.5, 2.6):
                x = hx + e - 0.7
                p.box(x - 0.22, x + 0.22, y - 0.22, y + 0.22, z + 0.34, z + 2.6, COND, skip="td", c=1.0)
    for y, k in ((-3.95, 1), (-3.95, 3)):                                          # โคมงานค้างในโครงเปลือย
        octa(p, hx + 2.0, y + 0.2, 13.6 + k * 2.6 - 0.5, 0.24, GB, 0.95, 1.2)
        p.glow(hx + 2.0, y + 0.8, 13.6 + k * 2.6 - 0.9, L_ORG, 3.2, 1.0)
    # ผลึกเสียบใต้ท้องตึก
    for x, y, z, d, L, q, m, k in ((0.0, 0.2, 0.0, (0.05, -0.04, 1.0), 11.6, 1.15, 6, 1.0), (-1.4, -0.6, 0.0, (-0.32, -0.20, 1.0), 7.8, 0.80, 5, 0.85), (1.5, 0.4, 0.0, (0.36, 0.12, 1.0), 8.4, 0.80, 5, 0.85), (0.4, -1.5, 0.0, (0.10, -0.55, 1.0), 5.4, 0.62, 5, 0.9), (-0.4, 1.6, 0.0, (-0.1, 0.6, 1.0), 5.8, 0.62, 5, 0.8)):
        crystal(p, (x, y, z), d, L, q, CR, m, k)
    p.glow(0, 0, 7.5, L_VIO, 9.0, 1.3)
    return p


def lattice(p, a, b, w, n, slot, up=(0, 0, 1), k=1.0, r_=0.09, tri=False, wb=None):
    """โครงถักหน้าตัดสี่เหลี่ยม/สามเหลี่ยมจาก a ถึง b"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = unit(b - a)
    u = unit(np.cross(up, t)) if abs(float(np.dot(up, t))) < 0.99 else np.array([1.0, 0, 0])
    v = np.cross(t, u)
    wb = w if wb is None else wb
    off = [(-0.5, -0.5), (0.5, -0.5), (0.0, 0.5)] if tri else [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
    P = lambda i, s: a + (b - a) * s + (u * off[i][0] + v * off[i][1]) * (w + (wb - w) * s)          # noqa: E731
    m = len(off)
    for i in range(m):
        p.tube([tuple(P(i, 0)), tuple(P(i, 1))], r_ * 1.35, slot, 3, c=1.1 * k)
    for i in range(m):
        j = (i + 1) % m
        for s in range(n):
            q0, q1 = (i, j) if (s + i) % 2 else (j, i)
            A, B = P(q0, s / n), P(q1, (s + 1) / n)
            d = unit(B - A)
            e = unit(np.cross(d, unit(np.cross(P(j, 0) - P(i, 0), b - a)))) * r_
            p.poly([tuple(A - e), tuple(B - e), tuple(B + e), tuple(A + e)], slot, 0.85 * k, two=True)
    return P


@piece
def big_b():
    """ทาวเวอร์เครนเอียงเพราะผลึกงัดฐาน แขนยาวค้างเหนือหลุม ไฟแดงส้มปลายแขนยังติด"""
    p = Piece("big_b", light={"color": AMB, "z": 16.0, "range": 12}, **{**BIG, "fade": [(0, 0.5), (6, 0.95), (18, 0.95), (25, 0.70), (32, 0.45)]})
    with p.at(0, 0, 0, ry=9, rx=4):
        lattice(p, (0, 0, -0.5), (0, 0, 19.0), 1.9, 11, HAZ, (0, 1, 0), 0.95, 0.10)
        for z in (4.8, 10.0, 15.2):
            p.box(-1.12, 1.12, -1.12, 1.12, z, z + 0.28, IRON, c=1.4)
        p.lathe([(1.55, 19.0), (1.55, 19.6), (1.2, 19.9)], IRON, 10, caps=(True, True), angle=30, c=1.4)
        with p.at(0, 0, 19.8, rz=24, ry=-5):
            lattice(p, (1.0, 0, 0.8), (17.0, 0, 0.9), 1.5, 13, HAZ, (0, 0, 1), 1.0, 0.085, True, 1.0)            # แขนยาว
            lattice(p, (-1.0, 0, 0.7), (-6.8, 0, 0.7), 1.4, 4, HAZ, (0, 0, 1), 0.9, 0.085, True)
            p.box(-1.0, 1.0, -0.9, 0.9, 0.0, 1.6, IRON, c=1.3)
            lattice(p, (0, 0, 1.4), (0, 0, 6.4), 1.2, 4, HAZ, (0, 1, 0), 0.9, 0.09, False, 0.3)                  # ยอด
            for x in (9.0, 15.5, -6.0):
                p.tube([(0, 0, 6.3), (x, 0, 1.5)], 0.045, IRON, 3, c=1.8)
            for i in range(3):                                                    # ตุ้มถ่วง
                p.box(-6.6 + i * 0.85, -5.9 + i * 0.85, -0.7, 0.7, -1.9 + 0.2 * (i % 2), 0.4, CON, c=0.9 - 0.08 * i, cb=0.5)
            with p.at(1.6, -1.35, 0.0):                                           # ห้องคนขับไฟยังติด
                p.box(-0.75, 0.75, -0.6, 0.6, -1.7, 0.2, TEAL, c=0.9, cb=0.5)
                p.rect(-0.6, 0.6, -1.15, -0.1, GO, -0.61, [0.35, 0.35, 0.75, 0.75])
                p.poly([(0.76, -0.45, -1.15), (0.76, 0.45, -1.15), (0.76, 0.45, -0.1), (0.76, -0.45, -0.1)], GO, [0.35, 0.35, 0.75, 0.75])
            for x, y, z in ((17.0, 0, 1.6), (-6.8, 0, 1.5), (0, 0, 6.7), (9.0, 0, 1.7)):         # ไฟเตือน
                octa(p, x, y, z, 0.30, GH, 1.0, 1.1, 5)
                p.glow(x, y, z, (1.0, 0.35, 0.15), 3.0, 1.0)
            for i in range(4):                                                    # หลอดไฟใต้แขน
                octa(p, 3.6 + i * 3.4, 0, 0.25, 0.17, GB, 0.9, 1.2)
            H0 = [p.w([(12.4, s, 0.3)])[0] for s in (-0.25, 0.25)]
    for h in H0:                                                                  # สลิงดิ่งตามแรงโน้มถ่วง
        p.tube([tuple(h), (h[0], h[1], h[2] - 8.0)], 0.045, IRON, 3, c=1.8)
    c_ = (H0[0] + H0[1]) / 2
    with p.at(float(c_[0]), float(c_[1]), float(c_[2]) - 8.6):
        p.prism([(-0.45, -0.9), (0.45, -0.9), (0.80, 0.0), (0.55, 0.75), (-0.55, 0.75), (-0.80, 0.0)], -0.35, 0.35, HAZ, IRON, back=True)
        for rz in (0, 180):
            with p.at(rz=rz):
                fill(p, [(-0.72, -0.10), (0.72, 0.24), (0.66, 0.50), (-0.66, 0.16)], BLK, 1.0, -0.36)
        p.tube([(0, 0, -0.9), (0, 0, -1.4), (0.42, 0, -1.75), (0.36, 0, -2.3), (-0.12, 0, -2.5), (-0.50, 0, -2.2)], 0.15, STEEL, 4, (False, True))
        octa(p, 0, 0, 1.15, 0.22, GO, 0.9, 1.2)
    # ผลึกงัดฐาน
    for x, y, d, L, q, m, k in ((-2.2, -0.8, (-0.30, -0.15, 1.0), 11.0, 1.10, 6, 1.0), (-3.4, 0.6, (-0.65, 0.10, 1.0), 7.8, 0.85, 5, 0.85), (-1.2, -2.4, (-0.08, -0.55, 1.0), 6.6, 0.75, 5, 0.95), (-1.6, 2.2, (-0.2, 0.55, 1.0), 6.8, 0.75, 5, 0.8), (2.4, -1.4, (0.55, -0.35, 1.0), 5.0, 0.62, 5, 0.85), (-4.4, -1.6, (-0.95, -0.35, 0.8), 4.6, 0.55, 5, 0.8)):
        crystal(p, (x, y, -0.4), d, L, q, CR, m, k)
    p.glow(-2.0, 0, 4.0, L_VIO, 8.0, 1.2)
    for x, y, q, h, a in ((-1.6, 1.4, 2.4, 1.7, 14), (1.8, -0.6, 2.2, 1.3, -10), (0.2, 2.6, 1.8, 1.1, 5), (0.4, -2.8, 1.7, 1.2, 0)):
        chunk(p, x, y, -0.4, q, h + 0.4, CON, 6, tilt=a, c=(0.5, 1.0), top=CONL)
    return p


@piece
def big_c():
    """กอผลึกยักษ์ยกพื้นชั้นใต้ดินทั้งแผ่นขึ้นฟ้า ตอเสาเข็มยังห้อยอยู่ข้างใต้ ตู้พักคนงานจวนตกขอบ"""
    p = Piece("big_c", light={"color": VIO, "z": 9.0, "range": 16}, **{**BIG, "fade": [(0, 0.5), (6, 0.95), (17, 0.95), (24, 0.75), (32, 0.5)]})
    r = p.rng
    for x, y, d, L, q, m, k in ((0.2, 0.0, (0.05, 0.02, 1.0), 26.0, 2.30, 7, 1.0), (-2.6, -0.8, (-0.24, -0.08, 1.0), 19.0, 1.70, 6, 0.9), (2.8, 0.8, (0.30, 0.10, 1.0), 17.0, 1.60, 6, 0.85), (0.6, -2.6, (0.08, -0.34, 1.0), 13.5, 1.40, 6, 1.0), (-0.8, 2.7, (-0.08, 0.36, 1.0), 14.0, 1.40, 6, 0.8),
                                (-4.4, 1.0, (-0.62, 0.12, 1.0), 10.5, 1.15, 5, 0.8), (4.6, -1.4, (0.70, -0.20, 1.0), 9.6, 1.10, 5, 0.85), (-2.6, -3.4, (-0.40, -0.62, 1.0), 8.2, 0.95, 5, 0.95), (3.0, 3.6, (0.42, 0.62, 1.0), 8.0, 0.95, 5, 0.75), (1.8, -4.4, (0.22, -0.95, 0.8), 5.6, 0.75, 5, 0.95), (-5.6, -1.8, (-1.0, -0.35, 0.7), 5.4, 0.7, 5, 0.8)):
        crystal(p, (x, y, -0.6), d, L, q, CR, m, k)
    p.glow(0, 0, 8.0, L_VIO, 12.0, 1.35)
    # แผ่นพื้นที่ถูกยก
    o = [(-8.6, -4.4), (-3.2, -6.4), (3.4, -5.8), (8.0, -3.4), (9.0, 1.8), (4.6, 5.8), (-1.6, 6.2), (-7.4, 4.2)]
    with p.at(0.6, 0.0, 13.6, ry=11, rx=-6, rz=8):
        i_ = [(x * 0.30 + 0.0, y * 0.38) for x, y in o]
        for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 0)):          # แผ่นมีรูตรงกลางที่ผลึกทะลุ
            zj = 0.25 * ((a * 5) % 3 - 1)
            A, B, C, E_ = o[a], o[b], i_[b], i_[a]
            p.poly([(*A, zj), (*B, zj), (*C, zj + 0.5), (*E_, zj + 0.5)], CON, r.uniform(0.75, 1.0))
            p.poly([(*E_, zj - 0.9), (*C, zj - 0.9), (B[0] * 0.95, B[1] * 0.95, zj - 1.3), (A[0] * 0.95, A[1] * 0.95, zj - 1.3)], COND, 1.0)
            p.poly([(A[0] * 0.95, A[1] * 0.95, zj - 1.3), (B[0] * 0.95, B[1] * 0.95, zj - 1.3), (*B, zj), (*A, zj)], CONL, 0.9)
            p.poly([(*E_, zj + 0.5), (*C, zj + 0.5), (*C, zj - 0.9), (*E_, zj - 0.9)], CON, 0.7)
            for e0, e1, e2, e3 in ((A, E_, 0, 1),):                               # ผนังรอยต่อ
                p.poly([(*A, zj), (*E_, zj + 0.5), (*E_, zj - 0.9), (A[0] * 0.95, A[1] * 0.95, zj - 1.3)], CONL, 0.7, two=True)
        for k in range(20):
            i = k % 8
            t = r.random()
            x, y = o[i][0] * (1 - t) + o[(i + 1) % 8][0] * t, o[i][1] * (1 - t) + o[(i + 1) % 8][1] * t
            d = unit((x, y, 0))
            p.tube([(x * 0.97, y * 0.97, -0.6), (x + d[0] * r.uniform(0.7, 1.4), y + d[1] * r.uniform(0.7, 1.4), -0.6 - r.uniform(-0.4, 1.0))], 0.075, RUSTL, 3)
        for x, y, L in ((-6.0, -2.6, 5.2), (5.8, -2.8, 4.4), (6.0, 2.4, 6.2), (-5.0, 2.8, 3.6), (0.4, -4.8, 3.8), (1.6, 4.6, 5.0)):      # ตอเสาเข็มห้อย
            n = 7
            V = [(x + 0.75 * math.cos(2 * math.pi * i / n), y + 0.75 * math.sin(2 * math.pi * i / n)) for i in range(n)]
            p.loft([[(u, v, -1.0 - L + r.uniform(-0.6, 0.6)) for u, v in V], [(u, v, -1.0) for u, v in V]], CON, caps=(CONL, None), angle=40, c=[0.8, 1.0])
            for a in (0.5, 2.6, 4.6):
                u, v = x + 0.5 * math.cos(a), y + 0.5 * math.sin(a)
                p.tube([(u, v, -1.0 - L), (u + 0.3 * math.cos(a), v + 0.3 * math.sin(a), -2.4 - L)], 0.07, RUSTL, 3)
        # ตู้พักคนงาน
        with p.at(-6.3, -1.4, 0.0, rz=-14, ry=-7):
            p.box(-2.4, 2.4, -1.25, 1.25, 0.15, 2.7, TEAL, skip="d", c=0.95, cb=0.6, t=SHT)
            for i in range(7):
                p.rect(-2.2 + i * 0.7, -2.2 + i * 0.7 + 0.08, 0.2, 2.65, IRON, -1.27, 1.0)
            for x, k in ((-1.45, 0.85), (0.65, 0.85)):
                p.rect(x - 0.5, x + 0.5, 1.15, 2.1, GO, -1.29, [0.4 * k, 0.4 * k, k, k])
                p.rect(x - 0.03, x + 0.03, 1.15, 2.1, IRON, -1.30, 1.0)
            p.rect(1.55, 2.2, 0.2, 2.2, PRIM, -1.29, 0.9)
            with p.at(rz=180):
                p.rect(-1.2, 0.6, 1.15, 2.1, GO, -1.27, [0.3, 0.3, 0.7, 0.7])
            p.glow(0, -2.4, 1.6, L_ORG, 4.0, 1.0)
        p.tube([(-3.4, -4.6, 0.2), (-3.4, -4.6, 5.6)], 0.10, HAZ, 3)                # เสาไฟงานเอียง
        for dx in (-0.55, 0.55):
            with p.at(-3.4 + dx, -4.75, 5.6, rx=15):
                flood(p, 0.45, 0.34, 0.3, 1.0, False)
        p.glow(-3.4, -6.0, 5.0, L_ORG, 4.0, 0.9)
    for x, y, q, h, a in ((-3.6, -1.0, 2.6, 2.0, 12), (3.8, 0.6, 2.8, 1.8, -10), (0.4, -3.8, 2.2, 1.5, 0), (0.2, 4.2, 2.4, 1.6, 6)):
        chunk(p, x, y, -0.6, q, h + 0.6, ROCK, 6, tilt=a, c=(0.5, 1.1), top=CON)
    return p


# ================================================================ สร้าง
if __name__ == "__main__":
    run(NAME, ROWS, REG)
