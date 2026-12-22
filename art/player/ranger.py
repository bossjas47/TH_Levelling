"""พรานลม — นักธนูป่าลึก  ผ้าคลุมไหล่สั้นมีฮู้ดพาดหลัง เกราะอกหนังข้างเดียว ทูนิกยาวผ่าข้าง กระบอกลูกธนูสะโพกขวา คันธนูเขาสลัก"""
import functools
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import A, BONES, HU, P, S, T, belt, body, boots, on_limb, pelvis, ring, sleeve, sole, trouser, tw  # noqa: E402
import kit  # noqa: E402

F = np.float32
PAL = {9: "#35333a", 10: "#7a5236", 11: "#3d2a23", 12: "#b8a582", 16: "#c49a5e", 17: "#e8dfcc", 18: "#594838", 20: "#8f98a6", 21: "#c99a45", 22: "#1f1a20", 23: "#e6d2a2"}
CZ, SP, HP = P["chest"][2], P["spine"][2], P["hips"][2]


# ---------------------------------------------------------------- ตัวช่วยตัดเย็บ
def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def deg(a):
    return np.cos(np.radians(a)), np.sin(np.radians(a))


def sheet(G, slot, thick=0.007, lining=None, edge=None, closed=False, W=None, fs=None, ctr=None, angle=55.0, deep=0):
    """ผ้า/แผ่นสองหน้าจากตารางจุด G[แถว][คอลัมน์]  W = น้ำหนักต่อจุด  fs(แถว, คอลัมน์) = ช่องสีด้านนอก  ctr = จุดที่หน้าผ้าหันหนี (ไม่ใส่ = แกนตัว)
    deep = ซับในเริ่มที่แถวนี้ (แถวบนที่มองไม่เห็นด้านในไม่ต้องมี)
    สองหน้าแบ่งสามเหลี่ยมแนวเดียวกัน ผ้าบางจึงไม่ทะลุกันเอง"""
    G = np.asarray(G, F)
    r, c = G.shape[:2]
    V = G.reshape(-1, 3)
    cells = [(i, j) for i in range(r - 1) for j in range(c if closed else c - 1)]
    f = [(i * c + j, i * c + (j + 1) % c, (i + 1) * c + (j + 1) % c, (i + 1) * c + j) for i, j in cells]
    N = S._vnormals(V, f)
    q = V * np.array([0, 0, 1], F) if ctr is None else np.asarray(ctr, F)
    if float((N * (V - q)).sum()) < 0:
        f, N = [(t[0], t[3], t[2], t[1]) for t in f], -N
    sl = [fs(i, j) if fs else slot for i, j in cells]
    if thick <= 0:
        return S.Chunk(V, f, slot, None, angle, None, W, sl)
    n = len(V)
    inn = [t for t, (i, _) in zip(f, cells) if i >= deep]
    seen = {(t[k], t[(k + 1) % 4]) for t in inn for k in range(4)}
    rim = [(b, a, a + n, b + n) for a, b in sorted(seen) if (b, a) not in seen and not (deep and max(a, b) < (deep + 1) * c and abs(a - b) in (1, c - 1))]
    back = [(t[0] + n, t[3] + n, t[2] + n, t[1] + n) for t in inn]
    sl += [slot if lining is None else lining] * len(back) + [slot if edge is None else edge] * len(rim)
    return S.Chunk(np.concatenate([V, V - N * thick]), f + back + rim, slot, None, angle, None, None if W is None else {k: np.concatenate([w, w]) for k, w in W.items()}, sl)


def hug(sc, th, z, grow, cy=0.004, far=0.36):
    """จุดบนผิวก้อน sc มองจากแกนตัวออกไปทางมุม th (0 ซ้าย 90 หลัง 270 หน้า) ที่ระดับ z แล้วพองออก grow"""
    th, z, grow = np.broadcast_arrays(np.asarray(th, float), np.asarray(z, float), np.asarray(grow, float))
    c, s = deg(th)
    d = np.stack([c, s, c * 0], -1).astype(F)
    X = np.stack([c * 0, c * 0 + cy, z], -1).astype(F) + d * F(far)
    for _ in range(40):
        X = X - d * ((sc.dist(X) - grow) * F(0.9))[..., None]
    return X


def drape(bt, z0, z1, arc, ts, seg, grow=0.020, flare=0.10, hem=None, back=0.0, follow=1.0, fold=0.0):
    """ชายผ้าทิ้งตัวจากเอว -> (ตารางจุด, น้ำหนัก)  แบบเดียวกับ rig.skirt แต่กำหนดแถวเองได้ (ts = สัดส่วน 0 เอว .. 1 ชาย) ไว้เย็บแถบขอบ"""
    th = np.linspace(arc[0], arc[1], seg + 1)
    c, s = deg(th)
    G, W = [], {k: [] for k in ("hips", "coat1", "coat2", "thigh.L", "thigh.R")}
    for t in ts:
        z = z0 + (z1 + np.array([hem(a) if hem else 0.0 for a in th]) - z0) * t
        q = np.array([tw(bt, max(v, 0.85)) for v in z])
        g = grow + flare * t ** 1.15 + fold * t * np.cos(np.radians(th * 9))
        G.append(np.stack([c * (q[:, 0] + g), s * (q[:, 1] + g) + back * t * np.maximum(0, s) + 0.002, z], 1))
        hw = 1 - float(ss(0.02, 0.42, t))
        bs, u, L = ss(0.05, 0.75, s), float(ss(0.40, 0.85, t)), ss(-0.28, 0.28, c)
        leg = np.where(s < 0, 0.80, 0.62) * follow
        sd = (1 - hw) * (1 - bs)
        W["coat1"].append((1 - hw) * bs * (1 - u) + sd * (1 - leg) * 0.5)
        W["coat2"].append((1 - hw) * bs * u)
        W["thigh.L"].append(sd * leg * L)
        W["thigh.R"].append(sd * leg * (1 - L))
        W["hips"].append(hw + sd * (1 - leg) * 0.5)
    return np.stack(G), {k: np.concatenate(v).astype(F) for k, v in W.items()}


