"""สถานที่สำคัญของ "กรุงเทพหลังรอยแยก" (ตาราง city_landmarks ใน docs/CITY.md)

ทุกชิ้นเป็นดีไซน์ของเราเองที่ได้แรงบันดาลใจจากเมืองจริง ไม่มีตรา ป้ายจริง หรือรูปเคารพ
เขตวัด/วังเป็นฉากหลังที่สมบูรณ์ ไม่แตกร้าว มีแต่โคมไฟอุ่น

รัน:      blender -b --factory-startup -P art/city/city_landmarks.py
บางชิ้น:  ONLY=bridge,spike blender ...      ตรวจหน้ากลับ/ซ้อนระนาบ: CHECK=1
"""
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lib"))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402

import city_landmarks_kit as K  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

NAME = "city_landmarks"
Mesh, lerp, rnd, TAU = K.Mesh, K.lerp, K.rnd, K.TAU

# ช่องสีต่อแถว: 0-19 ผิวด้าน, 20-23 มันวาว, 24-31 เรืองแสง
PAL = {
    "court": {
        0: "#6f6c69", 1: "#807b70", 2: "#524f59", 3: "#3f3d49", 4: "#74401f", 5: "#294a38", 6: "#5a2320", 7: "#43161a", 8: "#1d3a42", 9: "#76592a",
        10: "#4b3919", 11: "#120f19", 12: "#84502a", 13: "#365f48", 14: "#371820", 15: "#3b3943", 16: "#2b372b", 17: "#5d5a5c",
        20: "#7a5d2a", 21: "#523d1a", 22: "#4a141a", 23: "#24483a", 24: "#ffc56e", 25: "#a8642a", 26: "#6e3d1c", 27: "#c88a40"},
    "prang": {
        0: "#726f69", 1: "#827d72", 2: "#53505a", 3: "#3e3c48", 4: "#4a6858", 5: "#775058", 6: "#7c6437", 7: "#44586e", 8: "#17141f", 9: "#6f552a", 10: "#605d5f",
        20: "#7a5d2a", 21: "#523d1a", 24: "#ffc56e", 25: "#a8642a"},
    "posts": {
        0: "#6f6c68", 1: "#7f7a70", 2: "#524f59", 3: "#3f3d49", 4: "#73201c", 5: "#8c2c22", 6: "#4e1618", 7: "#76592a", 8: "#4b3919", 15: "#3b3943",
        20: "#7a5d2a", 21: "#523d1a", 22: "#6a1b1a", 24: "#ffc56e", 25: "#c06a26", 26: "#7a3a16"},
    "wing": {
        0: "#6d6a68", 1: "#7f7b74", 2: "#504e58", 3: "#3b3a46", 4: "#474550", 5: "#2c2a36", 6: "#5e4a32", 7: "#5f5d61",
        20: "#7a5d2a", 21: "#523d1a", 24: "#ffc98a", 25: "#a8642a", 26: "#cfe0ff", 27: "#54688e"},
    "hill": {
        0: "#1f3328", 1: "#2a4430", 2: "#35543a", 3: "#1a2a25", 4: "#47454f", 5: "#5b5862", 6: "#6f6c68", 7: "#7f7a70", 8: "#524f59", 9: "#76592a", 10: "#28483a",
        11: "#2b2530", 20: "#80622c", 21: "#523d1a", 24: "#ffc56e", 25: "#a8642a"},
    "bridge": {
        0: "#2c2c36", 1: "#5a5862", 2: "#43424d", 3: "#4c4b56", 4: "#6e6c70", 5: "#7f7b76", 6: "#33323d", 7: "#85805f", 8: "#3a3944", 9: "#76592a",
        20: "#80622c", 21: "#523d1a", 24: "#ffd08a", 25: "#c07c2a", 26: "#a87628", 27: "#8a5a20"},
    "dragon": {
        0: "#6d1c1a", 1: "#8a2a20", 2: "#4a1216", 3: "#79581f", 4: "#5e4318", 5: "#8a6a2c", 6: "#4c4a54", 7: "#605d64", 8: "#1c3f40", 9: "#275450", 10: "#30151a",
        20: "#86662c", 21: "#523d1a", 22: "#701a18", 23: "#1f4a48", 24: "#ff5a34", 25: "#c8371c", 26: "#ffd27a", 27: "#8a3a14", 28: "#fff0c0", 29: "#5a1a10"},
    "station": {
        0: "#6f6858", 1: "#837a64", 2: "#544e4a", 3: "#3f3c44", 4: "#35454a", 5: "#28343c", 6: "#1b1a24", 7: "#5f5a50", 8: "#3f5a50", 9: "#76592a", 10: "#2e2c38",
        11: "#14121b", 12: "#4a2622", 13: "#22303a", 20: "#7a5d2a", 21: "#523d1a", 24: "#ffc56e", 25: "#b86a26", 26: "#2b6f68", 27: "#7c2a38", 28: "#ffe4b8", 29: "#40548f", 30: "#643a18", 31: "#957a34"},
    "tower": {
        0: "#3d3f4e", 1: "#4c4e5c", 2: "#2b2c3a", 3: "#1c1d2a", 4: "#5a5b66", 5: "#33344a", 6: "#2a1a40", 7: "#3e2560", 8: "#17131f", 9: "#6a5530",
        20: "#1e2a44", 21: "#26304a", 22: "#1a2036", 24: "#ffc06a", 25: "#b0682a", 26: "#6a4020", 27: "#5a7aa0", 28: "#9a48ff", 29: "#5a259c", 30: "#d9a0ff", 31: "#ff4a3a"},
    "mirror": {
        0: "#1b1720", 1: "#2a2430", 2: "#4a141a", 3: "#7a5c28", 4: "#574219", 5: "#3a3640",
        20: "#8a6a30", 21: "#5a451c", 22: "#1c1822", 23: "#2a222e", 24: "#7fb4cc", 25: "#a9d6e6", 26: "#3f7f9e", 27: "#ffc56e", 28: "#d8f2ff"},
    "ring": {
        0: "#4a4650", 1: "#6b6763", 2: "#39353f", 3: "#5b2622", 4: "#73402a", 5: "#2a2732", 6: "#76592a", 7: "#53505a", 8: "#8a7f68", 9: "#3f1d20",
        20: "#7a5d2a", 21: "#523d1a", 22: "#6a1b1a", 24: "#ffb35a", 25: "#c05a22", 26: "#8a3a18"},
    "sky": {
        0: "#5b5d66", 1: "#6e7078", 2: "#43454f", 3: "#30323c", 4: "#22232d", 5: "#7a7c82", 6: "#27455a", 7: "#7a6428", 8: "#1c1d26", 9: "#50525c", 10: "#5e2a26", 11: "#2f5a56",
        20: "#1d2b40", 21: "#6c7078", 22: "#23405a", 24: "#e6f2ff", 25: "#ffc97a", 26: "#4fb6c8", 27: "#8fb4d8", 28: "#ff4a3a", 29: "#c98a3a", 30: "#3a6a86", 31: "#d8743a"},
}
ROW = {k: i for i, k in enumerate(PAL)}
PIECES = {}


def piece(row):
    def deco(fn):
        PIECES[fn.__name__] = (row, fn)
        return fn
    return deco


# ================================================================ ลานยอดทอง
def wall_lamp(m, x, y, z, deg):
    """โคมทองเล็กติดผนัง"""
    t = Mesh()
    t.box(-0.07, 0.07, -0.30, 0.0, -0.06, 0.02, 21, skip="n")
    t.prism(K.circle(0.13, 6), [(0.02, 0.7), (0.10, 1.0), (0.38, 1.0), (0.46, 1.25), (0.62, 0.15)], [21, 24, 21, 21], at=(0, -0.24), cap=(False, True))
    return m.merge(t, deg, (x, y, z))


@piece("court")
def court_wall():
    m = Mesh()
    prof = [(0.62, 0), (0.62, 0.40), (0.50, 0.58), (0.42, 0.62), (0.42, 1.30), (0.42, 2.06), (0.55, 2.18), (0.55, 2.40), (0.32, 2.44)]
    sl = [2, 2, 1, 0, 0, 1, 1, 2]
    n = len(prof)
    xs = [-6, -5.55, -4.4, -3.0, -1.6, -0.45, 0.45, 1.6, 3.0, 4.4, 5.55, 6]

    def ring(x):
        return [(x, y, z) for y, z in prof] + [(x, -y, z) for y, z in reversed(prof)]

    def kf(p):                                       # คราบฝนไหล: เข้มที่โคนและใต้บัว
        return (0.80 + 0.20 * K.smooth(p[2] / 1.4)) * (0.90 + 0.10 * rnd(p[0], 7, p[1] > 0))
    m.loops([ring(x) for x in xs], lambda r, i: sl[i] if i < n - 1 else (2 if i == n - 1 else sl[2 * n - 2 - i] if i < 2 * n - 1 else None), kf, cap=(True, True), capslot=0)
    for i in range(12):                              # ใบเสมา
        x = -5.5 + i
        o = [(-0.33, 0), (0.33, 0), (0.39, 0.22), (0.43, 0.44), (0.31, 0.70), (0, 0.98), (-0.31, 0.70), (-0.43, 0.44), (-0.39, 0.22)]
        m.slab([(x + a, 2.42 + b) for a, b in o], -0.19, 0.19, 0, edge=1, k=[0.82, 0.82, 0.9, 0.95, 1, 1, 1, 0.95, 0.9], ke=0.95)
    for x, w in ((-6, 0.45), (0, 0.45), (6, 0.45)):  # เสาอิงหัวบัว (ปลายสองข้างเป็นครึ่งเสา ต่อแผ่นถัดไปพอดี)
        a, b = max(-6, x - w), min(6, x + w)
        for sg in (-1, 1):
            y0, y1 = (-0.60, -0.40) if sg < 0 else (0.40, 0.60)
            m.box(a, b, y0, y1, 0.58, 2.08, 0, skip="bt" + ("n" if sg < 0 else "s"), k=0.86, kt=0.98)
            ya, yb = (-0.70, -0.40) if sg < 0 else (0.40, 0.70)
            m.box(a - (0.08 if x > -6 else 0), b + (0.08 if x < 6 else 0), ya, yb, 2.06, 2.46, 1, skip="n" if sg < 0 else "s")
    for sg, deg in ((-1, 0), (1, 180)):
        for x in (-3, 3):
            wall_lamp(m, x, 0.42 * sg, 1.55, deg)
    lamps = [(x, 0.8 * sg, 1.75, 2.4, 0.75) for x in (-3, 3) for sg in (-1, 1)]
    return dict(chunks=[m.chunk()], fin=dict(reach=1.6, k=0.75, lamps=lamps), meta=dict(box=[6, 0.62], h=3.4, light=dict(color="#ffc56e", z=1.8, range=7)))


@piece("court")
def court_gate():
    m = Mesh()
    m.prism(K.redent(4.5, 1.95, 0.22, 2), [(0, 1), (0.42, 1), (0.60, 0.965, 0.93)], [2, 2], [0.8, 0.95, 0.9], capslot=2)
    for sg in (-1, 1):                               # ปีกข้างเตี้ย รับหัวกำแพง
        q = K.redent(0.78, 1.15, 0.13, 1)
        m.prism(q, [(0.60, 1), (2.9, 1), (3.06, 1.14), (3.30, 1.14), (3.40, 0.94), (3.66, 0.62), (3.84, 0.66)], [0, 1, 1, 17, 0, 1], [0.78, 0.96, 1, 1, 0.9, 0.95, 1], at=(3.55 * sg, 0), cap=(False, True), capslot=1)
        m.prism(K.redent(0.40, 0.40, 0.09, 1), [(3.84, 1), (4.10, 0.82), (4.24, 1.08), (4.36, 1.08), (4.70, 0.50), (5.45, 0.06)], [0, 1, 1, 9, 9], at=(3.55 * sg, 0), cap=(False, False))
    b = K.redent(2.85, 1.60, 0.20, 2)
    m.prism(b, [(0.60, 1), (2.4, 1), (4.42, 1)], [0, 0], [0.78, 0.96, 0.92], cap=(False, False))
    m.prism(b, [(4.40, 1.0), (4.62, 1.10, 1.16), (4.86, 1.10, 1.16), (4.96, 1.0, 1.02)], [1, 1, 1], [0.9, 1, 1, 0.9], capslot=17)
    for deg in (0, 180):                             # บานประตูปิดตาย มีคานขัด
        t = Mesh()
        a = K.arch(2.7, 3.25, 1.85)
        t.merge(K.frame(a, 0.58, 0.34, 1, None, k=0.96, inset=0.02))
        t.merge(K.frame(a, 0.17, 0.48, 9, 22, k=1.0, inset=0.10))
        t.merge(K.frame([(x * 1.40, z * 1.115) for x, z in a], 0.20, 0.24, 9, None, crest=0.40))
        for x in (-0.68, 0.68):
            for z in (0.50, 1.32, 2.06):
                w, h = 0.44, 0.27
                t.poly([(x - w, -0.17, z - h), (x + w, -0.17, z - h), (x + w, -0.17, z + h), (x - w, -0.17, z + h)], 9, 0.85)
                w, h = 0.35, 0.18
                t.poly([(x - w, -0.23, z - h), (x + w, -0.23, z - h), (x + w, -0.23, z + h), (x - w, -0.23, z + h)], 7, 0.9)
        t.box(-0.06, 0.06, -0.28, -0.10, 0.0, 2.8, 9, skip="nb")
        for z in (0.82, 1.60):
            t.box(-1.30, 1.30, -0.42, -0.24, z, z + 0.20, 6, skip="n", k=0.9)
        for x in (-2.28, 2.28):
            wall_lamp(t, x, 0, 2.25, 0)
        m.merge(t, deg, (0, -1.60 if deg == 0 else 1.60, 0.60))
    # ยอดทรงมงกุฎเรียบ: หกชั้นลดหลั่นแอ่นเข้า
    zs = [4.96, 5.52, 6.04, 6.52, 6.94, 7.30, 7.62]
    hx = [2.45, 1.86, 1.42, 1.09, 0.84, 0.64, 0.48]
    hy = [1.52, 1.27, 1.06, 0.88, 0.72, 0.58, 0.46]
    for i in range(6):
        z, h, a, c = zs[i], zs[i + 1] - zs[i], hx[i], hy[i]
        p = K.redent(a, c, min(a, c) * 0.13, 2)
        m.prism(p, [(z, 0.90), (z + h * 0.36, 0.86), (z + h * 0.58, 1.07), (z + h * 0.74, 1.07), (z + h, hx[i + 1] * 0.9 / a, hy[i + 1] * 0.9 / c)], [0, 1, 9, 17], [0.7, 0.8, 1, 1, 0.85], cap=(False, False))
        q = 0.52 - 0.055 * i
        for ax, ay in ((-1, -1), (0, -1), (1, -1), (1, 1), (0, 1), (-1, 1)):    # กระจัง
            x, y = ax * (a * 1.07 - 0.10), ay * (c * 1.07 - 0.03)
            w = q * (0.30 if ax else 0.42)
            hh = q * (1.0 if ax else 1.25)
            m.slab([(x - w, z + h * 0.72), (x + w, z + h * 0.72), (x + w * 1.2, z + h * 0.72 + hh * 0.42), (x, z + h * 0.72 + hh), (x - w * 1.2, z + h * 0.72 + hh * 0.42)], y - 0.045, y + 0.045, 9)
    ch = [m.chunk()]
    ch.append(S.lathe([(0.43, 0), (0.50, 0.08), (0.40, 0.18), (0.31, 0.28), (0.36, 0.35), (0.26, 0.44), (0.29, 0.50), (0.19, 0.59), (0.20, 0.64), (0.10, 0.76), (0.05, 1.05), (0.0, 1.40)], 20, 10, (0, 0, 7.60)))
    lamps = [(x, 1.9 * sg, 2.95, 2.4, 0.8) for x in (-2.28, 2.28) for sg in (-1, 1)]
    return dict(chunks=ch, fin=dict(reach=2.0, k=0.8, lamps=lamps), meta=dict(box=[4.5, 1.95], h=9, light=dict(color="#ffc56e", z=2.9, range=9)))


@piece("court")
def court_chedi():
    G, D = 20, 21
    pr = [(6.0, 0), (6.0, 0.42), (5.72, 0.55), (5.72, 0.72), (5.30, 0.74), (5.22, 1.45), (5.45, 1.58), (5.45, 1.86), (5.05, 1.92)]
    base = S.lathe(pr, 0, 32, fslots=[2, 2, 2, 17, 0, 1, 1, 2])
    pr = [(5.0, 1.90), (4.92, 2.10), (4.55, 2.42), (4.62, 2.80), (4.92, 3.05), (4.92, 3.22), (4.34, 3.28), (4.26, 3.45), (3.98, 3.72), (4.05, 4.05), (4.32, 4.28), (4.32, 4.44), (3.84, 4.50),
          (3.78, 4.64), (3.55, 4.88), (3.62, 5.16), (3.84, 5.36), (3.84, 5.50), (3.44, 5.56)]
    rings = S.lathe(pr, G, 32, fslots=[D, G, G, G, G, D, D, G, G, G, G, D, D, G, G, G, G, D])
    pr = [(3.42, 5.54), (3.46, 5.72), (3.24, 6.05), (2.94, 6.65), (2.76, 7.4), (2.66, 8.2), (2.52, 8.9), (2.26, 9.45), (1.80, 9.86), (1.15, 10.10)]
    bell = S.lathe(pr, G, 32, angle=50)
    band = S.lathe([(2.80, 7.32), (2.92, 7.36), (2.92, 7.58), (2.76, 7.62)], D, 32)
    m = Mesh()
    sq = K.redent(1.32, 1.32, 0.16, 1)
    m.prism(sq, [(9.86, 0.86), (10.10, 0.86), (10.22, 1.0), (10.40, 1.0), (10.46, 0.86), (10.86, 0.86), (10.98, 1.04), (11.18, 1.04)], [D, G, G, D, G, G, G], capslot=D)
    for i in range(10):                              # เสาหารรอบคอระฆัง
        a = TAU * i / 10
        K.rod(m, (0.92 * math.cos(a), 0.92 * math.sin(a), 11.1), (0.88 * math.cos(a), 0.88 * math.sin(a), 11.95), 0.10, 9, 4)
    ch = [base, rings, bell, band]
    sp = [(0.62, 11.1), (0.62, 11.9)]                # ปล้องไฉน
    z, r = 11.88, 1.16
    for i in range(12):
        h = 0.50 - 0.018 * i
        sp += [(r * 0.90, z), (r, z + h * 0.30), (r * 0.97, z + h * 0.62), (r * 0.80, z + h * 0.92)]
        z += h
        r *= 0.888
    sp += [(r * 1.0, z), (r * 1.05, z + 0.15), (0.16, z + 1.35), (0.10, z + 1.85), (0.20, z + 2.02), (0.22, z + 2.16), (0.09, z + 2.34), (0.0, 20.0)]
    ch.append(S.lathe(sp, G, 16, angle=32))
    for i in range(16):                              # กลีบบัวรอบฐานทอง
        a = 360 * i / 16
        t = Mesh()
        o = [(-0.62, 0), (0.62, 0), (0.70, 0.30), (0, 1.02), (-0.70, 0.30)]
        t.poly([(x, 0, zz) for x, zz in o], 9, [0.7, 0.7, 0.9, 1, 0.9])
        t.poly([(x * 0.55, -0.05, 0.10 + zz * 0.6) for x, zz in o], 10)
        t.warp(lambda x, y, zz: (x, y - 5.06 - 0.26 * math.sin(zz * 1.8), 1.88 + zz))
        m.merge(t, a)
    for i in range(8):                               # โคมส่องฐาน
        a = 360 * i / 8 + 22.5
        t = Mesh()
        t.prism(K.circle(0.20, 6), [(0, 1.2), (0.12, 1.0), (0.42, 1.0), (0.52, 1.3), (0.70, 0.2)], [21, 24, 21, 21], cap=(False, True), at=(0, -5.50))
        m.merge(t, a, (0, 0, 0.72))
    ch.append(m.chunk())
    lamps = [(5.4 * math.sin(math.radians(45 * i + 22.5)), -5.4 * math.cos(math.radians(45 * i + 22.5)), 1.3, 2.6, 0.8) for i in range(8)]
    return dict(chunks=ch, fin=dict(reach=2.4, k=0.7, lamps=lamps, fade=(10, 20, 0.8)), meta=dict(r=6, h=20, light=dict(color="#ffcf80", z=2.5, range=14)))


def tier_roofs(m, ch, tiers, field, border, red, gold, end, teeth, chofa_h, th=0.16, lift=0.20, one_end=False, x_in=0.0, tooth=0.40, curl=0.8, relief=True, zb=None, strip=1.15, wall=0.42):
    """หลังคาซ้อนชั้นตามสันแกน x  tiers = [(ครึ่งยาว, สันสูง, ชายคา, ครึ่งกว้าง)] จากนอกสุด (ต่ำ) เข้าใน (สูง)
    one_end = ทำด้าน +x ด้านเดียว (มุขที่เสียบเข้าตัวอาคาร) เริ่มที่ x_in"""
    for i, (L, zr, ze, W) in enumerate(tiers):
        sl = K.Slope(zr, ze, W)
        top = i == len(tiers) - 1
        inner = x_in if top else tiers[i + 1][0] - 0.40
        sides = (1,) if one_end else (-1, 1)
        if top and not one_end:
            spans = [(-L, L, (True, True))]
        else:
            spans = [((inner, L, (False, True)) if s > 0 else (-L, -inner, (True, False))) for s in sides]
        for a, b, e in spans:
            K.roof_leaf(m, sl, a, b, 0.0, 0.56, lift, field, border, e, 3, th, strip, 14 if i == 0 else None)
            K.roof_leaf(m, sl, a, b, 0.50, 1.0, 0.0, field, border, e, 3, th, strip, 14)
        if not top:                                  # ชายคาต่อเนื่องใต้หลังคาชั้นบน + คอสองปิดช่อง
            a, b = (x_in if one_end else -inner), inner
            up = K.Slope(tiers[i + 1][1], tiers[i + 1][2], tiers[i + 1][3])
            y = tiers[i + 1][3] - wall
            K.roof_leaf(m, sl, a, b, max(0.5, (y - 0.12) / W), 1.0, 0.0, field, border, (False, False), 2, th, strip, 14)
            L2 = tiers[i + 1][0] - 0.3
            for sg in (-1, 1):
                q = [(a if one_end else -L2, y * sg, sl.at(y) - 0.05), (L2, y * sg, sl.at(y) - 0.05), (L2, y * sg, up.at(y) - 0.10), (a if one_end else -L2, y * sg, up.at(y) - 0.10)]
                m.poly(q if sg < 0 else q[::-1], red, [1, 1, 0.6, 0.6])
        for s in sides:
            tn = teeth if i == 0 else max(3, teeth - 1)
            K.bargeboard(m, sl, s * (L - 0.02), s, 0.0, 0.56, lift, gold, tn, 0.18, 0.10, 0.36, tooth, curl * 0.8)
            K.bargeboard(m, sl, s * (L - 0.02), s, 0.52, 1.0, 0.0, gold, tn - 1, 0.18, 0.10, 0.36, tooth, curl)
            K.pediment(m, sl, s * L, s, (zb if zb else ze + 0.45) if i == 0 else tiers[i - 1][1] - (tiers[i - 1][1] - tiers[i - 1][2]) * 0.75, end, gold, relief=relief and i == 0, inset=0.42, border=9)
            ch.append(K.chofa(s * (L + 0.02), zr + lift + 0.05, s, chofa_h * (1 if top else 0.86), 20, 0.15 * chofa_h / 1.9 + 0.02))
    return m


