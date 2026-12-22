"""อัศวินราง (แรงค์ D ตัวเก่ง) - ชุดเกราะที่ประกอบตัวเองขึ้นจากซากทางรถไฟ เฝ้าชานชาลาที่ไม่มีใครมาอีกแล้ว
ไหล่ขวา = ท่อนรางโค้งพร้อมไม้หมอน  ไหล่ซ้าย = บานแผงกั้นตั๋วสามบานคลี่เหมือนพัด  อก = ประตูกั้นที่ปิดตายมีไฟแดงรอดร่องกลาง
หัว = โคมสัญญาณมีเปลือกตาเหล็ก  หลัง = เสาหางปลา: ชูแขนก่อนฟาด ตกลงตอนกระทบ (เตือนผู้เล่นได้แม้มองจากด้านหลัง)
ดาบ = ลิ้นรางสับยาวสองเมตร ลูกตุ้มคันสับเป็นหัวด้าม"""
import math
import os
import sys

import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commuter import (A, A_unit, HU, M, S, Sway, TAU, Walker, blend_down, breakdown, cloth, extrude, grab, pose, ribbon, smooth, tint)  # noqa: E402


# ================================================================ ตัวช่วยเฉพาะตัวนี้
def rail(pts, slots=(2, 1, 20), h=0.15, foot=0.070, head=0.034, web=0.011, up=(0, 0, 1), scale=None, caps=True):
    """รางรถไฟแบบเบา 10 เหลี่ยม  slots = (ฐานสนิม, เอว, ผิวหัวรางขัดเงา)"""
    sec = [(-foot, 0), (foot, 0), (web, h * 0.22), (web, h * 0.66), (head, h * 0.76), (head, h), (-head, h), (-head, h * 0.76), (-web, h * 0.66), (-web, h * 0.22)]
    a, b, c = slots
    return extrude(sec, pts, b, up, scale, [a, a, b, b, b, c, b, b, b, a], 32, caps)


class Guard(Walker):
    """Walker (commuter.py) + ท่าทางแบบพิกัดโลกหน่วยเมตร + เกราะไหล่ตามแขน + มือไม่พลิกระหว่างคีย์
    follow = [(กระดูกเกราะ, กระดูกแขน, สัดส่วน)] เกราะไหล่หันตามทิศต้นแขนบางส่วนโดยไม่บิดยุบ"""
    follow = ()
    TURN = (("rw", "ra"), ("lw", "la"))

    def _sample(self, ks, t):
        """ทิศอาวุธกับทิศนิ้วไล่เป็นการหมุนเดียว (ไล่แยกกันแล้วสองทิศวิ่งมาทับกัน มือจะพลิกในเฟรมเดียว)"""
        o, fk = A.Humanoid._sample(ks, t)
        i = 0
        while i < len(ks) - 1 and t > ks[i + 1][0] + 1e-9:
            i += 1
        if i < len(ks) - 1:
            t0, t1 = ks[i][0], ks[i + 1][0]
            w = A.EASE[ks[i + 1][1]](min(max((t - t0) / (t1 - t0) if t1 > t0 else 0, 0), 1))
            a, b = ks[i][2], ks[i + 1][2]
            for m, n in self.TURN:
                if any(d.get(k) is None for d in (a, b) for k in (m, n)):
                    continue
                F0, F1 = A._frame(a[m], a[n]), A._frame(b[m], b[n])
                ax, an = Matrix(F1 @ F0.T).to_quaternion().to_axis_angle()
                if an > math.pi:
                    ax, an = -ax, 2 * math.pi - an
                R = np.array(Matrix.Rotation(an * w, 3, ax)) @ F0
                o[m], o[n] = tuple(R[:, 1]), tuple(R[:, 0])
        return o, fk

    def at(self, base=None, **kw):
        """ท่าเต็มจาก base + ช่องที่เปลี่ยน  ช่องตัวใหญ่ = แกนโลก (ขวา, หน้า, บน)
        RH LH = จุดกำมือ เมตรจากพื้น   RW LW RA LA RE LE RK LK = ทิศ   HIP = เลื่อนสะโพกเป็นเมตร   RF LF = (ขวา ม., หน้า ม., yaw, pitch, ยก ม.)"""
        s, rg = self.scale, self.rig
        up = {k: kw.pop(k) for k in list(kw) if k.isupper()}
        if "HIP" in up:
            kw["hip"] = tuple(np.asarray(up["HIP"], float) / s)
        for k, a, b in (("RF", "rf", "rfr"), ("LF", "lf", "lfr")):
            if k in up:
                v = tuple(up[k]) + (0,) * (5 - len(up[k]))
                kw[a], kw[b] = self.foot(v[0] / s, v[1] / s, v[2], v[3], v[4] / s)
        d = A.merge(A.DEFAULT, base or {}, kw)
        half = A.ypr(*[x * 0.5 for x in d["chest"]])
        Dh = A.ypr(*d["hrot"])
        Dc = Dh @ half @ half
        for k in ("RW", "LW", "RE", "LE", "RA", "LA"):
            if k in up:
                d[k.lower()] = None if up[k] is None else tuple(A._rfu(Dc.T @ A._rfu(up[k])))
        for k in ("RK", "LK"):
            if k in up:
                d[k.lower()] = tuple(A._rfu(Dh.T @ A._rfu(up[k])))
        for _ in range(3):
            for k, sd in (("RH", ".R"), ("LH", ".L")):
                if k in up:
                    D, P = self.world(*A.Humanoid.solve(self, d))
                    mid = P["chest"] + Dc @ ((rg.head("upperarm.L") + rg.head("upperarm.R")) / 2 - rg.head("chest"))
                    w = A._rfu(up[k]) - D["hand" + sd] @ (rg.head("grip" + sd) - rg.head("hand" + sd))
                    d[k.lower()] = tuple(A._rfu(Dc.T @ (w - mid)) / s)
        return d

    def solve(self, c, fk=None):
        B, loc = super().solve(c, fk)
        if self.follow:
            D, _ = self.world(B, loc)
            for b, src, k in self.follow:
                p, R0 = self.parent[b], self.rig.rest[b]
                d0 = A._n(self.rig.tail(src) - self.rig.head(src))
                d1 = D[p].T @ D[src] @ d0
                if hasattr(k, "__len__"):                   # (ยกไปหน้า, เหวี่ยงไปหลัง) เช่นแผ่นห้อยหน้าขา
                    k = k[0] if d1[1] < d0[1] else k[1]
                ax = np.cross(d0, d1)
                an = math.degrees(math.atan2(np.linalg.norm(ax), float(d0 @ d1)))
                B[b] = R0.T @ A._R(A._n(ax), an * k) @ R0 if an > 0.5 else np.eye(3)
        return B, loc


NAME = "railguard"
PAL = {0: "#383c4a", 1: "#262832", 2: "#5e3f32", 3: "#57463a", 4: "#5b5548", 5: "#8f6b2e", 6: "#86847d", 7: "#141319", 8: "#37322d", 20: "#a6adbd", 21: "#4b5163", 22: "#8a6a38", 23: "#6b7284", 24: "#ff4a32", 25: "#ffd2b0"}

BONES = HU.human_bones(2.70, shoulder=0.30, hip=0.125, arm=1.12, leg=0.88, neck=0.55, extra=False)
RG, GR = HU.grip_frame(BONES, ".R")
LG, GL = HU.grip_frame(BONES, ".L")
CAPEZ = [1.90, 1.38, 0.86, 0.28]
CAPEX = [("cl", 0.36), ("cm", 0.0), ("cr", -0.36)]
for _n, _x in CAPEX:
    for _i in range(3):
        BONES[f"{_n}{_i + 1}"] = ("chest" if _i == 0 else f"{_n}{_i}", (_x * (1 + 0.04 * _i), 0.36 + 0.045 * _i, CAPEZ[_i]), (_x * (1.04 + 0.04 * _i), 0.405 + 0.045 * _i, CAPEZ[_i + 1]))
