"""ชุดดันเจียน `kit_B` ดงกล้วยคืนเพ็ญ: สวนกล้วยร้างน้ำท่วมใต้จันทร์ยักษ์ ขบวนขันหมากร้อยปียังรออยู่

รัน:  blender -b --factory-startup -P art/kits/kit_B.py      (ลองงานบางชิ้น: ดูหัวไฟล์ kit_common.py)
ผลลัพธ์: art/out/kit_B.glb -> public/models/kit_B.glb · art/blend/kit_B.blend · art/meta/kit_B.json
ชิ้นงานและงบอยู่ใน art/README.md ข้อ 4   ลวดลายคิดขึ้นเองทุกชิ้น ไม่มีรูปเคารพ ตราสัญลักษณ์ หรือข้อความจริง
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_common import (Piece, arcpts, bez, cable, ccw, chamfer, chunk, circle, crack, fill, floor, glyph, inset, jag, light_disc,  # noqa: E402,F401
                        np, octa, panel, ring, sector, slab, stroke, unit)
from kit_more import bleaf, cone, hoop, lantern, lotus, pad, pole, run, swag, tuft, wleaf  # noqa: E402,F401

NAME = "kit_B"

# ---------------------------------------------------------------- ช่องสี
MUD, SOIL, LEAF, LEAFL, LEAFD, DRY, STEM, SHEA, BAM, BAMD = range(10)
WOOD, WOODD, THAT, RED, WHT, CLAY, BARK, GAP, BLOS, GRS = range(10, 20)
WAT, GLZ, BRS, LAC = range(20, 24)
RD, RDD, MN, MND, WM, WMD, HOT, WTR = range(24, 32)

BASE = {
    MUD: "#2b322c", SOIL: "#505a4c", LEAF: "#3f8150", LEAFL: "#78ab5c", LEAFD: "#1d4437", DRY: "#8f7142", STEM: "#8fa566", SHEA: "#5a5f3a", BAM: "#a9a267", BAMD: "#67663c",
    WOOD: "#83776a", WOODD: "#4a4340", THAT: "#776a52", RED: "#b52f38", WHT: "#d3ccb6", CLAY: "#ad6044", BARK: "#564c42", GAP: "#0b1216", BLOS: "#8a2438", GRS: "#4f7a45",
    WAT: "#0d1f2b", GLZ: "#5e3a26", BRS: "#cba04c", LAC: "#7c1b22",
    RD: "#ff4349", RDD: "#8d1f28", MN: "#9ff2ff", MND: "#2f7f96", WM: "#ffcf8a", WMD: "#a8662c", HOT: "#ffe9d0", WTR: "#1c4a5c",
}
ROWS = [("grove", BASE)]

L_RED = (1.0, 0.22, 0.20)          # แสงอบจากโคมแดง
L_MOON = (0.45, 0.90, 1.0)
L_WARM = (1.0, 0.62, 0.30)
CR_, CM, CW = "#ff4a62", "#9ff2ff", "#ffb45e"
LF = (LEAFL, LEAF)                 # สองครึ่งใบ
LD = (LEAF, LEAFD)

REG = {}


def _lin(h):
    return [(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]


def dk(hexs, k=1.0):
    """สีคงที่บนช่องเรืองแสง (slot, สีจุด) ให้เห็นบนจอเป็น hexs พอดี: ผิวน้ำดำที่ไม่โดนขอบแสงแดงกับวงไฟของฉากย้อม
    เลือกช่องที่สีใกล้ที่สุด เพราะสีจุดถูกบีบเหลือ 8 บิต ค่าต่ำเกินไปจะเพี้ยน"""
    t = [k * v for v in _lin(hexs)]
    best = None
    for sl in (WTR, RDD, WMD, MND, HOT):
        c = [v / (1.6 * max(b, 1e-5)) for v, b in zip(t, _lin(BASE[sl]))]
        if max(c) <= 1.0 and (best is None or min(c) > best[0]):
            best = (min(c), sl, tuple(c))
    return best[1], best[2]


def piece(fn):
    REG[fn.__name__] = fn
    return fn


# ================================================================ พื้น 4×4 ม.
FLOOR = dict(budget=100, amb=(0.72, 0.72, 0.72), aok=0.6, aod=0.4, ground=None)
BED = dict(gap=0.0, bev=0.13, depth=0.035, edge=MUD, cb=0.75, lim=2.0)
WZ = -0.035


def base(p):
    """ผิวน้ำเต็มช่อง"""
    p.poly([(-2, -2, WZ), (2, -2, WZ), (2, 2, WZ), (-2, 2, WZ)], *dk("#08161c"))


def bank(cx, cy, r, amp=(), n=5, sx=1, sy=1):
    """เส้นตลิ่งโค้งรอบมุมช่อง: ปลายอยู่ที่ระยะ r จากมุมเสมอ (ร่องน้ำจึงต่อกันทุกทิศ) amp = โป่งเว้าระหว่างทาง"""
    P = []
    for i in range(n + 1):
        a = math.pi / 2 * i / n
        q = r + (amp[i - 1] if 0 < i < n else 0)
        P.append((cx - sx * q * math.cos(a), cy - sy * q * math.sin(a)))
    return P


def bed(p, o, c=0.92, grass=True):
    slab(p, o, SOIL, c=c, **BED)


def ripple(p, pts, w=0.03, c=0.30):
    """ระลอกน้ำสะท้อนจันทร์"""
    with floor(p, WZ + 0.004):
        stroke(p, pts, w, WTR, c=c, taper=[0.0] + [1.0] * (len(pts) - 2) + [0.0])


def fallen(p, x, y, rz, L, W, slots, n=3, z=0.006, c=0.8):
    """ใบกล้วยร่วงแนบพื้น (4n + 2 tris)"""
    with p.at(x, y, z, rz=rz):
        T = np.linspace(0, 1, n + 1)
        wf = lambda t: W * float(np.interp(t, (0, 0.12, 0.45, 0.8, 1), (0.1, 0.75, 1.0, 0.8, 0.12)))          # noqa: E731
        cy = lambda t: 0.10 * L * math.sin(t * 2.4)          # noqa: E731
        for i in range(n):
            a, b = T[i], T[i + 1]
            g = 0.06 if i < n - 1 else 0
            for s in (1, -1):
                q = [(a * L, cy(a), 0.004), (b * L, cy(b), 0.004), ((b - g) * L + 0.04, cy(b) + s * wf(b), 0), (a * L + 0.05, cy(a) + s * wf(a), 0)]
                p.poly(q if s > 0 else q[::-1], slots[0 if s > 0 else 1], c)
        p.poly([(-0.16 * L, -0.02, 0.006), (L * 0.95, cy(0.95) - 0.006, 0.006), (L * 0.95, cy(0.95) + 0.006, 0.006), (-0.16 * L, 0.02, 0.006)], STEM, c)


def petals(p, pts, z=0.006, s=0.075, c=0.8):
    """กลีบดอกไม้แดงขาว (2 tris ต่อกลีบ)"""
    for i, (x, y) in enumerate(pts):
        a = i * 2.4 + x
        q = [(x + s * math.cos(a), y + s * math.sin(a), z), (x + s * 0.55 * math.cos(a + 1.5), y + s * 0.55 * math.sin(a + 1.5), z), (x - s * math.cos(a), y - s * math.sin(a), z), (x + s * 0.55 * math.cos(a - 1.5), y + s * 0.55 * math.sin(a - 1.5), z)]
        p.poly(q, RED if i % 3 else WHT, c)


@piece
def floor_a():
    """ร่องสวนคดเคี้ยว: สันดินกับร่องน้ำดำ ปากร่องอยู่กลางขอบทุกด้าน หมุนวางอย่างไรน้ำก็ไหลต่อกัน"""
    p = Piece("floor_a", **FLOOR)
    base(p)
    a = bank(2, -2, 1.6, (0.10, 0.17, 0.02, -0.08), sx=1, sy=-1)
    b = bank(-2, 2, 1.6, (-0.06, 0.10, 0.18, 0.06), sx=-1, sy=1)
    a2 = bank(2, -2, 2.4, (0.05, -0.02, 0.06, 0.12), sx=1, sy=-1)
    b2 = bank(-2, 2, 2.4, (0.10, 0.16, 0.02, -0.04), sx=-1, sy=1)
    bed(p, [(2, -2)] + a[::-1])
    bed(p, [(-2, 2)] + b[::-1])
    bed(p, a2 + [(2, 2)] + b2 + [(-2, -2)])
    ripple(p, [(-0.10, -1.7), (-0.02, -1.2), (0.32, -0.62)], 0.045)
    ripple(p, [(-1.45, -0.02), (-0.85, 0.16), (-0.42, 0.52)], 0.04)
    fallen(p, -1.45, -1.15, 20, 1.15, 0.24, (LEAF, LEAFD), 2, c=0.72)
    with floor(p, 0.004):                                                         # หญ้าริมร่อง
        for x, z, s in ((-0.95, -1.62, 0.26), (1.30, 1.25, 0.30), (0.52, 0.72, 0.24), (1.35, -1.20, 0.26), (-1.4, 1.3, 0.28)):
            for k in range(3):
                a_ = 1.1 * k + x * 3
                fill(p, [(x, z), (x + s * math.cos(a_), z + s * math.sin(a_)), (x + s * 0.55 * math.cos(a_ + 0.55), z + s * 0.55 * math.sin(a_ + 0.55))], GRS, 0.75)
    return p


@piece
def floor_b():
    """บ่อกลางร่องสวน สะพานไม้กระดานคู่พาดข้าม ใบบัว"""
    p = Piece("floor_b", **FLOOR)
    base(p)
    for i, amp in enumerate(((0.05, -0.05, 0.08), (-0.02, 0.10, 0.02), (0.08, 0.02, -0.04), (0.0, 0.06, 0.04))):
        sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[i]
        o = [(2 * sx, 2 * sy)] + bank(2 * sx, 2 * sy, 1.6, amp, 4, sx, sy)
        bed(p, o)
    for x, a, c in ((-0.16, 4, 0.92), (0.24, 2, 0.76)):                            # กระดานคู่
        with p.at(x, 0.0, 0.012, rz=a):
            slab(p, [(-0.17, -1.96), (0.17, -1.96), (0.17, 1.96), (-0.17, 1.96)], WOOD, c=c, edge=WOODD, cb=0.6, gap=0, bev=0.025, depth=0.03)
    for y in (-1.25, 1.10):
        with p.at(0.04, y, 0.016, rz=2):
            p.flat(-0.44, 0.44, -0.05, 0.05, 0, WOODD, 1.1)
    for x, y, r, a in ((-0.92, 0.42, 0.34, 200), (-0.70, -0.30, 0.22, 60), (0.95, -0.35, 0.30, 320)):
        pad(p, x, y, r, a, LEAF, WZ + 0.012, 0.85, 7)
    petals(p, ((0.86, 0.30),), WZ + 0.02)
    ripple(p, [(0.62, 0.62), (1.25, 0.42)], 0.04)
    return p


@piece
def floor_c():
    """บ่อบัวที่จันทร์ตกลงไป: ดอกบัวเรืองฟ้าบนเงาจันทร์"""
    p = Piece("floor_c", light={"color": CM, "z": 0.2, "range": 5}, **FLOOR)
    base(p)
    for i in range(4):
        sx, sy = ((1, 1), (-1, 1), (-1, -1), (1, -1))[i]
        o = [(2 * sx, 2 * sy)] + bank(2 * sx, 2 * sy, 1.6, (-0.22, -0.34, -0.20), 4, sx, sy)
        bed(p, o)
    with floor(p, WZ + 0.004):
        fill(p, circle(0.05, 0.0, 0.92, 9), WTR, 0.36)                            # เงาจันทร์ในน้ำ
        fill(p, circle(0.12, 0.04, 0.62, 8, 0.3), MND, 0.42, -0.003)
    for x, y, r, a in ((-0.78, -0.42, 0.32, 30), (0.84, 0.50, 0.28, 215), (-0.50, 0.78, 0.22, 290)):
        pad(p, x, y, r, a, LEAF, WZ + 0.014, 0.9, 4)
    lotus(p, 0.10, 0.02, WZ + 0.02, 0.26, (MN, HOT), 5, 1.1, 0.60, 0.9, inner=3)
    return p


# ================================================================ ผนัง 4 ม. ระหว่างลำไผ่ใหญ่
H = 7.2
FOOT = [(-0.34, 0.0), (-0.31, 0.13), (-0.13, 0.27), (0.0, 0.31)]
CX, CR, CY = 2.0, 0.145, -0.15                          # ลำไผ่ที่รอยต่อ
RZ, RY, RR = 2.34, -0.26, 0.055                         # ราวไผ่
FADE = [(0, 1.0), (2.8, 1.0), (3.8, 0.72), (5.0, 0.36), (6.2, 0.14), (7.4, 0.035)]
CZ = (0.08, 1.72, 2.12, 3.6, 5.2, H)                     # ช่วงของลำไผ่ (ช่วงที่สอง = ผ้าแดง)


def culm(p, sides=(-1, 1), cloth=True):
    """ลำไผ่ใหญ่ครึ่งซีกที่ขอบซ้ายขวา ผ้าแดงผูกสูงเท่ากัน"""
    for sg in sides:
        with p.at(mx=sg < 0):
            A, B, C = (CX - CR, CY), (CX - CR * 0.52, CY - CR * 0.86), (CX, CY - CR * 0.86)
            for k, (z0, z1) in enumerate(zip(CZ, CZ[1:])):
                sl = RED if k == 1 else BAM
                e = 0.012 if k == 1 else 0.0
                p.poly([(A[0] - e, A[1], z0), (B[0], B[1] - e, z0), (B[0], B[1] - e, z1), (A[0] - e, A[1], z1)], sl, 0.80)
                p.poly([(B[0], B[1] - e, z0), (C[0], C[1] - e, z0), (C[0], C[1] - e, z1), (B[0], B[1] - e, z1)], sl, 1.0)
            for z in (0.98, 3.05):                                                # ข้อไผ่
                p.poly([(A[0] - 0.012, A[1], z), (B[0], B[1] - 0.012, z), (B[0], B[1] - 0.012, z + 0.045), (A[0] - 0.012, A[1], z + 0.045)], BAMD, 0.8)
                p.poly([(B[0], B[1] - 0.012, z), (C[0], C[1] - 0.012, z), (C[0], C[1] - 0.012, z + 0.045), (B[0], B[1] - 0.012, z + 0.045)], BAMD, 1.0)


GROVE = ("#081b18", (0.28, 3.3, 5.8, 6.8, 8.0), (1.0, 1.0, 0.34, 0.16, 0.10))          # สีกับความมืดตามความสูง: ห้อง
AGROVE = ("#071815", (0.48, 3.6, 7.6, 9.6, 11.4), (1.0, 1.0, 0.42, 0.20, 0.10))          # ลานบอส


def gv(z, g=GROVE):
    """สีจุดของดงมืดที่ความสูง z"""
    k = float(np.interp(z, g[1], g[2]))
    return tuple(v * k for v in dk(g[0])[1])


def grove(p, pts, y=0.0, g=GROVE):
    """แผ่นดงมืดหลังรั้ว (x, z) สีคงที่: มองเฉียงไปตามทางเดินไม่ถูกขอบแสงแดงของฉากย้อมทั้งแผ่น"""
    fill(p, pts, dk(g[0])[0], [gv(z, g) for _, z in pts], y)


def dark(p, x0, x1, zs, hole=None, n=1, g=GROVE):
    """ดงมืดเต็มช่วง zs = ระดับแถว  hole = (x0, x1, ถึงระดับ) ช่องเปิดจากพื้น"""
    for a, b in zip(zs, zs[1:]):
        for u, v in (((x0, hole[0]), (hole[1], x1)) if hole and b <= hole[2] + 1e-6 else [(x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n) for i in range(n)]):
            grove(p, [(u, a), (v, a), (v, b), (u, b)], 0.0, g)


def crown(p, x, z, s_, L, h, y=0.014):
    """เงาใบกล้วยค้อมปลายฉีกบนยอดดง (6 tris)  s_ = ทิศที่ใบทอด ±1"""
    o = [(-0.06, 0.0), (0.07, 0.66), (0.42, 1.0), (0.74, 0.84), (1.0, 0.40), (0.66, 0.56), (0.55, 0.30), (0.24, 0.0)]
    grove(p, [(x + s_ * L * u, z + h * v) for u, v in o], y)


CROWN = ((-1.75, 1, 2.1, 1.25), (0.95, -1, 1.7, 0.95), (0.55, 1, 1.9, 1.35))


def tops(p, k=(0, 1, 2), x0=-2, x1=2):
    """ขอบบนของดงมืด: พุ่มเรียบต่อกันที่รอยต่อ + ใบค้อมโผล่พ้น"""
    grove(p, [(x0, 5.8), (x1, 5.8), (x1, 6.45), ((x0 + x1) / 2 + 0.3, 6.75), (x0, 6.45)])
    for i in k:
        x, sg, L, h = CROWN[i]
        crown(p, x, 6.35, sg, L, h, 0.012 + 0.008 * i)


def back(p, k=(0, 2)):
    """ดงมืดหลังรั้ว ยอดเป็นเงาใบไม้"""
    dark(p, -2, 2, (0.28, 3.3, 5.8))
    tops(p, k)


def rail(p, x0=-2, x1=2, seg=1, z=RZ, y=RY, r=RR, c=1.0):
    X = [x0 + (x1 - x0) * i / seg for i in range(seg + 1)]
    p.hpipe(X, y, z, r, BAM, 3, 100, 290, c)


def plain_bay(p, cx):
    """ผนังเปล่า 1 ช่วง ใช้คำนวณแสงที่ขอบรอยต่อ"""
    with p.at(cx):
        p.profile(FOOT, [-2, 2], SOIL)
        p.rect(-2, 2, 0.28, 6.6, LEAFD, 0.0)
        p.rect(-1.8, 1.8, 0.2, 2.5, BAMD, -0.12)
        culm(p)
        rail(p)


WALL = dict(budget=450, amb=(0.52, 0.52, 0.54), aod=0.7, aok=0.9, fade=FADE, lock=(2.0, plain_bay))


def foot(p, X=(-2, -0.7, 0.6, 2), tufts=()):
    p.profile(FOOT, list(X), [MUD, SOIL, GRS], 0.95)
    for x, h, n in tufts:
        tuft(p, x, -0.24, 0.10, h, n, GRS, 0.055, 0.6)


FLAGZ = 3.02


def flags(p, n=9, sag=0.46, on=None, y=-0.33):
    """ธงกระดาษราวงานแต่ง ขึงจากลำไผ่ถึงลำไผ่ ปลายสองข้างสูงเท่ากันทุกผนัง"""
    r = p.rng
    f = lambda x: FLAGZ - sag * (1 - (x / 2.0) ** 2)          # noqa: E731
    Y = lambda x: CY - CR * 0.86 - 0.02 + (y - CY + CR * 0.86 + 0.02) * (1 - (x / 2.0) ** 2)          # noqa: E731
    X = np.linspace(-2, 2, n + 1)
    for a, b in zip(X, X[1:]):
        p.poly([(a, Y(a), f(a) - 0.012), (b, Y(b), f(b) - 0.012), (b, Y(b), f(b) + 0.012), (a, Y(a), f(a) + 0.012)], WOODD, 1.2)
    for i in range(n):
        if on is not None and i not in on:
            continue
        m = (X[i] + X[i + 1]) / 2
        w, L, d = 0.13, r.uniform(0.24, 0.34), r.uniform(-0.05, 0.05)
        z0, z1 = f(m - w), f(m + w)
        q = [(m - w * 0.75 + d, Y(m) - 0.02, z0 - L), (m + d * 1.3, Y(m) - 0.03, (z0 + z1) / 2 - L * 0.62), (m + w * 0.75 + d, Y(m) - 0.02, z1 - L), (m + w, Y(m), z1), (m - w, Y(m), z0)]
        p.poly(q, RED if i % 2 else WHT, [0.75, 0.85, 0.75, 1.0, 1.0])


@piece
def wall_a():
    """รั้วไผ่ปลายแหลม ดงใบกล้วยทะลักข้ามรั้ว ธงกระดาษงานแต่งยังขึงอยู่ โคมแดงดวงเดียวห้อยราว จุดธูปแดงในช่องรั้ว"""
    p = Piece("wall_a", **WALL)
    r = p.rng
    foot(p, tufts=((-1.45, 0.36, 3), (0.95, 0.32, 2)))
    back(p)
    for x, z, a, L, W, b, n_ in ((-0.55, 2.3, 108, 3.3, 0.46, 82, 6), (-0.35, 2.4, 66, 3.4, 0.46, 60, 6), (0.95, 2.3, 97, 3.2, 0.44, -48, 5), (1.0, 2.3, 60, 2.1, 0.40, 95, 5), (0.35, 2.4, 140, 2.3, 0.38, 80, 5)):
        wleaf(p, x, z, a, L, W, LF if n_ > 5 else LD, (-0.02, -0.18), b, n_, rib=STEM if n_ > 5 else None, c=0.98)
    X = [-1.58, -1.16, -0.74, -0.34, 0.08, 0.50, 0.92, 1.36]
    for i, x in enumerate(X):
        h = r.uniform(2.46, 3.05)
        pole(p, x, 0.16, h, r.uniform(0.105, 0.135), -0.10, BAM if i % 3 else BAMD, r.uniform(0.82, 1.05) if i % 3 else 1.15, r.uniform(-0.06, 0.06), WHT, (r.uniform(1.2, 1.9),) if i % 3 != 1 else (), BAMD if i % 3 else BAM)
    for x in (-0.17, -0.10):                                                      # จุดแดงในช่องมืด
        fill(p, circle(x, 1.42 + x * 0.3, 0.022, 4), RD, 1.0, -0.03)
    p.hpipe([-1.86, 1.86], -0.24, 0.92, 0.045, BAMD, 3, 100, 290, 1.1)
    for x in (X[1], X[4], X[7]):                                                  # เชือกรัด
        for z in (RZ,):
            stroke(p, [(x - 0.09, z - 0.085), (x + 0.09, z + 0.085)], 0.04, THAT, RY - 0.062 if z > 1 else -0.29, c=0.9)
    rail(p)
    culm(p)
    flags(p)
    lantern(p, 0.71, -0.205, 1.72, 0.165, 0.34, RD, WOODD, 6, 1.0, RED, 2, (0.71, -0.26, RZ - 0.03))
    p.glow(0.71, -0.45, 1.65, L_RED, 1.5, 1.3)
    wleaf(p, -1.75, 2.75, 40, 1.75, 0.34, LF, (-0.10, -0.34), 125, 5, rib=STEM, c=1.0)     # ใบทับหน้ารั้ว
    return p


@piece
def wall_b():
    """เรือนไม้เก่าเอียงโผล่กลางดง ประตูแง้มแสงแดง โคมคู่ใต้ชายคาจาก บันไดจมน้ำ"""
    p = Piece("wall_b", light={"color": CR_, "x": 0.05, "y": -1.0, "z": 2.2, "range": 5}, **WALL)
    r = p.rng
    foot(p, X=(-2, 2), tufts=((-1.62, 0.36, 2), (1.6, 0.30, 2)))
    # ดงมืด + ช่องเรือน
    dark(p, -2, 2, (0.28, 3.3, 5.8), (-1.38, 1.38, 3.3))
    tops(p, (0, 1))
    p.rect(-1.45, 1.45, 0.25, 1.0, GAP, 0.62, 1.0)
    for sg in (-1, 1):
        q = [(sg * 1.38, 0.0, 0.28), (sg * 1.38, 0.62, 0.28), (sg * 1.38, 0.62, 3.3), (sg * 1.38, 0.0, 3.3)]
        p.poly(q if sg < 0 else q[::-1], WTR, 0.02)
    with p.at(0.0, 0.0, 0.0, ry=2.6):                                             # ตัวเรือนเอียง
        n = 8
        for i in range(n):                                                        # ฝาไม้กระดาน
            a, b = -1.42 + i * 2.84 / n, -1.42 + (i + 1) * 2.84 / n
            m = (a + b) / 2
            segs = ((0.80, 3.3),)
            if -0.18 < m < 0.68:
                segs = ((2.32, 3.3),)
            elif -1.10 < m < -0.40:
                segs = ((0.80, 1.22), (2.10, 3.3))
            for z0, z1 in segs:
                p.rect(a + 0.008, b - 0.008, z0, z1, WOOD, 0.24, r.uniform(0.66, 0.92))
        p.rect(-1.45, 1.45, 0.75, 3.3, GAP, 0.30, 1.0)
        # ประตูแง้ม
        p.rect(-0.02, 0.72, 0.80, 2.32, RDD, 0.28, [0.75, 0.55, 0.22, 0.30])
        p.poly([(0.10, 0.27, 0.80), (0.42, 0.27, 0.80), (0.30, 0.27, 2.30), (0.16, 0.27, 2.30)], RD, [0.85, 0.85, 0.35, 0.35])
        fill(p, [(0.30, 0.80), (0.58, 0.80), (0.56, 1.50), (0.50, 1.66), (0.52, 1.80), (0.44, 1.90), (0.36, 1.80), (0.38, 1.66), (0.31, 1.52)], GAP, 1.0, 0.262)          # เงาเจ้าสาวนั่งรอ
        with p.at(-0.02, 0.24, 0, rz=-52):
            p.rect(0, 0.40, 0.82, 2.30, WOODD, 0.0, [0.9, 1.2, 1.2, 0.9], two=True)
        # หน้าต่างลูกกรง
        p.rect(-1.08, -0.38, 1.22, 2.10, RDD, 0.27, [0.60, 0.75, 0.35, 0.28])
        for k in range(4):
            x = -0.98 + k * 0.17
            p.rect(x - 0.022, x + 0.022, 1.22, 2.10, WOODD, 0.23, 1.0)
        for a, b, z0, z1 in ((-1.14, -0.32, 1.14, 1.22), (-1.14, -0.32, 2.10, 2.18), (-0.10, 0.80, 2.32, 2.42)):
            p.box(a, b, 0.17, 0.24, z0, z1, WOODD, skip="lrbd", c=1.2)
        p.box(-1.44, 1.44, -0.10, 0.24, 0.62, 0.80, WOODD, skip="lrb", c=1.15, cb=0.7, t=WOOD)          # คานพื้น
        for x in (-1.12, 0.95):
            p.box(x - 0.09, x + 0.09, -0.02, 0.16, 0.10, 0.64, WOODD, skip="tdb", c=0.9)
        for i in range(3):                                                        # บันได
            z = 0.17 + i * 0.17
            p.box(0.00, 0.66, -0.335 + i * 0.085, -0.24 + i * 0.085, z, z + 0.055, WOOD, skip="lrbd", c=0.95, cb=0.6)
        # ชายคาจาก
        m = 6
        for i in range(m):
            a, b = -1.60 + i * 3.2 / m, -1.60 + (i + 1) * 3.2 / m
            z = 2.66 + r.uniform(-0.05, 0.05)
            c = r.uniform(0.78, 1.0)
            p.poly([(a, -0.33, z + 0.07), (a + (b - a) * 0.5, -0.345, z - 0.10 + r.uniform(-0.04, 0.03)), (b, -0.33, z + 0.07), (b, 0.0, 3.38), (a, 0.0, 3.38)], THAT, [c, c * 0.9, c, c * 0.62, c * 0.62])
        p.poly([(-1.6, 0.24, 3.2), (1.6, 0.24, 3.2), (1.6, -0.32, 2.70), (-1.6, -0.32, 2.70)], WOODD, 0.55)
        for x, z, q in ((-0.62, 2.28, 0.19), (0.98, 2.22, 0.17)):                    # โคมคู่
            lantern(p, x, -0.185, z, q, q * 2.0, RD, WOODD, 6, 1.0, RED, 2, (x, -0.185, 2.74))
            p.glow(x, -0.35, z - 0.05, L_RED, 1.7, 1.2)
    p.glow(0.3, -0.1, 1.4, L_RED, 1.6, 0.9)
    for sg in (-1, 1):                                                            # รั้วสองข้าง
        for i, x in enumerate((1.50, 1.74)):
            pole(p, sg * x, 0.16, r.uniform(2.55, 2.95), 0.11, -0.10, BAM if i else BAMD, 0.95, 0.03 * sg, WHT, (r.uniform(0.9, 1.4),) if i else (), BAMD)
        rail(p, *((-2, -1.36) if sg < 0 else (1.36, 2)))
    culm(p)
    flags(p, 8, 0.30, (0, 1, 6, 7), -0.345)
    for x, z, a, L, W, b in ((-1.25, 2.9, 82, 3.1, 0.46, 62), (1.35, 2.85, 99, 3.2, 0.46, 58), (0.1, 3.35, 80, 2.6, 0.40, 40)):
        wleaf(p, x, z, a, L, W, LF if abs(x) > 1 else LD, (-0.03, -0.20), b, 5, c=0.98)
    return p


def figure(p, x, y, h, c=1.0, slot=GAP, kind=0, red=True):
    """เงาแขกในขบวน ยืนนิ่ง (~14 tris)"""
    w = h * 0.135
    o = [(x - w, 0.0), (x + w, 0.0), (x + w * 0.80, h * 0.42), (x + w * 1.02, h * 0.74), (x + w * 0.45, h * 0.82), (x - w * 0.45, h * 0.82), (x - w * 1.02, h * 0.74), (x - w * 0.80, h * 0.42)]
    fill(p, [(u, z + 0.05) for u, z in o], slot, c, y)
    fill(p, circle(x, h * 0.90 + 0.05, h * 0.066, 6, 0.5), slot, c, y - 0.004)
    if kind == 1:                                                                 # ร่มกลด
        fill(p, [(x + w * 1.2 - 0.015, h * 0.4), (x + w * 1.2 + 0.015, h * 0.4), (x + w * 1.2 + 0.012, h * 1.36), (x + w * 1.2 - 0.012, h * 1.36)], slot, c, y - 0.002)
        fill(p, [(x + w * 1.2 - h * 0.33, h * 1.10), (x + w * 1.2, h * 1.16), (x + w * 1.2 + h * 0.33, h * 1.10), (x + w * 1.2 + h * 0.17, h * 1.29), (x + w * 1.2, h * 1.37), (x + w * 1.2 - h * 0.17, h * 1.29)], slot, c, y - 0.004)
    elif kind == 2:                                                               # พานขันหมาก
        fill(p, [(x - w * 1.5, h * 0.56), (x + w * 1.5, h * 0.56), (x + w * 0.9, h * 0.62), (x + w * 0.5, h * 0.80), (x, h * 0.96), (x - w * 0.5, h * 0.80), (x - w * 0.9, h * 0.62)], slot, c, y - 0.006)
    if red:
        fill(p, circle(x + w * 0.3, h * 0.60, 0.026, 4), RD, 1.0, y - 0.012)


@piece
def wall_c():
    """ช่องโหว่ของดงกล้วย: หลังม่านใบคือขบวนขันหมากร้อยปี ยืนรอในหมอกจันทร์ มีแค่จุดธูปแดงที่อก"""
    p = Piece("wall_c", light={"color": CM, "x": 0.0, "y": -0.7, "z": 1.5, "range": 6.5}, **WALL)
    r = p.rng
    for a, b in ((-2, -1.50), (1.42, 2)):
        p.profile(FOOT, [a, b], [MUD, SOIL, GRS], 0.95)
    dark(p, -2, 2, (0.28, 3.4, 5.8), (-1.50, 1.42, 3.4))
    tops(p, (1, 2))
    # หมอกจันทร์กับน้ำท่วม
    D = 1.15
    for z0, z1, k0, k1 in ((0.05, 0.75, 0.42, 0.62), (0.75, 1.7, 0.62, 0.34), (1.7, 3.5, 0.34, 0.05)):
        p.rect(-1.62, 1.54, z0, z1, MND, D, [k0 * 0.8, k0, k1, k1 * 0.8])
    fill(p, circle(0.34, 1.22, 0.62, 10), MN, [0.42, 0.36, 0.30, 0.24, 0.20, 0.20, 0.24, 0.30, 0.36, 0.42], D - 0.01)
    p.poly([(-1.5, -0.10, 0.03), (1.42, -0.10, 0.03), (1.54, D, 0.05), (-1.62, D, 0.05)], WTR, [0.32, 0.32, 0.95, 0.85])
    for x0, x1, y in ((-0.9, 0.5, 0.10), (0.1, 1.2, 0.36)):                         # ระลอก
        p.poly([(x0, y, 0.045), (x1, y + 0.015, 0.045), (x1 - 0.2, y + 0.05, 0.047), (x0 + 0.25, y + 0.045, 0.047)], MND, 0.75)
    for sg, e in ((-1, -1.50), (1, 1.42)):                                         # ขอบช่อง
        q = [(e, 0.0, 0.0), (e + sg * 0.12, D, 0.0), (e + sg * 0.12, D, 3.4), (e, 0.0, 3.4)]
        p.poly(q if sg < 0 else q[::-1], MND, [0.03, 0.16, 0.02, 0.0])
        q = [(e, y, z) for y, z in FOOT] + [(e, 0.0, 0.0)]
        p.poly(q[::-1] if sg < 0 else q, SOIL, 0.6)
    # ขบวน: แถวหลังจาง แถวหน้าดำ
    for x, h, k in ((-0.92, 1.50, 0), (-0.30, 1.56, 2), (0.86, 1.50, 0), (1.22, 1.44, 1)):
        figure(p, x, 0.98, h, 0.13, MND, k, False)
    for x, h, k in ((-0.62, 1.78, 1), (0.06, 1.70, 2), (0.56, 1.82, 0)):
        figure(p, x, 0.72, h, 1.0, GAP, k)
    # รั้วพัง
    for x, h, l in ((-1.34, 0.95, 0.10), (-1.08, 0.52, -0.05), (1.02, 0.44, 0.06), (1.28, 0.98, -0.12)):
        pole(p, x, 0.02, h, 0.10, -0.12, BAMD, 1.1, l, WHT, ())
    # ต้นกล้วยสองข้าง
    for x, t, w in ((-1.60, -0.06, 0.20), (1.56, 0.08, 0.22)):
        for i, (a, b) in enumerate(((-1.0, -0.45), (-0.45, 0.42), (0.42, 1.0))):
            ya, yb = (-0.02 - 0.20 * math.sqrt(max(0, 1 - v * v)) for v in (a, b))
            for z0, z1, s0, s1 in ((0.10, 1.5, 1.18, 1.0), (1.5, 3.5, 1.0, 0.72)):
                f = lambda z, v, s: (x + t * (z - 0.1) / 3.4 + v * w * s, z)          # noqa: E731,B023
                (xa, _), (xb, _), (xc, _), (xd, _) = f(z0, a, s0), f(z0, b, s0), f(z1, b, s1), f(z1, a, s1)
                p.poly([(xa, ya, z0), (xb, yb, z0), (xc, yb, z1), (xd, ya, z1)], (SHEA, STEM, SHEA)[i], (0.9, 1.0, 0.75)[i])
        for z, d in ((1.05, 0.05), (2.1, -0.04)):                                    # กาบแห้ง
            fill(p, [(x - w * 0.8 + d, z + 0.34), (x + w * 0.7 + d, z + 0.30), (x + w * 0.35 + d, z - 0.22), (x - 0.04 + d, z), (x - w * 0.6 + d, z - 0.34)], DRY, [1, 1, 0.7, 0.8, 0.7], -0.235)
    # ปลีกล้วยห้อย
    p.tube([(1.46, -0.10, 3.36), (1.10, -0.26, 3.42), (0.84, -0.29, 3.10), (0.80, -0.29, 2.62)], 0.035, STEM, 3)
    p.lathe([(0.0, -0.30), (0.105, -0.12), (0.125, 0.02), (0.05, 0.16)], BLOS, 6, (0.80, -0.24, 2.44), caps=(False, False), angle=70, c=[0.7, 1.0, 1.1, 0.9], sq=(1, 0.75))
    p.poly([(0.72, -0.33, 2.44), (0.90, -0.335, 2.46), (0.96, -0.34, 2.30)], RED, [1.0, 1.0, 1.3])
    for k in range(4):                                                            # หวีกล้วยดิบ
        x = 0.69 + 0.07 * k
        p.poly([(x - 0.025, -0.30, 2.92), (x + 0.03, -0.32, 2.92), (x + 0.05 + 0.02 * (k - 2), -0.34, 2.72), (x + 0.01 + 0.02 * (k - 2), -0.34, 2.70)], STEM if k % 2 else LEAFL, 1.0)
    for x, z, a, L, W, b, s in ((-1.60, 3.3, 72, 2.9, 0.44, 78, LF), (-1.62, 3.3, 96, 2.9, 0.40, 25, LD), (1.58, 3.4, 104, 2.9, 0.44, 66, LF), (1.60, 3.4, 82, 2.8, 0.38, 20, LD), (-1.48, 3.25, 24, 1.9, 0.38, 76, LF), (1.50, 3.35, 152, 1.55, 0.34, 70, LF)):
        wleaf(p, x, z, a, L, W, s, (-0.06, -0.30), b, 4, c=0.95, rib=None)
    for sg in (-1, 1):
        rail(p, *((-2, -1.52) if sg < 0 else (1.46, 2)))
    culm(p)
    p.glow(0.0, -0.35, 0.9, L_MOON, 2.0, 0.55)
    return p


@piece
def corner():
    """กอไผ่ใหญ่มัดผ้าแดงบนเนินดิน"""
    p = Piece("corner", budget=300, amb=WALL["amb"], aod=0.7, aok=0.9, fade=FADE)
    p.lathe([(0.78, 0.0), (0.72, 0.16), (0.50, 0.34)], SOIL, 9, caps=(False, True), angle=35, fslots=[MUD, GRS], c=[0.8, 1.0, 1.0])
    for i, (x, y, q, h) in enumerate(((0.30, -0.28, 0.24, 7.5), (-0.30, -0.26, 0.23, 7.2), (0.02, 0.32, 0.25, 7.7), (0.48, 0.22, 0.13, 4.6))):
        p.lathe([(q, 0.2), (q, 3.4), (q * 0.94, 5.0), (q * 0.88, h)], BAM if i != 1 else BAMD, 6, (x, y, 0), caps=(False, h < 5), angle=50, ph=30 * i, c=[1.0, 1.0, 1.0, 1.0] if i != 1 else 1.25)
        if i < 3:
            for z in ((1.02, 2.72) if i < 2 else (1.3,)):
                p.lathe([(q * 1.07, z), (q * 1.07, z + 0.06)], BAMD if i != 1 else BAM, 6, (x, y, 0), caps=(False, False), angle=30, ph=30 * i, c=0.8)
    p.lathe([(0.575, 1.66), (0.60, 1.92), (0.56, 2.18)], RED, 7, caps=(False, False), angle=40, c=[0.7, 1.0, 1.0], ph=12)
    with p.at(rz=-20):
        p.poly([(-0.07, -0.565, 1.95), (0.08, -0.565, 1.92), (0.15, -0.62, 1.25), (0.06, -0.62, 1.40), (-0.03, -0.62, 1.18)], RED, [1.1, 1.1, 0.8, 0.8, 0.8], two=True)
    return p


# ================================================================ ของใช้ซ้ำ
def stem(p, x, y, z0, z1, r0, r1, lean=(0, 0), seg=6, rows=2, c=1.0, slots=(SHEA, STEM)):
    """ต้นกล้วย (ลำกาบ) ตั้งเอน"""
    S_ = []
    for k in range(rows + 1):
        t = k / rows
        q = r0 + (r1 - r0) * t
        cx, cy = x + lean[0] * t * t, y + lean[1] * t * t
        S_.append([(cx + q * math.cos(2 * math.pi * i / seg + 0.3 * k), cy + q * math.sin(2 * math.pi * i / seg + 0.3 * k), z0 + (z1 - z0) * t) for i in range(seg)])
    p.loft(S_, [slots[i % 2] for i in range(seg)], angle=60, c=[0.8 * c] + [c] * rows)
    return x + lean[0], y + lean[1], z1


def blossom(p, x, y, z, r, L, seg=6, c=1.0, glow=False):
    """ปลีกล้วย ปลายชี้ลง โคนที่ z"""
    p.lathe([(0.0, -L), (r * 0.72, -L * 0.62), (r, -L * 0.30), (r * 0.42, 0.0)], BLOS, seg, (x, y, z), caps=(False, False), angle=70, c=[0.7 * c, 0.95 * c, 1.1 * c, 0.9 * c])
    p.poly([(x - r * 0.55, y - r * 0.92, z - L * 0.22), (x + r * 0.62, y - r * 0.86, z - L * 0.20), (x + r * 1.15, y - r * 1.25, z - L * 0.62), (x + r * 0.15, y - r * 1.35, z - L * 0.52)], RD if glow else RED, [0.9, 0.9, 1.0, 1.0] if not glow else [0.8, 0.7, 0.3, 0.4], two=True)


def coco(p, x, y, z, r=0.10, on=1.0, seg=6):
    """ตะเกียงกะลามะพร้าว (~20 tris)"""
    p.lathe([(r * 0.45, 0.0), (r, r * 0.62), (r * 0.94, r * 0.86)], BARK, seg, (x, y, z), caps=(False, False), angle=50, c=[0.7, 1.1, 1.3])
    p.poly([(x + r * 0.92 * math.cos(2 * math.pi * i / seg), y + r * 0.92 * math.sin(2 * math.pi * i / seg), z + r * 0.70) for i in range(seg)], WM, 0.55 * on)
    if on > 0.5:
        p.lathe([(r * 0.24, 0), (0, r * 1.15)], HOT, 4, (x, y, z + r * 0.70), caps=(False, False), angle=20, c=[1.0, 0.8])


def joss(p, x, y, z, h, dx=0.0, dy=0.0):
    """ธูปหนึ่งดอก ปลายแดง (8 tris)"""
    p.poly([(x - 0.008, y, z), (x + 0.008, y, z), (x + dx + 0.006, y + dy, z + h), (x + dx - 0.006, y + dy, z + h)], CLAY, 1.0, two=True)
    p.lathe([(0.0, -0.03), (0.022, 0.0), (0.0, 0.04)], RD, 3, (x + dx, y + dy, z + h), caps=(False, False), angle=10, c=1.0)


def jar(p, x, y, z, R, h, seg=9, slot=GLZ, band=BRS, water=None, tilt=(0, 0), c=1.0, tops=None):
    """โอ่งเคลือบ ปากกว้าง มีแถบลายสลักรอบบ่า"""
    with p.at(x, y, z, rx=tilt[0], ry=tilt[1]):
        p.lathe([(0.55 * R, 0.0), (0.93 * R, 0.30 * h), (R, 0.55 * h), (0.93 * R, 0.70 * h), (0.66 * R, 0.92 * h), (0.74 * R, h), (0.62 * R, h * 0.985)], slot, seg, caps=(False, False), angle=50,
                c=[0.6 * c, 0.9 * c, 1.0 * c, 1.0 * c, 0.9 * c, 1.15 * c, 0.6 * c], fslots=[slot, slot, band, slot, slot, slot])
        if water is not None:
            o = [(0.64 * R * math.cos(2 * math.pi * i / seg), 0.64 * R * math.sin(2 * math.pi * i / seg), 0.94 * h) for i in range(seg)]
            p.poly(o, water[0], water[1])


def jar3(p, x, y, z, R, h, seg=7, slot=CLAY, band=WHT, water=None, c=1.0):
    """โอ่งเล็กแบบย่อ (6*seg + น้ำ)"""
    p.lathe([(0.60 * R, 0.0), (R, 0.50 * h), (0.68 * R, 0.90 * h), (0.76 * R, h)], slot, seg, (x, y, z), caps=(False, False), angle=50, c=[0.6 * c, 1.0 * c, 0.9 * c, 1.15 * c], fslots=[slot, slot, band])
    if water is not None:
        p.poly([(x + 0.70 * R * math.cos(2 * math.pi * i / seg), y + 0.70 * R * math.sin(2 * math.pi * i / seg), z + 0.93 * h) for i in range(seg)], water[0], water[1])


def rib(p, P, w, slot, c=1.0, nrm=(0, 0)):
    """ตอกไผ่แบน เห็นสองด้าน (4 tris ต่อช่วง)  nrm = แกนกลางของตะกร้า ใช้หาทิศข้างของตอก"""
    P = [np.array(q, float) for q in P]
    for a, b in zip(P, P[1:]):
        o = np.array([a[0] - nrm[0], a[1] - nrm[1], 0.0]) if len(nrm) == 2 else np.array([0.0, a[1], a[2]])
        s_ = unit(np.cross(b - a, o + 1e-6)) * w / 2
        p.poly([tuple(a - s_), tuple(b - s_), tuple(b + s_), tuple(a + s_)], slot, c, two=True)


# ================================================================ เสากลางห้อง
PILLAR = dict(budget=500, amb=(0.52, 0.52, 0.54), aod=0.8, aok=0.9, fade=FADE)


@piece
def pillar_a():
    """ต้นไม้เฒ่าผูกผ้าแดง โพรงกลางลำยังมีธูปติด กรวยใบตองกับตะเกียงกะลาที่ราก กิ่งใหญ่แผ่เป็นเงาดำเหนือหัว"""
    p = Piece("pillar_a", r=1.0, light={"color": CR_, "y": -0.9, "z": 1.3, "range": 6}, **{**PILLAR, "fade": [(0, 1.0), (2.8, 1.0), (4.0, 0.72), (5.4, 0.40), (6.8, 0.20), (9.0, 0.07)]})
    n = 9
    A = [math.radians(-110 + 40 * i) for i in range(n)]                           # หน้า 0 หันตรงไป −Y
    rows = ((0.0, (0.98, 1.02, 0.80, 1.08, 0.84, 1.06, 0.82, 1.08, 0.86)), (0.42, (0.74, 0.76, 0.62, 0.78, 0.62, 0.76, 0.62, 0.78, 0.64)), (1.25, (0.58, 0.58, 0.54, 0.58, 0.53, 0.58, 0.54, 0.58, 0.55)),
            (2.9, (0.52, 0.52, 0.50, 0.54, 0.50, 0.53, 0.50, 0.55, 0.50)), (5.5, (0.66, 0.66, 0.54, 0.70, 0.54, 0.68, 0.55, 0.70, 0.56)))
    S_ = [[(q[i] * math.cos(A[i]), q[i] * math.sin(A[i]), z) for i in range(n)] for z, q in rows]
    p.loft(S_, BARK, angle=35, c=[0.75, 0.95, 1.0, 1.0, 1.0], caps=(None, BARK))
    for a, L, z1, z2, w in ((-100, 2.3, 6.9, 7.7, 0.30), (-28, 2.0, 7.2, 8.6, 0.28), (48, 2.4, 6.8, 7.6, 0.30), (122, 2.1, 7.3, 8.7, 0.28), (190, 2.3, 7.0, 7.9, 0.30)):          # กิ่งใหญ่กับพุ่มใบ
        c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.tube([(0.30 * c_, 0.30 * s_, 5.1), (0.95 * c_, 0.95 * s_, z1 - 0.3), (L * c_, L * s_, z2)], [w, w * 0.72, 0.05], BARK, 3, (False, False), c=1.0)
        with p.at(L * 0.80 * c_, L * 0.80 * s_, z2 - 0.25, rz=a, rx=14, ry=-20):
            p.poly([(-0.95, -0.30, 0.10), (-0.40, -0.95, -0.15), (0.35, -0.75, -0.05), (1.15, -0.20, -0.25), (0.70, 0.45, 0.0), (0.10, 0.98, -0.20), (-0.70, 0.55, 0.12)], *dk("#06110f"), two=True)

    def F(u, z, d=0.012):                                                         # จุดบนหน้าตรงของลำต้น u = 0..1
        zs = [q[0] for q in rows]
        k = max(0, min(len(rows) - 2, sum(1 for v in zs if v <= z) - 1))
        t = (z - zs[k]) / (zs[k + 1] - zs[k])
        a, b = (np.array(S_[k][i]) * (1 - t) + np.array(S_[k + 1][i]) * t for i in (0, 1))
        q = a + (b - a) * u
        return (q[0], q[1] - d, z)
    p.poly([F(u, z, 0.010) for u, z in ((0.18, 0.62), (0.80, 0.58), (0.94, 0.98), (0.84, 1.42), (0.56, 1.72), (0.30, 1.48), (0.08, 1.02))], BARK, 1.5)          # ปากโพรง
    p.poly([F(u, z, 0.018) for u, z in ((0.24, 0.70), (0.76, 0.66), (0.86, 1.00), (0.76, 1.36), (0.54, 1.60), (0.36, 1.42), (0.16, 1.02))], RDD, [0.95, 0.95, 0.55, 0.22, 0.10, 0.22, 0.55])
    p.poly([F(u, z, 0.024) for u, z in ((0.36, 0.72), (0.64, 0.70), (0.62, 0.98), (0.50, 1.16), (0.38, 0.98))], RD, [0.9, 0.9, 0.5, 0.3, 0.5])
    for z0, z1, sl, q0, q1 in ((1.92, 2.14, RED, 0.575, 0.590), (2.12, 2.24, WHT, 0.565, 0.565), (2.22, 2.62, RED, 0.585, 0.560)):          # ผ้าผูก
        p.lathe([(q0, z0), (q1, z1)], sl, n, (0, 0, 0), caps=(False, False), angle=40, ph=-110, c=[0.8, 1.05])
    for a, z, L, w, sl in ((-104, 2.2, 1.15, 0.13, RED), (-78, 2.2, 0.85, 0.11, WHT), (20, 2.4, 1.1, 0.13, RED), (140, 2.4, 1.2, 0.14, RED)):          # ชายผ้า
        with p.at(rz=a + 90):
            p.poly([(-w, -0.60, z), (w, -0.60, z), (w * 1.5, -0.68, z - L * 0.6), (w * 0.9, -0.74, z - L), (0.0, -0.72, z - L * 0.84), (-w * 0.5, -0.76, z - L * 1.06), (-w * 0.9, -0.66, z - L * 0.55)], sl, [1.0, 1.0, 0.85, 0.75, 0.8, 0.75, 0.85], two=True)
    for a, q, z1, z0 in ((-150, 0.86, 6.2, 0.10), (-38, 0.90, 6.1, 0.10), (62, 0.90, 6.2, 0.12), (118, 0.96, 6.4, 2.1), (170, 0.92, 6.0, 0.10)):          # รากอากาศ
        c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        p.tube([(q * 0.95 * c_, q * 0.95 * s_, z1), (q * c_ + 0.06, q * s_, (z0 + z1) / 2), (q * 1.08 * c_, q * 1.08 * s_, z0)], 0.036, BARK, 3, (False, False), c=1.15)
    for x, y, h, q in ((-0.42, -0.98, 0.34, 0.11), (-0.20, -1.06, 0.26, 0.09), (0.46, -0.96, 0.30, 0.10)):
        cone(p, x, y, 0.0, q, h, LEAFL, 5, 1.0, None)
    for x, y, h, dx in ((-0.05, -0.98, 0.42, 0.03), (0.06, -1.0, 0.46, -0.02), (0.15, -0.95, 0.40, 0.05)):
        joss(p, x, y, 0.0, h, dx, -0.02)
    coco(p, 0.30, -1.08, 0.0, 0.10)
    coco(p, -0.66, -0.86, 0.0, 0.09)
    p.glow(0, -1.1, 0.9, L_RED, 1.7, 1.3)
    p.glow(0.1, -1.1, 0.3, L_WARM, 1.0, 0.7)
    return p


@piece
def pillar_b():
    """กอกล้วยสามต้น ใบกว้างฉีกเป็นริ้วค้อมลงถึงระดับตา ปลีแดงห้อย กาบแห้งพันโคน"""
    p = Piece("pillar_b", r=0.95, **PILLAR)
    p.lathe([(0.98, 0.0), (0.56, 0.28)], SOIL, 8, caps=(False, True), angle=35, fslots=[MUD, GRS], c=[0.8, 1.0])
    T = [stem(p, 0.05, 0.10, 0.2, 3.9, 0.28, 0.17, (0.16, -0.02), 6, 2), stem(p, -0.48, -0.22, 0.2, 2.8, 0.21, 0.13, (-0.22, -0.10), 6, 1), stem(p, 0.42, -0.34, 0.2, 1.6, 0.14, 0.08, (0.12, -0.12), 5, 1)]
    for (x, y, z), sets in zip(T, (((-112, 2.7, 0.50, 60, 132), (-38, 2.9, 0.54, 56, 126), (30, 2.8, 0.50, 62, 130), (98, 2.7, 0.50, 58, 132), (166, 2.9, 0.54, 60, 126), (222, 2.3, 0.42, 84, 60)),
                                   ((-128, 2.1, 0.42, 58, 128), (170, 2.1, 0.42, 62, 124), (100, 1.9, 0.38, 74, 100)), ((-64, 1.4, 0.30, 64, 112), (24, 1.4, 0.30, 60, 112)))):
        for az, L, W, el, bend in sets:
            bleaf(p, (x, y, z - 0.10), az, L, W, LF, el, bend, 4 if L > 1.6 else 3, two=True, under=LEAF, v=-0.62 if bend > 70 else 0.4, tear=0.35, flap=0.18, c=1.0)
    for a, z, L in ((-70, 1.45, 0.9), (60, 1.9, 1.0), (190, 1.6, 0.9)):               # ใบแห้งห้อยแนบลำ
        with p.at(0.08, 0.10, 0, rz=a + 90):
            p.poly([(-0.10, -0.27, z), (0.12, -0.27, z), (0.20, -0.36, z - L * 0.55), (0.06, -0.38, z - L), (-0.02, -0.34, z - L * 0.7), (-0.15, -0.37, z - L * 0.92), (-0.18, -0.33, z - L * 0.4)], DRY, [1.0, 1.0, 0.85, 0.7, 0.8, 0.7, 0.9])
    x, y, z = T[0]
    p.tube([(x, y, z - 0.05), (x + 0.12, y - 0.55, z + 0.26), (x + 0.14, y - 0.96, z - 0.20), (x + 0.14, y - 1.0, z - 1.05)], 0.045, STEM, 3)
    for k in range(6):                                                            # หวีกล้วย
        a = math.radians(60 * k)
        cx, cy = x + 0.14, y - 0.99
        p.poly([(cx + 0.05 * math.cos(a - 0.5), cy + 0.05 * math.sin(a - 0.5), z - 0.52), (cx + 0.05 * math.cos(a + 0.5), cy + 0.05 * math.sin(a + 0.5), z - 0.52), (cx + 0.22 * math.cos(a + 0.16), cy + 0.22 * math.sin(a + 0.16), z - 0.36), (cx + 0.20 * math.cos(a - 0.14), cy + 0.20 * math.sin(a - 0.14), z - 0.32)], STEM, 1.0, two=True)
    blossom(p, x + 0.14, y - 1.0, z - 1.02, 0.17, 0.56, 6)
    return p


# ================================================================ ของวาง
PROP = dict(budget=350, amb=(0.58, 0.58, 0.60), aod=0.6, aok=0.9)


@piece
def prop_a():
    """โอ่งเคลือบลายคลื่น ใบใหญ่มีเงาจันทร์ในน้ำ ใบเอียงแตกน้ำไหล กระบวยกะลา (ทุบแตก)"""
    p = Piece("prop_a", box=[0.98, 0.58], breakable=True, light={"color": CM, "x": -0.35, "z": 1.0, "range": 3.5}, **PROP)
    jar(p, -0.36, 0.08, 0.0, 0.56, 1.02, 10, GLZ, BRS, (WTR, 0.9))
    with p.at(-0.36, 0.08, 0.965):
        p.poly([(0.08 + 0.21 * math.cos(2 * math.pi * i / 8), -0.05 + 0.21 * math.sin(2 * math.pi * i / 8), 0.0) for i in range(8)], MN, 0.7)
    for i in range(6):                                                            # ลายคลื่นคิดเอง
        with p.at(-0.36, 0.08, 0, rz=36 * i - 100):
            fill(p, [(-0.10, 0.44), (0.0, 0.36), (0.12, 0.45), (0.0, 0.52)], CLAY, 1.1, -0.545)
    with p.at(0.52, -0.06, 0.24, ry=64, rz=-24):                                   # ใบล้มปากแตก
        jar(p, 0, 0, -0.38, 0.42, 0.78, 8, CLAY, WHT, (GAP, 1.0))
        fill(p, [(-0.24, -0.02), (0.02, -0.12), (0.20, 0.04), (0.10, 0.24), (-0.14, 0.20)], GAP, 1.0, -0.424)
    p.poly([(0.78 + (0.36 + 0.06 * math.sin(3 * i)) * math.cos(2 * math.pi * i / 9), -0.36 + (0.22 + 0.05 * math.cos(2 * i)) * math.sin(2 * math.pi * i / 9), 0.006) for i in range(9)], WTR, 0.5)
    jar3(p, 0.02, -0.52, 0.0, 0.22, 0.34, 7, GLZ, BRS, (WTR, 0.3))
    for x, y, a in ((0.98, -0.42, 20), (0.66, -0.58, 80)):                          # เศษโอ่ง
        with p.at(x, y, 0, rz=a, rx=-16):
            p.poly([(-0.13, 0, 0), (0.12, 0, 0), (0.07, 0.01, 0.15), (-0.06, 0.02, 0.19)], CLAY, 0.9, two=True)
    with p.at(-0.12, -0.24, 1.0, rz=-30, ry=-24):                                  # กระบวย
        p.lathe([(0.03, -0.06), (0.09, 0.05)], BARK, 6, caps=(True, False), angle=60, c=[0.8, 1.2])
        p.tube([(0.08, 0, 0.03), (0.46, 0, 0.16)], 0.014, BAM, 3)
    pad(p, -0.62, 0.22, 0.14, 40, LEAF, 0.975, 1.0, 5)
    p.glow(-0.36, 0.0, 1.35, L_MOON, 0.9, 0.7)
    return p


@piece
def prop_b():
    """ครัวงานแต่งที่ไม่มีใครดับไฟ: เตาอั้งโล่ถ่านแดง หม้อทองเหลืองเดือดค้าง ครกสาก ฟืนกอง"""
    p = Piece("prop_b", box=[0.95, 0.55], light={"color": CR_, "x": -0.2, "y": -0.5, "z": 0.6, "range": 4.5}, **PROP)
    for x, y, s, a in ((-0.46, 0.06, 1.25, 0), (0.22, 0.14, 1.0, -16)):
        with p.at(x, y, 0, rz=a, s=s):
            p.lathe([(0.18, 0.0), (0.26, 0.36), (0.27, 0.40), (0.17, 0.33)], CLAY, 8, caps=(False, False), angle=40, ph=22.5, c=[0.7, 1.0, 1.15, 0.6], fslots=[CLAY, CLAY, GAP])
            p.poly([(0.19 * math.cos(math.pi / 4 * i), 0.19 * math.sin(math.pi / 4 * i), 0.34) for i in range(8)], RD, [1.0, 0.45] * 4)
            fill(p, [(-0.075, 0.09), (0.075, 0.09), (0.085, 0.20), (0.0, 0.245), (-0.085, 0.20)], RD, [1.0, 1.0, 0.7, 0.45, 0.7], -0.232)
            for i in range(3):
                with p.at(0.235 * math.cos(math.radians(120 * i + 30)), 0.235 * math.sin(math.radians(120 * i + 30)), 0.39, rz=120 * i - 60):
                    p.box(-0.03, 0.03, -0.035, 0.03, 0.0, 0.06, CLAY, skip="db", c=1.0)
    with p.at(-0.46, 0.06, 0.56):                                                  # หม้อทองเหลือง
        p.lathe([(0.20, 0.0), (0.33, 0.10), (0.34, 0.24), (0.25, 0.34), (0.32, 0.40)], BRS, 8, caps=(False, False), angle=45, c=[0.6, 0.85, 1.0, 0.95, 1.15])
        p.lathe([(0.30, 0.39), (0.08, 0.49), (0.05, 0.56)], BRS, 6, caps=(False, True), angle=40, c=[0.8, 1.0, 1.1])
    with p.at(0.22, 0.14, 0.44):                                                   # หวดนึ่ง
        p.lathe([(0.12, 0.0), (0.26, 0.24)], BAM, 7, caps=(False, True), angle=35, c=[0.8, 1.0], fslots=[BAM, WHT])
        for i in range(2):
            cone(p, 0.10 * math.cos(3.1 * i + 0.5), 0.10 * math.sin(3.1 * i + 0.5), 0.24, 0.10, 0.19, LEAFL, 4, 1.0)
    with p.at(0.74, -0.22, 0.0):                                                   # ครกกับสาก
        p.lathe([(0.17, 0.0), (0.12, 0.10), (0.20, 0.34), (0.07, 0.24)], WOODD, 5, caps=(False, False), angle=40, c=[0.8, 0.9, 1.3, 0.5])
        p.tube([(-0.02, 0.0, 0.18), (0.16, -0.06, 0.62)], 0.034, WOOD, 3, (False, True))
    for i, (x, y, z, a) in enumerate(((-0.92, -0.18, 0.07, 72), (-0.80, -0.26, 0.07, 64), (-0.86, -0.20, 0.19, 78))):          # ฟืน
        c_, s_ = 0.30 * math.cos(math.radians(a)), 0.30 * math.sin(math.radians(a))
        p.tube([(x - c_, y - s_, z), (x + c_, y + s_, z)], 0.072, BARK, 4, (True, False), c=1.2)
    p.glow(-0.46, -0.5, 0.3, L_RED, 1.1, 1.3)
    p.glow(0.22, -0.4, 0.25, L_RED, 0.9, 1.1)
    p.glow(-0.46, 0.06, 0.55, L_WARM, 0.5, 0.8)
    return p


@piece
def prop_c():
    """สุ่มกับไซดักปลา ไซใบหนึ่งดักเงาจันทร์ไว้ได้ เรืองฟ้าอยู่ข้างใน (ทุบแตก)"""
    p = Piece("prop_c", box=[1.0, 0.60], breakable=True, light={"color": CM, "x": 0.45, "y": -0.2, "z": 0.5, "range": 4}, **PROP)
    with p.at(-0.42, 0.10, 0.0, ry=-7, rx=4):                                      # สุ่มไผ่โปร่ง
        n = 9
        R = ((0.52, 0.0), (0.46, 0.50), (0.17, 0.92))
        for i in range(n):
            a = 2 * math.pi * i / n
            rib(p, [(q * math.cos(a), q * math.sin(a), z) for q, z in R], 0.045, BAM if i % 2 else BAMD, 1.0 if i % 2 else 1.3)
        hoop(p, 0, 0, 0.06, 0.53, 0.06, 9, BAMD, "z", 1.25)
        hoop(p, 0, 0, 0.50, 0.475, 0.045, 9, BAMD, "z", 1.25)
        hoop(p, 0, 0, 0.91, 0.19, 0.06, 6, THAT, "z", 1.25)
    with p.at(0.46, -0.12, 0.27, rz=16, ry=2):                                     # ไซนอน
        n = 7
        R = [(-0.62, 0.08), (-0.38, 0.22), (0.10, 0.27), (0.56, 0.30)]
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            rib(p, [(x, q * math.cos(a), q * math.sin(a)) for x, q in R], 0.036, BAM, 1.1 if i % 2 else 0.85, (0, 0, 0))
        for x, q, w in ((-0.38, 0.23, 0.045), (0.54, 0.305, 0.055)):
            hoop(p, x, 0, 0, q, w, n, RED if x > 0.5 else BAMD, "x", 1.2, math.pi / n)
        o = [(-0.24, 0.0), (-0.06, -0.10), (0.16, -0.07), (0.28, 0.0), (0.42, -0.10), (0.38, 0.0), (0.42, 0.10), (0.28, 0.0), (0.16, 0.07), (-0.06, 0.10)]          # ปลาเงาจันทร์
        p.poly([(x, 0.0, z) for x, z in ccw(o)], MN, [0.9, 0.9, 0.7, 0.6, 0.35, 0.5, 0.35, 0.6, 0.7, 0.9], two=True)
        p.glow(0.0, -0.05, 0.0, L_MOON, 0.8, 1.2)
    p.glow(0.40, -0.65, 0.15, L_MOON, 0.9, 0.5)
    p.tube([(-0.95, -0.46, 0.0), (-0.74, 0.02, 1.42)], 0.030, BAM, 3)               # ไม้พายพิง
    with p.at(-0.955, -0.47, 0.0, rx=-19, ry=8.5):
        p.poly([(-0.02, 0.0, 0.42), (-0.10, 0.0, 0.32), (-0.09, 0.0, 0.0), (0.09, 0.0, 0.0), (0.10, 0.0, 0.32), (0.02, 0.0, 0.42)], WOOD, 1.0, two=True)
    return p


def tray(p, x, y, z, R=0.26, h=0.20, seg=8, slot=BRS):
    """พานทองเหลืองมีเชิง (~5*seg tris)"""
    p.lathe([(0.54 * R, 0.0), (0.20 * R, 0.42 * h), (R, h)], slot, seg, (x, y, z), caps=(False, True), angle=35, c=[0.8, 0.7, 1.1], fslots=[slot, slot, slot])


@piece
def prop_d():
    """โต๊ะขันหมาก: พานทองเหลืองกับพุ่มกรวยใบตองซ้อนชั้น มาลัยพาดขอบ เทียนยังไม่ละลายหมด"""
    p = Piece("prop_d", box=[0.92, 0.50], light={"color": CR_, "y": -0.4, "z": 1.1, "range": 5}, **PROP)
    p.box(-0.82, 0.82, -0.38, 0.38, 0.40, 0.47, LAC, skip="d", c=1.1, cb=0.7)
    for x in (-0.72, 0.72):                                                       # ขาตั่งโค้ง
        for y in (-0.30, 0.30):
            s = 1 if x > 0 else -1
            p.loft([[(x - 0.05 + s * 0.05, y - 0.05, 0.0), (x + 0.05 + s * 0.05, y - 0.05, 0.0), (x + 0.05 + s * 0.05, y + 0.05, 0.0), (x - 0.05 + s * 0.05, y + 0.05, 0.0)],
                    [(x - 0.09, y - 0.07, 0.40), (x + 0.09, y - 0.07, 0.40), (x + 0.09, y + 0.07, 0.40), (x - 0.09, y + 0.07, 0.40)]], LAC, angle=20, c=[0.7, 1.0])
    p.flat(-0.34, 0.34, -0.40, 0.40, 0.478, RED, 1.0)                               # ผ้าปู
    p.poly([(-0.34, -0.40, 0.478), (-0.36, -0.42, 0.12), (-0.18, -0.42, 0.18), (0.0, -0.42, 0.08), (0.18, -0.42, 0.18), (0.36, -0.42, 0.12), (0.34, -0.40, 0.478)], RED, [1.0, 0.7, 0.8, 0.7, 0.8, 0.7, 1.0])
    tray(p, 0.0, 0.02, 0.48, 0.33, 0.24, 9)
    for k, (q, n, z, h) in enumerate(((0.235, 7, 0.72, 0.26), (0.135, 5, 0.90, 0.26))):          # พุ่มกรวยใบตองซ้อนชั้น
        for i in range(n):
            a = 2 * math.pi * i / n + 0.5 * k - 1.57
            cone(p, q * math.cos(a), 0.02 + q * math.sin(a), z, 0.085, h, LEAFL if i % 2 else LEAF, 4, 1.1, lean=(0.05 * math.cos(a), 0.05 * math.sin(a)))
    cone(p, 0.0, 0.02, 1.02, 0.12, 0.44, LEAFL, 6, 1.1, WHT, 1.1, 0.16)
    p.lathe([(0.24, 0.0), (0.10, 0.34)], STEM, 6, (0, 0.02, 0.72), caps=(False, False), angle=60, c=0.7)
    for x in (-0.56, 0.56):
        tray(p, x, 0.0, 0.47, 0.21, 0.16, 7)
        if x < 0:
            for i in range(4):                                                    # หมากพลู
                a = 1.57 * i + 0.4
                p.lathe([(0.075, 0.0), (0.0, 0.13)], CLAY if i % 2 else LEAFL, 5, (x + 0.09 * math.cos(a), 0.09 * math.sin(a), 0.63), caps=(False, False), angle=60, c=[0.8, 1.1])
        else:
            fill(p, [(x - 0.13, 0.62), (x + 0.12, 0.62), (x + 0.15, 0.80), (x, 0.88), (x - 0.14, 0.80)], RED, 1.1, -0.02, two=True)          # ผ้าห่อสินสอด
            p.poly([(x - 0.13, -0.14, 0.63), (x + 0.13, -0.14, 0.63), (x + 0.02, -0.02, 0.86)], RED, [0.7, 0.7, 1.2], two=True)
    for x, h in ((-0.27, 0.30), (0.27, 0.36)):                                      # เทียน
        p.lathe([(0.030, 0.0), (0.026, h)], RED, 4, (x, -0.30, 0.478), caps=(False, True), angle=60)
        p.lathe([(0.0, 0.0), (0.030, 0.045), (0.0, 0.14)], HOT, 4, (x, -0.30, 0.478 + h), caps=(False, False), angle=30, c=[0.8, 1.0, 1.0])
        p.glow(x, -0.36, 0.95, L_WARM, 0.8, 0.9)
    p.tube([(-0.62, -0.20, 0.50), (-0.56, -0.40, 0.44), (-0.46, -0.42, 0.24), (-0.38, -0.41, 0.44)], 0.026, WHT, 3, (True, True), c=1.0)          # มาลัย
    p.poly([(-0.52, -0.445, 0.24), (-0.46, -0.445, 0.14), (-0.40, -0.445, 0.24), (-0.46, -0.445, 0.30)], RED, 1.3, two=True)
    p.glow(0, -0.9, 0.8, L_RED, 1.2, 0.6)
    return p


def drum(p, L=1.25, R=0.27, seg=9, body=LAC, c=1.0, skirt=True):
    """กลองยาว ตั้งตามแกน z ฐานที่ 0 หน้ากลองอยู่บน (8*seg + หน้ากลอง + กระโปรง)"""
    p.lathe([(0.70 * R, 0.0), (0.30 * R, 0.40 * L), (0.40 * R, 0.55 * L), (0.98 * R, 0.80 * L), (0.98 * R, L)], body, seg, caps=(False, False), angle=40,
            c=[0.8 * c, 0.8 * c, 0.9 * c, 1.0 * c, 1.1 * c], fslots=[body, BRS, body, body])
    p.poly([(0.98 * R * math.cos(2 * math.pi * i / seg), 0.98 * R * math.sin(2 * math.pi * i / seg), L) for i in range(seg)], WHT, 1.0)
    p.poly([(0.36 * R * math.cos(2 * math.pi * i / 6), 0.36 * R * math.sin(2 * math.pi * i / 6), L + 0.004) for i in range(6)], GAP, 1.6)
    if skirt:
        for i in range(seg):                                                      # กระโปรงผ้ารอบหน้ากลอง
            a, b = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            q0, q1 = 1.05 * R, 1.22 * R
            m = (a + b) / 2
            p.poly([(q1 * math.cos(a), q1 * math.sin(a), 0.72 * L), (q1 * 1.05 * math.cos(m), q1 * 1.05 * math.sin(m), 0.66 * L), (q1 * math.cos(b), q1 * math.sin(b), 0.72 * L), (q0 * math.cos(b), q0 * math.sin(b), 0.93 * L), (q0 * math.cos(a), q0 * math.sin(a), 0.93 * L)], RED if i % 2 else WHT, [0.75, 0.75, 0.75, 1.0, 1.0])


@piece
def prop_e():
    """กลองยาวขบวนขันหมาก ใบหนึ่งพิงขาตั้ง ใบหนึ่งล้มหน้าทะลุ หน่อกล้วยงอกแทนเสียง (ทุบแตก)"""
    p = Piece("prop_e", box=[0.95, 0.60], breakable=True, **PROP)
    with p.at(-0.44, 0.02, 0.02, ry=9, rx=-8, rz=20):
        drum(p, 1.42, 0.31, 9)
    for x, y, u, v in ((-0.80, 0.42, -0.10, 0.06), (-0.02, 0.46, -0.36, 0.10)):      # ขาตั้งไผ่
        p.tube([(x, y, 0.0), (u - 0.18, v + 0.08, 1.30)], 0.030, BAM, 3)
    p.tube([(-0.72, 0.32, 0.70), (-0.02, 0.34, 0.74)], 0.026, BAMD, 3, c=1.3)
    with p.at(0.02, -0.20, 0.25, ry=84, rz=-18):
        drum(p, 1.12, 0.25, 8, WOODD, 1.3, False)
    m = np.array(p.w([(1.08, -0.545, 0.36)])[0])
    for az, L, el in ((-30, 0.66, 70), (60, 0.56, 62), (-110, 0.60, 66)):              # หน่อกล้วย
        bleaf(p, tuple(m), az, L, 0.15, LF, el, 85, 2, two=True, under=LEAF, tear=0.3, v=-0.4)
    p.tube([(1.02, -0.52, 0.24), tuple(m + np.array([0, 0, 0.06]))], 0.038, STEM, 3)
    for x, y, z, a, b in ((0.10, -0.62, 0.02, 30, 0), (0.38, -0.66, 0.09, -20, 62)):    # ฉาบคู่
        with p.at(x, y, z, rz=a, rx=b):
            p.lathe([(0.20, 0.0), (0.08, 0.03), (0.03, 0.08)], BRS, 9, caps=(b > 0, True), angle=30, c=[1.0, 0.8, 1.2])
    return p


@piece
def prop_f():
    """เรือแจวส่งตัวเจ้าสาวจมครึ่งลำ ประทุนสานลายสลับยังแขวนโคม ดอกบัวแดงขาวเต็มหัวเรือท้ายเรือ"""
    p = Piece("prop_f", box=[1.25, 0.46], light={"color": CR_, "x": 0.95, "y": -0.1, "z": 1.0, "range": 5}, **PROP)
    X = (-1.36, -0.95, -0.35, 0.35, 0.95, 1.40)
    W = (0.05, 0.28, 0.44, 0.44, 0.27, 0.04)
    Z = (0.70, 0.42, 0.32, 0.33, 0.46, 0.84)
    with p.at(0, 0, -0.02, rx=-7, ry=-3, rz=4):
        O = [[(x, -w, z), (x, -w * 0.62, max(0.0, z - 0.34)), (x, w * 0.62, max(0.0, z - 0.34)), (x, w, z)] for x, w, z in zip(X, W, Z)]
        for a, b in zip(O, O[1:]):
            p.poly([a[1], b[1], b[0], a[0]], WOODD, [0.9, 0.9, 1.4, 1.4])
            p.poly([b[2], a[2], a[3], b[3]], WOODD, [0.9, 0.9, 1.4, 1.4])
            ia, ib = [(q[0], q[1] * 0.84, q[2] - (0.02 if k in (0, 3) else -0.05)) for k, q in enumerate(a)], [(q[0], q[1] * 0.84, q[2] - (0.02 if k in (0, 3) else -0.05)) for k, q in enumerate(b)]
            p.poly([ia[0], ib[0], ib[1], ia[1]], WOOD, [0.8, 0.8, 0.5, 0.5])
            p.poly([ia[2], ib[2], ib[3], ia[3]], WOOD, [0.5, 0.5, 0.8, 0.8])
            p.poly([a[0], b[0], ib[0], ia[0]], WOOD, 1.25)
            p.poly([ia[3], ib[3], b[3], a[3]], WOOD, 1.25)
        p.poly([(-0.88, -0.20, 0.16), (0.88, -0.20, 0.17), (0.88, 0.20, 0.17), (-0.88, 0.20, 0.16)], WTR, 0.45)          # น้ำในเรือ
        n = 6                                                                     # ประทุนสาน
        A = [math.pi * i / n for i in range(n + 1)]
        f = lambda a, q: (0.42 * q * math.cos(a), 0.34 + 0.60 * q * math.sin(a))          # noqa: E731
        for j, (x0, x1) in enumerate(((-0.64, -0.21), (-0.21, 0.21), (0.21, 0.64))):
            for i in range(n):
                (y0, z0), (y1, z1) = f(A[i], 1), f(A[i + 1], 1)
                hi = (i + j) % 2
                p.poly([(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)][::-1], BAM if hi else BAMD, 1.12 if hi else 0.95)
                if j != 1:
                    xa, xb = (-0.64, 0.0) if j == 0 else (0.0, 0.64)
                    p.poly([(xa, y0 * 0.97, z0), (xb, y0 * 0.97, z0), (xb, y1 * 0.97, z1 - 0.01), (xa, y1 * 0.97, z1 - 0.01)], BAMD, 0.6)
        for x in (-0.65, 0.65):
            for i in range(n):
                (y0, z0), (y1, z1) = f(A[i], 1.03), f(A[i + 1], 1.03)
                p.poly([(x - 0.035, y0, z0), (x + 0.035, y0, z0), (x + 0.035, y1, z1), (x - 0.035, y1, z1)][::-1], RED, 1.15)
        for x, y, s, sl in ((-0.90, -0.10, 0.22, (WHT, RED)), (-1.08, 0.08, 0.16, (RED, WHT)), (0.84, -0.12, 0.19, (WHT, RED)), (-0.74, 0.12, 0.17, (RED, WHT))):
            lotus(p, x, y, 0.26 + 0.10 * (abs(x) > 0.85), s, sl, 5, 1.1, 1.15, 0.9, inner=3)
        p.tube([(1.28, 0.0, 0.68), (1.34, 0.0, 1.32), (1.04, 0.0, 1.48)], 0.022, BAM, 3)
        p.poly([(0.70, -0.44, 0.36), (0.94, -0.33, 0.44), (1.02, -0.46, 0.06), (0.88, -0.50, 0.14), (0.76, -0.54, 0.02)], RED, [1.1, 1.1, 0.7, 0.8, 0.7], two=True)          # ผ้าแดงพาดกราบ
    lantern(p, 1.00, -0.06, 1.13, 0.155, 0.30, RD, WOODD, 6, 1.0, RED, 2, (1.01, -0.02, 1.45))
    p.glow(0.98, -0.25, 0.95, L_RED, 1.5, 1.4)
    p.glow(-0.9, -0.3, 0.7, L_MOON, 0.8, 0.5)
    return p


@piece
def prop_g():
    """ตอกล้วยที่ถูกฟัน แต่งด้วยผ้าแดงกับเครื่องเซ่น ตะเกียงกะลา ยอดใหม่แดงเรืองงอกจากกลางตอ"""
    p = Piece("prop_g", r=0.78, light={"color": CR_, "z": 0.9, "range": 5}, **PROP)
    n = 9
    p.lathe([(0.82, 0.0), (0.74, 0.12), (0.46, 0.20)], SOIL, n, caps=(False, True), angle=35, fslots=[MUD, GRS], c=[0.8, 1.0, 1.0])
    p.lathe([(0.34, 0.15), (0.30, 0.42), (0.28, 0.72)], SHEA, 8, caps=(False, False), angle=60, c=[0.8, 1.0, 1.0], fslots=[SHEA, STEM])
    for k, (q, sl, c) in enumerate(((0.28, STEM, 1.0), (0.225, SHEA, 1.1), (0.175, WHT, 0.9), (0.12, STEM, 0.9))):          # หน้าตัดเป็นวง
        p.poly([(q * math.cos(2 * math.pi * i / 8), q * math.sin(2 * math.pi * i / 8), 0.72 + 0.006 * k + 0.05 * math.cos(2 * math.pi * i / 8) * q / 0.28) for i in range(8)], sl, c)
    p.lathe([(0.0, 0.0), (0.075, 0.14), (0.085, 0.30), (0.0, 0.66)], RD, 5, (0.0, 0.0, 0.72), caps=(False, False), angle=60, c=[0.5, 0.9, 1.0, 0.8])          # ยอดแดงเรือง
    for az, el in ((-70, 74), (40, 70), (165, 66)):
        bleaf(p, (0, 0, 0.72), az, 0.78, 0.13, (BLOS, RED), el, 70, 2, two=True, tear=0.2, c=1.1)
    p.lathe([(0.325, 0.36), (0.340, 0.47), (0.315, 0.58)], RED, 8, caps=(False, False), angle=40, c=[0.8, 1.0, 1.0])
    with p.at(rz=14):
        p.poly([(-0.07, -0.33, 0.48), (0.07, -0.33, 0.48), (0.13, -0.42, 0.20), (0.03, -0.42, 0.26), (-0.06, -0.42, 0.16)], RED, [1.1, 1.1, 0.8, 0.8, 0.8], two=True)
    for a, q, h in ((-130, 0.60, 0.32), (-100, 0.66, 0.40), (-28, 0.62, 0.34), (70, 0.60, 0.32)):
        cone(p, q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), 0.13, 0.10, h, LEAFL, 5, 1.0, WHT if h > 0.38 else None, 1.0, 0.14)
    for a, q in ((-72, 0.60), (-52, 0.64), (110, 0.60), (-160, 0.62)):
        x, y = q * math.cos(math.radians(a)), q * math.sin(math.radians(a))
        joss(p, x, y, 0.13, 0.36, 0.02, 0.0)
    coco(p, 0.10, -0.76, 0.05, 0.10)
    coco(p, 0.74, 0.12, 0.05, 0.09)
    p.glow(0, 0, 1.1, L_RED, 1.1, 1.3)
    p.glow(0.10, -0.85, 0.3, L_WARM, 0.8, 0.8)
    return p


@piece
def prop_h():
    """ที่นั่งคู่บ่าวสาวว่างเปล่าหน้าซุ้มจันทร์ดอกไม้กระดาษ ด้ายมงคลยังโยงถึงกัน"""
    p = Piece("prop_h", box=[1.05, 0.48], light={"color": CM, "y": -0.3, "z": 1.3, "range": 5}, **PROP)
    r = p.rng
    n, R, zc = 13, 0.96, 1.14
    with p.at(0, 0.30, 0):
        A = [2 * math.pi * i / n + 0.22 for i in range(n)]
        o = [(R * math.cos(a), zc + R * math.sin(a)) for a in A]
        fill(p, o, BAM, 1.0, 0.0, two=True)                                        # วงไผ่
        fill(p, [((R - 0.09) * math.cos(a), zc + (R - 0.09) * math.sin(a)) for a in A], MND, [0.16 + 0.22 * max(0, math.sin(a)) for a in A], -0.010)          # กระดาษจันทร์
        fill(p, circle(0.14, zc + 0.12, 0.56, 10), MND, 0.50, -0.018)
        fill(p, circle(0.20, zc + 0.18, 0.33, 8), MN, 0.40, -0.026)
        for i in range(8):                                                        # ดอกไม้กระดาษห้ากลีบ
            a = math.radians(212 - i * 19 + r.uniform(-4, 4))
            q = r.uniform(0.11, 0.19)
            x, z = (R - 0.03) * math.cos(a), zc + (R - 0.03) * math.sin(a)
            fill(p, [(x + q * (1.0 if k % 2 else 0.64) * math.cos(0.628 * k + i), z + q * (1.0 if k % 2 else 0.64) * math.sin(0.628 * k + i)) for k in range(10)], RED if i % 3 else WHT, [0.75, 1.15] * 5, -0.05 - 0.02 * (i % 2))
        for x in (-0.62, 0.62):
            p.box(x - 0.05, x + 0.05, -0.05, 0.05, 0.0, 0.46, WOODD, skip="dt", c=1.1)
    for x, a in ((-0.42, 6), (0.42, -5)):                                          # ตั่งคู่ + เบาะ
        with p.at(x, -0.22, 0, rz=a):
            p.box(-0.29, 0.29, -0.22, 0.22, 0.24, 0.31, LAC, skip="d", c=1.1, cb=0.7)
            for u in (-0.22, 0.22):
                p.poly([(u - 0.05, -0.19, 0.0), (u + 0.05, -0.19, 0.0), (u + 0.08, -0.20, 0.24), (u - 0.08, -0.20, 0.24)], LAC, [0.6, 0.6, 1, 1], two=True)
                p.poly([(u - 0.05, 0.19, 0.0), (u + 0.05, 0.19, 0.0), (u + 0.08, 0.20, 0.24), (u - 0.08, 0.20, 0.24)], LAC, 0.7, two=True)
            q = lambda k, z: [(-0.25 * k, -0.18 * k, z), (0.25 * k, -0.18 * k, z), (0.25 * k, 0.18 * k, z), (-0.25 * k, 0.18 * k, z)]          # noqa: E731
            p.loft([q(0.92, 0.31), q(1.02, 0.36), q(0.80, 0.42)], RED if x < 0 else WHT, caps=(None, RED if x < 0 else WHT), angle=20, c=[0.7, 1.0, 1.05])
    p.tube([(-0.36, -0.22, 0.98), (-0.12, -0.34, 1.12), (0.10, -0.40, 0.80), (0.22, -0.36, 0.52), (0.36, -0.28, 0.45)], 0.009, MN, 3, (False, False), c=0.6)          # มงคลแฝด: ข้างหนึ่งยังลอยรอ ข้างหนึ่งหล่นบนเบาะ
    with p.at(-0.44, -0.20, 1.02, ry=24, rx=-14):
        hoop(p, 0, 0, 0, 0.125, 0.026, 7, MN, "z", 0.75)
    with p.at(0.43, -0.23, 0.445, rx=6):
        hoop(p, 0, 0, 0, 0.125, 0.026, 7, MN, "z", 0.55)
    tray(p, 0.0, -0.44, 0.0, 0.17, 0.20, 7)
    p.glow(0.1, -0.2, 1.2, L_MOON, 1.2, 0.8)
    return p


# ================================================================ โคมริมผนัง
LIGHT = dict(budget=250, amb=(0.58, 0.58, 0.60), aod=0.6, aok=0.85)


@piece
def light_a():
    """คันไผ่โน้มแขวนโคมกระดาษแดงสามดวง ปักในไหเก่า"""
    p = Piece("light_a", r=0.42, light={"color": CR_, "y": -0.3, "z": 2.0, "range": 8}, **LIGHT)
    jar3(p, 0.10, 0.06, 0.0, 0.29, 0.50, 7, CLAY, WHT, (SOIL, 0.9))
    P = [(0.10, 0.06, 0.30), (0.16, 0.10, 1.40), (0.10, 0.06, 2.30), (-0.16, -0.10, 2.78), (-0.50, -0.22, 2.86)]
    p.tube(P, 0.040, BAM, 3, (False, True))
    lantern(p, -0.44, -0.22, 2.10, 0.26, 0.50, RD, WOODD, 6, 1.0, RED, 3, (-0.44, -0.20, 2.84), 0.34)
    lantern(p, -0.06, -0.10, 1.72, 0.18, 0.34, RD, WOODD, 5, 0.95, RED, 2, (-0.08, -0.07, 2.62), 0.26)
    lantern(p, 0.34, -0.06, 2.02, 0.15, 0.29, RD, WOODD, 5, 0.85, RED, 2, (0.14, 0.05, 2.28), 0.22)
    p.poly([(0.06, 0.02, 1.30), (0.24, 0.02, 1.30), (0.30, -0.05, 0.78), (0.18, -0.06, 0.86), (0.08, -0.05, 0.70)], RED, [1.1, 1.1, 0.8, 0.8, 0.8], two=True)          # ผ้าผูก
    p.glow(-0.30, -0.35, 1.9, L_RED, 2.2, 1.3)
    for a in (-120, -40):
        x, y = 0.10 + 0.40 * math.cos(math.radians(a)), 0.06 + 0.40 * math.sin(math.radians(a))
        cone(p, x, y, 0.0, 0.09, 0.26, LEAFL, 5, 1.0)
    return p


@piece
def light_b():
    """โอ่งที่ดักจันทร์ไว้: น้ำในโอ่งส่องแสงฟ้า บัวบานเหนือปากโอ่ง ใบบัวล้น"""
    p = Piece("light_b", r=0.50, light={"color": CM, "y": -0.1, "z": 1.1, "range": 7.5}, **LIGHT)
    jar(p, 0, 0, 0.0, 0.46, 0.80, 9, GLZ, CLAY, (MN, [1.0, 0.7, 0.9] * 3))
    for i in range(4):
        with p.at(rz=60 * i - 90):
            fill(p, [(-0.09, 0.34), (0.0, 0.27), (0.10, 0.35), (0.0, 0.42)], BRS, 1.0, -0.448)
    lotus(p, 0.0, -0.02, 0.80, 0.36, (MN, HOT), 6, 0.95, 1.0, 1.0, two=True, inner=4)
    for a, q, z, h, u, v in ((-156, 0.30, 0.78, 0.50, 34, -20), (-22, 0.32, 0.78, 0.38, 34, 22), (80, 0.26, 0.78, 0.66, -30, 8)):          # ใบบัวชูก้าน หงายหน้าเข้าหาคนดู
        x, y = q * math.cos(math.radians(a)), q * math.sin(math.radians(a))
        p.tube([(x * 0.6, y * 0.6, z - 0.05), (x * 1.2, y * 1.2, z + h)], 0.014, STEM, 3)
        with p.at(x * 1.25, y * 1.25, z + h, rx=u, ry=v):
            pad(p, 0, 0, 0.21, a, LEAFL, 0.0, 1.0, 5)
            p.poly([(0.21 * math.cos(-t), 0.21 * math.sin(-t), -0.006) for t in np.linspace(0, 2 * math.pi, 6)[:-1]], LEAF, 0.8)
    p.lathe([(0.0, -0.10), (0.05, 0.0), (0.0, 0.14)], MN, 4, (0.20, -0.26, 1.30), caps=(False, False), angle=60, c=[0.6, 0.9, 1.0])          # บัวตูม
    p.tube([(0.10, -0.12, 0.78), (0.20, -0.26, 1.22)], 0.012, STEM, 3)
    p.glow(0, 0, 1.2, L_MOON, 1.3, 1.1)
    p.glow(0, -0.8, 0.5, L_MOON, 1.0, 0.5)
    return p


# ================================================================ ของห้อย
HANG = dict(budget=250, amb=(0.54, 0.54, 0.56), aod=0.6, aok=0.8, ground=None, fade=[(-6, 1.0), (-2.4, 1.0), (-1.4, 0.34), (0, 0.03)])


@piece
def hang_a():
    """พวงโคมแดงงานแต่ง ห้อยจากคานไผ่ ผ้าแดงพาด"""
    p = Piece("hang_a", h=4.6, light={"color": CR_, "z": -3.4, "range": 7.5}, **HANG)
    for x in (-0.62, 0.62):
        p.tube([(x * 0.5, 0, 0.0), (x, 0, -2.30)], 0.016, WOODD, 3, (False, False), c=1.4)
    p.tube([(-0.92, 0.0, -2.34), (0.92, 0.0, -2.28)], 0.045, BAM, 5, (True, True))
    swag(p, (-0.80, -0.03, -2.30), (0.80, -0.03, -2.26), 0.34, 0.30, RED, 6)
    lantern(p, 0.0, 0.02, -3.45, 0.34, 0.66, RD, WOODD, 7, 1.0, RED, 3, (0, 0, -2.32), 0.55)
    lantern(p, -0.66, 0.0, -3.02, 0.20, 0.38, RD, WOODD, 6, 0.95, RED, 2, (-0.66, 0, -2.36), 0.32)
    lantern(p, 0.66, 0.0, -3.18, 0.20, 0.38, RD, WOODD, 6, 0.95, RED, 2, (0.66, 0, -2.32), 0.32)
    p.glow(0, -0.4, -2.9, L_RED, 1.8, 1.2)
    p.glow(0, 0.4, -2.9, L_RED, 1.8, 1.2)
    return p


@piece
def hang_b():
    """พวงมโหตรกระดาษซ้อนชั้น มุมชั้นบนห้อยตะเกียงกะลา"""
    p = Piece("hang_b", h=4.5, light={"color": CW, "z": -3.3, "range": 6.0}, **HANG)
    p.tube([(0, 0, 0.0), (0, 0, -4.05)], 0.014, WOODD, 3, (False, False), c=1.4)
    for k, (z, q, L) in enumerate(((-2.20, 0.70, 0.46), (-2.92, 0.50, 0.40), (-3.50, 0.32, 0.36))):
        n = 5
        P = [(q * math.cos(2 * math.pi * i / n + 0.4 * k), q * math.sin(2 * math.pi * i / n + 0.4 * k)) for i in range(n)]
        for i in range(n):
            (xa, ya), (xb, yb) = P[i], P[(i + 1) % n]
            p.poly([(xa, ya, z), (xb, yb, z), (0, 0, z + 0.18)], WHT if (i + k) % 2 else RED, [1.0, 1.0, 0.7], two=True)          # ร่มกระดาษ
            u = [(xa + (xb - xa) * t, ya + (yb - ya) * t) for t in (0.0, 0.34, 0.67, 1.0)]
            d = [L * v for v in (1.0, 0.55, 1.0, 0.55)]
            p.poly([(*u[0], z), (*u[0], z - d[0]), (*u[1], z - d[1]), (*u[2], z - d[2]), (*u[3], z - d[3]), (*u[3], z)], RED if (i + k) % 2 else WHT, [1.0, 0.8, 0.9, 0.8, 0.9, 1.0], two=True)
        if k == 0:
            for i in range(0, n, 2):
                coco(p, P[i][0] * 1.02, P[i][1] * 1.02, z - L - 0.20, 0.10, 1.0, 5)
        p.glow(0, 0, z - 0.45, L_WARM, 1.0, 1.0)
    p.poly([(-0.05, 0, -3.95), (-0.11, 0, -4.50), (0.0, 0, -4.40), (0.11, 0, -4.50), (0.05, 0, -3.95)], RED, 1.0, two=True)
    p.lathe([(0.0, -0.12), (0.09, 0.0), (0.0, 0.10)], RD, 3, (0, 0, -3.92), caps=(False, False), angle=30, c=[0.8, 1.0, 0.6])
    return p


# ================================================================ กำแพงรอบลานบอส 5.5 ม.
AX, AH = 2.75, 11.8
AFADE = [(0, 1.0), (4.6, 1.0), (6.0, 0.66), (7.8, 0.30), (9.6, 0.11), (12.0, 0.03)]
AFOOT = [(-0.42, 0.0), (-0.38, 0.22), (-0.16, 0.46), (0.0, 0.52)]
AR, AY = 0.25, -0.17                                    # ลำไผ่ยักษ์ที่รอยต่อ
ACZ = (0.10, 2.50, 3.10, 5.6, 8.0, 10.4)                 # ช่วงของลำ (ช่วงที่สอง = ผ้าแดง)
ARZ, ARY, ARR = 4.30, -0.385, 0.085                      # ราวไผ่
AS = 0.12                                                # ถอยทั้งแผงเข้าหลังผิวผนัง กล้องกับตัวละครจึงไม่ชนของที่ยื่น
ASZ = 4.02                                              # ปลายผ้าระย้าที่รอยต่อ


def aculm(p, sides=(-1, 1)):
    """ลำไผ่ยักษ์ครึ่งซีกที่ขอบ ผ้าแดงผูกสูงเท่ากันทุกแผ่น"""
    for sg in sides:
        with p.at(mx=sg < 0):
            q = [(AX - AR, AY), (AX - AR * 0.52, AY - AR * 0.86), (AX, AY - AR * 0.86)]
            f = lambda k, z, e: (q[k][0] - e * (1, 0.5, 0)[k], q[k][1] - e * (0, 1, 1)[k], z)          # noqa: E731,B023
            for k, (z0, z1) in enumerate(zip(ACZ, ACZ[1:])):
                sl, e = (RED, 0.022) if k == 1 else (BAM, 0.0)
                p.poly([f(0, z0, e), f(1, z0, e), f(1, z1, e), f(0, z1, e)], sl, 0.80)
                p.poly([f(1, z0, e), f(2, z0, e), f(2, z1, e), f(1, z1, e)], sl, 1.0)
            for z in (1.45, 4.85, 6.8):
                p.poly([f(0, z, 0.02), f(1, z, 0.02), f(1, z + 0.08, 0.02), f(0, z + 0.08, 0.02)], BAMD, 0.8)
                p.poly([f(1, z, 0.02), f(2, z, 0.02), f(2, z + 0.08, 0.02), f(1, z + 0.08, 0.02)], BAMD, 1.0)


ATOP = ((-1.7, 8.2, 118, 4.0, 0.62, 118), (-0.9, 8.4, 66, 4.4, 0.66, 112), (0.9, 8.2, 112, 4.2, 0.64, 116), (1.5, 8.4, 72, 3.9, 0.60, 120))          # ใบยอดดง (x, z, มุม, ยาว, กว้าง, ค้อม)


def aback(p, x0=-AX, x1=AX, m=2, top=ATOP):
    """ดงมืดหลังรั้วยักษ์ ยอดเป็นใบกล้วยค้อมปลาย (เงาทึบตัดกับจันทร์) ขอบซ้ายขวาสูงเท่ากัน"""
    dark(p, x0, x1, (0.48, 3.6, 7.6), None, 1, AGROVE)
    V = (8.5, 9.3, 8.7, 9.5, 8.6, 9.2, 8.5)
    k = len(V) - 1
    for i in range(k):
        a, b = x0 + (x1 - x0) * i / k, x0 + (x1 - x0) * (i + 1) / k
        grove(p, [(a, 7.6), (b, 7.6), (b, V[i + 1]), (a, V[i])], 0.0, AGROVE)
    for x, z, a, L, W, b in top:
        wleaf(p, x, z, a, L, W, (LEAFD, LEAFD), (0.02, 0.02), b, 4, c=0.8, v=0.0, flap=0.35, tear=0.5)


def arail(p, x0=-AX, x1=AX, n=1, z=ARZ):
    p.hpipe([x0 + (x1 - x0) * i / n for i in range(n + 1)], ARY, z, ARR, BAM, 3, 100, 290, 1.0)


def plain_abay(p, cx):
    with p.at(cx, AS):
        p.profile(AFOOT, [-AX, AX], SOIL)
        p.rect(-AX, AX, 0.48, 9.0, LEAFD, 0.0)
        p.rect(-2.4, 2.4, 0.3, 5.2, BAMD, -0.16)
        aculm(p)
        arail(p)


AWALL = dict(budget=700, amb=(0.54, 0.54, 0.56), aod=1.0, aok=0.9, fade=AFADE, lock=(AX, plain_abay))


def apoles(p, X, h=(4.95, 6.5), brk=(3.3,), r=(0.17, 0.205)):
    """แถวเสาไผ่ยักษ์ปลายตัดเฉียง"""
    q = p.rng
    for i, x in enumerate(X):
        k = i % 3
        pole(p, x, 0.30, q.uniform(*h), q.uniform(*r), -0.12, BAM if k else BAMD, q.uniform(0.80, 1.02) if k else 1.12, q.uniform(-0.10, 0.10), WHT, (q.uniform(1.4, 2.4), q.uniform(3.7, 4.0)), BAMD if k else BAM, 0.34, brk)


def acloth(p, x0, x1, sag=0.75, w=0.62, n=8, end=None):
    """ผ้าแดงระย้ารอบลาน ปลายที่รอยต่อสูงเท่ากันเสมอ"""
    P = lambda t: np.array([x0 + (x1 - x0) * t, -0.44 - 0.09 * math.sin(math.pi * t), ASZ - sag * 4 * t * (1 - t)])          # noqa: E731
    for i in range(n):
        a, b = i / n, (i + 1) / n
        w0, w1 = (0.20 + (w - 0.20) * 4 * t * (1 - t) for t in (a, b))
        p.poly([tuple(P(a) - (0, 0, w0)), tuple(P(b) - (0, 0, w1)), tuple(P(b)), tuple(P(a))], RED, [0.62, 0.62, 0.95 if i % 2 else 0.72, 0.95 if i % 2 else 0.72])


@piece
def awall_a():
    """รั้วไผ่ยักษ์รอบลานวิวาห์ ผ้าแดงระย้าต่อกันทั้งวง โคมแดงเรียงราว ใบกล้วยมืดค้ำอยู่เหนือหัว"""
    p = Piece("awall_a", light={"color": CR_, "x": 0.0, "y": -0.7, "z": 3.4, "range": 5.0}, **AWALL)
    with p.at(0, AS):
        p.profile(AFOOT, [-AX, -0.9, 1.1, AX], [MUD, SOIL, GRS], 0.95)
        for x, h, n in ((-1.9, 0.62, 4), (0.45, 0.50, 4), (2.0, 0.56, 4)):
            tuft(p, x, -0.33, 0.22, h, n, GRS, 0.085, 0.6)
        aback(p)
        apoles(p, [-2.18, -1.62, -1.08, -0.54, 0.02, 0.56, 1.12, 1.66, 2.2])
        for x, z, a, L, W, b, sl in ((-0.55, 5.0, 112, 4.7, 0.78, 78, LD), (-1.1, 5.2, 64, 4.7, 0.80, 70, LF), (0.75, 5.0, 116, 4.6, 0.78, 78, LF), (0.95, 5.2, 78, 4.6, 0.76, 62, LD), (0.0, 5.6, 92, 4.4, 0.66, 40, LD)):
            wleaf(p, x, z, a, L, W, sl, (-0.05, -0.34), b, 6 if sl is LF else 5, c=0.95, rib=STEM if sl is LF else None)
        p.hpipe([-2.55, 2.55], -0.33, 1.62, 0.07, BAMD, 3, 100, 290, 1.1)
        for x in (-1.62, -0.54, 0.56, 1.66):                                          # เชือกรัด
            stroke(p, [(x - 0.14, ARZ - 0.13), (x + 0.14, ARZ + 0.13)], 0.065, THAT, ARY - 0.092, c=0.9)
            stroke(p, [(x + 0.14, ARZ - 0.13), (x - 0.14, ARZ + 0.13)], 0.065, THAT, ARY - 0.096, c=0.8)
        arail(p)
        acloth(p, -AX, AX)
        for x, z, q in ((-1.42, 3.36, 0.25), (0.0, 2.62, 0.30), (1.42, 3.36, 0.25)):
            lantern(p, x, -0.45, z, q, q * 2.0, RD, WOODD, 6, 1.0, RED, 2, (x, -0.42, ARZ - 0.05), 0.34)
            p.glow(x, -0.75, z - 0.1, L_RED, 1.9, 1.2)
        for x, z in ((-2.05, 0.92), (-1.96, 1.02), (1.88, 0.95), (1.98, 0.86)):           # จุดธูปหน้ารั้ว
            fill(p, circle(x, z, 0.030, 4), RD, 1.0, -0.36)
        aculm(p)
    return p


@piece
def awall_b():
    """แม่กล้วยยักษ์: ลำต้นกว้างสองเมตรทะลุรั้ว ปลียาวเท่าคนแง้มกลีบ ข้างในแดงเรืองเหมือนหัวใจ"""
    p = Piece("awall_b", light={"color": CR_, "x": 0.0, "y": -1.4, "z": 3.8, "range": 6.5}, **AWALL)
    with p.at(0, AS):
        p.profile(AFOOT, [-AX, 0.0, AX], [MUD, SOIL, GRS], 0.95)
        aback(p)
        apoles(p, [-2.2, -1.66, 1.62, 2.18], (4.9, 5.9))
        # ลำต้น: กาบซ้อนเหลี่ยมด้านหน้า
        n = 8
        A = [math.radians(176 + 188 * k / n) for k in range(n + 1)]
        S_ = [[(cx + q * (1.0 if k % 2 else 0.955) * math.cos(a), 0.02 + q * 0.42 * (1.0 if k % 2 else 0.90) * math.sin(a), z) for k, a in enumerate(A)] for z, q, cx in ((0.22, 1.12, 0.0), (1.2, 0.98, 0.02), (3.4, 0.90, -0.02), (5.6, 0.78, 0.02), (7.8, 0.62, 0.08))]
        p.loft(S_, [SHEA, STEM, SHEA, STEM], closed=False, angle=25, c=[0.75, 0.9, 1.0, 0.95, 0.9])
        for x, z, w, L in ((-0.62, 5.2, 0.30, 1.5), (0.62, 5.7, 0.28, 1.4), (-0.30, 7.1, 0.26, 1.3), (0.55, 4.3, 0.30, 1.1)):          # กาบแห้งห้อย
            y = 0.02 - 0.42 * math.sqrt(max(0.05, 0.92 - x * x))
            p.poly([(x - w, y + 0.10, z), (x + w, y + 0.10, z), (x + w * 1.05, y - 0.05, z - L * 0.5), (x + w * 0.25, y - 0.08, z - L), (x - w * 0.15, y - 0.05, z - L * 0.62), (x - w * 0.8, y - 0.06, z - L * 0.85)], DRY, [1.0, 1.0, 0.8, 0.65, 0.75, 0.65])
        with p.at(0, 0.02, 0):                                                        # ผ้าแดงพันลำ
            p.lathe([(0.975, 1.70), (1.0, 2.05), (0.955, 2.42)], RED, 7, caps=(False, False), angle=40, arc=0.56, ph=170, sq=(1, 0.43), c=[0.75, 1.0, 1.0])
            for x, L in ((0.42, 1.25), (0.68, 0.95)):
                p.poly([(x - 0.13, -0.47 + 0.16 * x, 2.1), (x + 0.13, -0.45 + 0.16 * x, 2.1), (x + 0.22, -0.52 + 0.16 * x, 2.1 - L * 0.7), (x + 0.06, -0.54 + 0.16 * x, 2.1 - L), (x - 0.16, -0.53 + 0.16 * x, 2.1 - L * 0.75)], RED, [1.05, 1.05, 0.75, 0.7, 0.75])
        # ใบยักษ์
        for x, z, a, L, W, b, sl in ((-0.25, 7.2, 142, 4.0, 0.92, 104, LF), (0.35, 7.2, 40, 4.2, 0.94, 102, LF), (-0.1, 7.5, 108, 4.6, 0.88, 62, LD), (0.2, 7.5, 74, 4.6, 0.88, 58, LD)):
            wleaf(p, x, z, a, L, W, sl, (-0.42, -0.62 if sl is LF else -0.30), b, 6, c=0.98, rib=STEM if sl is LF else None)
        # ก้านปลี
        p.tube([(0.10, -0.14, 7.5), (-0.02, -0.56, 7.95), (-0.08, -0.74, 7.3), (-0.06, -0.72, 5.95)], [0.13, 0.12, 0.11, 0.12], STEM, 4, c=1.0)
        for j, z in enumerate((7.0, 6.5)):                                           # หวีกล้วยดิบ
            for k in range(5):
                a = math.radians(-160 + 35 * k + 12 * j)
                cx, cy = -0.07, -0.73
                f = lambda q, d, h: (cx + q * math.cos(a + d), cy + q * math.sin(a + d), z + h)          # noqa: E731,B023
                p.poly([f(0.12, -0.7, 0), f(0.12, 0.7, 0), f(0.52, 0.20, 0.26), f(0.50, -0.16, 0.30)], LEAFL if (k + j) % 2 else STEM, [0.8, 0.8, 1.1, 1.1])
                p.poly([f(0.12, -0.7, 0), f(0.12, 0.7, 0), f(0.52, 0.20, 0.26), f(0.50, -0.16, 0.30)][::-1], LEAFL, [1.2, 1.2, 1.0, 1.0])
        # ปลียักษ์: แกนเรือง + ปลายหุ้ม + กลีบแง้ม
        with p.at(-0.06, -0.72, 5.95):
            p.lathe([(0.24, -2.10), (0.47, -1.45), (0.44, -0.70), (0.15, 0.0)], RD, 7, caps=(False, False), angle=80, c=[0.85, 1.0, 0.85, 0.35], ph=-116)
            p.lathe([(0.0, -2.80), (0.36, -2.15), (0.53, -1.72)], BLOS, 7, caps=(False, False), angle=60, c=[0.7, 0.9, 1.15], ph=-90)
            for a, o, d in ((-168, 0.54, 0.10), (-14, 0.58, 0.02), (-112, 0.44, 0.70)):          # กลีบ
                with p.at(rz=a + 90):
                    q = [(-0.20, -0.20, -0.18 + d * 0.2), (0.20, -0.20, -0.18 + d * 0.2), (0.42, -0.44 - o * 0.6, -0.74 + d), (0.28, -0.50 - o, -1.24 + d), (0.0, -0.52 - o * 1.25, -1.54 + d), (-0.28, -0.50 - o, -1.24 + d), (-0.42, -0.44 - o * 0.6, -0.74 + d)]
                    p.poly(q, BLOS, [0.8, 0.8, 1.0, 1.1, 1.2, 1.1, 1.0])
                    p.poly(q[::-1], RED, [1.2, 1.2, 1.2, 1.3, 1.2, 0.9, 0.9])
        p.glow(-0.06, -1.35, 4.7, L_RED, 3.4, 1.35)
        p.glow(0.0, -1.2, 1.6, L_RED, 2.2, 0.5)
        # ผ้าระย้าขาดสองข้าง ราวหักตรงลำต้น
        for sg in (-1, 1):
            with p.at(mx=sg < 0):
                P = [(AX, -0.44, ASZ, 0.20), (2.28, -0.47, 3.62, 0.40), (1.80, -0.48, 3.34, 0.46), (1.36, -0.48, 3.02 - 0.2 * sg, 0.30), (1.18, -0.48, 2.40 - 0.3 * sg, 0.05)]
                for (xa, ya, za, wa), (xb, yb, zb, wb) in zip(P, P[1:]):
                    p.poly([(xb, yb, zb - wb), (xa, ya, za - wa), (xa, ya, za), (xb, yb, zb)], RED, [0.6, 0.6, 0.9, 0.8])
                arail(p, 1.02, AX)
        aculm(p)
    return p


# ================================================================ ซุ้มเข้าลานบอส
def halfleaf(p, x, z, a, L, w, slot, y, c):
    """ใบเล็กแบนบนพวง (2 tris)"""
    d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
    m = np.array([-d[1], d[0]]) * w
    b, t = np.array([x, z]), np.array([x, z]) + d * L
    k = b + d * L * 0.42
    fill(p, [tuple(b), tuple(k - m), tuple(t), tuple(k + m)], slot, [c * 0.75, c, c * 1.05, c], y)


@piece
def arch():
    """ซุ้มจันทร์วิวาห์: ต้นกล้วยยักษ์มัดผ้าแดงเป็นเสาคู่ ไผ่ดัดโค้งแขวนจันทร์กระดาษ เงาบ่าวสาวยืนรอในดวงจันทร์ โคมใหญ่ตรงกลาง ปีกต่อเข้ารั้วยักษ์"""
    p = Piece("arch", budget=1000, amb=(0.56, 0.56, 0.58), aod=1.1, aok=0.9, fade=[(0, 1.0), (6.4, 1.0), (8.4, 0.80), (9.6, 0.45), (10.8, 0.16), (12.0, 0.03)],
              piers=[[-4.65, 0.2, 1.05, 0.95], [4.65, 0.2, 1.05, 0.95]], light={"color": CR_, "y": -1.2, "z": 5.2, "range": 9})
    for sg in (-1, 1):
        with p.at(mx=sg < 0):
            p.lathe([(1.14, 0.0), (0.74, 0.50)], SOIL, 8, (4.68, 0.22, 0), caps=(False, True), angle=35, fslots=[MUD, GRS], c=[0.8, 1.0])
            stem(p, 4.32, -0.10, 0.30, 8.4, 0.60, 0.40, (0.16, 0.0), 8, 2)
            stem(p, 5.12, 0.34, 0.30, 7.3, 0.54, 0.36, (0.20, 0.0), 5, 1, 0.92)
            stem(p, 4.36, 0.86, 0.30, 6.5, 0.46, 0.32, (-0.05, 0.1), 5, 1, 0.95)
            p.lathe([(1.04, 2.05), (1.02, 2.98)], RED, 9, (4.66, 0.30, 0), caps=(False, False), angle=40, sq=(1.0, 0.98), ph=20, c=[0.7, 1.05])          # ผ้ามัดเสา
            for a, u, L in ((-1, 0.10, 1.75), (1, 0.05, 1.6)):                         # ชายผ้าหน้าหลัง
                y = 0.30 + a * 1.06
                x = 4.42 + u
                q = [(x - 0.16, y, 2.55), (x + 0.16, y, 2.55), (x + 0.28, y + a * 0.10, 2.55 - L * 0.7), (x + 0.08, y + a * 0.14, 2.55 - L), (x - 0.20, y + a * 0.10, 2.55 - L * 0.78)]
                p.poly(q if a < 0 else q[::-1], RED, [1.05, 1.05, 0.8, 0.7, 0.75])
            for az, L, W, el, bend, z, y in ((192, 3.0, 0.66, 66, 96, 8.1, -0.2), (-70, 3.2, 0.70, 62, 128, 8.2, -0.3), (108, 3.2, 0.70, 60, 126, 7.6, 0.5)):          # ใบยอดเสา: ในซุ้ม หน้า หลัง
                bleaf(p, (4.52, y, z), az, L, W, LF, el, bend, 3, two=True, under=LEAF, v=-0.62, tear=0.28, c=1.0)
            with p.at(5.437, 0.315, 0, rz=191.25), p.at(0, AS):                                # ปีกต่อเข้ากำแพงลาน
                p.profile(AFOOT, [-AX, -0.10], [MUD, SOIL, GRS], 0.95)
                dark(p, -AX, -0.10, (0.48, 3.6, 7.6), None, 1, AGROVE)
                grove(p, [(-AX, 7.6), (-0.10, 7.6), (-0.10, 9.3), (-1.0, 10.3), (-1.8, 9.2), (-AX, 8.5)], 0.0, AGROVE)
                for x, h, sl in ((-2.1, 5.8, BAM), (-1.35, 5.3, BAMD)):
                    pole(p, x, 0.30, h, 0.19, -0.12, sl, 0.95, 0.05, WHT, (), None, 0.34)
                arail(p, -AX, -0.6)
                aculm(p, (-1,))
                wleaf(p, -1.9, 5.0, 72, 4.4, 0.72, LF, (-0.05, -0.34), 66, 4, c=0.95)
                lantern(p, -1.70, -0.52, 3.30, 0.26, 0.52, RD, WOODD, 5, 1.0, RED, 2, (-1.70, -0.42, ARZ - 0.05), 0.34)
                p.glow(-1.70, -0.75, 3.2, L_RED, 1.9, 1.2)
            p.glow(3.4, -1.2, 5.2, L_RED, 3.0, 0.8)
            p.glow(3.4, 1.6, 5.2, L_RED, 3.0, 0.8)
    # ไผ่ดัดโค้งหน้าหลัง
    T = np.linspace(math.radians(8), math.radians(172), 7)
    arc_ = lambda t, q=0.0: ((4.02 + q) * math.cos(t), 5.35 + (4.05 + q) * math.sin(t))          # noqa: E731
    for y in (-0.62, 1.02):
        p.tube([(arc_(t)[0], y, arc_(t)[1]) for t in T], 0.085, BAM, 3, c=1.1)
        with p.at(0, y, 0, rz=0 if y < 0 else 180):                                # พวงใบตองกับดอกกระดาษตามโค้ง
            for i in range(9):
                k = (18 + 144 * i / 8) / 180 * 6
                u = np.array(arc_(T[min(5, int(k))])) * (1 - (k - min(5, int(k)))) + np.array(arc_(T[min(5, int(k)) + 1])) * (k - min(5, int(k)))
                a = 180 * k / 6 + (150 if i % 2 else 210)
                halfleaf(p, *u, a, 1.10 if i % 2 else 0.90, 0.20, (LEAFL, LEAF, RED)[i % 3], -0.09 - 0.012 * (i % 2), 1.0)
    for t in (T[1], T[5]):                                                         # คานเชื่อมหน้าหลัง
        x, z = arc_(t)
        p.tube([(x, -0.80, z), (x, 1.20, z)], 0.055, BAMD, 3, c=1.2)
    # จันทร์กระดาษกับเงาบ่าวสาว
    zc, R = 7.55, 1.72
    for y, rz in ((0.08, 0), (0.32, 180)):
        with p.at(0, y, 0, rz=rz):
            fill(p, circle(0, zc, R + 0.09, 14, 0.1), BAMD, 1.2, 0.02)              # ขอบไผ่
            fill(p, circle(0, zc, R, 14, 0.1), MND, [0.30 + 0.32 * max(0.0, math.sin(0.1 + math.tau * i / 14)) for i in range(14)], 0.0)
            fill(p, circle(0.22, zc + 0.20, R * 0.72, 11), MND, 0.72, -0.012)
            fill(p, circle(0.32, zc + 0.30, R * 0.44, 9), MN, 0.50, -0.020)
            for x, h, k in ((-0.42, 1.72, 0), (0.40, 1.60, 0)):
                with p.at(0, 0, zc - 1.42):
                    figure(p, x, -0.03, h, 1.0, GAP, k, True)
            for x, a, L in ((-1.55, 38, 1.7), (1.60, 146, 1.6), (-1.35, 66, 1.3)):          # ใบบังขอบจันทร์
                halfleaf(p, x, zc - 1.15, a, L, 0.17, LEAFD, -0.05, 0.9)
    lantern(p, 0.0, 0.20, 6.36, 0.40, 0.72, RD, WOODD, 6, 1.0, None, 3)
    for x in (-2.55, 2.55):
        lantern(p, x, 0.20, 6.55, 0.32, 0.64, RD, WOODD, 5, 0.95, None, 2, (x * 0.99, 0.20, 8.20))
        p.glow(x, 0.2, 6.2, L_RED, 2.2, 0.8)
    p.glow(0, -0.4, 6.0, L_RED, 2.4, 0.8)
    p.glow(0, 0.9, 6.0, L_RED, 2.4, 0.8)
    return p


# ================================================================ พื้นลานบอส รัศมี 28 ม.
@piece
def arena_floor():
    """ลานวิวาห์จมน้ำ: เสื่อสานวงใหญ่กลางลาน วงจันทร์บางรอบเสื่อ กระทงใบตอง 16 ใบ แปลงสวนกับร่องน้ำรอบนอก
    ลานบอสต้องนิ่ง: ผืนน้ำดำเป็นสีคงที่ (ช่องเรืองแสงหรี่มาก) เรืองจริงเฉพาะเส้นบางกับจุดเทียน วงเตือนโจมตีสีชมพูจึงเด่นกว่าทุกอย่างบนพื้น"""
    p = Piece("arena_floor", budget=3000, amb=(0.56, 0.56, 0.58), aok=0.7, aod=0.5, ground=None)
    r = p.rng
    D = lambda q, a: (q * math.cos(math.radians(a)), q * math.sin(math.radians(a)))          # noqa: E731
    with floor(p, -0.03):
        ring(p, 9.0, 26.2, 32, dk("#08151b")[0], 0.0, dk("#07141a")[1], c1=dk("#0a1920")[1])
    with floor(p):
        # ---- เสื่อสาน: ช่องสลับแนวรัศมี (สีคงที่) กับแนววง (รับแสงวูบจากท่าโจมตี)
        fill(p, circle(0, 0, 9.20, 48), *dk("#11140f"), 0.008)
        E = (1.55, 2.80, 4.15, 5.60, 7.15, 8.70)
        for k, (q0, q1) in enumerate(zip(E, E[1:])):
            m = (12, 16, 22, 28, 34)[k]
            for i in range(m):
                a0, a1 = 360 * (i + 0.05) / m, 360 * (i + 0.95) / m
                g, v_ = 0.05, r.uniform(0.92, 1.08) * (1.06 - 0.05 * k)
                for j in range(3):
                    if (i + k) % 2:                                               # แนววง
                        u, v = q0 + g + (q1 - q0 - 2 * g) * (j + 0.08) / 3, q0 + g + (q1 - q0 - 2 * g) * (j + 0.92) / 3
                        o = [D(u, a0), D(v, a0), D(v, a1), D(u, a1)]
                        sl, c = (THAT, 0.30 * v_) if k not in (1, 4) else dk("#36191d", v_)
                    else:                                                         # แนวรัศมี
                        b0, b1 = a0 + (a1 - a0) * (j + 0.08) / 3, a0 + (a1 - a0) * (j + 0.92) / 3
                        o = [D(q0 + g, b0), D(q1 - g, b0), D(q1 - g, b1), D(q0 + g, b1)]
                        sl, c = dk("#2d3026", v_ * (0.94 if j == 1 else 1.0))
                    fill(p, o, sl, c, 0.0)
        ring(p, 8.76, 9.20, 48, dk("#2f171b")[0], 0.0, dk("#2f171b")[1])            # ขอบผ้า
        for i in range(48):                                                       # ชายครุย
            fill(p, [D(9.20, 7.5 * i + 0.6), D(9.20, 7.5 * i + 6.9), D(9.62, 7.5 * i + 3.75)], *dk("#34191d" if i % 2 else "#2b2d23"), 0.004)
        # ---- ดอกกลางเสื่อ: กลีบใบตองสิบสองแฉกรอบวงจันทร์
        fill(p, circle(0, 0, 1.52, 24), *dk("#1d2019"), 0.004)
        for i in range(12):
            a = 30 * i
            fill(p, [D(0.52, a - 10), D(1.02, a - 11), D(1.46, a), D(1.02, a + 11), D(0.52, a + 10)], *dk("#25402f" if i % 2 else "#1c3226"), -0.002)
        ring(p, 0.40, 0.45, 18, MN, -0.004, 0.26)
        fill(p, circle(0, 0, 0.34, 9), *dk("#4a1c22"), -0.004)
        # ---- วงจันทร์ในน้ำ เส้นบางขาดเป็นช่วง
        for a0, a1, q, w, c in ((-62, 118, 11.1, 0.075, 0.24), (124, 190, 11.1, 0.06, 0.16), (200, 292, 11.1, 0.07, 0.20)):
            n = int((a1 - a0) / 7.5)
            stroke(p, [D(q, a0 + (a1 - a0) * t / n) for t in range(n + 1)], w, MN, 0.018, c=c, taper=[0.0] + [1.0] * (n - 1) + [0.0])
        for a0, a1, q, w, c in ((-40, 96, 11.45, 0.26, 0.075), (-20, 60, 12.2, 0.14, 0.06), (150, 176, 12.6, 0.09, 0.07), (215, 262, 12.4, 0.10, 0.07), (100, 128, 14.6, 0.09, 0.06), (-8, 30, 15.2, 0.09, 0.06), (280, 318, 14.9, 0.10, 0.06)):
            n = max(3, int((a1 - a0) / 9))
            stroke(p, [D(q, a0 + (a1 - a0) * t / n) for t in range(n + 1)], w, MND, 0.022, c=c, taper=[0.0] + [1.0] * (n - 1) + [0.0])
        # ---- ขอบไผ่ + ตลิ่ง
        ring(p, 25.70, 26.35, 64, BAMD, 0.0, 0.40, c1=0.52)
        for i in range(32):
            fill(p, [D(25.70, 11.25 * i), D(25.70, 11.25 * i + 0.35), D(26.35, 11.25 * i + 0.35), D(26.35, 11.25 * i)], THAT, 0.50, -0.003)
        ring(p, 26.35, 28.0, 48, SOIL, 0.0, 0.32, c1=0.22)
    for k in range(12):                                                           # แปลงสวน 12 แปลง มีร่องน้ำคั่น
        u, v = 12 + 30 * k + 1.7, 12 + 30 * k + 28.3
        o, n = sector(20.2, 25.0, (u + 0.6, u), (v - 0.6, v))
        p.poly([(x, y, -0.012) for x, y in ccw(o)], *dk("#0f1511"))                # ขอบแปลงเปียก
        o, n = sector(20.38, 24.82, (u + 0.6 + 0.5, u + 0.45), (v - 0.6 - 0.5, v - 0.45))
        p.poly([(x, y, 0.0) for x, y in ccw(o)], *dk("#1d251e" if k % 2 else "#1a221c", r.uniform(0.92, 1.08)))
        with floor(p, 0.004):
            for q in (21.5, 22.7, 23.9):                                          # ร่องพรวน
                s0, s1 = u + 2.4 + r.uniform(0, 3), v - 2.4 - r.uniform(0, 3)
                stroke(p, [D(q, s0 + (s1 - s0) * t / 3) for t in range(4)], 0.17, dk("#10160f")[0], 0.0, c=dk("#10160f")[1], taper=[0.0, 1.0, 1.0, 0.0])
            for j in range(4):                                                    # หญ้า
                x, z = D(r.uniform(20.6, 24.6), r.uniform(u + 2, v - 2))
                t = r.uniform(0, 6.28)
                for i in range(2):
                    w = t + 1.0 * i
                    fill(p, [(x, z), (x + 0.42 * math.cos(w), z + 0.42 * math.sin(w)), (x + 0.24 * math.cos(w + 0.5), z + 0.24 * math.sin(w + 0.5))], *dk("#1d3323"), 0.0)
    for k, (q, a, rz) in enumerate(((22.4, 27, 200), (23.6, 74, 20), (21.8, 118, 300), (23.0, 169, 80), (22.2, 214, 150), (23.4, 262, 340), (21.9, 305, 60), (23.2, 351, 250))):
        fallen(p, *D(q, a), rz, 2.3, 0.42, (DRY, DRY) if k % 3 == 0 else LD, 3, 0.012, 0.36)
    # ---- สะพานไม้คู่สี่ทิศ เชื่อมเสื่อกับแปลงสวน (วางเฉียงให้ตรงร่อง)
    for k in range(4):
        with p.at(rz=57 + 90 * k):
            for y, c, d in ((-0.24, 0.32, 0.0), (0.24, 0.27, 0.25)):
                p.poly([(9.72 + d, y - 0.23, -0.012), (20.03 - d, y - 0.23, -0.012), (20.03 - d, y + 0.23, -0.012), (9.72 + d, y + 0.23, -0.012)], *dk("#12110f"))
                p.poly([(9.75 + d, y - 0.19, 0.0), (20.0 - d, y - 0.19, 0.0), (20.0 - d, y + 0.19, 0.0), (9.75 + d, y + 0.19, 0.0)], *dk("#302c27", c / 0.32))
            for x in (10.6, 14.9, 19.2):
                p.poly([(x - 0.07, -0.56, 0.004), (x + 0.07, -0.56, 0.004), (x + 0.07, 0.56, 0.004), (x - 0.07, 0.56, 0.004)], *dk("#1f1c19"))
    # ---- กระทงใบตอง 16 ใบ จุดเทียนเล็ก
    for k in range(16):
        x, y = D(17.2, 22.5 * k + 6)
        with p.at(x, y, 0.0, rz=22.5 * k + 51), floor(p, 0.0):
            for i in range(4):
                fill(p, [D(0.16, 90 * i - 34), D(0.62, 90 * i), D(0.16, 90 * i + 34)], *dk("#28452f" if i % 2 else "#1d3626"), 0.0)
            fill(p, circle(0, 0, 0.22, 6), *dk("#451a20"), -0.003)
            fill(p, circle(0, 0, 0.05, 4), WM, 0.80, -0.006)
    for k in range(18):                                                           # ใบบัวกับกลีบดอกไม้ลอย
        a, q = 20 * k + r.uniform(-7, 7), r.choice((13.2, 14.0, 15.6, 18.6))
        if min(abs((a - 57) % 90), 90 - abs((a - 57) % 90)) < 4:
            continue
        x, y = D(q + r.uniform(-0.5, 0.5), a)
        if k % 2:
            pad(p, x, y, r.uniform(0.30, 0.50), r.uniform(0, 360), LEAF, -0.012, 0.36, 6)
        else:
            petals(p, ((x, y), (x + 0.35, y + 0.22), (x - 0.18, y + 0.42)), -0.012, 0.10, 0.36)
    petals(p, [D(r.uniform(2.0, 8.2), 26 * k) for k in range(14)], 0.008, 0.10, 0.40)
    return p


# ================================================================ ฉากยักษ์นอกกำแพง
BIGS = dict(budget=1800, amb=(0.50, 0.50, 0.54), aod=3.0, aok=0.85, ground=None, fade=[(0, 0.40), (6, 0.85), (16, 0.85), (23, 0.50), (32, 0.20)])


@piece
def big_a():
    """ต้นกล้วยยักษ์สามต้นสูงกว่าตึก ใบฉีกยาวสิบเมตรขอบรับจันทร์ ปลียักษ์ปลายแดงเรือง"""
    p = Piece("big_a", light={"color": CR_, "x": 2.0, "y": -4.0, "z": 15.0, "range": 12}, **BIGS)
    T = [stem(p, 0.0, 0.0, -0.3, 20.0, 1.85, 1.05, (1.8, 0.4), 8, 4), stem(p, -4.8, 1.2, -0.3, 15.8, 1.45, 0.82, (-1.9, 0.5), 7, 3), stem(p, 4.4, -1.6, -0.3, 12.8, 1.25, 0.70, (1.7, -1.0), 7, 3)]
    sets = (((-104, 8.6, 1.55, 66, 122), (-50, 9.0, 1.60, 58, 118), (8, 9.0, 1.60, 64, 116), (62, 8.6, 1.55, 60, 120), (118, 9.0, 1.60, 66, 116), (172, 9.0, 1.60, 58, 120), (222, 8.6, 1.55, 68, 112), (20, 8.0, 1.30, 86, 46)),
            ((-90, 7.0, 1.25, 62, 122), (-14, 6.8, 1.25, 68, 122), (76, 7.0, 1.25, 60, 120), (150, 7.2, 1.30, 58, 116), (212, 7.4, 1.30, 62, 114), (150, 6.6, 1.05, 85, 50)),
            ((-110, 6.0, 1.10, 62, 122), (-30, 6.4, 1.15, 58, 116), (50, 6.2, 1.10, 62, 120), (140, 6.0, 1.10, 64, 122), (-20, 5.4, 0.90, 84, 50)))
    for (x, y, z), S_ in zip(T, sets):
        for az, L, W, el, bend in S_:
            if bend < 60:                                                         # ใบอ่อนม้วนเป็นแท่งแหลม
                u = (math.cos(math.radians(az)), math.sin(math.radians(az)))
                p.tube([(x + u[0] * L * q, y + u[1] * L * q, z + L * h) for q, h in ((0.0, -0.06), (0.03, 0.30), (0.10, 0.58), (0.24, 0.80))], [W * 0.20, W * 0.26, W * 0.17, 0.03], LEAFL, 5, (False, False), c=0.9)
                continue
            bleaf(p, (x, y, z - 0.5), az, L, W, LF, el, bend, 5, two=True, under=LEAFD, v=-0.62, tear=0.30, flap=0.22, rib=MND, rw=0.035, ribc=0.30)
    for (x, y, z), sx, L in ((T[0], 0.9, 3.6), (T[2], 0.6, 2.4)):                    # ปลียักษ์
        q = L * 0.28
        p.tube([(x, y, z - 0.3), (x + sx * 0.8, y - 1.6, z + 0.9), (x + sx * 1.2, y - 2.9, z - 0.8), (x + sx * 1.2, y - 3.1, z - 3.6)], [0.30, 0.26, 0.22, 0.24], STEM, 4)
        with p.at(x + sx * 1.2, y - 3.1, z - 3.4):
            p.lathe([(0.0, -L), (q * 0.72, -L * 0.62), (q, -L * 0.30), (q * 0.42, 0.0)], BLOS, 7, caps=(False, False), angle=70, c=[1.4, 1.2, 1.1, 0.9])
            p.lathe([(0.0, -L * 1.01), (q * 0.40, -L * 0.80)], RD, 7, caps=(False, False), angle=70, c=[0.9, 0.35])
            for a in (-120, -40, 60):
                with p.at(rz=a + 90):
                    o = [(-q * 0.5, -q * 0.75, -L * 0.16), (q * 0.5, -q * 0.75, -L * 0.16), (q * 0.75, -q * 1.5, -L * 0.48), (0, -q * 1.9, -L * 0.66), (-q * 0.75, -q * 1.5, -L * 0.48)]
                    p.poly(o, BLOS, [0.9, 0.9, 1.1, 1.3, 1.1])
                    p.poly(o[::-1], RDD, [0.3, 0.3, 0.6, 0.75, 0.6])
    for x, y, z, w, L, a in ((0.6, 0.1, 12.5, 0.9, 4.2, -100), (1.0, 0.1, 16.8, 0.8, 3.6, -40), (0.6, 0.1, 14.0, 0.9, 4.0, 70), (-5.7, 1.4, 11.8, 0.7, 3.0, -90), (0.9, 0.1, 16.0, 0.8, 3.4, 170)):          # ใบแห้งห้อย
        with p.at(x, y, z, rz=a + 90):
            p.poly([(-w, -1.15, 0), (w, -1.15, 0), (w * 1.1, -1.55, -L * 0.5), (w * 0.3, -1.6, -L), (-w * 0.1, -1.45, -L * 0.6), (-w * 0.8, -1.5, -L * 0.85)], DRY, [1, 1, 0.8, 0.6, 0.7, 0.6], two=True)
    p.lathe([(8.2, -0.6), (7.2, 0.5), (4.0, 1.1)], SOIL, 9, (0.2, 0, 0), caps=(False, True), angle=35)
    return p


@piece
def big_b():
    """เรือนหอเอียงบนเสาสูง หน้าต่างแดงเปิดไฟรอ หลังคาจากโหว่ ระเบียงแขวนโคม"""
    p = Piece("big_b", light={"color": CR_, "y": -6.0, "z": 15.0, "range": 13}, **BIGS)
    r = p.rng
    for x in (-5.4, -1.8, 1.8, 5.4):                                               # เสาสูง
        for y in (-3.4, 3.4):
            p.lathe([(0.46, -1.0), (0.34, 14.0)], WOODD, 5, (x * 1.06, y * 1.06, 0), caps=(False, False), angle=40, c=[0.9, 1.1], ph=20 * x)
    for (x0, y0, z0), (x1, y1, z1) in (((-5.6, -3.5, 6.2), (-1.9, -3.5, 12.4)), ((5.6, -3.5, 5.8), (1.9, -3.5, 11.8)), ((-1.9, 3.5, 6.4), (1.9, 3.5, 12.4)), ((-5.6, 3.5, 12.0), (-5.6, -3.5, 6.0)), ((5.6, 3.5, 6.4), (5.6, -3.5, 12.2)), ((-1.9, -3.5, 1.2), (1.9, -3.5, 6.0))):          # ค้ำยัน
        p.tube([(x0, y0, z0), (x1, y1, z1)], 0.16, WOODD, 4, c=1.2)
    with p.at(0, 0, 13.6, ry=7.5, rx=-2.5):
        p.box(-7.2, 7.2, -5.2, 4.4, 0.0, 0.45, WOODD, skip="t", c=1.2, cb=0.7, t=WOOD)
        p.flat(-7.2, 7.2, -5.2, 4.4, 0.45, WOOD, 0.8)
        for x in np.linspace(-7.0, 7.0, 9):                                        # ราวระเบียง
            p.box(x - 0.09, x + 0.09, -5.15, -4.97, 0.45, 1.75, WOODD, skip="db", c=1.2)
        for z in (1.08, 1.70):
            p.box(-7.1, 3.4 if z < 1.5 else 7.1, -5.18, -4.98, z, z + 0.14, WOODD, skip="lrb", c=1.4)
        # ตัวเรือน
        X, Y, Z0, Z1 = 5.7, 3.6, 0.45, 5.1
        wins = ((-4.6, -3.0, 1.55, 3.7), (-1.9, -0.5, 1.55, 3.7), (3.1, 4.7, 1.55, 3.7))
        door = (0.65, 2.15, 0.45, 3.9)
        for rz, hx, hy, holes in ((0, X, Y, (*wins, door)), (180, X, Y, ((-4.2, -2.6, 1.55, 3.7), (-0.8, 0.8, 1.55, 3.7), (2.6, 4.2, 1.55, 3.7))), (90, Y, X, ((-2.2, -0.8, 1.55, 3.6), (0.8, 2.2, 1.55, 3.6))), (-90, Y, X, ((-0.8, 0.8, 1.55, 3.6),))):
            with p.at(rz=rz):
                p.wall(-hx, hx, Z0, Z1, WOOD, holes=list(holes), y=-hy, c=0.85)
                for i, (a, b, c_, d) in enumerate(holes):
                    lit = (i + rz // 90) % 3 != 1
                    p.rect(a - 0.05, b + 0.05, c_, d, RD if lit else RDD, -hy + 0.35, [0.60, 0.72, 0.30, 0.22] if lit else [0.30, 0.36, 0.14, 0.10])
                    if lit and d > 3.5 and c_ > 1:
                        p.rect(a + 0.15, a + 0.62, c_, c_ + 1.15, WM, -hy + 0.32, [0.55, 0.55, 0.10, 0.10])
                    m = (a + b) / 2
                    p.rect(m - 0.06, m + 0.06, c_, d, WOODD, -hy + 0.10, 0.9)
                    p.rect(a, b, (c_ + d) / 2 + 0.3, (c_ + d) / 2 + 0.42, WOODD, -hy + 0.09, 0.9)
                    if i % 2 == 0 and rz in (0, 180):                             # บานเปิด
                        with p.at(a, -hy - 0.02, 0, rz=-118):
                            p.rect(0, (b - a) * 0.52, c_, d, WOODD, 0.0, 1.3, two=True)
                for x in np.arange(-hx + 1.0, hx, 1.7):                            # ร่องไม้
                    if not any(a - 0.1 < x < b + 0.1 for a, b, _, _ in holes):
                        p.rect(x - 0.05, x + 0.05, Z0, Z1, WOODD, -hy - 0.02, 0.9)
        fill(p, [(1.05, 0.45), (1.80, 0.45), (1.72, 2.1), (1.60, 2.35), (1.62, 2.65), (1.42, 2.95), (1.22, 2.65), (1.24, 2.35), (1.10, 2.1)], GAP, 1.0, -Y + 0.30)          # เงาคนยืนที่ประตู
        # ชายคาล่างรอบเรือน
        E0, E1 = (7.7, 5.5, 4.3), (5.3, 3.2, 6.1)
        q0 = [(-E0[0], -E0[1]), (E0[0], -E0[1]), (E0[0], E0[1]), (-E0[0], E0[1])]
        q1 = [(-E1[0], -E1[1]), (E1[0], -E1[1]), (E1[0], E1[1]), (-E1[0], E1[1])]
        for k in range(4):
            a, b, c_, d = q0[k], q0[(k + 1) % 4], q1[(k + 1) % 4], q1[k]
            m = 6 if k % 2 == 0 else 4
            for i in range(m):
                if (k, i) in ((0, 4), (3, 1)):                                    # จากโหว่
                    continue
                u, v = i / m, (i + 1) / m
                P = lambda s, t, z: tuple(np.array([*(np.array(a) * (1 - s) + np.array(b) * s) * (1 - t) + (np.array(d) * (1 - s) + np.array(c_) * s) * t, z]))          # noqa: E731,B023
                k_ = r.uniform(0.78, 1.05)
                p.poly([P(u, 0, E0[2] + 0.12), P((u + v) / 2, -0.06, E0[2] - 0.28), P(v, 0, E0[2] + 0.12), P(v, 1, E1[2]), P(u, 1, E1[2])], THAT, [k_, k_ * 0.9, k_, k_ * 0.8, k_ * 0.8])
            p.poly([(*a, E0[2]), (*d, E1[2] - 0.1), (*c_, E1[2] - 0.1), (*b, E0[2])], WOODD, 0.7)
        # จั่วใหญ่ แอ่นโค้ง
        G = [(4.1, 5.9), (3.0, 7.4), (1.7, 9.6), (0.55, 12.1), (0.0, 13.4)]                # (y, z) ครึ่งหลังคา
        gx = 6.1
        for sg in (-1, 1):
            for j, ((y0, z0), (y1, z1)) in enumerate(zip(G, G[1:])):
                for i in range(5):
                    if (sg, j, i) in ((-1, 1, 3), (-1, 0, 1), (1, 1, 1), (-1, 2, 3)):
                        continue
                    xa, xb = -gx + i * 2 * gx / 5, -gx + (i + 1) * 2 * gx / 5
                    k_ = r.uniform(0.80, 1.05)
                    q = [(xa, sg * y0, z0), (xb, sg * y0, z0), (xb, sg * y1, z1), (xa, sg * y1, z1)]
                    p.poly(q if sg < 0 else q[::-1], THAT, k_)
                    p.poly([(x, y * 0.985, z - 0.12) for x, y, z in (q[::-1] if sg < 0 else q)], WOODD, 0.55)
            for y in (-0.9, 0.9):                                                 # จันทันโผล่ตรงรูโหว่
                p.tube([(1.9 + y, sg * 4.0, 5.9), (1.9 + y, sg * 1.6, 9.6), (1.9 + y, 0, 13.2)], 0.09, WOODD, 3, c=1.4)
        for sg in (-1, 1):                                                        # หน้าจั่วกับปั้นลมเรียบ
            o = [(-3.9, 5.9), (3.9, 5.9), (2.9, 7.3), (1.6, 9.5), (0.5, 12.0), (0.0, 13.1), (-0.5, 12.0), (-1.6, 9.5), (-2.9, 7.3)]
            with p.at(rz=90 * sg):
                fill(p, o, WOODD, 1.0, -5.75)
                fill(p, circle(0, 8.0, 0.75, 8), RD, 0.62, -5.78)
                for a in (0.0, math.pi / 2):
                    stroke(p, [(-0.75 * math.cos(a), 8.0 - 0.75 * math.sin(a)), (0.75 * math.cos(a), 8.0 + 0.75 * math.sin(a))], 0.12, WOODD, -5.80, c=0.9)
                for e in (-1, 1):
                    stroke(p, [(e * 4.7, 5.5), (e * 3.05, 7.45), (e * 1.72, 9.7), (e * 0.56, 12.2), (-e * 0.35, 14.5)], 0.42, WOOD, -6.16, c=1.05, taper=[1.2, 1, 1, 1, 0.0])
                    stroke(p, [(e * 4.7, 5.5), (e * 3.05, 7.45), (e * 1.72, 9.7), (e * 0.56, 12.2), (-e * 0.35, 14.5)][::-1], 0.42, WOODD, -6.16, c=1.0, taper=[0.0, 1, 1, 1, 1.2])
        for i, x in enumerate((-6.2, -3.8, -1.3, 1.4, 4.0, 6.4)):                    # โคมใต้ชายคา
            q = 0.46 if i % 2 else 0.56
            lantern(p, x, -5.3, 2.9 - 0.4 * (i % 2), q, q * 2, RD, WOODD, 5, 1.0, RED, 2, (x, -5.3, 4.3), 0.6)
        p.glow(0, -5.6, 2.6, L_RED, 5.0, 1.0)
        for x, L in ((-6.4, 4.4), (-0.4, 5.2), (5.4, 4.0)):                        # ผ้าแดงห้อยจากระเบียง
            p.poly([(x - 0.5, -5.26, 0.5), (x + 0.5, -5.26, 0.5), (x + 0.62, -5.5, -L * 0.6), (x + 0.15, -5.4, -L), (x - 0.15, -5.45, -L * 0.8), (x - 0.55, -5.5, -L * 0.95)], RED, [1.0, 1.0, 0.8, 0.7, 0.75, 0.7], two=True)
    for i in range(9):                                                            # บันไดหัก
        if i not in (3, 6):
            z = 1.2 + i * 1.42
            y = -10.2 + i * 0.55
            p.box(-1.0, 1.0, y - 0.25, y + 0.25, z, z + 0.16, WOOD, skip="b", c=1.0, cb=0.6)
    for x in (-1.0, 1.0):
        p.tube([(x, -10.7, -0.2), (x, -5.2, 13.9)], 0.13, WOODD, 4, c=1.2)
    return p


@piece
def big_c():
    """ซุ้มรากไทรยักษ์คร่อมทาง ผ้าแดงพันข้อ รากอากาศห้อย โคมจันทร์ค้างกลางซุ้ม"""
    p = Piece("big_c", light={"color": CM, "y": -2.0, "z": 16.0, "range": 13}, **BIGS)
    r = p.rng

    def limb(P, R, seg=6, slot=BARK, c=1.0):
        p.tube(P, R, slot, seg, (True, True), c=c, angle=50)
    J = lambda k: r.uniform(-k, k)          # noqa: E731
    for i, (ph, ox, oy, H_, q) in enumerate(((0.0, 0.0, 0.0, 25.0, 1.75), (1.9, 0.9, 1.5, 23.4, 1.30), (3.6, -1.0, -1.3, 26.6, 1.20), (5.0, 0.3, 0.9, 21.6, 0.90))):          # ลำหลักบิดเกลียว
        P = []
        for k in range(10):
            t = math.pi * k / 9
            w = 0.9 * math.sin(3 * t + ph)
            P.append(((10.4 + ox * 0.6) * math.cos(t) * (1.0 + 0.05 * math.sin(2 * t + ph)) + ox, oy + 1.1 * math.cos(2.4 * t + ph), H_ * math.sin(t) ** 0.72 - 0.6 + w * 0.5 * math.sin(t)))
        limb(P, [q * 1.35, q, q * 0.80, q * 0.72, q * 0.70, q * 0.70, q * 0.72, q * 0.80, q, q * 1.35], 6 if i < 3 else 5, c=1.0 if i % 2 == 0 else 0.85)
    for sg in (-1, 1):                                                            # รากค้ำแผ่
        for a, L, h, q in ((-80, 5.4, 8.6, 0.62), (-25, 5.8, 10.0, 0.66), (35, 5.0, 7.8, 0.58), (92, 5.2, 9.0, 0.60)):
            c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
            x = 10.4 - 0.10 * h
            limb([(sg * (x - 0.4), 0.3 * s_, h), (sg * (x + 0.28 * L * c_), 0.32 * L * s_, h * 0.48), (sg * (x + 0.70 * L * c_), 0.72 * L * s_, h * 0.14), (sg * (x + L * c_), L * s_, -0.5)], [q * 0.8, q, q * 0.8, q * 0.4], 5, c=0.9)
    for i in range(15):                                                           # รากอากาศ
        t = math.radians(28 + 124 * i / 14 + J(3))
        x, z = 10.4 * math.cos(t), 24.4 * math.sin(t) ** 0.72 - 1.6
        L = r.uniform(3.5, 9.5) * (0.6 + 0.4 * math.sin(t))
        y = J(1.6)
        p.tube([(x, y, z), (x + J(0.4), y + J(0.3), z - L * 0.55), (x + J(0.7), y + J(0.5), z - L)], [0.16, 0.10, 0.03], BARK, 3, c=1.2)
    for t_, q, w in ((26, 2.25, 1.5), (150, 2.3, 1.3), (74, 2.05, 1.2)):              # ผ้าแดงพันลำ
        t = math.radians(t_)
        a, b = math.radians(t_ - 4), math.radians(t_ + 4)
        f = lambda u: np.array([10.4 * math.cos(u), 0.2, 24.7 * math.sin(u) ** 0.72 - 0.7])          # noqa: E731
        d = unit(f(b) - f(a))
        c0 = f(t)
        S_ = []
        n_ = unit(np.cross(d, (0, 1, 0)))
        for s_, k_ in ((-w / 2, 0.94), (0.0, 1.05), (w / 2, 0.96)):
            S_.append([tuple(c0 + d * s_ + (n_ * math.cos(math.tau * i / 8) + np.array([0, 1.0, 0]) * math.sin(math.tau * i / 8)) * q * k_) for i in range(8)])
        p.loft(S_, RED, angle=40, c=[0.8, 1.1, 1.0])
        x, _, z = c0
        for u, L in ((-0.5, 4.6), (0.5, 3.4)):
            p.poly([(x + u - 0.45, -q - 0.1, z), (x + u + 0.45, -q - 0.1, z), (x + u + 0.7, -q - 0.7, z - L * 0.6), (x + u + 0.2, -q - 0.5, z - L), (x + u - 0.5, -q - 0.6, z - L * 0.8)], RED, [1.1, 1.1, 0.8, 0.7, 0.75], two=True)
    # โคมจันทร์กลางซุ้ม: โครงรากโอบ
    with p.at(0.3, -0.4, 16.0):
        p.lathe([(0.0, -1.9), (1.15, -1.5), (1.85, -0.35), (1.70, 0.85), (0.85, 1.65), (0.0, 1.85)], MND, 8, caps=(False, False), angle=80, c=[0.55, 0.85, 0.95, 0.75, 0.50, 0.40])
        p.lathe([(0.0, -0.8), (0.75, -0.2), (0.0, 0.7)], MN, 6, (-0.35, -1.35, 0.2), caps=(False, False), angle=80, c=0.6)
        for i in range(5):
            a = math.tau * i / 5 + 0.3
            p.tube([(0.3 * math.cos(a), 0.3 * math.sin(a), 2.6), (1.75 * math.cos(a), 1.75 * math.sin(a), 1.1), (2.0 * math.cos(a + 0.3), 2.0 * math.sin(a + 0.3), -0.6), (0.7 * math.cos(a + 0.6), 0.7 * math.sin(a + 0.6), -2.5)], [0.16, 0.15, 0.13, 0.04], BARK, 3, c=1.1)
        p.tube([(0.0, 0.0, 2.4), (0.2, 0.2, 8.2)], 0.20, BARK, 4, c=1.0)
    p.glow(0.3, -0.4, 16.0, L_MOON, 9.5, 1.2)
    for x, z, q in ((-5.4, 14.4, 0.66), (5.2, 13.0, 0.62), (-3.1, 18.8, 0.56), (3.5, 18.4, 0.56)):          # โคมแดงบริวาร
        lantern(p, x, -0.6, z, q, q * 2.0, RD, WOODD, 5, 1.0, RED, 2, (x, -0.2, z + 4.0), 0.8)
        p.glow(x, -1.0, z, L_RED, 3.5, 0.9)
    for i in range(9):                                                            # พุ่มใบบนยอด
        t = math.radians(40 + 100 * i / 8)
        x, z = 10.6 * math.cos(t), 25.6 * math.sin(t) ** 0.72
        bleaf(p, (x, J(1.0), z - 0.3), -90 + J(80) if i % 2 else 90 + J(80), r.uniform(3.6, 5.0), 0.85, LD, r.uniform(48, 74), 110, 3, two=True, under=LEAFD, v=-0.1, tear=0.5)
    return p


# ================================================================ สร้าง
if __name__ == "__main__":
    run(NAME, ROWS, REG)