def door(w, h, sp, lit, gold=9, trim=1, leafs=7, crest=0.4, big=False):
    """ช่องประตู/หน้าต่างซุ้มยอดแหลม  lit = ช่องสีไฟในห้อง (มีลูกกรงทับ) หรือ None = บานปิดเขียนลายทอง"""
    t = Mesh()
    a = K.arch(w, h, sp, "point" if big else "low")
    t.merge(K.frame(a, w * 0.14, 0.22, gold, None, inset=0.02, crest=crest))
    if big:
        t.merge(K.frame(K.grow(a, w * 0.14), w * 0.12, 0.12, trim, None, crest=crest * 1.5))
    if lit is None:
        t.poly([(x, -0.10, z) for x, z in reversed(a)], leafs)
        for z in (sp * 0.28, sp * 0.74):
            for x in (-w * 0.25, w * 0.25):
                q, r = w * 0.15, sp * 0.17
                t.poly([(x - q, -0.15, z), (x, -0.15, z - r), (x + q, -0.15, z), (x, -0.15, z + r)], gold, 0.9)
    else:
        t.poly([(x, -0.10, z) for x, z in reversed(a)], lit, lambda p: 1.0 - 0.55 * p[2] / h)
        t.box(-w * 0.05, w * 0.05, -0.17, -0.1, 0, h * 0.94, leafs, skip="nbt")
        for z in (sp * 0.36, sp * 0.78):
            t.box(-w * 0.5, w * 0.5, -0.17, -0.1, z, z + w * 0.09, leafs, skip="nwe")
    return t


@piece("court")
def court_hall():
    m, ch = Mesh(), []
    # ฐานสองชั้น + ชานมุข + บันได
    m.box(-10.7, 10.7, -4.9, 4.9, 0, 0.42, 2, k=0.8, kt=0.95)
    m.box(-10.35, 10.35, -4.62, 4.62, 0.42, 1.0, 0, skip="bt", k=0.75, kt=0.95)
    m.box(-10.5, 10.5, -4.78, 4.78, 1.0, 1.25, 1, skip="", sl={"t": 15})
    for sg in (-1, 1):
        t = Mesh()
        t.box(-2.9, 2.9, -5.45, -4.78, 0, 1.0, 0, skip="bnt", k=0.75, kt=0.95)
        t.box(-3.0, 3.0, -5.55, -4.78, 1.0, 1.25, 1, skip="n", sl={"t": 15})
        for i in range(3):
            t.box(-1.5, 1.5, -6.0 + 0.16 * i, -5.45, 0.31 * i, 0.31 * (i + 1), 17, skip="nb", k=0.85 + 0.05 * i)
        m.merge(t, 0 if sg < 0 else 180)
    # ตัวอาคาร
    m.box(-8.2, 8.2, -3.0, 3.0, 1.25, 7.4, 0, skip="bt", k=0.95, kt=0.8)
    for x0, x1 in ((-8.28, -1.25), (1.25, 8.28)):
        m.box(x0, x1, -3.16, 3.16, 1.25, 1.72, 1, skip="b")
    for sg, deg in ((-1, 0), (1, 180)):
        m.merge(door(1.7, 3.6, 2.5, 27, big=True, crest=0.6), deg, (0, 3.0 * sg, 1.25))
        for i, x in enumerate((-6.75, -4.55, 4.55, 6.75)):
            m.merge(door(1.1, 2.5, 1.8, 25 if (i + (sg > 0)) % 3 != 1 else None), deg, (x, 3.0 * sg, 2.3))
        m.merge(door(1.2, 2.7, 1.95, 25 if sg < 0 else 26), 90 * -sg, (-8.2 * sg, 0, 2.2))
    # เสาระเบียง + คานรับชายคา
    for x in (-9.6, -7.2, -4.8, 4.8, 7.2, 9.6):
        for y in (-4.1, 4.1):
            K.column(m, x, y, 1.25, 5.92, 0.60, 0, 9, 1)
    for sg in (-1, 1):
        for y in (-1.4, 1.4):
            K.column(m, 9.6 * sg, y, 1.25, 6.4, 0.60, 0, 9, 1)
        for x in (-2.2, -1.0, 1.0, 2.2):
            K.column(m, x, 4.95 * sg, 1.25, 6.05, 0.46, 0, 9, 1)
        y0, y1 = sorted((3.92 * sg, 4.28 * sg))
        m.box(-9.85, 9.85, y0, y1, 5.90, 6.16, 6, skip="t", k=0.8)
        x0, x1 = sorted((9.4 * sg, 9.8 * sg))
        m.box(x0, x1, -3.6, 3.6, 6.38, 6.74, 9, skip="t", k=0.8)
        y0, y1 = sorted((4.78 * sg, 5.12 * sg))
        m.box(-2.42, 2.42, y0, y1, 6.03, 6.34, 9, skip="", k=0.8)
    tier_roofs(m, ch, [(10.35, 11.35, 5.7, 5.25), (7.75, 12.65, 7.2, 4.45), (5.05, 13.95, 8.75, 3.65)], 4, 5, 6, 9, 6, 6, 1.82, zb=6.72, curl=0.75)
    p, pc = Mesh(), []                               # มุขหน้า/หลัง (สันตาม y)
    tier_roofs(p, pc, [(5.48, 9.1, 5.85, 2.85), (4.7, 10.1, 6.95, 2.25)], 4, 5, 6, 9, 6, 5, 1.45, one_end=True, x_in=2.0, tooth=0.32, curl=0.6, zb=6.35, strip=1.0)
    for deg in (-90, 90):
        m.merge(p, deg)
        ch += [K.turn(c, deg) for c in pc]
    lamps = []
    for sg in (-1, 1):
        for x in (-1.6, 1.6):
            K.lantern(m, x, 4.95 * sg, 6.0, 0.27, 0.72, 24, 21)
            lamps.append((x, 4.8 * sg, 5.6, 3.2, 0.9))
        lamps.append((0, 3.4 * sg, 2.6, 3.8, 0.9))
    ch.append(m.chunk())
    return dict(chunks=ch, fin=dict(reach=3.2, k=0.85, lamps=lamps, rays=12), meta=dict(box=[11, 6], h=16, light=dict(color="#ffc56e", z=4.5, range=12)))


@piece("court")
def court_hall_b():
    m, ch = Mesh(), []
    m.box(-5.8, 5.8, -3.8, 3.8, 0, 0.35, 2, k=0.8, kt=0.95)
    m.box(-5.55, 5.55, -3.55, 3.55, 0.35, 0.72, 0, skip="bt", k=0.75, kt=0.95)
    m.box(-5.65, 5.65, -3.65, 3.65, 0.72, 0.92, 1, skip="", sl={"t": 15})
    for sg in (-1, 1):
        t = Mesh()
        for i in range(2):
            t.box(-1.1, 1.1, -4.0 + 0.12 * i, -3.65, 0.36 * i, 0.36 * (i + 1), 17, skip="nb", k=0.85 + 0.07 * i)
        m.merge(t, 0 if sg < 0 else 180)
    m.box(-4.2, 4.2, -2.1, 2.1, 0.92, 5.2, 0, skip="bt", k=0.95, kt=0.8)
    for x0, x1 in ((-4.34, -0.98), (0.98, 4.34)):
        m.box(x0, x1, -2.24, 2.24, 0.92, 1.26, 1, skip="b")
    for sg, deg in ((-1, 0), (1, 180)):
        m.merge(door(1.3, 2.6, 1.85, 27, big=True, crest=0.45), deg, (0, 2.1 * sg, 0.92))
        for i, x in enumerate((-2.75, 2.75)):
            m.merge(door(0.95, 1.9, 1.35, 25 if (i + (sg > 0)) % 2 == 0 else None), deg, (x, 2.1 * sg, 1.7))
        m.merge(door(1.0, 2.0, 1.4, 25 if sg > 0 else None), 90 * -sg, (-4.2 * sg, 0, 1.6))
    for x in (-5.0, -3.05, -1.25, 1.25, 3.05, 5.0):
        for y in (-3.0, 3.0):
            K.column(m, x, y, 0.92, 4.22, 0.44, 0, 9, 1)
    for sg in (-1, 1):
        for y in (-1.0, 1.0):
            K.column(m, 5.0 * sg, y, 0.92, 4.55, 0.44, 0, 9, 1)
        y0, y1 = sorted((2.86 * sg, 3.14 * sg))
        m.box(-5.2, 5.2, y0, y1, 4.20, 4.40, 6, skip="t", k=0.8)
        x0, x1 = sorted((4.86 * sg, 5.16 * sg))
        m.box(x0, x1, -2.6, 2.6, 4.52, 4.80, 9, skip="t", k=0.8)
    tier_roofs(m, ch, [(5.57, 7.75, 4.02, 3.55), (4.12, 8.7, 5.3, 2.9), (2.65, 9.62, 6.5, 2.28)], 13, 12, 6, 9, 8, 5, 1.2, th=0.13, lift=0.15, tooth=0.30, curl=0.5, zb=4.8, strip=0.9, wall=0.32)
    for sg in (-1, 1):
        for x in (-2.15, 2.15):
            K.lantern(m, x, 3.0 * sg, 4.15, 0.22, 0.60, 24, 21)
    ch.append(m.chunk())
    lamps = [(x, 2.9 * sg, 3.8, 2.6, 0.9) for x in (-2.15, 2.15) for sg in (-1, 1)] + [(0, 2.5 * sg, 1.9, 2.8, 0.9) for sg in (-1, 1)]
    return dict(chunks=ch, fin=dict(reach=2.4, k=0.85, lamps=lamps, rays=12), meta=dict(box=[6, 4], h=11, light=dict(color="#ffc56e", z=3.5, range=9)))


# ================================================================ ปรางค์เปลือกหอย
CHIPS = (4, 5, 6, 7)


def shell_tiers(m, z0, z1, h0, h1, n, plan, flare=0.05, bow=1.0, chips=0.0, seed=0, ledge=2, k0=1.0):
    """ชั้นซ้อนถี่: ทุกชั้นผายปากเล็กน้อยแล้วหดเข้า  chips = ระยะห่างดอกกระเบื้อง (0 = ไม่มี)"""
    hs = [lerp(h0, h1, (i / n) ** bow) for i in range(n + 1)]
    dz = (z1 - z0) / n
    for i in range(n):
        a, b, z = hs[i], hs[i + 1], z0 + i * dz
        c = a * (1 + flare)
        tone = (0, 0, 10)[i % 3]
        m.prism(plan, [(z, a), (z + dz * 0.72, c), (z + dz, b)], [tone, ledge], [0.72 * k0, 1.0 * k0, 0.74 * k0], cap=(False, False))
        if chips:
            hw = max(abs(p[0]) for p in plan if abs(abs(p[1]) - 1) < 1e-6)
            ln = 2 * hw * a
            q = max(1, int(ln / chips))
            for s in range(4):
                t = Mesh()
                for j in range(q):
                    x = (j + 0.5) / q * ln - ln / 2
                    w = dz * 0.26
                    za, zb = z + dz * 0.10, z + dz * 0.62
                    ya, yb = -lerp(a, c, 0.14) - 0.05, -lerp(a, c, 0.86) - 0.05
                    t.poly([(x, ya, za), (x + w, (ya + yb) / 2, (za + zb) / 2), (x, yb, zb), (x - w, (ya + yb) / 2, (za + zb) / 2)], CHIPS[int(rnd(seed, i, j) * 4)] if j % 2 == i % 2 else 1, 0.95)
                m.merge(t, 90 * s)


def stair(m, y0, z0, y1, z1, w, side, slots=(10, 3), n=9, rail=0.28):
    """บันไดชัน มีพนักสองข้าง (ด้านหน้า -Y ไต่จาก y0,z0 ขึ้นไป y1,z1)"""
    t = Mesh()
    for i in range(n):
        a, b = i / n, (i + 1) / n
        ya, yb, za, zb = lerp(y0, y1, a), lerp(y0, y1, b), lerp(z0, z1, a), lerp(z0, z1, b)
        t.poly([(-w / 2, ya, za), (w / 2, ya, za), (w / 2, ya, zb), (-w / 2, ya, zb)], slots[1], 0.9)
        t.poly([(-w / 2, ya, zb), (w / 2, ya, zb), (w / 2, yb, zb), (-w / 2, yb, zb)], slots[0], 1.0)
    h = (z1 - z0) / n + 0.42
    for s in (-1, 1):
        xa, xb = sorted((s * w / 2, s * (w / 2 + rail)))
        p = [(y0 - 0.12, z0), (y1, z0), (y1, z1 + h), (y0 - 0.12, z0 + h)]
        for x, d in ((xa, -1), (xb, 1)):
            q = [(x, a, b) for a, b in p]
            t.poly(q if d > 0 else q[::-1], 0, [0.75, 0.75, 1, 1] if d > 0 else [1, 1, 0.75, 0.75])
        t.poly([(xa, p[0][0], p[0][1]), (xb, p[0][0], p[0][1]), (xb, p[3][0], p[3][1]), (xa, p[3][0], p[3][1])], 1)
        t.poly([(xa, p[3][0], p[3][1]), (xb, p[3][0], p[3][1]), (xb, p[2][0], p[2][1]), (xa, p[2][0], p[2][1])], 1)
    m.merge(t, side)


def trident(m, z, h, r):
    """ยอดนภศูลแบบของเรา: ดอกตูมกลางล้อมด้วยใบมีดบัวสามกลีบ"""
    m.prism(K.circle(1, 6), [(z, r * 0.9), (z + h * 0.10, r * 1.15), (z + h * 0.20, r * 0.45), (z + h * 0.42, r * 0.62), (z + h, 0.012)], [20, 21, 20, 20], cap=(False, False))
    for i in range(3):
        t = Mesh()
        o = [(0.2 * r, h * 0.16), (1.3 * r, h * 0.26), (1.9 * r, h * 0.46), (1.55 * r, h * 0.74), (1.45 * r, h * 0.48), (0.95 * r, h * 0.34), (0.2 * r, h * 0.26)]
        t.slab([(a, z + b) for a, b in o], -0.05, 0.05, 20, edge=-1)
        m.merge(t, 120 * i + 90)


def niche_level(m, z0, z1, h, w, out, seed=0):
    """ชั้นเรือนธาตุ: ซุ้มสี่ทิศเว้นว่าง (ไม่มีรูปใด ๆ) มีโคมเล็กในซุ้ม"""
    H = z1 - z0
    m.prism(K.redent(h, h, h * 0.12, 2), [(z0, 1.12), (z0 + H * 0.10, 1.12), (z0 + H * 0.16, 1.0), (z0 + H * 0.84, 0.97), (z0 + H * 0.92, 1.12), (z1, 1.12)], [1, 2, 0, 1, 1], [0.8, 1, 0.8, 0.95, 1, 0.9], capslot=2)
    for s in range(4):
        t = Mesh()
        y = -h - out
        t.box(-w / 2, w / 2, y, -h + 0.05, z0 + H * 0.08, z0 + H * 0.60, 0, skip="bn", k=0.85, kt=1)
        a = [(x, z + z0 + H * 0.12) for x, z in K.arch(w * 0.52, H * 0.46, H * 0.28, "low")]
        t.poly([(x, y - 0.06, z) for x, z in reversed(a)], 8)
        g = w * 0.10
        t.poly([(-g, y - 0.13, z0 + H * 0.14), (g, y - 0.13, z0 + H * 0.14), (g * 1.2, y - 0.13, z0 + H * 0.24), (0, y - 0.13, z0 + H * 0.32), (-g * 1.2, y - 0.13, z0 + H * 0.24)], 24)
        o = [(-w * 0.62, z0 + H * 0.58), (w * 0.62, z0 + H * 0.58), (w * 0.34, z0 + H * 0.84), (0, z0 + H * 1.12), (-w * 0.34, z0 + H * 0.84)]
        t.slab(o, y - 0.17, y + 0.10, 9, edge=9)
        o = [(-w * 0.42, z0 + H * 0.62), (w * 0.42, z0 + H * 0.62), (w * 0.20, z0 + H * 0.82), (0, z0 + H * 0.99), (-w * 0.20, z0 + H * 0.82)]
        t.poly([(x, y - 0.24, z) for x, z in o], CHIPS[s % 4 if seed == 0 else (s + 2) % 4], 0.95)
        m.merge(t, 90 * s)


def cob(m, z0, z1, env, n, plan, leaf_h, chip=True):
    """ยอดฝักข้าวโพดเป็นปล้อง มีกลีบขนุนตามมุม"""
    zs = [z0 + (z1 - z0) * (i / n) ** 0.94 for i in range(n + 1)]
    for i in range(n):
        a, b, z, dz = env(i / n), env((i + 1) / n), zs[i], zs[i + 1] - zs[i]
        m.prism(plan, [(z, a * 0.90), (z + dz * 0.66, a * 1.03), (z + dz, b * 0.90)], [CHIPS[i % 4] if chip and i % 3 == 1 else (0 if i % 2 else 10), 2], [0.68, 1.0, 0.72], cap=(False, False))
        for s in range(4):
            t = Mesh()
            w = a * 0.17
            y = -a * 1.05
            hh = leaf_h * (1 - 0.35 * i / n)
            for x in (-a * 0.62, 0, a * 0.62):
                t.poly([(x - w, y, z + dz * 0.40), (x + w, y, z + dz * 0.40), (x, y - 0.04 * a, z + dz * 0.40 + hh)], 1)
                t.poly([(x + w, y, z + dz * 0.40), (x - w, y, z + dz * 0.40), (x, y - 0.04 * a, z + dz * 0.40 + hh)], 2)
            m.merge(t, 90 * s)


@piece("prang")
def prang_main():
    m = Mesh(facet=0.18)
    u = K.redent(1, 1, 0.115, 2)
    m.prism(u, [(0, 8.1), (0.55, 8.1), (0.75, 7.85)], [2, 2], [0.8, 0.95, 0.95], cap=(False, False))
    shell_tiers(m, 0.75, 3.1, 7.75, 7.35, 3, u, 0.022, chips=1.15, seed=1)
    m.prism(u, [(3.1, 7.35), (3.12, 7.62), (3.42, 7.62), (3.44, 7.3), (3.12, 7.28), (3.12, 6.4)], [1, 1, 1, 0, 10], [0.7, 0.9, 1, 0.8, 0.9], cap=(False, False))
    shell_tiers(m, 3.12, 6.75, 6.45, 5.45, 5, u, 0.026, chips=1.05, seed=2)
    m.prism(u, [(6.75, 5.45), (6.77, 5.70), (7.05, 5.70), (7.07, 5.42), (6.78, 5.40), (6.78, 4.7)], [1, 1, 1, 0, 10], [0.7, 0.9, 1, 0.8, 0.9], cap=(False, False))
    shell_tiers(m, 6.78, 13.4, 4.75, 2.95, 9, u, 0.035, bow=0.82, chips=0.95, seed=3)
    niche_level(m, 13.4, 18.1, 2.45, 2.3, 0.55)
    env = lambda t: 2.22 * (1 - 0.80 * t ** 2.6)  # noqa: E731
    cob(m, 18.1, 28.2, env, 10, u, 0.75)
    m.prism(u, [(28.2, 0.50), (28.45, 0.62), (28.6, 0.30)], [9, 9], cap=(False, True))
    trident(m, 28.5, 2.5, 0.34)
    for s in range(4):
        stair(m, -9.75, 0, -7.0, 3.12, 2.2, 90 * s, n=8)
        stair(m, -6.95, 3.12, -4.95, 6.78, 1.8, 90 * s, n=8)
        stair(m, -5.15, 6.78, -2.9, 13.4, 1.2, 90 * s, n=10, rail=0.2)
    lamps = []
    for s in range(4):                               # โคมมุมลานสองชั้น
        for r, z, q in ((7.05, 3.12, 0.21), (5.18, 6.78, 0.18)):
            for sg in (-1, 1):
                t = Mesh()
                x = sg * r * 0.60
                t.prism(K.circle(q, 5), [(z, 0.7), (z + q * 2.2, 0.8), (z + q * 2.6, 1.15), (z + q * 5.2, 1.15), (z + q * 7.2, 0.1)], [2, 21, 24, 21], at=(x, -r), cap=(False, False))
                m.merge(t, 90 * s)
                a = math.radians(90 * s)
                lamps.append((math.cos(a) * x + math.sin(a) * r, math.sin(a) * x - math.cos(a) * r, z + 0.8, 2.8, 0.85))
    return dict(chunks=[m.chunk()], fin=dict(reach=1.8, k=0.72, lamps=lamps, fade=(14, 31, 0.78), rays=12), meta=dict(r=10, h=31, light=dict(color="#ffcf8a", z=5, range=20)))