def stripes(ch, slots):
    """ระบายสี S.strand เป็นปล้อง ๆ จากโคนไปปลาย"""
    n = len(ch.f)
    k = (n - 1) // 6
    ch.fslot = [slots[min(len(slots) - 1, i // 6 * len(slots) // k)] for i in range(n - 1)] + [slots[0]]
    return ch


def feather(pts, w, slots, bones, side=(1, 0, 0), n=9):
    return stripes(S.strand(pts, w, 0.007, slots[0], side=side, n=n, bones=bones, bone=None if bones else "chest", taper=(0.10, 0.70, 1.0, 0.95, 0.70, 0.0), ridge=0.16), slots)


def wrap(bone, prof, slot, seg=10, fs=None, ry=1.0):
    """ปลอก/ผ้าพันหน้าเดียวรอบท่อนกระดูก  prof = [(สัดส่วนบนท่อน, รัศมี)]  หัวท้ายจมในแขนขา จึงไม่ต้องมีด้านใน"""
    a, b = P[bone], T[bone]
    R = S.basis_from_dir(b - a, (0, -1, 0))
    c, s = deg(np.arange(seg) * 360 / seg)
    C = np.stack([a + (b - a) * t for t, _ in prof])
    G = np.stack([o + np.stack([c * r, s * r * ry, c * 0], 1) @ R.T for o, (_, r) in zip(C, prof)])
    return sheet(G, slot, 0, closed=True, W={bone: np.ones(len(prof) * seg, F)}, ctr=np.repeat(C, seg, 0), fs=fs)


def tidy(m):
    """ปัดน้ำหนักกระดูกเป็นขั้น 1/32 เหลือไม่เกิน 4 กระดูกต่อจุด (ไฟล์เล็กลง และผ้าหลายชั้นขยับตรงกัน)"""
    for ch in m.chunks:
        if not ch.w:
            continue
        k = list(ch.w)
        W = np.stack([np.broadcast_to(ch.w[b], (len(ch.v),)) for b in k], 1).astype(float)
        if len(k) > 4:
            W[W < np.sort(W, 1)[:, -4:-3]] = 0
        W = np.round(W / W.sum(1, keepdims=True) * 32)
        W = W / W.sum(1, keepdims=True)
        ch.w = {b: W[:, i].astype(F) for i, b in enumerate(k) if W[:, i].any()}


def inlay(G, W, pts, w, slot, lift=0.004, n=8):
    """ลายปักแนบผืนผ้า  pts = จุด (คอลัมน์, แถว) บนตาราง G  w = ความกว้าง (ม.) ไล่จากต้นไปปลาย"""
    r, c = G.shape[:2]
    V = G.reshape(-1, 3).astype(F)
    N = S._vnormals(V, [(i * c + j, i * c + j + 1, i * c + c + j + 1, i * c + c + j) for i in range(r - 1) for j in range(c - 1)])
    if float((N * (V - V.mean(0) * np.array([0, 0, 1], F)))[:, :2].sum()) < 0:
        N = -N
    q = S.catmull(np.asarray(pts, F), n)
    x, y = np.clip(q[:, 0], 0, c - 1.001), np.clip(q[:, 1], 0, r - 1.001)
    i, j = y.astype(int), x.astype(int)
    u, v = y - i, x - j
    ks = [(i * c + j, (1 - u) * (1 - v)), (i * c + j + 1, (1 - u) * v), (i * c + c + j, u * (1 - v)), (i * c + c + j + 1, u * v)]
    at = lambda Q: sum(Q[k] * (t if Q.ndim == 1 else t[:, None]) for k, t in ks)
    X, nn = at(V), S.norm(at(N))
    sd = S.norm(np.cross(nn, S.norm(np.gradient(X, axis=0))))
    ww = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w)[:, None] * 0.5
    X = X + nn * lift
    return sheet(np.stack([X + sd * ww, X - sd * ww], 1), slot, 0, W={k: np.repeat(at(a), 2) for k, a in W.items()}, ctr=np.repeat(X - nn, 2, 0))


# ---------------------------------------------------------------- ชุด
def yoke(th, side, back, front, gx=1.0, gy=1.0):
    """ผืนผ้ารอบคอ-ไหล่จากเส้นโครง 3 แนว (ข้าง หลัง หน้า)  แต่ละเส้น = [(ระยะจากแกนตัว, สูงเทียบโคนอก)]"""
    c, s = deg(th)
    return np.stack([np.stack([a[0] * gx * c, np.where(s > 0, b[0], f[0]) * gy * s + 0.004, CZ + a[1] * c ** 2 + np.where(s > 0, b[1], f[1]) * s ** 2], 1) for a, b, f in zip(side, back, front)])


def stick(ch, G, W, k=4):
    """ให้ของที่ติดบนผืนผ้าขยับตามผ้าจุดที่ใกล้สุด (คัดน้ำหนักจากตาราง G)"""
    V = np.asarray(G, F).reshape(-1, 3)
    d = np.linalg.norm(ch.v[:, None] - V[None], axis=-1)
    i = np.argsort(d, 1)[:, :k]
    w = 1 / (np.take_along_axis(d, i, 1) + 1e-3) ** 2
    w = w / w.sum(1, keepdims=True)
    ch.w = {n: (a[i] * w).sum(1).astype(F) for n, a in W.items()}
    return ch


def cape(m, bt):
    """ผ้าคลุมไหล่สั้น ชายหลังแหลม ข้างขวาเปิดให้ง้างสาย ด้านข้างพาดตามต้นแขน (ถ่วงกับแขน จึงไม่ทะลุเวลาง้างธนู)"""
    side = [(0.070, 0.190), (0.120, 0.214), (0.172, 0.224), (0.231, 0.193), (0.271, 0.153), (0.305, 0.119), (0.334, 0.088), (0.343, 0.077)]
    back = [(0.068, 0.182), (0.100, 0.162), (0.126, 0.118), (0.146, 0.052), (0.160, -0.022), (0.170, -0.092), (0.179, -0.152), (0.182, -0.172)]
    front = [(0.066, 0.172), (0.098, 0.154), (0.130, 0.118), (0.147, 0.066), (0.153, 0.016), (0.156, -0.030), (0.159, -0.070), (0.160, -0.084)]
    th = np.concatenate([np.linspace(-52, 60, 8)[:-1], np.linspace(60, 120, 7)[:-1], np.linspace(120, 205, 7)])
    G = yoke(th, side, back, front, 1.0 if bt == "a" else 0.955, 1.0 if bt == "a" else 0.97)
    c, s = deg(th)
    n = len(th)
    t = np.linspace(0, 1, 8)[:, None]
    G[:, :, 2] += t ** 2 * (0.034 * np.exp(-((th - 36) / 20.0) ** 2) + 0.034 * np.exp(-((th - 144) / 20.0) ** 2) - 0.100 * np.maximum(0, 1 - np.abs(th - 90) / 46.0))
    a = ss(0.42, 0.95, np.abs(c)) * ss(0.12, 0.52, t) * 0.92
    b = ss(0.15, 0.75, s) * ss(0.35, 1.0, t) * 0.75 * (1 - a)
    u, L = ss(0.55, 1.0, t) * 0.5, c > 0
    W = {"upperarm.L": a * L, "upperarm.R": a * ~L, "scarf1": b * (1 - u), "scarf2": b * u, "chest": 1 - a - b}
    W = {k: np.broadcast_to(v, (8, n)).reshape(-1).astype(F) for k, v in W.items()}
    m.add(sheet(G, 5, 0.008, 8, 21, W=W, fs=lambda i, j: 7 if i == 5 else (21 if i == 6 else 5)))
    return G, W


def hood(m, bt, cp):
    """ฮู้ดพาดหลัง: ปากฮู้ดอ้ารอบต้นคอเห็นซับใน ก้นถุงแหลมห้อยกลางหลัง  cp = ผ้าคลุมไหล่ที่ขนนกห้อยทับ"""
    side = [(0.064, 0.196), (0.076, 0.220), (0.092, 0.244), (0.108, 0.250), (0.127, 0.226), (0.124, 0.196)]
    back = [(0.066, 0.186), (0.104, 0.166), (0.142, 0.186), (0.166, 0.214), (0.194, 0.150), (0.158, 0.010)]
    front = [(0.064, 0.170), (0.078, 0.184), (0.094, 0.204), (0.108, 0.206), (0.122, 0.176), (0.112, 0.146)]
    th = np.linspace(-58, 238, 19)
    G = yoke(th, side, back, front)
    v = np.exp(-((th - 90) / 24.0) ** 2)
    G[5, :, 2] -= 0.070 * v
    G[4, :, 1] += 0.012 * v
    G[4, :, :2] *= (1 + 0.028 * np.cos(np.radians((th - 90) * 7)))[:, None]
    sc = np.concatenate([v * k for k in (0, 0, 0.05, 0.10, 0.25, 0.40)]).astype(F)
    m.add(sheet(G, 6, 0, W={"chest": 1 - sc, "scarf1": sc}, ctr=(0, 0.02, CZ + 0.10), fs=lambda i, j: (8, 8, 7, 7, 6)[i], angle=62))
    tip = np.array([0, 0.176, CZ - 0.058])
    m.add(stick(S.lathe([(0.004, -0.018), (0.014, -0.006), (0.014, 0.006), (0.006, 0.018)], 21, 7, tip), *cp))
    for x, l, w in ((-0.030, 0.255, 0.056), (0.034, 0.195, 0.048)):
        m.add(stick(feather([tip + (x * 0.2, 0.006, -0.012), tip + (x * 0.9, 0.030, -0.40 * l), tip + (x * 1.6, 0.042, -0.75 * l), tip + (x * 1.8, 0.046, -l)], w, (18, 17, 17, 17, 18, 17, 18), ["chest"]), *cp))


def quiver(m, bt):
    """กระบอกลูกธนูสะโพกขวา ปากเอียงไปหลัง"""
    k = 1.0 if bt == "a" else 0.97
    ax = S.norm((-0.16, 0.52, 0.84))
    R = S.basis_from_dir(ax, (0, -1, 0))
    o = np.array([-0.200 * k, 0.055, 0.800])
    prof = [(0.018, -0.236), (0.041, -0.228), (0.045, -0.176), (0.041, -0.168), (0.0455, -0.046), (0.0505, -0.040), (0.0515, -0.008), (0.0475, -0.002), (0.052, 0.112), (0.058, 0.118), (0.059, 0.158), (0.049, 0.160), (0.047, 0.142), (0.002, 0.142)]
    m.add(S.lathe(prof, 10, 10, fslots=[21, 21, 21, 10, 11, 11, 11, 10, 21, 21, 21, 15, 15], power=2.4).xform(R, o), bone="hips")
    ez = S.slab([(0, 0.054), (0.012, 0.028), (0.005, 0.004), (0.011, -0.020), (0, -0.046), (-0.011, -0.020), (-0.005, 0.004), (-0.012, 0.028)], 0.010, 24, "xz", 0.002, (0, -0.0525, 0.055))
    m.add(ez.xform(S.rot_xyz((0, 0, 100))).xform(R, o), bone="hips")
    for i, (x, y, l, a) in enumerate(((0.020, 0.012, 0.215, 10), (-0.018, 0.018, 0.245, 55), (-0.024, -0.014, 0.200, 100), (0.012, -0.022, 0.235, 30), (0.000, 0.000, 0.275, 75))):
        q = np.array([x, y, 0.135])
        Q = S.basis_from_dir(S.norm((x * 1.4, y * 1.4, 0.30)))
        m.add(S.pipe([(0, 0, 0), (0, 0, l)], 0.0048, 12, 4, 2, cap=False).xform(Q, q).xform(R, o), bone="hips")
        for j in range(3):
            fin = S.slab([(0.003, l - 0.108), (0.025, l - 0.084), (0.028, l - 0.022), (0.003, l - 0.006)], 0.004, (7, 17, 7)[i % 3], "xz")
            m.add(fin.xform(S.rot_xyz((0, 0, a + j * 120))).xform(Q, q).xform(R, o), bone="hips")
    for t in (0.085, -0.10):                                                               # สายหนังโยงเข้าเข็มขัด
        a = o + ax * t + np.array([0.040 * k, -0.010, 0])
        m.add(S.strand([a, (a + (-0.128 * k, -0.02 + t * 0.5, HP + 0.02)) / 2, (-0.120 * k, 0.02 + t * 0.6, HP + 0.028)], 0.026, 0.008, 11, side=(0, 1, 0), n=4, bone="hips", taper=(1, 1)))


def guard(m, tor):
    """เกราะอกหนังข้างซ้าย (ข้างที่สายธนูดีด) + สายไขว้"""
    u = np.linspace(0, 1, 8)
    G = []
    for i in range(6):
        v = i / 5
        lo, hi = 258 + 8 * abs(2 * v - 1) ** 2 * (1 + v), 350 - 26 * v ** 2
        e = np.abs(2 * u - 1) ** 2.2
        G.append(hug(tor, lo + (hi - lo) * u, 1.166 + 0.172 * v + 0.036 * e * (1 - v) - 0.020 * e * v, 0.028 + 0.006 * np.sin(math.pi * u) * math.sin(math.pi * v)))
    G = np.stack(G)
    W = tor.weights(G.reshape(-1, 3))
    m.add(sheet(G, 10, 0.010, 11, 21, W=W, fs=lambda i, j: 11 if i in (0, 4) or j in (0, 6) else 10))
    m.add(inlay(G, W, [(1.4, 1.5), (2.8, 1.25), (4.6, 1.9), (4.8, 3.2), (3.4, 3.7), (2.5, 3.0), (3.0, 2.4)], (0.004, 0.011, 0.010, 0.004), 21, n=12))      # ลายวนลมสลักบนหนัง
    m.add(inlay(G, W, [(1.3, 2.4), (1.6, 3.2), (2.2, 3.8)], (0.003, 0.009, 0.002), 21, n=5))
    for th, z in ((np.linspace(262, 196, 8), 1.306 + 0.062 * np.linspace(0, 1, 8) ** 1.3), (np.linspace(-14, 262, 15), 1.196 + 0.020 * np.cos(np.radians(np.linspace(-14, 262, 15))))):
        q = np.stack([hug(tor, th, z + d, 0.030) for d in (0.014, -0.014)])
        m.add(sheet(q, 11, 0.006, W=tor.weights(q.reshape(-1, 3))))


def arms(m, bt):
    g = 1.0 if bt == "a" else 0.90
    m.add(sleeve([0.052 * g, 0.056 * g, 0.050 * g, 0.047 * g], 0.08, 0.66, 6, 0), mir=True)
    m.sculpt(S.Sculpt(6, voxel=0.0125, adapt=0.35).add(S.ell(P["upperarm.R"] + (0.010, 0, 0.004), (0.066 * (0.6 + 0.4 * g), 0.062 * g, 0.060 * g)), 0.02, "upperarm.R"), tris=130, field=False)
    # ปลอกแขนกันสายธนู (ซ้าย)
    m.add(wrap("forearm.L", [(q, r * g) for q, r in ((0.20, 0.040), (0.23, 0.0540), (0.33, 0.0545), (0.35, 0.0510), (0.79, 0.0430), (0.81, 0.0465), (0.93, 0.0445), (0.97, 0.018))], 10, fs=lambda i, j: 10 if i in (3, 4) else 11))
    pl = S.slab([(-0.024, 0.066), (0, 0.084), (0.024, 0.066), (0.027, 0.010), (0.018, -0.060), (0, -0.084), (-0.018, -0.060), (-0.027, 0.010)], 0.014, 22, "xz", 0.005, edge=21)
    m.add(on_limb(pl, "forearm.L", 0.55, (1, -0.15, 0.8)).xform(t=(0.0355 * g, -0.006, 0.0355 * g)), bone="forearm.L")
    gl = S.slab([(0, 0.060), (0.006, 0.030), (0.0025, 0.0), (0.006, -0.026), (0, -0.062), (-0.006, -0.026), (-0.0025, 0.0), (-0.006, 0.030)], 0.006, 24, "xz", 0.001)
    m.add(on_limb(gl, "forearm.L", 0.55, (1, -0.15, 0.8)).xform(t=(0.0405 * g, -0.0068, 0.0405 * g)), bone="forearm.L")
    # มือ: ซ้ายเปลือย ขวาสวมถุงมือสามนิ้ว
    m.sculpt(body(bt, 0, {"hands"}, voxel=0.0115, hand=1.04).add(S.ball(P["hand.L"], 0.027), 0.014, "hand.L", mir=True), tris=360, field=False)
    w = P["hand.R"]
    d = S.norm(T["hand.R"] - w)
    bk = S.norm((-0.71, 0, 0.70))
    s = S.Sculpt(10, voxel=0.0095, adapt=0.35)
    for y in (-0.027, -0.006, 0.015):
        s.add(S.cone(w + d * 0.060 + bk * 0.026 + (0, y, 0), w + d * 0.088 + bk * 0.004 + (0, y, 0), 0.0125, 0.0120), 0.004, "hand.R")
        s.add(S.cone(w + d * 0.088 + bk * 0.004 + (0, y, 0), w + d * 0.076 - bk * 0.022 + (0, y, 0), 0.0120, 0.0110), 0.004, "hand.R")
    s.add(S.cone(w + d * 0.018 + bk * 0.022 + (0, -0.006, 0), w + d * 0.055 + bk * 0.024 + (0, -0.006, 0), 0.017, 0.013), 0.012, "hand.R")
    m.sculpt(s, tris=230, field=False)
    m.add(wrap("forearm.R", [(q + 0.115 * i, r * g) for i in range(4) for q, r in ((0.36, 0.0455 - i * 0.0018), (0.445, 0.0500 - i * 0.0020))], 12))
    m.add(wrap("forearm.R", [(0.82, 0.032), (0.83, 0.0435), (0.99, 0.0415), (1.03, 0.016)], 10))


def legs(m, bt):
    m.add(pelvis(bt, 9, 0.010))
    m.add(trouser([0.090, 0.074, 0.058, 0.050], 0.0, 0.80, 9), mir=True)
    for s in (".L", ".R"):
        x = 1 if s == ".L" else -1
        m.sculpt(boots(0.390, 10, 11, (0.063, 0.049), side=s), tris=350, field=False)
        a = P["shin" + s] + (P["foot" + s] - P["shin" + s]) * 0.25
        c, q = deg(np.arange(12) * 30)                                                       # ขอบบูตพับลง ชายหยัก
        zig = np.where(np.arange(12) % 2 == 0, -0.022, 0.008)
        G = np.stack([np.stack([a[0] + c * r, a[1] + q * r * 1.04, z + zig * k], 1) for r, z, k in ((0.054, 0.396, 0), (0.068, 0.408, 0), (0.084, 0.392, 0), (0.089, 0.350, 0), (0.086, 0.306, 1), (0.060, 0.316, 1))])
        m.add(sheet(G, 16, 0, closed=True, W={"shin" + s: np.ones(72, F)}, fs=lambda i, j: 11 if i in (0, 1, 4) else 16, ctr=np.repeat(np.array([[a[0], a[1], z] for z in (0.370, 0.37, 0.37, 0.35, 0.33, 0.33)], F), 12, 0)))
        m.add(wrap("shin" + s, [(0.56, 0.050), (0.57, 0.0615), (0.645, 0.0600), (0.655, 0.0530), (0.74, 0.0515), (0.75, 0.0575), (0.825, 0.0560), (0.835, 0.046)], 11, fs=lambda i, j: 10 if i == 3 else 11))
        m.add(S.bbox((a[0] + 0.060 * x, a[1], 0.247), (0.006, 0.014, 0.017), 21, 0.003), bone="shin" + s)
    m.add(sole(11), bone="foot.L", mir=True)


def tunic(m, bt):
    """ทูนิกยาวผ่าข้าง ชายแหลม: ผืนหลังยาวถึงน่อง ผืนหน้าสั้นกว่า ปักลายขนนกลม"""
    ts = [0, 0.14, 0.30, 0.46, 0.62, 0.76, 0.875, 0.945, 1.0]
    fs = lambda i, j: 7 if i == 6 else (21 if i == 7 else 5)
    G, W = drape(bt, HP + 0.020, 0.500, (20, 160), ts, 8, 0.024, 0.090, hem=lambda a: -0.155 * (1 - abs(a - 90) / 70), back=0.045)
    m.add(sheet(G, 5, 0.008, 8, 21, W=W, fs=fs))
    m.add(inlay(G, W, [(4, 1.2), (4, 3.0), (4, 5.7)], (0.004, 0.012, 0.003), 21, n=7))
    for x in (-1, 1):
        for r, l in ((2.0, 1.15), (3.0, 1.30), (4.0, 1.15)):
            m.add(inlay(G, W, [(4 + 0.10 * x, r + 1.0), (4 + 0.62 * x * l, r + 0.62), (4 + 1.05 * x * l, r - 0.10)], (0.014, 0.020, 0.002), 7, n=5))
    G, W = drape(bt, HP + 0.020, 0.640, (216, 324), ts, 6, 0.024, 0.065, hem=lambda a: -0.120 * (1 - abs(a - 270) / 54))
    m.add(sheet(G, 5, 0.008, 8, 21, W=W, fs=fs))


def outfit(m, bt):
    tor = body(bt, 9, {"torso", "neck"}, voxel=0.0125)
    m.field.append(tor)
    # ตัวเสื้อ + คอเสื้อใน
    m.add(S.loft([ring(bt, z, g) for z, g in ((HP - 0.05, 0.016), (SP - 0.03, 0.014), (SP + 0.05, 0.014), (CZ + 0.02, 0.016), (CZ + 0.09, 0.018), (CZ + 0.145, 0.018))], 6, 18, angle=60))
    m.add(S.loft([dict(c=(0, 0.008, CZ + 0.150), r=(0.070, 0.064), bone="chest"), dict(c=(0, 0.011, CZ + 0.205), r=(0.0580, 0.0560), bone={"chest": 0.5, "neck": 0.5}), dict(c=(0, 0.013, CZ + 0.256), r=(0.0560, 0.0550), bone="neck")], 9, 14, thick=0.006, angle=60))
    guard(m, tor)
    hood(m, bt, cape(m, bt))
    arms(m, bt)
    tunic(m, bt)
    # เข็มขัดสองเส้น หัวเข็มขัดเขา กระเป๋า เขาเป่าของพราน
    m.add(belt(bt, HP + 0.034, 10, 0.040, 0.030))
    m.add(belt(bt, HP + 0.004, 11, 0.026, 0.038, (0, -10, 0)))
    fy = -tw(bt, HP + 0.034)[1]
    m.add(S.lathe([(0.012, -0.006), (0.026, -0.004), (0.026, 0.004), (0.014, 0.010)], 23, 10, (0.012, fy - 0.034, HP + 0.034), (0, -1, 0)), bone="hips")
    m.add(S.lathe([(0.0125, 0.0), (0.0125, 0.013), (0.004, 0.017)], 24, 6, (0.012, fy - 0.034, HP + 0.034), (0, -1, 0)), bone="hips")
    k = 1.0 if bt == "a" else 0.97
    m.add(S.bbox((0.160 * k, 0.010, HP - 0.022), (0.026, 0.040, 0.040), 10, 0.009), bone="hips")
    m.add(S.bbox((0.166 * k, 0.010, HP + 0.000), (0.025, 0.043, 0.017), 11, 0.006), bone="hips")
    hn = [(0.120 * k, 0.110, HP + 0.004), (0.150 * k, 0.132, HP - 0.040), (0.196 * k, 0.140, HP - 0.075), (0.250 * k, 0.134, HP - 0.072), (0.292 * k, 0.118, HP - 0.034)]
    m.add(S.pipe(hn, (0.028, 0.025, 0.019, 0.012, 0.003), 23, 7, 9), bone="hips")
    m.add(S.pipe(hn[:2], (0.0305, 0.029), 21, 7, 2), bone="hips")
    quiver(m, bt)
    legs(m, bt)
    tidy(m)


# ---------------------------------------------------------------- อาวุธ
BRACE, NOCK, TIPZ = 0.158, 0.052, 0.612                                                      # ระยะสายถึงด้าม / ความสูงที่พาดลูก / จุดผูกสาย
PULL = 0.70                                                                                  # ระยะเลื่อน prop.R ที่ลูกธนูยืดเต็มดอก


def bend(z):
    """ปลายคันโก่งตามสายที่ถูกน้าว (น้ำหนักกระดูก prop.L)"""
    return 0.10 * float(ss(0.15, 0.68, abs(z)))


def weapons(m):
    R_, g_ = HU.grip_frame(BONES, ".L")

    def put(ch, w=None):
        ch = HU.hold(ch, BONES, ".L")
        z = (ch.v - g_) @ R_[:, 2]
        w = np.array([bend(q) for q in z]) if w is None else w
        ch.w = {"grip.L": (1 - w).astype(F), "prop.L": w.astype(F)}
        m.add(ch)
    C = S.catmull([(0.000, 0.045), (-0.012, 0.100), (-0.012, 0.190), (0.010, 0.300), (0.052, 0.410), (0.106, 0.510), (0.147, 0.590), (0.143, 0.650), (0.106, 0.694)], 17)
    n = S.norm(np.gradient(C, axis=0))
    n = np.stack([-n[:, 1], n[:, 0]], 1)
    h = np.interp(np.linspace(0, 1, 17), np.linspace(0, 1, 9), [0.015, 0.020, 0.024, 0.0215, 0.018, 0.015, 0.0125, 0.010, 0.002])[:, None]
    for sg in (1, -1):
        def limb(a, b, slot, th0, th1, i0=0, i1=17, edge=None, bevel=0.004):
            """แผ่นตามแนวคัน จากระยะ a ถึง b (เทียบครึ่งความหนา)  -1 = ด้านหน้า +1 = ด้านสาย"""
            p = np.concatenate([(C + n * h * a)[i0:i1], (C + n * h * b)[i0:i1][::-1]])
            ch = S.slab(p, 1.0, slot, "yz", bevel, edge=edge)
            t = ss(0.10, 0.70, ch.v[:, 2])
            ch.v[:, 0] *= th0 + (th1 - th0) * t
            if sg < 0:
                ch = S.Chunk(ch.v * np.array([1, 1, -1], F), [tuple(reversed(q)) for q in ch.f], ch.slot, None, ch.angle, fslot=ch.fslot)
            put(ch)
        limb(1.0, -1.0, 22, 0.030, 0.014, edge=22)                                          # แกนแล็กเกอร์
        limb(-1.12, -0.45, 16, 0.036, 0.018, 1, 15)                                          # เขาทาบด้านสาย
        limb(0.25, -0.10, 24, 0.035, 0.0185, 3, 13, bevel=0.001)                             # ร่องแสง
        for z, y, r in ((0.108, -0.012, 1.0), (0.330, 0.020, 0.92), (0.585, 0.143, 0.62)):
            put(S.lathe([(0.020 * r, -0.013), (0.024 * r, -0.009), (0.024 * r, 0.009), (0.020 * r, 0.013)], 21, 8, power=2.6).xform(None, None, (0.90, 1.14, 1)).xform(S.rot_xyz((0, 0, 0)), (0, y, z * sg)))
        # เขาสลักงอกจากคัน
        for z, y, l, a in ((0.150, -0.030, 0.125, 1.0), (0.375, 0.020, 0.080, 0.8)):
            o = [(y + 0.012, z - 0.034), (y - 0.020 * a, z + 0.004), (y - 0.052 * a, z + 0.46 * l), (y - 0.056 * a, z + l), (y - 0.026 * a, z + 0.62 * l), (y + 0.010, z + 0.036)]
            put(S.slab([(p, q * sg) for p, q in o], 0.020 * a, 23, "yz", 0.006))
    # ด้าม: ช่องพาดลูกสองข้าง หนังพัน หัวเขา
    put(S.lathe([(0.0155, -0.052), (0.0185, -0.030), (0.0175, 0.0), (0.0165, 0.026)], 11, 9))
    for z in (-0.028, -0.008, 0.012):
        put(S.lathe([(0.0175, z - 0.005), (0.0200, z), (0.0175, z + 0.005)], 7, 9))
    put(S.lathe([(0.0200, 0.024), (0.0225, 0.028), (0.0220, 0.036), (0.0180, 0.038)], 21, 9))
    for x in (-1, 1):
        put(S.slab([(-0.022, 0.030), (0.016, 0.030), (0.012, 0.064), (0.010, 0.110), (-0.030, 0.110), (-0.032, 0.066)], 0.008, 16, "yz", 0.002, (0.0135 * x, 0, 0)))
    put(S.slab([(-0.030, 0.076), (-0.044, 0.088), (-0.030, 0.102), (-0.024, 0.088)], 0.020, 24, "yz", 0.004))
    # สายธนู: จุดน้าวผูก prop.L
    V, fc = [], []
    for z, w in ((-TIPZ, None), (NOCK - 0.004, 1.0), (NOCK + 0.004, 1.0), (TIPZ, None)):
        V += [(0.0042 * math.cos(a), BRACE + 0.0042 * math.sin(a), z) for a in (0.5, 2.6, 4.7)]
    for i in range(3):
        fc += [(i * 3 + j, i * 3 + (j + 1) % 3, i * 3 + 3 + (j + 1) % 3, i * 3 + 3 + j) for j in range(3)]
    put(S._orient(S.Chunk(V, fc, 24, None, 180)), np.array([bend(TIPZ)] * 3 + [1.0] * 6 + [bend(TIPZ)] * 3))
    arrow(m)


def arrow(m):
    """ลูกธนูยืดหด: ตอนพักหดเป็นแผ่นเล็กซ่อนในกำปั้นขวา  เลื่อน prop.R ไปข้างหน้า PULL เมตร = ยืดเต็มดอก (ใช้ได้กับทุกคลิป ไม่ต้องซ่อน)"""
    L = 0.70
    pc = [S.pipe([(0, 0, 0), (0, 0, L - 0.05)], 0.0052, 12, 5, 2)]
    pc.append(S.lathe([(0.004, L - 0.075), (0.010, L - 0.066), (0.0085, L - 0.050)], 21, 6))
    pc.append(S.slab([(0.0, L + 0.030), (0.015, L - 0.020), (0.0075, L - 0.054), (-0.0075, L - 0.054), (-0.015, L - 0.020)], 0.010, 24, "xz", 0.003))
    for j in range(3):
        pc.append(S.slab([(0.004, 0.018), (0.021, 0.034), (0.023, 0.088), (0.004, 0.118)], 0.004, (17, 7, 7)[j], "xz").xform(S.rot_xyz((0, 0, 90 + j * 120))))
    toY = S.rot_xyz((90, 0, 0))                                                               # +Z -> -Y (ทิศหลังมือ = ทิศยิง)
    for p in pc:
        n = np.zeros((sum(len(f) for f in p.f), 3))
        V, fcs, N, k = [], [], [], 0
        for f in p.f:                                                                        # แยกจุดต่อหน้าเพื่อคงทิศผิวจริงไว้ขณะหด
            q = p.v[list(f)]
            nn = S.norm(np.cross(q[1] - q[0], q[2] - q[0]))
            V += list(q)
            N += [nn] * len(f)
            fcs.append(tuple(range(k, k + len(f))))
            k += len(f)
        del n
        V, N = np.asarray(V, F) @ toY.T, np.asarray(N, F) @ toY.T
        y = V[:, 1].copy()
        V[:, 1] = y * 0.03 + 0.004
        w = np.clip((V[:, 1] - y) / PULL, 0, 1)
        ch = HU.hold(S.Chunk(V, fcs, p.slot, N, 180, fslot=p.fslot), BONES, ".R")
        ch.w = {"grip.R": (1 - w).astype(F), "prop.R": w.astype(F)}
        m.add(ch)


# ---------------------------------------------------------------- ท่า: เครื่องมือ
SC = P["neck"][2] / 1.42                                                                     # สเกลของตัวแก้ท่า
MID = (P["upperarm.L"] + P["upperarm.R"]) / 2
CHAINS = (("coat1", "coat2"), ("scarf1", "scarf2"), ("hair1", "hair2"))
SWING = {"coat1": 62, "coat2": 46, "scarf1": 40, "scarf2": 36, "hair1": 70, "hair2": 60}     # มุมสะบัดมากสุดจากแนวพัก (องศา) กันผ้าตลบคลุมตัว
INWARD = {"coat1": 0.45, "coat2": 0.45, "scarf1": 0.06, "scarf2": 0.45, "hair1": 0.25, "hair2": 0.30}      # แกว่งเข้าหาหลังได้มากสุด (เทียบความยาวท่อน)
W3 = ("LH", "RH")                                                                            # ช่องพิกัดโลก (ขวา หน้า บน เมตร) แปลงเป็นพิกัดอกให้อัตโนมัติ
D3 = ("LW", "LA", "RW", "RA", "LE", "RE")
rfu = A._rfu


def world(h, c, fk=None):
    """ทิศและตำแหน่งจริงของทุกกระดูกหลังจัดท่า"""
    B, loc = h.solve(c, fk)
    rg, R, X = h.rig, {}, {}
    for n in h.order:
        p, r0 = h.parent[n], rg.rest[n]
        l = np.asarray(loc.get(n, (0, 0, 0)), float)
        if p is None:
            R[n], X[n] = r0 @ B[n], rg.head(n) + r0 @ l
        else:
            q = R[p] @ rg.rest[p].T
            R[n], X[n] = q @ r0 @ B[n], X[p] + q @ (rg.head(n) - rg.head(p) + r0 @ l)
    return {n: R[n] @ rg.rest[n].T for n in R}, X


def chest(c):
    """กรอบอกของท่า -> (ทิศ, กึ่งกลางไหล่)"""
    D = A.ypr(*c["hrot"])
    hf = A.ypr(*(np.asarray(c["chest"], float) * 0.5))
    X = P["hips"] + rfu(c["hip"]) * SC + D @ (P["spine"] - P["hips"])
    D = D @ hf
    X = X + D @ (P["chest"] - P["spine"])
    D = D @ hf
    return D, X + D @ (MID - P["chest"])


def local(c, d):
    """แปลงช่องพิกัดโลกในคีย์เฟรม d เป็นช่องปกติของท่า c"""
    D, mid = chest(c)
    for k, sd in (("LD", ".L"), ("RD", ".R")):                                               # เหยียดแขน: ทิศ (ขวา หน้า บน) + สัดส่วนความยาวแขน
        if k in d:
            u = P["upperarm" + sd]
            d = {**d, k[0] + "H": rfu(mid + D @ (u - MID)) + A._n(d[k][:3]) * d[k][3] * (np.linalg.norm(P["forearm" + sd] - u) + np.linalg.norm(P["hand" + sd] - P["forearm" + sd]))}
    for k in W3:
        if k in d:
            c[k.lower()] = tuple(rfu(D.T @ (rfu(d[k]) - mid)) / SC)
    for k in D3:
        if k in d:
            c[k.lower()] = tuple(rfu(D.T @ rfu(d[k])))
    for k in ("LK", "RK"):                                                                   # ทิศเข่าในพิกัดโลก
        if k in d:
            c[k.lower()] = tuple(rfu(A.ypr(*c["hrot"]).T @ rfu(d[k])))
    return c


def foot(sd, r, f, yaw=0.0, pitch=0.0, up=0.0):
    """วางเท้า: ข้อเท้าสูงพอดีให้พื้นรองเท้าแตะพื้นทุกมุมจิก  up = ยกลอยเพิ่ม"""
    a = math.radians(abs(pitch))
    z = 0.084 * math.cos(a) + (0.168 if pitch > 0 else 0.108) * math.sin(a)
    return {sd + "f": (r, f, z / SC + up), sd + "fr": (yaw, pitch)}


def lag(h, frames, loop, stiff=(1.0, 1.0, 1.0), wind=None):
    """ชายผ้า ฮู้ด และผม เหวี่ยงตามแรงจริง (ลูกตุ้มสปริง) แล้วบันทึกเป็น fk  ชายเสื้อไม่ทะลุขาหลัง
    wind(วินาที) -> แรงลม (ขวา หน้า บน) ใช้ตอนรวมพลัง"""
    rg = h.rig
    pose = [world(h, c, fk) for c, fk in frames]
    n = len(frames)
    seq = list(range(n - 1)) * 4 if loop else [0] * 24 + list(range(n))
    out = [dict(fk) for _, fk in frames]
    sub = 5
    dt = 1.0 / A.FPS / sub
    for (b1, b2), kk in zip(CHAINS, stiff):
        par = h.parent[b1]
        st = {}
        prev = None
        for si, f in enumerate(seq):
            D, X = pose[f]
            blow = rfu(wind(f / A.FPS)) if wind else np.zeros(3)
            for u in range(sub):
                w = (u + 1) / sub
                Dp0, Xp0 = (D[par], X[par]) if prev is None else prev
                Dp = Dp0 + (D[par] - Dp0) * w
                Dp = S.norm(Dp.T).T.astype(float)
                hd = Xp0 + (X[par] - Xp0) * w + Dp @ (rg.head(b1) - rg.head(par))
                Dq = Dp
                for b, ks, g, cd in ((b1, 130.0 * kk, 11.0, 11.0), (b2, 70.0 * kk, 13.0, 8.0)):
                    r0 = rg.tail(b) - rg.head(b)
                    L = float(np.linalg.norm(r0))
                    rest = hd + Dq @ r0
                    p, v = st.get(b, (rest.copy(), np.zeros(3)))
                    v = v + ((rest - p) * ks + (0, 0, -g) + Dq @ np.array([0, 0, g]) + blow - v * cd) * dt
                    p = p + v * dt
                    if b1 == "coat1" and D["hips"][2, 2] > 0.45:                             # ดันชายเสื้อให้พ้นขา
                        bk = D["hips"] @ np.array([0, 1.0, 0])
                        bk = S.norm(np.array([bk[0], bk[1], 0]) + 1e-6)
                        need = -9.0
                        for sd in (".L", ".R"):
                            for a_, b_ in (("thigh", "shin"), ("shin", "foot")):
                                A0, A1 = X[a_ + sd], X[b_ + sd]
                                for e in (0.15, 0.4, 0.65, 0.9):
                                    q = A0 + (A1 - A0) * e
                                    if abs(q[2] - p[2]) < 0.11:
                                        need = max(need, float((q - X["hips"]) @ bk) + 0.050)
                        dlt = need - float((p - X["hips"]) @ bk)
                        if dlt > 0:
                            p = p + bk * min(dlt, 0.30)
                            v = v + bk * min(dlt, 0.30) * 4
                    q = Dq.T @ (p - hd)                                                      # ไม่แกว่งเข้าหาหลังเกินแนวพัก
                    if q[1] < r0[1] - INWARD[b] * L:
                        p = p + Dq @ np.array([0, r0[1] - INWARD[b] * L - q[1], 0])
                    d0, d1 = A._n(Dq @ r0), A._n(p - hd)
                    an, mx = math.acos(max(-1.0, min(1.0, float(d0 @ d1)))), math.radians(SWING[b])
                    if an > mx:
                        d1 = A._n(d0 * math.sin(an - mx) + d1 * math.sin(mx)) if an < 3.0 else d0
                        v = v * 0.6
                    if D["hips"][2, 2] > 0.45 and d1[2] > 0.18:                              # ไม่ชี้ขึ้นฟ้าเกินแนวนอนมาก (ยกเว้นตอนตีลังกา)
                        k = math.sqrt((1 - 0.18 ** 2) / max(1e-6, 1 - d1[2] ** 2))
                        d1 = np.array([d1[0] * k, d1[1] * k, 0.18])
                        v = v * 0.6
                    p = hd + d1 * L
                    p[2] = max(p[2], 0.06)
                    st[b] = (p, v)
                    E = A._align(A._n(Dq @ r0), A._n(p - hd)) @ Dq
                    if u == sub - 1:
                        R = Dq.T @ E
                        pt = math.degrees(math.asin(max(-1, min(1, R[2, 1]))))
                        e = (math.degrees(math.atan2(-R[0, 1], R[1, 1])), pt, -math.degrees(math.atan2(-R[2, 0], R[2, 2])))
                        if not loop or si >= len(seq) - (n - 1):
                            out[f]["@" + b] = e
                    hd = p
                    Dq = E
            prev = (D[par], X[par])
    if loop:
        out[-1] = dict(out[0])
    return [(c, o) for (c, _), o in zip(frames, out)]


# ---------------------------------------------------------------- ท่า: ยิงธนู
EX = dict(aw=0.0, hw=0.0, ay=0.0, ap=0.0, cant=24.0, q=0.0, ar=0.0, ox=0.075, reach=0.452, air=0.0, lg=(-0.10, 0.1, -0.70), rg=(0.10, 0.0, -0.70), lgp=30.0, rgp=30.0)
"""ช่องเสริม  air 0..1 = ขาลอยตามสะโพก (lg rg = ข้อเท้าเทียบสะโพกในกรอบสะโพก  lgp rgp = จิกเท้า)
 aw แขนคันธนูเข้าแนวเล็ง 0..1 · ay ap มุมเล็ง (ซ้าย+ เงย+) · cant เอียงคันไปขวา · hw มือขวาอยู่บนสาย 0..1 · q น้าวกี่ส่วน (1 = สุดที่ข้างคอ) · ar ลูกธนูยืด 0..1"""


def shoot(h, c, fk, ring_=0.0):
    """วางแขนสองข้างตามแนวลูกธนูจริง แล้วตั้งจุดน้าวของสายให้ตรงนิ้วมือขวาพอดี"""
    aw, hw = float(c["aw"]), float(c["hw"])
    fk = dict(fk)
    rg = h.rig
    c = dict(c)
    if aw > 1e-3 or hw > 1e-3:
        D, X = world(h, c, fk)
        Dc = D["chest"]
        mid = X["chest"] + Dc @ (MID - P["chest"])
        lc, dr = (lambda p: rfu(Dc.T @ (p - mid)) / h.scale), (lambda d: rfu(Dc.T @ d))
        ay, ap, ct = (math.radians(float(c[k])) for k in ("ay", "ap", "cant"))
        a = np.array([math.sin(ay) * math.cos(ap), -math.cos(ay) * math.cos(ap), math.sin(ap)])
        rt = A._n(np.cross(a, (0, 0, 1.0)))
        u0 = np.cross(rt, a)
        up = u0 * math.cos(ct) + rt * math.sin(ct)

        def hand(sd, pt):                                                                    # ระยะจากข้อมือถึงจุด pt ในกำมือ เมื่อจับตามแกน up ชี้หลังมือไปทาง a
            g0, h0 = A._n(rg.tail("grip" + sd) - rg.head("grip" + sd)), A._n(rg.tail("hand" + sd) - rg.head("hand" + sd))
            return A._frame(up, a) @ A._frame(g0, h0).T @ (pt - rg.head("hand" + sd))
        anc = X["neck"] + rt * float(c["ox"]) + u0 * 0.052 + a * 0.012
        of = hand(".L", rg.head("grip.L"))
        for _ in range(2):
            Q = anc - up * NOCK - of - X["upperarm.L"]
            b = float(Q @ a)
            t = -b + math.sqrt(max(0.0, b * b - float(Q @ Q) + float(c["reach"]) ** 2))
        gp = anc - up * NOCK + a * t
        n0 = gp + up * NOCK - a * BRACE
        nk = n0 + (anc - n0) * float(c["q"])
        mix = lambda k, v, w: tuple(np.asarray(v, float) if c[k] is None else np.asarray(c[k], float) * (1 - w) + np.asarray(v, float) * w)
        for k, v in (("lh", lc(gp - of)), ("lw", dr(up)), ("la", dr(a)), ("le", dr(-rt - u0 * 0.6))):
            c[k] = mix(k, v, aw)
        fp = rg.head("hand.R") + S.norm(rg.tail("hand.R") - rg.head("hand.R")).astype(float) * 0.069
        for k, v in (("rh", lc(nk - hand(".R", fp))), ("rw", dr(up)), ("ra", dr(a)), ("re", dr(-a + u0 * 0.35 + rt * 0.25))):
            c[k] = mix(k, v, hw)
        if hw > 0.999:
            D, X = world(h, c, fk)
            R_, g_ = HU.grip_frame(BONES, ".L")
            q = (D["grip.L"] @ R_).T @ (X["hand.R"] + D["hand.R"] @ (fp - rg.head("hand.R")) - X["grip.L"])
            fk["loc:prop.L"] = (0, float(q[1]) - BRACE, 0)
            h.err = max(getattr(h, "err", 0), abs(float(q[0])), abs(float(q[2]) - NOCK))
    if "loc:prop.L" not in fk:
        fk["loc:prop.L"] = (0, ring_, 0)
    fk["loc:prop.R"] = (0, -PULL * float(c["ar"]), 0)
    return c, fk


def aloft(c):
    """ขาลอย: คิดตำแหน่งเท้าจากสะโพก (ตีลังกา กระโดด)"""
    w = float(c["air"])
    if w < 1e-3:
        return c
    c = dict(c)
    D, X = A.ypr(*c["hrot"]), P["hips"] + rfu(c["hip"]) * SC
    for sd in "lr":
        q = rfu(X + D @ rfu(c[sd + "g"])) / SC
        pt = (float(c["hrot"][1]) + float(c[sd + "gp"]) + 180) % 360 - 180
        c[sd + "f"] = np.asarray(c[sd + "f"], float) * (1 - w) + q * w
        c[sd + "fr"] = np.asarray(c[sd + "fr"], float) * (1 - w) + np.array([float(c["hrot"][0]) * 0.5, pt]) * w
    return c


def bowline(h, frames):
    """แนวยิงทุกเฟรม + สายสั่นหลังปล่อย"""
    out, k = [], 99
    for c, fk in frames:
        k = 0 if float(c["hw"]) > 0.999 else k + 1
        out.append(shoot(h, c, fk, (0, -0.034, 0.022, -0.014, 0.008, -0.004)[k] if k < 6 else 0.0))
    return out


def finish(h, name, frames, loop, stiff=(1, 1, 1), wind=None, post=None):
    """ขาลอย -> post(h, เฟรม) ของแต่ละอาชีพ -> ผ้าพลิ้ว -> บันทึกคลิป"""
    fr = [(aloft(c), fk) for c, fk in frames]
    h.bake(name, lag(h, post(h, fr) if post else fr, loop, stiff, wind))


def steps(ks, i, x, c):
    """ช่วงที่ย้ายเท้าสองข้างระหว่างคีย์: ก้าวทีละข้างและยกเท้า ไม่ลากพื้น"""
    a, b = ks[i][2], ks[i + 1][2]
    if (ks[i + 1][0] - ks[i][0]) * A.FPS < 2.5 or a["air"] or b["air"]:
        return c
    d = {s: float(np.linalg.norm(np.asarray(a[s + "f"], float)[:2] - np.asarray(b[s + "f"], float)[:2])) for s in "lr"}
    order = sorted("lr", key=lambda s: -d[s])
    c = dict(c)
    for n, s in enumerate(order):
        if d[s] < 0.045:
            continue
        lo, hi = ((0.0, 0.64), (0.36, 1.0))[n] if d[order[1]] >= 0.045 else (0.10, 0.90)
        w = float(np.clip((x - lo) / (hi - lo), 0, 1))
        e = w * w * (3 - 2 * w)
        f, r = (np.asarray(a[s + k], float) * (1 - e) + np.asarray(b[s + k], float) * e for k in ("f", "fr"))
        up = math.sin(math.pi * w) * min(0.11, 0.02 + 0.26 * d[s])
        c[s + "f"], c[s + "fr"] = f + (0, 0, up), r + (0, up * 160)
    return c


def act(h, name, keys, loop=False, stiff=(1, 1, 1), over=None, wind=None, post=None):
    """คลิปจากคีย์เฟรม A.K  ใช้ช่องพิกัดโลก (LH RH LW ...) และช่องยิงธนู (EX) ได้  over(วินาที, ท่า) = แต่งทับรายเฟรม  คืนท่าทุกคีย์ไว้ต่อคอมโบ"""
    ks, cur, cfk = [], {**A.DEFAULT, **EX}, {}
    for t, e, d, fk in keys:
        cur = {**cur, **{k: v for k, v in d.items() if not k.isupper()}}
        cur = local(cur, d)
        cfk = {**cfk, **fk}
        ks.append((t, e, cur, cfk))
    if loop:
        ks[-1] = (ks[-1][0], ks[-1][1], ks[0][2], ks[0][3])
    nf = max(1, round(ks[-1][0] * A.FPS))
    fr, i = [], 0
    for f in range(nf + 1):
        t = ks[-1][0] * f / nf
        c, fk = h._sample(ks, t)
        while i < len(ks) - 2 and t > ks[i + 1][0] + 1e-9:
            i += 1
        c = steps(ks, i, min(1.0, (t - ks[i][0]) / (ks[i + 1][0] - ks[i][0])), c)
        fr.append((over(t, dict(c)) if over else c, fk))
    finish(h, name, fr, loop, stiff, wind, post)
    return [k[2] for k in ks]


def flow(h, name, dur, fn, loop=False, stiff=(1, 1, 1), wind=None, post=None):
    """คลิปจากฟังก์ชัน fn(p 0..1) -> ท่า (เติม fk ได้)"""
    nf = max(1, round(dur * A.FPS))
    fr = []
    for f in range(nf + 1):
        d = {**A.DEFAULT, **EX, **fn(0.0 if loop and f == nf else f / nf)}
        fk = d.pop("fk", {})
        fr.append((local({k: v for k, v in d.items() if not k.isupper()}, d), fk))
    finish(h, name, fr, loop, stiff, wind, post)


# ---------------------------------------------------------------- ท่า
def ready():
    """ท่าเตรียม: ยืนข้าง คันธนูลดต่ำทางซ้าย มือขวาแตะท้ายลูกในกระบอก"""
    c = {**A.DEFAULT, **EX, **dict(hip=(0.0, -0.02, -0.095), hrot=(-34, 6, 0), chest=(-14, 5, 0), head=(46, -8, 0)), **foot("l", -0.115, 0.215, -10), **foot("r", 0.145, -0.215, -46)}
    return local(c, dict(LH=(-0.33, 0.27, 0.99), LW=(-0.40, 0.12, 0.90), LA=(-0.80, 0.34, -0.42), LE=(-0.8, -0.5, -0.4), RH=(0.205, -0.255, 1.085), RW=(0.35, 0.75, 0.45), RA=(-0.35, -0.10, -0.92), RE=(0.75, -0.45, 0.2)))


G0 = ready()
NOCKED = dict(aw=1.0, hw=1.0, q=0.0, ar=1.0)                                                 # มือแตะสาย ลูกพาดคัน
LOOSE = dict(hw=0.0, ar=0.0, q=0.0, RW=(0.1, 0.25, 0.97), RA=(0.15, -0.95, 0.2), RE=(0.45, -0.2, -0.8))     # ปล่อยลูก มือขวาสะบัดไปหลัง


def at(f, e="io", base=None, **kw):
    """คีย์เฟรมที่เฟรม f (30 เฟรม/วินาที) ให้จังหวะปล่อยตรงเฟรมพอดี"""
    return A.K(f / A.FPS, e, base, **kw)


class Tap:
    """ดักฟังก์ชันท่าสำเร็จรูปของ HU มาเติมผ้าพลิ้วเอง"""

    def func(self, name, dur, fn, loop=True):
        self.fn = fn


def clips(h):
    shot, glide = (functools.partial(f, post=bowline) for f in (act, flow))

    def idle(p):
        s, c = math.sin(2 * math.pi * p), math.cos(2 * math.pi * p)
        d = dict(G0)
        d["hip"] = (0.006 * c, -0.02, -0.095 - 0.010 * (0.5 + 0.5 * s))
        d["chest"] = (-14 + 1.5 * c, 5 - 2.2 * s, 0)
        d["head"] = (46 - 1.5 * c, -8 + 1.6 * s, 0)
        for k, a in (("lh", 0.014), ("rh", 0.009)):
            v = G0[k]
            d[k] = (v[0], v[1], v[2] + a * math.sin(2 * math.pi * p - 0.8))
        return d
    glide(h, "cidle", 1.7, idle, True)
    # วิ่ง: หิ้วคันธนูแนบข้างซ้าย ปลายบนชี้หลัง แขนขวาแกว่ง
    tap = Tap()
    HU.stride(tap, "crun", 0.56, A.merge(G0, hrot=(0, 6, 0), chest=(0, 6, 0), lh=(-0.31, -0.04, -0.40), lw=(-0.20, -0.80, 0.52), la=(-0.25, -0.45, -0.85), le=(-0.6, -0.8, 0.1), rw=None, ra=None),
              step=0.50, lift=0.34, lean=24, bounce=0.045, sink=0.11, twist=15, armswing=0.27, hold=("lh",))
    glide(h, "crun", 0.56, tap.fn, True, stiff=(1.6, 1.3, 1.3))

    # a1 ยืนตรงยิงเร็ว
    k = shot(h, "a1", [at(0, base=G0),
                      at(2, "out", hip=(0, -0.03, -0.10), hrot=(-48, 3, 0), chest=(-24, -2, 0), head=(70, -2, 0), **NOCKED),
                      at(5, "out", hip=(0, -0.07, -0.115), hrot=(-56, 1, 0), chest=(-34, -5, 0), head=(88, 0, 0), q=1.0),
                      at(6, hip=(0, 0.02, -0.115), hrot=(-50, 4, 0), chest=(-44, -4, 0), head=(92, -2, 0), RH=(0.10, -0.52, 1.44), **LOOSE),
                      at(10, "out", hip=(0, 0.03, -0.12), chest=(-48, -4, 0), head=(96, -2, 0), RH=(0.16, -0.56, 1.36), ap=4.0, cant=30.0),
                      at(16, "io", base=G0)])
    # a2 ก้าวถลำต่ำ เอียงคันยิง
    lunge = {**foot("l", -0.13, 0.46, -14), **foot("r", 0.17, -0.34, -40, 22)}
    k = shot(h, "a2", [at(0, base=k[4]),
                      at(2, "out", hip=(0, 0.06, -0.17), hrot=(-46, 8, 0), chest=(-26, 0, 0), head=(70, -6, 0), cant=48.0, **{**foot("l", -0.13, 0.42, -14, up=0.03), **foot("r", 0.17, -0.30, -40, 14)}, **NOCKED),
                      at(5, "out", hip=(0, 0.12, -0.27), hrot=(-54, 8, 4), chest=(-32, 0, 8), head=(84, -6, -8), q=1.0, cant=62.0, **lunge),
                      at(6, hip=(0, 0.17, -0.28), hrot=(-46, 12, 4), chest=(-42, 2, 6), head=(86, -10, -6), RH=(0.18, -0.38, 1.36), **LOOSE),
                      at(10, "out", hip=(0, 0.18, -0.285), chest=(-46, 2, 6), head=(90, -10, -6), RH=(0.26, -0.40, 1.24), ap=5.0),
                      at(16, "io", base=G0)])
    # a3 สลับเท้าถ่างกว้าง เอนตัวหลบแล้วยิงสวน
    wide = {**foot("l", -0.10, 0.50, -4, -14), **foot("r", 0.20, -0.26, -52)}
    k = shot(h, "a3", [at(0, base=k[4]),
                      at(2, "out", hip=(0.0, 0.04, -0.10), hrot=(-40, 4, 0), chest=(-18, 4, 0), head=(56, -6, 0), cant=20.0, **{**foot("l", -0.12, 0.30, -10, up=0.10), **foot("r", 0.16, -0.18, -40, 20, 0.05)}, **NOCKED),
                      at(5, "out", hip=(0.03, -0.17, -0.36), hrot=(-62, -10, -8), chest=(-28, -6, -8), head=(86, 10, 12), q=1.0, cant=-16.0, ap=5.0, **wide),
                      at(6, hip=(0.03, -0.19, -0.37), hrot=(-56, -12, -8), chest=(-40, -10, -8), head=(92, 10, 14), RH=(0.12, -0.66, 1.16), **LOOSE),
                      at(10, "out", hip=(0.03, -0.20, -0.375), chest=(-44, -10, -8), RH=(0.20, -0.66, 1.06), ap=9.0),
                      at(17, "io", base=G0)])

    def strain(f0, f1, amp):
        """สั่นเกร็งตอนน้าวค้าง"""
        def fn(t, c):
            f = t * A.FPS
            if f0 < f < f1:
                w = amp * (f - f0) / (f1 - f0) * math.sin(f * 2.6)
                c["hip"] = np.asarray(c["hip"], float) + (w * 0.0030, 0, w * 0.0022)
                c["ap"] = float(c["ap"]) + w * 0.45
                c["chest"] = np.asarray(c["chest"], float) + (w * 0.5, 0, 0)
            return c
        return fn
    # a4 ยกคันสูง น้าวสุด แล้วยิงหนักจนตัวเด้งถอย
    stay = {**foot("l", -0.13, 0.36, -12), **foot("r", 0.17, -0.32, -50)}
    shot(h, "a4", [at(0, base=k[4]),
                  at(3, "out", hip=(0, 0.0, -0.08), hrot=(-40, 2, 0), chest=(-20, -8, 0), head=(58, 0, 0), ap=38.0, cant=8.0, **{**foot("l", -0.13, 0.32, -12, up=0.02), **foot("r", 0.17, -0.26, -46)}, **NOCKED),
                  at(8, "out", hip=(0, -0.10, -0.22), hrot=(-62, 0, 0), chest=(-36, -4, 0), head=(96, 0, 0), ap=0.0, cant=20.0, q=1.0, **stay),
                  at(12, hip=(0, -0.13, -0.25), hrot=(-66, -1, 0), chest=(-38, -6, 0), head=(102, 0, 0), q=1.07),
                  at(13, hip=(0, -0.12, -0.20), hrot=(-50, -4, 0), chest=(-46, -12, 0), head=(94, 6, 0), ap=6.0, cant=22.0, RH=(0.12, -0.64, 1.46), **{**foot("l", -0.13, 0.34, -12, -8, 0.02), **foot("r", 0.17, -0.34, -50, 6)}, **LOOSE),
                  at(15, "out", hip=(0, -0.14, -0.13), hrot=(-44, -9, 0), chest=(-46, -14, 0), head=(88, 12, 0), ap=16.0, cant=30.0, RH=(0.20, -0.68, 1.34), **{**foot("l", -0.13, 0.32, -12, 14, 0.07), **foot("r", 0.17, -0.36, -50, 20, 0.05)}),
                  at(17, "in", hip=(0, -0.10, -0.24), hrot=(-46, 8, 0), chest=(-40, 2, 0), head=(82, -8, 0), ap=8.0, RH=(0.24, -0.60, 1.12), **{**foot("l", -0.14, 0.32, -12), **foot("r", 0.18, -0.36, -50)}),
                  at(22, "io", base=G0)], over=strain(8, 13, 1.0))
    # s1 ศรสามลม: คันนอน บิดตัวกวาดจากขวาไปซ้าย ปล่อยหลายดอกตอนผ่านหน้า
    low = {**foot("l", -0.17, 0.30, 4), **foot("r", 0.20, -0.26, -40)}
    shot(h, "s1", [at(0, base=G0),
                  at(3, "out", hip=(0.02, -0.02, -0.16), hrot=(-62, 8, 0), chest=(-34, 4, 0), head=(76, -8, 0), ay=-34.0, cant=70.0, **low, **NOCKED),
                  at(8, "out", hip=(0.06, -0.06, -0.27), hrot=(-84, 8, 0), chest=(-46, 0, 0), head=(98, -8, 0), ay=-52.0, cant=82.0, q=1.0),
                  at(10, "in", hip=(0.02, 0.00, -0.27), hrot=(-52, 10, 0), chest=(-38, 0, 0), head=(88, -10, 0), ay=0.0),
                  at(11, hip=(0.0, 0.03, -0.27), hrot=(-24, 10, 0), chest=(-28, 0, 0), head=(60, -10, 0), ay=26.0, RH=(0.34, -0.34, 1.12), **LOOSE),
                  at(13, "out", hip=(-0.04, 0.05, -0.26), hrot=(10, 10, 0), chest=(-14, 0, 0), head=(14, -10, 0), ay=56.0, cant=74.0, RH=(0.50, -0.14, 1.06), **foot("r", 0.20, -0.26, -20, 24)),
                  at(17, "out", hrot=(14, 9, 0), chest=(-10, 0, 0), head=(6, -9, 0), ay=62.0, RH=(0.52, -0.10, 1.02)),
                  at(26, "io", base=G0)])
    # s2 ฝนศร: ย่อแล้วแอ่นอกแหงนยิงขึ้นฟ้า
    shot(h, "s2", [at(0, base=G0),
                  at(4, "out", hip=(0, 0.0, -0.20), hrot=(-46, 12, 0), chest=(-24, 8, 0), head=(66, -14, 0), ap=20.0, **{**foot("l", -0.14, 0.28, -10), **foot("r", 0.17, -0.26, -46)}, **NOCKED),
                  at(10, "out", hip=(0, -0.02, -0.12), hrot=(-58, -12, 0), chest=(-32, -14, 0), head=(80, -18, 0), ap=64.0, cant=8.0, q=1.0),
                  at(13, hip=(0, -0.03, -0.14), hrot=(-60, -14, 0), chest=(-34, -16, 0), head=(84, -20, 0), ap=67.0, q=1.05),
                  at(14, hip=(0, -0.02, -0.20), hrot=(-52, -8, 0), chest=(-42, -14, 0), head=(84, -24, 0), RH=(0.18, -0.52, 1.02), **LOOSE),
                  at(19, "out", hip=(0, -0.02, -0.21), chest=(-46, -14, 0), head=(88, -26, 0), ap=72.0, RH=(0.24, -0.52, 0.92)),
                  at(28, "io", base=G0)], over=strain(9, 14, 0.7))
    # s3 ถอยยิง: ถีบตัวตีลังกาหลัง ลอยค้างยิงสวน แล้วร่อนลงย่อต่ำ
    shot(h, "s3", [at(0, base=G0),
                  at(2, "out", hip=(0, 0.05, -0.30), hrot=(-14, 26, 0), chest=(-4, 18, 0), head=(12, -28, 0), **foot("l", -0.12, 0.17, -6, 14), **foot("r", 0.14, -0.06, -20, 26),
                     LH=(-0.44, -0.18, 0.80), LW=(-0.25, -0.62, 0.75), LA=(-0.60, 0.10, -0.80), RH=(0.36, -0.34, 0.74), RW=(0.1, -0.6, 0.8), RA=(0.3, -0.5, -0.8)),
                  at(4, "in", hip=(0, -0.10, 0.09), hrot=(-6, -42, 0), chest=(0, -26, 0), head=(4, -20, 0), **foot("l", -0.11, 0.20, -6, 48), **foot("r", 0.13, 0.10, -12, 52),
                     LH=(-0.40, 0.05, 1.86), LW=(-0.50, -0.55, 0.65), LA=(-0.30, 0.40, 0.85), RH=(0.36, -0.10, 1.90), RW=(0.2, -0.9, 0.3), RA=(0.1, 0.3, 0.9)),
                  at(6, hip=(0, -0.12, 0.40), hrot=(-4, -112, 0), chest=(0, -20, 0), head=(0, -14, 0), air=1.0, lg=(-0.09, 0.26, -0.66), rg=(0.11, 0.02, -0.76), lgp=50.0, rgp=56.0),
                  at(9, hip=(0, -0.10, 0.66), hrot=(-10, -218, 0), chest=(-6, 8, 0), head=(10, 6, 0), lg=(-0.11, 0.30, -0.50), rg=(0.12, 0.20, -0.58), aw=0.5, hw=0.0, ar=0.0, ap=-10.0, cant=20.0),
                  at(12, hip=(0, -0.06, 0.66), hrot=(-42, -306, 0), chest=(-24, -4, 0), head=(62, -34, 0), lg=(-0.12, 0.26, -0.56), rg=(0.14, -0.30, -0.60), q=0.55, ap=-10.0, aw=1.0, hw=1.0, ar=1.0),
                  at(14, "out", hip=(0, -0.04, 0.60), hrot=(-54, -330, 0), chest=(-32, -8, 0), head=(82, -14, 0), lg=(-0.13, 0.30, -0.54), rg=(0.15, -0.36, -0.58), q=1.03, ap=-9.0, cant=26.0),
                  at(15, hip=(0, -0.05, 0.55), hrot=(-48, -334, 0), chest=(-42, -12, 0), head=(84, -10, 0), RH=(0.16, -0.66, 1.98), **LOOSE),
                  at(17, hip=(0, -0.06, 0.26), hrot=(-46, -342, 0), chest=(-44, -12, 0), head=(84, -8, 0), ap=-3.0, lg=(-0.14, 0.34, -0.62), rg=(0.17, -0.34, -0.64), lgp=4.0, rgp=30.0, RH=(0.24, -0.70, 1.66)),
                  at(19, "in", hip=(0, -0.10, -0.38), hrot=(-44, -346, 0), chest=(-38, 4, 0), head=(78, -16, 0), air=0.0, **foot("l", -0.15, 0.40, -8), **foot("r", 0.20, -0.40, -48, 12), ap=6.0, cant=40.0, RH=(0.36, -0.62, 1.02)),
                  at(22, "out", hip=(0, -0.12, -0.43), hrot=(-44, -342, 0), chest=(-36, 6, 0), head=(76, -20, 0), RH=(0.40, -0.58, 0.90), ap=10.0),
                  at(31, "io", base={**G0, "hrot": (G0["hrot"][0], G0["hrot"][1] - 360, 0)})])
    # s4 หมายหัว: ลูบคันธนูปลุกแสง แล้วสะบัดนิ้วชี้เป้า คันธนูกางไปหลัง
    shot(h, "s4", [at(0, base=G0),
                  at(4, "out", hip=(0, -0.02, -0.13), hrot=(-40, 4, 0), chest=(-14, 2, 0), head=(42, 4, 0), LH=(-0.26, 0.34, 1.20), LW=(-0.10, 0.10, 0.99), LA=(-0.45, 0.88, 0.0), LE=(-0.7, -0.3, -0.7),
                     RH=(-0.10, 0.31, 1.18), RW=(-0.55, 0.75, 0.35), RA=(-0.6, 0.1, 0.8), RE=(0.6, -0.3, -0.7)),
                  at(7, "io", RH=(-0.15, 0.30, 1.50), hip=(0, -0.05, -0.16), hrot=(-46, 2, 0), chest=(-18, -2, 0), head=(54, 2, 0)),
                  at(9, "out3", hip=(0.01, 0.10, -0.17), hrot=(4, 9, 0), chest=(30, 3, 0), head=(-34, -8, 0), RH=(0.05, 0.74, 1.40), RW=(0.86, 0.10, 0.50), RA=(0.05, 0.99, 0.05), RE=(0.8, -0.2, -0.6),
                     LH=(-0.62, -0.10, 1.26), LW=(-0.50, -0.42, 0.75), LA=(-0.80, 0.10, -0.55), LE=(-0.4, -0.7, -0.5), **foot("r", 0.15, -0.215, -14, 28)),
                  at(16, "out", hip=(0.01, 0.12, -0.18), chest=(33, 3, 0), head=(-37, -8, 0), RH=(0.05, 0.76, 1.42)),
                  at(23, "io", base=G0)])
    # ult ศรเหยี่ยวเงา: คุกเข่า น้าวค้าง 1 วินาที ผ้าปลิวเพราะแรงรวม แล้วปล่อยศรยักษ์
    kneel = {**foot("l", -0.13, 0.36, -12), **foot("r", 0.16, -0.46, -44, 58)}
    shot(h, "ult", [at(0, base=G0),
                   at(5, "out", hip=(0, 0.02, -0.24), hrot=(-42, 6, 0), chest=(-20, -4, 0), head=(60, -4, 0), ap=46.0, cant=10.0, **{**foot("l", -0.13, 0.34, -12, 0, 0.03), **foot("r", 0.16, -0.36, -44, 40)}, **NOCKED),
                   at(11, "out", hip=(0, -0.05, -0.450), hrot=(-58, 2, 0), chest=(-30, -4, 0), head=(88, -2, 0), ap=3.0, q=0.86, RK=(0.15, 0.45, -0.88), **kneel),
                   at(15, "io", q=0.98, ap=0.0, cant=22.0),
                   at(40, "io", hip=(0, -0.08, -0.455), hrot=(-62, 0, 0), chest=(-32, -8, 0), head=(94, 2, 0), q=1.08),
                   at(44, "in", hip=(0, -0.10, -0.460), hrot=(-64, -2, 0), chest=(-33, -9, 0), head=(97, 3, 0), q=1.14),
                   at(45, hip=(0, -0.04, -0.445), hrot=(-46, 0, 0), chest=(-46, -8, 0), head=(90, 0, 0), ap=4.0, cant=26.0, RH=(0.10, -0.74, 1.16), **LOOSE),
                   at(48, "out", hip=(0, -0.15, -0.445), hrot=(-44, -14, 0), chest=(-48, -14, 0), head=(88, 14, 0), ap=24.0, cant=34.0, RH=(0.20, -0.80, 1.00), **foot("l", -0.13, 0.36, -12, -16)),
                   at(55, "io", hip=(0, -0.09, -0.445), hrot=(-46, 0, 0), chest=(-46, -4, 0), head=(88, 0, 0), ap=16.0, cant=28.0, RH=(0.26, -0.74, 0.92), **foot("l", -0.13, 0.36, -12)),
                   at(67, "io", base=G0)], over=strain(15, 45, 1.3),
        wind=lambda t: (3.0 * math.sin(t * 21), -11.0 * (0.7 + 0.3 * math.sin(t * 17)), 16.0 + 6.0 * math.sin(t * 27)) if 0.4 < t < 1.5 else (0, -26.0, 8.0) if 1.5 <= t < 1.75 else (0, 0, 0))
    print("string err", round(getattr(h, "err", 0), 4))


META = {"trail": {}, "act": {
    "a1": dict(hits=[0.18], cancel=0.33),
    "a2": dict(hits=[0.18], move=[0.45, 0.0, 0.15], cancel=0.33),
    "a3": dict(hits=[0.18], move=[-0.5, 0.02, 0.16], cancel=0.34),
    "a4": dict(hits=[0.41], move=[-0.9, 0.42, 0.56], cancel=0.60),
    "s1": dict(hits=[0.345], cancel=0.56),
    "s2": dict(hits=[0.445], cancel=0.62),
    "s3": dict(hits=[0.48], move=[-5.0, 0.10, 0.63], cancel=0.76),
    "s4": dict(hits=[0.29], cancel=0.52),
    "ult": dict(hits=[1.48], cancel=1.85)}}
if __name__ == "__main__":
    kit.build("ranger", PAL, outfit, weapons, clips, META)
