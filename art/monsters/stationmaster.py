"""นายสถานีสิบสามนาฬิกา (บอสแรงค์ D) - นายสถานีผอมสูงผิดมนุษย์ที่หยุดเวลาไว้ที่นาทีสุดท้ายก่อนรถไฟเที่ยวนั้นออก
ใบหน้าคือหน้าปัดนาฬิกาสถานี 13 ขีด ไม่มีตัวเลข เข็มถูกถอดออกมาเป็นดาบคู่ รูไขลานสองรูที่ว่างอยู่จึงกลายเป็นดวงตา
เสื้อโค้ตทหารรถไฟสิบสามชาย กระดุมทองเหลืองสองแถว บั้งบ่า โซ่ตะเกียง   หลังมีกุญแจไขลานยักษ์: หมุนเร็ว = กำลังไขลานเตรียมฟัน (เตือนได้แม้มองจากด้านหลัง)
ท่ายืนประจำตัว = เข็มบอกเวลาแปดโมงยี่สิบ  ท่าคำราม = สิบโมงสิบ  ท่าหยุดเวลา = เที่ยงตรง"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commuter import (A, A_unit, HU, M, S, Sway, TAU, cloth, fill2d, grab, ribbon, rimmed, ring_weights, skin, smooth, tint)  # noqa: E402
from crocolord import link  # noqa: E402
from railguard import Guard  # noqa: E402
from tidelancer import lathe  # noqa: E402

class Model(M.Model):
    """รวมชิ้นย่อยชนิดเดียวกันก่อนคิดเงาอม/น้ำหนักกระดูก (เร็วขึ้นหลายเท่าเมื่อมีชิ้นเล็กหลายร้อยชิ้น แบบเดียวกับ monitor.py)"""

    def build(self, rig=None, **kw):
        g = {}
        for ch in self.chunks:
            g.setdefault((ch.angle if ch.n is None else -1, ch.w is None), []).append(ch)
        self.chunks = []
        for (_, auto), cs in g.items():
            off, F, fs = 0, [], []
            total = sum(len(c.v) for c in cs)
            W = None if auto else {}
            for c in cs:
                F += [tuple(int(i) + off for i in f) for f in c.f]
                fs += list(c.fslot) if c.fslot else [c.slot] * len(c.f)
                for b, a in (c.w or {}).items():
                    W.setdefault(b, np.zeros(total, np.float32))[off:off + len(c.v)] = a
                off += len(c.v)
            self.chunks.append(S.Chunk(np.concatenate([c.v for c in cs]), F, 0, None if cs[0].n is None else np.concatenate([c.n for c in cs]), cs[0].angle, np.concatenate([c.c for c in cs]), W, fs))
        return super().build(rig, **kw)


NAME = "stationmaster"
PAL = {0: "#2b2f45", 1: "#7a5226", 2: "#191a26", 3: "#3f4566", 4: "#d2c8b2", 5: "#8f866f", 6: "#4a3226", 7: "#0d0d13", 8: "#5b5f70",
       20: "#3d4a70", 21: "#20222f", 22: "#b08638", 23: "#c3cad8", 24: "#ffc14a", 25: "#fff0c4", 26: "#341d08"}

BONES = HU.human_bones(3.32, shoulder=0.215, hip=0.078, arm=1.50, leg=1.2, neck=1.35, extra=False)
J = {n: np.array(b[1], float) for n, b in BONES.items()}
ZC = 3.565                                             # กลางหน้าปัด (ก่อนขยายหัว)
HEAD = 1.10
RG, GR = HU.grip_frame(BONES, ".R")
LG, GL = HU.grip_frame(BONES, ".L")

# ---- ผิวเสื้อโค้ต: (z, rx, ry, เลื่อนหลัง, ความเหลี่ยม)
COAT = [(3.080, 0.140, 0.140, 0.025, 2.0), (3.015, 0.250, 0.165, 0.022, 1.8), (2.955, 0.440, 0.165, 0.015, 1.55), (2.860, 0.430, 0.205, 0.008, 1.9), (2.640, 0.352, 0.232, 0.000, 2.0),
        (2.380, 0.252, 0.188, 0.000, 2.0), (2.170, 0.205, 0.156, 0.000, 2.0), (2.060, 0.226, 0.176, 0.000, 2.0), (1.900, 0.300, 0.240, 0.010, 2.0), (1.500, 0.455, 0.385, 0.050, 2.0),
        (1.000, 0.625, 0.545, 0.115, 2.0), (0.120, 0.880, 0.830, 0.250, 2.0)]


def coat_at(th, z, out=0.0):
    zs = [r[0] for r in COAT][::-1]
    rx, ry, cy, pw = [float(np.interp(z, zs, [r[k] for r in COAT][::-1])) for k in (1, 2, 3, 4)]
    a = math.radians(th)
    c, s = math.cos(a), math.sin(a)
    q = (abs(c) ** pw + abs(s) ** pw) ** (-1 / pw)
    return (rx + out) * c * q, (ry + out) * s * q + cy, z


COLS = [("sl", 8), ("bl", 62), ("br", 118), ("sr", 172), ("fr", 234), ("fl", 306)]
CZ = [2.02, 1.62, 1.18, 0.72, 0.22]
for _n, _a in COLS:
    for _i in range(4):
        BONES[f"{_n}{_i + 1}"] = ("hips" if _i == 0 else f"{_n}{_i}", coat_at(_a, CZ[_i]), coat_at(_a, CZ[_i + 1]))
BONES["epL"] = ("chest", (0.25, 0.0, 2.985), (0.62, 0.0, 3.06))
BONES["epR"] = ("chest", (-0.25, 0.0, 2.985), (-0.62, 0.0, 3.06))
BONES["key"] = ("chest", (0, 0.250, 2.660), (0, 0.560, 2.660))
LAN = [(0.300, -0.060, 2.060), (0.430, -0.085, 1.830), (0.440, -0.090, 1.620), (0.440, -0.090, 1.200)]
BONES.update(HU.tail_bones("hips", LAN, "lan"))
BONES["prop.whistle"] = ("chest", (-0.105, -0.285, 2.500), (-0.105, -0.285, 2.650))


def torso_w(p):
    z = p[2]
    if z > 2.72:
        return {"chest": 1.0}
    if z < 2.08:
        return SKIRT(p)
    a, b = smooth(2.08, 2.30, z), smooth(2.44, 2.72, z)
    return {k: v for k, v in {"hips": 1 - a, "spine": a * (1 - b), "chest": b}.items() if v > 0.01}


SKIRT = ring_weights([(a, [f"{n}{i}" for i in (1, 2, 3, 4)]) for n, a in COLS], CZ, "hips", (0.0, 0.03))


# ================================================================ เข็มนาฬิกา
def leaf(prof, slots=(20, 23, 24), crease=0.68):
    """แผ่นเข็มสมมาตรคมสองด้าน เจาะรูได้  prof = [(z, ครึ่งกว้าง, ครึ่งกว้างของรู, ครึ่งหนา)]  กว้างตาม Y หนาตาม X ยาวตาม Z"""
    V, F, fs = [], [], []
    for sd in (1, -1):
        o = len(V)
        for z, w, h, t in prof:
            e = h + (w - h) * crease
            V += [(t, sd * h, z), (t * 0.55, sd * e, z), (0, sd * w, z), (-t * 0.55, sd * e, z), (-t, sd * h, z)]
        for i in range(len(prof) - 1):
            hole = prof[i][2] > 1e-6 or prof[i + 1][2] > 1e-6
            for k, sl in ((0, slots[0]), (1, slots[1]), (2, slots[1]), (3, slots[0])) + (((4, slots[2]),) if hole else ()):
                j = (k + 1) % 5
                a, b = o + i * 5, o + (i + 1) * 5
                q = (a + k, a + j, b + j, b + k)
                F.append(q if sd > 0 else q[::-1])
                fs.append(sl)
    V = np.array(V, float)
    key = np.round(V / 1e-5).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv, G, gs = inv.reshape(-1), [], []
    for f, s_ in zip(F, fs):
        g = []
        for i in f:
            if not g or g[-1] != int(inv[i]):
                g.append(int(inv[i]))
        if len(g) > 1 and g[0] == g[-1]:
            g.pop()
        if len(set(g)) >= 3:
            G.append(tuple(g))
            gs.append(s_)
    return S.Chunk(V[idx], G, slots[0], None, 26, fslot=gs)


def moon(zc, R, r, t, n=7):
    """ช่วงวงแหวน (เข็มแบบมีดวงจันทร์กลวง)"""
    o = []
    for i in range(n):
        a = -math.pi / 2 + math.pi * i / (n - 1)
        z = zc + R * math.sin(a)
        o.append((z, max(R * math.cos(a), 0.034), math.sqrt(max(r * r - (z - zc) ** 2, 0.0)), t))
    return o


def inlay(z0, z1, w0, w1, x, n=2, slot=24):
    """เส้นเรืองฝังสันกลางสองหน้า"""
    out = []
    for sx in (1, -1):
        zs = np.linspace(z0, z1, n + 1)
        ws = np.linspace(w0, w1, n + 1)
        xs = np.interp(np.linspace(0, 1, n + 1), np.linspace(0, 1, len(x)), x)
        V = [(sx * (xs[i] + 0.004), s_ * ws[i], zs[i]) for i in range(n + 1) for s_ in (-1, 1)]
        F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
        out.append(S.Chunk(V, F if sx > 0 else [f[::-1] for f in F], slot, None, 30))
    return out


def hilt(R=0.120):
    """ดุมเข็ม = โกร่งวงแหวน  ด้ามพันหนัง  ตุ้มถ่วงรูปเสี้ยวจันทร์"""
    out = [lathe([(0.026, -0.30), (0.033, -0.16), (0.028, 0.0), (0.034, 0.17), (0.026, 0.24)], 6, 7)]
    ring = [dict(z=0.335 + R * math.sin(a), y=R * math.cos(a)) for a in np.arange(16) * TAU / 16]
    V, F, fs = [], [], []
    for p in ring:
        n = np.array([0, p["y"] / R, (p["z"] - 0.335) / R])
        c = np.array([0, p["y"], p["z"]])
        V += [c + n * 0.034, c + np.array([0.030, 0, 0]), c - n * 0.026, c - np.array([0.030, 0, 0])]
    for i in range(16):
        j = (i + 1) % 16
        for k in range(4):
            q = (k + 1) % 4
            F.append((i * 4 + k, i * 4 + q, j * 4 + q, j * 4 + k))
            fs.append([22, 24, 24, 22][k])
    ch = S.Chunk(V, F, 22, None, 40, fslot=fs)
    if float((S._vnormals(ch.v, ch.f) * (ch.v - np.array([0, 0, 0.335], np.float32)))[::4].sum()) < 0:
        ch.f = [f[::-1] for f in ch.f]
    out.append(ch)
    n = 11                                             # เสี้ยวจันทร์ปลายเรียวคม
    V, F, fs = [], [], []
    for i, u in enumerate(np.linspace(-1, 1, n)):
        t, t2 = math.radians(150 * u), math.radians(133 * u)
        o_, i_ = np.array([0, 0.205 * math.sin(t), -0.500 + 0.205 * math.cos(t)]), np.array([0, 0.150 * math.sin(t2), -0.538 + 0.150 * math.cos(t2)])
        if abs(u) == 1:
            i_ = o_ * 0.999
        c, h = (o_ + i_) / 2, 0.026 * (1 - abs(u) ** 3) + 0.001
        V += [o_, c + (h, 0, 0), i_, c - (h, 0, 0)]
    for i in range(n - 1):
        for k in range(4):
            q = (k + 1) % 4
            F.append((i * 4 + k, i * 4 + q, i * 4 + 4 + q, i * 4 + 4 + k))
            fs.append(22)
    ch = S._orient(S.Chunk(V, F, 22, None, 30, fslot=fs))
    out.append(ch)
    return out


def minute_hand():
    t = 0.044
    pr = [(0.430, 0.036, 0, t), (0.560, 0.050, 0, t), (0.760, 0.105, 0, t), (1.050, 0.134, 0, t), (1.500, 0.108, 0, t * 0.9), (1.900, 0.062, 0, t * 0.85), (2.040, 0.044, 0, t * 0.85)]
    pr += moon(2.270, 0.205, 0.118, t * 0.85) + [(2.500, 0.048, 0, t * 0.8), (2.640, 0.082, 0, t * 0.7), (2.860, 0.050, 0, t * 0.5), (3.200, 0.0, 0, 0.0)]
    return [leaf(pr)] + inlay(0.56, 1.96, 0.014, 0.010, [t, t, t * 0.9, t * 0.85], 4) + hilt()


def hour_hand():
    t = 0.048
    pr = [(0.430, 0.040, 0, t), (0.560, 0.062, 0, t), (0.800, 0.100, 0, t), (1.050, 0.076, 0, t), (1.190, 0.052, 0, t), (1.205, 0.200, 0, t * 0.8), (1.270, 0.285, 0.030, t), (1.380, 0.300, 0.120, t), (1.500, 0.236, 0.092, t),
          (1.610, 0.150, 0.0, t), (1.780, 0.080, 0, t * 0.8), (2.260, 0.0, 0, 0.0)]
    pr[5] = (1.150, 0.215, 0, 0.004)                   # กลีบโพดำงุ้มลงเป็นเงี่ยง
    pr.insert(5, (1.195, 0.052, 0, t))
    return [leaf(pr[:5] + [pr[5]] + pr[7:])] + inlay(0.56, 1.16, 0.015, 0.012, [t, t], 2) + hilt() + [
        S.slab([(0.050, 1.205), (0.285, 1.270), (0.262, 1.100), (0.190, 1.170), (0.120, 1.160)], 0.040, 20, "yz", 0.014, edge=23), S.slab([(-0.050, 1.205), (-0.285, 1.270), (-0.262, 1.100), (-0.190, 1.170), (-0.120, 1.160)], 0.040, 20, "yz", 0.014, edge=23)]


# ================================================================ หัวนาฬิกา หมวก
def head(add):
    b = "head"
    ax = (0, -1, 0)
    c0 = (0, 0, ZC)
    add("head", lathe([(0.0, -0.200), (0.150, -0.185), (0.262, -0.120), (0.318, -0.030), (0.322, 0.090)], 21, 24, c0, axis=ax, angle=50), bone=b)
    add("head", lathe([(0.322, 0.085), (0.352, 0.100), (0.362, 0.150), (0.338, 0.182), (0.304, 0.176), (0.298, 0.146)], 22, 32, c0, axis=ax, angle=28, fslots=[21, 22, 22, 23, 22]), bone=b)
    # หน้าปัด: เคลือบอำพันมืดเหมือนมีไฟอยู่ข้างหลัง
    n = 26
    y0 = -0.150
    V = [(0.300 * math.cos(a), y0, ZC + 0.300 * math.sin(a)) for a in np.arange(n) * TAU / n] + [(0.150 * math.cos(a), y0 - 0.016, ZC + 0.150 * math.sin(a)) for a in np.arange(n // 2) * TAU / (n // 2)] + [(0, y0 - 0.022, ZC)]
    F = []
    for j in range(n // 2):
        k = (j + 1) % (n // 2)
        F += [(2 * j, 2 * j + 1, n + j), (2 * j + 1, (2 * j + 2) % n, n + k), (2 * j + 1, n + k, n + j), (n + j, n + k, n + n // 2)]
    add("dial", S.Chunk(V, F, 26, None, 60), bone=b)
    P = lambda r, a, d=0.0: (r * math.cos(a), y0 - 0.016 * min(1, (0.300 - r) / 0.150) - 0.005 - d, ZC + r * math.sin(a))
    V, F = [], []                                      # เส้นวงขอบหน้าปัดเรืองบาง ๆ
    for j in range(n):
        for r in (0.281, 0.290):
            V.append(P(r, TAU * j / n))
    F = [(2 * j, 2 * j + 1, (2 * j + 3) % (2 * n), (2 * j + 2) % (2 * n)) for j in range(n)]
    ch = S.Chunk(V, F, 24, None, 30)
    if S._vnormals(ch.v, ch.f)[0][1] > 0:
        ch.f = [f[::-1] for f in ch.f]
    add("dial", ch, bone=b)
    for i in range(13):                                # 13 ขีด ไม่มีตัวเลข
        a = math.pi / 2 - TAU * i / 13
        r0, w0, w1 = (0.176, 0.017, 0.028) if i == 0 else (0.202, 0.012, 0.019)
        q = [(r0, -w0), (0.270, -w1), (0.270, w1), (r0, w0)]
        V = []
        for r, w in q:
            x, y, z = P(r, a)
            V.append((x - math.sin(a) * w, y, z + math.cos(a) * w))
        add("dial", S.Chunk(V, [(0, 1, 2, 3)], 24, None, 30), bone=b)
    # ตา = รูไขลานสองรู เฉียงดุ มีเบ้าดำ
    for sx in (-1, 1):
        for k, sl, d in ((1.16, 7, 0.002), (0.86, 25, 0.008)):
            o = [(-0.082, -0.030), (-0.020, -0.046), (0.062, -0.004), (0.088, 0.052), (0.030, 0.034), (-0.044, 0.006)]
            V = [((0.118 + x * k) * sx, y0 - 0.026 - d, ZC + 0.012 + z * k) for x, z in o]
            f = tuple(range(6))
            add("dial", S.Chunk(V, [f if sx > 0 else f[::-1]], sl, None, 30), bone=b)
    add("dial", lathe([(0.048, 0.0), (0.042, 0.026), (0.022, 0.030), (0.018, 0.056), (0.0, 0.058)], 22, 8, (0, y0 - 0.018, ZC - 0.004), axis=ax, fslots=[22, 22, 7, 7]), bone=b)
    # รอยร้าวหน้าปัดจากขอบขวาบนลงมา
    z_ = [(0.292, 2.25), (0.232, 2.12), (0.205, 2.34), (0.150, 2.18), (0.112, 2.60), (0.060, 2.36)]
    for (r1, a1), (r2, a2), w in zip(z_[:-1], z_[1:], (0.009, 0.008, 0.007, 0.006, 0.004)):
        p, q = np.array(P(r1, a1, 0.002)), np.array(P(r2, a2, 0.002))
        d = A_unit(q - p)
        s_ = np.array([d[2], 0, -d[0]]) * w
        add("dial", S.Chunk([p - s_, q - s_ * 0.8, q + s_ * 0.8, p + s_], [(0, 1, 2, 3)], 7, None, 30), bone=b)
    # หมวกแก๊ปเรียบ ไม่มีตรา: แถบคาด ผ้าบาน ปีกหน้าเคลือบ สายทองเหลือง
    rt = (-15, 0, 0)
    rg = [((0, 0.045, 3.785), 0.292, 0.268), ((0, 0.040, 3.892), 0.302, 0.280), ((0, 0.040, 3.900), 0.322, 0.300), ((0, 0.052, 3.985), 0.412, 0.400), ((0, 0.062, 4.030), 0.404, 0.392), ((0, 0.070, 4.052), 0.300, 0.285)]
    ch = S.loft([dict(c=c, r=(x, y), rot=rt) for c, x, y in rg], 3, 28, angle=34)
    ch.fslot = [21] * 28 + [22] * 28 + [3] * 28 + [22] * 28 + [3] * 28 + [7, 3]
    add("cap", ch, bone=b)
    R = S.rot_xyz(rt)

    def brim(u, v):
        a = math.radians(206 + 128 * u)
        k = 1 + 0.10 * math.cos((u - 0.5) * math.pi * 1.0)
        r = 0.296 + 0.150 * v * k * (1 - abs(2 * u - 1) ** 3 * 0.85)
        p = R @ np.array([r * math.cos(a), r * 0.95 * math.sin(a), -0.004 - 0.095 * v ** 1.25 * (1 - 0.35 * abs(2 * u - 1) ** 2)])
        return p + np.array((0, 0.045, 3.790))

    add("cap", cloth(brim, 14, 2, 0.022, 21, 7, angle=40, flip=False), bone=b)
    add("cap", S.pipe([R @ np.array([0.306 * math.cos(math.radians(a)), 0.290 * math.sin(math.radians(a)), 0.020]) + (0, 0.045, 3.800) for a in (196, 220, 245, 270, 295, 320, 344)], 0.013, 22, 4, 9, cap=False), bone=b)
    for a in (198, 342):
        p = R @ np.array([0.306 * math.cos(math.radians(a)), 0.290 * math.sin(math.radians(a)), 0.020]) + (0, 0.045, 3.800)
        add("cap", lathe([(0.030, 0), (0.026, 0.018), (0.0, 0.026)], 22, 7, tuple(p), axis=(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)), bone=b)


# ================================================================ ลำตัว
def coat(m, add):
    zt = [2.02, 2.10, 2.20, 2.34, 2.50, 2.66, 2.80, 2.89, 2.945, 2.985, 3.030, 3.080]
    n = 24
    V = [coat_at(270 + 360 * i / n, z) for z in zt for i in range(n)]
    F = [(r * n + i, r * n + (i + 1) % n, (r + 1) * n + (i + 1) % n, (r + 1) * n + i) for r in range(len(zt) - 1) for i in range(n)]
    ch = S.Chunk(V, F, 0, None, 52)
    add("coat", tint(skin(ch, torso_w), lambda p: 0.80 + 0.20 * smooth(2.0, 2.7, p[2])))

    # แผงอกสองแถวกระดุม (ทรงตัววี) สีอ่อนกว่าเสื้อ ขอบสายทองเหลือง
    def front(x, z, d):
        rx = [coat_at(270 + a, z, d) for a in (-60, -45, -30, -15, 0, 15, 30, 45, 60)]
        return float(np.interp(x, [p[0] for p in rx], [p[1] for p in rx]))

    o = [(0.0, 2.115), (0.082, 2.115), (0.110, 2.300), (0.190, 2.620), (0.225, 2.800), (0.180, 2.930), (0.0, 2.960)]
    o = o + [(-x, z) for x, z in o[-2:0:-1]]
    V, T_, _ = fill2d(o, 0.125)
    pl = rimmed(V, T_, lambda x, z: (x, front(x, z, 0.020), z), lambda x, z: (x, front(x, z, 0.0), z), 3, 22, 30, closed=False)
    add("coat", skin(pl, torso_w))
    for z, x in ((2.200, 0.062), (2.340, 0.090), (2.490, 0.127), (2.640, 0.163), (2.785, 0.190)):
        for sx in (-1, 1):
            add("button", lathe([(0.030, 0), (0.026, 0.016), (0.0, 0.024)], 22, 7, (x * sx, front(x * sx, z, 0.018), z), axis=(x * sx * 1.2, -1, 0)), bone=max(torso_w((0, 0, z)).items(), key=lambda q: q[1])[0])
    # ชายโค้ตสิบสามชาย ขาดเป็นปลายแหลม ซับในสีอำพันหม่น
    N = 13
    hem = [1.00, 0.56, 0.78, 0.34, 0.60, 0.20, 0.36, 0.14, 0.42, 0.26, 0.72, 0.46, 0.90]
    curl = [4, -6, 7, -5, 8, -4, 0, 5, -8, 6, -7, 5, -4]
    a0, a1 = 277.0, 623.0
    for i in range(N):
        g0, g1 = a0 + (a1 - a0) * i / N, a0 + (a1 - a0) * (i + 1) / N
        slit = [0.62, 0.42, 0.55, 0.46, 0.60, 0.40, 0.52, 0.44, 0.58, 0.42, 0.56, 0.40, 0.60][i]

        def P(u, v, g0=g0, g1=g1, i=i, slit=slit):
            zt_ = 2.085
            tw = 1 - abs(2 * u - 1)
            low = hem[i] + 0.34 * (1 - tw) ** 1.2
            z = zt_ + (low - zt_) * v
            k = max(0.0, (v - slit) / (1 - slit))
            w = 1 - 0.55 * k ** 1.3
            op = 26 * smooth(1.9, 0.6, z) * (1 if i == 0 else -1 if i == N - 1 else 0) * 0.5        # สาบหน้าแบะออกให้เห็นขา
            th = (g0 + g1) / 2 + op + (g1 - g0) * (u - 0.5) * w + curl[i] * k ** 1.5
            pl_ = 0.095 * smooth(2.02, 0.9, z) * (tw - 0.42)
            x, y, _ = coat_at(th, z, pl_ + 0.016 * (i % 2) * smooth(2.05, 1.7, z) + 0.05 * k ** 2)
            return x, y, z

        c = cloth(P, 4, 9, 0.016, 0, 1, flip=True, angle=48)
        add("skirt", tint(skin(c, torso_w), lambda p: 0.60 + 0.40 * smooth(0.25, 1.5, p[2])))
    # ปกตั้งสูงบานออก
    def clr(u, v):
        a = math.radians(-52 + u * 284)
        e = abs(2 * u - 1)
        h = 0.400 * (1 - 0.42 * e ** 3)
        r = 0.170 + 0.135 * v ** 1.3 + 0.03 * e ** 4 * v
        return r * 1.12 * math.cos(a), r * math.sin(a) + 0.030 + 0.030 * v, 3.005 - 0.055 * e ** 3 + h * v

    add("collar", tint(cloth(clr, 16, 3, 0.022, 3, 1, flip=False, angle=50), lambda p: 0.72 + 0.28 * smooth(3.0, 3.3, p[2])), bone="chest")
    # เข็มขัดหนัง หัวเรียบ
    rg = [dict(c=(0, 0, z), r=(coat_at(0, z)[0] + d, coat_at(90, z)[1] + d)) for z, d in ((2.070, 0.012), (2.082, 0.030), (2.158, 0.034), (2.170, 0.012))]
    add("belt", S.loft(rg, 6, 18, angle=40), bone={"hips": 0.75, "spine": 0.25})
    add("belt", S.slab([(-0.075, -0.058), (0.075, -0.058), (0.075, 0.058), (-0.075, 0.058)], 0.030, 22, "xz", 0.012, (0, -0.215, 2.120)), bone={"hips": 0.75, "spine": 0.25})
    add("belt", S.slab([(-0.040, -0.028), (0.040, -0.028), (0.040, 0.028), (-0.040, 0.028)], 0.012, 7, "xz", 0.0, (0, -0.232, 2.120)), bone={"hips": 0.75, "spine": 0.25})
    # หลัง: สายรัดเอว + กุญแจไขลาน
    add("belt", S.bbox((0, 0.205, 2.235), (0.120, 0.014, 0.030), 3, 0.006, (-8, 0, 0)), bone="spine")
    for sx in (-1, 1):
        add("button", lathe([(0.026, 0), (0.022, 0.014), (0.0, 0.020)], 22, 7, (0.098 * sx, 0.216, 2.235), axis=(0, 1, 0.1)), bone="spine")
    o = []                                             # เฟืองสิบสามซี่รองกุญแจ
    for i in range(13):
        a = TAU * i / 13
        o += [(r * math.cos(a + d), r * math.sin(a + d)) for r, d in ((0.158, -0.150), (0.205, -0.085), (0.205, 0.085), (0.158, 0.150))]
    add("key", S.slab(o, 0.034, 22, "xz", 0.0, (0, 0.238, 2.660), angle=30, edge=22), bone="key")
    add("key", lathe([(0.128, 0.0), (0.132, 0.048), (0.112, 0.056), (0.092, 0.052), (0.060, 0.058)], 21, 13, (0, 0.212, 2.660), axis=(0, 1, 0), fslots=[21, 22, 24, 7]), bone="chest")
    add("key", lathe([(0.042, 0.030), (0.042, 0.285), (0.068, 0.295), (0.068, 0.400), (0.0, 0.418)], 22, 7, (0, 0.212, 2.660), axis=(0, 1, 0)), bone="key")
    wg = [(0.030, 0.052, 0, 0.030), (0.085, 0.080, 0.0, 0.030), (0.150, 0.180, 0.055, 0.028), (0.270, 0.226, 0.128, 0.026), (0.395, 0.196, 0.098, 0.026), (0.475, 0.110, 0.0, 0.024), (0.510, 0.034, 0, 0.012)]
    for sx in (-1, 1):
        add("key", leaf(wg, (22, 22, 24)).xform(np.array([[0, 0, sx], [sx, 0, 0], [0, 1, 0]], float), (0, 0.560, 2.660)), bone="key")
    # บั้งบ่า: แผ่นแข็งเชิดปลาย ขอบทองเหลือง พู่สั้น
    for sx, bn in ((1, "epL"), (-1, "epR")):
        nu, nv = 5, 4
        V = []
        for j in range(nv + 1):
            x = 0.165 + 0.500 * j / nv
            hw = 0.100 + 0.085 * smooth(0.0, 1.0, j / nv) + (0.0 if j < nv else -0.030)
            for i in range(nu + 1):
                y = (2 * i / nu - 1) * hw + 0.012
                V.append((x * sx, y, 3.030 + 0.020 * math.sin(math.pi * j / nv) + 0.085 * (j / nv) ** 2.2 - 0.9 * (y - 0.012) ** 2))
        V = np.array(V)
        lo = V - (0, 0, 0.046)
        w = nu + 1
        F = [(j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i) for j in range(nv) for i in range(nu)]
        q = len(V)
        rim = [(i, i + 1) for i in range(nu)] + [(j * w + nu, (j + 1) * w + nu) for j in range(nv)] + [(nv * w + i + 1, nv * w + i) for i in range(nu)][::1] + [((j + 1) * w, j * w) for j in range(nv)]
        FF = [f[::-1] for f in F] + [tuple(i + q for i in f) for f in F] + [(b_, a_, a_ + q, b_ + q) for a_, b_ in rim]
        if sx < 0:
            FF = [f[::-1] for f in FF]
        ch = S.Chunk(np.concatenate([V, lo]), FF, 3, None, 32, fslot=[3] * len(F) + [2] * len(F) + [22] * len(rim))
        if float(S._vnormals(ch.v, ch.f)[w * 2 + 2][2]) < 0:
            ch.f = [f[::-1] for f in ch.f]
        add("epaulette", ch, bone=bn)
        add("epaulette", lathe([(0.034, 0), (0.030, 0.018), (0.0, 0.028)], 22, 7, (0.235 * sx, 0.012, 3.036), axis=(0, 0, 1)), bone=bn)
        for i in range(7):
            t = i / 6
            y = (2 * t - 1) * 0.150 + 0.012
            x = 0.655 + 0.012 * math.sin(math.pi * t)
            add("epaulette", lathe([(0.0, -0.215 + 0.05 * abs(2 * t - 1)), (0.030, -0.150), (0.020, 0.0)], 22, 4, (x * sx, y, 3.085 - 0.9 * (y - 0.012) ** 2), axis=(-0.10 * sx, 0, 1)), bone=bn)


def limbs(m, add):
    U, E, W = J["upperarm.L"], J["forearm.L"], J["hand.L"]
    d1, d2 = A_unit(E - U), A_unit(W - E)
    dm = A_unit(d1 + d2)
    rg = [dict(c=U - d1 * 0.15, r=(0.108, 0.104), dir=d1, bone={"chest": 0.6, "shoulder.L": 0.4}), dict(c=U - d1 * 0.02, r=(0.130, 0.122), dir=d1, bone={"shoulder.L": 0.55, "upperarm.L": 0.45}), dict(c=U + d1 * 0.16, r=(0.116, 0.110), dir=d1, bone="upperarm.L"), dict(c=U + d1 * 0.42, r=0.092, dir=d1, bone="upperarm.L"),
          dict(c=E - d1 * 0.10, r=0.088, dir=d1, bone={"upperarm.L": 0.85, "forearm.L": 0.15}), dict(c=E, r=0.094, dir=dm, bone={"upperarm.L": 0.5, "forearm.L": 0.5}), dict(c=E + d2 * 0.12, r=0.086, dir=d2, bone={"upperarm.L": 0.1, "forearm.L": 0.9}),
          dict(c=E + (W - E) * 0.62, r=0.078, dir=d2, bone="forearm.L")]
    add("sleeve", S.loft(rg, 0, 13, angle=50), mir=True)
    # ข้อมือพับใหญ่บานออก แถบทองเหลืองสองแถบ
    q = lambda t: E + (W - E) * t
    cf = [(0.50, 0.090, 3), (0.515, 0.128, 3), (0.60, 0.131, 22), (0.635, 0.134, 3), (0.70, 0.136, 22), (0.735, 0.139, 3), (0.930, 0.156, 3), (0.930, 0.118, 7), (0.80, 0.090, 7)]
    ch = S.loft([dict(c=q(t), r=(r, r * 0.94), dir=d2) for t, r, _ in cf], 3, 15, angle=30, cap=(False, True))
    ch.fslot = [s for i in range(len(cf) - 1) for s in [cf[i + 1][2]] * 15] + [7]
    add("sleeve", ch, bone="forearm.L", mir=True)
    for T_, sx, bn in ((lambda p: tuple(RG @ np.asarray(p, float) + GR), 1, "hand.R"), (lambda p: tuple(LG @ np.asarray(p, float) + GL), -1, "hand.L")):
        o = S.Sculpt(4, voxel=0.0155, adapt=0.35, wsoft=0.02)
        grab(o, T_, sx, bn, k=1.9, r=0.0285, gap=0.059, bar=0.031, wrist=0.116, blend=0.009)
        m.sculpt(o, tris=440, field=False)
    # ขากางเกงผอม รองเท้าบูตหนังหัวแหลม
    hp, kn, an = J["thigh.L"], J["shin.L"], J["foot.L"]
    t = S.Sculpt(2, voxel=0.024, adapt=0.35, wsoft=0.04)
    t.add(S.ell((0, 0.0, 2.10), (0.200, 0.150, 0.16)), 0.05, "hips")
    t.add(S.cone(hp + (0.012, 0, -0.02), kn + (0, 0, 0.04), 0.122, 0.080), 0.05, "thigh.L", mir=True)
    t.add(S.cone(kn + (0, 0, 0.04), kn * 0.55 + an * 0.45, 0.080, 0.080), 0.03, "shin.L", mir=True)
    m.sculpt(t, tris=360)
    b = S.Sculpt(21, voxel=0.019, adapt=0.35, wsoft=0.03)
    b.add(S.cone(kn + (0, 0.004, -0.14), kn * 0.45 + an * 0.55, 0.106, 0.096), 0.02, "shin.L", mir=True)
    b.add(S.cone(kn * 0.45 + an * 0.55, an + (0, 0.0, 0.02), 0.096, 0.070), 0.04, "shin.L", mir=True)
    b.add(S.ell(an + (0.002, 0.010, -0.075), (0.074, 0.105, 0.080)), 0.04, "foot.L", mir=True)
    b.add(S.cone(an + (0.004, -0.06, -0.090), an + (0.012, -0.360, -0.128), 0.074, 0.028), 0.05, "foot.L", mir=True)
    b.cut(S.halfspace((0, 0, 0), (0, 0, 1)), 0.004)
    m.sculpt(b, tris=420)
    add("boot", lathe([(0.112, -0.02), (0.122, 0.0), (0.118, 0.030)], 22, 10, tuple(kn + (0, 0.004, -0.145)), axis=(0, 0, 1), fslots=[21, 22]), bone="shin.L", mir=True)
    for sx in (-1, 1):
        add("boot", S.bbox((an[0] * sx, 0.092, 0.030), (0.052, 0.050, 0.030), 7, 0.008), bone="foot.L" if sx > 0 else "foot.R")


def chain_run(pts, n, L=0.105, W=0.062, r=0.0135, slot=8):
    """โซ่ตามเส้นโค้ง ข้อสลับระนาบ"""
    P = S.catmull(pts, n + 1)
    out = []
    for i in range(n):
        a, b = P[i], P[i + 1]
        d = A_unit(b - a)
        u = np.array([0, 0, 1.0]) if abs(d[2]) < 0.8 else np.array([0, 1.0, 0])
        nr = A_unit(np.cross(d, u))
        if i % 2:
            nr = np.cross(d, nr)
        out.append((link((a + b) / 2, d, nr, np.linalg.norm(b - a) * 1.42, W, r, slot), (a + b) / 2))
    return out


def lantern(add):
    """โซ่ตะเกียงข้างเอวซ้าย"""
    for i, (c, p) in enumerate(chain_run([LAN[0], LAN[1], LAN[2], tuple(np.array(LAN[2]) - (0, 0, 0.05))], 6)):
        k = min(int((LAN[0][2] - p[2]) / (LAN[0][2] - LAN[2][2]) * 2 + 1), 2)
        add("chain", c, bone=f"lan{k}")
    x, y, z = LAN[2]
    b = "lan3"
    add("lantern", lathe([(0.0, -0.420), (0.105, -0.410), (0.112, -0.372), (0.082, -0.358)], 21, 8, (x, y, z)), bone=b)
    add("lantern", lathe([(0.082, -0.360), (0.092, -0.270), (0.076, -0.168)], 24, 8, (x, y, z), angle=60), bone=b)
    add("lantern", lathe([(0.082, -0.172), (0.118, -0.160), (0.070, -0.095), (0.052, -0.070), (0.060, -0.055), (0.0, -0.030)], 22, 8, (x, y, z), fslots=[22, 21, 7, 22, 22]), bone=b)
    for i in range(4):
        a = TAU * (i + 0.5) / 4
        add("lantern", S.pipe([(x + 0.104 * math.cos(a), y + 0.104 * math.sin(a), z - 0.385), (x + 0.110 * math.cos(a), y + 0.110 * math.sin(a), z - 0.270), (x + 0.100 * math.cos(a), y + 0.100 * math.sin(a), z - 0.155)], 0.010, 22, 3, 3, cap=False), bone=b)
    # โซ่นกหวีดคล้องอก + นกหวีดทองเหลือง
    for pts, n in (([(-0.300, -0.135, 2.990), (-0.285, -0.250, 2.700), (-0.105, -0.292, 2.530)], 6), ([(-0.300, -0.135, 2.990), (-0.120, -0.270, 2.560), (0.150, -0.262, 2.690)], 8)):
        for c, p in chain_run(pts, n, W=0.050, r=0.011, slot=22):
            add("chain", c, bone="chest")
    w = "prop.whistle"
    x, y, z = BONES[w][1]
    add("whistle", lathe([(0.0, -0.050), (0.052, -0.046), (0.052, 0.046), (0.0, 0.050)], 22, 9, (x, y - 0.005, z - 0.055), axis=(1, 0, 0), angle=30), bone=w)
    add("whistle", S.bbox((x, y - 0.075, z - 0.018), (0.034, 0.062, 0.016), 22, 0.0), bone=w)
    add("whistle", S.bbox((x, y - 0.040, z + 0.001), (0.024, 0.014, 0.004), 7, 0.0), bone=w)


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = Model(NAME, PAL, ao=0.62, ao_scale=2.4)
    cnt = {}

    def add(tag, ch, **kw):
        m.add(ch, **kw)
        cnt[tag] = cnt.get(tag, 0) + M._tri_count(ch.f) * (2 if kw.get("mir") else 1)

    # ก้อนตัวแทนสำหรับเงาอม (ไม่กลายเป็นเมช)
    px = S.Sculpt(0, voxel=0.03)
    px.add(S.ell((0, 0.0, 2.74), (0.40, 0.21, 0.30)), 0.05, "chest")
    px.add(S.cone((0, 0, 2.55), (0, 0, 2.10), 0.24, 0.17), 0.08, "spine")
    px.add(S.cone((0, 0.02, 2.05), (0, 0.06, 1.10), 0.19, 0.42), 0.05, "hips")
    px.add(S.ell((0, 0.02, ZC), (0.32, 0.17, 0.32)), 0.02, "head")
    px.add(S.cone(J["upperarm.L"], J["forearm.L"], 0.10, 0.08), 0.03, "upperarm.L", mir=True)
    m.field.append(px)
    coat(m, add)
    limbs(m, add)
    add("neck", lathe([(0.080, 3.00), (0.070, 3.12), (0.092, 3.20), (0.060, 3.27)], 7, 9), bone="neck")
    i0 = len(m.chunks)
    head(add)
    for c in m.chunks[i0:]:                            # หัวใหญ่ขึ้นเล็กน้อยให้หน้าปัดอ่านออกจากไกล
        c.v = (c.v - np.array((0, 0, 3.205), np.float32)) * np.float32(HEAD) + np.array((0, 0, 3.205), np.float32)
    lantern(add)
    for c in minute_hand():
        add("minute", HU.hold(c, BONES, ".R"), bone="grip.R")
    for c in hour_hand():
        add("hour", HU.hold(c, BONES, ".L"), bone="grip.L")
    ob = m.build(rig)
    if os.environ.get("TRIS"):
        print("ชิ้นส่วน", cnt, "รวมงานแข็ง", sum(cnt.values()))
    if ob.data.validate(verbose=False):
        print("เมชมีหน้าเสีย")
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, META)
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


STRIDE, DUTY, STEP = 2.05, 0.56, 1.0
META = dict(height=4.0, radius=0.7, eye=3.58, walkSpeed=round(STRIDE / (DUTY * STEP), 2), boss=True, attacks=dict(
    cut=dict(dur=2.07, hit=[1.0], shape="arc", range=4.6, arc=170, lunge=0.8),
    cross=dict(dur=2.4, hit=[1.0, 1.4], shape="arc", range=4.3, arc=190, lunge=0.6),
    sweep=dict(dur=2.4, hit=[1.17], shape="sweep", range=4.2, arc=360),
    whistle=dict(dur=2.4, hit=[1.03], shape="aoe", range=15, count=10, delay=0.9, radius=2.0),
    dash=dict(dur=2.3, hit=[1.0], shape="charge", range=13, width=2.2, time=0.5),
    stopwatch=dict(dur=3.0, hit=[1.33], shape="circle", range=8.0)))


class Clockwork(Guard):
    def turned(self, d, yaw):
        """หมุนทั้งท่ารอบแกนตั้ง (ใช้ตอนหมุนตัวหลายรอบ)"""
        d = dict(d)
        a = math.radians(yaw)
        rot = lambda v: (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a), v[2])
        for k in ("hip", "rf", "lf"):
            d[k] = rot(d[k])
        d["hrot"] = (d["hrot"][0] + yaw,) + tuple(d["hrot"][1:])
        for k in ("rfr", "lfr"):
            d[k] = (d[k][0] + yaw, d[k][1])
        return d


def tick(x, n, back=0.35):
    """ค่าเดินเป็นจังหวะเข็มวินาที: x 0..1 -> 0..n กระโดดทีละขั้นมีดีดกลับ"""
    y = x * n
    k = math.floor(y)
    f = y - k
    e = min(f / 0.22, 1.0)
    return k + (1 - (1 - e) ** 3) + back * math.sin(math.pi * e) * (1 - e)


def animate(rig):
    H = Clockwork(rig)
    cap = lambda b, r: (b, BONES[b][1], b, BONES[b][2], r)
    legs = [cap("thigh.L", 0.17), cap("thigh.R", 0.17), cap("shin.L", 0.15), cap("shin.R", 0.15)]
    skirt = Sway([[f"{n}{i}" for i in (1, 2, 3, 4)] for n, _ in COLS], freq=(10.5, 8.5, 7.0, 5.5), drag=1.9, grav=6.0, link=True, ring=False, limit=80, floor=0.04, caps=legs)
    lan = Sway([["lan1", "lan2", "lan3"]], freq=(2.0, 1.2, 1.0), drag=0.8, floor=0.05, caps=[(a, b, c, d, r + 0.10) for a, b, c, d, r in legs])
    H.setup([skirt, lan], dict(key=[("key", (0, 1, 0), 1.0)]))
    H.ball = 0.37 / H.scale
    H.follow = [("epL", "upperarm.L", 0.40), ("epR", "upperarm.R", 0.40)]
    P, K, mg, T = H.at, A.K, A.merge, H.turned
    # แปดโมงยี่สิบ: เข็มสองเล่มชี้เฉียงลงสองข้าง
    B = P(HIP=(0, 0, -0.07), hrot=(0, 2, 0), chest=(0, 1, 0), head=(0, 1, 0), RW=(0.64, 0.42, -0.55), RA=(-0.5, 0.25, -0.35), RH=(0.90, 0.10, 1.97), RE=(1, -0.6, -0.1),
          LW=(-0.62, 0.42, -0.62), LA=(0.5, 0.25, -0.35), LH=(-0.90, 0.10, 1.95), LE=(-1, -0.6, -0.1), RF=(0.21, -0.08, -18), LF=(-0.21, 0.12, 14), key=(0.0,))
    if os.environ.get("POSES"):
        li = [B]
        H.clip("idle", [K(i * 0.5, "hold", base=q) for i, q in enumerate(li)] + [K(len(li) * 0.5, "hold", base=li[-1])])
        return H

    def idle(p):
        s, c = math.sin(TAU * p), math.cos(TAU * p)
        t = tick(p, 4)
        d = dict(B)
        d["hip"] = (B["hip"][0], B["hip"][1], B["hip"][2] - 0.007 * (0.5 + 0.5 * s))
        d["chest"] = (1.0 * s, 1 - 1.4 * c, 0)
        sw = lambda a: float(np.interp(t, range(6), [a[i % 4] for i in range(6)]))
        d["head"] = (sw((0, 9, 0, -9)), 1 + sw((0, 2, 0, 2)), sw((-4, 4, -4, 4)))          # เอียงหัวทีละจังหวะวินาที
        d["rh"] = tuple(np.array(B["rh"]) + (0.004 * s, 0, 0.008 * math.sin(TAU * p - 0.8)))
        d["lh"] = tuple(np.array(B["lh"]) - (0.004 * s, 0, 0.008 * math.sin(TAU * p - 1.1)))
        d["key"] = (90.0 * t,)
        return d

    H.func("idle", 2.4, idle, wind=(0.5, -0.3, 0))
    B = {**H.zero, **A.DEFAULT, **B, **idle(0.0)}

    # เดิน: ก้าวยาวไถลเงียบ หัวนิ่งสนิท เข็มลู่หลัง ชายโค้ตปลิว
    M0 = P(B, HIP=(0, 0.04, -0.17), hrot=(0, 13, 0), chest=(0, 9, 0), head=(0, -22, 0), RW=(0.42, -0.78, -0.40), RA=(-0.3, 0.3, -0.9), RH=(0.88, -0.10, 1.98), RE=(1, -0.5, 0.2),
           LW=(-0.42, -0.78, -0.40), LA=(0.3, 0.3, -0.9), LH=(-0.88, -0.10, 1.98), LE=(-1, -0.5, 0.2))

    def move(p):
        c, s = math.cos(TAU * p), math.sin(TAU * p)
        (rf, rfr), (lf, lfr) = H.gaitfoot(p, STRIDE, 0.24, DUTY, 0.070, -6, 40, 12), H.gaitfoot(p + 0.5, STRIDE, 0.24, DUTY, -0.070, 6, 40, 12)
        b2 = math.cos(2 * TAU * (p - 0.05))
        return mg(M0, hip=(-0.018 * math.sin(TAU * (p + 0.02)), 0.02, -0.082 - 0.020 * b2), hrot=(10 * c, 13, -2.5 * s), chest=(-14 * c, 9 + 1.5 * b2, 3 * s), head=(4 * c, -22 - 1.5 * b2, 0),
                  rh=(M0["rh"][0], M0["rh"][1] - 0.06 * c, M0["rh"][2] + 0.01 * b2), lh=(M0["lh"][0], M0["lh"][1] + 0.06 * c, M0["lh"][2] + 0.01 * b2), rf=rf, rfr=rfr, lf=lf, lfr=lfr, key=(180.0 * tick(p, 2) / 2,))

    H.func("move", STEP, move, wind=(0, -META["walkSpeed"] * 0.55, 0.2))

    # ---- cut: เงื้อเข็มยาวเหนือไหล่ เข็มสั้นเล็งเป้า -> ก้าวฟันเฉียงลงซ้าย
    a0 = P(B, HIP=(0.05, -0.10, -0.14), hrot=(-22, 0, 2), chest=(-20, 0, 2), head=(38, 0, -4), RH=(1.20, -0.15, 2.75), RW=(0.70, -0.45, 0.55), RA=(-0.4, 0.45, 0.6), RE=(1, -0.5, 0.1),
           LH=(-0.70, 0.75, 2.30), LW=(0.10, 0.95, 0.10), LA=(0.4, 0.1, -0.9), LE=(-1, 0, -0.4), RF=(0.26, -0.32, -44), LF=(-0.20, 0.34, 4), key=(200.0,))
    a1 = P(a0, HIP=(0.07, -0.24, -0.20), hrot=(-32, -7, 3), chest=(-30, -10, 4), head=(58, 10, -6), RH=(0.72, -0.42, 3.62), RW=(0.42, -0.60, 0.68), RA=(-0.82, 0.05, 0.50), RE=(1, 0.0, 0.2),
           LH=(-0.52, 0.98, 2.48), LW=(0.12, 0.95, 0.20), RF=(0.28, -0.48, -52), LF=(-0.20, 0.46, 2, -12), key=(560.0,))
    a2 = P(a1, HIP=(0.07, -0.29, -0.23), chest=(-34, -12, 4), head=(63, 13, -7), RH=(0.70, -0.55, 3.66), RW=(0.42, -0.70, 0.56), RA=(-0.78, 0.05, 0.58), key=(720.0,))
    s1 = P(B, HIP=(0.02, 0.20, -0.22), hrot=(-6, 12, 0), chest=(-8, 10, 0), head=(12, -14, 0), RH=(0.62, 0.90, 3.20), RW=(0.34, 0.66, 0.68), RA=(-0.25, 0.70, -0.60), RE=(1, 0, 0), LH=(-0.80, 0.45, 2.15), LW=(-0.40, 0.70, -0.30), LA=(0.5, 0, -0.8), LE=(-1, -0.3, 0),
           RF=(0.22, 0.20, -18, 8, 0.16), LF=(-0.20, 0.46, 6), key=(720.0,))
    s2 = P(s1, HIP=(0, 0.42, -0.40), hrot=(12, 18, 0), chest=(14, 16, 0), head=(-18, -26, 0), RH=(0.10, 1.40, 2.05), RW=(-0.10, 0.96, -0.24), RA=(-0.60, -0.22, -0.75), LH=(-0.95, 0.05, 2.20), LW=(-0.60, 0.10, -0.55), RF=(0.20, 0.86, -8), LF=(-0.24, -0.10, 22, 22))
    s3 = P(s2, HIP=(-0.03, 0.46, -0.46), hrot=(24, 18, -2), chest=(30, 14, -3), head=(-44, -22, 2), RH=(-0.62, 1.00, 1.55), RW=(-0.86, 0.32, -0.30), RA=(-0.40, -0.80, -0.35), RE=(0.9, 0.5, 0.2), LH=(-1.05, -0.30, 2.30), LF=(-0.24, -0.10, 26, 28))
    s4 = P(s3, HIP=(-0.04, 0.46, -0.45), hrot=(28, 17, -3), chest=(38, 12, -4), head=(-54, -18, 3), RH=(-0.72, 0.80, 1.60), RW=(-0.88, -0.22, -0.28), RA=(0.15, -0.95, -0.2))
    r1 = P(B, HIP=(0, 0.18, -0.20), hrot=(8, 8, 0), chest=(10, 6, 0), head=(-14, -8, 0), RH=(0.62, 0.85, 1.95), RW=(0.25, 0.90, -0.40), RA=(-0.6, 0.0, -0.6), LH=(-0.95, 0.10, 2.0), RF=(0.21, 0.36, -14, 6, 0.10), LF=(-0.21, 0.0, 18, 6))
    H.clip("cut", [K(0, base=B), K(0.35, "io", base=a0), K(0.70, "out", base=a1), K(0.90, "io", base=a2), K(0.9667, "in", base=s1), K(1.0, "lin", base=s2), K(1.0667, "lin", base=s3), K(1.20, "out", base=s4), K(1.36, "io", base=mg(s4, key=(740.0,))),
                   K(1.70, "io", base=r1), K(2.0667, "io", base=mg(B, key=(720.0,)))])

    # ---- cross: กางแขนสุดปีก -> ไขว้ฟันเข้าใน -> สลัดเปิดออก
    c0 = P(B, HIP=(0, -0.10, -0.16), hrot=(0, -2, 0), chest=(0, -4, 0), head=(0, 6, 0), RH=(1.42, -0.10, 2.80), RW=(0.80, -0.35, 0.48), RA=(-0.35, 0.5, 0.7), RE=(1, -0.5, -0.2), LH=(-1.42, -0.10, 2.80), LW=(-0.80, -0.35, 0.48), LA=(0.35, 0.5, 0.7), LE=(-1, -0.5, -0.2),
           RF=(0.24, -0.30, -30), LF=(-0.22, 0.26, 8), key=(200.0,))
    c1 = P(c0, HIP=(0, -0.24, -0.26), hrot=(0, -8, 0), chest=(0, -14, 0), head=(0, 18, 0), RH=(1.28, -0.55, 3.16), RW=(0.66, -0.45, 0.60), RA=(-0.66, 0.05, 0.75), LH=(-1.28, -0.55, 3.16), LW=(-0.66, -0.45, 0.60), LA=(0.66, 0.05, 0.75), RF=(0.26, -0.44, -34), LF=(-0.22, 0.34, 6, -10), key=(640.0,))
    c2 = P(c1, HIP=(0, -0.28, -0.29), chest=(0, -17, 0), head=(0, 22, 0), RH=(1.24, -0.64, 3.18), LH=(-1.24, -0.64, 3.18), key=(720.0,))
    x1 = P(B, HIP=(0, 0.16, -0.30), hrot=(0, 12, 0), chest=(0, 10, 0), head=(0, -18, 0), RH=(0.85, 1.05, 2.60), RW=(0.45, 0.88, 0.10), RA=(-0.85, 0.45, -0.3), RE=(1, 0, 0), LH=(-0.85, 1.05, 2.70), LW=(-0.45, 0.88, 0.14), LA=(0.85, 0.45, -0.3), LE=(-1, 0, 0),
           RF=(0.24, 0.10, -16, 6, 0.14), LF=(-0.22, 0.34, 8), key=(720.0,))
    x2 = P(x1, HIP=(0, 0.40, -0.42), hrot=(0, 18, 0), chest=(0, 18, 0), head=(0, -30, 0), RH=(-0.22, 1.30, 1.95), RW=(-0.66, 0.70, -0.26), RA=(-0.70, -0.62, -0.3), RE=(1, 0.3, -0.3), LH=(0.24, 1.20, 2.22), LW=(0.66, 0.70, -0.20), LA=(0.70, -0.62, -0.3), LE=(-1, 0.3, -0.3), RF=(0.22, 0.74, -8), LF=(-0.24, -0.06, 18, 18))
    x3 = P(x2, HIP=(0, 0.44, -0.46), chest=(0, 22, 0), head=(0, -34, 0), RH=(-0.50, 0.98, 1.88), RW=(-0.92, 0.28, -0.22), RA=(-0.28, -0.92, -0.2), LH=(0.50, 0.90, 2.20), LW=(0.92, 0.28, -0.12), LA=(0.28, -0.92, -0.2))
    x4 = P(x3, HIP=(0, 0.40, -0.48), chest=(0, 26, 0), head=(0, -36, 0), RH=(-0.56, 0.80, 1.92), RW=(-0.94, 0.05, -0.20), LH=(0.56, 0.72, 2.22), LW=(0.94, 0.05, -0.10), RF=(0.22, 0.74, -8), LF=(-0.24, 0.06, 14, 12))
    y1 = P(B, HIP=(0, 0.52, -0.42), hrot=(0, 12, 0), chest=(0, 6, 0), head=(0, -16, 0), RH=(0.62, 1.30, 2.25), RW=(0.12, 0.98, 0.05), RA=(-0.98, 0.12, 0.0), RE=(1, 0, -0.2), LH=(-0.62, 1.25, 2.45), LW=(-0.12, 0.98, 0.10), LA=(0.98, 0.12, 0.0), LE=(-1, 0, -0.2), RF=(0.22, 0.74, -10), LF=(-0.24, 0.40, 10, 10, 0.10))
    y2 = P(y1, HIP=(0, 0.58, -0.34), hrot=(0, 4, 0), chest=(0, -8, 0), head=(0, 4, 0), RH=(1.36, 0.62, 2.35), RW=(0.95, 0.10, 0.18), RA=(-0.10, 0.95, 0.0), RE=(1, -0.4, -0.3), LH=(-1.36, 0.62, 2.45), LW=(-0.95, 0.10, 0.22), LA=(0.10, 0.95, 0.0), LE=(-1, -0.4, -0.3), LF=(-0.24, 0.92, 6))
    y3 = P(y2, HIP=(0, 0.58, -0.30), chest=(0, -14, 0), head=(0, 12, 0), RH=(1.34, 0.10, 2.55), RW=(0.80, -0.48, 0.32), RA=(0.15, 0.75, 0.55), LH=(-1.34, 0.10, 2.65), LW=(-0.80, -0.48, 0.36), LA=(-0.15, 0.75, 0.55))
    r2 = P(B, HIP=(0, 0.26, -0.18), hrot=(0, 5, 0), chest=(0, 3, 0), RH=(1.10, 0.25, 2.10), RW=(0.80, 0.30, -0.30), LH=(-1.10, 0.25, 2.15), LW=(-0.80, 0.30, -0.30), RF=(0.21, 0.26, -14, 6, 0.10), LF=(-0.21, 0.42, 10))
    H.clip("cross", [K(0, base=B), K(0.35, "io", base=c0), K(0.70, "out", base=c1), K(0.90, "io", base=c2), K(0.9667, "in", base=x1), K(1.0, "lin", base=x2), K(1.0667, "out", base=x3), K(1.27, "io", base=x4), K(1.3667, "in", base=y1), K(1.40, "lin", base=mg(y1, **{k: tuple((np.asarray(y1[k], float) + np.asarray(y2[k], float)) / 2) for k in ("hip", "rh", "lh", "rw", "lw", "ra", "la", "chest", "hrot", "lf")})),
                     K(1.4667, "out", base=y2), K(1.62, "out", base=y3), K(1.78, "io", base=mg(y3, chest=(0, -11, 0))), K(2.06, "io", base=r2), K(2.40, "io", base=mg(B, key=(720.0,)))])

    # ---- sweep: ย่อต่ำบิดตัว เข็มยาวเรียดพื้น -> หมุนครบรอบ
    g0 = P(B, HIP=(0.02, -0.02, -0.50), hrot=(-20, 14, 0), chest=(-26, 14, 0), head=(42, -18, 0), RH=(1.20, -0.35, 1.45), RW=(0.70, -0.70, -0.10), RA=(0.70, 0.70, 0), RE=(1, -0.4, 0.4), LH=(-0.70, 0.80, 2.05), LW=(0.15, 0.85, 0.45), LA=(0.4, 0.3, -0.8), LE=(-1, 0, -0.2),
           RF=(0.34, -0.20, -44), LF=(-0.30, 0.30, 4), key=(200.0,))
    g1 = P(g0, HIP=(0.04, -0.06, -0.86), hrot=(-44, 20, 0), chest=(-40, 20, 0), head=(78, -28, -4), RH=(0.86, -0.92, 1.02), RW=(0.14, -0.97, -0.16), RA=(0.97, 0.14, 0), LH=(-0.40, 0.95, 1.70), LW=(0.35, 0.80, 0.45), RF=(0.44, -0.30, -60), LF=(-0.40, 0.36, -6), key=(640.0,))
    g2 = P(g1, HIP=(0.04, -0.07, -0.90), chest=(-44, 21, 0), head=(82, -29, -4), RH=(0.78, -0.98, 1.00), RW=(0.04, -0.98, -0.16), RA=(0.98, 0.04, 0), key=(720.0,))
    G = P(B, HIP=(0.0, 0.0, -0.86), hrot=(0, 20, 0), chest=(0, 18, 0), head=(0, -26, 0), RH=(1.32, 0.42, 0.98), RW=(0.96, 0.20, -0.17), RA=(-0.2, 0.96, 0), RE=(1, -0.5, 0.4), LH=(-1.10, -0.50, 2.15), LW=(-0.55, -0.55, 0.60), LA=(-0.4, -0.3, -0.8), LE=(-1, -0.5, 0.2),
          RF=(0.42, 0.10, -24, 8), LF=(-0.40, -0.10, 20, 14), key=(720.0,))
    Gf = P(G, chest=(22, 16, 0), head=(-26, -22, 0), RH=(1.18, 0.78, 1.00), RW=(0.84, 0.52, -0.15), RA=(-0.52, 0.84, 0), LH=(-1.16, -0.30, 2.15), LW=(-0.62, -0.40, 0.66))
    g5 = P(B, HIP=(0.0, 0.06, -0.52), hrot=(0, 12, 0), chest=(0, 10, 0), head=(0, -18, 0), RH=(1.15, 0.30, 1.40), RW=(0.85, 0.35, -0.28), LH=(-1.0, 0.0, 2.05), LW=(-0.75, 0.1, -0.1), RF=(0.30, 0.04, -20), LF=(-0.28, 0.06, 16), key=(720.0,))
    H.clip("sweep", [K(0, base=B), K(0.40, "io", base=g0), K(0.80, "out", base=g1), K(1.0, "io", base=g2), K(1.0667, "in", base=T(G, 40)), K(1.10, "lin", base=T(G, 110)), K(1.1667, "lin", base=T(G, 235)), K(1.2333, "lin", base=T(G, 335)), K(1.40, "out", base=T(Gf, 405)),
                     K(1.58, "io", base=T(P(Gf, HIP=(0.0, 0.01, -0.83)), 408)), K(1.95, "io", base=T(g5, 380)), K(2.40, "io", base=mg(T(B, 360), key=(720.0,)))])

    # ---- whistle: ยกนกหวีดขึ้นจ่อหน้าปัด ชูเข็มยาวเป็นสัญญาณ -> เป่าพร้อมสับเข็มลงชี้เป้า
    wv = lambda k: {"loc:prop.whistle": tuple(np.array([0.0, 0.0, 0.0]) + k * WH)}
    W0 = np.array([-0.02, -0.42, 3.24]) - np.array(BONES["prop.whistle"][1])
    WH = rig.rest["prop.whistle"].T @ W0
    w0 = P(B, HIP=(0, -0.06, -0.12), hrot=(6, 0, 0), chest=(4, -4, 0), head=(-6, 4, 0), RH=(1.05, 0.05, 2.90), RW=(0.45, -0.10, 0.88), RA=(-0.75, 0.4, 0.45), RE=(1, -0.5, 0.1), LH=(-0.34, 0.62, 2.90), LW=(-0.66, 0.22, 0.72), LA=(0.72, 0.1, 0.66), LE=(-1, 0.1, -0.6), RF=(0.22, -0.20, -24), LF=(-0.21, 0.18, 10), key=(180.0,))
    w1 = P(w0, HIP=(0, -0.12, -0.06), hrot=(4, -5, 0), chest=(2, -13, 0), head=(-4, 14, 0), RH=(0.62, 0.05, 3.92), RW=(0.06, -0.12, 0.99), RA=(-0.99, 0.0, 0.06), LH=(-0.15, 0.68, 3.22), LW=(-0.68, 0.20, 0.70), LA=(0.70, 0.1, 0.66), key=(540.0,))
    w2 = P(w1, chest=(2, -16, 0), head=(-4, 18, 0), RH=(0.60, 0.00, 3.95), RW=(0.06, -0.20, 0.97), key=(720.0,))
    w3 = P(B, HIP=(0, 0.26, -0.26), hrot=(4, 13, 0), chest=(6, 14, 0), head=(-8, -14, 0), RH=(0.36, 1.40, 2.62), RW=(0.02, 0.98, -0.10), RA=(0, -0.10, -0.98), RE=(1, 0, -0.2), LH=(-0.15, 1.00, 2.99), LW=(-0.72, 0.10, 0.68), LA=(0.68, 0.1, 0.70), LE=(-1, 0.2, -0.6), RF=(0.22, 0.46, -10), LF=(-0.22, -0.02, 18, 10), key=(720.0,))
    w4 = P(w3, HIP=(0, 0.28, -0.28), chest=(6, 17, 0), head=(-8, -16, 0), RH=(0.36, 1.42, 2.56), RW=(0.02, 0.97, -0.13))
    H.clip("whistle", [K(0, base=B, fk=wv(0)), K(0.35, "io", base=w0, fk=wv(1)), K(0.62, "out", base=w1, fk=wv(1)), K(0.92, "io", base=w2, fk=wv(1)), K(1.0333, "in", base=w3, fk=wv(1)), K(1.12, "out", base=w4, fk=wv(1)), K(1.50, "io", base=mg(w4, chest=(6, 15, 0)), fk=wv(1)),
                       K(1.90, "io", base=P(B, HIP=(0, 0.10, -0.14), RH=(0.72, 0.80, 2.15), RW=(0.30, 0.85, -0.35), LH=(-0.80, 0.50, 2.45), LW=(-0.92, 0.3, 0.05), LA=(0.1, 0.4, 0.8), RF=(0.21, 0.18, -14, 4, 0.08), LF=(-0.21, 0.08, 14), key=(720.0,)), fk=wv(0.4)), K(2.40, "io", base=mg(B, key=(720.0,)), fk=wv(0))])

    # ---- dash: ย่อเก็บเข็มยาวข้างเอว เล็งแนวราง -> พุ่งแทงตัวตรงเหมือนหัวขบวน -> เบรก
    d0 = P(B, HIP=(0.04, -0.12, -0.42), hrot=(-34, 10, 0), chest=(-26, 10, 0), head=(56, -14, -4), RH=(0.84, -0.42, 2.10), RW=(-0.05, 0.99, 0.05), RA=(0.3, 0.05, -0.95), RE=(0.8, -0.9, 0.3), LH=(-0.35, 1.05, 2.25), LW=(0.80, 0.50, 0.25), LA=(0.1, 0.4, -0.9), LE=(-1, 0.2, -0.3),
           RF=(0.30, -0.45, -58), LF=(-0.20, 0.48, 2), key=(200.0,))
    d1 = P(d0, HIP=(0.05, -0.30, -0.66), hrot=(-44, 14, 0), chest=(-32, 14, 0), head=(72, -20, -6), RH=(0.72, -0.78, 1.95), RW=(-0.10, 0.99, 0.04), LH=(-0.18, 1.02, 2.05), RF=(0.32, -0.66, -64), LF=(-0.20, 0.52, 0), key=(640.0,))
    d2 = P(d1, HIP=(0.05, -0.35, -0.70), chest=(-34, 15, 0), head=(75, -21, -6), RH=(0.70, -0.84, 1.95), key=(720.0,))
    D0 = P(B, HIP=(0.0, 0.35, -0.62), hrot=(14, 34, 0), chest=(26, 18, 0), head=(-36, -46, 0), RH=(0.08, 1.95, 1.86), RW=(0.0, 1.0, -0.02), RA=(0.2, 0.0, -0.98), RE=(1, 0, -0.2), LH=(-0.98, -0.35, 2.10), LW=(-0.42, -0.88, 0.10), LA=(0.2, 0.1, -0.95), LE=(-1, -0.4, 0.2), key=(720.0,))
    d5 = P(B, HIP=(0.0, 0.18, -0.52), hrot=(-6, 2, 0), chest=(-4, 0, 0), head=(8, -2, 0), RH=(1.10, 0.95, 2.25), RW=(0.85, 0.50, 0.10), RA=(-0.5, 0.8, 0), LH=(-1.10, 0.45, 2.20), LW=(-0.85, 0.40, -0.10), RF=(0.24, 0.62, -12, -8), LF=(-0.30, -0.36, 34, 14), key=(720.0,))
    dash = META["attacks"]["dash"]
    t0, t1, TT = dash["hit"][0], dash["hit"][0] + dash["time"], dash["dur"]

    def run(p, c):
        t = p * TT
        w = smooth(t0 - 0.05, t0 + 0.04, t) * (1 - smooth(t1 - 0.02, t1 + 0.10, t))
        if w > 0:
            q = (t - t0) / 0.34 + 0.05
            (rf, rfr), (lf, lfr) = H.gaitfoot(q, 2.7, 0.34, 0.42, 0.075, -10, 55, 6), H.gaitfoot(q + 0.5, 2.7, 0.34, 0.42, -0.075, 10, 55, 6)
            for k, v in (("rf", rf), ("rfr", rfr), ("lf", lf), ("lfr", lfr)):
                c[k] = tuple(np.asarray(c[k], float) * (1 - w) + np.asarray(v, float) * w)
        return c

    H.clip("dash", [K(0, base=B), K(0.40, "io", base=d0), K(0.75, "out", base=d1), K(0.9333, "io", base=d2), K(1.0, "in", base=D0), K(t1 - 0.03, "lin", base=mg(D0, hip=(D0["hip"][0], D0["hip"][1], D0["hip"][2] - 0.01))), K(t1 + 0.12, "out", base=d5), K(1.84, "io", base=mg(d5, hip=(d5["hip"][0], d5["hip"][1], d5["hip"][2] + 0.03))),
                    K(TT, "io", base=mg(B, key=(720.0,)))], over=run, wind=(0, -1.0, 0))

    # ---- stopwatch: เข็มสองเล่มซ้อนกันตรงเที่ยง กุญแจหมุนจี๋ -> ปักพื้น ทุกอย่างหยุดนิ่ง
    p0 = P(B, HIP=(0, -0.04, -0.14), hrot=(0, 0, 0), chest=(0, -4, 0), head=(0, 4, 0), RH=(1.05, 0.30, 2.95), RW=(0.55, 0.15, 0.82), RA=(-0.82, 0.1, 0.55), RE=(1, -0.3, 0.1), LH=(-1.05, 0.30, 2.95), LW=(-0.55, 0.15, 0.82), LA=(0.82, 0.1, 0.55), LE=(-1, -0.3, 0.1), RF=(0.26, -0.08, -20), LF=(-0.26, 0.04, 20), key=(120.0,))
    p1 = P(p0, HIP=(0, -0.08, 0.02), hrot=(0, -5, 0), chest=(0, -10, 0), head=(0, 6, 0), RH=(0.56, 0.12, 3.86), RW=(-0.20, -0.04, 0.98), RA=(-1, 0, 0), RE=(1, 0.2, 0), LH=(-0.56, 0.16, 3.86), LW=(0.24, 0.02, 0.97), LA=(1, 0, 0), LE=(-1, 0.2, 0), key=(480.0,))
    p2 = P(p1, HIP=(0, -0.10, 0.03), chest=(0, -12, 0), head=(0, 8, 0), RH=(0.55, 0.08, 3.92), LH=(-0.55, 0.12, 3.92), key=(1500.0,))
    p3 = P(B, HIP=(0, 0.14, -0.72), hrot=(0, 20, 0), chest=(0, 20, 0), head=(0, -22, 0), RH=(0.50, 1.00, 2.36), RW=(-0.15, 0.26, -0.95), RA=(-0.95, 0, 0.15), RE=(1, 0, 0.3), LH=(-0.50, 0.98, 2.02), LW=(0.17, 0.30, -0.94), LA=(0.95, 0, 0.17), LE=(-1, 0, 0.3), RF=(0.34, 0.26, -22), LF=(-0.34, -0.34, 26, 30), key=(1620.0,))
    p4 = P(p3, HIP=(0, 0.14, -0.78), chest=(0, 23, 0), head=(0, -20, 0), RH=(0.50, 1.00, 2.28), LH=(-0.50, 0.98, 1.94), key=(1620.0,))
    p5 = P(B, HIP=(0, 0.06, -0.30), hrot=(0, 8, 0), chest=(0, 4, 0), head=(0, -6, 0), RH=(0.72, 0.75, 2.45), RW=(0.40, 0.75, -0.45), LH=(-0.72, 0.70, 2.30), LW=(-0.40, 0.75, -0.45), RF=(0.26, 0.10, -20), LF=(-0.28, -0.06, 20, 6), key=(1620.0,))
    H.clip("stopwatch", [K(0, base=B), K(0.36, "io", base=p0), K(0.66, "out", base=p1), K(1.17, "io", base=p2), K(1.3333, "in3", base=p3), K(1.40, "out", base=p4), K(2.05, "lin", base=p4), K(2.45, "io", base=p5), K(3.0, "io", base=mg(B, key=(1620.0 + 180.0,)))])

    # ---- roar: สิบโมงสิบ ตีบอกเวลาที่สิบสาม
    q0 = P(B, HIP=(0, -0.02, -0.26), hrot=(0, 14, 0), chest=(0, 18, 0), head=(0, 14, 0), RH=(0.55, 0.62, 2.08), RW=(-0.35, 0.62, -0.54), LH=(-0.55, 0.55, 2.08), LW=(0.35, 0.62, -0.60), RF=(0.27, -0.06, -24), LF=(-0.27, 0.06, 24), key=(60.0,))
    q1 = P(B, HIP=(0, -0.10, -0.03), hrot=(0, -8, 0), chest=(0, -16, 0), head=(0, 2, 0), RH=(1.18, 0.10, 3.52), RW=(0.66, 0.05, 0.75), RA=(-0.75, 0, 0.66), RE=(1, -0.4, 0), LH=(-1.18, 0.10, 3.52), LW=(-0.66, 0.05, 0.75), LA=(0.75, 0, 0.66), LE=(-1, -0.4, 0), RF=(0.30, -0.10, -24), LF=(-0.30, 0.04, 24), key=(400.0,))

    def shake(p, c):
        t = p * 1.9
        w = smooth(0.55, 0.62, t) * (1 - smooth(1.25, 1.45, t))
        if w > 0:
            c["head"] = (c["head"][0] + 7 * w * math.sin(t * 2 * math.pi * 7.5), c["head"][1], c["head"][2] + 5 * w * math.cos(t * 2 * math.pi * 7.5))
            c["chest"] = (c["chest"][0], c["chest"][1] - 1.2 * w * math.sin(t * 60), c["chest"][2])
        return c

    H.clip("roar", [K(0, base=B), K(0.34, "io", base=q0), K(0.56, "out", base=q1), K(1.30, "io", base=P(q1, HIP=(0, -0.12, 0.0), chest=(0, -19, 0), RH=(1.22, 0.04, 3.58), LH=(-1.22, 0.04, 3.58), key=(1080.0,))), K(1.9, "io", base=mg(B, key=(1080.0,)))], over=shake, wind=(0, -1.2, 0.8))

    # ---- โดนตี / เซ / ตาย / เกิด
    hk = P(B, HIP=(0, -0.14, -0.12), hrot=(-6, -8, -3), chest=(-10, -10, 5), head=(12, -8, -14), RH=(1.12, 0.16, 2.12), LH=(-1.06, 0.20, 2.24), key=(-30.0,))
    H.clip("hit", [K(0, base=B), K(0.0667, "out", base=hk), K(0.18, "io", base=mg(hk, head=(-4, 4, 8), chest=(4, 0, -2), key=(20.0,))), K(0.3667, "io", base=B)])

    z0 = P(B, HIP=(0.02, -0.28, -0.12), hrot=(-10, -14, -4), chest=(-12, -16, 6), head=(16, -10, -22), RH=(1.20, 0.10, 2.60), RW=(0.85, 0.2, 0.2), LH=(-1.20, 0.0, 2.55), LW=(-0.85, 0.1, 0.1), RF=(0.24, -0.42, -30), LF=(-0.22, 0.10, 12, -10), key=(-200.0,))
    z1 = P(B, HIP=(0.0, -0.10, -1.02), hrot=(4, 12, 0), chest=(6, 15, 4), head=(10, 10, 22), RH=(0.98, 0.66, 1.92), RW=(0.40, 0.58, -0.70), RA=(-0.85, 0.5, 0.0), RE=(1, -0.2, 0), LH=(-0.88, 0.30, 0.98), LW=(-0.72, 0.62, -0.28), LA=(0.5, 0.2, -0.8), RF=(0.26, 0.42, -12), LF=(-0.26, -0.62, 14, 58), LK=(-0.25, 1, -0.4), key=(-900.0,))
    z2 = P(z1, HIP=(0.0, -0.10, -1.06), chest=(6, 20, 5), head=(14, 14, 27), key=(-1080.0,))
    z3 = P(z1, HIP=(0.0, -0.06, -0.98), chest=(2, 14, 2), head=(4, 10, -14), key=(-1080.0,))
    H.clip("stagger", [K(0, base=B), K(0.14, "out", base=z0), K(0.50, "in", base=z1), K(0.62, "out", base=z2), K(1.20, "io", base=mg(z2, chest=(6, 18, 5))), K(1.28, "out", base=z3), K(1.52, "io", base=mg(z3, head=(4, 8, -12))), K(1.60, "out", base=mg(z3, head=(0, 0, 6), chest=(0, 10, 0))),
                       K(1.90, "io", base=P(B, HIP=(0, 0.02, -0.40), hrot=(0, 8, 0), chest=(0, 8, 0), RH=(0.74, 0.62, 2.05), RW=(0.40, 0.60, -0.62), LH=(-0.92, 0.15, 1.75), RF=(0.23, 0.14, -16), LF=(-0.22, -0.12, 14, 14), key=(-1080.0,))), K(2.27, "io", base=mg(B, key=(-1080.0,)))])

    e1 = P(z0, HIP=(0, -0.22, -0.06), chest=(-6, -20, 8), head=(10, -16, -26), RH=(1.30, 0.20, 2.90), RW=(0.80, 0.2, 0.55), LH=(-1.30, 0.10, 2.90), LW=(-0.80, 0.2, 0.55), key=(-500.0,))
    e2 = P(B, HIP=(0.0, -0.16, -1.14), hrot=(0, 6, 0), chest=(0, 10, 3), head=(4, 16, 14), RH=(1.05, 0.40, 1.02), RW=(0.70, 0.70, -0.10), RA=(-0.3, 0.2, -0.9), LH=(-1.05, 0.35, 1.02), LW=(-0.70, 0.70, -0.16), LA=(0.3, 0.2, -0.9), RF=(0.26, -0.72, -10, 70), LF=(-0.26, -0.72, 10, 70), RK=(0.3, 1, -0.5), LK=(-0.3, 1, -0.5), key=(-1500.0,))
    e3 = P(e2, HIP=(0.0, -0.18, -1.16), chest=(0, 26, 6), head=(6, 36, 24), RH=(1.00, 0.55, 0.60), RW=(0.75, 0.66, -0.12), LH=(-1.00, 0.50, 0.60), LW=(-0.75, 0.66, -0.18), key=(-1720.0,))
    e4 = P(B, HIP=(0.0, 0.10, -1.88), hrot=(4, 84, 0), chest=(4, 5, 0), head=(18, -14, 18), RH=(1.10, 1.35, 0.14), RW=(0.62, 0.78, 0.0), RA=(0.78, -0.62, 0), RE=(1, 0.2, 0.3), LH=(-1.05, 1.10, 0.14), LW=(-0.80, 0.60, 0.0), LA=(-0.60, -0.80, 0), LE=(-1, 0.2, 0.3), RF=(0.17, -2.56, -8, 150, 0.10), LF=(-0.24, -2.54, 14, 150, 0.10), RK=(0.35, 0, -1), LK=(-0.45, 0, -1), key=(-1800.0,))
    H.clip("death", [K(0, base=B), K(0.20, "out", base=e1), K(0.66, "in", base=e2), K(0.80, "out", base=mg(e2, chest=(0, 14, 4))), K(1.18, "io", base=e3), K(1.62, "in", base=e4), K(1.70, "out", base=mg(e4, hip=(e4["hip"][0], e4["hip"][1], e4["hip"][2] + 0.02))), K(1.78, "in", base=e4), K(2.2, "lin", base=e4)], grav=2.2)

    n0 = P(B, HIP=(0, 0.0, -0.92), hrot=(0, 14, 0), chest=(0, 30, 0), head=(0, 26, 0), RH=(0.36, 0.72, 1.55), RW=(-0.42, 0.55, -0.42), RA=(-0.5, -0.4, -0.7), LH=(-0.36, 0.66, 1.70), LW=(0.42, 0.55, -0.42), LA=(0.5, -0.4, -0.7), RF=(0.26, 0.16, -20), LF=(-0.26, -0.24, 20, 24), key=(-540.0,))
    n1 = P(B, HIP=(0, -0.04, 0.0), hrot=(0, -3, 0), chest=(0, -8, 0), head=(0, 0, 0), RH=(1.26, 0.20, 2.55), RW=(0.88, 0.25, 0.10), RA=(-0.2, 0.9, 0), LH=(-1.26, 0.20, 2.55), LW=(-0.88, 0.25, 0.10), LA=(0.2, 0.9, 0), key=(-60.0,))
    H.clip("spawn", [K(0, base=mg(n0, sink=(4.4,))), K(0.62, "out", base=mg(n0, sink=(0.0,), key=(-360.0,))), K(0.80, "io", base=mg(n0, chest=(0, 33, 0), key=(-300.0,))), K(1.10, "out", base=n1), K(1.45, "io", base=B)], floor=False)
    return H


if __name__ == "__main__":
    build()