@piece("prang")
def prang_small():
    m = Mesh(facet=0.18)
    u = K.redent(1, 1, 0.14, 2)
    m.prism(u, [(0, 2.65), (0.40, 2.65), (0.52, 2.5)], [2, 2], [0.8, 0.95, 0.9], cap=(False, False))
    shell_tiers(m, 0.52, 4.7, 2.42, 1.22, 7, u, 0.05, bow=0.66, chips=0.70, seed=5)
    niche_level(m, 4.7, 7.0, 1.08, 1.10, 0.26, 1)
    env = lambda t: 0.98 * (1 - 0.78 * t ** 2.4)  # noqa: E731
    cob(m, 7.0, 12.6, env, 9, u, 0.42)
    trident(m, 12.55, 1.45, 0.20)
    lamps = []
    for i in range(4):
        a = TAU * (i + 0.5) / 4
        x, y = 2.05 * math.cos(a), 2.05 * math.sin(a)
        m.prism(K.circle(0.15, 5), [(0.5, 0.8), (0.85, 0.8), (0.95, 1.15), (1.35, 1.15), (1.62, 0.1)], [2, 21, 24, 21], at=(x, y), cap=(False, False))
        lamps.append((x, y, 1.15, 1.9, 0.85))
    return dict(chunks=[m.chunk()], fin=dict(reach=1.2, k=0.72, lamps=lamps, fade=(6, 14, 0.8), rays=12), meta=dict(r=2.9, h=14, light=dict(color="#ffcf8a", z=1.4, range=7)))


# ================================================================ เสาแดงค้ำฟ้า
@piece("posts")
def red_posts():
    m = Mesh()
    ch = [S.lathe([(4.5, 0), (4.5, 0.30), (4.32, 0.38), (4.10, 0.62), (4.02, 0.86), (4.12, 0.98), (4.12, 1.18), (3.92, 1.24)], 0, 32, fslots=[2, 2, 0, 0, 1, 1, 15], angle=30)]
    zb = 1.24
    X = lambda z: 2.10 - 0.62 * (z - zb) / 11.0  # noqa: E731   เสาสอบเข้าหากัน
    for sx in (-1, 1):
        K.rod(m, (sx * X(zb), 0, zb), (sx * X(12.1), 0, 12.1), 0.47, 4, 10, 0.85, 1.0, 0.31)
        for z, r, h in ((zb, 0.72, 0.42), (5.05, 0.56, 0.22), (9.6, 0.42, 0.18)):
            m.prism(K.circle(r, 10), [(z, 1.0), (z + h * 0.7, 1.0), (z + h, 0.86)], [7, 7], at=(sx * X(z), 0), capslot=7)
        for sy in (-1, 1):                           # ตะเกียบหน้าหลัง หัวเม็ดทรงมัณฑ์
            a, b = (sx * X(zb), sy * 0.98, zb), (sx * X(5.0), sy * 0.70, 5.0)
            K.rod(m, a, b, 0.36, 5, 8, 0.85, 1.0, 0.29)
            m.prism(K.circle(1, 8), [(zb, 0.52), (zb + 0.30, 0.52), (zb + 0.42, 0.42)], [7, 7], at=(a[0], a[1]), capslot=7)
            m.prism(K.circle(1, 8), [(4.95, 0.30), (5.10, 0.42), (5.26, 0.42), (5.40, 0.27), (5.72, 0.31), (6.25, 0.02)], [7, 7, 7, 6, 6], at=(b[0], b[1]), cap=(False, False))
        for z in (2.7, 4.2):                         # รัดเสาสามต้นเข้าด้วยกัน
            y = lerp(0.98, 0.70, (z - zb) / 3.8) + 0.10
            m.box(sx * X(z) - 0.52, sx * X(z) + 0.52, -y, y, z, z + 0.16, 8, skip="", k=0.9)
    # คาน: กล่องโคมแกะลาย เรืองจากข้างใน
    w0, w1 = 2.95, 2.75
    m.box(-w0, w0, -0.34, 0.34, 10.55, 10.80, 4, skip="", k=0.9)
    m.box(-w1, w1, -0.36, 0.36, 11.72, 12.06, 4, skip="", k=1)
    m.box(-w1 - 0.22, w1 + 0.22, -0.42, 0.42, 12.06, 12.20, 7, skip="", k=1)
    m.box(-1.24, 1.24, -0.10, 0.10, 10.80, 11.72, 26, skip="bt")
    for y, s in ((-0.20, 1), (0.20, -1)):
        for i in range(5):                           # ลายใบไม้ฉลุหน้าไฟ
            x = (i - 2) * 0.50
            for o in ([(-0.19, 10.80), (0.19, 10.80), (0.23, 11.08), (0, 11.56), (-0.23, 11.08)], [(-0.36, 11.72), (-0.14, 11.72), (-0.25, 11.30)], [(0.14, 11.72), (0.36, 11.72), (0.25, 11.30)]):
                q = [(x + a, y, b) for a, b in o]
                n = K.newell(q)
                m.poly(q if n[1] * s < 0 else q[::-1], 6, 0.9)
    for sx in (-1, 1):
        t = Mesh()                                   # หูช้างใต้คาน + ปลายคานงอนขึ้น + กระจังสัน
        t.slab([(-1.62, 10.56), (-1.62, 9.50), (-1.38, 9.86), (-1.20, 9.78), (-1.12, 10.14), (-0.86, 10.12), (-0.62, 10.56)], -0.09, 0.09, 7, edge=8)
        t.slab([(-1.92, 10.56), (-2.72, 10.56), (-2.44, 10.24), (-2.28, 10.28), (-2.16, 9.92), (-1.90, 9.72)], -0.09, 0.09, 7, edge=8)
        t.slab([(-2.62, 12.18), (-2.05, 12.18), (-2.30, 12.46), (-2.62, 12.62), (-2.86, 12.96), (-2.98, 13.42), (-3.18, 12.92), (-3.10, 12.46), (-2.96, 12.18)], -0.13, 0.13, 4, edge=7)
        for x, h, w in ((-1.62, 0.62, 0.30), (-0.98, 0.78, 0.34)):
            t.slab([(x - w, 12.19), (x + w, 12.19), (x + w * 1.05, 12.19 + h * 0.36), (x + w * 0.2, 12.19 + h), (x - w * 0.7, 12.19 + h * 0.5)], -0.10, 0.10, 4, edge=7)
        m.merge(t, 0, mir=sx > 0)
    m.slab([(-0.62, 12.19), (0.62, 12.19), (0.70, 12.52), (0.36, 12.72), (0.24, 13.06), (0, 13.5), (-0.24, 13.06), (-0.36, 12.72), (-0.70, 12.52)], -0.15, 0.15, 4, edge=7)
    m.poly([(-0.26, -0.21, 12.40), (0, -0.21, 12.22), (0.26, -0.21, 12.40), (0, -0.21, 12.94)], 7)
    m.poly([(0, 0.21, 12.94), (0.26, 0.21, 12.40), (0, 0.21, 12.22), (-0.26, 0.21, 12.40)], 7)
    lamps = []
    for i in range(8):                               # ไฟส่องจากฐาน
        a = TAU * (i + 0.5) / 8
        x, y = 3.35 * math.cos(a), 3.35 * math.sin(a)
        m.prism(K.circle(0.20, 6), [(1.22, 1.1), (1.42, 1.0), (1.42, 0.72)], [21, 21], at=(x, y), capslot=24)
        lamps.append((x * 0.85, y * 0.85, 1.7, 3.2, 0.75))
    lamps += [(0, sg * 0.3, 11.2, 1.8, 0.8) for sg in (-1, 1)]
    ch.append(m.chunk())
    return dict(chunks=ch, fin=dict(reach=1.8, k=0.75, lamps=lamps), meta=dict(r=4.5, h=13.5, light=dict(color="#ffb060", z=4, range=13)))


# ================================================================ วงเวียนสี่ปีก
def feather(m, r0, z0, h, w, th, bend, slot, back, broken=0.0, nicks=(), k0=1.0, n=7, y=0.0):
    """ขนปีกหินหนึ่งใบ ในระนาบรัศมี (x = ออกนอก) สันกลางนูน ปลายปาดเฉียงออกนอก  broken = สัดส่วนยอดที่หัก"""
    prof = [0.78, 0.92, 1.02, 1.08, 1.08, 1.02, 0.84, 0.30]
    rows = []
    top = 1 - broken
    for i in range(n + 1):
        t = i / n * top
        x = r0 + bend * t * t
        q = np.interp(t, np.linspace(0, 1, 8), prof) * w / 2
        z = z0 + h * t
        slant = 0.26 * w * max(0.0, t - 0.55) / 0.45          # ปลายเฉือน: ขอบนอกสูงกว่า
        a, b = [x - q, z - slant * 0.55], [x + q, z + slant * 0.10]
        for (row, side, d) in nicks:
            if row == i:
                (a if side < 0 else b)[0] -= side * d
        d = th / 2 * (1 - 0.45 * t)
        rows.append(((a[0], y, a[1]), (lerp(a[0], b[0], 0.60), y - d, lerp(a[1], b[1], 0.6)), (b[0], y, b[1]), (lerp(a[0], b[0], 0.60), y + d, lerp(a[1], b[1], 0.6))))
    for i in range(n):
        A, B = rows[i], rows[i + 1]
        k0_, k1_ = k0 * (1 - 0.30 * i / n), k0 * (1 - 0.30 * (i + 1) / n)
        for j in range(4):
            q = [A[j], A[(j + 1) % 4], B[(j + 1) % 4], B[j]]
            q, kk = K._dedupe(q, [k0_, k0_, k1_, k1_])
            if len(q) >= 3:
                m.poly(q, slot if j in (1, 2) else back, kk)
    m.poly(rows[-1], 3 if broken else slot, 0.8)


@piece("wing")
def fourwing():
    m = Mesh()
    ch = [S.lathe([(12, 0), (12, 0.26), (11.8, 0.32), (10.9, 0.34), (10.9, 0.60), (10.7, 0.66), (9.6, 0.68), (9.6, 0.94), (9.4, 1.0), (4.2, 1.0), (4.2, 1.0)][:-1], 2, 40, fslots=[2, 7, 4, 2, 7, 4, 2, 7, 4], angle=30)]
    # ป้อมกลมกลาง
    dr = [(4.2, 1.0), (4.2, 1.24), (3.7, 1.28), (3.7, 1.52), (2.55, 1.56), (2.42, 1.95), (2.30, 3.95), (2.62, 4.15), (2.62, 4.50), (2.30, 4.58), (2.10, 5.05), (1.55, 5.62), (0.80, 5.95), (0.74, 6.15)]
    ch.append(S.lathe(dr, 0, 24, fslots=[2, 7, 2, 7, 1, 0, 1, 1, 7, 2, 2, 2, 1], angle=30))
    ch.append(S.lathe([(0.62, 6.10), (0.92, 6.30), (0.98, 6.62), (0.62, 6.92), (0.44, 7.05), (0.52, 7.22), (0.30, 7.75), (0.0, 8.5)], 20, 12))
    for i in range(8):
        a = 360 * i / 8 + 22.5
        t = Mesh()
        o = K.arch(0.62, 1.95, 1.5, "low")
        t.merge(K.frame(o, 0.14, 0.26, 1, 24 if i % 2 else 25, inset=0.12, kp=1.0), 0, (0, -2.40, 1.98))
        for z in (0.5, 1.0):
            t.box(-0.31, 0.31, -2.62, -2.52, 1.98 + z, 2.05 + z, 5, skip="nwe")
        m.merge(t, a)
        t = Mesh()
        t.slab([(-0.44, 4.48), (0.44, 4.48), (0.50, 4.74), (0, 5.10), (-0.50, 4.74)], -2.60, -2.42, 1, edge=-1)
        m.merge(t, a + 22.5)
    # ปีกสี่ข้าง ข้างละห้าขน ขนนอกสุดสูงสุด บางใบบิ่นหัก
    spec = [(4.50, 4.8, 1.70, 0.10), (5.30, 6.7, 1.95, 0.50), (6.10, 8.8, 2.15, 1.10), (6.90, 11.0, 2.30, 1.80), (7.70, 13.0, 2.40, 2.60)]
    broken = {(1, 4): 0.24, (3, 2): 0.30, (0, 3): 0.12}
    nick = {(0, 4): [(3, 1, 0.55), (5, 1, 0.35)], (1, 3): [(4, 1, 0.40)], (2, 4): [(4, 1, 0.62)], (2, 1): [(3, -1, 0.4)], (3, 4): [(2, 1, 0.45), (5, 1, 0.45)]}
    lamps = []
    for q in range(4):
        t = Mesh(facet=0.2)
        for i, (r, h, w, b) in enumerate(spec):
            feather(t, r, 2.0 - 0.02 * i, h - 0.02, w, 0.86 - 0.03 * i, b, (1, 0, 1, 0, 1)[i], 2, broken.get((q, i), 0.0), nick.get((q, i), ()), y=(0.16 if (i + q) % 2 else -0.16))
        for i, (r, h, w, b) in enumerate(((4.75, 2.3, 1.25, 0.18), (5.70, 3.1, 1.40, 0.32), (6.70, 4.0, 1.50, 0.50), (7.70, 4.9, 1.58, 0.70))):   # ขนปีกสั้นซ้อนโคน
            for sg in (-1, 1):
                feather(t, r, 2.2, h, w, 0.40, b, 6 if (i + q) % 4 == 1 else 1 if i % 2 else 7, 4, 0.22 if (q, i, sg) == (1, 2, -1) else 0.0, (), 0.95, 4, sg * 0.50)
        t.prism(K.redent(2.75, 1.0, 0.18, 1), [(1.0, 1.0), (1.30, 1.0), (1.42, 0.94, 0.86), (2.0, 0.90, 0.80), (2.16, 0.95, 0.9), (2.36, 0.95, 0.9), (2.46, 0.86, 0.75)], [2, 2, 0, 1, 1, 2], [0.8, 0.95, 0.8, 0.95, 1, 0.8], at=(6.55, 0), capslot=3)
        for sg in (-1, 1):                           # แถบไฟส่องปีกบนฐาน + ลายคลื่นนามธรรม
            y = sg * 0.98
            z0, z1 = 1.52, 1.90
            for j in range(4):
                x = 4.75 + j * 1.2
                o = [(x - 0.42, y * 0.90, z0), (x + 0.42, y * 0.90, z0), (x + 0.12, y * 0.90, z1), (x - 0.12, y * 0.90, z1)]
                t.poly(o if sg < 0 else o[::-1], 6, 0.95)
            o = [(4.4, sg * 0.86, 2.47), (8.7, sg * 0.86, 2.47), (8.7, sg * 0.70, 2.50), (4.4, sg * 0.70, 2.50)]
            t.poly(o if sg < 0 else o[::-1], 24)
        a = 45 + 90 * q
        m.merge(t, a)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        for r in (5.0, 6.6, 8.2):
            for sg in (-1, 1):
                lamps.append((ca * r - sa * sg * 0.9, sa * r + ca * sg * 0.9, 2.6, 4.2, 0.9))
    # ยอดขนที่หักลงมานอนข้างฐาน
    t = Mesh(facet=0.2)
    feather(t, 0, 0, 3.0, 1.35, 0.7, 0.3, 0, 7)
    t.poly([(-0.58, 0, 0), (0.0, 0.35, 0), (0.58, 0, 0), (0.0, -0.35, 0)][::-1], 3)
    R = S.rot_xyz((84, 0, 0))
    t.warp(lambda x, y, z: tuple(R @ np.array([x, y, z], np.float32)))
    m.merge(t, 118, (-8.7, 5.2, 1.22))
    for i in range(24):                              # หลักเตี้ยรอบลาน
        a = TAU * (i + 0.5) / 24
        if min(abs(((a / TAU * 4) % 1) - 0.0), abs(((a / TAU * 4) % 1) - 1.0)) < 0.10:
            continue
        m.prism(K.circle(0.17, 5), [(0.32, 1.15), (0.86, 0.95), (0.98, 1.2), (1.12, 0.3)], [2, 1, 1], at=(11.4 * math.cos(a), 11.4 * math.sin(a)), cap=(False, False))
    ch.append(m.chunk())
    return dict(chunks=ch, fin=dict(reach=2.4, k=0.8, lamps=lamps, rays=12), meta=dict(r=9.6, h=15, light=dict(color="#ffc98a", z=4, range=16)))


# ================================================================ วงเวียนห้าคม
@piece("wing")
def spike():
    m = Mesh(facet=0.16)
    ch = [S.lathe([(10, 0), (10, 0.28), (9.82, 0.34), (8.75, 0.36), (8.75, 0.64), (8.57, 0.70), (7.35, 0.72), (7.35, 1.00), (7.17, 1.06), (5.75, 1.08), (5.75, 1.50), (5.50, 1.60), (3.2, 1.62)],
                  2, 40, fslots=[2, 7, 4, 2, 7, 4, 2, 7, 4, 2, 7, 4], angle=30)]
    star = lambda R, z, tw, inner, e, v: [(r * R * math.cos(a + tw), r * R * math.sin(a + tw), z)  # noqa: E731
                                          for i in range(5) for r, a in ((1.0, TAU * i / 5 - e), (1.0, TAU * i / 5 + e), (inner, TAU * (i + 0.5) / 5 - v), (inner, TAU * (i + 0.5) / 5 + v))]
    q0 = -math.pi / 2
    # ฐานห้าแฉก
    m.loops([star(3.35, 1.6, q0, 0.62, 0.17, 0.2), star(3.35, 2.1, q0, 0.62, 0.17, 0.2), star(3.05, 2.3, q0, 0.62, 0.17, 0.2), star(2.85, 4.7, q0, 0.60, 0.17, 0.2),
             star(3.15, 4.95, q0, 0.62, 0.17, 0.2), star(3.15, 5.35, q0, 0.62, 0.17, 0.2), star(2.6, 5.5, q0, 0.6, 0.17, 0.2)], [2, 7, 0, 1, 1, 7], [0.8, 0.95, 0.85, 0.95, 1, 1, 0.8], capslot=7)
    # แท่งหินบิดเกลียวเล็กน้อย ร่องระหว่างคมมีแสงไล่จาง
    zs = [5.3, 7.5, 10.0, 12.8, 15.6, 18.2, 20.6, 22.8, 24.2]
    rs = [2.35, 2.28, 2.10, 1.84, 1.54, 1.20, 0.84, 0.44, 0.16]
    lp, ks = [], []
    for z, r in zip(zs, rs):
        t = (z - zs[0]) / (25 - zs[0])
        lp.append(star(r, z, q0 + math.radians(34) * t ** 1.2, 0.40, 0.085, 0.085))
        ks.append(1 - 0.5 * t)
    for i in range(len(lp) - 1):
        for j in range(20):
            a, b = lp[i], lp[i + 1]
            q = [a[j], a[(j + 1) % 20], b[(j + 1) % 20], b[j]]
            g = j % 4 == 2
            f = lambda t: max(0.05, 1 - t * 1.25) ** 1.5  # noqa: E731
            u0, u1 = i / 8, (i + 1) / 8
            m.poly(q, 26 if g else (1 if j % 4 == 0 else 0), [f(u0), f(u0), f(u1), f(u1)] if g else [ks[i], ks[i], ks[i + 1], ks[i + 1]])
    tip = (0, 0, 25.0)
    for j in range(20):
        m.poly([lp[-1][j], lp[-1][(j + 1) % 20], tip], 1 if j % 4 == 0 else 0, 0.5)
    # กลีบใบมีดห้าใบโอบฐาน
    for i in range(5):
        t = Mesh(facet=0.16)
        o = [(1.9, 1.62), (5.05, 1.62), (4.72, 2.5), (3.95, 4.1), (3.42, 6.2), (3.22, 8.2), (3.12, 10.0), (2.62, 7.6), (2.35, 5.4)]
        t.slab(o, -0.24, 0.24, 7, edge=1, k=[0.8, 0.8, 0.85, 0.92, 0.95, 1, 1, 0.9, 0.85])
        t.slab([(4.05, 1.62), (5.42, 1.62), (5.30, 2.02), (4.2, 2.02)], -0.42, 0.42, 2, edge=2)
        m.merge(t, 72 * i - 90)
        t = Mesh()                                   # แท่นโคมคั่นระหว่างกลีบ
        t.prism(K.circle(1, 8), [(1.6, 0.62), (2.0, 0.62), (2.12, 0.40), (2.42, 0.40), (2.62, 0.74), (2.86, 0.80)], [2, 7, 2, 1, 1], at=(4.55, 0), cap=(False, False))
        t.prism(K.circle(1, 8), [(2.74, 0.62), (2.90, 0.50), (3.05, 0.22)], [26, 26], at=(4.55, 0), capslot=26)
        m.merge(t, 72 * i - 54)
    lamps = [(4.4 * math.cos(math.radians(72 * i - 54)), 4.4 * math.sin(math.radians(72 * i - 54)), 3.0, 3.4, 0.55) for i in range(5)]
    for i in range(20):                              # หมุดไฟฝังพื้นรอบขั้นนอก
        a = TAU * (i + 0.5) / 20
        x, y = 9.35 * math.cos(a), 9.35 * math.sin(a)
        m.prism(K.circle(0.17, 5), [(0.34, 1.2), (0.46, 0.9)], 21, at=(x, y), capslot=26 if i % 2 else 21)
    ch.append(m.chunk())
    return dict(chunks=ch, fin=dict(reach=2.6, k=0.75, lamps=lamps), meta=dict(r=5.75, h=25, light=dict(color="#cfe0ff", z=4, range=15)))


# ================================================================ เนินระฆัง
def blob(cx, cy, cz, r, h, slot, seed, seg=7, rows=((0.72, -0.28), (1.0, 0.12), (0.80, 0.62))):
    """พุ่มไม้/เรือนยอด: โดมบิดเบี้ยวผิวมน"""
    V, f = [], []
    for j, (q, z) in enumerate(rows):
        for i in range(seg):
            a = TAU * (i + 0.5 * j) / seg
            w = r * q * (0.84 + 0.34 * rnd(seed, i, j))
            V.append((cx + w * math.cos(a), cy + w * math.sin(a), cz + h * (z + 0.12 * (rnd(seed, i, j, 2) - 0.5))))
    V.append((cx + r * 0.2 * (rnd(seed, 5) - 0.5), cy, cz + h))
    for j in range(2):
        for i in range(seg):
            k = (i + 1) % seg
            a, b, c, d = j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i
            f += [(a, b, d), (b, c, d)]
    for i in range(seg):
        f.append((2 * seg + i, 2 * seg + (i + 1) % seg, 3 * seg))
    ch = S.Chunk(V, f, slot, None, 75)
    zz = (ch.v[:, 2] - (cz - 0.28 * h)) / (1.28 * h)
    ch.c = ch.c * (0.55 + 0.45 * np.clip(zz, 0, 1))[:, None]
    return ch


