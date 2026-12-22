"""ดั้งเหล็ก — แทงก์โล่ดั้งกับดาบ  เกราะแล็กเกอร์ซ้อนชั้น ไหล่ใหญ่ห้าเกล็ด กระโปรงเกล็ดบาน ผ้าหน้ายาวถึงเข่า คอตั้งสูง ลายประจำอาชีพ = เชิงเทินกำแพง"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import A, BONES, HU, P, S, body, pelvis, trouser, tw  # noqa: E402
from boxer import F, SC, Fighter, at, cast, crease, deg, limb, mix, sheet, wrap  # noqa: E402,F401
import kit  # noqa: E402

KK = A.K
PAL = {9: "#2c2a35", 10: "#5f4433", 11: "#2b2228", 12: "#c8b48a", 16: "#3b3540", 17: "#7d2f33", 18: "#8a6c38", 19: "#4b5162", 20: "#7f8699", 21: "#d2a24c", 22: "#2c2532", 23: "#e2e9f4"}
ZB = 0.985                                   # แนวเข็มขัด


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def drape(t, th, follow=1.0, swing=1.0):
    """น้ำหนักกระดูกของชายที่ห้อยจากเอว (สูตรเดียวกับ rig.skirt)  t 0..1 จากเอวถึงชาย  swing = ช่วงหลังแกว่งด้วยกระดูก coat มากแค่ไหน"""
    t, th = np.broadcast_arrays(np.asarray(t, float), np.asarray(th, float))
    c, s = deg(th)
    rest = ss(0.02, 0.42, t)
    bs, u, L = ss(0.05, 0.75, s) * swing, ss(0.40, 0.85, t), ss(-0.28, 0.28, c)
    leg, sd = np.where(s < 0, 0.80, 0.62) * follow, rest * (1 - bs)
    w = {"coat1": rest * bs * (1 - u) + sd * (1 - leg) * 0.5, "coat2": rest * bs * u, "thigh.L": sd * leg * L, "thigh.R": sd * leg * (1 - L), "hips": 1 - rest + sd * (1 - leg) * 0.5}
    q = np.stack([v.reshape(-1) for v in w.values()])
    q[q.argmin(0), np.arange(q.shape[1])] = 0                                                # ไม่เกินสี่กระดูกต่อจุด
    return {k: v.astype(F) for k, v in zip(w, q / q.sum(0))}


def flare(t, th):
    """ระยะบานของกระโปรงเกล็ดจากลำตัว  หน้าแบนกว่าข้างและหลัง"""
    return 0.036 + np.asarray(t, float) ** 1.1 * (0.138 - 0.062 * np.clip(-np.sin(np.radians(th)), 0, 1))


def cuirass(m, tor):
    """เกราะอกเปลือกเดียว: แถบเอวซ้อนสามชั้น + แผ่นอกสันกลาง"""
    th = np.linspace(0, 360, 23)[:-1]
    fr = lambda t, w=24.0: np.exp(-((t - 270) / w) ** 2)
    keel = 0.013 * fr(th, 17) + 0.009 * np.exp(-((th - 90) / 15.0) ** 2)
    v = lambda z, k=0.016: (lambda t: z - k * fr(t, 30) - k * 0.6 * np.exp(-((t - 90) / 30.0) ** 2))
    rows, gr, sl = [], [], []
    for k in range(3):
        z = ZB + 0.010 + 0.052 * k
        rows += [(v(z), 0), (v(z + 0.011), 0), (v(z + 0.058), 0)]
        gr += [0.047 - 0.003 * k + keel * 0.5, 0.047 - 0.003 * k + keel * 0.5, 0.031 - 0.002 * k + keel * 0.5]
        sl += [21, 22, 11]
    rows += [(v(1.150), 0), (v(1.164), 0), (v(1.205, 0.008), 0), (1.262, 0), (1.300, 18), (1.304, 38), (1.304, 54), (1.304, 63)]
    gr += [0.046 + keel, 0.047 + keel, 0.040 + keel, 0.034 + keel * 0.8, 0.031 + keel * 0.5, 0.028, 0.026, 0.022]
    sl += [21, 22, 22, 22, 22, 22, 21]
    G, W = wrap(tor, rows, th, gr)
    m.add(sheet(G, 22, 0, closed=True, W=W, fs=lambda i, j: sl[i], angle=38))
    return G, W


GATE = [(-0.078, -0.042, 0.022, 0.056, 21), (-0.020, 0.020, 0.022, 0.074, 21), (0.042, 0.078, 0.022, 0.056, 21), (-0.078, -0.026, 0.000, 0.022, 21), (-0.026, 0.026, 0.000, 0.022, 21), (0.026, 0.078, 0.000, 0.022, 21),
        (-0.066, -0.026, -0.062, -0.009, 21), (0.026, 0.066, -0.062, -0.009, 21), (-0.015, 0.015, -0.062, -0.009, 24)]


def rampart(m, surf, z0, k=1.0):
    """ลายประจำอาชีพ (คิดเอง): เชิงเทินใบเหลี่ยมสามใบเหนือช่องประตูแสง   surf(x, z) -> (จุดบนผิว, น้ำหนักกระดูก)"""
    for x0, x1, a, b, slot in GATE:
        x, z = np.array([x0, x0, x1, x1]) * k, z0 + np.array([b, a, b, a]) * k
        V, W = surf(x, z)
        m.add(sheet(V.reshape(2, 2, 3), slot, 0, ctr=V.mean(0) * np.array([1, 0, 1], F), W=W))


def on_torso(sc, face, grow):
    def f(x, z):
        V = cast(sc, np.stack([x, x * 0, z], 1), np.array([[0, face, 0]], F), grow)
        return V, sc.weights(V)
    return f


def on_panel(G, W, wd, z0, z1, off=0.005):
    n = G.shape[0]
    U, T_ = PU, PT(n)

    def f(x, z):
        t = (z0 - z) / (z0 - z1)
        r = np.interp(t, T_, np.arange(n))
        q = np.interp(x / ((wd[0] + (wd[1] - wd[0]) * t) / 2), U, np.arange(7))
        i, j = np.minimum(r.astype(int), n - 2), np.minimum(q.astype(int), 5)
        u, v = r - i, q - j

        def lp(Q):
            a, b = (u[:, None], v[:, None]) if Q.ndim == 3 else (u, v)
            return (Q[i, j] * (1 - b) + Q[i, j + 1] * b) * (1 - a) + (Q[i + 1, j] * (1 - b) + Q[i + 1, j + 1] * b) * a
        V = lp(G)
        return V + np.array([0, off, 0.0]) * np.sign(V[:, 1:2]), {k: lp(w.reshape(n, 7)).astype(F) for k, w in W.items()}
    return f


def collar(m, bt):
    """คอตั้งสูงด้านหลัง ลาดต่ำเปิดหน้ากว้าง ไม่บังคาง"""
    k = 1.0 if bt == "a" else 0.94
    th = np.linspace(-40, 220, 15)
    c, s = deg(th)
    b = np.clip((s + 0.64) / 1.64, 0, 1)
    top = 1.428 + 0.078 * b ** 0.85
    lay = lambda r, q, y, z: np.stack([c * r * k, s * q * k + y, z], 1)
    G = np.stack([lay(0.082, 0.077, 0.005, th * 0 + 1.366), lay(0.092, 0.086, 0.007, 1.366 + (top - 1.366) * 0.55), lay(0.113, 0.097, 0.011, top - 0.013), lay(0.118, 0.100, 0.012, top)])
    m.add(sheet(G, 5, 0.008, 7, 21, ctr=(0, 0, 1.40), W={"chest": np.ones(60, F)}, fs=lambda i, j: 21 if i == 2 or j in (0, 13) else 5))


def pauldron(m, bt):
    """เกราะไหล่ห้าเกล็ดซ้อน บานออกเป็นชั้นหลังคา มีสันแหลมชี้ขึ้น"""
    a = P["upperarm.L"] * np.array([1 if bt == "a" else 0.95, 1, 1])
    g = 1.0 if bt == "a" else 0.93
    d = S.norm(P["forearm.L"] - P["upperarm.L"])
    R = S.basis_from_dir(d, (0, -1, 0))
    th = np.linspace(-106, 106, 9)
    c, s = deg(th)
    lam = [([(-0.098, 0.034, 0.046), (-0.062, 0.086, 0.092), (-0.012, 0.122, 0.119), (0.034, 0.146, 0.131), (0.056, 0.157, 0.135), (0.071, 0.166, 0.138)], 0.22)]
    for k in range(4):
        z = 0.036 + 0.044 * k
        h, w = 0.124 + 0.004 * k - 0.005 * max(0, k - 1), 0.116 - 0.003 * k
        lam.append(([(z, h - 0.004, w), (z + 0.034, h + 0.012, w + 0.007), (z + 0.052, h + 0.021, w + 0.012), (z + 0.066, h + 0.027, w + 0.015)], (0.50, 0.70, 0.86, 1.0)[k]))
    for k, (rows, wu) in enumerate(lam):
        n = len(rows)
        G = np.stack([a + np.stack([c * h * g, s * w * g, z + 0.026 * np.clip(c, 0, 1) ** 2 * (i / (n - 1))], 1) @ R.T for i, (z, h, w) in enumerate(rows)])
        C = np.stack([a + d * r[0] for r in rows])
        W = {"upperarm.L": np.full(n * 9, wu, F), "shoulder.L": np.full(n * 9, 1 - wu, F)}
        m.add(sheet(G, 20, 0.009, 11, 21, ctr=C, W=W, fs=lambda i, j, n=n: 21 if i == n - 2 else 20, angle=40), mir=True)
        for j in (1.0, 2.5, 4.0, 5.5, 7.0):                                                 # เชือกร้อยเกล็ด
            m.add(crease(G, W, [(n - 3.0 if k == 0 else 0.55, j), (n - 2.0, j)], (0.013, 0.013), 7, C, 0.0030, 3), mir=True)
    fin = S.slab([(0.072, -0.074), (0.110, -0.034), (0.136, 0.010), (0.156, 0.050), (0.232, 0.070), (0.194, 0.020), (0.154, -0.030), (0.108, -0.076)], 0.026, 21, "xz", 0.005)
    fin.v *= np.array([g, 1, 1], F)
    m.add(fin.xform(R, a), bone={"shoulder.L": 0.78, "upperarm.L": 0.22}, mir=True)


def scales(m, bt):
    """กระโปรงเกล็ด: ห้าแถวเหลื่อมกัน เกล็ดละแปดเหลี่ยมมีสันกลาง"""
    V, f, sl, W = [], [], [], {}
    n, a0 = 16, 297.0
    step = (360 - 2 * (a0 - 270)) / n
    for r in range(5):
        za, zb = ZB - 0.004 - 0.073 * r, ZB - 0.108 - 0.074 * r
        ta, tb = (ZB - za) / 0.40, (ZB - zb) / 0.40
        for k in range(n + r % 2):
            q = a0 + (k + (0 if r % 2 else 0.5)) * step
            e, o = step * 0.53, len(V)

            def pt(u, w, lift, dz=0.0):
                z = za + (zb - za) * w + dz
                rx, ry = tw(bt, max(z, 0.85))
                x = q + u * e
                g = float(flare(ta + (tb - ta) * w, x)) + 0.012 * w + lift
                c, s = deg(x)
                return c * (rx + g), s * (ry + g) + 0.002, z
            V += [pt(-0.92, 0, 0), pt(0, 0, 0.004), pt(0.92, 0, 0), pt(-1, 0.66, 0.001), pt(0, 0.80, 0.010), pt(1, 0.66, 0.001), pt(-1, 0.80, 0.002), pt(0, 1.0, 0.009, -0.006), pt(1, 0.80, 0.002), pt(0, 0.55, -0.012)]
            i = lambda *t: tuple(o + j for j in t)
            f += [i(0, 3, 4, 1), i(1, 4, 5, 2), i(3, 6, 7, 4), i(4, 7, 8, 5), i(3, 0, 9), i(6, 3, 9), i(7, 6, 9), i(8, 7, 9), i(5, 8, 9), i(2, 5, 9)]
            b = 20 if r % 2 == 0 else 22
            sl += [b, b, 21, 21] + [11] * 6
            for name, w in drape((ta + tb) / 2, q, 0.92, 0.42).items():
                W.setdefault(name, []).extend([float(w[0])] * 10)
    m.add(S.Chunk(np.array(V, F), f, 20, None, 34, None, {k: np.array(w, F) for k, w in W.items()}, sl))


PU = np.array([-1, -0.84, -0.45, 0, 0.45, 0.84, 1.0])
PT = lambda rows: np.concatenate([np.linspace(0, 0.955, rows - 1), [1.0]])


def panel(bt, back, z0, z1, wd, g0, g1, rows, tip, slot, lining, border, fold=0.006):
    """ผ้าหน้า/ผ้าหลัง: ผืนยาวขอบกุ๊น ปลายแหลม   wd = ความกว้าง (บน, ล่าง) เมตร"""
    U, T_ = PU, PT(rows)
    G, TT, TH = [], [], []
    for t in T_:
        z = z0 + (z1 - z0) * t - tip * (1 - np.abs(U)) * t ** 3
        x = U * (wd[0] + (wd[1] - wd[0]) * t) / 2
        rx, ry = tw(bt, max(z0 + (z1 - z0) * t, 0.85))
        g = g0 + (g1 - g0) * t ** 1.1 + fold * np.cos(U * 3 * math.pi) * t
        y = np.sqrt(np.clip(1 - (x / (rx + g)) ** 2, 0.05, 1)) * (ry + g) * (1 if back else -1)
        G.append(np.stack([x, y + 0.002, z], 1))
        TT.append(np.full(7, t))
        TH.append(np.degrees(np.arctan2(y, x)) % 360)
    n = len(T_)
    W = drape(np.stack(TT), np.stack(TH), 0.95)
    G = np.stack(G)
    m = sheet(G, slot, 0.008, lining, border, W=W, fs=lambda i, j: border if j in (0, 5) or i == n - 2 else slot)
    return m, G, W


def legs(m, bt):
    m.add(pelvis(bt, 9, 0.010))
    m.add(trouser([0.094, 0.092, 0.088, 0.060], 0.0, 0.70, 6, 11), mir=True)
    front = lambda x: max(0.0, math.sin(math.radians(x)))
    m.add(limb("shin.L", [(0.130, 0.083), (0.160, 0.084), (0.45, 0.071), (0.78, 0.055), (0.85, 0.060), (0.905, 0.064)], 0, 360, 12, 22, 0, lambda x, i: -0.030 * front(x) ** 4 * (1 if i < 2 else 0), fs=lambda i, j: 21 if i in (0, 4) else 22, angle=38), mir=True)
    m.add(limb("shin.L", [(0.16, 0.086, 0.100), (0.19, 0.087, 0.101), (0.45, 0.074, 0.086), (0.76, 0.058, 0.068), (0.80, 0.057, 0.066)], 60, 120, 2, 20, 0.008, lambda x, i: (-0.026 if i < 2 else 0) * front(x) ** 8 + (0.03 if i > 2 else 0) * front(x) ** 8, lining=11, edge=21, fs=lambda i, j: 21 if i in (0, 3) else 20, angle=30), mir=True)
    m.add(limb("shin.L", [(-0.17, 0.070, 0.078), (-0.06, 0.080, 0.098), (0.10, 0.084, 0.106), (0.145, 0.086, 0.106)], 28, 152, 4, 22, 0.010, lambda x, i: (-0.030 if i == 0 else (0.030 if i > 1 else 0)) * front(x) ** 6, lining=11, edge=21, fs=lambda i, j: 21 if i == 2 else 22, angle=36), mir=True)
    ft, sh = P["foot.L"], P["shin.L"]
    for side, sd in ((1, ".L"), (-1, ".R")):
        s = S.Sculpt(11, voxel=0.0125, adapt=0.35)
        q = np.array([side, 1, 1.0])
        s.add(S.cone(ft * q, (ft + (sh - ft) * 0.22) * q, 0.045, 0.052), 0.02, "shin" + sd)
        s.add(S.ell((ft + (0.002, 0.016, -0.040)) * q, (0.045, 0.053, 0.050)), 0.02, "foot" + sd)
        s.add(S.ell((ft + (0.006, -0.078, -0.050)) * q, (0.052, 0.104, 0.040)), 0.03, "foot" + sd)
        s.cut(S.halfspace((0, 0, 0.002), (0, 0, 1), 3.0), 0.004)
        m.sculpt(s, tris=250, field=False)
    x = np.linspace(-14, 194, 7)
    c, s = deg(x)
    G, C = [], []
    for y, z, r, h in ((-0.018, -0.030, 0.050, 0.060), (-0.056, -0.038, 0.058, 0.054), (-0.056, -0.040, 0.053, 0.046), (-0.100, -0.046, 0.057, 0.045), (-0.100, -0.048, 0.053, 0.038), (-0.150, -0.053, 0.050, 0.034), (-0.178, -0.058, 0.034, 0.024)):
        o = ft + np.array([0.005, y, z])
        G.append(o + np.stack([c * r, 0 * c - 0.016 * np.clip(s, 0, 1) ** 2, s * h], 1))
        C.append(o)
    m.add(sheet(np.stack(G), 22, 0, ctr=np.stack(C), W={"foot.L": np.ones(49, F)}, fs=lambda i, j: 21 if i in (1, 3) else 22), mir=True)


def arms(m, bt):
    g = 1.0 if bt == "a" else 0.90
    m.sculpt(body(bt, 9, {"arms", "neck"}, voxel=0.0125), tris=620, field=False)
    m.sculpt(body(bt, 11, {"hands"}, voxel=0.0115, hand=1.16 if bt == "a" else 1.04), tris=300, field=False)
    m.add(limb("upperarm.L", [(0.62, 0.050 * g), (0.76, 0.066 * g), (0.96, 0.066 * g), (1.10, 0.046 * g)], 0, 360, 10, 5, 0, lambda x, i: 0.006 * math.sin(math.radians(3 * x))), mir=True)
    out = lambda x: max(0.0, math.cos(math.radians(x + 35)))
    m.add(limb("forearm.L", [(0.07, 0.071 * g), (0.105, 0.072 * g), (0.42, 0.057 * g), (0.76, 0.046 * g), (0.84, 0.053 * g), (0.90, 0.055 * g)], 0, 360, 11, 22, 0, lambda x, i: -0.030 * out(x) ** 3 * (1 if i < 2 else 0), fs=lambda i, j: 21 if i in (0, 4) else 22, angle=38), mir=True)
    m.add(limb("forearm.L", [(0.13, 0.077 * g), (0.16, 0.077 * g), (0.45, 0.064 * g), (0.76, 0.052 * g), (0.80, 0.051 * g)], -78, 8, 2, 20, 0.008, lambda x, i: (-0.024 if i < 2 else 0.018 * (i > 2)) * out(x) ** 8, lining=11, edge=21, fs=lambda i, j: 21 if i in (0, 3) else 20, angle=30), mir=True)
    m.add(limb("forearm.L", [(0.24, 0.0765 * g), (0.70, 0.0585 * g)], -38, -32, 1, 24, 0), mir=True)
    m.add(limb("hand.L", [(0.02, 0.040 * g), (0.42, 0.052 * g), (0.98, 0.050 * g)], -66, 66, 3, 22, 0.008, lining=11, edge=21, angle=30), mir=True)


def outfit(m, bt):
    a = bt == "a"
    tor = body(bt, 0, {"torso", "neck"}, voxel=0.0125)
    m.field.append(tor)
    m.field.append(S.Sculpt().add(S.ell((0, -0.02, 1.560), (0.085, 0.10, 0.100)), 0.01))        # เงาใต้คาง
    arms(m, bt)
    G, W = cuirass(m, tor)
    collar(m, bt)
    k = 1.0 if a else 0.88
    rampart(m, on_torso(tor, 1, 0.0535), 1.236, k * 1.10)                                    # กลางหลังกับกลางอก
    rampart(m, on_torso(tor, -1, 0.0560), 1.222, k * 0.72)
    pauldron(m, bt)
    legs(m, bt)
    # ผ้าซับใต้เกล็ด + เกล็ด + ผ้าหน้าผ้าหลัง
    th = np.linspace(0, 360, 17)[:-1]
    c, s = deg(th)
    Tt = np.array([0, 0.3, 0.62, 0.98])
    G = []
    for t in Tt:
        rx, ry = tw(bt, max(ZB - 0.40 * t, 0.85))
        q = flare(t, th) - 0.016
        G.append(np.stack([c * (rx + q), s * (ry + q) + 0.002, th * 0 + ZB - 0.40 * t], 1))
    m.add(sheet(np.stack(G), 6, 0, closed=True, W=drape(np.repeat(Tt, 16), np.tile(th, 4), 0.92, 0.42)))
    scales(m, bt)
    wd, zf = (0.186, 0.225), ZB + 0.010
    pf, G, W = panel(bt, False, zf, 0.440, wd, 0.062, 0.112, 9, 0.052, 5, 8, 21)
    m.add(pf)
    rampart(m, on_panel(G, W, wd, zf, 0.440), 0.655, 0.86)
    pb, G, W = panel(bt, True, zf, 0.550, (0.215, 0.285), 0.058, 0.202, 7, 0.050, 5, 8, 21)
    m.add(pb)
    m.add(crease(G, W, [(0.6, 3), (4.6, 3)], (0.012, 0.012), 7, None, 0.0045, 5))
    # เข็มขัดกว้าง หัวเข็มขัดเชิงเทิน
    th = np.linspace(0, 360, 21)[:-1]
    G, W = wrap(tor, [(ZB - 0.030, 0), (ZB - 0.022, 0), (ZB + 0.016, 0), (ZB + 0.024, 0), (ZB + 0.026, 0)], th, [0.058, 0.063, 0.063, 0.058, 0.046])
    m.add(sheet(G, 10, 0, closed=True, W=W, fs=lambda i, j: 21 if i in (0, 2, 3) else 10))
    for y in (-tw(bt, ZB)[1] - 0.070, tw(bt, ZB)[1] + 0.072):
        q = 1 if y < 0 else 0.86
        o = [(-0.062, -0.034), (0.062, -0.034), (0.066, 0.034), (0.044, 0.034), (0.044, 0.018), (0.020, 0.018), (0.020, 0.044), (-0.020, 0.044), (-0.020, 0.018), (-0.044, 0.018), (-0.044, 0.034), (-0.066, 0.034)]
        m.add(S.slab([(x * q, z * q) for x, z in o], 0.018, 21, "xz", 0.004, (0, y, ZB - 0.004)), bone="hips")
        m.add(S.slab([(-0.013, 0), (0, -0.018), (0.013, 0), (0, 0.018)], 0.026, 24, "xz", 0.003, (0, y, ZB - 0.010)), bone="hips")


def shield(m):
    """โล่ดั้ง: ยาวแคบโค้งสองทาง ช่องฉลุก้างปลาแสงลอด ขอบเรือง สันกลางเหล็ก ปลายล่างหุ้มเหล็กไว้ตอกพื้น"""
    put = lambda ch: m.add(HU.hold(ch, BONES, ".L"), bone="grip.L")
    U = np.array([-1, -0.94, -0.79, -0.69, -0.30, -0.14, 0.14, 0.30, 0.69, 0.79, 0.94, 1])
    Z = np.concatenate([[-0.505, -0.450], np.stack([np.arange(8) * 0.104 - 0.392, np.arange(8) * 0.104 - 0.346], 1).reshape(-1), [0.440, 0.500]])
    H = np.interp(Z, [-0.505, -0.45, -0.30, -0.10, 0.15, 0.36, 0.44, 0.50], [0.060, 0.112, 0.152, 0.181, 0.200, 0.200, 0.190, 0.165])
    up = np.interp(Z, [-0.505, -0.45, -0.392, -0.34, 0.44, 0.50], [-0.062, -0.010, 0.050, 0.086, 0.086, 0.110])
    rel = 0.012 * (np.abs(U) == 0.14) + 0.009 * (np.abs(U) == 0.79) + 0.006 * (np.abs(U) == 0.94)
    srf = lambda x, z: -0.082 + 0.95 * x * x + 0.11 * z * z
    G = []
    for z, h, k in zip(Z, H, up):
        x = U * h
        zz = z + k * (1 - np.abs(U))
        G.append(np.stack([x, srf(x, zz) - rel, zz], 1))
    G = np.stack(G)
    nr = len(Z) - 2
    hole = lambda i, j: j in (3, 7) and i % 2 == 0 and 1 < i < nr
    fs = lambda i, j: 24 if j in (0, 10) else (21 if j in (1, 9) or i in (0, nr) else (20 if j == 5 else 22))
    bk = lambda i, j: 24 if j in (0, 10) else (18 if j in (1, 9) or i in (0, nr) else (10 if j == 5 else 11))
    put(sheet(G, 22, 0.016, bk, 24, ctr=(0, 9.0, 0), fs=fs, skip=hole, angle=30))
    for a, b in ((-0.74, -0.25), (0.25, 0.74)):                                               # แผ่นแสงกลางเนื้อโล่
        g = []
        for z in np.linspace(-0.400, 0.400, 5):
            x = np.array([a, b]) * float(np.interp(z, Z, H))
            q = z + 0.086 * (1 - np.abs(np.array([a, b])))
            g.append(np.stack([x, srf(x, q) + 0.007, q], 1))
        put(sheet(np.stack(g), 24, 0.002, 24, 24, ctr=(0, 9.0, 0)))
    put(S.slab([(0, 0.205), (0.052, 0.045), (0, -0.115), (-0.052, 0.045)], 0.022, 21, "xz", 0.008, (0, -0.098, 0)))    # หัวสิ่วกลางโล่
    put(S.slab([(0, 0.120), (0.022, 0.045), (0, -0.030), (-0.022, 0.045)], 0.034, 24, "xz", 0.005, (0, -0.098, 0)))
    put(S.slab([(0, -0.605), (0.042, -0.535), (0.034, -0.470), (0, -0.440), (-0.034, -0.470), (-0.042, -0.535)], 0.040, 20, "xz", 0.010, (0, srf(0, 0.53) + 0.004, 0)))
    put(S.pipe([(0, -0.006, -0.086), (0, 0, -0.070), (0, 0, 0.070), (0, -0.006, 0.086)], (0.016, 0.0145, 0.0145, 0.016), 11, 7, 6))
    for z in (-0.100, 0.100):
        put(S.slab([(-0.045, -0.018), (0.045, -0.018), (0.030, 0.018), (-0.030, 0.018)], 0.066, 20, "xz", 0.004, (0, -0.036, z)))
    for z in (-0.235, 0.255):
        w = float(np.interp(z, Z, H)) * 0.80
        x = np.array([-w, -w * 0.4, w * 0.4, w])
        zz = z + 0.052 * (1 - np.abs(x) / w * 0.8)
        put(sheet(np.stack([np.stack([x, srf(x, zz) + 0.026, zz + q], 1) for q in (-0.017, 0.017)]), 10, 0.016, 10, 18, ctr=(0, -9.0, 0)))


def sword(m):
    """ดาบใบกว้าง: สันขนานผายออกที่ปลาย ร่องแล็กเกอร์กลางใบมีเส้นแสง โกร่งทรงคานประตู"""
    put = lambda ch: m.add(HU.hold(ch, BONES, ".R"), bone="grip.R")
    o = [(0.032, 0.085), (0.029, 0.150), (0.036, 0.320), (0.045, 0.540), (0.054, 0.660), (0.046, 0.728), (-0.014, 0.862), (-0.052, 0.730), (-0.060, 0.640), (-0.050, 0.480), (-0.040, 0.300), (-0.033, 0.150), (-0.038, 0.085)]
    put(S.slab(o, 0.020, 20, "yz", 0.015, edge=23))
    put(S.slab([(-0.017, 0.125), (0.015, 0.125), (0.019, 0.400), (0.021, 0.590), (-0.004, 0.660), (-0.027, 0.590), (-0.022, 0.400)], 0.0235, 22, "yz", 0.003))
    put(S.slab([(-0.006, 0.150), (0.004, 0.150), (0.005, 0.400), (0.004, 0.560), (-0.003, 0.610), (-0.010, 0.560), (-0.008, 0.400)], 0.0275, 24, "yz", 0.002))
    put(S.slab([(-0.040, 0.050), (0.040, 0.050), (0.074, 0.062), (0.108, 0.098), (0.066, 0.086), (0.034, 0.108), (-0.034, 0.108), (-0.066, 0.086), (-0.108, 0.098), (-0.074, 0.062)], 0.036, 21, "yz", 0.007))
    put(S.lathe([(0.0145, -0.090), (0.0170, -0.045), (0.0150, 0.0), (0.0175, 0.052)], 11, 7))
    for z in (-0.062, -0.030, 0.034):
        put(S.lathe([(0.0165, -0.007), (0.0195, 0), (0.0165, 0.007)], 7, 7, (0, 0, z)))
    put(S.lathe([(0.008, -0.132), (0.024, -0.116), (0.024, -0.100), (0.015, -0.088)], 21, 7))
    for y, l in ((0.012, 0.150), (-0.010, 0.115)):
        put(S.strand([(0, y, -0.122), (0.006, y * 3, -0.165), (-0.004, y * 5, -0.130 - l)], 0.030, 0.007, 7, side=(0.3, 1, 0), n=4, taper=(0.5, 1, 0.8)))


def weapons(m):
    shield(m)
    sword(m)


# ---------------------------------------------------------------- ท่าทาง
def sh(r, f, u, face=(0, 1, 0), up=(0, 0, 1)):
    """โล่: จุดจับ (ขวา, หน้า, สูง) หน้าโล่หันทาง face แกนยาวชี้ up"""
    n = np.asarray(face, float) / np.linalg.norm(face)
    return dict(LH=tuple(np.array([r, f, u]) - n * 0.055), LA=tuple(n), LW=up)


G = at(A.merge(A.DEFAULT), look=(0, 0), hip=(0, -0.02, -0.105), hrot=(-30, 6, 0), chest=(-8, 6, 0), LF=(-0.17, 0.20, 2), RF=(0.20, -0.22, -52),
       **sh(-0.40, 0.34, 0.93, (-0.42, 0.9, 0.02), (0.02, 0.05, 1)), LE=(-1, -0.3, -0.4), RH=(0.40, 0.02, 0.98), RW=(0.42, 0.42, 0.80), RA=(0.25, 0.80, -0.45), RE=(1, -0.6, -0.2))


def clips(h0):
    h = Fighter(h0.rig)
    h.actions = h0.actions
    seq = lambda n, *ks: h.clip(n, [KK(t, e, base=p) for t, e, p in ks])
    HU.breathe(h, "cidle", G, 2.2, 1.2, 0.6)
    HU.stride(h, "crun", 0.60, A.merge(G, hrot=(0, 0, 0), chest=(0, 6, 0)), step=0.50, lift=0.30, lean=18, bounce=0.05, sink=0.12, twist=8, width=0.10, hold=("rh", "lh"))
    for n in ("a1", "a2", "a3", "a4", "s1", "s2", "s3", "s4", "ult"):
        seq(n, (0, "io", G), (0.4, "io", G))


META = {"trail": {"R": [0.12, 0.86]}, "act": {n: dict(hits=[0.1]) for n in ("a1", "a2", "a3", "a4", "s1", "s2", "s3", "s4", "ult")}}
if __name__ == "__main__":
    kit.build("guardian", PAL, outfit, weapons, clips, META)