BONES["sema"] = ("chest", (0.285, 0.445, 2.86), (0.285, 0.300, 2.86))
BONES["lid"] = ("head", (0, -0.150, 2.36), (0, -0.300, 2.36))
BONES["paul.L"] = ("chest", (0.40, 0.0, 1.96), (0.60, 0.0, 2.06))
BONES["paul.R"] = ("chest", (-0.40, 0.0, 1.96), (-0.60, 0.0, 2.06))
BONES["tas.L"] = ("hips", (0.185, -0.235, 1.30), (0.225, -0.285, 0.86))
BONES["tas.R"] = ("hips", (-0.185, -0.235, 1.30), (-0.225, -0.285, 0.86))
HD = {n: np.array(b[1], float) for n, b in BONES.items()}
TL = {n: np.array(b[2], float) for n, b in BONES.items()}
BLADE = 2.12                                            # ระยะจากมือถึงปลายดาบ


def sword(m):
    """ลิ้นรางสับ: สันหนาแบบฐานราง เอวบางมีรูร้อยเหล็กยึด คมไสเอียงเรียวไปหาสันจนแหลม"""
    hold = lambda c: c.xform(RG, GR)
    zs = [0.24, 0.40, 0.80, 1.15, 1.50, 1.84, BLADE]
    ed = [0.118, 0.158, 0.162, 0.140, 0.100, 0.052, -0.070]          # ระยะคมจากแกน (-Y)
    V, F, fs = [], [], []
    for i, (z, e) in enumerate(zip(zs, ed)):
        k = 1 - 0.82 * (i / 6) ** 2.2
        f, w, b = 0.052 * k, 0.017 * k + 0.002, 0.030 * k
        sp = 0.086 - 0.010 * (i / 6)
        be = min(-0.004 + sp - 0.03, -e + 0.062 * k + 0.012)
        V += [(f, sp, z), (f, sp - 0.022 * k, z), (w, sp - 0.044 * k, z), (w, be + 0.028 * k, z), (b, be, z), (0.0, -e, z), (-b, be, z), (-w, be + 0.028 * k, z), (-w, sp - 0.044 * k, z), (-f, sp - 0.022 * k, z), (-f, sp, z)]
    n = 11
    sl = [2, 2, 21, 21, 20, 20, 21, 21, 2, 2, 2]
    for i in range(6):
        for j in range(n):
            q = (j + 1) % n
            F.append((i * n + j, (i + 1) * n + j, (i + 1) * n + q, i * n + q))
            fs.append(sl[j])
    F += [tuple(range(n)), tuple(6 * n + j for j in range(n - 1, -1, -1))]
    fs += [21, 20]
    m.add(hold(S.Chunk(V, F, 21, None, 24, fslot=fs)), bone="grip.R")
    for z in (0.62, 0.92):                              # รูร้อยเหล็กยึดลิ้น + หมุด
        for sx in (-1, 1):
            m.add(hold(S.lathe([(0.034, 0.012), (0.0, 0.010)], 7, 6, (0.012 * sx, -0.022, z), axis=(sx, 0, 0))), bone="grip.R")
    m.add(hold(S.pipe([(0, 0.060, 1.18), (0, 0.150, 1.20), (0, 0.205, 1.165)], (0.022, 0.020, 0.016), 2, 5, 3)), bone="grip.R")       # เหล็กยึดหักคาสันดาบ
    # โกร่ง = ประกับรางขันน็อต  ด้ามพันผ้าใบ  หัวด้าม = ลูกตุ้มคันสับทาสองสี
    m.add(hold(S.bbox((0, -0.010, 0.215), (0.062, 0.165, 0.042), 0, 0.016)), bone="grip.R")
    m.add(hold(S.bbox((0, -0.010, 0.300), (0.045, 0.105, 0.050), 21, 0.012)), bone="grip.R")
    for y in (-0.120, 0.100):
        for sx in (-1, 1):
            m.add(hold(S.lathe([(0.030, 0), (0.0, 0.026)], 22, 5, (0.060 * sx, y, 0.215), axis=(sx, 0, 0))), bone="grip.R")
    m.add(hold(S.lathe([(0.027, -0.36), (0.032, -0.24), (0.027, -0.12), (0.032, 0.06), (0.028, 0.18)], 4, 6)), bone="grip.R")
    m.add(hold(S.lathe([(0.0, -0.530), (0.062, -0.505), (0.084, -0.440), (0.066, -0.372), (0.030, -0.352)], 5, 8, fslots=[7, 7, 5, 21])), bone="grip.R")


def lamp_head(m):
    """โคมสัญญาณทรงหมวกเกราะ: กล่องเหล็ก ปล่องระบายสองชั้น ช่องไฟหน้าเป็นรูปตัววีเหมือนตาดุ มีบานเกล็ดเหล็กปิดเปิด หูหิ้วหักข้างเดียวเป็นเขา"""
    b = "head"
    z = 2.235
    m.add(S.loft([dict(c=(0, 0.015, 2.070), r=(0.105, 0.105)), dict(c=(0, 0.005, 2.115), r=(0.158, 0.152)), dict(c=(0, 0.015, 2.352), r=(0.178, 0.168)), dict(c=(0, 0.025, 2.402), r=(0.118, 0.112))], 0, 8, power=5.0, angle=35), bone=b)
    m.add(S.lathe([(0.090, 0.150), (0.092, 0.194), (0.146, 0.200), (0.064, 0.244), (0.062, 0.268), (0.104, 0.276), (0.0, 0.335)], 21, 8, (0, 0.025, z), fslots=[7, 21, 21, 7, 21, 21]), bone=b)
    # ช่องไฟ: ขอบบนบุ๋มกลาง ปลายสองข้างเชิดขึ้น
    half = [(0.0, -0.100), (0.092, -0.072), (0.158, 0.018), (0.168, 0.082), (0.084, 0.074), (0.0, 0.030)]
    o = half + [(-x, y) for x, y in half[-2:0:-1]]
    n = len(o)
    g = [(x * 1.20, (y + 0.005) * 1.34) for x, y in o]
    fr = lambda q: -0.232 - 0.050 * smooth(-0.10, 0.09, q[1]) + 0.55 * max(abs(q[0]) - 0.06, 0)
    V = [(x * 0.96, -0.120, z + y) for x, y in g] + [(x, fr((x, y)) + 0.010, z + y) for x, y in g] + [(x, fr((x, y)), z + y) for x, y in o] + [(x * 0.92, fr((x, y)) + 0.052, z + y * 0.92) for x, y in o]
    F, fs = [], []
    for i in range(3):
        for j in range(n):
            q = (j + 1) % n
            F.append((i * n + j, i * n + q, (i + 1) * n + q, (i + 1) * n + j))
            fs.append([0, 23, 7][i])
    m.add(S.Chunk(V, F, 0, None, 34, fslot=fs), bone=b)
    L = V[3 * n:]
    c = (0.0, -0.215, z - 0.030)
    mid = [tuple(np.array(c) * 0.56 + np.array(p) * 0.44 + (0, -0.006, 0)) for p in L]
    F = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)] + [(n + j, n + (j + 1) % n, 2 * n) for j in range(n)]
    m.add(S.Chunk(L + mid + [c], F, 24, None, 60, fslot=[24] * n + [25] * n), bone=b)
    # บานเกล็ด (เปลือกตา)
    lid = [(0.0, -0.022), (0.146, 0.044), (0.160, 0.094), (0.084, 0.092), (0.0, 0.060), (-0.084, 0.092), (-0.160, 0.094), (-0.146, 0.044)]
    c = S.slab(lid, 0.014, 21, "xz", 0)
    c.v[:, 1] += -0.234 + 0.55 * np.maximum(np.abs(c.v[:, 0]) - 0.05, 0)
    m.add(c.xform(None, (0, 0, z)), bone="lid")
    for sx in (-1, 1):
        m.add(S.lathe([(0.066, 0), (0.062, 0.034), (0.044, 0.034), (0.0, 0.026)], 21, 7, (0.166 * sx, 0.020, z + 0.01), axis=(sx, 0, 0), fslots=[21, 22, 24]), bone=b)
    m.add(S.lathe([(0.050, 0), (0.048, 0.024), (0.032, 0.024), (0.0, 0.018)], 21, 7, (0, 0.170, z + 0.02), axis=(0, 1, 0), fslots=[21, 22, 24]), bone=b)          # ไฟหลังดวงเล็กไว้เช็กว่าโคมยังติด
    m.add(S.pipe([(0.198, 0.030, 2.200), (0.256, 0.045, 2.395), (0.222, 0.095, 2.590), (0.080, 0.160, 2.735), (-0.110, 0.215, 2.745)], (0.026, 0.026, 0.023, 0.018, 0.004), 22, 4, 6), bone=b)
    m.add(S.pipe([(-0.200, 0.030, 2.215), (-0.232, 0.040, 2.350), (-0.218, 0.052, 2.430)], (0.026, 0.025, 0.016), 22, 4, 3), bone=b)