@piece("hill")
def bellhill():
    turns, z_top = 2.5, 20.4
    base = lambda z: 7.1 + 9.4 * (1 - z / 21.5) ** 1.25 if z < 21.5 else 7.1  # noqa: E731

    def hr(a, z):                                    # รัศมีผิวเนิน มีลอนหิน
        n = 0.55 * math.sin(3 * a + z * 0.35) + 0.40 * math.sin(7 * a - z * 0.6 + 1.3) + 0.25 * math.sin(11 * a + z)
        return base(z) + n * K.clamp(z / 3 + 0.35) * K.clamp((21 - z) / 5)
    seg, rows = 34, [0, 1.6, 3.4, 5.4, 7.6, 9.8, 12.0, 14.2, 16.4, 18.4, 20.0, 21.2]
    V, f, fs = [], [], []
    for z in rows:
        for i in range(seg):
            a = TAU * (i + 0.5 * (rows.index(z) % 2)) / seg
            r = hr(a, z)
            V.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(rows) - 1):
        for i in range(seg):
            k, o = (i + 1) % seg, j % 2
            a, b, c, d = j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i
            tri = [(a, b, d), (b, c, d)] if not o else [(a, b, c), (a, c, d)]
            for t in tri:
                am = TAU * (i + 0.5) / seg           # สีพื้นเนินไหลเป็นหย่อมใหญ่ ไม่เป็นตาราง
                q = 0.5 + 0.24 * math.sin(3 * am + 0.7 * j) + 0.20 * math.sin(5 * am - 1.1 * j + 2) + 0.16 * (rnd(i, j, 9) - 0.5)
                f.append(t)
                fs.append(3 if q < 0.30 else 0 if q < 0.62 else 1)
    hill = S.Chunk(V, f, 0, None, 32, fslot=fs)
    hill.c = hill.c * np.asarray([0.82 + 0.18 * rnd(i, 4) for i in range(len(V))], np.float32)[:, None]
    ch = [hill]
    # ทางเวียนขาวขึ้นยอด เริ่มจากหน้า (-Y) วนทวนเข็ม
    m = Mesh()
    n = int(turns * 30)
    P = []
    for i in range(n + 1):
        t = i / n
        a = -math.pi / 2 + TAU * turns * t
        z = 0.25 + (z_top - 0.25) * t
        ro = base(z) + 1.75 - 0.5 * t
        P.append((a, z, ro))
    cs = lambda a, r, z: (r * math.cos(a), r * math.sin(a), z)  # noqa: E731
    lamps = []
    for i in range(n):
        (a, z, r), (b, w, q) = P[i], P[i + 1]
        lo, hi = max(0, z - 1.5), max(0, w - 1.5)
        m.poly([cs(a, r, lo), cs(b, q, hi), cs(b, q, w + 0.85), cs(a, r, z + 0.85)], 6, [0.60, 0.60, 1, 1] if i % 3 else [0.52, 0.52, 0.92, 0.92])
        m.poly([cs(a, r, z + 0.85), cs(b, q, w + 0.85), cs(b, q - 0.30, w + 0.85), cs(a, r - 0.30, z + 0.85)], 7)
        m.poly([cs(b, q - 0.30, w), cs(a, r - 0.30, z), cs(a, r - 0.30, z + 0.85), cs(b, q - 0.30, w + 0.85)], 6, 0.75)
        m.poly([cs(a, r - 0.30, z), cs(b, q - 0.30, w), cs(b, q - 2.7, w), cs(a, r - 2.7, z)], 8, 0.9)
        if i % 5 == 2:                               # โคมบนพนัก
            x, y, _ = cs(a, r - 0.15, 0)
            m.prism(K.circle(0.21, 5, a), [(z + 0.82, 0.9), (z + 0.98, 0.7), (z + 1.04, 1.0), (z + 1.48, 1.0), (z + 1.80, 0.1)], [21, 21, 24, 21], at=(x, y), cap=(False, False))
            lamps.append((x * 0.97, y * 0.97, z + 1.0, 3.4, 0.85))
    a, z, r = P[0]
    m.poly([cs(a, r - 2.7, 0), cs(a, r, 0), cs(a, r, z + 0.85), cs(a, r - 0.3, z + 0.85), cs(a, r - 0.3, z), cs(a, r - 2.7, z)], 6, 0.9)
    # เรือนขาวบนยอด + ระฆังทอง
    ch.append(S.lathe([(8.0, 19.6), (8.0, 20.5), (7.8, 20.55), (7.8, 21.25), (7.5, 21.25), (7.5, 20.6), (5.1, 20.6), (5.0, 23.7), (5.45, 23.95), (5.45, 24.35), (5.0, 24.42), (4.4, 24.44)], 6, 28,
                      fslots=[8, 7, 6, 7, 6, 8, 6, 7, 7, 8, 8], angle=30))
    for i in range(12):
        t = Mesh()
        o = K.arch(1.15, 2.05, 1.45, "low")
        t.merge(K.frame(o, 0.16, 0.28, 7, 25 if i % 3 else 11, inset=0.12, kp=[1, 0.75, 0.6, 0.75, 1] if i % 3 else 1), 0, (0, -5.08, 20.9))
        m.merge(t, 30 * i)
    pr = [(4.35, 24.42), (4.35, 24.72), (3.90, 24.80), (3.72, 25.02), (3.98, 25.24), (3.98, 25.36), (3.42, 25.42), (3.28, 25.62), (3.50, 25.84), (3.50, 25.94), (3.04, 26.0),
          (3.06, 26.10), (2.72, 26.55), (2.48, 27.15), (2.34, 27.75), (2.02, 28.25), (1.45, 28.55), (0.98, 28.68), (0.98, 29.15), (1.10, 29.2), (1.10, 29.36), (0.62, 29.40), (0.62, 29.72)]
    ch.append(S.lathe(pr, 20, 20, fslots=[21, 20, 20, 20, 21, 21, 20, 20, 21, 21, 20, 20, 20, 20, 20, 20, 20, 21, 20, 20, 21, 21], angle=42))
    sp, z, r = [], 29.70, 0.84
    for i in range(6):
        h = 0.35 - 0.015 * i
        sp += [(r * 0.86, z), (r, z + h * 0.4), (r * 0.82, z + h * 0.9)]
        z += h
        r *= 0.80
    sp += [(r, z), (0.13, z + 0.75), (0.17, z + 1.0), (0.06, z + 1.15), (0.0, 33.5)]
    ch.append(S.lathe(sp, 20, 10, angle=32))
    # หมู่ไม้เกาะไหล่เนิน: กอละสามเรือนยอดต่างขนาด หลบทางเวียน
    spots = []
    for j in range(400):
        a, z = TAU * rnd(j, 1), 0.3 + 17.8 * rnd(j, 2)
        t = ((a + math.pi / 2) % TAU) / TAU
        gap = min(abs(z + 1.1 - (0.25 + (z_top - 0.25) * (t + c) / turns)) for c in range(-1, 4))
        if gap < 2.1 or any(abs((a - b + math.pi) % TAU - math.pi) * base(z) < 3.6 and abs(z - w) < 3.0 for b, w in spots):
            continue
        spots.append((a, z))
        if len(spots) >= 17:
            break
    for j, (a, z) in enumerate(spots):
        for i, (da, dz, q) in enumerate(((0, 0.5, 1.0), (0.95, -0.15, 0.72), (-1.0, 0.05, 0.62))):
            w = hr(a, z) + 0.10 - 0.25 * (i > 0)
            r = q * (1.25 + 0.55 * rnd(j, 3))
            b = a + da * 1.25 / base(z)
            c = blob(w * math.cos(b), w * math.sin(b), z + dz, r, r * ((2.1, 1.25, 1.6)[(i + j) % 3]), (2, 1, 10)[(j + i) % 3], 10 * j + i, 6 if i == 0 else 5, ((0.62, -0.25), (1.0, 0.10), (0.62, 0.55)))
            c.v[:, 2] = np.maximum(c.v[:, 2], 0)
            ch.append(c)
    for i in range(8):                               # หินใหญ่ตีนเนิน
        a = TAU * (i + 0.4 * rnd(i, 8)) / 8 + 0.3
        r = 16.1 + 0.5 * rnd(i, 6)
        ch.append(blob(r * math.cos(a), r * math.sin(a), 0.42, 1.25 + 0.5 * rnd(i, 7), 1.5 + 0.9 * rnd(i, 3), 4 if i % 2 else 5, 100 + i, 5))
        ch[-1].angle = 20
        ch[-1].v[:, 2] = np.maximum(ch[-1].v[:, 2], 0)
    ch.append(m.chunk())
    lamps += [(5.6 * math.sin(TAU * i / 12), -5.6 * math.cos(TAU * i / 12), 21.6, 2.6, 0.7) for i in range(12) if i % 3]
    return dict(chunks=ch, fin=dict(reach=3.0, k=0.8, lamps=lamps, rays=12), meta=dict(r=18, h=33.5, light=dict(color="#ffd080", z=24, range=22)))


# ================================================================ สะพานสายทอง
def zdeck(x):
    """ความสูงผิวสะพาน (เกมใช้สูตรเดียวกันคิดความสูงผู้เล่น)"""
    return 5 * (1 - (x / 52) ** 2)


@piece("bridge")
def bridge():
    m = Mesh()
    xs = [-52 + 104 * i / 34 for i in range(35)]
    ys = [(-6.0, 1), (-5.55, 3), (-3.95, 5), (-3.75, 0), (-0.13, 7), (0.13, 0), (3.75, 5), (3.95, 3), (5.55, 1), (6.0, None)]
    for i in range(34):
        a, b = xs[i], xs[i + 1]
        za, zb = zdeck(a), zdeck(b)
        for j in range(len(ys) - 1):
            y0, y1, sl = ys[j][0], ys[j + 1][0], ys[j][1]
            sl = 0 if sl == 7 and i % 2 else sl
            m.poly([(a, y0, za), (b, y0, zb), (b, y1, zb), (a, y1, za)], sl, 1.0 if sl != 0 else (0.94 if i % 2 else 1.0))
        for sg in (-1, 1):                           # ขอบพื้น เส้นไฟ คานกล่อง
            lv = [(6.0, 0.0), (6.0, 0.34), (6.0, 0.46), (6.0, 1.05), (4.3, 1.75)]
            for (ya, da), (yb, db), sl in zip(lv, lv[1:], (1, 25, 2, 6)):
                q = [(a, sg * yb, max(0, za - db)), (b, sg * yb, max(0, zb - db)), (b, sg * ya, max(0, zb - da)), (a, sg * ya, max(0, za - da))]
                q, _ = K._dedupe(q, [1] * len(q))
                if len(q) >= 3 and abs(q[0][2] - q[-1][2]) + abs(q[1][2] - q[2][2]) > 1e-4:
                    m.poly(q if sg < 0 else q[::-1], sl, 0.9 if sl == 25 else 0.95)
        if za > 1.76 and zb > 1.76:
            m.poly([(a, 4.3, za - 1.75), (b, 4.3, zb - 1.75), (b, -4.3, zb - 1.75), (a, -4.3, za - 1.75)], 6, 0.7)
    # ราวกันตก + ดวงไฟ
    lamps = []
    for sg in (-1, 1):
        y = sg * 5.78
        for i in range(34):
            a, b = xs[i], xs[i + 1]
            za, zb = zdeck(a), zdeck(b)
            for h0, h1, w, sl in ((1.02, 1.14, 0.09, 9), (0.46, 0.56, 0.04, 8)):
                m.poly([(a, y - w, za + h0), (b, y - w, zb + h0), (b, y - w, zb + h1), (a, y - w, za + h1)], sl)
                m.poly([(b, y + w, zb + h0), (a, y + w, za + h0), (a, y + w, za + h1), (b, y + w, zb + h1)], sl)
                m.poly([(a, y - w, za + h1), (b, y - w, zb + h1), (b, y + w, zb + h1), (a, y + w, za + h1)], sl)
        for i in range(35):
            x = K.clamp(xs[i], -51.88, 51.88)
            z = zdeck(x)
            m.box(x - 0.09, x + 0.09, y - 0.11, y + 0.11, max(0, z - 0.05), z + 1.04, 8, skip="bt")
            if i % 2 == 1:
                m.prism(K.circle(0.19, 5), [(z + 1.12, 0.6), (z + 1.20, 1.0), (z + 1.56, 1.0), (z + 1.78, 0.1)], [21, 24, 21], at=(x, y), cap=(False, False))
                lamps.append((x, y * 0.97, z + 0.9, 3.0, 0.8))
    # เสาตอม่อรับคานกลางน้ำ
    for x in (-25, 25):
        z = zdeck(x) - 1.7
        m.prism(K.redent(1.1, 3.6, 0.35, 1), [(0, 1.12), (0.5, 1.12), (0.62, 1.0), (z, 1.0)], [6, 2, 2], [0.7, 0.9, 0.9, 0.7], at=(x, 0), cap=(False, False))
    # เสาวายหัวกลับ
    X = -43.0
    for sg in (-1, 1):
        m.prism(K.redent(2.1, 1.75, 0.3, 1), [(0, 1.0), (1.1, 1.0), (1.35, 0.86), (1.9, 0.80)], [2, 1, 1], [0.8, 0.95, 1, 0.9], at=(X, sg * 8.95), capslot=1)
        lp = []
        for z, y, hx, hy in ((1.6, 8.72, 1.30, 0.98), (9, 7.02, 1.22, 0.92), (18, 4.95, 1.12, 0.86), (27, 2.88, 1.04, 0.82), (35.5, 0.95, 0.98, 0.80)):
            p = K.redent(hx, hy, 0.24, 1)
            lp.append([(X + a, sg * y + b, z) for a, b in p])
        m.loops(lp, lambda r, i: 1 if i % 3 else (5 if i in (3, 9) else 4), [0.95, 0.95, 0.9, 0.86, 0.82], cap=(False, False))
        for q in (-1, 1):                            # ร่องไฟทองบนขา
            for (z0, y0, h0), (z1, y1, h1), k0, k1 in (((2.2, 8.58, 1.29), (13, 6.10, 1.175), 1.0, 0.62), ((13, 6.10, 1.175), (34, 1.29, 0.99), 0.62, 0.22)):
                w = 0.13
                pq = [(X + q * (h0 + 0.05), sg * y0 - w, z0), (X + q * (h0 + 0.05), sg * y0 + w, z0), (X + q * (h1 + 0.05), sg * y1 + w, z1), (X + q * (h1 + 0.05), sg * y1 - w, z1)]
                m.poly(pq if q > 0 else pq[::-1], 25, [k0, k0, k1, k1] if q > 0 else [k1, k1, k0, k0])
    mast = K.redent(1, 1, 0.24, 1)
    m.prism(mast, [(33.6, 1.02, 1.95), (36.6, 1.02, 1.70), (38.4, 0.96, 1.05), (50.2, 0.72, 0.78)], lambda r, i: 1 if i % 3 else 4, [0.80, 0.84, 0.86, 0.80], at=(X, 0), cap=(True, True), capslot=1)
    for q in (-1, 1):
        o = [(X + q * 1.03, -0.14, 38.6), (X + q * 1.03, 0.14, 38.6), (X + q * 0.80, 0.14, 50.0), (X + q * 0.80, -0.14, 50.0)]
        m.poly(o if q > 0 else o[::-1], 25, 0.5)
    for z, hx, hy, h in ((35.6, 1.16, 1.98, 0.7), (43.6, 0.98, 1.04, 0.5), (49.8, 0.92, 0.98, 0.7)):
        m.prism(mast, [(z, hx * 0.94, hy * 0.94), (z + h * 0.25, hx, hy), (z + h * 0.75, hx, hy), (z + h, hx * 0.94, hy * 0.94)], [9, 9, 9], at=(X, 0), capslot=9)
    # ดอกตูมยอดเสา: กลีบทองหุ้มไส้ไฟ เห็นได้ทั่วเมือง
    m.prism(K.circle(1, 8), [(50.4, 0.50), (51.4, 0.92), (52.8, 0.82), (54.4, 0.34)], [24, 24, 24], [0.7, 1, 1, 0.8], at=(X, 0), cap=(False, True), capslot=24)
    for i in range(6):
        t = Mesh()
        c = [(0.62, 50.3, 0.44), (1.34, 51.5, 0.60), (1.42, 52.7, 0.46), (0.86, 54.3, 0.26), (0.10, 56.0, 0.01)]
        for (r0, z0, w0), (r1, z1, w1) in zip(c, c[1:]):
            t.poly([(r0, -w0, z0), (r0, w0, z0), (r1, w1, z1), (r1, -w1, z1)], 20)
            t.poly([(r0 - 0.08, w0, z0), (r0 - 0.08, -w0, z0), (r1 - 0.08, -w1, z1), (r1 - 0.08, w1, z1)], 21)
        m.merge(t, 60 * i, (X, 0, 0))
    # สายเคเบิลทองกระจายไปทางขวา + สายรั้งสั้นด้านหลัง
    for sg in (-1, 1):
        for i in range(13):
            x = -30.5 + 76.5 * i / 12
            z = 38.8 + 10.6 * i / 12
            K.rod(m, (x, sg * 5.95, zdeck(x) - 0.1), (X + 0.75, sg * 0.42, z), 0.085, 26, 3, 1.0, 0.38, 0.06)
        for i in range(4):
            K.rod(m, (-51.2 + 0.75 * i, sg * 7.35, 0.7), (X - 0.75, sg * 0.42, 48.6 - 2.6 * i), 0.10, 26, 3, 1.0, 0.38, 0.07)
        m.box(-51.95, -48.1, min(sg * 6.75, sg * 7.95), max(sg * 6.75, sg * 7.95), 0, 0.85, 1, k=0.85, kt=1)
        for x in (-51.3, 51.3) if sg else ():        # เสาโคมหัวสะพาน
            y = sg * (6.72 if x > 0 else 6.42)
            if x < 0:
                continue
            m.prism(K.redent(0.52, 0.52, 0.12, 1), [(0, 1.15), (0.45, 1.15), (0.6, 0.92), (3.1, 0.84), (3.25, 1.08), (3.5, 1.08)], [2, 1, 4, 9, 9], [0.8, 0.9, 0.85, 1, 1, 1], at=(x, y), capslot=9)
            m.prism(K.circle(0.36, 6), [(3.5, 0.7), (3.7, 1.0), (4.35, 1.0), (4.9, 0.1)], [21, 24, 21], at=(x, y), cap=(False, False))
            lamps.append((x, y, 3.4, 3.5, 0.8))
    lamps += [(X + q * 1.6, sg * 8.0, 2.6, 6.0, 0.85) for q in (-1, 1) for sg in (-1, 1)] + [(X, 0, 51.5, 3.0, 0.9)]
    solids = [[X, sg * 8.95, 2.1, 1.75] for sg in (-1, 1)] + [[-50.0, sg * 7.35, 1.95, 0.6] for sg in (-1, 1)] + [[51.3, sg * 6.72, 0.6, 0.6] for sg in (-1, 1)]
    return dict(chunks=[m.chunk()], gap=0.02, fin=dict(reach=2.6, k=0.75, lamps=lamps, rays=12),
                meta=dict(h=56, walk=dict(half=[52, 5.5], z="5*(1-(x/52)^2)"), rails=[[-52, 5.78, 52, 5.78], [-52, -5.78, 52, -5.78]], solids=solids, light=dict(color="#ffd08a", z=52, range=30)))


# ================================================================ ถนนโคมมังกร
def tile_roof(m, x0, x1, depth, ze, zr, up, tile, alt, soffit, edge, n=12, hip=0.55, inner=0):
    """หลังคากระเบื้องปลายงอน สันตาม x  hip = สันสั้นกว่าชายคาข้างละเท่าไร  inner = ข้างที่ชิดหลังคาสูงกว่า (-1/1) ไม่งอนไม่ปั้นหยา"""
    cx, hf = (x0 + x1) / 2, (x1 - x0) / 2
    ts = [0.0, 0.36, 0.70, 1.0]

    def P(u, t, sg):
        w = abs(u) ** 3.2 if u * inner <= 0 else 0.0
        h = hip if u * inner <= 0 else 0.0
        return (cx + u * (hf - h * (1 - t) * abs(u)), sg * depth * t, ze + (zr - ze) * (1 - t) ** 1.55 + up * w * (0.18 + 0.82 * t ** 1.4))
    us = [-1 + 2 * i / n for i in range(n + 1)]
    for sg in (-1, 1):
        for i in range(n):
            a, b = us[i], us[i + 1]
            for r in range(3):
                q = [P(a, ts[r + 1], sg), P(b, ts[r + 1], sg), P(b, ts[r], sg), P(a, ts[r], sg)]
                m.poly(q if sg < 0 else q[::-1], alt if i % 2 else tile, [1, 1, 0.8, 0.8] if sg < 0 else [0.8, 0.8, 1, 1])
            A, B = P(a, 1, sg), P(b, 1, sg)
            dn = lambda p, d: (p[0], p[1], p[2] - d)  # noqa: E731
            q = [dn(A, 0.17), dn(B, 0.17), B, A]
            m.poly(q if sg < 0 else q[::-1], edge, 0.8 + 0.2 * (i % 2))
            for t0, t1 in ((0.30, 0.70), (0.70, 1.0)):   # ท้องหลังคา
                q = [dn(P(a, t0, sg), 0.17), dn(P(b, t0, sg), 0.17), dn(P(b, t1, sg), 0.17), dn(P(a, t1, sg), 0.17)]
                m.poly(q if sg < 0 else q[::-1], soffit, 0.75)
    for e in (-1, 1):                                # ปั้นหยาปลาย
        if e == inner:
            continue
        for r in range(3):
            q = [P(e, ts[r + 1], -1), P(e, ts[r + 1], 1), P(e, ts[r], 1), P(e, ts[r], -1)]
            q, _ = K._dedupe(q, [1] * 4)
            m.poly(q if e > 0 else q[::-1], tile, 0.9)
        A, B = P(e, 1, -1), P(e, 1, 1)
        q = [(A[0], A[1], A[2] - 0.17), (B[0], B[1], B[2] - 0.17), B, A]
        m.poly(q if e > 0 else q[::-1], edge, 0.9)
    k = 4
    for i in range(k):                               # สันหลังคา ปลายเชิด
        a, b = P(-1 + 2 * i / k, 0, 1), P(-1 + 2 * (i + 1) / k, 0, 1)
        h = lambda j: 0.30 + (0.42 if (j == 0 and inner != -1) or (j == k and inner != 1) else 0.0)  # noqa: E731
        ha, hb = h(i), h(i + 1)
        for y in (-0.13, 0.13):
            q = [(a[0], y, a[2] - 0.12), (b[0], y, b[2] - 0.12), (b[0], y, b[2] + hb), (a[0], y, a[2] + ha)]
            m.poly(q if y < 0 else q[::-1], 4)
        m.poly([(a[0], -0.13, a[2] + ha), (b[0], -0.13, b[2] + hb), (b[0], 0.13, b[2] + hb), (a[0], 0.13, a[2] + ha)], 5)
        for j, p, hh, d in ((0, a, ha, -1), (k, b, hb, 1)):
            if (i == 0 and j == 0) or (i == k - 1 and j == k):
                q = [(p[0], -0.13, p[2] - 0.12), (p[0], 0.13, p[2] - 0.12), (p[0], 0.13, p[2] + hh), (p[0], -0.13, p[2] + hh)]
                m.poly(q if d > 0 else q[::-1], 4)


