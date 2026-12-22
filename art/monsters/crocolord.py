"""ท้าวกุมภีล์กลืนแสง (บอสแรงค์ S) - จอมจระเข้ยืนสองขา ออกแบบเองตามแนวนิทานพญาจระเข้
กลืนโคมไฟทั้งนครไว้จนแสงแดงลอดร่องเกล็ดท้องกับลำคอ บ่าห้อยโคมถนนที่ดับแล้วกับโซ่สมอ อาวุธคือสมอเรือหักครึ่งลับคมเป็นเสี้ยว"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anim as A  # noqa: E402
import humanoid as HU  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402
import tidelancer as T  # noqa: E402  (ตัวช่วยร่วมเกต S)

NAME = "crocolord"
PAL = {0: "#2b3f4b", 1: "#4a6472", 2: "#090b10", 3: "#6f97a8", 4: "#1f2e39", 5: "#14222e", 6: "#364955", 7: "#46645f", 8: "#5a8398",
       20: "#22323d", 21: "#8ad2f2", 22: "#bfae55", 23: "#1a2f3f", 24: "#ff5a3c"}
V = lambda *a: np.array(a, float)
X = V(1, 0, 0)

# ---------------------------------------------------------------- โครง (เมตร)
SH, ARM = V(1.32, 0.06, 5.72), V(0.7071, 0, -0.7071)
EL = SH + ARM * 1.45
FO = A._n(V(0.70, -0.06, -0.71))
WR = EL + FO * 1.42
S2 = V(1.02, -0.30, 4.70)
E2 = S2 + A._n(V(0.66, -0.36, -0.66)) * 1.12
F2 = A._n(V(0.26, -0.80, -0.54))
W2 = E2 + F2 * 1.10
HP, KN, AN, TO = V(0.78, 0.10, 3.05), V(1.04, -0.24, 1.92), V(1.10, 0.30, 0.62), V(1.20, -1.05, 0.06)
TL = [(0, 0.72, 3.12), (0, 1.36, 2.56), (0, 2.02, 1.96), (0, 2.68, 1.42), (0, 3.34, 0.98), (0, 4.00, 0.68), (0, 4.66, 0.50), (0, 5.30, 0.43), (0, 5.92, 0.46)]
TR = [0.80, 0.70, 0.58, 0.47, 0.37, 0.285, 0.21, 0.13, 0.04]
BONES = {
    "root": (None, (0, 0, 0), (0, 0.6, 0)),
    "hips": ("root", (0, 0.12, 3.25), (0, 0.12, 3.75)),
    "spine": ("hips", (0, 0.12, 3.75), (0, 0.06, 4.55)),
    "chest": ("spine", (0, 0.06, 4.55), (0, 0.0, 5.85)),
    "neck": ("chest", (0, -0.10, 5.95), (0, -0.30, 6.42)),
    "neck2": ("neck", (0, -0.30, 6.42), (0, -0.48, 6.86)),
    "head": ("neck2", (0, -0.48, 6.86), (0, -0.48, 7.76)),
    "jaw": ("head", (0, -0.74, 6.82), (0, -2.9, 6.66)),
}
LAMPS = {"A": V(1.80, -0.66, 5.20), "B": V(2.02, 0.56, 5.16), "C": V(1.10, 1.02, 5.34)}      # จุดห้อยโคมรอบบ่า (A B ติดเกราะแขน C ติดหลังบ่า)
for _s, _x in ((".L", 1), (".R", -1)):
    q = lambda p: tuple(float(v) for v in np.asarray(p) * V(_x, 1, 1))
    BONES["shoulder" + _s] = ("chest", (0.30 * _x, 0.0, 5.72), q(SH * (0.92, 1, 1)))
    BONES["upperarm" + _s] = ("shoulder" + _s, q(SH), q(EL))
    BONES["forearm" + _s] = ("upperarm" + _s, q(EL), q(WR))
    BONES["hand" + _s] = ("forearm" + _s, q(WR), q(WR + FO * 0.55))
    BONES["grip" + _s] = ("hand" + _s, q(WR + FO * 0.34), q(WR + FO * 0.34 + V(0, -0.5, 0)))
    BONES["upperarm2" + _s] = ("chest", q(S2), q(E2))
    BONES["forearm2" + _s] = ("upperarm2" + _s, q(E2), q(W2))
    BONES["hand2" + _s] = ("forearm2" + _s, q(W2), q(W2 + F2 * 0.36))
    BONES["claw2" + _s] = ("hand2" + _s, q(W2 + F2 * 0.36), q(W2 + F2 * 0.95))
    BONES["thigh" + _s] = ("hips", q(HP), q(KN))
    BONES["shin" + _s] = ("thigh" + _s, q(KN), q(AN))
    BONES["foot" + _s] = ("shin" + _s, q(AN), q(TO))
BONES.update(HU.tail_bones("hips", TL))
BONES.update(HU.tail_bones("hips", [(0, -0.92, 3.22), (0, -1.10, 2.44), (0, -1.16, 1.62), (0, -1.14, 0.78)], "clothF"))
for _s, _x in ((".L", 1), (".R", -1)):
    _p = [(0.91, 0.585, 3.22), (1.04, 0.66, 2.44), (1.17, 0.73, 1.62), (1.29, 0.80, 0.80)]
    for _i in range(3):
        BONES[f"clothS{_i + 1}{_s}"] = ("hips" if _i == 0 else f"clothS{_i}{_s}", (_p[_i][0] * _x, *_p[_i][1:]), (_p[_i + 1][0] * _x, *_p[_i + 1][1:]))
    for _k, _q in LAMPS.items():
        _a, _b, _c = _q, _q - V(0, 0, 0.92), _q - V(0, 0, 1.72)
        BONES[f"lamp{_k}1{_s}"] = (("shoulder" if _k == "C" else "upperarm") + _s, (_a[0] * _x, *_a[1:]), (_b[0] * _x, *_b[1:]))
        BONES[f"lamp{_k}2{_s}"] = (f"lamp{_k}1{_s}", (_b[0] * _x, *_b[1:]), (_c[0] * _x, *_c[1:]))
TAIL = [f"tail{i + 1}" for i in range(8)]
U = 1.42 / 5.95                                                        # เมตร -> หน่วยท่าทาง


# ---------------------------------------------------------------- ชิ้นส่วนเฉพาะตัว
def thorn(p, d, back, L, w, t, bend=0.3, slots=(20, 22), base=0.12, mid=0.52):
    """เขา/เกล็ดยอดทรงพีระมิดคม โค้งไปทาง back  ท่อนโคน slots[0] ปลาย slots[1]"""
    p, d, b = np.asarray(p, float), A._n(d), np.asarray(back, float)
    b = A._n(b - d * float(b @ d))
    s = np.cross(d, b)
    c1, c2 = p + d * L * mid + b * L * bend * 0.22, p + d * L + b * L * bend
    P = []
    for c, k in ((p - d * L * base, 1.0), (c1, 0.66)):
        P += [c - b * t * k, c + s * w * k, c + b * t * k * 0.8, c - s * w * k]
    P.append(c2)
    f, fs = [], []
    for i in range(4):
        j = (i + 1) % 4
        f += [(i, j, 4 + j, 4 + i), (4 + i, 4 + j, 8)]
        fs += [slots[0], slots[1]]
    cen = np.mean(P, 0)
    a, bb, c = (np.asarray(P[k]) for k in f[0][:3])
    if float(np.cross(bb - a, c - a) @ ((a + c) / 2 - cen)) < 0:
        f = [g[::-1] for g in f]
    return S.Chunk(P, f, slots[0], None, 12, fslot=fs)


def link(c, ax, nr, L, W, r, slot=6):
    """ห่วงโซ่สมอ 1 ห่วง: ax = แนวยาว nr = ตั้งฉากระนาบห่วง"""
    c, ax, nr = np.asarray(c, float), A._n(ax), A._n(nr)
    sd = np.cross(ax, nr)
    P, f = [], []
    for i in range(6):
        a = math.pi / 6 + math.pi * i / 3
        q = ax * math.sin(a) * L * 0.5 + sd * math.cos(a) * W * 0.5
        o = A._n(q)
        P += [c + q + o * r, c + q - o * r * 0.55 + nr * r * 0.9, c + q - o * r * 0.55 - nr * r * 0.9]
    for i in range(6):
        j = (i + 1) % 6
        for k in range(3):
            l = (k + 1) % 3
            f.append((i * 3 + k, j * 3 + k, j * 3 + l, i * 3 + l))
    N = S._vnormals(np.asarray(P, np.float32), f)
    if float((N[0::3] * np.asarray([np.asarray(P[i * 3]) - c for i in range(6)])).sum()) < 0:
        f = [g[::-1] for g in f]
    return S.Chunk(P, f, slot, None, 50)


def lamp(p, lit, s=1.0):
    """หัวโคมไฟถนนหกเหลี่ยม ห้อยลงจากจุด p  กระจกแตกดับแล้ว (lit = ยังเหลือถ่านแดงข้างใน)"""
    return T.lathe([(0.05 * s, 0.06), (0.09 * s, -0.04), (0.40 * s, -0.24 * s), (0.31 * s, -0.30 * s), (0.22 * s, -0.72 * s), (0.27 * s, -0.78 * s), (0.0, -0.95 * s)], 7, 6, tuple(p), fslots=[6, 7, 7, 24 if lit else 2, 7, 6])


def cracks(sc, specs, zig=48):
    """ลายแตกทองหลายเส้น เดินซิกแซกบนผิวก้อนปั้นพร้อมกัน  specs = [(จุดเริ่ม, ทิศ, ยาว, seed, หนา, จำนวนจุด), ...] -> [(ชิ้น, จุดบนเส้น), ...]"""
    F = np.float32
    nrm = lambda Q: sc.grad(Q.astype(F)).astype(float)

    def onto(Q):
        for i in range(5):
            if i < 3:
                N = nrm(Q)
            Q = Q - N * sc.dist(Q.astype(F)).astype(float)[:, None]
        return Q

    m = max(q[5] for q in specs)
    rnd, rad = [], []
    for q in specs:
        rg = np.random.default_rng(q[3])
        rnd.append([(rg.uniform(0.5, 1.15), rg.uniform(0.7, 1.3)) for _ in range(m - 1)])
        rad.append([0.0] + [q[4] * rg.uniform(0.65, 1.15) for _ in range(q[5] - 2)] + [0.0])
    rnd = np.array(rnd)
    st = np.array([q[2] / (q[5] - 1) for q in specs])
    Q = onto(np.array([q[0] for q in specs], float))
    t = np.array([q[1] for q in specs], float)
    N = nrm(Q)
    line = [Q + N * 0.006]
    for i in range(m - 1):
        t = t - N * (t * N).sum(-1, keepdims=True)
        t /= np.maximum(np.linalg.norm(t, axis=-1, keepdims=True), 1e-9)
        a = np.radians((zig if i % 2 else -zig) * rnd[:, i, 0])[:, None]
        Q = onto(Q + (t * np.cos(a) + np.cross(N, t) * np.sin(a)) * (st * rnd[:, i, 1])[:, None])
        N = nrm(Q)
        line.append(Q + N * 0.006)
    line = np.stack(line, 1)
    return [(S.pipe(list(line[k][: q[5]]), rad[k], 22, 3, q[5], cap=False), line[k][: q[5]]) for k, q in enumerate(specs)]


def crack_on(ch, nv, nu, path, at_out, r=0.03, off=0.012):
    """ลายแตกทองบนแผ่นเกราะ: path = [(แถว 0..1, คอลัมน์ 0..1), ...] บนตารางผิวนอกของ T.lame / T.sheet"""
    G = np.asarray(ch.v[: nv * nu], float).reshape(nv, nu, 3)

    def at(v, u):
        a, b = min(max(v, 0), 0.999) * (nv - 1), min(max(u, 0), 0.999) * (nu - 1)
        i, j = int(a), int(b)
        a, b = a - i, b - j
        return (G[i, j] * (1 - a) + G[i + 1, j] * a) * (1 - b) + (G[i, j + 1] * (1 - a) + G[i + 1, j + 1] * a) * b

    pts = []
    for v, u in path:
        p = at(v, u)
        n = A._n(np.cross(at(v, u + 0.04) - at(v, u - 0.04), at(v + 0.04, u) - at(v - 0.04, u)))
        n = n if float(n @ at_out) > 0 else -n
        pts.append(p + n * off)
    k = len(pts)
    return S.pipe(pts, [0.0] + [r * (0.75 + 0.3 * (i % 2)) for i in range(k - 2)] + [0.0], 22, 3, k, cap=False)


def studs(sc, c, d, down, w, l, h, slots=(1, 6)):
    """เกล็ดนูนทรงว่าวหลายเม็ดในชิ้นเดียว: ฉายจากจุดแกน c ออกไปทาง d ลงบนผิวก้อนปั้น sc  down = แนวที่ปลายเกล็ดชี้"""
    c, d = np.asarray(c, float), np.asarray(d, float)
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    P = T.land_many(sc, c + d * 2.0, -d, -0.02)
    N = sc.grad(P.astype(np.float32)).astype(float)
    t = np.broadcast_to(np.asarray(down, float), P.shape)
    t = t - N * (t * N).sum(-1, keepdims=True)
    t = t / np.linalg.norm(t, axis=-1, keepdims=True)
    e = np.cross(N, t)
    w, l, h = (np.broadcast_to(np.asarray(q, float), len(P))[:, None] for q in (w, l, h))
    Q = np.stack([P - t * l * 0.5, P + e * w, P + t * l * 0.55, P - e * w, P + t * l * 0.32 + N * h], 1).reshape(-1, 3)
    f, fs = [], []
    for i in range(len(P)):
        k = i * 5
        f += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)]
        fs += [slots[0], slots[1], slots[1], slots[0]]
    a, b_, c_ = Q[0], Q[1], Q[4]
    if float(np.cross(b_ - a, c_ - a) @ N[0]) < 0:
        f = [g[::-1] for g in f]
    return S.Chunk(Q, f, slots[0], None, 10, fslot=fs)


def tail_at(s):
    """แนวกลางหาง s = 0..8 -> จุด, ทิศไปปลาย, ทิศบน, รัศมี"""
    f = lambda q: np.array([np.interp(q, range(9), [t[i] for t in TL]) for i in (1, 2)])
    a, c, b = f(s - 0.25), f(s), f(s + 0.25)
    t = A._n((0, b[0] - a[0], b[1] - a[1]))
    return V(0, *c), t, A._n(np.cross(t, -X)), float(np.interp(s, range(9), TR))


def blade():
    """ดาบเสี้ยวจากสมอหักครึ่ง: ด้ามที่จุดกำเนิดขนาน Z คมโค้งออก -Y เขายาวขึ้นบน เขาสั้นลงล่างเป็นเงี่ยงสมอ"""
    out_, in_ = [], []
    for a in np.linspace(-62, 88, 11):
        t = math.radians(a)
        k = 1.0 if a > 0 else 0.88
        out_.append((0.62 - 1.62 * math.cos(t) * k, 0.35 + 1.92 * math.sin(t) * k))
    for a in np.linspace(80, -52, 9):
        t = math.radians(a)
        k = 1.0 if a > 0 else 0.90
        in_.append((0.56 - 1.12 * math.cos(t) * k, 0.33 + 1.66 * math.sin(t) * k))
    body = out_ + in_
    lo = out_[0]
    body = [(lo[0] + 0.34, lo[1] + 0.10)] + body + [(lo[0] + 0.20, lo[1] + 0.40)]           # เงี่ยงสมอปลายล่าง
    o = [S.slab(body, 0.17, 20, "yz", 0.055, (0, 0, 0), edge=21)]
    gr = [(0.60 - 1.36 * math.cos(math.radians(a)), 0.34 + 1.78 * math.sin(math.radians(a))) for a in np.linspace(-26, 66, 7)]
    g2 = [(y + 0.052 * math.cos(math.radians(a)) + 0.02, z - 0.05 * math.sin(math.radians(a))) for (y, z), a in zip(gr, np.linspace(-26, 66, 7))]
    o.append(S.slab(gr + g2[::-1], 0.185, 24, "yz", 0.0, (0, 0, 0)))                                       # รอยร้าวเรืองกลางใบ
    o.append(S.pipe([(0, 0, -0.62), (0, 0, 0.72)], 0.085, 4, 6))
    for z in (-0.62, 0.72):                                                                              # ก้านยึดด้ามกับใบ
        yb = -0.50 if z > 0 else -0.36
        o.append(S.pipe([(0.06, 0, z), (0, yb * 0.5, z + 0.02), (0, yb - 0.05, z + 0.06)], (0.070, 0.085, 0.075), 6, 5, 3))
    for i in range(3):
        o.append(link((0, 0.04 * i, -0.84 - 0.25 * i), (0, 0.12, -1), (1, 0, 0) if i % 2 else (0, 1, 0), 0.36, 0.26, 0.045))
    return o


def build_mesh():
    m = M.Model(NAME, PAL, ao=0.60, ao_scale=4.2)
    cnt = {}

    def add(tag, ch, **kw):
        for c in (ch if isinstance(ch, list) else [ch]):
            c = T.tight(c)
            m.add(c, **kw)
            cnt[tag] = cnt.get(tag, 0) + T.tris_of([c]) * (2 if kw.get("mir") else 1)

    def clay(tag, sc, tris, mirror=False, **kw):
        m.sculpt(sc, tris=tris, **kw)
        cnt[tag] = cnt.get(tag, 0) + T.tris_of(m.chunks[-1:]) * (2 if mirror else 1)
        if mirror:
            m.chunks.append(m.chunks[-1].mirrored())

    # ================================ ลำตัว
    b = S.Sculpt(0, voxel=0.078, adapt=0.35, wsoft=0.17)
    b.add(S.ell((0, 0.14, 3.28), (0.98, 0.84, 0.72)), 0.3, "hips")
    b.add(S.ell((0, -0.10, 4.12), (1.06, 0.98, 0.86)), 0.35, "spine")
    b.add(S.ell((0, 0.02, 5.12), (1.36, 1.02, 0.98)), 0.35, "chest")
    b.add(S.ell((0, 0.46, 5.68), (1.24, 0.80, 0.66)), 0.35, "chest")
    b.add(S.ell((0.58, -0.66, 5.36), (0.60, 0.42, 0.50), (0, 0, 14)), 0.18, "chest", mir=True)
    b.add(S.cone((0, 0.12, 5.80), (0, -0.52, 6.92), 0.82, 0.60), 0.25, "neck")
    b.add(S.ell((0, -0.86, 6.36), (0.44, 0.58, 0.44), (28, 0, 0)), 0.22, "neck2")                      # ถุงคอป่อง
    b.add(S.ell((0, -0.30, 6.72), (0.62, 0.55, 0.42)), 0.2, "neck2")
    b.add(S.ell(SH + (0.02, 0, 0.02), (0.60, 0.58, 0.56)), 0.22, "shoulder.L", mir=True)
    b.add(S.cone(SH, EL, 0.46, 0.32), 0.18, "upperarm.L", mir=True)
    b.add(S.ell(SH + ARM * 0.72 + V(0.02, -0.10, 0.05), (0.40, 0.42, 0.62), (0, -45, 0)), 0.12, "upperarm.L", mir=True)
    b.add(S.cone(EL, WR, 0.33, 0.21), 0.12, "forearm.L", mir=True)
    b.add(S.ell(EL + FO * 0.42, (0.37, 0.37, 0.56), (0, -45, 0)), 0.12, "forearm.L", mir=True)
    b.add(S.ell(S2, (0.44, 0.40, 0.42)), 0.2, "upperarm2.L", mir=True)
    b.add(S.cone(S2, E2, 0.34, 0.235), 0.12, "upperarm2.L", mir=True)
    b.add(S.cone(E2, W2, 0.255, 0.155), 0.10, "forearm2.L", mir=True)
    b.add(S.ell(E2 + F2 * 0.35, (0.27, 0.40, 0.27), (30, 0, 14)), 0.10, "forearm2.L", mir=True)
    b.add(S.cone(HP, KN, 0.74, 0.42), 0.25, "thigh.L", mir=True)
    b.add(S.ell((HP + KN) / 2 + V(0.10, -0.08, 0.12), (0.62, 0.68, 0.76)), 0.2, "thigh.L", mir=True)
    b.add(S.cone(KN, AN, 0.42, 0.215), 0.15, "shin.L", mir=True)
    b.add(S.ell(KN * 0.62 + AN * 0.38 + V(0, 0.10, 0), (0.36, 0.42, 0.52)), 0.15, "shin.L", mir=True)
    b.add(S.cone(AN, V(1.15, -0.42, 0.26), 0.245, 0.24), 0.12, "foot.L", mir=True)
    b.add(S.ell((1.17, -0.60, 0.17), (0.46, 0.42, 0.18)), 0.12, "foot.L", mir=True)
    for dx, dy in ((-0.34, -0.98), (-0.11, -1.14), (0.13, -1.13), (0.36, -0.94)):
        b.add(S.cone((1.17 + dx * 0.75, -0.62, 0.16), (1.17 + dx, dy, 0.10), 0.135, 0.105), 0.05, "foot.L", mir=True)
    for i in range(8):
        b.add(S.cone(TL[i], TL[i + 1], TR[i], TR[i + 1]), 0.18, TAIL[i])
    b.cut(S.halfspace((0, 0, 0.006), (0, 0, 1)), 0.006)
    clay("body", b, 3000)
    core = S.Sculpt(0)                                          # เฉพาะลำตัว ใช้ฉายแผ่นอก
    for p_, k, op, bn in b.items:
        if op == "+" and bn in ("hips", "spine", "chest", "neck", "neck2"):
            core.add(p_, k)
    for dx, dy in ((-0.34, -0.98), (-0.11, -1.14), (0.13, -1.13), (0.36, -0.94)):
        add("claw", T.lathe([(0.105, 0.0), (0.092, 0.16), (0.0, 0.40)], 3, 5, (1.17 + dx, dy + 0.06, 0.115), axis=(dx * 0.5, -1, -0.22)), bone="foot.L", mir=True)
    add("claw", T.lathe([(0.09, 0.0), (0.0, 0.34)], 3, 5, (0.98, 0.42, 0.52), axis=(-0.2, 0.9, -0.5)), bone="foot.L", mir=True)

    # ================================ แสงในอก: แถบเรืองไล่ความสว่าง + เกล็ดท้องทับจนเหลือร่องแสง
    yc = lambda z: float(np.interp(z, (3.3, 4.2, 5.2, 5.9, 6.4, 6.9), (0.10, 0.0, -0.04, -0.10, -0.30, -0.46)))
    # แนวฉายด้านหน้า: ท้องกับอกฉายตรง ๆ ถุงคอกางเป็นพัดขึ้นไปจนชนใต้คาง   (ค่าไล่, y กลาง, z กลาง, มุมเงย, ครึ่งความกว้างเป็นองศา)
    ST = np.array([(3.40, 0.10, 3.40, 0, 25), (4.20, 0.00, 4.20, 0, 34), (5.20, -0.04, 5.20, 0, 36), (5.62, -0.08, 5.62, 0, 34), (5.88, -0.22, 5.90, -8, 32), (6.12, -0.40, 6.22, -30, 31), (6.40, -0.44, 6.34, -12, 32), (6.68, -0.46, 6.42, 8, 33), (6.95, -0.48, 6.48, 27, 34)], float)
    at_ = lambda z, k: np.interp(z, ST[:, 0], ST[:, k])

    def front(z, u, off):
        """ฉายตาราง (ค่าไล่ตามแนวท้อง-คอ, -1..1 ตามขวาง) ลงผิวด้านหน้าพร้อมกันทั้งแผ่น"""
        z, u, off = np.broadcast_arrays(np.asarray(z, float), np.asarray(u, float), np.asarray(off, float))
        q = z.ravel()
        a, f = np.radians(at_(q, 4) * u.ravel()), np.radians(at_(q, 3))
        c = np.stack([np.zeros(q.size), at_(q, 1), at_(q, 2)], -1)
        d = np.stack([np.sin(a) * np.cos(f), -np.cos(a) * np.cos(f), np.sin(f)], -1)
        return T.land_many(core, c + d * 2.2, -d, off.ravel()).reshape(*z.shape, 3)

    zs = np.array([3.55, 3.95, 4.35, 4.75, 5.15, 5.50, 5.76, 6.00, 6.26, 6.54, 6.88])
    us = np.linspace(-1, 1, 7)
    hot = np.interp(zs, (3.55, 4.3, 5.2, 6.0, 6.88), (0.34, 0.62, 0.95, 1.0, 1.0))
    col = (hot[:, None] * (1 - 0.40 * np.abs(us) ** 2))[:, :, None].repeat(3, 2)
    lift = np.interp(zs, (5.5, 5.8, 6.3, 6.6), (0.050, 0.090, 0.085, 0.055))[:, None]
    add("glow", T.sheet(front(zs[:, None], us * 0.92, lift), 24, 0.0, ref=(0, 0.2, 5.0), col=col), auto=True)
    ed = [3.40, 3.78, 4.16, 4.54, 4.92, 5.28, 5.60, 5.86, 6.10, 6.36, 6.62, 6.90]
    gp = [0.0, 0.11, 0.16, 0.21, 0.26, 0.29, 0.25, 0.10, 0.15, 0.17, 0.16, 0.0]
    us = np.array([-1, -0.80, -0.40, 0, 0.40, 0.80, 1])
    sh = 1 - np.abs(us) ** 1.7
    for i in range(len(ed) - 1):
        z0, z1 = ed[i], ed[i + 1]
        top, bot = z1 - gp[i + 1] * 0.5 * sh, z0 + gp[i] * 0.5 * sh
        v = np.array([0.0, 0.5, 1.0])[:, None]
        rows = front(top + (bot - top) * v, us * 1.14 * np.ones((3, 1)), (0.085 + 0.040 * np.sin(math.pi * (0.25 + 0.6 * v)) + (0.035 if 5.6 < z0 < 6.5 else 0.0)) * np.ones(7))
        add("belly", T.sheet(rows, 20, 0.055, ref=(0, 0.2, min(z0, 6.3)), angle=28), auto=True)

    # ================================ หัวจระเข้หุ้มเกราะ
    he = S.Sculpt(20, voxel=0.050, adapt=0.30)
    he.add(S.ell((0, -0.62, 7.12), (0.62, 0.74, 0.44)), 0.1, "head")
    he.add(S.ell((0.50, -0.70, 6.98), (0.26, 0.58, 0.30)), 0.14, "head", mir=True)
    he.add(S.ell((0, -1.30, 7.08), (0.50, 0.62, 0.27)), 0.16, "head")
    he.add(S.box((0, -2.02, 7.02), (0.35, 0.98, 0.17), 0.13, (3, 0, 0)), 0.12, "head")
    he.add(S.ell((0, -2.94, 7.00), (0.40, 0.29, 0.21)), 0.12, "head")
    he.add(S.ell((0.15, -3.00, 7.20), (0.12, 0.17, 0.10)), 0.05, "head", mir=True)
    he.cut(S.ell((0.17, -3.10, 7.24), (0.045, 0.08, 0.045)), 0.02, mir=True)
    he.add(S.cone((0.27, -1.18, 7.36), (0.17, -2.72, 7.17), 0.085, 0.060), 0.05, "head", mir=True)         # สันยาวบนจมูก
    for y, r in ((-1.52, 0.15), (-2.18, 0.14), (-2.62, 0.11)):
        he.add(S.ell((0.36 - (abs(y) - 1.5) * 0.03, y, 6.93), (0.11, 0.20, r)), 0.06, "head", mir=True)       # ริมฝีปากเป็นลอน
    he.add(S.ell((0.44, -0.96, 7.50), (0.16, 0.46, 0.14), (9, 0, 13)), 0.05, "head", mir=True)               # สันคิ้ว
    he.cut(S.ell((0.63, -1.08, 7.32), (0.18, 0.30, 0.105), (10, 0, 14)), 0.03, mir=True)
    he.cut(S.box((0, -2.10, 6.66), (0.9, 1.42, 0.20), 0.0, (2, 0, 0)), 0.03)
    clay("head", he, 900, field=False)
    ja = S.Sculpt(4, voxel=0.050, adapt=0.30)
    ja.add(S.box((0, -1.92, 6.70), (0.30, 1.02, 0.085), 0.075, (3, 0, 0)), 0.08, "jaw")
    ja.add(S.ell((0, -2.86, 6.66), (0.31, 0.26, 0.13)), 0.08, "jaw")
    ja.add(S.ell((0.42, -0.98, 6.78), (0.15, 0.52, 0.17), (5, 0, -8)), 0.10, "jaw", mir=True)
    clay("jaw", ja, 380, field=False)
    add("glow", T.sheet([[(x, y, z + 0.05 * abs(x / 0.3)) for x in (-0.24 * k, 0, 0.24 * k)] for y, z, k in ((-0.86, 6.83, 1.35), (-1.35, 6.805, 1.1), (-2.0, 6.775, 0.95), (-2.72, 6.745, 0.7))], 24, 0.0, ref=(0, -1.8, 6.0),
                        col=np.array([1.0, 0.85, 0.55, 0.25]).repeat(3)[:, None].repeat(3, 1)), bone="jaw")
    add("maw", T.lathe([(0.40, 0.0), (0.0, 0.05)], 24, 8, (0, -0.86, 6.98), axis=(0, -1, -0.15)), bone="head")
    add("glow", S.slab([(-0.24, -0.030), (-0.05, 0.020), (0.21, 0.075), (0.15, -0.012), (-0.03, -0.055)], 0.12, 24, "yz").xform(S.rot_xyz((6, 0, -14)), (0.545, -1.075, 7.320)), bone="head", mir=True)
    # ---- เขี้ยวผลึก: เหลี่ยมเจียระไน บางซี่หัก
    def fang(x, y, z, l, r, up, bn, broke=0.0):
        k = 1 - broke
        pr = [(r * 0.72, -0.05), (r, l * 0.20), (r * 0.78, l * 0.46 * (k + 0.2)), (r * 0.30 if broke else 0.0, l * k)]
        add("fang", T.lathe(pr, 21, 5, (x, y, z), axis=(0.16 if x > 0 else -0.16 if x < 0 else 0, -0.05, up), angle=10), bone=bn)

    for sx in (1, -1):
        for i, (y, l) in enumerate(((-3.02, 0.30), (-2.78, 0.44), (-2.48, 0.26), (-2.20, 0.40), (-1.88, 0.24), (-1.55, 0.36), (-1.24, 0.20))):
            x = (0.17, 0.33, 0.33, 0.35, 0.36, 0.41, 0.46)[i]
            fang(x * sx, y, 6.90, l, 0.055 + l * 0.085, -1, "head", 0.45 if (sx, i) in ((1, 3), (-1, 1), (-1, 5)) else 0.0)
        for i, (y, l) in enumerate(((-2.96, 0.22), (-2.63, 0.48), (-2.34, 0.22), (-2.04, 0.32), (-1.72, 0.20), (-1.40, 0.28))):
            x = (0.13, 0.315, 0.29, 0.30, 0.31, 0.35)[i]
            fang(x * sx, y, 6.76, l, 0.050 + l * 0.080, 1, "jaw", 0.5 if (sx, i) in ((1, 1), (-1, 3)) else 0.0)
    # ---- สันเขา-เกล็ดเป็นมงกุฎธรรมชาติ
    bk = V(0, 1, 0.1)
    add("crest", thorn((0, -0.42, 7.44), (0, 0.30, 1), bk, 1.32, 0.20, 0.20, 0.34), bone="head")
    for x, y, z, L, ox, oy in ((0.25, -0.40, 7.40, 1.10, 0.24, 0.36), (0.46, -0.32, 7.28, 0.94, 0.52, 0.46), (0.60, -0.22, 7.10, 0.76, 0.86, 0.62), (0.66, -0.16, 6.90, 0.56, 1.25, 0.80)):
        add("crest", thorn((x, y, z), (ox, oy, 1), bk, L, 0.155, 0.155, 0.32), bone="head", mir=True)
    add("crest", thorn((0, -0.86, 7.44), (0, 0.55, 1), bk, 0.50, 0.12, 0.13, 0.3), bone="head")
    add("crest", thorn((0.22, -0.78, 7.42), (0.25, 0.55, 1), bk, 0.40, 0.10, 0.11, 0.3), bone="head", mir=True)

    # ---- เขาคิ้ว + หนามมุมกราม
    for x, y, z, d, L in ((0.50, -1.12, 7.58, (0.42, 0.55, 0.62), 0.40), (0.55, -0.82, 7.56, (0.55, 0.60, 0.60), 0.52)):
        add("crest", thorn((x, y, z), d, bk, L, 0.095, 0.10, 0.25), bone="head", mir=True)
    add("crest", thorn((0.56, -0.62, 6.86), (0.95, 0.55, -0.25), (0, 1, 0.3), 0.46, 0.10, 0.12, 0.25, (20, 3)), bone="jaw", mir=True)
    # ================================ เกราะเกล็ดหลัง สองแถวบรรจบเป็นใบเลื่อยที่หาง
    def back(z, deg, off=0.0):
        a = math.radians(deg)
        d = A._n((math.sin(a), math.cos(a), float(np.interp(z, (5.2, 6.0, 6.8), (0.0, 0.7, 0.9)))))
        return np.array(T.land(core, V(0, yc(z) + 0.1, z) + d * 2.4, -d, off)), d

    for i, (z, L) in enumerate(((6.88, 0.52), (6.62, 0.62), (6.30, 0.74), (5.95, 0.86), (5.52, 0.92), (5.04, 0.88), (4.56, 0.80), (4.10, 0.72), (3.68, 0.66))):
        for sg in (1, -1):
            p, d = back(z, 17 * sg)
            add("scute", thorn(p - d * 0.04, d * 1.0 + V(0, 0, 0.18), (0, -0.25, -1), L * 0.62, 0.21 * L + 0.05, 0.42 * L + 0.05, 0.30, (20, 3), mid=0.42), auto=True)
    for i, s in enumerate(np.linspace(0.45, 7.5, 12)):
        c, t, n, r = tail_at(s)
        L = 0.80 - 0.50 * (s / 7.5) ** 1.2
        sp = 17 * max(0.0, 1 - s / 3.0)
        for sg in ((1, -1) if sp > 1 else (0,)):
            a = math.radians(sp * sg)
            u = n * math.cos(a) + X * math.sin(a)
            add("scute", thorn(c + u * r * 0.98, u + t * 0.25, t, L * 0.70, 0.18 * L + 0.04, 0.42 * L + 0.04, 0.35, (20, 3), mid=0.42), auto=True)
    # ---- เกล็ดนูนรอง: ข้างคอ สีข้าง และสองแนวข้างสันหลัง
    def grid(rows, w, l, h, down=(0, 0.25, -1), tz=0.0):
        """rows = [(z, [มุมจากด้านหน้า, ...]), ...] วางทั้งสองข้าง"""
        z = np.array([q for q, a in rows for _ in a])
        a = np.radians([v for _, a in rows for v in a])
        c = np.stack([np.zeros(len(z)), [yc(v) + 0.05 for v in z], z], -1)
        d = np.stack([np.sin(a), -np.cos(a), np.full(len(z), tz)], -1)
        m1 = np.array([-1, 1, 1])
        k = 1 + 0.18 * np.sin(np.arange(len(z)) * 2.4)
        for sx in (1, -1):
            add("stud", studs(core, c * (m1 if sx < 0 else 1), d * (m1 if sx < 0 else 1), down, w * k, l * k, h * k), auto=True)

    grid([(6.84, (74, 100, 126)), (6.60, (62, 87, 113, 138)), (6.35, (72, 98, 124)), (6.08, (60, 85, 111, 137)), (5.84, (98, 124))], 0.150, 0.34, 0.075, tz=0.15)
    grid([(4.30, (60, 80, 100)), (4.02, (50, 70, 90, 110)), (3.74, (60, 80, 100, 120))], 0.165, 0.38, 0.080)
    grid([(5.62, (140, 156)), (5.28, (132, 148)), (4.94, (124, 140, 157)), (4.60, (116, 132, 149)), (4.26, (124, 141, 158)), (3.94, (133, 150))], 0.175, 0.42, 0.105)
    limb = {}
    for bn in ("thigh.L", "upperarm.L", "foot.L"):                                                       # แขนขา: ฉายเฉพาะก้อนของตัวเอง
        limb[bn] = S.Sculpt(0)
        for p_, k, op, b2 in b.items:
            if op == "+" and b2 == bn:
                limb[bn].add(p_, k)
    ax_ = lambda a, b2, t: a + (b2 - a) * t
    for bn, A0, A1, ts, degs, w, l, h in (("thigh.L", HP, KN, (0.62, 0.84), (-62, -30, 2, 34, 66), 0.165, 0.36, 0.080), ("upperarm.L", SH, EL, (0.60, 0.82), (-60, -25, 10, 45, 80), 0.130, 0.30, 0.060)):
        dn = A._n(A1 - A0)
        o0 = A._n(V(1, -0.2, 0.3) - dn * float(V(1, -0.2, 0.3) @ dn))
        o1 = np.cross(dn, o0)
        cs = [ax_(A0, A1, t) for i, t in enumerate(ts) for _ in degs[i % 2:]]
        ds = [o0 * math.cos(math.radians(g - 16 * (i % 2))) + o1 * math.sin(math.radians(g - 16 * (i % 2))) for i, t in enumerate(ts) for g in degs[i % 2:]]
        c = studs(limb[bn], cs, ds, dn, w, l, h)
        for sx in (1, -1):
            add("stud", c if sx > 0 else c.mirrored(), auto=True)
    c = studs(limb["foot.L"], [(1.17 + x, y, 0.10) for x, y in ((-0.20, -0.86), (0.0, -0.94), (0.20, -0.86), (0.0, -0.62), (-0.18, -0.50), (0.18, -0.50))], [(0, 0, 1)] * 6, (0, -1, -0.1), 0.085, 0.24, 0.07)
    for sx in (1, -1):
        add("stud", c if sx > 0 else c.mirrored(), auto=True)
    # แผ่นเกราะคาดหาง
    for i, (s0, s1) in enumerate(((0.10, 1.15), (1.00, 2.00), (1.85, 2.85), (2.70, 3.70), (3.55, 4.50), (4.35, 5.25), (5.10, 6.00), (5.85, 6.70))):
        us = np.array([-1, -0.88, -0.45, 0, 0.45, 0.88, 1])
        P = []
        for v in (0.0, 0.82, 1.0):
            row = []
            for u in us:
                c, t, n, r = tail_at(s0 + (s1 - s0) * v)
                a = math.radians(112 * u)
                rr = r + 0.025 + 0.075 * v
                row.append(c + X * math.sin(a) * rr + n * math.cos(a) * rr + t * 0.14 * (1 - abs(u) ** 1.6) * v)
            P.append(row)
        add("plate", T.sheet(P, 20, 0.05, 1, rim=(0, 1, 0, 0), ref=tail_at((s0 + s1) / 2)[0], angle=36), auto=True)

    # ================================ เกราะบ่า + โซ่สมอ + โคมถนนที่จมน้ำ
    out = V(0.7071, 0, 0.7071)
    for sd, sx in ((".L", 1), (".R", -1)):
        mm = V(sx, 1, 1)
        for s0, ln, r0, r1, pt, bg, bn in ((-0.42, 0.86, 0.62, 0.90, 0.20, 0.08, {"shoulder": 0.8, "upperarm": 0.2}), (0.24, 0.62, 0.58, 0.74, 0.16, 0.05, {"shoulder": 0.35, "upperarm": 0.65}), (0.72, 0.46, 0.50, 0.60, 0.12, 0.03, {"upperarm": 1.0})):
            bw = {k + sd: v for k, v in bn.items()}
            pl = T.lame(SH * mm, ARM * mm, out * mm, s0, ln, r0, r1, 20, 22 if s0 < 0 else 1, 0.05, 108, pt, bg, rim=(0.045, 0.10))
            for path in (((0.92, 0.36), (0.66, 0.40), (0.52, 0.34), (0.30, 0.43), (0.10, 0.38)), ((0.92, 0.66), (0.70, 0.60), (0.55, 0.67), (0.36, 0.61)), ((0.56, 0.35), (0.50, 0.26), (0.66, 0.20))) if s0 < 0 else (((0.9, 0.58), (0.55, 0.52), (0.35, 0.59), (0.05, 0.52)),) if s0 < 0.5 else ():
                add("gold", crack_on(pl, 3, 7, path, out * mm, 0.034), bone=bw)
            add("pauldron", pl, bone=bw)
        for i, (a, L) in enumerate(((-52, 0.62), (-14, 0.86), (26, 0.78), (62, 0.56))):                            # หนามเกล็ดบนบ่า
            t = math.radians(a)
            d = out * math.cos(t) + V(0, 1, 0) * math.sin(t)
            p = SH + ARM * 0.02 + d * 0.76
            add("pauldron", thorn(p * mm, (d + V(0.25, 0.2, 0.45)) * mm, V(0, 1, -0.2), L, 0.15, 0.17, 0.3, (20, 3)), bone="shoulder" + sd)
        for k, p in LAMPS.items():
            q0 = p * mm
            for j in range(2):
                add("chain", link(q0 - V(0, 0, 0.22 + 0.40 * j), (0, 0, -1), (0, 1, 0) if (j + (k == "B")) % 2 else (1, 0, 0), 0.54, 0.34, 0.062), bone=f"lamp{k}1{sd}")
            add("lamp", lamp(q0 - V(0, 0, 0.95), (k, sx) in (("A", 1), ("C", -1)), (0.95, 1.05, 0.85)["ABC".index(k)]), bone=f"lamp{k}2{sd}")
            add("chain", link(q0 + V(0, 0, 0.12), (0, 0, -1), (1, 0, 0) if k != "B" else (0, 1, 0), 0.50, 0.36, 0.070), bone=("shoulder" if k == "C" else "upperarm") + sd)
    # ================================ แขนบน: ปลอกแขนเกล็ด กำปั้นถืออาวุธ
    pt = lambda t: EL + (WR - EL) * t
    rib = lambda a: 1 + 0.07 * abs(math.sin(2.5 * a))
    add("arm", S.loft([dict(c=pt(0.10), r=0.40, dir=FO, wob=rib), dict(c=pt(0.24), r=0.445, dir=FO, wob=rib), dict(c=pt(0.90), r=0.275, dir=FO, wob=rib)], 20, 10), bone="forearm.L", mir=True)
    add("arm", S.loft([dict(c=pt(0.84), r=0.300, dir=FO), dict(c=pt(0.91), r=0.340, dir=FO), dict(c=pt(0.98), r=0.285, dir=FO)], 22, 10), bone="forearm.L", mir=True)
    o = A._n(V(0.45, 0.85, 0.45) - FO * float(V(0.45, 0.85, 0.45) @ FO))
    for t, L in ((0.22, 0.62), (0.46, 0.50), (0.68, 0.36)):
        add("arm", thorn(pt(t) + o * 0.34, o - FO * 0.65, -FO, L, 0.11, 0.15, 0.25, (20, 3)), bone="forearm.L", mir=True)
    B0, Y0 = V(0.7071, 0, 0.7071), V(0, 1, 0)
    qh = lambda al, bb, sd: WR + FO * al + B0 * bb + Y0 * sd
    ha = S.Sculpt(0, voxel=0.050, adapt=0.35)
    ha.add(S.ell(qh(0.28, 0.12, -0.01), (0.18, 0.29, 0.27), (0, 45, 0)), 0.06, "hand.L")
    ha.add(S.cone(WR, qh(0.18, 0.06, 0), 0.19, 0.20), 0.06, "hand.L")
    for i, f in enumerate((-0.225, -0.075, 0.080, 0.225)):
        r = 1.0 if 0 < i < 3 else 0.92
        ha.add(S.cone(qh(0.44, 0.14, f), qh(0.60 * r, 0.0, f), 0.098, 0.088), 0.02, "hand.L")
        ha.add(S.cone(qh(0.60 * r, 0.0, f), qh(0.46 * r, -0.20, f), 0.088, 0.062), 0.02, "hand.L")
    ha.add(S.cone(qh(0.14, 0.03, -0.25), qh(0.36, -0.14, -0.31), 0.095, 0.075), 0.03, "hand.L")
    clay("hand", ha, 260, True, field=False)
    for f in (-0.225, -0.075, 0.080, 0.225):
        add("claw", T.lathe([(0.055, 0.0), (0.0, 0.24)], 3, 4, tuple(qh(0.45, -0.20, f)), axis=tuple(-FO * 0.8 - B0 * 0.35)), bone="hand.L", mir=True)
    for sd in (".R", ".L"):
        for c in blade():
            add("blade", HU.hold(c, BONES, sd), bone="grip" + sd)
    # ================================ แขนล่าง: กรงเล็บเปล่า
    N2 = A._n(np.cross(F2, X))
    if N2[2] > 0:
        N2 = -N2                                                  # ฝ่ามือคว่ำ
    D2 = A._n(np.cross(N2, F2))
    if D2[0] < 0:
        D2 = -D2
    h2 = lambda al, sd, pm=0.0: W2 + F2 * al + D2 * sd + N2 * pm
    add("arm", S.loft([dict(c=E2 + F2 * 0.20, r=0.300, dir=F2, wob=rib), dict(c=E2 + F2 * 0.92, r=0.205, dir=F2, wob=rib)], 20, 9), bone="forearm2.L", mir=True)
    add("arm", S.loft([dict(c=E2 + F2 * 0.88, r=0.215, dir=F2), dict(c=E2 + F2 * 0.95, r=0.245, dir=F2), dict(c=E2 + F2 * 1.02, r=0.205, dir=F2)], 22, 9), bone="forearm2.L", mir=True)
    hb = S.Sculpt(0, voxel=0.045, adapt=0.35)
    hb.add(S.ell(h2(0.20, 0, 0), (0.24, 0.25, 0.13), (-34, 0, 14)), 0.06, "hand2.L")
    for sd, a in ((-0.21, -20), (-0.07, -6), (0.08, 8), (0.21, 22)):
        q = F2 * math.cos(math.radians(a)) + D2 * math.sin(math.radians(a))
        p0 = h2(0.32, sd)
        hb.add(S.cone(p0, p0 + q * 0.24 - N2 * 0.05, 0.082, 0.070), 0.025, "claw2.L")
        hb.add(S.cone(p0 + q * 0.24 - N2 * 0.05, p0 + q * 0.42 + N2 * 0.06, 0.070, 0.056), 0.02, "claw2.L")
        add("claw", T.lathe([(0.060, 0.0), (0.050, 0.12), (0.0, 0.36)], 3, 4, tuple(p0 + q * 0.40 + N2 * 0.05), axis=tuple(q + N2 * 0.75)), bone="claw2.L", mir=True)
    q = A._n(F2 * 0.55 - D2 * 0.75 + N2 * 0.25)
    hb.add(S.cone(h2(0.08, -0.16), h2(0.08, -0.16) + q * 0.26, 0.078, 0.060), 0.03, "hand2.L")
    clay("hand", hb, 230, True, field=False)
    add("claw", T.lathe([(0.055, 0.0), (0.0, 0.32)], 3, 4, tuple(h2(0.08, -0.16) + q * 0.24), axis=tuple(q + N2 * 0.5)), bone="hand2.L", mir=True)

    # ---- เกราะต้นขา
    td = A._n(KN - HP)
    for s0, ln, r0, r1, bn in ((0.10, 0.60, 0.80, 0.80, {"thigh.L": 0.75, "hips": 0.25}), (0.52, 0.56, 0.70, 0.66, {"thigh.L": 1.0})):
        pl = T.lame(HP + V(0.06, -0.06, 0), td, (1, -0.30, 0.2), s0, ln, r0, r1, 20, 1, 0.045, 82, 0.13, 0.04, rim=(0.05, 0.12))
        add("gold", crack_on(pl, 3, 7, ((0.95, 0.42), (0.62, 0.48), (0.45, 0.40), (0.12, 0.47)), V(1, -0.3, 0.2), 0.032), bone=dict(bn), mir=True)
        add("tasset", pl, bone=dict(bn), mir=True)
    # ---- เกราะหน้าแข้ง + หนามเข่า
    sd_ = A._n(AN - KN)
    fr = V(0.18, -1, 0.10)
    for s0, ln, r0, r1, bn in ((-0.10, 0.62, 0.52, 0.45, {"shin.L": 1.0}), (0.44, 0.62, 0.40, 0.33, {"shin.L": 1.0})):
        add("shin", T.lame(KN + V(0, 0.03, 0), sd_, fr, s0, ln, r0, r1, 20, 1, 0.045, 88, 0.12, 0.03, rim=(0.05, 0.11)), bone=dict(bn), mir=True)
    add("shin", thorn(KN + A._n(fr) * 0.46 + V(0, 0, 0.06), fr + V(0, 0, 0.75), V(0, 0.5, 1), 0.56, 0.15, 0.17, 0.25, (20, 3)), bone="shin.L", mir=True)
    # ================================ เข็มขัด + ผ้านุ่งผืนน้ำดำ
    add("belt", S.loft([dict(c=(0, 0.08, 3.12), r=(1.02, 0.96)), dict(c=(0, 0.06, 3.24), r=(1.10, 1.04)), dict(c=(0, 0.05, 3.40), r=(1.09, 1.03)), dict(c=(0, 0.03, 3.50), r=(1.02, 0.97))], 20, 16, bones=None), bone="hips")
    add("belt", S.loft([dict(c=(0, 0.06, 3.29), r=(1.125, 1.065)), dict(c=(0, 0.055, 3.345), r=(1.125, 1.065))], 22, 16, cap=(False, False)), bone="hips")
    add("belt", T.lathe([(0.36, -0.06), (0.33, 0.07), (0.25, 0.10), (0.20, 0.17), (0.0, 0.24)], 22, 9, (0, -1.00, 3.32), axis=(0, -1, 0.06), fslots=[22, 22, 20, 24]), bone="hips")
    CF, CL, CR = ["clothF1", "clothF2", "clothF3"], [f"clothS{i}.L" for i in (1, 2, 3)], [f"clothS{i}.R" for i in (1, 2, 3)]
    vs = np.array([0, 0.25, 0.50, 0.55, 0.72, 0.775, 0.915, 1.0])
    crest_ = lambda u, v, ph: (0.20 * np.cos(3 * math.pi * u + ph + 5.0 * v) + 0.06 * np.cos(7 * math.pi * u)) * np.clip((v - 0.2) / 0.8, 0, 1)      # ยอดคลื่นไล่ลงชาย

    def water(fn, ch, ref):
        """ผืนผ้านุ่ง: แถวแคบ 3 แถวเป็นเส้นฟองคลื่น"""
        P = np.array([[fn(u, v) for u in np.linspace(0, 1, 9)] for v in vs])
        c = T.sheet(P, 23, 0.035, None, both=True, ref=ref, w=T.chain_w(["hips"] + ch, np.repeat(vs[:, None], 9, 1)), inner=5, lip=8, angle=60)
        nf = (len(vs) - 1) * 8
        for r in (2, 4, 6):
            for i in range(8):
                c.fslot[r * 8 + i] = c.fslot[nf + r * 8 + i] = 8
        return c

    def panel(u, v):
        x = 2 * u - 1
        return ((0.60 + 0.20 * v) * x, -0.95 - 0.24 * math.sin(math.pi * 0.5 * v) + 0.12 * x * x + 0.09 * math.sin(3 * math.pi * x + 0.4) * v, 3.26 - 2.50 * v - float(crest_(u, v, 0.3)))

    add("cloth", water(panel, CF, (0, 0, 2.5)))
    for sx, ch in ((1, CL), (-1, CR)):
        def side(u, v, sx=sx):
            t = math.radians(-8 + 76 * u)
            rr = 1.05 + 0.44 * v + 0.10 * math.sin(4.2 * math.pi * u + 0.6) * v
            return (sx * rr * math.cos(t), 0.08 + rr * math.sin(t) * 0.96, 3.26 - 2.42 * v - float(crest_(u, v, 1.1 + sx)))
        add("cloth", water(side, ch, (0, 0.1, 2.5)))

    # ================================ ลายแตกทองบนเกล็ดดำ
    vein = (((1.0, -0.9, 5.5), (0.5, 0.2, -1), 1.3, 0.040, 2), ((-0.9, -0.9, 5.7), (-0.6, 0.2, -1), 1.5, 0.042, 2), ((0.9, 1.1, 5.4), (0.3, 0, -1), 1.7, 0.044, 2), ((-0.7, 1.2, 5.0), (-0.4, 0, -1), 1.5, 0.042, 2),
            ((1.7, -0.3, 2.9), (0.0, -0.4, -1), 1.2, 0.040, 1), ((-1.7, -0.3, 2.7), (0.1, 0.3, -1), 1.3, 0.040, 1), ((1.5, 0.3, 1.5), (0, -0.2, -1), 0.8, 0.032, 0), ((-1.5, -0.2, 1.4), (0, 0.2, -1), 0.8, 0.032, 0),
            ((2.1, -0.4, 5.0), (0.6, 0, -0.7), 0.9, 0.034, 1), ((-2.1, -0.4, 5.1), (-0.6, 0, -0.7), 1.0, 0.034, 1), ((0.9, 1.3, 3.2), (0.0, 1, -0.6), 1.2, 0.038, 1), ((-0.6, -0.1, 6.5), (-0.3, 0.6, -1), 0.9, 0.034, 1))
    main = cracks(b, [(p, t, L, 11 + i, r, 7) for i, (p, t, L, r, br) in enumerate(vein)])
    twig = []
    for i, (_, _, L, r, br) in enumerate(vein):
        pts = main[i][1]
        for k in range(br):                                                     # กิ่งแตกออกข้าง
            j = 2 + 2 * k
            tt = pts[j] - pts[j - 1]
            twig.append((pts[j], np.cross(tt, b.grad(np.asarray([pts[j]], np.float32))[0]) * (1 if k % 2 else -1) + tt * 0.4, L * 0.36, 40 + i * 3 + k, r * 0.75, 4))
    for c, _ in main + cracks(b, twig):
        add("gold", c, auto=True)
    for c, _ in cracks(he, [((x0, y0, 7.6), td_, L, 70 + i, 0.030, 6) for i, (y0, x0, L, td_) in enumerate(((-1.35, 0.20, 1.0, (0.12, -1, 0)), (-0.70, -0.30, 0.8, (-0.5, -1, 0)), (-2.3, -0.18, 0.6, (0.2, 1, 0))))]):
        add("gold", c, bone="head")
    print("ชิ้นส่วน", cnt, "รวม", sum(cnt.values()))
    return m


class Warlord(T.Giant):
    """ยักษ์สี่แขน: แขนคู่ล่างแก้ IK เองผ่าน Flow.over
    rh2/lh2 = ตำแหน่งข้อมือ (ขวา, หน้า, บน) เทียบกึ่งกลางไหล่คู่ล่าง  ra2/la2 = ทิศนิ้ว  rn2/ln2 = ทิศฝ่ามือ  re2/le2 = ทิศศอก (ตัวใหญ่ = พิกัดโลก)"""

    TURN = (("rw", "ra"), ("lw", "la"), ("ra2", "rn2"), ("la2", "ln2"))

    def __init__(self, rig, toe, heel):
        super().__init__(rig, toe, heel)
        h, t = rig.head, rig.tail
        self.mid2 = (h("upperarm2.L") + h("upperarm2.R")) / 2
        self.r2, self.got = {}, {}
        for sd in (".L", ".R"):
            u, l, f = A._n(h("forearm2" + sd) - h("upperarm2" + sd)), A._n(h("hand2" + sd) - h("forearm2" + sd)), A._n(t("hand2" + sd) - h("hand2" + sd))
            n = np.cross(f, X)
            self.r2[sd] = (u, l, A._n(np.cross(u, l)), f, A._n(n if n[2] < 0 else -n))
            for i, bn in enumerate(("upperarm2", "forearm2", "hand2")):
                self.over[bn + sd] = lambda D, P, c, sd=sd, i=i: self._arm2(D, P, c, sd, i)

    def _arm2(self, D, P, c, sd, i):
        if i == 0:
            k, s, Dc = sd[1].lower(), self.scale, D["chest"]
            u0, l0, h0, f0, n0 = self.r2[sd]
            mid = P["chest"] + Dc @ (self.mid2 - self.rig.head("chest"))
            _, el, u, l, hg = self._ik(P["upperarm2" + sd], mid + Dc @ (A._rfu(c[k + "h2"]) * s), "upperarm2" + sd, "forearm2" + sd, "hand2" + sd, Dc @ A._rfu(c[k + "e2"]))
            self.got[sd] = (A._frame(u, hg) @ A._frame(u0, h0).T, A._frame(l, hg) @ A._frame(l0, h0).T, A._frame(A._n(Dc @ A._rfu(c[k + "a2"])), Dc @ A._rfu(c[k + "n2"])) @ A._frame(f0, n0).T)
        return self.got[sd][i]

    def pose(self, base=None, **kw):
        up = {k: kw.pop(k) for k in list(kw) if k in ("RH2", "LH2", "RA2", "LA2", "RN2", "LN2", "RE2", "LE2")}
        d = super().pose(base, **kw)
        if up:
            D, P = self.world(*A.Humanoid.solve(self, {k: v for k, v in d.items() if k not in ("two", "gd", "slide")}))
            Dc = D["chest"]
            mid = P["chest"] + Dc @ (self.mid2 - self.rig.head("chest"))
            for k, v in up.items():
                x = A._rfu(v)
                d[k.lower()] = tuple(A._rfu(Dc.T @ (x * self.scale - mid)) / self.scale if k[1] == "H" else A._rfu(Dc.T @ x))
        return d


def flip(d):
    """สลับซ้ายขวาของท่า (รวมแขนคู่ล่าง) หรือของ fk"""
    o = {}
    for k, v in d.items():
        if k[0] == "@":
            k2 = k[:-1] + {"L": "R", "R": "L"}[k[-1]] if k.endswith((".L", ".R")) else k
            o[k2] = (-v[0], v[1], -v[2])
        else:
            k2 = {"r": "l", "l": "r"}[k[0]] + k[1:] if k[0] in "rl" else k
            o[k2] = v if v is None or not hasattr(v, "__len__") else (-v[0], v[1], -v[2]) if k in ("hrot", "chest", "head") else (-v[0], *v[1:])
    return o


def jaw(o=2.0, nk=0.0, side=0.0):
    """อ้าปาก (องศา) + พับคอท่อนบน"""
    return {"@jaw": (0, o, 0), "@neck2": (side, nk, 0)}


def claw(r=0.0, l=None):
    """งอนิ้วมือคู่ล่าง + = กำ  - = กางเหยียด"""
    return {"@claw2.R": (0, r, 0), "@claw2.L": (0, r if l is None else l, 0)}


def whip(yaw, up=0.0):
    """บิดหาง: yaw+ = ปลายไปทางขวาของตัว  up+ = ยก"""
    return {"@" + n: (yaw * (0.7 + 0.1 * i), up * (1.0 if i < 3 else 0.5), 0) for i, n in enumerate(TAIL)}


def base_pose(g):
    n = lambda *v: tuple(x * U for x in v)
    P = lambda base=None, **k: g.pose(base, **{a: (n(*v) if a in ("RH", "LH", "RH2", "LH2", "hip", "rf", "lf") else v) for a, v in k.items()})
    B = P(hip=(0, -0.10, -0.28), hrot=(0, 11, 0), chest=(0, 17, 0), head=(0, -24, 0), rf=(1.18, -0.34, 0), lf=(-1.18, 0.44, 0), rfr=(-16, 0), lfr=(12, 0), rk=(0.35, 1, 0), lk=(-0.35, 1, 0),
          RH=(2.72, 0.95, 3.00), LH=(-2.86, 0.60, 3.25), RW=(0.26, 0.66, 0.70), LW=(-0.34, 0.50, 0.80), RA=(0.30, 0.70, -0.62), LA=(-0.38, 0.74, -0.52), re=(0.9, -0.6, -0.2), le=(-0.9, -0.6, -0.2),
          RH2=(1.40, 2.30, 2.95), LH2=(-1.25, 2.55, 3.15), RA2=(-0.25, 0.85, -0.35), LA2=(0.25, 0.85, -0.35), RN2=(-0.3, 0, -1), LN2=(0.3, 0, -1), RE2=(1, -0.6, -0.5), LE2=(-1, -0.6, -0.5))
    return P, B


def animate(g):
    K, mg = A.K, A.merge
    P, B = base_pose(g)
    g.sub, g.cyc, g.slack = 2, 3, 1.5
    for sd in (".L", ".R"):
        g.solid("thigh" + sd, "shin" + sd, 0.62, tag="leg").solid("shin" + sd, "foot" + sd, 0.38, tag="leg")
        g.solid("upperarm" + sd, "forearm" + sd, 0.34, tag="arm").solid("upperarm2" + sd, "forearm2" + sd, 0.28, tag="arm")
    g.solid("hips", "chest", 0.90, tag="torso").solid("chest", "neck", 0.95, tag="torso")
    g.hang(TAIL, stiff=(170, 64), hang=(210, 150), damp=(30, 18), drift=(0.05, 0.30), limit=(17, 27), ground=(0.62, 0.07), hit=())                     # หางหนัก ลากพื้น
    g.hang(["clothF1", "clothF2", "clothF3"], stiff=(30, 16), hang=(62, 54), damp=(11, 9), drift=(0.05, 0.24), phase=0.6, rad=0.12, limit=(58, 28), hit=("leg",), spill=(0, -1))
    for sd, ph in ((".L", 1.8), (".R", 3.0)):
        g.hang([f"clothS{i}{sd}" for i in (1, 2, 3)], stiff=(34, 18), hang=(62, 54), damp=(11, 9), drift=(0.05, 0.24), phase=ph, rad=0.12, limit=(38, 24), hit=("leg",), spill=(0.85 if sd == ".L" else -0.85, 0.5))
        for i, k in enumerate("ABC"):
            g.hang([f"lamp{k}1{sd}", f"lamp{k}2{sd}"], stiff=(0, 8), hang=(34, 36), damp=(3.4, 3.2), drift=(0.05, 0.12), phase=ph + i, rad=(0.08, 0.24), limit=(62, 34), hit=("arm", "torso"), ref="root", ground=(0.10, 0.34))
    J0 = {**jaw(3), **claw(4)}

    # ================================ ยืนหายใจหนัก ๆ
    def idle(p):
        s, c = math.sin(2 * math.pi * p), math.cos(2 * math.pi * p)
        lag = lambda q: math.sin(2 * math.pi * (p - q))
        d = dict(B)
        d["hip"] = tuple(np.asarray(B["hip"]) + (0.010 * lag(0.1), 0, -0.010 - 0.010 * s))
        d["hrot"] = (0, 11, 1.2 * lag(0.1))
        d["chest"] = (1.5 * lag(0.2), 17 - 2.6 * s, -1.0 * lag(0.1))
        d["head"] = (4.5 * lag(0.3), -24 + 2.6 * lag(0.12), 2 * lag(0.35))
        for k, q, a in (("rh", 0.10, 1), ("lh", 0.16, -1), ("rh2", 0.20, 1), ("lh2", 0.28, -1)):
            d[k] = tuple(np.asarray(B[k]) + (0.010 * a * lag(q), 0.008 * lag(q + 0.2), 0.014 * lag(q)))
        d["fk"] = {**jaw(4 + 4 * lag(0.15), 2 * lag(0.2)), **claw(4 + 9 * lag(0.35), 6 + 10 * lag(0.6)), **whip(1.6 * lag(0.1))}
        return d

    g.func("idle", 2.8, idle)

    # ================================ เดินย่ำ
    def walk(p, d):
        c, q = math.cos(2 * math.pi * p), math.cos(2 * math.pi * (p - 0.10))
        w = math.cos(2 * math.pi * (p - 0.18))
        d["rh"], d["lh"] = tuple(np.asarray(B["rh"]) + (0.02, -0.10 * q, 0.03)), tuple(np.asarray(B["lh"]) + (-0.02, 0.10 * q, 0.03))
        d["rh2"], d["lh2"] = tuple(np.asarray(B["rh2"]) + (0, -0.02 - 0.09 * w, 0.02 * abs(w))), tuple(np.asarray(B["lh2"]) + (0, -0.04 + 0.09 * w, 0.02 * abs(w)))
        e = math.sin(4 * math.pi * p - 1.4)
        d["fk"] = {**jaw(5 + 3 * e, 2 * e), **claw(10 + 4 * w, 10 - 4 * w), **whip(2.6 * math.sin(2 * math.pi * (p - 0.05)))}
        return d

    T.march(g, "move", 1.40, mg(B, head=(0, -10, 0)), stride=0.60, lift=0.13, duty=0.62, lean=13, bob=0.030, sway=0.034, twist=7, roll=4, width=0.232, toe=30, over=walk, sink=0.03)

    # ================================ moonblade: เก็บดาบขวาไปหลังไหล่ -> กวาดเสี้ยวจันทร์เต็มวงขวาไปซ้าย
    GL = dict(LH=(-2.20, 2.35, 4.25), LW=(0.10, 0.20, 1.0), LA=(-0.25, 0.95, 0.0))                       # ดาบซ้ายตั้งการ์ด
    m1 = P(B, hip=(0.22, -0.32, -0.50), hrot=(-26, 9, 5), chest=(-30, 12, 8), head=(48, -18, -8), RH=(3.10, -0.75, 5.35), RW=(0.62, -0.38, 0.68), RA=(0.55, 0.80, 0.0), re=(0.9, -0.5, 0.1), **GL,
           RH2=(1.75, 1.05, 3.05), LH2=(-0.55, 2.75, 3.75), LA2=(0.05, 0.95, 0.15), rf=(1.38, -0.90, 0), rfr=(-46, 0), lf=(-1.15, 0.72, 0), lfr=(2, 0))
    m2 = P(m1, hip=(0.28, -0.42, -0.60), hrot=(-32, 9, 6), chest=(-38, 11, 11), head=(60, -17, -10), RH=(2.95, -1.40, 5.95), RW=(0.46, -0.52, 0.72), RA=(0.72, 0.66, 0.05))
    s1 = P(B, hip=(0.06, 0.18, -0.62), hrot=(-6, 16, 0), chest=(-4, 20, 2), head=(8, -26, 0), RH=(2.85, 2.55, 3.55), RW=(0.62, 0.78, -0.08), RA=(-0.78, 0.62, 0), re=(0.8, -0.3, 0.5), LH=(-2.75, 1.05, 4.45), LW=(-0.2, 0.0, 1), LA=(-0.8, 0.5, 0),
           RH2=(1.85, 1.55, 2.90), LH2=(-1.45, 2.10, 3.35), rf=(1.30, -0.40, 0.10), rfr=(-26, 18), lf=(-1.18, 0.74, 0), lfr=(8, 0))
    s2 = P(s1, hip=(-0.04, 0.42, -0.66), hrot=(18, 17, -3), chest=(24, 21, -5), head=(-34, -28, 2), RH=(0.62, 4.10, 3.05), RW=(-0.22, 0.97, -0.10), RA=(-0.97, -0.22, 0), re=(0.8, 0.1, 0.6), LH=(-3.10, -0.25, 4.65), LW=(-0.35, -0.35, 0.9), LA=(-0.8, -0.5, 0.1),
           RH2=(1.65, 2.05, 2.60), LH2=(-1.95, 0.95, 3.10), rf=(1.22, 0.10, 0), rfr=(-10, 0), lfr=(16, 0))
    s3 = P(s2, hip=(-0.14, 0.36, -0.62), hrot=(36, 14, -5), chest=(44, 16, -11), head=(-62, -22, 6), RH=(-1.95, 2.95, 3.45), RW=(-0.95, 0.22, 0.10), RA=(-0.22, -0.95, 0.08), re=(0.4, 0.8, 0.5), LH=(-2.70, -1.35, 4.70), LW=(-0.2, -0.6, 0.8), LA=(-0.5, -0.8, 0.0), lfr=(28, 0))
    s4 = P(s3, hip=(-0.16, 0.32, -0.56), hrot=(40, 12, -6), chest=(50, 13, -13), head=(-68, -18, 7), RH=(-2.25, 1.80, 4.15), RW=(-0.80, -0.45, 0.35), RA=(0.42, -0.88, 0.12))
    mr = P(B, hip=(-0.04, 0.06, -0.40), hrot=(16, 12, -1), chest=(16, 17, -3), head=(-24, -22, 2), RH=(1.55, 2.60, 3.55), RW=(-0.15, 0.70, 0.70), RA=(-0.2, 0.7, -0.7), LH=(-2.90, 0.10, 3.60), rf=(1.20, -0.10, 0.10), rfr=(-12, 14), lf=(-1.18, 0.56, 0), lfr=(18, 0))
    g.clip("moonblade", [K(0, base=B, fk={**J0, **whip(0)}), K(0.48, "io", base=m1, fk={**jaw(8, -4), **claw(14, -10), **whip(-4)}), K(0.76, "out", base=m2, fk={**jaw(12, -6), **claw(20, -14), **whip(-6)}),
                         K(0.98, "lin", base=P(m2, hip=(0.30, -0.46, -0.64), chest=(-41, 11, 12), RH=(2.88, -1.58, 6.05)), fk={**jaw(14, -6), **whip(-7)}), K(1.05, "in", base=s1, fk={**jaw(24, 4), **claw(-8), **whip(4)}), K(1.10, "lin", base=s2, fk={**jaw(28, 6), **whip(9)}),
                         K(1.19, "out", base=s3, fk={**jaw(20, 4), **whip(8)}), K(1.36, "out", base=s4, fk={**jaw(12, 0), **claw(6), **whip(3)}), K(1.50, "io", base=P(s4, chest=(46, 14, -11)), fk={**jaw(8), **whip(0)}), K(1.86, "io", base=mr, fk=jaw(5)), K(2.27, "io", base=B, fk=J0)])

    # ================================ crosscut: ชูดาบคู่ -> ฟันทแยงขวาลงซ้าย ค้างสั้น ๆ -> ฟันทแยงซ้ายลงขวา เป็นกากบาท
    x1 = P(B, hip=(0.10, -0.38, -0.30), hrot=(-12, 0, 3), chest=(-16, -4, 5), head=(24, -2, -6), RH=(2.55, -0.35, 6.55), RW=(0.35, -0.55, 0.76), RA=(0.30, 0.80, 0.50), re=(1, -0.2, 0.3), LH=(-2.60, 0.10, 6.05), LW=(-0.35, -0.45, 0.82), LA=(-0.30, 0.85, 0.40), le=(-1, -0.2, 0.3),
           RH2=(2.05, 1.05, 3.80), LH2=(-2.05, 1.20, 3.80), RA2=(0.35, 0.80, 0.30), LA2=(-0.35, 0.80, 0.30), rf=(1.32, -0.72, 0), rfr=(-32, 0), lf=(-1.20, 0.62, 0), lfr=(8, 0))
    x2 = P(x1, hip=(0.14, -0.48, -0.24), hrot=(-16, -3, 4), chest=(-22, -9, 7), head=(32, 4, -8), RH=(2.10, -1.05, 6.95), RW=(0.20, -0.80, 0.58), RA=(0.25, 0.55, 0.80), LH=(-2.55, -0.45, 6.30))
    h1 = P(B, hip=(-0.02, 0.36, -0.66), hrot=(14, 24, -2), chest=(18, 26, -5), head=(-26, -36, 4), RH=(0.55, 3.85, 2.45), RW=(-0.30, 0.86, -0.42), RA=(-0.70, -0.40, -0.60), re=(0.8, 0.1, 0.6), LH=(-2.75, -0.75, 5.45), LW=(-0.35, -0.60, 0.72), LA=(-0.45, 0.70, 0.55), le=(-0.9, -0.4, 0.3),
           RH2=(1.75, 1.30, 2.55), LH2=(-1.90, 1.15, 3.05), rf=(1.26, -0.30, 0), rfr=(-16, 20), lf=(-1.18, 0.74, 0), lfr=(12, 0))
    h1b = P(h1, hip=(-0.10, 0.36, -0.72), hrot=(26, 23, -4), chest=(34, 25, -10), head=(-50, -34, 8), RH=(-1.75, 2.75, 1.90), RW=(-0.92, 0.22, -0.32), RA=(-0.10, -0.80, -0.60), re=(0.4, 0.8, 0.5), LH=(-2.60, -1.60, 5.55), LW=(-0.15, -0.85, 0.50), LA=(-0.35, 0.40, 0.85), lfr=(22, 0))
    h1c = P(h1b, hip=(-0.12, 0.34, -0.70), hrot=(28, 21, -4), chest=(38, 22, -11), head=(-56, -30, 8), RH=(-1.95, 2.25, 2.10), LH=(-2.45, -1.85, 5.70))
    h2 = P(flip(h1), hip=(0.04, 0.62, -0.76), RH=(1.55, 2.35, 2.75), RW=(0.10, 0.85, 0.15), RA=(0.50, -0.10, -0.85), rf=(1.24, 0.22, 0), rfr=(-14, 0), lf=(-1.20, 0.50, 0), lfr=(8, 18))
    h2b = P(flip(h1b), hip=(0.12, 0.60, -0.80), RH=(2.95, -0.55, 3.75), RW=(0.66, -0.25, 0.62), RA=(0.62, -0.20, -0.72), rf=(1.24, 0.22, 0), rfr=(-24, 0), lf=(-1.20, 0.48, 0), lfr=(2, 24))
    h2c = P(h2b, hip=(0.13, 0.56, -0.74), chest=(-38, 22, 11), head=(56, -30, -8), LH=(1.95, 2.15, 2.20))
    xr = P(B, hip=(0.04, 0.16, -0.46), hrot=(-12, 14, 1), chest=(-12, 19, 3), head=(18, -26, -2), LH=(-1.45, 2.65, 3.30), LW=(0.10, 0.75, 0.65), LA=(0.1, 0.6, -0.8), RH=(2.95, 0.20, 3.35), rf=(1.20, -0.08, 0.10), rfr=(-14, 12), lf=(-1.18, 0.46, 0), lfr=(10, 0))
    g.clip("crosscut", [K(0, base=B, fk={**J0, **whip(0)}), K(0.46, "io", base=x1, fk={**jaw(14, -4), **claw(-10), **whip(-3, -2)}), K(0.72, "out", base=x2, fk={**jaw(24, -8), **claw(-16), **whip(-4, -3)}), K(0.94, "lin", base=P(x2, hip=(0.15, -0.52, -0.22), chest=(-24, -11, 8)), fk=jaw(28, -9)),
                        K(1.04, "in", base=h1, fk={**jaw(18, 6), **claw(10), **whip(6)}), K(1.11, "out", base=h1b, fk={**jaw(10, 6), **whip(8)}), K(1.30, "lin", base=h1c, fk={**jaw(8, 4), **whip(4)}), K(1.40, "in", base=h2, fk={**jaw(22, 6), **claw(-8), **whip(-7)}),
                        K(1.48, "out", base=h2b, fk={**jaw(14, 6), **whip(-9)}), K(1.68, "io", base=h2c, fk={**jaw(8, 3), **claw(4), **whip(-3)}), K(2.06, "io", base=xr, fk={**jaw(5), **whip(0)}), K(2.47, "io", base=B, fk=J0)])

    # ================================ palm: ผงะขึ้นเต็มตัว กรงเล็บคู่ล่างชูเหนือหัว -> ตบพื้น
    p1 = P(B, hip=(0.08, -0.36, -0.10), hrot=(-6, -4, 3), chest=(-10, -10, 6), head=(14, 4, -6), RH=(3.35, -0.95, 5.95), LH=(-3.35, -0.45, 4.35), RW=(0.50, -0.55, 0.66), LW=(-0.72, -0.50, 0.42), RA=(0.62, 0.15, -0.75), LA=(-0.55, 0.05, -0.82), re=(0.8, -0.3, 0.6), le=(-0.8, -0.3, 0.6),
           RH2=(1.75, 1.15, 5.95), LH2=(-1.70, 1.55, 5.35), RA2=(0.10, 0.45, 0.88), LA2=(-0.15, 0.62, 0.76), RN2=(-0.25, 0.80, -0.55), LN2=(0.25, 0.75, -0.62), RE2=(1, 0.2, 0.0), LE2=(-1, 0.2, 0.0), rf=(1.28, -0.62, 0), lf=(-1.28, 0.36, 0), rfr=(-26, 0), lfr=(12, 0))
    p2 = P(p1, hip=(0.12, -0.46, -0.02), hrot=(-9, -8, 4), chest=(-15, -17, 9), head=(22, 12, -9), RH=(3.15, -1.45, 6.35), LH=(-3.40, -0.95, 4.60), RH2=(1.70, 0.35, 6.75), LH2=(-1.65, 0.95, 6.05), RA2=(0.12, 0.10, 1), LA2=(-0.15, 0.35, 0.92), RN2=(-0.2, 0.95, -0.2), LN2=(0.2, 0.90, -0.35))
    ph = P(B, hip=(0, 0.42, -1.42), hrot=(0, 45, 0), chest=(0, 34, 0), head=(0, -58, 0), RH=(3.05, 0.10, 3.60), LH=(-3.05, 0.10, 3.60), RW=(0.60, -0.55, 0.55), LW=(-0.60, -0.55, 0.55), RA=(0.70, -0.20, -0.70), LA=(-0.70, -0.20, -0.70), re=(0.7, -0.3, 0.7), le=(-0.7, -0.3, 0.7),
           RH2=(1.02, 3.35, 0.36), LH2=(-1.02, 3.35, 0.36), RA2=(0.08, 1, -0.16), LA2=(-0.08, 1, -0.16), RN2=(0, -0.1, -1), LN2=(0, -0.1, -1), RE2=(1, -0.1, 0.4), LE2=(-1, -0.1, 0.4), rf=(1.34, -0.52, 0), lf=(-1.30, 0.52, 0), rfr=(-22, 18), lfr=(16, 0), rk=(0.7, 1, 0), lk=(-0.7, 1, 0))
    p4 = P(ph, hip=(0, 0.44, -1.50), hrot=(0, 47, 0), chest=(0, 37, 0), head=(0, -54, 0), RH=(3.10, 0.35, 3.05), LH=(-3.10, 0.35, 3.05))
    pr = P(B, hip=(0, 0.14, -0.78), hrot=(0, 26, 0), chest=(0, 26, 0), head=(0, -40, 0), RH2=(1.15, 2.95, 1.55), LH2=(-1.15, 2.95, 1.55), RA2=(-0.05, 0.6, -0.8), LA2=(0.05, 0.6, -0.8), RH=(2.90, 0.55, 3.00), LH=(-2.95, 0.40, 3.05), rf=(1.26, -0.42, 0), lf=(-1.24, 0.48, 0), rfr=(-18, 6))
    g.clip("palm", [K(0, base=B, fk={**J0, **whip(0)}), K(0.50, "io", base=p1, fk={**jaw(12, -6), **claw(20), **whip(3, -4)}), K(0.78, "out", base=p2, fk={**jaw(26, -10), **claw(30), **whip(5, -5)}), K(0.98, "lin", base=P(p2, hip=(0.13, -0.50, 0.0), chest=(-17, -19, 10), RH2=(1.66, 0.15, 6.85), LH2=(-1.60, 0.75, 6.20)), fk={**jaw(30, -11), **claw(34)}),
                    K(1.08, "in", base=ph, fk={**jaw(10, 8), **claw(-12), **whip(0, 6)}), K(1.15, "out", base=p4, fk={**jaw(4, 10), **claw(-16), **whip(0, 9)}), K(1.36, "io", base=ph, fk={**jaw(12, 4), **claw(-8), **whip(0, 2)}), K(1.72, "io", base=pr, fk={**jaw(8, 2), **claw(26), **whip(0, 0)}), K(2.27, "io", base=B, fk=J0)])

    # ================================ crescent: ตวัดเสยขวา เสยซ้าย แล้วฟันกากบาทลง ปล่อยคลื่นเสี้ยวสามลูก
    c0 = P(B, hip=(0.18, -0.30, -0.66), hrot=(-24, 14, 6), chest=(-30, 18, 8), head=(46, -26, -8), RH=(2.95, -1.10, 2.95), RW=(0.55, -0.80, -0.10), RA=(0.35, 0.10, -0.92), re=(0.8, -0.7, 0.2), LH=(-2.30, 2.10, 4.10), LW=(0.05, 0.25, 1), LA=(-0.2, 0.95, 0),
           RH2=(1.75, 1.10, 2.60), LH2=(-0.75, 2.70, 3.35), rf=(1.36, -0.80, 0), rfr=(-42, 0), lf=(-1.16, 0.66, 0), lfr=(2, 0))
    c0h = P(c0, hip=(0.22, -0.36, -0.74), hrot=(-28, 15, 7), chest=(-36, 19, 10), head=(54, -27, -9), RH=(2.75, -1.60, 3.00))
    c1m = P(B, hip=(0.06, 0.12, -0.60), hrot=(-2, 16, 1), chest=(-2, 18, 2), head=(4, -26, 0), RH=(2.10, 3.05, 2.55), RW=(0.10, 0.95, -0.30), RA=(-0.05, 0.30, 0.95), re=(0.8, -0.3, 0.3), LH=(-2.85, 0.35, 3.70), LW=(-0.3, 0.1, 0.95), LA=(-0.7, 0.6, 0), rf=(1.28, -0.50, 0), rfr=(-28, 14), lf=(-1.17, 0.68, 0), lfr=(8, 0))
    c1h = P(c1m, hip=(-0.04, 0.30, -0.34), hrot=(16, 6, -3), chest=(22, 2, -7), head=(-32, -10, 4), RH=(0.95, 2.95, 5.85), RW=(-0.15, 0.62, 0.78), RA=(-0.35, -0.70, 0.62), re=(0.9, 0.0, 0.0), LH=(-3.00, -0.70, 2.95), LW=(-0.55, -0.75, 0.10), LA=(-0.45, 0.10, -0.90), le=(-0.8, -0.7, 0.2), lfr=(14, 0))
    c1f = P(c1h, hip=(-0.10, 0.28, -0.40), hrot=(24, 6, -5), chest=(32, 3, -10), head=(-46, -12, 6), RH=(0.10, 1.90, 6.70), RW=(-0.40, 0.10, 0.92), RA=(-0.35, -0.92, 0.0), LH=(-2.70, -1.35, 2.85), LW=(-0.42, -0.88, 0.10))
    c2m = P(flip(c1m), hip=(-0.02, 0.30, -0.58), RH=(1.70, 1.05, 6.45), RW=(-0.02, -0.10, 1), RA=(0.55, -0.80, -0.05), rf=(1.26, -0.30, 0), rfr=(-20, 14), lf=(-1.18, 0.62, 0), lfr=(12, 0))
    c2h = P(flip(c1h), hip=(0.04, 0.42, -0.30), RH=(1.95, -0.10, 6.75), RW=(0.15, -0.35, 0.92), RA=(0.95, -0.10, 0.10), re=(1, -0.1, 0.2), rf=(1.26, -0.24, 0), rfr=(-24, 10), lf=(-1.18, 0.62, 0), lfr=(6, 0))
    c3w = P(B, hip=(0.0, 0.06, -0.10), hrot=(0, -4, 0), chest=(0, -10, 0), head=(0, 6, 0), RH=(1.55, -0.55, 7.10), LH=(-1.55, -0.55, 7.10), RW=(0.40, -0.70, 0.60), LW=(-0.40, -0.70, 0.60), RA=(0.15, 0.60, 0.78), LA=(-0.15, 0.60, 0.78), re=(1, 0, 0.2), le=(-1, 0, 0.2), RH2=(2.10, 0.95, 3.95), LH2=(-2.10, 0.95, 3.95),
            rf=(1.26, -0.24, 0), rfr=(-20, 0), lf=(-1.20, 0.62, 0), lfr=(12, 0))
    c3h = P(B, hip=(0, 0.60, -0.84), hrot=(0, 30, 0), chest=(0, 32, 0), head=(0, -50, 0), RH=(-0.35, 3.95, 2.35), LH=(0.55, 4.10, 2.75), RW=(-0.55, 0.75, -0.35), LW=(0.55, 0.75, -0.25), RA=(-0.55, -0.10, -0.80), LA=(0.55, -0.05, -0.80), re=(0.9, 0.0, 0.5), le=(-0.9, 0.0, 0.5), RH2=(1.95, 1.60, 2.30), LH2=(-1.95, 1.60, 2.30),
            rf=(1.28, -0.24, 0), rfr=(-18, 24), lf=(-1.20, 0.74, 0), lfr=(12, 0))
    c3f = P(c3h, hip=(0, 0.60, -0.94), hrot=(0, 33, 0), chest=(0, 35, 0), head=(0, -52, 0), RH=(-1.35, 3.10, 1.75), LH=(1.45, 3.30, 2.05), RW=(-0.92, 0.30, -0.15), LW=(0.92, 0.30, -0.05), RA=(-0.20, -0.75, -0.62), LA=(0.20, -0.75, -0.62))
    cr = P(B, hip=(0, 0.16, -0.50), hrot=(0, 18, 0), chest=(0, 22, 0), head=(0, -34, 0), RH=(1.85, 2.70, 2.95), LH=(-1.85, 2.70, 3.05), RW=(0.10, 0.75, 0.65), LW=(-0.10, 0.75, 0.65), rf=(1.22, -0.30, 0), lf=(-1.18, 0.56, 0))
    g.clip("crescent", [K(0, base=B, fk={**J0, **whip(0)}), K(0.46, "io", base=c0, fk={**jaw(8, -2), **claw(12, -8), **whip(-4)}), K(0.80, "out", base=c0h, fk={**jaw(12, -3), **claw(16, -12), **whip(-6)}), K(0.88, "in", base=c1m, fk={**jaw(20, 2), **claw(0), **whip(2)}), K(0.94, "lin", base=c1h, fk={**jaw(26, 0), **claw(-8), **whip(6)}),
                        K(1.06, "out", base=c1f, fk={**jaw(16, 0), **whip(6)}), K(1.20, "lin", base=P(c1f, chest=(34, 4, -11)), fk={**jaw(12), **whip(4)}), K(1.28, "in", base=c2m, fk={**jaw(20, 2), **whip(-3)}), K(1.34, "lin", base=c2h, fk={**jaw(26), **whip(-6)}), K(1.52, "out", base=c3w, fk={**jaw(28, -6), **claw(-14), **whip(0, -4)}),
                        K(1.70, "lin", base=P(c3w, hip=(0, 0.0, -0.04), chest=(0, -14, 0), RH=(1.45, -0.85, 7.15), LH=(-1.45, -0.85, 7.15)), fk={**jaw(32, -8), **whip(0, -5)}), K(1.79, "in", base=c3h, fk={**jaw(14, 6), **claw(8), **whip(0, 6)}), K(1.87, "out", base=c3f, fk={**jaw(6, 8), **whip(0, 7)}),
                        K(2.06, "io", base=P(c3f, hip=(0, 0.56, -0.88)), fk={**jaw(8, 4), **whip(0, 1)}), K(2.40, "io", base=cr, fk={**jaw(6), **claw(6), **whip(0, 0)}), K(2.80, "io", base=B, fk=J0)])

    def shake(t0, n, base, amp, fk, grow=None, **mv):
        """คีย์สั่นถี่ทุก 2 เฟรม: ขากรรไกรกับหัวสั่น  amp = องศาหัว  grow = ท่าปลายทางที่ค่อย ๆ เลื่อนไปหา"""
        out = []
        for i in range(n):
            q, sg = (i + 1) / n, 1 if i % 2 else -1
            d = {k: (v if grow is None or grow.get(k) is None or v is None else tuple(np.asarray(v, float) * (1 - q) + np.asarray(grow[k], float) * q)) for k, v in base.items()}
            hd, cc = d["head"], d["chest"]
            d["head"], d["chest"] = (hd[0] + 1.6 * amp * sg, hd[1] + 0.5 * amp * sg, hd[2] + amp * sg), (cc[0] - 0.5 * amp * sg, cc[1], cc[2] - 0.4 * amp * sg)
            f = dict(fk)
            f["@jaw"] = (0, fk["@jaw"][1] + 1.3 * amp * sg, 0)
            out.append(K(t0 + 0.0667 * (i + 1), "lin", base=d, fk=f))
        return out

    # ================================ eclipse: หมอบเก็บแรง -> ยืดสุดตัว อ้าปากใส่ฟ้า สูดแสงทั้งลาน -> งับดับแสง
    e0 = P(B, hip=(0, -0.12, -0.92), hrot=(0, 26, 0), chest=(0, 32, 0), head=(0, -20, 0), RH=(2.15, 2.10, 2.55), LH=(-2.15, 2.10, 2.55), RW=(0.20, 0.50, 0.85), LW=(-0.20, 0.50, 0.85), RH2=(0.75, 2.55, 2.55), LH2=(-0.75, 2.55, 2.55), RA2=(-0.7, 0.6, -0.1), LA2=(0.7, 0.6, -0.1),
           rf=(1.26, -0.40, 0), lf=(-1.26, 0.36, 0), rfr=(-18, 0), lfr=(16, 0))
    e1 = P(B, hip=(0.10, -0.24, 0.02), hrot=(-9, -6, 4), chest=(-14, -16, 8), head=(12, -30, -4), RH=(3.10, -1.35, 6.60), LH=(-3.75, 0.10, 4.45), RW=(0.62, -0.52, 0.58), LW=(-0.90, -0.30, 0.28), RA=(0.66, 0.20, -0.72), LA=(-0.22, -0.18, -0.95), re=(0.7, -0.5, -0.4), le=(-0.7, -0.6, 0.4),
           RH2=(2.45, 1.45, 4.35), LH2=(-2.05, 1.60, 3.45), RA2=(0.45, 0.78, 0.42), LA2=(-0.35, 0.92, 0.08), RN2=(-0.45, 0.45, -0.75), LN2=(0.45, 0.10, -0.88), RE2=(0.7, -0.7, -0.4), LE2=(-0.7, -0.7, -0.4), rf=(1.30, -0.62, 0), lf=(-1.30, 0.46, 0), rfr=(-28, 0), lfr=(10, 0))
    e2 = P(e1, hip=(0.12, -0.32, 0.08), hrot=(-11, -9, 5), chest=(-18, -23, 10), head=(14, -38, -5), RH=(2.90, -1.85, 6.95), LH=(-3.75, -0.45, 4.75), RH2=(2.50, 1.15, 4.75), LH2=(-2.20, 1.35, 3.75))
    e3 = P(B, hip=(0, 0.36, -0.86), hrot=(0, 28, 0), chest=(0, 36, 0), head=(0, -36, 0), RH=(0.95, 3.10, 3.65), LH=(-0.95, 3.25, 4.05), RW=(-0.62, 0.35, 0.70), LW=(0.62, 0.35, 0.70), RA=(0.25, 0.92, -0.20), LA=(-0.25, 0.92, -0.20), RH2=(0.95, 2.95, 2.20), LH2=(-0.95, 2.95, 2.20), RA2=(-0.7, 0.7, 0.0), LA2=(0.7, 0.7, 0.0),
           rf=(1.28, -0.40, 0), lf=(-1.28, 0.44, 0), rfr=(-18, 10), lfr=(16, 0))
    em = P(B, hip=(0.02, 0.10, -0.42), hrot=(-2, 13, 1), chest=(-3, 14, 2), head=(3, -38, 0), RH=(2.75, 1.95, 5.05), LH=(-2.95, 2.05, 4.55), RW=(0.05, 0.15, 0.98), LW=(-0.05, 0.15, 0.98), RA=(0.70, 0.70, -0.10), LA=(-0.70, 0.70, -0.10), re=(0.9, -0.5, 0.1), le=(-0.9, -0.5, 0.1),
           RH2=(1.75, 2.35, 3.25), LH2=(-1.75, 2.35, 3.05), RA2=(-0.2, 0.95, 0.1), LA2=(0.2, 0.95, 0.1), rf=(1.28, -0.50, 0), lf=(-1.28, 0.44, 0), rfr=(-22, 4), lfr=(14, 0))
    e4 = P(e3, hip=(0, 0.38, -0.98), hrot=(0, 31, 0), chest=(0, 40, 0), head=(0, -32, 0))
    er = P(B, hip=(0, 0.06, -0.52), hrot=(0, 17, 0), chest=(0, 21, 0), head=(0, -30, 0), RH=(2.45, 1.75, 3.20), LH=(-2.50, 1.65, 3.30), rf=(1.22, -0.36, 0), lf=(-1.20, 0.44, 0))
    g.clip("eclipse", [K(0, base=B, fk={**J0, **whip(0)}), K(0.34, "io", base=e0, fk={**jaw(1, 8), **claw(26), **whip(0, 2)}), K(0.70, "out3", base=e1, fk={**jaw(34, -12), **claw(24), **whip(5, -3)}),
                       *shake(0.70, 11, e1, 1.6, {**jaw(42, -16), **claw(34), **whip(7, -4)}, grow=e2), K(1.51, "in", base=em, fk={**jaw(26, 0), **claw(10), **whip(0, 2)}), K(1.57, "out", base=e3, fk={**jaw(0, 12), **claw(20), **whip(0, 5)}), K(1.64, "out", base=e4, fk={**jaw(0, 14), **claw(26), **whip(0, 6)}),
                       K(1.86, "io", base=P(e4, hip=(0, 0.36, -0.94)), fk={**jaw(1, 12), **whip(0, 1)}), K(2.20, "io", base=er, fk={**jaw(8, 2), **claw(6), **whip(0, 0)}), K(2.67, "io", base=B, fk=J0)])

    # ================================ devour: ปักกรงเล็บลงพื้น หมอบอ้าปากกว้าง สูดเงาเข้าหา แล้วงับ
    v0 = P(B, hip=(0, -0.30, -0.16), hrot=(0, 0, 0), chest=(0, 0, 0), head=(0, -10, 0), RH2=(1.55, 1.95, 4.95), LH2=(-1.55, 1.95, 4.95), RA2=(0.10, 0.60, 0.80), LA2=(-0.10, 0.60, 0.80), RN2=(0, 0.8, -0.6), LN2=(0, 0.8, -0.6), RH=(3.05, -0.55, 4.60), LH=(-3.05, -0.55, 4.60),
           rf=(1.36, -0.60, 0), lf=(-1.36, 0.50, 0), rfr=(-22, 0), lfr=(18, 0))
    v1 = P(B, hip=(0, 0.10, -1.36), hrot=(0, 38, 0), chest=(0, 32, 0), head=(0, -64, 0), RH2=(1.75, 2.75, 0.42), LH2=(-1.75, 2.75, 0.42), RA2=(0.25, 1, -0.24), LA2=(-0.25, 1, -0.24), RN2=(0, -0.2, -1), LN2=(0, -0.2, -1), RE2=(1, 0.0, 0.5), LE2=(-1, 0.0, 0.5),
           RH=(3.30, -0.65, 4.35), LH=(-3.30, -0.65, 4.35), RW=(0.55, -0.55, 0.62), LW=(-0.55, -0.55, 0.62), RA=(0.78, 0.10, -0.55), LA=(-0.78, 0.10, -0.55), re=(0.6, -0.4, 0.7), le=(-0.6, -0.4, 0.7), rf=(1.42, -0.62, 0), lf=(-1.42, 0.46, 0), rfr=(-24, 16), lfr=(20, 0), rk=(0.7, 1, 0), lk=(-0.7, 1, 0))
    v2 = P(v1, hip=(0, -0.26, -1.40), hrot=(0, 36, 0), chest=(0, 30, 0), head=(0, -66, 0), RH=(3.15, -1.35, 4.75), LH=(-3.15, -1.35, 4.75))
    v3 = P(v1, hip=(0, 0.62, -1.26), hrot=(0, 38, 0), chest=(0, 34, 0), head=(0, -66, 0), RH=(3.25, -0.10, 3.65), LH=(-3.25, -0.10, 3.65))
    v4 = P(v3, hip=(0, 0.66, -1.32), head=(0, -58, 0))
    vr = P(B, hip=(0, 0.12, -0.76), hrot=(0, 24, 0), chest=(0, 26, 0), head=(0, -40, 0), RH2=(1.45, 2.75, 1.70), LH2=(-1.45, 2.75, 1.70), rf=(1.30, -0.48, 0), lf=(-1.30, 0.46, 0), rfr=(-20, 4))
    g.clip("devour", [K(0, base=B, fk={**J0, **whip(0)}), K(0.42, "io", base=v0, fk={**jaw(6, -6), **claw(-14), **whip(0, -3)}), K(0.62, "in", base=v1, fk={**jaw(16, 6), **claw(6), **whip(0, 4)}), K(0.80, "out", base=v1, fk={**jaw(42, -4), **claw(18), **whip(0, 3)}),
                      *shake(0.80, 21, v1, 1.5, {**jaw(46, -8), **claw(22), **whip(0, 2)}, grow=v2), K(2.28, "in", base=v3, fk={**jaw(0, 12), **claw(16), **whip(0, 4)}), K(2.35, "out", base=v4, fk={**jaw(0, 14), **whip(0, 5)}), K(2.58, "io", base=v3, fk={**jaw(2, 8), **whip(0, 1)}),
                      K(2.86, "io", base=vr, fk={**jaw(8, 0), **claw(24), **whip(0, 0)}), K(3.27, "io", base=B, fk=J0)])

    # ================================ skyfall: ย่อลึก -> ทะยาน ดาบคู่เงื้อหลังหัว -> ปักเขายาวลงพื้นพร้อมน้ำหนักทั้งตัว
    k0 = P(B, hip=(0, -0.42, -1.30), hrot=(0, 38, 0), chest=(0, 30, 0), head=(0, -58, 0), RH=(2.80, -1.25, 2.30), LH=(-2.80, -1.25, 2.30), RW=(0.30, -0.90, 0.30), LW=(-0.30, -0.90, 0.30), RA=(0.50, -0.20, -0.85), LA=(-0.50, -0.20, -0.85), re=(0.7, -0.8, 0.2), le=(-0.7, -0.8, 0.2),
           RH2=(1.65, 2.00, 1.45), LH2=(-1.65, 2.00, 1.45), RA2=(0.1, 0.8, -0.6), LA2=(-0.1, 0.8, -0.6), rf=(1.36, -0.30, 0), lf=(-1.36, 0.10, 0), rfr=(-20, 8), lfr=(20, 8), rk=(0.7, 1, 0), lk=(-0.7, 1, 0))
    k0h = P(k0, hip=(0, -0.48, -1.46), hrot=(0, 41, 0), chest=(0, 33, 0), RH=(2.70, -1.60, 2.35), LH=(-2.70, -1.60, 2.35))
    k1 = P(B, hip=(0, 0.10, 1.75), hrot=(0, 6, 0), chest=(0, -14, 0), head=(0, -4, 0), RH=(2.30, 0.35, 8.55), LH=(-2.30, 0.35, 8.55), RW=(0.40, -0.55, 0.72), LW=(-0.40, -0.55, 0.72), RA=(0.20, 0.82, 0.55), LA=(-0.20, 0.82, 0.55), re=(1, 0, 0.1), le=(-1, 0, 0.1),
           RH2=(2.30, 0.55, 5.30), LH2=(-2.30, 0.55, 5.30), RA2=(0.7, 0.2, -0.65), LA2=(-0.7, 0.2, -0.65), RN2=(-0.5, 0.4, -0.7), LN2=(0.5, 0.4, -0.7), rf=(1.10, -1.45, 1.35), lf=(-1.15, -0.45, 2.15), rfr=(-6, 72), lfr=(6, 50))
    k2 = P(k1, hip=(0, 0.16, 2.70), hrot=(0, 2, 0), chest=(0, -26, 0), head=(0, 14, 0), RH=(1.85, -1.25, 9.25), LH=(-1.85, -1.25, 9.25), RW=(0.22, -0.82, 0.52), LW=(-0.22, -0.82, 0.52), RA=(0.10, 0.50, 0.85), LA=(-0.10, 0.50, 0.85), RH2=(2.55, 0.15, 6.55), LH2=(-2.55, 0.15, 6.55), rf=(1.30, -1.15, 3.25), lf=(-1.30, 0.55, 3.75), rfr=(-10, 74), lfr=(10, 26), rk=(0.6, 1, 0.1), lk=(-0.6, 1, 0.2))
    k3 = P(B, hip=(0, 0.46, -1.30), hrot=(0, 40, 0), chest=(0, 38, 0), head=(0, -60, 0), RH=(1.45, 3.75, 1.72), LH=(-1.45, 3.75, 1.72), RW=(-0.10, 0.52, -0.85), LW=(0.10, 0.52, -0.85), RA=(0.0, 0.85, 0.52), LA=(0.0, 0.85, 0.52), re=(0.9, -0.1, 0.5), le=(-0.9, -0.1, 0.5),
           RH2=(1.95, 1.75, 0.95), LH2=(-1.95, 1.75, 0.95), RA2=(0.3, 0.8, -0.5), LA2=(-0.3, 0.8, -0.5), rf=(1.40, -0.46, 0), lf=(-1.40, 0.50, 0), rfr=(-22, 22), lfr=(20, 0), rk=(0.7, 1, 0), lk=(-0.7, 1, 0))
    k4 = P(k3, hip=(0, 0.48, -1.42), hrot=(0, 43, 0), chest=(0, 41, 0), head=(0, -56, 0), RH=(1.45, 3.75, 1.56), LH=(-1.45, 3.75, 1.56))
    k5 = P(B, hip=(0, 0.10, -0.62), hrot=(0, 20, 0), chest=(0, 20, 0), head=(0, -34, 0), RH=(2.25, 2.30, 3.05), LH=(-2.25, 2.30, 3.05), RW=(0.10, 0.92, -0.10), LW=(-0.10, 0.92, -0.10), RA=(0.1, 0.2, 0.95), LA=(-0.1, 0.2, 0.95), RH2=(1.65, 2.10, 2.35), LH2=(-1.65, 2.10, 2.35), rf=(1.28, -0.40, 0), lf=(-1.28, 0.46, 0), rfr=(-20, 4))
    g.clip("skyfall", [K(0, base=B, fk={**J0, **whip(0)}), K(0.44, "io", base=k0, fk={**jaw(6, 4), **claw(16), **whip(0, 3)}), K(0.76, "lin", base=k0h, fk={**jaw(12, 4), **claw(20), **whip(0, 4)}), K(0.92, "out", base=k1, fk={**jaw(24, -6), **claw(10), **whip(0, -6)}), K(1.16, "out", base=k2, fk={**jaw(34, -8), **claw(-10), **whip(0, 2)}),
                       K(1.30, "in3", base=k3, fk={**jaw(12, 8), **claw(-6), **whip(0, 8)}), K(1.38, "out", base=k4, fk={**jaw(5, 10), **whip(0, 8)}), K(1.66, "io", base=k3, fk={**jaw(10, 6), **whip(0, 2)}), K(2.04, "io", base=k5, fk={**jaw(8, 2), **claw(6), **whip(0, 0)}), K(2.53, "io", base=B, fk=J0)])

    # ================================ คำราม
    o0 = P(B, hip=(0, -0.10, -0.62), hrot=(0, 20, 0), chest=(0, 28, 0), head=(0, 0, 0), RH=(2.10, 1.75, 2.75), LH=(-2.10, 1.75, 2.75), RH2=(0.90, 2.35, 2.60), LH2=(-0.90, 2.35, 2.60), RA2=(-0.7, 0.6, -0.2), LA2=(0.7, 0.6, -0.2), rf=(1.26, -0.36, 0), lf=(-1.26, 0.44, 0), rfr=(-20, 0), lfr=(18, 0))
    o1 = P(B, hip=(0, 0.10, -0.34), hrot=(0, 4, 0), chest=(0, -2, 0), head=(0, -20, 0), RH=(3.55, -0.65, 4.85), LH=(-3.55, -0.65, 4.85), RW=(0.60, -0.10, 0.78), LW=(-0.60, -0.10, 0.78), RA=(0.75, 0.25, -0.60), LA=(-0.75, 0.25, -0.60), re=(0.6, -0.5, 0.5), le=(-0.6, -0.5, 0.5),
           RH2=(2.55, 0.65, 3.55), LH2=(-2.55, 0.65, 3.55), RA2=(0.70, 0.60, -0.10), LA2=(-0.70, 0.60, -0.10), RN2=(-0.3, 0.6, -0.6), LN2=(0.3, 0.6, -0.6), rf=(1.30, -0.36, 0), lf=(-1.30, 0.48, 0), rfr=(-22, 0), lfr=(20, 0))
    o2 = P(o1, hip=(0, 0.16, -0.40), chest=(0, 2, 0), head=(0, -24, 0))
    g.clip("roar", [K(0, base=B, fk={**J0, **whip(0)}), K(0.32, "io", base=o0, fk={**jaw(0, 8), **claw(28), **whip(0, 2)}), K(0.46, "out", base=o1, fk={**jaw(44, -8), **claw(-22), **whip(-4, -3)}), *shake(0.46, 11, o1, 1.7, {**jaw(46, -8), **claw(-24), **whip(4, -2)}, grow=o2),
                    K(1.40, "io", base=P(o2, hip=(0, 0.06, -0.36), RH=(3.25, 0.10, 3.85), LH=(-3.30, 0.0, 3.95)), fk={**jaw(16, -2), **claw(-6), **whip(2, 0)}), K(1.73, "io", base=B, fk={**J0, **whip(0)})])

    # ================================ โดนตี
    g.clip("hit", [K(0, base=B, fk={**J0, **whip(0)}), K(0.08, "out", base=P(B, hip=(-0.10, -0.36, -0.38), hrot=(3, 2, -3), chest=(-9, 3, 6), head=(-10, -14, -9), RH=(2.95, 0.55, 3.55), LH=(-3.05, 0.25, 3.75), RH2=(1.75, 1.75, 3.55), LH2=(-1.65, 1.95, 3.70)), fk={**jaw(20, -8), **claw(-14), **whip(3, -2)}), K(0.37, "io", base=B, fk={**J0, **whip(0)})])

    # ================================ เสียหลัก: หงาย -> ทรุดเข่าขวา ปักดาบค้ำตัว หอบ -> ดันตัวลุก
    t0 = P(B, hip=(-0.12, -0.62, -0.30), hrot=(8, -10, -4), chest=(12, -20, -8), head=(16, -10, 12), RH=(3.30, -0.10, 5.20), LH=(-3.50, -0.35, 4.75), RW=(0.60, -0.40, 0.65), LW=(-0.70, -0.30, 0.60), RH2=(2.30, 0.95, 4.65), LH2=(-2.30, 0.75, 4.45), RA2=(0.4, 0.6, 0.6), LA2=(-0.4, 0.6, 0.6),
           rf=(1.24, -0.66, 0), lf=(-1.24, 0.20, 0.0), rfr=(-20, 0), lfr=(16, -14))
    t1 = P(B, hip=(0.10, -0.10, -1.32), hrot=(6, 26, 3), chest=(4, 30, 3), head=(-4, 6, -8), RH=(1.95, 2.35, 1.95), LH=(-2.15, 2.10, 2.05), RW=(0.10, 0.38, -0.92), LW=(-0.10, 0.38, -0.92), RA=(0.10, 0.92, 0.35), LA=(-0.10, 0.92, 0.35), re=(0.8, -0.7, 0.3), le=(-0.8, -0.7, 0.3),
           RH2=(1.45, 1.55, 1.15), LH2=(-0.95, 1.95, 1.75), RA2=(0.1, 0.8, -0.6), LA2=(0.3, 0.7, -0.7), rf=(1.22, -1.55, 0), rfr=(-12, 62), rk=(0.35, 1, -0.5), lf=(-1.30, 0.72, 0), lfr=(16, 0), lk=(-0.5, 1, 0.1))
    t2 = P(t1, hip=(0.12, -0.06, -1.42), chest=(5, 36, 4), head=(-6, 14, -11))
    t3 = P(t1, hip=(0.10, -0.12, -1.34), chest=(4, 28, 3), head=(-3, 4, -7))
    t4 = P(B, hip=(0.04, -0.06, -0.92), hrot=(4, 24, 1), chest=(2, 24, 1), head=(-4, -26, -2), RH=(2.30, 2.05, 2.55), LH=(-2.45, 1.90, 2.65), RW=(0.15, 0.80, -0.45), LW=(-0.15, 0.80, -0.45), RA=(0.15, 0.55, 0.80), LA=(-0.15, 0.55, 0.80), RH2=(1.40, 2.00, 1.95), LH2=(-1.25, 2.20, 2.20), rf=(1.22, -0.80, 0), rfr=(-14, 30), lf=(-1.24, 0.60, 0), lfr=(14, 0))
    g.clip("stagger", [K(0, base=B, fk={**J0, **whip(0)}), K(0.14, "out", base=t0, fk={**jaw(30, -10), **claw(-20), **whip(5, -4)}), K(0.52, "in", base=t1, fk={**jaw(10, 10), **claw(12), **whip(0, 3)}), K(0.62, "out", base=t2, fk={**jaw(16, 14), **claw(16), **whip(0, 3)}), K(0.98, "io", base=t3, fk={**jaw(9, 8), **whip(1, 0)}),
                       K(1.36, "io", base=t2, fk={**jaw(18, 14), **whip(0, 0)}), K(1.80, "io", base=t4, fk={**jaw(8, 2), **claw(8)}), K(2.30, "io", base=B, fk={**J0, **whip(0)})])

    # ================================ ตาย: แสงในคอพุ่งขึ้นฟ้าเฮือกสุดท้าย -> เข่าทรุดสองข้าง -> ล้มคว่ำเหมือนกำแพงพัง ขากรรไกรฟาดพื้น
    q0 = P(B, hip=(0.05, -0.55, -0.30), hrot=(4, -6, 3), chest=(6, -16, 5), head=(8, -36, 10), RH=(3.10, 0.05, 4.65), LH=(-3.30, -0.15, 4.35), RW=(0.60, -0.10, 0.75), LW=(-0.60, -0.10, 0.75), RH2=(2.15, 1.05, 4.25), LH2=(-2.15, 0.95, 4.10), RA2=(0.3, 0.7, 0.4), LA2=(-0.3, 0.7, 0.4), rf=(1.20, -0.50, 0), lf=(-1.20, 0.30, 0))
    q1 = P(B, hip=(0.04, -0.20, -1.72), hrot=(4, 8, 2), chest=(4, 18, 4), head=(6, -4, 10), RH=(2.70, 0.75, 1.35), LH=(-2.80, 0.65, 1.30), RW=(0.45, 0.88, 0.08), LW=(-0.45, 0.88, 0.08), RA=(0.85, -0.40, -0.25), LA=(-0.85, -0.40, -0.25), re=(0.8, -0.6, 0.3), le=(-0.8, -0.6, 0.3), RH2=(1.65, 1.35, 1.75), LH2=(-1.65, 1.25, 1.70), RA2=(0.1, 0.4, -0.9), LA2=(-0.1, 0.4, -0.9),
           rf=(1.24, -1.55, 0), rfr=(-14, 66), lf=(-1.24, -1.35, 0), lfr=(14, 64), rk=(0.4, 1, -0.5), lk=(-0.4, 1, -0.5))
    q2 = P(q1, hip=(0.04, -0.14, -1.80), hrot=(4, 14, 3), chest=(3, 30, 6), head=(8, 14, 14))
    q3 = P(B, hip=(0.0, 0.55, -1.98), hrot=(5, 82, -3), chest=(4, 12, -4), head=(16, -93, 9), RH=(3.30, 3.10, 0.32), LH=(-3.15, 2.20, 0.32), RW=(0.35, 0.92, 0.0), LW=(-0.60, 0.80, 0.0), RA=(0.92, -0.35, 0.0), LA=(-0.80, -0.60, 0.0), re=(0.9, -0.2, 0.4), le=(-0.9, -0.2, 0.4),
           RH2=(2.35, 2.75, 0.30), LH2=(-2.25, 3.05, 0.30), RA2=(0.5, 0.85, -0.05), LA2=(-0.3, 0.95, -0.05), RN2=(0, 0, -1), LN2=(0, 0, -1), RE2=(1, 0, 0.5), LE2=(-1, 0, 0.5), rf=(1.35, -1.95, 0.05), rfr=(-20, 150), lf=(-1.45, -1.80, 0.05), lfr=(26, 146), rk=(0.9, 0.2, -0.4), lk=(-0.9, 0.2, -0.4))
    q3u = P(q3, hip=(0.0, 0.56, -1.88), chest=(4, 7, -4), head=(16, -101, 9))
    g.floor = 0.03
    g.limp = lambda t: 1.0 if t < 1.35 else max(0.15, 1 - (t - 1.35) / 0.4)
    g.clip("death", [K(0, base=B, fk={**J0, **whip(0)}), K(0.22, "out", base=q0, fk={**jaw(44, -12), **claw(-22), **whip(4, -4)}), *shake(0.22, 6, q0, 1.4, {**jaw(44, -12), **claw(-22), **whip(-3, -3)}), K(0.98, "in", base=q1, fk={**jaw(14, 8), **claw(10), **whip(0, 2)}), K(1.10, "out", base=q2, fk={**jaw(18, 14), **claw(14), **whip(0, 1)}),
                     K(1.40, "lin", base=P(q2, hip=(0.04, -0.06, -1.80), hrot=(4, 20, 3), chest=(3, 33, 6)), fk={**jaw(14, 14), **claw(16)}), K(1.78, "in", base=q3, fk={**jaw(3, 34), **claw(-8), **whip(0, 0)}), K(1.87, "out", base=q3u, fk={**jaw(10, 26), **claw(-2)}), K(2.00, "in", base=q3, fk={**jaw(2, 34), **claw(4)}), K(2.60, "lin", base=q3, fk={**jaw(2, 34), **claw(10)})])

    # ================================ เกิด: โผล่แต่ตากับสันเขาพ้นน้ำดำ จ้องนิ่ง แล้วผงาดขึ้นคำราม
    def under(z, **k):
        q = dict(hip=(0, -0.70, -1.35 - z), hrot=(0, 40, 0), chest=(0, 30, 0), head=(0, -66, 0), rf=(1.26, -0.40, -z), lf=(-1.26, 0.40, -z), rk=(0.7, 1, 0), lk=(-0.7, 1, 0), RH=(2.70, 1.35, 2.1 - z), LH=(-2.70, 1.35, 2.1 - z), RH2=(1.60, 2.30, 1.3 - z), LH2=(-1.60, 2.30, 1.3 - z), RA2=(0, 1, -0.3), LA2=(0, 1, -0.3))
        q.update(k)
        return P(B, **q)

    g.floor = None
    u0, u1, u2 = under(5.4), under(2.95), under(2.85, head=(7, -66, 0))
    rise = P(o1, hip=(0, -0.10, -0.06), hrot=(0, -2, 0), chest=(0, -8, 0), head=(0, -22, 0), RH=(3.55, -0.75, 5.35), LH=(-3.65, -0.35, 4.75), RH2=(2.35, 1.15, 4.35), LH2=(-2.15, 1.35, 3.85))
    mid = P(rise, hip=(0, -0.05, -2.10), hrot=(0, 10, 0), chest=(0, 8, 0), head=(0, -30, 0), rf=(1.26, -0.40, -1.90), lf=(-1.26, 0.40, -1.90), RH=(2.90, 1.10, 3.90), LH=(-2.90, 1.10, 3.90), RH2=(2.00, 1.90, 2.40), LH2=(-2.00, 1.90, 2.40))
    g.clip("spawn", [K(0, base=u0, fk={**jaw(0, 0), **claw(0), **whip(0)}), K(0.50, "out", base=u1, fk=jaw(0, 0)), K(0.98, "io", base=u2, fk=jaw(2, 0)), K(1.16, "in", base=mid, fk={**jaw(16, 0), **claw(-10)}), K(1.34, "out", base=rise, fk={**jaw(40, -8), **claw(-22), **whip(0, -3)}),
                     *shake(1.34, 7, rise, 1.5, {**jaw(44, -8), **claw(-24), **whip(3, -2)}), K(2.05, "io", base=P(B, hip=(0, -0.08, -0.44), chest=(0, 21, 0), RH=(2.95, 0.60, 3.35), LH=(-3.0, 0.40, 3.55)), fk={**jaw(10, 2), **claw(4), **whip(0)}), K(2.40, "io", base=B, fk=J0)])


def make(rig):
    return Warlord(rig, toe=1.70, heel=0.10)


def build():
    import time
    t0 = time.time()
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = build_mesh()
    print("mesh", round(time.time() - t0, 1))
    ob = m.build(rig)
    print("bind", round(time.time() - t0, 1))
    g = make(rig)
    animate(g)
    A.clear_pose(rig.obj)
    print("anim", round(time.time() - t0, 1))
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=7.8, radius=1.9, eye=6.2, length=9.6, boss=True, walkSpeed=round(0.60 * g.scale / (0.62 * 1.40), 2), attacks=dict(
        moonblade=dict(dur=2.27, hit=[1.09], shape="arc", range=6.2, arc=210),
        crosscut=dict(dur=2.47, hit=[1.05, 1.41], shape="arc", range=5.8, arc=150),
        palm=dict(dur=2.27, hit=[1.08], shape="slam", fwd=3.6, range=3.2),
        crescent=dict(dur=2.80, hit=[0.92, 1.32, 1.79], shape="projectile", speed=15, count=1, spread=0, range=22, radius=1.6),
        eclipse=dict(dur=2.67, hit=[1.55], shape="aoe", range=15, count=11, delay=0.9),
        devour=dict(dur=3.27, hit=[1.10, 1.50, 1.90, 2.27], shape="circle", range=12, pull=[0.80, 2.20]),
        skyfall=dict(dur=2.53, hit=[1.30], shape="leap", range=7, radius=4.2, air=[0.80, 1.30]))))
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


if __name__ == "__main__":
    build()
