"""เสือสมิง (ตัวเก่งแรงค์ B) - คนครึ่งเสือร่างล่ำหลังค่อม ขนดำลายเทาเรืองจาง ๆ กรงเล็บยาว นุ่งผ้าขาดคาดผ้าขาวม้า สร้อยเขี้ยว
ยังผูกหน้ากากใบหน้าคนไว้บนหลังคอ (คนป่าใส่กันเสือตะครุบจากข้างหลัง): มองจากด้านหลังจะเห็นหน้าคนที่เขาเคยเป็นจ้องกลับมา
ยืนสองขาแบบสัตว์ (ส้นลอย) แต่เวลาไล่ล่าจะลงวิ่งสี่ขา"""
import math
import os
import sys

import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commuter import (A, A_unit, HU, M, S, Sway, TAU, cloth, ribbon, ring_weights, skin, smooth, spike, tint)  # noqa: E402
from railguard import Guard  # noqa: E402

NAME = "tigerman"
SC = 1.10                                              # ปั้นที่ 2.07 ม. (ยืนค่อม) แล้วขยายทั้งตัวให้ได้ 2.3 ม.
PAL = {0: "#2d2b3a", 1: "#6d6878", 2: "#0f0d14", 3: "#6b2a36", 4: "#d8ccb2", 5: "#9a7440", 6: "#57402f", 7: "#b9a07c", 8: "#3b3849",
       20: "#efe6d2", 21: "#1c1a22", 24: "#ff4a62", 25: "#ffe0dc", 26: "#5a4a60"}

# ---------------------------------------------------------------- โครงเฉพาะตัว (เมตร ท่าพักหลังค่อมอยู่แล้ว)
V3 = lambda *a: np.array(a, float)
SH, EL, WR = V3(0.42, -0.06, 1.77), V3(0.77, -0.03, 1.41), V3(1.08, -0.14, 1.08)
FO = A_unit(V3(0.66, -0.24, -0.70))
GRD = A_unit(V3(0, -1, 0) - FO * float(V3(0, -1, 0) @ FO))            # ด้านนิ้วโป้ง
PN = A_unit(np.cross(GRD, FO))
PN = -PN if PN[0] > 0 else PN                                          # ฝ่ามือหันเข้าตัว
HAND = lambda al, sd, pm=0.0: WR + FO * al + GRD * sd + PN * pm
HIPJ, KN, HK, BL = V3(0.17, 0.12, 1.03), V3(0.255, -0.15, 0.70), V3(0.265, 0.21, 0.40), V3(0.275, -0.07, 0.06)
TAILP = [(0, 0.25, 1.13), (0, 0.45, 1.00), (0, 0.66, 0.88), (0, 0.88, 0.86), (0, 1.07, 0.99), (0, 1.17, 1.19)]
BONES = {
    "root": (None, (0, 0, 0), (0, 0.4, 0)),
    "hips": ("root", (0, 0.13, 1.06), (0, 0.10, 1.24)),
    "spine": ("hips", (0, 0.10, 1.24), (0, 0.00, 1.50)),
    "chest": ("spine", (0, 0.00, 1.50), (0, -0.13, 1.86)),
    "neck": ("chest", (0, -0.18, 1.86), (0, -0.34, 1.98)),
    "head": ("neck", (0, -0.34, 1.98), (0, -0.38, 2.26)),
    "jaw": ("head", (0, -0.42, 1.945), (0, -0.66, 1.885)),
}
for _s, _x in ((".L", 1), (".R", -1)):
    q = lambda p: tuple(float(v) for v in np.asarray(p, float) * (_x, 1, 1))
    BONES["shoulder" + _s] = ("chest", (0.12 * _x, -0.06, 1.83), q(SH * (0.94, 1, 1)))
    BONES["upperarm" + _s] = ("shoulder" + _s, q(SH), q(EL))
    BONES["forearm" + _s] = ("upperarm" + _s, q(EL), q(WR))
    BONES["hand" + _s] = ("forearm" + _s, q(WR), q(WR + FO * 0.19))
    BONES["grip" + _s] = ("hand" + _s, q(HAND(0.12, 0, 0.03)), q(HAND(0.12, 0.2, 0.03)))
    BONES["fgA" + _s] = ("hand" + _s, q(HAND(0.19, 0)), q(HAND(0.30, 0, 0.01)))
    BONES["fgB" + _s] = ("fgA" + _s, q(HAND(0.30, 0, 0.01)), q(HAND(0.44, 0, 0.05)))
    BONES["thumb" + _s] = ("hand" + _s, q(HAND(0.07, 0.07, 0.01)), q(HAND(0.17, 0.17, 0.04)))
    BONES["thigh" + _s] = ("hips", q(HIPJ), q(KN))
    BONES["shin" + _s] = ("thigh" + _s, q(KN), q(HK))
    BONES["foot" + _s] = ("shin" + _s, q(HK), q(BL))
    BONES["toe" + _s] = ("foot" + _s, q(BL), q(BL + (0.005, -0.19, -0.02)))
BONES.update(HU.tail_bones("hips", TAILP))
TAIL = [f"tail{i + 1}" for i in range(5)]
CZ = [1.12, 0.84, 0.54]
CLO = [("cl", 5, 0.255, 0.20), ("cb", 60, 0.24, 0.225), ("cd", 120, 0.24, 0.225), ("cr", 175, 0.255, 0.20), ("cf", 270, 0.24, 0.20)]


def wrap_at(th, z, out=0.0):
    """ผิวผ้านุ่งรอบสะโพก"""
    k = (CZ[0] + 0.05 - z) / 0.6
    a = math.radians(th)
    rx, ry, cy = 0.205 + 0.185 * k + out, 0.180 + 0.195 * k + out, 0.110 - 0.035 * k
    return rx * math.cos(a), ry * math.sin(a) + cy, z


for _n, _a, _, _ in CLO:
    for _i in range(2):
        BONES[f"{_n}{_i + 1}"] = ("hips" if _i == 0 else f"{_n}{_i}", wrap_at(_a, CZ[_i]), wrap_at(_a, CZ[_i + 1]))
BONES["neckl"] = ("chest", (0, -0.17, 1.93), (0, -0.33, 1.62))
CLOTHW = ring_weights([(a, [f"{n}1", f"{n}2"]) for n, a, _, _ in CLO], CZ, "hips", (0.0, 0.09))


def tuft(p, d, L, w, bend=(0, 0, 0), slot=0, tip=None, up=(0, 0, 1), n=2, flat=0.55):
    """ปอยขน/เขี้ยว/เล็บ: สามเหลี่ยมโค้งปลายแหลม ฐานเปิด (ฝังในตัว)  tip = ช่องสีของท่อนปลาย"""
    p, d, b = np.asarray(p, float), A_unit(np.asarray(d, float)), np.asarray(bend, float)
    s_ = A_unit(np.cross(d, np.asarray(up, float)))
    u = np.cross(s_, d)
    V, F, fs = [], [], []
    for i in range(n):
        t = i / n
        c, r = p + d * L * t + b * L * t * t, w * (1 - t * 0.62)
        V += [c - s_ * r - u * r * flat * 0.4, c + s_ * r - u * r * flat * 0.4, c + u * r * flat]
        if i:
            for k in range(3):
                j = (k + 1) % 3
                F.append(((i - 1) * 3 + k, (i - 1) * 3 + j, i * 3 + j, i * 3 + k))
                fs.append(slot)
    V.append(p + d * L + b * L)
    for k in range(3):
        F.append(((n - 1) * 3 + k, (n - 1) * 3 + (k + 1) % 3, n * 3))
        fs.append(slot if tip is None else tip)
    ch = S.Chunk(V, F, slot, None, 30, fslot=fs)
    f = F[0]
    nr = np.cross(ch.v[f[1]] - ch.v[f[0]], ch.v[f[-1]] - ch.v[f[0]])
    if float(nr @ (ch.v[list(f)].mean(0) - (p + d * L * 0.2))) < 0:
        ch.f = [g[::-1] for g in ch.f]
    return ch


MASKP = np.zeros(3)                                     # จุดกลางหน้ากาก (ท่าพัก) ให้คลิปตายเอื้อมมือไปแตะ