def lantern_dragon():
    """มังกรโคมกระดาษของถนนนี้: ลำตัวพับจีบเหมือนโคมหีบเพลง ไฟลอดข้างลำตัว หลังเขียวหม่น ครีบทอง ไต่หลังคาขึ้นหาลูกแก้ว (หันไป +x)"""
    m = Mesh(facet=0.08)
    path = [(-10.35, 0.15, 10.55), (-10.55, 0.05, 9.55), (-9.75, -0.30, 9.0), (-8.85, 0.10, 9.65), (-8.05, 0.25, 11.15), (-7.15, 0.0, 12.0), (-6.15, -0.30, 11.75),
            (-5.2, 0.0, 12.0), (-4.35, 0.30, 13.15), (-3.55, 0.05, 13.60), (-2.95, -0.05, 13.25), (-2.45, 0.0, 13.30)]
    rad = [0.04, 0.17, 0.27, 0.34, 0.39, 0.41, 0.41, 0.40, 0.37, 0.33, 0.29, 0.27]
    n, sd = 33, 7
    P = S.catmull(path, n)
    T = S.norm(np.gradient(P, axis=0))
    R = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(rad)), rad)
    rings = []
    for i in range(n):
        x = S.norm(np.cross(T[i], (0, -1, 0)))       # ขึ้นข้างบนของลำตัว
        y = np.cross(T[i], x)
        q = R[i] * (1.10 if i % 2 else 0.84)
        rings.append([tuple(P[i] + q * (math.cos(a) * x + math.sin(a) * y)) for a in (TAU * (j + 0.5) / sd for j in range(sd))])
    flip = K.newell([rings[5][0], rings[5][1], rings[6][1], rings[6][0]])
    c = np.mean(rings[5] + rings[6], 0)
    flip = float(np.dot(np.asarray(rings[5][0]) - c, flip)) < 0
    top = [j for j in range(sd) if math.cos(TAU * (j + 1) / sd) > 0.55]
    for i in range(n - 1):
        for j in range(sd):
            k = (j + 1) % sd
            q = [rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]]
            back = j in top
            kk = [0.9] * 4 if back else [1.0 if i % 2 else 0.34] * 2 + [0.34 if i % 2 else 1.0] * 2
            m.poly(q[::-1] if flip else q, 9 if back else 25, kk[::-1] if flip else kk)
    for i in range(3, n - 2, 2):                     # ครีบหลัง
        up = np.asarray(rings[i][0]) + np.asarray(rings[i][sd - 1])
        up = S.norm(up / 2 - P[i])
        a, b = P[i] + up * R[i] * 0.9, P[min(i + 2, n - 1)] + up * R[i] * 0.9
        t = P[i] + up * (R[i] * 1.0 + 0.36) - T[i] * 0.22
        m.poly([tuple(a), tuple(b), tuple(t)], 3)
        m.poly([tuple(b), tuple(a), tuple(t)], 3)
    h = Mesh(facet=0.08)                             # หัว
    sec = [(-0.55, 0.26, 0.30, -0.26), (-0.10, 0.40, 0.46, -0.26), (0.32, 0.38, 0.42, -0.14), (0.62, 0.24, 0.20, -0.10), (1.02, 0.22, 0.15, -0.10), (1.24, 0.27, 0.27, -0.06), (1.42, 0.14, 0.16, 0.0)]
    lp = [[(x, -w * 0.55, zt), (x, -w, lerp(zb, zt, 0.42)), (x, -w * 0.7, zb), (x, w * 0.7, zb), (x, w, lerp(zb, zt, 0.42)), (x, w * 0.55, zt)] for x, w, zt, zb in sec]
    h.loops(lp, lambda r, i: 3 if i in (2, 5) or r >= 3 else 9, cap=(True, True), capslot=3)
    jaw = [(-0.12, 0.30, -0.22, -0.44), (0.40, 0.22, -0.36, -0.56), (0.92, 0.17, -0.50, -0.66), (1.12, 0.08, -0.46, -0.58)]
    h.loops([[(x, -w, zt), (x, -w * 0.6, zb), (x, w * 0.6, zb), (x, w, zt)] for x, w, zt, zb in jaw], lambda r, i: 24 if i == 3 else 3, cap=(True, True), capslot=3)
    for sy in (-1, 1):
        q = [(0.30, sy * 0.415, 0.10), (0.56, sy * 0.33, 0.13), (0.46, sy * 0.345, 0.27), (0.24, sy * 0.40, 0.27)]
        h.poly(q if sy < 0 else q[::-1], 28)
        K.rod(h, (-0.05, sy * 0.20, 0.40), (-0.66, sy * 0.38, 0.72), 0.10, 5, 4, r1=0.075)
        K.rod(h, (-0.66, sy * 0.38, 0.72), (-1.25, sy * 0.44, 0.94), 0.075, 5, 4, r1=0.01)
        K.rod(h, (-0.50, sy * 0.33, 0.62), (-0.42, sy * 0.46, 0.88), 0.055, 5, 3, r1=0.01)
        for a, l, z0 in ((158, 0.95, 0.20), (186, 0.85, 0.02), (214, 0.70, -0.16)):   # แผงคอเปลวไฟ
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            b = np.array([-0.12, sy * 0.36, z0])
            t = b + np.array([ca * l, sy * 0.26, sa * l + 0.10])
            u, v = tuple(b + np.array([0.10, 0, 0.17])), tuple(b + np.array([-0.02, 0, -0.17]))
            h.poly([u, v, tuple(t)], 25, [0.6, 0.6, 1])
            h.poly([v, u, tuple(t)], 25, [0.6, 0.6, 1])
        w = [(1.18, sy * 0.24, 0.10), (1.42, sy * 0.52, 0.28), (1.10, sy * 0.80, 0.42), (0.66, sy * 0.86, 0.60)]
        for a, b in zip(w, w[1:]):
            for q in ((a, b, (b[0], b[1], b[2] + 0.06), (a[0], a[1], a[2] + 0.07)),):
                h.poly(list(q), 5)
                h.poly(list(q)[::-1], 5)
        for x in (0.70, 0.95, 1.20):                 # เขี้ยว
            h.poly([(x - 0.06, sy * 0.19, -0.08), (x + 0.06, sy * 0.19, -0.08), (x, sy * 0.18, -0.26)][::-1 if sy > 0 else 1], 5)
            h.poly([(x - 0.06, sy * 0.19, -0.08), (x + 0.06, sy * 0.19, -0.08), (x, sy * 0.18, -0.26)][::1 if sy > 0 else -1], 5)
    h.warp(lambda x, y, z: (-2.32 + 1.12 * (x * 0.985 - z * 0.17), 1.12 * y, 13.62 + 1.12 * (x * 0.17 + z * 0.985)))
    m.merge(h)
    for (sx, sy), pts in (((-3.6, -1), [(-3.45, -0.25, 13.35), (-2.85, -0.62, 12.95), (-2.15, -0.55, 13.05)]), ((-6.9, 1), [(-6.9, 0.28, 11.8), (-6.4, 0.62, 11.35), (-5.9, 0.60, 10.95)]),
                          ((-7.9, -1), [(-7.8, -0.28, 11.3), (-7.3, -0.62, 10.9), (-7.0, -0.60, 10.72)])):   # ขากรงเล็บ
        K.rod(m, pts[0], pts[1], 0.13, 9, 5, r1=0.10)
        K.rod(m, pts[1], pts[2], 0.10, 9, 5, r1=0.07)
        p = np.asarray(pts[2])
        d = S.norm(p - np.asarray(pts[1]))
        for v in (-0.5, 0.0, 0.5):
            K.rod(m, tuple(p), tuple(p + d * 0.30 + np.array([0, v * 0.30, -0.10 + 0.14 * abs(v)])), 0.05, 5, 3, r1=0.005)
    return m


@piece("dragon")
def dragon_gate():
    m = Mesh()
    lamps = []
    for sg in (-1, 1):
        for x, r, z1 in ((7.75, 0.50, 9.4), (9.75, 0.40, 6.7)):   # เสาแดง ฐานหินกลอง
            x *= sg
            m.box(x - 0.72, x + 0.72, -1.25, 1.25, 0, 0.42, 6, k=0.8, kt=0.95)
            m.box(x - 0.60, x + 0.60, -0.95, 0.95, 0.42, 1.12, 7, k=0.85, kt=1, grow=(-0.05, -0.12))
            K.rod(m, (x, 0, 1.0), (x, 0, z1), r, 22, 10, 0.92, 0.72)
            for z, h in ((1.12, 0.32), (z1 - 1.9, 0.20), (z1 - 0.55, 0.40)):
                m.prism(K.circle(r + 0.09, 10), [(z, 0.94), (z + h * 0.3, 1.0), (z + h * 0.7, 1.0), (z + h, 0.94)], [4, 3, 4], at=(x, 0), cap=(False, True), capslot=4)
            for sy in (-1, 1):                       # ค้ำเฉียงหน้าหลัง
                K.rod(m, (x, sy * 1.0, 1.05), (x, sy * r * 0.8, 3.4), 0.17, 0, 6, 0.9, 0.8)
    # คานหลัก: คานล่าง แผงลาย คานบน
    m.box(-7.5, 7.5, -0.40, 0.40, 7.62, 8.18, 0, skip="we", k=0.85, sl={"b": 2})
    m.box(-7.5, 7.5, -0.30, 0.30, 8.18, 9.12, 8, skip="webt", k=0.9)
    m.box(-7.5, 7.5, -0.46, 0.46, 9.12, 9.56, 1, skip="we", k=0.9)
    for y, d in ((-0.40, 1), (0.40, -1)):            # เส้นทองบนคาน + ลายเมฆคลื่นคิดเอง
        for z in (7.72, 8.02):
            q = [(-7.2, y - 0.06 * d, z), (7.2, y - 0.06 * d, z), (7.2, y - 0.06 * d, z + 0.07), (-7.2, y - 0.06 * d, z + 0.07)]
            m.poly(q if d > 0 else q[::-1], 3)
        for i in range(13):
            x = -6.6 + 1.1 * i
            for w, h, sl, off in ((0.50, 0.40, 3, 0.05), (0.32, 0.25, 8 if i % 2 else 27, 0.10)):
                q = [(x - w, y * 0.75 - off * d, 8.65), (x, y * 0.75 - off * d, 8.65 - h), (x + w, y * 0.75 - off * d, 8.65), (x, y * 0.75 - off * d, 8.65 + h)]
                m.poly(q if d > 0 else q[::-1], sl, 0.95)
    for sg in (-1, 1):                               # คานข้าง
        x0, x1 = sorted((8.1 * sg, 9.5 * sg))
        m.box(x0, x1, -0.32, 0.32, 5.15, 5.60, 0, skip="we", k=0.85)
        m.box(x0, x1, -0.22, 0.22, 5.60, 6.20, 8, skip="webt", k=0.9)
        m.box(x0, x1, -0.36, 0.36, 6.20, 6.50, 1, skip="we", k=0.9)
    # แผงกลาง: จันทร์กลมในกรอบเมฆ (ไม่มีตัวหนังสือ)
    m.box(-3.5, 3.5, -0.52, 0.52, 9.56, 10.85, 2, skip="b", k=0.9)
    for sy in (-1, 1):
        t = Mesh()
        t.slab([(-3.62, 9.56), (3.62, 9.56), (3.62, 9.74), (-3.62, 9.74)], -0.62, -0.50, 3, edge=-1, back=False)
        t.slab([(-3.62, 10.68), (3.62, 10.68), (3.62, 10.86), (-3.62, 10.86)], -0.62, -0.50, 3, edge=-1, back=False)
        c = [(0.56 * math.cos(TAU * i / 12), 10.21 + 0.56 * math.sin(TAU * i / 12)) for i in range(12)]
        t.poly([(a * 1.2, -0.67, 10.21 + (b - 10.21) * 1.2) for a, b in c], 3)
        t.poly([(a, -0.74, b) for a, b in c], 26, 0.85)
        for s2 in (-1, 1):                           # ระลอกคลื่นซ้อนสองข้างจันทร์
            for i in range(4):
                x, r = s2 * (1.18 + 0.62 * i), 0.40
                for q0, q1, sl in ((0.0, 0.42, 24 if i % 2 else 27), (0.62, 1.0, 3)):
                    pts = [(x + r * q1 * math.cos(math.pi * j / 6), 9.86 + r * 1.55 * q1 * math.sin(math.pi * j / 6)) for j in range(7)]
                    if q0:
                        for j in range(6):
                            a0, a1 = math.pi * j / 6, math.pi * (j + 1) / 6
                            u, v = (x + r * q0 * math.cos(a0), 9.86 + r * 1.55 * q0 * math.sin(a0)), (x + r * q0 * math.cos(a1), 9.86 + r * 1.55 * q0 * math.sin(a1))
                            t.poly([(u[0], -0.60, u[1]), (pts[j][0], -0.60, pts[j][1]), (pts[j + 1][0], -0.60, pts[j + 1][1]), (v[0], -0.60, v[1])], sl)
                    else:
                        t.poly([(a, -0.60, b) for a, b in pts], sl, 0.8)
        m.merge(t, 0 if sy < 0 else 180)
    # ค้ำยันใต้ชายคา
    for x0, x1, z, d, n in ((-3.4, 3.4, 10.86, 0.95, 8), (-8.0, -3.9, 9.56, 0.85, 5), (3.9, 8.0, 9.56, 0.85, 5), (-10.2, -8.2, 6.50, 0.75, 3), (8.2, 10.2, 6.50, 0.75, 3)):
        for i in range(n):
            x = lerp(x0, x1, (i + 0.5) / n)
            m.box(x - 0.16, x + 0.16, -0.30, 0.30, z, z + 0.42, 9 if i % 2 else 3, skip="bt", k=0.7, kt=0.9, grow=(0.10, d - 0.30))
    E = 26
    tile_roof(m, -4.25, 4.25, 1.75, 11.12, 12.35, 0.62, 3, 5, 10, E, n=12)
    for sg in (-1, 1):
        a, b = sorted((3.75 * sg, 8.75 * sg))
        tile_roof(m, a, b, 1.65, 9.86, 10.95, 0.58, 3, 5, 10, E, n=8, inner=-sg)
        a, b = sorted((8.2 * sg, 10.95 * sg))
        tile_roof(m, a, b, 1.45, 6.86, 7.85, 0.52, 3, 5, 10, E, n=6, inner=-sg, hip=0.45)
    # ลูกแก้วไฟกลางสันหลังคา
    m.prism(K.circle(1, 8), [(12.4, 0.62), (12.62, 0.50), (12.80, 0.24), (12.92, 0.30)], [4, 3, 4], cap=(False, False))
    m.prism(K.circle(1, 10), [(12.88, 0.16), (13.05, 0.42), (13.35, 0.56), (13.65, 0.44), (13.85, 0.16)], [28, 28, 28, 28], [0.75, 0.9, 1, 1, 1], cap=(False, True), capslot=28)
    for i in range(5):
        t = Mesh()
        o = [(0.30, 13.55), (0.60, 13.45), (0.72, 13.85), (0.46, 14.12), (0.16, 14.5), (0.24, 14.02)]
        t.slab(o, -0.03, 0.03, 24, edge=-1)
        m.merge(t, 72 * i + 18)
    d = lantern_dragon()
    m.merge(d)
    m.merge(d, mir=True)
    for x, r, h, z in ((2.35, 0.56, 1.25, 7.56), (5.0, 0.56, 1.25, 7.56), (8.75, 0.36, 0.85, 5.1)):
        for sg in (-1, 1):
            K.lantern(m, x * sg, 0, z, r, h, 24, 3, 8)
            lamps.append((x * sg, 0, z - h * 0.5, 3.4 if r > 0.5 else 2.6, 0.95))
    lamps += [(0, sy * 0.9, 13.4, 3.5, 0.8) for sy in (-1, 1)]
    return dict(chunks=[m.chunk()], fin=dict(reach=2.0, k=0.8, lamps=lamps, rays=12),
                meta=dict(h=14.5, solids=[[7.75 * sg, 0, 0.72, 1.25] for sg in (-1, 1)] + [[9.75 * sg, 0, 0.72, 1.25] for sg in (-1, 1)], light=dict(color="#ff6a3c", z=6.8, range=16)))


# ================================================================ สถานีโค้งแก้ว / หอนาฬิกา
def clock(m, x, y, z, r, ring, face, dark, h=10.2, mi=1.2, n=20):
    """หน้าปัดนาฬิกาไม่มีตัวเลข มีแค่ขีดกับเข็ม (หันหน้า -Y)"""
    c = lambda q, i, k=n: (x + q * math.sin(TAU * i / k), z + q * math.cos(TAU * i / k))  # noqa: E731
    for i in range(n):
        a, b, d, e = c(r * 1.16, i), c(r * 1.16, i + 1), c(r * 0.97, i + 1), c(r * 0.97, i)
        m.poly([(e[0], y - 0.16, e[1]), (d[0], y - 0.16, d[1]), (b[0], y - 0.16, b[1]), (a[0], y - 0.16, a[1])], ring)
        m.poly([(a[0], y - 0.16, a[1]), (b[0], y - 0.16, b[1]), (b[0], y, b[1]), (a[0], y, a[1])], ring, 0.8)
        m.poly([(e[0], y - 0.05, e[1]), (d[0], y - 0.05, d[1]), (d[0], y - 0.16, d[1]), (e[0], y - 0.16, e[1])], ring, 0.6)
    m.poly([(c(r, i)[0], y - 0.05, c(r, i)[1]) for i in range(n)][::-1], face, 0.9)
    w = r * 0.05
    for i in range(12):
        ca, sa = math.cos(TAU * i / 12), math.sin(TAU * i / 12)
        q0, q1, ww = (0.70 if i % 3 == 0 else 0.80) * r, 0.92 * r, w * (1.5 if i % 3 == 0 else 1.0)
        m.poly([(x + q0 * sa + s * ww * ca, y - 0.10, z + q0 * ca - s * ww * sa) for s in (1, -1)][::-1] + [(x + q1 * sa + s * ww * ca, y - 0.10, z + q1 * ca - s * ww * sa) for s in (1, -1)], dark)
    for t, ln, ww in ((h / 12, 0.52, 1.7), (mi / 12, 0.80, 1.1)):
        ca, sa = math.cos(TAU * t), math.sin(TAU * t)
        p = lambda u, v: (x + r * u * sa + v * w * ww * ca, y - 0.13, z + r * u * ca - v * w * ww * sa)  # noqa: E731
        m.poly([p(-0.14, 1), p(-0.14, -1), p(ln * 0.8, -1), p(ln, 0), p(ln * 0.8, 1)][::-1], dark)


def sunburst(m, y, cx, cz, A, B, zs, r0, rays, seed, slots, broken, back):
    """กระจกสีรัศมีดวงอาทิตย์: แผงหลังสีเข้ม + บานแก้วแยกชิ้น (ร่องระหว่างบาน = ซี่เหล็ก)"""
    def dist(a):
        dx, dz = math.sin(a), math.cos(a)
        qa = (dx / A) ** 2 + (dz / B) ** 2
        qb = 2 * (cx * dx / A ** 2 + (cz - zs) * dz / B ** 2)
        qc = (cx / A) ** 2 + ((cz - zs) / B) ** 2 - 1
        d = (-qb + math.sqrt(max(qb * qb - 4 * qa * qc, 0))) / (2 * qa)
        return min(d, (zs - cz) / dz) if dz < -1e-6 else d
    pt = lambda a, d, yy: (cx + d * math.sin(a), yy, cz + d * math.cos(a))  # noqa: E731
    edge = [(x, z) for x, z in ((A * math.cos(math.pi * i / 24), zs + B * math.sin(math.pi * i / 24)) for i in range(25))]
    m.poly([(x, y, z) for x, z in edge], back, 0.9)
    rn = [0.0, 0.32, 0.66, 0.985]
    for i in range(rays):
        a0, a1 = TAU * (i - 0.5) / rays, TAU * (i + 0.5) / rays
        g = 0.055
        for j in range(3):
            u0, u1 = rn[j], rn[j + 1]
            q = []
            for a, u, e in ((a0, u0, 1), (a1, u0, -1), (a1, u1, -1), (a0, u1, 1)):
                b = a + e * g / max(lerp(r0, dist(a), u), 1.0) * 2.2
                q.append(pt(b, lerp(r0, dist(b), u) + (g * 1.6 if u == u0 else -g * 1.6), y - 0.12))
            if math.hypot(q[1][0] - q[0][0], q[1][2] - q[0][2]) < 0.05 or min(p[2] for p in q) < zs - 0.05:
                continue
            key = (i * 3 + j)
            sl = slots[(i * 2 + j * (1 + i % 2) + int(3 * rnd(seed, i, j))) % len(slots)]
            k = 0.62 + 0.38 * rnd(seed, i, j, 4)
            q = q[::-1]
            if K.newell(q)[1] > 0:
                q = q[::-1]
            if key in broken:                        # บานแตก: เหลือเศษคมติดกรอบ
                c = tuple(np.mean(q, 0))
                m.poly([q[0], q[1], tuple(K.lerp(np.asarray(q[1]), np.asarray(c), 0.55)), tuple(K.lerp(np.asarray(q[0]), np.asarray(c), 0.35))], sl, k * 0.8)
                m.poly([q[2], q[3], tuple(K.lerp(np.asarray(q[2]), np.asarray(c), 0.62))], sl, k * 0.7)
            else:
                m.poly(q, sl, [k, k, k * 0.8, k * 0.8])