def semaphore(m):
    x, y, z = HD["sema"]
    m.add(S.pipe([(0.250, 0.375, 1.52), (0.270, 0.415, 2.20), (x, y, 3.02)], (0.036, 0.032, 0.026), 0, 6, 3), bone="chest")
    m.add(S.lathe([(0.030, 0), (0.048, 0.03), (0.022, 0.07), (0.0, 0.20)], 22, 5, (x, y, 3.01)), bone="chest")
    for q in (1.66, 2.00):
        m.add(S.bbox((0.258 + 0.013 * (q > 1.8), 0.375 + 0.018 * (q > 1.8), q), (0.055, 0.052, 0.028), 21, 0, (3, 0, 0)), bone="chest")
    a = [(-0.050, -0.060), (0.10, -0.082), (0.90, -0.100), (0.800, 0.0), (0.90, 0.100), (0.10, 0.082), (-0.050, 0.060)]
    m.add(S.slab(a, 0.026, 5, "xz", 0.006, (x, y - 0.050, z), edge=1), bone="sema")
    ch = [(0.640, -0.090), (0.735, -0.092), (0.640, 0.0), (0.735, 0.092), (0.640, 0.090), (0.545, 0.0)]
    for d in (-0.0145, 0.0145):
        c = S.Chunk([(x + p, y - 0.050 + d, z + q) for p, q in ch], [(0, 1, 2, 5), (5, 2, 3, 4)], 7)
        if d > 0:
            c.f = [tuple(reversed(f)) for f in c.f]
        m.add(c, bone="sema")
    for i, (px, pz, r) in enumerate(((-0.125, 0.060, 0.074), (-0.130, -0.090, 0.058))):                    # แว่นกระจกสองดวงหลังจุดหมุน
        m.add(S.lathe([(r * 0.90, -0.022), (r * 1.06, 0.0), (r * 0.90, 0.022)], 21, 8, (x + px, y - 0.050, z + pz), axis=(0, 1, 0), fslots=[21, 21]), bone="sema")
        for d in (-1, 1):
            m.add(S.lathe([(r * 0.74, 0.0), (0.0, 0.012)], 24 if i == 0 else 7, 8, (x + px, y - 0.050 + 0.024 * d, z + pz), axis=(0, d, 0)), bone="sema")
    m.add(S.lathe([(0.052, -0.040), (0.056, 0.030), (0.030, 0.046)], 22, 7, (x, y - 0.045, z), axis=(0, -1, 0)), bone="sema")
    m.add(S.pipe([(x - 0.06, y - 0.03, z - 0.10), (0.225, 0.37, 2.35), (0.205, 0.345, 1.70)], 0.009, 20, 3, 4, cap=False), bone="chest")


