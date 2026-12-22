"""ชุดดันเจียน `kit_S` บาดาลไร้แสง: เมืองริมน้ำที่จมลงไปทั้งเมือง สร้างคาไว้ในโครงกระดูกของสัตว์โบราณที่นอนตายอยู่ก่อนแล้ว

รัน:  blender -b --factory-startup -P art/kits/kit_S.py      (ลองงานบางชิ้น: ดูหัวไฟล์ kit_common.py)
ผลลัพธ์: art/out/kit_S.glb -> public/models/kit_S.glb · art/blend/kit_S.blend · art/meta/kit_S.json
ชิ้นงานและงบอยู่ใน art/README.md ข้อ 4   ลายคลื่นและเกล็ดเขียนขึ้นเองทั้งหมด ไม่มีรูปเคารพ ไม่มีตรา ไม่มีข้อความ
เรื่อง: ซี่โครงยักษ์รัดกำแพงอิฐทุกช่วง ไฟถ่านยังลุกอยู่ใต้น้ำ และแสงฟ้าเย็นรั่วเข้ามาจากก้นแม่น้ำอีกฟากของหน้าต่างวงเดือน
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_common import (Piece, S, arcpts, bez, ccw, chamfer, chunk, circle, crack, drip, fill, floor, garc, inset, inset_each, np, octa, ring, sector, stroke, tideline, unit)  # noqa: E402,F401
from kit_extra import (V, skullband, backdrop, bowlfire, bricks, cat, chain, cloth, crest, crests, fallen, fire, flatchain, hroot, hull, kelp, leaf, lerp, limb, merlon, ogee, orb, petal2, petal3,  # noqa: E402,F401
                       ramp, rib, ringframe, skull, spike, stars, tangents, tongue, tooth, vertebra, wave, waveband)
from kit_more import run  # noqa: E402

NAME = "kit_S"

# ---------------------------------------------------------------- ช่องสี
BRICK, BRICKL, BRICKD, GAP, STN, STNL, STND, BONE, BONED, BONEL = range(10)
WOOD, WOODL, WOODD, WEED, WEEDL, SILK, SILKD, ROPE, VERD, CLAY = range(10, 20)
BRONZE, IRON, WET, GLASS = range(20, 24)
EM, EMD, EMH, CY, CYD, CYH, ABY, CND = range(24, 32)

BASE = {
    BRICK: "#5c3934", BRICKL: "#805146", BRICKD: "#35232a", GAP: "#0c0b13", STN: "#2d4751", STNL: "#4d6a73", STND: "#1a2f39", BONE: "#9aaaa6", BONED: "#57635f", BONEL: "#cdd6cc",
    WOOD: "#463c3b", WOODL: "#675850", WOODD: "#262329", WEED: "#2e6e5f", WEEDL: "#52a088", SILK: "#86242a", SILKD: "#511823", ROPE: "#8a7f68", VERD: "#3d7a74", CLAY: "#755a50",
    BRONZE: "#957c40", IRON: "#525a6a", WET: "#1a222c", GLASS: "#2b5870",
    EM: "#ff5a3c", EMD: "#a02c1c", EMH: "#ffd0a0", CY: "#58d0ff", CYD: "#1c5c8c", CYH: "#d8f6ff", ABY: "#0f3450", CND: "#ff9a40",
}
ROWS = [("badan", BASE)]

L_EM = (1.0, 0.36, 0.15)          # แสงอบจากไฟถ่าน
L_CY = (0.20, 0.62, 1.0)          # แสงอบจากน้ำลึก
EMB, CYA = "#ff5a3c", "#58d0ff"
FIRE = (EMD, EM, EMH)

REG = {}


def piece(fn):
    REG[fn.__name__] = fn
    return fn


# ================================================================ พื้น 4×4 ม. ผิวบน z = 0: แผ่นหินดำเปียก น้ำขังในร่อง
FLOOR = dict(budget=100, amb=(0.58, 0.60, 0.64), aok=0.75, aod=0.4, ground=None)
J0 = 0.75                                               # ร่องไปชนริมแผ่นที่ ±J0 ทุกด้าน (สมมาตรทุกการหมุน จึงต่อกันสนิท)


def under(p, c=(0.006, 0.021, 0.036)):
    """น้ำดำในร่อง เรืองฟ้าจาง ๆ"""
    q = 2.45                                                # ลอดใต้แผ่นข้าง ๆ และใต้ตีนผนัง (ผนังลงต่ำกว่า z=0 ไม่ได้) กันแสงลอดร่องพื้น
    p.poly([(-q, -q, -0.05), (q, -q, -0.05), (q, q, -0.05), (-q, q, -0.05)], CYH, c)


def fslab(p, o, slot, c=1.0, gap=0.05, bev=0.04, edge=None, cb=0.5, cr=0.92, z=0.0):
    """แผ่นหินลบขอบ ขอบที่อยู่ริมแผ่น 4 ม. ไม่มีร่อง (หินผืนเดียวข้ามรอยต่อ) และได้แสงคงที่ cr"""
    o = ccw(o)
    n = len(o)
    rim = [any(abs(abs(o[i][a]) - 2) < 1e-6 and abs(o[i][a] - o[(i + 1) % n][a]) < 1e-6 for a in (0, 1)) for i in range(n)]
    q = inset_each(o, [0.0 if e else gap / 2 for e in rim])
    t = inset_each(o, [0.0 if e else gap / 2 + bev for e in rim])
    f = lambda k: [cr * k if max(abs(x), abs(y)) > 1.999 else c * k for x, y in t]          # noqa: E731
    p.poly([(x, y, z) for x, y in t], slot, f(1.0))
    a, b = f(1.0), f(cb)
    for i in range(n):
        j = (i + 1) % n
        if not rim[i]:
            p.poly([(*q[i], z - 0.045), (*q[j], z - 0.045), (*t[j], z), (*t[i], z)], slot if edge is None else edge, [b[i], b[j], a[j] * 1.12, a[i] * 1.12])


def rimslabs(p, inn, mid, cc=(0.95, 0.80, 1.0, 0.86), cm=(0.9, 1.05, 0.82, 1.0), slot=STN, mslot=STND):
    """หินริมแผ่น: มุมสี่แผ่น + กลางขอบสี่แผ่น  inn = จุดในของแผ่นมุมต่อมุม  mid = ความลึกของแผ่นกลางขอบ (ซ้าย, ขวา)"""
    for k in range(4):
        with p.at(rz=90 * k):
            pr = inn[k]
            fslab(p, [(J0, 2), pr, (2, J0), (2, 2)], slot, cc[k])
            a, b = inn[(k + 1) % 4], inn[k]                                      # จุดในของมุมซ้าย (หมุน 90) และมุมขวา
            la, lb = (-a[1], a[0]), b
            d = mid[k]
            fslab(p, [(-J0, 2), la, lb, (J0, 2)], mslot, cm[k])


@piece
def floor_a():
    """แผ่นหินดำก้อนใหญ่สลับเล็ก ขอบมน น้ำขังในร่อง แผ่นกลางสลักคลื่นม้วนหนึ่งลูก มุมหนึ่งบิ่นเป็นแอ่งน้ำ"""
    p = Piece("floor_a", **FLOOR)
    under(p)
    I = [(0.78, 0.92), (0.96, 0.74), (0.70, 0.84), (0.88, 0.98)]
    rimslabs(p, I, None or [(1, 1)] * 4)
    C = []
    for k in range(4):
        x, y = I[k]
        t = math.radians(90 * k)
        C.append((x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)))
    fslab(p, C, STN, 0.90, cr=0.9)
    with floor(p):
        wave(p, 0.0, -0.30, 0.86, STND, -0.005, 1.15, 0.15)
        fill(p, [(0.90, -0.70), (1.50, -0.72), (1.34, -0.98), (1.08, -1.05), (0.93, -1.38), (0.72, -0.94)], CYH, (0.006, 0.021, 0.036), -0.004)
    return p


@piece
def floor_b():
    """วงเกล็ดหินรอบรูระบายน้ำสำริด แสงฟ้าเย็นลอดขึ้นมาจากข้างล่าง"""
    p = Piece("floor_b", light={"color": CYA, "z": 0.1, "range": 3.6}, **FLOOR)
    r = p.rng
    under(p)
    k_ = 0.86
    rimslabs(p, [(k_, k_)] * 4, [(1, 1)] * 4, (0.90, 0.98, 0.84, 1.0), (0.86, 0.98, 0.90, 1.04))
    with floor(p):
        n = 8
        for i in range(n):                                                        # เกล็ดหินแปดแผ่น
            a, h = 45 * i, 21.0
            P = lambda q, d: (q * math.cos(math.radians(a + d)), q * math.sin(math.radians(a + d)))          # noqa: E731,B023
            c = r.uniform(0.88, 1.08)
            fill(p, [P(0.45, -h * 0.9), P(0.84, -h), P(1.16 if i % 2 else 0.86, 0), P(0.84, h), P(0.45, h * 0.9)], STNL if i % 2 else STN, [c * 0.55, c * 0.8, c * 0.9, c * 0.8, c * 0.55], 0.012)
        ring(p, 0.29, 0.43, 6, BRONZE, -0.012, 0.9, c1=0.6)
        fill(p, circle(0, 0, 0.30, 6), CY, [0.35, 0.5, 0.62, 0.5, 0.35, 0.3], 0.030)
        fill(p, [(-0.035, -0.29), (0.035, -0.29), (0.035, 0.29), (-0.035, 0.29)], IRON, 0.8, -0.004)
    p.glow(0, 0, 0.35, L_CY, 1.4, 0.7)
    return p


@piece
def floor_c():
    """พื้นยุบ: แผ่นกลางแตกเป็นเสี่ยง ข้างใต้เตาเมืองยังแดงอยู่"""
    p = Piece("floor_c", light={"color": EMB, "z": 0.1, "range": 4.6}, **FLOOR)
    r = p.rng
    under(p)
    I = [(0.92, 0.80), (0.76, 0.98), (0.98, 0.86), (0.82, 0.76)]
    rimslabs(p, I, [(1, 1)] * 4, (0.9, 0.8, 0.95, 0.84), (0.8, 0.95, 0.86, 0.9))
    with floor(p):
        o = [(1.02 * math.cos(t) * k, 0.98 * math.sin(t) * k) for t, k in zip(np.linspace(0, 2 * math.pi, 9)[:-1] + 0.2, (1.0, 0.84, 1.02, 0.9, 1.0, 0.82, 1.04, 0.9))]
        for i in range(8):
            j = (i + 1) % 8
            fill(p, [o[i], o[j], (0.06, -0.04)], EMD, [0.10, 0.10, 0.95], 0.036)
        fill(p, [(-0.34, -0.10), (-0.02, -0.26), (0.30, -0.02), (0.10, 0.22), (-0.20, 0.16)], EM, [0.45, 0.8, 0.5, 0.75, 0.5], 0.030)
        for (x, z), R, m, a in (((0.60, 0.50), 0.36, 5, 0.3), ((-0.52, 0.56), 0.40, 5, 1.0), ((-0.62, -0.40), 0.34, 4, 0.2), ((0.36, -0.62), 0.40, 5, 2.0)):          # เศษหินเอียง
            c = r.uniform(0.85, 1.05)
            q = [(x + R * r.uniform(0.85, 1.1) * math.cos(a + 2 * math.pi * i / m), z + R * r.uniform(0.85, 1.1) * math.sin(a + 2 * math.pi * i / m)) for i in range(m)]
            p.poly([(u, 0.010 + 0.022 * (1 if (u * x + v * z) < (x * x + z * z) else -0.4), v) for u, v in ccw(q)], STN, [c * 0.65 if (u * x + v * z) < (x * x + z * z) else c for u, v in ccw(q)])
        fill(p, [(-0.10, 0.62), (0.20, 0.56), (0.24, 0.72), (-0.06, 0.78)], BRICK, 0.8, 0.012)
        fill(p, [(0.72, -0.16), (0.98, -0.10), (0.94, 0.06), (0.68, 0.0)], BRICKL, 0.7, 0.010)
        fill(p, [(-0.92, 0.02), (-0.68, -0.06), (-0.63, 0.10), (-0.87, 0.18)], BRICK, 0.9, 0.012)
    p.glow(0, 0, 0.35, L_EM, 1.6, 0.8)
    return p


# ================================================================ ผนัง 4 ม.: รอยต่อซ่อนกลางซี่โครงยักษ์ที่รัดกำแพง
H = 6.9                                                 # สันกำแพง (ใบบังสูงขึ้นไปอีก ~1 ม. ปลายซี่โครง ~1.5 ม.)
BY = 0.05                                               # ระนาบอิฐ
UX = 1.86
RZ = [(0.0, -0.345, 0.50), (0.44, -0.335, 0.46), (0.86, -0.250, 0.30), (1.95, -0.215, 0.235), (3.40, -0.235, 0.26), (5.60, -0.310, 0.33), (7.15, -0.345, 0.25)]
FOOT = [(-0.30, -0.06), (-0.30, 0.17), (-0.20, 0.25), (-0.20, 0.52), (-0.27, 0.58), (-0.27, 0.68), (BY, 0.76)]
FS = [STND, STNL, STN, STNL, STN, STNL]
CORN = [(BY, 3.44), (-0.10, 3.54), (-0.10, 4.20), (-0.17, 4.27), (-0.17, 4.40), (BY - 0.02, 4.50)]
CS = [STNL, STND, STNL, STN, STNL]
UP = [(BY - 0.02, 4.50), (0.0, 5.7), (-0.05, H)]
FADE = [(0, 1.0), (2.6, 1.0), (3.6, 0.80), (4.4, 0.48), (5.6, 0.18), (6.9, 0.055), (8.4, 0.02)]


def ribs(p, sides=(-1, 1), wob=0.10, tip=1.45, X=2.0, tz=None, clamps=(1.02,), e=0.045, slots=(BONED, BONE, BONE), low=1):
    """ซี่โครงยักษ์ครึ่งซีกที่ขอบซ้ายขวา หน้าแบนตรงรอยต่อ (ต่อกันสนิท) รัดด้วยปลอกสำริด ปลายแหลมโผล่พ้นกำแพง (~50 tris ต่อข้าง)"""
    q = p.rng
    tz = tz or RZ
    zt = tz[-1][0]
    for sg in sides:
        ph = q.uniform(0, 6)

        def sec(z, d=0.0):
            yf, R = (float(np.interp(z, [a[0] for a in tz], [a[k] for a in tz])) for k in (1, 2))
            u = z * 7.0 / zt
            R = R * (1 + wob * math.sin(u * 2.1 + ph) * (1 if 0.9 < u < 6 else 0)) + d
            return [(X - R, 0.10, z), (X - R * 0.70, yf * 0.60 - d, z), (X - R * 0.24, max(yf - d, -0.35), z), (X, max(yf - d, -0.35), z)]
        with p.at(mx=sg < 0):
            secs = [sec(z) for z, *_ in tz]
            n = len(secs)
            p.loft(secs[:low + 2], [BONED, BONED, BONED], closed=False, angle=44, c=[0.62] + [0.92] * low + [0.92])
            p.loft(secs[low + 1:], list(slots), closed=False, angle=44, c=[0.95] * (n - low - 1))
            if tip:
                spike(p, secs[-1], (X, -0.335, zt + tip), list(slots), ang=44)
            for z in clamps:                                                      # ปลอกสำริด
                a, b = sec(z - 0.10, e), sec(z + 0.10, e)
                p.loft([a, b, sec(z + 0.10, 0.0)], BRONZE, closed=False, angle=30, c=[0.75, 1.0, 0.7])


def plain_bay(p, cx):
    """ผนังเปล่า 1 ช่วง ใช้คำนวณแสงที่ขอบรอยต่อ"""
    with p.at(cx):
        p.profile(FOOT, [-2, 2], STN)
        p.rect(-UX, UX, 0.76, 3.44, BRICK, BY)
        p.profile(CORN, [-UX, UX], STN)
        p.profile(UP, [-UX, UX], BRICK)
        ribs(p, wob=0.0, tip=0)


WALL = dict(budget=450, amb=(0.50, 0.50, 0.54), aod=0.8, aok=0.92, fade=FADE, lock=(2.0, plain_bay))


def crown_(p, mer=((-0.88, 1.18, 1.05, None), (0.88, 1.18, 1.05, None)), skip=(), bn=7, mx=False):
    """ท่อนบนของกำแพงทุกแบบ: บัวหินสลักคลื่น อิฐ แล้วใบบังแหลม"""
    p.profile(CORN, [-UX, UX], CS, 0.95)
    crests(p, -1.76, 1.76, 3.585, 0.64, 4, STNL, -0.106, 0.92, mx, skip)
    p.profile(UP, [-UX, UX], BRICK, 0.9)
    bricks(p, -1.7, 1.7, 4.55, 5.75, bn, (BRICKL, BRICKD, BRICKL), 0.012, 0.52, 0.20, 0.016)
    for x, w, h, cut in mer:
        merlon(p, x, H - 0.22, w, h + 0.17, BRICK, STN, -0.12, 0.16, 1.0, cut)


def plinth(p, X=(-1.9, 0.0, 1.9), c=0.95):
    p.profile(FOOT, list(X), FS, c)


def around(p, o, box, slot, y, c=(0.95, 0.84), skip=()):
    """ผนังรอบช่องเปิด: ต่อเส้นช่อง o กับเส้นนอก box จุดต่อจุด"""
    for k in range(len(o) - 1):
        if k not in skip:
            fill(p, [box[k], box[k + 1], o[k + 1], o[k]], slot, c[k % 2], y)


def lamp(p, x, y, z, r, k=1.0):
    """ตะเกียงดินเผาไส้แดง (29 tris)"""
    p.lathe([(r * 0.55, 0.0), (r, r * 0.55), (r * 0.72, r * 0.80)], CLAY, 5, (x, y, z), caps=(False, True), angle=30, c=[0.7, 1.0, 0.5])
    tongue(p, x, y, z + r * 0.62, r * 0.42, r * 2.6, EM, 3, (r * 0.2, 0), (0.9 * k, 1.0 * k, 0.8 * k))
    tongue(p, x, y - r * 0.24, z + r * 0.62, r * 0.20, r * 1.4, EMH, 3, (0, 0), (0.9 * k, 1.0 * k, 0.8 * k))


@piece
def wall_a():
    """กำแพงเมืองอิฐ: ช่องตะเกียงเล็กยังมีไฟ ห่วงผูกเรือกับโซ่ห้อยลงพื้น สาหร่ายห้อยจากบัวคลื่น คราบระดับน้ำเก่า"""
    p = Piece("wall_a", light={"color": EMB, "x": -0.6, "y": -0.7, "z": 1.5, "range": 4.2}, **WALL)
    ribs(p)
    plinth(p)
    crown_(p, ((-0.88, 1.18, 1.05, None), (0.90, 1.18, 1.0, (4, 5))))
    cx = -0.62
    i_ = [(cx + x, z) for x, z in ((0.30, 1.18), (0.30, 1.86), (0.19, 2.10), (0.0, 2.36), (-0.19, 2.10), (-0.30, 1.86), (-0.30, 1.18))]
    o_ = inset(i_, -0.13)
    box = [(UX, 0.74), (UX, 2.2), (UX, 3.46), (cx, 3.46), (-UX, 3.46), (-UX, 2.2), (-UX, 0.74)]
    around(p, o_, box, BRICK, BY, (0.98, 0.88))
    fill(p, [box[0], o_[0], o_[-1], box[-1]], BRICK, 0.92, BY)
    ringframe(p, i_, o_, -0.07, 0.34, STN, STND, STNL, 1.0, BY, close=True)
    fill(p, i_, BRICKD, [0.9, 0.7, 0.5, 0.4, 0.5, 0.7, 0.9], 0.33)
    lamp(p, cx, 0.10, 1.18, 0.15)
    p.glow(cx, -0.10, 1.62, L_EM, 1.9, 1.5)
    p.glow(cx, 0.12, 1.55, L_EM, 0.8, 1.0)
    ok = lambda x, z: abs(x - cx) < 0.72 and 0.95 < z < 2.75 or 0.55 < x < 1.10          # noqa: E731
    bricks(p, -1.70, 1.70, 0.78, 3.42, 19, (BRICKL, BRICKD, BRICKL, BRICKD), BY, 0.44, 0.17, 0.016, avoid=ok, hole=GAP)
    # ห่วงผูกเรือกับโซ่
    fill(p, circle(0.82, 2.72, 0.21, 6), BRONZE, 0.9, BY - 0.06)
    flatchain(p, (0.82, -0.05, 2.74), (0.76, -0.18, 0.80), 7, 0.19, IRON, GAP, 0.0, 1.5)
    flatchain(p, (0.76, -0.29, 0.74), (0.52, -0.335, 0.10), 2, 0.19, IRON, GAP, 0.0, 1.3)
    for x, L, w, a in ((-1.44, -1.65, 0.22, 5), (0.26, -1.15, 0.20, -4), (1.40, -1.75, 0.22, 6)):
        kelp(p, x, -0.13, 3.50, L, w, WEEDL if a > 0 else WEED, 3, 0.07, a, 1.0, False, (0.05, 0.03))
    crack(p, [(1.66, 2.5), (1.34, 2.10), (1.46, 1.74), (1.18, 1.35)], 0.07, GAP, BY - 0.008)
    tideline(p, [(-1.72, 1.02), (-0.9, 0.98), (0.1, 1.04), (1.72, 1.0)], 0.05, BONED, BY - 0.012, 0.9)
    return p


BELL = ((1.0, 0.0), (1.0, 0.27), (1.20, 0.285), (0.80, 0.36), (0.80, 0.50), (0.96, 0.515), (0.52, 0.63), (0.17, 0.71), (0.0, 1.0))


def drowned(p, x, z, w, h, d, c, y, lit=()):
    """เงาหอทรงระฆังที่จมอยู่ข้างนอกหน้าต่าง (15 tris + 2 ต่อหน้าต่างที่ยังมีไฟ)  d = เอียง"""
    fill(p, [(x + w * a + d * b, z + h * b) for a, b in BELL] + [(x - w * a + d * b, z + h * b) for a, b in BELL[-2::-1]], ABY, c, y)
    for u, v in lit:
        a, b, k = x + u * w + d * v, z + v * h, w * 0.105
        fill(p, [(a - k, b), (a + k, b), (a + k, b + k * 3), (a - k, b + k * 3)], EM, 0.9, y - 0.01)


@piece
def wall_b():
    """หน้าต่างวงเดือน: กรอบหินเกล็ดคลื่น มองออกไปเป็นก้นแม่น้ำ แสงฟ้าลอดลงมาบนยอดหอที่จม ฝูงปลาว่ายผ่าน"""
    p = Piece("wall_b", light={"color": CYA, "x": 0.0, "y": -0.9, "z": 1.8, "range": 6}, **WALL)
    ribs(p)
    plinth(p)
    crown_(p, ((-0.88, 1.18, 1.0, (5, 6)), (0.88, 1.18, 1.08, None)), bn=4, mx=True)
    n, cz, R = 14, 2.12, 1.14
    A = [2 * math.pi * (k + 0.5) / n for k in range(n + 1)]
    C = lambda q, a: (q * math.cos(a), cz + q * math.sin(a))          # noqa: E731
    zt, zb = 3.46, 0.74
    box = [(UX, cz + 0.45), (UX, zt), (0.70, zt), (0, zt), (-0.70, zt), (-UX, zt), (-UX, cz + 0.45), (-UX, cz - 0.45), (-UX, zb), (-0.70, zb), (0, zb), (0.70, zb), (UX, zb), (UX, cz - 0.45), (UX, cz + 0.45)]
    around(p, [C(R + 0.20, a) for a in A], box, BRICK, BY, (0.95, 0.85))
    for k in range(n):                                                            # หินกรอบทีละก้อน เหลื่อมเหมือนเกล็ด
        a, b = A[k], A[k + 1]
        o = R + (0.36 if k % 2 else 0.27)
        yf = -0.20 if k % 2 else -0.14
        I0, I1, O0, O1 = C(R, a), C(R, b), C(o, a), C(o, b)
        s, c = (STNL, 0.92) if k % 2 else (STN, 1.05)
        p.poly([(O0[0], yf, O0[1]), (O1[0], yf, O1[1]), (I1[0], yf, I1[1]), (I0[0], yf, I0[1])], s, c)
        p.poly([(I0[0], yf, I0[1]), (I1[0], yf, I1[1]), (I1[0], 0.60, I1[1]), (I0[0], 0.60, I0[1])], STND, [1.0, 1.0, 0.45, 0.45])
        p.poly([(O1[0], yf, O1[1]), (O0[0], yf, O0[1]), (O0[0], BY, O0[1]), (O1[0], BY, O1[1])], STND, 0.9)
        if k % 2:                                                                 # ข้างก้อนที่นูนกว่า
            for (u, v), (x, z), g in ((I0, O0, 1), (I1, O1, -1)):
                q = [(u, yf, v), (x, yf, z), (x, BY, z), (u, BY, v)]
                p.poly(q[::-1] if g > 0 else q, STND, 0.9)
    # น้ำลึกหลังหน้าต่าง: สว่างด้านบนซ้าย มืดลงก้นแม่น้ำ
    f = (-0.22, cz + 0.62)
    dk = lambda a: (0.010, 0.050, 0.088) if math.sin(a) < -0.3 else (0.018, 0.110, 0.180) if math.sin(a) < 0.35 else (0.035, 0.200, 0.300)          # noqa: E731
    for k in range(0, n, 2):
        a, m, b = A[k], A[k + 1], A[(k + 2) % n] if k + 2 <= n else A[0]
        fill(p, [C(R + 0.12, a), C(R + 0.12, m), C(R + 0.12, b), f], CYH, [dk(a), dk(m), dk(b), (0.17, 0.62, 0.80)], 0.60)
    drowned(p, -0.55, cz - R, 0.22, 1.42, -0.10, 0.85, 0.585)
    drowned(p, 0.34, cz - R, 0.36, 1.92, 0.10, 0.42, 0.570, ((-0.42, 0.13), (0.36, 0.13), (0.0, 0.39)))
    for x, z, s in ((-0.34, 2.60, 1.1), (-0.10, 2.50, 0.85), (-0.16, 2.76, 0.75)):          # ฝูงปลา
        fill(p, [(x - 0.11 * s, z), (x + 0.02 * s, z - 0.045 * s), (x + 0.10 * s, z + 0.01 * s), (x + 0.02 * s, z + 0.045 * s)], ABY, 0.35, 0.56)
    for x, L, w, a, y in ((-0.64, 0.85, 0.19, 10, 0.18), (-0.36, 0.50, 0.16, -10, 0.05), (0.70, 0.90, 0.20, -6, 0.20)):
        kelp(p, x, y, cz - R + 0.10 + abs(x) * 0.28, L, w, WEED, 3, 0.10, a, 0.9, False, (0.06, 0))
    bricks(p, -1.70, 1.70, 0.78, 3.42, 4, (BRICKL, BRICKD, BRICKL), BY, 0.36, 0.17, 0.016, avoid=lambda x, z: math.hypot(x, z - cz) < 1.66)
    p.glow(0, 0.28, 2.35, L_CY, 2.2, 1.3)
    p.glow(0, -0.55, 1.4, L_CY, 2.4, 0.7)
    return p


@piece
def wall_c():
    """ประตูน้ำที่ถูกล่ามโซ่ไขว้: บานไม้หนาในกรอบหิน แป้นกุญแจสำริดลายคลื่น แสงน้ำรั่วลอดใต้บาน"""
    p = Piece("wall_c", light={"color": CYA, "x": 0.0, "y": -0.8, "z": 0.4, "range": 4.6}, **WALL)
    ribs(p)
    p.profile(FOOT, [-1.9, -1.30], FS, 0.95)
    p.profile(FOOT, [1.30, 1.9], FS, 0.95)
    crown_(p, ((-0.88, 1.18, 1.05, None), (0.88, 1.18, 0.95, (4, 5, 6))), bn=3)
    w, t = 1.12, 2.62
    for sg in (-1, 1):                                                            # เสากรอบหิน
        with p.at(mx=sg < 0):
            p.box(w, w + 0.30, -0.28, 0.34, 0.0, t + 0.10, STN, "bdt", 1.0, 0.7, l=STND)
            p.rect(w + 0.18, UX, 0.7, t + 0.2, BRICK, BY, 0.9)
    p.box(-w - 0.42, w + 0.42, -0.33, 0.2, t, t + 0.42, STNL, "b", 0.95, 0.75, d=STND)
    p.rect(-UX, UX, t + 0.2, 3.46, BRICK, BY, 0.85)
    crests(p, -w - 0.26, w + 0.26, t + 0.045, 0.38, 3, STND, -0.336, 1.1, True)
    W5 = (-w, -0.70, -0.24, 0.26, 0.68, w)
    for i, (a, b) in enumerate(zip(W5, W5[1:])):                                  # กระดานบาน
        lo = (0.20, 0.13, 0.17, 0.12, 0.24)[i]
        c = (0.95, 0.75, 1.05, 0.82, 0.98)[i]
        p.poly([(a + 0.02, 0.20 + 0.02 * (i % 2), lo), (b - 0.02, 0.20 + 0.02 * (i % 2), lo + 0.03), (b - 0.02, 0.20 + 0.02 * (i % 2), t), (a + 0.02, 0.20 + 0.02 * (i % 2), t)], WOOD if i % 2 else WOODL, [c * 0.7, c * 0.7, c, c])
    p.rect(-w, w, 0.0, t, GAP, 0.26, 1.0)
    p.poly([(-w - 0.02, -0.05, -0.062), (w + 0.02, -0.05, -0.062), (w + 0.02, 0.28, 0.003), (-w - 0.02, 0.28, 0.003)], STND, 0.35)          # ลาดมุดใต้ร่องพื้น
    p.rect(-w, w, 0.0, 0.22, CYH, 0.25, [(0.10, 0.42, 0.62)] * 2 + [(0.03, 0.16, 0.26)] * 2)
    fill_ = [(-w, 0.24), (w, 0.24), (0.80, -0.42), (0.30, -0.62), (-0.35, -0.50), (-0.88, -0.30)]
    p.poly([(x, y, 0.006) for x, y in ccw(fill_)], CYH, [(0.03, 0.15, 0.24) if y < 0.2 else (0.08, 0.36, 0.54) for x, y in ccw(fill_)])
    for z in (0.62, 2.10):                                                        # แถบเหล็กรัดบาน
        p.box(-w, w, 0.12, 0.2, z, z + 0.17, IRON, "blr", 1.1)
    for sg in (-1, 1):                                                            # โซ่ไขว้
        flatchain(p, (sg * (w + 0.10), -0.30, 2.58), (0.0, -0.09, 1.42), 6, 0.22, IRON, GAP, 0.05, 1.5)
        flatchain(p, (sg * (w + 0.10), -0.30, 0.36), (0.0, -0.09, 1.30), 4, 0.24, IRON, GAP, 0.04, 1.5)
    with p.at(0, -0.06, 1.36):                                                    # แป้นกุญแจสำริด
        p.lathe([(0.40, 0.0), (0.42, 0.06), (0.31, 0.12)], BRONZE, 8, axis=(0, -1, 0), caps=(False, True), angle=30, c=[0.7, 0.9, 1.05], fslots=[BRONZE, VERD])
        crest(p, 0.0, -0.14, 0.29, EMD, -0.13, 0.8)
    p.glow(0, -0.25, 0.16, L_CY, 1.6, 1.1)
    p.glow(0, -0.7, 1.4, L_CY, 1.7, 0.35)
    return p


@piece
def corner():
    """ป้อมมุมแปดเหลี่ยม: ฐานหินดำ ตัวอิฐ คาดบัวคลื่น แล้วครอบด้วยยอดระฆังปล้องเรียวเหมือนหอที่จมน้ำ โซ่รัดรอบเอว"""
    p = Piece("corner", budget=300, amb=WALL["amb"], aod=0.8, aok=0.92, fade=[(0, 1.0), (2.6, 1.0), (3.6, 0.80), (4.4, 0.48), (5.6, 0.18), (6.9, 0.055), (10.0, 0.02)])
    pr = [(0.90, 0.0, STND), (0.90, 0.17, STNL), (0.82, 0.25, STN), (0.82, 0.55, STNL), (0.88, 0.68, STNL), (0.70, 0.78, BRICK), (0.68, 3.44, STNL), (0.82, 3.56, STND), (0.82, 4.20, STNL), (0.90, 4.40, STNL), (0.70, 4.52, BRICK), (0.70, 6.75, STN), (0.94, 7.0, STN), (0.80, 7.2, BRICKD), (0.66, 7.9, BRICKD), (0.26, 8.40, STN), (0.0, 10.0, None)]
    p.lathe([(a, b) for a, b, _ in pr], STN, 8, caps=(False, False), angle=20, ph=22.5, fslots=[s for *_, s in pr[:-1]], c=[0.7] + [0.95] * (len(pr) - 1))
    for k in range(4):
        with p.at(rz=90 * k + 45):
            crest(p, 0.0, 3.62, 0.50, STNL, -0.768, 0.9)
    return p


# ================================================================ เสากลางห้อง
PILLAR = dict(budget=500, amb=(0.50, 0.50, 0.54), aod=0.8, aok=0.9, fade=FADE)


@piece
def pillar_a():
    """เสากระดูกสันหลังยักษ์ ข้อบิดทีละนิดเหมือนยังดิ้นอยู่ รัดปลอกสำริด หัวเสาเป็นอ่างไฟใหญ่"""
    p = Piece("pillar_a", r=1.0, light={"color": EMB, "z": 3.6, "range": 10}, **PILLAR)
    p.lathe([(1.02, 0.0), (1.02, 0.24), (0.80, 0.56)], STN, 8, caps=(False, True), angle=20, ph=22.5, fslots=[STND, STNL], c=[0.7, 1.0, 0.9])
    z = 0.66
    for i, (r, h, sp) in enumerate(((0.62, 0.86, -96), (0.57, 0.84, -62), (0.55, 0.82, -30), (0.56, 0.80, 4))):
        with p.at((0.0, 0.05, 0.03, -0.03)[i], (0, -0.02, 0.03, 0.0)[i], 0, ry=(1.5, -2, -2.5, 1)[i]):
            vertebra(p, z, r, h, BONE, BONED, sp, 6, (0.80, 0.86, 0.92, 0.92)[i], 0.10, ((0, 0.86, 0.62), (122, 0.62, 0.22), (238, 0.62, 0.22)))
        z += h + 0.10
    p.lathe([(0.66, z - 0.12), (0.50, z + 0.08)], BRONZE, 6, caps=(True, False), angle=30, c=0.9)
    bowlfire(p, 0, 0, z + 0.04, 0.82, IRON, FIRE, 1.0, 6, small=2, h=1.85, rim=BRONZE, curl=0.28)
    p.glow(0, 0, z + 1.3, L_EM, 3.6, 1.3)
    for a in (45, 165, 285):
        t = math.radians(a)
        p.glow(1.25 * math.cos(t), 1.25 * math.sin(t), z - 0.35, L_EM, 2.4, 0.55)
    return p


@piece
def pillar_b():
    """ยอดหอระฆังจมเอียง: ฐานซ้อนชั้น องค์ระฆังร้าวจนแสงฟ้าในโพรงลอดออกมา ปล้องยอดหัก สาหร่ายห้อยทุกบัว"""
    p = Piece("pillar_b", r=1.05, light={"color": CYA, "y": -0.6, "z": 1.8, "range": 6.5}, **PILLAR)
    pr = [(1.10, -0.2, STND), (1.10, 0.22, STNL), (0.96, 0.32, STN), (0.96, 0.74, STNL), (1.04, 0.86, STNL), (0.84, 0.98, BRICK), (0.80, 1.42, STNL), (0.90, 1.56, STN), (0.76, 1.72, STN), (0.70, 2.30, STN), (0.60, 2.92, STN), (0.44, 3.28, STNL),
          (0.24, 3.44, BRICK), (0.32, 3.50, BRICK), (0.32, 3.80, STNL), (0.24, 3.90, STN), (0.29, 4.12, STN), (0.17, 4.42, STN), (0.21, 4.58, STND), (0.05, 5.7, None)]
    with p.at(0.0, 0, 0, ry=6.5, rx=-2.5):
        p.lathe([(a, b) for a, b, _ in pr], STN, 8, caps=(False, False), angle=22, ph=22.5, fslots=[s for *_, s in pr[:-1]], c=0.95)
        fa = lambda z: -float(np.interp(z, [1.72, 2.30, 2.92, 3.28], [0.76, 0.70, 0.60, 0.44])) * 0.924 - 0.012          # noqa: E731

        def fissure(pts, w, slot, dy, c, tp):                                     # รอยแยกแนบผิวระฆัง
            P = np.asarray(pts, float)
            T = tangents(P)
            for (a0, t0, k0), (a1, t1, k1), u in zip(zip(P, T, tp), zip(P[1:], T[1:], tp[1:]), c):
                q = []
                for a_, t_, k_, sg in ((a0, t0, k0, 1), (a1, t1, k1, 1), (a1, t1, k1, -1), (a0, t0, k0, -1)):
                    x, z = a_[0] + t_[1] * w * k_ * 0.5 * sg, a_[1] - t_[0] * w * k_ * 0.5 * sg
                    if not q or math.hypot(q[-1][0] - x, q[-1][2] - z) > 1e-5:
                        q.append((x, fa(z) + dy, z))
                if math.hypot(q[0][0] - q[-1][0], q[0][2] - q[-1][2]) < 1e-5:
                    q.pop()
                p.poly(q, slot, u)
        for a, sx in ((0, 1), (130, -1), (250, 1)):                               # รอยร้าวเรืองแสง
            with p.at(rz=a):
                A_ = [(sx * x, z) for x, z in ((0.10, 1.74), (-0.03, 2.02), (0.09, 2.28), (-0.05, 2.58), (0.04, 2.95))]
                fissure(A_, 0.20, GAP, 0.004, (1, 1, 1, 1), (0.5, 0.9, 1.0, 0.8, 0.0))
                fissure(A_, 0.10, CY, -0.004, (0.55, 0.95, 0.9, 0.55), (0.3, 0.9, 1.0, 0.7, 0.0))
                fissure([(sx * 0.07, 2.26), (sx * 0.20, 2.40), (sx * 0.16, 2.60)], 0.07, CY, -0.006, (0.75, 0.4), (0.9, 0.7, 0.0))
                p.glow(0, -1.15, 2.3, L_CY, 1.7, 0.9)
        for a, z, R, L, w in ((20, 0.86, 1.02, -0.75, 0.24), (75, 1.56, 0.90, -0.95, 0.22), (150, 0.86, 1.02, -0.62, 0.20), (205, 1.56, 0.90, -1.10, 0.24), (290, 1.56, 0.90, -0.85, 0.20), (330, 3.42, 0.42, -0.95, 0.16), (100, 3.42, 0.42, -0.70, 0.15)):
            with p.at(rz=a):
                kelp(p, 0, -R - 0.02, z + 0.03, L, w, WEED if a % 2 else WEEDL, 3, 0.07, 0, 1.0, False, (0.03, -0.05))
    for a, d, r in ((62, 1.12, 0.26), (190, 1.10, 0.22), (318, 1.12, 0.18)):      # เศษอิฐ
        t = math.radians(a)
        chunk(p, d * math.cos(t), d * math.sin(t), 0, r, r * 1.1, BRICK if a != 190 else STN, 5)
    return p


# ================================================================ ของวาง
PROP = dict(budget=350, amb=(0.56, 0.56, 0.60), aod=0.6, aok=0.9)


def leaffloat(p, r, seg=8, flame=True, c=1.0, fl=(BONEL, SILK)):
    """กระทงใบตอง: ก้านกล้วยเป็นแท่น กลีบใบพับแหลมรอบขอบ ดอกไม้ เทียนหนึ่งเล่ม ฐานที่ z = 0 (~95 tris)"""
    q = p.rng
    p.lathe([(r * 0.80, 0.0), (r * 0.92, r * 0.34)], WEED, seg, caps=(False, True), angle=30, c=[0.5 * c, 0.65 * c])
    for i in range(seg):                                                          # กลีบใบตองพับ ชี้ขึ้นบานออก
        a = 2 * math.pi * (i + 0.5) / seg
        u, v = math.cos(a), math.sin(a)
        leaf(p, (r * 0.84 * u, r * 0.84 * v, r * 0.06), (u * 0.62, v * 0.62, 0.80), r * q.uniform(0.74, 0.86), r * 0.70, WEEDL, up=(-u, -v, 0.3), fold=-0.16, c=1.05 * c if i % 2 else 0.85 * c, two=True, slot2=WEED)
    for i, (d, a) in enumerate(((0.46, 40), (0.50, 170), (0.44, 285))):            # ดอกไม้
        t = math.radians(a)
        s = fl[i % len(fl)]
        x, y = r * d * math.cos(t), r * d * math.sin(t)
        for k in range(3):
            leaf(p, (x, y, r * 0.36), (math.cos(t + 2.1 * k), math.sin(t + 2.1 * k), 0.75), r * 0.34, r * 0.26, s, up=(0, 0, 1), fold=0.1, c=1.0 * c, two=False)
    if flame:
        p.cyl((0, 0, r * 0.34), (0, 0, r * 0.86), r * 0.085, BONEL, 4, caps=(False, True), c=[0.6, 1.1])
        p.lathe([(0, r * 0.86), (r * 0.105, r * 1.02), (0, r * 1.40)], CND, 4, caps=(False, False), angle=10, c=[0.8, 1.0, 1.0])
        p.glow(0, 0, r * 1.25, (1.0, 0.50, 0.18), r * 3.0, 1.2)


@piece
def prop_a():
    """กองกระทงที่แม่น้ำพัดมารวมกันบนแพไม้ผุ เทียนยังไม่ดับทั้งที่อยู่ใต้น้ำ"""
    p = Piece("prop_a", r=0.72, h=0.95, breakable=True, light={"color": "#ff9a40", "z": 0.9, "range": 4.2}, **PROP)
    for i, (y, a, x0, x1) in enumerate(((-0.42, -3, -0.78, 0.66), (0.0, 2, -0.70, 0.80), (0.42, -1, -0.80, 0.62))):          # แพ
        with p.at(0, y, 0, rz=a):
            p.box(x0, x1, -0.17, 0.17, 0.0, 0.15 + 0.02 * (i % 2), (WOOD, WOODL, WOOD)[i], "d", 0.95, 0.6)
    p.box(-0.50, -0.38, -0.62, 0.62, 0.16, 0.24, WOODD, "db", 1.2)
    with p.at(0.02, 0.10, 0.17):
        leaffloat(p, 0.44, 8)
    with p.at(0.52, -0.42, 0.13, ry=9, rx=7):
        leaffloat(p, 0.29, 6)
    with p.at(-0.62, -0.50, 0.0, ry=-6, rx=10):
        leaffloat(p, 0.30, 6, fl=(SILK, BONEL))
    return p


def ribbon(p, x, y, z, L, w, slot, az, n=3, sway=0.10, out=(0.0, 0.0), c=1.0):
    """ชายผ้าไหมผูกหัวเรือ เปื่อยปลายแหลม (4n - 2 tris สองด้าน)"""
    kelp(p, x, y, z, -L, w, slot, n, sway, az, c, True, out, tipc=0.85)


@piece
def prop_b():
    """หัวเรือหางยาวหักครึ่งลำ ปักเชิดจากพื้น ผ้าไหมที่ผูกหัวเรือยังพลิ้วอยู่ในน้ำ กงเรือโผล่เหมือนซี่โครง"""
    p = Piece("prop_b", box=[1.25, 0.55], h=2.45, **PROP)
    with p.at(-0.50, 0.0, 0.36, rx=9, ry=-5, rz=-4, s=0.88):
        hull(p, 2.1, 1.05, 0.50, (WOODD, WOODL, WOOD), 5, bow=2.5, half=True, rake=0.75, c=1.0, skip=((0, 1), (0, 3), (1, 1)), iskip=((0, 0),))
        # หัวเรือ: โขนไม้งอนขึ้น
        limb(p, [(1.36, 0.0, 1.02), (1.62, 0.0, 1.50), (1.70, 0.0, 1.92)], [0.10, 0.085, 0.06], [WOODL, WOOD, WOODD, WOOD], 4, None, 0, ang=25, tip=(1.62, 0.0, 2.32), ph=45)
        for x, w, zt in ((-1.02, 0.42, 0.10), (-0.52, 0.40, 0.06)):               # กงเรือ
            for sg in (-1, 1):
                p.tube([(x, 0.0, -0.40), (x, sg * w * 0.95, -0.12), (x + 0.02, sg * w * 1.12, zt + 0.22)], [0.05, 0.05, 0.035], WOODL, 3, c=1.0)
        for (x, y, z), L, w, s, a, o in (((1.48, 0.07, 1.34), 1.15, 0.20, SILK, 60, (-0.16, 0.22)), ((1.50, -0.09, 1.38), 1.35, 0.22, SILK, 100, (-0.10, -0.26)), ((1.44, -0.03, 1.28), 0.95, 0.18, ROPE, 20, (0.18, -0.14)), ((1.46, 0.05, 1.30), 1.25, 0.18, SILKD, 140, (0.12, 0.10))):
            ribbon(p, x, y, z, L, w, s, a, 3, 0.13, o, 1.05)
        p.lathe([(0.15, 0), (0.17, 0.08), (0.13, 0.18)], SILK, 5, (1.42, 0, 1.18), (0.42, 0, 0.9), caps=(False, False), angle=30, c=1.1)
    for x, y, a, L in ((-1.16, -0.32, 200, 0.62), (-1.05, 0.30, 165, 0.50)):      # กระดานหัก
        t = math.radians(a)
        p.poly([(x + 0.4, y - 0.09, 0.22), (x + 0.4, y + 0.09, 0.22), (x + L * math.cos(t), y + 0.05 + L * math.sin(t), 0.02), (x + L * math.cos(t) * 0.8, y - 0.07 + L * math.sin(t), 0.05)], WOODL, 0.9, True)
    chunk(p, 0.55, -0.42, 0, 0.30, 0.18, STND, 5)
    chunk(p, -0.35, 0.50, 0, 0.36, 0.20, STND, 5)
    kelp(p, 0.72, -0.40, 0.0, 0.85, 0.20, WEEDL, 3, 0.10, 20, 1.0, True)
    kelp(p, 0.90, -0.28, 0.0, 0.55, 0.17, WEED, 3, 0.08, -30, 1.0, True)
    return p


@piece
def prop_c():
    """โอ่งน้ำใบใหญ่คาดลายคลื่น ใบหนึ่งแตกอ้า น้ำเรืองฟ้าหกออกมาเป็นแอ่ง"""
    p = Piece("prop_c", r=0.88, h=1.35, breakable=True, light={"color": CYA, "x": 0.45, "y": -0.5, "z": 0.5, "range": 4}, **PROP)
    PR = [(0.44, 0.0), (0.86, 0.34), (1.0, 0.66), (0.94, 0.90), (0.62, 1.14), (0.60, 1.24)]
    with p.at(-0.34, 0.22, 0.0, rz=10):
        k = 0.60
        p.lathe([(a * k, b * k * 1.62) for a, b in PR], CLAY, 8, caps=(False, False), angle=40, fslots=[CLAY, CLAY, BRICKL, CLAY, BRICKL], c=[0.6, 0.9, 1.0, 1.0, 0.9, 1.1])
        p.lathe([(0.35, 1.18), (0.0, 1.14)], CY, 8, caps=(False, False), c=[0.25, 0.7])
        for i in range(3):                                                        # ลายคลื่นบนไหล่
            with p.at(rz=-22.5 + 45 * (i - 1)):
                crest(p, 0.0, 0.50, 0.30, BONED, -0.575, 1.1)
        p.glow(0, 0, 1.45, L_CY, 1.0, 1.0)
    with p.at(0.46, -0.34, 0.30, rx=0, ry=74, rz=-52):                             # ใบแตก นอนตะแคง
        k = 0.47
        p.lathe([(a * k, (b - 0.6) * k * 1.62) for a, b in PR], CLAY, 8, caps=(True, False), angle=40, fslots=[CLAY, BRICKL, CLAY, CLAY, BRICKL], c=[0.7, 0.9, 1.0, 1.0, 0.9, 1.1])
        p.lathe([(0.285, 0.44), (0.0, 0.36)], GAP, 8, caps=(False, False), c=1.0)
    fill_ = [(0.62, -0.62), (0.95, -0.50), (1.14, -0.72), (1.02, -1.02), (0.66, -1.10), (0.34, -0.94), (0.40, -0.72)]
    p.poly([(x - 0.12, y + 0.10, 0.008) for x, y in ccw(fill_)], CY, [0.28, 0.18, 0.14, 0.12, 0.14, 0.18, 0.30])
    with p.at(0.52, 0.52, 0.0, rx=-7, ry=5):                                       # ใบเล็กปิดฝาไม้
        k = 0.36
        p.lathe([(a * k, b * k * 1.62) for a, b in PR[:-1]], BRICKL, 7, caps=(False, True), angle=40, c=[0.6, 0.9, 1.0, 1.0, 0.8])
        p.lathe([(0.26, 0.655), (0.26, 0.72)], WOODL, 7, caps=(False, True), angle=30, c=1.0)
    for x, y, a in ((0.05, -0.62, 20), (-0.55, -0.55, 80), (0.90, 0.02, 140)):
        fallen(p, x, y, a, 0.22, 0.16, CLAY, 0.02, 1.0)
    kelp(p, -0.86, -0.02, 0.0, 0.8, 0.18, WEED, 3, 0.09, 30, 1.0, True)
    p.glow(0.70, -0.62, 0.35, L_CY, 1.2, 0.9)
    return p


@piece
def prop_d():
    """ฆ้องทองเหลืองใบใหญ่แขวนในกรอบไม้หัวงอน หน้าฆ้องบุบร้าว ผ้าแดงเปื่อยผูกหัวคาน"""
    p = Piece("prop_d", box=[1.05, 0.36], h=2.3, light={"color": EMB, "y": -0.5, "z": 1.1, "range": 3.4}, **PROP)
    for sg in (-1, 1):
        with p.at(mx=sg < 0):
            p.box(0.80, 0.96, -0.09, 0.09, 0.10, 1.98, WOOD, "db", 1.0, 0.7, l=WOODD)
            p.box(0.70, 1.06, -0.36, 0.36, 0.0, 0.16, WOODD, "d", 1.1, 0.7)
            for y in (-1, 1):
                p.poly([(0.88, y * 0.30, 0.14), (0.88, y * 0.08, 0.70), (0.88, y * 0.08, 0.14)], WOODD, 0.9, True)
            ribbon(p, 0.88, -0.13, 1.96, (0.95, 0.72)[sg > 0], 0.17, SILK, 10, 3, 0.05, (0.03, -0.03))
    limb(p, [(-0.98, 0, 2.04), (-0.5, 0, 1.98), (0.5, 0, 1.98), (0.98, 0, 2.04)], [0.10, 0.12, 0.12, 0.10], [WOODL, WOOD, WOODD, WOOD], 4, None, 0, ang=25, tip=(1.34, 0, 2.36), ph=45)
    limb(p, [(-0.94, 0, 2.036), (-0.98, 0, 2.04)], [0.10, 0.10], [WOODL, WOOD, WOODD, WOOD], 4, None, 0, ang=25, tip=(-1.34, 0, 2.36), ph=45)
    with p.at(0.0, 0.0, 1.08, rz=-5, ry=2):
        p.lathe([(0.60, -0.12), (0.64, 0.02), (0.44, 0.05), (0.40, 0.09), (0.17, 0.10), (0.13, 0.19)], BRONZE, 12, axis=(0, -1, 0), caps=(True, True), angle=30, c=[0.6, 1.05, 0.95, 0.85, 0.8, 1.1])
        crack(p, [(-0.62, 0.10), (-0.46, 0.16), (-0.40, 0.04), (-0.24, 0.10)], 0.055, GAP, -0.108)
        ring(p, 0.245, 0.285, 12, EMD, -0.106, 0.55)
        for x in (-0.36, 0.36):
            p.tube([(x, 0.03, 0.48), (x * 1.05, 0.03, 0.90)], 0.022, ROPE, 3)
    p.glow(0, -0.75, 1.1, L_EM, 1.7, 0.7)
    with p.at(-1.02, -0.16, 0.62, ry=12):                                          # ไม้ตีพิงเสา
        p.cyl((0, 0, -0.45), (0, 0, 0.45), 0.028, WOODL, 4, c=1.0)
        p.lathe([(0.06, 0.40), (0.11, 0.48), (0.10, 0.60), (0.05, 0.66)], SILK, 5, caps=(False, True), angle=30)
    kelp(p, 0.62, 0.10, 2.0, -0.85, 0.17, WEED, 3, 0.07, 0, 1.0, True)
    return p


@piece
def prop_e():
    """สมอเหล็กสี่ง่ามพิงเสาผูกเรือ โซ่พันเสาแล้วทอดลงพื้น"""
    p = Piece("prop_e", r=0.82, h=2.05, **PROP)
    limb(p, [(-0.30, 0.20, 0.0), (-0.32, 0.22, 0.7), (-0.29, 0.20, 1.3), (-0.34, 0.24, 1.72)], [0.24, 0.21, 0.20, 0.215], [WOODL, WOOD, WOOD, WOODD, WOOD], 5, None, 25, caps=(None, WOODL), ang=25, c=[0.7, 0.95, 1.0, 1.1])
    p.lathe([(0.24, 1.24), (0.27, 1.32), (0.25, 1.46), (0.21, 1.52)], ROPE, 6, (-0.30, 0.21, 0), caps=(False, False), angle=30, c=[0.7, 1, 1, 0.9])
    # สมอ: ก้านเอน ง่ามโค้ง
    with p.at(0.26, -0.14, 0.16, ry=-19, rx=-7, rz=24):
        limb(p, [(0, 0, 0.0), (0, 0, 0.9), (0, 0, 1.62)], [0.11, 0.075, 0.06], IRON, 4, None, 0, caps=(None, IRON), ang=30, c=[0.9, 1.1, 1.2], ph=45)
        for a in (0, 180):                                                        # ง่ามใหญ่สองข้าง ปลายเป็นใบพลั่ว
            with p.at(rz=a):
                limb(p, [(0, 0, 0.02), (0.34, 0, 0.02), (0.60, 0, 0.24), (0.70, 0, 0.50)], [0.11, 0.09, 0.065, 0.04], IRON, 4, None, 0, ang=30, c=[0.9, 1.1, 1.2, 1.2], ph=45, tip=(0.72, 0, 0.72))
                f = [(0.60, 0.0, 0.20), (0.66, 0.20, 0.38), (0.72, 0.0, 0.74), (0.66, -0.20, 0.38)]
                p.poly([f[0], f[1], f[2]], IRON, 1.2, True)
                p.poly([f[0], f[2], f[3]], IRON, 1.45, True)
        limb(p, [(0, -0.44, 1.36), (0, 0.44, 1.36)], [0.055, 0.055], [WOODL, WOOD, WOODD, WOOD], 4, None, 0, caps=(WOODL, WOODL), ang=30, ph=45)
        p.tube([(0.13 * math.cos(t), 0.0, 1.74 + 0.13 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]], 0.028, IRON, 3, closed=True, c=1.2)
    chain(p, (-0.24, 0.02, 1.40), (-0.58, -0.42, 0.07), 7, 0.065, IRON, 0.12, 1.3)
    chain(p, (-0.56, -0.42, 0.06), (0.10, -0.70, 0.06), 4, 0.065, IRON, 0.0, 1.2)
    chunk(p, 0.34, 0.12, 0, 0.44, 0.15, STND, 6)
    return p


@piece
def prop_f():
    """กอปะการังเรืองแสงเย็น แตกกิ่งจากหินดำ ปลายกิ่งสว่างเหมือนกลั้นหายใจ"""
    p = Piece("prop_f", r=0.68, h=1.85, light={"color": CYA, "z": 1.2, "range": 6}, **PROP)
    q = p.rng
    chunk(p, 0.0, 0.0, 0, 0.62, 0.30, STN, 7, c=(0.6, 0.95))
    chunk(p, 0.42, -0.36, 0, 0.30, 0.20, STND, 5)

    def branch(b, d, L, r, lv, c0):
        b, d = V(b), unit(d)
        m = b + d * L * 0.5 + V([q.uniform(-1, 1), q.uniform(-1, 1), 0]) * L * 0.10
        t = b + unit(d + V([0, 0, 0.25])) * L
        c1 = min(1.0, c0 + (0.32 if lv else 0.12))
        if lv < 2:
            limb(p, [tuple(b), tuple(m), tuple(t)], [r, r * 0.80, r * 0.66], CYD if lv == 0 else CY, 4 if lv == 0 else 3, None, 20, ang=15, c=[c0 * 0.4, c0, c1 * 1.5] if lv == 0 else [c0 * 0.7, c0, c1])
            n = 3 if lv == 0 else 2
            for k in range(n):
                a = 2 * math.pi * (k + q.uniform(-0.2, 0.2)) / n + lv * 1.3 + b[0]
                s = 0.62 if lv == 0 else 0.55
                branch(t - (t - m) * 0.12, d * 1.0 + V([math.cos(a) * s, math.sin(a) * s, 0.12]), L * q.uniform(0.62, 0.80), r * 0.62, lv + 1, c1)
        else:
            tooth(p, b, d, L * 1.15, r * 1.1, CY, 3, (0, 0, L * 0.15), (c0 * 0.9, 1.0, 1.1), 1)
    for b, d, L, r, c0 in (((-0.10, 0.06, 0.22), (-0.30, 0.12, 1), 0.66, 0.085, 0.10), ((0.20, -0.04, 0.22), (0.45, -0.10, 1), 0.52, 0.075, 0.08), ((-0.02, -0.22, 0.20), (-0.12, -0.60, 0.9), 0.40, 0.062, 0.08)):
        branch(b, d, L, r, 0, c0)
    for x, y, r, c in ((-0.34, -0.36, 0.10, 0.8), (0.52, 0.10, 0.08, 0.6)):          # ตุ่มไข่มุก
        orb(p, x, y, 0.10 + r * 0.7, r, CY, 5, (0.15, 0.5 * c, c, 0.8 * c))
    p.glow(0, 0, 1.0, L_CY, 1.6, 1.1)
    p.glow(0, -0.7, 0.6, L_CY, 1.3, 0.6)
    return p


def gfloat(p, x, y, z, r, seg=6, k=1.0, net=2, rz=0.0, tilt=0.0, slot=CY, rope=ROPE):
    """ทุ่นแก้ว: ข้างในขังแสงเย็น เชือกตาข่ายรัดสองทาง (6*seg + 2 + 12*net tris)"""
    with p.at(x, y, z, rz=rz, ry=tilt):
        orb(p, 0, 0, 0, r, slot, seg, (0.05 * k, 0.16 * k, 0.60 * k, 0.42 * k))
        for i in range(net):                                                      # เชือกคาดเป็นวงรอบ
            with p.at(rz=90 * i + 30):
                n = 6
                n = 8
                P = [(r * 1.07 * math.cos(math.radians(45 * j)), r * 1.07 * math.sin(math.radians(45 * j))) for j in range(n)]
                w = r * 0.05
                for j in range(n):
                    a, b = P[j], P[(j + 1) % n]
                    p.poly([(a[0], -w, a[1]), (a[0], w, a[1]), (b[0], w, b[1]), (b[0], -w, b[1])], rope, 0.9)
        p.poly([(-r * 0.34, -r * 0.94, r * 0.42), (-r * 0.12, -r * 1.0, r * 0.38), (-r * 0.30, -r * 0.84, r * 0.66)], CYH, 0.9 * k)


@piece
def prop_g():
    """ทุ่นแก้วเก่ากองในตาข่าย แต่ละลูกยังขังแสงเย็นไว้ข้างใน"""
    p = Piece("prop_g", r=0.72, h=1.05, breakable=True, light={"color": CYA, "z": 0.7, "range": 5}, **PROP)
    for x, y, z, r, k, a, t in ((-0.30, -0.14, 0.35, 0.35, 1.0, 20, 14), (0.36, -0.24, 0.29, 0.29, 0.8, 70, -20), (0.14, 0.36, 0.32, 0.32, 0.6, 130, 10), (0.04, 0.0, 0.80, 0.27, 0.95, 50, 24)):
        gfloat(p, x, y, z, r, 7, k, 2 if k > 0.7 else 1, a, t)
    P = [(0.70 * math.cos(t) * k, 0.62 * math.sin(t) * k, 0.035) for t, k in zip(np.linspace(0.3, 2 * math.pi + 0.1, 9), (1.0, 1.08, 0.96, 1.06, 1.0, 1.1, 0.96, 1.05, 0.9))]
    p.tube(P, 0.035, ROPE, 3, c=0.9)
    p.glow(-0.1, -0.65, 0.4, L_CY, 1.2, 0.7)
    return p


@piece
def prop_h():
    """กะโหลกจระเข้โบราณครึ่งจมตะกอน มีคนเอาตะเกียงมาวางไว้บนกระหม่อม"""
    p = Piece("prop_h", box=[1.30, 0.72], h=1.35, light={"color": EMB, "x": -0.75, "z": 1.2, "range": 4}, **PROP)
    with p.at(-1.18, 0.10, 0.22, rz=84, rx=-7):
        skull(p, 2.55, 1.18, 0.86, (BONE, BONED, GAP, BONEL), None, 7, 0.24, 11, 3, 1, 0.95, 0.75, 5)
    with p.at(-0.86, 0.12, 0.80):
        lamp(p, 0, 0, 0, 0.13)
    p.glow(-0.80, 0.05, 1.25, L_EM, 1.3, 0.7)
    chunk(p, 0.95, -0.40, 0, 0.26, 0.14, STND, 5)
    return p


# ================================================================ ดวงไฟ (วางห่างกำแพง 0.75 ม.)
LIGHT = dict(budget=250, amb=(0.56, 0.56, 0.60), aod=0.6, aok=0.85)


@piece
def light_a():
    """เตาไฟสามขา: เขี้ยวยักษ์สามซี่ประคองอ่างเหล็ก ไฟถ่านลุกแดงใต้น้ำ"""
    p = Piece("light_a", r=0.42, h=2.1, light={"color": EMB, "z": 1.5, "range": 9}, **LIGHT)
    bowlfire(p, 0, 0, 0.78, 0.46, IRON, FIRE, 1.0, 7, small=3, h=2.35, rim=BRONZE, curl=0.30)
    for i in range(3):
        a = 120 * i + 30
        with p.at(rz=a):
            limb(p, [(0.46, 0, 0.0), (0.24, 0, 0.36), (0.42, 0, 0.86), (0.53, 0, 1.18)], [0.055, 0.085, 0.075, 0.05], [BONE, BONED, BONED, BONE], 4, None, 0, ang=30, c=[0.8, 0.9, 1.0, 1.05], ph=45, tip=(0.42, 0, 1.62))
    p.lathe([(0.16, 0.30), (0.20, 0.36), (0.16, 0.42)], BRONZE, 6, caps=(False, False), angle=30)
    p.glow(0, 0, 1.55, L_EM, 1.5, 1.6)
    p.glow(0, -0.7, 0.9, L_EM, 1.1, 0.5)
    return p


@piece
def light_b():
    """หลักผูกเรือเอน มีทุ่นแก้วขังแสงเย็นแขวนในตาข่ายแทนโคม"""
    p = Piece("light_b", r=0.36, h=2.45, light={"color": CYA, "x": 0.0, "y": -0.35, "z": 1.75, "range": 8.5}, **LIGHT)
    limb(p, [(-0.12, 0.10, 0.0), (-0.10, 0.10, 0.8), (-0.14, 0.09, 1.6), (-0.18, 0.08, 2.28)], [0.17, 0.145, 0.135, 0.13], [WOODL, WOOD, WOODD, WOODD, WOOD], 5, None, 30, caps=(None, WOODL), ang=25, c=[0.6, 0.9, 1.0, 1.1])
    limb(p, [(-0.17, 0.10, 2.08), (0.02, -0.12, 2.36), (0.16, -0.26, 2.40)], [0.06, 0.05, 0.04], [BONE, BONED, BONED, BONE], 4, None, 0, ang=30, tip=(0.32, -0.42, 2.28))
    p.lathe([(0.165, 1.90), (0.195, 1.96), (0.19, 2.08), (0.15, 2.14)], ROPE, 6, (-0.16, 0.085, 0), caps=(False, False), angle=30, c=[0.7, 1, 1, 0.9])
    gfloat(p, 0.14, -0.28, 1.70, 0.31, 7, 1.15, 2, 10, 0)
    p.tube([(0.14, -0.28, 2.0), (0.15, -0.27, 2.38)], 0.02, ROPE, 3)
    gfloat(p, 0.24, 0.10, 0.16, 0.16, 5, 0.7, 0, 40, 0)
    kelp(p, -0.28, -0.06, 0.0, 0.72, 0.17, WEEDL, 3, 0.09, 15, 1.0, True)
    p.glow(0.14, -0.28, 1.70, L_CY, 1.6, 1.3)
    p.glow(0.10, -0.75, 1.2, L_CY, 1.3, 0.6)
    return p


# ================================================================ ของห้อยจากความมืด (จุดห้อย z = 0)
HANG = dict(budget=250, amb=(0.54, 0.54, 0.58), aod=0.6, aok=0.8, ground=None, fade=[(-6, 1.0), (-2.4, 1.0), (-1.2, 0.36), (0, 0.03)])


@piece
def hang_a():
    """เรือทั้งลำล่ามโซ่ห้อยอยู่เหนือหัว กระดูกงูชี้ดิน ตะเกียงท้ายเรือยังแดง"""
    p = Piece("hang_a", h=4.4, light={"color": EMB, "x": 1.2, "z": -3.3, "range": 7.5}, **HANG)
    with p.at(0, 0, -3.05, rx=7, ry=5, rz=0):
        hull(p, 3.7, 0.98, 0.62, (WOODD, WOODL, WOOD), 7, bow=1.25, stern=0.75, inner=False, rake=0.5)
        for sg in (-1, 1):                                                        # โซ่รั้งหัวท้าย
            chain(p, (sg * 1.20, 0, 0.20), (sg * 0.04, 0, 2.02), 5, 0.095, IRON, 0.0, 1.3)
        p.tube([(-0.95, -0.38, 0.04), (-0.95, 0.0, 0.26), (-0.95, 0.38, 0.04)], 0.04, WOODD, 3)
        p.tube([(0.95, -0.38, 0.10), (0.95, 0.0, 0.30), (0.95, 0.38, 0.10)], 0.04, WOODD, 3)
        for x, y, z, L, w, s in ((-0.55, -0.50, 0.02, 1.15, 0.20, WEED), (0.30, -0.52, 0.0, 0.85, 0.18, WEEDL), (-1.45, -0.32, 0.20, 0.80, 0.16, WEED)):
            kelp(p, x, y, z, -L, w, s, 3, 0.09, 0, 1.0, True)
        p.tube([(1.62, 0, 0.48), (1.60, 0, -0.10)], 0.014, ROPE, 3)
        p.lathe([(0.0, -0.44), (0.13, -0.34), (0.13, -0.16), (0.0, -0.06)], EM, 5, (1.60, 0, 0), caps=(False, False), angle=30, c=[0.5, 0.9, 1.0, 0.6])
        p.lathe([(0.15, -0.16), (0.03, 0.0)], BRONZE, 5, (1.60, 0, 0), caps=(False, False), angle=20)
        p.glow(1.60, 0, -0.28, L_EM, 2.0, 1.2)
    chain(p, (0.17, 0, -1.02), (0, 0, 0.0), 3, 0.11, IRON, 0.0, 1.3)
    return p


@piece
def hang_b():
    """ตาข่ายห้อยเป็นถุง ข้างในทุ่นแก้วสามลูกขังแสงเย็น หยดแสงลงพื้น"""
    p = Piece("hang_b", h=4.3, light={"color": CYA, "z": -3.3, "range": 8}, **HANG)
    for x, y, z, r, k, s in ((-0.10, -0.06, -3.62, 0.40, 1.0, 6), (0.14, 0.08, -2.98, 0.32, 0.8, 6), (-0.06, 0.04, -2.44, 0.24, 0.65, 5)):
        gfloat(p, x, y, z, r, s, k, 0, 40 * k, 0)
        p.glow(x, y - 0.2, z, L_CY, 1.5, 0.7)
    n = 6                                                                         # ตาข่ายสานเป็นถุง
    Z = ((-4.12, 0.03), (-3.72, 0.50), (-3.10, 0.54), (-2.36, 0.36), (-1.55, 0.07))
    for i in range(n):
        for d in (-1, 1):
            L = []
            for k, (z, r) in enumerate(Z):
                a = 2 * math.pi * i / n + d * 0.55 * k
                L.append((r * math.cos(a), r * math.sin(a), z))
            for a, b in zip(L, L[1:]):
                m = (V(a) + V(b)) / 2
                s = unit(np.cross(V(b) - V(a), V([m[0], m[1], 0.0]))) * 0.022
                p.poly([tuple(V(a) - s), tuple(V(a) + s), tuple(V(b) + s), tuple(V(b) - s)], ROPE, 1.0, False)
    p.tube([(0, 0, -1.62), (0, 0, 0)], 0.05, ROPE, 4, c=[1.0, 1.0])
    p.lathe([(0.10, -1.70), (0.15, -1.58), (0.06, -1.42)], ROPE, 5, caps=(False, False), angle=30, c=1.1)
    for a in (0, 130, 250):
        t = math.radians(a)
        kelp(p, 0.10 * math.cos(t), 0.10 * math.sin(t), -4.05, -0.62, 0.13, WEED, 2, 0.05, a, 1.0, True)
    return p


# ================================================================ กำแพงลานบอส 5.5 × 11 ม.
AX, AH, AUX = 2.75, 11.0, 2.55
ARZ = [(0.0, -0.345, 0.70), (0.62, -0.335, 0.62), (1.25, -0.270, 0.42), (3.40, -0.235, 0.33), (6.20, -0.275, 0.40), (9.20, -0.330, 0.47), (11.3, -0.345, 0.34)]
AFOOT = [(-0.335, 0.0), (-0.335, 0.30), (-0.23, 0.42), (-0.23, 0.88), (-0.32, 0.98), (-0.32, 1.08), (BY, 1.18)]
ACORN = [(BY, 6.52), (-0.12, 6.68), (-0.12, 7.74), (-0.22, 7.86), (-0.22, 8.04), (BY - 0.01, 8.18)]
AUP = [(BY - 0.01, 8.18), (0.0, 9.6), (-0.05, AH)]
AFADE = [(0, 1.0), (4.2, 1.0), (6.0, 0.82), (7.6, 0.52), (9.4, 0.20), (11.0, 0.07), (14.0, 0.02)]


def aribs(p, sides=(-1, 1), wob=0.09, tip=2.4):
    ribs(p, sides, wob, tip, AX, ARZ, (1.50,), 0.055)


def plain_abay(p, cx):
    with p.at(cx):
        p.profile(AFOOT, [-AX, AX], STN)
        p.rect(-AUX, AUX, 1.18, 6.52, BRICK, BY)
        p.profile(ACORN, [-AUX, AUX], STN)
        p.profile(AUP, [-AUX, AUX], BRICK)
        aribs(p, wob=0.0, tip=0)


AWALL = dict(budget=700, amb=(0.54, 0.54, 0.58), aod=1.1, aok=0.9, fade=AFADE, lock=(AX, plain_abay))


def acrown(p, x0=-AUX, x1=AUX, mer=((-1.24, 1.72, 1.65, None), (1.24, 1.72, 1.65, None)), n=4, mx=False, bn=8):
    """ท่อนบนของกำแพงลาน: บัวคลื่นลูกใหญ่ อิฐ ใบบัง"""
    p.profile(ACORN, [x0, x1], CS, 0.95)
    if n:
        crests(p, x0 + 0.12, x1 - 0.12, 6.75, 0.95, n, STNL, -0.128, 0.95, mx)
    p.profile(AUP, [x0, x1], BRICK, 0.9)
    if bn:
        bricks(p, x0 + 0.2, x1 - 0.2, 8.3, 9.8, bn, (BRICKL, BRICKD, BRICKL), 0.0, 0.72, 0.28, 0.022)
    for x, w, h, cut in mer:
        merlon(p, x, AH - 0.26, w, h + 0.20, BRICK, STN, -0.13, 0.20, 1.0, cut, sides=False)          # ไม่มีขอบหนา มองจากทางเดินหลังกำแพงจึงไม่เห็นเศษลอย


def banner(p, x, z, w, L, y=-0.20, c=1.0, n=2, m=3, crestc=0.9):
    """ธงไหมแดงผืนยาวเปื่อยชาย ปักคลื่นม้วนลูกเดียว แขวนจากราวสำริด (~40 tris)"""
    p.tube([(x - w * 0.62, y, z), (x + w * 0.62, y, z)], 0.045, BRONZE, 3, c=1.1)
    cloth(p, (x - w * 0.5, y, z), (x + w * 0.5, y, z), L, SILK, n, m, 0.07, c, False, (SILK, SILK), 0.8)
    crest(p, x - 0.02, z - L * 0.50, w * 0.52, SILKD, y - 0.085, 1.2)


@piece
def awall_a():
    """ผนังท้องพระโรงจม: หน้าต่างสูงยอดแหลมมีไฟค้างอยู่ข้างหลังลูกกรงหิน สองข้างเป็นธงไหมแดงผืนยาวเปื่อยชาย"""
    p = Piece("awall_a", light={"color": EMB, "x": 0.0, "y": -1.2, "z": 2.2, "range": 8}, **AWALL)
    aribs(p)
    p.profile(AFOOT, [-2.6, 0.0, 2.6], FS, 0.95)
    acrown(p)
    i_ = [(0.74, 1.42), (0.74, 4.40), (0.60, 5.02), (0.30, 5.50), (0.0, 6.12), (-0.30, 5.50), (-0.60, 5.02), (-0.74, 4.40), (-0.74, 1.42)]
    o_ = inset(i_, -0.24)
    box = [(AUX, 1.16), (AUX, 4.4), (AUX, 6.54), (0.9, 6.54), (0.0, 6.54), (-0.9, 6.54), (-AUX, 6.54), (-AUX, 4.4), (-AUX, 1.16)]
    around(p, o_, box, BRICK, BY, (0.98, 0.86))
    fill(p, [box[0], o_[0], o_[-1], box[-1]], BRICK, 0.92, BY)
    ringframe(p, i_, o_, -0.16, 0.62, STN, STND, STNL, 1.0, BY, close=True)
    # แสงไฟหลังลูกกรง: ร้อนที่ฐาน จางขึ้นบน
    hot, mid, dim, top = (0.80, 0.215, 0.060), (0.34, 0.062, 0.022), (0.075, 0.015, 0.012), (0.014, 0.006, 0.012)
    for (z0, c0), (z1, c1) in zip(((1.36, mid), (1.95, hot), (3.1, mid), (4.5, dim)), ((1.95, hot), (3.1, mid), (4.5, dim), (6.2, top))):
        p.poly([(-0.80, 0.60, z0), (0.80, 0.60, z0), (0.80, 0.60, z1), (-0.80, 0.60, z1)], EMH, [c0, c0, c1, c1])
    for x, zt in ((-0.40, 5.4), (0.0, 6.1), (0.40, 5.4)):                          # ลูกกรงหิน
        p.box(x - 0.055, x + 0.055, 0.20, 0.34, 1.40, zt, STND, "bdt", 1.2, 0.9)
    for z, w in ((2.55, 0.76), (4.15, 0.76)):
        p.box(-w, w, 0.24, 0.32, z, z + 0.12, STND, "blr", 1.2)
    crest(p, 0.0, 4.32, 0.50, STND, 0.18, 1.3)
    banner(p, -1.62, 6.05, 0.94, 4.10)
    banner(p, 1.62, 6.05, 0.94, 3.55, c=0.94)
    avoid = lambda x, z: abs(x) < 1.12          # noqa: E731
    bricks(p, -2.35, 2.35, 1.25, 6.4, 16, (BRICKL, BRICKD, BRICKL), BY, 0.58, 0.23, 0.02, avoid=avoid, hole=GAP)
    fill(p, [(-0.95, 0.44), (0.95, 0.44), (0.95, 0.86), (-0.95, 0.86)], STND, 0.9, -0.236)
    crests(p, -0.92, 0.92, 0.46, 0.42, 3, STNL, -0.244, 1.0)
    p.glow(0, -0.75, 2.0, L_EM, 3.6, 1.0)
    p.glow(0, 0.30, 2.2, L_EM, 2.4, 1.0)
    return p


@piece
def awall_b():
    """หน้าต่างวงเดือนมหึมา: เมืองที่จมลึกกว่าอยู่ข้างนอก มีเงายาวของสัตว์ใหญ่ว่ายผ่านแสง ข้างหน้าตั้งอ่างไฟหนึ่งดวง"""
    p = Piece("awall_b", light={"color": CYA, "x": 0.0, "y": -1.4, "z": 2.8, "range": 9}, **AWALL)
    aribs(p)
    p.profile(AFOOT, [-2.6, 0.0, 2.6], FS, 0.95)
    acrown(p, mx=True, mer=((-1.24, 1.72, 1.50, (4, 5)), (1.24, 1.72, 1.65, None)))
    n, cz, R = 16, 3.96, 1.72
    A = [2 * math.pi * (k + 0.5) / n for k in range(n + 1)]
    C = lambda q, a: (q * math.cos(a), cz + q * math.sin(a))          # noqa: E731
    zt, zb, X = 6.54, 1.16, AUX
    box = [(X, cz + 0.6), (X, zt), (1.55, zt), (0.55, zt), (-0.55, zt), (-1.55, zt), (-X, zt), (-X, cz + 0.6), (-X, cz - 0.6), (-X, zb), (-1.55, zb), (-0.55, zb), (0.55, zb), (1.55, zb), (X, zb), (X, cz - 0.6), (X, cz + 0.6)]
    around(p, [C(R + 0.30, a) for a in A], box, BRICK, BY, (0.95, 0.85))
    for k in range(n):
        a, b = A[k], A[k + 1]
        o = R + (0.58 if k % 2 else 0.42)
        yf = -0.26 if k % 2 else -0.18
        I0, I1, O0, O1 = C(R, a), C(R, b), C(o, a), C(o, b)
        s, c = (STNL, 0.92) if k % 2 else (STN, 1.05)
        p.poly([(O0[0], yf, O0[1]), (O1[0], yf, O1[1]), (I1[0], yf, I1[1]), (I0[0], yf, I0[1])], s, c)
        p.poly([(I0[0], yf, I0[1]), (I1[0], yf, I1[1]), (I1[0], 0.85, I1[1]), (I0[0], 0.85, I0[1])], STND, [1.0, 1.0, 0.4, 0.4])
        p.poly([(O1[0], yf, O1[1]), (O0[0], yf, O0[1]), (O0[0], BY, O0[1]), (O1[0], BY, O1[1])], STND, 0.9)
        if k % 2:
            for (u, v), (x, z), g in ((I0, O0, 1), (I1, O1, -1)):
                q = [(u, yf, v), (x, yf, z), (x, BY, z), (u, BY, v)]
                p.poly(q[::-1] if g > 0 else q, STND, 0.9)
    f = (0.34, cz + 0.85)
    dk = lambda a: (0.007, 0.036, 0.066) if math.sin(a) < -0.3 else (0.014, 0.080, 0.135) if math.sin(a) < 0.35 else (0.026, 0.150, 0.235)          # noqa: E731
    for k in range(0, n, 2):
        a, m, b = A[k], A[k + 1], A[k + 2]
        fill(p, [C(R + 0.16, a), C(R + 0.16, m), C(R + 0.16, b), f], CYH, [dk(a), dk(m), dk(b), (0.13, 0.50, 0.68)], 0.85)

    z = cz - R - 0.05
    drowned(p, -1.22, z, 0.26, 1.75, -0.14, 0.85, 0.835)
    drowned(p, 0.36, z, 0.24, 1.95, 0.05, 0.85, 0.835, ((0.0, 0.40),))
    drowned(p, 1.08, z, 0.36, 2.35, 0.16, 0.60, 0.82, ((-0.40, 0.14), (0.40, 0.14)))
    drowned(p, -0.50, z, 0.47, 3.05, 0.14, 0.34, 0.80, ((-0.45, 0.13), (0.40, 0.13), (0.0, 0.40)))
    # อ่างไฟบนแท่นหิน
    p.lathe([(0.34, 1.06), (0.30, 1.20), (0.20, 1.34), (0.20, 1.52)], STNL, 6, (0, 0.02, 0), caps=(False, False), angle=30, fslots=[STN, STNL, STN])
    bowlfire(p, 0, 0.02, 1.50, 0.355, BRONZE, FIRE, 1.0, 6, small=3, h=2.7, curl=0.3)
    bricks(p, -2.35, 2.35, 1.25, 6.4, 10, (BRICKL, BRICKD, BRICKL), BY, 0.46, 0.23, 0.02, avoid=lambda x, z: math.hypot(x, z - cz) < 2.55)
    p.glow(0, 0.30, 4.3, L_CY, 3.2, 1.2)
    p.glow(0, -0.85, 3.4, L_CY, 3.4, 0.6)
    p.glow(0, -0.30, 2.3, L_EM, 1.9, 1.2)
    return p


# ================================================================ ซุ้มประตูเข้าลานบอส
@piece
def arch():
    """กะโหลกจระเข้โบราณทั้งหัววางพาดเป็นคานประตู เขี้ยวแถวบนห้อยเหนือทางเข้า เสาหินสองต้นแบกไว้ มีงายักษ์กับอ่างไฟขนาบ"""
    p = Piece("arch", budget=1000, amb=(0.54, 0.54, 0.58), aod=1.1, aok=0.9, fade=[(0, 1.0), (6.5, 1.0), (9.0, 0.85), (10.0, 0.40), (11.5, 0.08), (14, 0.02)],
              piers=[[-4.65, 0.2, 1.05, 0.95], [4.65, 0.2, 1.05, 0.95]], light={"color": EMB, "y": -1.5, "z": 3.4, "range": 10})
    with p.at(-5.55, 0.18, 6.42, rz=90, rx=2.5):
        on = skull(p, 11.1, 2.55, 2.75, (BONE, BONED, GAP, BONEL), EM, 9, 0.34, None, 4, 1, 1.0)
        for t, w in ((0.405, 0.017), (0.80, 0.014)):                              # ผ้าแดงพันรอบจะงอย
            skullband(p, on, t, w, SILKD, 1.2)
        knots = [p.w([on(t, u, 0.016)])[0] for t, u in ((0.405, -0.93), (0.405, 0.93), (0.80, -0.93))]
    for sg in (-1, 1):
        with p.at(mx=sg < 0):
            p.lathe([(1.36, 0.0), (1.36, 0.50), (1.16, 0.72), (1.08, 4.05), (1.26, 4.22), (1.26, 5.05), (1.40, 5.22), (1.40, 5.44), (0.95, 5.56), (0.90, 6.10 if sg > 0 else 6.70)], STN, 4, (4.70, 0.2, 0), caps=(False, False), angle=20, ph=45,
                    fslots=[STND, STNL, BRICK, STNL, STND, STNL, STNL, STNL, STN], c=[0.7, 0.95, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.8, 0.8])
            crest(p, 4.68, 4.28, 0.78, STNL, -0.705, 1.0)
            # งายักษ์โค้งขึ้นรับกะโหลก
            tooth(p, (5.75, -0.62, -0.1), (0.35, -0.10, 1.0), 6.9, 0.40, BONE, 5, (-2.9, -0.30, 0.5), (0.7, 1.0, 1.05), 5, BONED)
            p.box(4.38, 4.98, -1.02, -0.58, 2.30, 2.58, STNL, "b", 1.0, 0.7)
            bowlfire(p, 4.68, -1.02, 2.50, 0.50, BRONZE, FIRE, 1.0, 6, small=2, h=2.4, curl=0.3)
            p.glow(4.68, -1.25, 3.3, L_EM, 3.6, 1.2)
            with p.at(5.437, 0.315, 0, rz=191.25):                                # ปีกต่อเข้ากำแพงลาน
                p.profile(AFOOT, [-AX, -0.10], FS, 0.95)
                p.rect(-AUX, 0.55, 1.18, 6.52, BRICK, BY, 0.9)
                acrown(p, -AUX, 0.55, ((-1.24, 1.72, 1.65, None),), 2, sg < 0, 0)
                aribs(p, (-1,))
                bricks(p, -2.3, 0.2, 1.3, 6.3, 4, (BRICKL, BRICKD), BY, 0.58, 0.23, 0.02)
    for (x, y, z), L, w, a in zip(knots, (-2.05, -1.7, -1.55), (0.46, 0.42, 0.40), (4, 184, -4)):          # ชายผ้าห้อย
        kelp(p, x, y, z + 0.10, L, w, SILK, 3, 0.12, a, 1.1, True, (0.10, -0.10 if y < 0 else 0.10), tipc=0.8)
    p.glow(-2.4, -1.9, 8.2, L_EM, 3.0, 0.5)
    return p


# ================================================================ พื้นลานบอส รัศมี 28 ม.
@piece
def arena_floor():
    """ลานท้องพระโรงใต้น้ำ: พื้นหินดำสลักเป็นน้ำวนไหลเข้าหาศูนย์กลาง ที่ตรงนั้นเหลือแค่วงแหว่งรอยบัลลังก์ วงเกล็ดซ้อนออกไปถึงแถวรูระบายน้ำสิบหกรูที่ยังเรืองฟ้า
    ลานบอสต้องนิ่ง: ผืนใหญ่มืดเกือบดำ เรืองเฉพาะเส้นแดงบางกับรูระบายน้ำเล็ก วงเตือนโจมตีจึงเด่นกว่าทุกอย่างบนพื้น"""
    p = Piece("arena_floor", budget=3000, amb=(0.42, 0.44, 0.48), aok=0.7, aod=0.5, ground=None)
    r = p.rng
    D = lambda q, a: (q * math.cos(math.radians(a)), q * math.sin(math.radians(a)))          # noqa: E731

    def T(q, a, u, v):
        """จุดข้างรัศมี q มุม a เลื่อนตามเส้นสัมผัส u ตามรัศมี v"""
        c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        return ((q + v) * c_ - u * s_, (q + v) * s_ + u * c_)
    with floor(p):
        for a, b, sl, c, c1, n, y in ((0.0, 3.7, GAP, 1.0, 1.0, 24, 0.024), (3.4, 9.9, GAP, 1.0, 1.0, 32, 0.031), (9.55, 17.9, GAP, 1.0, 1.0, 40, 0.038), (17.4, 21.5, STND, 0.40, 0.34, 48, 0.045), (21.1, 28.5, GAP, 1.0, 0.8, 48, 0.052)):
            if a == 0.0:                                                          # วงเหลื่อมกันเสมอ ไม่มีรูตรงรอยต่อที่จำนวนเหลี่ยมต่างกัน
                fill(p, circle(0, 0, b, n), sl, c, y)
            else:
                ring(p, a, b, n, sl, y, c, c1=c1)
        # ---- รอยบัลลังก์: วงกลมแหว่งเหมือนดวงแดงบนฟ้า
        n = 18
        for i in range(n):
            a, b = 360 * i / n, 360 * (i + 1) / n
            u = r.uniform(0.92, 1.06)
            fill(p, [D(2.98, a + 0.5), D(3.52, a + 0.35), D(3.52, b - 0.35), D(2.98, b - 0.5)], STN, [0.42 * u, 0.62 * u, 0.62 * u, 0.42 * u], 0.0)
        fill(p, circle(0, 0, 2.86, n), STND, 0.52, 0.004)
        bx, bz, br = 0.98, 0.62, 2.02                                             # วงที่แหว่งออก
        M_ = 14
        O_, I_ = [], []
        for i in range(M_ + 1):
            t = 33 + 48 + (360 - 96) * i / M_                                       # มุมของขอบนอก
            O_.append(D(2.58, t))
            e = math.radians(33 + 38 + (360 - 76) * i / M_)
            I_.append((bx + br * math.cos(e), bz + br * math.sin(e)))
        O_[0] = I_[0] = ((O_[0][0] + I_[0][0]) / 2, (O_[0][1] + I_[0][1]) / 2)
        O_[-1] = I_[-1] = ((O_[-1][0] + I_[-1][0]) / 2, (O_[-1][1] + I_[-1][1]) / 2)
        for i in range(M_):
            q = [O_[i], O_[i + 1], I_[i + 1], I_[i]]
            q = [k for j, k in enumerate(q) if math.dist(k, q[j - 1]) > 1e-6]
            fill(p, q, STN, 0.80, -0.006)
        stroke(p, I_[1:-1], 0.055, EMD, -0.013, c=0.55, taper=[0.0] + [1.0] * (M_ - 3) + [0.0])
        crack(p, [D(2.9, 214), D(2.1, 220), D(1.3, 208), D(0.5, 226), D(0.4, 20), D(1.3, 40)], 0.10, GAP, -0.012, start=0.4)
        # ---- น้ำวน: แผ่นหินเรียงตามก้นหอย 12 แขน
        N, tw = 12, 46.0
        sp = lambda q, k: 360 * k / N + tw * ((9.3 - q) / 5.6) ** 1.25          # noqa: E731
        QS = (3.66, 4.9, 6.2, 7.7, 9.3)
        for k in range(N):
            for i in range(4):
                q0, q1 = QS[i] + (0.03 if i else 0.0), QS[i + 1] - 0.03
                if (k, i) in ((2, 1), (7, 2), (10, 0)):
                    continue
                g0, g1 = math.degrees(0.045 / q0), math.degrees(0.045 / q1)
                m = (q0 + q1) / 2
                o = [D(q0, sp(q0, k) + g0), D(m, sp(m, k) + g0), D(q1, sp(q1, k) + g1), D(q1, sp(q1, k + 1) - g1), D(m, sp(m, k + 1) - g0), D(q0, sp(q0, k + 1) - g0)]
                u = (0.62 if k % 2 else 0.44) * r.uniform(0.93, 1.07) * (0.80 + 0.07 * i)
                fill(p, o, STN if k % 2 else STND, [u * 0.75, u * 0.75, u * 0.80, u * 1.15, u * 1.15, u * 1.10], 0.0)
        for k in (0, 3, 6, 9):                                                    # เส้นแดงบางตามก้นหอย
            Q = np.linspace(3.75, 9.25, 7)
            stroke(p, [D(q, sp(q, k)) for q in Q], 0.055, EMD, -0.005, c=0.46, taper=[0.0, 0.6, 0.9, 1.0, 1.0, 1.0, 0.6])
        # ---- วงคั่นใน
        for i in range(32):
            if i in (4, 13, 14, 25):
                continue
            a, b = 11.25 * i + 0.25, 11.25 * (i + 1) - 0.25
            fill(p, [D(9.46, a), D(10.10, a), D(10.10, b), D(9.46, b)], STN, 0.50 * r.uniform(0.90, 1.08), 0.0)
        ring(p, 10.20, 10.245, 64, EMD, 0.004, 0.28)
        # ---- เกล็ดซ้อนสามแถว ปลายชี้เข้าหาศูนย์กลาง
        def scale(q0, q1, a, h, sl, c, y, line=None):
            L = q1 - q0
            o = [(q1, -h), (q1, h), (q0 + 0.44 * L, h * 0.97), (q0 + 0.15 * L, h * 0.62), (q0, 0), (q0 + 0.15 * L, -h * 0.62), (q0 + 0.44 * L, -h * 0.97)]
            fill(p, [D(q, a + d) for q, d in o], sl, [c * 0.45, c * 0.45, c * 0.85, c * 1.10, c * 1.20, c * 1.0, c * 0.75], y)
        miss = {(0, 7), (1, 19), (2, 3), (1, 5), (2, 22)}
        for k, (q0, q1, n) in enumerate(((10.42, 13.3, 28), (12.45, 15.4, 28), (14.50, 16.86, 28))):
            for i in range(n):
                if (k, i) in miss:
                    continue
                a = 360 * (i + 0.5 * k) / n + 2.0 * k
                scale(q0, q1, a, 180 / n * 0.955, STN if (i + k) % 3 else STND, (0.50 if (i + k) % 3 else 0.62) * r.uniform(0.90, 1.08), 0.016 - 0.008 * k)
        for i in range(40):
            if i in (6, 7, 21, 33):
                continue
            a, b = 9 * i + 0.18, 9 * (i + 1) - 0.18
            fill(p, [D(16.98, a), D(17.62, a), D(17.62, b), D(16.98, b)], STN, 0.46 * r.uniform(0.90, 1.08), -0.004)
        ring(p, 17.76, 17.81, 64, EMD, 0.004, 0.27)
        # ---- แถวรูระบายน้ำ 16 รู คั่นด้วยคลื่นม้วนวิ่งไปทางเดียวกัน
        for k in range(16):
            a = 22.5 * k
            cx, cz = D(19.55, a)
            n = 8
            for i in range(n):
                t0, t1 = 45 * i + a, 45 * (i + 1) + a
                P = lambda q, t: (cx + q * math.cos(math.radians(t)), cz + q * math.sin(math.radians(t)))          # noqa: E731,B023
                fill(p, [P(0.50, t0), P(0.98, t0), P(0.98, t1), P(0.50, t1)], STN, [0.42, 0.62, 0.62, 0.42], 0.0)
            on = k not in (3, 11)
            fill(p, circle(cx, cz, 0.53, n, math.radians(a)), CY if on else GAP, [0.34, 0.26, 0.34, 0.44, 0.34, 0.26, 0.34, 0.44] if on else 1.0, 0.030)
            for u in (-0.17, 0.17):
                fill(p, [T(19.55, a, u - 0.035, -0.50), T(19.55, a, u + 0.035, -0.50), T(19.55, a, u + 0.035, 0.50), T(19.55, a, u - 0.035, 0.50)], STND, 0.9, 0.012)
            for v0, v1 in ((-1.72, -1.02), (1.02, 1.62)):                            # ร่องน้ำเข้าออก
                fill(p, [T(19.55, a, -0.07, v0), T(19.55, a, 0.07, v0), T(19.55, a, 0.07, v1), T(19.55, a, -0.07, v1)], GAP, 1.0, 0.012)
            b = a + 11.25
            o = [T(18.35, b, -u * 2.35, v * 2.35) for u, v in ((-0.72, 0.0), (0.66, 0.0), (0.36, 0.07), (0.17, 0.22), (0.14, 0.40), (0.26, 0.54), (0.44, 0.53), (0.68, 0.32), (0.63, 0.60), (0.44, 0.80), (0.14, 0.87), (-0.15, 0.70), (-0.37, 0.33))]
            if k not in (5, 12):
                fill(p, o, STN, [0.40 + 0.16 * min(1, abs(math.hypot(x, z) - 18.35) / 2.0) for x, z in o], 0.018)
        # ---- เกล็ดใหญ่วงนอก แล้วแผ่นหินริมกำแพง
        for i in range(36):
            if i in (4, 15, 27):
                continue
            scale(21.42, 24.95, 10 * i + 5, 4.80, STN if i % 3 else STND, (0.44 if i % 3 else 0.54) * r.uniform(0.90, 1.08), 0.0)
        ring(p, 25.06, 25.13, 48, EMD, 0.010, 0.30)
        for i in range(36):
            if i in (9, 22):
                continue
            a, b = 10 * i + 0.14, 10 * (i + 1) - 0.14
            u = r.uniform(0.88, 1.08)
            fill(p, [D(25.28, a), D(27.95, a), D(27.95, b), D(25.28, b)], STN, [0.40 * u, 0.24 * u, 0.24 * u, 0.40 * u], 0.0)
        for P, w in (([D(16.6, 72), D(15.0, 76), D(13.4, 71), D(11.8, 75), D(10.5, 72)], 0.20), ([D(24.6, 198), D(22.8, 201), D(21.0, 197), D(18.6, 200), D(16.4, 196), D(14.6, 199)], 0.24), ([D(24.2, 318), D(22.4, 314), D(20.4, 317), D(18.0, 313)], 0.20)):
            crack(p, P, w, GAP, -0.016, start=0.3)
    for k in range(9):                                                            # กองหินกับกระดูกชิดกำแพง (นอกเขตสู้)
        a = 40 * k + r.uniform(-8, 8)
        x, y = D(27.05, a)
        chunk(p, x, y, 0, r.uniform(0.45, 0.75), r.uniform(0.25, 0.45), (STND, BRICKD, STND)[k % 3], 5, c=(0.4, 0.7))
        x, y = D(26.9, a + 5)
        tooth(p, (x, y, 0.0), (*[-0.25 * t for t in D(1, a + 5)], 1.0), r.uniform(1.0, 1.7), 0.17, BONED, 4, (*[-0.35 * t for t in D(1, a + 5)], 0.0), (0.5, 0.8, 0.9), 2)
    return p


# ================================================================ ของยักษ์ฉากหลัง (กำแพงบังช่วงล่างราว 7-12 ม.)
BIG = dict(budget=1800, amb=(0.50, 0.50, 0.55), aod=3.0, aok=0.85, ground=None, fade=[(0, 0.45), (6, 0.95), (20, 1.0), (27, 0.75), (34, 0.45)])


@piece
def big_a():
    """โครงกระดูกจระเข้โบราณผงาดขึ้นจากก้นแม่น้ำ อ้ากรามค้างใส่ฟ้า ถูกล่ามโซ่ไว้ตั้งแต่ก่อนมีเมือง ในเบ้าตายังมีถ่านแดง"""
    p = Piece("big_a", r=9.0, h=30, light={"color": EMB, "z": 14, "range": 24}, **BIG)
    # สันหลังโค้งขึ้นจากพื้น
    K = [(4.6, -0.5), (5.8, 3.9), (5.4, 8.4), (3.8, 12.2), (1.3, 15.2)]
    for i in range(4):
        (ya, za), (yb, zb) = K[i], K[i + 1]
        L = math.hypot(yb - ya, zb - za)
        with p.at((0.25, -0.2, 0.15, 0.0)[i], ya, za, rx=math.degrees(math.atan2(-(yb - ya), zb - za))):
            vertebra(p, 0.0, (2.5, 2.35, 2.15, 2.0)[i], L * 0.90, BONE, BONED, (4, -5, 3, 0)[i], 8, (0.75, 0.85, 0.95, 1.0)[i], L * 0.10, ((90, 1.15, 0.55), (205, 0.72, 0.10), (335, 0.72, 0.10)))
    with p.at(0, 1.8, 15.2, rx=-44, rz=0, ry=4):
        on = skull(p, 20.0, 8.2, 7.2, (BONE, BONED, GAP, BONEL), EM, 9, 0.24, 25, 5, 1, 1.05, 1.0, 8)
        hk = [p.w([on(t, u, 0.0)])[0] for t, u in ((0.80, -0.55), (0.66, 0.60), (0.40, -0.80), (0.42, 0.98), (0.90, 0.95), (0.62, -0.98))]
    for sg in (-1, 1):                                                            # ซี่โครงกาง
        with p.at(mx=sg < 0):
            for k, (y, R, zt, yt) in enumerate(((4.8, 8.4, 15.5, -4.1), (6.0, 9.4, 12.5, -1.1), (6.4, 7.4, 17.5, 1.9))):
                limb(p, [(1.2, y, 2.0 + k), (R * 0.72, y + 0.6, 3.6 + k), (R, y - 1.0, 8.2 + k * 0.6), (R * 0.90, lerp(y, yt, 0.62), lerp(8.2, zt, 0.62))], [0.55, 0.75, 0.62, 0.42], [BONE, BONED, BONED, BONE], 4, None, 0, ang=30, c=[0.7, 0.85, 1.0, 1.0], ph=45, tip=(R * 0.62, yt, zt))
    for a, b, n, sag in ((hk[0], (-6.6, -8.4, -0.4), 11, 0.6), (hk[1], (8.6, -6.4, -0.4), 11, 0.9), (hk[2], (-10.0, -1.0, -0.4), 9, 1.2)):          # โซ่ล่ามจะงอยลงดิน
        chain(p, a, b, n, 0.44, IRON, sag, 1.3)
    for (x, y, z), L, w, a in zip(hk[3:], (-4.6, -5.4, -4.4), (0.95, 0.85, 0.9), (48, 20, 122)):          # สาหร่ายห้อยจากจะงอย
        kelp(p, x, y, z, L, w, WEED, 4, 0.5, a, 1.1, True)
    for x, y, r_, h in ((-5.5, 1.0, 4.6, 5.0), (5.0, 3.0, 5.0, 6.0), (0.5, -2.1, 4.2, 3.6)):
        chunk(p, x, y, -0.2, r_, h, STND, 7, c=(0.5, 0.9))
    p.glow(0, -4.6, 18.4, L_EM, 9.0, 0.7)
    p.glow(-4.6, -2.6, 21.0, L_EM, 5.0, 0.8)
    p.glow(4.6, -2.6, 21.0, L_EM, 5.0, 0.8)
    return p


def window(p, x, z, w, h, y, k=1.0, frame=True, cold=False):
    """หน้าต่างยอดแหลมมีไฟ หรือแสงน้ำ (cold) (5-8 tris)"""
    if frame:
        fill(p, [(x - w * 0.80, z - h * 0.08), (x + w * 0.80, z - h * 0.08), (x + w * 0.80, z + h * 0.62), (x, z + h * 1.16), (x - w * 0.80, z + h * 0.62)], GAP, 1.0, y)
    lo, mi, hi = ((0.95, 0.30, 0.085), (0.50, 0.105, 0.032), (0.17, 0.034, 0.018)) if not cold else ((0.03, 0.20, 0.30), (0.05, 0.32, 0.46), (0.10, 0.46, 0.62))
    lo, mi, hi = (tuple(q * k for q in c) for c in (lo, mi, hi))
    fill(p, [(x - w * 0.5, z), (x + w * 0.5, z), (x + w * 0.5, z + h * 0.60), (x, z + h), (x - w * 0.5, z + h * 0.60)], CYH if cold else EMH, [lo, lo, mi, hi, mi], y - 0.03)


def tower(p, x, y, w, h, z0=0.0, body=0.42, tiers=3, slots=(BRICK, STN, STNL, STND), win=(), horns=True, cut=None):
    """หอยอดซ้อนชั้น ฐานสี่เหลี่ยม w = ครึ่งกว้าง  body = สัดส่วนตัวหอ  tiers = ชั้นลด  cut = หักยอดเหลือกี่วง"""
    B, S_, L, K = slots
    q = math.sqrt(2)
    pr = [(1.0, 0.0, B), (0.97, body, L), (1.14, body + 0.012, L), (1.14, body + 0.034, K)]
    z, k = body + 0.040, 0.86
    dz = (0.74 - body) / tiers
    for i in range(tiers):
        pr += [(k, z, S_ if i % 2 else B), (k * 0.97, z + dz * 0.62, L), (k * 1.13, z + dz * 0.68, L), (k * 1.13, z + dz * 0.82, K)]
        z += dz
        k *= 0.77
    pr += [(k * 0.86, z, S_), (k * 0.80, z + 0.055, S_), (k * 0.34, z + 0.105, L), (k * 0.42, z + 0.125, S_), (0.0, 1.0, None)]
    if cut:
        pr = pr[:-cut]
    with p.at(x, y, z0):
        p.lathe([(a * w * q, b * h) for a, b, _ in pr], S_, 4, caps=(False, cut is not None), angle=20, ph=45, fslots=[c for *_, c in pr[:-1]], c=1.0)
        if horns:                                                                 # มุมหลังคางอน
            zz, kk = body + 0.030, 1.10
            for i in range(tiers):
                for a in range(4):
                    with p.at(rz=90 * a + 45):
                        R = kk * w * q
                        t = h * 0.050 * (1 - 0.18 * i)
                        p.poly([(R * 0.92, -t * 0.30, zz * h), (R * 0.92, t * 0.30, zz * h), (R + t * 0.55, 0, zz * h + t * 1.25)], L, 1.1, True)
                zz = body + 0.040 + dz * (i + 0.80)
                kk = 0.86 * 0.77 ** i * 1.09
        for a, ww in win:                                                         # หน้าต่างต่อด้าน: มุม, [(x, z, กว้าง, สูง, ความแรง)]
            with p.at(rz=a):
                for u, v, wd, hh, kk in ww:
                    window(p, u * w, v * h, wd * w, hh * h, -w * (1.0 - 0.03 * v / body) - 0.03 if v < body else -w * 0.86 - 0.03, kk)


@piece
def big_b():
    """หน้าปราสาทเมืองบาดาลที่จมเอียงทั้งหลัง ยอดซ้อนชั้นห้ายอด หลังหนึ่งหักครึ่ง ไฟในหน้าต่างยังติดอยู่ทุกบาน"""
    p = Piece("big_b", r=9.5, h=30, light={"color": EMB, "y": -8, "z": 10, "range": 26}, **BIG)
    W3 = [(-0.52, 0.10, 0.22, 0.10, 0.9), (0.0, 0.10, 0.22, 0.10, 1.0), (0.52, 0.10, 0.22, 0.10, 0.8), (-0.52, 0.26, 0.22, 0.10, 1.0), (0.0, 0.26, 0.24, 0.115, 1.0), (0.52, 0.26, 0.22, 0.10, 0.9)]
    W2 = [(-0.34, 0.24, 0.26, 0.10, 0.9), (0.34, 0.24, 0.26, 0.10, 0.7), (0.0, 0.10, 0.26, 0.10, 0.8)]
    with p.at(0, 0, 0, ry=-4.0, rx=2.0):
        tower(p, 0.0, 1.0, 4.3, 28.6, 1.0, 0.42, 3, win=((0, W3 + [(-0.30, 0.470, 0.20, 0.058, 0.9), (0.30, 0.470, 0.20, 0.058, 0.8)]), (90, W2), (-90, W2)))
        tops = [p.w([(3.0, -2.2, 19.6)])[0], p.w([(-3.0, -2.2, 19.6)])[0]]
        with p.at(-6.5, -0.6, 0, ry=-2):
            tower(p, 0, 0, 2.35, 21.5, 1.0, 0.46, 2, win=((0, W2), (-90, W2[:2])))
            tops.append(p.w([(1.1, -1.1, 17.0)])[0])
        with p.at(7.1, -0.4, 0, ry=5):
            tower(p, 0, 0, 2.4, 22.6, 0.0, 0.50, 2, win=((0, W2), (90, W2[:2])), cut=6)
            tops.append(p.w([(-1.3, -1.3, 15.4)])[0])
            zb = 22.6 * (0.54 + 0.12 * 1.62)                                       # รอยหัก: ผนังแหว่งเหลือซี่
            for x, y, h, r_, sl in ((-1.05, -1.0, 3.1, 0.92, STN), (-1.10, 0.8, 4.4, 1.0, STND), (0.85, 1.0, 2.2, 0.95, STN), (1.10, -0.9, 0.9, 0.85, STND)):
                chunk(p, x, y, zb - 0.5, r_, h, sl, 5, c=(0.9, 1.1), tilt=5, squash=0.8)
        for x, h in ((-4.1, 12.2), (4.4, 11.4)):                                   # ปีกเชื่อม มีใบบัง
            p.box(x - 1.6, x + 1.6, -1.6, 2.0, 0.0, h, BRICKD, "bd", 1.0)
            p.box(x - 1.7, x + 1.7, -1.85, 2.1, h, h + 0.7, STNL, "bd", 1.0)
            for u in (-0.95, 0.95):
                merlon(p, x + u, h + 0.6, 1.42, 1.7, BRICK, STN, -1.7, -1.2)
            for u, v in ((-0.7, h - 3.6), (0.7, h - 3.6)):
                window(p, x + u, v, 0.80, 2.4, -1.64, 1.0, True, True)
        # มุขหน้า: จั่วซ้อนสามชั้น
        for i, (y, w, z0, z1) in enumerate(((-3.6, 3.5, 9.0, 15.6), (-4.6, 2.8, 7.6, 13.2), (-5.5, 2.1, 6.2, 10.8))):
            o = [(w, z0), (w * 1.12, z0 + 0.5), (w * 0.62, lerp(z0, z1, 0.42)), (w * 0.24, lerp(z0, z1, 0.72)), (0, z1), (-w * 0.24, lerp(z0, z1, 0.72)), (-w * 0.62, lerp(z0, z1, 0.42)), (-w * 1.12, z0 + 0.5), (-w, z0)]
            p.prism(o, y, y + 1.6, (STN, STND, STN)[i], (BRICKL, STNL, BRICKL)[i], skip=(8,), c=1.0)
            p.box(-w * 0.92, w * 0.92, y + 0.15, y + 2.0, 0.0, z0, (BRICKD, BRICK, BRICKD)[i], "bdt", 0.95)
        o = circle(0, 7.75, 1.20, 10)
        fill(p, o, STNL, 1.0, -5.53)
        fill(p, circle(0, 7.75, 0.90, 10), CYH, [(0.045 + 0.030 * math.sin(k_ * math.pi / 5), 0.25 + 0.15 * math.sin(k_ * math.pi / 5), 0.36 + 0.18 * math.sin(k_ * math.pi / 5)) for k_ in range(10)], -5.56)          # ช่องลมวงเดือน แสงน้ำ
        for a in (0.0, 1.0):
            stroke(p, [(-0.9 * (1 - a), 7.75 - 0.9 * a), (0.9 * (1 - a), 7.75 + 0.9 * a)], 0.16, STNL, -5.59)
        for x, z, w, h in ((-1.25, 1.6, 0.8, 3.0), (0.0, 1.6, 1.0, 3.6), (1.25, 1.6, 0.8, 3.0), (-1.95, 8.0, 0.55, 1.5), (1.95, 8.0, 0.55, 1.5)):
            window(p, x, z, w, h, (-5.38 if x else -5.42) if z < 5 else -4.62, 1.0)
        crack(p, [(2.0, 13.0), (1.3, 11.2), (2.3, 9.6), (1.7, 7.9), (2.6, 6.4)], 0.30, GAP, -3.42, start=0.5)
    chain(p, tops[2], tops[1], 6, 0.36, IRON, 1.5, 1.3)
    chain(p, tops[0], tops[3], 6, 0.36, IRON, 1.7, 1.3)
    for x, y, r_, h in ((-7.2, -2.6, 3.0, 3.4), (7.4, -2.4, 3.0, 4.0), (-3.6, -6.0, 2.9, 2.0), (3.8, -6.2, 3.0, 2.4)):
        chunk(p, x, y, -0.2, r_, h, STND, 6, c=(0.5, 0.9))
    p.glow(0, -7.5, 5.0, L_EM, 9.0, 0.8)
    p.glow(0, -5.5, 14.5, L_EM, 7.0, 0.6)
    return p


@piece
def big_c():
    """หัวเรือพิธีของเมืองที่ไม่มีใครจำชื่อได้ ปักเชิดพ้นตะกอน โขนเรือสลักเป็นคลื่นม้วนลูกเดียว ในวงคลื่นขังลูกแก้วใบใหญ่ที่ยังเรืองเหมือนดวงจันทร์ใต้น้ำ
    พายยังค้างอยู่ข้างลำ ประทุนไหมแดงขาดครึ่ง โคมตามกราบยังติดบางดวง"""
    p = Piece("big_c", r=9.0, h=30, light={"color": CYA, "y": -4, "z": 12, "range": 24}, **BIG)
    r, YAW = p.rng, -24
    N, L_, B_, D_ = 8, 18.5, 6.8, 4.4
    gw = lambda u: B_ / 2 * max(0.0, 1 - u ** 2.6) ** 0.75                      # ครึ่งกว้างที่กราบ          # noqa: E731
    gz = lambda u: D_ * 1.10 * max(0.0, u) ** 2.4                              # ความสูงกราบ          # noqa: E731
    with p.at(-2.4, 0.8, 8.9, ry=-32, rz=YAW):
        hull(p, L_, B_, D_, (WOODD, WOODL, WOOD), N, bow=1.10, half=True, rake=0.85, c=1.0)
        X = lambda u: L_ * (u - 0.5) + 0.85 * D_ * u ** 3          # noqa: E731
        down = V(np.linalg.solve(p.T[:3, :3], V([0, 0, -1.0])))                  # ทิศลงดินในพิกัดเรือ
        for sg in (-1, 1):
            for i in range(7):                                                    # แผ่นสำริดซ้อนใต้กราบ
                u0, u1 = 0.06 + 0.115 * i, 0.06 + 0.115 * (i + 1) + 0.012
                um = (u0 + u1) / 2
                P = lambda u, d: (X(u), sg * (gw(u) * (1 - 0.07 * d) + 0.07), gz(u) - 0.10 - d)          # noqa: E731,B023
                f = [P(u0, 0.0), P(u1, 0.0), P(u1 - 0.012, 0.75), P(um, 1.45), P(u0 + 0.012, 0.75)]
                p.poly(f if sg > 0 else f[::-1], VERD if i % 2 else BRONZE, [1.15, 1.15, 0.9, 0.7, 0.9])
                if i % 2 == 0 and (sg, i) != (1, 2):                              # โคมตามกราบ
                    x, y, z = P(um, 0.0)
                    octa(p, x, y + sg * 0.12, z + 0.38, 0.30, EMH if i else EM, (0.95, 0.40, 0.13) if i else 0.8, 1.3)
            for i in range(5):                                                    # พายห้อยข้างลำ
                if (sg, i) == (-1, 3):
                    continue
                u = 0.20 + 0.135 * i
                a = V([X(u), sg * (gw(u) + 0.10), gz(u) + 0.35])
                d = unit(down * 1.0 + V([-0.10, sg * (0.60 + 0.12 * (i % 2)), 0.0]))
                L = (5.6, 6.6, 6.0, 7.2, 6.2)[i]
                b = a + d * L
                p.tube([tuple(a - d * 1.3), tuple(b)], 0.13, WOODL, 3, c=1.0)
                t = unit(np.cross(d, V([0, sg * 1.0, 0])))
                p.poly([tuple(b - t * 0.13), tuple(b + d * 0.8 - t * 0.52), tuple(b + d * 2.3 - t * 0.44), tuple(b + d * 3.0), tuple(b + d * 2.3 + t * 0.44), tuple(b + d * 0.8 + t * 0.52), tuple(b + t * 0.13)], WOODL, 1.1, True)
        HP = []
        for k, u in enumerate((0.20, 0.38, 0.56)):                                # โครงประทุน
            w, z = gw(u) * 0.94, gz(u)
            h = (5.0, 5.3, 4.8)[k]
            q = [(X(u), -w, z - 0.2), (X(u), -w * 0.96, z + h * 0.55), (X(u), -w * 0.52, z + h * 0.90), (X(u), 0.0, z + h), (X(u), w * 0.52, z + h * 0.90), (X(u), w * 0.96, z + h * 0.55), (X(u), w, z - 0.2)]
            p.tube(q if k < 2 else q[:5], 0.17, WOODL, 3, c=1.0)
            HP.append([V(t) for t in q])
        up = V([0, 0, 0.10])
        for k, (a, b) in enumerate(((1, 2), (2, 3), (3, 4), (4, 5))):             # ไหมแดงขึงประทุน ขาดวิ่น
            A0, A1, B0, B1 = HP[0][a] + up, HP[0][b] + up, HP[1][a] + up, HP[1][b] + up
            sag = V([0, 0, -0.30])
            M0, M1 = (A0 + B0) / 2 + sag, (A1 + B1) / 2 + sag
            p.poly([tuple(t) for t in (A0, M0, M1, A1)], SILK if k % 2 else SILKD, 1.1, True)
            if k != 2:
                p.poly([tuple(t) for t in (M0, B0, B1, M1)], SILKD if k % 2 else SILK, 1.1, True)
        lo, hi = [HP[0][1] + up, (HP[0][1] + HP[1][1]) / 2 + V([0, 0, -0.2]), HP[1][1] + up], []
        for a, b, L in ((lo[0], lo[1], 2.3), (lo[1], lo[2], 1.5)):
            p.poly([tuple(a), tuple(a + down * L), tuple((a + b) / 2 + down * L * 0.55), tuple(b + down * L * 0.9), tuple(b)], SILKD, [1.0, 0.7, 0.8, 0.7, 1.0], True)
        P0, P1 = p.w([(9.15, 0, 1.6)])[0], p.w([(12.45, 0, 4.0)])[0]
        weed = [p.w([(X(u), -gw(u) - 0.1, gz(u) - 0.2)])[0] for u in (0.34, 0.66, 0.84)]
        rail = p.w([(X(0.70), -gw(0.70) - 0.1, gz(0.70))])[0]
    with p.at(*P1, rz=YAW):                                                       # โขนเรือ
        d0 = np.linalg.solve(p.T[:3, :3], P0 - P1)
        C = [tuple(d0), (0.0, 0, 0.0), (0.9, 0, 2.9), (2.2, 0, 5.4), (4.3, 0, 7.3), (7.0, 0, 7.7), (9.1, 0, 6.3), (9.5, 0, 4.1), (8.2, 0, 2.7)]
        R_ = [0.80, 1.15, 1.22, 1.20, 1.10, 0.95, 0.78, 0.60, 0.42]
        limb(p, C, R_, [WOODL, BRONZE, WOOD, WOODL, WOOD, BRONZE], 6, None, 0, ang=26, sq=1.30, c=[0.8, 0.9, 1.0, 1.05, 1.1, 1.05, 1.0, 1.0, 1.0], ph=0, tip=(6.7, 0, 2.9))
        A_ = np.array(C, float)[1:]
        F_ = cat(A_, 13)
        T_ = tangents(F_)
        for i in range(1, 11):                                                    # สันคลื่นแตกฟองไล่หลังโขน
            o, t = F_[i], T_[i]
            n_ = unit(V([-t[2], 0, t[0]]))
            rr = float(np.interp(i, range(14), np.interp(np.linspace(0, 1, 14), np.linspace(0, 1, 8), R_[1:]))) * 1.18
            k = 1.0 + 0.45 * math.sin(math.pi * i / 11)
            W = lambda a, b: tuple(o + t * a * k + n_ * (rr + b * k))[::2]          # noqa: E731,B023
            h_ = 0.31 if i % 2 else 0.22                                          # หนาสลับกัน แผ่นที่ซ้อนไม่กะพริบ
            p.prism([W(-0.95, -0.35), W(0.95, -0.35), W(1.12, 0.45), W(1.75, 1.15), W(0.72, 1.02), W(-0.10, 0.62)], -h_, h_, (BRONZE, VERD)[i % 2], (BRONZE, VERD)[i % 2], back=True, c=[0.75, 0.75, 1.0, 1.2, 1.1, 0.95])
        for (x, z), g, k in (((2.7, 4.3), 1, 1.0), ((1.4, 1.6), 1, 0.8)):          # คลื่นลูกเล็กแตกออกข้างหน้า
            limb(p, [(x - 1.0 * k, 0, z - 0.2 * k), (x + 0.8 * k, 0, z + 0.75 * k), (x + 1.9 * k, 0, z + 0.35 * k), (x + 1.9 * k, 0, z - 0.55 * k)], [0.55 * k, 0.48 * k, 0.36 * k, 0.24 * k], [BRONZE, WOODL], 4, None, 0, ang=30, ph=45, tip=(x + 1.2 * k, 0, z - 0.85 * k), c=1.0)
        gfloat(p, 6.35, 0.0, 4.55, 1.62, 8, 1.0, 2, 15, 12)
        with p.at(0.32, 0, 1.0, ry=17):                                           # ปลอกสำริดกับผ้าแดงคอโขน
            p.lathe([(1.50, -0.95), (1.72, -0.70), (1.72, -0.20), (1.52, 0.05)], SILK, 8, caps=(False, False), angle=30, c=[0.7, 1.0, 1.1, 0.9])
            p.lathe([(1.52, 0.02), (1.82, 0.20), (1.82, 0.42), (1.45, 0.62)], BRONZE, 8, caps=(False, False), angle=30)
            nk = [p.w([q])[0] for q in ((-0.5, -1.66, -0.45), (0.7, -1.62, -0.45), (1.62, -0.5, -0.45), (-0.4, 1.66, -0.45))]
    for (x, y, z), L, w, a in zip(nk, (-7.6, -5.8, -8.6, -6.6), (1.15, 1.0, 1.2, 1.1), (-14, -30, -60, 160)):          # ชายผ้าแดงพลิ้วตามกระแสน้ำ
        kelp(p, x, y, z, L, w, SILK, 4, 0.7, a, 1.05, True, (2.2, -0.5 if y < 0 else 0.5), tipc=0.85)
    for (x, y, z), L, a in zip(weed, (-3.6, -4.0, -5.6), (-20, 10, -40)):
        kelp(p, x, y, z, L, 0.85, WEED, 4, 0.5, a, 1.1, True)
    chain(p, rail, (7.2, -4.8, 0.8), 8, 0.40, IRON, 1.2, 1.3)
    for x, y, r_, h in ((-6.4, 3.0, 4.2, 5.4), (0.4, 0.2, 4.8, 4.6), (-5.4, -2.2, 4.2, 3.0), (7.2, -5.0, 1.9, 1.6)):
        chunk(p, x, y, -0.2, r_, h, STND, 7, c=(0.5, 0.9))
    with p.at(-2.4, 0.8, 0.0, rz=YAW):                                            # ซี่โครงยักษ์ประคองลำเรือ
        for x, sg, h, w in ((-4.8, -1, 9.5, 5.0), (-0.6, -1, 13.2, 5.6), (3.8, -1, 12.6, 4.4), (-2.8, 1, 12.8, 5.6), (2.2, 1, 14.4, 5.2)):
            limb(p, [(x, sg * 1.6, -0.6), (x + 0.2, sg * w, h * 0.26), (x + 0.5, sg * (w + 0.4), h * 0.60)], [0.55, 0.62, 0.46], [BONE, BONED, BONED, BONE] if sg < 0 else [BONED, BONE, BONE, BONED], 4, None, 0, ang=30, c=[0.6, 0.95, 1.05], ph=45, tip=(x + 1.0, sg * (w - 1.7), h))
    gx, gy, gz_ = P1[0] + 6.35 * math.cos(math.radians(YAW)), P1[1] + 6.35 * math.sin(math.radians(YAW)), P1[2] + 4.55
    p.glow(gx, gy, gz_, L_CY, 5.2, 1.6)
    p.glow(-4.0, -5.0, 12.0, L_EM, 7.0, 0.5)
    return p


if __name__ == "__main__":
    run(NAME, ROWS, REG)