@piece("station")
def arch_station():
    m = Mesh()
    A, B, zs = 13.0, 9.35, 4.75                      # โค้งหลัก (วงรี) จุดตั้งโค้ง
    el = lambda a, d=0.0: ((A + d) * math.cos(a), zs + (B + d) * math.sin(a))  # noqa: E731
    n = 16
    an = [math.pi * i / n for i in range(n + 1)]
    ys = [-6.9, -3.4, 0.0, 3.4, 6.8, 9.9]
    for i in range(n):                               # หลังคาโค้ง
        p, q = el(an[i]), el(an[i + 1])
        k0, k1 = 0.72 + 0.28 * math.sin(an[i]), 0.72 + 0.28 * math.sin(an[i + 1])
        for j in range(len(ys) - 1):
            m.poly([(p[0], ys[j], p[1]), (p[0], ys[j + 1], p[1]), (q[0], ys[j + 1], q[1]), (q[0], ys[j], q[1])], 4 if (i + j) % 2 else 5, [k0, k0, k1, k1])
        for y0, y1, d, sl in ((-3.7, -3.1, 0.28, 7), (-0.3, 0.3, 0.28, 7), (3.1, 3.7, 0.28, 7), (6.5, 7.1, 0.28, 7)):
            u, v = el(an[i], d), el(an[i + 1], d)
            m.poly([(u[0], y0, u[1]), (u[0], y1, u[1]), (v[0], y1, v[1]), (v[0], y0, v[1])], sl, 0.95)
            m.poly([(p[0], y0, p[1]), (u[0], y0, u[1]), (v[0], y0, v[1]), (q[0], y0, q[1])], sl, 0.8)
            m.poly([(p[0], y1, p[1]), (q[0], y1, q[1]), (v[0], y1, v[1]), (u[0], y1, u[1])], sl, 0.8)
    for y0, y1, f in ((-7.9, -6.6, -1), (9.2, 10.0, 1)):   # ซุ้มหน้า/หลัง: สองแถบซ้อน
        for d0, d1, ya, sl in ((-0.95, 0.0, 0.35, 0), (0.0, 0.62, 0.0, 1)):
            for i in range(n):
                a, b, c, d = el(an[i], d0), el(an[i + 1], d0), el(an[i + 1], d1), el(an[i], d1)
                y = (y0 + ya) if f < 0 else (y1 - ya)
                q = [(a[0], y, a[1]), (d[0], y, d[1]), (c[0], y, c[1]), (b[0], y, b[1])]
                m.poly(q if f < 0 else q[::-1], sl, 0.92 + 0.08 * (i % 2))
                yb = y1 if f < 0 else y0
                q = [(d[0], y, d[1]), (d[0], yb, d[1]), (c[0], yb, c[1]), (c[0], y, c[1])]
                if d1:
                    m.poly(q if f < 0 else q[::-1], sl, 0.95)
                yc = y + (0.75 if f < 0 else -0.75)
                q = [(a[0], y, a[1]), (b[0], y, b[1]), (b[0], yc, b[1]), (a[0], yc, a[1])]
                m.poly(q if f < 0 else q[::-1], sl, 0.6)
        for i in range(0, n + 1, 2):                 # ลิ่มหินตามแนวโค้ง
            if i in (0, n):
                continue
            a = an[i]
            t = Mesh()
            y = y0 - 0.12 if f < 0 else y1 + 0.12
            w = 0.045 if i != n // 2 else 0.075
            o = [el(a - w, -0.55), el(a - w, 0.85), el(a + w, 0.85), el(a + w, -0.55)]
            q = [(x, y, z) for x, z in o]
            t.poly(q if f < 0 else q[::-1], 1)
            for j in range(4):
                u, v = o[j], o[(j + 1) % 4]
                q = [(u[0], y, u[1]), (v[0], y, v[1]), (v[0], y - f * 0.5, v[1]), (u[0], y - f * 0.5, u[1])]
                t.poly(q if f > 0 else q[::-1], 1, 0.8)
            m.merge(t)
    glass = (25, 30, 26, 27, 25, 31, 29, 30)
    sunburst(m, -6.95, 0, 8.45, A - 0.95, B - 0.95, zs, 2.15, 18, 3, glass, {4, 19, 23, 37, 44, 50}, 6)
    t = Mesh()
    sunburst(t, -9.35, 0, 8.45, A - 0.95, B - 0.95, zs, 1.2, 18, 8, glass, {2, 10, 11, 28, 34, 47, 52}, 6)
    t.poly([(1.1 * math.cos(TAU * i / 12), -9.5, 8.45 + 1.1 * math.sin(TAU * i / 12)) for i in range(12)], 31, 0.7)
    m.merge(t, 180)
    clock(m, 0, -7.10, 8.45, 1.75, 9, 28, 11, 10.15, 1.7)
    # ผนังใต้โค้ง ประตูไฟอุ่น + ชานเสาหน้า
    m.box(-13.1, 13.1, -7.35, 9.55, 0, zs + 0.05, 0, skip="bt", k=0.8, kt=0.9)
    for x in (-10.2, -6.8, -3.4, 0, 3.4, 6.8, 10.2):
        o = K.arch(2.1, 3.35, 2.4, "low")
        lit = x in (-6.8, 0, 3.4, 10.2)
        m.merge(K.frame(o, 0.24, 0.26, 1, 25 if lit else 11, inset=0.10, kp=[1, 0.6, 0.5, 0.6, 1] if lit else 1), 0, (x, -7.35, 0.15))
        m.box(x - 0.06, x + 0.06, -7.56, -7.45, 0.15, 3.4, 10, skip="nbt")
        m.box(x - 1.05, x + 1.05, -7.56, -7.45, 2.1, 2.24, 10, skip="nwe")
    for x in (-8.4, -2.8, 2.8, 8.4):                 # ปากอุโมงค์ชานชาลาด้านหลัง
        o = K.arch(3.6, 4.1, 2.9, "low")
        m.merge(K.frame(o, 0.30, 0.32, 1, 11, inset=0.06), 180, (x, 9.55, 0))
        m.box(x - 1.8, x + 1.8, 9.60, 9.72, 2.95, 3.12, 30, skip="sbt", k=0.8)
    m.box(-13.4, 13.4, -10.0, -7.3, 4.30, 4.72, 1, skip="n", k=0.95, sl={"b": 2})
    m.box(-13.4, 13.4, -10.0, -7.3, 4.18, 4.31, 24, skip="nbt", k=0.42)
    for i in range(10):
        K.column(m, -12.6 + 2.8 * i, -9.55, 0.15, 4.2, 0.50, 0, 1, 2, sides=6)
    m.box(-13.5, 13.5, -10.0, -7.3, 0, 0.16, 2, skip="nb")
    for i in range(14):                              # ลูกกรงดาดฟ้าชาน
        x = -13.0 + 2.0 * i
        m.box(x - 0.13, x + 0.13, -9.95, -9.70, 4.72, 5.35, 7, skip="b")
    m.box(-13.2, 13.2, -9.92, -9.74, 5.18, 5.34, 1, skip="we")
    # ป้อมสองข้าง โดมทองแดงเขียว
    for sg in (-1, 1):
        t = Mesh()
        cx, cy = 16.6, -6.6
        p = K.redent(3.35, 3.35, 0.35, 1)
        t.prism(p, [(0, 1.012), (0.7, 1.012), (0.8, 0.97), (4.3, 0.96), (4.42, 1.015), (4.72, 1.015), (4.82, 0.96), (7.9, 0.95), (8.05, 1.015), (8.45, 1.015), (8.5, 0.98)], [2, 7, 0, 1, 1, 7, 0, 1, 1, 2],
                [0.8, 0.95, 0.9, 0.95, 1, 1, 0.9, 0.95, 1, 1, 0.9], at=(cx, cy), capslot=2)
        for a, s2 in ((0, 1), (90, 1), (-90, 1), (180, 1)):
            for z, w, h, lit in ((1.0, 1.5, 2.75, (a + sg) % 4), (5.2, 1.7, 2.3, (a + sg + 90) % 4)):
                u = Mesh()
                o = K.arch(w, h, h * 0.70, "low")
                on = (int(a / 90) + sg + (z > 3)) % 2 == 0
                u.merge(K.frame(o, 0.22, 0.24, 1, 25 if on else 11, inset=0.09, kp=[0.95, 0.6, 0.5, 0.6, 0.95] if on else 1))
                u.box(-0.05, 0.05, -0.20, -0.09, 0, h * 0.9, 10, skip="nbt")
                u.box(-w / 2, w / 2, -0.20, -0.09, h * 0.42, h * 0.42 + 0.1, 10, skip="nwe")
                t.merge(u, a, (cx + math.sin(math.radians(a)) * 3.24, cy - math.cos(math.radians(a)) * 3.24, z))
        for x in (-2.7, 2.7):
            for y in (-2.7, 2.7):
                t.prism(K.circle(1, 6), [(8.5, 0.34), (8.95, 0.34), (9.1, 0.46), (9.3, 0.30), (9.75, 0.02)], [7, 1, 1, 1], at=(cx + x, cy + y), cap=(False, False))
        t.prism(K.circle(1, 8, math.pi / 8), [(8.45, 2.35), (8.75, 2.35), (8.85, 1.95), (10.1, 1.90), (10.25, 2.25), (10.5, 2.25)], [7, 7, 0, 1, 1], [0.8, 0.95, 0.85, 0.9, 1, 1], at=(cx, cy), cap=(False, False))
        for i in range(8):
            u = Mesh()
            u.poly([(-0.46, -1.86, 9.0), (0.46, -1.86, 9.0), (0.44, -1.84, 9.95), (-0.44, -1.84, 9.95)], 24 if i % 2 == 0 else 30, 0.75)
            t.merge(u, 45 * i, (cx, cy, 0))
        t.prism(K.circle(1, 12), [(10.45, 2.12), (11.1, 1.98), (11.8, 1.55), (12.35, 0.90), (12.6, 0.34), (13.0, 0.28), (13.1, 0.42), (13.3, 0.36), (14.3, 0.03)], [8, 8, 8, 8, 9, 9, 9, 9], [0.8, 0.9, 1, 1, 1, 1, 1, 1, 1], at=(cx, cy), cap=(False, False))
        # ปีกยาวด้านหลังป้อม
        t.box(13.0, 19.4, -3.4, 9.9, 0, 5.0, 0, skip="bsw", k=0.8, kt=0.92)
        t.box(12.9, 19.75, -3.5, 10.0, 5.0, 5.4, 1, skip="bs", k=0.95, sl={"t": 5})
        t.box(13.0, 17.6, -3.0, 9.4, 5.4, 6.5, 4, skip="bw", k=0.85, kt=1, grow=(-0.8, -0.5))
        for i in range(4):
            u = Mesh()
            o = K.arch(1.7, 3.0, 2.1, "low")
            on = (i + sg) % 3 == 0
            u.merge(K.frame(o, 0.22, 0.24, 1, 25 if on else 11, inset=0.09, kp=[0.95, 0.6, 0.5, 0.6, 0.95] if on else 1))
            u.box(-0.85, 0.85, -0.20, -0.09, 1.3, 1.42, 10, skip="nwe")
            t.merge(u, 90, (19.4, -1.75 + 3.35 * i, 0.9))
        m.merge(t, mir=sg < 0)
    # แนวช่องแสงบนสันหลังคา
    m.box(-1.75, 1.75, -5.6, 8.6, 13.75, 14.55, 7, skip="bt", k=0.8, kt=0.95)
    for sg in (-1, 1):
        for i in range(7):
            u = Mesh()
            u.poly([(-0.72, -0.06, 0.18), (0.72, -0.06, 0.18), (0.72, -0.06, 0.62), (-0.72, -0.06, 0.62)], 25 if (i * 3 + sg) % 4 else 6, 0.85)
            m.merge(u, 90 * sg, (1.75 * sg, -4.6 + 2.05 * i, 13.75))
    m.poly([(-2.0, -5.8, 14.55), (2.0, -5.8, 14.55), (0, -5.8, 15.0)], 1)
    m.poly([(2.0, 8.8, 14.55), (-2.0, 8.8, 14.55), (0, 8.8, 15.0)], 1)
    m.poly([(2.0, -5.8, 14.55), (2.0, 8.8, 14.55), (0, 8.8, 15.0), (0, -5.8, 15.0)], 5)
    m.poly([(-2.0, 8.8, 14.55), (-2.0, -5.8, 14.55), (0, -5.8, 15.0), (0, 8.8, 15.0)], 5)
    m.poly([(-2.0, -5.8, 14.55), (-2.0, 8.8, 14.55), (2.0, 8.8, 14.55), (2.0, -5.8, 14.55)], 2, 0.7)
    m.warp(lambda x, y, z: (x * 0.9955, y * 0.988, z))
    lamps = [(x, -9.0, 3.6, 3.2, 0.7) for x in (-11, -5.5, 0, 5.5, 11)] + [(0, -8.2, 8.4, 3.2, 0.6)] + [(16.6 * sg, -6.6, 9.6, 3.4, 0.7) for sg in (-1, 1)]
    return dict(chunks=[m.chunk()], fin=dict(reach=2.8, k=0.8, lamps=lamps, rays=10), meta=dict(box=[20, 10], h=15, light=dict(color="#ffc56e", z=5, range=22)))


@piece("station")
def clock_tower():
    m = Mesh()
    p = K.redent(1, 1, 0.12, 1)
    m.prism(p, [(0, 2.0), (0.36, 2.0), (0.42, 1.80), (0.80, 1.78), (0.95, 1.52)], [2, 2, 7, 1], [0.8, 0.95, 0.95, 1, 0.95], cap=(False, False))
    m.prism(p, [(0.95, 1.40), (3.2, 1.33), (3.3, 1.50), (3.55, 1.50), (3.62, 1.30), (6.9, 1.20), (7.0, 1.42), (7.22, 1.42), (7.3, 1.34), (9.45, 1.34), (9.55, 1.66), (9.85, 1.66), (9.92, 1.38)], [0, 1, 1, 7, 0, 1, 1, 7, 0, 1, 1, 2],
            [0.8, 0.95, 1, 1, 0.85, 0.95, 1, 1, 0.9, 0.95, 1, 1, 0.8], cap=(False, False))
    for i in range(4):
        t = Mesh()
        clock(t, 0, -1.34, 8.38, 0.86, 9, 28, 11, 10.15, 1.7, n=14)
        o = K.arch(0.95, 1.85, 1.25, "low")
        t.merge(K.frame(o, 0.13, 0.20, 1, 12 if i == 0 else 11, inset=0.07), 0, (0, -1.36, 0.95))
        for z, h, on in ((4.05, 0.95, i % 2 == 0), (5.55, 0.85, i % 2 == 1)):
            o = K.arch(0.52, h, h * 0.68, "low")
            t.merge(K.frame(o, 0.10, 0.17, 1, 25 if on else 11, inset=0.07, kp=0.9), 0, (0, -1.27, z))
        t.slab([(-1.05, 9.82), (1.05, 9.82), (0.62, 10.12), (0, 10.72), (-0.62, 10.12)], -1.62, -1.44, 1, edge=7)   # จั่วเล็กเหนือหน้าปัด
        m.merge(t, 90 * i)
    m.prism(p, [(9.85, 1.42), (10.35, 1.16), (10.75, 0.72), (10.9, 0.52), (11.0, 0.62), (11.15, 0.62), (11.22, 0.34)], [12, 12, 12, 9, 9, 9], [0.85, 0.95, 1, 1, 1, 1, 0.9], cap=(False, False))
    m.prism(K.circle(1, 6), [(11.15, 0.26), (11.38, 0.34), (11.52, 0.14), (12.0, 0.01)], [20, 20, 20], cap=(False, False))
    for x in (-1.5, 1.5):
        for y in (-1.5, 1.5):
            m.prism(K.circle(1, 5), [(0.85, 0.20), (1.20, 0.17), (1.28, 0.24), (1.62, 0.24), (1.85, 0.02)], [21, 21, 24, 21], at=(x, y), cap=(False, False))
    lamps = [(1.6 * sx, 1.6 * sy, 1.5, 2.6, 0.85) for sx in (-1, 1) for sy in (-1, 1)] + [(1.7 * math.sin(a), -1.7 * math.cos(a), 8.4, 1.5, 0.6) for a in (0, TAU / 4, TAU / 2, TAU * 0.75)]
    return dict(chunks=[m.chunk()], fin=dict(reach=1.4, k=0.8, lamps=lamps), meta=dict(box=[2, 2], h=12, light=dict(color="#ffe6bc", z=8.4, range=11)))


