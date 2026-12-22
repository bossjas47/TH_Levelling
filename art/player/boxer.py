"""หมัดเชือก — นักมวยคาดเชือก  แขนเปลือยพันเชือกถึงศอก เสื้อกั๊กสั้นเปิดอก ผ้าคาดเอวชายยาว กางเกงโจงพองเก็บใต้เข่า สนับแข้งแล็กเกอร์"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import A, BONES, HU, P, S, T, body, skirt  # noqa: E402
import kit  # noqa: E402

KK = A.K
F = np.float32
PAL = {9: "#33303c", 10: "#5d4031", 11: "#2a2129", 12: "#cdb68a", 16: "#6f5838", 17: "#8f3230", 18: "#a3885c", 20: "#8a2c30", 21: "#cf9f48", 22: "#1d1922", 23: "#e6d3a4"}


# ---------------------------------------------------------------- ตัวช่วยตัดเย็บ
def sheet(G, slot, thick=0.007, lining=None, edge=None, closed=False, ctr=None, W=None, fs=None, angle=55.0, shade=None, skip=None):
    """ผ้าหรือแผ่นสองหน้าจากตารางจุด G[แถว][คอลัมน์]  ctr = แกนกลางที่หน้าผ้าหันหนี (จุดเดียวหรือต่อแถว)
    fs(แถว, คอลัมน์) = ช่องสีรายช่อง (lining ใส่เป็นฟังก์ชันได้เช่นกัน)  skip(แถว, คอลัมน์) = เจาะช่องนั้นเป็นรู ขอบรูได้ความหนาเอง"""
    G = np.asarray(G, F)
    r, c = G.shape[:2]
    V = G.reshape(-1, 3)
    cells = [(i, j) for i in range(r - 1) for j in range(c if closed else c - 1) if not (skip and skip(i, j))]
    f = [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i, j in cells]
    N = S._vnormals(V, f)
    q = V * np.array([0, 0, 1], F) if ctr is None else np.asarray(ctr, F)
    if q.ndim == 2 and len(q) == r and ctr is not None:
        q = np.repeat(q, c, 0)
    if float((N * (V - q)).sum()) < 0:
        f, N = [t[::-1] for t in f], -N
    sl = [fs(i, j) if fs else slot for i, j in cells]
    col = None if shade is None else np.repeat(np.asarray(shade, F).reshape(-1, 1), 3, 1)
    if thick <= 0:
        return S.Chunk(V, f, slot, None, angle, col, W, sl)
    n = len(V)
    seen = {(t[k], t[(k + 1) % 4]) for t in f for k in range(4)}
    rim = [(b, a, a + n, b + n) for a, b in sorted(seen) if (b, a) not in seen]
    back = [tuple(k + n for k in t[::-1]) for t in f]
    sl += [lining(i, j) for i, j in cells] if callable(lining) else [slot if lining is None else lining] * len(back)
    sl += [slot if edge is None else edge] * len(rim)
    return S.Chunk(np.concatenate([V, V - N * thick]), f + back + rim, slot, None, angle, None if col is None else np.concatenate([col, col]), None if W is None else {k: np.concatenate([w, w]) for k, w in W.items()}, sl)


def cast(sc, O, D, grow=0.0, far=0.36):
    """ยิงรังสีจากนอกเข้าแกนตัว หาจุดบนผิวก้อน sc ที่พองออก grow"""
    O, D = np.broadcast_arrays(np.asarray(O, F), np.asarray(D, F))
    D = S.norm(D)
    X = O + D * F(far)
    for _ in range(44):
        X = X - D * ((sc.dist(X) - grow) * F(0.88))[..., None]
    return X


def deg(a):
    return np.cos(np.radians(a)), np.sin(np.radians(a))


def wrap(sc, rows, th, grow, **kw):
    """ผ้าแนบลำตัวตามผิวจริงของทรงร่าง  rows = [(สูง z หรือ z(มุม), เงย° หรือ เงย(มุม))]  th = มุมต่อแถว (0 ซ้าย 90 หลัง 270 หน้า)"""
    G = []
    for i, (z, el) in enumerate(rows):
        t = np.asarray(th[i] if isinstance(th, list) else th, float)
        c, s = deg(t)
        ce, se = deg(el(t) if callable(el) else el)
        zz = z(t) if callable(z) else np.full(len(t), z)
        G.append(cast(sc, np.stack([t * 0, t * 0 + 0.004, zz], -1), np.stack([c * ce, s * ce, t * 0 + se], -1), grow[i]))
    G = np.stack(G)
    return G, sc.weights(G.reshape(-1, 3))


def decal(sc, pts, w, slot, grow, face=1, n=12):
    """เส้นลายแนบผิว (หน้าเดียว ไม่มีเส้นขอบ)  pts = จุด (x, z)  face 1 = ด้านหลัง -1 = ด้านหน้า"""
    p = S.catmull(np.asarray(pts, F), n)
    d = S.norm(np.gradient(p, axis=0))
    ww = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w)[:, None] * 0.5
    nn = np.stack([-d[:, 1], d[:, 0]], 1)
    q = np.stack([p + nn * ww, p - nn * ww], 1).reshape(-1, 2)
    X = cast(sc, np.stack([q[:, 0], q[:, 0] * 0, q[:, 1]], 1), np.array([[0, face, 0]], F), grow)
    return sheet(X.reshape(n, 2, 3), slot, 0, ctr=(0, -face * 9.0, 1.2), W=sc.weights(X))


def ribbon(pts, w, slot, out=(0, 1, 0.1), side=(1, 0, 0), n=10, bones=("hips",), cup=0.10, thick=0.007, lining=None, edge=None, fs=None, cut=0.0):
    """แถบผ้าห้อย  w = ความกว้างไล่จากโคนไปปลาย  side = ทิศกว้าง (ค่าเดียวหรือไล่)  cut = ชายเฉียง/แฉก (ม.)"""
    C = S.catmull(pts, n)
    d = S.norm(np.gradient(C, axis=0))
    sd = S.catmull(side, n) if np.ndim(side) == 2 else np.repeat(np.asarray(side, F)[None], n, 0)
    sd = S.norm(sd - d * (sd * d).sum(1, keepdims=True))
    nr = S.norm(np.cross(sd, d))
    nr = nr * np.sign((nr * np.asarray(out, F)).sum(1, keepdims=True) + 1e-6)
    ww = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w)[:, None]
    U = (-1.0, 0.0, 1.0)
    G = np.stack([C + sd * ww * u / 2 + nr * ww * cup * (1 - u * u) for u in U], 1).astype(F)
    if cut:
        G[-1] += d[-1] * np.array([[cut * (abs(u) - 0.5) if cut > 0 else cut * u] for u in U], F)
    t = np.repeat(np.linspace(0, 1, n), 3)
    return sheet(G, slot, thick, lining, edge, ctr=C - nr, W=S._chain_weights(t, list(bones)), fs=fs)


def limb(bone, rows, a0, a1, seg, slot, thick=0.007, lift=None, **kw):
    """เกราะ/ผ้ารอบท่อนกระดูก  rows = [(สัดส่วน t, รัศมี, รัศมีหน้าหลัง)]  มุม 0 = ด้านนอก/ซ้าย 90 = หน้า  lift(มุม, แถว) = เลื่อนตามแกนไปทางปลาย (ม.)"""
    a, b = P[bone], T[bone]
    R = S.basis_from_dir(b - a, (0, -1, 0))
    full = abs(a1 - a0) >= 359.9
    th = np.linspace(a0, a1, seg + 1)[: seg if full else None]
    c, s = deg(th)
    G, C = [], []
    for i, g in enumerate(rows):
        o = a + (b - a) * g[0]
        ry = g[2] if len(g) > 2 else g[1]
        z = np.array([lift(x, i) for x in th]) if lift else th * 0
        G.append(o + np.stack([c * g[1], s * ry, z], 1) @ R.T)
        C.append(o)
    n = len(rows) * len(th)
    return sheet(np.stack(G), slot, thick, closed=full, ctr=np.stack(C), W={bone: np.ones(n, F)}, **kw)


def crease(G, W, path, w, slot, ctr=None, off=0.0035, n=7):
    """รอยพับ/เส้นลายบนผิวตารางผ้า G  path = [(แถว, คอลัมน์)] ทศนิยมได้  w = ความกว้างไล่ (ม.)"""
    r, c = G.shape[:2]
    p = S.catmull(np.asarray(path, F), n)

    def lerp(Q, a, b):
        a, b = np.clip(a, 0, r - 1.001), b % c
        i, j = np.floor(a).astype(int), np.floor(b).astype(int)
        u, v = (a - i), (b - j)
        k = (j + 1) % c
        if Q.ndim == 3:
            u, v = u[:, None], v[:, None]
        return (Q[i, j] * (1 - v) + Q[i, k] * v) * (1 - u) + (Q[i + 1, j] * (1 - v) + Q[i + 1, k] * v) * u
    X = lerp(G, p[:, 0], p[:, 1])
    nr = S.norm(np.cross(lerp(G, p[:, 0] + 0.2, p[:, 1]) - lerp(G, p[:, 0] - 0.2, p[:, 1]), lerp(G, p[:, 0], p[:, 1] + 0.2) - lerp(G, p[:, 0], p[:, 1] - 0.2)))
    q = X * np.array([0, 0, 1], F) if ctr is None else lerp(np.repeat(np.asarray(ctr, F)[:, None], c, 1), p[:, 0], p[:, 1])
    nr = nr * np.sign((nr * (X - q)).sum(1, keepdims=True))
    sd = S.norm(np.cross(nr, np.gradient(X, axis=0)))
    ww = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w)[:, None] / 2
    V = np.stack([X + sd * ww + nr * off, X - sd * ww + nr * off], 1)
    wt = {k: np.repeat(lerp(np.asarray(a).reshape(r, c), p[:, 0], p[:, 1]), 2).astype(F) for k, a in W.items()}
    return sheet(V, slot, 0, ctr=q, W=wt)


# ---------------------------------------------------------------- เรือนร่าง
def torso(bt):
    """ลำตัวนักสู้: ไหล่ ปีกหลัง บ่า (ใช้ทั้งเป็นเนื้อและเป็นหุ่นวัดตัวเสื้อ)"""
    s = body(bt, 0, {"torso", "neck"}, voxel=0.0115)
    g = 1.0 if bt == "a" else 0.80
    s.add(S.ell((0.092 * (0.6 + 0.4 * g), 0.028, 1.258), (0.056 * g, 0.066 * g, 0.092)), 0.05, "chest", mir=True)
    s.add(S.cone((0.030, 0.018, 1.402), (0.122, 0.010, 1.372), 0.027 * g, 0.024 * g), 0.035, "chest", mir=True)
    return s


def flesh(bt):
    s = torso(bt)
    g = 1.0 if bt == "a" else 0.80
    if bt == "a":
        for z in (1.062, 1.108, 1.154):                                                    # หน้าท้อง
            y = float(cast(s, (0.027, 0, z), (0, -1, 0))[1])
            s.add(S.ell((0.0275, y + 0.012, z), (0.024, 0.018, 0.0215)), 0.010, "spine", mir=True)
    u, f, w = P["upperarm.L"], P["forearm.L"], P["hand.L"]
    d, e = S.norm(f - u), S.norm(w - f)
    s.add(S.ell(u + (0.012, 0, -0.004), (0.064 * g, 0.063 * g, 0.064 * g)), 0.024, "upperarm.L", mir=True)
    s.add(S.cone(u, f, 0.047 * g, 0.038 * g), 0.03, "upperarm.L", mir=True)
    s.add(S.cone(u + d * 0.095 + (0, -0.017, 0), u + d * 0.160 + (0, -0.015, 0), 0.042 * g, 0.037 * g), 0.014, "upperarm.L", mir=True)
    s.add(S.cone(u + d * 0.080 + (0, 0.021, 0), u + d * 0.150 + (0, 0.017, 0), 0.040 * g, 0.032 * g), 0.014, "upperarm.L", mir=True)
    s.add(S.cone(f, f + e * 0.10, 0.037 * g, 0.038 * g), 0.015, "forearm.L", mir=True)
    s.cut(S.halfspace(f + e * 0.055, -e), 0.004, mir=True)
    s.cut(S.halfspace((0, 0, 1.0), (0, 0, 1)), 0.004)
    return s


def trousers(m, bt):
    """กางเกงโจงพอง: ก้อนสะโพกเป้าต่ำ + ขาพองเก็บใต้เข่า + ชายกระเบนหลัง"""
    w = 1.0 if bt == "a" else 0.90
    rg = [(1.045, 0.122 * w, 0.097 * w), (0.990, 0.152 * w, 0.120 * w), (0.925, 0.172, 0.132), (0.862, 0.178, 0.131), (0.812, 0.158, 0.112), (0.780, 0.100, 0.074)]
    th = np.linspace(0, 360, 19)[:-1]
    c, s = deg(th)
    G = np.stack([np.stack([c * rx, s * ry + 0.004, th * 0 + z], 1) for z, rx, ry in rg])
    V = G.reshape(-1, 3)
    q = np.clip((0.95 - V[:, 2]) / 0.14, 0, 1) * 0.62
    L = np.clip(0.5 + V[:, 0] / 0.12, 0, 1)
    m.add(sheet(G, 5, 0, closed=True, W={"hips": (1 - q).astype(F), "thigh.L": (q * L).astype(F), "thigh.R": (q * (1 - L)).astype(F)}))
    a, b, k = P["thigh.L"], P["shin.L"], P["foot.L"]
    th = np.linspace(0, 360, 15)[:-1]
    c, s = deg(th)
    G, C, SH, ws = [], [], [], []
    for t, r in ((0.02, 0.094), (0.11, 0.110), (0.21, 0.121), (0.31, 0.129), (0.41, 0.133), (0.50, 0.131), (0.565, 0.118), (0.615, 0.093), (0.655, 0.064)):
        o = a + (b - a) * (t * 2) if t <= 0.5 else b + (k - b) * (t * 2 - 1)
        v = math.sin(math.pi * min(1, t / 0.66)) ** 0.8
        o = o + np.array([0.022 * v, 0.004, 0])
        f = np.cos(np.radians(th * 5 + 200 * t))
        rr = r * (0.94 if bt == "b" else 1) * (1 + 0.055 * v * f)
        G.append(np.stack([o[0] + c * rr, o[1] + s * rr * 1.02, th * 0 + o[2] - 0.010 * v * f], 1))
        C.append(o)
        SH.append(1 - 0.22 * v * np.clip(-f, 0, 1))
        x = min(1, max(0, (t - 0.38) / 0.22))
        ws.append(x * x * (3 - 2 * x))
    ws = np.repeat(np.array(ws, F), len(th))
    G, C, W = np.stack(G), np.stack(C), {"thigh.L": 1 - ws, "shin.L": ws}
    m.add(sheet(G, 5, 0, closed=True, ctr=C, W=W, shade=np.stack(SH)), mir=True)
    for an, r1, r0, bow, wd in ((8, 7.6, 2.2, 0.5, 0.019), (52, 7.5, 4.0, -0.3, 0.014), (96, 7.6, 1.4, 0.5, 0.020), (138, 7.5, 3.6, 0.3, 0.013), (250, 7.6, 2.8, -0.4, 0.019), (292, 7.6, 4.4, 0.3, 0.014), (330, 7.5, 1.8, 0.4, 0.016)):
        j = an / 360 * 14
        m.add(crease(G, W, [(r1, j), ((r0 + r1) / 2, j + bow), (r0, j + bow * 0.4)], (wd, wd * 0.8, 0.001), 6, C, 0.0075, 8), mir=True)
    m.add(limb("shin.L", [(0.285, 0.068), (0.300, 0.074), (0.350, 0.071), (0.368, 0.064)], 0, 360, 11, 8, 0, fs=lambda i, j: 21 if i == 2 else 8), mir=True)
    m.add(ribbon([(0, 0.040, 0.782), (0, 0.112, 0.812), (0, 0.143, 0.880), (0, 0.139, 0.960), (0, 0.118 * w, 1.040)], (0.050, 0.075, 0.066, 0.050), 6, n=6, cup=0.16, thick=0.010))


def shins(m):
    """สนับแข้งแล็กเกอร์ซ้อนสามเกล็ด ปลายบนแหลม + เท้าพันผ้า"""
    up = lambda a, i: -0.034 * math.sin(math.radians(a)) ** 6 * (1 if i < 2 else 0.4)
    m.add(limb("shin.L", [(0.215, 0.084), (0.245, 0.081), (0.46, 0.066), (0.465, 0.073), (0.68, 0.057), (0.685, 0.064), (0.90, 0.052), (0.935, 0.055)], 6, 174, 7, 22, 0.009, up, lining=11, edge=21,
               fs=lambda i, j: 21 if i in (0, 2, 4, 6) else (20 if j == 3 else 22), angle=38), mir=True)
    for t in (0.56, 0.76):
        r = 0.060 - 0.026 * (t - 0.40)
        m.add(limb("shin.L", [(t - 0.036, r), (t + 0.036, r - 0.002)], 165, 375, 7, 7, 0), mir=True)
    ft, sh = P["foot.L"], P["shin.L"]
    for side, sd in ((1, ".L"), (-1, ".R")):
        s = S.Sculpt(0, voxel=0.0125, adapt=0.35)
        q = np.array([side, 1, 1.0])
        s.add(S.ell((ft + (0.002, 0.018, -0.045)) * q, (0.034, 0.042, 0.042)), 0.02, "foot" + sd)
        s.add(S.ell((ft + (0.006, -0.075, -0.054)) * q, (0.044, 0.096, 0.031)), 0.03, "foot" + sd)
        s.add(S.cone(ft * q, (ft + (sh - ft) * 0.16) * q, 0.034, 0.040), 0.02, "foot" + sd)
        s.cut(S.halfspace((0, 0, 0.002), (0, 0, 1), 3.0), 0.004)
        m.sculpt(s, tris=210, field=False)
    m.add(limb("shin.L", [(0.85, 0.047), (0.93, 0.051), (0.935, 0.046), (1.01, 0.049)], 0, 360, 10, 12, 0, lambda a, i: 0.006 * math.sin(math.radians(a + 90 * i)), fs=lambda i, j: 18 if i == 1 else 12), mir=True)
    o = ft + (0.005, -0.046, -0.046)
    m.add(S.loft([dict(c=o + (0, 0.030, 0.012), r=(0.044, 0.044), dir=(0, -1, -0.30)), dict(c=o + (0, 0.002, 0.004), r=(0.048, 0.041), dir=(0, -1, -0.30)), dict(c=o + (0, -0.034, -0.003), r=(0.047, 0.036), dir=(0, -1, -0.12))], 12, 9, thick=0.005), bone="foot.L", mir=True)


def arms(m, bt):
    """เชือกพันแขน: ซ้อนเกลียวเฉียง ร่องใกล้หมัดเรืองแสง + ผ้ารัดต้นแขน"""
    g = 1.0 if bt == "a" else 0.86
    n, rows = 8, []
    for i in range(n):
        t = -0.02 + i / n
        r = float(np.interp(t, [0, 0.30, 0.75, 1.0], [0.050, 0.053, 0.046, 0.040])) * g
        rows += [(t, r - 0.001), (t + 0.80 / n, r + 0.0075)]
    m.add(limb("forearm.L", rows, 0, 360, 10, 12, 0, lambda a, i: 0.010 * math.cos(math.radians(a - 60)), fs=lambda i, j: 12 if i % 2 == 0 else (24 if i >= 9 else 16), angle=46), mir=True)
    u, f = P["upperarm.L"], P["forearm.L"]
    d = S.norm(f - u)
    for t in (0.50, 0.63):
        r = (0.0625 - 0.036 * (t - 0.50)) * (1.0 if bt == "a" else 0.86)
        m.add(limb("upperarm.L", [(t, r), (t + 0.05, r + 0.003), (t + 0.10, r - 0.004)], 0, 360, 11, 7, 0, lambda a, i, t=t: 0.008 * math.sin(math.radians(a + 700 * t)), fs=lambda i, j: 7 if i == 0 else 8), mir=True)
    a = u + d * 0.145 + np.array([0.034, 0.040, 0.034]) * g
    for dx, l in ((0.014, 0.110), (-0.012, 0.080)):
        m.add(S.strand([a, a + (0.030 + dx, 0.030, -0.012), a + (0.040 + dx * 2.4, 0.044, -0.026 - l)], 0.036, 0.008, 7, side=(0.7, 0.2, 0.5), n=5, bone="upperarm.L", taper=(0.5, 1, 0.8)), mir=True)


def knot(m, x, y, z):
    s = S.Sculpt(7, voxel=0.0125, adapt=0.4)
    s.add(S.ell((x, y, z), (0.030, 0.024, 0.028)), 0.008, "hips")
    s.add(S.ell((x - 0.054, y + 0.006, z + 0.018), (0.048, 0.019, 0.029), (0, 24, 0)), 0.010, "hips")
    s.add(S.ell((x + 0.054, y + 0.006, z + 0.012), (0.046, 0.019, 0.028), (0, -30, 0)), 0.010, "hips")
    m.sculpt(s, tris=170, field=False)


def lines(m, fl, bt):
    """เส้นกล้ามเนื้อแบบลายเส้นอนิเมะ"""
    g = 0.0022
    both = lambda pts, w, n=6: [m.add(decal(fl, [(x * k, z) for x, z in pts], w, 1, g, -1, n)) for k in (1, -1)]
    if bt == "a":
        m.add(decal(fl, [(0, 1.300), (0, 1.220)], (0.001, 0.0045, 0.002), 1, g, -1, 5))
        m.add(decal(fl, [(0, 1.200), (0, 1.050)], (0.002, 0.0060, 0.003), 1, g, -1, 8))
        both([(0.012, 1.212), (0.050, 1.196), (0.088, 1.212), (0.108, 1.238)], (0.002, 0.0065, 0.0055, 0.001), 9)
        both([(0.007, 1.132), (0.030, 1.129), (0.052, 1.137)], (0.0045, 0.0045, 0.001), 5)
        both([(0.007, 1.086), (0.030, 1.084), (0.050, 1.092)], (0.0045, 0.0045, 0.001), 5)
        both([(0.062, 1.170), (0.064, 1.115), (0.052, 1.060)], (0.001, 0.0050, 0.002), 7)
    else:
        m.add(decal(fl, [(0, 1.150), (0, 1.082)], (0.001, 0.0040, 0.002), 1, g, -1, 6))
        both([(0.060, 1.130), (0.056, 1.095), (0.042, 1.060)], (0.001, 0.0040, 0.001), 6)
        m.add(decal(fl, [(0, 1.072), (0, 1.060)], (0.005, 0.005), 1, g, -1, 2))
    both([(0.014, 1.350), (0.050, 1.360), (0.090, 1.366)], (0.0045, 0.0040, 0.001), 6)


def outfit(m, bt):
    a = bt == "a"
    tor, fl = torso(bt), flesh(bt)
    m.sculpt(fl, tris=2050 if a else 1750)
    m.field.append(S.Sculpt().add(S.ell((0, -0.02, 1.560), (0.085, 0.10, 0.100)), 0.01))        # เงาใต้คาง
    lines(m, fl, bt)
    m.sculpt(body(bt, 12, {"hands"}, voxel=0.0115, hand=1.30 if a else 1.18), tris=320, field=False)
    # เสื้อกั๊กสั้น
    gap = [46, 44, 40, 37, 37, 40, 46, 53, 56]
    u = np.array([0, 0.036, 0.11, *np.linspace(0.19, 0.81, 11), 0.89, 0.964, 1])
    th = [-90 + g + (360 - 2 * g) * u for g in gap]
    hem = lambda dz: (lambda t: 1.132 + dz - 0.030 * np.exp(-((t - 90) / 26.0) ** 2) - 0.030 * np.exp(-((np.abs(t - 90) - 128) / 22.0) ** 2))
    G, W = wrap(tor, [(hem(0), 0), (hem(0.020), 0), (1.180, 0), (1.225, 0), (1.275, 0), (1.300, 16), (1.300, 36), (1.300, 52), (1.300, 60)], th, [0.032, 0.026, 0.018, 0.017, 0.018, 0.019, 0.017, 0.016, 0.018])
    W2 = fl.weights(G.reshape(-1, 3))                                                        # ขอบวงแขนขยับตามเนื้อไหล่ ผิวจึงไม่โผล่ทะลุเสื้อ
    W = {k: 0.35 * W.get(k, 0) / sum(W.values()) + 0.65 * W2.get(k, 0) / sum(W2.values()) for k in {*W, *W2}}
    d = S.norm(G[-1] * np.array([1, 1, 0], F))
    G = np.concatenate([G, (G[-1] + d * 0.012 + np.array([0, 0, 0.030], F))[None]])
    W = {k: np.concatenate([w, w[-len(u):]]) for k, w in W.items()}
    nr, nc = G.shape[:2]
    m.add(sheet(G, 5, 0.008, 8, 7, W=W, fs=lambda i, j: 7 if i in (0, nr - 2) or j in (0, nc - 2) else (6 if 4 <= j <= nc - 6 and i < 6 else 5)))
    # ลายกลางหลัง: กำปั้นคาดเชือกในกรอบเพชร (ลายคิดเอง)
    zc, gw, r = 1.234, 0.0215, 0.086
    for q in range(4):
        s1, s2 = ((1, 1), (1, -1), (-1, -1), (-1, 1))[q]
        m.add(decal(tor, [(s1 * 0.006, zc + s2 * r), (s1 * r * 0.92, zc + s2 * 0.006)], (0.013, 0.013), 21, gw, n=6))
    for k in range(4):
        x = (k - 1.5) * 0.0185
        m.add(decal(tor, [(x, zc + 0.030 - 0.006 * abs(k - 1.5)), (x, zc - 0.012)], (0.0125, 0.0145), 21, gw, n=3))
    m.add(decal(tor, [(-0.032, zc - 0.022), (0.034, zc - 0.022)], (0.012, 0.012), 21, gw, n=5))
    m.add(decal(tor, [(-0.024, zc - 0.038), (0.026, zc - 0.038)], (0.010, 0.010), 24, gw, n=5))
    # ปีกไหล่แหลม
    al = np.linspace(-34, 326, 15)[:-1]                                                      # วงแขนครบรอบ
    c, s = deg(al)
    q = P["upperarm.L"] * (1 if a else 0.965)
    pk = np.clip(s, 0, 1) ** 2
    lo = np.clip(-s, 0, 1)
    v = 1 + (0.24 if a else 0.04) * (1 - pk)
    G = np.stack([np.stack([q[0] + x + k * pk + 0.004 * lo * i, c * ry * v + 0.002, q[2] + 0.004 + s * rz * v + 0.011 * pk * i], 1) for i, (x, k, ry, rz) in enumerate(((-0.066, 0.0, 0.070, 0.058), (0.000, 0.010, 0.080, 0.074), (0.034, 0.032, 0.081, 0.077), (0.045, 0.042, 0.082, 0.078)))])
    m.add(sheet(G, 5, 0.008, 8, 7, True, ctr=(q[0] - 0.02, 0, q[2]), W={"shoulder.L": np.full(56, 0.6, F), "upperarm.L": np.full(56, 0.4, F)}, fs=lambda i, j: 7 if i == 2 else 5), mir=True)
    if not a:                                                                               # ผ้ารัดอก
        zz = [1.168, 1.196, 1.198, 1.226, 1.228, 1.256, 1.258, 1.286, 1.288, 1.312]
        th = np.linspace(0, 360, 21)[:-1]
        G, W = wrap(tor, [((lambda t, z=z, k=k: z + 0.005 * np.sin(np.radians(t + 70 * (k // 2)))), 0) for k, z in enumerate(zz)], th, [0.004, 0.009] * 5)
        m.add(sheet(G, 12, 0, closed=True, W=W, fs=lambda i, j: 16 if i % 2 else 12))
    trousers(m, bt)
    # ผ้าคาดเอวพันสามรอบ คาดทับด้วยเชือกฟั่น
    th = np.linspace(0, 360, 21)[:-1]
    tl = lambda z, k: (lambda t: z + k * np.sin(np.radians(t - 20)))
    G, W = wrap(tor, [(tl(z, k), 0) for z, k in ((0.968, 0.008), (0.995, 0.010), (1.000, 0.004), (1.028, 0.002), (1.032, -0.006), (1.066, -0.008), (1.070, -0.008))], th, [0.030, 0.040, 0.028, 0.038, 0.027, 0.032, 0.012])
    m.add(sheet(G, 7, 0, closed=True, W=W, fs=lambda i, j: 8 if i in (1, 3, 5) else 7))
    t = np.linspace(-190, 170, 23)
    c, s = deg(t)
    X = cast(tor, np.stack([t * 0, t * 0, 1.014 - 0.010 * np.sin(np.radians(t + 30))], 1), np.stack([c, s, t * 0], 1), 0.037)
    rp = S.pipe(X, 0.0100, 12, 5, 23, cap=False)
    rp.fslot = [16 if (k % 5 + k // 5) % 5 == 0 else 12 for k in range(len(rp.f))]
    m.add(rp, bone="hips")
    m.add(S.pipe([X[2], X[2] + (0.014, -0.022, -0.040), X[2] + (0.004, -0.022, -0.110), X[2] + (0.010, -0.014, -0.180)], (0.009, 0.008, 0.008, 0.013), 12, 5, 7), bone={"hips": 0.6, "thigh.L": 0.4})
    # ปมหลังกับชายยาวสองเส้น
    yk = float(cast(tor, (0.020, 0, 1.03), (0, 1, 0), 0.040)[1])
    knot(m, 0.020, yk, 1.030)
    tail = ("hips", "coat1", "coat2")
    st = lambda n: (lambda i, j: 21 if i == n - 3 else (8 if i == n - 2 else 7))
    m.add(ribbon([(0.034, yk + 0.006, 1.020), (0.070, yk + 0.040, 0.880), (0.100, yk + 0.056, 0.680), (0.112, yk + 0.070, 0.480), (0.140, yk + 0.092, 0.290)], (0.050, 0.104, 0.128, 0.134, 0.142), 7, n=12, bones=tail, side=[(1, 0, 0), (1, 0.15, 0), (1, -0.15, 0), (1, 0.25, 0)], lining=8, fs=st(12), cut=0.05))
    m.add(ribbon([(0.004, yk + 0.004, 1.020), (-0.038, yk + 0.034, 0.900), (-0.070, yk + 0.046, 0.740), (-0.082, yk + 0.062, 0.580), (-0.112, yk + 0.082, 0.430)], (0.046, 0.094, 0.114, 0.120, 0.126), 7, n=10, bones=tail, side=[(1, 0, 0), (1, -0.18, 0), (1, 0.15, 0), (1, -0.2, 0)], lining=8, fs=st(10), cut=0.05))
    # ชายหน้าสั้นสองชั้น
    fl = skirt(bt, 0.985, 0.690, 7, 8, (244, 296), 0.036, 0.060, seg=4, rows=5, hem=lambda x: -0.060 * math.cos(math.radians((x - 270) * 3.4)))
    for o in (0, 30):
        fl.v[o + 20:o + 25] = fl.v[o + 20:o + 25] * 0.30 + fl.v[o + 25:o + 30] * 0.70
    fl.fslot[16:20] = [21] * 4
    m.add(fl)
    m.add(skirt(bt, 0.985, 0.770, 8, 8, (228, 262), 0.030, 0.045, seg=2, rows=4))
    shins(m)
    arms(m, bt)


def weapons(m):
    """สนับมือแล็กเกอร์สี่ข้อ แสงลอดร่อง"""
    path = [(0.044, 0.030), (0.051, 0.000), (0.049, -0.034), (0.049, -0.064), (0.026, -0.072), (0.000, -0.079), (-0.024, -0.070), (-0.038, -0.048)]
    ctr = (0.002, -0.010, 0)
    put = lambda ch: m.add(HU.hold(ch, BONES, ".L"), bone="hand.L", mir=True)
    for k in range(4):
        z, g = (k - 1.5) * 0.0245, 1.07 if k in (1, 2) else 0.98
        put(sheet([[(x * g, y * g, z - 0.0098), (x * g, y * g, z + 0.0098)] for x, y in path], 22, 0.009, 11, 21, ctr=ctr, angle=35))
    put(sheet([[(x * 0.93, y * 0.95, -0.045), (x * 0.93, y * 0.95, 0.045)] for x, y in path], 24, 0.004, 24, 24, ctr=ctr))
    th = np.linspace(0, 360, 11)[:-1]
    c, s = deg(th)
    put(sheet([np.stack([c * r, th * 0 + y, s * r * 0.98], 1) for y, r in ((0.026, 0.046), (0.032, 0.051), (0.056, 0.048), (0.062, 0.043))], 22, 0.006, 11, 21, True, ctr=[(0, y, 0) for y in (0.026, 0.032, 0.056, 0.062)], fs=lambda i, j: 22 if i == 1 else 21))
    put(S.slab([(0.026, 0), (0.0, 0.030), (-0.040, 0), (0.0, -0.030)], 0.014, 20, "yz", 0.004, (0.054, 0, 0), edge=21))
    put(S.slab([(0.012, 0), (0.0, 0.013), (-0.022, 0), (0.0, -0.013)], 0.021, 24, "yz", 0.003, (0.054, 0, 0)))


# ---------------------------------------------------------------- ท่าทาง
SC = P["neck"][2] / 1.42


def unypr(R):
    """เมทริกซ์ -> (yaw, pitch, roll) คู่กับ A.ypr"""
    return math.degrees(math.atan2(-R[0, 1], R[1, 1])), math.degrees(math.asin(max(-1.0, min(1.0, R[2, 1])))), math.degrees(math.atan2(R[2, 0], R[2, 2]))


def frames(p):
    """กรอบสะโพก อก หัว ของท่า p -> {กระดูก: (ตำแหน่งโลก, เมทริกซ์หมุน)}"""
    Dh, Q = A.ypr(*p["hrot"]), A.ypr(*[x / 2 for x in p["chest"]])
    Ds = Dh @ Q
    Dc = Ds @ Q
    ph = P["hips"] + A._rfu(p["hip"]) * SC
    pc = ph + Dh @ (P["spine"] - P["hips"]) + Ds @ (P["chest"] - P["spine"])
    Dn = Dc @ A.ypr(*[x * 0.4 for x in p["head"]])
    return {"hips": (ph, Dh), "chest": (pc, Dc), "head": (pc + Dc @ (P["neck"] - P["chest"]) + Dn @ (P["head"] - P["neck"]), Dn @ A.ypr(*[x * 0.6 for x in p["head"]]))}


def at(base, RF=None, LF=None, **kw):
    """ต่อท่าจาก base  ตัวพิมพ์ใหญ่ = พิกัดโลก (ขวา, หน้า, สูงจากพื้น): RH LH ข้อมือ  RW LW ทิศนิ้วโป้ง  RA LA ทิศสันหมัด  RE LE ทิศศอก
    RF LF = (ขวา, หน้า, หันปลายเท้า, เขย่ง, ยกจากพื้น)  เท้าที่ไม่ระบุตรึงไว้ที่เดิม    look = (หัน, ก้ม, เอียง) ของหน้าเทียบโลก"""
    up = {k: kw.pop(k) for k in list(kw) if k.isupper()}
    p = A.merge(base, **kw)
    y0, y1 = base["hrot"][0], p["hrot"][0]
    for k, v in (("rf", RF), ("lf", LF)):
        if v is None:
            p[k + "r"] = (p[k + "r"][0] + (y0 - y1) / 2, p[k + "r"][1])
        else:
            r, f, yaw, pit, u = (tuple(v) + (0, 0, 0))[:5]
            a = math.radians(abs(pit))
            p[k] = (r / SC, f / SC, (0.084 * math.cos(a) + (0.135 if pit > 0 else 0.07) * math.sin(a) + u) / SC)
            p[k + "r"] = (yaw - y1 / 2, pit)
    p["look"] = (tuple(p.get("look", (0, 0))) + (0,))[:3]
    if "head" not in kw:
        e = unypr(frames(p)["chest"][1].T @ A.ypr(*p["look"]))
        p["head"] = tuple(max(-l, min(l, x)) for x, l in zip(e, (72, 46, 34)))
    pc, D = frames(p)["chest"]
    o = pc + D @ ((P["upperarm.L"] + P["upperarm.R"]) / 2 - P["chest"])
    for k, v in up.items():
        q = D.T @ (A._rfu(v) - o) / SC if k in ("RH", "LH") else D.T @ A._rfu(v)
        p[k.lower()] = (-q[0], -q[1], q[2])
    return p


def mix(p, q, w):
    """ท่ากึ่งกลางระหว่าง p กับ q"""
    return {k: (v if v is None or p.get(k) is None else tuple(np.asarray(p[k], float) * (1 - w) + np.asarray(v, float) * w)) for k, v in q.items()}


class Fighter(A.Humanoid):
    """หุ่นท่าทางที่ชายผ้า (coat1-2) กับผม (hair1-2) สะบัดตามแรงเหวี่ยงของท่าเอง: จำลองลูกตุ้มสองท่อนทุกเฟรม"""
    CHAIN = (("hips", "coat1", "coat2", 62.0, 7.5, 0.03), ("head", "hair1", "hair2", 90.0, 9.0, 0.10))
    TOP, SIDE = (-0.10, 0.20), 1.0                                     # ปลายผ้าปลิวขึ้นได้สูงสุด (ท่อนบน ท่อนล่าง) และเหวี่ยงข้างได้แค่ไหน

    def bake(self, name, fr):
        loop = name in ("cidle", "crun")
        fr = [(dict(c), dict(fk or {})) for c, fk in fr]
        for side, k in enumerate(("rf", "lf")) if name != "crun" else ():  # เท้าที่เลื่อนไปตามพื้นต้องยกก้าว ไม่ไถล (ช่อง pin = (ขวา, ซ้าย) เท้าที่เป็นจุดหมุน ไม่ต้องยก)
            X = np.array([c[k] for c, _ in fr], float)
            v = np.linalg.norm(np.diff(X[:, :2], axis=0), axis=1)
            up = np.sqrt(np.concatenate([[0], v]) * np.concatenate([v, [0]]))
            for i, (c, _) in enumerate(fr):
                if up[i] > 0.012 and X[i, 2] < 0.20 and c.get("pin", (0, 0))[side] < 0.5:
                    c[k] = (X[i, 0], X[i, 1], X[i, 2] + min(0.055, (up[i] - 0.012) * 1.1))
        fm = [frames({**A.DEFAULT, **c}) for c, _ in fr]
        n = len(fr)
        run = [i % (n - 1) for i in range((n - 1) * 3 + 1)] if loop else [0] * 12 + list(range(n))
        for par, b1, b2, k, cd, lo in self.CHAIN:
            r1, r2 = T[b1] - P[b1], T[b2] - P[b2]
            L1, L2 = np.linalg.norm(r1), np.linalg.norm(r2)

            def goal(i):
                p, D = fm[i][par]
                Dy = A.ypr(unypr(D)[0], 0, 0)
                M_ = D * 0.45 + Dy * 0.55
                return p + D @ (P[b1] - P[par]), A._n(M_ @ r1), A._n(M_ @ r2)
            g0 = goal(run[0])
            x1 = g0[0] + g0[1] * L1
            x2 = x1 + g0[2] * L2
            v1, v2 = np.zeros(3), np.zeros(3)
            for s, i in enumerate(run):
                g1 = goal(i)
                for q in range(1, 7):
                    w, h = q / 6, 1 / (A.FPS * 6)
                    J, d1, d2 = (g0[j] * (1 - w) + g1[j] * w for j in range(3))
                    v1 = v1 + (k * (J + A._n(d1) * L1 - x1) - cd * v1) * h
                    v2 = v2 + (k * 0.8 * (x1 + A._n(d2) * L2 - x2) - cd * 0.8 * v2) * h
                    D = fm[i][par][1]
                    n1, n2 = x1 + v1 * h, x2 + v2 * h
                    lo_ = self.clear(fr[i][0], J, D, lo) if par == "hips" else lo
                    a = D.T @ A._n(n1 - J)
                    a[1] = max(a[1], lo_)                      # ไม่ทะลุเข้าตัว
                    a[2] = min(a[2], self.TOP[0])
                    a[0] = min(max(a[0], -self.SIDE), self.SIDE)
                    n1 = J + D @ A._n(a) * L1
                    a = D.T @ A._n(n2 - n1)
                    a[1] = max(a[1], lo_ - 0.03)
                    a[2] = min(a[2], self.TOP[1])
                    a[0] = min(max(a[0], -self.SIDE), self.SIDE)
                    n2 = n1 + D @ A._n(a) * L2
                    n2[2] = max(n2[2], 0.05)
                    v1, v2, x1, x2 = (n1 - x1) / h, (n2 - x2) / h, n1, n2
                    m = max(np.linalg.norm(v1), np.linalg.norm(v2))
                    if m > 8:
                        v1, v2 = v1 * 8 / m, v2 * 8 / m
                g0 = g1
                if s >= len(run) - n:
                    D1 = A._align(A._n(D @ r1), A._n(x1 - g1[0])) @ D
                    D2 = A._align(A._n(D1 @ r2), A._n(x2 - x1)) @ D1
                    e = fr[i][1]
                    e["@" + b1], e["@" + b2] = unypr(D.T @ D1), unypr(D1.T @ D2)
        if loop:
            fr[-1] = fr[0]
        return self.write(name, fr)

    def write(self, name, fr):
        return super().bake(name, fr)

    def clear(self, c, J, D, lo):
        """ชายผ้าต้องเอนหลังอย่างน้อยเท่าไรในท่านี้ (คลาสที่ชายยาวใช้หลบขาที่เตะไปข้างหลัง)"""
        return lo


# ท่าเตรียม: การ์ดสูง ศอกกาง เท้าซ้ายนำ ส้นหลังเขย่ง
G = at(A.merge(A.DEFAULT), look=(0, -2), hip=(0, -0.01, -0.105), hrot=(-26, 8, 0), chest=(-8, 10, 0), LF=(-0.125, 0.20, 8), RF=(0.165, -0.21, -40, 16),
       RH=(0.215, 0.15, 1.335), LH=(-0.195, 0.31, 1.345), RW=(-0.55, -0.75, 0.30), LW=(0.55, -0.75, 0.30), RE=(1, 0.10, -0.50), LE=(-1, 0.25, -0.45))
JAB = dict(LW=(1, 0.05, 0.12), LE=(-1, 0.1, -0.35))
CROSS = dict(RW=(-1, 0.05, 0.12), RE=(1, 0.1, -0.35))
GR = dict(RH=(0.15, 0.17, 1.34), RW=(-0.55, -0.75, 0.30), RE=(1, 0.15, -0.8))
GL = dict(LH=(-0.15, 0.20, 1.34), LW=(0.55, -0.75, 0.30), LE=(-1, 0.25, -0.8))
FOLD_L = dict(lh=(-0.03, 0.15, -0.02), le=(-1, 0.6, 0.30), lw=(0.5, -0.6, 0.6))
FOLD_R = dict(rh=(0.03, 0.15, -0.02), re=(1, 0.6, 0.30), rw=(-0.5, -0.6, 0.6))


def clips(h0):
    h = Fighter(h0.rig)
    h.actions = h0.actions
    seq = lambda n, *ks: h.clip(n, [KK(t, e, base=p) for t, e, p in ks])

    def idle(p):                                                      # เต้นฟุตเวิร์กเบา ๆ สองจังหวะต่อรอบ
        a = 2 * math.pi * p
        s, c, s2, c2 = math.sin(a), math.cos(a), math.sin(2 * a), math.cos(2 * a)
        u = 0.5 + 0.5 * c2
        q = at(G, hip=(0.012 * s, -0.01 + 0.014 * c, -0.095 - 0.026 * u), hrot=(-26 + 1.5 * s, 8, 0), chest=(-8 + 3 * s, 9 + 2 * u, 0), LF=(-0.125, 0.20, 8, 5 * (1 - u)), RF=(0.165, -0.21, -40, 16 + 7 * (1 - u)))
        for k, x in (("rh", 1), ("lh", -1)):
            v = q[k]
            q[k] = (v[0] + 0.005 * s2, v[1] + 0.016 * c * x, v[2] + 0.012 * math.sin(2 * a + 0.7))
        return q
    h.func("cidle", 1.6, idle)
    HU.stride(h, "crun", 0.52, A.merge(G, hrot=(0, 0, 0), chest=(0, 6, 0), rw=(-0.2, 0.3, 1), lw=(0.2, 0.3, 1)), step=0.54, lift=0.36, lean=24, bounce=0.05, sink=0.12, armswing=0.30, twist=20, width=0.085)

    # a1 หมัดตรงซ้าย
    a = at(G, hip=(0.01, -0.05, -0.125), hrot=(-12, 6, 0), chest=(12, 8, 0), LH=(-0.13, 0.10, 1.35))
    b = at(G, hip=(-0.01, 0.13, -0.15), hrot=(-48, 10, 0), chest=(-34, 12, 0), LF=(-0.11, 0.35, 0), RF=(0.17, -0.22, -52, 36), LH=(-0.02, 0.86, 1.36), **JAB, **GR)
    a1 = at(b, hip=(-0.01, 0.12, -0.14), chest=(-37, 11, 0), LH=(-0.03, 0.80, 1.36))
    seq("a1", (0, "io", G), (0.067, "out", a), (0.133, "out3", b), (0.233, "out", a1), (0.40, "io", G))
    # a2 หมัดตรงขวา บิดสะโพกสุด
    a = at(G, hip=(0.02, 0.03, -0.14), hrot=(-46, 8, 0), chest=(-26, 10, 0), RH=(0.26, 0.04, 1.33), **GL)
    b = at(G, hip=(0.01, 0.22, -0.18), hrot=(40, 16, 0), chest=(36, 14, 0), LF=(-0.13, 0.34, 14), RF=(0.17, -0.21, -4, 48), RH=(0.02, 0.98, 1.31), **CROSS, **GL)
    a2 = at(b, hip=(0.01, 0.21, -0.17), chest=(40, 13, 0), RH=(0.0, 0.92, 1.31))
    seq("a2", (0, "io", mix(a1, G, 0.4)), (0.067, "out", a), (0.133, "out3", b), (0.250, "out", a2), (0.433, "io", G))
    # a3 ศอกตัดซ้าย
    a = at(G, hip=(-0.02, 0.06, -0.12), hrot=(26, 2, 0), chest=(34, 2, -8), LF=(-0.13, 0.30, 12), **FOLD_L, **GR)
    b = at(G, hip=(0.02, 0.24, -0.17), hrot=(-52, 14, 4), chest=(-50, 14, 10), LF=(-0.08, 0.40, -26), RF=(0.19, -0.20, -64, 36), **FOLD_L, RH=(0.30, 0.02, 1.22), RE=(1, -0.4, -0.3))
    a3 = at(b, hrot=(-60, 14, 4), chest=(-54, 14, 10))
    seq("a3", (0, "io", mix(a2, G, 0.35)), (0.083, "out", a), (0.167, "out3", b), (0.283, "out", a3), (0.467, "io", G))
    # a4 เตะก้านคอขวา
    up = dict(LH=(-0.10, 0.24, 1.46), LE=(-1, 0.2, -0.6), LW=(0.55, -0.75, 0.3))
    a = at(G, hip=(-0.05, 0.05, -0.10), hrot=(-30, 0, 0), chest=(-26, 4, 0), LF=(-0.10, 0.22, 30), RF=(0.20, -0.20, -30, 42), RH=(0.30, 0.10, 1.38), **GL)
    k1 = at(a, hip=(-0.07, 0.10, -0.05), hrot=(30, -4, -10), chest=(8, 4, -4), LF=(-0.10, 0.22, 62, 12), RF=(0.34, 0.16, 20, 30, 0.62), rk=(0.9, 1, 0.3), RH=(0.38, -0.02, 1.20), **up)
    b = at(k1, hip=(-0.10, 0.12, -0.015), hrot=(84, -8, -34), chest=(16, 2, -14), LF=(-0.10, 0.22, 96, 20), RF=(0.02, 0.86, 52, -40, 1.40), rk=(0.4, 1, 0.2), RH=(0.36, -0.26, 1.02), RE=(0.6, -1, 0), look=(4, 2, 0))
    a4 = at(b, hrot=(100, -6, -32), chest=(22, 4, -12), LF=(-0.10, 0.22, 108, 20), RF=(-0.24, 0.78, 66, -36, 1.34), RH=(0.30, -0.32, 0.98))
    d = at(G, hip=(-0.03, 0.06, -0.12), hrot=(24, 8, -4), chest=(16, 8, 0), LF=(-0.12, 0.21, 40), RF=(0.10, 0.10, 0, 30, 0.12), RH=(0.30, 0.02, 1.20), **GL)
    kick = {"foot.R": (0, -62, 0)}
    h.clip("a4", [KK(0, base=mix(a3, G, 0.4)), KK(0.10, "out", base=a), KK(0.183, "in", base=k1), KK(0.267, "out3", base=b, fk=kick), KK(0.40, "out", base=a4, fk=kick), KK(0.533, "io", base=d, fk={"foot.R": (0, 0, 0)}), KK(0.70, "io", base=G)])

    # s1 เข่าลอย: ย่อแล้วดีดตัวพุ่ง เข่าขวานำ
    a = at(G, hip=(0, -0.02, -0.30), hrot=(-6, 32, 0), chest=(-6, 26, 0), look=(0, -6), LF=(-0.13, 0.16, 4, 8), RF=(0.14, -0.20, -20, 30), RH=(0.34, -0.26, 0.98), LH=(-0.34, -0.22, 0.98), RW=(0.2, 0.9, -0.3), LW=(-0.2, 0.9, -0.3))
    b = at(G, hip=(0, 0.10, 0.16), hrot=(-14, 4, 0), chest=(6, 2, 0), look=(0, 0), LF=(-0.10, -0.42, 0, 62, 0.16), RF=(0.12, 0.10, 0, 40, 0.42), RH=(0.26, 0.10, 1.72), LH=(-0.20, 0.36, 1.86), RW=(-0.8, 0, 0.6), LW=(0.8, 0, 0.6))
    c = at(G, hip=(0.02, 0.20, 0.46), hrot=(-24, -16, 0), chest=(18, 10, 0), look=(0, 8), LF=(-0.12, -0.50, 0, 70, 0.52), RF=(0.10, 0.44, 0, 52, 1.08), rk=(0.0, 1, 0.9), RH=(0.36, -0.10, 1.40), RW=(0.3, 0.6, 0.7), RE=(1, -0.6, 0), LH=(-0.12, 0.42, 1.92), LW=(0.9, 0, 0.3))
    d = at(c, hip=(0.02, 0.22, 0.40), LF=(-0.12, -0.52, 0, 70, 0.50), RF=(0.10, 0.47, 0, 50, 1.02), LH=(-0.10, 0.44, 1.76), RH=(0.36, -0.16, 1.30))
    e = at(G, hip=(0, 0.06, -0.32), hrot=(-20, 26, 0), chest=(0, 20, 0), look=(0, -4), LF=(-0.15, -0.16, 10, 30), RF=(0.15, 0.24, -6), RH=(0.26, 0.24, 1.10), LH=(-0.32, 0.10, 1.02))
    seq("s1", (0, "io", G), (0.10, "out", a), (0.20, "in", b), (0.333, "out", c), (0.467, "lin", d), (0.60, "in", e), (0.70, "out", at(e, hip=(0, 0.05, -0.34))), (0.933, "io", G))

    # s2 ศอกกลับ: กระโดดหมุนขวารอบตัว ศอกขวากวาด
    turn = lambda y, r, f: (r * math.cos(math.radians(y)) - f * math.sin(math.radians(y)), r * math.sin(math.radians(y)) + f * math.cos(math.radians(y)))
    spin = lambda y, base, up=0.0, **kw: at(base, hrot=(-26 + y, *kw.pop("tilt", (8, 0))), look=(y + kw.pop("face", 0), 0), LF=(*turn(y, -0.125, 0.16), 8 + y, 12, up * 0.5), RF=(*turn(y, 0.17, -0.18), -30 + y, 24, up), **kw)
    a = at(G, hip=(-0.01, 0.0, -0.20), hrot=(4, 12, 0), chest=(30, 8, 0), look=(0, -4), RH=(0.10, 0.30, 1.22), **GL)
    k = dict(lh=(-0.30, -0.02, -0.16), le=(-1, -0.6, 0.1), lw=(-0.3, 0.8, 0.4), rh=(0.03, 0.15, -0.02), rw=(-0.5, -0.6, 0.6))
    b = spin(-120, G, 0.12, hip=(0, 0.06, -0.07), chest=(-10, 6, 0), face=60, re=(1, 0.5, 0.2), **k)
    c = spin(-222, G, 0.06, hip=(0, 0.14, -0.08), tilt=(6, 8), chest=(-26, 4, 8), face=218, re=(1, 0.35, 0.45), **k)
    d = spin(-262, G, 0, hip=(0, 0.13, -0.20), tilt=(8, 6), chest=(-34, 8, 6), face=258, re=(1, 0.2, 0.4), **k)
    seq("s2", (0, "io", G), (0.10, "out", a), (0.183, "in", b), (0.25, "lin", c), (0.35, "out", d), (0.467, "lin", at(d, hip=(0, 0.12, -0.21))), (0.733, "io", spin(-360, G)))

    # s3 ตั้งมวย: ยกเข่าไขว้แขน แล้วกระทืบ กำหมัดคู่เปิดอก
    a = at(G, hip=(-0.05, 0.02, -0.03), hrot=(-6, 0, -4), chest=(0, 14, 0), look=(0, 14), LF=(-0.09, 0.03, 8), RF=(0.15, 0.24, -6, 24, 0.44), RH=(-0.09, 0.27, 1.40), LH=(0.09, 0.31, 1.36), RW=(-0.5, -0.4, 0.8), LW=(0.5, -0.4, 0.8), RE=(1, 0.3, -0.6), LE=(-1, 0.3, -0.6))
    b = at(a, hip=(-0.05, 0.0, 0.0), chest=(0, 6, 0), look=(0, 4), LF=(-0.09, 0.03, 8, 14), RF=(0.17, 0.25, -6, 14, 0.56), RH=(-0.10, 0.24, 1.52), LH=(0.10, 0.28, 1.48))
    c = at(G, hip=(0.02, 0.02, -0.34), hrot=(0, 14, 0), chest=(0, 14, 0), look=(0, 0), LF=(-0.30, -0.02, 34), RF=(0.32, 0.06, -34), rk=(0.9, 1, 0), lk=(-0.9, 1, 0), RH=(0.40, 0.12, 0.86), LH=(-0.40, 0.12, 0.86), RW=(-0.3, 1, 0.2), LW=(0.3, 1, 0.2), RE=(1, -0.5, 0.35), LE=(-1, -0.5, 0.35))
    d = at(c, hip=(0.02, 0.0, -0.29), hrot=(0, 6, 0), chest=(0, -10, 0), look=(0, -12), RH=(0.42, 0.06, 0.98), LH=(-0.42, 0.06, 0.98))
    seq("s3", (0, "io", G), (0.167, "out", a), (0.267, "out", b), (0.333, "in", c), (0.467, "back", d), (0.533, "lin", at(d, hip=(0.02, 0.0, -0.30), RH=(0.42, 0.06, 0.965), LH=(-0.42, 0.06, 0.965))), (0.60, "lin", d), (0.667, "lin", at(d, hip=(0.02, 0.0, -0.30), RH=(0.42, 0.06, 0.965), LH=(-0.42, 0.06, 0.965))), (0.967, "io", G))

    # s4 เตะสามชั้น: ต่ำ กลาง สูง ขาขวาไม่แตะพื้นเลย
    L0 = (-0.10, 0.20)
    ga = dict(LH=(-0.13, 0.26, 1.36), LE=(-1, 0.2, -0.6), LW=(0.55, -0.75, 0.3))
    a = at(G, hip=(-0.05, 0.03, -0.12), hrot=(-24, 2, 0), chest=(-22, 6, 0), LF=(*L0, 24), RF=(0.26, -0.18, -20, 40, 0.10), RH=(0.32, 0.08, 1.30), **ga)
    b = at(a, hip=(-0.08, 0.06, -0.15), hrot=(58, 10, -10), chest=(14, 8, 0), LF=(*L0, 70, 12), RF=(-0.02, 0.80, 44, 6, 0.24), RH=(0.40, -0.16, 1.10), RE=(0.6, -1, 0), **ga)
    c = at(b, hrot=(66, 10, -10), RF=(-0.14, 0.74, 54, 6, 0.27))
    d = at(b, hip=(-0.08, 0.06, -0.08), hrot=(6, -2, -12), chest=(-22, 4, 4), LF=(*L0, 44), RF=(0.36, 0.20, 0, 30, 0.52), rk=(0.9, 1, 0.3), RH=(0.32, 0.12, 1.32), **ga)
    e = at(d, hip=(-0.10, 0.08, -0.07), hrot=(74, -2, -24), chest=(16, 4, -8), LF=(*L0, 84, 16), RF=(0.0, 0.90, 50, -12, 0.90), rk=(0.4, 1, 0.2), RH=(0.38, -0.24, 1.08), RE=(0.6, -1, 0), **ga)
    f = at(e, hrot=(82, -2, -24), RF=(-0.14, 0.86, 60, -12, 0.92))
    g = at(d, hip=(-0.07, 0.05, -0.12), hrot=(-10, 4, -6), chest=(-32, 8, 6), LF=(*L0, 40), RF=(0.34, 0.06, -10, 34, 0.62), RH=(0.30, 0.10, 1.30), **ga)
    k = at(g, hip=(-0.11, 0.14, 0.03), hrot=(92, -10, -40), chest=(20, 2, -14), LF=(*L0, 104, 34), RF=(0.0, 0.84, 56, -46, 1.56), rk=(0.4, 1, 0.2), RH=(0.30, -0.36, 1.00), RE=(0.6, -1, 0), look=(4, 0), **ga)
    l = at(k, hip=(-0.11, 0.13, 0.02), hrot=(112, -8, -38), RF=(-0.30, 0.74, 72, -42, 1.50))
    q = at(G, hip=(-0.03, 0.06, -0.14), hrot=(26, 10, -4), chest=(16, 8, 0), LF=(-0.12, 0.20, 40), RF=(0.10, 0.08, 0, 30, 0.10), RH=(0.30, 0.02, 1.16), **GL)
    h.clip("s4", [KK(0, base=G), KK(0.10, "out", base=a), KK(0.183, "out3", base=b, fk=kick), KK(0.267, "out", base=c, fk=kick), KK(0.383, "io", base=d), KK(0.467, "out3", base=e, fk=kick), KK(0.567, "out", base=f, fk=kick), KK(0.733, "io", base=g, fk={"foot.R": (0, 0, 0)}), KK(0.833, "out3", base=k, fk=kick), KK(1.0, "out", base=l, fk=kick),
                  KK(1.133, "io", base=q, fk={"foot.R": (0, 0, 0)}), KK(1.333, "io", base=G)])

    # ult ถล่มร้อยหมัด: รัวสลับ 13 ที ทุก 3 เฟรม แล้วย่อดีดอัปเปอร์คัตลอยตัว
    aim = [(0.10, 0.02), (-0.12, 0.10), (0.16, -0.16), (-0.18, -0.10), (0.02, 0.16), (-0.04, -0.20), (0.20, 0.08), (-0.20, 0.06), (0.06, -0.08), (-0.10, 0.18), (0.14, 0.14), (-0.14, -0.18), (0.0, 0.0)]
    wide = dict(LF=(-0.17, 0.34, 6), RF=(0.20, -0.26, -46, 30))
    w0 = at(G, hip=(0, 0.02, -0.20), hrot=(-34, 14, 0), chest=(-26, 14, 0), look=(0, -2), RH=(0.30, -0.06, 1.16), RW=(-0.3, 0.6, 0.6), LH=(-0.12, 0.34, 1.26), **wide)
    ks = [(0, "io", G), (0.133, "out", w0)]
    for i, (dx, dz) in enumerate(aim):
        s = 1 if i % 2 == 0 else -1                                   # 1 = หมัดขวา
        o = at(G, hip=(-0.025 * s, 0.16 + 0.004 * i, -0.20 + 0.02 * (i % 3)), hrot=(20 * s - 2, 16, 3 * s), chest=(38 * s, 14, 0), look=(0, -2 + 3 * (i % 2)), **wide)
        far, near = (0.04 * s + dx, 1.05, 1.24 + dz), (-0.21 * s, 0.10, 1.12 + 0.05 * (i % 3))
        o = at(o, **({"RH": far, "LH": near, **CROSS, "LW": (0.3, 0.6, 0.6), "LE": (-1, -0.8, -0.2)} if s > 0 else {"LH": far, "RH": near, **JAB, "RW": (-0.3, 0.6, 0.6), "RE": (1, -0.8, -0.2)}))
        ks.append((0.20 + 0.10 * i, "out" if i else "out3", o))
    a = at(G, hip=(0.03, 0.06, -0.40), hrot=(-40, 30, 0), chest=(-34, 22, 8), look=(0, -14), LF=(-0.17, 0.32, 0), RF=(0.20, -0.20, -40, 34), RH=(0.28, 0.02, 0.56), RW=(0.5, 0.6, -0.4), RE=(1, -0.8, 0), LH=(-0.10, 0.50, 0.98), LW=(0.55, -0.6, 0.3), LE=(-1, 0.2, -0.4))
    b = at(G, hip=(0, 0.14, 0.30), hrot=(26, -8, 0), chest=(34, -12, -8), look=(-6, -26), LF=(-0.10, -0.12, 6, 66, 0.28), RF=(0.12, 0.10, 0, 44, 0.56), RH=(0.06, 0.34, 2.20), RW=(1, 0.2, 0), RE=(0.4, 1, -0.4), LH=(-0.36, -0.08, 1.24), LW=(-0.2, 0.8, 0.2), LE=(-1, -0.6, 0))
    c = at(b, hip=(0, 0.14, 0.50), hrot=(58, -10, 0), chest=(40, -14, -8), look=(6, -30), LF=(-0.10, -0.20, 20, 70, 0.44), RF=(0.12, 0.14, 20, 50, 0.84), RH=(0.04, 0.26, 2.44), RW=(1, 0.2, 0), LH=(-0.36, -0.14, 1.40))
    d = at(c, hip=(0, 0.13, 0.46), hrot=(66, -8, 0), RH=(0.03, 0.24, 2.40), LF=(-0.10, -0.20, 20, 68, 0.42), RF=(0.12, 0.14, 20, 50, 0.76))
    e = at(G, hip=(0, 0.04, -0.34), hrot=(6, 26, 0), chest=(10, 18, 0), look=(0, -6), LF=(-0.16, 0.22, 10), RF=(0.17, -0.18, -36, 24), RH=(0.30, 0.18, 1.02), RW=(-0.3, 0.8, 0.4), LH=(-0.30, 0.22, 1.02))
    seq("ult", *ks, (1.533, "out", a), (1.60, "lin", at(a, hip=(0.03, 0.06, -0.42))), (1.70, "out3", b), (1.80, "out", c), (1.933, "lin", d), (2.10, "in", e), (2.167, "out", at(e, hip=(0, 0.03, -0.36))), (2.40, "io", G))


META = {
    "trail": {"R": [-0.055, 0.055], "L": [-0.055, 0.055]},
    "act": {
        "a1": dict(hits=[0.12], move=[0.5, 0.05, 0.14], cancel=0.22), "a2": dict(hits=[0.12], move=[0.6, 0.05, 0.14], cancel=0.24), "a3": dict(hits=[0.15], move=[0.5, 0.07, 0.17], cancel=0.28), "a4": dict(hits=[0.25], move=[0.6, 0.08, 0.26], cancel=0.45),
        "s1": dict(hits=[0.38], move=[6.0, 0.12, 0.42], cancel=0.66), "s2": dict(hits=[0.25], move=[1.2, 0.09, 0.27], cancel=0.48), "s3": dict(hits=[0.333], cancel=0.70), "s4": dict(hits=[0.17, 0.45, 0.82], move=[1.4, 0.06, 0.84], cancel=1.05),
        "ult": dict(hits=[round(0.20 + 0.10 * i, 2) for i in range(13)] + [1.67], move=[1.6, 0.14, 1.70], cancel=2.15),
    },
}
if __name__ == "__main__":
    kit.build("boxer", PAL, outfit, weapons, clips, META)
