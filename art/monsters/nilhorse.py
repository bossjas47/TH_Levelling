"""อาชานิลเกล็ด (แรงค์ A) - ม้าเกล็ดนิลที่ควบข้ามเมฆหิน เขาเดี่ยวแตกกิ่งเหมือนสายฟ้าแข็งตัว หางมังกร กีบเรืองทุกก้าว
หลังเรียบเว้นที่ไว้ให้คนขี่ (y -0.30 ถึง 0.42)"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
import anim as A  # noqa: E402
import model as M  # noqa: E402
import sculpt as S  # noqa: E402

NAME = "nilhorse"
# 0 หนัง 1 หนังเข้ม 2 เกล็ดอก 3 โคนเขา 4 ปลายเขาซีด 5 ครีบม่วง 6 เกล็ดนิล 20 เกล็ดนิลมันวาว 21 ทอง 22 กีบ 24 เรืองม่วง
PAL = {0: "#373a68", 1: "#26274a", 2: "#7a7db0", 3: "#4d4a80", 4: "#aeb0e0", 5: "#48408a", 6: "#53589a", 20: "#35345a", 21: "#b8a670", 22: "#3a3962", 24: "#a98bff"}
F = np.float32
K_ = 0.95                                                   # ย่อทั้งตัวให้ปลายเขาอยู่ราว 2.4 ม. ในท่ายืน

_B = {
    "root": (None, (0, 0, 0), (0, 0.15, 0)),
    "hips": ("root", (0, 0.62, 1.40), (0, 0.24, 1.40)),
    "spine": ("hips", (0, 0.24, 1.40), (0, -0.14, 1.40)),
    "chest": ("spine", (0, -0.14, 1.40), (0, -0.52, 1.46)),
    "neck1": ("chest", (0, -0.52, 1.48), (0, -0.76, 1.80)),
    "neck2": ("neck1", (0, -0.76, 1.80), (0, -0.92, 2.08)),
    "head": ("neck2", (0, -0.92, 2.08), (0, -1.40, 1.80)),
    "jaw": ("head", (0, -1.02, 1.95), (0, -1.34, 1.74)),
}
TAILP = [(0, 0.92, 1.42), (0, 1.17, 1.38), (0, 1.42, 1.22), (0, 1.68, 1.06), (0, 1.95, 1.02), (0, 2.20, 1.12), (0, 2.40, 1.32)]
TAIL = [f"tail{i_ + 1}" for i_ in range(6)]
for i_ in range(6):
    _B[TAIL[i_]] = ("hips" if i_ == 0 else TAIL[i_ - 1], TAILP[i_], TAILP[i_ + 1])
for s_, x_ in ((".L", 1), (".R", -1)):
    _B["fleg1" + s_] = ("chest", (0.165 * x_, -0.40, 1.14), (0.170 * x_, -0.485, 0.62))
    _B["fleg2" + s_] = ("fleg1" + s_, (0.170 * x_, -0.485, 0.62), (0.170 * x_, -0.445, 0.205))
    _B["fleg3" + s_] = ("fleg2" + s_, (0.170 * x_, -0.445, 0.205), (0.170 * x_, -0.545, 0.0))
    _B["bleg1" + s_] = ("hips", (0.150 * x_, 0.64, 1.20), (0.195 * x_, 0.42, 0.88))
    _B["bleg2" + s_] = ("bleg1" + s_, (0.195 * x_, 0.42, 0.88), (0.175 * x_, 0.90, 0.60))
    _B["bleg3" + s_] = ("bleg2" + s_, (0.175 * x_, 0.90, 0.60), (0.175 * x_, 0.74, 0.0))
    _B["ear" + s_] = ("head", (0.055 * x_, -0.93, 2.17), (0.085 * x_, -0.88, 2.33))
_B["mane1"] = ("neck1", (0, -0.52, 1.70), (0, -0.28, 1.92))
_B["mane2"] = ("neck2", (0, -0.74, 1.98), (0, -0.52, 2.22))
BONES = {n: (p, tuple(K_ * v for v in a), tuple(K_ * v for v in b)) for n, (p, a, b) in _B.items()}
H = {n: np.array(b[1]) for n, b in _B.items()}               # พิกัดออกแบบ (ก่อนย่อ)
T = {n: np.array(b[2]) for n, b in _B.items()}


# ---------------------------------------------------------------- ตัวช่วยเฉพาะไฟล์นี้
def vane(pts, w, side, bones, n=5, th=0.16, rim=0.18, main=5, lit=21, back=None, prof=(0.45, 0.86, 1.0, 0.78, 0.0), flip=False, c0=0.55, t0=0.0, t1=1.0, cap=True):
    """ครีบ/ใบมีด: หน้าตัดรูปว่าว ขอบหนึ่งข้างต่างสี  bones = {ชื่อ: น้ำหนัก} หรือรายการกระดูกไล่ตามยาว"""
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
    if q[0] > 0 and cap:
        faces.append((0, 1, 2, 3))
        fs.append(main)
    N = len(V)
    if isinstance(bones, dict):
        ww = {b: np.full(N, a, F) for b, a in bones.items()}
    elif isinstance(bones, tuple):                          # (สายกระดูก ก, สายกระดูก ข, สัดส่วน ข) ไล่น้ำหนักข้ามสองสาย
        tt, mx, ww = np.repeat(t0 + (t1 - t0) * t, 4), bones[2], {}
        for ln, k in ((bones[0], 1 - mx), (bones[1], mx)):
            for b, a in S._chain_weights(tt, ln).items():
                ww[b] = ww.get(b, 0) + a * F(k)
    else:
        ww = S._chain_weights(np.repeat(t0 + (t1 - t0) * t, 4), bones)
    return tidy(S.Chunk(np.asarray(V, F), faces, main, None, 28, color=np.asarray(C, F), weights=ww, fslot=fs))


def tidy(ch):
    used = sorted({i for f in ch.f for i in f})
    mp = {o: k for k, o in enumerate(used)}
    ch.f = [tuple(mp[i] for i in f) for f in ch.f]
    ch.v, ch.c = ch.v[used], ch.c[used]
    if ch.w:
        ch.w = {b: a[used] for b, a in ch.w.items()}
    return ch


def onto(sc, p, it=4):
    p = np.atleast_2d(np.asarray(p, F))
    for _ in range(it):
        p = p - sc.grad(p) * sc.dist(p)[:, None]
    return p


def scale(sc, p, flow, L, w, slot=6, lift=0.018, shade=1.0):
    """เกล็ดหนึ่งแผ่นแนบผิว: ว่าวห้าจุด ปลายเผยอ (4 สามเหลี่ยม)"""
    c = onto(sc, p)
    n = sc.grad(c)[0]
    c = c[0]
    f = S.norm(S.v3(flow) - n * float(S.v3(flow) @ n))
    s = np.cross(n, f)
    P = np.stack([c - f * L * 0.45, c + s * w * 0.5 - f * L * 0.02, c + f * L * 0.55, c - s * w * 0.5 - f * L * 0.02])
    P = onto(sc, P, 3)
    N = sc.grad(P)
    P = P + N * np.array([[-0.004], [0.003], [lift], [0.003]], F)
    m = c + n * (lift * 0.75 + 0.004) + f * L * 0.08
    V = np.concatenate([P, m[None]]).astype(F)
    fc = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    a, b, d = V[0], V[1], V[4]
    if float(np.cross(b - a, d - a) @ n) < 0:
        fc = [tuple(reversed(q)) for q in fc]
    k = np.array([0.30, 0.62, 1.0, 0.62, 0.72], F)[:, None] * shade
    return S.Chunk(V, fc, slot, None, 20, color=np.repeat(k, 3, 1).astype(F), weights=sc.weights(V))


def inlay(sc, pts, w, slot=21, n=8, lift=0.004, taper=(1, 1), zig=0.012):
    """เส้นฝังบนผิวก้อนปั้น หักไปมาเหมือนสายฟ้า (2 สามเหลี่ยมต่อช่วง)"""
    P = S.catmull(pts, n)
    P[1:-1, 1] += zig * np.where(np.arange(1, n - 1) % 2, 1, -1)
    P = onto(sc, P)
    N = sc.grad(P)
    Tn = S.norm(np.gradient(P, axis=0))
    B = S.norm(np.cross(Tn, N))
    k = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(taper)), taper)[:, None] * w * 0.5
    Q = [q - sc.grad(q) * (sc.dist(q)[:, None] - lift) for q in (P - B * k, P + B * k)]
    V = np.concatenate(Q).astype(F)
    faces = []
    for i in range(n - 1):
        f = (i, i + 1, n + i + 1, n + i)
        a, b, c = V[f[0]], V[f[1]], V[f[2]]
        faces.append(f if float(np.cross(b - a, c - a) @ N[i]) > 0 else tuple(reversed(f)))
    return S.Chunk(V, faces, slot, np.concatenate([N, N]).astype(F), weights=sc.weights(V))


def branch(pts, r0, r1, seg=5, slots=(3, 3, 4, 24)):
    """กิ่งเขาหักมุมเหมือนสายฟ้า: หน้าตัดเหลี่ยม สีไล่จากโคนไปปลายเรือง"""
    P = np.asarray(pts, F)
    n = len(P)
    Tn = S.norm(np.gradient(P, axis=0))
    x = S.norm(np.cross((0, 1.0, 0.2), Tn[0]))
    V, faces, fs, C = [], [], [], []
    for i in range(n):
        x = S.norm(x - Tn[i] * float(x @ Tn[i]))
        y = np.cross(Tn[i], x)
        t = i / (n - 1)
        r = (r0 + (r1 - r0) * t ** 0.8) * (1.18 if 0 < i < n - 1 and i % 2 else 1.0)
        for k in range(seg):
            a = 2 * math.pi * k / seg
            V.append(P[i] + (x * math.cos(a) + y * math.sin(a) * 0.72) * r)
            C.append((0.6 + 0.4 * t,) * 3)
    for r in range(n - 1):
        sl = slots[min(len(slots) - 1, int((r + 0.5) / (n - 1) * len(slots)))]
        for k in range(seg):
            j = (k + 1) % seg
            faces.append((r * seg + k, r * seg + j, (r + 1) * seg + j, (r + 1) * seg + k))
            fs.append(sl)
    V.append(P[-1] + Tn[-1] * r1 * 3.0)
    C.append((1, 1, 1))
    for k in range(seg):
        faces.append(((n - 1) * seg + k, (n - 1) * seg + (k + 1) % seg, n * seg))
        fs.append(slots[-1])
    return S.Chunk(np.asarray(V, F), faces, 3, None, 25, color=np.asarray(C, F), fslot=fs)


def build():
    M.reset()
    rig = M.Rig(BONES)
    rig.build()
    m = M.Model(NAME, PAL, ao=0.6, ao_scale=1.5)
    keep = []

    def add(ch, **kw):
        m.add(ch, **kw)

    # ---------------- ลำตัวม้าศึก: อกลึก เอวคอด สะโพกแน่น คอโก่ง
    b = S.Sculpt(0, voxel=0.021, adapt=0.35, wsoft=0.05)
    b.add(S.ell((0, 0.00, 1.27), (0.270, 0.60, 0.295)), 0.08, "spine")
    b.add(S.ell((0, -0.39, 1.31), (0.262, 0.31, 0.345), (10, 0, 0)), 0.10, "chest")
    b.add(S.ell((0, 0.38, 1.30), (0.225, 0.34, 0.235)), 0.12, "spine")
    b.add(S.ell((0, 0.64, 1.33), (0.235, 0.33, 0.255), (-6, 0, 0)), 0.12, "hips")
    b.add(S.ell((0.105, 0.68, 1.42), (0.125, 0.25, 0.14), (-10, 0, 0)), 0.06, "hips", mir=True)
    b.add(S.ell((0.100, -0.60, 1.23), (0.112, 0.135, 0.180)), 0.03, "chest", mir=True)
    b.add(S.ell((0.190, -0.37, 1.27), (0.105, 0.215, 0.340), (-20, 0, 0)), 0.028, "chest", mir=True)
    b.add(S.ell((0.170, 0.60, 1.14), (0.135, 0.285, 0.330), (16, 0, 0)), 0.030, "bleg1.L", mir=True)
    for (a, c, r1, r2, k, bn) in (((0, -0.44, 1.45), (0, -0.71, 1.80), 0.240, 0.168, 0.12, "neck1"), ((0, -0.30, 1.60), (0, -0.61, 1.92), 0.120, 0.098, 0.10, "neck1"),
                                  ((0, -0.71, 1.80), (0, -0.92, 2.07), 0.162, 0.112, 0.05, "neck2"), ((0, -0.61, 1.92), (0, -0.80, 2.15), 0.098, 0.078, 0.06, "neck2")):
        b.add(S.cone(a, c, r1, r2), k, bn)
    f1, f2, f3 = H["fleg1.L"], H["fleg2.L"], H["fleg3.L"]
    b.add(S.cone(f1 + (0.008, 0.02, -0.02), f1 * 0.45 + f2 * 0.55, 0.115, 0.076), 0.05, "fleg1.L", mir=True)
    b.add(S.cone(f1 * 0.45 + f2 * 0.55, f2, 0.076, 0.056), 0.03, "fleg1.L", mir=True)
    b.add(S.ball(f2 + (0, -0.010, 0.005), 0.060), 0.02, "fleg2.L", mir=True)
    b.add(S.cone(f2, f3, 0.048, 0.036), 0.02, "fleg2.L", mir=True)
    b.add(S.cone(f3, (0.170, -0.500, 0.095), 0.046, 0.044), 0.015, "fleg3.L", mir=True)
    k1, k2, k3 = H["bleg1.L"], H["bleg2.L"], H["bleg3.L"]
    b.add(S.cone(k1, k2, 0.135, 0.098), 0.05, "bleg1.L", mir=True)
    b.add(S.cone(k2, k2 * 0.4 + k3 * 0.6, 0.098, 0.066), 0.03, "bleg2.L", mir=True)
    b.add(S.cone(k2 * 0.4 + k3 * 0.6, k3, 0.064, 0.044), 0.02, "bleg2.L", mir=True)
    b.add(S.ell(k3 + (0, 0.018, 0.02), (0.044, 0.050, 0.065)), 0.02, "bleg2.L", mir=True)
    b.add(S.cone(k3, (0.175, 0.840, 0.205), 0.048, 0.036), 0.02, "bleg3.L", mir=True)
    b.add(S.cone((0.175, 0.840, 0.205), (0.175, 0.785, 0.095), 0.046, 0.044), 0.015, "bleg3.L", mir=True)
    b.tube([(0, 0.80, 1.40)] + TAILP[1:], [0.170, 0.142, 0.116, 0.092, 0.068, 0.045, 0.022], ["tail1"] + TAIL, k=0.035, n=20)
    m.sculpt(b, tris=1720)
    # ---------------- หัวม้ากึ่งมังกร
    he = S.Sculpt(0, voxel=0.0145, adapt=0.3, wsoft=0.03)
    he.add(S.ell((0, -0.985, 2.075), (0.088, 0.135, 0.112), (30, 0, 0)), 0.03, "head")
    he.add(S.cone((0, -1.06, 2.035), (0, -1.355, 1.835), 0.080, 0.052), 0.03, "head")
    he.add(S.ell((0, -1.400, 1.800), (0.058, 0.066, 0.052), (34, 0, 0)), 0.03, "head")
    he.add(S.ell((0.036, -1.415, 1.828), (0.028, 0.040, 0.026), (34, 0, 14)), 0.014, "head", mir=True)
    he.add(S.ell((0.046, -1.045, 1.975), (0.050, 0.105, 0.090), (30, 0, 0)), 0.02, "head", mir=True)
    he.add(S.cone((0.052, -1.165, 2.030), (0.076, -0.985, 2.160), 0.022, 0.013), 0.014, "head", mir=True)     # สันคิ้วลากเป็นหนาม
    he.cut(S.ell((0.082, -1.135, 1.990), (0.028, 0.044, 0.019), (30, 0, 14)), 0.008, mir=True)
    he.cut(S.ell((0.046, -1.452, 1.818), (0.015, 0.020, 0.011), (34, 0, 20)), 0.006, mir=True)
    m.sculpt(he, tris=440)
    j = S.Sculpt(1, voxel=0.0145, adapt=0.35)
    j.add(S.cone((0, -1.04, 1.930), (0, -1.350, 1.735), 0.050, 0.034), 0.02, "jaw")
    j.add(S.ell((0.030, -1.035, 1.935), (0.032, 0.070, 0.055), (30, 0, 0)), 0.02, "jaw", mir=True)
    m.sculpt(j, tris=110, field=False)
    eye = [(-0.046, 0.000), (-0.012, 0.019), (0.028, 0.017), (0.088, 0.046), (0.038, -0.006), (-0.004, -0.018)]
    add(S.slab(eye, 0.016, 24, "yz").xform(S.rot_xyz((30, 0, -13)), (0.079, -1.130, 1.992)), bone="head", mir=True)
    for sx in (-1, 1):
        add(S.lathe([(0.011, 0), (0.0, -0.052)], 4, 4, (0.034 * sx, -1.385, 1.775), axis=(0, 0.25, 1)), bone="head")
        add(vane([(0.050 * sx, -0.930, 2.150), (0.072 * sx, -0.905, 2.235), (0.086 * sx, -0.890, 2.335)], 0.066, (0.3 * sx, 1, 0.2), {"ear" + (".L" if sx > 0 else ".R"): 1}, n=4, th=0.3, rim=0.25, main=0, lit=21, prof=(0.6, 1, 0.7, 0)))
        for i, (a, L) in enumerate(((12, 0.24), (-16, 0.21), (-44, 0.16))):                      # ครีบแก้ม
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            p = np.array([0.070 * sx, -0.985 - 0.012 * i, 1.965 - 0.034 * i])
            d = np.array([0.38 * sx, ca, sa])
            add(vane([p, p + d * L * 0.5 + (0.010 * sx, 0, 0), p + d * L], 0.060, (0, -sa, ca), {"head": 1}, n=4, th=0.16, rim=0.20, main=5, prof=(0.5, 1, 0.75, 0)))
        add(S.pipe([(0.044 * sx, -1.425, 1.800), (0.120 * sx, -1.375, 1.745), (0.150 * sx, -1.240, 1.735), (0.215 * sx, -1.100, 1.665), (0.235 * sx, -0.965, 1.690)], (0.0100, 0.0075, 0.0015), 5, 3, 7), bone="head")       # หนวดมังกร
    # ---------------- เขาเดี่ยวแตกกิ่ง ไม่สมมาตร
    c0 = np.array([0, -1.045, 2.150])
    Q = [c0 + S.v3(q) for q in ((0, 0.02, -0.03), (0.030, -0.060, 0.11), (-0.015, -0.050, 0.23), (0.050, -0.130, 0.34), (0.020, -0.120, 0.46), (0.085, -0.215, 0.60), (0.080, -0.240, 0.70))]
    add(branch(Q, 0.056, 0.013, 6, (3, 3, 3, 3, 4, 24)), bone="head")
    for i, (j0, pts, r) in enumerate(((1, ((0.085, 0.01, 0.05), (0.110, -0.02, 0.15), (0.180, 0.00, 0.22), (0.185, -0.02, 0.30)), 0.032), (2, ((-0.085, 0.05, 0.05), (-0.120, 0.05, 0.17), (-0.205, 0.13, 0.26), (-0.215, 0.13, 0.38), (-0.265, 0.18, 0.46)), 0.036),
                                      (3, ((0.090, 0.05, 0.05), (0.115, 0.10, 0.15), (0.185, 0.15, 0.21)), 0.025), (4, ((-0.070, -0.01, 0.07), (-0.080, -0.05, 0.17), (-0.130, -0.06, 0.23)), 0.021), (2, ((0.02, 0.10, 0.02), (0.01, 0.17, 0.10), (0.03, 0.25, 0.13)), 0.022))):
        o = Q[j0]
        add(branch([o] + [o + S.v3(p) for p in pts], r, 0.007, 5, (3, 3, 4, 24) if len(pts) > 3 else (3, 4, 24)), bone="head")
    o = Q[2] + S.v3((-0.120, 0.05, 0.17))                                                       # กิ่งย่อยบนกิ่งซ้ายใหญ่
    add(branch([o, o + S.v3((-0.005, -0.06, 0.07)), o + S.v3((-0.045, -0.08, 0.15))], 0.018, 0.006, 4, (3, 24)), bone="head")
    for a, L in ((-0.055, 0.11), (0.055, 0.09)):                                                # แผ่นโคนเขา
        add(vane([(a, -1.030, 2.120), (a * 1.3, -1.060, 2.165), (a * 1.1, -1.075, 2.150 + L)], 0.060, (0.4 * np.sign(a), 1, 0), {"head": 1}, n=4, th=0.3, rim=0.2, main=20, prof=(0.8, 1, 0.7, 0)))
    # ---------------- แผงคอครีบมังกร (จบที่ตะโหนก ไม่ล้ำที่นั่ง)
    crest = [(0, -0.920, 2.170), (0, -0.815, 2.200), (0, -0.700, 2.115), (0, -0.600, 1.985), (0, -0.510, 1.845), (0, -0.430, 1.730)]
    C = S.catmull(crest, 10)
    for i in range(10):
        t = i / 9
        L = (0.34 + 0.20 * math.sin(math.pi * (0.10 + 0.75 * t))) * (1.12 if i % 3 == 0 else 0.90) * (1 - 0.18 * max(0, t - 0.7) / 0.3)
        sx = 1 if i % 2 else -1
        x = 0.030 * sx
        d = S.norm(np.array([0.34 * sx, 0.72 + 0.10 * t, 0.80 - 0.42 * t]))
        p = C[i] - S.v3((0, 0.02, 0.050)) + S.v3((x, 0, 0))
        q = [p, p + d * L * 0.40 + S.v3((0.01 * sx, -0.01, 0.050)), p + d * L * 0.76 + S.v3((0.02 * sx, 0.02, 0.035)), p + d * L + S.v3((-0.02 * sx, 0.060, -0.055))]
        add(vane(q, 0.200 - 0.05 * abs(2 * t - 1), (1.7 * sx, -0.7, 0.5), (["neck2", "mane2"], ["neck1", "mane1"], float(np.clip((t - 0.22) / 0.56, 0, 1))), n=5, th=0.13, rim=0.10, main=5, back=1, flip=True, prof=(0.62, 1.0, 0.82, 0.44, 0)))
    for i in range(6):                                                                         # ชั้นในสั้น ดำสนิท เติมมวลให้แผงคอ
        t = (i + 0.5) / 6
        p = S.catmull(crest, 7)[i] * 0.5 + S.catmull(crest, 7)[i + 1] * 0.5 - S.v3((0, 0.01, 0.04))
        d = S.norm(np.array([0, 0.62, 0.92 - 0.40 * t]))
        add(vane([p, p + d * 0.17 + S.v3((0, -0.01, 0.02)), p + d * 0.30 + S.v3((0, 0.04, 0))], 0.170, (0, -0.8, 0.9), (["neck2", "mane2"], ["neck1", "mane1"], float(np.clip((t - 0.22) / 0.56, 0, 1))), n=4, th=0.16, rim=0.10, main=1, lit=5, flip=True, prof=(0.8, 1.0, 0.7, 0), cap=False))
    # ---------------- เกล็ดนิล: คอ ไหล่ สะโพก (เว้นหลัง)
    dn = lambda *v: S.v3(v)
    for r in range(3):                                                                         # คอ
        for i in range(5):
            t = (i + 0.5 * (r % 2) + 0.25) / 5.3
            c = S.v3((0, -0.90, 2.00)) * (1 - t) + S.v3((0, -0.44, 1.50)) * t
            off = S.v3((0.3, 0.02 + 0.078 * (r - 1), 0.058 * (r - 1)))
            add(scale(b, c + off, dn(0, 0.62, -0.75), 0.185, 0.128 + 0.03 * t, lift=0.018), mir=True)
    for (cx, cy, cz, rows, rad, fl) in ((0.30, -0.375, 1.40, (2, 3, 4, 3, 2), 0.118, (0, 0.30, -1)), (0.30, 0.640, 1.36, (3, 4, 4, 3, 2), 0.125, (0, 0.22, -1))):
        for r, cnt in enumerate(rows):
            for i in range(cnt):
                y = cy + (i - (cnt - 1) / 2) * rad * 1.02 + 0.035 * r
                z = cz + 0.10 - r * rad * 0.86
                add(scale(b, (cx, y, z), dn(*fl), rad * 1.70, rad * 1.16, lift=0.022), mir=True)
    for i in range(6):                                                                         # แผ่นอกถึงคอหอย
        t = i / 5
        p = S.catmull([(0, -0.985, 1.900), (0, -0.90, 1.72), (0, -0.80, 1.52), (0, -0.76, 1.32), (0, -0.72, 1.14)], 6)[i] + S.v3((0, -0.06, 0))
        add(scale(b, p, dn(0, -0.1, -1), 0.20 + 0.03 * t, 0.13 + 0.12 * math.sin(math.pi * (0.2 + 0.6 * t)), slot=2, lift=0.020))
    # ---------------- ครีบหลังโคนหาง ถึงพู่ใบมีดปลายหาง
    TC = S.catmull([(0, 0.66, 1.56)] + [(p[0], p[1], p[2] + 0.02) for p in TAILP], 15)
    for i in range(12):
        t = i / 11
        p = TC[i + 1] + S.v3((0, 0, 0.050 * (1 - t)))
        L = 0.15 + 0.20 * math.sin(math.pi * min(1, 0.12 + 0.80 * t))
        tb = S.norm(TC[i + 2] - TC[i + 1])
        up = S.norm(np.cross((1, 0, 0), tb))
        up = up if up[2] > 0 else -up
        k = min(5, max(0, int((TC[i + 1][1] - 0.92) / 0.25)))
        add(vane([p, p + up * L * 0.55 + tb * L * 0.25, p + up * L * 0.80 + tb * L * 0.90], 0.155 - 0.05 * t, tb, {("hips" if TC[i + 1][1] < 0.90 else TAIL[k]): 1}, n=4, th=0.14, rim=0.16, main=5, flip=True, prof=(1.0, 0.9, 0.55, 0), cap=False))
    e, d0 = S.v3(TAILP[6]), S.norm(S.v3(TAILP[6]) - S.v3(TAILP[5]))
    for i, (up, sd, L, w) in enumerate(((0.20, 0, 0.58, 0.160), (0.75, 0.10, 0.44, 0.13), (-0.40, -0.10, 0.42, 0.13), (0.15, 0.55, 0.40, 0.11), (0.15, -0.55, 0.40, 0.11))):
        d = S.norm(d0 + S.v3((sd, -0.4 * up, up)))
        p = e - d0 * 0.09
        add(vane([p, p + d * L * 0.5 + S.v3((0, 0.01, 0.01)), p + d * L * 0.82, p + d * L + S.v3((0, -0.04, 0.05))], w, (1, 0.2, 0) if sd == 0 and i == 0 else (0.2, -0.7, 0.7), {"tail6": 1}, n=5, th=0.14, rim=0.20, main=5, lit=24 if i == 0 else 21, prof=(0.3, 0.9, 1.0, 0.6, 0)))
    # ---------------- กีบเรืองแสงกับครีบข้อเท้า
    for (x, y, bn, yy) in ((0.170, -0.530, "fleg3", -0.500), (0.175, 0.755, "bleg3", 0.785)):
        rings = [dict(c=(x, yy + 0.006, 0.112), r=(0.054, 0.056)), dict(c=(x, y + 0.012, 0.062), r=(0.069, 0.076), pow=2.3), dict(c=(x, y - 0.004, 0.0), r=(0.082, 0.096), pow=2.3)]
        c = S.loft(rings, 22, 8, angle=35, cap=(True, True))
        c.fslot = [22] * 8 + [24] * 8 + [22, 22]
        add(c, bone=bn + ".L", mir=True)
        for i, (sx, L) in enumerate(((0.0, 0.280), (0.55, 0.210), (-0.55, 0.210))):
            p = np.array([x + 0.028 * sx, yy + 0.030, 0.130])
            add(vane([p, p + S.v3((0.10 * sx, 0.55, 0.32)) * L, p + S.v3((0.25 * sx, 0.95, 1.05)) * L], 0.085, (1, 0.35 * -sx, 0) if sx == 0 else (0, 0.3, 1), {bn + ".L": 1}, n=4, th=0.16, rim=0.22, main=5, lit=24, prof=(0.6, 1, 0.7, 0), cap=False), mir=True)
    for pts in ([(0.26, -0.50, 0.12), (0.26, -0.47, 0.24), (0.27, -0.50, 0.40), (0.27, -0.46, 0.58), (0.30, -0.47, 0.80)], [(0.27, 0.80, 0.12), (0.27, 0.83, 0.24), (0.27, 0.80, 0.42), (0.28, 0.87, 0.62), (0.32, 0.72, 0.84)]):
        add(inlay(b, pts, 0.030, 24, n=8, taper=(1.4, 0.9, 1.0, 0.6, 0.0)), mir=True)            # สายฟ้าไต่จากกีบขึ้นขา
    for (o, u, v, R0, a0, turn) in (((0.150, 0.70, 1.52), (0, 1, 0), (0.80, 0, -0.60), 0.150, 200, 520), ((0.235, -0.36, 1.50), (0, 1, 0.1), (0.45, 0, -0.89), 0.110, 150, 470)):
        n = 11                                                                                 # ลายเมฆม้วนทองบนตะโพกกับไหล่
        a = np.radians(a0 + np.linspace(0, turn, n))
        q = R0 * (1 - 0.86 * np.linspace(0, 1, n) ** 0.8)
        pts = S.v3(o) + (np.cos(a) * q)[:, None] * S.v3(u) + (np.sin(a) * q)[:, None] * S.v3(v)
        add(inlay(b, pts, 0.020, 21, n=n, lift=0.026 if o[1] < 0 else 0.006, taper=(0.0, 1.0, 1.1, 0.9, 0.6), zig=0), mir=True)
    for ch in m.chunks:
        ch.v = ch.v * F(K_)
    for sc in m.field:                                                                         # ให้เงาอมคำนวณจากพิกัดหลังย่อ
        sc.dist = (lambda P, f=sc.dist: f(np.asarray(P, F) / F(K_)) * F(K_))
    ob = m.build(rig)

    animate(rig)
    A.clear_pose(rig.obj)
    M.save_blend(NAME)
    M.write_meta(NAME, dict(height=2.4, radius=0.72, eye=1.85, walkSpeed=6.6, mount=dict(seat=[0.0, 0.05, 1.50], back=[-0.28, 0.40]), attacks=dict(
        attack1=dict(dur=1.62, hit=[0.73, 0.90], shape="slam", fwd=1.5, range=1.9),
        attack2=dict(dur=2.02, hit=[0.74], shape="charge", range=11.0, width=1.5, time=0.66),
        attack3=dict(dur=1.62, hit=[0.93], shape="line", range=11.0, width=1.2))))
    print(NAME, "tris", ob["tris"], "bones", len(BONES), "KB", M.export_glb(NAME, [rig.obj, ob]) // 1024)


def flow(ph, gain=1.0, sweep=0.0):
    """แผงคอพลิ้ว ph = รอบ  sweep+ = ลู่หลัง  sweep- = พองตั้ง"""
    a = 2 * math.pi * ph
    s, c = math.sin(a), math.sin(a + 1.1)
    return {"@mane1": (4 * gain * c, -sweep + 4 * gain * s, 3 * gain * c), "@mane2": (5 * gain * s, -sweep + 5 * gain * c, 4 * gain * s)}


def ears(l=0, rr=0):
    """หูลู่หลัง (องศา)"""
    return {"@ear.L": (0, -l, 0), "@ear.R": (0, -rr, 0)}


def animate(rig):
    r = A.Beast(rig, ["hips", "spine", "chest"], {"FL": ("fleg1.L", "fleg2.L", "fleg3.L"), "FR": ("fleg1.R", "fleg2.R", "fleg3.R"), "BL": ("bleg1.L", "bleg2.L", "bleg3.L"), "BR": ("bleg1.R", "bleg2.R", "bleg3.R")},
                neck=["neck1", "neck2", "head"], jaw="jaw", tail=TAIL)
    K = A.K
    Z4 = dict(FL=(0, 0, 0, 0), FR=(0, 0, 0, 0), BL=(0, 0, 0, 0), BR=(0, 0, 0, 0))
    stand = dict(root=(0, 0, 0), rrot=(0, 0, 0), body=(0, 0, -0.02), brot=(0, 0, 0), chest=(0, 0, 0), neck=(0, 4, 0), head=(0, 10, 0), jaw=(2,), tail=(0, 4), **Z4)

    def clip(name, keys, sweep=((0, 0.0), (1, 0.0)), hz=1.3, wag=12, extra=None):
        dur = keys[-1][0]
        sw = A.keyed(*sweep)

        def over(p, c):
            t = p * dur
            c["fk"] = {**flow(t * hz, 1.0, sw(t)), **ears(max(0, sw(t)) * 1.4, max(0, sw(t)) * 1.4)}
            c["wave"] = (wag, 7, (t * 0.8) % 1)
            return extra(t, c) if extra else c
        return r.clip(name, keys, over=over)

    def idle_fk(p):
        fl = max(0, math.sin(2 * math.pi * (p * 2 + 0.1))) ** 8
        return {**flow(p * 2, 1.0), **ears(28 * fl, 6 + 22 * max(0, math.sin(2 * math.pi * (p + 0.6))) ** 10)}
    r.breathe("idle", 2.4, stand, amp=0.016, wave=(15, 8), look=7, jaw=3, fk=idle_fk)
    # ควบ: หางเหยียดเป็นแนวเดียวกับหลัง แผงคอลู่
    r.gait("move", 0.56, {"BL": 0.0, "BR": 0.11, "FL": 0.48, "FR": 0.60}, stride=1.26, lift=0.32, duty=0.34, base={**stand, "body": (0, 0, -0.05), "neck": (0, 24, 0), "head": (0, -8, 0), "tail": (0, 16), "jaw": (6,)},
           bob=0.055, pitch=5, flex=6, sway=1.5, nod=4, wave=(7, 11), jaw=6, toe=48, fk=lambda p: {**flow(p * 2, 1.2, 12), **ears(30, 30)})
    # ตะกุย: ยันตัวขึ้น ตวัดกีบขวาลงก่อน แล้วทิ้งกีบซ้ายกับทั้งตัวตาม
    clip("attack1", [
        K(0, base=stand),
        K(0.20, "io", body=(0, -0.10, -0.12), brot=(0, 5, 0), neck=(0, 20, 0), head=(0, 20, 0), tail=(0, 30)),
        K(0.50, "out", body=(0, -0.16, 0.0), brot=(0, -40, 0), chest=(0, -10, 0), neck=(0, 10, 0), head=(0, 26, 0), jaw=(16,), tail=(0, 34), FL=(0.02, 0.34, 1.02, 55), FR=(-0.02, 0.22, 1.26, 80), BL=(0, 0.06, 0, 0), BR=(0, -0.10, 0, 0)),
        K(0.64, "lin", brot=(0, -44, 0), chest=(0, -13, 0), FR=(-0.02, 0.18, 1.36, 88)),
        K(0.72, "in", brot=(-6, -26, 0), chest=(-8, 0, 0), neck=(4, 18, 0), FR=(0.02, 0.62, 0.62, 10), FL=(0.02, 0.26, 1.10, 70), jaw=(28,)),
        K(0.78, "out", brot=(-8, -22, 0), FR=(0.02, 0.58, 0.40, 0)),
        K(0.90, "in", root=(0, 0.16, 0), body=(0, 0.06, -0.16), brot=(5, 9, 0), chest=(6, 8, 0), neck=(0, 34, 0), head=(0, 10, 0), jaw=(20,), FL=(0, 0.30, 0, 0), FR=(0, 0.16, 0, 0)),
        K(1.00, "out", body=(0, 0.06, -0.22), brot=(5, 12, 0), neck=(0, 42, 0), tail=(0, -14)),
        K(1.18, "io", body=(0, 0.02, -0.12), neck=(0, 22, 0), jaw=(8,)),
        K(1.62, "io", base=stand),
    ], sweep=((0, 0.0), (0.5, 14.0), (0.66, 18.0), (0.9, -30.0, "in"), (1.2, -10.0), (1.62, 0.0)), hz=1.8)

    # ควบชน: ถอยตั้งหลัก ก้มเขาไปข้างหน้า -> ควบสุดฝีเท้า -> ไถลเบรกเชิดหัว
    def run(t, c):
        w = min(max((t - 0.68) / 0.08, 0), 1) * min(max((1.40 - t) / 0.06, 0), 1)
        if w > 0:
            q = (t - 0.68) / 0.36
            for k, ph in (("BL", 0.0), ("BR", 0.10), ("FL", 0.50), ("FR", 0.61)):
                st = A.step((q + ph) % 1, 1.62, 0.36, 0.32, 50)
                c[k] = tuple(np.asarray(c[k]) * (1 - w) + np.asarray(st) * w)
            a = 2 * math.pi * q
            c["body"] = tuple(np.asarray(c["body"]) + (0, 0, w * 0.06 * math.sin(a)))
            c["brot"] = tuple(np.asarray(c["brot"]) + (0, w * 6 * math.sin(a + 0.6), 0))
            c["chest"] = tuple(np.asarray(c["chest"]) + (0, w * 7 * math.sin(a), 0))
            c["neck"] = tuple(np.asarray(c["neck"]) - (0, w * 9 * math.sin(a), 0))
        return c
    clip("attack2", [
        K(0, base=stand),
        K(0.22, "io", body=(0, -0.10, -0.06), brot=(0, -6, 0), neck=(0, -18, 0), head=(0, 6, 0), jaw=(20,), FR=(0, 0.26, 0.30, -5), tail=(0, 30)),
        K(0.42, "in", body=(0, -0.18, -0.14), brot=(0, 3, 0), neck=(0, 40, 0), head=(0, 26, 0), jaw=(0,), FR=(0, -0.26, 0.0, 35)),
        K(0.68, "out", body=(0, -0.28, -0.20), brot=(0, 6, 0), chest=(0, 4, 0), neck=(0, 52, 0), head=(0, 30, 0), FR=(0, -0.10, 0, 0), FL=(0, 0.10, 0, 0), tail=(0, 44)),
        K(0.80, "in", root=(0, 0.40, 0), body=(0, 0.10, -0.08), brot=(0, 0, 0), chest=(0, 0, 0), neck=(0, 46, 0), head=(0, 22, 0), jaw=(10,), FR=(0, 0, 0, 0), FL=(0, 0, 0, 0), tail=(0, 14)),
        K(1.34, "lin", root=(0, 0.52, 0)),
        K(1.46, "out", root=(0, 0.58, 0), body=(0, -0.14, -0.20), brot=(0, -14, 0), chest=(0, -6, 0), neck=(0, -10, 0), head=(0, 4, 0), jaw=(26,), FL=(0, 0.42, 0, -10), FR=(0, 0.30, 0, -10), BL=(0, 0.26, 0, 8), BR=(0, 0.16, 0, 8), tail=(0, -26)),
        K(1.66, "io", root=(0, 0.40, 0), body=(0, 0, -0.06), brot=(0, 3, 0), neck=(0, 14, 0), head=(0, 8, 0), jaw=(6,)),
        K(2.02, "io", base=stand),
    ], sweep=((0, 0.0), (0.22, -14.0), (0.68, 6.0), (0.82, 26.0, "in"), (1.34, 24.0), (1.5, -22.0), (2.02, 0.0)), hz=2.2, extra=run)

    # สายฟ้าจากเขา: เชิดหัวรวบพลัง ตัวสั่น -> สับเขาชี้หน้า -> แรงสะท้อนดันถอย
    def shiver(t, c):
        if 0.46 < t < 0.86:
            k = (t - 0.46) / 0.4
            c["head"] = tuple(np.asarray(c["head"]) + (2.2 * k * math.sin(t * 95), 1.5 * k * math.cos(t * 80), 0))
            c["neck"] = tuple(np.asarray(c["neck"]) + (1.2 * k * math.sin(t * 88), 0, 0))
        return c
    clip("attack3", [
        K(0, base=stand),
        K(0.24, "io", body=(0, 0.02, -0.10), neck=(0, 26, 0), head=(0, 18, 0), tail=(0, -10)),
        K(0.58, "out", body=(0, -0.16, -0.06), brot=(0, -13, 0), chest=(0, -8, 0), neck=(0, -36, 0), head=(0, -4, 0), jaw=(18,), FL=(0.02, 0.12, 0.34, 50), FR=(0, -0.04, 0, 0), BL=(0, 0.10, 0, 0), BR=(0, -0.12, 0, 0), tail=(0, 56)),
        K(0.84, "lin", body=(0, -0.20, -0.08), neck=(0, -42, 0), head=(0, -8, 0), jaw=(26,), FL=(0.02, 0.14, 0.42, 55), tail=(0, 66)),
        K(0.93, "in", root=(0, 0.22, 0), body=(0, 0.12, -0.14), brot=(0, 8, 0), chest=(0, 8, 0), neck=(0, 54, 0), head=(0, 26, 0), jaw=(4,), FL=(0, 0.30, 0, 0), tail=(0, -10)),
        K(1.06, "out", root=(0, 0.02, 0), body=(0, -0.10, -0.16), brot=(0, 3, 0), neck=(0, 40, 0), head=(0, 18, 0), jaw=(16,), FL=(0, 0.16, 0, 0)),
        K(1.22, "io", neck=(0, 30, 0)),
        K(1.62, "io", base=stand),
    ], sweep=((0, 0.0), (0.58, -20.0), (0.84, -30.0), (0.95, 26.0, "in"), (1.2, 8.0), (1.62, 0.0)), hz=2.0, extra=shiver)
    clip("hit", [K(0, base=stand), K(0.08, "out", root=(0, -0.10, 0), body=(-0.03, -0.06, -0.04), brot=(6, -7, -4), chest=(8, -6, 0), neck=(18, -26, 6), head=(12, -8, 10), jaw=(26,), tail=(-30, 20)),
                 K(0.20, "io", neck=(6, 6, 2), head=(4, 14, 3), jaw=(8,)), K(0.38, "io", base=stand)], sweep=((0, 0.0), (0.08, -26.0, "out"), (0.38, 0.0)))
    # ล้ม: ผงกหน้า ขาหน้าทรุด แล้วพลิกตะแคง คอทอดยาว
    clip("death", [K(0, base=stand),
                   K(0.20, "out", body=(0, -0.10, 0.0), brot=(0, -22, 0), neck=(-8, -30, 0), head=(0, -14, 0), jaw=(34,), FL=(0, 0.24, 0.54, 55), FR=(0, 0.14, 0.40, 50), tail=(0, 30)),
                   K(0.48, "in", body=(0, 0.06, -0.46), brot=(0, 16, 4), chest=(0, 6, 0), neck=(6, 20, 0), head=(0, 6, 0), jaw=(14,), FL=(0, 0.10, 0.0, 70), FR=(0, -0.18, 0.02, 80)),
                   K(0.82, "in", root=(-0.62, 0, 0.20), rrot=(0, 0, 80), body=(0, 0.06, -0.62), brot=(0, 2, 0), chest=(-4, 4, 0), neck=(4, 24, 6), head=(6, 6, 0), jaw=(12,), tail=(16, -6), FL=(0.10, 0.20, 0.16, 40), FR=(0.08, 0.02, 0.26, 60), BL=(0.10, -0.14, 0.14, 40), BR=(0.08, -0.30, 0.22, 55)),
                   K(0.94, "out", root=(-0.62, 0, 0.16), rrot=(0, 0, 84), neck=(6, 30, 8)),
                   K(1.12, "lin", root=(-0.62, 0, 0.17), rrot=(0, 0, 83))], sweep=((0, 0.0), (0.2, -24.0), (0.5, 16.0), (0.85, -10.0), (1.12, 4.0)))
    # ผุดจากเงา: กระโจนขึ้นจากพื้นเหมือนพุ่งพ้นผิวน้ำ
    clip("spawn", [K(0, root=(0, -0.20, -2.75), brot=(0, -36, 0), neck=(0, 26, 0), head=(0, 20, 0), jaw=(0,), tail=(0, -50), FL=(0, 0.30, 0.9, 70), FR=(0, 0.40, 0.8, 70)),
                   K(0.40, "out", root=(0, 0.0, 0.10), brot=(0, -34, 0), body=(0, 0, 0.02), chest=(0, -8, 0), neck=(0, -6, 0), head=(0, 12, 0), jaw=(28,), FL=(0, 0.36, 0.98, 60), FR=(0, 0.24, 1.16, 75), tail=(0, -34)),
                   K(0.60, "in", root=(0, 0.06, 0.0), brot=(0, 6, 0), body=(0, 0.04, -0.16), chest=(0, 6, 0), neck=(0, 28, 0), head=(0, 8, 0), jaw=(8,), FL=(0, 0.10, 0, 0), FR=(0, 0, 0, 0), tail=(0, 30)),
                   K(0.72, "out", body=(0, 0.02, -0.12), neck=(0, 18, 0)), K(1.02, "io", base=stand)], sweep=((0, 26.0), (0.4, 14.0), (0.6, -26.0, "in"), (1.02, 0.0)), hz=2.0)


build()
