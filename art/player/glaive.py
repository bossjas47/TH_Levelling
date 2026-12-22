"""ง้าวศึก — ทลายบอสด้วยง้าวยาว 2.1 ม.  โค้ตศึกบานยาวพาดไหล่ซ้ายข้างเดียว แขนขวาเปลือยผูกแขนเสื้อไว้ที่เอว เกราะไหล่ซ้ายประดับงา สนับเข่าใหญ่ ลายประจำอาชีพ = เดือนเสี้ยวถูกผ่า"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import A, BONES, HU, P, S, T, body, boots, pelvis, skirt, sole, trouser, tw  # noqa: E402
from boxer import F, SC, Fighter, at, cast, crease, deg, frames, limb, mix, ribbon, sheet, unypr, wrap  # noqa: E402,F401
import kit  # noqa: E402

KK = A.K
PAL = {9: "#2d2834", 10: "#6e4934", 11: "#2f2427", 12: "#cbb585", 16: "#6d5637", 17: "#7f2f33", 18: "#8a6a39", 19: "#eadfc6", 20: "#8c94a9", 21: "#d09c46", 22: "#2b2129", 23: "#eaf0fb"}
TIP, BUTT = 1.19, -0.93                       # ปลายใบ ปลายด้าม ตามแนว +Z ของอาวุธ
RING = 0.425                                  # จุดผูกพู่


def bare_arm(m, bt):
    """ไหล่และแขนขวาเปลือย + ผ้ารัดต้นแขน + ปลอกแขนแล็กเกอร์"""
    g = 1.0 if bt == "a" else 0.82
    u, f, w = (P[n + ".R"] for n in ("upperarm", "forearm", "hand"))
    d, e = S.norm(f - u), S.norm(w - f)
    s = S.Sculpt(0, voxel=0.0115, adapt=0.35)
    s.add(S.ell(u + (-0.012, 0, -0.002), (0.066 * g, 0.064 * g, 0.066 * g)), 0.03, "upperarm.R")
    s.add(S.cone(u + (0.050, 0.010, 0.012), u, 0.050 * g, 0.056 * g), 0.03, "shoulder.R")
    s.add(S.cone(u, f, 0.048 * g, 0.038 * g), 0.03, "upperarm.R")
    s.add(S.cone(u + d * 0.095 + (0, -0.017, 0), u + d * 0.160 + (0, -0.015, 0), 0.042 * g, 0.037 * g), 0.014, "upperarm.R")
    s.add(S.cone(u + d * 0.080 + (0, 0.021, 0), u + d * 0.150 + (0, 0.017, 0), 0.041 * g, 0.033 * g), 0.014, "upperarm.R")
    s.add(S.cone(f, f + e * 0.12, 0.038 * g, 0.041 * g), 0.015, "forearm.R")
    s.add(S.cone(f + e * 0.08, w, 0.040 * g, 0.026 * g), 0.015, "forearm.R")
    m.sculpt(s, tris=480)
    for t, r in ((0.56, 0.060), (0.67, 0.056)):
        m.add(limb("upperarm.R", [(t, r * g), (t + 0.04, (r + 0.003) * g), (t + 0.09, (r - 0.004) * g)], 0, 360, 11, 7, 0, fs=lambda i, j: 7 if i == 0 else 8))
    out = lambda x: max(0.0, math.cos(math.radians(x - 180)))
    m.add(limb("forearm.R", [(0.20, 0.052 * g), (0.235, 0.053 * g), (0.52, 0.048 * g), (0.84, 0.039 * g), (0.90, 0.041 * g)], 0, 360, 11, 11, 0, lambda x, i: -0.026 * out(x) ** 3 * (i < 2), fs=lambda i, j: 21 if i in (0, 3) else 11))
    m.add(limb("forearm.R", [(0.26, 0.058 * g), (0.29, 0.058 * g), (0.56, 0.054 * g), (0.78, 0.047 * g), (0.82, 0.046 * g)], 138, 222, 3, 22, 0.008, lambda x, i: (-0.020 if i < 2 else 0.018 * (i > 2)) * out(x) ** 8, lining=11, edge=21, fs=lambda i, j: 21 if i in (0, 3) else 22, angle=30))


def coat(m, tor, bt):
    """โค้ตส่วนตัว: พาดจากซอกคอซ้ายเฉียงลงเอวขวาทั้งหน้าและหลัง ปกหนาสีผ้ารอง"""
    th = np.array([0, 20, 40, 58, 72, 84, 95, 108, 124, 142, 162, 184, 206, 224, 240, 253, 265, 276, 288, 304, 322, 341], float)
    top = lambda t: np.interp(t % 360, [0, 60, 74, 86, 100, 124, 150, 184, 212, 236, 256, 272, 286, 300, 360], [2.0, 2.0, 1.72, 1.34, 0.98, 0.62, 0.36, 0.17, 0.34, 0.60, 0.95, 1.32, 1.72, 2.0, 2.0])
    lay = [(0.0, 0.034), (0.16, 0.026), (0.36, 0.022), (0.58, 0.021), (0.80, 0.022), (0.81, 0.037), (0.975, 0.041), (1.0, 0.034), (1.0, 0.004)]
    rows = [((lambda t, v=v: 0.998 + 0.302 * np.minimum(v * top(t), 1)), (lambda t, v=v: 61 * np.maximum(0, v * top(t) - 1))) for v, _ in lay]
    G, W = wrap(tor, rows, th, [g for _, g in lay])
    m.add(sheet(G, 5, 0, closed=True, W=W, fs=lambda i, j: 7 if i == 5 else (8 if i == 4 else (21 if i > 5 else (6 if 4 <= j <= 10 and i > 0 else 5)))))
    # คอตั้งครึ่งซีกซ้าย
    a = np.linspace(-66, 112, 11)
    c, s = deg(a)
    k = 1.0 if bt == "a" else 0.94
    rise = np.interp(a, [-66, -20, 40, 90, 112], [0.45, 0.78, 1.0, 0.95, 0.55])
    lv = lambda r, q, y, z: np.stack([c * r * k, s * q * k + y, z], 1)
    G = np.stack([lv(0.088, 0.080, 0.006, a * 0 + 1.368), lv(0.100, 0.088, 0.008, 1.368 + 0.066 * rise), lv(0.118, 0.098, 0.011, 1.368 + 0.122 * rise), lv(0.122, 0.101, 0.012, 1.368 + 0.134 * rise)])
    m.add(sheet(G, 5, 0.009, 7, 21, ctr=(0, 0, 1.4), W={"chest": np.ones(44, F)}, fs=lambda i, j: 21 if i == 2 else 5))


def skirts(m, bt):
    """ชายโค้ตบานเป็นระฆังผืนเดียวถึงข้อเท้า + ลายเดือนเสี้ยวถูกผ่ากลางหลัง"""
    seg, rows = 18, 9
    hem = lambda a: -0.055 * max(0, math.sin(math.radians(a))) - 0.020 * math.cos(math.radians(a)) + 0.030 * max(0, -math.sin(math.radians(a)))
    ch = skirt(bt, 1.012, 0.250, 5, 7, (-58, 238), 0.034, 0.225, seg=seg, rows=rows, thick=0.009, hem=hem, wave_=0.016)
    n = (rows + 1) * (seg + 1)
    V = ch.v[:n].reshape(rows + 1, seg + 1, 3)
    for r in (rows - 1,):                                                                    # แถวรองสุดท้ายลงไปชิดชาย = ขอบกุ๊น
        for o in (0, n):
            i = o + r * (seg + 1)
            ch.v[i:i + seg + 1] = ch.v[i:i + seg + 1] * 0.42 + ch.v[i + seg + 1:i + 2 * seg + 2] * 0.58
    for j in range(seg):
        ch.fslot[(rows - 1) * seg + j] = 21
        ch.fslot[(rows - 2) * seg + j] = 6
    for r in range(rows):
        ch.fslot[r * seg] = ch.fslot[r * seg + seg - 1] = 7
    m.add(ch)
    V, W = ch.v[:n].reshape(rows + 1, seg + 1, 3).copy(), {k: w[:n] for k, w in ch.w.items()}
    arcs = [(4.05 - 2.05 * math.cos(math.radians(a)) * 1.0, 9 + 2.75 * math.sin(math.radians(a))) for a in (-150, -110, -60, 0, 50, 90)]
    ctr = np.stack([[0, 0, z] for z in V[:, 0, 2]])
    m.add(crease(V, W, arcs, (0.004, 0.050, 0.072, 0.070, 0.040, 0.003), 21, ctr, 0.006, 15))
    m.add(crease(V, W, [(1.75, 11.6), (4.0, 9.3), (6.5, 6.9)], (0.004, 0.022, 0.020, 0.004), 24, ctr, 0.008, 9))


def pauldron(m, bt):
    """เกราะไหล่ซ้ายใบเดียวแต่ใหญ่: โดมหน้าผากช้าง + แผ่นซ้อนสามชั้น + งาโค้งชี้ฟ้า"""
    a = P["upperarm.L"] * np.array([1 if bt == "a" else 0.95, 1, 1])
    g = 1.0 if bt == "a" else 0.93
    R = S.basis_from_dir(S.norm(P["forearm.L"] - P["upperarm.L"]), (0, -1, 0))
    d = R[:, 2]
    th = np.linspace(-112, 112, 11)
    c, s = deg(th)
    lam = [([(-0.112, 0.036, 0.050), (-0.076, 0.092, 0.100), (-0.026, 0.132, 0.130), (0.024, 0.156, 0.144), (0.052, 0.170, 0.150), (0.070, 0.180, 0.154)], 0.18, 0.030)]
    for k in range(3):
        z = 0.044 + 0.052 * k
        lam.append(([(z, 0.142 - 0.006 * k, 0.134 - 0.006 * k), (z + 0.060, 0.170 - 0.008 * k, 0.150 - 0.007 * k), (z + 0.076, 0.178 - 0.008 * k, 0.154 - 0.007 * k)], (0.45, 0.70, 0.92)[k], 0.040))
    for k, (rows, wu, tip) in enumerate(lam):
        n = len(rows)
        G = np.stack([a + np.stack([c * h * g, s * w * g, z + tip * np.clip(c, 0, 1) ** 3 * (i / (n - 1))], 1) @ R.T for i, (z, h, w) in enumerate(rows)])
        C = np.stack([a + d * r[0] for r in rows])
        W = {"upperarm.L": np.full(n * 11, wu, F), "shoulder.L": np.full(n * 11, 1 - wu, F)}
        m.add(sheet(G, 22, 0.010, 11, 21, ctr=C, W=W, fs=lambda i, j, n=n: 21 if i == n - 2 else 22, angle=42))
        if k == 0:
            for j0, j1 in ((5, 5), (2.6, 3.2), (7.4, 6.8)):                                 # สันเดินทองบนโดม
                m.add(crease(G, W, [(0.6, 5), (2.2, (j0 + 5) / 2), (3.9, j0)], (0.010, 0.016, 0.010), 21, C, 0.004, 5))
            m.add(crease(G, W, [(2.0, 1.2), (2.7, 3.0), (2.9, 5.0), (2.7, 7.0), (2.0, 8.8)], (0.003, 0.012, 0.014, 0.012, 0.003), 24, C, 0.006, 9))
    loc = lambda o, f, z: a + R @ np.array([o * g, f * g, z])
    tusk = [loc(0.118, 0, 0.002), loc(0.176, 0, -0.004), loc(0.236, 0, -0.050), loc(0.262, 0, -0.128), loc(0.250, 0, -0.196)]
    bn = {"shoulder.L": 0.82, "upperarm.L": 0.18}
    m.add(S.pipe(tusk, (0.030, 0.029, 0.024, 0.015, 0.003), 19, 7, 9), bone=bn)
    q = np.stack([S.catmull(tusk, 9)[i] for i in (1, 2)])
    m.add(S.pipe([q[0], q[0] * 0.5 + q[1] * 0.5], (0.036, 0.034), 21, 7, 2), bone=bn)


def legs(m, bt):
    m.add(pelvis(bt, 6, 0.014))
    m.add(trouser([0.100, 0.106, 0.108, 0.082, 0.060], 0.0, 0.78, 6, 12), mir=True)
    fr = lambda x: max(0.0, math.sin(math.radians(x)))
    for s in (".L", ".R"):
        m.sculpt(boots(0.330, 11, 15, (0.066, 0.053), side=s), tris=300, field=False)
    m.add(sole(15), bone="foot.L", mir=True)
    m.add(limb("shin.L", [(0.36, 0.075), (0.385, 0.077), (0.43, 0.074)], 0, 360, 12, 10, 0, fs=lambda i, j: 21 if i == 0 else 10), mir=True)
    m.add(limb("shin.L", [(0.30, 0.080, 0.090), (0.33, 0.081, 0.091), (0.60, 0.067, 0.078), (0.82, 0.060, 0.068), (0.86, 0.059, 0.066)], 42, 138, 4, 22, 0.010, lambda x, i: (0.032 if i > 2 else 0) * fr(x) ** 6, lining=11, edge=21, fs=lambda i, j: 21 if i in (0, 3) else 22, angle=34), mir=True)
    m.add(limb("shin.L", [(-0.30, 0.070, 0.084), (-0.12, 0.094, 0.118), (0.08, 0.102, 0.128), (0.20, 0.100, 0.120), (0.235, 0.099, 0.117)], 22, 158, 6, 22, 0.012, lambda x, i: (-0.052 if i == 0 else (0.040 if i > 2 else 0)) * fr(x) ** 6, lining=11, edge=21, fs=lambda i, j: 21 if i == 3 else 22, angle=34), mir=True)
    m.add(limb("shin.L", [(-0.05, 0.106, 0.130), (0.12, 0.108, 0.1335)], 82, 98, 1, 24, 0), mir=True)


def waist(m, tor, bt):
    """ผ้าคาดเอว เข็มขัดหนัง + แขนเสื้อขวาที่ถอดมาผูกไว้ข้างสะโพก + พู่"""
    th = np.linspace(0, 360, 21)[:-1]
    tl = lambda z, k: (lambda t: z + k * np.sin(np.radians(t - 200)))
    G, W = wrap(tor, [(tl(z, k), 0) for z, k in ((0.962, 0.010), (0.990, 0.010), (0.995, 0.004), (1.030, 0.000), (1.034, -0.010), (1.066, -0.012), (1.070, -0.012))], th, [0.040, 0.050, 0.038, 0.047, 0.037, 0.042, 0.012])
    m.add(sheet(G, 7, 0, closed=True, W=W, fs=lambda i, j: 8 if i in (1, 3, 5) else 7))
    G, W = wrap(tor, [(tl(z, 0.016), 0) for z in (0.990, 0.997, 1.018, 1.025)], th, [0.050, 0.056, 0.056, 0.050])
    m.add(sheet(G, 11, 0, closed=True, W=W, fs=lambda i, j: 21 if i in (0, 2) else 11))
    y = float(cast(tor, (0.030, 0, 1.010), (0, -1, 0), 0.058)[1])
    m.add(S.lathe([(0.012, -0.006), (0.034, -0.006), (0.038, 0.002), (0.030, 0.010), (0.026, 0.006), (0.004, 0.006)], 21, 9, fslots=[21, 21, 21, 21, 24]).xform(S.basis_from_dir((0, -1, 0)), (0.030, y, 1.006)), bone="hips")
    # แขนเสื้อผูกเอว
    k = tw(bt, 1.0)[0] + 0.048
    s = S.Sculpt(5, voxel=0.0125, adapt=0.4)
    s.add(S.ell((-k + 0.012, -0.050, 1.005), (0.034, 0.036, 0.034)), 0.008, "hips")
    s.add(S.ell((-k + 0.004, 0.006, 1.022), (0.026, 0.052, 0.030), (18, 0, 0)), 0.010, "hips")
    s.add(S.ell((-k + 0.030, -0.092, 1.014), (0.030, 0.044, 0.028), (-20, 0, -24)), 0.010, "hips")
    m.sculpt(s, tris=190, field=False)
    fs = lambda n: (lambda i, j: 21 if i == n - 3 else (7 if i == n - 2 else 5))
    tail = ("hips", "coat1", "coat2")
    m.add(ribbon([(-k, -0.030, 1.000), (-k - 0.040, 0.000, 0.900), (-k - 0.066, 0.030, 0.740), (-k - 0.090, 0.064, 0.560), (-k - 0.122, 0.090, 0.420)], (0.060, 0.092, 0.110, 0.128, 0.150), 5, out=(-1, 0, 0.1), n=11, bones=tail, side=[(0.1, 1, 0), (0.2, 1, 0), (-0.1, 1, 0), (0.25, 1, 0)], cup=0.20, lining=7, fs=fs(11)))
    m.add(ribbon([(-k + 0.004, -0.060, 0.998), (-k - 0.036, -0.072, 0.920), (-k - 0.050, -0.078, 0.810), (-k - 0.066, -0.070, 0.690)], (0.052, 0.080, 0.096, 0.112), 5, out=(-1, -0.3, 0.1), n=8, bones=("hips", "thigh.R"), side=(0.35, 1, 0), cup=0.20, lining=7, fs=fs(8)))
    # พู่เชือกหน้าเอวซ้าย
    for x, l in ((0.066, 0.190), (0.096, 0.130)):
        yy = y + 0.006 + (x - 0.066) * 0.8
        m.add(S.pipe([(x, yy, 0.985), (x + 0.006, yy - 0.020, 0.985 - l * 0.6), (x + 0.004, yy - 0.026, 0.985 - l)], 0.0055, 12, 5, 4), bone={"hips": 0.55, "thigh.L": 0.45})
        m.add(S.lathe([(0.004, -0.095), (0.017, -0.080), (0.014, -0.022), (0.011, -0.008), (0.013, 0.002), (0.004, 0.010)], 7, 6, (x + 0.004, yy - 0.026, 0.985 - l), fslots=[7, 7, 7, 21, 21]), bone={"hips": 0.45, "thigh.L": 0.55})


def outfit(m, bt):
    a = bt == "a"
    tor = body(bt, 9, {"torso", "neck"}, voxel=0.0125)
    m.sculpt(tor, tris=640)
    m.field.append(S.Sculpt().add(S.ell((0, -0.02, 1.560), (0.085, 0.10, 0.100)), 0.01))        # เงาใต้คาง
    bare_arm(m, bt)
    m.sculpt(body(bt, 11, {"hands"}, voxel=0.0115, hand=1.14 if a else 1.04), tris=300, field=False)
    coat(m, tor, bt)
    g = 1.0 if a else 0.90
    sl = lambda x: 0.010 * math.sin(3 * x)
    from rig import sleeve
    ch = sleeve([0.068 * g, 0.060 * g, 0.062 * g, 0.074 * g, 0.086 * g], 0.02, 0.94, 5, 0.008, 12, sl)
    for j in range(12):
        ch.fslot = ch.fslot or [5] * len(ch.f)
        ch.fslot[7 * 12 + j] = 7
        for r in range(8):
            ch.fslot[(8 + r) * 12 + j] = 7
    m.add(ch)
    m.add(limb("forearm.L", [(0.60, 0.043 * g), (0.98, 0.036 * g)], 0, 360, 9, 9, 0))
    pauldron(m, bt)
    skirts(m, bt)
    waist(m, tor, bt)
    legs(m, bt)


def weapons(m):
    put = lambda ch, b="grip.R": m.add(HU.hold(ch, BONES, ".R"), bone=b)
    zs = [-0.862, -0.660, -0.645, -0.300, -0.285, -0.110, -0.095, 0.120, 0.135, 0.350]
    sl = [22, 21, 11, 21, 22, 21, 11, 21, 22]
    prof = [(0.0140 + (0.0022 if sl[max(0, i - 1)] == 21 or sl[min(8, i)] == 21 else 0), z) for i, z in enumerate(zs)]
    put(S.lathe(prof, 22, 7, fslots=sl))
    put(S.lathe([(0.003, -0.965), (0.021, -0.915), (0.026, -0.888), (0.016, -0.866), (0.021, -0.852), (0.015, -0.842)], 20, 7, fslots=[20, 20, 18, 21, 21]))
    # ใบเสี้ยวใหญ่
    sp = [(0.018, 0.455), (0.021, 0.560), (0.036, 0.700), (0.066, 0.850), (0.110, 0.990), (0.158, 1.105), (0.204, 1.190)]
    eg = [(0.140, 1.150), (0.062, 1.085), (-0.014, 0.985), (-0.066, 0.860), (-0.092, 0.720), (-0.088, 0.590), (-0.058, 0.490), (-0.020, 0.450)]
    put(S.slab(sp + eg, 0.022, 20, "yz", 0.021, edge=23, angle=26))
    inn = [(y - 0.030 + 0.006 * i, z - 0.004) for i, (y, z) in enumerate(sp[:6])]
    put(S.slab([(y + 0.004, z) for y, z in sp[:6]] + [(0.146, 1.098)] + inn[::-1][1:], 0.030, 22, "yz", 0.004, edge=21))
    for z0, z1 in ((0.545, 0.675), (0.705, 0.840), (0.868, 0.985)):                           # ช่องฉลุเดินแสงตามแนวโค้งใบ
        z = np.linspace(z0, z1, 4)
        sy, ey = np.interp(z, [p[1] for p in sp], [p[0] for p in sp]), np.interp(z, [p[1] for p in eg][::-1], [p[0] for p in eg][::-1])
        mid = sy * 0.52 + ey * 0.48
        w = np.array([0.001, 0.010, 0.010, 0.001])
        put(S.slab([(y - k, q) for y, k, q in zip(mid, w, z)] + [(y + k, q) for y, k, q in list(zip(mid, w, z))[::-1]], 0.0265, 24, "yz"))
    # โกร่งเดือนคว่ำ + ขอหลัง + กรอบสวม
    put(S.slab([(-0.112, 0.505), (-0.086, 0.440), (-0.044, 0.398), (0.0, 0.384), (0.050, 0.398), (0.104, 0.420), (0.142, 0.392), (0.150, 0.330), (0.176, 0.392), (0.160, 0.452), (0.110, 0.482), (0.052, 0.462), (0.0, 0.446), (-0.050, 0.456)], 0.030, 21, "yz", 0.007))
    put(S.lathe([(0.017, 0.330), (0.026, 0.345), (0.026, 0.392), (0.021, 0.400)], 22, 7, fslots=[21, 22, 21]))
    # พู่
    o = np.array([0, 0.012, RING - 0.050])
    put(S.lathe([(0.004, -0.250), (0.018, -0.235), (0.030, -0.150), (0.024, -0.060), (0.016, -0.045), (0.018, -0.030), (0.006, -0.012)], 7, 7, o, fslots=[8, 7, 7, 21, 21, 21]), "prop.R")
    for k in (-1, 1):
        put(S.strand([o + (0, 0, -0.040), o + (0.012 * k, 0.022 * k, -0.150), o + (0.004 * k, 0.040 * k, -0.330)], 0.030, 0.007, 7, side=(0, 1, 0.2), n=5, taper=(0.5, 1, 0.8)), "prop.R")


# ---------------------------------------------------------------- จับสองมือ
class Polearm(Fighter):
    """ง้าวสองมือ: ช่อง rh = จุดที่มือขวากำด้าม (ไม่ใช่ข้อมือ) rw = ทิศด้ามไปทางใบ ge = ทิศคม gs = ระยะมือซ้ายตามด้าม (ลบ = ทางปลายด้าม)
    มือซ้ายคำนวณจากมือขวาทุกเฟรม เลื่อนตามด้ามเองเมื่อเอื้อมไม่ถึง  พู่ใบง้าวแกว่งด้วยกระดูก prop.R"""
    REACH = (-0.60, -0.17)

    def __init__(self, rig):
        super().__init__(rig)
        self.log = []

    def fk_world(self, B, loc, names):
        D, Q = {"root": np.eye(3)}, {"root": self.rig.head("root")}
        for n in names:
            p, R0 = self.parent[n], self.rig.rest[n]
            D[n] = D[p] @ R0 @ B[n] @ R0.T
            Q[n] = Q[p] + D[p] @ (self.rig.head(n) - self.rig.head(p))
            if n == "hips":
                Q[n] = Q[n] + R0 @ loc["hips"]
        return D, Q

    def write(self, name, fr):
        self.kk, self.tas, self.name, self.n = {}, None, name, 0
        if name in ("cidle", "crun"):                                                         # รอบซ้อมให้พู่เข้าจังหวะก่อนบันทึก
            for _ in range(2):
                for c, fk in fr[:-1]:
                    self.solve(c, fk, False)
        self.n = 0
        return super().write(name, fr)

    def solve(self, c, fk=None, keep=True):
        c, fk = dict(c), dict(fk or {})
        rg, s0 = self.rig, self.scale
        base = {}
        CH = ("hips", "spine", "chest", "shoulder.L", "upperarm.L", "forearm.L", "hand.L", "grip.L", "shoulder.R", "upperarm.R", "forearm.R", "hand.R", "grip.R")
        pc, Dc = frames({**A.DEFAULT, **c})["chest"]
        mid = pc + Dc @ ((P["upperarm.L"] + P["upperarm.R"]) / 2 - P["chest"])
        W = A._n(Dc @ A._rfu(c["rw"]))
        tgR = mid + Dc @ (A._rfu(c["rh"]) * s0)
        loc_ch = lambda v: (lambda q: (-q[0], -q[1], q[2]))(Dc.T @ v)
        g0 = {sd: rg.head("grip" + sd) - rg.head("hand" + sd) for sd in (".L", ".R")}
        ax = {sd: A._n(rg.tail("grip" + sd) - rg.head("grip" + sd)) for sd in (".L", ".R")}
        h0 = {sd: A._n(rg.tail("hand" + sd) - rg.head("hand" + sd)) for sd in (".L", ".R")}

        def hand(sd, fore, W):
            """ทิศสันหมัดที่ข้อมือไม่ฝืน: ตามท่อนแขนส่วนที่ตั้งฉากกับด้าม ค่อย ๆ เปลี่ยนจากเฟรมก่อน"""
            v = fore - W * float(fore @ W)
            o = self.kk.get(sd)
            if o is not None:
                o = o - W * float(o @ W)
                v = v + o * 0.22
            v = A._n(v)
            return v, A._frame(W, v) @ A._frame(ax[sd], h0[sd]).T
        fore = {".R": A._n(Dc @ np.array([0.1, -1, -0.2])), ".L": A._n(Dc @ np.array([-0.2, -1, -0.2]))}
        c["lw"] = c["rw"]
        s = float(np.ravel(c.get("gs", -0.44))[0])
        c["lh"] = (-0.1, 0.2, -0.2)
        for it in range(7):
            vR, DR = hand(".R", fore[".R"], W)
            wr = tgR - DR @ g0[".R"]
            c["rh"], c["ra"] = tuple(np.array(loc_ch(wr - mid)) / s0), loc_ch(vR)
            vL, DL = hand(".L", fore[".L"], W)
            if it > 1:                                                                        # เลื่อนมือซ้ายเข้าหาไหล่จนเอื้อมถึง
                G, SL = Q["grip.R"], Q["upperarm.L"] + DL @ g0[".L"]
                near = float((SL - G) @ W)
                dm = float(np.linalg.norm(SL - G - W * near))
                L = (np.linalg.norm(P["forearm.L"] - P["upperarm.L"]) + np.linalg.norm(P["hand.L"] - P["forearm.L"])) * 0.985
                r = math.sqrt(max(0.0, L * L - dm * dm))
                s = min(max(float(np.ravel(c.get("gs", -0.44))[0]), near - r), near + r)
                s = min(max(s, self.REACH[0]), self.REACH[1])
            else:
                G = tgR
            wl = G + W * s - DL @ g0[".L"]
            c["lh"], c["la"] = tuple(np.array(loc_ch(wl - mid)) / s0), loc_ch(vL)
            B, loc = super().solve(c, fk)
            D, Q = self.fk_world(B, loc, CH)
            for sd in (".L", ".R"):
                fore[sd] = A._n(Q["hand" + sd] - Q["forearm" + sd])
        self.kk = {".R": vR, ".L": vL}
        err = float(np.linalg.norm(np.cross(Q["grip.L"] - Q["grip.R"], W)))
        # หมุนด้ามในมือขวาให้คมหันตาม ge
        e1 = A._n(vR - W * float(vR @ W))
        if c.get("ge") is not None:
            e = Dc @ A._rfu(c["ge"])
            e = e - W * float(e @ W)
            if np.linalg.norm(e) > 1e-3:
                e = A._n(e)
                ph = math.degrees(math.atan2(float(np.cross(e1, e) @ W), float(e1 @ e)))
                fk["grip.R"] = (0, ph, 0)
                B["grip.R"] = B["grip.R"] @ A._R((0, 1, 0), ph)
                D["grip.R"] = D["hand.R"] @ rg.rest["grip.R"] @ B["grip.R"] @ rg.rest["grip.R"].T
        self.tassel(B, loc, D["grip.R"], Q["grip.R"])
        if keep:
            self.log.append((self.name, self.n / A.FPS, err, float((Q["grip.L"] - Q["grip.R"]) @ W), Q["grip.R"].copy(), W, D["chest"], Q["chest"], D["hips"], Q["hips"], D["hand.L"], D["hand.R"], D["forearm.L"], D["forearm.R"]))
        self.n += 1
        return B, loc

    def tassel(self, B, loc, D, g):
        """ลูกตุ้มพู่: หมุน prop.R รอบจุดผูก"""
        rg = self.rig
        Rg, t0 = HU.grip_frame(BONES, ".R")
        A0 = Rg @ np.array([0, 0.012, RING - 0.050])                                          # จุดผูกเทียบจุดจับ (ท่าพัก)
        J = g + D @ A0
        r0 = Rg @ np.array([0, 0, -1.0])
        L = 0.24
        if self.tas is None:
            self.tas = [J, J + np.array([0, 0, -L]), np.zeros(3)]
        J0, x, v = self.tas
        for q in range(1, 9):
            h = 1 / (A.FPS * 8)
            j = J0 + (J - J0) * q / 8
            v = (v + np.array([0, 0, -26.0]) * h) * (1 - 3.2 * h)
            n = x + v * h
            d = A._n(n - j)
            n = j + d * L
            v = (n - x) / h
            m = np.linalg.norm(v)
            if m > 12:
                v = v * 12 / m
            x = n
        self.tas = [J, x, v]
        d = A._n(x - J)
        Dp = A._align(A._n(D @ r0), d) @ D
        R0 = rg.rest["prop.R"]
        B["prop.R"] = R0.T @ D.T @ Dp @ R0
        loc["prop.R"] = R0.T @ D.T @ ((D - Dp) @ A0)


def two(g, w, e=None, s=-0.44):
    """จับง้าว: จุดกำมือขวา g ทิศใบ w ทิศคม e (พิกัดโลก ขวา หน้า สูง)"""
    o = dict(RH=tuple(g), RW=tuple(w), gs=(s,))
    if e is not None:
        o["GE"] = tuple(e)
    return o


G = at(A.merge(A.DEFAULT), look=(0, 0), hip=(0, -0.01, -0.12), hrot=(-34, 6, 0), chest=(-14, 8, 0), LF=(-0.16, 0.24, 2), RF=(0.20, -0.24, -54),
       **two((0.33, 0.02, 0.92), (0.66, -0.66, -0.30), (0.62, 0.70, -0.10), -0.46), RE=(1, -0.6, 0.1), LE=(-1, 0.1, -0.5))


def clips(h0):
    h = Polearm(h0.rig)
    h.actions = h0.actions
    seq = lambda n, *ks: h.clip(n, [KK(t, e, base=p) for t, e, p in ks])
    HU.breathe(h, "cidle", G, 2.0, 1.2, 0.8)
    HU.stride(h, "crun", 0.54, G, step=0.52, lift=0.32, lean=22, bounce=0.05, sink=0.10, twist=9, width=0.09, hold=("rh", "lh"))
    for n in ("a1", "a2", "a3", "a4", "s1", "s2", "s3", "s4", "ult"):
        seq(n, (0, "io", G), (0.4, "io", G))
    report(h)


def report(h):
    """ตรวจมือซ้ายทุกเฟรม: ระยะห่างจากแกนด้าม ช่วงที่มือเลื่อน มุมข้อมือ"""
    for n in dict.fromkeys(r[0] for r in h.log):
        R = [r for r in h.log if r[0] == n]
        e = max(R, key=lambda r: r[2])
        s = [r[3] for r in R]
        ang = lambda a, b: math.degrees(math.acos(max(-1, min(1, (np.trace(a.T @ b) - 1) / 2))))
        wr = max(max(ang(r[12], r[10]), ang(r[13], r[11])) for r in R)
        print(f"TWO {n:6s} frames {len(R):3d}  hand-shaft max {e[2] * 1000:5.1f} mm @{e[1]:.2f}  slide {min(s):+.2f}..{max(s):+.2f}  wrist max {wr:4.0f}")


META = {"trail": {"R": [0.50, 1.19]}, "act": {n: dict(hits=[0.1]) for n in ("a1", "a2", "a3", "a4", "s1", "s2", "s3", "s4", "ult")}}
if __name__ == "__main__":
    kit.build("glaive", PAL, outfit, weapons, clips, META)