# ================================================================ หอกล่องแหว่ง
@piece("tower")
def block_tower():
    N, C, H, LV = 5, 4.4, 3.6, 24
    # มุมที่แหว่ง: (มุม x, มุม y) -> จำนวนกล่องที่หายต่อชั้น (แต่ละมุมกัดคนละระดับ เป็นขั้นบันไดคนละจังหวะ)
    S1, S2, S3 = {(0, 0)}, {(0, 0), (1, 0), (0, 1)}, {(0, 0), (1, 0), (0, 1), (1, 1)}
    S4 = S3 | {(2, 0), (0, 2)}
    S5 = S4 | {(2, 1), (1, 2), (2, 2)}
    bite = {(1, 0): {5: S1, 6: S2, 7: S3, 8: S4, 9: S3, 10: S2, 11: S1},
            (0, 1): {11: S1, 12: S2, 13: S3, 14: S4, 15: S4, 16: S3, 17: S1},
            (0, 0): {15: S1, 16: S1, 17: S2, 18: S3, 19: S4, 20: S5, 21: S5, 22: S5 | {(3, 0), (3, 1)}, 23: S5 | {(3, 0), (3, 1), (3, 2)}}}

    def solid(i, j, k):
        if not (0 <= i < N and 0 <= j < N and 0 <= k < LV):
            return False
        for (cx, cy), lv in bite.items():
            a, b = (N - 1 - i if cx else i), (N - 1 - j if cy else j)
            if k in lv and (a, b) in lv[k]:
                return False
        return True
    m = Mesh(facet=0.16)
    X = lambda i: (i - N / 2) * C  # noqa: E731
    dirs = {"s": (0, -1), "e": (1, 0), "n": (0, 1), "w": (-1, 0)}
    piers = {}

    def face(d, plane, u0, u1, z0, z1, off, slot, k=1.0, k1=None):
        """แผ่นตั้งบนด้าน d ที่ระนาบ plane ยื่นออก off"""
        k1 = k if k1 is None else k1
        p = plane + off if d in "en" else plane - off
        q = {"s": [(u0, p, z0), (u1, p, z0), (u1, p, z1), (u0, p, z1)], "n": [(u1, p, z0), (u0, p, z0), (u0, p, z1), (u1, p, z1)],
             "e": [(p, u0, z0), (p, u1, z0), (p, u1, z1), (p, u0, z1)], "w": [(p, u1, z0), (p, u0, z0), (p, u0, z1), (p, u1, z1)]}[d]
        m.poly(q, slot, [k, k, k1, k1])

    def shelf(d, plane, u0, u1, z, off, up, slot, k=1.0):
        p = plane + off if d in "en" else plane - off
        a, b = sorted((plane, p))
        x0, x1, y0, y1 = (u0, u1, a, b) if d in "sn" else (a, b, u0, u1)
        q = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        m.poly(q if up else q[::-1], slot, k)
    # (จุดงอก, ทิศหลัก, ยาว, หนา, จำนวนแท่ง)
    clusters = [((-3.2, -3.8, 73.5), (-0.62, -0.62, 0.62), 15.5, 2.3, 11), ((-7.4, 2.6, 68.5), (-0.92, -0.10, 0.55), 12.0, 1.7, 7), ((2.2, -8.2, 77.5), (0.05, -0.85, 0.70), 11.0, 1.6, 7),
                ((-5.6, 6.2, 50.5), (-0.72, 0.72, 0.42), 12.0, 1.8, 9), ((-9.0, 2.2, 57.5), (-0.95, 0.25, 0.35), 7.0, 1.2, 5), ((1.0, 9.8, 57.0), (0.05, 0.95, 0.42), 7.5, 1.2, 5),
                ((10.6, 3.2, 66.0), (0.95, 0.10, 0.42), 9.5, 1.5, 7), ((10.6, -4.6, 53.5), (0.95, -0.10, 0.28), 6.0, 1.0, 4), ((4.8, 10.6, 74.5), (0.20, 0.92, 0.48), 10.0, 1.5, 7),
                ((7.6, -7.4, 35.8), (0.62, -0.65, 0.48), 6.5, 1.1, 6), ((5.8, 6.2, 85.8), (0.30, 0.25, 0.95), 0.0, 0.0, 0)]

    def taint(d, pl, u, z):
        """ความใกล้ผลึก 0..1 ของจุดบนผนัง"""
        x, y = (u, pl) if d in "sn" else (pl, u)
        return max(1 - math.sqrt((x - p[0]) ** 2 + (y - p[1]) ** 2 + ((z - p[2]) * 0.8) ** 2) / (ln * 1.15 + 1.5) for p, _, ln, _, n in clusters if n)
    lit = 0
    for k in range(LV):
        z = k * H
        for d, (dx, dy) in dirs.items():
            for line in range(N):
                run = []
                for q in range(N + 1):
                    i, j = (q, line) if d in "sn" else (line, q)
                    e = q < N and solid(i, j, k) and not solid(i + dx, j + dy, k)
                    if e:
                        run.append(q)
                        for u in (q, q + 1):
                            piers.setdefault((d, line, u), {}).setdefault(k, 0)
                            piers[(d, line, u)][k] += 1
                    elif run:
                        u0, u1 = X(run[0]), X(run[-1] + 1)
                        pl = X(line + (1 if d in "en" else 0))
                        a, b = u0 - 0.24, u1 + 0.24
                        if k == 0:                   # ล็อบบี้สูงโปร่ง
                            face(d, pl, u0, u1, 0, H, 0, 25, 1.0, 0.45)
                            face(d, pl, a, b, 0, 0.5, 0.24, 4, 0.8)
                            shelf(d, pl, a, b, 0.5, 0.24, True, 4)
                        else:
                            hz = 0.95
                            face(d, pl, a, b, z - 0.12, z + hz, 0.24, 1 if k % 6 == 0 else 0, 0.95)
                            shelf(d, pl, a, b, z + hz, 0.24, True, 0, 0.9)
                            shelf(d, pl, a, b, z - 0.12, 0.24, False, 2, 0.8)
                            face(d, pl, u0, u1, z + hz, z + H - 0.12, 0, 20 if (run[0] + k) % 3 else 21)
                            for q2 in run:           # หน้าต่างไฟติดบางดวง
                                for h2 in range(2):
                                    r = rnd(q2, h2, k, ord(d), line)
                                    u = X(q2) + 0.42 + h2 * (C / 2 - 0.12)
                                    w = taint(d, pl, u + 0.75, z + 2)
                                    if w > 0:        # ห้องที่ผลึกลามถึง: ไฟม่วง
                                        if r < 0.28 + 0.6 * w:
                                            lit += 1
                                            face(d, pl, u, u + C / 2 - 0.70, z + hz + 0.28, z + H - 0.42, 0.15, 28 if r < 0.42 * w else 29, 0.45 + 0.5 * w, 0.30 + 0.4 * w)
                                    elif r < 0.24:
                                        lit += 1
                                        face(d, pl, u, u + C / 2 - 0.70, z + hz + 0.28, z + H - 0.42, 0.15, 24 if r < 0.05 else 25 if r < 0.17 else 26, 1.0, 0.72)
                        run = []
        for i in range(N):
            for j in range(N):
                if not solid(i, j, k):
                    continue
                if not solid(i, j, k + 1):
                    zt = (k + 1) * H - 0.12
                    m.poly([(X(i), X(j), zt), (X(i + 1), X(j), zt), (X(i + 1), X(j + 1), zt), (X(i), X(j + 1), zt)], 2, 0.9)
                if k and not solid(i, j, k - 1):
                    m.poly([(X(i), X(j + 1), z), (X(i + 1), X(j + 1), z), (X(i + 1), X(j), z), (X(i), X(j), z)], 5, 0.8)
    for (d, line, u), ks in piers.items():           # เสาครีบแนวตั้งต่อเนื่องหลายชั้น
        ks = sorted(ks)
        s0 = ks[0]
        for a, b in zip(ks, ks[1:] + [None]):
            if b != a + 1:
                pl, uu = X(line + (1 if d in "en" else 0)), X(u)
                w, off = 0.20, 0.42
                z0, z1 = s0 * H, (a + 1) * H
                face(d, pl, uu - w, uu + w, z0, z1, off, 1, 0.95)
                p = pl + off if d in "en" else pl - off
                for e, uv in ((-1, uu - w), (1, uu + w)):
                    q = [(uv, pl, z0), (uv, p, z0), (uv, p, z1), (uv, pl, z1)] if d in "sn" else [(pl, uv, z0), (p, uv, z0), (p, uv, z1), (pl, uv, z1)]
                    n = K.newell(q)
                    m.poly(q if (n[0] if d in "sn" else n[1]) * e > 0 else q[::-1], 0, 0.85)
                s0 = b
    # ดาดฟ้า: กล่องเครื่อง เสาสัญญาณ ไฟเตือน
    zt = LV * H - 0.12
    m.box(4.6, 9.4, 4.4, 9.6, zt, zt + 1.7, 0, k=0.9)
    m.box(-1.5, 3.4, 5.6, 9.0, zt, zt + 0.95, 2, k=0.9)
    K.rod(m, (7.0, 7.0, zt + 1.6), (7.0, 7.0, 89.55), 0.16, 4, 4, r1=0.07)
    m.prism(K.circle(0.24, 5), [(89.45, 0.7), (89.65, 1.0), (90.0, 0.5)], 31, at=(7.0, 7.0))
    # ผลึกรอยแยกกัดกินครึ่งบน
    sd = 0
    for p, d, ln, r, n in clusters:
        for i in range(n):
            sd += 1
            w = TAU * (i / max(n - 1, 1) + 0.12 * rnd(sd, 1))    # แท่งเล็กกางออกรอบแท่งใหญ่เหมือนพัด
            R = S.basis_from_dir(d).astype(float)
            t = 0.0 if i == 0 else 0.42 + 0.38 * rnd(sd, 2)
            v = R @ np.array([t * math.cos(w), t * math.sin(w), 1.0])
            o = np.asarray(p, float) + R @ (np.array([math.cos(w), math.sin(w), 0.0]) * r * (0 if i == 0 else 1.1 + 0.8 * rnd(sd, 4)))
            q = 1.0 if i == 0 else 0.36 + 0.42 * rnd(sd, 7)
            K.crystal(m, tuple(o), tuple(v), ln * q, r * (0.50 + 0.50 * q), 7 if i % 2 else 6, 28 if i % 3 != 1 else 29, 6 if i == 0 else 5, sd, sink=ln * 0.22)
    return dict(chunks=[m.chunk()], gap=0.06, fin=dict(reach=4.0, k=0.75, rays=10, fade=(30, 90, 0.62)), meta=dict(box=[11.3, 11.3], h=90, light=dict(color="#a45cff", z=72, range=45)))


# ================================================================ กระจกแต่งตัว
@piece("mirror")
def mirror():
    m = Mesh(facet=0.10)
    L, D, G = 22, 23, 20                             # แล็กเกอร์ดำ / ดำอมม่วง / ทองเงา
    # แท่นฐานลดหลั่น ขาสิงห์ ลิ้นชักสามช่อง
    m.box(-1.70, 1.70, -0.80, 0.80, 0, 0.10, 0, k=0.9)
    for sx in (-1, 1):
        for sy in (-1, 1):
            o = [(0.95, 0.10), (1.62, 0.10), (1.66, 0.20), (1.50, 0.26), (1.58, 0.40), (0.80, 0.40), (0.98, 0.28)]
            y0, y1 = sorted((sy * 0.74, sy * 0.60))
            m.slab([(sx * a, b) for a, b in o], y0, y1, G, edge=4)
        x0, x1 = sorted((sx * 1.64, sx * 1.52))
        m.box(x0, x1, -0.60, 0.60, 0.10, 0.40, 0, skip="bt")
    m.box(-1.52, 1.52, -0.56, 0.56, 0.10, 0.40, 0, skip="bt", k=0.6)
    m.box(-1.66, 1.66, -0.76, 0.76, 0.40, 0.47, G, skip="")
    m.box(-1.56, 1.56, -0.68, 0.68, 0.47, 0.86, L, skip="b")
    m.box(-1.64, 1.64, -0.74, 0.74, 0.86, 0.93, G, skip="")
    for sy, deg in ((-1, 0), (1, 180)):
        for x in (-1.0, 0, 1.0):
            t = Mesh()
            t.poly([(x - 0.42, -0.70, 0.52), (x + 0.42, -0.70, 0.52), (x + 0.42, -0.70, 0.81), (x - 0.42, -0.70, 0.81)], 21)
            t.poly([(x - 0.37, -0.72, 0.56), (x + 0.37, -0.72, 0.56), (x + 0.37, -0.72, 0.77), (x - 0.37, -0.72, 0.77)], D)
            t.poly([(x - 0.17, -0.74, 0.665), (x, -0.74, 0.60), (x + 0.17, -0.74, 0.665), (x, -0.74, 0.73)], G)
            m.merge(t, deg)
    # เสาข้างสองต้น หัวเม็ดบัวตูม
    ch = []
    for sx in (-1, 1):
        pr = [(0.17, 0.93), (0.17, 1.02), (0.10, 1.08), (0.10, 2.18), (0.145, 2.24), (0.145, 2.34), (0.095, 2.40), (0.085, 3.52), (0.14, 3.58), (0.14, 3.68), (0.08, 3.74), (0.155, 3.92), (0.12, 4.12), (0.0, 4.46)]
        ch.append(S.lathe(pr, L, 8, (sx * 1.42, 0, 0), fslots=[G, G, L, G, G, G, L, G, G, G, G, G, G], angle=40))
        for z in (1.62, 2.98):                       # แขนยึดกรอบ
            K.rod(m, (sx * 1.40, 0, z), (sx * 0.95, 0, z + 0.04), 0.05, G, 6)
    # บานกระจกทรงกลีบบัว + กรอบแล็กเกอร์ลายทอง
    half = [(0.0, 1.18), (0.34, 1.19), (0.62, 1.27), (0.82, 1.46), (0.92, 1.76), (0.97, 2.16), (1.00, 2.60), (0.98, 3.00), (0.91, 3.34), (0.77, 3.62), (0.56, 3.84), (0.32, 3.99), (0.13, 4.10), (0.0, 4.24)]
    pane = half + [(-x, z) for x, z in half[-2:0:-1]]
    c = (0.0, 2.55)
    sc = lambda q, w: [(x + (0 if abs(x) < 1e-6 else math.copysign(w, x)) * (0.55 + 0.45 * min(1, abs(x) / 0.6)), z + (w if z > c[1] else -w) * min(1, abs(z - c[1]) / 1.0)) for x, z in q]  # noqa: E731
    r0, r1, r2, r3 = pane, sc(pane, 0.05), sc(pane, 0.24), sc(pane, 0.30)
    n = len(pane)
    for sy in (-1, 1):
        def ring(a, b, ya, yb, slot, k=1.0):
            for i in range(n):
                j = (i + 1) % n
                q = [(a[i][0], sy * ya, a[i][1]), (b[i][0], sy * yb, b[i][1]), (b[j][0], sy * yb, b[j][1]), (a[j][0], sy * ya, a[j][1])]
                m.poly(q if sy < 0 else q[::-1], slot, k)
        ring(r0, r1, 0.06, 0.13, G)
        ring(r1, r2, 0.13, 0.13, L)
        ring(r2, r3, 0.13, 0.08, G)
        ring(r3, r3, 0.08, 0.0, 21)
        for i in range(n):                           # ลายประจำยามบนกรอบ
            j = (i + 1) % n
            p = ((r1[i][0] + r1[j][0] + r2[i][0] + r2[j][0]) / 4, (r1[i][1] + r1[j][1] + r2[i][1] + r2[j][1]) / 4)
            t = K._unit(r2[j][0] - r2[i][0], r2[j][1] - r2[i][1])
            a, b = 0.13, 0.065
            q = [(p[0] - t[0] * a, p[1] - t[1] * a), (p[0] + t[1] * b, p[1] - t[0] * b), (p[0] + t[0] * a, p[1] + t[1] * a), (p[0] - t[1] * b, p[1] + t[0] * b)]
            q = [(x, sy * 0.15, z) for x, z in q]
            m.poly(q if K.newell(q)[1] * sy > 0 else q[::-1], G)
    kz = lambda z: 0.30 + 0.55 * K.smooth((z - 1.0) / 3.0)   # แก้วมืดที่ขอบ เรืองที่ใจกลางเหมือนมีห้องอื่นอยู่ข้างใน
    mid = [(x * 0.62, c[1] + 0.25 + (z - c[1]) * 0.62) for x, z in pane]
    core = [(x * 0.26, c[1] + 0.45 + (z - c[1]) * 0.28) for x, z in pane]
    for i in range(n):
        j = (i + 1) % n
        m.poly([(pane[i][0], -0.06, pane[i][1]), (pane[j][0], -0.06, pane[j][1]), (mid[j][0], -0.06, mid[j][1]), (mid[i][0], -0.06, mid[i][1])], 26, [0.34 * kz(pane[i][1]) / 0.85, 0.34 * kz(pane[j][1]) / 0.85, kz(mid[j][1]), kz(mid[i][1])])
        m.poly([(mid[i][0], -0.06, mid[i][1]), (mid[j][0], -0.06, mid[j][1]), (core[j][0], -0.06, core[j][1]), (core[i][0], -0.06, core[i][1])], 26, [kz(mid[i][1]), kz(mid[j][1]), 1.0, 1.0])
    m.poly([(x, -0.06, z) for x, z in core], 26, 1.0)
    for a, b in ((-0.62, 0.24), (-0.24, 0.09)):      # แสงสะท้อนเฉียง
        z0, z1, sk = 1.62, 3.30, 0.56
        zm = (z0 + z1) / 2
        m.poly([(a, -0.085, z0), (a + b, -0.085, z0), (a + b + sk / 2, -0.085, zm), (a + sk / 2, -0.085, zm)], 24, [0.42, 0.42, 0.85, 0.85])
        m.poly([(a + sk / 2, -0.085, zm), (a + b + sk / 2, -0.085, zm), (a + b + sk, -0.085, z1), (a + sk, -0.085, z1)], 24, [0.85, 0.85, 0.40, 0.40])
    m.poly([(x, 0.06, z) for x, z in reversed(pane)], 0)     # หลังกระจก: แผงดำลายดอกไม้ทอง
    for i in range(8):
        a = 90 + 45 * i
        ln = 0.80 if i % 2 == 0 else 0.56
        p = K.leaf(0.12 * math.cos(math.radians(a)), 2.55 + 0.12 * math.sin(math.radians(a)), a, ln * (1.25 if i in (0, 4) else 0.9), 0.30, 0.085)
        m.poly(p if K.newell(p)[1] > 0 else p[::-1], 21 if i % 2 else 3)
    m.prism(K.circle(1, 8), [(0, 0.15), (0.05, 0.08)], G)
    q = Mesh()
    q.prism(K.circle(0.16, 8), [(0, 1.0), (0.05, 0.6)], G)
    q.warp(lambda x, y, z: (x, 0.085 + z, 2.55 - y))
    m.merge(q)
    # ยอดกระจัง: กลีบไฟซ้อนล้อมดวงแก้วจันทร์
    crest = [((0.0, 4.36), 90, 0.69, 0.40), ((0.16, 4.30), 62, 0.60, 0.26), ((0.30, 4.20), 38, 0.58, 0.24), ((0.52, 4.05), 18, 0.56, 0.22), ((0.78, 3.80), 2, 0.46, 0.19)]
    for i, ((x, z), a, ln, wd) in enumerate(crest):
        for sx in ((1,) if i == 0 else (1, -1)):
            for y, d in ((-0.05 - 0.012 * i, 1), (0.05 + 0.012 * i, -1)):
                p = K.leaf(x, z - 0.05, a, ln, wd * 1.5, y, 0.35 if i else 0.0)
                if i == 0:                           # กลีบกลางสมมาตร
                    p = [(-0.17, y, z), (0.17, y, z), (0.25, y, z + 0.20), (0.15, y, z + 0.40), (0.0, y, 5.0), (-0.15, y, z + 0.40), (-0.25, y, z + 0.20)]
                p = [(sx * u, v, w) for u, v, w in p]
                m.poly(p if K.newell(p)[1] * d < 0 else p[::-1], G if i % 2 == 0 else 21)
    for d in (1, -1):                                # ดวงจันทร์เม็ดเล็กกลางยอด
        for r, y, sl in ((0.17, 0.17, 21), (0.115, 0.19, 28)):
            q = [(r * math.cos(TAU * i / 10), -d * y, 4.52 + r * math.sin(TAU * i / 10)) for i in range(10)]
            m.poly(q if d > 0 else q[::-1], sl)
            for i in range(10):
                a, b = q[i], q[(i + 1) % 10]
                w = [a, (a[0], -d * 0.05, a[2]), (b[0], -d * 0.05, b[2]), b]
                if sl == 21:
                    m.poly(w if d > 0 else w[::-1], 21, 0.8)
    for sx in (-1, 1):                               # โคมเล็กบนแท่น
        m.prism(K.circle(1, 6), [(0.93, 0.11), (1.0, 0.07), (1.05, 0.12), (1.28, 0.12), (1.42, 0.02)], [G, G, 27, G], at=(sx * 1.0, -0.50), cap=(False, False))
    ch.append(m.chunk())
    lamps = [(sx * 1.0, -0.5, 1.15, 1.1, 0.7) for sx in (-1, 1)]
    return dict(chunks=ch, gap=0.012, fin=dict(reach=0.6, k=0.7, lamps=lamps), meta=dict(box=[1.7, 0.8], h=5, light=dict(color="#8fc8e6", z=2.6, range=6)))


# ================================================================ ลานประลอง
@piece("ring")
def duel_ring():
    m = Mesh(facet=0.08)
    n, zt = 48, 0.25
    P = lambda r, i, z=zt: (r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z)  # noqa: E731

    def band(r0, r1, fn, z0=zt, z1=zt, k=1.0):
        for i in range(n):
            sl = fn(i)
            m.poly([P(r0, i, z0), P(r1, i, z1), P(r1, i + 1, z1), P(r0, i + 1, z0)], sl, k if sl >= 24 else k * (0.92 + 0.08 * (i % 2)))

    def star(r0, r1, step, a, b, off=0):
        """แถบกลีบแหลม: ฐานอยู่วงใน ยอดอยู่วงนอก จุดทุกจุดอยู่บนตาราง 48 ส่วน รอยต่อจึงสนิท"""
        h = step // 2
        for q in range(0, n, step):
            i = q + off
            m.poly([P(r1, i + h)] + [P(r0, i + step - j) for j in range(step + 1)], a, [1.0] + [0.80] * (step + 1))
            m.poly([P(r0, i + step)] + [P(r1, i + h + j) for j in range(step + 1)], b, [0.8] + [0.95] * (step + 1))
    m.poly([P(1.5, i) for i in range(n)], 3, 0.95)
    star(1.5, 3.3, 6, 6, 3)
    band(3.3, 3.55, lambda i: 6)
    star(3.55, 7.0, 6, 0, 5, 3)
    band(7.0, 7.25, lambda i: 24, k=0.55)
    star(7.25, 9.6, 4, 9, 7)
    band(9.6, 9.85, lambda i: 6)
    band(9.85, 12.0, lambda i: (0, 7, 2)[i % 3])
    band(12.0, 12.2, lambda i: 25, k=0.9)
    band(12.2, 13.35, lambda i: 1 if (i + 3) % 12 >= 6 else 8)
    band(13.35, 14.0, lambda i: 7 if (i + 3) % 12 >= 6 else 1, zt, 0.0, 0.9)
    lamps = []
    for q in range(4):                               # สี่ช่วงโค้ง เว้นช่องเข้าทิศเหนือ ใต้ ออก ตก
        ag = [math.radians(90 * q + a) for a in (15, 30, 45, 60, 75)]
        R = 12.75
        for j, a in enumerate(ag):
            x, y = R * math.cos(a), R * math.sin(a)
            if j in (0, 4):                          # เสาประตูสูงหัวโคม
                m.prism(K.redent(0.26, 0.26, 0.07, 1), [(zt, 1.7), (zt + 0.32, 1.7), (zt + 0.42, 1.1), (2.55, 0.95), (2.62, 1.45), (2.80, 1.45)], [1, 1, 22, 20, 20], at=(x, y), capslot=21)
                m.prism(K.circle(0.30, 6), [(2.80, 0.55), (2.92, 0.95), (3.34, 1.0), (3.42, 1.25), (3.72, 0.10)], [21, 24, 21, 21], at=(x, y), cap=(False, False))
                for z in (0.95, 1.75):
                    m.prism(K.redent(0.33, 0.33, 0.07, 1), [(z, 1.0), (z + 0.10, 1.0)], 20, at=(x, y))
                lamps.append((x, y, 2.6, 3.4, 0.85))
            else:
                m.prism(K.circle(0.17, 6), [(zt, 1.6), (zt + 0.22, 1.5), (zt + 0.30, 1.0), (1.58, 0.9), (1.64, 1.3), (1.78, 1.3), (1.98, 0.15)], [1, 1, 3, 20, 20, 20], at=(x, y), cap=(False, False))
        for a, b in zip(ag, ag[1:]):                 # เชือกสามเส้นหย่อนเล็กน้อย
            for z, sl in ((0.72, 8), (1.10, 4), (1.48, 8)):
                pts = [(R * math.cos(lerp(a, b, t)) if 0 < t < 1 else R * math.cos(a if t == 0 else b), R * math.sin(lerp(a, b, t)) if 0 < t < 1 else R * math.sin(a if t == 0 else b), z - 0.10 * math.sin(math.pi * t)) for t in (0, 0.5, 1)]
                for u, v in zip(pts, pts[1:]):
                    K.rod(m, u, v, 0.055, sl, 4)
    return dict(chunks=[m.chunk()], gap=0.02, fin=dict(reach=1.2, k=0.65, lamps=lamps),
                meta=dict(h=3.7, walk=dict(r=14, top=13.35, z=0.25), arcs=[[12.75, 90 * q + 15, 90 * q + 75] for q in range(4)], light=dict(color="#ffb35a", z=3.2, range=18)))


