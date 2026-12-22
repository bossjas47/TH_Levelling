"""กินรีดาบ (แรงค์ A) - นักรบหญิงครึ่งนกผู้เฝ้าประตูป่ากลับหัว เกราะแล็กเกอร์ดำขลิบทองปิดมิดชิด หน้ากากซีด ขนทุกเส้นคือใบมีด
รำอยู่ตลอดเวลา ดาบเสี้ยวจันทร์คู่กรีดเป็นวง หางมีเส้นยาวปลายพายแบบนกแซงแซวหางบ่วง"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import humanoid as HU  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

NAME = "kinnari"
# 0 ชุดรัดใน 1 ผ้าม่วงดำ 2 หน้ากากซีด 3 แข้งนก 4 เหล็กซีด 5 เงาลึก 6 ขนด้าน 20 แล็กเกอร์ดำ 21 ทอง 22 ขนใบมีดม่วงดำ 23 เหล็กดาบ 24 เรืองทอง
PAL = {0: "#39344e", 1: "#4b3870", 2: "#aeb0c6", 3: "#7d6f58", 4: "#a9a9bd", 5: "#241d30", 6: "#453f6e", 20: "#322e4a", 21: "#b8a670", 22: "#453f6c", 23: "#66668c", 24: "#ffd86b"}
F = np.float32

BONES = HU.human_bones(1.78, shoulder=0.146, hip=0.080, arm=1.02, leg=1.10, neck=1.15, extra=False)
for s_, x_ in ((".L", 1), (".R", -1)):                     # ขานก: เข่าไปหน้า ข้อเท้าไปหลังลอยสูง ปลายกระดูกเท้า = จุดแตะพื้น
    BONES["thigh" + s_] = ("hips", (0.083 * x_, 0.0, 1.015), (0.112 * x_, -0.160, 0.705))
    BONES["shin" + s_] = ("thigh" + s_, (0.112 * x_, -0.160, 0.705), (0.116 * x_, 0.140, 0.420))
    BONES["foot" + s_] = ("shin" + s_, (0.116 * x_, 0.140, 0.420), (0.120 * x_, -0.040, 0.0))
    BONES["wing1" + s_] = ("chest", (0.055 * x_, 0.110, 1.470), (0.290 * x_, 0.200, 1.690))
    BONES["wing2" + s_] = ("wing1" + s_, (0.290 * x_, 0.200, 1.690), (0.625 * x_, 0.235, 1.675))
    BONES["wing3" + s_] = ("wing2" + s_, (0.625 * x_, 0.235, 1.675), (0.830 * x_, 0.235, 1.585))
    BONES["wing4" + s_] = ("wing3" + s_, (0.625 * x_, 0.235, 1.675), (0.860 * x_, 0.235, 1.660))
    BONES["tlf" + s_] = ("tl1", (0.0, 0.130, 1.050), (0.12 * x_, 0.420, 0.930))
    BONES["st1" + s_] = ("tl1", (0.030 * x_, 0.420, 0.880), (0.060 * x_, 0.760, 0.700))
    BONES["st2" + s_] = ("st1" + s_, (0.060 * x_, 0.760, 0.700), (0.100 * x_, 1.080, 0.560))
BONES["tl1"] = ("hips", (0, 0.090, 1.060), (0, 0.420, 0.900))
BONES["tl2"] = ("tl1", (0, 0.420, 0.900), (0, 0.800, 0.700))
BONES["sash1"] = ("hips", (0, -0.110, 1.040), (0, -0.150, 0.800))
BONES["sash2"] = ("sash1", (0, -0.150, 0.800), (0, -0.160, 0.540))
BONES["crest1"] = ("head", (0, 0.030, 1.810), (0, 0.110, 2.000))
BONES["crest2"] = ("crest1", (0, 0.110, 2.000), (0, 0.240, 2.180))
_o = ["root", "hips", "spine", "chest", "neck", "head"]
BONES = {n: BONES[n] for n in _o + [n for n in BONES if n not in _o and n not in ("tlf.L", "tlf.R", "st1.L", "st1.R", "st2.L", "st2.R")] + ["tlf.L", "tlf.R", "st1.L", "st1.R", "st2.L", "st2.R"]}
H = {n: np.array(b[1], float) for n, b in BONES.items()}
T = {n: np.array(b[2], float) for n, b in BONES.items()}


# ---------------------------------------------------------------- ตัวช่วยเฉพาะไฟล์นี้
def vane(pts, w, side, bones, n=5, th=0.16, rim=0.22, main=22, lit=21, back=None, prof=(0.45, 0.86, 1.0, 0.78, 0.0), flip=False, c0=0.55, t0=0.0, t1=1.0):
    """ใบมีด/ขนนก: หน้าตัดรูปว่าว ขอบหนึ่งข้างเป็นทอง  bones = {ชื่อ: น้ำหนัก} หรือรายการกระดูกไล่ตามยาว"""
    P = S.catmull(pts, n)
    Tn = S.norm(np.gradient(P, axis=0))
    t = np.linspace(0, 1, n)
    q = np.interp(t, np.linspace(0, 1, len(prof)), prof)
    s0 = S.v3(side) * (-1 if flip else 1)
    back = main if back is None else back
    V, C = [], []
    for i in range(n):
        s = S.norm(s0 - Tn[i] * float(s0 @ Tn[i]))
        u = np.cross(Tn[i], s)
        h = w * q[i] * 0.5
        d = th * w * (0.35 + 0.65 * q[i]) * 0.5 if q[i] > 0 else 0
        r = min(rim * w * (0.55 + 0.45 * q[i]), h * 1.2)
        V += [P[i] - s * h, P[i] - s * (h - r) + u * d, P[i] + s * h, P[i] - s * (h - r) - u * d]
        C += [(c0 + (1 - c0) * t[i],) * 3] * 4
    faces, fs = [], []
    for r in range(n - 1):
        for i, sl in enumerate((lit, main, back, lit)):
            j = (i + 1) % 4
            if q[r + 1] <= 0:
                faces.append((r * 4 + j, r * 4 + i, (r + 1) * 4))
            else:
                faces.append((r * 4 + j, r * 4 + i, (r + 1) * 4 + i, (r + 1) * 4 + j))
            fs.append(sl)
    if q[0] > 0:
        faces.append((0, 1, 2, 3))
        fs.append(main)
    N = len(V)
    if isinstance(bones, dict):
        ww = {b: np.full(N, a, F) for b, a in bones.items()}
    else:
        ww = S._chain_weights(np.repeat(t0 + (t1 - t0) * t, 4), bones)
    ch = S.Chunk(np.asarray(V, F), faces, main, None, 28, color=np.asarray(C, F), weights=ww, fslot=fs)
    return tidy(ch)


def tidy(ch):
    used = sorted({i for f in ch.f for i in f})
    mp = {o: k for k, o in enumerate(used)}
    ch.f = [tuple(mp[i] for i in f) for f in ch.f]
    ch.v, ch.c = ch.v[used], ch.c[used]
    if ch.w:
        ch.w = {b: a[used] for b, a in ch.w.items()}
    return ch


def inlay(sc, pts, w, slot=21, n=8, lift=0.004, taper=(1, 1), weights=None, shade=1.0):
    """เส้นทองฝังบนผิวก้อนปั้น: ริบบิ้นบางแนบผิว (2 สามเหลี่ยมต่อช่วง)"""
    P = S.catmull(pts, n)
    for _ in range(4):
        P = P - sc.grad(P) * sc.dist(P)[:, None]
    N = sc.grad(P)
    Tn = S.norm(np.gradient(P, axis=0))
    B = S.norm(np.cross(Tn, N))
    k = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(taper)), taper)[:, None] * w * 0.5
    L, R = P - B * k, P + B * k
    for q in (L, R):
        q -= sc.grad(q) * (sc.dist(q)[:, None] - lift)
    V = np.concatenate([L, R]).astype(F)
    Ns = np.concatenate([N, N]).astype(F)
    faces = []
    for i in range(n - 1):
        f = (i, i + 1, n + i + 1, n + i)
        a, b, c = V[f[0]], V[f[1]], V[f[2]]
        faces.append(f if float(np.cross(b - a, c - a) @ N[i]) > 0 else tuple(reversed(f)))
    return S.Chunk(V, faces, slot, Ns, color=np.full((2 * n, 3), shade, F), weights=weights if weights else sc.weights(V))


def crescent():
    """ดาบเสี้ยวจันทร์: ด้ามอยู่ในโค้ง ปลายบนยาวเป็นคมฟัน ปลายล่างงุ้มกันมือ (ด้ามที่จุดกำเนิด คมหัน -Y)"""
    n = 13
    a = np.radians(np.linspace(-58, 92, n))
    t = np.linspace(0, 1, n)
    R = 0.455 + 0.165 * t ** 1.4
    yc, zc = 0.325, 0.130
    out = np.stack([yc - R * np.cos(a), zc + R * np.sin(a)], 1)
    wd = np.interp(t, (0, 0.12, 0.35, 0.55, 0.8, 0.93, 1), (0, 0.055, 0.105, 0.112, 0.082, 0.045, 0))
    nr = np.stack([np.cos(a), -np.sin(a)], 1)                      # เข้าหาศูนย์กลาง
    V, faces, fs = [], [], []
    for i in range(n):
        o, m_ = out[i], nr[i]
        e = min(0.026, wd[i] * 0.42)
        th = 0.013 * min(1, wd[i] / 0.05)
        b, s = o + m_ * e, o + m_ * wd[i]
        V += [(0, *o), (th * 0.8, *b), (th, *s), (-th, *s), (-th * 0.8, *b)]
    for r in range(n - 1):
        for i, sl in enumerate((24, 23, 21, 23, 24)):
            j = (i + 1) % 5
            faces.append((r * 5 + i, r * 5 + j, (r + 1) * 5 + j, (r + 1) * 5 + i))
            fs.append(sl)
    V, f2 = np.asarray(V, F), []
    keep = []
    for f, s in zip(faces, fs):                                      # หัวท้ายยุบเป็นจุดเดียว
        g = []
        for i in f:
            i = 0 if i < 5 else ((n - 1) * 5 if i >= (n - 1) * 5 else i)
            if i not in g:
                g.append(i)
        if len(g) >= 3:
            f2.append(tuple(g))
            keep.append(s)
    c = tidy(S._orient(S.Chunk(V, f2, 23, None, 25, fslot=keep)))
    parts = [c, S.pipe([(0, 0, -0.115), (0, 0, 0.115)], 0.0135, 5, 6)]
    for z, y1 in ((0.118, -0.045), (-0.108, -0.030)):                # ก้ามทองยึดด้ามกับใบ
        parts.append(S.slab([(0.022, -0.020), (0.026, 0.016), (-0.030, 0.020), (y1 - 0.045, 0.030), (y1 - 0.045, -0.010), (-0.020, -0.016)], 0.022, 21, "yz", 0.006, (0, 0, z)))
    parts.append(S.lathe([(0.019, -0.030), (0.0, 0.030)], 21, 5, (0, 0.010, -0.150), axis=(0, 0.25, -1)))
    return parts


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = M.Model(NAME, PAL, ao=0.6, ao_scale=1.0)
    add = lambda ch, **kw: m.add(ch, **kw)
    h = H
    # ---------------- ร่างในชุดรัด (แขน คอ)
    body = HU.body_sculpt(BONES, 0, voxel=0.0125, muscle=0.80, slim=0.86, parts={"arms", "neck"}, adapt=0.35)
    m.sculpt(body, tris=190)
    hands = HU.body_sculpt(BONES, 20, voxel=0.0115, muscle=0.8, slim=0.86, parts={"hands"}, hand=0.92, adapt=0.35)
    m.sculpt(hands, tris=170, field=False)
    # ---------------- เกราะอก: สันกลางเหมือนกระดูกอกนก เอวคอดเป็นปล้อง
    cu = S.Sculpt(20, voxel=0.0125, adapt=0.3, wsoft=0.03)
    cu.add(S.ell((0, 0.006, 1.405), (0.140, 0.104, 0.150)), 0.02, "chest")
    cu.add(S.ell((0, 0.012, 1.485), (0.150, 0.064, 0.045)), 0.04, "chest")
    cu.add(S.ell((0.055, -0.052, 1.395), (0.072, 0.062, 0.070), (-10, 0, 0)), 0.035, "chest", mir=True)
    cu.add(S.cone((0, -0.098, 1.475), (0, -0.112, 1.330), 0.014, 0.020), 0.04, "chest")
    cu.add(S.ell((0, 0.004, 1.245), (0.092, 0.074, 0.100)), 0.05, "spine")
    cu.add(S.ell((0, 0.008, 1.080), (0.128, 0.098, 0.075)), 0.05, "hips")
    cu.cut(S.torus((0, 0.004, 1.292), 0.128, 0.018, (0, 0, 0)), 0.012)
    m.sculpt(cu, tris=460)
    for x in (0.0,):
        add(inlay(cu, [(0, -0.12, 1.500), (0, -0.14, 1.400), (0, -0.14, 1.300)], 0.016, n=5, taper=(0.4, 1.4, 0.2)))
    for sx in (-1, 1):                                               # ลายเปลวทองบนอก
        add(inlay(cu, [(0.012 * sx, -0.14, 1.345), (0.050 * sx, -0.14, 1.330), (0.100 * sx, -0.10, 1.355), (0.128 * sx, -0.05, 1.420)], 0.015, n=7, taper=(0.4, 1.2, 1.0, 0.2)))
        add(inlay(cu, [(0.018 * sx, -0.13, 1.480), (0.060 * sx, -0.11, 1.455), (0.105 * sx, -0.08, 1.470), (0.135 * sx, -0.04, 1.500)], 0.011, n=6, taper=(0.3, 1.2, 0.8, 0.2)))
        add(inlay(cu, [(0.0, -0.10, 1.215), (0.055 * sx, -0.08, 1.232), (0.090 * sx, 0.0, 1.250), (0.055 * sx, 0.09, 1.240), (0.0, 0.10, 1.225)], 0.012, n=8))
        add(inlay(cu, [(0.0, 0.12, 1.500), (0.045 * sx, 0.12, 1.420), (0.020 * sx, 0.11, 1.330), (0.0, 0.10, 1.290)], 0.012, n=6, taper=(0.3, 1.2, 0.3)))
    # คอเกราะตั้งสูง ปลายบานเป็นปีก
    add(S.loft([dict(c=(0, 0.004, 1.500), r=(0.098, 0.076)), dict(c=(0, 0.006, 1.545), r=(0.066, 0.062)), dict(c=(0, 0.004, 1.592), r=(0.0735, 0.0695), zwob=lambda t: 0.030 * abs(math.cos(t)) ** 2 + 0.012 * math.sin(t))], 20, 12, angle=30, cap=(False, True)), bone="neck")
    rim = lambda t: 0.030 * abs(math.cos(t)) ** 2 + 0.012 * math.sin(t)
    add(S.loft([dict(c=(0, 0.004, 1.590), r=(0.0735, 0.0695), zwob=rim), dict(c=(0, 0.004, 1.600), r=(0.0800, 0.0760), zwob=rim), dict(c=(0, 0.004, 1.609), r=(0.0740, 0.0700), zwob=rim)], 21, 12, angle=40, cap=(True, False)), bone="neck")
    # ---------------- หัว: หมวกแล็กเกอร์ หน้ากากซีด ตาเฉียง
    he = S.Sculpt(20, voxel=0.0105, adapt=0.3)
    he.add(S.ell((0, 0.016, 1.735), (0.086, 0.104, 0.106)), 0.02, "head")
    he.add(S.cone((0, 0.060, 1.800), (0, 0.130, 1.835), 0.060, 0.030), 0.05, "head")
    he.add(S.ell((0, -0.070, 1.800), (0.052, 0.048, 0.032), (28, 0, 0)), 0.03, "head")            # กระบังคิ้วแหลม
    he.add(S.cone((0, -0.095, 1.795), (0, -0.128, 1.748), 0.020, 0.007), 0.02, "head")            # จะงอยปลายกระบัง
    he.cut(S.ell((0, -0.105, 1.690), (0.062, 0.075, 0.085)), 0.012)
    m.sculpt(he, tris=250, field=False)
    fa = S.Sculpt(2, voxel=0.0095, adapt=0.25)
    fa.add(S.ell((0, -0.030, 1.712), (0.063, 0.070, 0.082)), 0.02, "head")
    fa.add(S.ell((0, -0.066, 1.655), (0.028, 0.030, 0.026)), 0.03, "head")                          # คาง
    fa.add(S.cone((0, -0.094, 1.742), (0, -0.109, 1.694), 0.008, 0.010), 0.016, "head")
    fa.cut(S.ell((0.034, -0.103, 1.730), (0.028, 0.018, 0.010), (0, -16, 14)), 0.006, mir=True)
    m.sculpt(fa, tris=190, field=False)
    add(S.slab([(-0.027, -0.007), (-0.004, 0.003), (0.030, 0.016), (0.012, -0.004), (-0.010, -0.010)], 0.012, 24, "xz").xform(S.rot_xyz((0, 0, 20)), (0.036, -0.092, 1.729)), bone="head", mir=True)
    add(inlay(fa, [(-0.019, -0.12, 1.6735), (0, -0.125, 1.6690), (0.019, -0.12, 1.6735)], 0.0100, 5, n=3, lift=0.0025, taper=(0.1, 1.3, 0.1)), bone="head")     # ริมฝีปาก
    add(inlay(fa, [(0, -0.10, 1.790), (0, -0.12, 1.750), (0, -0.13, 1.712)], 0.0100, 21, n=4, lift=0.003, taper=(1.5, 1.0, 0.1)), bone="head")                   # เส้นทองกลางหน้ากาก
    add(inlay(fa, [(0.034, -0.11, 1.716), (0.043, -0.095, 1.690), (0.040, -0.09, 1.660)], 0.0085, 21, n=4, lift=0.0025, taper=(0.5, 1.2, 0.1)), bone="head", mir=True)   # รอยขนใต้ตา
    add(inlay(fa, [(0, -0.10, 1.652), (0, -0.10, 1.632)], 0.012, 21, n=2, lift=0.0025, taper=(0.2, 1.4)), bone="head")
    for sx in (-1, 1):
        add(inlay(he, [(0.004 * sx, -0.13, 1.790), (0.040 * sx, -0.10, 1.782), (0.074 * sx, -0.05, 1.760), (0.090 * sx, 0.0, 1.745)], 0.011, n=5, lift=0.003, taper=(1.3, 1, 0.6)), bone="head")
        add(inlay(he, [(0.010 * sx, -0.09, 1.835), (0.034 * sx, -0.02, 1.848), (0.040 * sx, 0.06, 1.850)], 0.009, n=4, lift=0.003, taper=(0.3, 1, 0.3)), bone="head")
        # แก้มเกราะรูปขน + ครีบหูสามใบ
        add(vane([(0.076 * sx, 0.006, 1.725), (0.070 * sx, -0.050, 1.685), (0.044 * sx, -0.082, 1.640)], 0.056, (0, 0.6, 1), {"head": 1}, n=4, th=0.22, main=20, flip=False, prof=(0.6, 1, 0.8, 0)))
        for i, (L, a) in enumerate(((0.235, 62), (0.195, 38), (0.150, 12))):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            p = np.array([0.080 * sx, 0.020 + 0.012 * i, 1.745 - 0.020 * i])
            d = np.array([0.42 * sx, ca, sa])
            add(vane([p, p + d * L * 0.5 + (0.012 * sx, 0, 0), p + d * L], 0.052, (0, -sa, ca), {"head": 1}, n=4, th=0.2, main=22, prof=(0.6, 1, 0.8, 0)))
    add(inlay(he, [(0, 0.14, 1.800), (0, 0.16, 1.740), (0, 0.13, 1.670)], 0.014, n=5, lift=0.003, taper=(1.2, 0.8, 0.3)), bone="head")
    add(inlay(he, [(0.028, 0.13, 1.815), (0.062, 0.12, 1.760), (0.050, 0.11, 1.690)], 0.010, n=5, lift=0.003, taper=(0.3, 1.1, 0.3)), bone="head", mir=True)
    for i, (x, L) in enumerate(((0.0, 0.150), (0.044, 0.125), (-0.044, 0.125))):                  # แผ่นกันท้ายทอยรูปขน
        add(vane([(x, 0.092, 1.690), (x * 1.3, 0.118, 1.690 - L * 0.5), (x * 1.6, 0.150, 1.690 - L)], 0.070, (1, 0, 0), {"head": 0.7, "neck": 0.3}, n=4, th=0.2, rim=0.14, main=20, flip=x < 0, prof=(0.8, 1, 0.8, 0)))
    # ยอดผมใบมีดสูง: ใบหุ้มกันเป็นเปลวดอกตูมเอนหลัง ปลายกลางยาวสุด มีรัดเกล้าทองที่โคน
    add(S.lathe([(0.058, -0.016), (0.066, 0.0), (0.056, 0.014)], 21, 9, (0, 0.045, 1.838), axis=(0, 0.42, 1)), bone="head")
    for i, (x, y, L, sp, w) in enumerate(((0, 0.034, 0.460, 0.00, 0.104), (0.034, 0.036, 0.360, 0.10, 0.094), (-0.034, 0.036, 0.360, -0.10, 0.094), (0, -0.004, 0.270, 0.00, 0.092), (0.036, 0.066, 0.250, 0.30, 0.080), (-0.036, 0.066, 0.250, -0.30, 0.080), (0, 0.080, 0.330, 0.00, 0.096))):
        lean = (0.32, 0.30, 0.30, 0.12, 0.54, 0.54, 0.66)[i]
        sx = np.sign(x)
        p = np.array([x, y, 1.830 - 0.30 * max(0, y - 0.03)])
        d = S.norm(np.array([sp, lean, 1.0]))
        q = [p, p + d * L * 0.42 + (0.026 * sx, -0.018, 0), p + d * L * 0.78 + (-0.006 * sx, 0.010, 0), p + d * L + (-0.046 * sx, 0.080, 0.0)]
        add(vane(q, w, (0, -1, 0.3) if x == 0 else (0.62 * sx, 1, 0), ["head", "crest1", "crest2"], n=5, th=0.30, rim=0.16, main=20 if i in (1, 2, 3) else 22, flip=x < 0, prof=(0.66, 1.0, 0.80, 0.42, 0), t0=0.12, t1=0.95))
    # ---------------- ไหล่: เกล็ดขนซ้อนสามชั้น ซ้ายใหญ่กว่าและชี้ขึ้น
    for sx, big in ((1, 1.22), (-1, 0.95)):
        c = np.array([0.168 * sx, 0.004, 1.508])
        bn = "upperarm.L" if sx > 0 else "upperarm.R"
        sb = "shoulder.L" if sx > 0 else "shoulder.R"
        for i in range(3):
            a = math.radians((38, 2, -32)[i])
            d = np.array([math.cos(a) * sx, 0.0, math.sin(a)])
            L = (0.205, 0.215, 0.190)[i] * big
            up = np.array([-math.sin(a) * sx, 0, math.cos(a)])
            p = c + up * (0.004 - 0.018 * i) - d * 0.050
            add(vane([p, p + d * L * 0.55 + up * 0.030, p + d * L + up * (0.045 if i == 0 else 0.0)], 0.185 - 0.016 * i, (0, 1, 0), {sb: 0.55 - 0.18 * i, bn: 0.45 + 0.18 * i}, n=4, th=0.17, rim=0.105, main=20, prof=(0.75, 1.0, 0.72, 0)))
        if big > 1:
            p = c + (0.0, 0.03, 0.02)
            add(vane([p, p + (0.075, 0.03, 0.10), p + (0.10, 0.07, 0.235)], 0.085, (0, -1, 0.2), {sb: 1}, n=4, th=0.24, main=22, prof=(0.7, 1, 0.8, 0)))
    # ---------------- ปลอกแขน + ใบมีดศอก
    f0, w0 = h["forearm.L"], h["hand.L"]
    d2 = S.norm(w0 - f0)
    add(S.loft([dict(c=f0 + d2 * 0.030, r=(0.043, 0.046), dir=d2), dict(c=f0 + d2 * 0.120, r=(0.046, 0.044), dir=d2), dict(c=f0 + d2 * 0.215, r=(0.034, 0.033), dir=d2)], 20, 8, angle=30), bone="forearm.L", mir=True)
    for q, r in ((0.026, 0.049), (0.212, 0.038)):
        add(S.lathe([(r - 0.008, -0.009), (r, 0.0), (r - 0.008, 0.009)], 21, 8, tuple(f0 + d2 * q), axis=tuple(d2)), bone="forearm.L", mir=True)
    add(vane([f0 + d2 * 0.140 + (0.018, 0.030, 0.022), f0 + d2 * 0.02 + (0.040, 0.085, 0.040), f0 - d2 * 0.140 + (0.060, 0.120, 0.050)], 0.062, (0.3, 1, 0.3), {"forearm.L": 1}, n=4, th=0.2, main=22, prof=(0.35, 1, 0.8, 0)), mir=True)
    # ---------------- สะโพก: ผ้าคาดม่วง เกล็ดขนเป็นกระโปรงสั้น เปิดหน้า
    add(S.loft([dict(c=(0, 0.008, 1.112), r=(0.121, 0.096)), dict(c=(0, 0.010, 1.080), r=(0.137, 0.110)), dict(c=(0, 0.010, 1.045), r=(0.137, 0.112))], 1, 14, angle=40), bone="hips")
    add(S.slab([(0, 0.045), (0.040, 0.010), (0.022, -0.030), (0, -0.062), (-0.022, -0.030), (-0.040, 0.010)], 0.026, 21, "xz", 0.010, (0, -0.112, 1.078)), bone="hips")
    add(S.slab([(0, 0.020), (0.013, 0.0), (0, -0.030), (-0.013, 0.0)], 0.012, 24, "xz", 0, (0, -0.126, 1.076)), bone="hips")
    for i, (a, L, w) in enumerate(((-52, 0.27, 0.100), (-24, 0.33, 0.110), (6, 0.35, 0.112), (36, 0.35, 0.108))):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        p = np.array([0.122 * ca, 0.010 + 0.100 * sa, 1.066 - 0.004 * i])
        d = np.array([ca * 0.42, sa * 0.42, -0.90])
        add(vane([p, p + d * L * 0.5 + (0.030 * ca, 0.030 * sa, 0), p + d * L], w, (-sa, ca, 0), {"hips": 0.45, "thigh.L": 0.55}, n=4, th=0.20, rim=0.14, main=20 if i % 2 else 22, prof=(0.7, 1.0, 0.86, 0), flip=True), mir=True)
    # ชายผ้าหน้า
    add(vane([(0, -0.108, 1.050), (0, -0.150, 0.880), (0, -0.160, 0.700), (0, -0.150, 0.500)], 0.120, (1, 0, 0), ["sash1", "sash2"], n=5, th=0.07, rim=0.10, main=1, lit=21, prof=(0.55, 0.9, 1.0, 0.85, 0)))
    # ---------------- ขานก
    lg = S.Sculpt(20, voxel=0.0125, adapt=0.35, wsoft=0.02)
    lg.add(S.cone(h["thigh.L"] + (0.004, 0.010, 0.0), h["shin.L"], 0.083, 0.050), 0.04, "thigh.L", mir=True)
    lg.add(S.ell(h["thigh.L"] + (0.006, 0.040, -0.02), (0.070, 0.070, 0.090)), 0.04, "thigh.L", mir=True)
    lg.add(S.cone(h["shin.L"], h["shin.L"] * 0.55 + h["foot.L"] * 0.45, 0.050, 0.043), 0.02, "shin.L", mir=True)
    lg.add(S.cone(h["shin.L"] * 0.55 + h["foot.L"] * 0.45, h["foot.L"], 0.043, 0.024), 0.02, "shin.L", mir=True)
    m.sculpt(lg, tris=270)
    kn, an, toe = h["shin.L"], h["foot.L"], T["foot.L"]
    # เกราะเข่าเป็นใบขน ชี้ขึ้น + เกราะแข้ง
    add(vane([kn + (0.004, -0.028, -0.060), kn + (0.006, -0.068, 0.010), kn + (0.010, -0.072, 0.120)], 0.092, (1, 0, 0), {"thigh.L": 0.4, "shin.L": 0.6}, n=4, th=0.3, rim=0.13, main=20, prof=(0.45, 1, 0.8, 0)), mir=True)
    for i, (t, L) in enumerate(((0.14, 0.21), (0.46, 0.18))):                       # ขนใบมีดหลังแข้ง
        p = kn * (1 - t) + an * t + (0.0, 0.020, 0.018)
        add(vane([p, p + (0.012, L * 0.55, -L * 0.10), p + (0.020, L, -L * 0.42)], 0.066 - 0.006 * i, (0, 0.4, 1), {"shin.L": 1}, n=4, th=0.2, main=22, prof=(0.6, 1, 0.8, 0)), mir=True)
    th0 = h["thigh.L"]
    add(inlay(lg, [th0 * 0.72 + kn * 0.28 + (0.03, -0.10, 0), th0 * 0.45 + kn * 0.55 + (0.05, -0.09, 0), th0 * 0.2 + kn * 0.8 + (0.0, -0.09, 0)], 0.016, n=5, taper=(0.2, 1.2, 0.3)), mir=True)
    add(inlay(lg, [kn * 0.80 + an * 0.20 + (0.0, -0.08, -0.05), kn * 0.45 + an * 0.55 + (0.0, -0.08, -0.05), kn * 0.1 + an * 0.9 + (0.0, -0.06, -0.05)], 0.014, n=5, taper=(1.2, 0.8, 0.2)), mir=True)
    sh = S.Sculpt(3, voxel=0.0105, adapt=0.35, wsoft=0.015)                                       # แข้งนกเรียวเป็นปล้อง
    sh.add(S.ball(an, 0.031), 0.01, "foot.L", mir=True)
    sh.add(S.cone(an, toe + (0, 0.030, 0.050), 0.022, 0.019), 0.012, "foot.L", mir=True)
    sh.add(S.ell(toe + (0, 0.020, 0.030), (0.034, 0.044, 0.028)), 0.015, "foot.L", mir=True)
    for a, L in ((-26, 0.150), (2, 0.180), (30, 0.145)):
        d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a)), 0])
        sh.add(S.cone(toe + (0, 0.015, 0.030), toe + d * L * 0.55 + (0, 0, 0.034), 0.018, 0.016), 0.008, "foot.L", mir=True)
        sh.add(S.cone(toe + d * L * 0.55 + (0, 0, 0.034), toe + d * L + (0, 0, 0.014), 0.016, 0.012), 0.004, "foot.L", mir=True)
    sh.add(S.cone(toe + (0, 0.030, 0.030), toe + (-0.012, 0.115, 0.014), 0.017, 0.011), 0.01, "foot.L", mir=True)
    m.sculpt(sh, tris=370, field=False)
    for a, L in ((-26, 0.150), (2, 0.180), (30, 0.145), (184, 0.118)):                             # กรงเล็บทอง
        d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a)), 0])
        p = toe + d * (L - 0.010) + (0, 0, 0.018)
        add(S.pipe([p, p + d * 0.030 + (0, 0, 0.010), p + d * 0.056 + (0, 0, -0.016)], (0.0115, 0.010, 0.0008), 21, 4, 3, cap=False), bone="foot.L", mir=True)
    for t in (0.22, 0.46, 0.70):
        p = an * (1 - t) + (toe + (0, 0.030, 0.050)) * t
        add(S.lathe([(0.021, -0.012), (0.0285, 0.0), (0.021, 0.012)], 21 if t < 0.3 else 3, 6, tuple(p), axis=tuple(an - toe)), bone="foot.L", mir=True)
    # ---------------- ปีกใบมีด
    w1, w2, w3, w3t = h["wing1.L"], h["wing2.L"], h["wing3.L"], T["wing3.L"]
    sp = S.pipe([w1, w1 * 0.5 + w2 * 0.5 + (0.0, 0.015, 0.020), w2, w2 * 0.5 + w3 * 0.5 + (0, 0, 0.018), w3, w3t], (0.044, 0.040, 0.036, 0.030, 0.028, 0.010), 20, 5, 8, angle=35)
    sp.w = S._chain_weights(np.repeat(np.linspace(0, 1, 8), 5), ["wing1.L", "wing2.L", "wing3.L"])
    m.add(sp, mir=True)
    add(S.pipe([w3 + (0, 0, 0.010), w3 + (0.030, -0.010, 0.085), w3 + (0.095, -0.020, 0.130)], (0.024, 0.017, 0.001), 21, 5, 5, cap=False), bone="wing3.L", mir=True)       # เดือยข้อปีก
    for p, r in ((w2, 0.050), (w3, 0.042)):
        add(S.lathe([(r * 0.7, -0.020), (r, 0.0), (r * 0.7, 0.020)], 21, 7, tuple(p), axis=(1, 0.1, 0)), bone="wing2.L" if r > 0.045 else "wing3.L", mir=True)
    fan = lambda a: np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))])
    for i in range(7):                                               # ขนปลายปีกเจ็ดใบ
        u = i / 6
        a = -80 + 92 * u
        d, sd = fan(a), fan(a + 90)
        L = 0.66 + 0.30 * math.sin(math.pi * min(1, 0.12 + 0.68 * u))
        p = w3 * (1 - u) + w3t * u + (0, 0.010 * (1 - 2 * (i % 2)), 0)
        q = [p, p + d * L * 0.45 + sd * 0.020, p + d * L * 0.80 + sd * 0.010 + (0, 0.030, 0), p + d * L - sd * 0.045 + (0, 0.070, 0)]
        add(vane(q, 0.108 - 0.012 * u, sd + np.array([0, 0.22, 0]), {"wing3.L": 1 - u, "wing4.L": u}, n=5, th=0.13, rim=0.16, main=22, flip=True, prof=(0.42, 0.88, 1.0, 0.84, 0)), mir=True)
    for i in range(6):                                               # ขนกลางปีกหกใบ
        u = (i + 0.4) / 6
        a = -104 + 20 * u
        d, sd = fan(a), fan(a + 90)
        L = 0.50 + 0.14 * u
        p = w2 * (1 - u) + w3 * u + (0, 0.012 * (1 - 2 * (i % 2)), 0)
        q = [p, p + d * L * 0.5 + (0, 0.012, 0), p + d * L - sd * 0.030 + (0, 0.045, 0)]
        add(vane(q, 0.112, sd + np.array([0, 0.22, 0]), {"wing2.L": 1.0}, n=4, th=0.13, rim=0.14, main=22, flip=True, prof=(0.5, 1.0, 0.88, 0)), mir=True)
    for i in range(3):                                               # ขนโคนปีก
        u = 0.30 + 0.28 * i
        d, sd = fan(-112 + 4 * i), fan(-22 + 4 * i)
        p = w1 * (1 - u) + w2 * u + (0, 0.008, 0)
        L = 0.34 + 0.06 * i
        add(vane([p, p + d * L * 0.5 + (0, 0.02, 0), p + d * L + (0, 0.05, 0)], 0.110, sd + np.array([0, 0.22, 0]), {"wing1.L": 0.8 - 0.25 * i, "wing2.L": 0.2 + 0.25 * i}, n=4, th=0.13, rim=0.14, main=22, flip=True, prof=(0.5, 1.0, 0.88, 0)), mir=True)
    for i in range(8):                                               # เกล็ดคลุมโคนขน (ด้านหลัง)
        u = i / 7
        if u < 0.62:
            k = u / 0.62
            p, a, bw = w2 * (1 - k) + w3 * k, -98 + 14 * k, {"wing2.L": 1.0}
        else:
            k = (u - 0.62) / 0.38
            p, a, bw = w3 * (1 - k) + w3t * k, -72 + 62 * k, {"wing3.L": 1 - k, "wing4.L": k}
        d, sd = fan(a), fan(a + 90)
        L = 0.235 - 0.03 * abs(2 * u - 1)
        p = p + np.array([0, 0.030, 0.012])
        add(vane([p, p + d * L * 0.5 + (0, 0.018, 0), p + d * L], 0.104, sd + np.array([0, 0.15, 0]), bw, n=4, th=0.20, rim=0.12, main=20, flip=True, prof=(0.7, 1.0, 0.8, 0)), mir=True)
    # ---------------- หาง: พัดใบมีดห้าใบ + เส้นยาวปลายพายสองเส้น
    for i in range(-2, 3):
        a = i * 15.0
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        L = 0.86 - 0.09 * abs(i)
        o = np.array([0.018 * i, 0.105, 1.050 - 0.006 * abs(i)])
        fw = lambda s, dz: o + np.array([sa * s, ca * s, dz])
        q = [o, fw(L * 0.35, -0.13), fw(L * 0.72, -0.32), fw(L, -0.50)]
        side = np.array([ca, -sa, 0.0])
        k = abs(i) / 2
        fb = "tlf.L" if i > 0 else "tlf.R"
        v = vane(q, 0.150 - 0.012 * abs(i), side, ["tl1", "tl2"], n=6, th=0.12, rim=0.12, main=6, flip=i > 0, prof=(0.4, 0.8, 1.0, 0.98, 0.8, 0))
        if k > 0:
            v.w = {b: w * (1 - k) for b, w in v.w.items()}
            v.w[fb] = np.full(len(v.v), k, F)
        m.add(v)
    for sx, sd in ((1, ".L"), (-1, ".R")):
        q = [(0.020 * sx, 0.300, 0.950), (0.035 * sx, 0.520, 0.830), (0.060 * sx, 0.800, 0.690), (0.095 * sx, 1.080, 0.580)]
        c = S.pipe(q, (0.010, 0.0075, 0.006, 0.005), 21, 4, 8)
        c.w = S._chain_weights(np.repeat(np.linspace(0.1, 1, 8), 4), ["tl1", "st1" + sd, "st2" + sd])
        m.add(c)
        p = S.v3(q[-1])
        add(vane([p - S.v3((0.005 * sx, 0.03, -0.012)), p + S.v3((0.03 * sx, 0.08, -0.03)), p + S.v3((0.055 * sx, 0.17, -0.06)), p + S.v3((0.06 * sx, 0.26, -0.085))], 0.110, (1, -0.2, 0.2), {"st2" + sd: 1}, n=5, th=0.14, rim=0.3, main=22, lit=24, flip=sx > 0, prof=(0.15, 0.8, 1.0, 0.7, 0)))
    # ---------------- ดาบเสี้ยวคู่
    for sd in (".R", ".L"):
        for c in crescent():
            m.add(HU.hold(c, BONES, sd), bone="grip" + sd)
    ob = m.build(rig)

    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=2.1, radius=0.42, eye=1.72, walkSpeed=4.35, attacks=dict(
        attack1=dict(dur=1.78, hit=[0.36, 0.64, 1.08], shape="arc", range=2.6, arc=170, lunge=0.4),
        attack2=dict(dur=1.30, hit=[0.59], shape="projectile", speed=17, count=5, spread=46, range=14),
        attack3=dict(dur=1.62, hit=[0.83], shape="leap", range=6.0, radius=2.4))))
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


class Bird(A.Humanoid):
    """ขานก: rf/lf = ตำแหน่งนิ้วเท้า (สูง 0.085 = แตะพื้น) แล้วคำนวณข้อเท้าที่ลอยอยู่ให้เอง
    ช่องเพิ่ม turn=(องศา,) หมุนทั้งตัวรวมเท้า  air=(r,f,u) ย้ายทั้งตัว (กระโดด ลอย)
    หาง ผ้า ยอดผม ปลายปีก แกว่งตามแรงเหวี่ยงเองด้วยสปริง (follow)"""

    def solve(self, c, fk=None):
        c = dict(c)
        s, rg = self.scale, self.rig
        tn = float(np.asarray(c.pop("turn", (0.0,)))[0])
        air = A._rfu(np.asarray(c.pop("air", (0, 0, 0)), float))
        R = A.ypr(tn, 0, 0)
        back = lambda v: (-v[0] / s, -v[1] / s, v[2] / s)
        yw = c["hrot"][0]
        for k, kr, sd in (("rf", "rfr", ".R"), ("lf", "lfr", ".L")):
            q = np.asarray(c[k], float)
            y, p = c[kr]
            lift = 0.145 * math.sin(math.radians(p)) if p > 0 else -0.10 * math.sin(math.radians(p))      # นิ้วไม่จมพื้นตอนเขย่ง
            toe = R @ (A._rfu((q[0], q[1], q[2] - 0.085)) * s) + air + np.array([0, 0, lift])
            Rf = A.ypr(y + yw * 0.5 + tn, p, 0)
            c[k] = back(toe + Rf @ (rg.head("foot" + sd) - rg.tail("foot" + sd)))
            c[kr] = (y + tn * 0.5, p)
        c["hip"] = back(R @ (A._rfu(c["hip"]) * s) + air)
        c["hrot"] = (yw + tn, c["hrot"][1], c["hrot"][2])
        return super().solve(c, fk)

    def clip(self, name, keys, loop=False, over=None):
        ks, cur, cfk = [], {**A.DEFAULT, "turn": (0,), "air": (0, 0, 0)}, {}
        for t, e, d, fk in keys:
            cur, cfk = {**cur, **d}, {**cfk, **fk}
            ks.append((t, e, cur, cfk))
        if loop:
            ks[-1] = (ks[-1][0], ks[-1][1], ks[0][2], ks[0][3])
        nf = max(1, round(ks[-1][0] * A.FPS))
        fr = []
        for f in range(nf + 1):
            t = ks[-1][0] * f / nf
            c, fk = self._sample(ks, t)
            if over:
                c, fk = over(t, dict(c), dict(fk))
            fr.append((c, fk))
        return self.bake(name, self.follow(fr, loop))

    def func(self, name, dur, fn, loop=True):
        nf = max(1, round(dur * A.FPS))
        fr = []
        for f in range(nf + 1):
            q = dict(fn(0.0 if loop and f == nf else f / nf))
            fk = q.pop("fk", {})
            fr.append(({**A.DEFAULT, "turn": (0,), "air": (0, 0, 0), **q}, fk))
        return self.bake(name, self.follow(fr, loop))

    @staticmethod
    def follow(fr, loop):
        """ตามแรงเหวี่ยง: วัดการหมุน/ขยับของสะโพกต่อเฟรม แล้วให้ชิ้นส่วนอ่อนตามช้าและเด้งกลับ"""
        g = lambda c, k, i: float(np.asarray(c[k], float)[i])
        yaw = [g(c, "hrot", 0) + g(c, "turn", 0) for c, _ in fr]
        pit = [g(c, "hrot", 1) for c, _ in fr]
        up = [100 * (g(c, "hip", 2) + g(c, "air", 2)) for c, _ in fr]
        fw = [100 * (g(c, "hip", 1) + g(c, "air", 1)) for c, _ in fr]
        hd = [g(c, "hrot", 1) + g(c, "chest", 1) + g(c, "head", 1) for c, _ in fr]
        wl = [float(fk.get("@wing1.L", (0, 0, 0))[2]) for _, fk in fr]
        wr = [float(fk.get("@wing1.R", (0, 0, 0))[2]) for _, fk in fr]
        sw = [float(fk.get("@wing1.L", (0, 0, 0))[0]) for _, fk in fr]
        n = len(fr)
        st = {k: [0.0, 0.0] for k in ("ty", "tp", "sy", "sp", "cp", "cr", "hp", "hy", "wl", "wr", "ws")}
        spec = {"ty": (0.16, 0.24, 40), "tp": (0.16, 0.24, 34), "sy": (0.085, 0.17, 55), "sp": (0.085, 0.17, 42), "cp": (0.13, 0.22, 55), "cr": (0.13, 0.22, 40),
                "hp": (0.22, 0.28, 26), "hy": (0.22, 0.28, 20), "wl": (0.30, 0.34, 26), "wr": (0.30, 0.34, 26), "ws": (0.30, 0.34, 22)}
        out = []
        for ps in range(2 if loop else 1):
            out = []
            for i in range(n):
                j = i - 1 if i else (n - 2 if loop else 0)
                d = lambda a: a[i] - a[j]
                push = {"ty": -0.55 * d(yaw), "tp": -1.5 * d(up) - 0.35 * d(pit), "sy": -0.75 * d(yaw), "sp": -2.0 * d(up) - 0.4 * d(pit), "cp": 1.6 * d(fw) - 0.5 * d(pit) - 0.8 * d(up), "cr": 0.45 * d(yaw),
                        "hp": -0.6 * d(hd), "hy": -0.30 * d(yaw), "wl": -0.42 * d(wl), "wr": -0.42 * d(wr), "ws": -0.40 * d(sw)}
                for k, (kk, cc, mx) in spec.items():
                    x, v = st[k]
                    x += push[k]
                    v = v * (1 - cc) - kk * x
                    x = max(-mx, min(mx, x + v))
                    st[k] = [x, v]
                v = {k: a[0] for k, a in st.items()}
                fk = {k: np.asarray(a, float) for k, a in fr[i][1].items()}

                def ad(b, y=0.0, p=0.0, r=0.0):
                    fk["@" + b] = fk.get("@" + b, np.zeros(3)) + np.array([y, p, r])
                ad("tl1", v["ty"] * 0.45, v["tp"] * 0.45)
                ad("tl2", v["ty"] * 0.55, v["tp"] * 0.60)
                for s in (".L", ".R"):
                    ad("st1" + s, v["sy"] * 0.55, v["sp"] * 0.5)
                    ad("st2" + s, v["sy"] * 0.80, v["sp"] * 0.8)
                ad("sash1", 0, max(-18, v["cp"] * 0.5), v["cr"] * 0.5)
                ad("sash2", 0, max(-24, v["cp"] * 0.7), v["cr"] * 0.7)
                ad("crest1", v["hy"] * 0.5, v["hp"] * 0.6)
                ad("crest2", v["hy"] * 0.7, v["hp"] * 0.9)
                for s, k in ((".L", "wl"), (".R", "wr")):
                    x = 1 if s == ".L" else -1
                    ad("wing2" + s, v["ws"] * 0.4 * x, 0, v[k] * 0.35)
                    ad("wing3" + s, v["ws"] * 0.6 * x, 0, v[k] * 0.55)
                out.append((fr[i][0], fk))
        if loop:
            out[-1] = out[0]
        return out


def wing(sd, up=0, back=0, elbow=0, hand=0, fan=0, tip=0, twist=0):
    """ท่าปีกข้างเดียว (องศา): up ยกโคน back ลู่หลัง elbow งอศอกลง(-) hand ข้อปีก fan หุบพัดปลายปีก(-) twist พลิกหน้าปีก"""
    x = 1 if sd == ".L" else -1
    return {"@wing1" + sd: (back * x, twist, up * x), "@wing2" + sd: (tip * x, 0, elbow * x), "@wing3" + sd: (0, 0, hand * x), "@wing4" + sd: (0, 0, fan * x)}


def wings(*a, **k):
    return {**wing(".L", *a, **k), **wing(".R", *a, **k)}


def tail(pitch=0, spread=0, yaw=0):
    """พัดหาง: pitch+ = ยก  spread+ = กาง"""
    return {"@tl1": (yaw * 0.5, pitch * 0.6, 0), "@tl2": (yaw * 0.5, pitch * 0.5, 0), "@tlf.L": (-spread, 0, 0), "@tlf.R": (spread, 0, 0)}


def cut(sd, a, z, R=0.43, lift=0.0, way=1):
    """ท่าฟันวงกลม: a = องศาบนวงรอบตัว (0 ขวา 90 หน้า 180 ซ้าย) ใบชี้ออกตามรัศมี คมนำทิศ way (+1 = ขวาไปซ้าย)"""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    x0 = 0.145 if sd == "r" else -0.145
    return {sd + "h": (x0 + R * c, 0.02 + R * s, z), sd + "w": (c, s, lift), sd + "a": (-s * way, c * way, 0.05)}


FOLD = (18, 38, -42, 2, -62)
HALF = (12, 18, -16, 0, -26)
OPEN = (8, -4, 8, 4, 6)
HIGH = (42, 6, 14, 8, 8)
WRAP = (4, -98, -26, -8, -40, -22)
DIVE = (30, 62, -20, 0, -50)


def animate(rig):
    hu = Bird(rig)
    K = A.K
    # ท่ายืนรำ: ย่อเข่าซ้ายรับน้ำหนัก จรดปลายเท้าขวา ดาบขวาตั้งวงเหนือหัว ดาบซ้ายวงล่างหน้าตัว
    P = dict(hip=(-0.035, 0, -0.085), hrot=(-20, 3, -3), chest=(12, -3, 7), head=(8, 2, -8), turn=(0,), air=(0, 0, 0),
             rh=(0.42, 0.10, 0.22), re=(1, -0.3, -0.7), rw=(-0.40, 0.10, 1), ra=(1, 0.3, 0.1),
             lh=(-0.20, 0.30, -0.36), le=(-1, -0.2, -0.3), lw=(-0.9, 0.3, 0.25), la=(0, 1, -0.6),
             lf=(-0.085, -0.06, 0.085), lfr=(14, 0), rf=(0.125, 0.20, 0.085), rfr=(-22, 24), rk=(0.25, 1, 0), lk=(-0.2, 1, 0))
    BASE = {**wings(*FOLD), **tail(0, 0)}

    def idle(p):
        a = 2 * math.pi * p
        s, c, s2 = math.sin(a), math.cos(a), math.sin(2 * a)
        d = dict(P)
        beat = 0.5 - 0.5 * math.cos(2 * a)                               # ย่อตามจังหวะสองครั้งต่อรอบ
        d["hip"] = (-0.035 - 0.022 * s, 0.006 * c, -0.080 - 0.026 * beat)
        d["hrot"] = (-20 + 5 * s, 3 + 1.5 * beat, -3 - 3.5 * s)
        d["chest"] = (12 - 6 * s, -4 + 2.5 * beat, 7 + 6 * s)
        d["head"] = (8 - 3 * s, 2 - 2 * beat, -8 - 6 * s)
        d["rh"] = (0.42 + 0.015 * c, 0.10 + 0.03 * s, 0.22 + 0.030 * s2)
        d["rw"] = (-0.40 + 0.16 * s, 0.10 + 0.20 * c, 1)
        d["lh"] = (-0.20 - 0.03 * c, 0.30 + 0.02 * s, -0.36 - 0.025 * s2)
        d["lw"] = (-0.9, 0.3 + 0.18 * c, 0.25 + 0.20 * s)
        f = (18 + 3 * s, 38 - 4 * c, -42 + 3 * s, 2, -62 + 6 * s2)
        d["fk"] = {**wings(*f), **tail(4 * s, -3 + 4 * c, 5 * s), "@st1.L": (5 * s, 4 * c, 0), "@st2.L": (8 * math.sin(a - 0.9), 7 * math.cos(a - 0.9), 0), "@st1.R": (5 * s, 4 * c, 0), "@st2.R": (8 * math.sin(a - 1.2), 7 * math.cos(a - 1.2), 0),
                   "@sash1": (0, 3 * c, 2 * s), "@sash2": (0, 5 * math.cos(a - 1), 3 * s), "@crest1": (0, 2 * s2, 0), "@crest2": (0, 3 * math.sin(2 * a - 0.8), 0)}
        return d
    hu.func("idle", 2.4, idle)

    # วิ่งแบบนกเลขานุการ: ตัวโน้ม ปีกลู่ ดาบลากหลัง ก้าวยาวเงียบ
    def move(p):
        a = 2 * math.pi * p
        c, s = math.cos(a), math.sin(a)
        r, l = A.step(p % 1, 0.98, 0.30, 0.40, 46), A.step((p + 0.5) % 1, 0.98, 0.30, 0.40, 46)
        d = dict(P, hip=(0, 0.02, -0.095 + 0.030 * math.cos(2 * a + 0.5)), hrot=(9 * c, 24, 3 * s), chest=(-16 * c, 8, -2 * s), head=(7 * c, -27, 0),
                 rf=(0.055, r[1], 0.085 + r[2]), rfr=(-3, r[3] * 0.9), lf=(-0.055, l[1], 0.085 + l[2]), lfr=(3, l[3] * 0.9), rk=(0.10, 1, 0), lk=(-0.10, 1, 0),
                 rh=(0.34, -0.20 - 0.07 * c, -0.32), re=(0.8, -1, 0.1), rw=(0.30, -1, 0.20 + 0.10 * s), ra=(0.6, -0.1, -1),
                 lh=(-0.34, -0.20 + 0.07 * c, -0.32), le=(-0.8, -1, 0.1), lw=(-0.30, -1, 0.20 - 0.10 * s), la=(-0.6, -0.1, -1))
        f = math.sin(2 * a)
        d["fk"] = {**wings(20 + 8 * f, 40, -24 + 6 * f, 0, -44), **tail(16 + 3 * f, -6, -5 * c), "@st1.L": (0, 10, 0), "@st1.R": (0, 10, 0), "@sash1": (0, 26 + 6 * f, 3 * s), "@sash2": (0, 16 + 10 * math.sin(2 * a - 1), 4 * s), "@crest1": (0, -7, 0), "@crest2": (0, -9 + 3 * f, 0)}
        return d
    hu.func("move", 0.60, move)

    # รำดาบสามจังหวะ: ขวากวาดซ้าย -> ซ้ายกวาดขวา -> ยกเท้าหมุนตัวหนึ่งรอบ กางปีกฟันคู่
    LOW = dict(hip=(0, 0.02, -0.15), rk=(0.25, 1, 0), lk=(-0.25, 1, 0))
    hu.clip("attack1", [
        K(0, base=P, fk=BASE),
        K(0.26, "out", base=dict(P, **LOW), hrot=(-46, 6, -4), chest=(-30, 4, -6), head=(56, 2, 4), **cut("r", -52, 0.20, 0.40, 0.55), lh=(0.10, 0.36, -0.20), lw=(0.75, 0.5, 0.35), la=(0.5, 0.8, 0), re=(0.8, -0.8, 0.2), le=(-0.7, 0, -0.7),
          rf=(0.16, -0.20, 0.085), rfr=(-34, 0), lf=(-0.10, 0.12, 0.085), lfr=(6, 0), fk={**wings(22, 48, -44, 0, -60), **tail(4, 0, 8)}),
        K(0.33, "in", hip=(0, 0.10, -0.15), hrot=(-4, 10, 0), chest=(2, 8, 2), head=(6, -4, 0), **cut("r", 62, 0.02, 0.45, 0.10), rf=(0.14, 0.18, 0.16), rfr=(-12, 10)),
        K(0.40, "out", hip=(-0.02, 0.18, -0.16), hrot=(34, 10, 3), chest=(30, 6, 6), head=(-52, -4, -4), **cut("r", 168, -0.14, 0.40, -0.10), re=(0.5, 0.3, -0.8), lh=(-0.44, -0.16, 0.02), lw=(-0.7, -0.75, 0.3), la=(-0.7, 0.7, 0), le=(-0.8, -0.8, 0.1),
          rf=(0.14, 0.34, 0.085), rfr=(-6, 0), fk={**wing(".R", 26, 10, -8, 0, -16), **wing(".L", 18, 50, -40, 0, -60)}),
        K(0.52, "out", hrot=(42, 9, 4), chest=(36, 5, 8), head=(-62, -3, -6), **cut("r", 184, -0.20, 0.36, -0.15), **cut("l", 226, 0.10, 0.42, 0.35, -1)),
        K(0.60, "in", hip=(0, 0.22, -0.16), hrot=(2, 10, 0), chest=(-2, 7, -2), head=(0, -5, 0), **cut("l", 112, 0.00, 0.45, 0.05, -1), rh=(0.10, 0.34, -0.26), rw=(-0.6, 0.6, -0.4), ra=(0, 0.6, -1), lf=(-0.13, 0.26, 0.17), lfr=(10, 12)),
        K(0.68, "out", hip=(0.02, 0.28, -0.14), hrot=(-36, 9, -3), chest=(-32, 5, -6), head=(56, -3, 4), **cut("l", 14, -0.12, 0.40, -0.10, -1), le=(-0.5, 0.3, -0.8), rh=(0.44, -0.10, 0.02), rw=(0.8, -0.6, 0.3), ra=(0.5, 0.8, 0), re=(0.8, -0.8, 0),
          lf=(-0.13, 0.46, 0.085), lfr=(2, 0), rf=(0.14, 0.10, 0.085), rfr=(-20, 26), fk={**wing(".L", 26, 10, -8, 0, -16), **wing(".R", 18, 50, -40, 0, -60)}),
        # จังหวะรวบ: เขย่งขาซ้าย เท้าขวายกพับ สองดาบไขว้เหนืออก ปีกตั้ง
        K(0.92, "io", hip=(-0.05, 0.30, 0.02), hrot=(-10, -4, 0), chest=(-20, -8, 0), head=(22, 6, 0), rh=(-0.06, 0.26, 0.10), rw=(-0.62, 0.15, 0.8), ra=(-0.4, 1, 0), lh=(0.06, 0.24, 0.02), lw=(0.62, 0.15, 0.8), la=(0.4, 1, 0), re=(1, 0.1, -0.5), le=(-1, 0.1, -0.5),
          lf=(-0.06, 0.32, 0.085), lfr=(0, 30), rf=(0.10, 0.40, 0.46), rfr=(0, 44), rk=(0.5, 1, 0.4), turn=(-34,), fk={**wings(30, 34, -30, 0, -58), **tail(14, -10, 0), "@crest1": (0, -10, 0)}),
        K(1.06, "in", hip=(-0.02, 0.32, -0.05), hrot=(0, 6, 0), chest=(10, 2, 0), head=(-6, 0, 0), **cut("r", 20, 0.02, 0.46, 0.05), **cut("l", 160, 0.02, 0.46, 0.05, 1), re=(0.8, -0.6, -0.2), le=(-0.8, -0.6, -0.2), rf=(0.24, 0.26, 0.26), rfr=(-10, 30), turn=(230,), fk={**wings(*OPEN), **tail(6, 16, 0), "@crest1": (0, 12, 0)}),
        K(1.14, "out", hip=(0, 0.34, -0.20), hrot=(8, 12, 0), chest=(16, 4, 4), head=(-24, -8, 0), rh=(0.56, 0.10, -0.10), rw=(0.95, -0.25, -0.05), ra=(0.2, 0.9, -0.3), lh=(-0.50, -0.18, 0.06), lw=(-0.7, -0.75, 0.2), la=(-0.6, 0.5, -0.5), rf=(0.22, 0.46, 0.085), rfr=(-14, 0), lf=(-0.16, 0.06, 0.085), lfr=(24, 16), turn=(360,),
          fk={**wings(14, -16, 14, 6, 12), **tail(-6, 20, 0)}),
        K(1.32, "out", hip=(0, 0.34, -0.22), chest=(20, 5, 5), fk=wings(10, -8, 6, 2, 2)),
        K(1.78, "io", base=dict(P, turn=(360,)), fk=BASE),
    ])

    # ขนนกคม: ห่อปีกเป็นดอกตูม ก้มตัว -> สะบัดเปิดสุดแรง ขนพุ่งออก
    hu.clip("attack2", [
        K(0, base=P, fk=BASE),
        K(0.30, "out", base=dict(P, **LOW), hip=(0, -0.05, -0.24), hrot=(-14, 18, 0), chest=(-10, 22, 0), head=(12, 16, 0), rh=(-0.08, 0.30, -0.12), rw=(-0.75, 0.25, 0.65), ra=(-0.3, 1, 0), lh=(0.06, 0.27, -0.20), lw=(0.75, 0.25, 0.65), la=(0.3, 1, 0), re=(1, 0.1, -0.5), le=(-1, 0.1, -0.5),
          rf=(0.15, 0.16, 0.085), rfr=(-20, 0), lf=(-0.13, -0.14, 0.085), lfr=(18, 6), fk={**wings(*WRAP), **tail(-10, -12, 0), "@crest1": (0, -16, 0), "@crest2": (0, -12, 0)}),
        K(0.50, "lin", hip=(0, -0.08, -0.28), chest=(-12, 27, 0), head=(12, 20, 0), fk=wings(2, -106, -30, -10, -44, -26)),
        K(0.59, "in", hip=(0, 0.10, 0.03), hrot=(-4, -8, 0), chest=(-2, -18, 0), head=(4, 10, 0), rh=(0.56, 0.12, 0.16), rw=(0.7, 0.3, 0.75), ra=(0.6, 0.7, -0.4), lh=(-0.56, 0.12, 0.16), lw=(-0.7, 0.3, 0.75), la=(-0.6, 0.7, -0.4), re=(0.8, -0.6, -0.4), le=(-0.8, -0.6, -0.4),
          rfr=(-20, 26), lfr=(18, 30), fk={**wings(26, -26, 16, 8, 14), **tail(18, 22, 0), "@crest1": (0, 16, 0), "@crest2": (0, 12, 0)}),
        K(0.68, "out", hip=(0, 0.12, 0.05), chest=(-2, -24, 0), head=(4, 12, 0), rh=(0.58, -0.02, 0.20), lh=(-0.58, -0.02, 0.20), fk=wings(20, 20, 12, 8, 16)),
        K(0.88, "io", hip=(0, 0.06, -0.10), hrot=(-10, 4, 0), chest=(0, -4, 2), head=(6, 0, 0), rfr=(-20, 4), lfr=(18, 4), fk={**wings(14, 18, -6, 0, -14), **tail(4, 8, 0)}),
        K(1.30, "io", base=P, fk=BASE),
    ])

    # โฉบฟัน: ย่อ ปีกตั้ง -> ตีปีกทะยาน -> ค้างกลางอากาศไขว้ดาบ -> ทิ้งตัวฟันลง ปีกกระแทกเปิด
    hu.clip("attack3", [
        K(0, base=P, fk=BASE),
        K(0.24, "out", base=dict(P, **LOW), hip=(0, -0.06, -0.30), hrot=(0, 24, 0), chest=(0, 16, 0), head=(0, -30, 0), rh=(0.36, -0.22, -0.26), rw=(0.4, -1, 0.1), ra=(0.6, 0, -1), lh=(-0.36, -0.22, -0.26), lw=(-0.4, -1, 0.1), la=(-0.6, 0, -1), re=(0.8, -1, 0), le=(-0.8, -1, 0),
          rf=(0.14, 0.10, 0.085), rfr=(-16, 0), lf=(-0.14, -0.10, 0.085), lfr=(16, 0), fk={**wings(46, 10, 10, 6, 0), **tail(16, 0, 0), "@crest1": (0, -10, 0)}),
        K(0.44, "out", air=(0, 0.06, 0.92), hip=(0, 0, 0.02), hrot=(0, -10, 0), chest=(0, -14, 0), head=(0, 12, 0), rh=(0.22, 0.12, 0.40), rw=(-0.2, -0.75, 0.75), ra=(0, 0.8, 0.8), lh=(-0.22, 0.12, 0.40), lw=(0.2, -0.75, 0.75), la=(0, 0.8, 0.8), re=(1, 0.2, 0), le=(-1, 0.2, 0),
          rf=(0.09, 0.14, 0.22), rfr=(-6, 58), lf=(-0.09, -0.12, 0.10), lfr=(6, 66), fk={**wings(-26, 8, -6, -4, 4), **tail(-20, 14, 0), "@crest1": (0, 6, 0)}),
        K(0.66, "io", air=(0, 0.10, 1.05), hrot=(0, -16, 0), chest=(0, -20, 0), head=(0, 26, 0), rh=(0.14, 0.04, 0.45), rw=(-0.15, -0.95, 0.45), lh=(-0.14, 0.04, 0.45), lw=(0.15, -0.95, 0.45), rf=(0.09, 0.20, 0.34), lf=(-0.09, -0.02, 0.24), fk={**wings(44, 8, 16, 8, 6), **tail(-26, 4, 0)}),
        K(0.79, "in", air=(0, 0.42, 0.10), hip=(0, 0, -0.16), hrot=(0, 34, 0), chest=(0, 22, 0), head=(0, -30, 0), rh=(0.16, 0.50, 0.02), rw=(0.12, 1, 0.15), ra=(0.1, 0.1, -1), lh=(-0.16, 0.50, 0.02), lw=(-0.12, 1, 0.15), la=(-0.1, 0.1, -1), re=(0.8, 0, -0.6), le=(-0.8, 0, -0.6),
          rf=(0.13, 0.36, 0.12), rfr=(-6, 10), lf=(-0.13, -0.26, 0.14), lfr=(10, 34), fk={**wings(*DIVE), **tail(20, -8, 0), "@crest1": (0, -14, 0)}),
        K(0.86, "out", air=(0, 0.50, 0), hip=(0, 0.02, -0.34), hrot=(0, 30, 0), chest=(0, 30, 0), head=(0, -40, 0), rh=(0.34, 0.16, -0.44), rw=(0.55, 0.25, -0.65), ra=(0.2, -0.9, -0.5), lh=(-0.34, 0.16, -0.44), lw=(-0.55, 0.25, -0.65), la=(-0.2, -0.9, -0.5), re=(0.9, -0.4, 0), le=(-0.9, -0.4, 0),
          rf=(0.15, 0.36, 0.085), rfr=(-6, 0), lf=(-0.15, -0.30, 0.085), lfr=(14, 30), fk={**wings(20, -18, 14, 8, 14), **tail(10, 20, 0)}),
        K(1.08, "out", hip=(0, 0.02, -0.36), fk=wings(12, -4, 6, 2, 0)),
        K(1.62, "io", base=P, fk=BASE),
    ])
    hu.clip("hit", [K(0, base=P, fk=BASE), K(0.07, "out", hip=(-0.02, -0.12, -0.13), hrot=(-30, -16, -4), chest=(-10, -20, 6), head=(20, 18, -10), rh=(0.48, -0.02, 0.02), lh=(-0.42, 0.14, -0.16), rf=(0.13, 0.12, 0.085), rfr=(-22, 8), fk={**wings(24, 4, -10, 0, -24), **tail(16, 14, 0)}),
                    K(0.38, "io", base=P, fk=BASE)])
    # ร่วงแบบนก: ผงะ ปีกกระตุก เข่าทรุด แล้วคว่ำหน้าลง ปีกแผ่คลุมพื้น
    hu.clip("death", [
        K(0, base=P, fk=BASE),
        K(0.16, "out", base=dict(P, rw=None, lw=None, ra=None, la=None), hip=(0, -0.08, -0.08), hrot=(-10, -20, 0), chest=(0, -24, 0), head=(0, 20, 0), rh=(0.50, 0.0, 0.10), lh=(-0.50, 0.0, 0.05), fk={**wings(36, -4, 10, 6, 0), **tail(20, 14, 0)}),
        K(0.50, "in", hip=(0, -0.02, -0.50), hrot=(0, 14, 4), chest=(0, 18, 0), head=(0, 26, 0), rh=(0.34, 0.20, -0.44), lh=(-0.34, 0.20, -0.44), rf=(0.14, -0.10, 0.085), rfr=(-14, 52), lf=(-0.14, -0.16, 0.085), lfr=(14, 56), rk=(0.4, 1, -0.4), lk=(-0.4, 1, -0.4), fk={**wings(24, 20, -20, 0, -20), **tail(6, 0, 0)}),
        K(0.62, "out", hip=(0, 0.0, -0.54), chest=(0, 22, 0)),
        K(0.90, "in", hip=(0, 0.16, -0.86), hrot=(8, 82, 0), chest=(6, 4, 0), head=(24, -12, 0), rh=(0.46, 0.16, 0.26), lh=(-0.48, 0.10, 0.02), re=(1, 0, 0.3), le=(-1, 0, 0.3), rf=(0.16, -0.50, 0.085), rfr=(-10, 84), lf=(-0.14, -0.62, 0.085), lfr=(16, 84), rk=(0.6, 0.6, -0.8), lk=(-0.5, 0.6, -0.8), fk={**wing(".L", 6, -6, 10, 6, 8, -6), **wing(".R", -10, -4, -14, 0, -10, -8), **tail(-50, 14, 0), "@st1.L": (4, -10, 0), "@st1.R": (-8, -10, 0)}),
        K(1.00, "out", hip=(0, 0.16, -0.89), hrot=(8, 85, 0), fk={**wing(".L", 0, -12, 6, 2, 4, -10), **wing(".R", -16, -10, -18, 0, -14, -12), **tail(-66, 18, 0), "@st1.L": (10, -12, 0), "@st1.R": (-14, -10, 0), "@st2.L": (8, -4, 0), "@st2.R": (-8, -4, 0)}),
        K(1.20, "lin"),
    ])
    # ผุดจากเงา: ดอกตูมปีกหมุนขึ้นจากพื้น -> ปีกแตกบาน -> ลงท่ารำ
    hu.clip("spawn", [
        K(0, base=dict(P, **LOW), air=(0, 0, -2.35), turn=(-200,), hip=(0, 0, -0.10), hrot=(0, 8, 0), chest=(0, 14, 0), head=(0, 16, 0), rh=(-0.08, 0.28, -0.06), rw=(-0.62, 0.15, 0.8), ra=(-0.4, 1, 0), lh=(0.06, 0.26, -0.12), lw=(0.62, 0.15, 0.8), la=(0.4, 1, 0), re=(1, 0.1, -0.5), le=(-1, 0.1, -0.5),
          rf=(0.09, 0.02, 0.085), rfr=(-6, 20), lf=(-0.09, -0.02, 0.085), lfr=(6, 20), fk={**wings(*WRAP), **tail(-20, -12, 0)}),
        K(0.46, "out", air=(0, 0, 0.0), turn=(-20,), fk=wings(8, -92, -22, -6, -38, -20)),
        K(0.56, "in", air=(0, 0, 0.06), turn=(0,), hip=(0, 0, 0.0), hrot=(0, -8, 0), chest=(0, -16, 0), head=(0, 4, 0), rh=(0.52, 0.06, 0.22), rw=(0.5, 0.1, 0.9), ra=(0.8, 0.5, 0), lh=(-0.54, 0.06, 0.10), lw=(-0.6, 0.1, 0.8), la=(-0.8, 0.5, 0), re=(0.8, -0.6, -0.4), le=(-0.8, -0.6, -0.4), rfr=(-14, 40), lfr=(14, 44),
          fk={**wings(32, -8, 14, 8, 12), **tail(14, 20, 0), "@crest1": (0, 12, 0)}),
        K(0.68, "out", air=(0, 0, 0), hip=(0, 0, -0.12), rfr=(-14, 10), lfr=(14, 8), fk=wings(20, 12, 4, 2, 0)),
        K(1.10, "io", base=P, fk=BASE),
    ])


build()