def cape(m):
    """ผ้าใบคลุมสินค้าขาด แขวนจากไม้หมอนพาดหลังด้วยเชือก มีแถบเตือนสีซีด"""
    hem = [0.62, 0.40, 0.74, 0.30, 0.46, 0.24, 0.66, 0.28, 0.52, 0.34, 0.80, 0.44, 0.70]
    nu, nv = 12, 6

    def P(u, v):
        i = min(int(u * nu + 1e-6), nu)
        x = (u - 0.5) * 1.16
        fold = math.sin(u * TAU * 3.5 + 0.8)
        z = 1.885 + (hem[i] - 1.885) * v - 0.035 * math.sin(math.pi * u * 5) ** 2 * (1 - v)
        y = 0.375 + 0.09 * v + (0.018 + 0.055 * v) * fold - 0.10 * (2 * abs(u - 0.5)) ** 3 * (1 - 0.6 * v)
        return x * (1 + 0.10 * v), y, z

    def W(u, v):
        x = (u - 0.5) * 1.16
        k = min(max((0.36 - x) / 0.36, 0), 2)
        i = min(int(k), 1)
        t = smooth(0, 1, k - i)
        return blend_down(P(u, v)[2], CAPEZ, "chest", [(1 - t, [CAPEX[i][0] + str(j + 1) for j in range(3)]), (t, [CAPEX[i + 1][0] + str(j + 1) for j in range(3)])])

    c = cloth(P, nu, nv, 0.012, 4, 8, W=W, drop={(2, 5), (6, 4), (7, 5), (10, 5), (10, 4), (4, 5)}, flip=True)
    ctr = [c.v[list(f)].mean(0) for f in c.f]
    for i, (f, p) in enumerate(zip(c.f, ctr)):                       # แถบเฉียงสีซีดคาดหลัง
        if c.fslot[i] == 4 and 1.02 < p[2] + 0.30 * p[0] < 1.27:
            c.fslot[i] = 5
    m.add(tint(c, lambda p: 0.60 + 0.40 * smooth(0.25, 1.15, p[2]) - 0.14 * (1 - smooth(1.6, 1.9, p[2]))))
    for i in range(4):
        x = (i - 1.5) * 0.310
        m.add(ribbon([(x, 0.300, 1.990), (x + 0.012, 0.425, 1.950), (x, 0.392, 1.850)], 0.050, 0.020, 3 if i % 2 else 22, (1, 0, 0), 3), bone="chest")


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = M.Model(NAME, PAL, ao=0.62, ao_scale=1.5)
    h = HD
    R = S.rot_xyz
    # ---- แกนใน: โครงเหล็กดำที่ชิ้นเกราะเกาะอยู่
    b = S.Sculpt(1, voxel=0.024, adapt=0.45, wsoft=0.04)
    b.add(S.ell((0, 0.015, 1.80), (0.375, 0.255, 0.245)), 0.06, "chest")
    b.add(S.ell((0.30, 0.02, 1.93), (0.165, 0.155, 0.130)), 0.06, "chest", mir=True)
    b.add(S.ell((0, 0.0, 1.51), (0.205, 0.165, 0.17)), 0.08, "spine")
    b.add(S.ell((0, 0.0, 1.29), (0.255, 0.190, 0.135)), 0.06, "hips")
    b.add(S.cone((0, 0.01, 1.96), (0, 0.0, 2.10), 0.105, 0.085), 0.03, "neck")
    b.add(S.ball(h["upperarm.L"], 0.135), 0.05, "upperarm.L", mir=True)
    b.add(S.cone(h["upperarm.L"], h["forearm.L"], 0.085, 0.080), 0.03, "upperarm.L", mir=True)
    b.add(S.cone(h["thigh.L"] + (0.01, 0, 0), h["shin.L"], 0.150, 0.100), 0.05, "thigh.L", mir=True)
    b.add(S.cone(h["shin.L"], h["foot.L"], 0.105, 0.080), 0.03, "shin.L", mir=True)
    m.sculpt(b, tris=330)
    # ---- ท้องเกราะซ้อนเกล็ด
    rg = []
    for i, (z, r) in enumerate(((1.590, 0.262), (1.500, 0.236), (1.498, 0.262), (1.405, 0.244), (1.403, 0.276), (1.300, 0.268))):
        rg.append(dict(c=(0, -0.012, z), r=(r, r * 0.80), bone={"spine": 1.0} if z > 1.45 else {"spine": 0.45, "hips": 0.55} if z > 1.35 else {"hips": 1.0}))
    m.add(S.loft(rg, 0, 10, angle=28))
    # ---- อก = บานประตูกั้นปิดตาย ร่องกลางมีไฟแดงรอด
    m.add(S.bbox((0, -0.262, 1.745), (0.026, 0.020, 0.262), 24, 0), bone="chest")
    pl = [(0.017, 1.478), (0.215, 1.560), (0.372, 1.705), (0.392, 1.890), (0.262, 2.012), (0.017, 1.990)]
    for sx in (-1, 1):
        c = S.slab([(x * sx, z) for x, z in pl], 0.060, 0, "xz", 0.020, edge=21)
        c.v[:, 1] += -0.312 + 0.42 * np.maximum(np.abs(c.v[:, 0]) - 0.02, 0) ** 1.25 + 0.16 * np.maximum(1.70 - c.v[:, 2], 0)
        m.add(c, bone="chest")
        y = lambda x, z: -0.312 + 0.42 * max(abs(x) - 0.02, 0) ** 1.25 + 0.16 * max(1.70 - z, 0) - 0.036
        for z0 in ((1.86, 1.80, 1.74) if sx > 0 else (1.655,)):           # ช่องระบาย / ช่องสอดตั๋ว
            q = [(0.10, z0), (0.26, z0 + 0.020), (0.26, z0 + 0.050), (0.10, z0 + 0.030)] if sx > 0 else [(-0.27, z0), (-0.10, z0), (-0.10, z0 + 0.050), (-0.27, z0 + 0.050)]
            m.add(S.Chunk([(x, y(x, z), z) for x, z in q], [(0, 1, 2, 3)], 7), bone="chest")
        if sx < 0:
            m.add(S.Chunk([(x, y(x, z) - d, z) for x, z, d in ((-0.235, 1.672, 0.0), (-0.135, 1.672, 0.0), (-0.140, 1.610, 0.055), (-0.228, 1.604, 0.055))], [(3, 2, 1, 0)], 6), bone="chest")       # ตั๋วเปล่าค้างช่อง
            m.add(S.lathe([(0.062, 0), (0.058, 0.014), (0.040, 0.014), (0.036, 0.004), (0.0, 0.004)], 21, 9, (-0.185, y(-0.185, 1.84), 1.84), axis=(-0.30, -1, 0), fslots=[22, 21, 7, 5]), bone="chest")
    m.add(S.loft([dict(c=(0, 0.012, 1.955), r=(0.225, 0.205)), dict(c=(0, 0.020, 2.060), r=(0.262, 0.240), zwob=lambda t: 0.045 * math.sin(t)), dict(c=(0, 0.018, 2.050), r=(0.225, 0.205), zwob=lambda t: 0.045 * math.sin(t)), dict(c=(0, 0.012, 1.965), r=(0.150, 0.140))], 0, 10, angle=30), bone="chest")
    # ---- หลัง: ไม้หมอนพาดบ่า + ซี่รางพันสีข้าง
    m.add(S.bbox((0, 0.345, 1.930), (0.600, 0.062, 0.078), 3, 0.018, (0, 1.5, 0)), bone="chest")
    for x in (-0.470, -0.130, 0.480):
        m.add(S.bbox((x, 0.345, 1.930), (0.030, 0.070, 0.086), 21, 0, (0, 1.5, 0)), bone="chest")
    for sx in (-1, 1):                                    # ซี่รางแบนพันสีข้าง
        for z, r in ((1.700, 1.0), (1.560, 0.80)):
            a = [(-62, 0), (-20, 0.012), (22, 0.015), (68, 0.0)]
            q = [((0.385 * r + d) * math.cos(math.radians(t)) * sx, (0.300 * r + d) * math.sin(math.radians(t)) + 0.005, z + 0.045 * math.sin(math.radians(t))) for t, d in a]
            m.add(extrude([(-0.046, 0), (0.046, 0), (0.026, 0.052), (-0.026, 0.052)], q if sx > 0 else q[::-1], 21, (0, 0, 1), None, [2, 1, 21, 1]).xform(None, None), bone="chest" if r == 1.0 else "spine")
    # ---- ไหล่ขวา: ท่อนทางรถไฟดัดโค้งข้ามบ่า (รางคู่ + ไม้หมอน)
    c0 = np.array([-0.0, 0.0, 1.900])
    arch = lambda x, r, a: (x - 0.05 * math.sin(math.radians(a)), c0[1] - r * math.cos(math.radians(a)) * 0.96, c0[2] + r * math.sin(math.radians(a)))
    for x, r in ((-0.445, 0.288), (-0.680, 0.250)):
        P = [arch(x, r, a) for a in (-14, 22, 58, 94, 130, 168, 196)]
        m.add(extrude_out(P, c0 + (x, 0, 0)), bone="paul.R")
    for i, a in enumerate((8, 54, 100, 146)):
        p = np.array(arch(-0.565, 0.262, a))
        m.add(S.bbox((0, 0, 0), (0.195 + 0.015 * (i % 2), 0.052, 0.030), 3, 0.010).xform(R((90 - a, 0, 0)) @ R((0, -8, 0)), tuple(p)), bone="paul.R")
    # ---- ไหล่ซ้าย: บานแผงกั้นตั๋วสามใบคลี่เป็นพัด
    leaf = [(0.0, -0.165), (0.240, -0.232), (0.410, -0.205), (0.510, -0.105), (0.520, 0.055), (0.430, 0.180), (0.260, 0.232), (0.0, 0.165)]
    for i, (rl, dx, dz, k) in enumerate(((-24, 0.345, 0.165, 1.0), (4, 0.375, 0.085, 0.95), (32, 0.385, -0.015, 0.86))):
        c = S.slab([(x * k, y * k) for x, y in leaf], 0.034, 0 if i else 6, "xy", 0.010, edge=5 if i == 0 else 1)
        c.xform(R((0, rl, 6 - 5 * i)), (dx, 0.0, 1.935 + dz))
        m.add(c, bone="paul.L")
        if i == 0:                                       # แถบเฉียงเตือนซีดบนบานบนสุด
            for q in ([(0.130, -0.190), (0.215, -0.212), (0.315, 0.208), (0.230, 0.218)], [(0.310, -0.206), (0.390, -0.198), (0.470, 0.120), (0.405, 0.180)]):
                d = S.Chunk([(x, y, 0.0185) for x, y in q], [(0, 1, 2, 3)], 7)
                m.add(d.xform(R((0, rl, 6)), (dx, 0.0, 1.935 + dz)), bone="paul.L")
    m.add(S.lathe([(0.085, 0), (0.085, 0.025), (0.055, 0.050), (0.0, 0.055)], 21, 8, (0.405, 0.0, 2.085), axis=(0.25, 0, 1)), bone="paul.L")
    # ---- แขน: สปริงแหนบต้นแขน ปลอกแขนประกับราง ปลายรางหักยื่นเลยศอก
    u, fo, ha = h["upperarm.L"], h["forearm.L"], h["hand.L"]
    d1, d2 = A_unit(fo - u), A_unit(ha - fo)
    pr = []
    for i in range(3):
        z = 0.130 + i * 0.082
        pr += [(0.092, z - 0.036), (0.132, z)]
    m.add(S.lathe(pr + [(0.092, 0.345)], 21, 6, tuple(u), axis=tuple(d1), angle=50), bone="upperarm.L", mir=True)
    fr = [dict(c=fo + d2 * 0.015, r=(0.120, 0.128), dir=d2), dict(c=fo + d2 * 0.090, r=(0.158, 0.162), dir=d2), dict(c=fo + d2 * 0.300, r=(0.112, 0.120), dir=d2), dict(c=fo + d2 * 0.375, r=(0.128, 0.136), dir=d2), dict(c=fo + d2 * 0.380, r=(0.080, 0.085), dir=d2)]
    m.add(S.loft(fr, 0, 8, power=4.0, angle=30), bone="forearm.L", mir=True)
    ou = A_unit(np.cross(d2, (0, -1.0, 0)))
    ou = ou if ou[0] > 0 else -ou
    m.add(rail([fo + ou * 0.120 - d2 * 0.235, fo + ou * 0.145 - d2 * 0.02, fo + ou * 0.108 + d2 * 0.335], (2, 1, 23), 0.105, 0.062, 0.036, 0.014, up=tuple(ou), scale=lambda t: (1, 0.55 + 0.45 * min(1, t * 2))), bone="forearm.L", mir=True)
    m.add(S.lathe([(0.084, -0.148), (0.092, 0.0), (0.084, 0.148)], 22, 7, tuple(fo), axis=(0, 1, 0)), bone="forearm.L", mir=True)
    for T_, sx, bn in ((lambda p: tuple(RG @ np.asarray(p, float) + GR), 1, "hand.R"), (lambda p: tuple(LG @ np.asarray(p, float) + GL), -1, "hand.L")):
        o = S.Sculpt(21, voxel=0.0165, adapt=0.35, wsoft=0.02)
        grab(o, T_, sx, bn, k=2.0, r=0.0270, gap=0.056, bar=0.026, wrist=0.088, blend=0.010)
        m.sculpt(o, tris=138, field=False)
    # ---- ขา: ไม้หมอนรัดต้นขา เข่าเป็นจานกันชน แข้งรางคู่ รองเท้าเหล็กหล่อ
    k, f = h["shin.L"], h["foot.L"]
    m.add(S.bbox((0.186, -0.142, 0.965), (0.108, 0.036, 0.185), 3, 0.014, (-3, -5, 6)), bone="thigh.L", mir=True)
    m.add(S.bbox((0.188, -0.142, 1.030), (0.120, 0.046, 0.026), 21, 0, (-3, -5, 6)), bone="thigh.L", mir=True)
    m.add(S.lathe([(0.058, 0), (0.144, 0.056), (0.148, 0.086), (0.0, 0.118)], 21, 9, (k[0], k[1] - 0.075, k[2] + 0.010), axis=(0.05, -1, 0.12), fslots=[1, 23, 0]), bone="shin.L", mir=True)
    for dx in (-0.078, 0.078):
        m.add(rail([(k[0] + dx * 0.95, k[1] - 0.070, 0.585), (f[0] + dx, f[1] - 0.085, 0.150)], (2, 1, 23), 0.090, 0.056, 0.032, 0.013, up=(0, -1, 0)), bone="shin.L", mir=True)
    m.add(S.loft([dict(c=(k[0], 0.010, 0.590), r=(0.125, 0.130)), dict(c=(k[0], 0.030, 0.430), r=(0.138, 0.150)), dict(c=(f[0], 0.022, 0.175), r=(0.112, 0.118)), dict(c=(f[0], 0.010, 0.095), r=(0.145, 0.150))], 0, 8, power=3.4, angle=30), bone="shin.L", mir=True)
    toe = [(-0.150, 0.0), (-0.150, 0.095), (-0.060, 0.150), (0.080, 0.150), (0.150, 0.110), (0.158, 0.0)]
    c = S.slab([(y * 1.0, z) for y, z in [(0.150, 0.0), (0.155, 0.090), (0.080, 0.150), (-0.080, 0.145), (-0.235, 0.075), (-0.262, 0.030), (-0.255, 0.0)]], 0.250, 0, "yz", 0.022, (f[0] + 0.004, 0.0, 0.0), edge=1)
    c.v[:, 0] = f[0] + (c.v[:, 0] - f[0]) * (1 + 0.16 * smooth_arr(-0.02, -0.20, c.v[:, 1]))
    m.add(c, bone="foot.L", mir=True)
    m.add(S.bbox((f[0], -0.215, 0.058), (0.156, 0.030, 0.030), 23, 0.010, (10, 0, 0)), bone="foot.L", mir=True)
    # ---- เข็มขัด: ตะขอพ่วงขบวน แผ่นไม้หมอนห้อยหน้า โซ่
    m.add(S.loft([dict(c=(0, -0.005, 1.335), r=(0.292, 0.236)), dict(c=(0, -0.005, 1.265), r=(0.300, 0.244))], 21, 10, power=2.6, angle=30), bone="hips")
    m.add(S.pipe([(0, -0.225, 1.330), (0, -0.300, 1.300), (0, -0.335, 1.215), (0, -0.300, 1.120), (0, -0.235, 1.130), (0, -0.215, 1.195)], (0.038, 0.042, 0.038, 0.027, 0.004), 23, 5, 7), bone="hips")
    for sx, sd, l in ((1, ".L", 0.215), (-1, ".R", 0.170)):
        c = S.bbox((0.206 * sx, -0.262, 1.288 - l), (0.104, 0.034, l), 3, 0.014, (-6.5, -5 * sx, 14 * sx))
        m.add(c, bone="tas" + sd)
        for dz in (0.10, l * 1.60):
            m.add(S.bbox((0.206 * sx + 0.004 * sx, -0.262 - (dz - l) * 0.11, 1.288 - dz), (0.113, 0.043, 0.020), 21, 0, (-6.5, -5 * sx, 14 * sx)), bone="tas" + sd)
    ch = S.catmull([(0.030, -0.300, 1.150), (0.150, -0.345, 1.060), (0.270, -0.290, 1.130), (0.330, -0.150, 1.280)], 6)
    for i in range(5):                                    # โซ่พ่วงจากตะขอไปสะโพกซ้าย: ข้อเหล็กข้าวหลามตัดสลับแนว
        c, d = (ch[i] + ch[i + 1]) / 2, A_unit(ch[i + 1] - ch[i])
        s_ = A_unit(np.cross(d, (0, 0, 1.0))) if i % 2 else A_unit(np.array([0, 0, 1.0]) - d * d[2])
        m.add(S.pipe([c + d * 0.052, c + s_ * 0.030, c - d * 0.052, c - s_ * 0.030, c + d * 0.052], 0.011, 23 if i % 2 else 21, 3, 5, cap=False), bone="hips")
    lamp_head(m)
    semaphore(m)
    cape(m)
    sword(m)
    ob = m.build(rig)
    if os.environ.get("TRIS"):
        breakdown(m)
    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, META)
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


