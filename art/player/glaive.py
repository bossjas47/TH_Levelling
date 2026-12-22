"""ง้าวศึก — ทลายบอสด้วยง้าวยาว 2.1 ม.  โค้ตศึกบานยาวพาดไหล่ซ้ายข้างเดียว แขนขวาเปลือยผูกแขนเสื้อไว้ที่เอว เกราะไหล่ซ้ายประดับงา สนับเข่าใหญ่ ลายประจำอาชีพ = จันทร์เต็มดวงถูกผ่าเฉียง"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import A, BONES, HU, P, S, T, body, boots, pelvis, skirt, sole, trouser, tw  # noqa: E402
from boxer import F, SC, Fighter, at, cast, crease, deg, frames, limb, mix, ribbon, sheet, wrap  # noqa: E402,F401
import kit  # noqa: E402

KK = A.K
PAL = {9: "#2d2834", 10: "#6e4934", 11: "#2f2427", 12: "#cbb585", 16: "#6d5637", 17: "#7f2f33", 18: "#8a6a39", 19: "#eadfc6", 20: "#8c94a9", 21: "#d09c46", 22: "#2b2129", 23: "#eaf0fb"}
TIP, BUTT = 1.19, -0.93                       # ปลายใบ ปลายด้าม ตามแนว +Z ของอาวุธ
RING = 0.425                                  # จุดผูกพู่


CLOTH = {}                                    # ผืนโค้ตไว้ตรวจว่าผ้าสองชั้นไม่ทับกันตอนสะบัด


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
    m.add(limb("forearm.R", [(0.20, 0.052 * g), (0.235, 0.053 * g), (0.52, 0.048 * g), (0.88, 0.039 * g), (0.955, 0.042 * g)], 0, 360, 11, 11, 0, lambda x, i: -0.026 * out(x) ** 3 * (i < 2), fs=lambda i, j: 21 if i in (0, 3) else 11))
    m.add(limb("forearm.R", [(0.26, 0.058 * g), (0.29, 0.058 * g), (0.56, 0.054 * g), (0.78, 0.047 * g), (0.82, 0.046 * g)], 138, 222, 3, 22, 0.008, lambda x, i: (-0.020 if i < 2 else 0.018 * (i > 2)) * out(x) ** 8, lining=11, edge=21, fs=lambda i, j: 21 if i in (0, 3) else 22, angle=30))


def coat(m, tor, bt):
    """โค้ตส่วนตัว: พาดจากซอกคอซ้ายเฉียงลงเอวขวาทั้งหน้าและหลัง ปกหนาสีผ้ารอง"""
    th = np.array([0, 20, 40, 58, 72, 84, 95, 108, 124, 142, 162, 184, 206, 224, 240, 253, 265, 276, 288, 304, 322, 341], float)
    top = lambda t: np.interp(t % 360, [0, 60, 74, 86, 100, 124, 150, 184, 212, 236, 256, 272, 286, 300, 360], [2.0, 2.0, 1.72, 1.34, 0.98, 0.62, 0.36, 0.17, 0.34, 0.60, 0.95, 1.32, 1.72, 2.0, 2.0])
    lay = [(0.0, 0.034), (0.16, 0.026), (0.36, 0.022), (0.55, 0.021), (0.72, 0.022), (0.73, 0.037), (0.965, 0.042), (1.0, 0.034), (1.0, 0.004)]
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


MOON = (4.10, 9.0), (2.10, 2.75), 47                                                            # จันทร์กลางหลัง: ศูนย์ รัศมี (แถว, คอลัมน์ของผืนโค้ต) มุมรอยผ่า


def moon(G, W, ctr, side, n=11):
    """จันทร์เต็มดวงถูกผ่าเฉียง: ครึ่งดวงฝั่ง side (+1 บน / -1 ล่าง) เลื่อนเหลื่อมกันตามรอยผ่า"""
    o, k, cut = MOON
    c, s = math.cos(math.radians(cut)), math.sin(math.radians(cut))
    t = np.radians(np.linspace(0, 180, n))
    x = (np.cos(t) + 0.25 * side)[:, None] * np.ones(4)
    y = side * (0.10 + np.sin(t)[:, None] * np.array([0.0, 0.42, 0.76, 1.0]))
    a, b = o[0] - k[0] * (x * s + y * c), o[1] + k[1] * (x * c - y * s)
    i, j = np.floor(a).astype(int), np.floor(b).astype(int)

    def lerp(Q):
        Q = np.asarray(Q, F)
        u, v = (a - i), (b - j)
        if Q.ndim == 3:
            u, v = u[..., None], v[..., None]
        return (Q[i, j] * (1 - v) + Q[i, j + 1] * v) * (1 - u) + (Q[i + 1, j] * (1 - v) + Q[i + 1, j + 1] * v) * u
    N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    N *= np.sign((N * (G - ctr[:, None])).sum(2, keepdims=True))
    X = lerp(G) + lerp(N) * 0.013
    return sheet(X.astype(F), 21, 0, ctr=(lerp(np.repeat(ctr[:, None], G.shape[1], 1))).reshape(-1, 3), W={kk: lerp(w.reshape(G.shape[:2])).ravel() for kk, w in W.items()})


def skirts(m, bt):
    """ชายโค้ตบานเป็นระฆังผืนเดียวถึงข้อเท้า + ลายจันทร์ถูกผ่ากลางหลัง"""
    seg, rows = 18, 9
    hem = lambda a: -0.055 * max(0, math.sin(math.radians(a))) - 0.020 * math.cos(math.radians(a)) + 0.030 * max(0, -math.sin(math.radians(a)))
    ch = skirt(bt, 1.012, 0.250, 5, 7, (-58, 238), 0.034, 0.262, seg=seg, rows=rows, thick=0.009, hem=hem, wave_=0.016)
    n = (rows + 1) * (seg + 1)
    ss = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, (x - a) / (b - a))))      # ไล่น้ำหนักกว้างกว่า skirt() เดิม ผ้าไม่บิดทับกันตอนสะบัดแรง
    W = {k: np.zeros(2 * n, F) for k in ("hips", "coat1", "coat2", "thigh.L", "thigh.R")}
    for r in range(rows + 1):
        for j, a in enumerate(np.linspace(-58, 238, seg + 1)):
            t, c, s = (1 if r == rows else r / rows if r < rows - 1 else 0.95), math.cos(math.radians(a)), math.sin(math.radians(a))
            free, bk, lw = ss(0.02, 0.42, t), ss(-0.30, 0.90, s), ss(0.40, 0.85, t)
            leg = 0.6 - 0.2 * ss(-0.5, 0.3, s)
            sd, lf = free * (1 - bk), ss(-0.28, 0.28, c)
            for k, w in (("hips", 1 - free + sd * (1 - leg) * 0.5), ("coat1", free * bk * (1 - lw) + sd * (1 - leg) * 0.5), ("coat2", free * bk * lw), ("thigh.L", sd * leg * lf), ("thigh.R", sd * leg * (1 - lf))):
                W[k][r * (seg + 1) + j] = W[k][n + r * (seg + 1) + j] = w if w > 0.004 else 0
    tot = sum(W.values())
    ch.w = {k: w / tot for k, w in W.items()}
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
    CLOTH[bt] = V.reshape(-1, 3).copy(), ch.v[n:2 * n].copy(), {k: w.copy() for k, w in W.items()}, (rows + 1, seg + 1)
    ctr = np.stack([[0, 0, z] for z in V[:, 0, 2]])
    for side in (1, -1):
        m.add(moon(V, W, ctr, side))
    o, k, cut = MOON
    m.add(crease(V, W, [(o[0] - k[0] * q * math.sin(math.radians(cut)), o[1] + k[1] * q * math.cos(math.radians(cut))) for q in (1.62, 0.8, 0, -0.8, -1.55)], (0.003, 0.020, 0.030, 0.020, 0.003), 24, ctr, 0.018, 11))
    for j, r0, w in ((2, 2, 0.020), (3, 4, 0.015), (5, 2, 0.022), (13, 2, 0.022), (15, 4, 0.015), (16, 2, 0.020)):                 # รอยพับยาวจากชาย (จุดตรงแถวผ้าพอดี ไม่จมตอนผ้าพับ)
        m.add(crease(V, W, [(r, j) for r in range(7, r0 - 1, -1)], (w, w * 0.8, 0.001), 6, ctr, 0.006, 8 - r0))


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
    tusk = [loc(0.150, 0, 0.036), loc(0.205, 0, 0.070), loc(0.270, 0, 0.082), loc(0.335, 0, 0.052), loc(0.385, 0, -0.004)]
    bn = {"shoulder.L": 0.82, "upperarm.L": 0.18}
    m.add(S.pipe(tusk, (0.034, 0.033, 0.027, 0.017, 0.003), 19, 7, 9), bone=bn)
    q = np.stack([S.catmull(tusk, 9)[i] for i in (1, 2)])
    m.add(S.pipe([q[0], q[0] * 0.5 + q[1] * 0.5], (0.041, 0.039), 21, 7, 2), bone=bn)


def legs(m, bt):
    m.add(pelvis(bt, 6, 0.014))
    m.add(trouser([0.100, 0.106, 0.108, 0.082, 0.060], 0.0, 0.78, 6, 10), mir=True)
    fr = lambda x: max(0.0, math.sin(math.radians(x)))
    for s in (".L", ".R"):
        m.sculpt(boots(0.330, 11, 15, (0.066, 0.053), side=s), tris=260, field=False)
    m.add(sole(15), bone="foot.L", mir=True)
    m.add(limb("shin.L", [(0.36, 0.075), (0.385, 0.077), (0.43, 0.074)], 0, 360, 12, 10, 0, fs=lambda i, j: 21 if i == 0 else 10), mir=True)
    m.add(limb("shin.L", [(0.30, 0.080, 0.090), (0.33, 0.081, 0.091), (0.60, 0.067, 0.078), (0.82, 0.060, 0.068), (0.86, 0.059, 0.066)], 42, 138, 4, 22, 0.010, lambda x, i: (0.032 if i > 2 else 0) * fr(x) ** 6, lining=11, edge=21, fs=lambda i, j: 21 if i in (0, 3) else 22, angle=34), mir=True)
    m.add(limb("shin.L", [(-0.30, 0.070, 0.084), (-0.12, 0.094, 0.118), (0.08, 0.102, 0.128), (0.20, 0.100, 0.120), (0.235, 0.099, 0.117)], 22, 158, 6, 22, 0.012, lambda x, i: (-0.052 if i == 0 else (0.040 if i > 2 else 0)) * fr(x) ** 6, lining=11, edge=21, fs=lambda i, j: 21 if i == 3 else 22, angle=34), mir=True)
    m.add(limb("shin.L", [(-0.05, 0.106, 0.130), (0.12, 0.108, 0.1335)], 82, 98, 1, 24, 0), mir=True)


def waist(m, tor, bt):
    """ผ้าคาดเอว เข็มขัดหนัง + แขนเสื้อขวาที่ถอดมาผูกไว้ข้างสะโพก + พู่"""
    th = np.linspace(0, 360, 18)[:-1]
    tl = lambda z, k: (lambda t: z + k * np.sin(np.radians(t - 200)))
    G, W = wrap(tor, [(tl(z, k), 0) for z, k in ((0.962, 0.010), (0.990, 0.010), (0.995, 0.004), (1.030, 0.000), (1.034, -0.010), (1.066, -0.012), (1.070, -0.012))], th, [0.040, 0.050, 0.038, 0.047, 0.037, 0.042, 0.012])
    m.add(sheet(G, 7, 0, closed=True, W=W, fs=lambda i, j: 8 if i in (1, 3, 5) else 7))
    G, W = wrap(tor, [(tl(z, 0.016), 0) for z in (0.990, 0.997, 1.018, 1.025)], th, [0.050, 0.056, 0.056, 0.050])
    m.add(sheet(G, 11, 0, closed=True, W=W, fs=lambda i, j: 21 if i in (0, 2) else 11))
    y = float(cast(tor, (0.030, 0, 1.010), (0, -1, 0), 0.058)[1])
    m.add(S.lathe([(0.012, -0.006), (0.034, -0.006), (0.038, 0.002), (0.030, 0.010), (0.026, 0.006), (0.004, 0.006)], 21, 9, fslots=[21, 21, 21, 21, 24]).xform(S.basis_from_dir((0, -1, 0)), (0.030, y, 1.006)), bone="hips")
    # แขนเสื้อผูกเอว
    k = tw(bt, 1.0)[0] + 0.048
    q = []
    for t, z, e in ((62, 1.046, 0.030), (92, 1.058, 0.044), (122, 1.064, 0.050), (152, 1.052, 0.056), (180, 1.022, 0.064), (204, 1.020, 0.060), (228, 1.044, 0.052), (252, 1.050, 0.036)):      # ม้วนผ้าท่อนบนที่ถอดลงมาพันเอว
        cs, sn = deg(np.array([t], float))
        q.append(cast(tor, (0, 0, z), (float(cs[0]), float(sn[0]), 0), e))
    roll = S.pipe(q, (0.004, 0.024, 0.031, 0.034, 0.030, 0.034, 0.028, 0.004), 5, 6, 15)
    roll.fslot = [5] * len(roll.f)
    for i in range(14 * 6):
        if (i % 6 + i // 6 // 2) % 6 == 1:
            roll.fslot[i] = 6
    m.add(roll, bone="hips")
    m.add(S.lathe([(0.026, -0.034), (0.041, -0.026), (0.046, 0.0), (0.041, 0.026), (0.026, 0.034)], 7, 8, fslots=[8, 7, 7, 8]).xform(S.basis_from_dir(S.norm((0.06, 0.25, 0.95)), (0, -1, 0)), (-k - 0.008, -0.034, 1.006)), bone="hips")
    fs = lambda n: (lambda i, j: 21 if i == n - 3 else (7 if i == n - 2 else 5))
    tail = ("hips", "coat1", "coat2")
    ox = lambda z, e=0.030: -(tw(bt, max(z, 0.85))[0] + 0.034 + 0.225 * max(0, (1.012 - z) / 0.76) ** 1.15 + e)
    m.add(ribbon([(-k, -0.020, 1.000), (ox(0.900), 0.010, 0.900), (ox(0.740), 0.040, 0.740), (ox(0.560, 0.036), 0.070, 0.560), (ox(0.410, 0.040), 0.100, 0.410)], (0.070, 0.116, 0.142, 0.170, 0.200), 5, out=(-1, 0, 0.1), n=11, bones=tail, side=[(0.1, 1, 0), (0.2, 1, 0), (-0.1, 1, 0), (0.25, 1, 0)], cup=0.16, lining=7, fs=fs(11)))
    m.add(ribbon([(-k + 0.004, -0.060, 0.998), (ox(0.910), -0.086, 0.910), (ox(0.790), -0.100, 0.790), (ox(0.660), -0.104, 0.660)], (0.060, 0.098, 0.120, 0.144), 5, out=(-1, -0.3, 0.1), n=8, bones=("hips", "thigh.R"), side=(0.35, 1, 0), cup=0.16, lining=7, fs=fs(8)))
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
    """ง้าวสองมือ  ช่องของมือขวาหมายถึงจุดบนด้าม ไม่ใช่ข้อมือ:
      rh จุดที่มือขวากำ   rw ทิศด้ามไปทางใบ   gr จุดกำห่างจุดจับเดิมกี่เมตรตามด้าม (ลบ = เลื่อนไปทางปลายด้าม)   gs มือซ้ายห่างมือขวากี่เมตร (ลบ = ทางปลายด้าม)
    มือซ้ายคำนวณจากมือขวากับทิศด้ามทุกเฟรม เลื่อนตามด้ามเองเมื่อเอื้อมไม่ถึง  ศอกเลือกมุมที่ข้อมือไม่ฝืน  คมหันนำทิศฟันเอง  พู่แกว่งด้วย prop.R"""
    NEAR, FAR = -0.17, -0.60
    TOP, SIDE = (-0.45, -0.28), 0.45

    def __init__(self, rig):
        super().__init__(rig)
        self.log = []
        hd, tl = rig.head, rig.tail
        self.arm = np.linalg.norm(hd("forearm.L") - hd("upperarm.L")), np.linalg.norm(hd("hand.L") - hd("forearm.L"))
        self.g0 = {k: hd("grip" + k) - hd("hand" + k) for k in (".L", ".R")}
        self.k0 = {k: A._frame(A._n(tl("grip" + k) - hd("grip" + k)), A._n(tl("hand" + k) - hd("hand" + k))) for k in (".L", ".R")}

    def world(self, B, loc):
        D, Q = {"root": np.eye(3)}, {"root": self.rig.head("root")}
        for n in self.order:
            p, R0 = self.parent[n], self.rig.rest[n]
            if p:
                D[n] = D[p] @ R0 @ B[n] @ R0.T
                Q[n] = Q[p] + D[p] @ (self.rig.head(n) - self.rig.head(p) + (R0 @ loc[n] if n in loc else 0))
        return D, Q

    def edges(self, fr):
        """คมนำทิศฟันเสมอ: หาแกนหมุนของใบจากความเร็วจริงของแต่ละเฟรม ช่วงเงื้อกับช่วงคืนท่าค่อย ๆ พลิกด้าม"""
        up, X = np.array([0, 0, 1.0]), []
        for c, _ in fr:
            pc, D = frames({**A.DEFAULT, **c})["chest"]
            X.append((pc + D @ ((P["upperarm.L"] + P["upperarm.R"]) / 2 - P["chest"]) + D @ A._rfu(c["rh"]) * SC, A._n(D @ A._rfu(c["rw"])), D))
        tip = np.array([g + W * 0.85 for g, W, _ in X])
        v = np.gradient(tip, axis=0) * A.FPS
        ax = [np.cross(W, q) for (_, W, _), q in zip(X, v)]
        gain = [max(0.0, float(np.linalg.norm(q)) - 7) for q in ax]
        for t, (c, _) in enumerate(fr):
            acc = sum((A._n(ax[k]) * gain[k] * math.exp(-((t - k) / 3.0) ** 2) for k in range(len(fr))), np.zeros(3))
            m = float(np.linalg.norm(acc))
            W, D = X[t][1], X[t][2]
            ea = np.cross(up, W)
            ea = A._n(ea) if np.linalg.norm(ea) > 0.05 else A._n(D @ np.array([0, -1.0, 0]) - W * float((D @ np.array([0, -1.0, 0])) @ W))
            if m > 1e-3:
                eb = np.cross(acc / m, W)
                if np.linalg.norm(eb) > 0.1:
                    eb = A._n(eb)
                    ph = math.atan2(float(np.cross(ea, eb) @ W), float(ea @ eb)) * (1 - math.exp(-m / 4.0))
                    ea = A._R(W, math.degrees(ph)) @ ea
            c["ge"] = tuple(self.rfu(D.T @ ea))

    def clear(self, c, J, D, lo):
        Dh = A.ypr(*c["hrot"])
        hp = self.rig.head("hips") + A._rfu(c["hip"]) * self.scale
        for k, f, kn in ((".R", "rf", "rk"), (".L", "lf", "lk")):
            tg = A._rfu(c[f]) * self.scale
            knee = self._ik(hp + Dh @ (self.rig.head("thigh" + k) - self.rig.head("hips")), tg, "thigh" + k, "shin" + k, "foot" + k, Dh @ A._rfu(c.get(kn, A.DEFAULT[kn])))[1]
            for w in (0.0, 0.5, 1.0):
                q = D.T @ (knee * (1 - w) + tg * w - J)
                if q[2] < -0.05:
                    lo = max(lo, math.sin(math.atan2(q[1] + 0.085 - 0.22 * min(1, -q[2] / 0.72), -q[2])))
        return min(lo, 0.86)

    @staticmethod
    def rfu(q):
        return np.array([-q[0], -q[1], q[2]])

    def write(self, name, fr):
        self.edges(fr)
        self.kk, self.el, self.tas, self.name, self.n = {}, {}, None, name, 0
        if name in ("cidle", "crun"):                                                         # รอบซ้อมให้พู่เข้าจังหวะก่อนบันทึก
            for _ in range(2):
                for c, fk in fr[:-1]:
                    self.solve(c, fk, False)
        self.n = 0
        return super().write(name, fr)

    def elbow(self, sd, S0, w, W, Dc, pc, pref):
        """กวาดศอกรอบแกนไหล่-ข้อมือ เลือกมุมที่ข้อมืองอ/บิดน้อย ไม่จมลำตัว ไม่ยกเกินไหล่ และต่อเนื่องจากเฟรมก่อน"""
        L1, L2 = self.arm
        n = A._n(w - S0)
        d = float(np.clip(np.linalg.norm(w - S0), abs(L1 - L2) + 1e-3, (L1 + L2) * 0.998))
        k = (L1 * L1 + d * d - L2 * L2) / (2 * d)
        flat_ = lambda q: A._n(q - n * float(q @ n))
        e1 = flat_(pref)
        t = np.radians(np.arange(-180, 180, 3.0))
        q = np.outer(np.cos(t), e1) + np.outer(np.sin(t), np.cross(n, e1))
        E = S0 + n * k + q * math.sqrt(max(L1 * L1 - k * k, 1e-6))
        f, u = (S0 + n * d - E) / L2, (E - S0) / L1
        dg = lambda x: np.degrees(np.arccos(np.clip(x, -1, 1)))
        un = lambda x: x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-6)
        fw = f @ W
        tw = dg(np.sum(un(-u + f * np.sum(u * f, 1)[:, None]) * un(W - f * fw[:, None]), 1))
        x = (E - pc) @ Dc
        body = np.where(np.abs(x[:, 2]) < 0.24, np.maximum(0, 1.0 - np.hypot(x[:, 0] / 0.185, x[:, 1] / 0.135)), 0)
        cost = (np.maximum(0, np.abs(90 - dg(fw)) - 12) / 22) ** 2 + (np.maximum(0, tw - 72) / 22) ** 2 + (np.degrees(np.abs(t)) / 95) ** 2 + 30 * body + 0.6 * (np.maximum(0, E[:, 2] - S0[2] - 0.02) / 0.09) ** 2
        o = self.el.get(sd)
        if o is None:
            return q[int(np.argmin(cost))]
        o = flat_(Dc @ o)
        b = q[int(np.argmin(cost + (dg(q @ o) / 50) ** 2))]
        return A._n(b * 0.62 + o * 0.38)

    def solve(self, c, fk=None, keep=True):
        c, fk = dict(c), dict(fk or {})
        rg, s0, hd = self.rig, self.scale, self.rig.head
        pc, Dc = frames({**A.DEFAULT, **c})["chest"]
        mid = pc + Dc @ ((hd("upperarm.L") + hd("upperarm.R")) / 2 - hd("chest"))
        W = A._n(Dc @ A._rfu(c["rw"]))
        want = mid + Dc @ (A._rfu(c["rh"]) * s0)
        gr, gs = (float(np.ravel(c.get(k, d))[0]) for k, d in (("gr", 0.0), ("gs", -0.44)))
        GR, s = want, gs
        L = sum(self.arm) * 0.985
        joint, wrist, fore, pole, v = {}, {}, {}, {}, {}
        for k in (".R", ".L"):
            joint[k] = pc + Dc @ (hd("upperarm" + k) - hd("chest"))
            fore[k] = A._n(want - joint[k])
        for it in range(10):
            for k in (".R", ".L"):
                f = fore[k] - W * float(fore[k] @ W)                                          # สันหมัดตามท่อนแขนส่วนที่ตั้งฉากกับด้าม ค่อย ๆ เปลี่ยนจากเฟรมก่อน
                o = self.kk.get(k)
                v[k] = A._n(f if o is None else f + 0.22 * (Dc @ o - W * float((Dc @ o) @ W)))
                off = A._frame(W, v[k]) @ self.k0[k].T @ self.g0[k]
                if k == ".L":                                                                 # เลื่อนมือซ้ายเข้าหาไหล่จนเอื้อมถึง
                    y = joint[k] + off - GR
                    near = float(y @ W)
                    r = math.sqrt(max(0.0, L * L - float(np.linalg.norm(y - W * near)) ** 2))
                    s = min(max(gs, near - r), near + r)
                    s = min(max(s, self.FAR, -0.86 - gr), self.NEAR)
                wrist[k] = (want if k == ".R" else GR + W * s) - off
                sh = pc + Dc @ (hd("shoulder" + k) - hd("chest"))
                base = Dc @ (hd("upperarm" + k) - hd("shoulder" + k))
                joint[k] = sh + A._align(A._n(base), A._n(base + (wrist[k] - sh - base) * 0.10)) @ base
                if it < 4:
                    pole[k] = self.elbow(k, joint[k], wrist[k], W, Dc, pc, Dc @ A._rfu(c["re" if k == ".R" else "le"]))
                _, el, _, fore[k], _ = self._ik(joint[k], wrist[k], "upperarm" + k, "forearm" + k, "hand" + k, pole[k])
                if k == ".R":
                    GR = el + fore[k] * self.arm[1] + off
        for k, h_, e_, a_ in ((".R", "rh", "re", "ra"), (".L", "lh", "le", "la")):
            c[h_], c[e_], c[a_] = tuple(self.rfu(Dc.T @ (wrist[k] - mid)) / s0), tuple(self.rfu(Dc.T @ pole[k])), tuple(self.rfu(Dc.T @ v[k]))
            self.kk[k], self.el[k] = Dc.T @ v[k], Dc.T @ pole[k]
        c["lw"] = c["rw"]
        e1, e = v[".R"], Dc @ A._rfu(c["ge"])                                                 # หมุนด้ามในมือให้คมหันตาม ge
        e = A._n(e - W * float(e @ W))
        fk["grip.R"] = (0, math.degrees(math.atan2(float(np.cross(e1, e) @ W), float(e1 @ e))), 0)
        B, loc = super().solve(c, fk)
        loc["grip.R"] = np.array([0, -gr, 0.0])
        D, Q = self.world(B, loc)
        self.tassel(B, loc, D["grip.R"], Q["grip.R"])
        if keep:
            gap = float(np.linalg.norm(np.cross(Q["grip.L"] - Q["grip.R"], W)))
            self.log.append(dict(n=self.name, t=self.n / A.FPS, gap=gap, miss=float(np.linalg.norm(GR - want)), s=float((Q["grip.L"] - Q["grip.R"]) @ W), O=Q["grip.R"], W=W, D=D, Q=Q, gr=gr))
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

    def cloth(self, bt="a"):
        """ระยะห่างผ้าชั้นนอก-ชั้นในหลังดัดตามกระดูก: คืน {คลิป: [(เวลา, จำนวนจุดที่ชิด/พลิก, จุดที่แย่สุด)]}"""
        Vo, Vi, W, (nr, nc) = CLOTH[bt]
        out = {}
        for r in self.log:
            po, pi = np.zeros_like(Vo, dtype=float), np.zeros_like(Vi, dtype=float)
            for b, w in W.items():
                h = self.rig.head(b)
                po += w[:, None] * (r["Q"][b] + (Vo - h) @ r["D"][b].T)
                pi += w[:, None] * (r["Q"][b] + (Vi - h) @ r["D"][b].T)
            G = po.reshape(nr, nc, 3)
            du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1)
            N = np.cross(du, dv).reshape(-1, 3)
            N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
            if not hasattr(self, "sgn"):
                R0 = Vo.reshape(nr, nc, 3)
                n0 = np.cross(np.gradient(R0, axis=0), np.gradient(R0, axis=1)).reshape(-1, 3)
                self.sgn = np.sign(np.sum(n0 * (Vi - Vo), axis=1))
            d = np.sum((pi - po) * N, axis=1) * self.sgn
            bad = d < 0.0035
            i = int(np.argmin(d))
            out.setdefault(r["n"], []).append((r["t"], int(bad.sum()), (i // nc, i % nc, round(float(d[i]) * 1000, 1))))
        return out

    def report(self):
        """ตรวจทุกเฟรม: มือซ้ายห่างแกนด้าม มือขวาเอื้อมขาด ช่วงที่มือเลื่อน ข้อมืองอ/บิด ด้ามทะลุตัว (ช่วงช้า/ช่วงเร็ว) จุดต่ำสุด เวลาที่ใบผ่านหน้า"""
        ang = lambda x: math.degrees(math.acos(max(-1.0, min(1.0, float(x)))))
        CAPS = (("hips", (0, 0, 0.0), "chest", (0, 0, 0.13), 0.115), ("thigh.L", 0, "shin.L", 0, 0.075), ("thigh.R", 0, "shin.R", 0, 0.075), ("shin.L", 0, "foot.L", 0, 0.055), ("shin.R", 0, "foot.R", 0, 0.055), ("head", (0, -0.01, 0.05), "head", (0, -0.01, 0.15), 0.115))
        for n in dict.fromkeys(r["n"] for r in self.log):
            R = [r for r in self.log if r["n"] == n]
            tips = np.array([r["O"] + r["W"] * 0.85 for r in R])
            sp = np.linalg.norm(np.gradient(tips, axis=0), axis=1) * A.FPS
            w = {}
            for k in (".R", ".L"):
                for r in R:
                    f = A._n(r["Q"]["hand" + k] - r["Q"]["forearm" + k])
                    u = A._n(r["Q"]["forearm" + k] - r["Q"]["upperarm" + k])
                    be = abs(90 - ang(f @ r["W"]))
                    tw = ang(A._n(-u + f * float(u @ f)) @ A._n(r["W"] - f * float(f @ r["W"])))
                    for nm, q in (("bend", be), ("twist", tw)):
                        if q > w.get((k, nm), (0, 0))[0]:
                            w[(k, nm)] = (q, r["t"])
            deep = {0: (0, 0, ""), 1: (0, 0, "")}
            for r, q in zip(R, sp):
                L_ = np.linspace(BUTT, 0.40, 45)[:, None] * r["W"] + r["O"]
                for a, oa, b, ob, rad in CAPS:
                    a0 = r["Q"][a] + (r["D"][a] @ np.array(oa, float) if oa else 0)
                    b0 = r["Q"][b] + (r["D"][b] @ np.array(ob, float) if ob else 0)
                    ab = b0 - a0
                    t = np.clip((L_ - a0) @ ab / float(ab @ ab), 0, 1)[:, None]
                    d = rad - np.linalg.norm(L_ - a0 - t * ab, axis=1)
                    i = int(np.argmax(d))
                    if d[i] > deep[int(q > 12)][0]:
                        deep[int(q > 12)] = (float(d[i]), r["t"], a)
            lo = min(R, key=lambda r: r["O"][2] + min(r["W"][2] * TIP, r["W"][2] * BUTT))
            z = lo["O"][2] + min(lo["W"][2] * TIP, lo["W"][2] * BUTT)
            g, ms = max(R, key=lambda r: r["gap"]), max(R, key=lambda r: r["miss"])
            f2 = lambda k: " ".join(f"{nm} {w[(k, nm)][0]:3.0f}@{w[(k, nm)][1]:.2f}" for nm in ("bend", "twist") if (k, nm) in w)
            print(f"TWO {n:5s} n={len(R):2d} gap {g['gap'] * 1000:.1f}mm miss {ms['miss'] * 100:.1f}cm@{ms['t']:.2f} left {min(r['s'] for r in R):+.2f}..{max(r['s'] for r in R):+.2f} | R {f2('.R')} | L {f2('.L')} | pierce slow {deep[0][0] * 100:.0f}cm@{deep[0][1]:.2f} {deep[0][2]} fast {deep[1][0] * 100:.0f}cm@{deep[1][1]:.2f} {deep[1][2]} | low {z * 100:+.0f}cm@{lo['t']:.2f} {'tip' if lo['W'][2] < 0 else 'butt'}")
            az = [math.degrees(math.atan2(t[0] - r["Q"]["hips"][0], -(t[1] - r["Q"]["hips"][1]))) for t, r in zip(tips, R)]
            fr = " ".join(f"{r['t']:.3f}:az{q:+.0f},z{t[2]:.1f},v{k:.0f}" for r, q, t, k in zip(R, az, tips, sp) if k > 9 and abs(q) < 50)
            if fr:
                print(f"  front {fr}")
        for n, q in self.cloth().items():
            print(f"CLOTH {n:5s} worst", *(f"{t:.2f}:{k}{w}" for t, k, w in sorted(q, key=lambda x: -x[1])[:6] if k), f"total {sum(x[1] for x in q)}")


# ---------------------------------------------------------------- ท่า
def turn(y, r, f):
    """หมุนจุดบนพื้นรอบตัว y องศา (บวก = หันซ้าย)"""
    c, s = math.cos(math.radians(y)), math.sin(math.radians(y))
    return r * c - f * s, r * s + f * c


def grip(p, row, w, gr=0.0, gs=-0.44):
    """row = จุดกำมือขวาเทียบกึ่งกลางไหล่ (หมุนตามการหันอกอย่างเดียว)  w = ทิศด้ามในโลก"""
    pc, D = frames(p)["chest"]
    o = pc + D @ ((P["upperarm.L"] + P["upperarm.R"]) / 2 - P["chest"])
    r, f = turn(p["hrot"][0] + p["chest"][0], row[0], row[1])
    return at(p, RH=(-o[0] + r, -o[1] + f, o[2] + row[2]), RW=tuple(w), gr=(gr,), gs=(gs,))


def flat(p, a, el=0.0, z=-0.34, d=0.20, t=None, **kw):
    """ด้ามพาดหน้าลำตัว (สัมผัสวงรัศมี d รอบเอว ไม่ทะลุตัว)  a = มุมใบรอบตัวเทียบอก (0 หน้า -90 ขวา +90 ซ้าย) ใช้ได้ -175..10  el = เงย"""
    a1, e1 = math.radians(a), math.radians(el)
    t = np.interp(a, (-170, -150, -120, -90, -45, -20, 0, 10), (0.12, 0.20, 0.27, 0.30, 0.34, 0.34, 0.31, 0.29)) if t is None else t
    dr, df = -math.sin(a1), math.cos(a1)
    row = (-d * math.cos(a1) + t * dr * math.cos(e1), -d * math.sin(a1) + t * df * math.cos(e1), z + t * math.sin(e1))
    y = p["hrot"][0] + p["chest"][0]
    return grip(p, row, (*turn(y, dr * math.cos(e1), df * math.cos(e1)), math.sin(e1)), **kw)


TALL = np.array([(-50, 0.12, 0.20, -0.45, -0.24), (-20, 0.12, 0.26, -0.41, -0.26), (0, 0.12, 0.34, -0.34, -0.28), (45, 0.12, 0.42, -0.02, -0.32), (90, 0.12, 0.33, 0.20, -0.32), (150, 0.13, 0.14, 0.36, -0.24), (205, 0.15, 0.00, 0.33, -0.20), (240, 0.17, -0.04, 0.26, -0.20)])


def tall(p, a, side=0.0, dz=0.0, dr=0.0, **kw):
    """ฟันแนวตั้ง: มุมใบในระนาบหน้า-หลังของโลก (0 หน้า 90 ฟ้า 180 หลัง)  side = เอนไปขวา  ด้ามผ่านข้างขวาลำตัว"""
    a1 = math.radians(a)
    r = [np.interp(a, TALL[:, 0], TALL[:, k]) for k in (1, 2, 3, 4)]
    kw.setdefault("gs", r[3])
    return grip(p, (r[0] + dr, r[1], r[2] + dz), (side, math.cos(a1), math.sin(a1)), **kw)


def tip(p):
    """ความสูงปลายใบจากพื้น"""
    pc, D = frames(p)["chest"]
    o = pc + D @ ((P["upperarm.L"] + P["upperarm.R"]) / 2 - P["chest"]) + D @ A._rfu(p["rh"]) * SC
    return float(o[2] + A._n(D @ A._rfu(p["rw"]))[2] * (TIP - p["gr"][0]))


def rest(fn, lo, hi, z=0.015):
    """หามุมที่ปลายใบแตะพื้นพอดี: fn(มุม) -> ท่า"""
    for _ in range(18):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if tip(fn(m)) < z else (lo, m)
    return (lo + hi) / 2


def swing(fn, p, q, t0, t1, ease="io", **kw):
    """ฟันทุกเฟรมจาก t0 ถึง t1: ตัวเปลี่ยนจากท่า p ไป q  ช่องอื่น = (เริ่ม, จบ) ส่งเข้า fn"""
    n, o = round((t1 - t0) * A.FPS), []
    for i in range(1, n + 1):
        w = A.EASE[ease](i / n)
        o.append((t0 + i / A.FPS, "lin", fn(mix(p, q, w), **{k: v[0] + (v[1] - v[0]) * w for k, v in kw.items()})))
    return o


def back(p, y=-360):
    """ท่าเดิมหลังหมุนครบรอบ: เลื่อนมุมหันทั้งตัว"""
    return {**p, "hrot": (p["hrot"][0] + y, *p["hrot"][1:]), "look": (p["look"][0] + y, *p["look"][1:]), "rfr": (p["rfr"][0] + y / 2, p["rfr"][1]), "lfr": (p["lfr"][0] + y / 2, p["lfr"][1])}


BASE = at(A.merge(A.DEFAULT), look=(0, 0), hip=(0, -0.01, -0.12), hrot=(-34, 6, 0), chest=(-14, 8, 0), LF=(-0.16, 0.24, 2), RF=(0.20, -0.24, -54), re=(0.7, -0.6, -0.7), le=(-0.8, -0.3, -0.7))
G = flat(BASE, -88, -18)
RUN = flat(at(BASE, hrot=(-20, 6, 0), chest=(-30, 8, 0)), -118, -14, z=-0.26, d=0.24)


def clips(h0):
    h = Polearm(h0.rig)
    h.actions = h0.actions
    seq = lambda n, *ks: h.clip(n, [KK(t, e, base=p) for t, e, p in ks])
    HU.breathe(h, "cidle", G, 1.6, 1.2, 0.8)
    HU.stride(h, "crun", 0.54, RUN, step=0.52, lift=0.32, lean=22, bounce=0.05, sink=0.10, twist=9, width=0.09, hold=("rh", "lh"))

    # a1 กวาดขวาไปซ้าย
    a = at(G, hip=(0.05, -0.07, -0.17), hrot=(-50, 4, 0), chest=(-36, 6, 4))
    b = at(G, hip=(-0.04, 0.18, -0.23), hrot=(42, 12, 0), chest=(40, 10, -6), LF=(-0.17, 0.40, 8), RF=(0.20, -0.24, -20, 36))
    a1 = flat(at(b, chest=(48, 10, -6)), -18, 10)
    seq("a1", (0, "io", G), (0.133, "out", flat(a, -128, -14)), *swing(flat, a, b, 0.133, 0.300, a=(-128, -30), el=(-14, 6)), (0.400, "out", a1), (0.800, "io", G))
    # a2 กวาดกลับซ้ายไปขวา ก้าวขวานำ
    a = at(a1, hip=(-0.04, 0.12, -0.15), hrot=(46, 4, 0), chest=(50, 4, -6))
    b = at(G, hip=(0.04, 0.24, -0.26), hrot=(-38, 14, 0), chest=(-38, 10, 6), LF=(-0.20, -0.14, 34, 30), RF=(0.16, 0.36, -30))
    a2 = flat(at(b, chest=(-46, 10, 6)), -134, -12)
    mid = at(G, hip=(-0.03, 0.10, -0.18), hrot=(20, 8, 0), chest=(26, 8, -3), LF=(-0.17, 0.34, 6), RF=(0.20, -0.24, -34, 24))       # ท่าเริ่มกลางทาง: ต่อจาก a1 ก็ได้ จากท่าเตรียมก็ได้
    seq("a2", (0, "io", flat(mid, -28, 10)), (0.100, "out", flat(a, -12, 24)), *swing(flat, a, b, 0.100, 0.267, a=(-12, -124), el=(24, -10)), (0.367, "out", a2), (0.700, "io", G))

    # a3 หมุนตัวเก็บด้ามแล้วกวาดรอบ
    def spin(y, tw=0.0, o=(0.0, 0.0), dz=-0.20, tilt=8, r=1.0, k=1.0):
        """หมุนบนปลายเท้าซ้ายที่จุด o เท้าขวากวาดรอบ"""
        fx, ff = turn(y + 30, 0, 0.105)
        q = at(G, hip=(o[0] + 0.03, o[1] - 0.05, dz), hrot=(y, tilt, 0), chest=(tw, 8, 0), look=(y + tw * 0.5 + 24, 0), LF=(o[0] - fx, o[1] - ff, y + 30, 26), RF=(*(np.array(o) + turn(y + 20, 0.25 * r, -0.20 * r)), y - 16, 34, 0.055))
        return {**q, "pin": (0, k), "rk": (0.5, 1, 0.1), "lk": (-0.4, 1, 0)}
    a = at(G, hip=(0.02, 0.04, -0.24), hrot=(-54, 8, 0), chest=(-36, 6, 0), look=(-10, 0))
    b = at(G, hip=(-0.04, 0.18, -0.24), hrot=(402, 14, 0), chest=(40, 10, -5), look=(360, 0), LF=(-0.18, 0.38, 368), RF=(0.20, -0.24, 338, 34))
    ks, n = [], 11
    for i in range(1, n + 1):
        w = i / n
        k = 1 - A.EASE["io"](max(0, min(1, (w - 0.42) / 0.40)))                                # 1 = เก็บด้ามตั้งแนบตัว  0 = ปล่อยกวาด
        p = spin(-54 + 456 * (0.62 * w + 0.38 * A.EASE["io"](w)), -36 + 76 * (1 - k), (-0.15, 0.33), dz=-0.21, k=1 if i < 10 else 0)
        ks.append((0.133 + i / 30, "lin", flat(mix(p, b, max(0, w - 0.8) * 5), -118 + 88 * (1 - k), 4 + 58 * math.sin(math.pi / 2 * k) * min(1, w * 5), z=-0.32)))
    a3 = flat(at(b, chest=(47, 10, -5)), -18, 8)
    seq("a3", (0, "io", mix(a2, G, 0.35)), (0.133, "out", flat(a, -118, -6)), *ks, (0.600, "out", a3), (1.0, "io", back(G, 360)))

    # a4 กระโดดผ่าลง
    a = at(G, hip=(0.02, 0.02, -0.32), hrot=(-24, 20, 0), chest=(-12, 12, 0), look=(0, -6), LF=(-0.18, 0.20, 6, 8), RF=(0.20, -0.18, -40, 28))
    b = at(G, hip=(0, 0.10, 0.34), hrot=(-16, -12, 0), chest=(-8, -20, 0), look=(0, 8), LF=(-0.13, 0.02, 0, 50, 0.44), RF=(0.15, -0.14, -14, 62, 0.38))
    c = at(G, hip=(0.0, 0.10, -0.36), hrot=(-10, 34, 0), chest=(-8, 24, 0), look=(0, 0), LF=(-0.19, 0.36, 10), RF=(0.20, -0.26, -36, 34))
    slam = lambda p, side=-0.10, gr=-0.22, **kw: (lambda f: f(rest(f, -60, 10)))(lambda x: tall(p, x, side, gr=gr, **kw))
    lift = tall(at(G, hip=(0, 0.0, -0.13), hrot=(-32, 4, 0), chest=(-18, 2, 0)), 100, 0.08, dz=0.02, dr=0.13)                    # กระชากใบขึ้นข้างขวาก่อนวางกลับท่าเตรียม ด้ามไม่ผ่านขา
    c1 = slam(c)
    a4 = slam(at(c, hip=(0, 0.10, -0.39)))
    ang = lambda p: math.degrees(math.asin(A._n(frames(p)["chest"][1] @ A._rfu(p["rw"]))[2]))
    seq("a4", (0, "io", flat(mid, -22, 34)), (0.133, "out", tall(a, 100, 0.34, dz=0.02, dr=0.06)), (0.300, "out", tall(b, 192, 0.16)), (0.433, "io", tall(at(b, hip=(0, 0.12, 0.36)), 208, 0.14)),
        *swing(tall, b, c, 0.433, 0.567, "lin", a=(205, ang(c1)), side=(0.14, -0.10), gr=(0, -0.22)), (0.733, "out", a4), (0.933, "io", lift), (1.133, "io", G))

    # s1 ควงง้าวพายุ: หมุนทั้งตัวต่อเนื่อง รอบละ 0.333 วิ ใบผ่านหน้าสี่ครั้ง
    a = flat(at(G, hip=(0.04, -0.05, -0.18), hrot=(-40, 6, 0), chest=(-26, 6, 4)), -92, -10)
    end = at(G, hip=(-0.03, 0.12, -0.22), hrot=(1080 + 40, 12, 0), chest=(38, 10, -6), look=(1080, 0), LF=(-0.18, 0.36, 1088), RF=(0.20, -0.24, 1056, 34))
    ks, t0, n = [], 0.133, 38
    th = lambda t: -158 + (1080 * (t - 0.133) - 90 * 0.5 * (1 - math.exp(-(t - 0.133) / 0.045)) * 1.0)                     # มุมใบในโลก
    for i in range(1, n + 1):
        t = t0 + i / 30
        w = min(1, i / 5)
        a_, tw = -92 + 54 * w, -26 + 50 * w
        y = th(t) - a_ - tw
        p = spin(y, tw, (-0.02, 0.09), dz=-0.21, tilt=7, r=1.1)
        p = mix({**a, "pin": (0, 0), "hrot": p["hrot"], "chest": p["chest"], "head": p["head"]}, p, min(1, i / 4))
        e = max(0, (i - (n - 4)) / 4)
        ks.append((t, "lin", flat(mix(p, end, A.EASE["io"](e)), a_ + 16 * e, -10 + 12 * w + 9 * math.sin(math.radians(th(t) * 0.75)) * w * (1 - e) + 6 * e)))
    seq("s1", (0, "io", G), (0.133, "out", a), *ks, (t0 + n / 30 + 0.133, "out", flat(at(end, chest=(46, 10, -6)), -20, 10)), (1.733, "io", back(G, 1080)))

    # s2 ผ่าดิน: ลากปลายใบครูดพื้นแล้วงัดขึ้นสุดแขน
    drag = lambda p, a: (lambda f: f(rest(f, -60, 10)))(lambda x: flat(p, a, x, z=-0.36))
    a = at(G, hip=(0.07, -0.08, -0.33), hrot=(-46, 14, 0), chest=(-28, 14, 6), look=(0, -2), LF=(-0.17, 0.28, 4), RF=(0.22, -0.30, -56))
    b = at(G, hip=(0.02, 0.16, -0.36), hrot=(-44, 20, 0), chest=(-30, 14, 8), look=(0, -4), LF=(-0.18, -0.04, 22, 24), RF=(0.18, 0.38, -18))
    c = at(b, hip=(-0.02, 0.22, -0.02), hrot=(16, -6, 0), chest=(20, -14, -4), look=(0, 6), LF=(-0.18, -0.08, 26, 34), RF=(0.18, 0.38, -8))
    d1, d2 = drag(a, -96), drag(b, -104)
    e0, ks, n = math.degrees(math.asin(A._n(frames(d2)["chest"][1] @ A._rfu(d2["rw"]))[2])), [], 6
    for i in range(1, n + 1):
        w = A.EASE["io"](i / n)
        ks.append((0.367 + i / 30, "lin", flat(mix(b, c, w), -104 + 78 * w ** 0.8, e0 + (60 - e0) * max(0, (w - 0.42) / 0.58) ** 1.1, z=-0.36 + 0.10 * w)))
    up = flat(at(c, hip=(-0.02, 0.20, 0.0), chest=(26, -18, -4)), -22, 68, z=-0.24)
    seq("s2", (0, "io", G), (0.200, "out", d1), (0.367, "io", d2), *ks, (0.700, "out", up), (1.067, "io", G))

    # s3 กระโจนผ่า
    a = at(G, hip=(0.02, 0.04, -0.40), hrot=(-24, 26, 0), chest=(-14, 14, 0), look=(0, -8), LF=(-0.19, 0.22, 8, 14), RF=(0.21, -0.20, -40, 34))
    b = at(G, hip=(0, 0.08, 0.86), hrot=(-14, -8, 0), chest=(-8, -26, 0), look=(0, 12), LF=(-0.14, 0.10, 0, 40, 1.02), RF=(0.16, -0.10, -14, 64, 0.90))
    b1 = at(b, hip=(0, 0.10, 0.94), hrot=(-14, -4, 0), chest=(-8, -30, 0), look=(0, 14), LF=(-0.15, 0.12, 0, 40, 1.12), RF=(0.17, -0.08, -14, 66, 1.00))
    c = at(G, hip=(-0.02, 0.10, -0.42), hrot=(-6, 38, 0), chest=(-12, 26, 0), look=(0, 0), LF=(-0.22, -0.28, 30, 38), RF=(0.17, 0.38, -10))
    c1, c2 = slam(c, gr=-0.26), slam(at(c, hip=(-0.02, 0.10, -0.45)), gr=-0.26)
    seq("s3", (0, "io", G), (0.167, "out", tall(a, 104, 0.36, dz=0.04, dr=0.06)), (0.333, "out", tall(b, 190, 0.16)), (0.500, "io", tall(b1, 216, 0.12)),
        *swing(tall, b1, c, 0.500, 0.633, "lin", a=(212, ang(c1)), side=(0.12, -0.10), gr=(0, -0.26)), (0.900, "out", c2), (1.100, "io", lift), (1.333, "io", G))

    # s4 เลือดศึก: กระแทกปลายด้ามลงพื้นแล้วคำราม
    def plant(p, r, f, up_=0.0, lean=(0, 0), gr=0.17, gs=-0.24):
        w = A._n(np.array([lean[0], lean[1], 1.0]))
        o = np.array([r, f, up_]) + w * 0.965
        return at(p, RH=tuple(o + w * gr), RW=tuple(w), gr=(gr,), gs=(gs,))
    a = at(G, hip=(0, -0.01, 0.0), hrot=(-26, -2, 0), chest=(-16, -8, 0), look=(0, 4), LF=(-0.17, 0.20, 6, 20), RF=(0.21, -0.20, -50, 26))
    b = at(G, hip=(0, 0.02, -0.21), hrot=(-24, 10, 0), chest=(-14, 14, 0), look=(0, -8), LF=(-0.21, 0.24, 12), RF=(0.25, -0.22, -52))
    c = at(b, hip=(0, 0.03, -0.15), hrot=(-22, 0, 0), chest=(-18, -20, 0), look=(0, -30), LF=(-0.21, 0.24, 12), RF=(0.25, -0.22, -52))
    ks = [(0.500 + i / 30, "lin", plant(at(c, hip=(0.004 * (-1) ** i, 0.03, -0.15 - 0.012 * math.sin(i * 0.9)), chest=(-18 + 1.2 * (-1) ** i, -20 - 3 * math.sin(i * 0.5), 0)), 0.23, 0.31)) for i in range(1, 16)]
    seq("s4", (0, "io", G), (0.200, "out", plant(a, 0.23, 0.31, 0.26)), (0.300, "in", plant(b, 0.23, 0.31)), (0.367, "out", plant(b, 0.23, 0.31)), (0.500, "out", plant(c, 0.23, 0.31)), *ks, (1.167, "io", flat(at(G, hip=(0, 0, -0.13), chest=(-16, 2, 0)), -78, 50, z=-0.18, d=0.27, t=0.36)), (1.333, "io", G))

    # ult เดือนผ่าเมือง: ง้างค้าง 0.8 วิ แล้วฟันเสี้ยวจันทร์แนวตั้งสุดตัว
    a = at(G, hip=(0.09, -0.12, -0.22), hrot=(-46, 2, 0), chest=(-26, -8, 6), look=(0, 0), LF=(-0.20, 0.30, 4), RF=(0.25, -0.34, -60))
    a_ = at(a, hip=(0.11, -0.17, -0.30), hrot=(-50, 2, 0), chest=(-30, -12, 8))
    c = at(G, hip=(-0.02, 0.24, -0.42), hrot=(-6, 36, 0), chest=(-10, 28, 0), look=(0, 0), LF=(-0.20, 0.52, 8), RF=(0.21, -0.30, -34, 40))
    c1, c2 = slam(c, gr=-0.30), slam(at(c, hip=(-0.02, 0.24, -0.45)), gr=-0.30)
    seq("ult", (0, "io", G), (0.267, "out", flat(a, -60, 48, z=-0.20, d=0.27, t=0.38)), (0.933, "lin", flat(a_, -66, 57, z=-0.17, d=0.27, t=0.38)), (1.033, "io", tall(at(a_, hip=(0.10, -0.12, -0.26)), 158, 0.36)),
        *swing(tall, at(a_, hip=(0.10, -0.12, -0.26)), c, 1.033, 1.167, "lin", a=(158, ang(c1)), side=(0.36, -0.10), gr=(0, -0.30)), (1.533, "out", c2), (1.733, "io", lift), (1.967, "io", G))
    h.report()


META = {
    "trail": {"R": [0.50, 1.19]},
    "act": {
        "a1": dict(hits=[0.25], move=[0.8, 0.12, 0.28], cancel=0.42), "a2": dict(hits=[0.17], move=[0.9, 0.08, 0.25], cancel=0.38), "a3": dict(hits=[0.43], move=[0.9, 0.13, 0.46], cancel=0.62), "a4": dict(hits=[0.567], move=[1.8, 0.13, 0.56], cancel=0.82),
        "s1": dict(hits=[0.31, 0.64, 0.98, 1.30], cancel=1.48), "s2": dict(hits=[0.51], move=[1.0, 0.18, 0.40], cancel=0.80), "s3": dict(hits=[0.633], move=[9.0, 0.17, 0.62], cancel=0.95), "s4": dict(hits=[0.30], cancel=0.95),
        "ult": dict(hits=[1.167], move=[1.6, 1.03, 1.17], cancel=1.60),
    },
}
if __name__ == "__main__":
    kit.build("glaive", PAL, outfit, weapons, clips, META)