# ================================================================ รถไฟฟ้าและสถานีลอยฟ้า
@piece("sky")
def sky_pillar():
    m = Mesh()
    p = K.redent(0.80, 1.0, 0.24, 1)
    m.prism(p, [(0, 1.75, 1.6), (0.45, 1.75, 1.6), (0.60, 1.25, 1.2)], [2, 2], [0.75, 0.95, 0.9], cap=(False, True), capslot=2)
    m.prism(p, [(0.55, 1.12), (0.95, 1.12), (1.35, 1.12), (1.75, 1.12), (2.15, 1.12)], [7, 8, 7, 8], [0.8, 0.95, 0.95, 0.95, 0.95], capslot=2)
    m.prism(p, [(2.10, 1.0), (4.6, 1.0), (6.2, 1.0)], [0, 0], [0.92, 1.0, 0.85], cap=(False, False))
    lp = []                                          # หัวเสาผายเป็นปีกรับราง
    for z, hx, hy in ((6.2, 0.80, 1.0), (7.0, 0.86, 1.35), (7.75, 0.98, 2.5), (8.25, 1.10, 4.05), (9.0, 1.10, 4.15)):
        lp.append([(x, y, z) for x, y in K.redent(hx, hy, 0.22, 1)])
    m.loops(lp, [0, 0, 1, 1], [0.85, 0.85, 0.8, 0.8, 1.0], capslot=2)
    for sy in (-1, 1):
        t = Mesh()                                   # ป้ายไฟแนวตั้งลายนามธรรม + สายไฟ
        t.box(-0.42, 0.42, -1.20, -0.98, 2.6, 5.3, 3, skip="n", k=0.95)
        t.poly([(-0.34, -1.26, 2.7), (0.34, -1.26, 2.7), (0.34, -1.26, 5.2), (-0.34, -1.26, 5.2)], 30 if sy < 0 else 29, [0.35, 0.35, 0.85, 0.85])
        for i, (z, w, sl) in enumerate(((3.0, 0.26, 26), (3.42, 0.15, 24), (3.84, 0.22, 26), (4.62, 0.12, 24))):
            t.poly([(-w, -1.32, z), (w, -1.32, z), (w, -1.32, z + 0.16), (-w, -1.32, z + 0.16)], sl if sy < 0 else (25 if sl == 24 else 31), 0.8)
        t.box(-0.65, 0.65, -3.5, -3.15, 7.86, 7.98, 24, skip="t", k=0.9)
        m.merge(t, 0 if sy < 0 else 180)
    K.rod(m, (0.87, 0.35, 0.6), (0.87, 0.35, 7.0), 0.07, 8, 4)
    K.rod(m, (0.87, 0.55, 0.6), (0.87, 0.55, 7.0), 0.05, 10, 4)
    m.box(0.80, 1.05, 0.12, 0.72, 2.5, 3.4, 9, skip="w")
    lamps = [(0, 3.3 * s, 7.4, 3.0, 0.5) for s in (-1, 1)]
    return dict(chunks=[m.chunk()], fin=dict(reach=2.0, k=0.8, lamps=lamps), meta=dict(box=[1.4, 1.6], h=9, light=dict(color="#dcecff", z=7.5, range=9)))


def track_section(m, x0, x1, parapet=True):
    """หน้าตัดคานกล่องรางคู่ ผิวบน z = 10.5"""
    pr = [(2.0, 8.90), (2.5, 9.02), (4.25, 9.78), (4.50, 9.96), (4.50, 10.16), (4.50, 10.26)]
    sl = [2, 0, 0, 1, 27]
    top = [(4.50, 11.15), (4.22, 11.15), (4.22, 10.50)] if parapet else [(4.50, 10.50)]
    sl += ([1, 5, 9] if parapet else [1])
    pr += top
    sl += [9]                                        # พื้นริมถึงร่องราง
    pr += [(3.35, 10.50), (0.65, 10.50)]
    sl += [3]
    ring = lambda x: [(x, y, z) for y, z in pr] + [(x, -y, z) for y, z in reversed(pr)]  # noqa: E731
    n = len(pr)
    full = sl + [9] + sl[::-1] + [2]
    m.loops([ring(x0), ring(x1)], lambda r, i: full[i], lambda p: 0.80 if p[2] < 9.5 else 0.95, cap=(True, True), capslot=2)
    return n


@piece("sky")
def sky_track():
    m = Mesh()
    track_section(m, -8, 8)
    for y in (-2.0, 2.0):                            # รางคู่ + หมอน
        for d in (-0.72, 0.72):
            m.box(-8, 8, y + d - 0.07, y + d + 0.07, 10.5, 10.64, 5, skip="bwe")
        for i in range(16):
            x = -7.5 + i
            m.poly([(x - 0.17, y - 1.1, 10.54), (x + 0.17, y - 1.1, 10.54), (x + 0.17, y + 1.1, 10.54), (x - 0.17, y + 1.1, 10.54)], 2)
    m.box(-8, 8, -0.32, 0.32, 10.5, 10.72, 9, skip="bwe")
    for x in (-6, -2, 2, 6):                         # ซี่ข้างคาน ให้เห็นจังหวะจากพื้นถนน
        for sy in (-1, 1):
            q = [(x - 0.14, sy * 2.52, 8.98), (x + 0.14, sy * 2.52, 8.98), (x + 0.14, sy * 4.36, 9.76), (x - 0.14, sy * 4.36, 9.76)]
            m.poly(q if sy < 0 else q[::-1], 2, 0.9)
            y0, y1 = sorted((sy * 4.50, sy * 4.62))
            m.box(x - 0.12, x + 0.12, y0, y1, 10.0, 11.15, 2, skip="n" if sy < 0 else "s")
    m.warp(lambda x, y, z: (x, y * 0.974, z))
    return dict(chunks=[m.chunk()], gap=0.02, fin=dict(reach=1.6, k=0.7, ground=None), meta=dict(h=11.15, under=8.9))


@piece("sky")
def sky_station():
    m = Mesh()
    lamps = []
    for y in (-6.1, -2.1, 2.1, 6.1):                  # ไฟเส้นใต้ท้องสถานี ให้ถนนข้างล่างไม่มืดตัน
        for x0, x1 in ((-14.6, -7.4), (-3.6, 3.6), (7.4, 14.6)):
            m.poly([(x0, y + 0.13, 8.92), (x1, y + 0.13, 8.92), (x1, y - 0.13, 8.92), (x0, y - 0.13, 8.92)], 24, 0.85)
    # คานพื้นกลางใต้ราง (รางจริงวางทับได้พอดี) และตัวอาคารสองฝั่ง
    m.box(-20, 20, -4.4, 4.4, 9.0, 10.42, 2, skip="", k=0.75, sl={"t": 3})
    for sg in (-1, 1):
        t = Mesh()
        # ฝั่งหน้า (-Y): กล่องโถงตั๋ว + ชานชาลา
        t.box(-19.6, 19.6, -7.75, -4.45, 9.0, 11.25, 0, skip="t", k=0.85, kt=1.0, sl={"b": 3})
        t.box(-20, 20, -8.0, -3.62, 11.25, 11.60, 1, skip="", k=1.0, sl={"t": 9, "b": 2})
        t.poly([(-20, -3.95, 11.63), (20, -3.95, 11.63), (20, -3.72, 11.63), (-20, -3.72, 11.63)], 7)
        t.box(-20, 20, -8.06, -7.9, 11.30, 11.42, 27, skip="nbt", k=0.9)
        for i in range(10):                          # หน้าต่างโถงตั๋ว
            x = -17.1 + 3.8 * i
            on = (i * 3 + (sg > 0)) % 4
            t.poly([(x - 1.45, -7.88, 9.45), (x + 1.45, -7.88, 9.45), (x + 1.45, -7.88, 10.85), (x - 1.45, -7.88, 10.85)], 20 if on == 0 else 29 if on % 2 else 25, 1 if on == 0 else [0.75, 0.75, 0.45, 0.45])
            t.box(x + 1.62, x + 2.18, -7.96, -7.75, 9.0, 11.25, 2, skip="nbt")
        # ป้ายเส้นทาง: เส้นเรืองกับจุดสถานี ไม่มีตัวอักษร
        t.box(-7.6, 7.6, -7.95, -7.60, 11.75, 13.15, 4, skip="", k=1.0)
        t.poly([(-7.4, -8.03, 11.88), (7.4, -8.03, 11.88), (7.4, -8.03, 13.02), (-7.4, -8.03, 13.02)], 30, [0.45, 0.45, 0.8, 0.8])
        t.poly([(-6.7, -8.11, 12.36), (6.7, -8.11, 12.36), (6.7, -8.11, 12.52), (-6.7, -8.11, 12.52)], 24, 0.8)
        for i in range(6):
            x = -6.2 + 2.48 * i
            r = 0.40 if i == 2 else 0.24
            t.poly([(x + r * math.cos(TAU * j / 8), -8.19, 12.44 + r * math.sin(TAU * j / 8)) for j in range(8)], 31 if i == 2 else 24)
        for x0, x1 in ((-19.7, -7.8), (7.8, 19.7)):  # ราวกันตกกระจกหลังชานชาลา
            t.box(x0, x1, -7.92, -7.84, 11.6, 12.75, 22, skip="b")
            t.box(x0, x1, -7.96, -7.80, 12.72, 12.84, 21, skip="b")
        for i in range(6):                           # เสารูปตัว Y
            x = -17.5 + 7.0 * i
            t.box(x - 0.17, x + 0.17, -6.55, -6.20, 11.6, 13.9, 5, skip="bt", k=0.9)
            K.rod(t, (x, -6.38, 13.8), (x, -7.55, 15.35), 0.14, 5, 4)
            K.rod(t, (x, -6.38, 13.8), (x, -3.6, 15.95), 0.14, 5, 4)
        for i in range(5):                           # ม้านั่ง + จอเล็ก
            x = -14 + 7.0 * i
            t.box(x - 1.1, x + 1.1, -6.6, -6.1, 11.95, 12.08, 11, skip="")
            t.box(x - 0.85, x - 0.65, -6.5, -6.2, 11.6, 11.95, 3, skip="bt")
            t.box(x + 0.65, x + 0.85, -6.5, -6.2, 11.6, 11.95, 3, skip="bt")
        # ขาถึงพื้น
        for x in (-16.5, -5.5, 5.5, 16.5):
            t.prism(K.circle(1, 8), [(0, 0.95), (0.5, 0.95), (0.62, 0.62), (7.6, 0.60), (8.6, 1.15), (9.05, 1.5)], [2, 2, 0, 1, 1], [0.8, 0.95, 0.95, 0.85, 0.85, 0.8], at=(x, -6.15), cap=(False, False))
        m.merge(t, 0 if sg < 0 else 180)
    # บันไดสองปีก (ทแยงกัน) ลงถึงพื้นในเขตฐาน
    for deg in (0, 180):
        t = Mesh()
        y0, y1 = -7.9, -5.9
        n = 12
        for i in range(n):
            xa, xb, za, zb = lerp(19.6, 8.2, i / n), lerp(19.6, 8.2, (i + 1) / n), lerp(0, 9.0, i / n), lerp(0, 9.0, (i + 1) / n)
            t.poly([(xa, y0, za), (xa, y1, za), (xa, y1, zb), (xa, y0, zb)], 2, 0.9)
            t.poly([(xb, y0, zb), (xa, y0, zb), (xa, y1, zb), (xb, y1, zb)], 9, 1.0)
        for y, d in ((y0, -1), (y1, 1)):
            for ya, yb, sl in ((y - 0.07, y + 0.07, 1),):
                p = [(19.75, 0.0), (19.75, 1.1), (8.2, 10.15), (8.2, 8.7), (19.0, 0.0)]
                t.slab(p, ya, yb, sl, edge=5)
            q = [(19.6, y + 0.10 * d, 0.95), (19.6, y + 0.10 * d, 1.05), (8.2, y + 0.10 * d, 10.08), (8.2, y + 0.10 * d, 9.98)]
            t.poly(q if d > 0 else q[::-1], 27, 0.9)
        t.poly([(19.0, y0, 0.0), (8.2, y0, 8.7), (8.2, y1, 8.7), (19.0, y1, 0.0)], 3, 0.8)
        m.merge(t, deg)
    # หลังคาลอนกลีบ: ห้าช่วงโค้ง คั่นด้วยแถบไฟ
    ny = 8
    for b in range(5):
        x0, x1 = -20 + 8 * b + (0.0 if b == 0 else 0.35), -12 + 8 * b - (0.0 if b == 4 else 0.35)
        arc = lambda y, lift=0.0: 15.15 + lift + 1.55 * (1 - (abs(y) / 8.0) ** 2.0)  # noqa: E731
        ly = [-8 + 16 * i / ny for i in range(ny + 1)]
        for i in range(ny):
            a, c = ly[i], ly[i + 1]
            xm = (x0 + x1) / 2
            for u, v, h0, h1 in ((x0, xm, 0.0, 0.30), (xm, x1, 0.30, 0.0)):
                m.poly([(u, a, arc(a, h0)), (v, a, arc(a, h1)), (v, c, arc(c, h1)), (u, c, arc(c, h0))], 6 if (i + b) % 2 else 11 if i in (0, 7) else 6, 0.95 if h0 else 0.85)
                m.poly([(u, c, arc(c, h0) - 0.14), (v, c, arc(c, h1) - 0.14), (v, a, arc(a, h1) - 0.14), (u, a, arc(a, h0) - 0.14)], 5, 0.9)
        for y, d in ((-8.0, -1), (8.0, 1)):
            for u, v, h0, h1 in ((x0, (x0 + x1) / 2, 0.0, 0.30), ((x0 + x1) / 2, x1, 0.30, 0.0)):
                q = [(u, y, arc(y, h0) - 0.14), (v, y, arc(y, h1) - 0.14), (v, y, arc(y, h1)), (u, y, arc(y, h0))]
                m.poly(q if d < 0 else q[::-1], 21)
        for x, d, on in ((x0, -1, b == 0), (x1, 1, b == 4)):
            for i in range(ny):
                a, c = ly[i], ly[i + 1]
                q = [(x, a, arc(a) - 0.14), (x, c, arc(c) - 0.14), (x, c, arc(c)), (x, a, arc(a))]
                m.poly(q if d > 0 else q[::-1], 21)
        if b < 4:                                    # แถบไฟคั่นช่วง + ซี่คานใต้แถบ
            for i in range(ny):
                a, c = ly[i], ly[i + 1]
                m.poly([(x1 - 0.1, c, arc(c) - 0.20), (x1 + 0.8, c, arc(c) - 0.20), (x1 + 0.8, a, arc(a) - 0.20), (x1 - 0.1, a, arc(a) - 0.20)], 24, 0.62)
                m.poly([(x1 - 0.1, a, arc(a) - 0.10), (x1 + 0.8, a, arc(a) - 0.10), (x1 + 0.8, c, arc(c) - 0.10), (x1 - 0.1, c, arc(c) - 0.10)], 27, 0.45)
            lamps += [(x1 + 0.35, y, 13.6, 4.0, 0.35) for y in (-6, 6)]
    solids = [[x, sg * 6.15, 0.95, 0.95] for x in (-16.5, -5.5, 5.5, 16.5) for sg in (-1, 1)] + [[15.5, -6.9, 4.2, 1.05], [-15.5, 6.9, 4.2, 1.05]]
    return dict(chunks=[m.chunk()], fin=dict(reach=2.4, k=0.75, lamps=lamps, rays=10),
                meta=dict(h=17, solids=solids, platform=dict(z=11.6, y=[3.62, 7.8]), light=dict(color="#dcecff", z=13.5, range=20)))


@piece("sky")
def sky_train():
    m = Mesh(facet=0.10)
    # ลำตัวกลมมน แบ่งช่วงประตู/หน้าต่าง หัวท้ายเหมือนกัน ต่อเป็นขบวนได้
    prof = [(1.18, 0.42), (1.36, 0.62), (1.40, 1.15), (1.40, 1.42), (1.40, 2.42), (1.34, 2.72), (1.12, 3.02), (0.62, 3.16)]
    n = len(prof)
    ring = lambda x, sy=1.0, dz=0.0, cut=0.0: [(x + (cut * K.clamp((z - 0.9) / 2.2) if x > 0 else -cut * K.clamp((z - 0.9) / 2.2)), y * sy, z - dz * K.clamp((z - 1.6) / 1.6)) for y, z in prof] + \
                                              [(x + (cut * K.clamp((z - 0.9) / 2.2) if x > 0 else -cut * K.clamp((z - 0.9) / 2.2)), -y * sy, z - dz * K.clamp((z - 1.6) / 1.6)) for y, z in reversed(prof)]  # noqa: E731
    xs, kind = [-8.98, -8.45, -7.6], [None, None]
    for a, b, k in ((-7.6, -6.2, "d"), (-6.2, -3.5, "w"), (-3.5, -2.1, "d"), (-2.1, 2.1, "w"), (2.1, 3.5, "d"), (3.5, 6.2, "w"), (6.2, 7.6, "d")):
        xs.append(b)
        kind.append(k)
    xs += [8.45, 8.98]
    kind += [None, None]
    lp = []
    for i, x in enumerate(xs):
        e = 0 if 0 < i < len(xs) - 1 else 1
        q = 1 if i in (1, len(xs) - 2) else 0
        lp.append(ring(x, 0.86 if e else 0.97 if q else 1.0, 0.34 if e else 0.10 if q else 0.0, -0.62 if e else -0.18 if q else 0))
    low = {0: 2, 1: 21, 2: 22, 3: 21, 4: 21, 5: 21, 6: 5}

    def slot(r, i):
        j = i if i < n - 1 else (2 * n - 2 - i if n - 1 < i < 2 * n - 1 else None)
        if j is None:
            return 5 if i == n - 1 else 8
        if j == 3:
            return 20 if kind[r] != "w" else 25
        return low[j]
    kf = lambda p: 0.95 if p[2] < 2.0 else 0.95  # noqa: E731
    m.loops(lp, slot, kf, cap=(False, False))
    for e in (0, 1):                                 # หน้ารถเอียง กระจกดำใหญ่ ไฟหน้า/ท้าย
        R_ = lp[-1] if e else lp[0]
        L, Rr = R_[:n], R_[n:][::-1]
        for j in range(n - 1):
            a, b, c, d = Rr[j], L[j], L[j + 1], Rr[j + 1]
            m.poly([a, b, c, d] if e else [b, a, d, c], (3, 21, 22, 20, 20, 20, 21)[j])
        s = 1 if e else -1
        for sy in (-1, 1):
            for z0, z1, w0, w1, sl in ((0.98, 1.20, 0.55, 1.08, 24), (0.80, 0.92, 0.62, 1.04, 28)):
                x = s * 9.02
                q = [(x, sy * w0, z0), (x, sy * w1, z0), (x, sy * w1, z1), (x, sy * w0, z1)]
                nn = K.newell(q)
                m.poly(q if nn[0] * s > 0 else q[::-1], sl)
    for sy in (-1, 1):                               # บานประตู กรอบสี เส้นไฟข้างลำ
        for a, b in ((-7.6, -6.2), (-3.5, -2.1), (2.1, 3.5), (6.2, 7.6)):
            c = (a + b) / 2
            y = sy * 1.45
            for u, v in ((a + 0.10, c - 0.03), (c + 0.03, b - 0.10)):
                q = [(u, y, 0.66), (v, y, 0.66), (v, y, 2.62), (u, y, 2.62)]
                m.poly(q if sy < 0 else q[::-1], 6)
                q = [(u + 0.12, sy * 1.48, 1.45), (v - 0.12, sy * 1.48, 1.45), (v - 0.12, sy * 1.48, 2.46), (u + 0.12, sy * 1.48, 2.46)]
                m.poly(q if sy < 0 else q[::-1], 25, [1, 1, 0.75, 0.75])
        for a, b, nw in ((-6.2, -3.5, 2), (-2.1, 2.1, 3), (3.5, 6.2, 2)):   # เสาหน้าต่าง
            for i in range(nw + 1):
                x = lerp(a, b, i / nw)
                q = [(x - 0.09, sy * 1.44, 1.40), (x + 0.09, sy * 1.44, 1.40), (x + 0.09, sy * 1.44, 2.44), (x - 0.09, sy * 1.44, 2.44)]
                m.poly(q if sy < 0 else q[::-1], 21)
        q = [(-8.3, sy * 1.445, 1.00), (8.3, sy * 1.445, 1.00), (8.3, sy * 1.445, 1.09), (-8.3, sy * 1.445, 1.09)]
        m.poly(q if sy < 0 else q[::-1], 26)
    for x in (-5.6, 5.6):                            # โบกี้ + เครื่องปรับอากาศบนหลังคา
        m.box(x - 1.45, x + 1.45, -1.05, 1.05, 0.0, 0.50, 4, skip="t", k=0.9)
        for dx in (-0.85, 0.85):
            for sy in (-1, 1):
                y0, y1 = sorted((sy * 1.05, sy * 1.16))
                m.box(x + dx - 0.36, x + dx + 0.36, y0, y1, 0.02, 0.62, 8, skip="b" + ("n" if sy < 0 else "s"))
        m.box(x - 1.7, x + 1.7, -0.62, 0.62, 3.10, 3.40, 9, skip="b", grow=(-0.12, -0.08))
    m.box(-2.6, 2.6, -0.95, 0.95, 0.12, 0.50, 3, skip="t", k=0.9)
    m.warp(lambda x, y, z: (x * 0.9978, y * 0.946, z))
    return dict(chunks=[m.chunk()], gap=0.012, fin=dict(reach=0.8, k=0.6), meta=dict(box=[9, 1.4], h=3.4))


# ================================================================ รวมไฟล์
def main():
    t0 = time.time()
    only = [s for s in os.environ.get("ONLY", "").split(",") if s]
    M.reset()
    mat = M.palette_rows(NAME, list(PAL.values()))
    obs, meta = [], {}
    for name, (row, fn) in PIECES.items():
        r = fn()
        meta[name] = r["meta"]
        if only and name not in only:
            continue
        m = M.Model(name, material=mat, row=ROW[row], ao=0)
        for ch in r["chunks"]:
            m.add(ch)
        if os.environ.get("CHECK"):
            K.inspect(name, m.chunks, r.get("gap", 0.03))
        K.finish(m, **r["fin"])
        ob = m.build(None, obj_name=name)
        obs.append(ob)
        v = np.concatenate([c.v for c in m.chunks])
        a, b = v.min(0), v.max(0)
        print(f"{name}: {ob['tris']} tris  {b[0] - a[0]:.2f} x {b[1] - a[1]:.2f} x {b[2]:.2f}  z0 {a[2]:.3f}  ({time.time() - t0:.1f}s)")
    if not only:
        M.save_blend(NAME)
        M.write_meta(NAME, {"pieces": meta})
    print(NAME, len(obs), "ชิ้น", sum(o["tris"] for o in obs), "tris", M.export_glb(NAME, obs, anims=False) // 1024, "KB", f"{time.time() - t0:.1f}s")


main()
