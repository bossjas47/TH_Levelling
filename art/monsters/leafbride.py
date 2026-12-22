"""นางใบจันทร์ (บอสแรงค์ B) - หญิงผีสูงใหญ่ที่งอกจากกอกล้วย แต่งชุดใบตองรอขบวนขันหมากมาร้อยปี
ใบตองฉีกทุกแฉกคือคมมีด แขนท่อนล่างกลายเป็นพัดใบมีดคลี่หุบได้ ผมเส้นใยดำยาวถึงเข่า ใบไม้งอกปิดหน้าไปครึ่งซีก เหน็บหัวปลีห้อยข้างหู
ใบกล้วยใหญ่โค้งจากแผ่นหลังเหมือนต้นกล้วยทั้งกอเดินได้   ท่าพัก = เจ้าสาวยืนประสานมือรอ  ท่ากล่อม = ไกวเปล"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix  # noqa: E402
from commuter import (A, A_unit, HU, M, S, Sway, TAU, ribbon, ring_weights, skin, smooth, tint)  # noqa: E402
from railguard import Guard  # noqa: E402
from stationmaster import Model  # noqa: E402
from tigerman import Skin, tuft  # noqa: E402

NAME = "leafbride"
PAL = {0: "#29463c", 1: "#477058", 2: "#182a28", 3: "#6b5334", 4: "#bfd3cb", 5: "#151824", 6: "#6b2547", 7: "#0c0f14", 8: "#927c55", 9: "#a34d6c", 10: "#262c40",
       20: "#3f7472", 23: "#c5e8dd", 24: "#9ff2ff", 25: "#ecfdff", 26: "#33636e"}

V3 = lambda *a: np.array(a, float)
SH = V3(0.340, 0.02, 3.270)
EL = SH + A_unit(V3(0.70, 0.015, -0.71)) * 0.70
WR = EL + A_unit(V3(0.69, -0.12, -0.71)) * 0.64
FO = A_unit(V3(0.70, -0.16, -0.70))
GRD = A_unit(V3(0, -1, 0) - FO * float(V3(0, -1, 0) @ FO))
PN = A_unit(np.cross(GRD, FO))
PN = -PN if PN[0] > 0 else PN
HAND = lambda al, sd, pm=0.0: WR + FO * al + GRD * sd + PN * pm
mirror = lambda p: np.asarray(p, float) * (-1, 1, 1)

# ---- กระโปรงทรงระฆัง (z, rx, ry, เลื่อนหลัง) ลากพื้นด้านหลัง
BELL = [(2.660, 0.140, 0.110, 0.018), (2.540, 0.190, 0.150, 0.020), (2.360, 0.285, 0.232, 0.028), (2.050, 0.350, 0.300, 0.045), (1.550, 0.445, 0.405, 0.085), (1.050, 0.570, 0.545, 0.150), (0.550, 0.745, 0.735, 0.255), (0.150, 0.960, 0.960, 0.380), (0.000, 1.060, 1.060, 0.440)]


def bell(th, z, out=0.0):
    zs = [r[0] for r in BELL][::-1]
    rx, ry, cy = [float(np.interp(z, zs, [r[k] for r in BELL][::-1])) for k in (1, 2, 3)]
    a = math.radians(th)
    return V3((rx + out) * math.cos(a), (ry + out) * math.sin(a) + cy, z)


CZ = [2.44, 1.70, 0.92, 0.08]
SKA = [12, 64, 116, 168, 219, 270, 321]
# ---- ใบกล้วยจากแผ่นหลัง: (มุมจากแนวตั้ง, ยาว, เอนหลัง, ห้อยปลาย)
CROWN = [(-86, 1.62, 0.42, 0.80), (-50, 2.05, 0.38, 0.52), (-7, 2.20, 0.46, 0.40), (36, 2.15, 0.36, 0.46), (74, 1.80, 0.42, 0.72)]


def crown_pts(i):
    a, L, bk, dr = CROWN[i]
    r = math.radians(a)
    d = A_unit(V3(math.sin(r), bk, math.cos(r) + 0.18))
    p = V3(0.05 * math.sin(r), 0.135, 3.06 + 0.03 * math.cos(r))
    return [p, p + d * L * 0.34, p + d * L * 0.68 + (0.03 * math.sin(r), 0.05, -dr * 0.16), p + d * L * 0.95 + (0.10 * math.sin(r), 0.16, -dr * 0.95)]


BONES = {
    "root": (None, (0, 0, 0), (0, 0.4, 0)),
    "hips": ("root", (0, 0.02, 2.34), (0, 0.02, 2.56)),
    "spine": ("hips", (0, 0.02, 2.56), (0, 0.01, 2.84)),
    "chest": ("spine", (0, 0.01, 2.84), (0, 0.02, 3.28)),
    "neck": ("chest", (0, 0.02, 3.36), (0, -0.005, 3.54)),
    "head": ("neck", (0, -0.005, 3.54), (0, -0.01, 4.04)),
    "prop.roots": ("root", (0, 0.05, 0), (0, 0.05, 0.4)),
}
for _s, _x in ((".L", 1), (".R", -1)):
    q = lambda p: tuple(float(v) for v in np.asarray(p, float) * (_x, 1, 1))
    BONES["shoulder" + _s] = ("chest", (0.07 * _x, 0.02, 3.30), q(SH * (0.94, 1, 1)))
    BONES["upperarm" + _s] = ("shoulder" + _s, q(SH), q(EL))
    BONES["forearm" + _s] = ("upperarm" + _s, q(EL), q(WR))
    BONES["hand" + _s] = ("forearm" + _s, q(WR), q(WR + FO * 0.16))
    BONES["grip" + _s] = ("hand" + _s, q(HAND(0.06, 0)), q(HAND(0.06, 0.25)))
    for _f, _a in (("fnA", 28), ("fnB", 0), ("fnC", -28)):
        _d = FO * math.cos(math.radians(_a)) + GRD * math.sin(math.radians(_a))
        BONES[_f + _s] = ("hand" + _s, q(WR + _d * 0.03), q(WR + _d * 1.3))
for _i in range(5):
    BONES.update(HU.tail_bones("chest", [tuple(p) for p in np.array(crown_pts(_i))[[0, 1, 3]]], f"cw{_i}"))
for _k, _x in (("hL", 1), ("hR", -1)):
    BONES.update(HU.tail_bones("head", [(0.10 * _x, 0.19, 3.78), (0.15 * _x, 0.235, 3.18), (0.17 * _x, 0.275, 2.55), (0.17 * _x, 0.330, 1.86)], _k))
    BONES["lk" + _k[1]] = ("head", (0.150 * _x, -0.09, 3.68), (0.180 * _x, -0.165, 2.86))
for _i, _a in enumerate(SKA):
    for _j in range(3):
        BONES[f"s{_i}{_j + 1}"] = ("hips" if _j == 0 else f"s{_i}{_j}", tuple(bell(_a, CZ[_j])), tuple(bell(_a, CZ[_j + 1])))
SKW = ring_weights([(a, [f"s{i}{j}" for j in (1, 2, 3)]) for i, a in enumerate(SKA)], CZ, "hips", (0.0, 0.05))


def body_w(p):
    z = p[2]
    if z < 2.46:
        return SKW(p)
    a, b = smooth(2.44, 2.66, z), smooth(2.72, 2.96, z)
    return {k: v for k, v in {"hips": 1 - a, "spine": a * (1 - b), "chest": b}.items() if v > 0.01}


# ================================================================ ใบตองฉีก
def torn(P, W, n, slots=(0, 1), rib=26, tip=None, edge=None, gap=0.34, slant=0.05, h=0.012, seed=1, ribw=0.012, miss=0.0, s0=0.0, dry=3, ends=0, ef=0.0):
    """ใบตองฉีกเป็นแฉกคม: P(s, x) -> จุดบนผิว (s 0..1 โคนถึงปลาย  x เมตรข้ามใบ)  W(s) = ครึ่งกว้าง
    slots = (หน้า, หลัง)  edge = ช่องสีขอบคม  tip/dry = สีปลายใบแห้ง ends = จำนวนแฉกท้ายที่แห้ง"""
    rg = np.random.default_rng(seed)
    e = 1e-3

    def fr(s, x):
        p = np.asarray(P(s, x), float)
        du = np.asarray(P(min(s + e, 1.0), x), float) - np.asarray(P(max(s - e, 0.0), x), float)
        dv = np.asarray(P(s, x + 0.004), float) - np.asarray(P(s, x - 0.004), float)
        return p, A_unit(np.cross(du, dv))

    V, F, fs = [], [], []

    def pt(s, x, up):
        p, N = fr(min(s, 1.0), x)
        V.append(p + N * up)
        return len(V) - 1

    for sd in (-1, 1):
        for i in range(n):
            a, b = s0 + (1 - s0) * i / n, s0 + (1 - s0) * (i + 1) / n
            if rg.random() < miss and 0 < i < n - 2:
                continue
            last = i == n - 1
            g = gap * rg.uniform(0.5, 1.4) / n
            sl = slant * (0.6 + 0.8 * a)
            ea, eb = min(a + sl + g * 0.35, 0.995), min(b + sl - g * 0.65, 0.999)
            wa, wb = W(ea) * rg.uniform(0.90, 1.02), W(eb) * rg.uniform(0.94, 1.10)
            if last:
                eb, wb = 1.0, 0.0
            col = dry if n - i <= ends else None
            ring = [(a, 0.0, h), (b if not last else 0.97, 0.0, h * (0.4 if last else 1))]
            if edge is None or a < ef:
                poly = [ring + [(eb + (0.30 * g if not last else 0), wb, 0.003), (ea, wa, 0.003)]]
                cols = [None]
            else:
                k = 0.76
                m1, m0 = (b + (eb - b) * k, wb * k, h * 0.5), (a + (ea - a) * k, wa * k, h * 0.5)
                poly = [ring + [m1, m0], [m0, m1, (eb + (0.30 * g if not last else 0), wb, 0.003), (ea, wa, 0.003)]]
                cols = [None, edge]
            for q, c in zip(poly, cols):
                for front in (1, -1):
                    ids = [pt(s, x * sd, u * front) for s, x, u in q]
                    if last:
                        ids = ids if len({tuple(np.round(V[t], 5)) for t in ids}) == 4 else ids[:3]
                    F.append(tuple(ids) if (sd > 0) == (front > 0) else tuple(ids[::-1]))
                    fs.append(c if c is not None else col if col is not None else slots[0 if front > 0 else 1])
    if rib is not None:                                # ก้านกลางนูนสองด้าน
        for front in (1, -1):
            o = len(V)
            m = max(3, n // 2 + 1)
            for i in range(m + 1):
                s = s0 + (0.985 - s0) * i / m
                r = ribw * (1 - 0.75 * i / m)
                for x, u in ((-r, h * 0.7), (0, h + r * 1.1), (r, h * 0.7)):
                    pt(s, x, u * front)
            for i in range(m):
                for k in (0, 1):
                    f = (o + i * 3 + k, o + i * 3 + k + 1, o + i * 3 + 4 + k, o + i * 3 + 3 + k)
                    F.append(f[::-1] if front > 0 else f)
                    fs.append(rib)
    return S.Chunk(V, F, slots[0], None, 24, fslot=fs)


def width(Wm, a=0.22, b=0.55, p=0.75, w0=0.25):
    return lambda s: Wm * ((w0 + (1 - w0) * (min(s, a) / a) ** 0.7) if s < a else 1.0 if s < b else max(0.0, (1 - s) / (1 - b)) ** p)


def along(pts, up=(0, 0, 1), fold=0.30, n=24, roll=0.0):
    """ผิวใบตามเส้นโค้ง พับสันกลาง"""
    C = S.catmull(pts, n + 1)
    T = A_unit(np.gradient(C, axis=0))
    Sd = A_unit(np.cross(T, np.asarray(up, float)))
    N = np.cross(Sd, T)
    if roll:
        a = math.radians(roll)
        Sd, N = Sd * math.cos(a) + N * math.sin(a), N * math.cos(a) - Sd * math.sin(a)

    def P(s, x):
        k = min(max(s, 0), 1) * n
        i = min(int(k), n - 1)
        f = k - i
        c, sd, nn = C[i] * (1 - f) + C[i + 1] * f, Sd[i] * (1 - f) + Sd[i + 1] * f, N[i] * (1 - f) + N[i + 1] * f
        return c + sd * x - nn * abs(x) * fold

    return P


# ================================================================ พัดใบมีด
FANA = (28, 17, 6, -6, -17, -28)
FANL = (1.22, 1.44, 1.58, 1.60, 1.46, 1.20)
ROW = [(0.02, 0.022, 0.022), (0.30, 0.080, 0.072), (0.54, 0.146, 0.124), (0.75, 0.196, 0.160), (0.89, 0.140, 0.094), (1.0, 0.0, 0.0)]


def blade(L, a, lay):
    """ใบมีดใบตองหนึ่งซี่: ด้านนำ (+GRD) เรียบคมมีเส้นคมเรือง ด้านตามฉีกเป็นหยัก สันกลางเรือง ปลายปาดเฉียง"""
    r = math.radians(a)
    d, sd = FO * math.cos(r) + GRD * math.sin(r), GRD * math.cos(r) - FO * math.sin(r)
    V, F, fs = [], [], []

    def pt(s, x, up):
        tip = 0.030 * smooth(0.75, 1.0, s)
        V.append(WR + d * L * s + sd * (x + tip) + PN * (lay * (0.35 + 0.65 * s) + 0.066 * (L * s) ** 2 - 0.02 * abs(x) + up))
        return len(V) - 1

    for f in (1, -1):
        q = lambda ids, sl: (F.append(tuple(ids) if f > 0 else tuple(ids[::-1])), fs.append(sl))
        row = []
        for i, (s, w, v) in enumerate(ROW):
            h = 0.007 * (1 - s) * f + 0.0016 * f
            g = 0.0100 * (1 - 0.6 * s)
            last = i == len(ROW) - 1
            bd = 0.042 * smooth(0.15, 0.6, s)
            row.append([pt(s, -g, h + 0.004 * f), pt(s, g, h + 0.004 * f), pt(s, max(w - bd, g), h * 0.45), pt(s, w, 0.0012 * f), pt(s - 0.030 * (i not in (0, 5)), -v, 0.0012 * f), pt(s + 0.012, -v * (0.88 if i in (2, 3) else 0.97), 0.0012 * f)] if not last else [pt(1.0, 0, 0.0012 * f)] * 6)
        for i in range(len(ROW) - 1):
            A0, B0 = row[i], row[i + 1]
            tri = i == len(ROW) - 2
            q([A0[0], A0[1], B0[1]] + ([] if tri else [B0[0]]), 24)
            q([A0[1], A0[2], B0[2]] + ([] if tri else [B0[1]]), 20)
            q([A0[2], A0[3], B0[3]] + ([] if tri else [B0[2]]), 24 if i >= 2 else 23)
            q([A0[5], A0[0], B0[0]] + ([] if tri else [B0[4]]), 20)
    ch = S.Chunk(V, F, 20, None, 24, fslot=fs)
    if float(np.cross(ch.v[F[1][1]] - ch.v[F[1][0]], ch.v[F[1][2]] - ch.v[F[1][0]]) @ PN) < 0:
        ch.f = [g[::-1] for g in ch.f]
    return ch


def fan(add):
    for i, (a, L) in enumerate(zip(FANA, FANL)):
        k = a / 28
        w = {"fnB.L": 1 - abs(k), ("fnA.L" if k > 0 else "fnC.L"): abs(k)}
        add("fan", blade(L, a, (i - 2.5) * 0.024), bone=w, mir=True)
    # กาบใบหุ้มข้อมือ + เชือกกล้วย
    for k, (t, a, L) in enumerate(((0.52, 0, 0.42), (0.60, 125, 0.38), (0.66, 245, 0.34))):
        ax = A_unit(WR - EL)
        u = GRD * math.cos(math.radians(a)) + PN * math.sin(math.radians(a))
        c0 = EL + (WR - EL) * t

        def P(s, x, c0=c0, u=u, ax=ax, L=L):
            v = np.cross(ax, u)
            r = 0.060 + 0.055 * s ** 1.6
            return c0 + ax * L * s + (u * math.cos(x / 0.07) - v * math.sin(x / 0.07)) * r

        add("cuff", torn(P, width(0.105, 0.25, 0.5, 0.9, 0.7), 4, (1, 0), 26, gap=0.25, slant=0.10, h=0.010, seed=60 + k, ribw=0.008), bone="forearm.L", mir=True)
    for t in (0.50, 0.56):
        add("cuff", S.lathe([(0.052, -0.020), (0.068, 0.0), (0.052, 0.020)], 8, 9, tuple(EL + (WR - EL) * t), axis=tuple(WR - EL)), bone="forearm.L", mir=True)


# ================================================================ ลำตัว
def body(m, add):
    s = S.Sculpt(4, voxel=0.020, adapt=0.35, wsoft=0.035)
    s.add(S.ell((0, 0.012, 3.135), (0.205, 0.105, 0.135)), 0.05, "chest")
    s.add(S.cone((0.03, 0.02, 3.315), SH + (0, 0, 0.004), 0.070, 0.062), 0.05, "chest", mir=True)
    s.add(S.cone((0, 0.022, 3.28), (0, -0.004, 3.68), 0.066, 0.060), 0.05, "neck")
    s.add(S.ball(tuple(SH), 0.080), 0.04, "upperarm.L", mir=True)
    s.add(S.cone(SH, EL, 0.066, 0.050), 0.03, "upperarm.L", mir=True)
    s.add(S.cone(EL, WR, 0.050, 0.036), 0.02, "forearm.L", mir=True)
    m.sculpt(s, tris=760)
    sk = Skin(s, m.chunks[-1])
    ch, fs = m.chunks[-1], []
    for f in ch.f:                                     # ผิวซีดกลายเป็นกาบเขียวเข้มใต้ข้อศอก รอยต่อเป็นหยัก
        c = np.mean([ch.v[k] for k in f], 0)
        c[0] = abs(c[0])
        u = float((c - EL) @ (WR - EL)) / float((WR - EL) @ (WR - EL))
        a = math.atan2(float((c - EL) @ PN), float((c - EL) @ GRD))
        fs.append(2 if u > 0.10 + 0.20 * math.cos(2 * a + 0.6) and c[0] > 0.6 else 4)
    ch.fslot = fs
    b = S.Sculpt(0, voxel=0.020, adapt=0.35, wsoft=0.05)
    b.add(S.ell((0, 0.010, 3.03), (0.212, 0.128, 0.185)), 0.05, "chest")
    b.add(S.ell((0.088, -0.080, 3.055), (0.092, 0.075, 0.090)), 0.035, "chest", mir=True)
    b.add(S.ell((0, 0.018, 2.72), (0.138, 0.110, 0.230)), 0.08, "spine")
    b.add(S.ell((0, 0.020, 2.45), (0.215, 0.170, 0.170)), 0.07, "hips")
    b.cut(S.halfspace((0, 0, 3.135), (0, 0.35, -1)), 0.01)
    m.sculpt(b, tris=420)
    sb = Skin(b, m.chunks[-1])
    # กลีบใบตองพับซ้อนเป็นเกล็ดบนตัวเสื้อ
    for row, (z, n, L, w, sl) in enumerate(((3.115, 11, 0.215, 0.068, 1), (2.985, 11, 0.215, 0.064, 0), (2.855, 10, 0.205, 0.058, 1), (2.740, 9, 0.200, 0.054, 0))):
        for i in range(n):
            a = TAU * (i + 0.5 * (row % 2)) / n - math.pi / 2
            u = V3(math.cos(a), math.sin(a), 0)
            z1 = z + 0.030 * math.cos(2 * (a + math.pi / 2))
            top, n0 = sb.ray(V3(0, 0.015, z1), u)
            bot, n1 = sb.ray(V3(0, 0.015, z1 - L), u)
            sd = A_unit(np.cross(V3(0, 0, 1), u))
            mid = top * 0.55 + bot * 0.45
            q, nq = sb.at(mid)
            V = [top + n0 * 0.004 + (0, 0, 0.01), q + sd * w + nq * 0.008, bot + n1 * 0.030, q - sd * w + nq * 0.008, q + nq * 0.030]
            ch = S.Chunk(V, [(0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], sl, None, 20)
            if float(S._vnormals(ch.v, ch.f)[4] @ nq) < 0:
                ch.f = [f[::-1] for f in ch.f]
            add("petal", skin(ch, body_w))
    # คอเสื้อ: กลีบแหลมชี้ขึ้นรอบอก
    for i in range(13):
        a = math.radians(-90 + (i - 6) * 26.5)
        u = V3(math.cos(a), math.sin(a), 0)
        z1 = 3.105 + 0.045 * abs(math.sin(a)) * (1 if math.sin(a) < 0 else 0.4)
        p, n0 = sb.ray(V3(0, 0.012, z1), u)
        hgt = 0.150 - 0.030 * abs(math.cos(a))
        sd = A_unit(np.cross(V3(0, 0, 1), u))
        tp = p + n0 * 0.050 + (0, 0, hgt)
        V = [p - sd * 0.052 + n0 * 0.004, p + sd * 0.052 + n0 * 0.004, tp, p + n0 * 0.026 + (0, 0, hgt * 0.35)]
        V += [v - n0 * 0.012 for v in V[:3]]
        ch = S.Chunk(V, [(0, 1, 3), (1, 2, 3), (2, 0, 3), (4, 6, 5)], 1, None, 20, fslot=[1, 1, 1, 0])
        if float(S._vnormals(ch.v, ch.f)[3] @ n0) < 0:
            ch.f = [f[::-1] for f in ch.f]
        add("petal", ch, bone="chest")
    # เส้นใยใบไม้เรืองลามจากเสื้อขึ้นคอไปหาซีกหน้าที่ถูกปิด
    for pts, w in (([(-0.10, -0.12, 3.17), (-0.085, -0.10, 3.29), (-0.055, -0.07, 3.40), (-0.052, -0.07, 3.58)], 0.007), ([(-0.17, -0.10, 3.20), (-0.18, -0.06, 3.30), (-0.25, -0.05, 3.33), (-0.34, -0.03, 3.33)], 0.007), ([(-0.085, -0.10, 3.29), (-0.02, -0.10, 3.33), (0.03, -0.08, 3.38)], 0.005), ([(-0.34, -0.04, 3.32), (-0.45, -0.03, 3.22), (-0.56, -0.02, 3.10)], 0.006), ([(-0.18, -0.06, 3.30), (-0.13, -0.05, 3.37), (-0.09, -0.03, 3.44)], 0.005)):
        add("vein", sk.stripe(pts, w, 24, n=5, off=0.005, peak=0.25))
    return sk, sb


def dress(m, add):
    # ชั้นในทึบ ชายหยัก
    n = 28
    rg = np.random.default_rng(4)
    zs = [2.62, 2.44, 2.10, 1.62, 1.12, 0.62, 0.16]
    tv = rg.uniform(-0.02, 0.16, n)
    V, F = [], []
    for inn in (0, 1):
        for z in zs:
            for i in range(n):
                zz = z + (tv[i] * (1 if i % 2 else -0.4) if z == zs[-1] else 0)
                V.append(bell(360 * i / n, max(zz, 0.03), -0.045 - 0.014 * inn + 0.022 * (i % 2) * smooth(2.4, 1.2, z)))
    k = len(zs)
    for j in range(k - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            F.append((a + n, b + n, b, a))
            F.append((k * n + a, k * n + b, k * n + b + n, k * n + a + n))
    ch = S.Chunk(V, F, 2, None, 60)
    if float(S._vnormals(ch.v, ch.f)[2 * n] @ (ch.v[2 * n] - np.array([0, 0.05, ch.v[2 * n][2]]))) < 0:
        ch.f = [f[::-1] for f in ch.f]
    add("under", tint(skin(ch, body_w), lambda p: 0.55 + 0.45 * smooth(0.2, 1.6, p[2])))

    def hang(th, z0, z1, wm, n_, out, flare, seed, slots, rib=26, bend=0.0, ends=0, **kw):
        def P(s, x):
            z = z0 + (z1 - z0) * s
            p0 = bell(th + bend * s * s, max(z, 0.02), out + flare * s ** 3)
            rad = math.hypot(p0[0], p0[1] - 0.05)
            return bell(th + bend * s * s + math.degrees(x / max(rad, 0.12)), max(z, 0.02), out + flare * s ** 3 - 0.16 * abs(x))

        ch = torn(P, width(wm, 0.20, 0.62, 0.75, 0.30), n_, slots, rib, h=0.013, seed=seed, ends=ends, **kw)
        add("leaf", tint(skin(ch, body_w), lambda p: 0.72 + 0.28 * smooth(0.0, 1.4, p[2])))

    # ใบยาวลากพื้น 11 ใบ  ใบกลางสั้นกว่าสลับสี  ใบสั้นคลุมสะโพก
    for i in range(11):
        th = 270 + 360 * i / 11 + 16
        back = 0.5 + 0.5 * math.sin(math.radians(th))
        hang(th, 2.46, 0.16 - 0.14 * back, 0.200 + 0.045 * back, 13, 0.020, 0.10, 100 + i, (0, 1), bend=6 * (-1) ** i, ribw=0.013, gap=0.42, edge=23, ef=0.70)
    for i in range(9):
        th = 270 + 360 * i / 9
        hang(th, 2.52, 1.02 - 0.26 * (i % 2), 0.150, 9, 0.060, 0.15, 200 + i, (1, 0), bend=-5 * (-1) ** i, ribw=0.011, gap=0.40, edge=23, ef=0.60)
    for i in range(8):
        th = 270 + 360 * (i + 0.5) / 8
        hang(th, 2.60, 1.86 - 0.12 * (i % 2), 0.115, 6, 0.085, 0.17, 300 + i, (20, 1), ribw=0.010, gap=0.34)
    # เชือกกล้วยคาดเอว ปมและชายเชือก
    for z, d in ((2.640, 0.016), (2.600, 0.022), (2.560, 0.024)):
        c = bell(0, z)
        ring = [bell(a, z + 0.012 * math.sin(math.radians(a * 2)), d + 0.055) for a in np.arange(16) * 22.5]
        add("rope", skin(S.pipe([tuple(p) for p in ring] + [tuple(ring[0])], 0.022, 8, 5, 17, cap=False), body_w))
    fy = float(bell(270, 2.60, 0.10)[1])
    add("rope", S.ell_chunk((0.03, fy, 2.60), 0.050, 8) if hasattr(S, "ell_chunk") else S.lathe([(0.0, -0.045), (0.046, -0.020), (0.046, 0.020), (0.0, 0.045)], 8, 8, (0.03, fy, 2.60), axis=(1, 0, 0.3)), bone={"hips": 0.6, "spine": 0.4})
    for dx, L_, kx in ((-0.02, 0.62, -0.05), (0.05, 0.86, 0.03), (0.08, 0.50, 0.11)):
        pts = [(0.03 + dx * 0.4, fy - 0.01, 2.58)] + [tuple(bell(270 + math.degrees((kx + 0.02 * t) / 0.35), 2.58 - L_ * t, 0.125 + 0.03 * t)) for t in (0.35, 0.7, 1.0)]
        add("rope", skin(S.pipe(pts, [0.016, 0.014, 0.013, 0.022], 8, 4, 7), body_w))


def sleeves(add):
    """ใบตองพาดหัวไหล่ข้างละสองใบ"""
    for i, (d, L, w) in enumerate((((0.66, -0.40, -0.06), 0.50, 0.125), ((0.70, 0.34, -0.02), 0.52, 0.125), ((0.80, -0.02, -0.34), 0.60, 0.120))):
        d = A_unit(V3(*d))
        o = SH + V3(-0.085, 0.0, 0.070 + 0.012 * (i < 2))
        P = along([o, o + d * L * 0.40 + (0, 0, 0.040), o + d * L * 0.75 + (0, 0, -0.02), o + d * L + (0, 0, -0.17)], fold=0.42)
        add("sleeve", torn(P, width(w, 0.25, 0.5, 0.8, 0.35), 5, (1, (20, 20, 0)[i]), 26, gap=0.30, slant=0.09, h=0.010, seed=80 + i, ribw=0.009), bone={"shoulder.L": 0.45, "upperarm.L": 0.55}, mir=True)


def garland(add):
    """มาลัยคล้องคอแห้งกรังมาร้อยปี ชายสองข้างห้อยพู่"""
    for sx in (1, -1):
        zb = 2.36 if sx > 0 else 2.50
        pts = [(0.0, 0.115, 3.405), (0.105 * sx, 0.085, 3.385), (0.150 * sx, -0.030, 3.330), (0.128 * sx, -0.128, 3.180), (0.108 * sx, -0.185, 3.030), (0.098 * sx, -0.168, 2.800), (0.092 * sx, -0.205, zb)]
        n = 19
        ch = S.pipe(pts, [0.027 if i % 2 else 0.036 for i in range(n)], 8, 6, n)
        z = lambda f: np.mean([ch.v[k] for k in f], 0)
        P_ = S.catmull(pts, 200)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))] / np.linalg.norm(np.diff(P_, axis=0), axis=1).sum()
        t = [L[np.argmin(((P_ - z(f)) ** 2).sum(1))] for f in ch.f]
        ch.fslot = [9 if int(q * (n - 1) + 0.01) % 6 in (4, 5) else 4 if int(q * (n - 1) + 0.01) % 6 in (1, 2) else 8 for q in t]
        add("garland", skin(ch, body_w))
        for k in range(3):
            a = TAU * k / 3 + 0.4
            q = V3(0.092 * sx, -0.205, zb)
            add("garland", skin(tuft(q + (0.020 * math.cos(a), 0.020 * math.sin(a), 0.01), (0.10 * math.cos(a), 0.10 * math.sin(a), -1), 0.20, 0.030, (0, 0, 0), 9 if k else 8, 4, n=2, flat=0.7), body_w))


def crown(add):
    for i in range(5):
        P = along(crown_pts(i), up=(0, 1, 0.0) if abs(CROWN[i][0]) > 20 else (0, 1, 0), fold=0.34, roll=0)
        ch = torn(P, width(0.27 - 0.03 * (i in (0, 4)), 0.24, 0.55, 0.70, 0.12), 13, (0, 1), 26, gap=0.45, slant=0.05, h=0.013, seed=400 + i, ribw=0.022, ends=(2, 1, 0, 1, 2)[i], miss=0.04)
        C = np.array(S.catmull(crown_pts(i), 25))
        t = np.array([np.argmin(((C - v) ** 2).sum(1)) / 24 for v in ch.v])
        ch.w = S._chain_weights(t, [f"cw{i}1", f"cw{i}2"])
        add("crown", ch)


# ================================================================ ใบหน้า ผม
FZ, FS = 3.765, 2.22
PZ = [-0.1040, -0.1000, -0.0930, -0.0830, -0.0690, -0.0520, -0.0330, -0.0110, 0.0130, 0.0370, 0.0620, 0.0850, 0.1030, 0.1130]
PA = [0.0035, 0.0150, 0.0240, 0.0340, 0.0445, 0.0535, 0.0600, 0.0648, 0.0690, 0.0720, 0.0708, 0.0610, 0.0410, 0.0040]
PF = [-0.0700, -0.0805, -0.0845, -0.0855, -0.0850, -0.0856, -0.0855, -0.0838, -0.0860, -0.0860, -0.0790, -0.0610, -0.0370, 0.0060]
PC = [-0.0640, -0.0620, -0.0560, -0.0460, -0.0330, -0.0170, 0.0000, 0.0100, 0.0140, 0.0140, 0.0140, 0.0140, 0.0140, 0.0140]
PB = [-0.0560, -0.0460, -0.0300, -0.0120, 0.0060, 0.0260, 0.0560, 0.0850, 0.1020, 0.1090, 0.1040, 0.0850, 0.0570, 0.0200]


def skull(grow=0.0):
    """ก้อนหัวจากเส้นกรอบหน้า (กว้าง/หน้า/กลาง/หลัง ต่อระดับความสูง) หน่วยหัวคนจริง ขยาย FS เท่า"""
    zs = np.array(PZ)
    zz = np.linspace(zs[0], zs[-1], 120)

    def sm(v):
        q = np.interp(zz, zs, v)
        for _ in range(16):
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        return q

    A_, F_, C_, B_ = sm(PA), sm(PF), sm(PC), sm(PB)

    def fn(Q):
        x, y, z = Q[..., 0] / FS, Q[..., 1] / FS, (Q[..., 2] - FZ) / FS
        zc = np.clip(z, zz[0], zz[-1])
        a, c = np.interp(zc, zz, A_) + grow, np.interp(zc, zz, C_)
        f, b = c - np.interp(zc, zz, F_) + grow, np.interp(zc, zz, B_) - c + grow
        dy = y - c
        ry = np.where(dy < 0, f, b)
        rho = (np.abs(x / a) ** 2.1 + np.abs(dy / ry) ** 2.1) ** (1 / 2.1)
        rad = np.sqrt(x ** 2 + dy ** 2)
        rl = np.where(rho > 1e-5, rad / np.maximum(rho, 1e-5), np.minimum(a, ry))
        d = (rho - 1) * np.maximum(rl, 0.004) * 0.86
        dz = np.maximum(zz[0] - z, z - zz[-1]) - grow
        return (np.where(dz > 0, np.sqrt(np.maximum(d, 0) ** 2 + np.maximum(dz, 0) ** 2), np.maximum(d, dz)) * FS).astype(np.float32)

    g = (grow + 0.008) * FS
    return S.Prim(fn, np.array([-0.08 * FS - g, -0.095 * FS - g, FZ - 0.106 * FS - g], np.float32), np.array([0.08 * FS + g, 0.12 * FS + g, FZ + 0.117 * FS + g], np.float32))


def head(m, add):
    f = S.Sculpt(4, voxel=0.0125, adapt=0.25)
    f.add(skull(), 0.01, "head")
    U = lambda x, y, z: (x * FS, y * FS, FZ + z * FS)
    f.add(S.cone(U(0, -0.082, -0.012), U(0, -0.0985, -0.0385), 0.0055 * FS, 0.0068 * FS), 0.012, "head")               # จมูก
    f.add(S.ell(U(0, -0.080, -0.0640), (0.017 * FS, 0.010 * FS, 0.0085 * FS)), 0.014, "head")                          # ปาก
    f.cut(S.ell(U(0.0335, -0.0935, -0.0035), (0.0185 * FS, 0.0095 * FS, 0.0115 * FS)), 0.016, mir=True)                # เบ้าตา
    m.sculpt(f, tris=620)
    sk = Skin(f, m.chunks[-1])

    def dec(pts, slot, off=0.004, bone="head"):
        V = []
        for x, z in pts:
            q, n = sk.ray(V3(x * FS, -1.0, FZ + z * FS), V3(0, 1, 0))
            V.append(q + (0, -off, 0))
        ch = S.Chunk(V, [tuple(range(len(V)))], slot, None, 40)
        a = sum(p[0] * r[1] - r[0] * p[1] for p, r in zip(pts, pts[1:] + pts[:1]))
        if a < 0:
            ch.f = [g[::-1] for g in ch.f]
        add("face", ch, bone=bone)

    ex, ez = 0.0335, -0.0035
    E = lambda q: [(ex + x, ez + z) for x, z in q]
    dec(E([(-0.0185, -0.0050), (-0.0090, -0.0115), (0.0040, -0.0125), (0.0150, -0.0060), (0.0215, 0.0035), (0.0110, 0.0085), (-0.0010, 0.0095), (-0.0120, 0.0040)]), 7, 0.004)
    dec(E([(-0.0085, -0.0070), (-0.0010, -0.0108), (0.0075, -0.0080), (0.0105, 0.0010), (0.0070, 0.0072), (-0.0010, 0.0080), (-0.0075, 0.0035)]), 24, 0.008)
    dec(E([(-0.0020, -0.0050), (0.0020, -0.0062), (0.0055, -0.0030), (0.0050, 0.0030), (0.0010, 0.0045), (-0.0025, 0.0010)]), 25, 0.011)
    # ขนตาบนหนาตวัดปลาย ขนตาล่าง คิ้วเศร้า
    dec(E([(-0.0195, -0.0060), (-0.0125, 0.0045), (-0.0010, 0.0105), (0.0115, 0.0092), (0.0290, 0.0085), (0.0170, 0.0125), (0.0010, 0.0145), (-0.0140, 0.0080)]), 7, 0.013)
    dec(E([(-0.0130, 0.0240), (0.0010, 0.0262), (0.0180, 0.0215), (0.0270, 0.0145), (0.0175, 0.0235), (0.0010, 0.0295), (-0.0135, 0.0275)]), 5, 0.006)
    # น้ำตาเรือง
    dec([(0.0365, -0.0170), (0.0385, -0.0165), (0.0372, -0.0440), (0.0400, -0.0530), (0.0372, -0.0590), (0.0345, -0.0530), (0.0358, -0.0440)], 24, 0.007)
    # ปาก
    dec([(-0.0135, -0.0632), (-0.0045, -0.0662), (0.0, -0.0655), (0.0045, -0.0662), (0.0135, -0.0632), (0.0050, -0.0588), (0.0, -0.0602), (-0.0050, -0.0588)], 6, 0.005)
    dec([(-0.0110, -0.0640), (0.0, -0.0668), (0.0110, -0.0640), (0.0055, -0.0722), (-0.0055, -0.0722)], 9, 0.004)

    # ใบไม้ปิดซีกขวา (ซ้ายของผู้มอง): สองใบซ้อนกวาดจากไรผมลงคาง แนบโค้งหน้า มีรอยฉีกเดียวให้ตาอีกข้างส่องลอด
    def fy(x, z):
        z = min(max(z, PZ[1]), PZ[-2])
        a, c, f_ = (float(np.interp(z, PZ, k)) for k in (PA, PC, PF))
        return c - (c - f_) * (1 - min(abs(x) / a, 0.97) ** 2.1) ** (1 / 2.1)

    def cover(p0, p1, p2, w, n, seed, off, slots, **kw):
        C = S.catmull([(p0[0], 0, p0[1]), (p1[0], 0, p1[1]), (p2[0], 0, p2[1])], 17)[:, [0, 2]]

        def P(s, x):
            k = min(max(s, 0), 1) * 16
            i = min(int(k), 15)
            c = C[i] + (C[i + 1] - C[i]) * (k - i)
            t = A_unit(C[i + 1] - C[i])
            q = c + np.array([-t[1], t[0]]) * x / FS
            return V3(q[0] * FS, fy(q[0], q[1]) * FS - off - 0.045 * math.sin(math.pi * min(1, s * 1.05)) + 0.10 * abs(x), FZ + q[1] * FS)

        add("mask", torn(P, width(w, 0.22, 0.58, 0.8, 0.42), n, slots, seed=seed, h=0.007, **kw), bone="head")
        return P

    cover((-0.044, 0.078), (-0.066, 0.000), (-0.060, -0.128), 0.078, 7, 72, 0.012, (0, 1), rib=26, ribw=0.007, gap=0.34, slant=0.08)
    cover((-0.004, 0.108), (-0.034, 0.020), (-0.020, -0.106), 0.092, 8, 71, 0.030, (20, 1), rib=24, ribw=0.0055, gap=0.24, slant=0.08)
    V = []
    for x, z in ((-0.0125, -0.0085), (-0.0270, 0.0010), (-0.0360, 0.0030), (-0.0560, 0.0075), (-0.0400, -0.0060), (-0.0260, -0.0100)):
        V.append(V3(x * FS, fy(x, z) * FS - 0.094, FZ + z * FS))
    ch = S.Chunk(V, [tuple(range(6))], 24, None, 30)
    if np.cross(ch.v[1] - ch.v[0], ch.v[2] - ch.v[0])[1] > 0:
        ch.f = [g[::-1] for g in ch.f]
    add("mask", ch, bone="head")

    # ---- ผม
    h = S.Sculpt(5, voxel=0.019, adapt=0.3)
    h.add(skull(0.0085), 0.01, "head")
    h.add(S.ell(U(0, 0.030, 0.045), (0.082 * FS, 0.090 * FS, 0.082 * FS)), 0.04, "head")
    h.cut(S.ell(U(0.0, -0.105, -0.035), (0.066 * FS, 0.075 * FS, 0.105 * FS)), 0.012)
    h.cut(S.ell(U(0.0, -0.085, 0.045), (0.030 * FS, 0.045 * FS, 0.040 * FS)), 0.02)
    h.cut(S.halfspace(U(0, 0, -0.070), (0, 0, 1)), 0.02)
    m.sculpt(h, tris=420, field=False)
    lock = lambda pts, w, t, bones, slot=5, side=(1, 0, 0), n=9, taper=(0.7, 1.0, 0.95, 0.7, 0.08): add("hair", S.ribbon_(pts, w, t, slot, side, n, taper, bones) if hasattr(S, "ribbon_") else ribbon(pts, w, t, slot, side, n, taper, bones))
    # ปอยหน้าสองข้างยาวถึงเอว
    for sx, k in ((1, "L"), (-1, "R")):
        for j, (x0, x1, zend, w) in enumerate(((0.052, 0.074, 2.62, 0.110), (0.066, 0.094, 2.95, 0.090))):
            pts = [U(0.018 * sx, -0.060 + 0.02 * j, 0.108), U(x0 * sx, -0.074 + 0.030 * j, 0.060), U((x1 + 0.004) * sx, -0.050 + 0.034 * j, -0.010), U(x1 * sx, -0.045 + 0.030 * j, -0.110), (x1 * FS * sx * 1.10, -0.150 + 0.05 * j, 3.25), (x1 * FS * sx * 1.12, -0.170 + 0.06 * j, zend)]
            lock(pts, w, 0.040, ["head", "head", "lk" + k, "lk" + k, "lk" + k], 5 if j == 0 else 10, (0.6 * sx, -1.0, 0) if j else (1, -0.5 * sx, 0), 10, (0.35, 0.8, 1.0, 1.0, 0.8, 0.10))
    # ม่านผมหลังยาวถึงเข่า
    for i in range(9):
        t = (i - 4) / 4
        k = "hL" if t > 0 else "hR"
        zend = 1.72 + 0.42 * abs(t) + 0.13 * (i % 2)
        y0 = 0.225 - 0.10 * t * t
        pts = [U(0.060 * t, 0.085 - 0.035 * abs(t), 0.075), (0.190 * t, y0 + 0.01, 3.86), (0.215 * t, y0 + 0.035, 3.40), (0.250 * t, y0 + 0.045, 2.85), (0.265 * t, y0 + 0.085, 2.35), (0.240 * t, y0 + 0.140, zend)]
        bs = ["head", k + "1", k + "1", k + "2", k + "2", k + "3", k + "3"]
        c = ribbon(pts, 0.150, 0.050, 5 if i % 2 == 0 else 10, (1, -0.45 * t, 0), 11, (0.5, 0.95, 1.0, 1.0, 0.85, 0.06))
        r = np.linspace(0, 1, 11)
        tt = np.repeat(r, 4)[:len(c.v)]
        c.w = S._chain_weights(tt, bs)
        if abs(t) < 0.3:                               # กลางหลังเฉลี่ยสองโซ่
            o = {}
            for b_, a_ in c.w.items():
                for q_, w_ in (((b_, 1.0),) if b_ == "head" else ((b_.replace("hR", "hL"), 0.5 + 0.5 * t * 3.3), (b_.replace("hL", "hR"), 0.5 - 0.5 * t * 3.3))):
                    o[q_] = o.get(q_, 0) + a_ * w_
            c.w = o
        add("hair", c)
    # หัวปลีห้อยข้างหูซ้าย กาบเปิดหนึ่งกลีบเห็นดอกเรือง
    at = V3(*U(0.080, 0.012, 0.030))
    ax = A_unit(V3(0.32, -0.10, -1))
    add("bud", S.lathe([(0.0, -0.030), (0.030, -0.020), (0.066, 0.045), (0.082, 0.125), (0.070, 0.215), (0.036, 0.300), (0.0, 0.365)], 6, 9, tuple(at), axis=tuple(ax), angle=50, notch=lambda t: 1 + 0.05 * math.cos(3 * t)), bone="head")
    R = S.basis_from_dir(ax, (0, 1, 0))
    for a, L, op in ((-100, 0.30, 0.55), (20, 0.24, 0.30), (150, 0.24, 0.26)):
        r = math.radians(a)
        u = R @ V3(math.cos(r), math.sin(r), 0)
        v = np.cross(ax, u)

        def P(s, x, u=u, v=v, L=L, op=op):
            out = 0.070 + op * L * s ** 1.4 + 0.02 * math.sin(math.pi * s)
            return at + ax * (0.02 + L * s * (1 - 0.35 * op)) + u * out - v * x - u * abs(x) * 0.55

        W = lambda s: 0.080 * math.sin(math.pi * min(1, 0.18 + 0.82 * s)) ** 0.7 if s < 1 else 0.0
        add("bud", torn(P, W, 3, (6, 9), None, gap=0.02, slant=0.0, h=0.007, seed=5), bone="head")
    u = R @ V3(math.cos(math.radians(-100)), math.sin(math.radians(-100)), 0)
    v = np.cross(ax, u)
    for i in range(5):
        p = at + ax * (0.075 + 0.018 * abs(i - 2)) + u * 0.082 + v * (i - 2) * 0.026
        add("bud", tuft(p, ax * 0.8 + u * 0.75, 0.075, 0.012, (0, 0, 0), 25, 24, up=u, n=1, flat=1.0), bone="head")
    for a in (-70, 60, 180):                           # ใบเล็กรองขั้วปลี
        r = math.radians(a)
        d = A_unit(R @ V3(math.cos(r), math.sin(r), 0) * 0.9 - ax * 0.35)
        add("bud", torn(along([at - ax * 0.01, at + d * 0.10 - ax * 0.02, at + d * 0.24 + ax * 0.03], up=tuple(-ax), fold=0.3), width(0.050, 0.3, 0.5, 0.8, 0.4), 4, (1, 0), 26, gap=0.2, slant=0.08, h=0.006, seed=9, ribw=0.005), bone="head")
    return sk


def roots(add):
    """ลำต้นเทียมในกระโปรง + รากแผ่บนพื้น (กระดูก prop.roots อยู่กับพื้น ไม่เอนตามตัว)"""
    rg = np.random.default_rng(12)
    st = S.lathe([(0.330, 0.0), (0.225, 0.16), (0.180, 0.70), (0.165, 1.50), (0.150, 2.32)], 8, 9, (0, 0.05, 0.0), fslots=[3, 8, 2, 2], notch=lambda t: 1 + 0.10 * math.cos(3 * t))
    add("stem", skin(st, lambda p: {"prop.roots": 1 - smooth(0.3, 1.8, p[2]), "hips": smooth(0.3, 1.8, p[2])}))
    for i in range(12):
        th = 360 * i / 12 + rg.uniform(-9, 9)
        r0 = bell(th, 0.10, -0.42)
        d = A_unit(V3(math.cos(math.radians(th)), math.sin(math.radians(th)), 0))
        sd = V3(-d[1], d[0], 0) * rg.uniform(-0.18, 0.18)
        L = rg.uniform(0.62, 0.86)
        pts = [tuple(r0 * (1, 1, 0) + (0, 0, 0.17)), tuple(r0 * (1, 1, 0) + d * L * 0.5 + sd * 0.4 + (0, 0, 0.13)), tuple(r0 * (1, 1, 0) + d * L * 0.85 + sd + (0, 0, 0.045)), tuple(r0 * (1, 1, 0) + d * L * 1.15 + sd * 1.8 + (0, 0, -0.02))]
        add("root", S.pipe(pts, [0.056, 0.050, 0.030, 0.006], 3 if i % 3 else 8, 5, 6), bone="prop.roots")


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = Model(NAME, PAL, ao=0.55, ao_scale=2.4)
    cnt = {}

    def add(tag, ch, **kw):
        m.add(ch, **kw)
        cnt[tag] = cnt.get(tag, 0) + M._tri_count(ch.f) * (2 if kw.get("mir") else 1)

    px = S.Sculpt(0, voxel=0.03)
    for a, b in zip(BELL[2:-1], BELL[3:]):
        px.add(S.cone((0, a[3], a[0]), (0, b[3], b[0]), a[2] - 0.07, b[2] - 0.07), 0.05, "hips")
    m.field.append(px)
    body(m, add)
    dress(m, add)
    fan(add)
    sleeves(add)
    garland(add)
    crown(add)
    head(m, add)
    roots(add)
    ob = m.build(rig)
    if os.environ.get("TRIS"):
        print("ชิ้นส่วน", cnt, "รวมงานแข็ง", sum(cnt.values()))
    if ob.data.validate(verbose=False):
        for c in m.chunks:
            fs = [tuple(sorted(f)) for f in c.f]
            bad = [f for f in c.f if len(set(f)) < len(f)]
            if bad or len(set(fs)) < len(fs):
                print("หน้าเสีย", c.slot, len(c.f), bad[:3], c.v.mean(0))
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, META)
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


META = dict(height=4.5, radius=0.8, eye=3.76, walkSpeed=4.4, boss=True, attacks=dict(
    fan=dict(dur=2.07, hit=[1.10], shape="arc", range=4.6, arc=180, lunge=0.9),
    leafstorm=dict(dur=2.17, hit=[1.13], shape="projectile", speed=14, count=5, spread=60, range=18, radius=1.0),
    roots=dict(dur=2.77, hit=[1.17], shape="aoe", range=14, count=9, delay=0.9, radius=2.0),
    lullaby=dict(dur=3.0, hit=[1.53], shape="circle", range=8, radius=8),
    bloom=dict(dur=2.5, hit=[1.23], shape="summon", what="kongkoi", count=3),
    glide=dict(dur=2.43, hit=[1.03], shape="charge", range=13, width=2.6, time=0.6)))


class Flare(Sway):
    """Sway ที่รูปพักเปลี่ยนได้ตามช่องท่าทาง: flare = (ชื่อช่อง, [ทิศเป้าหมายต่อโซ่], (สัดส่วนต่อข้อ), [ตัวคูณต่อโซ่เมื่อค่าลบ, เมื่อค่าบวก]) หน่วยองศา + = เอนเข้าหาทิศเป้าหมาย
    ใช้ให้กระโปรงบานเหมือนกลีบปลี ใบบนหลังชูชันหรือเหี่ยว ผมชี้ปลิว   แก้ท่าเหมือน Sway ทุกอย่าง (สำเนาจาก commuter.py เพิ่มเวกเตอร์พักต่อเฟรม)"""

    def __init__(self, chains, flare=None, keep=1.0, **kw):
        super().__init__(chains, **kw)
        self.flare, self.keep = flare, keep

    def level(self, D):
        """ผ้า/ผมตามการหันเต็มที่ แต่ตามการเอนของตัวแค่บางส่วน (keep) จึงยังห้อยลงเมื่อตัวก้ม"""
        f = D @ np.array([0.0, -1.0, 0.0])
        if math.hypot(f[0], f[1]) < 1e-3:
            return D
        Y = A.ypr(math.degrees(math.atan2(f[0], -f[1])), 0, 0)
        ax, an = Matrix(D @ Y.T).to_quaternion().to_axis_angle()
        an = an if an <= math.pi else an - 2 * math.pi
        return A._R(np.array(ax), math.degrees(an) * self.keep) @ Y if abs(an) > 1e-4 else Y

    def run(self, act, W, loop, wind, grav, floor, sub=4):
        rg = act.rig
        h0 = np.array([[rg.head(b) for b in c] for c in self.ch])
        rv = np.array([[rg.tail(b) for b in c] for c in self.ch]) - h0
        L = np.linalg.norm(rv, axis=-1, keepdims=True)
        par = [act.parent[c[0]] for c in self.ch]
        nf, nC, nL = len(W), len(self.ch), len(self.ch[0])
        An = np.array([[P[p] + D[p] @ (h0[i, 0] - rg.head(p)) for i, p in enumerate(par)] for D, P in W])
        Dp = np.array([[D[p] for p in par] for D, P in W])
        De = Dp if self.keep >= 1 else np.array([[self.level(d) for d in row] for row in Dp])
        Rv = np.repeat(rv[None], nf, 0)
        if self.flare:
            name, tgt, k, neg = self.flare
            for f in range(nf):
                v = float(np.ravel(act._ch[f].get(name, 0.0))[0])
                if abs(v) < 1e-3:
                    continue
                for i in range(nC):
                    for l in range(nL):
                        ax = np.cross(rv[i, l], np.asarray(tgt[i], float))
                        n = np.linalg.norm(ax)
                        if n > 1e-6:
                            Rv[f, i, l] = A._R(ax / n, v * k[l] * (neg[0 if v < 0 else 1][i] if neg else 1.0)) @ rv[i, l]
        Cp = np.array([[[P[a] + D[a] @ (np.asarray(pa, float) - rg.head(a)), P[b] + D[b] @ (np.asarray(pb, float) - rg.head(b))] for a, pa, b, pb, _ in self.caps] for D, P in W]) if self.caps else None
        rad = [c[4] for c in self.caps]
        dt = 1.0 / A.FPS / sub
        al = np.clip((self.freq * dt) ** 2, 0, 1)
        g = np.array([0, 0, -self.grav * grav]) + 0.0
        wv = A._rfu(wind) * self.wind
        gap = np.linalg.norm(np.roll(h0 + rv, -1, 0) - (h0 + rv), axis=-1, keepdims=True)
        seq = [i % (nf - 1) for i in range((nf - 1) * 5 + 1)] if loop else [0] * 36 + list(range(nf))
        x = np.zeros((nC, nL, 3))
        prev = An[seq[0]]
        for l in range(nL):
            x[:, l] = prev + np.einsum("nij,nj->ni", De[seq[0]], Rv[seq[0]][:, l])
            prev = x[:, l]
        xp = x.copy()
        rec = [x.copy()]
        for a, b in zip(seq[:-1], seq[1:]):
            fl = abs(float(np.abs(Rv[a] - rv).max()) + float(np.abs(Rv[b] - rv).max())) > 1e-4
            for s in range(1, sub + 1):
                t = s / sub
                an, dp = An[a] * (1 - t) + An[b] * t, De[a] * (1 - t) + De[b] * t
                r_ = Rv[a] * (1 - t) + Rv[b] * t
                cp = Cp[a] * (1 - t) + Cp[b] * t if Cp is not None else None
                v = x - xp
                xn = x + v * max(0.0, 1 - self.drag * dt) + (g + self.drag * wv) * dt * dt
                xp, x = x, xn
                prev = an
                for l in range(nL):
                    y = x[:, l]
                    rig_ = np.einsum("nij,nj->ni", dp, r_[:, l])
                    y = y + (prev + rig_ - y) * al[l]
                    if self.limit is not None:
                        t0, d0 = A_unit(rig_), A_unit(y - prev)
                        co = (t0 * d0).sum(1, keepdims=True)
                        sd = A_unit(d0 - t0 * co)
                        y = np.where(co < self.limit, prev + (t0 * self.limit + sd * math.sqrt(1 - self.limit ** 2)) * L[:, l], y)
                    y = prev + (y - prev) * (L[:, l] / np.maximum(np.linalg.norm(y - prev, axis=-1, keepdims=True), 1e-9))
                    if self.link and nC > 1:
                        d = np.roll(y, -1, 0) - y
                        m = np.linalg.norm(d, axis=-1, keepdims=True)
                        c = d * (np.clip(m, gap[:, l] * 0.72, gap[:, l] * (1.30 if not fl else 3.2)) / np.maximum(m, 1e-9) - 1) * 0.5
                        if not self.ring:
                            c[-1] = 0
                        y = y - c + np.roll(c, 1, 0)
                    if cp is not None:
                        for k in range(len(rad)):
                            p0, ab = cp[k, 0], cp[k, 1] - cp[k, 0]
                            for w in (0.5, 1.0):
                                q = prev * (1 - w) + y * w
                                u = np.clip(((q - p0) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)[:, None]
                                d = q - (p0 + ab * u)
                                m = np.linalg.norm(d, axis=-1, keepdims=True)
                                y = y + d / np.maximum(m, 1e-9) * np.maximum(rad[k] - m, 0) / w
                    if floor and self.floor is not None:
                        y = np.concatenate([y[:, :2], np.maximum(y[:, 2:], self.floor)], 1)
                    y = prev + (y - prev) * (L[:, l] / np.maximum(np.linalg.norm(y - prev, axis=-1, keepdims=True), 1e-9))
                    x[:, l] = y
                    prev = y
            rec.append(x.copy())
        rec = rec[-nf:]
        if loop:
            rec[-1] = rec[0]
        out = []
        for f in range(nf):
            o = {}
            for i, c in enumerate(self.ch):
                D, q = Dp[f, i], An[f, i]
                for l, b in enumerate(c):
                    Dn = A._align(A._n(D @ rv[i, l]), A._n(rec[f][i, l] - q)) @ D
                    o[b] = (D, Dn)
                    D, q = Dn, rec[f][i, l]
            out.append(o)
        return out


class Torso(A.Humanoid):
    """ตัวแก้ท่าเฉพาะครึ่งบน (ไม่มีขา)"""

    def solve(self, c, fk=None):
        rg, s = self.rig, self.scale
        D, P = {}, {}
        hips0 = rg.head("hips")
        hp = hips0 + A._rfu(c["hip"]) * s
        Dh = A.ypr(*c["hrot"])
        D["root"], P["root"] = np.eye(3), rg.head("root")
        D["hips"], P["hips"] = Dh, hp
        half = A.ypr(*[x * 0.5 for x in c["chest"]])

        def child(n, par, Dn):
            P[n] = P[par] + D[par] @ (rg.head(n) - rg.head(par))
            D[n] = Dn

        child("spine", "hips", Dh @ half)
        child("chest", "spine", D["spine"] @ half)
        child("neck", "chest", D["chest"] @ A.ypr(*[x * 0.4 for x in c["head"]]))
        child("head", "neck", D["neck"] @ A.ypr(*[x * 0.6 for x in c["head"]]))
        Dc = D["chest"]
        mid = P["chest"] + Dc @ ((rg.head("upperarm.L") + rg.head("upperarm.R")) / 2 - rg.head("chest"))
        for sd, hk, wk, ek, ak in ((".R", "rh", "rw", "re", "ra"), (".L", "lh", "lw", "le", "la")):
            tgt = mid + Dc @ (A._rfu(c[hk]) * s)
            child("shoulder" + sd, "chest", Dc)
            base = Dc @ (rg.head("upperarm" + sd) - rg.head("shoulder" + sd))
            q_ = A._n(base + (tgt - (P["shoulder" + sd] + base)) * 0.10)
            D["shoulder" + sd] = A._align(A._n(base), q_) @ Dc
            child("upperarm" + sd, "shoulder" + sd, np.eye(3))
            _, _, u, l, hinge = self._ik(P["upperarm" + sd], tgt, "upperarm" + sd, "forearm" + sd, "hand" + sd, Dc @ A._rfu(c[ek]))
            D["upperarm" + sd] = self._limb("upperarm" + sd, u, hinge)
            child("forearm" + sd, "upperarm" + sd, self._limb("forearm" + sd, l, hinge))
            child("hand" + sd, "forearm" + sd, D["forearm" + sd])
            g0, h0 = A._n(rg.tail("grip" + sd) - rg.head("grip" + sd)), A._n(rg.tail("hand" + sd) - rg.head("hand" + sd))
            W, kk = A._n(Dc @ A._rfu(c[wk])), Dc @ A._rfu(c[ak]) if c.get(ak) is not None else l
            if abs(float(A._n(kk) @ W)) > 0.96:
                kk = l - W * float(l @ W) + (Dc @ np.array([0, 0, -0.4]))
            D["hand" + sd] = A._frame(W, kk) @ A._frame(g0, h0).T
            child("grip" + sd, "hand" + sd, D["hand" + sd])
        for n in self.order:
            if n not in D:
                e = fk.get("@" + n) if fk else None
                child(n, self.parent[n], D[self.parent[n]] if e is None else D[self.parent[n]] @ A.ypr(*e))
        out = {}
        for n in self.order:
            p, R0 = self.parent[n], rg.rest[n]
            out[n] = (D[p] @ R0).T @ D[n] @ R0 if p else R0.T @ D[n] @ R0
        return out, {"hips": rg.rest["hips"].T @ (hp - hips0), "prop.roots": rg.rest["prop.roots"].T @ np.array([0, 0, -float(np.ravel(c.get("rt", 0.0))[0])])}


class Bride(Guard, Torso):
    """ช่องเพิ่ม: sk = กระโปรงบาน cr = ใบหลังเหี่ยว(+)/ชูชัน(-) hr = ผมปลิวหลัง (องศา)   rt = รากจมดิน (ม.)"""

    def solve(self, c, fk=None):
        B, loc = super().solve(c, fk)
        y = float(np.ravel(c.get("spin", 0.0))[0])
        if y:
            R0 = self.rig.rest["root"]
            B["root"] = R0.T @ A.ypr(y, 0, 0) @ R0
        return B, loc

    def world(self, B, loc):
        """ผ้าคิดในกรอบที่ไม่หมุนตาม spin (หมุนติ้วแล้วกระโปรงไม่พันตัว)"""
        return super().world({**B, "root": np.eye(3)}, loc)

    def bake(self, name, frames):
        ov = self._opt.pop("over", None)
        nf = len(frames)
        if ov:
            frames = [(ov(i / max(1, nf - 1), dict(c)), fk) for i, (c, fk) in enumerate(frames)]
        self._ch = [c for c, _ in frames]
        return super().bake(name, frames)

    def at(self, base=None, **kw):
        """แบบเดียวกับ Guard.at แต่แก้ท่าด้วยครึ่งบนล้วน"""
        s, rg = self.scale, self.rig
        up = {k: kw.pop(k) for k in list(kw) if k.isupper()}
        if "HIP" in up:
            kw["hip"] = tuple(np.asarray(up["HIP"], float) / s)
        d = A.merge(A.DEFAULT, base or {}, kw)
        half = A.ypr(*[x * 0.5 for x in d["chest"]])
        Dc = A.ypr(*d["hrot"]) @ half @ half
        for k in ("RW", "LW", "RE", "LE", "RA", "LA"):
            if k in up:
                d[k.lower()] = tuple(A._rfu(Dc.T @ A._rfu(up[k])))
        for _ in range(3):
            for k, sd in (("RH", ".R"), ("LH", ".L")):
                if k in up:
                    D, P = self.world(*Torso.solve(self, d))
                    mid = P["chest"] + Dc @ ((rg.head("upperarm.L") + rg.head("upperarm.R")) / 2 - rg.head("chest"))
                    w = A._rfu(up[k]) - D["hand" + sd] @ (rg.head("grip" + sd) - rg.head("hand" + sd))
                    d[k.lower()] = tuple(A._rfu(Dc.T @ (w - mid)) / s)
        return d


def animate(rig):
    H = Bride(rig)
    rad = lambda a: (math.cos(math.radians(a)), math.sin(math.radians(a)), 0.25)
    skirt = Flare([[f"s{i}{j}" for j in (1, 2, 3)] for i in range(7)], flare=("sk", [rad(a) for a in SKA], (1.0, 1.15, 1.3), None), freq=(11.0, 8.5, 6.5), drag=6.0, grav=5.0, link=True, ring=True, limit=46, floor=0.05, keep=0.35)
    hair = Flare([[f"{k}{j}" for j in (1, 2, 3)] for k in ("hL", "hR")], flare=("hr", [(0.35, 1, 0.3), (-0.35, 1, 0.3)], (1.0, 1.2, 1.3), None), freq=(8.5, 6.0, 4.5), drag=3.2, grav=8.0, link=True, limit=62, keep=0.45, floor=0.05, caps=[("chest", (0, 0.0, 3.25), "spine", (0, 0.0, 2.60), 0.20), ("hips", (0, 0.02, 2.45), "hips", (0, 0.10, 1.2), 0.36)])
    lk = Flare([["lkL"], ["lkR"]], flare=("hr", [(0.9, 0.8, 0.2), (-0.9, 0.8, 0.2)], (0.7,), None), freq=7.0, drag=3.0, limit=50, keep=0.45, floor=0.05, caps=[("chest", (0, -0.02, 3.2), "spine", (0, -0.02, 2.7), 0.17)])
    dn = [(math.sin(math.radians(a[0])) * 1.0 + 0.0, 0.55, -1.0) for a in CROWN]
    cw = Flare([[f"cw{i}1", f"cw{i}2"] for i in range(5)], flare=("cr", dn, (1.0, 1.18), ((1.0, 0.62, 0.05, 0.5, 0.95), (0.42, 0.74, 1.0, 0.80, 0.50))), freq=(14.0, 8.0), drag=2.6, grav=1.0, limit=50, floor=0.05)
    pn, pr = tuple(PN), tuple(mirror(PN) * -1)
    H.setup([skirt, hair, lk, cw], dict(sk=[], cr=[], hr=[], rt=[], spin=[], fl=[("fnA.L", pn, 1.0), ("fnC.L", pn, -1.0)], fr=[("fnA.R", pr, 1.0), ("fnC.R", pr, -1.0)]))
    P, K, mg = H.at, A.K, A.merge
    # เจ้าสาวยืนรอ: มือประสานหน้าท้อง พัดหุบทอดลงสองข้าง
    B = P(HIP=(0, 0, 0), chest=(0, 2, 0), head=(6, 6, 7), RH=(0.20, 0.55, 2.62), RA=(0.42, 0.20, -0.88), RW=(-0.88, 0.22, -0.40), RE=(1, -0.5, -0.1), LH=(-0.20, 0.60, 2.68), LA=(-0.42, 0.24, -0.88), LW=(0.88, 0.22, -0.40), LE=(-1, -0.5, -0.1), fl=(-12.0,), fr=(-12.0,))
    CL, OP = (-17.0,), (19.0,)
    B = P(B, fl=CL, fr=CL)
    osc = lambda p, k=1, ph=0.0: math.sin(TAU * (p * k + ph))

    def idle(p):
        """ยืนรอ หายใจช้า เอียงคอฟังเสียงขบวน"""
        q = mg(B, hip=(0.010 * osc(p, 1, 0.1), 0, 0.010 * osc(p)), hrot=(1.5 * osc(p, 1, 0.1), 0, 1.2 * osc(p, 1, 0.1)))
        q = P(q, chest=(-1.5 * osc(p, 1, 0.05), 2.5 + 1.6 * osc(p, 1, 0.55), -1.5 * osc(p, 1, 0.1)), head=(7 + 6 * osc(p, 1, 0.8), 6 - 1.5 * osc(p, 1, 0.5), 7 + 2 * osc(p, 1, 0.95)))
        dz = 0.022 * osc(p, 1, 0.92)
        return P(q, RH=(0.20, 0.55, 2.62 + dz), LH=(-0.20, 0.60, 2.68 + dz), fr=(-16 + 2.5 * osc(p, 1, 0.2),), fl=(-16 + 2.5 * osc(p, 1, 0.35),), sk=(1.5 + 1.5 * osc(p, 1, 0.3),), cr=(3 * osc(p, 1, 0.75),), hr=(2 * osc(p, 1, 0.4),))

    H.func("idle", 2.4, idle, wind=(0.4, -0.4, 0))
    B = {**H.zero, **A.DEFAULT, **B, **idle(0.0)}

    def move(p):
        """ลอยไปข้างหน้า พัดกางครึ่งเป็นปีกข้างลำตัว กระโปรงกับผมปลิวตามหลัง"""
        w = osc(p)
        q = P(B, HIP=(0.05 * w, 0.10, 0.05 + 0.045 * osc(p, 2, 0.1)), hrot=(5 * w, 13, 3 * osc(p, 1, 0.2)), chest=(-6 * w, 5 + 2 * osc(p, 2, 0.3), -3 * osc(p, 1, 0.2)), head=(1 * w, -14, 4 * osc(p, 1, 0.3)))
        up = 0.05 * osc(p, 2, 0.35)
        return P(q, RH=(0.86, 0.12, 2.52 + up + 0.05 * w), RA=(0.62, -0.52, -0.58), RW=(-0.42, 0.45, -0.79), RE=(1, -0.6, 0.2), LH=(-0.86, 0.12, 2.52 + up - 0.05 * w), LA=(-0.62, -0.52, -0.58), LW=(0.42, 0.45, -0.79), LE=(-1, -0.6, 0.2),
                 fr=(3 + 4 * osc(p, 2, 0.2),), fl=(3 + 4 * osc(p, 2, 0.2),), sk=(3 + 4 * osc(p, 2, 0.5),), cr=(6 + 4 * osc(p, 2, 0.45),), hr=(16 + 4 * osc(p, 2, 0.3),))

    H.func("move", 1.2, move, wind=(0, -2.6, 0))

    # ---- fan: พัดขวากางสุดแขนด้านหลัง แล้วปาดโค้งลงจากขวาไปซ้าย
    W1 = P(B, HIP=(-0.10, -0.05, -0.05), hrot=(-20, 0, -3), chest=(-20, 0, -4), head=(30, 6, 4), RH=(1.20, 0.05, 3.30), RA=(0.80, -0.18, 0.50), RW=(-0.52, 0.10, 0.84), RE=(0.8, -0.8, -0.3), LH=(-0.05, 0.78, 2.92), LA=(-0.62, 0.66, -0.30), LW=(0.40, 0.70, 0.40), fr=(4.0,), fl=CL, cr=(4.0,))
    W2 = P(B, HIP=(-0.16, -0.12, -0.12), hrot=(-32, -2, -4), chest=(-32, -4, -5), head=(46, 8, 4), RH=(1.24, -0.34, 3.62), RA=(0.72, -0.40, 0.57), RW=(-0.60, 0.10, 0.79), RE=(0.7, -0.9, -0.3), LH=(0.02, 0.90, 3.02), LA=(-0.55, 0.78, -0.20), LW=(0.50, 0.55, 0.45), fr=OP, fl=CL, cr=(-9.0,), sk=(5.0,))
    S1 = P(B, HIP=(0.06, 0.42, -0.34), hrot=(18, 14, 0), chest=(14, 20, 2), head=(-10, -18, 0), RH=(0.42, 1.36, 2.18), RA=(0.10, 0.88, -0.46), RW=(-0.98, 0.10, -0.06), RE=(0.8, -0.2, 0.6), LH=(-0.92, 0.02, 2.80), LA=(-0.66, -0.66, 0.20), LW=(0.20, 0.35, 0.90), fr=(21.0,), fl=CL, sk=(9.0,), cr=(8.0,))
    S2 = P(B, HIP=(0.12, 0.36, -0.32), hrot=(34, 10, 3), chest=(32, 14, 4), head=(-30, -12, 0), RH=(-0.52, 1.16, 2.26), RA=(-0.88, 0.40, -0.26), RW=(-0.42, -0.90, 0.02), RE=(0.6, 0.5, 0.6), LH=(-0.98, -0.34, 2.90), LA=(-0.55, -0.80, 0.22), LW=(0.20, 0.25, 0.94), fr=(16.0,), fl=(-8.0,), sk=(8.0,), cr=(4.0,))
    H.clip("fan", [K(0, base=B), K(0.43, "io", base=W1), K(0.83, "out", base=W2), K(1.00, "io", base=mg(W2, fr=(22.0,))), K(1.10, "in", base=S1), K(1.20, "out", base=S2), K(1.47, "out", base=mg(S2, chest=(36, 12, 4), fr=(6.0,))), K(2.07, "io", base=B)])

    # ---- leafstorm: ไขว้พัดหุบหน้าอก แล้วสะบัดคลี่พร้อมกันสองข้าง
    C1 = P(B, HIP=(0, -0.10, -0.16), hrot=(-6, 4, 0), chest=(-4, 12, 0), head=(8, 6, 4), RH=(-0.20, 0.74, 3.02), RA=(-0.42, 0.28, 0.86), RW=(-0.86, 0.20, -0.46), RE=(0.8, 0.1, -0.7), LH=(0.20, 0.64, 2.96), LA=(0.42, 0.22, 0.88), LW=(0.86, 0.20, -0.46), LE=(-0.8, 0.1, -0.7), fr=CL, fl=CL, cr=(-8.0,), sk=(-3.0,))
    C2 = P(C1, HIP=(0, -0.18, -0.26), chest=(-6, 17, 0), head=(9, 8, 5), RH=(-0.27, 0.66, 2.98), RA=(-0.52, 0.16, 0.84), RW=(-0.84, 0.10, -0.53), LH=(0.27, 0.56, 2.92), LA=(0.52, 0.10, 0.85), LW=(0.84, 0.10, -0.53), cr=(-16.0,), sk=(-5.0,), fr=(-20.0,), fl=(-20.0,))
    O1 = P(B, HIP=(0, 0.26, -0.04), hrot=(0, 6, 0), chest=(0, -8, 0), head=(0, 6, 0), RH=(1.10, 0.92, 3.12), RA=(0.78, 0.58, 0.16), RW=(-0.22, 0.02, 0.97), RE=(0.9, -0.4, -0.3), LH=(-1.10, 0.92, 3.12), LA=(-0.78, 0.58, 0.16), LW=(0.22, 0.02, 0.97), LE=(-0.9, -0.4, -0.3), fr=(22.0,), fl=(22.0,), sk=(14.0,), cr=(12.0,), hr=(18.0,))
    H.clip("leafstorm", [K(0, base=B), K(0.40, "io", base=C1), K(0.90, "out", base=C2), K(1.03, "io", base=mg(C2, hip=(0, 0, -0.01))), K(1.13, "in", base=O1), K(1.27, "out", base=mg(O1, chest=(0, -12, 0), fr=(24.0,), fl=(24.0,))), K(1.57, "io", base=mg(O1, hip=(0, -0.05, 0), chest=(0, 2, 0), fr=(10.0,), fl=(10.0,), sk=(6.0,))), K(2.17, "io", base=B)])

    # ---- roots: ชูพัดหุบเหนือหัวเป็นหลักแหลมคู่ แล้วโน้มตัวแทงลงดิน ดินสะเทือนค้าง
    U1 = P(B, HIP=(0, -0.10, 0.02), hrot=(0, -4, 0), chest=(0, -10, 0), head=(0, 10, 0), RH=(0.62, 0.34, 4.16), RA=(0.16, 0.12, 0.98), RW=(-0.98, 0.10, 0.15), RE=(1, 0, -0.2), LH=(-0.62, 0.34, 4.16), LA=(-0.16, 0.12, 0.98), LW=(0.98, 0.10, 0.15), LE=(-1, 0, -0.2), fr=CL, fl=CL, cr=(-10.0,))
    U2 = P(U1, HIP=(0, -0.16, 0.05), chest=(0, -15, 0), head=(0, 18, 0), RH=(0.48, 0.16, 4.34), RA=(-0.10, -0.42, 0.90), RW=(-0.99, 0.10, -0.06), LH=(-0.48, 0.16, 4.34), LA=(0.10, -0.42, 0.90), LW=(0.99, 0.10, -0.06), cr=(-18.0,), fr=(-20.0,), fl=(-20.0,))
    D1 = P(B, HIP=(0, 0.16, -0.95), hrot=(0, 26, 0), chest=(0, 30, 0), head=(0, -22, 0), RH=(0.50, 1.30, 1.22), RA=(0.10, 0.12, -0.99), RW=(-0.99, 0.05, -0.10), RE=(1, 0.1, 0.3), LH=(-0.50, 1.30, 1.22), LA=(-0.10, 0.12, -0.99), LW=(0.99, 0.05, -0.10), LE=(-1, 0.1, 0.3), fr=(-14.0,), fl=(-14.0,), sk=(26.0,), cr=(20.0,), hr=(10.0,))

    def quake(p, c):
        t = p * 2.77
        a = smooth(1.2, 1.32, t) * smooth(2.12, 1.95, t)
        if a > 0:
            c["chest"] = tuple(np.add(c["chest"], (1.6 * a * math.sin(t * 55), 1.2 * a * math.sin(t * 63), 0)))
            c["cr"] = (float(np.ravel(c["cr"])[0]) + 5 * a * math.sin(t * 47),)
        return c

    H.clip("roots", [K(0, base=B), K(0.45, "io", base=U1), K(0.93, "out", base=U2), K(1.03, "hold", base=U2), K(1.17, "in", base=D1), K(1.30, "out", base=mg(D1, hip=(0, 0, -0.03), sk=(30.0,))), K(2.03, "io", base=mg(D1, chest=(0, 33, 0))), K(2.77, "io", base=B)], over=quake)

    # ---- lullaby: กล่อมเปล ไกวซ้ายขวา แล้วแผดกางออกรอบตัว
    def cradle(yaw, roll, dx, dz=0.0):
        return P(B, HIP=(0.10 * dx, 0, -0.06), hrot=(yaw * 0.4, 2, roll * 0.5), chest=(yaw * 0.5, 9, roll * 0.5), head=(-8 + yaw * 0.3, 20, 10 - roll * 0.4), RH=(0.36 + 0.22 * dx, 0.72, 2.72 + dz + 0.10 * dx), RA=(-0.93, 0.26, -0.18 + 0.20 * dx), RW=(0.05, -0.42, -0.90), RE=(0.9, 0.1, -0.5), LH=(-0.36 + 0.22 * dx, 0.62, 2.66 + dz - 0.10 * dx), LA=(0.93, 0.26, -0.18 - 0.20 * dx), LW=(-0.05, -0.42, -0.90), LE=(-0.9, 0.1, -0.5), fr=(-13.0,), fl=(-13.0,), sk=(2.0,), cr=(6 * dx,))

    N1 = P(B, HIP=(0, -0.10, -0.34), hrot=(0, 6, 0), chest=(0, 26, 0), head=(0, 30, 6), RH=(-0.16, 0.66, 2.36), RA=(-0.86, 0.30, 0.40), RW=(-0.40, -0.20, -0.90), LH=(0.16, 0.56, 2.30), LA=(0.86, 0.30, 0.40), LW=(0.40, -0.20, -0.90), fr=(-20.0,), fl=(-20.0,), sk=(-4.0,), cr=(-14.0,))
    N2 = P(B, HIP=(0, 0.05, 0.10), hrot=(0, -3, 0), chest=(0, -14, 0), head=(0, 12, 0), RH=(1.42, 0.24, 3.36), RA=(0.90, 0.20, 0.38), RW=(-0.40, 0.10, 0.90), RE=(0.6, -0.5, -0.8), LH=(-1.42, 0.24, 3.36), LA=(-0.90, 0.20, 0.38), LW=(0.40, 0.10, 0.90), LE=(-0.6, -0.5, -0.8), fr=(24.0,), fl=(24.0,), sk=(26.0,), cr=(-20.0,), hr=(40.0,))
    H.clip("lullaby", [K(0, base=B), K(0.33, "io", base=cradle(8, 5, -0.9)), K(0.73, "io", base=cradle(-10, -6, 1.0)), K(1.10, "io", base=cradle(6, 4, -0.5, -0.05)), K(1.33, "io", base=N1), K(1.40, "hold", base=N1), K(1.53, "in", base=N2), K(1.70, "out", base=mg(N2, chest=(0, -17, 0), sk=(29.0,), fr=(26.0,), fl=(26.0,))), K(2.17, "io", base=mg(N2, chest=(0, -10, 0), sk=(17.0,), cr=(-8.0,), hr=(20.0,))), K(3.00, "io", base=B)])

    # ---- bloom: ย่อหุบเป็นปลี แล้วหมุนตัวบานเป็นดอก
    sp = lambda q, y: mg(q, spin=(float(y),))
    G1 = P(B, HIP=(0, -0.04, -0.46), hrot=(-34, 6, 0), chest=(-14, 22, 0), head=(20, 18, 4), RH=(-0.10, 0.70, 2.10), RA=(-0.42, 0.20, -0.88), RW=(-0.90, 0.10, 0.42), LH=(0.12, 0.60, 2.04), LA=(0.42, 0.20, -0.88), LW=(0.90, 0.10, 0.42), fr=(-20.0,), fl=(-20.0,), sk=(6.0,), cr=(-26.0,))
    G2 = P(B, HIP=(0, 0, 0.12), chest=(0, -10, 0), head=(0, 4, 0), RH=(0.72, 0.16, 4.28), RA=(0.46, 0.05, 0.88), RW=(-0.88, 0.10, 0.46), RE=(1, 0.1, -0.2), LH=(-0.72, 0.16, 4.28), LA=(-0.46, 0.05, 0.88), LW=(0.88, 0.10, 0.46), LE=(-1, 0.1, -0.2), fr=(22.0,), fl=(22.0,), sk=(31.0,), cr=(-4.0,), hr=(26.0,))
    G0 = P(G2, HIP=(0, 0, -0.10), RH=(0.95, 0.25, 3.30), RA=(0.90, 0.10, 0.10), RW=(-0.10, 0.10, 0.98), LH=(-0.95, 0.25, 3.30), LA=(-0.90, 0.10, 0.10), LW=(0.10, 0.10, 0.98), fr=(8.0,), fl=(8.0,), sk=(26.0,))
    H.clip("bloom", [K(0, base=B), K(0.47, "io", base=G1), K(0.83, "out", base=mg(G1, hrot=(-44, 7, 0), hip=(0, 0, -0.03))), K(1.03, "in", base=sp(G0, 170)), K(1.23, "out", base=sp(G2, 360)), K(1.40, "out", base=sp(mg(G2, sk=(35.0,), chest=(0, -13, 0)), 366)), K(1.83, "io", base=sp(mg(G2, sk=(25.0,)), 360)), K(2.50, "io", base=sp(B, 360))])

    # ---- glide: เอนหลังหุบพัด แล้วพุ่งโน้มตัว กางพัดเป็นปีกคม
    Z1 = P(B, HIP=(0, -0.30, -0.30), hrot=(0, -10, 0), chest=(0, -6, 0), head=(0, 14, 0), RH=(0.98, 0.36, 2.85), RA=(0.80, 0.30, 0.10), RW=(-0.30, 0.30, 0.90), LH=(-0.98, 0.36, 2.85), LA=(-0.80, 0.30, 0.10), LW=(0.30, 0.30, 0.90), fr=CL, fl=CL, sk=(6.0,), cr=(-12.0,))
    Z2 = P(Z1, HIP=(0, -0.42, -0.42), hrot=(0, -14, 0), chest=(0, 4, 0), head=(0, 10, 0), RH=(1.08, -0.16, 3.05), RA=(0.70, -0.46, 0.54), RW=(-0.56, 0.12, 0.82), LH=(-1.08, -0.16, 3.05), LA=(-0.70, -0.46, 0.54), LW=(0.56, 0.12, 0.82), cr=(-18.0,), fr=(2.0,), fl=(2.0,), sk=(4.0,))
    X1 = P(B, HIP=(0, 0.40, -0.42), hrot=(0, 34, 0), chest=(0, 12, 0), head=(0, -38, 0), RH=(1.22, 0.42, 2.42), RA=(0.90, -0.38, -0.20), RW=(0.38, 0.92, -0.06), RE=(0.5, -0.8, 0.4), LH=(-1.22, 0.42, 2.42), LA=(-0.90, -0.38, -0.20), LW=(-0.38, 0.92, -0.06), LE=(-0.5, -0.8, 0.4), fr=(16.0,), fl=(16.0,), sk=(4.0,), cr=(30.0,), hr=(52.0,))
    X2 = P(B, HIP=(0, 0.16, -0.24), hrot=(0, -8, 0), chest=(0, 8, 0), head=(0, 4, 0), RH=(0.94, 0.90, 2.76), RA=(0.70, 0.62, -0.30), RW=(-0.62, 0.76, 0.10), LH=(-0.94, 0.90, 2.76), LA=(-0.70, 0.62, -0.30), LW=(0.62, 0.76, 0.10), fr=(12.0,), fl=(12.0,), sk=(20.0,), cr=(-10.0,))
    H.clip("glide", [K(0, base=B), K(0.37, "io", base=Z1), K(0.83, "out", base=Z2), K(0.93, "hold", base=Z2), K(1.03, "in", base=X1), K(1.63, "lin", base=mg(X1, chest=(0, 10, 0), fr=(20.0,), fl=(20.0,))), K(1.83, "out", base=X2), K(2.43, "io", base=B)])

    # ---- roar / stagger / death / hit / spawn
    R1 = P(B, HIP=(0, -0.08, -0.24), hrot=(0, 6, 0), chest=(0, 24, 0), head=(0, 26, 8), RH=(-0.28, 0.52, 3.02), RA=(-0.62, 0.05, 0.78), RW=(-0.76, 0.10, -0.62), LH=(0.28, 0.42, 2.96), LA=(0.62, 0.05, 0.78), LW=(0.76, 0.10, -0.62), fr=(-20.0,), fl=(-20.0,), cr=(14.0,), sk=(-4.0,))
    R2 = P(B, HIP=(0, 0.30, -0.20), hrot=(0, 12, 0), chest=(0, 8, 0), head=(0, -24, 0), RH=(1.24, 0.04, 2.70), RA=(0.86, -0.10, -0.40), RW=(-0.40, 0.16, -0.88), RE=(0.8, -0.8, 0.2), LH=(-1.24, 0.04, 2.70), LA=(-0.86, -0.10, -0.40), LW=(0.40, 0.16, -0.88), LE=(-0.8, -0.8, 0.2), fr=(22.0,), fl=(22.0,), cr=(-24.0,), sk=(20.0,), hr=(44.0,))

    def shake(p, c):
        t = p * 1.9
        a = smooth(0.72, 0.82, t) * smooth(1.46, 1.30, t)
        if a > 0:
            c["head"] = tuple(np.add(c["head"], (4 * a * math.sin(t * 50), 2.5 * a * math.sin(t * 61), 0)))
            c["cr"] = (float(np.ravel(c["cr"])[0]) + 7 * a * math.sin(t * 44),)
            for k in ("fr", "fl"):
                c[k] = (float(np.ravel(c[k])[0]) + 3 * a * math.sin(t * 52),)
        return c

    H.clip("roar", [K(0, base=B), K(0.50, "io", base=R1), K(0.63, "hold", base=R1), K(0.77, "out3", base=R2), K(1.33, "io", base=mg(R2, chest=(0, 11, 0), hr=(50.0,))), K(1.90, "io", base=B)], over=shake)

    T1 = P(B, HIP=(0.04, -0.22, -0.10), hrot=(8, -8, 4), chest=(8, -14, 5), head=(6, -16, 10), RH=(0.90, 0.30, 3.05), RA=(0.70, 0.30, 0.62), RW=(-0.60, 0.40, 0.68), LH=(-0.98, 0.26, 2.70), LA=(-0.80, 0.30, -0.30), LW=(0.30, 0.60, -0.70), fr=(6.0,), fl=(8.0,), cr=(24.0,), hr=(14.0,))
    T2 = P(B, HIP=(0.06, 0.02, -0.86), hrot=(6, 14, 3), chest=(8, 30, 5), head=(4, 26, 10), RH=(0.66, 0.86, 1.62), RA=(0.42, 0.55, -0.72), RW=(-0.86, 0.36, -0.30), RE=(1, 0.0, 0.2), LH=(-0.70, 0.74, 1.56), LA=(-0.48, 0.46, -0.74), LW=(0.84, 0.36, -0.36), LE=(-1, 0.0, 0.2), fr=(6.0,), fl=(9.0,), sk=(22.0,), cr=(58.0,))
    H.clip("stagger", [K(0, base=B), K(0.13, "out", base=T1), K(0.63, "in", base=T2), K(0.80, "out", base=mg(T2, hip=(0, 0, 0.035))), K(1.50, "io", base=mg(T2, chest=(5, 34, 6), head=(-3, 28, 8), cr=(64.0,))), K(2.30, "io", base=B)])

    F1 = P(B, HIP=(0, -0.24, 0.02), hrot=(-6, -8, -3), chest=(-6, -18, -4), head=(-4, -24, -8), RH=(1.10, 0.40, 3.50), RA=(0.66, 0.20, 0.72), RW=(-0.70, 0.20, 0.68), LH=(-1.12, 0.34, 3.36), LA=(-0.74, 0.20, 0.64), LW=(0.60, 0.20, 0.76), fr=(16.0,), fl=(14.0,), cr=(-16.0,), sk=(10.0,), hr=(26.0,))
    F2 = P(B, HIP=(0, -0.14, -0.70), hrot=(-3, 2, -4), chest=(-6, 8, -6), head=(-6, 10, -10), RH=(0.92, 0.72, 2.46), RA=(0.62, 0.55, -0.40), RW=(-0.62, 0.72, 0.10), LH=(-0.92, 0.66, 2.36), LA=(-0.62, 0.52, -0.46), LW=(0.62, 0.70, 0.02), fr=(14.0,), fl=(14.0,), cr=(56.0,), sk=(24.0,), hr=(4.0,))
    F3 = P(B, HIP=(0.02, 0.20, -1.86), hrot=(-6, 40, -6), chest=(-10, 38, -8), head=(-24, 8, -14), RH=(1.05, 1.18, 0.26), RA=(0.74, 0.66, -0.06), RW=(-0.66, 0.74, 0.02), RE=(0.9, -0.3, 0.8), LH=(-0.98, 1.24, 0.24), LA=(-0.60, 0.80, -0.05), LW=(0.80, 0.60, 0.02), LE=(-0.9, -0.3, 0.8), fr=(16.0,), fl=(10.0,), cr=(112.0,), sk=(54.0,))
    H.clip("death", [K(0, base=B), K(0.17, "out", base=F1), K(0.50, "io", base=mg(F1, chest=(-6, -21, -4), cr=(-6.0,))), K(1.10, "io", base=F2), K(1.77, "in", base=F3), K(1.93, "out", base=mg(F3, hip=(0, 0, 0.012), chest=(0, -3, 0))), K(2.13, "io", base=F3), K(2.40, "out", base=mg(F3, cr=(126.0,)))])

    H.clip("hit", [K(0, base=B), K(0.07, "out", base=mg(B, hip=(0, -0.035, 0), hrot=(-7, -5, -3), chest=(-8, -9, -4), head=(-8, -10, -6), fr=(8.0,), fl=(8.0,), cr=(16.0,), hr=(10.0,))), K(0.37, "io", base=B)])

    Y0 = P(U1, chest=(0, 2, 0), head=(0, 12, 0), RH=(0.24, 0.10, 4.40), RA=(-0.06, 0.02, 1.0), RW=(-0.99, 0.10, -0.06), LH=(-0.24, 0.10, 4.40), LA=(0.06, 0.02, 1.0), LW=(0.99, 0.10, 0.06), fr=(-22.0,), fl=(-22.0,), cr=(-58.0,), sk=(-9.0,), sink=(5.9,), rt=(0.32,))
    Y1 = mg(Y0, sink=(0.0,), rt=(0.0,))
    Y2 = P(B, HIP=(0, 0, 0.06), chest=(0, -10, 0), head=(0, -8, 0), RH=(1.10, 0.30, 3.40), RA=(0.80, 0.20, 0.48), RW=(-0.52, 0.10, 0.84), LH=(-1.10, 0.30, 3.40), LA=(-0.80, 0.20, 0.48), LW=(0.52, 0.10, 0.84), fr=(20.0,), fl=(20.0,), cr=(8.0,), sk=(18.0,))
    H.clip("spawn", [K(0, base=Y0), K(0.17, "out", base=mg(Y0, rt=(0.0,))), K(0.70, "out", base=Y1), K(0.80, "hold", base=Y1), K(1.03, "back", base=Y2), K(1.20, "io", base=mg(Y2, sk=(10.0,), cr=(-4.0,))), K(1.67, "io", base=B)], floor=False)
    return H


if __name__ == "__main__":
    build()