class Skin:
    """ผิวเมชที่ลดหน้าแล้ว ใช้แปะลายเสือให้แนบพอดี น้ำหนักกระดูกเดียวกับผิว"""

    def __init__(self, sc, ch):
        self.sc = sc
        self.t = BVHTree.FromPolygons([tuple(map(float, v)) for v in ch.v], [tuple(map(int, f)) for f in ch.f])

    def at(self, p):
        q, n, _, _ = self.t.find_nearest(Vector([float(v) for v in p]))
        return np.array(q), np.array(n)

    def ray(self, p, d):
        q, n, _, _ = self.t.ray_cast(Vector([float(v) for v in p]), Vector([float(v) for v in d]))
        return (np.array(q), np.array(n)) if q is not None else self.at(p)

    def stripe(self, pts, w, slot=26, n=5, off=0.010, peak=0.4):
        """ลายเรียวปลายแหลมสองข้าง ตามแนว pts"""
        P = S.catmull(pts, n + 1)
        Q = [self.at(p) for p in P]
        C, N = np.array([q[0] for q in Q]), np.array([q[1] for q in Q])
        T = A_unit(np.gradient(C, axis=0))
        V, F = [C[0] + N[0] * off], []
        for i in range(1, n):
            t = i / n
            h = w * (t / peak if t < peak else (1 - t) / (1 - peak)) ** 0.7
            sd = A_unit(np.cross(N[i], T[i]))
            for s_ in (-1, 1):
                q, nn = self.at(C[i] + sd * h * s_)
                V.append(q + A_unit(nn + N[i]) * off)
        V.append(C[-1] + N[-1] * off)
        F = [(0, 1, 2)] + [(2 * i - 1, 2 * i + 1, 2 * i + 2, 2 * i) for i in range(1, n - 1)] + [(2 * n - 3, 2 * n - 1, 2 * n - 2)]
        ch = S.Chunk(V, F, slot, None, 60)
        if float(S._vnormals(ch.v, ch.f)[n] @ N[n // 2]) < 0:
            ch.f = [f[::-1] for f in ch.f]
        ch.w = self.sc.weights(ch.v)
        return ch


def mirror(p):
    return np.asarray(p, float) * (-1, 1, 1)


# ================================================================ ตัว
def body(m, add):
    b = S.Sculpt(0, voxel=0.021, adapt=0.35, wsoft=0.045)
    b.add(S.ell((0, -0.04, 1.66), (0.300, 0.220, 0.245)), 0.06, "chest")
    b.add(S.ell((0, 0.075, 1.915), (0.275, 0.200, 0.185), (24, 0, 0)), 0.08, "chest")
    b.add(S.ell((0.138, -0.205, 1.705), (0.150, 0.085, 0.115), (-12, 0, 10)), 0.025, "chest", mir=True)
    b.add(S.ell((0.225, 0.03, 1.56), (0.105, 0.150, 0.210)), 0.06, "chest", mir=True)
    b.add(S.ell((0, 0.045, 1.35), (0.190, 0.145, 0.210)), 0.07, "spine")
    b.add(S.ell((0, 0.125, 1.10), (0.190, 0.155, 0.130)), 0.06, "hips")
    b.add(S.ell((0.10, 0.20, 1.03), (0.110, 0.110, 0.120)), 0.05, "hips", mir=True)
    b.add(S.cone((0, -0.06, 1.88), (0, -0.36, 2.00), 0.180, 0.130), 0.07, "neck")
    U, E, W = SH, EL, WR
    L = lambda a, c, t: a + (c - a) * t
    b.add(S.ell(tuple(U + (0.035, 0.0, -0.010)), (0.165, 0.155, 0.170)), 0.05, "upperarm.L", mir=True)
    b.add(S.cone(L(U, E, 0.2), E, 0.118, 0.092), 0.04, "upperarm.L", mir=True)
    b.add(S.cone(L(U, E, 0.42) + (0, -0.055, 0), L(U, E, 0.70) + (0, -0.050, 0), 0.078, 0.070), 0.03, "upperarm.L", mir=True)
    b.add(S.cone(L(U, E, 0.38) + (0.01, 0.055, 0), L(U, E, 0.70) + (0.01, 0.040, 0), 0.080, 0.066), 0.03, "upperarm.L", mir=True)
    b.add(S.cone(E, W, 0.095, 0.072), 0.03, "forearm.L", mir=True)
    b.add(S.cone(L(E, W, 0.12) + (0.035, 0.0, 0.020), L(E, W, 0.52) + (0.018, 0, 0.012), 0.092, 0.084), 0.035, "forearm.L", mir=True)
    b.add(S.cone(HIPJ + (0.015, 0.0, -0.02), KN, 0.160, 0.092), 0.05, "thigh.L", mir=True)
    b.add(S.cone(L(HIPJ, KN, 0.25) + (0.02, -0.055, 0), L(HIPJ, KN, 0.75) + (0.01, -0.03, 0.02), 0.100, 0.080), 0.04, "thigh.L", mir=True)
    b.add(S.cone(KN, HK, 0.084, 0.050), 0.03, "shin.L", mir=True)
    b.add(S.cone(L(KN, HK, 0.18) + (0, 0.015, -0.02), L(KN, HK, 0.55) + (0, 0.0, -0.015), 0.080, 0.060), 0.03, "shin.L", mir=True)
    b.add(S.cone(HK + (0, 0.015, 0.012), BL, 0.056, 0.056), 0.03, "foot.L", mir=True)
    b.add(S.ell(tuple(BL + (0, -0.045, -0.004)), (0.084, 0.105, 0.052)), 0.03, "toe.L", mir=True)
    for dx in (-0.052, 0.0, 0.052):
        b.add(S.cone(BL + (dx, -0.10, -0.012), BL + (dx * 1.25, -0.185, -0.028), 0.036, 0.029), 0.010, "toe.L", mir=True)
    b.cut(S.halfspace((0, 0, 0), (0, 0, 1)), 0.004)
    m.sculpt(b, tris=1640)
    ch = m.chunks[-1]
    C = np.array([ch.v[list(f)].mean(0) for f in ch.f])
    N = S._vnormals(ch.v, ch.f)
    Nf = np.array([N[list(f)].mean(0) for f in ch.f])

    def light(c, n):                                   # อกและท้องสีอ่อน ขอบหยักตามหน้าโพลีกอนเหมือนแนวขน
        x, y, z = c
        if abs(x) < 0.30 and n[1] < -0.25 and 1.12 < z < 1.93:
            return abs(x) < 0.060 + 0.235 * smooth(1.30, 1.72, z) * (1 - 0.7 * smooth(1.72, 1.92, z))
        return False

    ch.fslot = [1 if light(c, n) else 0 for c, n in zip(C, Nf)]
    sk = Skin(b, ch)
    # มือใหญ่กรงเล็บยาว
    h = S.Sculpt(8, voxel=0.0135, adapt=0.35, wsoft=0.016)
    h.add(S.cone(WR - FO * 0.03, HAND(0.05, 0), 0.070, 0.066), 0.03, "hand.L", mir=True)
    tips = []
    for sd, an, k in ((0.086, 13, 0.92), (0.030, 4, 1.05), (-0.030, -5, 1.05), (-0.084, -15, 0.90)):
        kn = HAND(0.185, sd)
        d = A_unit(FO * math.cos(math.radians(an)) + GRD * math.sin(math.radians(an)))
        p1, p2 = kn + d * 0.100 * k - PN * 0.012, kn + d * 0.175 * k + PN * 0.012
        h.add(S.cone(HAND(0.03, sd * 0.45), kn, 0.056, 0.042), 0.022, "hand.L", mir=True)
        h.add(S.cone(kn, p1, 0.041, 0.034), 0.010, "fgA.L", mir=True)
        h.add(S.cone(p1, p2, 0.034, 0.029), 0.010, "fgB.L", mir=True)
        tips.append((p2, d, "fgB.L", 0.205 * k, 0.027))
    t0, t1, t2 = HAND(0.06, 0.060, 0.012), HAND(0.125, 0.130, 0.030), HAND(0.180, 0.160, 0.055)
    h.add(S.cone(t0, t1, 0.044, 0.036), 0.016, "thumb.L", mir=True)
    h.add(S.cone(t1, t2, 0.036, 0.029), 0.010, "thumb.L", mir=True)
    tips.append((t2, A_unit(t2 - t1), "thumb.L", 0.165, 0.025))
    m.sculpt(h, tris=440, field=False)
    for p, d, bn, L_, r in tips:                       # โคนสีงา ปลายเรือง
        add("claw", tuft(p - d * 0.018, d, L_, r, PN * 0.42, 20, 24, up=-PN, n=2, flat=1.0), bone=bn, mir=True)
    for dx in (-0.052, 0.0, 0.052):
        add("claw", tuft(BL + (dx * 1.25, -0.195, -0.018), (dx * 0.6, -1, 0.15), 0.085, 0.017, (0, 0, -0.5), 20, None, n=1, flat=1.0), bone="toe.L", mir=True)

    # ---- ลายเสือ
    def st(pts, w, both=True, **kw):
        c = sk.stripe(pts, w, **kw)
        add("stripe", c)
        if both:
            add("stripe", c.mirrored())

    arm = lambda a, c, t, ang, r=0.16: L(a, c, t) + r * (math.cos(math.radians(ang)) * A_unit(np.cross(A_unit(c - a), (0, 1, 0))) + math.sin(math.radians(ang)) * V3(0, 1, 0))
    for t, a0, a1, w in ((0.05, -95, 60, 0.026), (0.34, 115, -50, 0.025), (0.60, -100, 45, 0.022)):
        st([arm(U, E, t + 0.05 * k, a0 + (a1 - a0) * k / 3) for k in range(4)], w)
    for t, a0, a1, w in ((0.12, 115, -50, 0.024), (0.33, -110, 40, 0.023), (0.54, 115, -50, 0.020), (0.74, -105, 45, 0.017)):
        st([arm(E, W, t + 0.05 * k, a0 + (a1 - a0) * k / 3, 0.14) for k in range(4)], w)
    leg = lambda a, c, t, ang, r=0.17: L(a, c, t) + r * (math.cos(math.radians(ang)) * V3(1, 0, 0) + math.sin(math.radians(ang)) * A_unit(np.cross(V3(1, 0, 0), A_unit(c - a))))
    for t, a0, a1, w in ((0.50, -80, 60, 0.024), (0.74, -85, 50, 0.022)):
        st([leg(HIPJ, KN, t + 0.03 * k, a0 + (a1 - a0) * k / 3) for k in range(4)], w)
    for t, a0, a1, w in ((0.20, 100, -20, 0.018), (0.46, 100, -30, 0.016), (0.72, 95, -40, 0.013)):
        st([leg(KN, HK, t + 0.04 * k, a0 + (a1 - a0) * k / 3, 0.12) for k in range(4)], w)
    for z, x1, dz, w in ((1.80, 0.34, 0.10, 0.030), (1.64, 0.36, 0.10, 0.031), (1.48, 0.34, 0.09, 0.028), (1.33, 0.26, 0.07, 0.023)):
        st([(0.015 + x1 * k / 4, 0.42 - 0.42 * (k / 4) ** 2.0, z + dz * (0.6 - k / 4)) for k in range(5)], w, peak=0.45, n=6)
    for z, w in ((1.46, 0.019), (1.34, 0.017), (1.22, 0.014)):
        st([(0.26, 0.02, z + 0.03), (0.23, -0.10, z + 0.01), (0.14, -0.20, z - 0.02), (0.075, -0.24, z - 0.03)], w, peak=0.3)
    return sk


def tufts(m, add, sk):
    """แผงคอถึงหลัง ศอก ส้นเท้า"""
    for z, y, xs, L_, w in ((2.30, -0.24, (0.0, 0.085), 0.20, 0.050), (2.15, -0.02, (0.055, 0.150), 0.25, 0.058), (2.12, 0.14, (0.130, 0.225), 0.27, 0.062), (1.95, 0.36, (0.170, 0.255), 0.23, 0.056), (1.72, 0.42, (0.0, 0.085, 0.165), 0.19, 0.050)):
        for x in xs:
            for sx in ((1, -1) if x else (1,)):
                p, n = sk.at((x * sx, y, z))
                back = V3(x * sx * 0.9, 0.95, -0.55)
                d = A_unit(n * 0.62 + A_unit(back - n * float(back @ n)) * 0.9)
                ch = tuft(p - n * 0.02, d, L_, w, V3(0, 0.05, -0.22), 0, n=2, up=n)
                ch.w = sk.sc.weights(np.repeat(p[None], len(ch.v), 0).astype(np.float32))
                add("mane", ch)
    for p, d, L_, w, bn in ((EL + (0.03, 0.075, 0.02), (0.05, 0.75, 0.95), 0.17, 0.050, "forearm.L"), (EL + (0.08, 0.060, -0.05), (0.25, 0.75, 0.85), 0.16, 0.046, "forearm.L"), (EL * 0.6 + WR * 0.4 + (0.05, 0.065, 0.0), (-0.05, 0.70, 0.90), 0.14, 0.040, "forearm.L"),
                            (HK + (0, 0.05, 0.05), (0.1, 1, 0.45), 0.13, 0.036, "shin.L"), (KN * 0.45 + HK * 0.55 + (0.02, 0.05, 0.02), (0.2, 1, 0.25), 0.12, 0.034, "shin.L")):
        add("mane", tuft(p, d, L_, w, (0, 0.0, -0.15), 0, n=1), bone=bn, mir=True)


# ================================================================ หัวเสือ
def head(m, add):
    h = S.Sculpt(0, voxel=0.0135, adapt=0.35)
    h.add(S.ell((0, -0.42, 2.065), (0.162, 0.170, 0.122)), 0.03, "head")
    h.add(S.ell((0.072, -0.555, 2.118), (0.066, 0.050, 0.026), (12, -14, -24)), 0.018, "head", mir=True)
    h.add(S.cone((0, -0.53, 2.075), (0, -0.700, 1.998), 0.070, 0.055), 0.03, "head")
    h.add(S.ell((0.046, -0.688, 1.962), (0.058, 0.066, 0.046)), 0.018, "head", mir=True)
    h.add(S.ell((0.112, -0.475, 1.990), (0.078, 0.105, 0.076)), 0.03, "head", mir=True)
    h.cut(S.ell((0.084, -0.612, 2.072), (0.048, 0.036, 0.026), (8, -16, 32)), 0.008, mir=True)
    h.cut(S.box((0, -0.66, 1.885), (0.10, 0.16, 0.040), 0.02), 0.015)
    m.sculpt(h, tris=560)
    ch = m.chunks[-1]
    C = np.array([ch.v[list(f)].mean(0) for f in ch.f])
    ch.fslot = [1 if (c[1] < -0.625 and c[2] < 2.005) or (c[2] < 1.945 and c[1] < -0.50) else 0 for c in C]
    sk = Skin(h, ch)
    j = S.Sculpt(1, voxel=0.0135, adapt=0.30)
    j.add(S.cone((0, -0.44, 1.915), (0, -0.665, 1.885), 0.078, 0.046), 0.02, "jaw").add(S.ell((0, -0.675, 1.878), (0.050, 0.040, 0.034)), 0.02, "jaw")
    j.cut(S.halfspace((0, 0, 1.915), (0, 0.10, -1)), 0.006)
    m.sculpt(j, tris=118, field=False)
    add("face", S.slab([(-0.055, -0.40), (0.055, -0.40), (0.048, -0.64), (0.0, -0.70), (-0.048, -0.64)], 0.016, 2, "xy", 0.0, (0, 0, 1.922)), bone="jaw")
    # จมูก ตา คิ้วอ่อน
    add("face", S.slab([(-0.040, 0.022), (-0.012, -0.022), (0.0, -0.036), (0.012, -0.022), (0.040, 0.022)], 0.030, 21, "xz", 0.006, (0, -0.752, 1.996)).xform(None, None), bone="head")
    e = [(-0.046, -0.010), (-0.014, -0.020), (0.030, -0.004), (0.056, 0.026), (0.014, 0.016), (-0.028, 0.006)]
    for sx in (-1, 1):
        for k, sl, y in ((1.12, 2, -0.618), (0.92, 24, -0.628), (0.50, 25, -0.634)):
            V = [((0.082 + x * k) * sx, y + (0.082 + x * k - 0.03) * 0.52, 2.066 + z * k) for x, z in e]
            f = tuple(range(6))
            add("face", S.Chunk(V, [f if sx > 0 else f[::-1]], sl, None, 30), bone="head")
    # เขี้ยว
    add("teeth", tuft((0.056, -0.708, 1.942), (0.02, -0.12, -1), 0.150, 0.021, (0, 0.16, 0), 20, None, up=(0, -1, 0), n=2, flat=1.1), bone="head", mir=True)
    add("teeth", tuft((0.040, -0.690, 1.900), (0.10, -0.15, 1), 0.075, 0.015, (0, 0.10, 0), 20, None, up=(0, -1, 0), n=1, flat=1.1), bone="jaw", mir=True)
    for y, x in ((-0.655, 0.066), (-0.615, 0.074)):
        add("teeth", tuft((x, y, 1.938), (0, 0, -1), 0.040, 0.014, (0, 0, 0), 20, None, up=(0, -1, 0), n=1, flat=1.0), bone="head", mir=True)
    # หูกลม ข้างขวาแหว่ง
    for sx, o in ((1, [(-0.055, 0.0), (0.058, 0.0), (0.074, 0.060), (0.048, 0.118), (0.0, 0.136), (-0.046, 0.108), (-0.066, 0.050)]), (-1, [(-0.055, 0.0), (0.058, 0.0), (0.074, 0.058), (0.034, 0.066), (0.044, 0.120), (0.0, 0.134), (-0.046, 0.108), (-0.066, 0.050)])):
        R = S.rot_xyz((-20, 40 * sx, 30 * sx)) * 0.84
        at = (0.122 * sx, -0.350, 2.135)
        fl = lambda c: c if sx > 0 else S.Chunk(c.v * S.v3((-1, 1, 1)), [f[::-1] for f in c.f], c.slot, None, c.angle, fslot=c.fslot)
        add("ear", fl(S.slab(o, 0.030, 0, "xz", 0.0)).xform(R, at), bone="head")
        i_ = [(x * 0.62, 0.018 + z * 0.66) for x, z in o]
        add("ear", fl(S.Chunk([(x, -0.019, z) for x, z in i_], [tuple(range(len(i_)))], 1, None, 30)).xform(R, at), bone="head")
    # จอนแก้มฟูสองชั้น + เครา
    for i, (p, d, L_, w, sl) in enumerate((((0.150, -0.40, 2.09), (0.80, 0.50, 0.32), 0.20, 0.050, 0), ((0.170, -0.43, 2.01), (0.98, 0.50, -0.12), 0.27, 0.056, 0), ((0.160, -0.45, 1.94), (0.80, 0.42, -0.62), 0.27, 0.056, 0), ((0.115, -0.47, 1.895), (0.42, 0.25, -1.0), 0.22, 0.050, 0),
                                          ((0.165, -0.50, 1.99), (0.95, 0.22, -0.20), 0.17, 0.036, 1), ((0.145, -0.52, 1.93), (0.70, 0.12, -0.75), 0.16, 0.036, 1))):
        add("ruff", tuft(p, d, L_, w, (0, 0.08, -0.14), sl, n=2, up=(0, -1, 0)), bone="head", mir=True)
    add("ruff", tuft((0.022, -0.655, 1.870), (0.12, -0.05, -1), 0.110, 0.028, (0, 0.18, 0), 1, n=1, up=(0, -1, 0)), bone="jaw", mir=True)

    def st(pts, w, **kw):
        c = sk.stripe(pts, w, n=4, off=0.005, **kw)
        add("stripe", c)
        add("stripe", c.mirrored())

    st([(0.020, -0.60, 2.15), (0.032, -0.54, 2.20), (0.070, -0.46, 2.24)], 0.012)
    st([(0.055, -0.60, 2.15), (0.095, -0.53, 2.18), (0.140, -0.46, 2.18)], 0.011)
    st([(0.0, -0.66, 2.075), (0.012, -0.60, 2.11), (0.014, -0.54, 2.18)], 0.008)
    st([(0.10, -0.60, 2.00), (0.15, -0.53, 2.01), (0.19, -0.44, 2.05)], 0.013)
    st([(0.085, -0.62, 1.965), (0.14, -0.55, 1.95), (0.19, -0.45, 1.96)], 0.012)


# ================================================================ ของคนที่ยังเหลือ
def clothes(m, add, sk):
    N = 8
    hem = [0.66, 0.74, 0.60, 0.80, 0.80, 0.62, 0.76, 0.58]
    edge = [250, 296, 338, 20, 66, 114, 160, 202, 250 + 360]
    edge = [248, 292, 334, 376, 424, 476, 524, 566, 608]
    for i in range(N):
        g0, g1 = edge[i], edge[i + 1]

        def P(u, v, g0=g0, g1=g1, i=i):
            tw = 1 - abs(2 * u - 1)
            z = 1.175 + (hem[i] + 0.15 * (1 - tw) - 1.175) * v
            w = 1 - 0.40 * max(0.0, (v - 0.45) / 0.55) ** 1.4
            th = (g0 + g1) / 2 + (g1 - g0) * (u - 0.5) * w * 1.04
            return wrap_at(th, z, 0.012 * (i % 2) + 0.030 * smooth(1.1, 0.7, z) * (tw - 0.4))

        c = cloth(P, 2, 4, 0.013, 3, 6, flip=True, angle=46)
        nf = len(c.f)
        add("cloth", tint(skin(c, CLOTHW), lambda p: 0.70 + 0.30 * smooth(0.62, 1.1, p[2])))
    # ผ้าขาวม้าคาดเอว ลายตาหมากรุก
    n = 20
    V = []
    for z, d in ((1.120, 0.012), (1.140, 0.040), (1.185, 0.042), (1.205, 0.012)):
        for i in range(n):
            a = TAU * i / n
            u = V3(math.cos(a), math.sin(a), 0)
            q_, _ = sk.ray(V3(0, 0.11, z), u)
            V.append(q_ + u * d + (0, 0, 0.012 * math.sin(a)))
    ch = S.Chunk(V, [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(3) for i in range(n)], 5, None, 40)
    ch.fslot = [[3, 5, 4][(i // 2 + r) % 2 if (i // 2 + r) % 4 else 2] for r in range(3) for i in range(n)]
    add("belt", ch, bone={"hips": 0.8, "spine": 0.2})
    kx = -0.135
    ky = float(sk.ray(V3(kx, 0.11, 1.16), V3(0, -1, 0))[0][1]) - 0.050
    add("belt", S.bbox((kx, ky, 1.155), (0.045, 0.034, 0.046), 5, 0.012, (0, 12, -24)), bone="hips")
    for a, dx, L_ in ((262, -0.03, 0.40), (240, -0.10, 0.31)):
        x, y, _ = wrap_at(a, 1.12, 0.035)
        pts = [(kx, ky - 0.012, 1.135), (x + dx * 0.4, y - 0.030, 1.03), (x + dx, y - 0.045, 1.13 - L_)]
        rb = ribbon(pts, 0.080, 0.014, 5, (1, -0.3, 0), 5, taper=(0.55, 1.0, 1.15))
        rb.fslot = [[5, 3, 5, 4, 5][(i // 4) % 5] for i in range(len(rb.f))]
        add("belt", skin(rb, CLOTHW))
    # สร้อยเขี้ยว
    def NK(a):
        f = 0.5 - 0.5 * math.sin(a)                    # 0 = หลังคอ 1 = หน้าอก
        q_ = V3(0.285 * math.cos(a) * (1 - 0.08 * f), 0.060 - 0.40 * f, 2.02 - 0.42 * f ** 1.1)
        s1, n1 = sk.at(q_)
        return s1 + n1 * 0.016 if float((q_ - s1) @ n1) < 0.016 else q_

    ring = []
    for i in range(14):
        a = TAU * i / 14
        ring.append(tuple(NK(a)))
    cw = lambda p: (lambda k: {"chest": 1 - k, "neckl": k} if k < 1 else {"neckl": 1.0})(smooth(0.02, -0.24, p[1]))
    P = np.array(ring + [ring[0]])
    for a, b in zip(P[:-1], P[1:]):
        add("necklace", skin(S.pipe([tuple(a), tuple(b)], 0.011, 6, 3, 2, cap=False), cw))
    for i, a in enumerate((205, 226, 247, 270, 293, 314, 335)):
        t = math.radians(a)
        p = NK(t) + (0, -0.012, 0)
        L_ = (0.110, 0.130, 0.150, 0.210, 0.150, 0.130, 0.110)[i]
        add("necklace", skin(tuft(p + (0, 0, 0.012), (math.cos(t) * 0.35, -0.10, -1), L_, 0.024 + 0.010 * (i == 3), (0, 0.10, 0), 4, 24 if i == 3 else None, up=(0, -1, 0), n=2 if i == 3 else 1, flat=1.0), cw))
    # หน้ากากคนบนหลังคอ
    mk = lambda x, z: V3(x, 0.0, z)
    nu, nv = 6, 7
    V, W2 = [], [0.40, 0.72, 0.95, 1.0, 0.98, 0.88, 0.66, 0.34]
    for j in range(nv + 1):
        z = 0.165 - 0.33 * j / nv
        for i in range(nu + 1):
            u = 2 * i / nu - 1
            x = 0.118 * W2[j] * u
            y = 0.060 * (1 - abs(u) ** 2.4) * (1 - (z / 0.24) ** 2)
            if i == 3 and j in (2, 3, 4):
                y += (0.010, 0.022, 0.036)[j - 2]
            if i in (1, 2, 4, 5) and j == 3:
                y -= 0.014
            V.append((x, y, z))
    F = [(j * (nu + 1) + i, (j + 1) * (nu + 1) + i, (j + 1) * (nu + 1) + i + 1, j * (nu + 1) + i + 1) for j in range(nv) for i in range(nu)]
    p, n_ = sk.at((0, 0.48, 2.04))
    up = A_unit(V3(0, -0.35, 1) - n_ * float(V3(0, -0.35, 1) @ n_))
    R = np.stack([np.cross(n_, up), n_, up], 1)
    if np.linalg.det(R) < 0:
        R[:, 0] *= -1
    o = p + n_ * 0.045
    MASKP[:] = o
    ch = S.Chunk(V, F, 7, None, 34)
    if float(S._vnormals(ch.v, ch.f)[24][1]) < 0:
        ch.f = [f[::-1] for f in ch.f]
    put = lambda c: c.xform(R, tuple(o))
    add("mask", put(ch), bone="chest")
    eye = lambda s_, k: [((0.050 + x * k) * s_, 0.052 - d, 0.022 + z * k) for x, z, d in ((-0.030, -0.002, 0.0), (0.0, -0.010, 0.004), (0.030, 0.002, 0.014), (0.004, 0.011, 0.004))]
    for s_ in (-1, 1):
        for k, sl, e_ in ((1.25, 2, 0.003), (0.62, 24, 0.007)):
            V = [np.array(q) + (0, e_, 0) for q in eye(s_, k)]
            c = S.Chunk(V, [(0, 1, 2, 3)], sl, None, 30)
            if S._vnormals(c.v, c.f)[0][1] < 0:
                c.f = [f[::-1] for f in c.f]
            add("mask", put(c), bone="chest")
    for pts, sl in (([(-0.030, 0.050, -0.088), (0.0, 0.056, -0.094), (0.032, 0.049, -0.084), (0.0, 0.057, -0.103)], 2), ([(0.030, 0.040, 0.150), (0.044, 0.050, 0.070), (0.034, 0.058, 0.034), (0.052, 0.050, 0.075)], 2)):
        c = S.Chunk([np.array(q) + (0, 0.010, 0) for q in pts], [(0, 1, 2, 3)], sl, None, 30)
        if S._vnormals(c.v, c.f)[0][1] < 0:
            c.f = [f[::-1] for f in c.f]
        add("mask", put(c), bone="chest")
    # ผ้าพันแขนขวาเก่า ๆ
    for t in (0.70, 0.83):
        q_ = EL + (WR - EL) * t
        add("wrap", S.lathe([(0.080, -0.022), (0.094, 0.0), (0.080, 0.022)], 3, 9, tuple(mirror(q_)), axis=tuple(mirror(WR - EL) + (0, 0.05 * (1 if t < 0.8 else -1), 0))), bone="forearm.R")


def tail(add):
    n, seg = 15, 7
    P = S.catmull(TAILP, n)
    rad = np.interp(np.linspace(0, 1, n), [0, 0.12, 0.4, 0.75, 0.93, 1.0], [0.062, 0.056, 0.047, 0.044, 0.040, 0.012])
    T = A_unit(np.gradient(P, axis=0))
    ch = S.loft([dict(c=P[i], r=float(rad[i]), dir=T[i]) for i in range(n)], 0, seg, angle=60, cap=(False, True))
    ch.fslot = [(26 if r in (3, 5, 7, 9) else 8 if r >= 12 else 0) for r in range(n - 1) for _ in range(seg)] + [8]
    ch.w = S._chain_weights(np.repeat(np.linspace(0, 1, n), seg)[:len(ch.v)], TAIL)
    add("tail", ch)


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = M.Model(NAME, PAL, ao=0.6, ao_scale=1.4)
    cnt = {}

    def add(tag, ch, **kw):
        m.add(ch, **kw)
        cnt[tag] = cnt.get(tag, 0) + M._tri_count(ch.f) * (2 if kw.get("mir") else 1)

    sk = body(m, add)
    tufts(m, add, sk)
    head(m, add)
    clothes(m, add, sk)
    tail(add)
    ob = m.build(rig)
    if os.environ.get("TRIS"):
        print("ชิ้นส่วน", cnt, "รวมงานแข็ง", sum(cnt.values()))
    if ob.data.validate(verbose=False):
        for c in m.chunks:
            fs = [tuple(sorted(f)) for f in c.f]
            bad = [f for f in c.f if len(set(f)) < len(f)]
            if bad or len(set(fs)) < len(fs):
                print("หน้าเสีย", c.slot, len(c.f), bad[:3], c.v.mean(0))
    for d in (ob.data, rig.obj.data):
        d.transform(Matrix.Scale(SC, 4))
    for n, (p_, h_, t_) in list(BONES.items()):
        BONES[n] = (p_, tuple(v * SC for v in h_), tuple(v * SC for v in t_))
    rig.bones = BONES
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, META)
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


STEP, STR, DUTY = 0.5667, 1.02, 0.36                                 # วิ่งสี่ขา: คาบ ระยะเหยียบ สัดส่วนเท้าติดพื้น
META = dict(height=2.3, radius=0.62, eye=2.0, walkSpeed=round(STR * SC / (STEP * DUTY), 2), attacks=dict(
    attack1=dict(dur=1.83, hit=[0.80, 1.17], shape="arc", range=2.5, arc=150, lunge=0.8),
    attack2=dict(dur=2.03, hit=[1.23], shape="leap", range=7.0, radius=1.9, air=[0.83, 1.23]),
    attack3=dict(dur=2.0, hit=[0.97], shape="line", range=9.0, width=1.9)))


class Tiger(Guard):
    """นิ้วเท้าแนบพื้นเสมอเมื่อเขย่งส้น   ช่องหน่วยเมตรเขียนตามขนาดปั้น (ยังไม่คูณ SC)"""

    def at(self, base=None, **kw):
        for k in ("RH", "LH", "HIP"):
            if k in kw:
                kw[k] = tuple(np.asarray(kw[k], float) * SC)
        for k in ("RF", "LF"):
            if k in kw:
                v = tuple(kw[k]) + (0,) * (5 - len(kw[k]))
                kw[k] = (v[0] * SC, v[1] * SC, v[2], v[3], v[4] * SC)
        return super().at(base, **kw)

    def solve(self, c, fk=None):
        B, loc = super().solve(c, fk)
        for s_, k in ((".R", "rfr"), (".L", "lfr")):
            p = max(0.0, float(c[k][1]))
            R0 = self.rig.rest["toe" + s_]
            B["toe" + s_] = R0.T @ A.ypr(0, -p, 0) @ R0
        return B, loc


def animate(rig):
    H = Tiger(rig)
    cap = lambda b, r: (b, BONES[b][1], b, BONES[b][2], r * SC)
    legs = [cap("thigh.L", 0.13), cap("thigh.R", 0.13)]
    skirt = Sway([[f"{n}1", f"{n}2"] for n, *_ in CLO], freq=(7.5, 5.0), drag=2.2, limit=70, floor=0.03, caps=legs)
    nk = Sway([["neckl"]], freq=5.0, drag=1.5, limit=75, floor=0.05)
    ax = tuple(GRD)
    axr = tuple(mirror(GRD) * -1)
    H.setup([skirt, nk], dict(cl=[("fgA.L", ax, -1.0), ("fgB.L", ax, -0.9), ("thumb.L", ax, -0.5)], cr=[("fgA.R", axr, -1.0), ("fgB.R", axr, -0.9), ("thumb.R", axr, -0.5)], jaw=[("jaw", (1, 0, 0), 1.0)]))
    H.ball = 0.28 * SC / H.scale
    P, K, mg = H.at, A.K, A.merge

    def tl(yaw=0.0, pitch=0.0, cy=0.0, cp=0.0):
        """หาง: โคน (หัน, ก้ม) + งอสะสมต่อข้อ"""
        return {f"@tail{i + 1}": ((yaw if i == 0 else cy), (pitch if i == 0 else cp), 0) for i in range(5)}

    B = P(HIP=(0, -0.03, -0.09), hrot=(0, 9, 0), chest=(0, 9, 0), head=(0, -17, 0), RH=(0.64, 0.24, 0.84), RA=(0.02, 0.42, -0.90), RW=(-0.30, 0.86, 0.40), RE=(1, -0.8, 0.1), LH=(-0.64, 0.24, 0.84), LA=(-0.02, 0.42, -0.90), LW=(0.30, 0.86, 0.40), LE=(-1, -0.8, 0.1),
          RF=(0.30, -0.30, -16), LF=(-0.29, -0.14, 14), cl=(8.0,), cr=(8.0,), jaw=(6.0,))
    if os.environ.get("POSES"):
        li = [B, mg(B, cl=(40.0,), cr=(40.0,), jaw=(25.0,)), mg(B, cl=(-30.0,), cr=(-30.0,), jaw=(-5.0,))]
        H.clip("idle", [K(i * 0.5, "hold", base=q) for i, q in enumerate(li)] + [K(len(li) * 0.5, "hold", base=li[-1])])
        return H

    def idle(p):
        s, c = math.sin(TAU * p), math.cos(TAU * p)
        s2 = math.sin(TAU * p - 0.9)
        d = dict(B)
        d["hip"] = (B["hip"][0] + 0.010 * s2, B["hip"][1], B["hip"][2] - 0.010 * (0.5 + 0.5 * s))
        d["hrot"] = (1.5 * s2, 9, 0)
        d["chest"] = (-1.5 * s2, 9 - 2.6 * s, 0)
        d["head"] = (5.0 * s2, -17 + 2.4 * s, -3.0 * s2)
        d["rh"] = tuple(np.array(B["rh"]) + (0.006 * s, 0.010 * s2, 0.018 * s))
        d["lh"] = tuple(np.array(B["lh"]) + (-0.006 * s, -0.010 * s2, 0.018 * s))
        d["cr"], d["cl"] = (12 + 13 * math.sin(TAU * p + 0.4),), (12 + 13 * math.sin(TAU * p - 1.2),)
        d["jaw"] = (7 + 5 * s,)
        return d

    wag = lambda p, y=13, q=5, b=(0, -4): HU.wave(TAIL, p, y, q, base=b)
    # H.func คืนได้แค่ท่า จึงอบคลิปวนเองพร้อมหาง
    frames = lambda n, f, tf: [({**H.zero, **A.DEFAULT, **f(i / n)}, tf(i / n)) for i in range(n + 1)]
    H._opt = dict(loop=True, wind=(0.2, 0, 0))
    H.bake("idle", frames(66, idle, wag))
    B = {**H.zero, **A.DEFAULT, **B, **idle(0.0)}
    T0 = wag(0.0)

    # ---- วิ่งสี่ขา: ขาหลังถีบคู่ -> ลอยเหยียดตัว -> ขาหน้ารับ -> ลอยหดตัว
    def limb(q, f0, lift, reach=1.0):
        """คืน (หน้า, สูง, ช่วงเหยียบ 0..1 หรือ None, ช่วงเหวี่ยง)"""
        q %= 1.0
        if q < DUTY:
            x = q / DUTY
            return f0 + STR * (0.5 - x), 0.0, x, None
        x = (q - DUTY) / (1 - DUTY)
        e = x * x * (3 - 2 * x)
        over = 0.10 * math.sin(math.pi * x) * (1 if x > 0.5 else -1)
        return f0 + STR * (-0.5 + e) + over, lift * math.sin(math.pi * x) ** 0.85, None, x

    def move(p):
        a = TAU * (p - 0.47)
        c1, s1 = math.cos(a), math.sin(a)
        b2 = math.cos(2 * a)
        kw = {}
        for k, sd, ph in (("RF", 1, 0.10), ("LF", -1, 0.0)):
            f, z, st, sw = limb(p - ph, -0.42, 0.26)
            pt = (6 + 62 * max(0.0, (st - 0.45) / 0.55) ** 1.5) if st is not None else 68 * (1 - sw) ** 1.2 + 26 * math.sin(math.pi * sw) + 6 * sw
            kw[k] = (sd * 0.20, f, -6 * sd, pt, z)
        for k, ra, rw, sd, ph in (("RH", "RA", "RW", 1, 0.50), ("LH", "LA", "LW", -1, 0.60)):
            f, z, st, sw = limb(p - ph, 0.66, 0.30)
            if st is not None:
                kk = max(0.0, (st - 0.55) / 0.45)
                dn = 0.10 + 1.1 * kk ** 1.4
                z = 0.115 + 0.10 * kk ** 1.4
            else:
                dn = 1.2 * (1 - sw) ** 1.3 + 2.2 * math.sin(math.pi * min(1, sw * 1.35)) * (sw < 0.74) + 0.10
                z = 0.115 + 0.10 * (1 - sw) ** 2 + z
            kw[k] = (sd * 0.27, f, z)
            kw[ra] = (0.05 * sd, 1.0, -dn)
            kw[rw] = (-sd, 0.05, 0.0)
        d = P(B, HIP=(0, 0.04 - 0.03 * s1, -0.215 + 0.030 * b2), hrot=(2.5 * math.sin(a + 0.6), 52 - 7 * s1, 0), chest=(-2 * math.sin(a + 0.6), 14 - 17 * c1, 0), head=(0, -62 + 10 * c1 + 5 * s1, 0), RE=(0.45, -1, 0.15), LE=(-0.45, -1, 0.15), RK=(0.35, 1, 0.1), LK=(-0.35, 1, 0.1),
              jaw=(12 + 5 * s1,), cr=(-20.0,), cl=(-20.0,), **kw)
        return d

    n = round(STEP * 30)
    H._opt = dict(loop=True, wind=(0, -META["walkSpeed"] * 0.5, 0.2))
    H.bake("move", frames(n, move, lambda p: HU.wave(TAIL, p, 3, 12, base=(0, 6))))

    # ---- attack1: ง้างขวาสูง -> ตะปบเฉียงลง -> ตามด้วยซ้าย
    a1 = P(B, HIP=(0.06, -0.14, -0.13), hrot=(-20, 4, 4), chest=(-24, -2, 5), head=(40, -6, -6), RH=(1.00, -0.02, 1.90), RA=(0.40, 0.14, 0.90), RW=(-0.75, 0.62, 0.15), RE=(1, -0.8, -0.2), LH=(-0.40, 0.72, 1.18), LA=(0.35, 0.72, 0.55), LW=(0.80, -0.10, -0.40), LE=(-1, 0, -0.6),
           RF=(0.34, -0.50, -38), LF=(-0.27, 0.10, 6), cr=(-16.0,), cl=(10.0,), jaw=(14.0,))
    a2 = P(a1, HIP=(0.08, -0.22, -0.18), hrot=(-26, 3, 5), chest=(-30, -5, 6), head=(52, -2, -8), RH=(1.06, -0.14, 1.96), RA=(0.42, -0.02, 0.90), RW=(-0.70, 0.66, 0.30), cr=(-22.0,), jaw=(20.0,))
    h1 = P(B, HIP=(-0.02, 0.22, -0.20), hrot=(16, 20, -4), chest=(22, 16, -6), head=(-30, -26, 6), RH=(0.06, 1.18, 1.18), RA=(-0.25, 0.90, -0.35), RW=(-0.55, -0.45, 0.70), RE=(1, 0, 0.3), LH=(-0.78, -0.02, 1.25), LA=(-0.35, 0.25, 0.80), LW=(0.6, 0.75, 0.1), LE=(-1, -0.6, 0),
           RF=(0.30, 0.22, -10), LF=(-0.30, -0.42, 26, 34), cr=(18.0,), cl=(-8.0,), jaw=(26.0,))
    h2 = P(h1, HIP=(-0.04, 0.26, -0.24), hrot=(26, 22, -5), chest=(34, 16, -8), head=(-50, -26, 8), RH=(-0.56, 0.78, 0.82), RA=(-0.85, 0.20, -0.45), RW=(-0.35, -0.55, 0.60), LH=(-0.92, -0.22, 1.62), LA=(-0.35, 0.05, 0.93), LW=(0.72, 0.65, 0.2), cr=(30.0,), cl=(-20.0,))
    h3 = P(h2, HIP=(-0.05, 0.26, -0.22), hrot=(28, 16, -5), chest=(36, 8, -8), head=(-56, -14, 8), RH=(-0.50, 0.62, 0.78), LH=(-0.92, -0.26, 1.82), LA=(-0.32, -0.08, 0.94), jaw=(20.0,))
    h4 = P(B, HIP=(0.03, 0.40, -0.24), hrot=(-14, 22, 4), chest=(-22, 18, 6), head=(30, -30, -6), LH=(-0.04, 1.32, 1.12), LA=(0.25, 0.90, -0.35), LW=(0.55, -0.45, 0.70), LE=(-1, 0, 0.3), RH=(0.74, 0.10, 1.05), RA=(0.25, 0.45, -0.75), RW=(-0.6, 0.7, 0.2),
           RF=(0.31, 0.22, -16, 6), LF=(-0.28, 0.26, 10), cl=(18.0,), cr=(6.0,), jaw=(28.0,))
    h5 = P(h4, HIP=(0.05, 0.44, -0.29), hrot=(-24, 24, 5), chest=(-34, 18, 8), head=(50, -30, -8), LH=(0.58, 0.90, 0.76), LA=(0.85, 0.20, -0.45), LW=(0.35, -0.55, 0.60), RH=(0.86, -0.10, 1.10), cl=(30.0,))
    r1 = P(B, HIP=(0.02, 0.24, -0.16), hrot=(-10, 14, 2), chest=(-12, 12, 2), head=(20, -22, -2), LH=(-0.30, 0.72, 0.80), LA=(0.25, 0.55, -0.75), RF=(0.30, -0.02, -16, 4, 0.06), LF=(-0.29, 0.20, 12))
    H.clip("attack1", [K(0, base=B, fk=T0), K(0.34, "io", base=a1, fk=tl(24, -10, 10, -4)), K(0.68, "io", base=a2, fk=tl(34, -14, 14, -6)), K(0.80, "in", base=h1, fk=tl(-10, 0, -6, 4)), K(0.8667, "lin", base=h2, fk=tl(-26, 4, -12, 4)), K(1.03, "io", base=h3, fk=tl(-32, 0, -14, 0)), K(1.1667, "in", base=h4, fk=tl(8, 0, 6, 4)),
                       K(1.2333, "lin", base=h5, fk=tl(24, 4, 12, 4)), K(1.42, "out", base=mg(h5, chest=(-36, 16, 8)), fk=tl(20, 0, 10, 0)), K(1.62, "io", base=r1, fk=tl(6, -2, 6, -2)), K(1.8333, "io", base=B, fk=T0)])

    # ---- attack2: หมอบส่ายก้นแบบแมว -> กระโจน -> ตะครุบสองมือ
    GH = dict(RA=(0.12, 1, -0.10), RW=(-1, 0.1, 0), LA=(-0.12, 1, -0.10), LW=(1, 0.1, 0))      # ฝ่ามือวางราบพื้น (บอกซ้ำทุกท่าที่อกเปลี่ยนมุม)
    c1 = P(B, HIP=(0, -0.16, -0.42), hrot=(0, 40, 0), chest=(0, 26, 0), head=(0, -58, 0), RH=(0.42, 0.52, 0.13), RA=(0.12, 1, -0.10), RW=(-1, 0.1, 0), RE=(0.9, -0.8, 0.5), LH=(-0.42, 0.52, 0.13), LA=(-0.12, 1, -0.10), LW=(1, 0.1, 0), LE=(-0.9, -0.8, 0.5),
           RF=(0.33, -0.50, -20, 14), LF=(-0.33, -0.44, 20, 14), RK=(0.6, 1, 0), LK=(-0.6, 1, 0), cr=(-20.0,), cl=(-20.0,), jaw=(16.0,))
    c2 = P(c1, HIP=(0, -0.26, -0.47), hrot=(0, 36, 0), chest=(0, 34, 0), head=(0, -60, 0), RH=(0.44, 0.50, 0.13), LH=(-0.44, 0.50, 0.13), cr=(-12.0,), cl=(-12.0,), jaw=(8.0,), **GH)
    wig = lambda y: P(c2, HIP=(0.05 * y, -0.27, -0.47), hrot=(-7 * y, 36, 3 * y), head=(5 * y, -60, 0), RH=(0.44, 0.50, 0.13), LH=(-0.44, 0.50, 0.13), **GH)
    f1 = P(B, HIP=(0, 0.10, 0.28), hrot=(0, 34, 0), chest=(0, -6, 0), head=(0, -24, 0), RH=(0.55, 0.95, 1.75), RA=(0.15, 0.85, 0.50), RW=(-0.95, 0.2, 0.1), LH=(-0.55, 0.95, 1.75), LA=(-0.15, 0.85, 0.50), LW=(0.95, 0.2, 0.1), RF=(0.24, -0.86, -8, 70, 0.10), LF=(-0.24, -0.92, 8, 74, 0.06), cr=(-18.0,), cl=(-18.0,), jaw=(24.0,))
    f2 = P(f1, HIP=(0, 0.06, 0.95), hrot=(0, 44, 0), chest=(0, -10, 0), head=(0, -32, 0), RH=(0.82, 0.82, 2.75), RA=(0.25, 0.70, 0.66), LH=(-0.82, 0.82, 2.75), LA=(-0.25, 0.70, 0.66), RF=(0.24, -1.22, -8, 104, 1.02), LF=(-0.28, -0.52, 8, 46, 1.20), RK=(0.3, 1, -0.2), LK=(-0.3, 1, 0.2), cr=(-26.0,), cl=(-26.0,), jaw=(32.0,))
    f3 = P(B, HIP=(0, 0.10, 0.18), hrot=(0, 34, 0), chest=(0, 16, 0), head=(0, -40, 0), RH=(0.48, 1.15, 1.25), RA=(-0.05, 0.75, -0.65), RW=(-0.95, 0.1, 0.1), LH=(-0.48, 1.15, 1.25), LA=(0.05, 0.75, -0.65), LW=(0.95, 0.1, 0.1), RF=(0.30, -0.16, -14, 20, 0.34), LF=(-0.30, -0.10, 14, 16, 0.34), cr=(0.0,), cl=(0.0,), jaw=(30.0,))
    f4 = P(c1, HIP=(0, 0.12, -0.48), hrot=(0, 46, 0), chest=(0, 30, 0), head=(0, -58, 0), RH=(0.40, 0.98, 0.13), LH=(-0.40, 0.98, 0.13), RF=(0.36, -0.24, -22, 10), LF=(-0.36, -0.20, 22, 10), cr=(-10.0,), cl=(-10.0,), jaw=(26.0,), **GH)
    f5 = P(f4, HIP=(0, 0.10, -0.53), chest=(0, 36, 0), head=(0, -60, 0), RH=(0.44, 0.96, 0.13), LH=(-0.44, 0.96, 0.13), **GH)
    f6 = P(f5, HIP=(0, 0.10, -0.50), chest=(0, 32, 0), RH=(0.44, 0.96, 0.13), LH=(-0.44, 0.96, 0.13), **GH)
    r2 = P(B, HIP=(0, 0.06, -0.26), hrot=(0, 22, 0), chest=(0, 18, 0), head=(0, -36, 0), RH=(0.52, 0.62, 0.50), LH=(-0.52, 0.62, 0.55), RF=(0.33, -0.26, -18, 4), LF=(-0.32, -0.18, 18, 4), jaw=(12.0,))
    H.clip("attack2", [K(0, base=B, fk=T0), K(0.30, "io", base=c1, fk=tl(0, 16, 0, 10)), K(0.45, "io", base=c2, fk=tl(0, 26, 0, 14)), K(0.54, "io", base=wig(1), fk=tl(-16, 28, -8, 14)), K(0.63, "io", base=wig(-1), fk=tl(16, 28, 8, 14)), K(0.72, "io", base=wig(0.7), fk=tl(-10, 28, -6, 14)), K(0.80, "io", base=c2, fk=tl(0, 24, 0, 10)),
                       K(0.8667, "in", base=f1, fk=tl(0, -6, 0, 2)), K(1.0333, "out", base=f2, fk=tl(0, 10, 0, 12)), K(1.1667, "in", base=f3, fk=tl(0, 20, 0, 14)), K(1.2333, "lin", base=f4, fk=tl(0, 30, 0, 12)), K(1.33, "out", base=f5, fk=tl(0, 16, 0, 2)), K(1.55, "io", base=f6, fk=tl(0, 18, 0, 6)),
                       K(1.78, "io", base=r2, fk=tl(6, 6, 4, 4)), K(2.0333, "io", base=B, fk=T0)])

    # ---- attack3: ยืดตัวคำราม กางเล็บสองข้างเหนือหัว -> ฉีกลงไขว้กัน
    w1 = P(B, HIP=(0, -0.06, 0.02), hrot=(0, 0, 0), chest=(0, -12, 0), head=(0, -4, 0), RH=(0.88, 0.10, 2.15), RA=(0.42, 0.10, 0.90), RW=(-0.80, 0.50, 0.30), RE=(1, -0.4, -0.3), LH=(-0.88, 0.10, 2.15), LA=(-0.42, 0.10, 0.90), LW=(0.80, 0.50, 0.30), LE=(-1, -0.4, -0.3),
           RF=(0.33, -0.40, -22), LF=(-0.31, 0.04, 12), cr=(-18.0,), cl=(-18.0,), jaw=(26.0,))
    w2 = P(w1, HIP=(0, -0.16, -0.02), hrot=(0, -5, 0), chest=(0, -20, 0), head=(0, 2, 0), RH=(0.86, -0.12, 2.32), RA=(0.36, -0.14, 0.92), LH=(-0.86, -0.12, 2.32), LA=(-0.36, -0.14, 0.92), cr=(-24.0,), cl=(-24.0,), jaw=(36.0,))
    x1 = P(B, HIP=(0, 0.26, -0.18), hrot=(0, 24, 0), chest=(0, 22, 0), head=(0, -34, 0), RH=(0.14, 1.16, 1.42), RA=(-0.25, 0.92, -0.20), RW=(-0.80, -0.15, 0.45), RE=(1, 0, 0.4), LH=(-0.12, 1.10, 1.30), LA=(0.25, 0.92, -0.25), LW=(0.80, -0.15, 0.45), LE=(-1, 0, 0.4),
           RF=(0.31, 0.24, -14), LF=(-0.30, -0.30, 16, 24), cr=(14.0,), cl=(14.0,), jaw=(30.0,))
    x2 = P(x1, HIP=(0, 0.34, -0.30), hrot=(0, 30, 0), chest=(0, 28, 0), head=(0, -44, 0), RH=(-0.44, 0.92, 0.66), RA=(-0.65, 0.45, -0.60), RW=(-0.55, -0.35, 0.55), LH=(0.44, 0.86, 0.74), LA=(0.65, 0.45, -0.60), LW=(0.55, -0.35, 0.55), cr=(34.0,), cl=(34.0,))
    x3 = P(x2, HIP=(0, 0.33, -0.33), chest=(0, 33, 0), head=(0, -48, 0), RH=(-0.50, 0.66, 0.60), LH=(0.50, 0.60, 0.68), jaw=(18.0,))
    r3 = P(B, HIP=(0, 0.16, -0.20), hrot=(0, 18, 0), chest=(0, 14, 0), head=(0, -30, 0), RH=(0.40, 0.66, 0.74), LH=(-0.40, 0.64, 0.76), RF=(0.30, 0.02, -16, 4, 0.05), LF=(-0.29, -0.20, 14, 8))
    H.clip("attack3", [K(0, base=B, fk=T0), K(0.38, "out", base=w1, fk=tl(10, 10, 6, 10)), K(0.80, "io", base=w2, fk=tl(-12, 20, -8, 16)), K(0.9333, "in", base=x1, fk=tl(0, 0, 0, 4)), K(0.9667, "lin", base=mg(x1, **{k: tuple((np.asarray(x1[k], float) + np.asarray(x2[k], float)) / 2) for k in ("hip", "rh", "lh", "ra", "la", "rw", "lw", "chest", "hrot", "head", "cr", "cl")}), fk=tl(0, -6, 0, 0)),
                       K(1.0333, "lin", base=x2, fk=tl(0, -14, 0, -4)), K(1.20, "out", base=x3, fk=tl(0, 0, 0, 2)), K(1.45, "io", base=mg(x3, chest=(0, 30, 0)), fk=tl(5, 6, 5, 4)), K(1.72, "io", base=r3, fk=tl(6, 2, 5, 0)), K(2.0, "io", base=B, fk=T0)])

    # ---- โดนตี / ตาย / เกิด
    hk = P(B, HIP=(0.02, -0.16, -0.12), hrot=(-12, -4, -4), chest=(-14, -6, 6), head=(14, 4, 18), RH=(0.76, 0.10, 1.10), LH=(-0.72, 0.18, 1.00), cr=(-10.0,), cl=(-10.0,), jaw=(24.0,))
    H.clip("hit", [K(0, base=B, fk=T0), K(0.0667, "out", base=hk, fk=tl(-20, 12, -10, 8)), K(0.17, "io", base=mg(hk, head=(4, -6, 6)), fk=tl(-10, 6, -4, 4)), K(0.3667, "io", base=B, fk=T0)])

    k1 = P(hk, HIP=(0.02, -0.26, -0.10), chest=(-18, -14, 8), head=(18, 10, 20), RH=(0.90, 0.05, 1.50), LH=(-0.84, 0.10, 1.40), RF=(0.32, -0.62, -24), LF=(-0.29, -0.14, 14, 8), jaw=(34.0,))
    k2 = P(B, HIP=(0.0, -0.22, -0.52), hrot=(4, 16, 0), chest=(6, 26, 6), head=(6, 10, 20), RH=(0.30, 0.02, 2.02), RA=(-0.55, -0.80, 0.10), RW=(-0.75, 0.50, -0.30), RE=(1, 0.5, 0.2), LH=(-0.46, 0.55, 0.14), LA=(-0.1, 1, -0.10), LW=(1, 0.1, 0), RF=(0.30, -0.66, -10, 62), LF=(-0.30, -0.62, 10, 62), RK=(0.4, 1, -0.6), LK=(-0.4, 1, -0.6), jaw=(16.0,), cr=(24.0,), cl=(-18.0,))

    def hold_mask(q_):                                 # มือขวาเอื้อมไปกุมหน้ากากคนบนหลังคอ
        D, Q = H.world(*H.solve({**H.zero, **q_}))
        w = A._rfu(Q["chest"] + D["chest"] @ (MASKP * SC - rig.head("chest"))) / SC
        return P(q_, RH=tuple(np.asarray(w) + (0.10, -0.01, 0.075)), RA=(-0.80, 0.10, -0.12), RW=(0.10, 0.75, -0.55), RE=(1, 0.2, 0.9), cr=(20.0,))

    k2 = hold_mask(k2)
    k3 = hold_mask(P(k2, HIP=(0.0, -0.20, -0.54), chest=(4, 34, 6), head=(4, 26, 24), LH=(-0.46, 0.55, 0.14), LA=(-0.1, 1, -0.10), LW=(1, 0.1, 0), jaw=(6.0,)))
    k2b = hold_mask(P(k2, chest=(5, 29, 6), LH=(-0.46, 0.55, 0.14), LA=(-0.1, 1, -0.10), LW=(1, 0.1, 0)))
    k4 = P(B, HIP=(0.02, 0.02, -0.80), hrot=(6, 62, 0), chest=(4, 5, 0), head=(24, -44, 24), RH=(0.52, 1.05, 0.13), RA=(0.25, 1, -0.06), RW=(-1, 0.2, 0), RE=(1, -0.3, 0.4), LH=(-0.62, 0.62, 0.13), LA=(-0.45, 0.9, -0.06), LW=(0.9, 0.4, 0), LE=(-1, -0.3, 0.5),
           RF=(0.28, -1.58, -14, 134, 0.05), LF=(-0.36, -1.50, 22, 134, 0.05), RK=(1, 0.1, -0.15), LK=(-1, 0.1, -0.15), jaw=(10.0,), cr=(-16.0,), cl=(-12.0,))
    H.clip("death", [K(0, base=B, fk=T0), K(0.17, "out", base=k1, fk=tl(-24, 14, -10, 10)), K(0.55, "in", base=k2, fk=tl(10, 10, 6, 6)), K(0.66, "out", base=k2b, fk=tl(12, 12, 6, 6)), K(1.02, "io", base=k3, fk=tl(14, 14, 8, 4)), K(1.38, "in", base=k4, fk=tl(16, -8, 10, 2)), K(1.45, "out", base=mg(k4, hip=(k4["hip"][0], k4["hip"][1], k4["hip"][2] + 0.018)), fk=tl(16, -14, 12, -2)),
                     K(1.53, "in", base=k4, fk=tl(18, -24, 14, -4)), K(1.8, "io", base=k4, fk=tl(20, -36, 16, 0))], grav=2.0)

    s0 = P(f2, HIP=(0, -0.10, 2.40), RH=(0.90, 0.55, 4.10), LH=(-0.90, 0.55, 4.10), RF=(0.30, -0.45, -8, 60, 2.45), LF=(-0.32, -0.30, 8, 50, 2.60))
    s1 = P(f3, HIP=(0, 0.0, 0.10), RF=(0.32, -0.26, -16, 14, 0.12), LF=(-0.32, -0.18, 16, 14, 0.12))
    s2 = P(f4, HIP=(0, -0.06, -0.48), RH=(0.42, 0.76, 0.13), LH=(-0.42, 0.76, 0.13), RF=(0.34, -0.40, -20, 12), LF=(-0.34, -0.34, 20, 12), **GH)
    s3 = P(s2, HIP=(0, -0.07, -0.53), chest=(0, 38, 0), head=(0, -44, 0), jaw=(8.0,), RH=(0.42, 0.76, 0.13), LH=(-0.42, 0.76, 0.13), **GH)
    s4 = P(B, HIP=(0, -0.06, -0.02), hrot=(0, 2, 0), chest=(0, -4, 0), head=(0, -8, 0), RH=(0.80, 0.30, 1.12), RA=(0.25, 0.45, -0.75), LH=(-0.80, 0.30, 1.12), LA=(-0.25, 0.45, -0.75), cr=(-16.0,), cl=(-16.0,), jaw=(34.0,))
    H.clip("spawn", [K(0, base=s0, fk=tl(0, 10, 0, 12)), K(0.27, "in", base=s1, fk=tl(0, 24, 0, 14)), K(0.3333, "lin", base=s2, fk=tl(0, 30, 0, 10)), K(0.43, "out", base=s3, fk=tl(0, 14, 0, 2)), K(0.60, "io", base=s3, fk=tl(0, 18, 0, 6)), K(0.86, "out", base=s4, fk=tl(10, 8, 6, 8)), K(1.1667, "io", base=B, fk=T0)])
    return H


if __name__ == "__main__":
    build()