def smooth_arr(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def extrude_out(P, c):
    """รางโค้งที่ฐานหันเข้าศูนย์กลางเสมอ (หัวรางขัดเงาอยู่ด้านนอก)"""
    P = np.asarray(P, float)
    f_, h_, hd, w = 0.066, 0.115, 0.036, 0.013
    sec = [(-f_, 0), (f_, 0), (w, h_ * 0.24), (w, h_ * 0.64), (hd, h_ * 0.76), (hd, h_), (-hd, h_), (-hd, h_ * 0.76), (-w, h_ * 0.64), (-w, h_ * 0.24)]
    T = A_unit(np.gradient(P, axis=0))
    V = []
    for p, t in zip(P, T):
        o = p - np.asarray(c, float)
        o[0] = 0
        o = A_unit(o - t * float(o @ t))
        x = np.cross(o, t)
        V += [p + x * a + o * b for a, b in sec]
    n, m_ = len(P), len(sec)
    F, fs, sl = [], [], [2, 2, 1, 1, 1, 20, 1, 1, 1, 2]
    for i in range(n - 1):
        for j in range(m_):
            k = (j + 1) % m_
            F.append((i * m_ + j, i * m_ + k, (i + 1) * m_ + k, (i + 1) * m_ + j))
            fs.append(sl[j])
    F += [tuple(range(m_ - 1, -1, -1)), tuple((n - 1) * m_ + j for j in range(m_))]
    ch = S.Chunk(V, F, 1, None, 30, fslot=fs + [20, 20])
    a, b, d = ch.v[F[5][0]], ch.v[F[5][1]], ch.v[F[5][2]]
    if float(np.cross(b - a, d - a) @ (ch.v[F[5][0]] - np.asarray(c, float))) < 0:
        ch.f = [tuple(reversed(q)) for q in ch.f]
    return ch


STRIDE, DUTY, STEP = 1.42, 0.60, 1.0
META = dict(height=2.5, radius=0.62, eye=2.24, walkSpeed=round(STRIDE / (DUTY * STEP), 2), attacks=dict(
    attack1=dict(dur=1.8, hit=[0.87], shape="slam", fwd=2.0, range=1.9, radius=1.9),
    attack2=dict(dur=1.77, hit=[0.87], shape="arc", range=3.3, arc=200),
    attack3=dict(dur=2.0, hit=[0.8], shape="charge", range=6.5, width=1.7, time=0.5)))


def animate(rig):
    H = Guard(rig)
    cap = lambda b, r: (b, BONES[b][1], b, BONES[b][2], r)
    cape_ = Sway([[c + str(i) for i in (1, 2, 3)] for c in ("cl", "cm", "cr")], freq=(7.5, 5.5, 4.0), drag=2.6, link=True, limit=80, floor=0.03,
                 caps=[cap("thigh.L", 0.17), cap("thigh.R", 0.17), cap("shin.L", 0.16), cap("shin.R", 0.16), ("hips", (0, 0, 1.22), "chest", (0, 0.02, 1.72), 0.29)])
    H.setup([cape_], dict(sema=[("sema", (0, -1, 0), 1.0)], lid=[("lid", (1, 0, 0), 1.0)]))
    H.ball = 0.245 / H.scale                              # จุดหมุนปลายรองเท้าเหล็ก
    H.follow = [("paul.L", "upperarm.L", 0.42), ("paul.R", "upperarm.R", 0.42), ("tas.L", "thigh.L", (0.85, 0.12)), ("tas.R", "thigh.R", (0.85, 0.12))]
    P, K, mg = H.at, A.K, A.merge
    # ยืนเฝ้า: ไหล่แผงกั้นหันหาศัตรู ดาบชี้เฉียงแตะพื้นขวาหน้า แขนสัญญาณตกครึ่งทาง
    B = P(HIP=(0.02, 0, -0.07), hrot=(-14, 4, 0), chest=(-6, 6, 0), head=(18, 0, 0), RW=(0.52, 0.62, -0.55), RA=(-0.55, 0.15, -0.6), RH=(0.66, 0.08, 1.24), RE=(1, -0.5, 0.1),
          LW=(0.3, 0.9, 0.1), LA=(0.1, 0.3, -1), LH=(-0.74, 0.14, 1.18), LE=(-1, -0.5, 0.1), RF=(0.27, -0.14, -34), LF=(-0.25, 0.20, 10), sema=(-16.0,), lid=(4.0,), two=(0.0, -0.23))

    if os.environ.get("POSES"):
        li = [B]
        H.clip("idle", [K(i * 0.5, "hold", base=q) for i, q in enumerate(li)] + [K(len(li) * 0.5, "hold", base=li[-1])])
        return

    def idle(p):
        s, c = math.sin(TAU * p), math.cos(TAU * p)
        d = dict(B)
        d["hip"] = (B["hip"][0] + 0.004 * c, B["hip"][1], B["hip"][2] - 0.011 * (0.5 + 0.5 * s))
        d["chest"] = (-6 + 0.8 * c, 6 - 2.2 * s, 0.7 * c)
        d["head"] = (18 + 7 * math.sin(TAU * p + 0.6), 1.6 * s, 0)
        d["rh"] = tuple(np.array(B["rh"]) + (0, 0.004 * c, 0.010 * math.sin(TAU * p - 0.7)))
        d["lh"] = tuple(np.array(B["lh"]) + (0.006 * c, 0.006 * s, 0.012 * math.sin(TAU * p - 0.9)))
        blink = smooth(0.62, 0.66, p) - smooth(0.70, 0.78, p)
        d["lid"] = (4 + 3 * s + 22 * blink,)
        d["sema"] = (-16 + 3.0 * math.sin(TAU * p + 1.2) + 1.5 * math.sin(TAU * 3 * p),)
        return d

    H.func("idle", 2.4, idle, wind=(0.35, -0.25, 0))
    B = {**H.zero, **A.DEFAULT, **B, **idle(0.0)}

    # เดินเหล็กหนัก: ก้าวยาว ลากดาบไว้ข้างหลังขวา แขนสัญญาณกระดกตามจังหวะเท้า
    M0 = P(B, HIP=(0, 0.03, -0.12), hrot=(0, 14, 0), chest=(0, 10, 0), head=(0, -18, 0), RW=(0.42, -0.80, -0.36), RA=(-0.1, -0.35, -1), RH=(0.72, -0.06, 1.20), RE=(1, -0.6, 0.0), LH=(-0.72, 0.10, 1.18), LW=(0.15, 1, 0.1), LA=(0.4, 0.1, -1), LE=(-1, -0.7, 0))

    def move(p):
        c, s = math.cos(TAU * p), math.sin(TAU * p)
        (rf, rfr), (lf, lfr) = H.gaitfoot(p, STRIDE, 0.17, DUTY, 0.155, -8, 34, 14), H.gaitfoot(p + 0.5, STRIDE, 0.17, DUTY, -0.155, 8, 34, 14)
        b2 = math.cos(2 * TAU * (p - 0.06))
        return mg(M0, hip=(-0.030 * math.sin(TAU * (p + 0.02)), 0.03, -0.095 - 0.026 * b2), hrot=(9 * c, 14, -3.5 * math.sin(TAU * (p + 0.03))), chest=(-15 * c, 9 + 3 * b2, 4 * s),
                  head=(6 * c, -20 + 3 * math.cos(2 * TAU * (p - 0.18)), -2 * s), rh=(M0["rh"][0], M0["rh"][1] - 0.05 * c, M0["rh"][2] + 0.012 * b2),
                  lh=(M0["lh"][0] + 0.02 * s, M0["lh"][1] + 0.24 * c, M0["lh"][2] + 0.05 * max(0, c)), rf=rf, rfr=rfr, lf=lf, lfr=lfr, lid=(0.0,), sema=(-8 + 9 * math.cos(2 * TAU * (p - 0.14)),))

    H.func("move", STEP, move, wind=(0, -META["walkSpeed"] * 0.5, 0.1))

    # ---- attack1 ผ่าลง: แขนสัญญาณยกตั้ง = เตือน  ง้างสองมือสุดตัว -> ก้าวฟาดลิ้นรางลงพื้น แขนสัญญาณตกกระแทก
    a0 = P(B, HIP=(0.05, -0.08, -0.12), hrot=(-24, 0, 2), chest=(-18, 2, 2), head=(38, 0, 0), RH=(0.82, -0.08, 1.70), RW=(0.60, -0.50, 0.62), RA=(0.35, 0.80, 0.30), RE=(1, -0.3, 0.2), LH=(-0.56, 0.44, 1.30), LE=(-1, 0.0, -0.4),
           RF=(0.30, -0.26, -46), LF=(-0.22, 0.24, 6), sema=(20.0,), lid=(-20.0,))
    a1 = P(B, HIP=(0.05, -0.17, -0.10), hrot=(-30, -8, 2), chest=(-22, -13, 3), head=(50, 8, 0), RH=(0.50, -0.30, 2.50), RW=(0.14, -0.62, 0.78), RA=(0.05, 0.78, 0.62), RE=(1, 0.0, 0.3), LH=(-0.40, 0.66, 1.42), LW=(0.6, 0.7, 0.3), LA=(0.1, 0.4, -0.9), LE=(-1, 0.1, -0.5),
           RF=(0.31, -0.36, -48), LF=(-0.20, 0.30, 4, -8), sema=(66.0,), lid=(-64.0,))
    a2 = P(a1, HIP=(0.05, -0.22, -0.13), chest=(-26, -16, 3), hrot=(-32, -10, 2), head=(56, 11, 0), RH=(0.48, -0.42, 2.52), RW=(0.12, -0.80, 0.58), RA=(0.05, 0.58, 0.80), LH=(-0.38, 0.72, 1.46), sema=(74.0,), lid=(-70.0,))
    am = P(B, HIP=(0.02, 0.14, -0.14), hrot=(-6, 10, 0), chest=(-4, 8, 0), head=(12, -12, 0), two=(0.6, -0.23), RH=(0.22, 0.56, 2.22), RW=(0.04, 0.50, 0.86), RA=(0.0, 0.86, -0.50), LA=(0.0, 0.86, -0.50), RE=(1, 0.1, -0.2), LH=(-0.10, 0.70, 1.86), LE=(-1, 0.1, -0.2),
           RF=(0.24, 0.22, -16, 10, 0.12), LF=(-0.22, 0.30, 6), sema=(60.0,), lid=(-60.0,))
    a3 = P(B, HIP=(0.0, 0.36, -0.40), hrot=(8, 24, 0), chest=(8, 24, 0), head=(-14, -30, 0), two=(1.0, -0.23), RH=(0.06, 0.98, 0.78), RW=(0.0, 0.94, -0.30), RA=(0.0, -0.30, -0.95), LA=(0.0, -0.30, -0.95), RE=(1, 0.0, -0.4), LE=(-1, 0.0, -0.4),
           RF=(0.22, 0.62, -6), LF=(-0.25, -0.22, 26, 34), sema=(-30.0,), lid=(-40.0,))
    a4 = P(a3, HIP=(0.0, 0.38, -0.44), chest=(9, 27, 0), head=(-15, -34, 0), RH=(0.06, 0.98, 0.70), RW=(0.0, 0.95, -0.27), sema=(-58.0,), lid=(-20.0,))
    a5 = P(B, HIP=(0.02, 0.16, -0.20), hrot=(-4, 10, 0), chest=(0, 14, 0), head=(4, -14, 0), two=(0.55, -0.23), RH=(0.40, 0.66, 1.05), RW=(0.25, 0.90, -0.30), RA=(-0.3, -0.2, -0.9), LA=(-0.2, -0.2, -0.9), RF=(0.25, 0.26, -18, 0, 0.10), LF=(-0.25, 0.02, 16, 8), sema=(-34.0,), lid=(6.0,))
    H.clip("attack1", [K(0, base=B), K(0.27, "io", base=a0), K(0.53, "out", base=a1), K(0.733, "io", base=a2), K(0.80, "in", base=am), K(0.8667, "lin", base=a3), K(0.93, "out", base=a4), K(1.00, "io", base=a3, sema=(-44.0,)), K(1.20, "io", base=mg(a4, sema=(-52.0,))),
                       K(1.50, "io", base=a5), K(1.80, "io", base=B)])

    # ---- attack2 กวาดกว้าง: บิดเก็บดาบหลังขวา -> กวาดครึ่งวงระดับเอว ผ้าใบกางตาม
    b0 = P(B, HIP=(0.06, -0.08, -0.16), hrot=(-26, 6, 3), chest=(-22, 4, 4), head=(44, -6, -4), RH=(0.86, -0.22, 1.42), RW=(0.70, -0.70, 0.10), RA=(0.70, 0.70, 0.0), RE=(0.8, -0.6, 0.3), LH=(-0.52, 0.52, 1.22), LW=(0.6, 0.7, 0.3), LA=(0.1, 0.4, -0.9), LE=(-1, 0.0, -0.5),
           RF=(0.32, -0.24, -52), LF=(-0.25, 0.26, 4), sema=(30.0,), lid=(-30.0,))
    b1 = P(b0, HIP=(0.08, -0.12, -0.24), hrot=(-32, 8, 4), chest=(-32, 4, 6), head=(58, -8, -6), RH=(0.78, -0.42, 1.46), RW=(0.34, -0.93, 0.14), RA=(0.93, 0.34, 0.0), LH=(-0.46, 0.62, 1.16), sema=(68.0,), lid=(-66.0,))
    b2 = P(b1, HIP=(0.08, -0.13, -0.26), chest=(-36, 4, 7), head=(62, -8, -6), RH=(0.74, -0.48, 1.47), RW=(0.22, -0.96, 0.15), RA=(0.96, 0.22, 0.0), sema=(75.0,), lid=(-70.0,))
    s1 = P(B, HIP=(0.05, 0.04, -0.28), hrot=(-14, 12, 0), chest=(-12, 10, 2), head=(20, -14, 0), RH=(0.86, 0.36, 1.12), RW=(0.98, 0.10, -0.12), RA=(-0.10, 0.98, 0.0), RE=(0.8, -0.6, 0.2), LH=(-0.62, 0.26, 1.36), LW=(0.2, 0.8, 0.5), LE=(-1, -0.4, 0),
           RF=(0.30, -0.10, -36, 8), LF=(-0.26, 0.26, 6), sema=(50.0,), lid=(-60.0,))
    s2 = P(s1, HIP=(0.0, 0.16, -0.30), hrot=(14, 14, 0), chest=(14, 10, 0), head=(-20, -16, 0), RH=(0.30, 0.90, 0.98), RW=(0.10, 0.98, -0.12), RA=(-0.98, 0.10, 0.0), RE=(0.9, -0.2, 0.2), LH=(-0.80, 0.0, 1.40), LW=(-0.3, 0.5, 0.8), RF=(0.29, 0.10, -20, 6), LF=(-0.26, 0.26, 12), sema=(10.0,))
    s3 = P(s1, HIP=(-0.05, 0.18, -0.28), hrot=(36, 10, -3), chest=(36, 8, -4), head=(-52, -10, 2), RH=(-0.44, 0.66, 1.12), RW=(-0.95, -0.28, 0.10), RA=(0.28, -0.95, 0.0), RE=(0.8, 0.6, 0.1), LH=(-0.70, -0.42, 1.50), LW=(-0.5, -0.4, 0.8), RF=(0.28, 0.20, -6, 10), LF=(-0.26, 0.24, 24), sema=(-46.0,), lid=(-40.0,))
    s4 = P(s3, HIP=(-0.06, 0.17, -0.26), hrot=(42, 9, -4), chest=(44, 6, -5), head=(-62, -8, 3), RH=(-0.52, 0.50, 1.22), RW=(-0.62, -0.76, 0.18), RA=(0.76, -0.62, 0.0), sema=(-60.0,), lid=(-10.0,))
    b5 = P(B, HIP=(0.0, 0.08, -0.15), hrot=(10, 8, 0), chest=(8, 10, 0), head=(-10, -8, 0), RH=(0.36, 0.70, 1.20), RW=(0.30, 0.85, 0.25), RA=(-0.60, 0.30, -0.5), LH=(-0.74, 0.04, 1.26), RF=(0.27, 0.06, -20, 0, 0.08), LF=(-0.25, 0.22, 14), sema=(-30.0,))
    H.clip("attack2", [K(0, base=B), K(0.30, "io", base=b0), K(0.56, "out", base=b1), K(0.7667, "io", base=b2), K(0.8333, "in", base=s1), K(0.8667, "lin", base=s2), K(0.90, "lin", base=s3), K(1.03, "out", base=s4), K(1.20, "io", base=mg(s4, sema=(-50.0,))), K(1.50, "io", base=b5), K(1.7667, "io", base=B)], wind=(0, 0, 0))

    # ---- attack3 กระแทกไหล่: ย่อหันไหล่แผงกั้นไปข้างหน้า กระทืบเท้าตั้งหลัก แขนสัญญาณสับขึ้น -> พุ่ง -> ไถลเบรก
    c0 = P(B, HIP=(0.0, -0.10, -0.26), hrot=(-44, 12, 0), chest=(-16, 18, -4), head=(58, -16, 0), RH=(0.78, -0.40, 1.02), RW=(0.45, -0.86, -0.22), RA=(0.0, -0.2, -1), RE=(1, -0.6, 0.3), LH=(-0.12, 0.66, 1.34), LW=(0.9, 0.3, 0.3), LA=(0.1, 0.9, -0.2), LE=(-0.8, 0.5, -0.4),
           RF=(0.32, -0.36, -60), LF=(-0.18, 0.30, -10), sema=(-50.0,), lid=(12.0,))
    c1 = P(c0, HIP=(0.0, -0.20, -0.38), hrot=(-50, 20, 0), chest=(-20, 26, -6), head=(68, -28, 2), RH=(0.72, -0.56, 0.90), RW=(0.38, -0.90, -0.10), LH=(-0.08, 0.58, 1.18), RF=(0.33, -0.48, -64, 10), sema=(70.0,), lid=(-68.0,))
    stamp = P(c1, HIP=(0.0, -0.12, -0.28), LF=(-0.18, 0.34, -10, 0, 0.20), sema=(30.0,))
    D0 = P(B, HIP=(0.0, 0.20, -0.30), hrot=(-34, 34, 0), chest=(-18, 18, -4), head=(50, -40, 0), RH=(0.74, -0.42, 1.02), RW=(0.35, -0.92, 0.12), RA=(0.0, 0.1, -1), RE=(1, -0.6, 0.3), LH=(-0.10, 0.86, 1.10), LW=(0.9, 0.3, 0.3), LA=(0.1, 0.9, -0.2), LE=(-0.8, 0.5, -0.4), sema=(-30.0,), lid=(-60.0,))
    br = P(B, HIP=(0.0, 0.10, -0.36), hrot=(-24, 2, 0), chest=(-10, 2, 0), head=(32, -4, 0), RH=(0.84, 0.10, 1.12), RW=(0.75, 0.40, -0.42), RA=(-0.5, 0.1, -0.7), LH=(-0.50, 0.60, 1.40), LE=(-1, 0.2, -0.2), RF=(0.28, -0.30, -50, 16), LF=(-0.24, 0.52, -4, -10), sema=(24.0,), lid=(-30.0,))
    dash = META["attacks"]["attack3"]
    t0, t1, T = dash["hit"][0], dash["hit"][0] + dash["time"], dash["dur"]

    def run(p, c):
        t = p * T
        w = smooth(t0 - 0.04, t0 + 0.05, t) * (1 - smooth(t1 - 0.03, t1 + 0.09, t))
        if w > 0:
            q = (t - t0) / 0.30 + 0.80
            (rf, rfr), (lf, lfr) = H.gaitfoot(q, 1.55, 0.26, 0.44, 0.15, -30, 50, 8), H.gaitfoot(q + 0.5, 1.55, 0.26, 0.44, -0.15, -8, 50, 8)
            for k, v in (("rf", rf), ("rfr", rfr), ("lf", lf), ("lfr", lfr)):
                c[k] = tuple(np.asarray(c[k], float) * (1 - w) + np.asarray(v, float) * w)
            c["hip"] = tuple(np.asarray(c["hip"], float) + (0, 0, 0.030 * math.sin(2 * TAU * q) * w))
            c["chest"] = (c["chest"][0] + 5 * math.cos(TAU * q) * w, c["chest"][1], c["chest"][2])
            c["sema"] = (float(np.ravel(c["sema"])[0]) + 10 * math.sin(2 * TAU * q) * w,)
        return c

    H.clip("attack3", [K(0, base=B), K(0.30, "io", base=c0), K(0.40, "out", base=stamp), K(0.4667, "in", base=c1), K(0.72, "io", base=mg(c1, hip=(c1["hip"][0], c1["hip"][1] - 0.02, c1["hip"][2] - 0.02), sema=(78.0,))), K(0.80, "in", base=D0), K(t1 - 0.04, "lin", base=mg(D0, sema=(-20.0,))),
                       K(t1 + 0.08, "out", base=br), K(1.58, "io", base=mg(br, sema=(-24.0,), lid=(-10.0,))), K(T, "io", base=B)], over=run)

    # ---- โดนตี: ชุดเกราะลั่น เปลือกตากระพริบ แขนสัญญาณสะบัด
    hk = P(B, HIP=(-0.02, -0.12, -0.10), hrot=(-4, -9, -5), chest=(4, -14, 6), head=(4, -10, -12), RH=(0.74, 0.02, 1.20), RW=(0.70, 0.50, -0.42), LH=(-0.84, 0.18, 1.30), sema=(34.0,), lid=(26.0,))
    H.clip("hit", [K(0, base=B), K(0.0667, "out", base=hk), K(0.18, "io", base=mg(hk, chest=(-4, 2, -3), head=(14, 6, 6), sema=(-34.0,), lid=(10.0,))), K(0.3667, "io", base=B)])

    # ---- ตาย: เข่าทรุด ยันดาบไว้ โคมดับ (เปลือกตาปิด) แล้วคว่ำไปข้างหน้า แขนสัญญาณตกสุด
    d1 = P(B, HIP=(0, -0.14, -0.10), hrot=(-6, -10, 3), chest=(-4, -14, 4), head=(8, 14, -10), RH=(0.66, 0.20, 1.24), RW=(0.45, 0.45, -0.75), LH=(-0.86, 0.10, 1.32), sema=(60.0,), lid=(-66.0,))
    d2 = P(B, HIP=(0.02, -0.02, -0.66), hrot=(0, 14, 0), chest=(0, 22, 2), head=(0, 18, 4), RH=(0.42, 0.62, 0.92), RW=(0.30, 0.84, -0.40), RA=(-0.3, -0.3, -0.85), RE=(1, 0.0, 0.0), LH=(-0.56, 0.38, 0.62), LW=(0.2, 1, -0.2), RF=(0.24, 0.32, -14), LF=(-0.24, -0.46, 10, 62), LK=(-0.2, 1, -0.3), sema=(-20.0,), lid=(-10.0,))
    d3 = P(d2, HIP=(0.02, 0.0, -0.69), chest=(0, 30, 3), head=(4, 34, 10), RH=(0.44, 0.66, 0.80), RW=(0.30, 0.88, -0.35), sema=(-74.0,), lid=(30.0,))
    d4 = P(B, HIP=(0.0, 0.10, -0.86), hrot=(4, 90, -3), chest=(2, 8, 0), head=(26, -10, 8), RH=(0.62, 1.02, 0.17), RW=(0.40, 0.92, -0.02), RA=(0.9, -0.4, 0.0), RE=(1, 0.2, 0.3), LH=(-0.70, 0.78, 0.16), LW=(-0.2, 1, 0.0), LA=(-1, 0.1, 0.1), LE=(-1, 0.1, 0.3),
           RF=(0.28, -1.12, -20, 84, 0.02), LF=(-0.28, -1.16, 20, 84, 0.02), RK=(1, 0.0, 0.2), LK=(-1, 0.0, 0.2), sema=(-86.0,), lid=(38.0,))
    H.clip("death", [K(0, base=B), K(0.13, "out", base=d1), K(0.43, "in", base=d2), K(0.72, "io", base=d3), K(0.98, "in", base=d4), K(1.06, "out", base=mg(d4, hip=(d4["hip"][0], d4["hip"][1], d4["hip"][2] + 0.03))), K(1.14, "in", base=d4), K(1.40, "lin", base=d4)], grav=2.6)

    # ---- เกิด: เสาสัญญาณโผล่จากพื้นก่อน ตามด้วยอัศวินคุกเข่ายันดาบ ไฟติด แล้วลุกขึ้น
    u0 = P(B, HIP=(0.02, 0.0, -0.64), hrot=(0, 10, 0), chest=(0, 22, 0), head=(0, 24, 0), RH=(0.46, 0.60, 0.98), RW=(0.34, 0.80, -0.45), RA=(-0.3, -0.3, -0.85), RE=(1, 0.0, 0.0), LH=(-0.40, 0.46, 0.86), LE=(-1, 0.1, 0), RF=(0.24, 0.34, -12), LF=(-0.24, -0.40, 10, 60), LK=(-0.2, 1, -0.3), sema=(-84.0,), lid=(34.0,))
    u1 = P(B, HIP=(0.0, -0.02, 0.0), hrot=(-10, -4, 0), chest=(-6, -8, 0), head=(16, -4, 0), RH=(0.78, 0.10, 1.40), RW=(0.70, 0.55, -0.20), LH=(-0.84, 0.10, 1.34), sema=(40.0,), lid=(-60.0,))
    H.clip("spawn", [K(0, base=mg(u0, sink=(3.35,), sema=(0.0,))), K(0.50, "out", base=mg(u0, sink=(0.0,), sema=(-60.0,))), K(0.60, "io", base=mg(u0, sema=(-84.0,), lid=(20.0,))), K(0.84, "out", base=u1), K(1.0667, "io", base=B)], floor=False)


if __name__ == "__main__":
    build()
